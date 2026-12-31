"""Parser seguro y versionado para extensiones ``.mexf``.

El formato YAML v1 es declarativo: los comandos se representan como argv y no
se ejecutan durante el parseo. Los documentos JSON históricos se detectan y se
pueden migrar explícitamente, sin cambiar su significado silenciosamente.
"""
from __future__ import annotations

import base64
import copy
import datetime
import json
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Literal

from lib.file_ops import read_text_tolerant

try:
    import yaml
except ImportError:  # pragma: no cover - mensaje de entorno
    yaml = None


class MexfError(ValueError):
    """Error de sintaxis o contrato de un documento .mexf."""


@dataclass(frozen=True)
class Diagnostic:
    message: str
    path: str = ""
    severity: str = "error"


@dataclass(frozen=True)
class MexfDocument:
    data: Dict[str, Any]
    source_format: Literal["yaml-v1", "legacy-json"]
    source_path: str = ""

    @property
    def metadata(self) -> Dict[str, Any]:
        return self.data.get("metadata", {})


def _classify_mexf_text(raw: str) -> Literal["yaml-v1", "legacy-json", "unknown"]:
    """Clasifica el texto de un ``.mexf`` sin volver a leer el archivo.

    ``legacy-json`` exige que el texto sea JSON real: un YAML con las mismas
    claves (``extensions``/``file_associations``/``context_menus``) no se puede
    entregar a ``json.loads`` y debe quedarse en ``unknown``.
    """
    is_json = True
    try:
        value = json.loads(raw)
    except json.JSONDecodeError:
        is_json = False
        if yaml is None:
            return "unknown"
        try:
            value = yaml.safe_load(raw)
        except Exception:
            return "unknown"
    if not isinstance(value, dict):
        return "unknown"
    if value.get("format") == "mexf" and value.get("version") == 1:
        return "yaml-v1"
    if is_json and any(k in value for k in ("extensions", "file_associations", "context_menus")):
        return "legacy-json"
    return "unknown"


def _describe_unknown_format(raw: str) -> str:
    """Motivo concreto por el que un ``.mexf`` no se reconoce.

    «Formato desconocido» no ayuda a corregir un documento editado a mano: el
    usuario no sabe si el YAML está mal, si el archivo está vacío o si falta
    ``version: 1``. El prefijo se conserva para no romper los mensajes ya
    conocidos.
    """
    prefix = "Formato .mexf desconocido"
    try:
        value = json.loads(raw)
    except json.JSONDecodeError:
        if yaml is None:
            return f"{prefix}: no es JSON y PyYAML no está instalado."
        try:
            value = yaml.safe_load(raw)
        except yaml.YAMLError as exc:
            mark = getattr(exc, "problem_mark", None)
            problem = getattr(exc, "problem", None) or str(exc).splitlines()[0]
            if mark is not None:
                return (
                    f"{prefix}: YAML no válido en la línea {mark.line + 1},"
                    f" columna {mark.column + 1}: {problem}"
                )
            return f"{prefix}: YAML no válido: {problem}"
    if value is None:
        return f"{prefix}: el documento está vacío."
    if not isinstance(value, dict):
        return (
            f"{prefix}: la raíz debe ser un objeto YAML,"
            f" no {type(value).__name__}."
        )
    declared = value.get("format")
    if declared != "mexf":
        if declared is None:
            return f"{prefix}: falta `format: mexf`."
        return f"{prefix}: `format: {declared}`; se esperaba `format: mexf`."
    version = value.get("version")
    if isinstance(version, str):
        return (
            f"{prefix}: `version: '{version}'` es texto;"
            " se esperaba el número 1 sin comillas."
        )
    if version is None:
        return f"{prefix}: falta `version: 1`."
    return f"{prefix}: `version: {version}`; se esperaba `version: 1`."


def detect_mexf_format(path: Path | str) -> Literal["yaml-v1", "legacy-json", "unknown"]:
    try:
        raw = read_text_tolerant(path)
    except (UnicodeDecodeError, OSError):
        return "unknown"
    return _classify_mexf_text(raw)


