# -*- coding: utf-8 -*-
"""Rutas de la especificación XDG que usa la integración de shell en Linux.

El escritorio lee los tipos MIME, los accesos directos, los ``servicemenus`` de
KDE, los generadores de miniaturas y ``environment.d`` de las carpetas que
declaran ``XDG_DATA_HOME`` y ``XDG_CONFIG_HOME``. Escribirlos siempre en
``~/.local/share`` y ``~/.config`` —como se hacía— dejaba la instalación
"correcta" en una carpeta que el escritorio no consulta cuando el usuario cambia
esas variables (escritorios personalizados, entornos por usuario, sesiones
aisladas): la integración se instalaba y no aparecía nada.

La especificación descarta los valores vacíos o relativos y usa el valor por
defecto en su lugar.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Optional


def _xdg_dir(variable: str) -> Optional[Path]:
    """Valor absoluto de *variable*, o ``None`` si falta, está vacío o es relativo."""
    value = os.environ.get(variable, "")
    if not value or not os.path.isabs(value):
        return None
    return Path(value)


def data_home() -> Path:
    """``$XDG_DATA_HOME`` o ``~/.local/share``."""
    return _xdg_dir("XDG_DATA_HOME") or Path.home() / ".local" / "share"


def config_home() -> Path:
    """``$XDG_CONFIG_HOME`` o ``~/.config``."""
    return _xdg_dir("XDG_CONFIG_HOME") or Path.home() / ".config"


def applications_dir() -> Path:
    """Carpeta de accesos directos del menú de aplicaciones."""
    return data_home() / "applications"


def icons_dir(size: int, root: Optional[Path] = None) -> Path:
    """Carpeta ``hicolor`` donde se instala el icono de una aplicación.

    ``root`` sustituye a ``$XDG_DATA_HOME`` cuando el llamador escribe la
    integración en una carpeta concreta (diálogo de extensiones, pruebas).
    """
    base = Path(root) if root is not None else data_home()
    return base / "icons" / "hicolor" / f"{size}x{size}" / "apps"


def mime_packages_dir() -> Path:
    """Carpeta de declaraciones ``shared-mime-info``."""
    return data_home() / "mime" / "packages"


def servicemenus_dir() -> Path:
    """Carpeta de menús contextuales de KDE."""
    return data_home() / "kio" / "servicemenus"


def thumbnailers_dir() -> Path:
    """Carpeta de generadores de miniaturas."""
    return data_home() / "thumbnailers"


def environment_d_dir() -> Path:
    """Carpeta de ``environment.d`` del usuario (``systemd --user``)."""
    return config_home() / "environment.d"


__all__ = [
    "applications_dir",
    "config_home",
    "data_home",
    "environment_d_dir",
    "icons_dir",
    "mime_packages_dir",
    "servicemenus_dir",
    "thumbnailers_dir",
]
