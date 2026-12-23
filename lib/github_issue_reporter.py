# -*- coding: utf-8 -*-
"""Reportes de bugs como issues de GitHub, firmados con el token del usuario.

Cada reporte se publica en el repositorio de PackageMaker con la cuenta de
GitHub que el usuario ya autenticó en la aplicación, así que no hay que pedir
credenciales nuevas ni mantener un servidor de telemetría.

Tres reglas gobiernan este módulo:

* **Nunca rompe la app.** Cualquier fallo de red, permisos o formato se
  convierte en un resultado con ``ok=False``; jamás en una excepción que llegue
  a la interfaz.
* **No inunda el repositorio.** Los fallos automáticos se agrupan por huella:
  si ya hay un issue abierto con la misma, se añade un comentario en vez de
  abrir otro.
* **Sin sesión no hay envío.** Si el usuario no ha iniciado sesión en GitHub el
  reporte se queda en la cola local y se reintenta más tarde; nada sale de la
  máquina sin una cuenta que lo firme.
"""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from lib import report_telemetry
from lib.i18n import tr

REPO = "JesusQuijada34/packagemaker"
API_ROOT = "https://api.github.com"
_USER_AGENT = "PackageMaker-BugReport"
_TIMEOUT_SECONDS = 12.0

# Etiqueta que agrupa los reportes enviados desde la aplicación.
LABEL_APP = "app-report"
LABEL_AUTO = "auto-report"
# Etiquetas que existen en el repositorio de reportes y que la aplicación puede
# enviar. GitHub rechaza el issue **entero** (422) si una etiqueta no existe, y
# el tipo de una excepción (``ZeroDivisionError``) nunca es una etiqueta: sin
# este filtro los reportes automáticos de fallos no llegaban a publicarse.
REPO_LABELS = frozenset({
    LABEL_APP,
    LABEL_AUTO,
    "bug",
    "crash",
    "documentation",
    "enhancement",
    "installation",
    "performance",
    "propuesta",
    "question",
    "StartupLag",
    "suggestion",
    "ui",
    "QtMessage",
})
FALLBACK_LABEL = "bug"

MAX_ATTACHMENT_BYTES = 2 * 1024 * 1024
MAX_ATTACHMENTS = 5
# GitHub rechaza con 422 (``Body is too long``) un cuerpo de issue de más de
# 65536 caracteres. ``sanitize`` recorta cada texto a 20000, pero descripción,
# traza y cinco adjuntos suman hasta 140000, así que un reporte con varios
# adjuntos largos no llegaba a publicarse y se reintentaba desde la cola.
MAX_BODY_CHARS = 65536
# Reserva por adjunto para el nombre, la cerca y las líneas en blanco.
_ATTACHMENT_OVERHEAD = 256
_TRUNCATION_NOTE = "\n… [contenido truncado]"
_MIN_FENCE = 3


@dataclass
class Report:
    """Un reporte listo para publicarse."""

    title: str
    description: str
    kind: str = "bug"
    labels: List[str] = field(default_factory=list)
    attachments: List[Tuple[str, str]] = field(default_factory=list)
    environment: Optional[Dict[str, Any]] = None
    fingerprint: str = ""
    traceback_text: str = ""


@dataclass
class Result:
    ok: bool
    issue_number: int = 0
    url: str = ""
    error: str = ""
    deduplicated: bool = False

    def __bool__(self) -> bool:
        return self.ok


def _token() -> str:
    try:
        from lib.github_identity import load_token

        return str(load_token() or "")
    except Exception:
        return ""


def has_session() -> bool:
    return bool(_token())


class GitHubAPIError(RuntimeError):
    """Error HTTP de la API de GitHub; ``code`` conserva el estado recibido."""

    def __init__(self, message: str, code: int = 0) -> None:
        super().__init__(message)
        self.code = int(code or 0)


