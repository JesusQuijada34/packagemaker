# -*- coding: utf-8 -*-
"""Operaciones de ficheros robustas frente a bloqueos del sistema operativo.

En Windows los procesos hijos (Nuitka, PyInstaller) mantienen descriptores
abiertos sobre los binarios recién creados. El hilo de compilación intentaba
mover o borrar esos directorios inmediatamente y recibía ``WinError 32``
("El proceso no tiene acceso al archivo porque está siendo utilizado por otro
proceso"). Aquí se reintenta con una espera creciente hasta que el bloqueo
desaparece, en lugar de fallar o silenciar el error con ``ignore_errors``.
"""
from __future__ import annotations

import errno
import json
import os
import secrets
import shutil
import stat
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Optional, Union

PathLike = Union[str, os.PathLike]

# Códigos que indican un fichero en uso (Windows ``WinError 32``/33 y los
# equivalentes POSIX ``EBUSY``/``ETXTBSY``). Sólo estos se reintentan: un
# ``ENOENT`` o un permiso denegado real no mejora esperando.
_BUSY_ERRNOS = {errno.EBUSY, errno.ETXTBSY, errno.EACCES, errno.EPERM}
_BUSY_WINERRORS = {5, 32, 33}


def path_exists(path: PathLike) -> bool:
    """``True`` si *path* existe; un error de permiso cuenta como "no existe".

    Desde Python 3.13 ``Path.exists()`` propaga ``PermissionError`` cuando el
    directorio padre no es accesible, así que las comprobaciones de rutas que
    vienen del usuario (CLI, carpetas de proyectos) necesitan este envoltorio
    para no terminar en un traceback.
    """
    try:
        return Path(path).exists()
    except OSError:
        return False


def path_is_file(path: PathLike) -> bool:
    """``Path.is_file()`` sin lanzar ante un error de permiso."""
    try:
        return Path(path).is_file()
    except OSError:
        return False


def path_is_dir(path: PathLike) -> bool:
    """``Path.is_dir()`` sin lanzar ante un error de permiso."""
    try:
        return Path(path).is_dir()
    except OSError:
        return False


def expand_user_path(path: Optional[PathLike]) -> str:
    """Expande ``~``/``~usuario`` en una ruta escrita por el usuario.

    Sin esto una carpeta de proyectos tecleada como ``~/proyectos`` se guardaba
    literal y ``os.makedirs`` creaba un directorio llamado ``~`` dentro del
    directorio de trabajo. Se recorta el espacio en blanco que rodea el valor y
    una ruta vacía se devuelve como cadena vacía.
    """
    text = str(path or "").strip()
    if not text:
        return ""
    return os.path.expanduser(text)


def list_directory(path: PathLike) -> list[Path]:
    """Hijos ordenados de *path*; ``[]`` si no es un directorio legible."""
    try:
        return sorted(Path(path).iterdir())
    except OSError:
        return []


def require_regular_file(path: PathLike) -> None:
    """Lanza ``OSError`` si *path* existe pero no es un archivo regular.

    ``open()`` sobre un FIFO sin escritor espera a que alguien abra el otro
    extremo, así que un lector de archivos del usuario se quedaba esperando
    para siempre cuando la ruta era un FIFO, un socket o un dispositivo. Se
    consulta el tipo con ``os.stat`` antes de abrir; ``os.stat`` sigue los
    enlaces simbólicos, así que un enlace a un archivo regular sigue siendo
    válido. Una ruta ausente o sin permiso se deja pasar para que ``open()``
    informe del motivo exacto.
    """
    try:
        mode = os.stat(path).st_mode
    except OSError:
        return
    if not stat.S_ISREG(mode):
        raise OSError(f"No es un archivo regular: {path}")


def read_text_tolerant(path: PathLike) -> str:
    """Texto de un archivo del usuario con la codificación que trae el contenido.

    Los archivos que el usuario puede abrir con un editor (``data/pm.data``, la
    cola de reportes, el historial de AIDE…) acaban guardados como «UTF-8 con
    BOM» o «Unicode» (UTF-16). Leerlos siempre como UTF-8 descartaba el
    contenido en silencio y el siguiente guardado lo sobrescribía con los
    valores por defecto. ``decode_requirements_bytes`` deduce la codificación
    por el BOM y por el patrón de NUL, con la del sistema como respaldo.

    Rechaza con ``OSError`` una ruta que existe pero no es un archivo regular
    (FIFO, socket, dispositivo) antes de abrirla, porque esa apertura bloquea.
    """
    from lib.requirement_lines import decode_requirements_bytes

    require_regular_file(path)
    return decode_requirements_bytes(Path(path).read_bytes())


