# -*- coding: utf-8 -*-
"""Líneas de ``requirements.txt`` listas para pasarlas a ``pip install``.

``pip install -r archivo`` aplica sus propias reglas (comentarios en línea,
``-r``, ``-e``…), pero el entorno aislado del build y el de los motores armaban
la orden con la lista de líneas ya separada. Una línea como
``PyQt6==6.7.0  # ventana`` viajaba entera como requisito y ``pip`` abortaba
con ``Invalid requirement``, así que el build perdía el entorno aislado y las
dependencias del proyecto sin que el archivo tuviera nada mal escrito. Lo mismo
ocurría con las líneas unidas por ``\\`` y con varias opciones en la misma línea
(``-r base.txt -c constraints.txt``): ``pip`` las entiende al leer el archivo y
no al recibirlas como argumentos sueltos.

La codificación también la resuelve ``pip`` al leer el archivo (BOM y UTF-8);
aquí se hace igual con :func:`decode_requirements_bytes` para que un archivo
guardado por el Bloc de notas como «Unicode» (UTF-16 con BOM) no deje el build
sin dependencias ni mande a ``pip install`` requisitos con ``\\x00``.
"""

from __future__ import annotations

import codecs
import locale
import os
import re
from pathlib import Path
from typing import List, Optional, Tuple

# Opciones de ``pip`` cuyo valor es un archivo o carpeta local.
_LOCAL_PATH_OPTIONS = frozenset(
    {"-r", "--requirement", "-c", "--constraint", "-e", "--editable", "-f", "--find-links"}
)

# Opciones cortas que ``pip`` admite pegadas a su valor (``-rbase.txt``).
_ATTACHED_SHORT_OPTIONS = ("-r", "-c", "-e", "-f")

_WITHOUT_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*://")
_VCS_PREFIXES = ("git+", "hg+", "svn+", "bzr+")

_NAME_PATTERN = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)")
_DRIVE_PATTERN = re.compile(r"^[A-Za-z]:[\\/]")
_EGG_FRAGMENT = re.compile(r"[#&]egg=([A-Za-z0-9][A-Za-z0-9._-]*)", re.IGNORECASE)
#: Referencia directa PEP 508: ``nombre[extras] @ url``. El nombre ya declara el
#: paquete, aunque la URL termine en un archivo con otro nombre.
_PEP508_REFERENCE = re.compile(
    r"^[A-Za-z0-9][A-Za-z0-9._-]*(?:\s*\[[^\]]*\])?\s+@\s+"
)
#: Extensiones de un artefacto cuyo nombre empieza por el del paquete.
_ARCHIVE_SUFFIXES = (".whl", ".tar.gz", ".tar.bz2", ".tar.xz", ".tgz", ".zip")

#: BOM reconocidos, del más largo al más corto: el de UTF-32 LE empieza igual
#: que el de UTF-16 LE y hay que probarlo antes.
_BOMS = (
    (codecs.BOM_UTF32_LE, "utf-32-le"),
    (codecs.BOM_UTF32_BE, "utf-32-be"),
    (codecs.BOM_UTF8, "utf-8"),
    (codecs.BOM_UTF16_LE, "utf-16-le"),
    (codecs.BOM_UTF16_BE, "utf-16-be"),
)


def _guess_wide_encoding(data: bytes) -> str:
    """UTF-16/UTF-32 sin BOM deducida de los NUL; ``""`` si no aplica.

    Un archivo UTF-16 sin BOM se decodifica como UTF-8 sin error (``\\x00`` es
    válido en UTF-8), así que el patrón se mira antes. En texto ASCII los bytes
    altos de cada carácter son NUL, y su posición módulo 4 distingue UTF-16
    (``x 0 x 0``) de UTF-32 (``x 0 0 0``) en cada endianness.
    """
    sample = data[:1024]
    if len(sample) < 4:
        return ""
    counts = [0, 0, 0, 0]
    nuls = [0, 0, 0, 0]
    for index, byte in enumerate(sample):
        slot = index % 4
        counts[slot] += 1
        if not byte:
            nuls[slot] += 1
    ratio = [nuls[slot] / counts[slot] for slot in range(4)]
    high = [value >= 0.85 for value in ratio]
    low = [value <= 0.15 for value in ratio]
    if high[1] and high[3]:
        if high[2] and low[0]:
            return "utf-32-le"
        if low[0] and low[2]:
            return "utf-16-le"
    if high[0] and high[2]:
        if high[1] and low[3]:
            return "utf-32-be"
        if low[1] and low[3]:
            return "utf-16-be"
    return ""


