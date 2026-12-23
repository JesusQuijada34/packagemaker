# -*- coding: utf-8 -*-
"""Guiones auxiliares del proyecto que nunca se compilan como aplicaciones.

Los proyectos creados desde plantilla incluyen ``updater.py`` e
``iflapp_format.py`` junto al punto de entrada. Se empaquetan como fuente (el
contenedor los necesita), pero compilarlos produciría binarios sueltos como
``iflapp_format.pyz`` en ``dist/`` (issue #133). El conjunto es único para que
la compilación de la GUI y la del IDE/CLI no se separen.

Las copias ``<guion>_pmboot.py`` que escribe la inyección del bootloader también
quedan fuera: son temporales de la compilación y un build interrumpido puede
dejarlas en el proyecto, donde antes se compilaban como aplicaciones.
"""
from __future__ import annotations

from pathlib import Path

INFRA_SCRIPTS = frozenset(
    {"updater.py", "iflapp_format.py", "removeme.py", "packagemaker.py"}
)

#: Sufijo de las copias que crea la inyección del bootloader. Son temporales de
#: la compilación, pero un build interrumpido puede dejarlas en el proyecto y
#: entonces se compilaban como si fueran aplicaciones del usuario (issue #133).
GENERATED_SCRIPT_SUFFIXES = ("_pmboot.py",)


def is_generated_script(name: str) -> bool:
    """``True`` si *name* es una copia temporal de la inyección del bootloader."""
    base = Path(str(name)).name
    return any(base.endswith(suffix) for suffix in GENERATED_SCRIPT_SUFFIXES)


def is_infra_script(name: str) -> bool:
    """``True`` si *name* es un auxiliar reservado o una copia del bootloader."""
    return Path(str(name)).name in INFRA_SCRIPTS or is_generated_script(name)


__all__ = [
    "GENERATED_SCRIPT_SUFFIXES",
    "INFRA_SCRIPTS",
    "is_generated_script",
    "is_infra_script",
]
