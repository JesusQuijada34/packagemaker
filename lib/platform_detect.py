# -*- coding: utf-8 -*-
"""Detección de plataforma autoritativa de PackageMaker.

La ley de nombres admite **tres** plataformas canónicas: ``Danenone`` (Linux),
``Knosthalij`` (Windows) y ``AlphaCube`` (multiplataforma). Antes cada módulo
adivinaba el sistema por su cuenta y aparecían tokens que la ley no reconoce
(``termux``, ``android``, ``keystone``, ``StoneCube``), lo que producía nombres
no canónicos y ``ValueError`` al validar.

Este módulo es la **única fuente** de verdad:

* ``detect_os()``   — sistema real (``windows``/``linux``/``android``/``termux``/``darwin``/``unknown``).
* ``canonical_platform()`` — traduce ese sistema a ``Danenone``/``Knosthalij``/``AlphaCube``.
* ``base_directories()``   — carpetas de proyectos y apps según el entorno.
* ``normalize_platform()`` — normaliza alias de UI a la plataforma canónica.

Android y Termux son entornos Linux, así que su plataforma canónica es
``Danenone``: el sufijo del nombre **pertenece al sistema de destino**, no al
runtime concreto donde corre PackageMaker.
"""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, Optional, Tuple

from lib.linux_icon_handler import is_png_file

CANONICAL_PLATFORMS: Tuple[str, ...] = ("Danenone", "Knosthalij", "AlphaCube")

# Alias aceptados (minúsculas) -> plataforma canónica.
_PLATFORM_ALIASES: Dict[str, str] = {
    "win": "Knosthalij",
    "win32": "Knosthalij",
    "win64": "Knosthalij",
    "windows": "Knosthalij",
    "knosthalij": "Knosthalij",
    "linux": "Danenone",
    "linux2": "Danenone",
    "danenone": "Danenone",
    "android": "Danenone",
    "termux": "Danenone",
    "darwin": "Danenone",
    "macos": "Danenone",
    "mac": "Danenone",
    "all": "AlphaCube",
    "multi": "AlphaCube",
    "multiplataforma": "AlphaCube",
    "alphacube": "AlphaCube",
    "alpha": "AlphaCube",
}


@dataclass(frozen=True)
class PlatformInfo:
    """Resultado de la detección, inmutable y serializable."""

    os_name: str  # windows / linux / android / termux / darwin / unknown
    platform: str  # Danenone / Knosthalij / AlphaCube
    base_dir: str  # carpeta de proyectos
    apps_dir: str  # carpeta de apps ("Fluthin Apps")
    icon_path: str  # icono según el SO (.png en Linux, .ico en Windows)


def detect_os() -> str:
    """Devuelve el sistema real donde corre PackageMaker.

    Orden de prioridad: Termux y Android se comprueban primero porque ambos
    reportan ``sys.platform == "linux"`` y hay que distinguirlos para elegir la
    carpeta de trabajo accesible.
    """
    if os.environ.get("PREFIX", "").startswith("/data/data/com.termux"):
        return "termux"
    if sys.platform.startswith("linux") and (
        os.path.exists("/system/app")
        or os.environ.get("ANDROID_ROOT")
        or os.environ.get("ANDROID_DATA")
    ):
        return "android"
    if sys.platform.startswith("win"):
        return "windows"
    if sys.platform == "darwin":
        return "darwin"
    if sys.platform.startswith("linux"):
        return "linux"
    return "unknown"


def canonical_platform(os_name: Optional[str] = None) -> str:
    """Traduce un sistema a la plataforma canónica de la ley de nombres.

    ``windows`` → ``Knosthalij``; todo lo demás (Linux, Android, Termux, macOS,
    desconocido) → ``Danenone``.
    """
    name = (os_name or detect_os()).lower()
    return "Knosthalij" if name.startswith("win") else "Danenone"


def normalize_platform(platform_text: str) -> str:
    """Convierte una etiqueta de UI/alias a la plataforma canónica.

    Lanza ``ValueError`` si la etiqueta no es reconocible, para que un nombre no
    canónico nunca llegue a construirse en silencio.
    """
    value = str(platform_text or "").strip().lower()
    if value in _PLATFORM_ALIASES:
        return _PLATFORM_ALIASES[value]
    raise ValueError(
        "Plataforma no compatible. Use Danenone, Knosthalij o AlphaCube."
    )


def _windows_documents_dir() -> Path:
    profile = os.environ.get("USERPROFILE", "")
    for folder in ("Documentos", "Documents"):
        candidate = os.path.join(profile, folder)
        if os.path.exists(candidate):
            return Path(candidate)
    return Path(profile) / "Documents"


