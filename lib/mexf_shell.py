# -*- coding: utf-8 -*-
"""Shell nuevo, declarado íntegramente en documentos YAML ``.mexf``.

Sustituye al shell antiguo (``shell/shellIntegration.py`` +
``shell/packagemakerShell.py``): en vez de código de registro disperso, la
integración se **declara** en el ``.mexf`` y este módulo la traduce a acciones
reales del sistema operativo:

* asociaciones de archivos y tipos MIME (``shared-mime-info`` de freedesktop y
  claves ``HKEY_CLASSES_ROOT`` en Windows);
* menús contextuales (``servicemenus`` de KDE y claves ``shell`` en Windows);
* accesos directos de escritorio y menú de aplicaciones;
* variables de entorno (``environment.d`` en Linux);
* el generador de miniaturas, reutilizado de :mod:`lib.native_shell`.

Todo es puro salvo la escritura de los ficheros de integración, de modo que el
plan se puede inspeccionar (``--shell-plan``) sin tocar el sistema.
"""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence
from xml.sax.saxutils import escape, quoteattr

from lib import xdg_paths
from lib.mexf_parser import parse_mexf

DEFAULT_MIME_PREFIX = "application/x-"

#: Carpeta del documento raíz dentro de un proyecto (``<proyecto>/.mexf``).
MEXF_DIRNAME = ".mexf"

# Comandos declarados en el .mexf usan marcadores de shell de Windows; en
# freedesktop el fichero a abrir se pasa con ``%f``.
_EXEC_MARKER_RE = re.compile(r"%[1VvLl]")
# El mismo ``.mexf`` declara el ejecutable de Windows (``packagemaker.exe``)
# porque también genera el registro; en freedesktop ese nombre no existe.
_WINDOWS_EXE_RE = re.compile(r"\.exe$", re.IGNORECASE)
# Nombre del ejecutable que el ``.mexf`` declara para esta misma aplicación. Un
# ``.desktop`` no puede ejecutar ``packagemaker``: en un build compilado el
# binario tiene otro nombre y desde el árbol de fuentes sólo existe
# ``packagemaker.py``. Los comandos de esta aplicación se reescriben con la
# orden real (:func:`lib.native_shell.app_command`); los de otras aplicaciones
# se dejan tal como los declara el documento.
APP_EXECUTABLE_STEM = "packagemaker"
# Códigos de campo de ``Exec=`` (``%f``, ``%u``…) que no tienen sentido en un
# lanzador de menú: se lanzaría sin archivo y el marcador quedaría suelto.
_FIELD_CODE_RE = re.compile(r"%[fFuUdDnNickvm]")
# Caracteres reservados de ``Exec=``: un argumento que los contenga debe ir
# entre comillas o el lanzador lo parte en varios argumentos.
_EXEC_RESERVED = set(' \t\n"\'\\><~|&;$*?#()`')


def _exec_argv(command: str) -> List[str]:
    """Divide el comando en argumentos como lo haría el shell (comillas dobles)."""
    argv: List[str] = []
    current: List[str] = []
    quoted = False
    started = False
    for char in str(command or ""):
        if char == '"':
            quoted = not quoted
            started = True
            continue
        if char.isspace() and not quoted:
            if started:
                argv.append("".join(current))
                current = []
                started = False
            continue
        current.append(char)
        started = True
    if started:
        argv.append("".join(current))
    return argv


def _exec_argument(argument: str) -> str:
    """Argumento de ``Exec=``: marcador ``%f`` suelto y entrecomillado si hace falta.

    Un código de campo dentro de un argumento entrecomillado no está definido
    por la especificación, así que ``%1``/``%V`` se emiten como el argumento
    ``%f`` completo. Los argumentos con caracteres reservados se entrecomillan
    (escapando ``\\``, ``"``, ``$`` y la comilla invertida); sin ello una ruta
    con espacios (``/opt/Mis Aplicaciones/demo``) se partía en dos argumentos y
    el lanzador no arrancaba la aplicación.
    """
    translated = _EXEC_MARKER_RE.sub("%f", argument)
    if translated == "%f":
        return "%f"
    if not set(translated) & _EXEC_RESERVED:
        return translated
    escaped = (
        translated.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("`", "\\`")
        .replace("$", "\\$")
    )
    return f'"{escaped}"'


