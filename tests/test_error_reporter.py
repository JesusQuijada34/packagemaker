# -*- coding: utf-8 -*-
"""Mejora aprobada Q-001: reporte de errores opcional y desactivado por defecto.

Verifica con el código real que:

- sin consentimiento no se envía nada;
- el cuerpo no filtra rutas absolutas, el nombre de usuario ni credenciales;
- un fallo del emisor no se propaga;
- el ``excepthook`` encadenado conserva el comportamiento original.
"""

import sys
import threading
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


@pytest.fixture
def store(tmp_path, monkeypatch):
    from lib import pm_data

    data_store = pm_data.PMDataStore(path=tmp_path / "pm.data")
    monkeypatch.setattr(pm_data, "_store", data_store)
    return data_store


def _raise_and_capture():
    try:
        raise RuntimeError("boom")
    except RuntimeError:
        return sys.exc_info()


def test_disabled_by_default(store):
    from lib import errorReporter

    sent = []
    assert errorReporter.is_enabled() is False
    assert errorReporter.report_exception(*_raise_and_capture(), sender=sent.append) is False
    time.sleep(0.05)
    assert sent == []


def test_enabled_without_endpoint_stays_off(store):
    from lib import errorReporter

    store.set_user(errorReporter.SETTING_ENABLED, True)
    assert errorReporter.is_enabled() is False


def test_enabled_report_is_sanitized(store):
    from lib import errorReporter

    store.set_user(errorReporter.SETTING_ENABLED, True)
    store.set_user(errorReporter.SETTING_ENDPOINT, "https://example.invalid/report")

    captured = []
    done = threading.Event()

    def sender(endpoint, payload):
        captured.append((endpoint, payload))
        done.set()

    assert errorReporter.report_exception(*_raise_and_capture(), sender=sender) is True
    assert done.wait(2.0), "el envío no se programó"
    endpoint, payload = captured[0]
    assert endpoint == "https://example.invalid/report"
    assert payload["exception"] == "RuntimeError"
    assert payload["message"] == "boom"
    assert "<path>" in payload["traceback"]
    assert str(Path.home()) not in payload["traceback"]
    assert "password" not in payload["traceback"].lower()


def test_sender_failure_is_swallowed(store):
    from lib import errorReporter

    store.set_user(errorReporter.SETTING_ENABLED, True)
    store.set_user(errorReporter.SETTING_ENDPOINT, "https://example.invalid/report")
    done = threading.Event()

    def sender(endpoint, payload):
        done.set()
        raise OSError("sin red")

    assert errorReporter.report_exception(*_raise_and_capture(), sender=sender) is True
    assert done.wait(2.0)
    time.sleep(0.05)  # deja que el hilo consuma la excepción


def test_sanitize_redacts_paths_and_secrets():
    from lib import errorReporter

    text = (
        "Fallo en C:\\Users\\Jesus\\proyecto\\app.py y en /home/jesus/app.py "
        "con token=abc123 password: hunter2"
    )
    cleaned = errorReporter.sanitize(text, home="/home/jesus")
    assert "C:\\Users\\Jesus" not in cleaned
    assert "/home/jesus" not in cleaned
    assert "abc123" not in cleaned
    assert "hunter2" not in cleaned
    assert "<path>" in cleaned
    assert "<redacted>" in cleaned


def test_sanitize_redacts_json_style_credentials_and_bearer_tokens():
    from lib import errorReporter

    cleaned = errorReporter.sanitize(
        '{"api_key": "sk-live-1234567890"} y '
        "Authorization: Bearer ghp_abcdef1234567890",
        home="/home/jesus",
    )
    assert "sk-live-1234567890" not in cleaned
    assert "ghp_abcdef1234567890" not in cleaned
    assert '"api_key": "<redacted>"' in cleaned
    assert "<redacted>" in cleaned


def test_sanitize_redacts_bare_provider_tokens_and_jwts():
    from lib import errorReporter

    cleaned = errorReporter.sanitize(
        "slack xoxb-" "fakefakefake-fakefakefake-AbCdEfGhIjKlMnOpQrStUvWx\n"
        "google AIza" "SyD-fakefakefakefakefakefakefakefakefake\n"
        "aws AKIA" "FAKEFAKEFAKEFAKE\n"
        "sesión eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9."
        "eyJzdWIiOiIxMjM0NTY3ODkwIn0."
        "dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U",
        home="/home/jesus",
    )
    for secret in (
        "xoxb-fakefakefake-fakefakefake-AbCdEfGhIjKlMnOpQrStUvWx",
        "AIzaSyD-fakefakefakefakefakefakefakefakefake",
        "AKIA" "FAKEFAKEFAKEFAKE",
        "dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U",
    ):
        assert secret not in cleaned
    assert cleaned.count("<redacted>") == 4


