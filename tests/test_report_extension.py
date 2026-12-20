# -*- coding: utf-8 -*-
"""Extensión de reportes: issues de GitHub firmados con la cuenta del usuario.

Se prueba con dobles de la red (``_request`` sustituido), pero todo lo demás
es código real: saneado, huella, cola, cuerpo del issue y captura de fallos.
"""

import json
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lib import (  # noqa: E402
    crash_capture,
    github_issue_reporter,
    i18n,
    report_queue,
    report_telemetry,
)


class TelemetrySanitizeTest(unittest.TestCase):
    def test_absolute_paths_are_removed(self):
        text = "fallo en /home/jesus/Documents/app.py y en C:\\Users\\Jesus\\app.py"
        cleaned = report_telemetry.sanitize(text)
        self.assertNotIn("/home/jesus", cleaned)
        self.assertNotIn("C:\\Users\\Jesus", cleaned)
        self.assertIn("<path>", cleaned)

    def test_home_is_replaced_even_with_spaces(self):
        cleaned = report_telemetry.sanitize(
            "ruta /home/Jesus Quijada/proyecto/x.py", home="/home/Jesus Quijada"
        )
        self.assertNotIn("Jesus Quijada", cleaned)

    def test_credentials_are_redacted(self):
        cleaned = report_telemetry.sanitize("token=ghp_secreto123 password: hunter2")
        self.assertNotIn("ghp_secreto123", cleaned)
        self.assertNotIn("hunter2", cleaned)
        self.assertIn("<redacted>", cleaned)

    def test_json_style_credentials_are_redacted(self):
        # Un JSON pegado en un reporte (``data/pm.data``, ``settings.json``)
        # usa claves entrecomilladas; sin cubrirlas, la clave salía intacta.
        cleaned = report_telemetry.sanitize(
            '{"api_key": "sk-live-1234567890", "password": "hunter2"}'
        )
        self.assertNotIn("sk-live-1234567890", cleaned)
        self.assertNotIn("hunter2", cleaned)
        self.assertIn('"api_key": "<redacted>"', cleaned)

    def test_single_quoted_and_spaced_credentials_are_redacted(self):
        cleaned = report_telemetry.sanitize(
            "{'secret' : 's3cr3t-value', 'api-key' = 'otro-valor'}"
        )
        self.assertNotIn("s3cr3t-value", cleaned)
        self.assertNotIn("otro-valor", cleaned)

    def test_quoted_password_with_spaces_is_redacted_whole(self):
        cleaned = report_telemetry.sanitize(
            '{"password": "correct horse battery staple"}'
        )
        self.assertNotIn("correct", cleaned)
        self.assertNotIn("battery", cleaned)
        self.assertIn('"password": "<redacted>"', cleaned)

    def test_bearer_tokens_are_redacted(self):
        cleaned = report_telemetry.sanitize(
            "Authorization: Bearer ghp_abcdef1234567890"
        )
        self.assertNotIn("ghp_abcdef1234567890", cleaned)
        self.assertIn("<redacted>", cleaned)

    def test_github_tokens_without_key_name_are_redacted(self):
        cleaned = report_telemetry.sanitize(
            "fallo con ghp_abcdef1234567890ABCDEF y github_pat_11ABCDEFG0abcdefghij"
        )
        self.assertNotIn("ghp_abcdef1234567890ABCDEF", cleaned)
        self.assertNotIn("github_pat_11ABCDEFG0abcdefghij", cleaned)
        self.assertIn("<redacted>", cleaned)

    def test_bare_provider_tokens_are_redacted(self):
        # Un log de build o un archivo de configuración puede llevar el token
        # del proveedor sin el nombre de la clave; antes sólo se cubrían los de
        # GitHub y el resto salía intacto en el issue y en el contexto de AIDE.
        tokens = (
            # Los prefijos van separados del cuerpo para que el escáner de
            # secretos de GitHub no confunda estas muestras sintéticas con
            # credenciales reales; en tiempo de ejecución son una sola cadena.
            "xoxb-" "fakefakefake-fakefakefake-AbCdEfGhIjKlMnOpQrStUvWx",
            "AIza" "SyD-fakefakefakefakefakefakefakefakefake",
            "AKIA" "FAKEFAKEFAKEFAKE",
            "ASIA" "FAKEFAKEFAKEFAKE",
            "glpat-" "fakefakefakefakefake",
            "npm_" "fakefakefakefakefakefakefakefakefake",
            "hf_" "fakefakefakefakefakefakefakefakefake",
            "sk-" "proj-fakefakefakefakefakefakefakefakefake",
            "sk-" "ant-api03-fakefakefakefakefakefakefakefake",
            "sk_" "live_" "fakefakefakefakefakefake",
        )
        cleaned = report_telemetry.sanitize("tokens: " + " ".join(tokens))
        for token in tokens:
            self.assertNotIn(token, cleaned)
        self.assertNotIn("xoxb-", cleaned)
        self.assertEqual(cleaned.count("<redacted>"), len(tokens))

    def test_jwt_is_redacted(self):
        token = (
            "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9."
            "eyJzdWIiOiIxMjM0NTY3ODkwIn0."
            "dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U"
        )
        cleaned = report_telemetry.sanitize("sesión " + token)
        self.assertNotIn(token, cleaned)
        self.assertIn("<redacted>", cleaned)

    def test_json_private_key_value_is_redacted(self):
        cleaned = report_telemetry.sanitize(
            '{"private_key": "MIIEvQIBADANBgkqhkiG9w0BAQEFAASC"}'
        )
        self.assertNotIn("MIIEvQIBADANBgkqhkiG9w0BAQEFAASC", cleaned)
        self.assertIn('"private_key": "<redacted>"', cleaned)

    def test_token_like_words_are_preserved(self):
        text = (
            "scikit-learn y sk-learn son librerías; npm install express; "
            "AIza y AKIA no son claves; tokenizer: 42 y key: value"
        )
        self.assertEqual(report_telemetry.sanitize(text), text)

    def test_compound_credential_keys_are_redacted(self):
        # ``client_secret``, ``access_token`` o ``aws_secret_access_key`` no
        # son la palabra exacta del patrón, así que se comparan por segmentos.
        cleaned = report_telemetry.sanitize(
            "client_secret: 'oauth-value'\n"
            "AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI\n"
            "access_token=abc123token\n"
            '{"refresh_token": "refresh-value"}'
        )
        for secret in (
            "oauth-value",
            "wJalrXUtnFEMI",
            "abc123token",
            "refresh-value",
        ):
            self.assertNotIn(secret, cleaned)
        self.assertIn("client_secret: '<redacted>'", cleaned)
        self.assertIn("AWS_SECRET_ACCESS_KEY=<redacted>", cleaned)

    def test_non_credential_keys_that_share_letters_are_preserved(self):
        text = "tokenizer: 42 y key: value"
        self.assertEqual(report_telemetry.sanitize(text), text)

    def test_basic_auth_and_url_credentials_are_redacted(self):
        cleaned = report_telemetry.sanitize(
            "Authorization: Basic dXNlcjpwYXNz\n"
            "clonado desde https://alice:s3cr3t@example.com/repo.git"
        )
        self.assertNotIn("dXNlcjpwYXNz", cleaned)
        self.assertNotIn("s3cr3t", cleaned)
        self.assertIn("Basic <redacted>", cleaned)
        self.assertIn("https://alice:<redacted>@example.com/repo.git", cleaned)

    def test_private_key_blocks_are_redacted(self):
        block = (
            "-----BEGIN RSA PRIVATE KEY-----\n"
            "MIIEowIBAAKCAQEA\n"
            "-----END RSA PRIVATE KEY-----"
        )
        cleaned = report_telemetry.sanitize("clave:\n" + block)
        self.assertNotIn("MIIEowIBAAKCAQEA", cleaned)
        self.assertNotIn("PRIVATE KEY", cleaned)
        self.assertIn("<redacted>", cleaned)

    def test_truncated_private_key_block_is_redacted_to_the_end(self):
        cleaned = report_telemetry.sanitize(
            "-----BEGIN OPENSSH PRIVATE KEY-----\nb3BlbnNzaC1rZXk\n"
        )
        self.assertNotIn("b3BlbnNzaC1rZXk", cleaned)

    def test_windows_paths_with_forward_slashes_and_unc_are_removed(self):
        text = (
            "fallo en D:/Proyectos/Alice/app.py, "
            "en \\\\servidor\\recurso\\app.py y "
            "en file:///C:/Users/Bob/x.py"
        )
        cleaned = report_telemetry.sanitize(text, home="/home/alice")
        self.assertNotIn("D:/Proyectos/Alice", cleaned)
        self.assertNotIn("servidor", cleaned)
        self.assertNotIn("C:/Users/Bob", cleaned)
        self.assertEqual(cleaned.count("<path>"), 3)

    def test_quoted_paths_with_spaces_are_removed_completely(self):
        cleaned = report_telemetry.sanitize(
            'File "C:\\Program Files\\App\\app.exe", line 5 y '
            'el archivo "/home/John Doe/x.py" no existe',
            home="/home/alice",
        )
        self.assertNotIn("Program Files", cleaned)
        self.assertNotIn("Files\\App", cleaned)
        self.assertNotIn("app.exe", cleaned)
        self.assertNotIn("John Doe", cleaned)
        self.assertNotIn("Doe/x.py", cleaned)
        self.assertEqual(cleaned.count("<path>"), 2)

    def test_urls_and_relative_paths_are_preserved(self):
        text = "mira https://github.com/x/y/issues/1 y lib/app.py"
        self.assertEqual(report_telemetry.sanitize(text), text)

    def test_environment_has_no_personal_data(self):
        environment = report_telemetry.collect_environment()
        blob = json.dumps(environment).lower()
        for forbidden in ("home", "user", "hostname", "token", "password"):
            self.assertNotIn(forbidden, blob)
        # Sí debe traer lo que sirve para diagnosticar.
        for required in ("app_version", "python_version", "os", "architecture"):
            self.assertIn(required, environment)

    def test_fingerprint_is_stable_and_discriminating(self):
        first = report_telemetry.fingerprint("ValueError", "boom")
        self.assertEqual(first, report_telemetry.fingerprint("ValueError", "boom"))
        self.assertNotEqual(first, report_telemetry.fingerprint("TypeError", "boom"))
        self.assertNotEqual(first, report_telemetry.fingerprint("ValueError", "otro"))