def decode_requirements_bytes(data: bytes) -> str:
    """Texto de un ``requirements.txt`` deduciendo su codificación.

    Como ``pip`` al leer ``-r archivo``: BOM de UTF-8/UTF-16/UTF-32, UTF-16 sin
    BOM y, de último respaldo, la codificación del sistema. Leer siempre como
    UTF-8 dejaba el build sin las dependencias del proyecto (un archivo UTF-16
    lanzaba ``UnicodeDecodeError`` y se descartaba el entorno aislado) o mandaba
    a ``pip install`` requisitos con BOM o con ``\\x00``, que abortan con
    ``Invalid requirement``.
    """
    raw = bytes(data or b"")
    if not raw:
        return ""
    for bom, encoding in _BOMS:
        if raw.startswith(bom):
            try:
                return raw[len(bom) :].decode(encoding)
            except UnicodeDecodeError:
                break
    wide = _guess_wide_encoding(raw)
    if wide:
        try:
            return raw.decode(wide)
        except UnicodeDecodeError:
            pass
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        pass
    try:
        preferred = locale.getpreferredencoding(False)
    except (LookupError, ValueError):
        preferred = ""
    for candidate in (preferred, "latin-1"):
        if not candidate:
            continue
        try:
            return raw.decode(candidate)
        except (UnicodeDecodeError, LookupError):
            continue
    return raw.decode("utf-8", errors="replace")


def strip_comment(line: str) -> str:
    """Quita el comentario de una línea, con las reglas de ``pip``.

    Es comentario un ``#`` al principio de la línea o precedido de espacio, de
    modo que el fragmento de una URL (``...whl#sha256=…``) se conserva.
    ``\\#`` escapa un ``#`` literal. El espacio que queda delante del comentario
    no forma parte del requisito.
    """
    text = str(line or "")
    result: List[str] = []
    index = 0
    while index < len(text):
        char = text[index]
        if char == "\\" and index + 1 < len(text) and text[index + 1] == "#":
            result.append("#")
            index += 2
            continue
        if char == "#" and (index == 0 or text[index - 1].isspace()):
            break
        result.append(char)
        index += 1
    return "".join(result).rstrip()


def requirement_name(line: str) -> str:
    """Nombre del paquete declarado en una línea; ``""`` si no declara ninguno.

    Devuelve el nombre en minúsculas, sin extras ni versión:
    ``requests[security]==2.31`` → ``requests``. Los comentarios y las opciones
    (``-r``, ``--index-url``…) no declaran paquete. Una referencia directa
    (URL, VCS o ruta a un wheel/sdist) se nombra por su fragmento ``#egg=`` o
    por el nombre del archivo; antes ``https://…/PyQt6-6.7.0-…whl`` devolvía
    ``https`` y el entorno aislado no reconocía PyQt6 (R-3f9c7a52).
    """
    stripped = strip_comment(line).strip()
    if not stripped or stripped.startswith("-"):
        return ""
    if _looks_like_reference(stripped):
        return _reference_name(stripped)
    match = _NAME_PATTERN.match(stripped)
    return match.group(1).lower() if match else ""


def _reference_filename(value: str) -> str:
    """Último segmento de una referencia, sin fragmento ``#``/``?``."""
    path = re.split(r"[#?]", value, maxsplit=1)[0]
    return path.rstrip("/\\").replace("\\", "/").rsplit("/", 1)[-1]


def _looks_like_reference(value: str) -> bool:
    """``True`` si la línea es una URL, VCS o ruta, no ``nombre[extras]==…``.

    Un archivo local sin prefijo (``requests-2.31.0-py3-none-any.whl``,
    ``wheels/…whl``) también es una ruta para ``pip``: sin esta rama, el nombre
    del paquete se tomaba como el nombre completo del archivo (o su carpeta),
    así que el entorno aislado no reconocía PyQt6 y el editor añadía un
    requisito duplicado (misma familia que R-3f9c7a52).
    """
    return (
        value.lower().startswith(_VCS_PREFIXES)
        or bool(_WITHOUT_SCHEME.match(value))
        or bool(_DRIVE_PATTERN.match(value))
        or value.startswith((".", "/", "\\", "~"))
        or _is_bare_archive(value)
    )