def _executable_stem(value: str) -> str:
    """Nombre del ejecutable sin carpeta ni ``.exe`` (``C:\\…\\app.exe`` → ``app``)."""
    name = re.split(r"[\\/]", str(value or "").strip())[-1]
    return _WINDOWS_EXE_RE.sub("", name)


def _freedesktop_exec(command: str, app_command: Optional[List[str]] = None) -> str:
    """Comando para ``Exec=``: marcador ``%f`` y sin el ``.exe`` de Windows.

    El ``.mexf`` es el mismo en las dos plataformas, así que declara el
    ejecutable de Windows (``packagemaker.exe --open-package "%1"``). En
    freedesktop ese archivo no existe: si el comando es de esta aplicación se
    sustituye por la orden real de *app_command*, y si es de otra el ejecutable
    pierde la extensión y queda como estaba declarado.
    """
    argv = _exec_argv(command)
    if not argv:
        return ""
    if app_command and _executable_stem(argv[0]).lower() == APP_EXECUTABLE_STEM:
        argv = [str(part) for part in app_command] + argv[1:]
    else:
        argv[0] = _WINDOWS_EXE_RE.sub("", argv[0])
    return " ".join(_exec_argument(argument) for argument in argv)


def _shortcut_exec(command: str, app_command: Optional[List[str]] = None) -> str:
    """Orden de un lanzador de menú: arranca la aplicación, no abre un archivo.

    El acceso directo reutilizaba el comando de apertura de la asociación
    (``packagemaker --open-package "%1"``), así que al pulsarlo desde el menú
    no había archivo que entregar y el CLI terminaba con el uso y el código 2.
    """
    argv = _exec_argv(command)
    if not argv:
        return ""
    if app_command and _executable_stem(argv[0]).lower() == APP_EXECUTABLE_STEM:
        return " ".join(_exec_argument(str(part)) for part in app_command)
    argv[0] = _WINDOWS_EXE_RE.sub("", argv[0])
    kept: List[str] = []
    for argument in argv[1:]:
        translated = _EXEC_MARKER_RE.sub("%f", argument)
        if _FIELD_CODE_RE.fullmatch(translated):
            # La opción que esperaba ese archivo se queda sin valor.
            if kept and kept[-1].startswith("-"):
                kept.pop()
            continue
        kept.append(translated)
    return " ".join(_exec_argument(argument) for argument in [argv[0], *kept])


def _slug(value: str, fallback: str = "item") -> str:
    cleaned = re.sub(r"[^A-Za-z0-9]+", "-", value or "").strip("-")
    return cleaned or fallback


def _file_stem(value: str, fallback: str = "mexf") -> str:
    """Nombre de fichero seguro: sin separadores de ruta ni componentes ``..``."""
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", str(value or "")).strip(".-_")
    return cleaned or fallback


def _flat_value(value: str) -> str:
    """Aplana saltos de línea para que un valor no inyecte claves ``.desktop``."""
    return " ".join(str(value or "").splitlines())


def _xml_attribute(value: str) -> str:
    """Atributo XML entrecomillado: aplana saltos y escapa comillas y ángulos."""
    return quoteattr(_flat_value(value))


def _default_mime(extension: str) -> str:
    ext = extension.lstrip(".").lower()
    return f"{DEFAULT_MIME_PREFIX}{ext}" if ext else ""


@dataclass
class FileAssociation:
    extension: str
    mime_type: str = ""
    prog_id: str = ""
    description: str = ""
    icon: str = ""
    open_command: str = ""


