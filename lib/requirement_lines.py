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
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import List, Optional

# Opciones de ``pip`` cuyo valor es un archivo o carpeta local.
_LOCAL_PATH_OPTIONS = frozenset(
    {"-r", "--requirement", "-c", "--constraint", "-e", "--editable", "-f", "--find-links"}
)

# Opciones cortas que ``pip`` admite pegadas a su valor (``-rbase.txt``).
_ATTACHED_SHORT_OPTIONS = ("-r", "-c", "-e", "-f")

_WITHOUT_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*://")
_VCS_PREFIXES = ("git+", "hg+", "svn+", "bzr+")

_NAME_PATTERN = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)")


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
    (``-r``, ``--index-url``…) no declaran paquete.
    """
    stripped = strip_comment(line).strip()
    if not stripped or stripped.startswith("-"):
        return ""
    match = _NAME_PATTERN.match(stripped)
    return match.group(1).lower() if match else ""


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
    for raw in join_continuations(text):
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
        arguments.append(line)
    return arguments


__all__ = ["join_continuations", "requirement_lines", "requirement_name", "strip_comment"]
