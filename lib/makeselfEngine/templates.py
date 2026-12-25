"""
Motor de plantillas para proyectos PackageMaker (dentro de ``makeselfEngine``).
Carga archivos desde src/templates/ y sustituye variables __NOMBRE__.

Es la **autoridad** de la creación/reparación de proyectos. ``lib/template_engine``
queda como fachada de compatibilidad que reexporta desde aquí.
"""

import hashlib
import html
import json
import re
import shutil
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional
from xml.dom import minidom

from lib.file_ops import read_text_tolerant
from lib.makeselfEngine.naming import ProjectNameFormatter

DEFAULT_FOLDERS = ("app", "assets", "config", "docs", "source", "lib")

AGE_RATINGS = {
    "adult": "Adultos +18",
    "mature": "Adultos +18",
    "violence": "Adolescentes +16",
    "teen": "Adolescentes +13",
    "kids": "Ninos +7",
    "family": "Todas las edades",
    "edu": "Todas las edades",
    "education": "Todas las edades",
}


def get_templates_root() -> Path:
    """Raiz de plantillas: repo o bundle PyInstaller (_MEIPASS)."""
    candidates = []
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        candidates.append(Path(sys._MEIPASS) / "src" / "templates")
    # ``lib/makeselfEngine/templates.py`` → tres niveles hasta la raíz del repo.
    here = Path(__file__).resolve().parent.parent.parent
    candidates.append(here / "src" / "templates")
    if getattr(sys, "frozen", False):
        candidates.append(Path(sys.executable).resolve().parent / "src" / "templates")
    for path in candidates:
        if path.is_dir():
            return path
    return candidates[1]


def getversion() -> str:
    return time.strftime("%y.%m-%H.%M")


_PLACEHOLDER_RE = re.compile(r"__([A-Za-z0-9_]+)__")


def _safe_substitute(content: str, variables: Dict[str, str]) -> str:
    """Sustituye __CLAVE__ en una sola pasada.

    Sustituir clave por clave volvía a procesar los marcadores que aparecían
    dentro de un valor ya insertado: un proyecto llamado «Demo __AUTHOR__»
    acababa llamándose «Demo Tester». Los marcadores desconocidos se conservan.
    """

    def _replace(match: "re.Match[str]") -> str:
        key = match.group(1)
        return str(variables[key]) if key in variables else match.group(0)

    return _PLACEHOLDER_RE.sub(_replace, content)


def load_template(relative_path: str) -> str:
    path = get_templates_root() / relative_path.replace("\\", "/")
    if not path.is_file():
        raise FileNotFoundError(f"Plantilla no encontrada: {path}")
    return path.read_text(encoding="utf-8")


def templates_available() -> bool:
    """``True`` si la raíz de plantillas existe y trae el marcador mínimo.

    Se comprueba antes de crear ninguna carpeta: sin plantillas, el flujo
    anterior dejaba un proyecto **vacío** porque ``os.makedirs`` ya había
    creado el directorio y la excepción se silenciaba.
    """
    root = get_templates_root()
    return (root / "project" / "container.marker.template").is_file()


def _escape_xml(value: Any) -> str:
    return html.escape(str(value), quote=True)


def _escape_json(value: Any) -> str:
    return json.dumps(str(value), ensure_ascii=False)[1:-1]


def _escape_rc(value: Any) -> str:
    return str(value).replace("\\", "\\\\").replace('"', '\\"')


# Cada plantilla se renderiza en un formato concreto. Un nombre como
# «Rock & Roll» dejaba ``details.xml`` sin escribir (el XML era inválido) y un
# autor con comillas rompía ``settings.json`` y ``version.res``.
_ESCAPERS = {"xml": _escape_xml, "json": _escape_json, "rc": _escape_rc}


def _escaped_variables(
    variables: Dict[str, str], escape: Optional[str]
) -> Dict[str, str]:
    if not escape:
        return variables
    escaper = _ESCAPERS[escape]
    return {key: escaper(value) for key, value in variables.items()}


def render_template(
    relative_path: str, variables: Dict[str, str], escape: Optional[str] = None
) -> str:
    return _safe_substitute(
        load_template(relative_path), _escaped_variables(variables, escape)
    )