def test_sanitize_redacts_compound_keys_and_embedded_credentials():
    from lib import errorReporter

    cleaned = errorReporter.sanitize(
        'client_secret: "oauth-value"\n'
        "AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI\n"
        "Authorization: Basic dXNlcjpwYXNz\n"
        "https://alice:s3cr3t@example.com/repo.git",
        home="/home/jesus",
    )
    for secret in ("oauth-value", "wJalrXUtnFEMI", "dXNlcjpwYXNz", "s3cr3t"):
        assert secret not in cleaned
    assert 'client_secret: "<redacted>"' in cleaned
    assert "https://alice:<redacted>@example.com/repo.git" in cleaned


def test_sanitize_redacts_windows_forward_slashes_unc_and_file_urls():
    from lib import errorReporter

    text = (
        "fallo en D:/Proyectos/Alice/app.py, "
        "en \\\\servidor\\recurso\\app.py y "
        "en file:///C:/Users/Bob/x.py"
    )
    cleaned = errorReporter.sanitize(text, home="/home/alice")
    assert "D:/Proyectos/Alice" not in cleaned
    assert "servidor" not in cleaned
    assert "C:/Users/Bob" not in cleaned
    assert cleaned.count("<path>") == 3


def test_sanitize_redacts_quoted_paths_with_spaces_completely():
    from lib import errorReporter

    cleaned = errorReporter.sanitize(
        'File "C:\\Program Files\\App\\app.exe", line 5 y '
        'el archivo "/home/John Doe/x.py" no existe',
        home="/home/alice",
    )
    assert "Program Files" not in cleaned
    assert "Files\\App" not in cleaned
    assert "app.exe" not in cleaned
    assert "John Doe" not in cleaned
    assert "Doe/x.py" not in cleaned
    assert cleaned.count("<path>") == 2


def test_sanitize_replaces_home_with_either_separator():
    from lib import errorReporter

    cleaned = errorReporter.sanitize(
        "Fallo en C:\\Users\\Alice\\app.py y en C:/Users/Alice/app.py",
        home="C:\\Users\\Alice",
    )
    assert "Alice" not in cleaned


def test_sanitize_preserves_urls_and_relative_paths():
    from lib import errorReporter

    text = "mira https://github.com/x/y/issues/1 y lib/app.py"
    assert errorReporter.sanitize(text) == text


def test_sanitize_redacts_tokens_whose_format_has_no_key_name():
    from lib import errorReporter

    telegram = "123456789:" "AAHfakefakefakefakefakefakefakefake"
    discord = (
        "https://discord.com/api/webhooks/123456789012345678/"
        "AbCdEfGhIjKlMnOpQrStUvWxYz012345"
    )
    sendgrid = "SG.fakefakefakefake.fakefakefakefakefakefakefakefakefakefake"
    digitalocean = "dop_v1_" + "a" * 64
    google = "ya29.fakefakefakefakefakefakefakefakefake"
    cleaned = errorReporter.sanitize(
        f"bot {telegram}\nwebhook {discord}\nsg {sendgrid}\n"
        f"do {digitalocean}\ngo {google}",
        home="/home/jesus",
    )
    for secret in (telegram, discord, sendgrid, digitalocean, google):
        assert secret not in cleaned
    assert cleaned.count("<redacted>") == 5


def test_sanitize_preserves_identifiers_that_only_look_like_tokens():
    from lib import errorReporter

    text = (
        "a las 12:34:56, SKU-1234, "
        "https://discord.com/channels/123456789/987654321, "
        "ya29 sin punto, SG.short, dop_v1_corto, 1234567:abc"
    )
    assert errorReporter.sanitize(text) == text


def test_excepthook_chain_preserves_original(store):
    from lib import errorReporter

    calls = []
    original = sys.excepthook
    try:
        sys.excepthook = lambda *info: calls.append(info[0])
        errorReporter.install_excepthook(sender=lambda *a: None)
        exc_info = _raise_and_capture()
        sys.excepthook(*exc_info)
    finally:
        sys.excepthook = original
    assert calls == [RuntimeError]