class IssueBodyTest(unittest.TestCase):
    def setUp(self):
        self._previous_lang = i18n.i18n._current_lang
        i18n.i18n._current_lang = "es"

    def tearDown(self):
        i18n.i18n._current_lang = self._previous_lang

    def test_body_includes_environment_and_sanitizes_description(self):
        report = github_issue_reporter.Report(
            title="Fallo",
            description="pasa en /home/jesus/x.py con token=abc",
            attachments=[("log.txt", "detalle en /home/jesus/y.py")],
        )
        body = github_issue_reporter.build_issue_body(report)
        self.assertIn("## Entorno", body)
        self.assertIn("| PackageMaker |", body)
        self.assertNotIn("/home/jesus", body)
        self.assertNotIn("token=abc", body)
        self.assertIn("Archivos adjuntos", body)

    def test_body_headings_follow_the_interface_language(self):
        """Con la interfaz en inglés el issue no debe mezclar español."""
        i18n.i18n._current_lang = "en"
        report = github_issue_reporter.Report(
            title="Crash",
            description="details",
            traceback_text="Traceback (most recent call last): ...",
            attachments=[("log.txt", "x")],
        )
        body = github_issue_reporter.build_issue_body(report)
        for expected in (
            "## Description",
            "## Traceback",
            "## Environment",
            "Attached files",
            "Report sent from the application",
        ):
            self.assertIn(expected, body)
        for spanish in (
            "## Descripción",
            "## Traza",
            "## Entorno",
            "Archivos adjuntos",
            "Reporte enviado desde",
        ):
            self.assertNotIn(spanish, body)

    def test_unknown_environment_value_follows_the_interface_language(self):
        i18n.i18n._current_lang = "en"
        self.assertEqual(report_telemetry._display(report_telemetry._UNKNOWN), "unknown")
        i18n.i18n._current_lang = "es"
        self.assertEqual(
            report_telemetry._display(report_telemetry._UNKNOWN), "desconocida"
        )

    def test_fingerprint_marker_is_present(self):
        report = github_issue_reporter.Report(
            title="Fallo", description="x", fingerprint="abc123"
        )
        self.assertIn("<!-- pm-fingerprint: abc123 -->",
                      github_issue_reporter.build_issue_body(report))

    def test_attachment_name_is_sanitized(self):
        report = github_issue_reporter.Report(
            title="t", description="d", attachments=[("../../etc/passwd", "x")]
        )
        body = github_issue_reporter.build_issue_body(report)
        self.assertNotIn("../../etc/passwd", body)