def write_template(
    output_path: Path,
    relative_path: str,
    variables: Dict[str, str],
    escape: Optional[str] = None,
) -> Path:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        render_template(relative_path, variables, escape=escape), encoding="utf-8"
    )
    return output_path


IFLAPP_READER_FILENAME = "iflapp_format.py"


def _iflapp_reader_source() -> Path:
    return Path(__file__).resolve().parent.parent / "blindcubeEngine" / IFLAPP_READER_FILENAME


def _copy_iflapp_reader(project_path: Path, *, overwrite: bool = False) -> Optional[str]:
    """Copia el lector ``.iflapp`` que usa el updater del proyecto (Q-034).

    Es el mismo módulo de biblioteca estándar con el que PackageMaker empaqueta
    y verifica los contenedores, así que cabecera, firma y cifrado no pueden
    divergir.
    """
    source = _iflapp_reader_source()
    target = Path(project_path) / IFLAPP_READER_FILENAME
    if target.exists() and not overwrite:
        return None
    if not source.is_file():
        return None
    shutil.copy2(source, target)
    return str(target.relative_to(project_path))


def _pretty_xml(xml_content: str) -> Optional[str]:
    """Devuelve el XML indentado y sin líneas vacías, o ``None`` si no es válido."""
    try:
        wrapped = xml_content.strip()
        if not wrapped.startswith("<?xml"):
            wrapped = f'<?xml version="1.0" encoding="UTF-8"?>\n{wrapped}'
        reparsed = minidom.parseString(wrapped.encode("utf-8"))
        pretty = reparsed.toprettyxml(indent="  ", encoding="UTF-8").decode("utf-8")
        lines = [line for line in pretty.splitlines() if line.strip()]
        return "\n".join(lines) + "\n"
    except Exception as exc:
        print(f"[template_engine] Error formateando XML: {exc}")
        return None


def save_pretty_xml_from_string(xml_content: str, filepath: Path) -> bool:
    """Formatea XML compatible (indentacion, sin lineas vacias)."""
    pretty = _pretty_xml(xml_content)
    if pretty is None:
        return False
    try:
        filepath.write_text(pretty, encoding="utf-8")
    except Exception as exc:
        print(f"[template_engine] Error escribiendo XML: {exc}")
        return False
    return True


def _make_executable(path: Path) -> None:
    """Marca un guion generado como ejecutable; en Windows es inocuo."""
    try:
        path.chmod(path.stat().st_mode | 0o111)
    except OSError:
        pass


def numeric_version(value: str) -> str:
    """Convierte una versión en los cuatro campos de ``VERSIONINFO``.

    ``1.0.0`` → ``1,0,0,0``. Los campos de ``FILEVERSION``/``PRODUCTVERSION``
    son ``WORD`` (16 bits), así que cada componente se limita a 65535 y los que
    falten se rellenan con cero. Antes la plantilla traía ``5,15,3,0`` fijo y
    todos los proyectos generados declaraban esa versión en Windows.
    """
    numbers = []
    for part in re.findall(r"\d+", str(value or ""))[:4]:
        numbers.append(65535 if len(part) > 5 else min(int(part), 65535))
    numbers.extend([0] * (4 - len(numbers)))
    return ",".join(str(number) for number in numbers)


def detect_rating(app_id: str, name: str) -> str:
    text = f"{app_id} {name}".lower()
    for keyword, rate in AGE_RATINGS.items():
        if keyword in text:
            return rate
    return "Todas las edades"


def _resolve_version(version_base: str):
    """Valida y normaliza la versión escrita por el usuario.

    El campo de versión es libre (``1``, ``v2``, ``1.0.0``...). Antes se pasaba
    tal cual a ``version_components`` y un ``1`` suelto lanzaba ``ValueError``.
    Ahora se normaliza primero a una base ``X.x`` y, si aun así no fuera válida,
    se cae al valor por defecto ``1.0`` en lugar de romper la creación.
    """
    normalized = ProjectNameFormatter.normalize_version_base(version_base)
    try:
        return ProjectNameFormatter.version_components(normalized)
    except ValueError:
        return ProjectNameFormatter.version_components("1.0")