def _is_bare_archive(value: str) -> bool:
    """``True`` si la línea es un archivo local sin prefijo (``x-1.0.whl``).

    Una referencia PEP 508 (``nombre @ url``) no cuenta: el nombre ya declara el
    paquete, aunque la URL termine en un archivo con otro nombre.
    """
    if _PEP508_REFERENCE.match(value):
        return False
    return _reference_filename(value).lower().endswith(_ARCHIVE_SUFFIXES)


def _reference_name(value: str) -> str:
    """Nombre de paquete de una referencia directa, o ``""`` si no se deduce.

    ``#egg=`` es la forma en que pip nombra una referencia de VCS. Para un
    archivo se usa el nombre anterior al primer segmento que empieza por dígito
    (``PyQt6-6.7.0-…whl`` → ``pyqt6``, ``my-pkg-1.0.tar.gz`` → ``my-pkg``).
    """
    egg = _EGG_FRAGMENT.search(value)
    if egg:
        return egg.group(1).lower()
    filename = _reference_filename(value)
    lowered = filename.lower()
    for suffix in _ARCHIVE_SUFFIXES:
        if lowered.endswith(suffix):
            stem = filename[: -len(suffix)]
            break
    else:
        return ""
    name_parts: List[str] = []
    for part in (piece for piece in stem.split("-") if piece):
        if part[:1].isdigit():
            break
        name_parts.append(part)
    if not name_parts:
        return ""
    return "-".join(name_parts).lower()


def _is_reference(value: str) -> bool:
    """``True`` para URLs, rutas de VCS y rutas absolutas: no se reescriben."""
    return (
        value.lower().startswith(_VCS_PREFIXES)
        or bool(_WITHOUT_SCHEME.match(value))
        or Path(value).is_absolute()
    )


def _unquote(value: str) -> str:
    """Quita las comillas que ``pip`` acepta alrededor de un valor."""
    text = value.strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'":
        return text[1:-1]
    return text


def _split_option(line: str) -> List[str]:
    """Parte una opción de ``pip`` en argumentos, como espera su parser."""
    parts = line.split(None, 1)
    name = parts[0]
    value = parts[1].strip() if len(parts) > 1 else ""
    if not value:
        # El valor puede llevar ``=`` dentro (``-e git+…git#egg=demo``), así que
        # sólo se parte por ``=`` cuando la opción y su valor van pegados.
        if "=" in name:
            name, _, value = name.partition("=")
            value = value.strip()
        else:
            for option in _ATTACHED_SHORT_OPTIONS:
                if name.startswith(option) and len(name) > len(option):
                    value = name[len(option) :].strip()
                    name = option
                    break
    return [name] if not value else [name, value]


#: Una opción empieza la línea o va tras un espacio (``-r``, ``--trusted-host``).
_OPTION_TOKEN = re.compile(r"(?:^|(?<=\s))(-{1,2}[A-Za-z][\w.-]*)")


def _split_options(line: str) -> List[List[str]]:
    """Parte una línea de opciones en ``[nombre, valor]``, una por opción.

    ``pip`` admite varias opciones en la misma línea (``-r base.txt -c
    constraints.txt``) y valores entre comillas. Partir sólo por el primer
    espacio mandaba el resto de la línea como valor de la primera opción, así
    que ``pip`` recibía una ruta inexistente y el entorno aislado se perdía.
    Con una sola opción se conserva el comportamiento de siempre.
    """
    tokens = list(_OPTION_TOKEN.finditer(line))
    if len(tokens) <= 1:
        option = _split_option(line)
        return [option] if len(option) == 1 else [[option[0], _unquote(option[1])]]

    options: List[List[str]] = []
    for position, token in enumerate(tokens):
        end = tokens[position + 1].start() if position + 1 < len(tokens) else len(line)
        name = token.group(1)
        value = line[token.end() : end].strip()
        if value.startswith("="):
            value = value[1:]
        value = _unquote(value)
        for attached in _ATTACHED_SHORT_OPTIONS:
            if name not in _LOCAL_PATH_OPTIONS and name.startswith(attached) and not value:
                name, value = attached, name[len(attached) :]
                break
        options.append([name] if not value else [name, value])
    return options


