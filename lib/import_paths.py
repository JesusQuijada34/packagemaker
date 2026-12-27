# -*- coding: utf-8 -*-
"""Hacer visible lo que ``pip`` instala durante la propia sesión.

Cuando el ``site-packages`` del intérprete no es escribible (una instalación del
sistema con PEP 668, una imagen de sólo lectura), ``pip`` instala en la carpeta
del usuario. El intérprete sólo añade esa carpeta a ``sys.path`` al arrancar
**si ya existía**, así que un backend instalado durante la sesión quedaba
invisible: el build abortaba con «instalado pero no importable» aunque el
paquete estuviera en el disco, y sólo el siguiente arranque lo encontraba.
``importlib.invalidate_caches()`` no basta: la carpeta no está en ``sys.path``.
"""
from __future__ import annotations

import importlib
import os
import site
import sys
import sysconfig
from typing import Iterator, List


def _candidate_dirs() -> Iterator[str]:
    """Carpetas de paquetes del intérprete actual, sin repetir."""
    seen = set()
    candidates: List[str] = []
    if site.ENABLE_USER_SITE is not False:
        user_site = site.getusersitepackages()
        if isinstance(user_site, str):
            candidates.append(user_site)
        else:
            candidates.extend(user_site)
    paths = sysconfig.get_paths()
    candidates.append(paths.get("purelib", ""))
    candidates.append(paths.get("platlib", ""))
    for candidate in candidates:
        if candidate and candidate not in seen:
            seen.add(candidate)
            yield candidate


def refresh_after_pip_install() -> List[str]:
    """Añade a ``sys.path`` las carpetas de paquetes que existen y faltaban.

    Devuelve las carpetas añadidas. Se llama después de un ``pip install`` para
    que el módulo recién instalado sea importable en este mismo proceso.
    """
    added: List[str] = []
    for directory in _candidate_dirs():
        if directory in sys.path or not os.path.isdir(directory):
            continue
        site.addsitedir(directory)
        added.append(directory)
    importlib.invalidate_caches()
    return added


__all__ = ["refresh_after_pip_install"]