def build_variables(
    publisher: str,
    app_id: str,
    name: str,
    author: str,
    platform: str,
    version_base: str = "1.0.0",
    description: str = "",
    license_year: Optional[str] = None,
    timestamp: Optional[str] = None,
) -> Dict[str, str]:
    """Construye todas las variables __*__ para plantillas de proyecto.

    ``timestamp`` permite fijar la marca temporal; quien crea la carpeta debe
    pasar la misma para que el nombre canónico y los metadatos coincidan.
    """
    publisher_slug = ProjectNameFormatter.normalize_publisher(publisher)
    app_slug = ProjectNameFormatter.normalize_app_id(app_id)
    display_name = name.strip() or app_slug
    author_val = author.strip() or "Unknown"
    plat = ProjectNameFormatter.normalize_platform(platform)

    version_clean, existing_timestamp = _resolve_version(version_base)
    timestamp = timestamp or existing_timestamp or ProjectNameFormatter.get_timestamp()
    version_vso = ProjectNameFormatter.format_version_vso(version_clean, timestamp)
    version_full = ProjectNameFormatter.format_version_full(version_clean, platform, timestamp)

    # La carpeta, los metadatos y el paquete comparten la misma marca temporal.
    folder_key = ProjectNameFormatter.format_project_folder(
        publisher, app_id, version_clean, platform, timestamp
    )
    
    correlation_id = hashlib.sha256(folder_key.encode()).hexdigest()
    rating = detect_rating(app_slug, display_name)
    year = license_year or time.strftime("%Y")
    xte = "exe" if plat in ("Knosthalij", "AlphaCube") else "appImage"
    product_version = version_clean
    # El publisher conserva su capitalización (ley de nombres): ``capitalize()``
    # convertía «JesusQuijada34» en «Jesusquijada34» dentro de ``version.res``.
    company = publisher_slug

    return {
        "PUBLISHER": publisher_slug,
        "APP": app_slug,
        "NAME": display_name,
        "VERSION": version_full,
        "VERSION_VSO": version_vso,
        "VERSION_FULL": version_full,
        "VERSION_BASE": version_clean,
        "AUTHOR": author_val,
        "PLATFORM": plat,
        "DESCRIPTION": description or "Aplicacion creada con PackageMaker",
        "YEAR": year,
        "CORRELATIONID": correlation_id,
        "RATE": rating,
        "HASH": correlation_id,
        "OWNER": author_val,
        "REPO": app_slug,
        "FOLDER": "",  # se rellena por archivo container
        "COMPANY": company,
        "FILE_DESCRIPTION": f"{company} {display_name} by {author_val}",
        "FILE_VERSION": version_full,
        "FILE_VERSION_NUMERIC": numeric_version(version_clean),
        "INTERNAL_NAME": app_slug,
        "LEGAL_COPYRIGHT": f"(c) {company}. All rights reserved.",
        "ORIGINAL_FILENAME": f"{app_slug}.{xte}",
        "PRODUCT_NAME": f"{company} {display_name} {version_full}",
        "PRODUCT_VERSION": product_version,
        "PRODUCT_VERSION_NUMERIC": numeric_version(version_clean),
        "XTE": xte,
        # Nombre canónico completo, para que ninguna capa lo recomponga a mano.
        "FOLDER_NAME": folder_key,
        "TIMESTAMP": timestamp,
    }


def normalize_platform(platform_text: str) -> str:
    """Convierte etiquetas de UI (Windows/Linux/Multi) a plataforma PackageMaker."""
    from lib.platform_detect import normalize_platform as _canonical

    try:
        return _canonical(platform_text)
    except ValueError:
        return platform_text.strip() if platform_text else "Knosthalij"


def _details_root(path: Path) -> Optional[ET.Element]:
    """Raíz de un ``details.xml`` escrito por el usuario, con su codificación.

    ``ET.parse(path)`` resuelve la codificación por los bytes, pero un archivo
    guardado por un editor como «UTF-8 con BOM» o «Unicode» (UTF-16) conserva la
    declaración ``encoding="utf-8"`` de la plantilla y el analizador aborta con
    «encoding specified in the XML declaration is incorrect». Decodificarlo con
    ``read_text_tolerant`` y analizar el texto evita el desajuste.
    """
    try:
        return ET.fromstring(read_text_tolerant(path))
    except (ET.ParseError, OSError, ValueError):
        return None


