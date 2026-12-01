"""Regresión: ``--app-version`` debe reportar la versión canónica (R-9e2a5c73).

El entrypoint importaba ``version.VERSION`` (módulo inexistente) y caía en un
valor fijo ``3.2.7``; el comando de versión se quedaba obsoleto en cada release
y no coincidía con ``details.xml``. Además ``show_version`` imprimía ``vv``.
"""

from __future__ import annotations

import subprocess
import sys
import xml.etree.ElementTree as ET
from io import StringIO
from pathlib import Path
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parents[1]


def _canonical_version() -> str:
    root = ET.parse(REPO_ROOT / "details.xml").getroot()
    return (root.findtext("version") or "").strip().lstrip("vV")


def test_app_version_reports_details_xml_version():
    result = subprocess.run(
        [sys.executable, "packagemaker.py", "--app-version"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == f"Influent Package Maker v{_canonical_version()}"


def test_show_version_does_not_duplicate_the_v_prefix():
    from lib.cliHandler import handle_cli_action

    output = StringIO()
    with patch("sys.stdout", output):
        assert handle_cli_action("show_version", None, None) is True
    first_line = output.getvalue().splitlines()[0]
    assert first_line == f"Influent Package Maker v{_canonical_version()}"
    assert "vv" not in first_line


def test_version_flag_reports_details_xml_version():
    """``--version`` es la forma habitual de pedir la versión (R-4d2a7e18).

    Antes era una abreviatura accidental de ``--version-update``: argparse
    aceptaba el prefijo y el comando lanzaba el updater (consulta de red y
    posible reemplazo de la instalación) en vez de imprimir la versión.
    """
    result = subprocess.run(
        [sys.executable, "packagemaker.py", "--version"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == f"Influent Package Maker v{_canonical_version()}"


def test_version_flag_is_not_the_update_flag():
    from lib.cliHandler import CLIHandler

    cli = CLIHandler(base_dir=REPO_ROOT)
    args = cli.parser.parse_args(["--version"])
    assert args.app_version is True
    assert args.version_update is False


def test_subcommand_version_still_parses_the_project_version():
    """El alias de arriba no debe pisar el ``--version`` de los subcomandos."""
    from lib.cliHandler import CLIHandler

    cli = CLIHandler(base_dir=REPO_ROOT)
    args = cli.parser.parse_args(
        ["create", "--name", "Demo", "--shortname", "demo", "--version", "2.3"]
    )
    assert args.version == "2.3"
    assert args.app_version is False
