# -*- coding: utf-8 -*-
"""Diálogos y barra de estado del editor siguen el idioma (R-9f3c1d58).

El resto de Q-020 en la ventana del editor: los diálogos Diff, Métricas y
Acerca de, la tabla de atajos, los avisos de ``QMessageBox``, la barra de estado
y los mensajes de la consola escribían su texto en español a mano. Ahora piden
sus cadenas a ``tr()`` y las claves ``editor.*`` están traducidas en los catorce
catálogos (la cobertura del catálogo la audita ``test_editor_ui_i18n``).
"""

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6.QtWidgets")

_APP = None


def _app():
    global _APP
    from PyQt6.QtWidgets import QApplication

    if QApplication.instance() is None:
        _APP = QApplication([])
    return QApplication.instance()


@pytest.fixture()
def offline_english(monkeypatch):
    """Interfaz en inglés y sin red: ninguna cadena puede caer a la fuente."""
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


def test_diff_dialog_follows_the_language_offline(offline_english):
    _app()
    from pmCodeEditor import DiffDialog

    dialog = DiffDialog()
    try:
        assert dialog.windowTitle() == "Compare Files - Diff"
        assert dialog.compare_btn.text() == "Compare"
        assert dialog.info_label.text() == "Select two files to compare"
    finally:
        dialog.deleteLater()


def test_diff_result_and_error_are_translated(offline_english):
    _app()
    from lib.i18n import tr

    assert tr("editor.diff_result").format(added=3, removed=1) == (
        "<b>Result:</b> 3 lines added, 1 lines removed"
    )
    assert tr("editor.diff_failed").format(error="boom") == "Could not compare: boom"


def test_metrics_dialog_follows_the_language_offline(offline_english):
    _app()
    from PyQt6.QtWidgets import QLabel

    from pmCodeEditor import MetricsDialog

    dialog = MetricsDialog("print('hola')\n")
    try:
        assert dialog.windowTitle() == "Code Metrics"
        labels = " ".join(label.text() for label in dialog.findChildren(QLabel))
        for expected in ("Total lines", "Code lines", "Cyclomatic complexity", "Words"):
            assert expected in labels, labels
        assert "Líneas" not in labels, labels
    finally:
        dialog.deleteLater()


def test_status_bar_follows_the_language_offline(offline_english):
    _app()
    import pmCodeEditor

    window = pmCodeEditor.EditorWindow()
    try:
        assert window.env_label.text() in ("System", "Portable")
        assert window.deps_label.text() == "Deps: —"
        window.update_title()
        assert window.windowTitle().startswith("Untitled - ")
    finally:
        window.deleteLater()


def test_editor_has_no_hardcoded_spanish_dialog_text():
    source = (ROOT / "pmCodeEditor.py").read_text(encoding="utf-8")
    for literal in (
        "Comparar Archivos - Diff",
        "No se pudo comparar",
        "Selecciona dos archivos para comparar",
        "Líneas Totales",
        "Complejidad Ciclomática",
        "Atajos de teclado",
        "Sin título",
        "Guarde el archivo antes de ejecutar",
        "Deps: verificando",
    ):
        assert literal not in source, f"queda texto en español: {literal!r}"


def test_python_setup_dialog_follows_the_language_offline(offline_english):
    """El diálogo de Python portable también pide sus textos a ``tr()``."""
    _app()
    from PyQt6.QtWidgets import QLabel, QPushButton, QRadioButton

    from pmCodeEditor import PythonSetupDialog

    dialog = PythonSetupDialog()
    try:
        assert dialog.windowTitle() == "Python Setup - PackageMaker IDE"
        labels = [label.text() for label in dialog.findChildren(QLabel)]
        assert "Python Environment Setup" in labels, labels
        assert "Installation Options" in labels, labels
        radios = [radio.text() for radio in dialog.findChildren(QRadioButton)]
        assert any(text.startswith("Download recommended version (Python ") for text in radios), radios
        assert "Choose specific version" in radios, radios
        buttons = [button.text() for button in dialog.findChildren(QPushButton)]
        assert "Use System Python" in buttons and "Continue" in buttons, buttons
        assert "Descargando" not in dialog.status_label.text()
    finally:
        dialog.deleteLater()


def test_interpreter_list_and_cursor_follow_the_language_offline(offline_english):
    _app()
    import pmCodeEditor
    from lib.i18n import tr

    window = pmCodeEditor.EditorWindow()
    try:
        labels = [name for name, _path in window._get_available_interpreters()]
        assert any(label.startswith("System Python") for label in labels), labels
        assert "Python del sistema" not in labels, labels
        assert tr("editor.interpreter_editor").format(major=3, minor=13) == (
            "Editor Python (3.13)"
        )
        assert tr("editor.interpreter_selected") == "Selected Python"
        assert window.cursor_label.text() == "Ln 1, Col 1"
    finally:
        window.deleteLater()