def _preserve_details_extras(raw: str, existing_path: Path) -> str:
    """Añade a *raw* las etiquetas propias que ya tenía ``details.xml``.

    La plantilla sólo conoce los campos canónicos. Al reparar un proyecto sano
    no se deben perder los metadatos añadidos por el autor (``homepage``,
    ``email``…), así que se conservan las etiquetas que la plantilla no escribe.
    """
    try:
        if not existing_path.is_file():
            return raw
        old_root = _details_root(existing_path)
        new_root = ET.fromstring(raw)
    except (ET.ParseError, OSError):
        return raw
    if old_root is None:
        return raw
    known = {child.tag for child in new_root}
    extras = [child for child in old_root if child.tag and child.tag not in known]
    if not extras:
        return raw
    for child in extras:
        new_root.append(child)
    return ET.tostring(new_root, encoding="unicode")


def _details_xml_raw(project_path: Path, variables: Dict[str, str]) -> str:
    """XML sin formatear de ``details.xml``, con las etiquetas propias intactas."""
    raw = render_template("project/details.xml.template", variables, escape="xml")
    return _preserve_details_extras(raw, Path(project_path) / "details.xml")


def render_details_xml(project_path: Path, variables: Dict[str, str]) -> Optional[str]:
    """XML formateado de ``details.xml``, conservando las etiquetas propias."""
    return _pretty_xml(_details_xml_raw(project_path, variables))


def write_details_xml(project_path: Path, variables: Dict[str, str]) -> bool:
    """Escribe details.xml formateado desde plantilla."""
    return save_pretty_xml_from_string(
        _details_xml_raw(project_path, variables),
        Path(project_path) / "details.xml",
    )


def create_project_from_templates(
    project_path: Path,
    publisher: str,
    app_id: str,
    name: str,
    author: str,
    platform: str,
    version_base: str = "1.0.0",
    description: str = "",
    timestamp: Optional[str] = None,
    progress: Optional[Callable[[int, int], None]] = None,
) -> Dict[str, Any]:
    """
    Crea un proyecto completo usando plantillas en src/templates/.
    Retorna metadatos del proyecto creado.

    ``timestamp`` fija la marca temporal; pásalo junto con el nombre de carpeta
    para que ``details.xml`` y el directorio compartan el mismo sufijo.
    """
    project_path = Path(project_path)
    # Validar las plantillas antes de tocar el disco: si faltan, no debe quedar
    # una carpeta vacía (bug de "proyectos vacíos").
    if not templates_available():
        raise FileNotFoundError(
            f"No se encontraron las plantillas de proyecto en {get_templates_root()}"
        )
    project_path.mkdir(parents=True, exist_ok=True)

    variables = build_variables(
        publisher, app_id, name, author, platform, version_base, description,
        timestamp=timestamp,
    )
    created: List[str] = []

    mappings = [
        ("project/main.py.template", project_path / f"{variables['APP']}.py", None),
        ("project/README.md.template", project_path / "README.md", None),
        ("project/LICENSE.template", project_path / "LICENSE", None),
        ("project/updater.py.template", project_path / "updater.py", None),
        ("project/autorun.bat.template", project_path / "autorun.bat", None),
        ("project/autorun.template", project_path / "autorun", None),
        ("project/storedetail.template", project_path / ".storedetail", None),
        ("project/version.res.template", project_path / "version.res", "rc"),
        (
            "config/settings.json.template",
            project_path / "config" / "settings.json",
            "json",
        ),
        (
            "lib/requirements.txt.template",
            project_path / "lib" / "requirements.txt",
            None,
        ),
        ("docs/index.html.template", project_path / "docs" / "index.html", None),
    ]

    if variables["PLATFORM"] in ("Knosthalij", "AlphaCube"):
        mappings.append(
            (
                "project/manifest.res.template",
                project_path / "manifest.res",
                None,
            )
        )

    reader_expected = _iflapp_reader_source().is_file()
    total = len(DEFAULT_FOLDERS) + len(mappings) + int(reader_expected) + 1

    def _report() -> None:
        if progress is not None:
            progress(len(created), total)

    for folder in DEFAULT_FOLDERS:
        (project_path / folder).mkdir(exist_ok=True)
        marker_vars = {**variables, "FOLDER": folder}
        marker_path = project_path / folder / f".{folder}-container"
        marker_path.write_text(
            render_template("project/container.marker.template", marker_vars),
            encoding="utf-8",
        )
        created.append(str(marker_path.relative_to(project_path)))
        _report()

    for rel_template, out_path, escape in mappings:
        write_template(out_path, rel_template, variables, escape=escape)
        created.append(str(out_path.relative_to(project_path)))
        _report()

    reader = _copy_iflapp_reader(project_path, overwrite=True)
    if reader:
        created.append(reader)
        _report()

    (project_path / "assets" / ".assets-container").touch(exist_ok=True)
    (project_path / "app" / ".app-container").touch(exist_ok=True)
    _make_executable(project_path / "autorun")

    # Un proyecto sin ``details.xml`` no cumple la estructura obligatoria y el
    # build falla después con un error confuso: no se informa de éxito.
    if not write_details_xml(project_path, variables):
        raise OSError(
            f"No se pudo escribir details.xml en {project_path}"
        )
    created.append("details.xml")
    _report()

    return {
        "path": str(project_path),
        "variables": variables,
        "files": created,
        "hash": variables["CORRELATIONID"],
    }