class CreateIssueTest(unittest.TestCase):
    def setUp(self):
        self.calls = []

    def _fake_request(self, method, url, token, payload=None, **kwargs):
        self.calls.append((method, url, payload))
        if "/search/issues" in url:
            return {"items": []}
        return {"number": 42, "html_url": "https://github.com/x/y/issues/42"}

    def test_without_token_nothing_is_sent(self):
        with mock.patch.object(github_issue_reporter, "_token", return_value=""):
            result = github_issue_reporter.create_issue(
                github_issue_reporter.Report(title="t", description="d")
            )
        self.assertFalse(result.ok)
        self.assertEqual(self.calls, [])

    def test_issue_is_created_with_labels(self):
        with mock.patch.object(github_issue_reporter, "_token", return_value="tok"), \
                mock.patch.object(github_issue_reporter, "_request", self._fake_request):
            result = github_issue_reporter.create_issue(
                github_issue_reporter.Report(title="t", description="d", kind="bug")
            )
        self.assertTrue(result.ok)
        self.assertEqual(result.issue_number, 42)
        method, url, payload = self.calls[-1]
        self.assertEqual(method, "POST")
        self.assertTrue(url.endswith("/repos/JesusQuijada34/packagemaker/issues"))
        self.assertIn("bug", payload["labels"])

    def test_duplicate_fingerprint_comments_instead_of_opening(self):
        def _request(method, url, token, payload=None, **kwargs):
            self.calls.append((method, url, payload))
            if "/search/issues" in url:
                return {"items": [{"number": 7, "body": "<!-- pm-fingerprint: abc -->"}]}
            return {"html_url": "https://github.com/x/y/issues/7#comment"}

        with mock.patch.object(github_issue_reporter, "_token", return_value="tok"), \
                mock.patch.object(github_issue_reporter, "_request", _request):
            result = github_issue_reporter.create_issue(
                github_issue_reporter.Report(
                    title="t", description="d", fingerprint="abc"
                )
            )
        self.assertTrue(result.ok)
        self.assertTrue(result.deduplicated)
        self.assertTrue(self.calls[-1][1].endswith("/issues/7/comments"))

    def test_network_error_is_reported_not_raised(self):
        def _boom(*args, **kwargs):
            raise RuntimeError("Sin conexión con GitHub")

        with mock.patch.object(github_issue_reporter, "_token", return_value="tok"), \
                mock.patch.object(github_issue_reporter, "_request", _boom):
            result = github_issue_reporter.create_issue(
                github_issue_reporter.Report(title="t", description="d")
            )
        self.assertFalse(result.ok)
        self.assertIn("conexión", result.error)


