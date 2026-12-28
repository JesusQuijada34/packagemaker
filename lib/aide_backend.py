"""Backend del asistente AIDE.

AIDE no habla con un servidor propio: usa la cuenta de GitHub del usuario.
Hay dos caminos y el módulo informa de cuál está realmente disponible, sin
fingir que funciona cuando no:

``copilot``
    GitHub Copilot SDK oficial (``microsoft-copilot-sdk``). Requiere una
    suscripción de Copilot en la cuenta del usuario y que el CLI esté
    autenticado con OAuth. El SDK se ejecuta en un proceso aparte y habla por
    stdio, así que se invoca de forma síncrona desde un hilo.

``openai``
    Cualquier endpoint compatible con OpenAI (BYOK): el usuario aporta su
    propia clave y su URL. Sirve para usar Azure OpenAI, Ollama o un servidor
    local, y no depende de Copilot.

Qué sale del equipo: sólo el prompt que escribe el usuario, el contexto del
proyecto que acepte adjuntar (nombres de fichero y contenido saneado) y la
versión de la app. Nunca credenciales, rutas absolutas, ni ficheros que no se
hayan marcado. El saneado reutiliza ``lib.report_telemetry.sanitize``.
"""

from __future__ import annotations

import asyncio
import importlib.util
import json
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Callable, Dict, Optional, Sequence, Tuple

from lib.file_ops import path_is_dir, read_text_tolerant
from lib.report_telemetry import sanitize

COPILOT_MODULE = "copilot"
SETTING_PROVIDER = "aide_provider"
SETTING_MODEL = "aide_model"
SETTING_ENDPOINT = "aide_endpoint"
SETTING_API_KEY = "aide_api_key"
SETTING_SEND_CONTEXT = "aide_send_context"

DEFAULT_MODEL = "gpt-4.1"

#: El nombre que la app usaba antes de conocer los modelos reales del SDK.
#: Algunos equipos lo guardaron en ``aide_model``; se trata como vacío para no
#: volver a enviarlo (issues #71 y #77).
LEGACY_MODELS = frozenset({"gpt-5.4"})

#: Modelos que el SDK de Copilot publica habitualmente, por si la versión
#: instalada no ofrece ``list_models()``.
FALLBACK_MODELS = ("gpt-4.1", "gpt-5", "claude-sonnet-4.5")

#: Tope absoluto de la consulta del catálogo de modelos. Es opcional y no debe
#: consumir el presupuesto de la respuesta (issue #88).
CATALOG_TIMEOUT_SECONDS = 5.0

#: Modelos «enrutadores»: no nombran un modelo concreto, sino que piden al
#: servicio de routing que elija uno. Si ese servicio no responde, el envío
#: falla con «Auto couldn't pick a model» (issues #79 y #80), así que AIDE
#: siempre pide un modelo concreto.
ROUTING_MODELS = frozenset({"auto", "default"})

#: Modelos que el servicio rechazó como no disponibles en esta sesión. Se
#: saltan mientras quede algún candidato para no repetir la misma petición
#: fallida en cada envío (issue #85); se olvidan al cambiar el modelo a mano.
_rejected_models: set = set()


def normalize_model(model: object) -> str:
    """Descarta el marcador antiguo y los enrutadores; devuelve uno usable."""
    name = str(model or "").strip()
    if not name or name in LEGACY_MODELS or name.lower() in ROUTING_MODELS:
        return DEFAULT_MODEL
    return name


def _is_routing_model(model: object) -> bool:
    return str(model or "").strip().lower() in ROUTING_MODELS


def _module_available(name: str) -> bool:
    """¿Está instalado el módulo? Sin ejecutarlo (importarlo congela la GUI).

    ``find_spec`` consulta el sistema de importación sin correr el módulo; en
    una máquina lenta importar el SDK de Copilot bloquea la ventana al abrir
    AIDE (issues #79 y #80).
    """
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError):
        try:
            __import__(name)
            return True
        except Exception:
            return False