@dataclass
class ContextMenu:
    target: str
    label: str
    command: str
    extensions: List[str] = field(default_factory=list)
    icon: str = ""


@dataclass
class ShellPlan:
    identifier: str
    name: str
    version: str = ""
    icon: str = ""
    associations: List[FileAssociation] = field(default_factory=list)
    context_menus: List[ContextMenu] = field(default_factory=list)
    shortcuts: Dict[str, Any] = field(default_factory=dict)
    environments: Dict[str, str] = field(default_factory=dict)
    registry: List[Dict[str, Any]] = field(default_factory=list)
    source_path: str = ""

    @property
    def mime_types(self) -> List[str]:
        seen: List[str] = []
        for assoc in self.associations:
            if assoc.mime_type and assoc.mime_type not in seen:
                seen.append(assoc.mime_type)
        return seen

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.identifier,
            "name": self.name,
            "version": self.version,
            "icon": self.icon,
            "source": self.source_path,
            "file_associations": [vars(a) for a in self.associations],
            "context_menus": [vars(c) for c in self.context_menus],
            "shortcuts": dict(self.shortcuts),
            "environments": dict(self.environments),
            "registry": list(self.registry),
        }


def _as_list(value: Any) -> List[Any]:
    return value if isinstance(value, list) else []


def _as_dict(value: Any) -> Dict[str, Any]:
    return value if isinstance(value, dict) else {}


def plan_from_document(data: Dict[str, Any], *, source_path: str = "") -> ShellPlan:
    """Normaliza las secciones de shell de un documento ``.mexf`` v1."""
    metadata = _as_dict(data.get("metadata"))
    identifier = str(metadata.get("id") or metadata.get("name") or "mexf.shell")
    name = str(metadata.get("name") or identifier)
    icon = str(data.get("icon") or "")

    associations: List[FileAssociation] = []
    for item in _as_list(data.get("file_associations") or data.get("extensions") or []):
        if not isinstance(item, dict):
            continue
        raw_ext = str(item.get("extension") or item.get("ext") or "")
        if not raw_ext:
            continue
        extension = raw_ext if raw_ext.startswith(".") else f".{raw_ext}"
        associations.append(
            FileAssociation(
                extension=extension,
                mime_type=str(item.get("mime_type") or _default_mime(extension)),
                prog_id=str(item.get("prog_id") or item.get("progid") or ""),
                description=str(item.get("description") or name),
                icon=str(item.get("default_icon") or item.get("icon") or icon),
                open_command=str(item.get("open_command") or ""),
            )
        )

    context_menus: List[ContextMenu] = []
    for item in _as_list(data.get("context_menus") or []):
        if not isinstance(item, dict):
            continue
        label = str(item.get("label") or item.get("name") or "")
        command = str(item.get("command") or item.get("exec") or "")
        if not (label and command):
            continue
        raw_exts = _as_list(item.get("extensions") or (
            [item["extension"]] if item.get("extension") else []
        ))
        extensions = [
            value if str(value).startswith(".") else f".{value}" for value in raw_exts
        ]
        context_menus.append(
            ContextMenu(
                target=str(item.get("target") or "file").lower(),
                label=label,
                command=command,
                extensions=extensions,
                icon=str(item.get("icon") or icon),
            )
        )

    environments = {
        str(key): str(value)
        for key, value in _as_dict(data.get("environments")).items()
    }
    registry = [
        item
        for item in _as_list(data.get("registry") or data.get("registry_keys") or [])
        if isinstance(item, dict)
    ]
    return ShellPlan(
        identifier=identifier,
        name=name,
        version=str(metadata.get("version") or ""),
        icon=icon,
        associations=associations,
        context_menus=context_menus,
        shortcuts=dict(_as_dict(data.get("shortcuts"))),
        environments=environments,
        registry=registry,
        source_path=source_path,
    )