class QueueTest(unittest.TestCase):
    def setUp(self):
        self._original = report_queue._queue_path
        self.tmp = Path(self.id().replace(".", "_") + "_queue.json")
        report_queue._queue_path = lambda: self.tmp
        self.tmp.unlink(missing_ok=True)

    def tearDown(self):
        report_queue._queue_path = self._original
        self.tmp.unlink(missing_ok=True)
        self.tmp.with_name("report_sent.json").unlink(missing_ok=True)

    def test_enqueue_and_count(self):
        self.assertTrue(report_queue.enqueue({"title": "t", "description": "d"}))
        self.assertEqual(report_queue.count(), 1)

    def test_entry_without_title_is_rejected(self):
        self.assertFalse(report_queue.enqueue({"description": "sin titulo"}))

    def test_drain_keeps_failures(self):
        report_queue.enqueue({"title": "a"})
        report_queue.enqueue({"title": "b"})
        outcome = report_queue.drain(lambda entry: entry["title"] == "a")
        self.assertEqual(outcome, {"sent": 1, "failed": 1})
        remaining = report_queue.pending()
        self.assertEqual(len(remaining), 1)
        self.assertEqual(remaining[0]["title"], "b")

    def test_sent_fingerprints_are_remembered(self):
        self.assertFalse(report_queue.already_sent("abc"))
        report_queue.record_sent("abc")
        self.assertTrue(report_queue.already_sent("abc"))