@dataclass
class Availability:
    """Estado real del proveedor, para no ofrecer lo que no se puede usar."""

    ok: bool
    reason: str = ""

    @property
    def detail(self) -> str:
        """Mensaje para registros; la interfaz usa ``reason`` y traduce."""
        return self.reason

    def __bool__(self) -> bool:
        return self.ok


@dataclass
class Answer:
    ok: bool
    text: str = ""
    error: str = ""
    provider: str = ""
    model: str = ""
    raw: Dict = field(default_factory=dict)
    #: Clave i18n para el fallo, cuando el backend sabe cómo explicarlo mejor
    #: que volcando el error crudo del proveedor.
    error_key: str = ""
    error_params: Dict[str, str] = field(default_factory=dict)


def _store():
    from lib.pm_data import get_pm_data

    return get_pm_data()


def get_settings() -> Dict[str, object]:
    try:
        store = _store()
        provider = str(store.get_user(SETTING_PROVIDER, "copilot") or "copilot")
        model = str(store.get_user(SETTING_MODEL, DEFAULT_MODEL) or DEFAULT_MODEL)
        if provider != "openai":
            model = normalize_model(model)
        return {
            "provider": provider,
            "model": model,
            "endpoint": str(store.get_user(SETTING_ENDPOINT, "") or "").strip(),
            "api_key": str(store.get_user(SETTING_API_KEY, "") or ""),
            "send_context": bool(store.get_user(SETTING_SEND_CONTEXT, False)),
        }
    except Exception:
        return {
            "provider": "copilot",
            "model": DEFAULT_MODEL,
            "endpoint": "",
            "api_key": "",
            "send_context": False,
        }


def save_settings(**values: object) -> None:
    try:
        store = _store()
        for key, value in values.items():
            if key in {
                SETTING_PROVIDER,
                SETTING_MODEL,
                SETTING_ENDPOINT,
                SETTING_API_KEY,
                SETTING_SEND_CONTEXT,
            }:
                store.set_user(key, value)
        if SETTING_MODEL in values:
            # El usuario eligió otro modelo: merece un intento nuevo aunque el
            # anterior hubiera sido rechazado (issue #85).
            _rejected_models.clear()
        store.save()
    except Exception:
        pass


def copilot_available() -> Availability:
    """Comprueba el SDK y la sesión de GitHub sin lanzar ninguna petición."""
    if not _module_available(COPILOT_MODULE):
        return Availability(False, "missing_sdk")
    try:
        from lib import github_identity

        if not github_identity.load_token():
            return Availability(False, "no_session")
    except Exception:
        return Availability(False, "no_session")
    return Availability(True, "ready")


def openai_available(settings: Optional[Dict[str, object]] = None) -> Availability:
    settings = settings or get_settings()
    if not settings.get("endpoint"):
        return Availability(False, "no_endpoint")
    if not settings.get("api_key"):
        return Availability(False, "no_key")
    return Availability(True, "ready")


def availability(settings: Optional[Dict[str, object]] = None) -> Availability:
    settings = settings or get_settings()
    if settings.get("provider") == "openai":
        return openai_available(settings)
    return copilot_available()


def build_system_prompt(app_version: str = "") -> str:
    """Contexto fijo del repo. Nada privado: sólo reglas del proyecto."""
    version = f" (versión {app_version})" if app_version else ""
    return (
        "Eres AIDE, el asistente integrado de PackageMaker"
        f"{version}, una aplicación de escritorio en Python y PyQt6 que empaqueta "
        "proyectos en contenedores .iflapp.\n\n"
        "Responde en el idioma del usuario, de forma breve y concreta.\n"
        "Cuando propongas código, respeta estas reglas del repositorio:\n"
        "- Los nombres canónicos los genera lib/projectNameFormatter.py; nunca los "
        "compongas a mano.\n"
        "- Los colores y estilos salen de lib/design_tokens.py y de source/qss/*.qss; "
        "no escribas colores literales.\n"
        "- Cada página del sidebar es un addon declarado en lib/addons/*.yaml.\n"
        "- Las cadenas visibles pasan por tr() y usan claves seccion.clave.\n"
        "Si no sabes algo del proyecto, dilo en vez de inventarlo."
    )