def _existing_timestamp(project_path: Path) -> Optional[str]:
    """Recupera la marca temporal ya usada por el proyecto.

    La reparación regenera ``details.xml``; si genera una marca nueva, la carpeta
    y los metadatos dejan de compartir timestamp y el proyecto incumple la ley
    de nombres canónicos.
    """
    parsed = ProjectNameFormatter.parse_project_folder(project_path.name)
    if parsed:
        return parsed.get("timestamp")

    details_path = project_path / "details.xml"
    if not details_path.is_file():
        return None
    root = _details_root(details_path)
    if root is None:
        return None
    try:
        _, timestamp = ProjectNameFormatter.version_components(
            (root.findtext("version") or "").strip()
        )
        return timestamp
    except (ET.ParseError, ValueError, OSError):
        return None


def _existing_details_fields(project_path: Path) -> Dict[str, str]:
    """Lee los campos de ``details.xml`` antes de que la reparación lo reescriba.

    La reparación regenera el archivo desde plantilla; los datos que escribió
    el usuario (``description``) y los que datan el proyecto (``year``) deben
    sobrevivir en lugar de perderse.
    """
    details_path = Path(project_path) / "details.xml"
    if not details_path.is_file():
        return {}
    root = _details_root(details_path)
    if root is None:
        return {}
    return {child.tag: (child.text or "").strip() for child in root if child.tag}


def _json_object_readable(path: Path) -> bool:
    """True si *path* es un JSON con forma de objeto.

    ``config/settings.json`` truncado o con una lista en la raíz es ilegible
    para el build («No se pudo leer config/settings.json») y no contiene nada
    que conservar, así que la reparación lo reconstruye desde la plantilla.
    """
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return False
    return isinstance(payload, dict)


