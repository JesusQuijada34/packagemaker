"""El detector de dependencias lee imports reales, no texto de ejemplo (R-4b8d6e21).

El escaneo por líneas tenía dos fallos con impacto directo en el editor:

* un ``import pandas`` dentro de un docstring o de un comentario se trataba
  como dependencia real y acababa en ``requirements.txt`` y en ``pip install``;
* ``import os, requests`` sólo registraba ``os``, así que la dependencia que el
  guion necesita no se instalaba.

La corrección analiza el fuente con ``ast`` y conserva el escaneo por líneas
sólo como respaldo cuando el archivo aún no compila (el editor guarda código a
medio escribir).
"""

from __future__ import annotations

from pathlib import Path

from lib.dependency_manager import detect_imports_from_source


def test_imports_in_docstrings_and_comments_are_ignored():
    source = '''"""Ejemplo de la documentación.

    import pandas
"""

# import numpy  # sólo es un ejemplo
import requests
'''
    assert detect_imports_from_source(source) == {"requests"}


def test_comma_separated_imports_are_all_detected():
    source = "import os, requests\nimport flask as web, numpy\n"
    assert detect_imports_from_source(source) == {"requests", "flask", "numpy"}


def test_relative_imports_are_not_dependencies():
    source = "from . import helpers\nfrom .sub.mod import thing\nfrom ..pkg import other\n"
    assert detect_imports_from_source(source) == set()


def test_imports_inside_functions_and_try_blocks_are_detected():
    source = (
        "def load():\n"
        "    import requests\n"
        "\n"
        "try:\n"
        "    import numpy\n"
        "except ImportError:\n"
        "    numpy = None\n"
    )
    assert detect_imports_from_source(source) == {"requests", "numpy"}


def test_incomplete_source_falls_back_to_line_scan():
    source = "import requests\ndef broken(:\n    import numpy\n"
    assert detect_imports_from_source(source) == {"requests", "numpy"}


def test_filtering_still_applies_to_ast_modules(tmp_path: Path):
    (tmp_path / "helpers.py").write_text("VALUE = 1\n", encoding="utf-8")
    source = (
        "import hmac\n"
        "from PyQt6.QtCore import Qt\n"
        "import helpers\n"
        "import requests\n"
    )
    found = detect_imports_from_source(
        source, script_path=str(tmp_path / "app.py")
    )
    assert found == {"requests"}


def test_dotted_imports_use_the_top_level_module():
    source = "import a.b.c\nfrom x.y import z\n"
    assert detect_imports_from_source(source) == {"a", "x"}