class CrashCaptureTest(unittest.TestCase):
    def setUp(self):
        self._original = report_queue._queue_path
        self.tmp = Path(self.id().replace(".", "_") + "_crash.json")
        report_queue._queue_path = lambda: self.tmp
        self.tmp.unlink(missing_ok=True)
        self.tmp.with_name("report_sent.json").unlink(missing_ok=True)
        crash_capture.reset_for_tests()

    def tearDown(self):
        report_queue._queue_path = self._original
        self.tmp.unlink(missing_ok=True)
        self.tmp.with_name("report_sent.json").unlink(missing_ok=True)

    def test_failure_without_session_is_queued(self):
        calls = []

        def _spy(*args, **kwargs):
            calls.append(args)
            return github_issue_reporter.Result(ok=True, issue_number=1)

        with mock.patch.object(github_issue_reporter, "_token", return_value=""), \
                mock.patch.object(github_issue_reporter, "report_exception", _spy):
            try:
                raise ValueError("fallo de prueba en /home/jesus/app.py")
            except ValueError:
                crash_capture.capture(*sys.exc_info(), where="arranque")

        self.assertEqual(calls, [], "sin sesión no se debe intentar publicar nada")
        pending = report_queue.pending()
        self.assertEqual(len(pending), 1)
        self.assertTrue(pending[0]["auto"])
        self.assertIn("ValueError", pending[0]["title"])
        self.assertNotIn("/home/jesus", pending[0]["title"])
        self.assertNotIn("/home/jesus", pending[0]["traceback"])

    def test_failure_with_session_is_sent_once(self):
        sent = []

        def _fake_report(exc_type, exc_value, exc_tb, context="", token=""):
            sent.append(context)
            return github_issue_reporter.Result(ok=True, issue_number=9)

        with mock.patch.object(github_issue_reporter, "_token", return_value="tok"), \
                mock.patch.object(github_issue_reporter, "report_exception", _fake_report):
            try:
                raise RuntimeError("boom")
            except RuntimeError:
                crash_capture.capture(*sys.exc_info(), where="interfaz")
                crash_capture.capture(*sys.exc_info(), where="interfaz")

        self.assertEqual(sent, ["interfaz"], "el mismo fallo no se envía dos veces")
        self.assertEqual(report_queue.count(), 0)

    def test_capture_never_raises(self):
        def _boom(*args, **kwargs):
            raise RuntimeError("el reportero falló")

        with mock.patch.object(github_issue_reporter, "has_session", _boom):
            try:
                raise ValueError("original")
            except ValueError:
                crash_capture.capture(*sys.exc_info())  # no debe propagar

    def test_keyboard_interrupt_is_not_reported(self):
        """Ctrl+C en la consola no es un fallo de la aplicación (issue #40)."""
        sent = []

        with mock.patch.object(github_issue_reporter, "_token", return_value="tok"), \
                mock.patch.object(
                    github_issue_reporter,
                    "report_exception",
                    lambda *a, **k: sent.append(a) or github_issue_reporter.Result(ok=True),
                ):
            try:
                raise KeyboardInterrupt()
            except KeyboardInterrupt:
                crash_capture.capture(*sys.exc_info(), where="arranque")

        self.assertEqual(sent, [])
        self.assertEqual(report_queue.count(), 0)

    def test_system_exit_is_not_reported(self):
        sent = []

        with mock.patch.object(github_issue_reporter, "_token", return_value="tok"), \
                mock.patch.object(
                    github_issue_reporter,
                    "report_exception",
                    lambda *a, **k: sent.append(a) or github_issue_reporter.Result(ok=True),
                ):
            try:
                raise SystemExit(0)
            except SystemExit:
                crash_capture.capture(*sys.exc_info(), where="arranque")

        self.assertEqual(sent, [])
        self.assertEqual(report_queue.count(), 0)


