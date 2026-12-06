# -*- coding: utf-8 -*-
"""El publisher conserva su capitalización en metadatos y en la ficha.

La ley de nombres exige que el publisher mantenga la capitalización declarada
(``JesusQuijada34`` no se convierte en ``Jesusquijada34``). Tres rutas la
perdían con ``str.capitalize()``:

* ``build_variables()`` la usaba para ``__COMPANY__``, que alimenta
  ``version.res`` (``CompanyName``, ``FileDescription``, ``ProductName`` y
  ``LegalCopyright``).
* ``ProjectDetailsDialog`` la aplicaba al publisher que muestra en la ficha.
* ``create_version_res()`` de la fábrica histórica la repetía.
"""

import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lib.makeselfEngine.templates import (  # noqa: E402
    build_variables,
    create_project_from_templates,
)
from lib.projectNameFormatter import ProjectNameFormatter  # noqa: E402

PUBLISHER = "JesusQuijada34"
LOWERCASED = "Jesusquijada34"
TIMESTAMP = "26.05-20.13"


def test_build_variables_preserve_publisher_capitalization():
    variables = build_variables(
        PUBLISHER,
        "MyApp",
        "My App",
        "Jesus",
        "Knosthalij",
        "1.0",
        timestamp=TIMESTAMP,
    )

    assert variables["PUBLISHER"] == PUBLISHER
    assert variables["COMPANY"] == PUBLISHER
    assert variables["PRODUCT_NAME"].startswith(f"{PUBLISHER} ")
    assert variables["FILE_DESCRIPTION"].startswith(f"{PUBLISHER} ")
    assert variables["LEGAL_COPYRIGHT"].startswith(f"(c) {PUBLISHER}.")
    assert LOWERCASED not in " ".join(
        variables[key]
        for key in ("COMPANY", "PRODUCT_NAME", "FILE_DESCRIPTION", "LEGAL_COPYRIGHT")
    )


def test_created_project_keeps_publisher_case_in_details_and_version_res(tmp_path):
    folder = ProjectNameFormatter.format_project_folder(
        PUBLISHER, "MyApp", "1.0", "Knosthalij", TIMESTAMP
    )
    project = tmp_path / folder
    create_project_from_templates(
        project,
        PUBLISHER,
        "MyApp",
        "My App",
        "Jesus",
        "Knosthalij",
        version_base="1.0",
        timestamp=TIMESTAMP,
    )

    details = ET.parse(project / "details.xml").getroot()
    assert details.findtext("publisher") == PUBLISHER

    version_res = (project / "version.res").read_text(encoding="utf-8")
    assert f'VALUE "CompanyName", "{PUBLISHER}"' in version_res
    assert f'VALUE "ProductName", "{PUBLISHER} My App' in version_res
    assert LOWERCASED not in version_res


def test_legacy_factory_version_res_keeps_publisher_case(tmp_path):
    from lib.projectFactory import create_version_res

    create_version_res(
        tmp_path,
        PUBLISHER,
        "My App",
        "MyApp",
        "v1.0-26.05-20.13",
        "Jesus",
    )

    version_res = (tmp_path / "version.res").read_text(encoding="utf-8")
    assert f'VALUE "CompanyName", "{PUBLISHER}"' in version_res
    assert f'VALUE "FileDescription", "{PUBLISHER} My App by Jesus"' in version_res
    assert LOWERCASED not in version_res


pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtWidgets import QApplication, QLabel  # noqa: E402

import lib.projectDetailsDialog as details_dialog  # noqa: E402

_APP = None


def _ensure_app():
    global _APP
    if _APP is None:
        _APP = QApplication.instance() or QApplication(sys.argv)
    return _APP


def test_details_dialog_shows_the_exact_publisher(tmp_path):
    _ensure_app()
    package = {
        "titulo": "Demo",
        "version": "v1.0-26.05-20.13",
        "empresa": PUBLISHER,
        "rating": "Todas las edades",
        "folder": str(tmp_path),
        "icon": "",
    }

    dialog = details_dialog.ProjectDetailsDialog(None, package, is_app=True)
    try:
        texts = [label.text() for label in dialog.findChildren(QLabel)]
        meta = next(text for text in texts if PUBLISHER in text or LOWERCASED in text)
        assert PUBLISHER in meta
        assert LOWERCASED not in meta
    finally:
        dialog.deleteLater()