def build_context_block(files: Optional[Dict[str, str]] = None) -> str:
    """Serializa el contexto aceptado por el usuario, ya saneado."""
    if not files:
        return ""
    parts = ["Contexto del proyecto (saneado):"]
    for name, content in files.items():
        clean_name = sanitize(str(name))
        clean_body = sanitize(str(content))
        parts.append(f"\n--- {clean_name} ---\n{clean_body}")
    return "\n".join(parts)


#: Turno de la conversación: (pregunta del usuario, respuesta de AIDE).
Turn = Tuple[str, str]

#: Presupuesto de la conversación que viaja en cada consulta. El historial
#: guardado ya se recorta a ``aide_history.MAX_TURNS`` y ``MAX_CHARS`` por turno,
#: pero la página acumula todos los turnos de la sesión: sin tope, 300 turnos
#: metían 913 KB (~228 000 tokens) en el prompt y ningún proveedor podía
#: atender la petición. Los turnos son contiguos: se conservan los más recientes.
MAX_HISTORY_TURNS = 20
MAX_HISTORY_CHARS = 24000


def trim_history(history: Optional[Sequence[Turn]] = None) -> list:
    """Turnos recientes que caben en el presupuesto de una consulta.

    El turno más nuevo se conserva siempre, aunque venga solo: es el que
    responde a la pregunta que se está enviando. Se añaden los anteriores
    mientras quepan, sin partir la conversación por el medio.
    """
    turns: list = []
    for item in history or ():
        try:
            question, reply = item
        except (TypeError, ValueError):
            continue
        turns.append((str(question), str(reply)))

    kept: list = []
    used = 0
    for question, reply in reversed(turns[-MAX_HISTORY_TURNS:]):
        cost = len(question) + len(reply)
        if kept and used + cost > MAX_HISTORY_CHARS:
            break
        kept.append((question, reply))
        used += cost
    kept.reverse()
    return kept


def build_history_block(history: Optional[Sequence[Turn]] = None) -> str:
    """Convierte la conversación previa en texto para los proveedores sin roles.

    Copilot recibe un único prompt, así que los turnos se aplanan igual que el
    contexto y pasan por el mismo saneado.
    """
    if not history:
        return ""
    lines = ["Conversación anterior (más antigua primero):"]
    for question, reply in trim_history(history):
        lines.append(f"Usuario: {sanitize(question)}")
        lines.append(f"AIDE: {sanitize(reply)}")
    return "\n".join(lines)


def build_messages(
    message: str,
    files: Optional[Dict[str, str]] = None,
    app_version: str = "",
    history: Optional[Sequence[Turn]] = None,
) -> list:
    """Mensajes con roles para un endpoint compatible con OpenAI."""
    system = "\n\n".join(
        block
        for block in (build_system_prompt(app_version), build_context_block(files))
        if block
    )
    messages = [{"role": "system", "content": system}]
    for question, reply in trim_history(history):
        messages.append({"role": "user", "content": sanitize(question)})
        messages.append({"role": "assistant", "content": sanitize(reply)})
    messages.append({"role": "user", "content": message})
    return messages


def compose_prompt(
    message: str,
    files: Optional[Dict[str, str]] = None,
    app_version: str = "",
    history: Optional[Sequence[Turn]] = None,
) -> str:
    blocks = [
        build_system_prompt(app_version),
        build_context_block(files),
        build_history_block(history),
        message,
    ]
    return "\n\n".join(block for block in blocks if block)


def ask(
    message: str,
    *,
    files: Optional[Dict[str, str]] = None,
    app_version: str = "",
    settings: Optional[Dict[str, object]] = None,
    history: Optional[Sequence[Turn]] = None,
    timeout: float = 120.0,
) -> Answer:
    """Envía la consulta al proveedor configurado y devuelve su respuesta."""
    settings = settings or get_settings()
    provider = str(settings.get("provider") or "copilot")
    state = availability(settings)
    if not state.ok:
        return Answer(False, error=state.reason, provider=provider)

    if provider == "openai":
        messages = build_messages(message, files, app_version, history)
        return _ask_openai(message, settings, timeout=timeout, messages=messages)
    prompt = compose_prompt(message, files, app_version, history)
    return _ask_copilot(prompt, settings, timeout=timeout)