def read_json_tolerant(path: PathLike) -> Any:
    """``json`` de un archivo del usuario, sea cual sea su codificación.

    Lanza ``OSError`` si no se puede leer y ``ValueError`` si el contenido no es
    JSON; el llamador decide si un archivo ilegible se ignora.
    """
    return json.loads(read_text_tolerant(path))


def read_xml_tolerant(path: PathLike) -> ET.Element:
    """Raíz de un XML escrito por el usuario, sea cual sea su codificación.

    ``ET.parse`` resuelve la codificación por los bytes, así que un
    ``details.xml`` guardado por un editor como «Unicode» (UTF-16) conserva la
    declaración ``encoding="utf-8"`` de la plantilla y el analizador aborta con
    «encoding specified in the XML declaration is incorrect». Decodificarlo con
    ``read_text_tolerant`` y analizar el texto evita el desajuste.

    Lanza ``OSError`` si no se puede leer y ``ET.ParseError`` si el contenido no
    es XML; el llamador decide si un archivo ilegible se ignora.
    """
    return ET.fromstring(read_text_tolerant(path))


def is_file_lock_error(exc: BaseException) -> bool:
    """¿El error se debe a que otro proceso mantiene el fichero abierto?"""
    if not isinstance(exc, OSError):
        return False
    if getattr(exc, "winerror", None) in _BUSY_WINERRORS:
        return True
    return exc.errno in _BUSY_ERRNOS


def _retry(func, *args, attempts: int = 8, delay: float = 0.15, **kwargs):
    """Ejecuta ``func`` reintentando sólo ante bloqueos de fichero."""
    last_error: Optional[BaseException] = None
    wait = delay
    for attempt in range(attempts):
        try:
            return func(*args, **kwargs)
        except OSError as exc:
            if not is_file_lock_error(exc):
                raise
            last_error = exc
            if attempt == attempts - 1:
                break
            time.sleep(wait)
            wait = min(wait * 1.6, 1.0)
    raise last_error  # type: ignore[misc]


def _clear_readonly(func, path, _exc_info) -> None:
    """``onexc``/``onerror`` de ``rmtree``: quita el bit de sólo lectura y reintenta.

    En Windows los binarios copiados pueden quedar marcados como sólo lectura;
    sin este paso ``rmtree`` falla con ``PermissionError``. Si el reintento
    vuelve a fallar, el error se propaga: ``rmtree`` lo interpreta como un
    fallo real y ``_retry`` puede esperar a que se libere el fichero. Tragarse
    ese error hacía que ``remove_tree`` informara de un borrado que no ocurrió.
    """
    mode = os.stat(path).st_mode
    os.chmod(path, mode | stat.S_IWRITE)
    func(path)


def _tree_exists(path: Path) -> Optional[bool]:
    """``True``/``False``, o ``None`` si el sistema no deja comprobarlo."""
    try:
        os.lstat(path)
    except FileNotFoundError:
        return False
    except OSError:
        return None
    return True


def remove_tree(path: PathLike, *, attempts: int = 8, delay: float = 0.15) -> bool:
    """Borra un árbol de directorios esperando a que se liberen los ficheros.

    Devuelve ``True`` si el árbol ya no existe al terminar. No lanza: el
    llamador decide qué hacer con un directorio temporal que no se pudo borrar.
    """
    target = Path(path)
    exists = _tree_exists(target)
    if exists is None:
        return False
    if not exists:
        return True

    def _rm() -> None:
        # ``onexc`` existe desde Python 3.12; en versiones anteriores el
        # equivalente se llama ``onerror``.
        if sys.version_info >= (3, 12):
            shutil.rmtree(target, onexc=_clear_readonly)
        else:  # pragma: no cover - entorno antiguo
            shutil.rmtree(target, onerror=_clear_readonly)

    try:
        _retry(_rm, attempts=attempts, delay=delay)
    except OSError:
        return _tree_exists(target) is False
    # ``shutil.rmtree`` no lanza si el ``onexc`` consumió el fallo, así que el
    # éxito sólo se confirma comprobando que el árbol ya no está.
    return _tree_exists(target) is False


def copy_file(source: PathLike, destination: PathLike) -> Path:
    """Copia preservando metadatos y reintentando si el destino está bloqueado."""
    src, dst = Path(source), Path(destination)
    dst.parent.mkdir(parents=True, exist_ok=True)
    _retry(shutil.copy2, src, dst)
    return dst


class _LockedCopy(Exception):
    """Fallo de copia que ``copytree`` convertiría en texto y perdería."""

    def __init__(self, error: OSError) -> None:
        super().__init__(str(error))
        self.error = error


