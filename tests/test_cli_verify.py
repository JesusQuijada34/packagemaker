# -*- coding: utf-8 -*-
"""``--verify`` comprueba integridad y firma de un ``.iflapp`` sin extraerlo.

``IflappReader.verify()`` existía pero el CLI no lo exponía: la única forma de
comprobar un paquete recibido era instalarlo o escribir código. Estas pruebas
fijan la acción headless, la salida humana, la salida JSON y que un paquete
manipulado se rechaza con el motivo real.
"""

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from lib.blindcubeEngine import iflapp_format
from lib.cliHandler import CLIHandler, handle_cli_action


def _make_package(root: Path, *, password=None) -> Path:
    package = root / "pkg"
    (package / "app").mkdir(parents=True)
    (package / "details.xml").write_text(
        "<app><publisher>Acme</publisher><app>demo</app><name>Demo</name>"
        "<version>v1.0</version><author>me</author><platform>Danenone</platform></app>",
        encoding="utf-8",
    )
    (package / "bin").mkdir()
    (package / "bin" / "demo").write_bytes(b"#!/bin/sh\necho hi\n")
    (package / "app" / "app-icon.ico").write_bytes(b"\x00\x00\x01\x00ICON")
    out = root / "demo.iflapp"
    iflapp_format.pack_iflapp(
        package,
        out,
        identity={"publisher": "Acme", "app": "demo", "name": "Demo", "version": "v1.0"},
        password=password,
    )
    return out


