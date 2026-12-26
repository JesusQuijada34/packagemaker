# -*- coding: utf-8 -*-
"""Localiza proyectos de PackageMaker leyendo sus metadatos.

El nombre de la carpeta lleva la marca temporal del momento de creación, así que
reconstruirlo a mano (``publisher.app.v1.0-...``) casi nunca coincide con el
proyecto real. En vez de adivinar el nombre, este módulo recorre ``base_dir`` y
lee ``details.xml`` de cada candidato.

Cuando la carpeta ya sigue la ley canónica, su nombre es la identidad que el
usuario ve y la que teclea en la CLI. Se usa esa identidad primero y se cae a
``details.xml`` solo para carpetas antiguas o no canónicas; así se puede reparar
un proyecto cuyos metadatos son precisamente los que están mal.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from lib.file_ops import list_directory, path_is_dir, path_is_file, read_xml_tolerant
from lib.projectNameFormatter import ProjectNameFormatter


def read_metadata(details_path: Path) -> Dict[str, str]:
    """Devuelve los metadatos de un ``details.xml`` o ``{}`` si no se puede leer."""
    try:
        root = read_xml_tolerant(details_path)
    except (OSError, ET.ParseError):
        return {}
    return {
        "publisher": (root.findtext("publisher") or root.findtext("empresa") or "").strip(),
        "app": (root.findtext("app") or root.findtext("name") or "").strip(),
        "platform": (root.findtext("platform") or root.findtext("plataforma") or "").strip(),
        "version": (root.findtext("version") or "").strip(),
    }


def iter_projects(base_dir) -> List[Tuple[Path, Dict[str, str]]]:
    """Lista ``(carpeta, metadatos)`` de cada subcarpeta con ``details.xml``."""
    base = Path(base_dir)
    if not path_is_dir(base):
        return []
    projects = []
    for item in list_directory(base):
        details = item / "details.xml"
        if path_is_dir(item) and path_is_file(details):
            projects.append((item, read_metadata(details)))
    return projects


# Carpetas que nunca son proyectos "crudos": salidas de compiladores, cachés y
# entornos virtuales. Listarlas en el gestor confundía artefactos con proyectos.
BUILD_ARTIFACT_DIRS = frozenset({
    "build", "dist", "releases", "out", "target", "__pycache__",
    "node_modules", "venv", "env", ".venv", ".git", ".idea", ".vscode",
    "site-packages", "htmlcov", ".pytest_cache", ".mypy_cache",
})
BUILD_ARTIFACT_SUFFIXES = (".build", ".onefile-build", ".dist", ".build-cache")


def is_project_directory(path) -> bool:
    """``True`` si *path* parece un proyecto fuente listable por el gestor."""
    candidate = Path(path)
    if not path_is_dir(candidate):
        return False
    name = candidate.name
    if name.startswith("."):
        return False
    if name.lower() in BUILD_ARTIFACT_DIRS:
        return False
    if name.endswith(BUILD_ARTIFACT_SUFFIXES):
        return False
    return path_is_file(candidate / "details.xml")


def list_projects(base_dir) -> List[Path]:
    """Proyectos fuente de ``base_dir``, excluyendo artefactos de compilación."""
    base = Path(base_dir)
    if not path_is_dir(base):
        return []
    return [item for item in list_directory(base) if is_project_directory(item)]


def _identity(path: Path, meta: Dict[str, str]) -> Tuple[str, str]:
    """Identidad del proyecto: nombre canónico de carpeta o, si no, metadatos."""
    parsed = ProjectNameFormatter.parse_project_folder(path.name)
    if parsed:
        return parsed["publisher"], parsed["app"]
    return meta.get("publisher", ""), meta.get("app", "")


def _folder_platform(path: Path, meta: Dict[str, str]) -> str:
    """Plataforma de la carpeta canónica, con los metadatos como respaldo.

    El nombre canónico lleva el sufijo de plataforma; un ``details.xml``
    antiguo puede no declararlo. Si se compara sólo contra los metadatos, el
    proyecto no se encuentra al pedir la plataforma aunque la carpeta la
    identifique (misma razón por la que publisher y app salen del nombre).
    """
    parsed = ProjectNameFormatter.parse_project_folder(path.name)
    if parsed and parsed.get("platform"):
        return parsed["platform"]
    return meta.get("platform", "")


def _norm_publisher(value) -> str:
    try:
        return ProjectNameFormatter.normalize_publisher(str(value or "")).lower()
    except ValueError:
        return str(value or "").strip().lower()


def _norm_app(value) -> str:
    try:
        return ProjectNameFormatter.normalize_app_id(str(value or ""))
    except ValueError:
        return str(value or "").strip().lower()


def _norm_platform(value) -> str:
    try:
        return ProjectNameFormatter.normalize_platform(str(value or ""))
    except ValueError:
        return str(value or "").strip().lower()


def _version_key(value) -> Tuple[int, ...]:
    """Clave numérica de la versión: ``1.0``, ``1.0.0`` y ``v1.0-26.05-20.13`` son la misma."""
    base = ProjectNameFormatter.normalize_version_base(str(value or ""))
    key = [int(number) for number in re.findall(r"\d+", base)]
    while key and key[-1] == 0:
        key.pop()
    return tuple(key)


def _matches_fields(
    meta: Dict[str, str],
    publisher: Optional[str],
    app_id: Optional[str],
    platform: Optional[str],
) -> bool:
    if app_id and _norm_app(meta.get("app")) != _norm_app(app_id):
        return False
    if publisher and _norm_publisher(meta.get("publisher")) != _norm_publisher(publisher):
        return False
    if platform and _norm_platform(meta.get("platform")) != _norm_platform(platform):
        return False
    return True


def _matches_folder(
    path: Path,
    meta: Dict[str, str],
    publisher: Optional[str],
    app_id: Optional[str],
    platform: Optional[str],
) -> bool:
    project_publisher, project_app = _identity(path, meta)
    if app_id and _norm_app(project_app) != _norm_app(app_id):
        return False
    if publisher and _norm_publisher(project_publisher) != _norm_publisher(publisher):
        return False
    if platform and _norm_platform(_folder_platform(path, meta)) != _norm_platform(
        platform
    ):
        return False
    return True


def project_recency(path) -> float:
    """Momento en que se guardó el proyecto, no en que se creó su carpeta.

    ``details.xml`` cambia cuando el usuario guarda el proyecto; el mtime de la
    carpeta cambia al crear o borrar cualquier archivo (``build/``, ``dist/``,
    una captura…). Ordenar por la carpeta elegía un hermano distinto del último
    guardado.
    """
    candidate = Path(path)
    for file in (candidate / "details.xml", candidate):
        try:
            return file.stat().st_mtime
        except OSError:
            continue
    return 0.0


def locate_project(
    base_dir,
    publisher: Optional[str] = None,
    app_id: Optional[str] = None,
    platform: Optional[str] = None,
    version: Optional[str] = None,
) -> Optional[Path]:
    """Devuelve la carpeta del proyecto que mejor coincide con los metadatos.

    El rastreo compara primero los campos de ``details.xml`` (publisher, app,
    plataforma y versión), como hacía la 3.2.6; el nombre de la carpeta queda
    como respaldo para reparar proyectos con metadatos antiguos. La comparación
    no distingue mayúsculas y acepta los alias de plataforma.

    Con ``version`` gana el proyecto de esa versión; si ninguno la declara, o no
    se pide versión, gana el más reciente.
    """
    projects = iter_projects(base_dir)
    candidates = [
        (path, meta) for path, meta in projects
        if _matches_fields(meta, publisher, app_id, platform)
    ]
    if not candidates:
        candidates = [
            (path, meta) for path, meta in projects
            if _matches_folder(path, meta, publisher, app_id, platform)
        ]
    if not candidates:
        return None

    wanted_version = _version_key(version) if version else None

    def rank(item: Tuple[Path, Dict[str, str]]):
        path, meta = item
        version_hit = bool(wanted_version) and _version_key(meta.get("version")) == wanted_version
        return (version_hit, project_recency(path))

    candidates.sort(key=rank, reverse=True)
    return candidates[0][0]


def describe_available(base_dir) -> str:
    """Resumen legible de los proyectos disponibles, para mensajes de error."""
    projects = iter_projects(base_dir)
    if not projects:
        return "(no hay proyectos con details.xml en la carpeta base)"
    lines = []
    for path, meta in projects:
        app = meta.get("app") or "?"
        publisher = meta.get("publisher") or "?"
        platform = meta.get("platform") or "?"
        lines.append(f"  - {path.name}  [{publisher}.{app} / {platform}]")
    return "\n".join(lines)
