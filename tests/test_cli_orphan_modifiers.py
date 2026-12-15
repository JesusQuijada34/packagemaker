# -*- coding: utf-8 -*-
"""Un modificador suelto del CLI no debe abrir la ventana.

``--shell-preview``, ``--shell-plan-json``, ``--mexf-output`` y compañía sólo
tienen sentido junto a su acción. Antes se ignoraban y ``main()`` seguía como
si no hubiera argumentos: abría la GUI/TUI, que en un equipo sin pantalla se
queda esperando para siempre (R-4d8f1a63).
"""

import io
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from lib.cliHandler import CLIHandler, _handle_shell_actions


def _resolve(argv):
    handler = CLIHandler(base_dir=Path("."))
    with patch.object(sys, "argv", ["packagemaker.py", *argv]):
        args = handler.parse()
    return handler.get_action(args)


class OrphanModifierTests(unittest.TestCase):
    def test_shell_preview_without_shell_info_is_a_usage_error(self):
        action, data, _ = _resolve(["--shell-preview", "/tmp/preview"])
        self.assertEqual(action, "usage_error")
        self.assertEqual(data["flag"], "--shell-preview")
        self.assertEqual(data["requires"], "--shell-info")

    def test_json_modifiers_without_their_action_are_usage_errors(self):
        cases = {
            "--shell-info-json": "--shell-info",
            "--shell-plan-json": "--shell-plan",
            "--inspect-json": "--inspect",
            "--verify-json": "--verify",
            "--debug-run": "--debug-mexf",
        }
        for flag, requires in cases.items():
            with self.subTest(flag=flag):
                action, data, _ = _resolve([flag])
                self.assertEqual(action, "usage_error")
                self.assertEqual(data["flag"], flag)
                self.assertEqual(data["requires"], requires)

    def test_value_modifiers_without_their_action_are_usage_errors(self):
        action, data, _ = _resolve(["--mexf-output", "/tmp/out"])
        self.assertEqual((action, data["flag"]), ("usage_error", "--mexf-output"))
        self.assertEqual(data["requires"], "--compile-mexf")

        action, data, _ = _resolve(["--install-root", "/tmp/root"])
        self.assertEqual((action, data["flag"]), ("usage_error", "--install-root"))

    def test_ide_scan_json_without_ide_scan_is_a_usage_error(self):
        action, data, _ = _resolve(["--ide-scan-json"])
        self.assertEqual(action, "usage_error")
        self.assertEqual(data["flag"], "--ide-scan-json")
        self.assertEqual(data["requires"], "--ide-scan")

    def test_build_modifiers_without_a_build_action_are_usage_errors(self):
        cases = {
            "--output": ("/tmp/out", "--buildthis / compile / --compile-project"),
            "--platform": ("Linux", "--buildthis / compile / --compile-project / create"),
            "--compiler": ("zipapp", "--buildthis / compile / --compile-project"),
            "--engine": ("blindcube", "--buildthis / compile / --compile-project"),
            "--password": ("s3cret", "--buildthis / compile / --compile-project"),
            "--harden": ("strip", "--buildthis / compile / --compile-project"),
            "--no-sandbox": (None, "--buildthis / compile / --compile-project"),
            "--dropper": (None, "--buildthis / compile / --compile-project"),
        }
        for flag, (value, requires) in cases.items():
            with self.subTest(flag=flag):
                argv = [flag] if value is None else [flag, value]
                action, data, _ = _resolve(argv)
                self.assertEqual(action, "usage_error")
                self.assertEqual(data["flag"], flag)
                self.assertEqual(data["requires"], requires)

    def test_gui_mode_flags_still_launch_the_window(self):
        for argv in (["--compact"], ["--shell-mode"], ["--headless"], []):
            with self.subTest(argv=argv):
                action, data, _ = _resolve(argv)
                self.assertIsNone(action)
                self.assertIsNone(data)

    def test_complete_combinations_still_resolve_their_action(self):
        action, data, _ = _resolve(
            ["--shell-info", "pkg.iflapp", "--shell-preview", "/tmp/p"]
        )
        self.assertEqual(action, "shell_info")
        self.assertEqual(data["preview"], "/tmp/p")

        action, data, _ = _resolve(["--shell-plan", "example.mexf", "--shell-plan-json"])
        self.assertEqual(action, "shell_plan")
        self.assertTrue(data["json"])

        action, data, _ = _resolve(["--compile-mexf", "proj", "--mexf-output", "/tmp/o"])
        self.assertEqual(action, "compile_mexf")
        self.assertEqual(data["output"], "/tmp/o")

        action, data, _ = _resolve(["--ide-scan", ".", "--ide-scan-json"])
        self.assertEqual(action, "ide_scan")
        self.assertTrue(data["as_json"])

        action, _data, options = _resolve(
            [
                "--buildthis", "/tmp/project",
                "--compiler", "zipapp",
                "--output", "/tmp/out",
                "--platform", "Linux",
                "--engine", "blindcube",
                "--password", "s3cret",
                "--no-sandbox",
                "--dropper",
                "--harden", "strip",
            ]
        )
        self.assertEqual(action, "buildthis")
        self.assertEqual(options["compiler"], "zipapp")
        self.assertEqual(options["output"], "/tmp/out")
        self.assertFalse(options["sandbox"])
        self.assertTrue(options["dropper"])
        self.assertEqual(options["hardening"], ["strip"])


class UsageErrorMessageTests(unittest.TestCase):
    def test_message_names_the_flag_and_its_action(self):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            handled = _handle_shell_actions(
                "usage_error", {"flag": "--shell-preview", "requires": "--shell-info"}
            )
        self.assertFalse(handled)
        message = buffer.getvalue()
        self.assertIn("--shell-preview", message)
        self.assertIn("--shell-info", message)


if __name__ == "__main__":
    unittest.main()