def test_editor_has_no_hardcoded_python_setup_text():
    source = (ROOT / "pmCodeEditor.py").read_text(encoding="utf-8")
    for literal in (
        '"Python Setup - PackageMaker IDE"',
        'QLabel("Python Environment Setup")',
        'QLabel("Installation Options")',
        'QPushButton("Continue")',
        'QPushButton("Use System Python")',
        '"Seleccionar carpeta de proyecto"',
        '"Abrir archivo"',
        '"Todos los archivos (*.*)"',
        '"Usar seleccionado"',
        '"Python del sistema"',
        '"Python seleccionado"',
        'f"Ln {line}, Col {col}"',
        'f"Descargando Python {version}..."',
        'f"Error instalando Python {version}"',
    ):
        assert literal not in source, f"queda texto sin traducir: {literal!r}"


def test_interpreter_config_dialog_follows_the_language_offline(offline_english, monkeypatch):
    """El diálogo de intérpretes y sus avisos también siguen el idioma.

    ``lib/interpreter_config_dialog.py`` escribía en español los avisos de
    ``QMessageBox``, los nombres de intérprete y el estado de la descarga, así
    que con la interfaz en inglés el diálogo seguía en español.
    """
    _app()
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QListWidgetItem, QMessageBox

    from lib.interpreter_config_dialog import InterpreterConfigDialog

    captured = {}

    def _capture(kind, answer):
        def handler(parent, title, text, *args, **kwargs):
            captured[kind] = (title, text)
            return answer

        return staticmethod(handler)

    monkeypatch.setattr(QMessageBox, "information", _capture("info", QMessageBox.StandardButton.Ok))
    monkeypatch.setattr(QMessageBox, "warning", _capture("warning", QMessageBox.StandardButton.Ok))
    monkeypatch.setattr(QMessageBox, "question", _capture("question", QMessageBox.StandardButton.No))

    dialog = InterpreterConfigDialog()
    try:
        assert dialog.windowTitle() == "Python interpreters configuration"
        labels = [name for name, _path, _version, _portable in dialog._get_all_interpreters()]
        assert all("del sistema" not in label for label in labels), labels
        assert all("del editor" not in label for label in labels), labels

        def add_interpreter(name, path, portable, version):
            item = QListWidgetItem(name)
            dialog.interpreters_list.addItem(item)
            item.setData(
                Qt.ItemDataRole.UserRole,
                {"name": name, "path": path, "portable": portable, "version": version},
            )
            dialog.interpreters_list.setCurrentItem(item)

        add_interpreter("System Python", "/usr/bin/python3", False, None)
        dialog.set_as_default()
        assert captured["info"] == (
            "Default",
            "Active interpreter:\nSystem Python\n/usr/bin/python3",
        )

        add_interpreter("System Python", "/usr/bin/python3", False, None)
        dialog.uninstall_interpreter()
        assert captured["warning"] == (
            "Cannot uninstall",
            "Only downloaded portable interpreters can be uninstalled.",
        )

        add_interpreter("Portable Python 3.12", "/tmp/py", True, "3.12")
        dialog.uninstall_interpreter()
        assert captured["question"] == (
            "Confirm uninstall",
            "Uninstall Portable Python 3.12?\n\n/tmp/py",
        )

        dialog._download_version = "3.12"
        monkeypatch.setattr(dialog.manager, "get_python_exe", lambda _version: None)
        monkeypatch.setattr(dialog, "load_interpreters", lambda: None)
        monkeypatch.setattr(dialog, "_load_available_versions", lambda: None)
        dialog._on_download_finished("3.12", True)
        assert dialog.download_status.text() == "Python 3.12 installed successfully"
    finally:
        dialog.deleteLater()


def test_interpreter_config_dialog_has_no_hardcoded_spanish_text():
    source = (ROOT / "lib" / "interpreter_config_dialog.py").read_text(encoding="utf-8")
    for literal in (
        "Predeterminado",
        "Intérprete activo",
        "No se puede desinstalar",
        "Solo se pueden desinstalar",
        "Confirmar desinstalación",
        "¿Desinstalar",
        "Desinstalado",
        "No se pudo desinstalar",
        "sigue en disco",
        "Ya instalado",
        "ya está instalado",
        "instalado correctamente",
        " (instalado)",
        "Python del sistema",
        "Python3 del sistema",
        "Python del editor",
    ):
        assert literal not in source, f"queda texto en español: {literal!r}"