def document_root(source_path: str) -> Path:
    """Carpeta contra la que el documento resuelve sus rutas.

    Las rutas del ``.mexf`` (``app/app-icon.ico``, assets) son relativas a la
    raíz del proyecto, igual que en ``mexf_compiler._stage_assets``. El
    documento canónico vive en ``<proyecto>/.mexf``, así que resolverlas contra
    su propia carpeta buscaba el icono en ``<proyecto>/.mexf/app/`` y el
    lanzador, la asociación y el tipo MIME quedaban con el icono genérico.
    """
    base = Path(source_path).parent if source_path else Path.cwd()
    if base.name == MEXF_DIRNAME:
        return base.parent
    return base


def load_shell_plan(path: Path | str) -> ShellPlan:
    """Carga el plan de shell desde un ``.mexf`` o un directorio de proyecto.

    En un directorio se usa ``.mexf/main.mexf`` como documento raíz.
    """
    source = Path(path)
    if source.is_dir():
        source = source / MEXF_DIRNAME / "main.mexf"
    document = parse_mexf(source, project_root=document_root(source))
    return plan_from_document(document.data, source_path=str(source))


def render_mime_xml(plan: ShellPlan, *, icon_name: str = "") -> str:
    """XML de ``shared-mime-info`` que declara cada asociación de archivos.

    ``icon_name`` es el nombre con el que se instaló el icono en el tema
    ``hicolor``; sin él se usa el nombre derivado de la ruta declarada, o el
    icono de respaldo del tema cuando esa ruta no sirve como nombre.
    """
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<mime-info xmlns="http://www.freedesktop.org/standards/shared-mime-info">',
    ]
    for assoc in plan.associations:
        if not assoc.mime_type:
            continue
        lines.append(f"  <mime-type type={_xml_attribute(assoc.mime_type)}>")
        lines.append(f"    <comment>{escape(_flat_value(assoc.description or plan.name))}</comment>")
        lines.append(f'    <glob pattern={_xml_attribute("*" + assoc.extension)}/>')
        icon = icon_name or _mime_icon_name(assoc.icon)
        if icon:
            lines.append(f"    <icon name={_xml_attribute(icon)}/>")
        lines.append("  </mime-type>")
    lines.append("</mime-info>")
    return "\n".join(lines) + "\n"


def _mime_icon_name(value: str) -> str:
    """Nombre de tema utilizable en ``<icon name>``.

    Una ruta relativa (``app/app-icon.ico``) no es un nombre de icono del tema:
    cuando el archivo no llegó a publicarse, el tipo MIME se quedaba con un
    nombre que ningún tema resuelve. En ese caso se declara el icono de
    respaldo, igual que hace ``_icon_reference()`` con los ``.desktop``.
    """
    text = _flat_value(value).strip()
    if not text:
        return ""
    if "/" in text or "\\" in text:
        return "application-x-executable"
    return Path(text).stem


def _icon_reference(value: str) -> str:
    """Valor utilizable de ``Icon=``: nombre del tema o ruta absoluta.

    Un valor relativo con separadores (``app/app-icon.ico``) no lo resuelve
    freedesktop y el lanzador se queda con el icono genérico; en ese caso se
    declara el icono de respaldo del tema.
    """
    text = _flat_value(value).strip()
    if not text:
        return "application-x-executable"
    if ("/" in text or "\\" in text) and not Path(text).is_absolute():
        return "application-x-executable"
    return text


def _desktop_entry(
    *, name: str, exec_cmd: str, mime_types: List[str], icon: str, icon_name: str = ""
) -> str:
    mime = "".join(f"{_flat_value(value)};" for value in mime_types)
    return (
        "[Desktop Entry]\n"
        "Type=Application\n"
        f"Name={_flat_value(name)}\n"
        f"Exec={_flat_value(exec_cmd)}\n"
        f"Icon={_icon_reference(icon_name or icon)}\n"
        f"MimeType={mime}\n"
        "NoDisplay=true\n"
        "Terminal=false\n"
    )