def _require_mapping(value: Any, name: str) -> Dict[str, Any]:
    if not isinstance(value, dict):
        raise MexfError(f"{name} debe ser un objeto YAML.")
    return value


def _json_safe(value: Any, _active: set | None = None) -> Any:
    """Normaliza un valor YAML a tipos serializables como JSON.

    ``yaml.safe_load`` produce objetos que ``json.dumps`` no sabe escribir
    (fechas, ``set``, ``bytes``, tuplas) y admite alias recursivos que JSON no
    puede representar. El contenedor ``.mexf`` es JSON canónico, así que el
    documento se normaliza al leerlo en vez de fallar al empaquetarlo.
    """
    if _active is None:
        _active = set()
    if isinstance(value, dict):
        marker = id(value)
        if marker in _active:
            raise MexfError("El documento .mexf contiene una referencia circular.")
        _active.add(marker)
        try:
            return {str(key): _json_safe(item, _active) for key, item in value.items()}
        finally:
            _active.discard(marker)
    if isinstance(value, (list, tuple)):
        marker = id(value)
        if marker in _active:
            raise MexfError("El documento .mexf contiene una referencia circular.")
        _active.add(marker)
        try:
            return [_json_safe(item, _active) for item in value]
        finally:
            _active.discard(marker)
    if isinstance(value, (set, frozenset)):
        marker = id(value)
        if marker in _active:
            raise MexfError("El documento .mexf contiene una referencia circular.")
        _active.add(marker)
        try:
            items = [_json_safe(item, _active) for item in value]
        finally:
            _active.discard(marker)
        return sorted(items, key=repr)
    if isinstance(value, (datetime.datetime, datetime.date, datetime.time)):
        return value.isoformat()
    if isinstance(value, (bytes, bytearray)):
        return base64.b64encode(bytes(value)).decode("ascii")
    if isinstance(value, float) and not math.isfinite(value):
        # JSON no admite NaN/Infinity (YAML ``.nan``/``.inf`` o ``1e400`` en
        # el JSON legacy): se conserva el texto del escalar para que la salida
        # ``--shell-plan-json`` y el ``.mexf`` canónico sigan siendo JSON válido.
        return str(value)
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


_ABSOLUTE_ASSET_RE = re.compile(r"^(?:[A-Za-z]:|[\\/])")


def is_absolute_asset_path(path: Any) -> bool:
    """``True`` si la ruta de un asset es absoluta o relativa a una unidad.

    Los assets viajan dentro del paquete con una ruta relativa a la raíz del
    proyecto. Una ruta absoluta no es portable y, al preparar el staging,
    ``Path.join`` la deja mandar: el archivo se copiaba sobre sí mismo y no
    entraba en el ``.asksome``.
    """
    return bool(_ABSOLUTE_ASSET_RE.match(str(path or "").strip()))


def _describe_value(value: Any) -> str:
    """Cómo se leyó un escalar, para que el diagnóstico diga qué corregir."""
    if isinstance(value, bool):
        return f"el booleano {value}"
    if isinstance(value, (int, float)):
        return f"el número {value}"
    if isinstance(value, list):
        return "una lista"
    if isinstance(value, dict):
        return "un objeto"
    return f"{type(value).__name__} {value!r}"


def _is_scalar(value: Any) -> bool:
    return isinstance(value, (str, int, float, bool))


#: Campos de una asociación que acaban tal cual en el ``.desktop``, el XML de
#: MIME o el ``.reg``; cada tupla son los alias aceptados, el primero canónico.
_ASSOCIATION_TEXT_FIELDS = (
    ("extension", "ext"),
    ("mime_type",),
    ("prog_id", "progid"),
    ("description",),
    ("default_icon", "icon"),
    ("open_command",),
)
_CONTEXT_MENU_TEXT_FIELDS = (("target",), ("label", "name"), ("command", "exec"), ("icon",))
_CONTEXT_MENU_REQUIRED = (("label", "name"), ("command", "exec"))


