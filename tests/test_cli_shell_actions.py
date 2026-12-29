# -*- coding: utf-8 -*-
"""Acciones que la integración de shell declara en su ``.mexf`` (R-4d1f8a62).

``example.mexf`` es el documento que instala el shell de Package Maker y sus
menús contextuales llaman a ``packagemaker --install-package "%1"``,
``--create-project``, ``--edit-mexf``... Ninguno de esos flags existía en el
parser: el menú abría la ventana de uso de ``argparse`` en vez del diálogo, y
``--install-mexf`` caía por coincidencia de prefijo en ``--install-mexf-shell``.
"""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lib.cliHandler import CLIHandler, _handle_gui_actions  # noqa: E402
from lib.mexf_shell import load_shell_plan  # noqa: E402

#: ``flag`` → acción que debe ejecutar ``get_action``.
EXPECTED_ACTIONS = {
    "--open-package": "open_package",
    "--install-package": "install_package",
    "--install-folder": "install_folder",
    "--create-project": "create_project_dialog",
    "--repair-project": "repair_project_dialog",
    "--edit-mexf": "edit_mexf",
    "--create-mexf": "create_mexf",
    "--install-mexf": "install_mexf",
}


def _handler():
    return CLIHandler(base_dir=ROOT)


@pytest.mark.parametrize("flag, expected", sorted(EXPECTED_ACTIONS.items()))
def test_shell_flag_maps_to_its_action(flag, expected):
    handler = _handler()
    args = handler.parser.parse_args([flag, "/tmp/demo"])
    action, data, _options = handler.get_action(args)
    assert action == expected
    assert data == "/tmp/demo"


def test_compile_project_keeps_the_legacy_headless_build():
    """``--compile-project`` sigue siendo el alias headless de ``--buildthis``."""
    handler = _handler()
    args = handler.parser.parse_args(["--compile-project", "/tmp/demo"])
    action, data, options = handler.get_action(args)
    assert action == "buildthis"
    assert data == {"path": "/tmp/demo"}
    assert options["headless"] is True


def test_install_mexf_is_not_swallowed_by_install_mexf_shell():
    handler = _handler()
    args = handler.parser.parse_args(["--install-mexf", "/tmp/demo.mexf"])
    assert args.install_mexf == "/tmp/demo.mexf"
    assert args.install_mexf_shell is None
    assert handler.get_action(args)[0] == "install_mexf"


def test_install_mexf_shell_keeps_its_own_action():
    handler = _handler()
    args = handler.parser.parse_args(["--install-mexf-shell", "/tmp/demo.mexf"])
    assert handler.get_action(args)[0] == "install_mexf_shell"


def _declared_commands():
    """Comandos de los menús y asociaciones del ``example.mexf``."""
    plan = load_shell_plan(ROOT / "example.mexf")
    commands = [association.open_command for association in plan.associations]
    commands += [menu.command for menu in plan.context_menus]
    return [command for command in commands if command]


def test_every_command_of_the_shipped_mexf_is_accepted():
    commands = _declared_commands()
    assert commands, "example.mexf no declara comandos"
    handler = _handler()
    for command in commands:
        tokens = command.split()
        flags = [token for token in tokens if token.startswith("--")]
        assert flags, command
        for flag in flags:
            args = handler.parser.parse_args([flag, "/tmp/demo"])
            action, _data, _options = handler.get_action(args)
            assert action, f"{flag} de «{command}» no resuelve ninguna acción"


_METHODS = {
    "create_project_dialog": "showCreateProjectDialog",
    "repair_project_dialog": "showRepairDialog",
}


def test_dialog_actions_are_mapped_to_real_window_methods():
    handler = _handler()

    class _Window:
        def __init__(self):
            self.calls = []

        def __getattr__(self, name):
            def _record(*args):
                self.calls.append((name, args))

            return _record

    for flag in ("--create-project", "--repair-project"):
        args = handler.parser.parse_args([flag, "/tmp/demo"])
        action, data, _options = handler.get_action(args)
        window = _Window()
        assert _handle_gui_actions(window, action, data) is True
        assert (_METHODS[action], ("/tmp/demo",)) in window.calls


def test_bare_package_path_is_opened_instead_of_rejected():
    """El ``.desktop`` entrega el paquete como único argumento (R-2a7c9d54).

    ``argparse`` lo tomaba por un subcomando, así que el doble clic en un
    ``.iflapp``/``.asksome`` terminaba con el uso y el código 2 sin abrir nada.
    """
    for path in ("/tmp/demo.iflapp", "/tmp/demo.asksome", "/tmp/Demo.IFLAPP"):
        handler = _handler()
        args = handler.parse([path])
        action, data, _options = handler.get_action(args)
        assert (action, data) == ("open_package", path)


def test_bare_argument_that_is_not_a_package_is_still_rejected():
    handler = _handler()
    with pytest.raises(SystemExit):
        handler.parse(["/tmp/notas.txt"])


def test_subcommand_names_are_not_taken_for_packages():
    handler = _handler()
    with pytest.raises(SystemExit):
        handler.parse(["create"])
