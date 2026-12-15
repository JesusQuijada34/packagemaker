# -*- coding: utf-8 -*-
"""Las ventanas del updater deben seguir el idioma de la interfaz (Q-020).

``ModernUpdaterWindow``, ``IFLAPPInstallerWindow``, ``LicenseTermsDialog``,
``EXEInstallerWindow`` e ``InstallConsoleDialog`` mezclaban ``tr()`` con textos
fijos en español: al cambiar el idioma, la actualización y la instalación de
paquetes seguían mostrando «Instalando paquete...», «Rechazar y Salir» o
«Limpiar Consola». La prueba construye las ventanas sin red y exige el texto
inglés del catálogo.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6.QtWidgets", reason="PyQt6 no instalado")

from PyQt6.QtWidgets import QApplication, QLabel  # noqa: E402

LANG_DIR = ROOT / "lang"
LANGUAGES = ("es", "en", "fr", "de", "it", "pt", "nl", "pl", "tr", "ru", "ja", "ko", "zh", "ar")
UPDATER_KEYS = (
    "updater.title_system",
    "updater.updating_app",
    "updater.preparing",
    "updater.hide",
    "updater.tray_background",
    "updater.tray_unavailable",
    "updater.title_iflapp_installer",
    "updater.installing_package",
    "updater.destination",
    "updater.package_installed",
    "updater.title_license",
    "updater.license_heading",
    "updater.license_accept",
    "updater.reject_exit",
    "updater.accept_continue",
    "updater.title_setup_installer",
    "updater.installing_from_setup",
    "updater.file_label",
    "updater.setup_installed",
    "install_console.clear",
)

#: «File» es la palabra italiana de la interfaz, no una traducción perdida.
_COGNATES = {("it", "updater.file_label")}

_APP = None


def _app() -> QApplication:
    global _APP
    _APP = QApplication.instance() or QApplication([])
    return _APP


def _flatten(data, prefix=""):
    flat = {}
    for key, value in data.items():
        if key.startswith("_"):
            continue
        full = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            flat.update(_flatten(value, full))
        else:
            flat[full] = value
    return flat


def _catalog(code):
    return _flatten(json.loads((LANG_DIR / f"{code}.json").read_text(encoding="utf-8")))


@pytest.fixture()
def offline_english(monkeypatch):
    """Interfaz en inglés sin red: sin caché de traducción ni traducción automática."""
    import lib.i18n as i18n_module
    import lib.pm_data as pm_data

    class _EmptyStore:
        def get_translation_cache(self, lang):
            return {}

        def set_translation_cache_entry(self, *args, **kwargs):
            return None

        def save(self):
            return True

    previous = i18n_module.i18n.get_current_lang()
    monkeypatch.setattr(pm_data, "get_pm_data", lambda: _EmptyStore())
    monkeypatch.setattr(i18n_module.i18n, "_auto_translate", False)
    monkeypatch.setattr(i18n_module.i18n, "_translator", None)
    i18n_module.i18n.initialize(_app(), "en")
    try:
        yield
    finally:
        i18n_module.i18n.load_translation(previous)


def test_updater_window_follows_the_language_offline(offline_english, monkeypatch):
    from lib.coreUpdater import windows

    # Las ventanas arrancan su instalación con un QTimer de 500 ms: si se
    # dispara, deja un hilo descargando de una URL falsa y Qt aborta al cerrar.
    monkeypatch.setattr(windows.ModernUpdaterWindow, "start_install", lambda *a, **k: None)
    # La ventana registra una bandeja del sistema; en offscreen no hace falta.
    monkeypatch.setattr(windows, "set_updater_window", lambda *a, **k: None)
    monkeypatch.setattr(windows, "get_tray_icon", lambda: object())
    window = windows.ModernUpdaterWindow(
        {"app": "demo", "version": "v1.0-26.11-10.05", "platform": "Danenone"},
        "https://example.invalid/demo.zip",
    )
    try:
        assert window.lbl_main.text() == "Updating demo"
        assert window.lbl_status.text() == "Preparing..."
        assert window.btn_hide.text() == "Hide"
    finally:
        window.close()
        window.deleteLater()


def test_updater_hide_button_keeps_the_window_without_a_tray(offline_english, monkeypatch):
    """Sin bandeja visible el botón Ocultar dejaba la ventana inalcanzable (R-2d7e5a94)."""
    from lib.coreUpdater import windows

    class _Tray:
        def __init__(self):
            self.messages = []

        def showMessage(self, *args):
            self.messages.append(args)

    monkeypatch.setattr(windows.ModernUpdaterWindow, "start_install", lambda *a, **k: None)
    monkeypatch.setattr(windows, "set_updater_window", lambda *a, **k: None)
    tray = _Tray()
    monkeypatch.setattr(windows, "get_tray_icon", lambda: tray)
    window = windows.ModernUpdaterWindow(
        {"app": "demo", "version": "v1.0-26.11-10.05", "platform": "Danenone"},
        "https://example.invalid/demo.zip",
    )
    try:
        window.show()
        _app().processEvents()

        monkeypatch.setattr(windows, "_tray_available", lambda: False)
        window.hide_to_tray()
        assert window.isVisible()
        assert window.lbl_status.text() == (
            "The system tray is not available; the updater stays in this window."
        )
        assert tray.messages == []

        monkeypatch.setattr(windows, "_tray_available", lambda: True)
        window.hide_to_tray()
        assert not window.isVisible()
        assert len(tray.messages) == 1
        title, message, _icon, timeout = tray.messages[0]
        assert title == "System Updater"
        assert message == (
            "The updater keeps running in the background. "
            "Double-click the tray icon to show it again."
        )
        assert timeout == 3000
    finally:
        window.close()
        window.deleteLater()


def test_updater_splash_tagline_follows_the_language(offline_english, monkeypatch):
    """El splash del canal .iflapp mostraba «Actualizando …» en cualquier idioma."""
    from lib.coreUpdater import installer

    captured = {}

    class _Splash:
        def __init__(self, **kwargs):
            captured.update(kwargs)

        def launch(self):
            return self

        def close(self):
            pass

    class _Window:
        def __init__(self, *args, **kwargs):
            pass

        def show(self):
            pass

    class _App:
        def __init__(self, *args, **kwargs):
            pass

        @staticmethod
        def processEvents():
            pass

        def exec(self):
            return 0

    monkeypatch.setattr(installer, "HAS_LEVIATHAN", True)
    monkeypatch.setattr(installer, "InmersiveSplash", _Splash)
    monkeypatch.setattr(installer, "ModernUpdaterWindow", _Window)
    monkeypatch.setattr(installer, "QApplication", _App)

    assert installer._update_from_iflapp(
        {"app": "demo"}, "https://example.invalid/demo.zip"
    )
    assert captured["subtitle"] == "Updating demo"


def test_iflapp_installer_follows_the_language_offline(offline_english, tmp_path, monkeypatch):
    from lib.coreUpdater import windows

    monkeypatch.setattr(
        windows.IFLAPPInstallerWindow, "start_installation", lambda *a, **k: None
    )
    window = windows.IFLAPPInstallerWindow("demo.iflapp", str(tmp_path))
    try:
        assert window.lbl_main.text() == "Installing package..."
        assert window.lbl_status.text() == f"Destination: {tmp_path}"
    finally:
        window.close()
        window.deleteLater()


def test_license_dialog_follows_the_language_offline(offline_english):
    from lib.coreUpdater import windows

    dialog = windows.LicenseTermsDialog(app_name="Demo", license_text="Terms")
    try:
        assert dialog.chk_accept.text() == "I have read and accept the license terms"
        assert dialog.btn_reject.text() == "Decline and Exit"
        assert dialog.btn_accept.text() == "Accept and Continue ✓"
        assert any(
            label.text() == "📜 License Terms - Demo"
            for label in dialog.findChildren(QLabel)
        )
    finally:
        dialog.close()
        dialog.deleteLater()


def test_setup_installer_follows_the_language_offline(offline_english, monkeypatch):
    from lib.coreUpdater import windows

    monkeypatch.setattr(
        windows.EXEInstallerWindow, "start_installation", lambda *a, **k: None
    )
    window = windows.EXEInstallerWindow("https://example.invalid/setup.exe", "setup.exe")
    try:
        assert window.lbl_main.text() == "Installing from setup..."
        assert window.lbl_status.text() == "File: setup.exe"
    finally:
        window.close()
        window.deleteLater()


def test_install_console_follows_the_language_offline(offline_english):
    from lib.coreUpdater.installConsoleDialog import InstallConsoleDialog

    dialog = InstallConsoleDialog()
    try:
        assert dialog.btn_clear.text() == "Clear Console"
    finally:
        dialog.close()
        dialog.deleteLater()


def test_every_updater_key_exists_in_every_catalog():
    catalogs = {code: _catalog(code) for code in LANGUAGES}
    missing = {
        code: sorted(key for key in UPDATER_KEYS if key not in catalog)
        for code, catalog in catalogs.items()
    }
    assert missing == {code: [] for code in LANGUAGES}, f"claves sin entrada: {missing}"


def test_every_updater_key_is_really_translated():
    english = _catalog("en")
    offenders = {}
    for code in LANGUAGES:
        if code == "en":
            continue
        catalog = _catalog(code)
        untranslated = sorted(
            key
            for key in UPDATER_KEYS
            if catalog[key] == english[key] and (code, key) not in _COGNATES
        )
        if untranslated:
            offenders[code] = untranslated
    assert offenders == {}, f"claves sin traducir: {offenders}"


def test_every_updater_key_keeps_its_placeholders():
    import re

    source = _catalog("es")
    placeholder = re.compile(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}")
    offenders = {}
    for code in LANGUAGES:
        catalog = _catalog(code)
        for key in UPDATER_KEYS:
            expected = set(placeholder.findall(source[key]))
            actual = set(placeholder.findall(catalog[key]))
            if expected != actual:
                offenders.setdefault(code, []).append((key, sorted(expected), sorted(actual)))
    assert offenders == {}, f"marcadores perdidos: {offenders}"