def repair_project_from_templates(
    project_path: Path,
    publisher: str,
    app_id: str,
    name: str,
    author: str,
    platform: str,
    version_base: str = "1.0.0",
    description: Optional[str] = None,
    timestamp: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Repara un proyecto existente: restaura carpetas, details.xml y archivos faltantes
    usando plantillas en src/templates/ (no sobrescribe scripts existentes salvo XML).

    ``timestamp`` permite fijar la marca temporal; sin él se conserva la del
    proyecto para que ``details.xml`` siga coincidiendo con el nombre de carpeta.
    ``description`` sólo se reemplaza si se pasa explícitamente: sin él se
    conserva la del proyecto, porque reparar no debe borrar metadatos del autor.
    """
    project_path = Path(project_path)
    plat = normalize_platform(platform)
    existing = _existing_details_fields(project_path)
    timestamp = timestamp or _existing_timestamp(project_path)
    description = (description or existing.get("description") or "").strip()
    variables = build_variables(
        publisher,
        app_id,
        name,
        author,
        plat,
        version_base,
        description,
        license_year=existing.get("year") or None,
        timestamp=timestamp,
    )
    repaired: List[str] = []

    for folder in DEFAULT_FOLDERS:
        folder_path = project_path / folder
        folder_path.mkdir(parents=True, exist_ok=True)
        marker_path = folder_path / f".{folder}-container"
        if not marker_path.exists():
            marker_vars = {**variables, "FOLDER": folder}
            marker_path.write_text(
                render_template("project/container.marker.template", marker_vars),
                encoding="utf-8",
            )
            repaired.append(str(marker_path.relative_to(project_path)))

    details_path = project_path / "details.xml"
    rendered = render_details_xml(project_path, variables)
    if rendered is None:
        raise OSError(
            f"No se pudo escribir details.xml en {project_path}"
        )
    # Un ``details.xml`` guardado como «UTF-8 con BOM» o en UTF-16 se reescribe
    # en la forma canónica: ``read_text(encoding="utf-8")`` lanzaba
    # ``UnicodeDecodeError`` —que no es ``OSError``— y abortaba la reparación
    # justo en el archivo que la reparación reconstruye.
    current = None
    try:
        raw = details_path.read_bytes()
    except OSError:
        raw = None
    if raw is not None:
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            text = None
        if text is not None and not text.startswith("\ufeff"):
            current = text.replace("\r\n", "\n").replace("\r", "\n")
    # Reescribir un details.xml idéntico marcaba el proyecto como reparado y
    # actualizaba su mtime, que es el que ordena la recencia en locate_project():
    # reparar un proyecto viejo lo convertía en el «más reciente».
    if current != rendered:
        details_path.write_text(rendered, encoding="utf-8")
        repaired.append("details.xml")

    optional_files = [
        ("project/main.py.template", project_path / f"{variables['APP']}.py", None),
        ("project/README.md.template", project_path / "README.md", None),
        ("project/LICENSE.template", project_path / "LICENSE", None),
        ("project/updater.py.template", project_path / "updater.py", None),
        ("project/autorun.bat.template", project_path / "autorun.bat", None),
        ("project/autorun.template", project_path / "autorun", None),
        ("project/storedetail.template", project_path / ".storedetail", None),
        ("project/version.res.template", project_path / "version.res", "rc"),
        (
            "config/settings.json.template",
            project_path / "config" / "settings.json",
            "json",
        ),
        (
            "lib/requirements.txt.template",
            project_path / "lib" / "requirements.txt",
            None,
        ),
    ]
    if variables["PLATFORM"] in ("Knosthalij", "AlphaCube"):
        optional_files.append(
            ("project/manifest.res.template", project_path / "manifest.res", None)
        )

    for rel_template, out_path, escape in optional_files:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        damaged_json = (
            escape == "json"
            and out_path.exists()
            and not _json_object_readable(out_path)
        )
        if damaged_json or not out_path.exists():
            write_template(out_path, rel_template, variables, escape=escape)
            repaired.append(str(out_path.relative_to(project_path)))

    reader = _copy_iflapp_reader(project_path)
    if reader:
        repaired.append(reader)

    autorun_path = project_path / "autorun"
    if autorun_path.is_file():
        _make_executable(autorun_path)

    docs_path = project_path / "docs" / "index.html"
    docs_path.parent.mkdir(parents=True, exist_ok=True)
    if not docs_path.exists() or docs_path.stat().st_size < 500:
        write_template(docs_path, "docs/index.html.template", variables)
        repaired.append(str(docs_path.relative_to(project_path)))

    for folder in DEFAULT_FOLDERS:
        touch = project_path / folder / f".{folder}-container"
        touch.parent.mkdir(parents=True, exist_ok=True)
        if not touch.exists():
            touch.touch()
            repaired.append(str(touch.relative_to(project_path)))

    return {
        "path": str(project_path),
        "variables": variables,
        "files": repaired,
        "hash": variables["CORRELATIONID"],
    }