def _unique_key(used: set[str], base: str) -> str:
    """Clave de fichero única: dos entradas con el mismo slug no se pisan."""
    key = base
    suffix = 2
    while key in used:
        key = f"{base}-{suffix}"
        suffix += 1
    used.add(key)
    return key


def render_desktop_entries(
    plan: ShellPlan,
    *,
    icon_name: str = "",
    app_command: Optional[List[str]] = None,
) -> Dict[str, str]:
    """Un ``.desktop`` por asociación con comando de apertura."""
    entries: Dict[str, str] = {}
    used: set[str] = set()
    stem = _file_stem(plan.identifier)
    for assoc in plan.associations:
        if not assoc.open_command:
            continue
        key = _unique_key(used, _slug(assoc.prog_id or assoc.extension.lstrip(".")))
        entries[f"{stem}--{key}.desktop"] = _desktop_entry(
            name=f"{plan.name} ({assoc.description or assoc.extension})",
            exec_cmd=_freedesktop_exec(assoc.open_command, app_command),
            mime_types=[assoc.mime_type] if assoc.mime_type else [],
            icon=assoc.icon,
            icon_name=icon_name,
        )
    return entries


def render_servicemenus(
    plan: ShellPlan,
    *,
    icon_name: str = "",
    app_command: Optional[List[str]] = None,
) -> Dict[str, str]:
    """``servicemenus`` de KDE a partir de los menús contextuales declarados."""
    menus: Dict[str, str] = {}
    used: set[str] = set()
    stem = _file_stem(plan.identifier)
    for index, menu in enumerate(plan.context_menus):
        action = _slug(menu.label, f"action{index}")
        mime_types = (
            [_default_mime(ext) for ext in menu.extensions]
            if menu.target == "file" and menu.extensions
            else ["inode/directory"]
        )
        mime = "".join(f"{_flat_value(value)};" for value in mime_types)
        key = _unique_key(used, _slug(menu.label, str(index)))
        menus[f"{stem}--{key}.desktop"] = (
            "[Desktop Entry]\n"
            "Type=Service\n"
            "ServiceTypes=KonqPopupMenu/Plugin\n"
            f"MimeType={mime}\n"
            f"Actions={action};\n"
            f"Icon={_icon_reference(icon_name or menu.icon)}\n"
            "\n"
            f"[Desktop Action {action}]\n"
            f"Name={_flat_value(menu.label)}\n"
            f"Exec={_flat_value(_freedesktop_exec(menu.command, app_command))}\n"
        )
    return menus


def render_shortcuts(
    plan: ShellPlan,
    *,
    icon_name: str = "",
    app_command: Optional[List[str]] = None,
) -> Dict[str, str]:
    """``.desktop`` de lanzador para los accesos directos declarados."""
    if not (plan.shortcuts.get("desktop") or plan.shortcuts.get("start_menu")):
        return {}
    launcher = next((a.open_command for a in plan.associations if a.open_command), "")
    if not launcher:
        return {}
    return {
        f"{_file_stem(plan.identifier)}.desktop": (
            "[Desktop Entry]\n"
            "Type=Application\n"
            f"Name={_flat_value(plan.name)}\n"
            f"Exec={_flat_value(_shortcut_exec(launcher, app_command))}\n"
            f"Icon={_icon_reference(icon_name or plan.icon)}\n"
            "Terminal=false\n"
        )
    }


def render_environment_d(plan: ShellPlan) -> str:
    """Fichero ``environment.d`` con las variables declaradas."""
    return "".join(
        f"{_flat_value(key)}={_flat_value(value)}\n"
        for key, value in plan.environments.items()
    )


def _reg_escape(value: str) -> str:
    return _flat_value(value).replace("\\", "\\\\").replace('"', '\\"')