def base_directories(os_name: Optional[str] = None) -> Tuple[str, str]:
    """Devuelve ``(base_dir, apps_dir)`` para el sistema detectado.

    Cada entorno guarda en una carpeta accesible: Termux/Android dentro del
    home de la app (sin acceso a ``~/Documents``); Windows en Documentos
    (respetando la localización ``Documentos``/``Documents``); Linux/macOS en
    ``~/Documents``.
    """
    name = (os_name or detect_os()).lower()
    if name == "termux":
        home = Path(os.path.expanduser("~"))
        return (
            str(home / ".packagemaker" / "projects"),
            str(home / ".packagemaker" / "apps"),
        )
    if name == "android":
        home = Path(os.path.expanduser("~"))
        return (str(home / "PackageMaker" / "Projects"), str(home / "PackageMaker" / "Apps"))
    if name.startswith("win"):
        docs = _windows_documents_dir()
        return (
            str(docs / "Packagemaker Projects"),
            str(docs / "Fluthin Apps"),
        )
    if name in ("linux", "darwin"):
        docs = Path(os.path.expanduser("~/Documents"))
        return (str(docs / "Packagemaker Projects"), str(docs / "Fluthin Apps"))
    return ("Packagemaker Projects/", "Fluthin Apps/")


def compile_output_directory(os_name: Optional[str] = None) -> str:
    """Carpeta donde se exportan los artefactos compilados (``.iflapp``).

    En Termux/Android el home de la app no es accesible desde el resto del
    dispositivo, así que la salida va al almacenamiento compartido (Download).
    En escritorio se conserva la ruta histórica para no mover artefactos que
    los usuarios ya tienen localizados.
    """
    name = (os_name or detect_os()).lower()
    if name in ("termux", "android"):
        shared = Path("/storage/emulated/0/Download")
        termux_downloads = Path(os.path.expanduser("~/storage/downloads"))
        for candidate in (termux_downloads, shared):
            # ``os.path.isdir`` trata un fallo de permisos como "no existe";
            # ``Path.is_dir()`` lo propaga desde Python 3.13 y Termux sin
            # ``termux-setup-storage`` dejaba el CLI sin carpeta de salida.
            if os.path.isdir(candidate):
                return str(candidate)
        return str(shared)
    return str(Path(os.path.expanduser("~")) / "Documents" / "Packagemaker Projects" / "Compiled")


def _installation_roots() -> Tuple[Path, ...]:
    """Raíces donde viven los recursos de la aplicación, nunca el CWD primero."""
    try:
        from lib.app_version import details_xml_roots

        return tuple(Path(root) for root in details_xml_roots())
    except Exception:
        return (Path(__file__).resolve().parent.parent,)


def resource_path(*parts: str, roots: Optional[Iterable[Path]] = None) -> str:
    """Ruta absoluta de un recurso de la instalación.

    Los recursos se buscaban con rutas relativas (``assets/login.jpg``,
    ``app/updater-icon.ico``), así que al arrancar PackageMaker desde otra
    carpeta «no existían» y la interfaz quedaba sin fondo o el proyecto sin
    icono. Se busca en las raíces de la instalación y, si no aparece, se
    devuelve una ruta absoluta bajo la primera raíz para que el llamador pueda
    comprobarlo sin depender del CWD.
    """
    relative = Path(*parts)
    if roots is None:
        search_roots = list(_installation_roots())
    else:
        search_roots = [Path(root) for root in roots]
    for root in search_roots:
        candidate = root / relative
        try:
            if candidate.is_file():
                return str(candidate)
        except OSError:
            continue
    base = search_roots[0] if search_roots else Path(__file__).resolve().parent.parent
    return str(base / relative)


def _icon_path(os_name: str, roots: Optional[Iterable[Path]] = None) -> str:
    """Ruta del icono de la aplicación resuelta contra la instalación.

    Devolvía una ruta relativa (``app/app-icon.png``), así que dependía del
    directorio de trabajo: al arrancar PackageMaker desde otra carpeta el
    icono «no existía» y la ventana, la titlebar y el icono que el build copia
    al paquete se quedaban sin él (R-2f6a9c41). Se busca en las raíces de la
    instalación y se devuelve una ruta absoluta; el CWD es el último respaldo.
    """
    if os_name.startswith("win"):
        candidates = ("app/app-icon.ico", "app/app-icon.png")
        fallback = "app/app-icon.ico"
    else:
        candidates = ("app/app-icon.png", "app/app-icon.ico")
        fallback = "app/app-icon.ico"

    if roots is None:
        search_roots = list(_installation_roots())
    else:
        search_roots = [Path(root) for root in roots]
    for root in search_roots:
        for relative in candidates:
            candidate = root / relative
            try:
                if not candidate.is_file():
                    continue
                # Un ``.png`` con bytes que no son de PNG (resto de una
                # conversión fallida de un ICO) no se puede pintar y además
                # gana al ``.ico`` por orden: se ignora (R-9c2f4a18).
                if relative.endswith(".png") and not is_png_file(candidate):
                    continue
                return str(candidate)
            except OSError:
                continue
    base = search_roots[0] if search_roots else Path(__file__).resolve().parent.parent
    return str(base / fallback)


def detect_platform_info() -> PlatformInfo:
    """Reúne la detección completa en un único objeto."""
    os_name = detect_os()
    base_dir, apps_dir = base_directories(os_name)
    return PlatformInfo(
        os_name=os_name,
        platform=canonical_platform(os_name),
        base_dir=base_dir,
        apps_dir=apps_dir,
        icon_path=_icon_path(os_name),
    )


__all__ = [
    "CANONICAL_PLATFORMS",
    "PlatformInfo",
    "detect_os",
    "canonical_platform",
    "normalize_platform",
    "base_directories",
    "compile_output_directory",
    "detect_platform_info",
    "resource_path",
]