def _run_verify(path, *, as_json=False):
    """Ejecuta la acción y devuelve ``(resultado, stdout, stderr)``."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        result = handle_cli_action(
            "verify_iflapp", {"path": str(path), "json": as_json}, None
        )
    return result, out.getvalue(), err.getvalue()


def _force_language(code):
    """Fija el idioma del CLI; ``handle_cli_action`` lo relee de ``pm.data``."""
    from lib import cliHandler
    from lib import i18n as i18n_module

    return patch.object(
        cliHandler,
        "_init_cli_language",
        lambda: i18n_module.i18n.initialize_headless(code),
    )


def _flip(path: Path, offset: int) -> Path:
    data = bytearray(Path(path).read_bytes())
    data[offset] ^= 0xFF
    tampered = Path(path).with_name(f"tampered-{Path(path).stem}.iflapp")
    tampered.write_bytes(bytes(data))
    return tampered


class VerifyCliTests(unittest.TestCase):
    def setUp(self):
        from lib import i18n as i18n_module

        self._previous = i18n_module.i18n.get_current_lang()
        i18n_module.i18n.initialize_headless("es")
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.package = _make_package(self.root)

    def tearDown(self):
        from lib import i18n as i18n_module

        i18n_module.i18n.initialize_headless(self._previous)
        self._tmp.cleanup()

    def test_valid_package_reports_identity_and_signature(self):
        result, out, _ = _run_verify(self.package)
        self.assertTrue(result)
        self.assertIn("Firma e integridad verificadas", out)
        self.assertIn("Acme", out)
        self.assertIn("demo", out)

    def test_encrypted_package_is_verified_without_the_password(self):
        encrypted = _make_package(self.root / "enc", password="secreto")
        result, out, _ = _run_verify(encrypted)
        self.assertTrue(result)
        self.assertIn("aes-256-gcm", out)

    def test_json_output_is_parseable_and_keeps_stdout_clean(self):
        result, out, err = _run_verify(self.package, as_json=True)
        self.assertTrue(result)
        document = json.loads(out)
        self.assertTrue(document["valid"])
        self.assertTrue(document["signed"])
        self.assertEqual(document["identity"]["publisher"], "Acme")
        self.assertEqual(document["identity"]["app"], "demo")
        self.assertGreater(document["file_count"], 0)
        self.assertEqual(err, "")

    def test_payload_tampering_is_rejected_with_the_reason(self):
        header = iflapp_format.read_iflapp_header(self.package)
        payload_offset = header.raw["payload"]["offset"]
        tampered = _flip(self.package, payload_offset + 100)
        result, out, _ = _run_verify(tampered)
        self.assertFalse(result)
        self.assertIn("[ERROR]", out)
        self.assertIn("payload", out)

    def test_icon_tampering_is_rejected(self):
        header = iflapp_format.read_iflapp_header(self.package)
        tampered = _flip(self.package, header.raw["sections"]["icon"]["offset"] + 5)
        result, out, _ = _run_verify(tampered)
        self.assertFalse(result)
        self.assertIn("icon", out)

    def test_details_tampering_is_rejected(self):
        header = iflapp_format.read_iflapp_header(self.package)
        tampered = _flip(self.package, header.raw["sections"]["details"]["offset"] + 5)
        result, out, _ = _run_verify(tampered)
        self.assertFalse(result)
        self.assertIn("details", out)

    def test_json_errors_go_to_stderr_so_stdout_stays_parseable(self):
        header = iflapp_format.read_iflapp_header(self.package)
        tampered = _flip(self.package, header.raw["payload"]["offset"] + 10)
        result, out, err = _run_verify(tampered, as_json=True)
        self.assertFalse(result)
        self.assertEqual(out, "")
        self.assertIn("[ERROR]", err)

    def test_missing_file_reports_an_error_instead_of_a_traceback(self):
        result, out, _ = _run_verify(self.root / "no-existe.iflapp")
        self.assertFalse(result)
        self.assertIn("[ERROR]", out)

    def test_missing_path_reports_an_error(self):
        result, out, _ = _run_verify("")
        self.assertFalse(result)
        self.assertIn("--verify", out)

    def test_not_a_container_is_rejected(self):
        junk = self.root / "junk.iflapp"
        junk.write_bytes(b"basura")
        result, out, _ = _run_verify(junk)
        self.assertFalse(result)
        self.assertIn("[ERROR]", out)

    def test_verify_does_not_write_anything_next_to_the_package(self):
        before = sorted(path.name for path in self.root.iterdir())
        _run_verify(self.package)
        self.assertEqual(sorted(path.name for path in self.root.iterdir()), before)

    def test_output_follows_the_cli_language(self):
        with _force_language("en"):
            result, out, _ = _run_verify(self.package)
        self.assertTrue(result)
        self.assertIn("Signature and integrity verified", out)
        self.assertNotIn("Firma e integridad", out)


class VerifyDispatchTests(unittest.TestCase):
    def _resolve(self, argv):
        handler = CLIHandler(base_dir=Path("."))
        with patch.object(sys, "argv", ["packagemaker.py", *argv]):
            args = handler.parse()
        return handler.get_action(args)

    def test_verify_resolves_to_its_headless_action(self):
        action, data, _ = self._resolve(["--verify", "/tmp/demo.iflapp"])
        self.assertEqual(action, "verify_iflapp")
        self.assertEqual(data["path"], "/tmp/demo.iflapp")
        self.assertFalse(data["json"])

    def test_verify_json_sets_the_json_flag(self):
        action, data, _ = self._resolve(
            ["--verify", "/tmp/demo.iflapp", "--verify-json"]
        )
        self.assertEqual(action, "verify_iflapp")
        self.assertTrue(data["json"])

    def test_verify_json_without_verify_is_a_usage_error(self):
        action, data, _ = self._resolve(["--verify-json"])
        self.assertEqual(action, "usage_error")
        self.assertEqual(data["flag"], "--verify-json")
        self.assertEqual(data["requires"], "--verify")

    def test_verify_json_accepts_the_package_path_as_documented(self):
        """``--verify-json paquete.iflapp`` es la forma que muestra el README.

        Antes el flag era un ``store_true``: la ruta caía en el subcomando
        posicional y argparse abortaba con ``invalid choice`` (código 2).
        """
        action, data, _ = self._resolve(["--verify-json", "/tmp/demo.iflapp"])
        self.assertEqual(action, "verify_iflapp")
        self.assertEqual(data["path"], "/tmp/demo.iflapp")
        self.assertTrue(data["json"])

    def test_inspect_json_accepts_the_package_path_as_documented(self):
        action, data, _ = self._resolve(["--inspect-json", "/tmp/demo.iflapp"])
        self.assertEqual(action, "inspect_iflapp")
        self.assertEqual(data["path"], "/tmp/demo.iflapp")
        self.assertTrue(data["json"])

    def test_help_lists_the_option_in_the_active_language(self):
        from lib import cliHandler
        from lib import i18n as i18n_module

        previous = i18n_module.i18n.get_current_lang()
        try:
            with _force_language("en"):
                handler = cliHandler.CLIHandler()
                buffer = io.StringIO()
                try:
                    with contextlib.redirect_stdout(buffer):
                        handler.parser.parse_args(["--help"])
                except SystemExit:
                    pass
            text = buffer.getvalue()
            self.assertIn("--verify", text)
            self.assertIn("Check the integrity and signature", text)
        finally:
            i18n_module.i18n.initialize_headless(previous)


if __name__ == "__main__":
    unittest.main()