def _reg_path(path: str) -> str:
    """Ruta de sección sin saltos ni ``]`` que cerrarían la cabecera."""
    return _flat_value(path).replace("]", "")


def _reg_section(lines: List[str], path: str, values: Dict[str, str]) -> None:
    lines.append(f"[{_reg_path(path)}]")
    for key, value in values.items():
        literal = _reg_escape(str(value))
        lines.append(f'"{_reg_escape(str(key))}"="{literal}"' if key else f'@="{literal}"')
    lines.append("")


def render_registry(plan: ShellPlan) -> str:
    """Fichero ``.reg`` con asociaciones, menús contextuales y entorno."""
    lines = ["Windows Registry Editor Version 5.00", ""]
    for assoc in plan.associations:
        prog = assoc.prog_id or assoc.mime_type
        _reg_section(lines, rf"HKEY_CLASSES_ROOT\{assoc.extension}", {"": prog})
        values = {"": assoc.description or plan.name}
        if assoc.icon:
            values["DefaultIcon"] = assoc.icon
        _reg_section(lines, rf"HKEY_CLASSES_ROOT\{prog}", values)
        if assoc.open_command:
            _reg_section(
                lines,
                rf"HKEY_CLASSES_ROOT\{prog}\shell\open\command",
                {"": assoc.open_command},
            )
    for menu in plan.context_menus:
        key = _slug(menu.label)
        if menu.target == "background":
            base = rf"Directory\Background\shell\{key}"
        elif menu.target == "folder":
            base = rf"Directory\shell\{key}"
        else:
            prog = menu.extensions[0] if menu.extensions else menu.label
            base = rf"{_slug(prog)}\shell\{key}"
        values = {"": menu.label}
        if menu.icon:
            values["Icon"] = menu.icon
        _reg_section(lines, rf"HKEY_CLASSES_ROOT\{base}", values)
        _reg_section(lines, rf"HKEY_CLASSES_ROOT\{base}\command", {"": menu.command})
    for entry in plan.registry:
        root = str(entry.get("root") or "HKEY_CLASSES_ROOT")
        path = str(entry.get("path") or "")
        raw_values = entry.get("values") or {}
        if not path or not isinstance(raw_values, dict):
            continue
        _reg_section(lines, rf"{root}\{path}", {str(k): str(v) for k, v in raw_values.items()})
    if plan.environments:
        _reg_section(lines, r"HKEY_CURRENT_USER\Environment", dict(plan.environments))
    return "\n".join(lines).rstrip() + "\n"


