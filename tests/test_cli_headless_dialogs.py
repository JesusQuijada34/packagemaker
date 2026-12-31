"""Regresión R-4c8f2a91: ``--headless`` no puede abrir un diálogo invisible.

``CLIHandler.get_action()`` devolvía para las acciones de diálogo unas opciones
sin la clave ``headless``, así que ``main()`` perdía el ``--headless`` de la
línea de órdenes y caía en la rama de GUI: creaba la ventana y bloqueaba en
``showInstallMexfDialog()``. En un script, en CI o por SSH el proceso nunca
terminaba porque el modal no se ve ni se puede cerrar.

Estas pruebas fijan los dos extremos: el flujo sin ventana explica la situación
y sale con código 1, y el flujo con ventana sigue abriendo el mismo diálogo.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
ENTRY = REPO_ROOT / "packagemaker.py"
LANG_DIR = REPO_ROOT / "lang"
CATALOGS = sorted(path.stem for path in LANG_DIR.glob("*.json"))


def _run(*args: str, timeout: int = 60) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    # Sin ventana: el flujo correcto ni siquiera importa QtWidgets.
    env.pop("QT_QPA_PLATFORM", None)
    return subprocess.run(
        [sys.executable, str(ENTRY), *args],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def test_headless_install_mexf_exits_instead_of_waiting_for_the_dialog():
    result = _run("--headless", "--install-mexf", "example.mexf")
    assert result.returncode == 1, result.stderr
    assert "install_mexf" in result.stdout
    assert "--install-mexf-shell" in result.stdout
    assert "Traceback" not in result.stderr


def test_headless_create_project_points_at_the_create_subcommand():
    result = _run("--headless", "--create-project", str(REPO_ROOT))
    assert result.returncode == 1, result.stderr
    assert "create_project_dialog" in result.stdout
    assert "create --name" in result.stdout


def test_get_action_carries_headless_for_dialog_flags():
    from lib.cliHandler import CLIHandler

    handler = CLIHandler(base_dir=REPO_ROOT)
    args = handler.parser.parse_args(["--headless", "--install-mexf", "doc.mexf"])
    action, data, options = handler.get_action(args)
    assert (action, data) == ("install_mexf", "doc.mexf")
    assert options["headless"] is True

    args = handler.parser.parse_args(["--install-mexf", "doc.mexf"])
    assert handler.get_action(args)[2]["headless"] is False


def test_dialog_only_actions_match_the_gui_dispatch_table():
    from lib.cliHandler import GUI_ONLY_ACTIONS

    # ``create_project``/``compile_project``/``repair_project`` tienen rama sin
    # ventana, así que no pueden figurar como "sólo diálogo".
    assert GUI_ONLY_ACTIONS.isdisjoint(
        {"create_project", "compile_project", "repair_project"}
    )
    assert GUI_ONLY_ACTIONS == {
        "create_project_dialog",
        "repair_project_dialog",
        "install_folder",
        "install_package",
        "install_mexf",
        "edit_mexf",
        "create_mexf",
        "open_package",
    }


@pytest.mark.parametrize("action", sorted(
    {
        "create_project_dialog",
        "repair_project_dialog",
        "install_folder",
        "install_package",
        "install_mexf",
        "edit_mexf",
        "create_mexf",
        "open_package",
    }
))
def test_every_dialog_only_action_refuses_headless(action, capsys):
    from lib.cliHandler import handle_cli_action

    assert handle_cli_action(action, "ruta", None, headless=True) is False
    out = capsys.readouterr().out
    assert action in out
    assert "--headless" in out


def test_dialog_without_headless_path_has_no_alternative_hint(capsys):
    from lib.cliHandler import handle_cli_action

    assert handle_cli_action("install_package", "paquete.iflapp", None, headless=True) is False
    out = capsys.readouterr().out
    assert "install_package" in out
    assert "[INFO]" not in out


class _FakeWindow:
    """Ventana mínima: registra a qué método se llamó y con qué dato."""

    def __init__(self):
        self.calls = []

    def switch_page(self, index):
        self.calls.append(("switch_page", index))

    def __getattr__(self, name):
        def _record(*args, **_kwargs):
            self.calls.append((name, args[0] if args else None))

        return _record


@pytest.mark.parametrize(
    "action, method",
    [
        ("install_mexf", "showInstallMexfDialog"),
        ("install_package", "showInstallPackageDialog"),
        ("install_folder", "showInstallFolderDialog"),
        ("edit_mexf", "openMexfEditor"),
        ("create_mexf", "showCreateMexfDialog"),
        ("open_package", "openPackageFile"),
        ("create_project_dialog", "showCreateProjectDialog"),
        ("repair_project_dialog", "showRepairDialog"),
    ],
)
def test_gui_flow_still_dispatches_the_dialog(action, method):
    from lib.cliHandler import _handle_gui_actions

    window = _FakeWindow()
    assert _handle_gui_actions(window, action, "ruta") is True
    assert (method, "ruta") in window.calls


def test_catalogs_translate_the_headless_dialog_message():
    keys = ("err_headless_dialog_only", "err_headless_dialog_alternative")
    texts = {}
    for code in CATALOGS:
        cli = json.loads((LANG_DIR / f"{code}.json").read_text(encoding="utf-8"))["cli"]
        for key in keys:
            text = cli.get(key)
            assert isinstance(text, str) and text.strip(), f"{code}: falta cli.{key}"
        assert "{action}" in cli["err_headless_dialog_only"]
        assert "{alternative}" in cli["err_headless_dialog_alternative"]
        texts[code] = cli["err_headless_dialog_only"]
    assert len(set(texts.values())) == len(CATALOGS), "algún catálogo sin traducir"
