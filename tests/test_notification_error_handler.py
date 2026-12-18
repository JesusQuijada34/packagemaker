# -*- coding: utf-8 -*-
"""La notificación de error copia al portapapeles aunque falte ``pyperclip``.

``pyperclip`` no es una dependencia del proyecto. Antes se importaba al llamar
a ``error_handler``, así que la propia notificación de error lanzaba
``ImportError`` (y desde un slot de Qt habría abortado la aplicación).
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import lib.notificationSystem as notifications


class _Manager:
    def __init__(self):
        self.calls = []

    def error(self, title, message, duration=0, actions=None, **kwargs):
        self.calls.append((title, message, actions))
        return "notification"


class _Clipboard:
    def __init__(self):
        self.text = None

    def setText(self, text):
        self.text = text


def _prepare(monkeypatch, clipboard):
    manager = _Manager()
    monkeypatch.setattr(notifications, "get_notification_manager", lambda: manager)
    monkeypatch.setattr(notifications, "QApplication", type("_App", (), {"clipboard": staticmethod(lambda: clipboard)}))
    monkeypatch.setitem(sys.modules, "pyperclip", None)
    confirmations = []
    monkeypatch.setattr(notifications, "success", lambda *a, **k: confirmations.append((a, k)))
    return manager, confirmations


def test_error_handler_uses_the_qt_clipboard_without_pyperclip(monkeypatch):
    clipboard = _Clipboard()
    manager, confirmations = _prepare(monkeypatch, clipboard)

    widget = notifications.error_handler("Error", "fallo", "detalle")
    assert widget == "notification"

    action = manager.calls[0][2][0]
    action.callback()

    assert clipboard.text == "fallo\ndetalle"
    assert confirmations


def test_error_handler_survives_a_missing_clipboard(monkeypatch):
    manager, confirmations = _prepare(monkeypatch, None)

    notifications.error_handler("Error", "fallo")
    action = manager.calls[0][2][0]
    action.callback()

    assert confirmations == []


def _catalog(code):
    data = json.loads((ROOT / "lang" / f"{code}.json").read_text(encoding="utf-8"))
    return data["notifications"]


def test_every_catalog_translates_the_copy_confirmation():
    """La confirmación de «error copiado» no puede quedar en español.

    ``error_handler`` la escribía a mano, así que en cualquier idioma la
    tarjeta mostraba «Copiado» y «Error copiado al portapapeles»
    (R-4a7c9e12).
    """
    english = _catalog("en")
    assert english["copy_done"] == "Copied"
    assert english["copy_done_message"] == "Error copied to the clipboard"

    codes = sorted(path.stem for path in (ROOT / "lang").glob("*.json"))
    assert len(codes) == 14
    for code in codes:
        catalog = _catalog(code)
        assert "copy_done" in catalog, f"{code} no traduce la confirmación"
        assert "copy_done_message" in catalog, f"{code} no traduce el mensaje"
        if code != "en":
            assert catalog["copy_done"] != english["copy_done"], code
            assert catalog["copy_done_message"] != english["copy_done_message"], code


def test_copy_confirmation_follows_the_active_language(monkeypatch):
    """En inglés la tarjeta confirma en inglés, no con el literal español."""
    import lib.i18n as i18n_module

    previous = i18n_module.i18n.get_current_lang()
    i18n_module.i18n.initialize_headless("en")
    try:
        clipboard = _Clipboard()
        manager, confirmations = _prepare(monkeypatch, clipboard)

        notifications.error_handler("Error", "fallo", "detalle")
        manager.calls[0][2][0].callback()

        assert clipboard.text == "fallo\ndetalle"
        title, message = confirmations[0][0][:2]
        assert title == i18n_module.tr("notifications.copy_done")
        assert message == i18n_module.tr("notifications.copy_done_message")
        assert (title, message) == ("Copied", "Error copied to the clipboard")
        assert title != "Copiado"
        assert message != "Error copiado al portapapeles"
    finally:
        i18n_module.i18n.initialize_headless(previous)