def split_requirement_options(line: str) -> Tuple[str, List[str]]:
    """Separa un requisito de las opciones que van en su misma línea.

    Es la regla de ``pip`` (``break_args_options``): la opción empieza en el
    primer token que abre con ``-``. Así ``pkg==1.0 --hash=sha256:…`` da el
    requisito limpio y su lista de opciones.
    """
    text = str(line or "").strip()
    tokens = text.split()
    for index, token in enumerate(tokens):
        if token.startswith("-"):
            return " ".join(tokens[:index]), tokens[index:]
    return text, []


def has_requirement_options(text: str) -> bool:
    """``True`` si algún requisito lleva opciones propias (``--hash``).

    Esas opciones no existen en la línea de órdenes de ``pip install`` (``--hash``
    sólo vale dentro de un archivo de requisitos), así que el llamador que las
    quiera respetar debe entregar el archivo a ``pip`` con ``-r`` en vez de la
    lista de requisitos ya separada.
    """
    for raw in join_continuations(str(text or "").lstrip("\ufeff")):
        line = strip_comment(raw).strip()
        if not line or line.startswith("-"):
            continue
        if split_requirement_options(line)[1]:
            return True
    return False


def _is_comment_line(line: str) -> bool:
    text = line.strip()
    return not text or text.startswith("#")


def join_continuations(text: str) -> List[str]:
    """Líneas lógicas del archivo, uniendo las continuaciones como ``pip``.

    ``pip`` une con la línea siguiente toda línea que acabe en ``\\`` (así se
    escriben las líneas largas y los bloques con ``--hash``), salvo que la línea
    sea un comentario. Sin esto, la barra invertida viajaba dentro del requisito
    y ``pip install`` abortaba con ``Invalid requirement``.
    """
    logical: List[str] = []
    pending: List[str] = []
    for raw in str(text or "").splitlines():
        if raw.endswith("\\") and not _is_comment_line(raw):
            pending.append(raw.strip("\\"))
            continue
        if _is_comment_line(raw):
            # El espacio hace que el comentario siga reconociéndose como tal al
            # unirlo a la línea anterior, igual que en ``pip``.
            raw = " " + raw
        if pending:
            pending.append(raw)
            logical.append("".join(pending))
            pending = []
        else:
            logical.append(raw)
    if pending:
        logical.append("".join(pending))
    return logical


def _resolve_path(value: str, base_dir: Optional[Path]) -> str:
    if base_dir is None or _is_reference(value):
        return value
    return os.path.normpath(os.path.join(str(base_dir), value))


def requirement_lines(
    text: str,
    *,
    base_dir: Optional[Path] = None,
    allow_options: bool = False,
) -> List[str]:
    """Convierte el texto de un ``requirements.txt`` en argumentos de ``pip``.

    Cada opción ocupa tantos elementos como argumentos necesite (``-r`` y su
    ruta van separados), y las rutas locales se resuelven contra *base_dir*
    —la carpeta del propio archivo— para que no dependan del directorio de
    trabajo desde el que se lanza el build. Con *allow_options* apagado las
    opciones se descartan y sólo quedan los paquetes.
    """
    base = Path(base_dir).resolve() if base_dir is not None else None
    arguments: List[str] = []
    # El BOM sólo puede aparecer al principio; si el texto llegó decodificado
    # sin quitarlo, se colaría dentro del primer requisito.
    for raw in join_continuations(str(text or "").lstrip("\ufeff")):
        line = strip_comment(raw).strip()
        if not line:
            continue
        if line.startswith("-"):
            if not allow_options:
                continue
            for option in _split_options(line):
                if len(option) == 2 and option[0] in _LOCAL_PATH_OPTIONS:
                    option[1] = _resolve_path(option[1], base)
                arguments.extend(option)
            continue
        # Las opciones de un requisito (``--hash``) no existen en la línea de
        # órdenes de ``pip install``: se quitan aquí y el llamador entrega el
        # archivo con ``-r`` si quiere conservarlas (``has_requirement_options``).
        requirement, _options = split_requirement_options(line)
        if requirement:
            arguments.append(requirement)
    return arguments


__all__ = [
    "decode_requirements_bytes",
    "has_requirement_options",
    "join_continuations",
    "requirement_lines",
    "requirement_name",
    "split_requirement_options",
    "strip_comment",
]
