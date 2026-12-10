# -*- coding: utf-8 -*-
"""Guiones auxiliares del proyecto que nunca se compilan como aplicaciones.

Los proyectos creados desde plantilla incluyen ``updater.py`` e
``iflapp_format.py`` junto al punto de entrada. Se empaquetan como fuente (el
contenedor los necesita), pero compilarlos produciría binarios sueltos como
``iflapp_format.pyz`` en ``dist/`` (issue #133). El conjunto es único para que
la compilación de la GUI y la del IDE/CLI no se separen.
"""
from __future__ import annotations

from pathlib import Path

INFRA_SCRIPTS = frozenset(
    {"updater.py", "iflapp_format.py", "removeme.py", "packagemaker.py"}
)


def is_infra_script(name: str) -> bool:
    """``True`` si *name* es uno de los auxiliares reservados del proyecto."""
    return Path(str(name)).name in INFRA_SCRIPTS


__all__ = ["INFRA_SCRIPTS", "is_infra_script"]