def _copy_preserving_lock(source, destination) -> None:
    """``shutil.copy2`` que deja escapar el bloqueo para poder reintentarlo.

    ``copytree`` guarda cada fallo como ``str(why)`` dentro de ``shutil.Error``,
    así que un ``WinError 32`` dejaba de ser reconocible y ``_retry`` no lo
    reintentaba. Los errores que no son bloqueos se agrupan como antes.
    """
    try:
        shutil.copy2(source, destination)
    except OSError as exc:
        if is_file_lock_error(exc):
            raise _LockedCopy(exc) from exc
        raise


def _copytree(source: Path, destination: Path, ignore, dirs_exist_ok: bool) -> None:
    """``shutil.copytree`` que convierte un bloqueo agrupado en reintentable."""
    try:
        shutil.copytree(
            source,
            destination,
            ignore=ignore,
            dirs_exist_ok=dirs_exist_ok,
            copy_function=_copy_preserving_lock,
        )
    except _LockedCopy as exc:
        raise exc.error from None
    except shutil.Error as exc:
        # Algunos dobles y versiones antiguas conservan el ``OSError`` original
        # en lugar de su texto; se sigue aceptando esa forma.
        for _src, _dst, why in exc.args[0]:
            if isinstance(why, BaseException) and is_file_lock_error(why):
                raise why
        raise


def copy_tree(
    source: PathLike,
    destination: PathLike,
    *,
    ignore=None,
    dirs_exist_ok: bool = True,
    attempts: int = 8,
    delay: float = 0.15,
) -> Path:
    """Copia un árbol reintentando mientras el destino siga bloqueado.

    ``dirs_exist_ok`` por defecto permite refrescar una carpeta que ya existe
    (el paquete de una compilación anterior) sin borrarla antes.
    """
    src, dst = Path(source), Path(destination)
    dst.parent.mkdir(parents=True, exist_ok=True)
    _retry(
        _copytree,
        src,
        dst,
        ignore,
        dirs_exist_ok,
        attempts=attempts,
        delay=delay,
    )
    return dst


def replace_tree(
    source: PathLike,
    destination: PathLike,
    *,
    ignore=None,
    attempts: int = 8,
    delay: float = 0.15,
) -> bool:
    """Copia *source* sobre *destination* sin dejar el destino a medias.

    La copia se hace en un directorio hermano y sólo se intercambia cuando
    terminó. Así un fallo de lectura, un fichero bloqueado o un destino de sólo
    lectura no destruye la instalación anterior. Devuelve ``True`` si el
    destino contiene ya la copia completa.

    La instalación anterior se **aparta con un renombrado** y sólo se borra
    cuando la copia ya ocupa su sitio. Borrarla antes dejaba el destino vacío si
    el intercambio fallaba: la app instalada desaparecía y no quedaba ninguna de
    las dos versiones. Si el renombrado de vuelta tampoco funciona, el árbol
    anterior se conserva en ``.<nombre>.pm-old-<token>`` en vez de perderse.
    """
    src, dst = Path(source), Path(destination)
    token = secrets.token_hex(4)
    staging = dst.with_name(f".{dst.name}.pm-copy-{token}")
    backup = dst.with_name(f".{dst.name}.pm-old-{token}")
    try:
        copy_tree(
            src,
            staging,
            ignore=ignore,
            dirs_exist_ok=False,
            attempts=attempts,
            delay=delay,
        )
    except OSError:
        remove_tree(staging)
        return False
    previous = path_exists(dst)
    if previous:
        try:
            _retry(os.replace, dst, backup, attempts=attempts, delay=delay)
        except OSError:
            remove_tree(staging)
            return False
    try:
        _retry(os.replace, staging, dst, attempts=attempts, delay=delay)
    except OSError:
        remove_tree(staging)
        if previous:
            try:
                _retry(os.replace, backup, dst, attempts=attempts, delay=delay)
            except OSError:
                pass
        return False
    if previous:
        remove_tree(backup, attempts=attempts, delay=delay)
    return True


def move_path(source: PathLike, destination: PathLike) -> Path:
    """Mueve (renombra o copia+borra) tolerando bloqueos transitorios."""
    src, dst = Path(source), Path(destination)
    dst.parent.mkdir(parents=True, exist_ok=True)

    def _move() -> None:
        try:
            os.replace(src, dst)
        except OSError as exc:
            if exc.errno == errno.EXDEV:
                shutil.move(str(src), str(dst))
            else:
                raise

    _retry(_move)
    return dst


def replace_file(
    source: PathLike,
    destination: PathLike,
    *,
    attempts: int = 8,
    delay: float = 0.15,
) -> Path:
    """Sustituye ``destination`` por ``source`` de forma atómica y tolerante."""
    src, dst = Path(source), Path(destination)
    _retry(os.replace, src, dst, attempts=attempts, delay=delay)
    return dst