def _write(path: Path, content: str, written: List[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    written.append(str(path))


def _environment_dir(config_dir: Optional[Path | str]) -> Path:
    """Carpeta de ``environment.d``: *config_dir* o ``$XDG_CONFIG_HOME/environment.d``."""
    if config_dir:
        return Path(config_dir)
    return xdg_paths.environment_d_dir()


#: Tamaño de la carpeta ``hicolor`` donde se publica el icono del plan.
ICON_SIZE = 64


def _icon_search_dirs(plan: ShellPlan) -> List[Path]:
    """Carpetas donde buscar el icono declarado, en orden.

    La primera es la raíz del proyecto (``<proyecto>/.mexf/main.mexf`` →
    ``<proyecto>``); la segunda, la carpeta del propio documento, para un
    ``.mexf`` suelto que lleva sus recursos al lado.
    """
    if not plan.source_path:
        return [Path.cwd()]
    document_dir = Path(plan.source_path).parent
    root = document_dir.parent if document_dir.name == MEXF_DIRNAME else document_dir
    return [root] if document_dir == root else [root, document_dir]


def _plan_icon_path(plan: ShellPlan) -> Optional[Path]:
    """Archivo del icono declarado, resuelto contra la raíz del proyecto."""
    raw = str(plan.icon or "").strip()
    if not raw:
        return None
    try:
        candidate = Path(raw).expanduser()
        if candidate.is_absolute():
            return candidate if candidate.is_file() else None
        for base in _icon_search_dirs(plan):
            resolved = base / candidate
            if resolved.is_file():
                return resolved
        return None
    except (OSError, ValueError):
        return None


def plan_icon_file(plan: ShellPlan, base_dir: Path | str) -> Path:
    """Ruta del icono del plan dentro del tema ``hicolor`` de *base_dir*."""
    return xdg_paths.icons_dir(ICON_SIZE, root=Path(base_dir)) / (
        f"{_file_stem(plan.identifier)}.png"
    )


def _install_icon(
    plan: ShellPlan, base: Path, stem: str, written: List[str]
) -> str:
    """Publica el icono del plan en ``hicolor`` y devuelve su nombre.

    Los ``.desktop`` y el XML de MIME declaraban la ruta relativa del ``.mexf``
    (``app/app-icon.ico``): en freedesktop un ``Icon=`` con separadores y sin
    ruta absoluta no se resuelve y la asociación, el lanzador y el tipo MIME se
    quedaban con el icono genérico. Se convierte a PNG de ``ICON_SIZE`` px en
    ``icons/hicolor/<size>x<size>/apps`` y se referencia por nombre.
    """
    source = _plan_icon_path(plan)
    if source is None:
        return ""
    destination = plan_icon_file(plan, base)
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
    except OSError:
        return ""
    from lib import linux_icon_handler

    if linux_icon_handler.convert_ico_to_png(
        str(source), str(destination), ICON_SIZE
    ) or (
        linux_icon_handler.is_png_file(source)
        and _copy_png(source, destination)
    ):
        written.append(str(destination))
        return stem
    return ""


def _copy_png(source: Path, destination: Path) -> bool:
    """Copia un PNG ya válido cuando no hay con qué redimensionarlo."""
    try:
        destination.write_bytes(Path(source).read_bytes())
    except OSError:
        return False
    return True


def install_plan(
    plan: ShellPlan,
    *,
    base_dir: Optional[Path | str] = None,
    config_dir: Optional[Path | str] = None,
    platform_name: Optional[str] = None,
    thumbnailer: bool = True,
    command: Optional[Sequence[str]] = None,
) -> Dict[str, List[str]]:
    """Escribe la integración de shell descrita por *plan*.

    Devuelve ``{"written": [...], "skipped": [...]}``; nunca lanza si el
    directorio destino no se puede escribir, informa en ``skipped``.
    ``command`` es la orden real de la aplicación (por omisión,
    :func:`lib.native_shell.app_command`); el ``.mexf`` declara
    ``packagemaker.exe``, que en freedesktop no existe.
    """
    platform_name = platform_name or sys.platform
    written: List[str] = []
    skipped: List[str] = []

    if platform_name.startswith("win"):
        directory = Path(base_dir) if base_dir else Path.cwd()
        try:
            reg = directory / f"{_slug(plan.identifier, 'mexf')}-shell.reg"
            reg.parent.mkdir(parents=True, exist_ok=True)
            reg.write_text(render_registry(plan), encoding="utf-16")
            written.append(str(reg))
        except OSError as exc:
            skipped.append(f"{directory}: {exc}")
        return {"written": written, "skipped": skipped}

    from lib.native_shell import app_command as _app_command

    app_command = list(command) if command is not None else _app_command()
    base = Path(base_dir) if base_dir else xdg_paths.data_home()
    stem = _file_stem(plan.identifier)
    icon_name = _install_icon(plan, base, stem, written)
    try:
        if plan.associations:
            _write(
                base / "mime" / "packages" / f"{stem}.xml",
                render_mime_xml(plan, icon_name=icon_name),
                written,
            )
        for name, content in render_desktop_entries(
            plan, icon_name=icon_name, app_command=app_command
        ).items():
            _write(base / "applications" / name, content, written)
        for name, content in render_servicemenus(
            plan, icon_name=icon_name, app_command=app_command
        ).items():
            _write(base / "kio" / "servicemenus" / name, content, written)
        if plan.environments:
            _write(
                _environment_dir(config_dir) / f"{stem}.conf",
                render_environment_d(plan),
                written,
            )
        if thumbnailer:
            from lib.native_shell import thumbnailer_files, write_thumbnailer

            write_thumbnailer(base / "thumbnailers", command=app_command)
            written.extend(str(path) for path in thumbnailer_files(base / "thumbnailers"))
        for name, content in render_shortcuts(
            plan, icon_name=icon_name, app_command=app_command
        ).items():
            _write(base / "applications" / name, content, written)
    except OSError as exc:
        skipped.append(f"{base}: {exc}")
    return {"written": written, "skipped": skipped}


def install_file(
    path: Path | str,
    *,
    base_dir: Optional[Path | str] = None,
    config_dir: Optional[Path | str] = None,
    platform_name: Optional[str] = None,
    thumbnailer: bool = True,
    command: Optional[Sequence[str]] = None,
) -> tuple[ShellPlan, Dict[str, List[str]]]:
    """Carga el plan de *path* y escribe su integración de shell en un paso.

    Evita que cada llamador repita ``load_shell_plan`` + ``install_plan`` y
    olvide una de las dos partes, como hacía el diálogo de instalación de
    extensiones, que leía el documento como JSON y anunciaba «instalado» sin
    escribir nada.
    """
    plan = load_shell_plan(path)
    return plan, install_plan(
        plan,
        base_dir=base_dir,
        config_dir=config_dir,
        platform_name=platform_name,
        thumbnailer=thumbnailer,
        command=command,
    )


def uninstall_plan(
    plan: ShellPlan,
    *,
    base_dir: Optional[Path | str] = None,
    config_dir: Optional[Path | str] = None,
    platform_name: Optional[str] = None,
    thumbnailer: bool = True,
) -> Dict[str, List[str]]:
    """Retira los ficheros escritos por :func:`install_plan`."""
    platform_name = platform_name or sys.platform
    removed: List[str] = []
    skipped: List[str] = []

    if platform_name.startswith("win"):
        directory = Path(base_dir) if base_dir else Path.cwd()
        reg = directory / f"{_slug(plan.identifier, 'mexf')}-shell.reg"
        try:
            if reg.exists():
                reg.unlink()
                removed.append(str(reg))
        except OSError as exc:
            skipped.append(f"{reg}: {exc}")
        return {"removed": removed, "skipped": skipped}

    from lib.native_shell import thumbnailer_files

    base = Path(base_dir) if base_dir else xdg_paths.data_home()
    stem = _file_stem(plan.identifier)
    targets = [base / "mime" / "packages" / f"{stem}.xml"]
    targets += [base / "applications" / name for name in render_desktop_entries(plan)]
    targets += [base / "kio" / "servicemenus" / name for name in render_servicemenus(plan)]
    targets += [base / "applications" / name for name in render_shortcuts(plan)]
    targets.append(plan_icon_file(plan, base))
    if thumbnailer:
        targets += thumbnailer_files(base / "thumbnailers")
    targets.append(_environment_dir(config_dir) / f"{stem}.conf")
    for target in targets:
        try:
            if target.exists():
                target.unlink()
                removed.append(str(target))
        except OSError as exc:
            skipped.append(f"{target}: {exc}")
    return {"removed": removed, "skipped": skipped}


if __name__ == "__main__":
    import json

    args = sys.argv[1:]
    if args and args[0] == "--plan":
        print(json.dumps(load_shell_plan(args[1]).to_dict(), indent=2, ensure_ascii=False))
        raise SystemExit(0)
    print("uso: -m lib.mexf_shell --plan MEXF", file=sys.stderr)
    raise SystemExit(2)
