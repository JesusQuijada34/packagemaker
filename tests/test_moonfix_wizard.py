# -*- coding: utf-8 -*-
"""El asistente de MoonFix muestra la versión sucia y respeta el idioma elegido.

Dos fallos del asistente:

- La incidencia ``dirty_version`` se describe con la clave ``val``, pero el
  diagnóstico guarda la versión en ``old``: la ficha siempre decía
  «Versión '' no normalizada» sin decir cuál era la versión.
- Casi todos los textos estaban escritos en español dentro del código, así que
  al cambiar la interfaz al inglés el asistente seguía mezclando ambos idiomas.
"""

import os
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtWidgets import (  # noqa: E402
    QApplication,
    QCheckBox,
    QGroupBox,
    QLabel,
    QLineEdit,
    QPushButton,
    QRadioButton,
)

_APP = None


def _app():
    global _APP
    if QApplication.instance() is None:
        _APP = QApplication([])
    return QApplication.instance()


ISSUES = [
    {"type": "invalid_package", "desc": "texto heredado del diagnóstico"},
    {"type": "missing_dir", "path": "assets"},
    {"type": "missing_xml"},
    {"type": "missing_script", "name": "demo.py"},
    {"type": "missing_icon"},
    {"type": "missing_logo"},
    {"type": "missing_icon_updater"},
    {"type": "dirty_version", "old": "1.0-Danenone"},
    {"type": "missing_splash"},
    {"type": "missing_splash_setup"},
    {"type": "missing_readme"},
    {"type": "missing_license"},
    {"type": "corrupt_xml"},
]


def _wizard(tmp_path, issues=None):
    from lib.moonFixWizard import MoonFixWizard

    return MoonFixWizard(None, [{"path": str(tmp_path), "issues": issues or ISSUES}])


def _texts(widget):
    out = []
    for cls in (QLabel, QPushButton, QCheckBox, QRadioButton, QGroupBox):
        for w in widget.findChildren(cls):
            try:
                text = (w.text() or "").strip()
            except (RuntimeError, AttributeError):
                continue
            if text:
                out.append(text)
    for w in widget.findChildren(QLineEdit):
        try:
            text = (w.placeholderText() or "").strip()
        except (RuntimeError, AttributeError):
            continue
        if text:
            out.append(text)
    return out


@pytest.fixture
def language():
    """Deja el idioma como estaba: otros tests comparan textos."""
    _app()
    import lib.i18n as i18n

    previous = i18n.i18n.get_current_lang()
    i18n.i18n.initialize(QApplication.instance(), "es")
    yield i18n
    i18n.i18n.load_translation(previous)


def test_dirty_version_issue_shows_the_real_version(tmp_path, language):
    wizard = _wizard(tmp_path, [{"type": "dirty_version", "old": "1.0-Danenone"}])
    try:
        texts = _texts(wizard)
    finally:
        wizard.deleteLater()
    assert any("1.0-Danenone" in text for text in texts), texts


def test_wizard_follows_the_selected_language(tmp_path, language):
    portuguese = _wizard(tmp_path)
    try:
        spanish = _texts(portuguese)
    finally:
        portuguese.deleteLater()
    assert any("INCONSISTENCIAS" == text for text in spanish), spanish

    language.i18n.load_translation("en")
    wizard = _wizard(tmp_path)
    try:
        english = _texts(wizard)
    finally:
        wizard.deleteLater()

    left_in_spanish = [
        text
        for text in english
        if "INCONSISTENCIAS" in text
        or text.startswith(("Organización:", "ID interno", "Nombre público:", "Autor (", "Plataforma"))
        or text in {"Pendiente", "Ecosistema Sanado", "Empezar"}
        or "no normalizada" in text
        or "Se han detectado" in text
        or "Se han procesado" in text
        or "Falta" in text
    ]
    assert left_in_spanish == [], left_in_spanish
    assert any(text == "INCONSISTENCIES" for text in english), english
    assert any("1.0-Danenone" in text for text in english), english