def _create_temp_file(
    destination: Path, default_mode: Optional[int] = None
) -> tuple[int, Path]:
    """Crea un temporal junto al destino con los permisos que tendrá el destino.

    ``tempfile.mkstemp`` crea el archivo con ``0600``. Al sustituir el destino,
    guardar desde el editor le quitaba el permiso de ejecución a un script y
    cualquier archivo existente cambiaba de permisos. Se abre con ``O_EXCL`` y
    el modo del destino anterior, o ``default_mode`` (``0o600``) si es nuevo,
    para que el reemplazo no altere los permisos.
    """
    destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        mode = stat.S_IMODE(destination.stat().st_mode)
        existing = True
    except OSError:
        mode = 0o600 if default_mode is None else default_mode
        existing = False
    for _ in range(100):
        temp_path = destination.parent / (
            f"{destination.name}.{secrets.token_hex(8)}.tmp"
        )
        try:
            fd = os.open(temp_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode)
        except FileExistsError:
            continue
        if existing:
            # ``os.open`` filtra el modo con el umask; el archivo existente ya
            # tiene el suyo y el reemplazo debe conservarlo tal cual.
            try:
                os.chmod(temp_path, mode)
            except OSError:
                pass
        return fd, temp_path
    raise FileExistsError(f"no se pudo crear un temporal para {destination}")


def write_bytes_atomic(
    destination: PathLike,
    data: bytes,
    *,
    mode: Optional[int] = None,
    attempts: int = 8,
    delay: float = 0.15,
) -> Path:
    """Escribe ``data`` sustituyendo el destino sin dejarlo a medias.

    Escribir directo sobre el destino lo trunca antes de escribir: un corte de
    energía, un cierre forzado o un fallo del sistema deja el archivo
    incompleto y el siguiente arranque pierde la configuración o la sesión. El
    temporal se crea en la misma carpeta (el reemplazo atómico no cruza
    sistemas de archivos) y se sustituye con ``replace_file``. El destino
    conserva sus permisos; *mode* sólo se aplica a un archivo nuevo (por
    defecto ``0o600``).

    Lanza ``OSError`` si no se pudo escribir; el destino anterior queda intacto
    y no se deja ningún temporal.
    """
    dst = Path(destination)
    fd, temp_path = _create_temp_file(dst, mode)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            try:
                os.fsync(handle.fileno())
            except OSError:
                pass
        replace_file(temp_path, dst, attempts=attempts, delay=delay)
    finally:
        try:
            temp_path.unlink()
        except OSError:
            pass
    return dst


def write_text_atomic(
    destination: PathLike,
    text: str,
    *,
    encoding: str = "utf-8",
    mode: Optional[int] = None,
    attempts: int = 8,
    delay: float = 0.15,
) -> Path:
    """Escribe ``text`` sustituyendo el destino sin dejarlo a medias.

    Igual que ``write_bytes_atomic`` pero en modo texto, para conservar la
    traducción de fin de línea del sistema que hacía ``open(..., 'w')``. Se usa
    al guardar archivos del usuario (por ejemplo el editor de código): un fallo
    a mitad de escritura dejaba el archivo truncado y se perdía el contenido
    anterior. El destino conserva sus permisos; *mode* sólo se aplica a un
    archivo nuevo (por defecto ``0o600``).
    """
    dst = Path(destination)
    fd, temp_path = _create_temp_file(dst, mode)
    try:
        with os.fdopen(fd, "w", encoding=encoding) as handle:
            handle.write(text)
            handle.flush()
            try:
                os.fsync(handle.fileno())
            except OSError:
                pass
        replace_file(temp_path, dst, attempts=attempts, delay=delay)
    finally:
        try:
            temp_path.unlink()
        except OSError:
            pass
    return dst


def write_json_atomic(
    destination: PathLike,
    payload: Any,
    *,
    indent: Optional[int] = 2,
    ensure_ascii: bool = False,
    mode: Optional[int] = None,
    attempts: int = 8,
    delay: float = 0.15,
) -> Path:
    """Serializa ``payload`` y lo escribe con ``write_bytes_atomic``.

    La serialización ocurre antes de tocar el disco, así que un valor que
    ``json`` no sabe representar deja el destino anterior intacto en lugar de
    truncarlo a medias.
    """
    text = json.dumps(payload, indent=indent, ensure_ascii=ensure_ascii)
    return write_bytes_atomic(
        destination,
        text.encode("utf-8"),
        mode=mode,
        attempts=attempts,
        delay=delay,
    )


__all__ = [
    "copy_file",
    "copy_tree",
    "is_file_lock_error",
    "list_directory",
    "move_path",
    "path_exists",
    "path_is_dir",
    "path_is_file",
    "read_json_tolerant",
    "read_text_tolerant",
    "read_xml_tolerant",
    "require_regular_file",
    "remove_tree",
    "replace_file",
    "replace_tree",
    "write_bytes_atomic",
    "write_json_atomic",
    "write_text_atomic",
]
