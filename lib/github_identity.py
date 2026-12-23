"""Identidad de GitHub para firmar paquetes con el usuario autenticado.

Guarda un *token* personal (nunca en claro en los registros) y la información
pública del perfil. Con el token consulta la API de GitHub para obtener el
``login``, el nombre visible y el avatar; esos datos alimentan la firma de los
paquetes (nombre de usuario como firmante) y el panel lateral del IDE.

La red se usa sólo cuando se llama a ``fetch_profile``; el resto del módulo es
puro y verificable sin conexión.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from lib.pm_data import get_pm_data
from lib import session_cache

GITHUB_API = "https://api.github.com"
_USER_AGENT = "PackageMaker-GitHubIdentity"
TOKEN_KEY = "github_token"
LOGIN_KEY = "github_login"
NAME_KEY = "github_name"
AVATAR_KEY = "github_avatar_url"
EMAIL_KEY = "github_email"
EXTRAS_KEY = "github_extras"

# Al copiar el token desde la web de GitHub se cuelan caracteres invisibles
# (espacio duro U+00A0, ancho cero U+200B/U+200C/U+200D, BOM U+FEFF). ``str.strip``
# no los elimina y la API responde 401 como si el token fuera inválido, o el
# cliente HTTP lanza UnicodeEncodeError al construir la cabecera.
_INVISIBLE_CHARS = dict.fromkeys(
    [0x00A0, 0x200B, 0x200C, 0x200D, 0x2060, 0xFEFF, *range(0x2000, 0x200B)]
)


def sanitize_token(token: str) -> str:
    """Limpia el token de espacios y caracteres invisibles pegados por accidente."""
    return (token or "").translate(_INVISIBLE_CHARS).strip()


class GitHubIdentityError(RuntimeError):
    """Error al resolver o validar la identidad de GitHub.

    ``invalid_token`` sólo es ``True`` cuando GitHub rechazó el token (401 o una
    cabecera imposible). El resto de fallos —límite de peticiones, servicio
    caído, portal cautivo— no demuestran que la credencial sea mala, así que los
    llamantes no deben borrar la sesión cacheada.
    """

    def __init__(self, message: str, *, invalid_token: bool = False) -> None:
        super().__init__(message)
        self.invalid_token = invalid_token


class GitHubOfflineError(GitHubIdentityError):
    """No se pudo contactar con GitHub (red no disponible).

    Se distingue del error de credencial inválida para no borrar una sesión
    válida cuando lo único que falta es conexión: el arranque debe entrar con el
    perfil cacheado en vez de mostrar la muralla de login.
    """


class GitHubTransientError(GitHubIdentityError):
    """GitHub no pudo atender la petición por un motivo temporal.

    Cubre el límite de peticiones (403/429), los errores 5xx y una respuesta que
    no es JSON (portal cautivo). La sesión sigue siendo válida y se conserva.
    """


@dataclass
class GitHubProfile:
    login: str = ""
    name: str = ""
    avatar_url: str = ""
    email: str = ""
    html_url: str = ""
    authenticated: bool = False
    extras: Dict[str, Any] = field(default_factory=dict)

    def display_name(self) -> str:
        return self.name or self.login or "Invitado"

    def signer_name(self) -> str:
        """Firmante que se incrusta en los paquetes: login de GitHub o vacío."""
        return self.login

    def signing_key(self) -> bytes:
        """Clave de firma derivada del login.

        No usa el token (secreto); sólo el ``login`` público, de modo que la
        firma sea verificable y no dependa de un credencial vivo.
        """
        return f"Influent.github.{self.login}".encode("utf-8") if self.login else b""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _store():
    return get_pm_data()


def save_token(token: str) -> None:
    store = _store()
    token = sanitize_token(token)
    if token:
        store.set_user(TOKEN_KEY, token)
    else:
        store.remove_user(TOKEN_KEY)
    store.save()


def load_token() -> str:
    token = sanitize_token(str(_store().get_user(TOKEN_KEY, "") or ""))
    if token:
        return token
    # ``pm.data`` puede no tener el token (lectura fallida o clave ausente): la
    # caché cifrada lo recupera para no volver a mostrar la muralla de login.
    cached = session_cache.load_session()
    return sanitize_token(cached[0]) if cached else ""


def persist_session(token: str, profile: "GitHubProfile") -> None:
    """Guarda token + perfil en pm.data y en la caché cifrada (una sola vez)."""
    save_token(token)
    if profile is not None:
        save_profile(profile)
        session_cache.save_session(sanitize_token(token), profile.to_dict())


def restore_cached_session() -> Optional["GitHubProfile"]:
    """Repuebla pm.data desde la caché cifrada si falta la sesión.

    Devuelve el perfil restaurado, o ``None`` si no hay caché utilizable.
    """
    store = _store()
    token = sanitize_token(str(store.get_user(TOKEN_KEY, "") or ""))
    login = str(store.get_user(LOGIN_KEY, "") or "")
    if token and login:
        # ``pm.data`` ya tiene la sesión: descifrar la caché y reescribir el
        # archivo era trabajo repetido en cada arranque (fase «compuerta»).
        return load_profile()
    cached = session_cache.load_session()
    if not cached:
        return None
    cached_token, profile_dict = cached
    changed = False
    if not token:
        store.set_user(TOKEN_KEY, sanitize_token(cached_token))
        changed = True
    for key, value in (
        (LOGIN_KEY, profile_dict.get("login", "")),
        (NAME_KEY, profile_dict.get("name", "")),
        (AVATAR_KEY, profile_dict.get("avatar_url", "")),
        (EMAIL_KEY, profile_dict.get("email", "")),
    ):
        if value and not store.get_user(key, ""):
            store.set_user(key, value)
            changed = True
    if changed:
        store.save()
    return load_profile()


def clear_identity() -> None:
    store = _store()
    for key in (TOKEN_KEY, LOGIN_KEY, NAME_KEY, AVATAR_KEY, EMAIL_KEY, EXTRAS_KEY):
        store.remove_user(key)
    store.save()
    session_cache.clear_session()


def save_profile(profile: GitHubProfile) -> None:
    store = _store()
    store.set_user(LOGIN_KEY, profile.login)
    store.set_user(NAME_KEY, profile.name)
    store.set_user(AVATAR_KEY, profile.avatar_url)
    store.set_user(EMAIL_KEY, profile.email)
    store.set_user(EXTRAS_KEY, dict(profile.extras))
    store.save()


def load_profile() -> GitHubProfile:
    store = _store()
    extras = store.get_user(EXTRAS_KEY, {})
    return GitHubProfile(
        login=str(store.get_user(LOGIN_KEY, "") or ""),
        name=str(store.get_user(NAME_KEY, "") or ""),
        avatar_url=str(store.get_user(AVATAR_KEY, "") or ""),
        email=str(store.get_user(EMAIL_KEY, "") or ""),
        authenticated=bool(store.get_user(TOKEN_KEY, "")),
        extras=dict(extras) if isinstance(extras, dict) else {},
    )


def has_cached_session() -> bool:
    """Sesión restaurable sin red: hay token y un ``login`` de perfil conocido.

    Es lo que permite entrar directamente al IDE en el arranque cuando ya se
    inició sesión antes, sin volver a mostrar la muralla de login. El ``login``
    puede estar en ``pm.data`` o en la caché cifrada.
    """
    if not load_token():
        return False
    if load_profile().login:
        return True
    cached = session_cache.load_session()
    return bool(cached and cached[1].get("login"))


def _request(url: str, token: str = "", *, timeout: float = 10.0) -> Any:
    headers = {"User-Agent": _USER_AGENT, "Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read()
    except urllib.error.HTTPError as exc:
        if exc.code == 401:
            raise GitHubIdentityError(
                "Token de GitHub inválido o caducado", invalid_token=True
            ) from exc
        if exc.code in (403, 429):
            raise GitHubTransientError(
                "GitHub no atendió la petición (límite alcanzado o servicio "
                "ocupado); la sesión guardada se conserva"
            ) from exc
        if exc.code == 404:
            raise GitHubIdentityError("Recurso de GitHub no encontrado") from exc
        if 500 <= exc.code < 600:
            raise GitHubTransientError(
                f"GitHub no está disponible ({exc.code}); la sesión guardada se conserva"
            ) from exc
        raise GitHubIdentityError(f"GitHub respondió {exc.code}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise GitHubOfflineError("Sin conexión con GitHub") from exc
    except ValueError as exc:
        # ``http.client`` lanza ValueError/UnicodeEncodeError si la cabecera
        # lleva caracteres no ASCII (p. ej. un token pegado con un espacio duro).
        raise GitHubIdentityError(
            "El token contiene caracteres no válidos; vuelve a copiarlo sin espacios",
            invalid_token=True,
        ) from exc
    try:
        return json.loads(raw.decode("utf-8"))
    except ValueError as exc:
        # Un portal cautivo o un proxy devuelve HTML con código 200.
        raise GitHubTransientError(
            "GitHub devolvió una respuesta que no es JSON"
        ) from exc


def _profile_from_payload(payload: Dict[str, Any], *, authenticated: bool) -> GitHubProfile:
    if not isinstance(payload, dict):
        raise GitHubIdentityError("GitHub devolvió una respuesta inesperada")
    return GitHubProfile(
        login=str(payload.get("login", "") or ""),
        name=str(payload.get("name", "") or ""),
        avatar_url=str(payload.get("avatar_url", "") or ""),
        email=str(payload.get("email", "") or ""),
        html_url=str(payload.get("html_url", "") or ""),
        authenticated=authenticated,
        extras={
            "public_repos": payload.get("public_repos", 0) or 0,
            "followers": payload.get("followers", 0) or 0,
            "following": payload.get("following", 0) or 0,
            "bio": str(payload.get("bio", "") or ""),
        },
    )


def fetch_profile(
    token: str = "", *, timeout: float = 10.0, persist: bool = True
) -> GitHubProfile:
    """Obtiene el perfil autenticado (``/user``) o público por ``login``.

    ``persist=False`` devuelve el perfil sin escribir en ``pm.data``: la
    validación de la sesión cacheada ocurre en un hilo y los ajustes se guardan
    después en el hilo de la interfaz (issue #57).
    """
    token = sanitize_token(token or load_token())
    if token:
        payload = _request(f"{GITHUB_API}/user", token, timeout=timeout)
        profile = _profile_from_payload(payload, authenticated=True)
        if persist:
            save_profile(profile)
        return profile

    login = load_profile().login
    if not login:
        raise GitHubIdentityError("No hay token ni login de GitHub configurado")
    payload = _request(f"{GITHUB_API}/users/{login}", timeout=timeout)
    profile = _profile_from_payload(payload, authenticated=False)
    if persist:
        save_profile(profile)
    return profile


def fetch_avatar(profile: GitHubProfile, *, timeout: float = 15.0) -> Optional[bytes]:
    """Descarga los bytes del avatar del perfil (para el panel lateral)."""
    if not profile.avatar_url:
        return None
    request = urllib.request.Request(profile.avatar_url, headers={"User-Agent": _USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read()
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError):
        return None


def fetch_repositories(
    login: str = "", token: str = "", *, limit: int = 12, timeout: float = 10.0
) -> List[Dict[str, Any]]:
    """Lista los repositorios del usuario, los actualizados más recientemente.

    Con token usa ``/user/repos`` (incluye los privados del propio usuario); sin
    token, ``/users/<login>/repos``. Sólo devuelve los campos que pinta el
    perfil, para no arrastrar la carga completa de la API a la interfaz.
    """
    token = sanitize_token(token or load_token())
    login = login or load_profile().login
    if token:
        url = f"{GITHUB_API}/user/repos?per_page={limit}&sort=updated"
    elif login:
        url = f"{GITHUB_API}/users/{login}/repos?per_page={limit}&sort=updated"
    else:
        raise GitHubIdentityError("No hay token ni login de GitHub configurado")

    payload = _request(url, token, timeout=timeout)
    if not isinstance(payload, list):
        raise GitHubIdentityError("GitHub devolvió una respuesta inesperada")
    repositories: List[Dict[str, Any]] = []
    for item in payload:
        if not isinstance(item, dict):
            continue
        repositories.append(
            {
                "name": str(item.get("name", "") or ""),
                "description": str(item.get("description", "") or ""),
                "html_url": str(item.get("html_url", "") or ""),
                "language": str(item.get("language", "") or ""),
                "private": bool(item.get("private", False)),
                "updated_at": str(item.get("updated_at", "") or ""),
            }
        )
    return repositories


def signer_from_store() -> str:
    """Nombre de firmante guardado, o cadena vacía si no hay sesión."""
    return str(_store().get_user(LOGIN_KEY, "") or "")


def _avatar_cache_path(login: str) -> Path:
    return _avatar_cache_dir() / f"{login}.img"


def _avatar_cache_dir() -> Path:
    from lib.pm_data import _data_dir

    directory = _data_dir() / "avatars"
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def cache_avatar(login: str, data: bytes) -> Optional[Path]:
    """Guarda el avatar en caché local para no volver a descargarlo."""
    if not login or not data:
        return None
    try:
        path = _avatar_cache_path(login)
        path.write_bytes(data)
        return path
    except OSError:
        # ``data`` puede ser de solo lectura: el avatar es opcional.
        return None


def load_cached_avatar(login: str) -> Optional[bytes]:
    """Devuelve los bytes del avatar en caché, o ``None`` si no existe."""
    if not login:
        return None
    try:
        path = _avatar_cache_path(login)
        return path.read_bytes() if path.is_file() else None
    except OSError:
        return None


def apply_signer(metadata: Dict[str, Any]) -> Dict[str, Any]:
    """Inyecta el firmante de GitHub en los metadatos si hay sesión.

    Respeta un ``signer`` explícito en los metadatos; sólo rellena el hueco.
    """
    signer = signer_from_store()
    if signer and not metadata.get("signer"):
        metadata = dict(metadata)
        metadata["signer"] = signer
    return metadata