def test_every_wizard_string_is_translated_in_every_language():
    """Ningún idioma puede quedarse con el texto español del asistente."""
    import json

    from lib.moonFixWizard import _ISSUE_TEXT_KEYS

    keys = set(_ISSUE_TEXT_KEYS.values()) | {
        "wizard.window_title",
        "wizard.intro",
        "wizard.issues_title",
        "wizard.pending",
        "wizard.done_title",
        "wizard.done_desc",
        "wizard.field_publisher",
        "wizard.field_app",
        "wizard.field_name",
        "wizard.field_version",
        "wizard.field_author",
        "wizard.field_platform",
        "wizard.github_valid",
        "wizard.github_not_found",
        "wizard.github_unknown",
        "wizard.github_rate_limited",
        "wizard.github_offline",
        "wizard.github_check_failed",
        "wizard.github_unexpected",
    }

    def flat(node, prefix=""):
        out = {}
        for name, value in node.items():
            if isinstance(value, dict):
                out.update(flat(value, f"{prefix}{name}."))
            else:
                out[f"{prefix}{name}"] = value
        return out

    lang_dir = ROOT / "lang"
    spanish = flat(json.loads((lang_dir / "es.json").read_text(encoding="utf-8")))
    missing = {key for key in keys if key not in spanish}
    assert missing == set(), missing

    # Palabras que ya son las propias del idioma: «Autor», «ID interno» y
    # «Plataforma base» coinciden con el español y no son texto sin traducir.
    cognates = {
        ("de", "wizard.field_author"),
        ("it", "wizard.field_app"),
        ("pl", "wizard.field_author"),
        ("pt", "wizard.field_app"),
        ("pt", "wizard.field_author"),
        ("pt", "wizard.field_platform"),
    }

    stuck = {}
    for path in sorted(lang_dir.glob("*.json")):
        if path.stem == "es":
            continue
        catalog = flat(json.loads(path.read_text(encoding="utf-8")))
        same_as_spanish = sorted(
            key
            for key in keys
            if catalog.get(key) == spanish.get(key)
            and (path.stem, key) not in cognates
        )
        if same_as_spanish:
            stuck[path.stem] = same_as_spanish
    assert stuck == {}, stuck


def test_required_field_warning_uses_the_translated_label():
    """El aviso de campo obligatorio interpolaba la clave cruda (``version``).

    La etiqueta visible vive en ``wizard.field_*`` y termina en dos puntos; el
    mensaje ``wizard.required_field_msg`` ya añade las comillas, así que la
    etiqueta se recorta antes de interpolarla.
    """
    from lib.i18n import tr
    from lib.moonFixWizard import field_label

    label = field_label("version")
    assert label == tr("wizard.field_version").rstrip(":： ").strip()
    assert not label.endswith((":", "："))
    assert label != "version"
    # Una clave desconocida no debe romper ni perder información.
    assert field_label("campo_raro") == "campo_raro"


# --- Icono de la cabecera del proyecto (R-8c4e2a17) -------------------------

REPO_ICON_PNG = ROOT / "app" / "app-icon.png"
REPO_ICON_ICO = ROOT / "app" / "app-icon.ico"


def _project_with_icon(tmp_path, name):
    project = tmp_path / "demo"
    (project / "app").mkdir(parents=True)
    shutil.copy(REPO_ICON_PNG if name.endswith(".png") else REPO_ICON_ICO,
                project / "app" / name)
    return project


def _header_icon_label(wizard):
    labels = [lbl for lbl in wizard.findChildren(QLabel)
              if lbl.width() == 60 and lbl.height() == 60]
    assert len(labels) == 1, labels
    return labels[0]


def test_project_header_uses_the_png_icon_of_the_project(tmp_path, monkeypatch):
    """Un proyecto Linux (sólo ``app-icon.png``) mostraba la cabecera vacía."""
    project = _project_with_icon(tmp_path, "app-icon.png")
    elsewhere = tmp_path / "otra-carpeta"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)

    from lib.moonFixWizard import project_icon_path

    assert project_icon_path(project) == str(project / "app" / "app-icon.png")

    wizard = _wizard(project)
    try:
        pixmap = _header_icon_label(wizard).pixmap()
        assert pixmap is not None and not pixmap.isNull()
    finally:
        wizard.deleteLater()


def test_project_header_prefers_the_ico_icon(tmp_path, monkeypatch):
    project = tmp_path / "demo"
    (project / "app").mkdir(parents=True)
    shutil.copy(REPO_ICON_ICO, project / "app" / "app-icon.ico")
    shutil.copy(REPO_ICON_PNG, project / "app" / "app-icon.png")
    monkeypatch.chdir(tmp_path)

    from lib.moonFixWizard import project_icon_path

    assert project_icon_path(project) == str(project / "app" / "app-icon.ico")


def test_project_header_falls_back_to_the_installation_icon(tmp_path, monkeypatch):
    """Sin icono propio, el respaldo salía de ``os.getcwd()``."""
    project = tmp_path / "demo"
    project.mkdir()
    elsewhere = tmp_path / "otra-carpeta"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)

    from lib.moonFixWizard import project_icon_path
    from lib.platform_detect import detect_platform_info

    resolved = project_icon_path(project)
    assert Path(resolved).is_absolute()
    assert resolved == detect_platform_info().icon_path
    assert Path(resolved).is_file()

    wizard = _wizard(project)
    try:
        pixmap = _header_icon_label(wizard).pixmap()
        assert pixmap is not None and not pixmap.isNull()
    finally:
        wizard.deleteLater()


def test_wizard_does_not_resolve_assets_from_the_working_directory():
    """Guarda contra la familia de rutas resueltas desde ``os.getcwd()``."""
    source = (ROOT / "lib" / "moonFixWizard.py").read_text(encoding="utf-8")
    assert "os.getcwd()" not in source
