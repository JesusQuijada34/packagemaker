# -*- coding: utf-8 -*-
"""Versión propia de Package Maker, resuelta sin depender del CWD.

``details.xml`` se busca junto al bundle o al módulo. Leerlo desde
``os.getcwd()`` dejaba «Not available» en la GUI y «3.x» en la TUI al arrancar
desde otra carpeta, y mostraba la versión del proyecto al arrancar dentro de
uno. El directorio de trabajo queda sólo como último respaldo.
"""

from __future__ import annotations

import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Iterable, List, Optional

from lib.file_ops import read_xml_tolerant

FALLBACK = "Not available"


def details_xml_roots() -> List[Path]:
    """Raíces candidatas, de la más específica a la más general."""
    roots: List[Path] = []
    if getattr(sys, "frozen", False):
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            bundle = Path(meipass)
            roots.extend((bundle / "_internal", bundle))
        roots.append(Path(sys.executable).resolve().parent)
    roots.append(Path(__file__).resolve().parent.parent)
    try:
        roots.append(Path.cwd())
    except OSError:  # CWD borrado o sin permisos: no hay respaldo que usar
        pass
    return roots


def read_app_version(
    fallback: str = FALLBACK, roots: Optional[Iterable[Path]] = None
) -> str:
    """Primera versión legible encontrada en las raíces candidatas.

    ``details.xml`` es un archivo del usuario: guardado como «Unicode» (UTF-16)
    el ``ET.parse`` abortaba con «encoding specified in the XML declaration is
    incorrect» y la GUI y la TUI mostraban «Not available» / «desconocida»
    aunque el archivo fuera válido. ``read_xml_tolerant`` decodifica con la
    codificación real y analiza el texto.
    """
    for root in details_xml_roots() if roots is None else roots:
        candidate = Path(root) / "details.xml"
        try:
            if not candidate.is_file():
                continue
            version = (read_xml_tolerant(candidate).findtext("version") or "").strip()
        except (ET.ParseError, OSError, ValueError):
            continue
        if version:
            return version[1:] if version[:1] in ("v", "V") else version
    return fallback