def _request(
    method: str,
    url: str,
    token: str,
    payload: Optional[Dict[str, Any]] = None,
    *,
    timeout: float = _TIMEOUT_SECONDS,
) -> Any:
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = urllib.request.Request(
        url,
        data=body,
        method=method,
        headers={
            "User-Agent": _USER_AGENT,
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read()
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            detail = json.loads(exc.read().decode("utf-8", "replace")).get("message", "")
        except Exception:
            pass
        if exc.code == 401:
            raise GitHubAPIError(
                "El token de GitHub no es válido o caducó", exc.code
            ) from exc
        if exc.code == 403:
            raise GitHubAPIError(
                "GitHub rechazó el token (403): sin permiso para crear issues "
                "o límite de peticiones alcanzado",
                exc.code,
            ) from exc
        if exc.code == 404:
            raise GitHubAPIError(
                "No se encontró el repositorio de reportes", exc.code
            ) from exc
        raise GitHubAPIError(
            f"GitHub respondió {exc.code}: {detail}".strip(), exc.code
        ) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise GitHubAPIError("Sin conexión con GitHub") from exc
    if not raw:
        return {}
    try:
        return json.loads(raw.decode("utf-8"))
    except ValueError as exc:
        raise GitHubAPIError("GitHub devolvió una respuesta que no es JSON") from exc


def _label(key: str, fallback: str) -> str:
    """Texto del issue en el idioma activo; sin catálogo usa el español."""
    try:
        translated = tr(key)
        return fallback if translated == key else translated
    except Exception:
        return fallback


def _fence_for(text: str) -> str:
    """Cerca más larga que cualquier tramo de acentos graves del texto.

    Un bloque abierto con ``` se cierra en la primera línea del contenido que
    empiece con ```; un log con ejemplos de Markdown terminaba el bloque antes
    de tiempo y el resto del issue se pintaba como Markdown (incluido un
    marcador de automatización que hiciera ignorar el reporte).
    """
    longest = max((len(run) for run in re.findall(r"`+", text)), default=0)
    # El tope evita que un contenido patológico infle el cuerpo; ningún log
    # real lleva 32 acentos graves seguidos.
    return "`" * min(max(_MIN_FENCE, longest + 1), 32)


def _truncate(text: str, limit: int) -> str:
    """Recorta *text* a *limit* caracteres avisando de lo que se perdió."""
    if limit <= 0:
        return ""
    if len(text) <= limit:
        return text
    if limit <= len(_TRUNCATION_NOTE):
        return text[:limit]
    return text[: limit - len(_TRUNCATION_NOTE)] + _TRUNCATION_NOTE


def _attachment_block(attachments: List[Tuple[str, str]], budget: int) -> str:
    """Adjuntos en un bloque plegable (GitHub no acepta ficheros por API).

    El contenido se reparte en el espacio que deja el resto del cuerpo: sin ese
    límite, varios adjuntos largos hacían superar el máximo de GitHub y el
    issue no llegaba a publicarse.
    """
    if not attachments:
        return ""
    selected = list(attachments[:MAX_ATTACHMENTS])
    per_attachment = (budget - _ATTACHMENT_OVERHEAD * len(selected)) // max(
        1, len(selected)
    )
    if per_attachment <= 0:
        return ""
    summary = _label("issue.attachments", "Archivos adjuntos")
    parts = [f"<details><summary>{summary}</summary>", ""]
    for name, content in selected:
        safe_name = re.sub(r"[^\w.\-]", "_", name)[:80] or "adjunto.txt"
        body = _truncate(report_telemetry.sanitize(content), per_attachment)
        fence = _fence_for(body)
        parts.append(f"**{safe_name}**")
        parts.append("")
        parts.append(f"{fence}{safe_name.rsplit('.', 1)[-1]}")
        parts.append(body)
        parts.append(fence)
        parts.append("")
    parts.append("</details>")
    return "\n".join(parts)


def build_issue_body(report: Report) -> str:
    """Cuerpo del issue: descripción, entorno y adjuntos, todo saneado.

    El cuerpo nunca supera ``MAX_BODY_CHARS`` (el máximo de GitHub): lo que no
    cabe se recorta avisando en el propio texto, en vez de dejar que GitHub
    rechace el issue entero.
    """
    environment = report.environment or report_telemetry.collect_environment()
    description_heading = _label("issue.description", "Descripción")
    trace_heading = _label("issue.trace", "Traza")
    environment_heading = _label("issue.environment", "Entorno")
    sections = [f"## {description_heading}", "", report_telemetry.sanitize(report.description) or "—"]

    if report.traceback_text:
        traceback_text = report_telemetry.sanitize(report.traceback_text)
        fence = _fence_for(traceback_text)
        sections += [
            "",
            f"## {trace_heading}",
            "",
            f"{fence}python",
            traceback_text,
            fence,
        ]

    sections += ["", f"## {environment_heading}", "", report_telemetry.environment_markdown(environment)]

    if report.fingerprint:
        sections += ["", f"<!-- pm-fingerprint: {report.fingerprint} -->"]

    footer = _label(
        "issue.footer",
        "Reporte enviado desde la aplicación con la cuenta de GitHub del usuario.",
    )
    tail = ["", "---", "", f"_{footer}_"]
    budget = MAX_BODY_CHARS - len("\n".join(sections + tail)) - 2
    attachments = _attachment_block(report.attachments, budget)
    if attachments:
        sections += ["", attachments]
    return "\n".join(sections + tail)


def _labels_for(report: Report) -> List[str]:
    """Etiquetas del issue, limitadas a las que existen en el repositorio.

    El ``kind`` de un reporte automático es el nombre de la excepción
    (``ZeroDivisionError``, ``QtMessage``...). GitHub responde 422 si alguna
    etiqueta no existe y descarta el issue completo, así que un tipo
    desconocido cae a ``bug`` en lugar de viajar como etiqueta.
    """
    labels = [LABEL_APP]
    kind = str(report.kind or "").strip()
    if kind in REPO_LABELS:
        labels.append(kind)
    elif kind and FALLBACK_LABEL not in labels:
        labels.append(FALLBACK_LABEL)
    if report.fingerprint:
        labels.append(LABEL_AUTO)
    labels += [
        label
        for label in report.labels
        if label in REPO_LABELS and label not in labels
    ]
    return labels


def find_open_issue(token: str, fingerprint: str) -> Optional[int]:
    """Número del issue abierto con esa huella, si ya existe."""
    if not fingerprint:
        return None
    query = f"repo:{REPO} is:issue is:open pm-fingerprint in:body"
    url = f"{API_ROOT}/search/issues?q={urllib.request.quote(query)}&per_page=20"
    try:
        payload = _request("GET", url, token)
    except RuntimeError:
        # La búsqueda puede no estar disponible (límite propio); no es motivo
        # para perder el reporte: se abre uno nuevo.
        return None
    for item in (payload or {}).get("items", []) or []:
        body = str(item.get("body", "") or "")
        if f"pm-fingerprint: {fingerprint}" in body:
            return int(item.get("number", 0) or 0)
    return None


def comment_on_issue(token: str, number: int, body: str) -> Result:
    url = f"{API_ROOT}/repos/{REPO}/issues/{number}/comments"
    try:
        payload = _request("POST", url, token, {"body": body})
    except RuntimeError as exc:
        return Result(ok=False, error=str(exc))
    return Result(ok=True, issue_number=number, url=str(payload.get("html_url", "")))


def create_issue(report: Report, *, token: str = "") -> Result:
    """Publica el reporte como issue. Agrupa los fallos repetidos."""
    token = token or _token()
    if not token:
        return Result(ok=False, error="Sin sesión de GitHub")

    body = build_issue_body(report)

    if report.fingerprint:
        existing = find_open_issue(token, report.fingerprint)
        if existing:
            again = _label("issue.occurred_again", "Ocurrió de nuevo.")
            comment = (
                f"{again}\n\n{report_telemetry.environment_markdown(report.environment or {})}"
                if report.environment
                else again
            )
            result = comment_on_issue(token, existing, comment)
            result.deduplicated = True
            return result

    payload = {
        "title": report_telemetry.sanitize(report.title)[:240]
        or _label("issue.untitled", "Reporte sin título"),
        "body": body,
        "labels": _labels_for(report),
    }
    try:
        created = _request("POST", f"{API_ROOT}/repos/{REPO}/issues", token, payload)
    except RuntimeError as exc:
        if getattr(exc, "code", 0) != 422 or not payload.get("labels"):
            return Result(ok=False, error=str(exc))
        # GitHub valida las etiquetas al crear y rechaza el issue entero si una
        # no existe. El reporte importa más que su clasificación: se reintenta
        # sin etiquetas para no perderlo ni dejarlo en la cola para siempre.
        retry = {key: value for key, value in payload.items() if key != "labels"}
        try:
            created = _request("POST", f"{API_ROOT}/repos/{REPO}/issues", token, retry)
        except RuntimeError as retry_exc:
            return Result(ok=False, error=str(retry_exc))
    return Result(
        ok=True,
        issue_number=int(created.get("number", 0) or 0),
        url=str(created.get("html_url", "")),
    )


# ── Reportes automáticos desde el capturador de excepciones ──────────────────


def report_from_entry(entry: Dict[str, Any]) -> Report:
    """Convierte una entrada de ``report_queue`` en un ``Report`` publicable."""
    return Report(
        title=str(entry.get("title", "")),
        description=str(entry.get("description", "")),
        kind=str(entry.get("kind", "bug") or "bug"),
        attachments=list(entry.get("attachments", []) or []),
        environment=entry.get("environment") or None,
        fingerprint=str(entry.get("fingerprint", "") or ""),
        traceback_text=str(entry.get("traceback", "") or ""),
    )


def send_entry(entry: Dict[str, Any], *, token: str = "") -> bool:
    """Publica una entrada encolada; devuelve si el issue quedó creado."""
    try:
        return bool(create_issue(report_from_entry(entry), token=token).ok)
    except Exception:  # noqa: BLE001 - la cola lo cuenta como fallo y lo reintenta
        return False


def report_exception(
    exc_type: type,
    exc_value: BaseException,
    exc_tb,
    *,
    context: str = "",
    token: str = "",
) -> Result:
    """Reporta una excepción no controlada como issue agrupado por huella."""
    import traceback as _traceback

    traceback_text = "".join(_traceback.format_exception(exc_type, exc_value, exc_tb))
    name = getattr(exc_type, "__name__", str(exc_type))
    message = report_telemetry.sanitize(str(exc_value))
    environment = report_telemetry.collect_environment()
    if context:
        description = _label(
            "issue.uncaught_context",
            "La aplicación capturó una excepción no controlada durante {context}.",
        ).format(context=report_telemetry.context_label(context))
    else:
        description = _label(
            "issue.uncaught", "La aplicación capturó una excepción no controlada."
        )

    report = Report(
        title=f"[auto] {name}: {message}"[:240],
        description=description,
        kind="bug",
        labels=[LABEL_AUTO],
        environment=environment,
        fingerprint=report_telemetry.fingerprint(name, message),
        traceback_text=traceback_text,
    )
    return create_issue(report, token=token or _token())