class AutoReportSettingTest(unittest.TestCase):
    def setUp(self):
        self._original = report_queue._queue_path
        self.tmp = Path(self.id().replace(".", "_") + "_auto.json")
        report_queue._queue_path = lambda: self.tmp
        self.tmp.unlink(missing_ok=True)
        self.tmp.with_name("report_sent.json").unlink(missing_ok=True)
        crash_capture.reset_for_tests()

    def tearDown(self):
        report_queue._queue_path = self._original
        self.tmp.unlink(missing_ok=True)
        self.tmp.with_name("report_sent.json").unlink(missing_ok=True)

    def test_disabled_setting_prevents_sending(self):
        sent = []

        def _fake_report(*args, **kwargs):
            sent.append(1)
            return github_issue_reporter.Result(ok=True, issue_number=1)

        with mock.patch.object(crash_capture, "auto_report_enabled", lambda: False), \
                mock.patch.object(github_issue_reporter, "_token", return_value="tok"), \
                mock.patch.object(github_issue_reporter, "report_exception", _fake_report):
            try:
                raise ValueError("boom")
            except ValueError:
                crash_capture.capture(*sys.exc_info())

        self.assertEqual(sent, [], "con el envío automático apagado no se publica nada")
        self.assertEqual(report_queue.count(), 1, "pero el fallo no se pierde")

    def test_setting_defaults_to_enabled(self):
        with mock.patch("lib.pm_data.get_pm_data") as store:
            store.return_value.get_user.return_value = True
            self.assertTrue(crash_capture.auto_report_enabled())

    def test_broken_store_falls_back_to_enabled(self):
        with mock.patch("lib.pm_data.get_pm_data", side_effect=RuntimeError("x")):
            self.assertTrue(crash_capture.auto_report_enabled())


class HookTest(unittest.TestCase):
    def test_install_wraps_excepthook(self):
        original = sys.excepthook
        try:
            crash_capture.reset_for_tests()
            crash_capture.install()
            self.assertIsNot(sys.excepthook, original)
            # El hook original sigue ejecutándose: se restaura aquí.
            sys.excepthook = original
        finally:
            sys.excepthook = original


if __name__ == "__main__":
    unittest.main()


def test_environment_table_follows_the_interface_language(_qt_app):
    """Issue #12: la tabla del entorno salía siempre en español."""
    import lib.i18n as i18n_mod
    from lib import report_telemetry

    if i18n_mod.i18n._app is None:
        i18n_mod.i18n.initialize(_qt_app, "es")
    original = i18n_mod.i18n.get_current_lang()
    try:
        i18n_mod.i18n.load_translation("en")
        env = report_telemetry.collect_environment()
        table = report_telemetry.environment_markdown(env)

        assert env["language"] == "en"
        assert "Operating system" in table
        assert "Sistema operativo" not in table
        assert "CPU cores" in table
    finally:
        i18n_mod.i18n.load_translation(original)