def _first_present(item: Dict[str, Any], aliases) -> tuple:
    for key in aliases:
        if item.get(key) is not None:
            return key, item[key]
    return aliases[0], None


def _check_text_field(
    item: Dict[str, Any],
    aliases,
    path: str,
    diagnostics: List[Diagnostic],
    *,
    required: bool = False,
) -> None:
    """Diagnostica un campo que el plan convierte con ``str()``.

    ``str()`` acepta cualquier valor, así que una lista o un número se
    convertían en texto y acababan en el ``.desktop`` instalado
    (``Exec=[1, 2]``) en lugar de avisar.
    """
    key, value = _first_present(item, aliases)
    if value is None:
        if required:
            diagnostics.append(Diagnostic(f"cada entrada necesita {aliases[0]}.", path))
        return
    if not isinstance(value, str):
        diagnostics.append(
            Diagnostic(
                f"{path}.{key} debe ser texto entre comillas;"
                f" se leyó {_describe_value(value)}.",
                f"{path}.{key}",
            )
        )
    elif required and not value.strip():
        diagnostics.append(Diagnostic(f"{path}.{key} no puede estar vacío.", f"{path}.{key}"))


def _check_simple_value(value: Any, path: str, diagnostics: List[Diagnostic]) -> None:
    """Diagnostica un valor que acaba en un archivo de entorno o del registro.

    ``str()`` convierte una lista en su ``repr`` y un valor vacío en ``None``,
    así que ``IPM_HOME: [1, 2]`` dejaba ``IPM_HOME=['1', '2']`` y
    ``IPM_HOME:`` dejaba ``IPM_HOME=None`` en ``environment.d``.
    """
    if value is None:
        diagnostics.append(Diagnostic(f"{path} no puede estar vacío.", path))
    elif not _is_scalar(value):
        diagnostics.append(
            Diagnostic(
                f"{path} debe ser un valor simple; se leyó {_describe_value(value)}.",
                path,
            )
        )


def _validate_shell_sections(data: Dict[str, Any], diagnostics: List[Diagnostic]) -> None:
    """Valida las entradas de las secciones que genera la integración de shell.

    ``plan_from_document()`` normaliza con ``str()`` y descarta lo que no
    reconoce (una entrada que no es un objeto, una asociación sin extensión, un
    menú sin comando), así que un error de escritura se convertía en «no hay
    nada que instalar» sin aviso: el documento declaraba la asociación y el tipo
    de archivo no quedaba asociado a nada (R-8a5f2c14).
    """
    for section in ("file_associations", "context_menus", "registry"):
        if section not in data:
            continue
        entries = data[section]
        if not isinstance(entries, list):
            diagnostics.append(Diagnostic(f"{section} debe ser una lista.", section))
            continue
        for index, item in enumerate(entries):
            path = f"{section}[{index}]"
            if not isinstance(item, dict):
                diagnostics.append(
                    Diagnostic(
                        "cada entrada debe ser un objeto YAML;"
                        f" se leyó {_describe_value(item)}.",
                        path,
                    )
                )
                continue
            if section == "file_associations":
                for aliases in _ASSOCIATION_TEXT_FIELDS:
                    _check_text_field(
                        item,
                        aliases,
                        path,
                        diagnostics,
                        required=aliases == ("extension", "ext"),
                    )
            elif section == "context_menus":
                for aliases in _CONTEXT_MENU_TEXT_FIELDS:
                    _check_text_field(
                        item,
                        aliases,
                        path,
                        diagnostics,
                        required=aliases in _CONTEXT_MENU_REQUIRED,
                    )
                _check_text_field(item, ("extension",), path, diagnostics)
                extensions = item.get("extensions")
                if extensions is not None and not isinstance(extensions, list):
                    diagnostics.append(
                        Diagnostic(
                            f"{path}.extensions debe ser una lista.",
                            f"{path}.extensions",
                        )
                    )
                elif isinstance(extensions, list):
                    for position, value in enumerate(extensions):
                        if not isinstance(value, str):
                            diagnostics.append(
                                Diagnostic(
                                    f"{path}.extensions[{position}] debe ser texto"
                                    f" entre comillas; se leyó {_describe_value(value)}.",
                                    f"{path}.extensions[{position}]",
                                )
                            )
            else:
                _check_text_field(item, ("path",), path, diagnostics, required=True)
                values = item.get("values")
                if values is not None and not isinstance(values, dict):
                    diagnostics.append(
                        Diagnostic(f"{path}.values debe ser un objeto.", f"{path}.values")
                    )
                elif isinstance(values, dict):
                    for key, value in values.items():
                        _check_simple_value(value, f"{path}.values[{key}]", diagnostics)
    environments = data.get("environments")
    if isinstance(environments, dict):
        for key, value in environments.items():
            _check_simple_value(value, f"environments.{key}", diagnostics)


