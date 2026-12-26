# -*- coding: utf-8 -*-
"""Vigilancia de parches: avisa de commits nuevos sin tocar la instalación.

Primera etapa de **Q-013 / F-006** (issue del propietario, «que updater.py
notificara en segundo plano estando compilado o no sobre nuevos commits y
parches de seguridad»). Esta etapa es **sólo de lectura**: consulta la rama
``main`` del repositorio con un ``GET`` anónimo, compara con el commit local y
devuelve un estado. No descarga, no compila, no reemplaza archivos y no escribe
credenciales; la descarga y la aplicación del parche llegan en una etapa
posterior, cuando exista verificación de integridad y reinicio controlado.

Qué sale del equipo: una petición ``GET`` a ``api.github.com`` sin token y sin
datos del usuario. Nada del proyecto, ni rutas, ni credenciales.

Se desactiva con ``PM_PATCH_CHECK=0`` (lo usa la suite) o con el ajuste
``patch_check_enabled`` de ``data/pm.data``, y se salta por completo en modo
red «uso medido».
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, Optional

from lib.file_ops import read_json_tolerant, write_json_atomic

REPO = "JesusQuijada34/packagemaker"
BRANCH = "main"
API_URL = f"https://api.github.com/repos/{REPO}/commits/{BRANCH}"
RELEASES_API_URL = f"https://api.github.com/repos/{REPO}/releases/latest"
USER_AGENT = "InfluentPackageMaker-patch-watch"
DISABLE_ENV = "PM_PATCH_CHECK"
STATE_FILE = "patch_state.json"
DEFAULT_INTERVAL_HOURS = 6.0
# Canales de aviso (issue #59): un clon de git sigue los commits de ``main``;
# una copia de release sin ``.git`` sólo compara la última release publicada.
CHANNEL_GIT = "git"
CHANNEL_RELEASE = "release"
# Modo en vivo (issue #43): consulta cada dos minutos para reflejar los commits
# de GitHub casi al instante sin agotar el límite anónimo (60 peticiones/hora).
# Sin modo en vivo se mantienen las 6 h.
LIVE_INTERVAL_SECONDS = 120.0
# Cada cuánto vuelve a mirar la ventana. No es el intervalo de consulta: en cada
# tick se llama a ``should_check``, que sólo deja consultar si pasó el intervalo.
CHECK_TICK_SECONDS = 600.0
LIVE_TICK_SECONDS = 30.0

NETWORK_UNRESTRICTED = "unrestricted"
NETWORK_METERED = "metered"

STATUS_DISABLED = "disabled"
STATUS_METERED = "metered"
STATUS_OFFLINE = "offline"
STATUS_UP_TO_DATE = "up_to_date"
STATUS_AVAILABLE = "available"
STATUS_UNKNOWN = "unknown"


class PatchWatchError(RuntimeError):
    """La consulta al repositorio no se pudo completar."""


@dataclass(frozen=True)
class Commit:
    sha: str
    message: str = ""
    date: str = ""

    @property
    def short(self) -> str:
        return self.sha[:7]


@dataclass(frozen=True)
class Release:
    """Última release publicada en GitHub."""

    tag: str
    name: str = ""
    url: str = ""
    published_at: str = ""

    @property
    def version(self) -> tuple:
        return parse_version(self.tag)


@dataclass(frozen=True)
class PatchStatus:
    kind: str
    local: str = ""
    remote: str = ""
    message: str = ""
    detail: str = ""
    checked_at: float = 0.0
    channel: str = CHANNEL_GIT
    release_url: str = ""
    release_version: str = ""

    @property
    def has_patch(self) -> bool:
        return self.kind == STATUS_AVAILABLE

    @property
    def short_remote(self) -> str:
        return self.remote[:7]


def is_frozen() -> bool:
    """True cuando el programa corre compilado (PyInstaller, Nuitka, zipapp)."""
    return bool(getattr(sys, "frozen", False)) or hasattr(sys, "_MEIPASS") or bool(
        getattr(sys, "compiled", False)
    )


def disabled_by_env() -> bool:
    return os.environ.get(DISABLE_ENV, "1").strip() == "0"


def effective_interval_seconds(live_mode: bool = True) -> float:
    """Intervalo real entre consultas según el modo en vivo."""
    return LIVE_INTERVAL_SECONDS if live_mode else DEFAULT_INTERVAL_HOURS * 3600.0


def format_interval(seconds: float) -> str:
    """Etiqueta corta y legible del intervalo (``2 min``, ``6 h``)."""
    total = max(0.0, float(seconds))
    if total < 3600.0:
        minutes = int(round(total / 60.0)) or 1
        return f"{minutes} min"
    hours = total / 3600.0
    if abs(hours - round(hours)) < 1e-6:
        return f"{int(round(hours))} h"
    return f"{hours:.1f} h"


def interval_label(live_mode: bool = True) -> str:
    """Texto del intervalo que la interfaz muestra en el aviso de parches."""
    return format_interval(effective_interval_seconds(live_mode))


def resolve_network_mode(value: object = None) -> str:
    """Normaliza el modo de red; sin preferencia se usa «sin restricción»."""
    if value is None:
        try:
            from lib.pm_data import get_pm_data

            value = get_pm_data().get_user("network_mode", NETWORK_UNRESTRICTED)
        except Exception:
            value = NETWORK_UNRESTRICTED
    text = str(value or "").strip().lower()
    if text in {NETWORK_METERED, "metered", "uso medido", "medido"}:
        return NETWORK_METERED
    return NETWORK_UNRESTRICTED


def _app_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def state_path(root: Optional[os.PathLike] = None) -> Path:
    base = Path(root) if root is not None else _app_root()
    return base / "data" / STATE_FILE


def read_state(path: Optional[os.PathLike] = None) -> Dict[str, Any]:
    """Estado del vigilante con la codificación real del archivo.

    ``data/patch_state.json`` vive junto a los demás almacenes del usuario y
    puede acabar guardado como «UTF-8 con BOM» o «Unicode» (UTF-16). Leerlo
    como UTF-8 devolvía ``{}``, y como ``write_state`` mezcla sobre este
    resultado, el siguiente guardado borraba ``applied_commit`` y ``last_check``:
    una instalación sin ``.git`` volvía a ofrecer un parche ya aplicado y el
    intervalo de consulta se reiniciaba.
    """
    target = Path(path) if path is not None else state_path()
    try:
        data = read_json_tolerant(target)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def write_state(values: Dict[str, Any], path: Optional[os.PathLike] = None) -> bool:
    """Escribe el estado tolerando una instalación de sólo lectura."""
    target = Path(path) if path is not None else state_path()
    try:
        merged = read_state(target)
        merged.update(values)
        write_json_atomic(target, merged)
        return True
    except (OSError, TypeError):
        return False


def last_check(path: Optional[os.PathLike] = None) -> float:
    try:
        return float(read_state(path).get("last_check") or 0.0)
    except (TypeError, ValueError):
        return 0.0


def should_check(
    interval_hours: float = DEFAULT_INTERVAL_HOURS,
    path: Optional[os.PathLike] = None,
    now: Optional[float] = None,
) -> bool:
    return should_check_seconds(float(interval_hours) * 3600.0, path=path, now=now)


def should_check_seconds(
    interval_seconds: float = LIVE_INTERVAL_SECONDS,
    path: Optional[os.PathLike] = None,
    now: Optional[float] = None,
) -> bool:
    """Igual que ``should_check`` pero con el intervalo en segundos (modo vivo)."""
    moment = time.time() if now is None else float(now)
    previous = last_check(path)
    if previous <= 0:
        return True
    return moment - previous >= max(0.0, float(interval_seconds))


def _git_dir(root: Path) -> Optional[Path]:
    marker = root / ".git"
    if marker.is_dir():
        return marker
    if marker.is_file():
        try:
            text = marker.read_text(encoding="utf-8").strip()
        except OSError:
            return None
        if text.startswith("gitdir:"):
            target = Path(text.split(":", 1)[1].strip())
            return target if target.is_absolute() else (root / target)
    return None


def _git_head(root: Path) -> str:
    """Commit de ``HEAD`` leyendo ``.git`` directamente (sin lanzar git)."""
    git_dir = _git_dir(root)
    if git_dir is None:
        return ""
    try:
        head = (git_dir / "HEAD").read_text(encoding="utf-8").strip()
    except OSError:
        return ""
    if not head.startswith("ref:"):
        return head if len(head) >= 7 else ""
    ref = head.split(":", 1)[1].strip()
    for candidate in (git_dir / ref, git_dir / "refs" / "heads" / "main"):
        try:
            sha = candidate.read_text(encoding="utf-8").strip()
        except OSError:
            continue
        if sha:
            return sha
    try:  # Repositorio empaquetado: la referencia vive en packed-refs.
        for line in (git_dir / "packed-refs").read_text(encoding="utf-8").splitlines():
            if line.endswith(f" {ref}"):
                return line.split(" ", 1)[0]
    except OSError:
        pass
    return ""


def local_commit(
    root: Optional[os.PathLike] = None, path: Optional[os.PathLike] = None
) -> str:
    """Commit de referencia local: ``HEAD`` si hay clon, si no el parche aplicado.

    ``HEAD`` manda porque un ``git pull`` hecho por el usuario (o por
    ``lib/self_update.py``) ya deja ahí la versión real; el marcador
    ``applied_commit`` es el respaldo de las instalaciones sin ``.git``.
    """
    head = _git_head(Path(root) if root is not None else _app_root())
    if head:
        return head
    return str(read_state(path).get("applied_commit") or "").strip()


def is_git_checkout(root: Optional[os.PathLike] = None) -> bool:
    """True si la instalación es un clon con ``.git`` (canal de commits)."""
    return _git_dir(Path(root) if root is not None else _app_root()) is not None


def same_commit(left: Any, right: Any) -> bool:
    """Compara SHAs completos o abreviados (``HEAD`` y el marcador del portal)."""
    first = str(left or "").strip().lower()
    second = str(right or "").strip().lower()
    if not first or not second:
        return False
    if len(first) < 7 or len(second) < 7:
        return first == second
    return first.startswith(second) or second.startswith(first)


def app_version() -> str:
    """Versión de la aplicación según ``details.xml`` (``0.0.0`` si no se lee)."""
    try:
        from lib.pm_data import get_pm_data

        return str(get_pm_data().get_readonly().get("app_version") or "0.0.0")
    except Exception:
        return "0.0.0"


def parse_version(text: Any) -> tuple:
    """Convierte ``v3.2.7-26.05-20.13`` en una tupla comparable de números."""
    return tuple(int(number) for number in re.findall(r"\d+", str(text or "")))


def version_is_newer(remote: Any, local: Any) -> bool:
    """Compara versiones numéricamente y rellena con ceros la más corta."""
    right = parse_version(remote)
    left = parse_version(local)
    width = max(len(right), len(left))
    right = right + (0,) * (width - len(right))
    left = left + (0,) * (width - len(left))
    return right > left


def parse_release_payload(payload: Any) -> Release:
    if not isinstance(payload, dict):
        raise PatchWatchError("respuesta inesperada del repositorio")
    tag = str(payload.get("tag_name") or payload.get("name") or "").strip()
    if not tag:
        raise PatchWatchError("la respuesta no trae una release válida")
    return Release(
        tag=tag,
        name=str(payload.get("name") or "").strip(),
        url=str(payload.get("html_url") or "").strip(),
        published_at=str(payload.get("published_at") or ""),
    )


def parse_commit_payload(payload: Any) -> Commit:
    if not isinstance(payload, dict):
        raise PatchWatchError("respuesta inesperada del repositorio")
    sha = str(payload.get("sha") or "").strip()
    if len(sha) < 7:
        raise PatchWatchError("la respuesta no trae un commit válido")
    commit = payload.get("commit") if isinstance(payload.get("commit"), dict) else {}
    message = str(commit.get("message") or "").strip().splitlines()
    author = commit.get("author") if isinstance(commit.get("author"), dict) else {}
    return Commit(
        sha=sha,
        message=message[0] if message else "",
        date=str(author.get("date") or ""),
    )


def _default_opener(url: str, timeout: float):
    request = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"}
    )
    return urllib.request.urlopen(request, timeout=timeout)


def _fetch_json(
    url: str, opener: Optional[Callable[..., Any]] = None, timeout: float = 8.0
) -> Any:
    fetch = opener or _default_opener
    try:
        with fetch(url, timeout=timeout) as response:
            raw = response.read()
    except urllib.error.HTTPError as exc:
        raise PatchWatchError(f"HTTP {exc.code}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise PatchWatchError(str(getattr(exc, "reason", exc))) from exc
    try:
        return json.loads(raw.decode("utf-8") if isinstance(raw, bytes) else str(raw))
    except (ValueError, UnicodeDecodeError) as exc:
        raise PatchWatchError("respuesta ilegible del repositorio") from exc


def fetch_latest_commit(
    opener: Optional[Callable[..., Any]] = None, timeout: float = 8.0
) -> Commit:
    """Lee el último commit de ``main``. Sólo ``GET``; nunca envía credenciales."""
    return parse_commit_payload(_fetch_json(API_URL, opener=opener, timeout=timeout))


def fetch_latest_release(
    opener: Optional[Callable[..., Any]] = None, timeout: float = 8.0
) -> Release:
    """Lee la última release publicada. Sólo ``GET``; sin credenciales."""
    return parse_release_payload(
        _fetch_json(RELEASES_API_URL, opener=opener, timeout=timeout)
    )


def _check_commit(
    root: Optional[os.PathLike],
    opener: Optional[Callable[..., Any]],
    timeout: float,
    path: Optional[os.PathLike],
    moment: float,
) -> PatchStatus:
    try:
        latest = fetch_latest_commit(opener=opener, timeout=timeout)
    except PatchWatchError as exc:
        return PatchStatus(STATUS_OFFLINE, detail=str(exc), checked_at=moment)

    local = local_commit(root, path)
    applied = str(read_state(path).get("applied_commit") or "").strip()
    write_state({"last_check": moment, "last_remote": latest.sha}, path)
    if not local:
        return PatchStatus(
            STATUS_UNKNOWN,
            remote=latest.sha,
            message=latest.message,
            detail="no se pudo determinar el commit local",
            checked_at=moment,
            channel=CHANNEL_GIT,
        )
    # La actualización por portal copia los archivos pero no mueve ``HEAD``:
    # sin mirar el marcador, la consulta siguiente volvía a ofrecer el mismo
    # parche en cada tick y el aviso no se podía cerrar nunca.
    reference = local
    if not same_commit(local, latest.sha) and same_commit(applied, latest.sha):
        reference = applied
    kind = (
        STATUS_UP_TO_DATE
        if same_commit(reference, latest.sha)
        else STATUS_AVAILABLE
    )
    return PatchStatus(
        kind,
        local=reference,
        remote=latest.sha,
        message=latest.message,
        checked_at=moment,
        channel=CHANNEL_GIT,
    )


def _check_release(
    opener: Optional[Callable[..., Any]],
    timeout: float,
    path: Optional[os.PathLike],
    moment: float,
    local_version: Optional[str],
) -> PatchStatus:
    try:
        release = fetch_latest_release(opener=opener, timeout=timeout)
    except PatchWatchError as exc:
        return PatchStatus(
            STATUS_OFFLINE, detail=str(exc), checked_at=moment, channel=CHANNEL_RELEASE
        )

    local = str(local_version or app_version() or "").strip()
    write_state({"last_check": moment, "last_release": release.tag}, path)
    common = dict(
        local=local,
        remote=release.tag,
        message=release.name,
        checked_at=moment,
        channel=CHANNEL_RELEASE,
        release_url=release.url,
        release_version=release.tag,
    )
    if not local or local == "0.0.0":
        return PatchStatus(
            STATUS_UNKNOWN,
            detail="no se pudo determinar la versión local",
            **common,
        )
    kind = (
        STATUS_AVAILABLE
        if version_is_newer(release.tag, local)
        else STATUS_UP_TO_DATE
    )
    return PatchStatus(kind, **common)


def check_for_update(
    root: Optional[os.PathLike] = None,
    *,
    opener: Optional[Callable[..., Any]] = None,
    enabled: bool = True,
    network_mode: object = None,
    timeout: float = 8.0,
    path: Optional[os.PathLike] = None,
    now: Optional[float] = None,
    channel: Optional[str] = None,
    local_version: Optional[str] = None,
) -> PatchStatus:
    """Aviso de actualización por el canal que corresponde a la instalación.

    Un clon con ``.git`` compara commits de ``main``; una copia de release sin
    ``.git`` compara la última release publicada con la versión de
    ``details.xml`` (issue #59).
    """
    moment = time.time() if now is None else float(now)
    if not enabled or disabled_by_env():
        return PatchStatus(STATUS_DISABLED, checked_at=moment)
    if resolve_network_mode(network_mode) == NETWORK_METERED:
        return PatchStatus(STATUS_METERED, checked_at=moment)
    selected = channel or (
        CHANNEL_GIT if is_git_checkout(root) else CHANNEL_RELEASE
    )
    if selected == CHANNEL_RELEASE:
        return _check_release(opener, timeout, path, moment, local_version)
    return _check_commit(root, opener, timeout, path, moment)


def check_for_patch(
    root: Optional[os.PathLike] = None,
    *,
    opener: Optional[Callable[..., Any]] = None,
    enabled: bool = True,
    network_mode: object = None,
    timeout: float = 8.0,
    path: Optional[os.PathLike] = None,
    now: Optional[float] = None,
) -> PatchStatus:
    """Estado del parche (canal de commits) sin modificar la instalación."""
    return check_for_update(
        root,
        opener=opener,
        enabled=enabled,
        network_mode=network_mode,
        timeout=timeout,
        path=path,
        now=now,
        channel=CHANNEL_GIT,
    )


def mark_applied(sha: str, path: Optional[os.PathLike] = None) -> bool:
    """Marca el commit aplicado (lo usará la etapa de instalación del parche)."""
    value = str(sha or "").strip()
    if len(value) < 7:
        return False
    return write_state({"applied_commit": value, "applied_at": time.time()}, path)