def test_environment_distribution_value_follows_the_interface_language(_qt_app):
    """El valor de «distribution» también se traduce, no sólo su etiqueta.

    ``collect_environment()`` escribía ``"código fuente"``/``"congelada"``
    literalmente en español: con la interfaz en inglés la tabla del entorno
    mostraba «Distribution | código fuente» y el cuerpo del issue llevaba la
    palabra en español (reporte del propietario, traducciones incompletas).
    """
    import lib.i18n as i18n_mod

    if i18n_mod.i18n._app is None:
        i18n_mod.i18n.initialize(_qt_app, "es")
    original = i18n_mod.i18n.get_current_lang()
    try:
        expected = {"en": "source code", "fr": "code source", "ja": "ソースコード"}
        for code, translated in expected.items():
            i18n_mod.i18n.load_translation(code)
            env = report_telemetry.collect_environment()
            table = report_telemetry.environment_markdown(env)
            assert env["distribution"] == translated, (code, env["distribution"])
            assert "código fuente" not in table, code

        i18n_mod.i18n.load_translation("en")
        with mock.patch.object(report_telemetry, "_is_frozen", return_value=True):
            assert report_telemetry.collect_environment()["distribution"] == "frozen"
    finally:
        i18n_mod.i18n.load_translation(original)


def test_environment_table_reports_the_active_language(_qt_app):
    """El propio entorno debe decir en qué idioma ve la app el usuario."""
    import lib.i18n as i18n_mod
    from lib import report_telemetry

    if i18n_mod.i18n._app is None:
        i18n_mod.i18n.initialize(_qt_app, "es")
    original = i18n_mod.i18n.get_current_lang()
    try:
        i18n_mod.i18n.load_translation("ja")
        env = report_telemetry.collect_environment()
        assert env["language"] == "ja"
        assert "言語" in report_telemetry.environment_markdown(env)
    finally:
        i18n_mod.i18n.load_translation(original)


class AutomaticReportLanguageTest(unittest.TestCase):
    """R-9e7a4c25: los reportes automáticos siguen el idioma de la interfaz.

    El issue de una excepción y la descarga de un aviso de Qt se redactaban en
    español, así que con la interfaz en inglés el reporte llegaba mezclado.
    """

    def setUp(self):
        self._previous = i18n.i18n._current_lang
        i18n.i18n._current_lang = "en"

    def tearDown(self):
        i18n.i18n._current_lang = self._previous

    def test_queued_crash_description_is_written_in_english(self):
        entries = []
        with (
            mock.patch.object(report_queue, "already_sent", return_value=False),
            mock.patch.object(
                report_queue,
                "enqueue",
                side_effect=lambda entry: entries.append(entry) or True,
            ),
            mock.patch.object(crash_capture, "auto_report_enabled", return_value=False),
        ):
            crash_capture.capture(ValueError, ValueError("boom"), None, where="arranque")
        self.assertEqual(len(entries), 1)
        description = entries[0]["description"]
        self.assertTrue(description.startswith("Uncaught exception during startup."))
        self.assertIn("ValueError: boom", description)
        self.assertNotIn("Excepción", description)

    def test_qt_warning_and_thread_context_are_written_in_english(self):
        self.assertEqual(
            crash_capture.qt_warning_description("QWidgetWindow error"),
            "Qt critical warning:\n\nQWidgetWindow error",
        )
        self.assertEqual(report_telemetry.thread_context("watch"), "thread watch")

    def test_live_report_exception_is_written_in_english(self):
        captured = {}

        def _fake_create_issue(report, token=""):
            captured["report"] = report
            return github_issue_reporter.Result(ok=True, issue_number=1)

        with mock.patch.object(
            github_issue_reporter, "create_issue", side_effect=_fake_create_issue
        ):
            github_issue_reporter.report_exception(
                ValueError, ValueError("boom"), None, context="startup"
            )
        description = captured["report"].description
        self.assertEqual(
            description,
            "The application captured an unhandled exception during startup.",
        )