def _ask_openai(
    prompt: str,
    settings: Dict[str, object],
    *,
    timeout: float,
    messages: Optional[list] = None,
) -> Answer:
    endpoint = str(settings.get("endpoint") or "").rstrip("/")
    if not endpoint.endswith("/chat/completions"):
        endpoint = f"{endpoint}/chat/completions"
    model = str(settings.get("model") or DEFAULT_MODEL)
    payload = json.dumps(
        {
            "model": model,
            "messages": messages or [{"role": "user", "content": prompt}],
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        endpoint,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {settings.get('api_key')}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:300]
        return Answer(
            False,
            error=f"HTTP {exc.code}: {detail}",
            provider="openai",
            model=model,
            error_key=_error_key(exc),
            error_params={"error": _short_error(exc)},
        )
    except Exception as exc:
        return Answer(
            False,
            error=str(exc),
            provider="openai",
            model=model,
            error_key=_error_key(exc),
            error_params={"error": _short_error(exc)},
        )

    try:
        text = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        return Answer(
            False, error="Respuesta inesperada del endpoint", provider="openai", model=model
        )
    return Answer(True, text=str(text), provider="openai", model=model, raw=data)


#: Valores que acepta ``mode`` en el SDK de Copilot. El SDK rechaza cualquier
#: otro con «mode must be 'coding-agent' or 'empty'» (issue #69).
COPILOT_MODES = ("coding-agent", "empty")


def _new_copilot_client(client_class):
    """Crea el cliente del SDK respetando las firmas publicadas.

    Algunas versiones no declaran ``mode`` y otras lo exigen con uno de los dos
    valores válidos. Se intenta primero la firma sin argumentos y, si el SDK
    pide ``mode``, se prueban los modos aceptados en orden.
    """
    try:
        return client_class()
    except (TypeError, ValueError) as exc:
        if "mode" not in str(exc):
            raise
    last_error = None
    for mode in COPILOT_MODES:
        try:
            return client_class(mode=mode)
        except (TypeError, ValueError) as exc:
            last_error = exc
    raise last_error


class ModelUnavailableError(RuntimeError):
    """Ningún modelo del SDK pudo abrir sesión (issue #77)."""

    def __init__(self, model: str, available: Sequence[str] = ()):
        self.model = model
        self.available = tuple(available)
        super().__init__(f'Model "{model}" is not available')


def _model_name(entry: object) -> str:
    """Extrae el identificador de un modelo listado por el SDK."""
    if isinstance(entry, str):
        return entry.strip()
    if isinstance(entry, dict):
        for key in ("id", "name", "model"):
            value = entry.get(key)
            if value:
                return str(value).strip()
        return ""
    for attr in ("id", "name", "model"):
        value = getattr(entry, attr, "")
        if value:
            return str(value).strip()
    return ""


async def _available_models(client) -> list:
    """Lista los modelos que el SDK ofrece; vacío si no puede saberlo."""
    lister = getattr(client, "list_models", None)
    if not callable(lister):
        return []
    try:
        result = lister()
        if hasattr(result, "__await__"):
            result = await result
        if isinstance(result, dict):
            result = result.get("models") or result.get("data") or ()
    except Exception:
        return []
    names = []
    try:
        entries = list(result or ())
    except TypeError:
        return []
    for entry in entries:
        name = _model_name(entry)
        if name and name not in names:
            names.append(name)
    return names


def _is_model_unavailable(exc: BaseException) -> bool:
    text = str(exc).lower()
    return "model" in text and any(
        marker in text
        for marker in ("not available", "unavailable", "not found", "not supported")
    )


def _short_error(exc: BaseException) -> str:
    """Última línea del error, sin el traceback que adjunta el SDK.

    El SDK de Copilot devuelve el traceback entero dentro del mensaje y la
    interfaz lo mostraba tal cual (issue #81).
    """
    lines = [line.strip() for line in str(exc).splitlines() if line.strip()]
    return lines[-1] if lines else exc.__class__.__name__


def _is_routing_failure(exc: BaseException) -> bool:
    """El servicio de routing no pudo elegir modelo (issues #79 y #80)."""
    text = str(exc).lower()
    return "routing service" in text or "couldn't pick a model" in text


_AUTH_MARKERS = (
    "unauthorized",
    "unauthenticated",
    "authentication",
    "invalid token",
    "token expired",
    "session expired",
    "not logged in",
    "login required",
    "bad credentials",
    "401",
)
_PLAN_MARKERS = (
    "quota",
    "rate limit",
    "rate-limit",
    "too many requests",
    "insufficient",
    "billing",
    "subscription",
    "payment required",
    "upgrade",
    "429",
)
_CONNECTION_MARKERS = (
    "connection",
    "connect",
    "network",
    "timed out",
    "timeout",
    "dns",
    "unreachable",
    "refused",
    "getaddrinfo",
    "ssl",
    "certificate",
    "temporary failure",
    "offline",
    "socket",
    "service unavailable",
    "502",
    "503",
    "504",
)


def _status_code(exc: BaseException) -> Optional[int]:
    for attr in ("code", "status", "status_code"):
        value = getattr(exc, attr, None)
        if isinstance(value, int):
            return value
    return None


def classify_error(exc: BaseException) -> str:
    """Traduce el fallo a una categoría accionable (issue #85, R-9e4b1d72).

    Devuelve ``auth``, ``plan``, ``connection`` o ``unknown`` para que la
    interfaz explique si hay que iniciar sesión, revisar la suscripción o la
    red, en vez de mostrar un error genérico. La disponibilidad del modelo se
    trata aparte con ``ModelUnavailableError``.
    """
    if isinstance(exc, (TimeoutError, asyncio.TimeoutError)):
        # ``TimeoutError`` no lleva texto: sin esta comprobación el usuario
        # veía «TimeoutError» en vez del aviso de conexión (issue #88).
        return "connection"
    status = _status_code(exc)
    text = str(exc).lower()
    if status == 401:
        return "auth"
    if status == 429:
        return "plan"
    if status == 403:
        if any(marker in text for marker in _PLAN_MARKERS):
            return "plan"
        return "auth"
    if status is not None and status >= 500:
        return "connection"
    if any(marker in text for marker in _AUTH_MARKERS):
        return "auth"
    if any(marker in text for marker in _PLAN_MARKERS):
        return "plan"
    if any(marker in text for marker in _CONNECTION_MARKERS):
        return "connection"
    return "unknown"


def _error_key(exc: BaseException) -> str:
    """Clave i18n para el fallo, o cadena vacía si no hay una mejor que el crudo."""
    category = classify_error(exc)
    return "" if category == "unknown" else f"aide.error_{category}"


def _candidate_models(available: Sequence[str], requested: str) -> Tuple[list, list]:
    """Modelos a probar, en orden, sin enrutadores.

    Si el SDK lista modelos, el configurado sólo se prueba cuando está en la
    lista; si no la ofrece, se prueban los de respaldo. El SDK puede aceptar
    la sesión y rechazar el modelo al enviar (issue #81), así que la lista
    sirve para ambos intentos.
    """
    concrete = [name for name in available if not _is_routing_model(name)]
    candidates: list = []
    if (not concrete or requested in concrete) and not _is_routing_model(requested):
        candidates.append(requested)
    candidates.extend(name for name in concrete if name not in candidates)
    candidates.extend(name for name in FALLBACK_MODELS if name not in candidates)
    # No repetir un modelo que el servicio ya rechazó mientras quede otro.
    if _rejected_models:
        fresh = [name for name in candidates if name not in _rejected_models]
        if fresh:
            candidates = fresh
    return candidates, concrete


async def _stop_client(client, timeout: float = 5.0) -> None:
    """Cierra el cliente acotando la espera y sin tapar el resultado.

    Si el arranque agotó su tiempo, ``stop()`` puede colgarse igual; un cierre
    fallido no debe convertir una respuesta válida en un error (issue #88).
    """
    try:
        await asyncio.wait_for(client.stop(), timeout=timeout)
    except Exception:
        pass


def _budget(deadline: float) -> float:
    """Segundos que quedan del presupuesto del envío.

    ``timeout`` acota cada espera por separado, así que la suma podía
    multiplicarlo: arranque + catálogo + una sesión y un envío por cada modelo
    candidato. Con un servicio que responde justo antes del límite, AIDE se
    quedaba «Pensando…» hasta diez veces el tiempo configurado (issue #88).
    """
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise asyncio.TimeoutError("el envío agotó su tiempo límite")
    return remaining


def _catalog_timeout(deadline: float, timeout: float) -> float:
    """Espera del catálogo: corta y sin comerse el presupuesto de la respuesta.

    El catálogo es opcional, así que se le deja como mucho ``CATALOG_TIMEOUT``
    y nunca más de la mitad del presupuesto: un catálogo colgado no debe dejar
    el envío sin tiempo para responder.
    """
    try:
        available = _budget(deadline)
    except asyncio.TimeoutError:
        return 0.0
    return max(0.0, min(CATALOG_TIMEOUT_SECONDS, available - float(timeout) / 2))


async def _send_with_copilot(
    client, requested: str, prompt: str, deadline: float, timeout: float
):
    """Abre sesión y envía el mensaje, cambiando de modelo si hace falta.

    La disponibilidad del modelo puede rechazarse al crear la sesión o al
    enviar el mensaje; se reintenta con el siguiente candidato en ambos casos.
    Todos los pasos comparten un único presupuesto (``deadline``).
    """
    try:
        available = await asyncio.wait_for(
            _available_models(client), timeout=_catalog_timeout(deadline, timeout)
        )
    except asyncio.TimeoutError:
        # El catálogo es opcional: si no responde se sigue con el modelo pedido
        # en vez de dejar la espera sin fin (issue #88).
        available = []
    candidates, concrete = _candidate_models(available, requested)

    last_error: Optional[BaseException] = None
    for model in candidates:
        remaining = _budget(deadline)
        try:
            session = await asyncio.wait_for(
                client.create_session(model=model), timeout=remaining
            )
        except Exception as exc:
            if _is_routing_failure(exc) or not _is_model_unavailable(exc):
                raise
            _rejected_models.add(model)
            last_error = exc
            continue
        remaining = _budget(deadline)
        try:
            response = await asyncio.wait_for(
                session.send_and_wait(prompt), timeout=remaining
            )
        except Exception as exc:
            # El routing no se arregla cambiando de modelo: se explica.
            if _is_routing_failure(exc) or not _is_model_unavailable(exc):
                raise
            _rejected_models.add(model)
            last_error = exc
            continue
        _rejected_models.discard(model)
        data = getattr(response, "data", None)
        return str(getattr(data, "content", "") or ""), model
    raise ModelUnavailableError(requested, concrete) from last_error


def _ask_copilot(
    prompt: str, settings: Dict[str, object], *, timeout: float
) -> Answer:
    """Ejecuta el SDK oficial. Devuelve un error accionable si falla."""
    requested = normalize_model(settings.get("model"))
    try:
        from copilot import CopilotClient
    except Exception as exc:
        return Answer(False, error=str(exc), provider="copilot", model=requested)

    async def _run() -> tuple:
        client = _new_copilot_client(CopilotClient)
        # Un solo presupuesto para todo el envío: cada paso por separado podía
        # sumar el ``timeout`` completo y la espera visible se multiplicaba.
        deadline = time.monotonic() + float(timeout)
        try:
            await asyncio.wait_for(client.start(), timeout=_budget(deadline))
            return await _send_with_copilot(
                client, requested, prompt, deadline, float(timeout)
            )
        finally:
            # También cuando el arranque agota su tiempo: el cliente pudo
            # quedar vivo y su proceso no debe sobrevivir a la consulta.
            await _stop_client(client)

    try:
        text, model = asyncio.run(_run())
    except ModelUnavailableError as exc:
        params = {"model": exc.model}
        key = "aide.model_unavailable_hint"
        if exc.available:
            key = "aide.model_unavailable"
            params["models"] = ", ".join(exc.available)
        return Answer(
            False,
            error=_short_error(exc),
            provider="copilot",
            model=exc.model,
            error_key=key,
            error_params=params,
        )
    except Exception as exc:
        # El routing puede fallar incluso con un modelo concreto; se explica
        # en lugar de volcar el traceback del SDK (issues #79 y #80).
        if _is_routing_failure(exc):
            return Answer(
                False,
                error=_short_error(exc),
                provider="copilot",
                model=requested,
                error_key="aide.model_routing",
            )
        return Answer(
            False,
            error=_short_error(exc),
            provider="copilot",
            model=requested,
            error_key=_error_key(exc),
            error_params={"error": _short_error(exc)},
        )
    if not text:
        return Answer(
            False, error="Copilot devolvió una respuesta vacía", provider="copilot", model=model
        )
    return Answer(True, text=text, provider="copilot", model=model)


#: Sufijos que se adjuntan como contexto del proyecto.
CONTEXT_SUFFIXES = frozenset(
    {".py", ".json", ".xml", ".yaml", ".yml", ".md", ".txt", ".qss", ".js"}
)

#: Directorios generados o de terceros que nunca son contexto útil. Antes se
#: recorrían enteros: ``__pycache__`` copaba las doce plazas y el asistente
#: recibía bytecode en vez del código del proyecto (issue #88).
CONTEXT_SKIP_DIRS = frozenset(
    {
        "__pycache__",
        "build",
        "dist",
        "node_modules",
        "site-packages",
        "pm-sandbox",
        "venv",
        "env",
        "target",
        "htmlcov",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
        ".tox",
    }
)


def collect_project_context(
    root, max_files: int = 12, max_chars: int = 4000, max_entries: int = 5000
) -> Dict[str, str]:
    """Lee los ficheros de texto de un proyecto para adjuntarlos.

    Sólo se llama cuando el usuario marca la casilla: es una lectura explícita.
    Se omiten binarios, ficheros ocultos, directorios generados y todo lo que
    supere los límites.

    El recorrido es en anchura y se detiene al reunir ``max_files`` ficheros,
    así que los del proyecto se adjuntan antes que los de subcarpetas y un
    árbol enorme no retrasa el envío. ``max_entries`` acota el peor caso
    (miles de ficheros no válidos en una sola carpeta). Antes se materializaba
    ``sorted(root.rglob("*"))``: recorría el árbol completo aunque sólo se
    necesitaran doce ficheros y en Windows con antivirus congelaba el envío
    (issue #88).
    """
    from collections import deque
    from pathlib import Path

    try:
        root = Path(root)
    except (TypeError, ValueError):
        return {}
    # Desde Python 3.13 ``is_dir()`` propaga ``PermissionError`` si la carpeta
    # padre no es legible (proyecto borrado, unidad de red caída). Sin este
    # envoltorio la excepción mataba el hilo ``pm-aide`` y la interfaz se
    # quedaba «pensando» sin recibir nunca la respuesta (issue #88).
    if not path_is_dir(root):
        return {}
    context: Dict[str, str] = {}
    pending = deque([root])
    scanned = 0
    while pending and len(context) < max_files and scanned < max_entries:
        directory = pending.popleft()
        try:
            entries = sorted(directory.iterdir(), key=lambda item: item.name)
        except OSError:
            continue
        for entry in entries:
            if len(context) >= max_files or scanned >= max_entries:
                break
            scanned += 1
            name = entry.name
            if name.startswith("."):
                continue
            try:
                if entry.is_dir():
                    # No se siguen enlaces simbólicos: un enlace cíclico
                    # haría que el recorrido no terminase.
                    if entry.is_symlink():
                        continue
                    if name.lower() in CONTEXT_SKIP_DIRS or name.lower().endswith(
                        ".egg-info"
                    ):
                        continue
                    pending.append(entry)
                    continue
                if entry.suffix.lower() not in CONTEXT_SUFFIXES:
                    continue
                # Un FIFO, un socket o un dispositivo con sufijo de texto
                # bloquearía la lectura para siempre; sólo se leen ficheros
                # regulares (un enlace a uno normal sí cuenta).
                if not entry.is_file():
                    continue
                # Los ficheros enormes se descartan enteros para no leerlos en
                # memoria; los medianos se recortan a ``max_chars``.
                if entry.stat().st_size > max(200_000, max_chars * 50):
                    continue
                context[str(entry.relative_to(root))] = read_text_tolerant(entry)[
                    :max_chars
                ]
            except OSError:
                continue
    return context


def _list_copilot_models(timeout: float = 20.0) -> list:
    """Modelos que Copilot ofrece a esta cuenta; vacío si no puede saberlo.

    Se ejecuta fuera del hilo de la interfaz: el SDK arranca un proceso y la
    consulta puede tardar (issue #85).
    """
    try:
        from copilot import CopilotClient
    except Exception:
        return []

    async def _run() -> list:
        client = _new_copilot_client(CopilotClient)
        await asyncio.wait_for(client.start(), timeout=timeout)
        try:
            return await asyncio.wait_for(_available_models(client), timeout=timeout)
        finally:
            await _stop_client(client)

    try:
        models = asyncio.run(_run())
    except Exception:
        return []
    return [name for name in models if name not in _rejected_models]


def models_async(on_done: Callable[[list], None], *, timeout: float = 20.0) -> None:
    """Consulta el catálogo de Copilot en un hilo y entrega la lista a *on_done*."""
    def _worker() -> None:
        try:
            on_done(_list_copilot_models(timeout=timeout))
        except Exception:
            pass

    try:
        threading.Thread(target=_worker, name="pm-aide-models", daemon=True).start()
    except Exception:
        # El catálogo es opcional: sin hilo se queda el modelo configurado.
        pass


def ask_async(
    message: str,
    on_done: Callable[[Answer], None],
    *,
    files: Optional[Dict[str, str]] = None,
    context_root: str = "",
    app_version: str = "",
    history: Optional[Sequence[Turn]] = None,
    cancel_event: object = None,
) -> None:
    """Lanza ``ask`` en un hilo daemon y entrega el resultado en *on_done*.

    El contexto del proyecto se recolecta dentro del hilo: recorrer el árbol de
    ficheros en el hilo de la GUI congelaba la ventana al enviar (issues #79 y
    #80). ``context_root`` sólo se usa cuando no llega ``files`` ya resuelto.
    """
    def _worker() -> None:
        # Ningún fallo debe dejar la espera sin respuesta: la interfaz mantiene
        # el botón en «Cancelar» y el aviso «pensando» hasta que llega el
        # ``Answer``. Antes, una excepción inesperada mataba el hilo en
        # silencio y AIDE parecía congelado (issue #88).
        try:
            selected = files
            if selected is None and context_root:
                selected = collect_project_context(context_root)
            answer = ask(
                message,
                files=selected,
                app_version=app_version,
                history=history,
            )
            if cancel_event is not None and getattr(cancel_event, "is_set", lambda: False)():
                answer = Answer(False, error="cancelled", provider="copilot", error_key="cancelled")
        except Exception as exc:
            short = _short_error(exc)
            answer = Answer(
                False,
                error=short,
                provider="copilot",
                error_key=_error_key(exc),
                error_params={"error": short},
            )
        try:
            on_done(answer)
        except Exception:
            pass

    try:
        threading.Thread(target=_worker, name="pm-aide", daemon=True).start()
    except Exception as exc:
        # Sin hilo no hay respuesta: la página se quedaría en «Pensando…».
        # Un equipo con poca memoria puede fallar al crear el hilo.
        short = _short_error(exc)
        answer = Answer(
            False,
            error=short,
            provider="copilot",
            error_key=_error_key(exc),
            error_params={"error": short},
        )
        try:
            on_done(answer)
        except Exception:
            pass