def validate_mexf(data: Dict[str, Any], *, project_root: Path | None = None) -> List[Diagnostic]:
    diagnostics: List[Diagnostic] = []
    if data.get("format") != "mexf":
        diagnostics.append(Diagnostic("format debe ser 'mexf'.", "format"))
    if data.get("version") != 1:
        diagnostics.append(Diagnostic("version debe ser 1.", "version"))
    try:
        metadata = _require_mapping(data.get("metadata"), "metadata")
        for key in ("id", "name", "version"):
            path = f"metadata.{key}"
            value = metadata.get(key)
            if value is None:
                diagnostics.append(Diagnostic(f"{path} es obligatorio.", path))
            elif not isinstance(value, str):
                # ``version: 1.0`` sin comillas es el error más común: el YAML
                # lo lee como número y el mensaje decía que faltaba el campo.
                diagnostics.append(
                    Diagnostic(
                        f"{path} debe ser texto entre comillas;"
                        f" se leyó {_describe_value(value)}.",
                        path,
                    )
                )
            elif not value.strip():
                diagnostics.append(Diagnostic(f"{path} no puede estar vacío.", path))
    except MexfError as exc:
        diagnostics.append(Diagnostic(str(exc), "metadata"))
    ids = set()
    for section in ("triggers", "commands"):
        values = data.get(section, [])
        if not isinstance(values, list):
            diagnostics.append(Diagnostic(f"{section} debe ser una lista.", section))
            continue
        for index, item in enumerate(values):
            if not isinstance(item, dict) or not isinstance(item.get("id"), str):
                diagnostics.append(Diagnostic("cada entrada necesita un id.", f"{section}[{index}]"))
                continue
            if item["id"] in ids:
                diagnostics.append(Diagnostic(f"id duplicado: {item['id']}", f"{section}[{index}].id"))
            ids.add(item["id"])
            if section == "commands" and not isinstance(item.get("executable"), str):
                diagnostics.append(Diagnostic("command.executable es obligatorio.", f"{section}[{index}]"))
            if section == "commands" and not isinstance(item.get("args", []), list):
                diagnostics.append(Diagnostic("command.args debe ser una lista argv.", f"{section}[{index}].args"))
    for section in ("shortcuts", "environments", "runtime"):
        if section in data and not isinstance(data[section], dict):
            diagnostics.append(Diagnostic(f"{section} debe ser un objeto.", section))
    _validate_shell_sections(data, diagnostics)
    assets = data.get("assets", [])
    if not isinstance(assets, list):
        diagnostics.append(Diagnostic("assets debe ser una lista.", "assets"))
    elif project_root:
        root = project_root.resolve()
        for index, item in enumerate(assets):
            if not isinstance(item, dict) or not isinstance(item.get("path"), str):
                diagnostics.append(Diagnostic("cada asset necesita path.", f"assets[{index}]"))
                continue
            if not item["path"].strip():
                diagnostics.append(Diagnostic("cada asset necesita path.", f"assets[{index}].path"))
                continue
            if is_absolute_asset_path(item["path"]):
                diagnostics.append(
                    Diagnostic(
                        "asset con ruta absoluta; usa una ruta relativa al proyecto.",
                        f"assets[{index}].path",
                    )
                )
                continue
            if any(ord(char) < 32 for char in item["path"]):
                diagnostics.append(
                    Diagnostic(
                        "asset con caracteres de control en la ruta.",
                        f"assets[{index}].path",
                    )
                )
                continue
            try:
                candidate = (root / item["path"]).resolve()
            except (OSError, ValueError):
                diagnostics.append(
                    Diagnostic(
                        "asset con una ruta no válida.",
                        f"assets[{index}].path",
                    )
                )
                continue
            if root not in candidate.parents and candidate != root:
                diagnostics.append(Diagnostic("asset fuera de la raíz del proyecto.", f"assets[{index}].path"))
    return diagnostics


def _load_v1_document(raw: str) -> Any:
    """Documento YAML v1 desde el texto; el JSON canónico no necesita PyYAML."""
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        pass
    if yaml is None:
        raise MexfError("PyYAML es necesario para leer .mexf YAML.")
    return yaml.safe_load(raw)


def parse_mexf(path: Path | str, *, project_root: Path | None = None) -> MexfDocument:
    source = Path(path)
    try:
        raw = read_text_tolerant(source)
    except OSError as exc:
        raise MexfError(f"No se pudo leer el documento .mexf {source}: {exc}") from exc
    fmt = _classify_mexf_text(raw)
    if fmt == "legacy-json":
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise MexfError(f"El documento .mexf JSON no es válido: {exc}") from exc
        if not isinstance(data, dict):
            raise MexfError("El documento .mexf debe ser un objeto JSON.")
        return MexfDocument(_json_safe(_legacy_to_v1(data)), "legacy-json", str(source))
    if fmt != "yaml-v1":
        if yaml is None:
            raise MexfError("PyYAML es necesario para leer .mexf YAML.")
        raise MexfError(_describe_unknown_format(raw))
    data = _load_v1_document(raw)
    if not isinstance(data, dict):
        raise MexfError("El documento .mexf debe ser un objeto YAML.")
    data = _json_safe(data)
    # Los assets se resuelven por defecto contra el directorio del propio
    # documento; el compilador pasa la raíz real del proyecto.
    errors = validate_mexf(data, project_root=project_root or source.parent)
    if errors:
        raise MexfError("; ".join(f"{e.path}: {e.message}" for e in errors))
    return MexfDocument(data, "yaml-v1", str(source))


def _legacy_list(value: Any) -> List[Any]:
    return value if isinstance(value, list) else []


def _legacy_to_v1(data: Dict[str, Any]) -> Dict[str, Any]:
    metadata = {
        "id": str(data.get("app_id") or "legacy.mexf"),
        "name": str(data.get("app_name") or "Legacy MEXF"),
        "version": str(data.get("version") or "1.0"),
    }
    commands = []
    for item in _legacy_list(data.get("shell_commands")):
        if isinstance(item, dict) and item.get("name") and item.get("path"):
            commands.append({"id": str(item["name"]), "executable": str(item["path"]), "args": []})
    associations = data.get("file_associations", data.get("extensions", []))
    shortcuts = data.get("shortcuts", {})
    return {"format": "mexf", "version": 1, "metadata": metadata, "runtime": {"launcher": "argv"}, "triggers": [], "commands": commands, "file_associations": copy.deepcopy(_legacy_list(associations)), "context_menus": copy.deepcopy(_legacy_list(data.get("context_menus"))), "shortcuts": copy.deepcopy(shortcuts if isinstance(shortcuts, dict) else {}), "environments": {}, "assets": []}


def canonicalize_mexf(document: MexfDocument | Dict[str, Any]) -> bytes:
    data = document.data if isinstance(document, MexfDocument) else document
    return json.dumps(_json_safe(data), ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def migrate_legacy_mexf(path: Path | str, output_path: Path | str) -> Path:
    document = parse_mexf(path)
    if document.source_format != "legacy-json":
        raise MexfError("Sólo se pueden migrar documentos JSON legacy.")
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    if yaml is None:
        raise MexfError("PyYAML es necesario para escribir la migración YAML.")
    target.write_text(yaml.safe_dump(document.data, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return target
