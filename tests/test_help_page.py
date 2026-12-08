# -*- coding: utf-8 -*-
"""Página de ayuda global (Q-021, issue #11).

El propietario pidió «un apartado de ayuda relacionado con toda la app». Estos
tests fijan lo que puede romperse sin tocar el engine: el manifiesto del addon,
los textos en los 14 catálogos, el buscador y la retraducción.
"""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtWidgets import QApplication  # noqa: E402

import lib.i18n as i18n  # noqa: E402
from lib import addons_engine  # noqa: E402

_APP = None


def _ensure_app():
    """Qt aborta el proceso si la QApplication se recolecta a mitad de test."""
    global _APP
    if _APP is None:
        _APP = QApplication.instance() or QApplication(sys.argv)
    return _APP


@pytest.fixture()
def qt_app():
    app = _ensure_app()
    i18n.i18n.initialize(app, "es")
    return app


@pytest.fixture()
def page(qt_app):
    from lib.help_page import HelpPage

    widget = HelpPage()
    yield widget
    widget.deleteLater()


def _flat(data, prefix=""):
    out = {}
    for key, value in data.items():
        if isinstance(value, dict):
            out.update(_flat(value, prefix + key + "."))
        else:
            out[prefix + key] = value
    return out


def test_manifest_is_shipped_and_valid():
    addons = {
        addon.id: addon
        for addon in addons_engine.load_addons(ROOT / "lib" / "addons", strict=True)
    }
    assert "help" in addons
    addon = addons["help"]
    assert addon.section == "tools"
    assert addon.builder == "build_help_page"
    assert addon.icon == "help"
    assert addon.label == "sidebar.help"


def test_help_icon_exists():
    from lib import app_icons

    assert "help" in app_icons.ICONS_SVG


def test_every_catalog_defines_the_help_texts():
    from lib.help_page import TOPIC_IDS

    needed = [
        "sidebar.help",
        "sidebar_desc.8",
        "help.intro",
        "help.search_placeholder",
        "help.empty",
    ]
    for topic_id in TOPIC_IDS:
        needed.append(f"help.topics.{topic_id}.title")
        needed.append(f"help.topics.{topic_id}.body")

    catalogs = {
        path.stem: _flat(json.loads(path.read_text(encoding="utf-8")))
        for path in sorted((ROOT / "lang").glob("*.json"))
    }
    missing = {
        name: [key for key in needed if key not in flat]
        for name, flat in catalogs.items()
    }
    assert all(not keys for keys in missing.values()), missing


def test_page_builds_every_topic(page):
    from lib.help_page import TOPIC_IDS

    assert page.topic_ids() == list(TOPIC_IDS)
    assert page.visible_topic_ids() == list(TOPIC_IDS)
    assert page.bar_title.text() == i18n.tr("sidebar.help")
    assert page.empty_label.isHidden()


def test_search_filters_by_title_and_body(page):
    from lib.help_page import TOPIC_IDS

    page.search_input.setText("Nuitka")
    assert "build" in page.visible_topic_ids()

    page.search_input.setText("HMAC")
    assert "harden" in page.visible_topic_ids()

    page.search_input.setText("issu")  # cuerpo del tema de reportes
    assert "report" in page.visible_topic_ids()

    page.search_input.clear()
    assert page.visible_topic_ids() == list(TOPIC_IDS)


def test_reference_topics_explain_artifacts_and_commands(page):
    """Issue #22: cada artefacto y cada botón deben estar documentados."""
    cases = {
        "autorun.bat": "artifacts",
        "AlphaCube": "naming",
        "entorno virtual": "sandbox",
        "--list-compilers": "cli",
        "triple gesto": "interface",
        "merge --ff-only": "updates",
        "build/pm-sandbox": "glossary",
    }
    for needle, expected in cases.items():
        page.search_input.setText(needle)
        assert expected in page.visible_topic_ids(), needle
    page.search_input.clear()


def test_artifacts_topic_describes_the_real_build_output():
    """La ayuda anuncia el artefacto que el build produce de verdad.

    ``BuildThread`` empaqueta siempre un ``.iflapp`` con el binario blindado
    dentro. ``.blindkpkg``/``.flatkpkg`` son el contenedor declarado por los
    motores y siguen pendientes (Q-047); la ayuda no debe prometerlos como
    salida del build, igual que ya hace el README (issue #133).
    """
    catalogs = {
        path.stem: _flat(json.loads(path.read_text(encoding="utf-8")))
        for path in sorted((ROOT / "lang").glob("*.json"))
    }
    problems = {}
    for name, flat in catalogs.items():
        body = flat.get("help.topics.artifacts.body", "")
        if ".iflapp" not in body or ".blindkpkg" in body or ".flatkpkg" in body:
            problems[name] = body
    assert not problems, problems


def test_index_lists_every_topic_and_jumps(page):
    from lib.help_page import TOPIC_IDS

    page.resize(900, 600)
    page.show()
    try:
        text = page.index_label.text()
        for topic_id in TOPIC_IDS:
            assert f'href="{topic_id}"' in text
        assert not page.index_label.isHidden()
        assert page.scroll.verticalScrollBar().maximum() > 0

        page._jump_to("glossary")
        assert page.scroll.verticalScrollBar().value() > 0
    finally:
        page.hide()


def test_index_follows_the_filter_and_hides_when_empty(page):
    page.search_input.setText("--list-compilers")
    text = page.index_label.text()
    assert 'href="cli"' in text
    assert 'href="glossary"' not in text

    page.search_input.setText("zzzz-no-existe")
    assert page.index_label.isHidden()

    page.search_input.clear()
    assert not page.index_label.isHidden()
    assert 'href="glossary"' in page.index_label.text()


def test_glossary_documents_the_core_terms(page):
    _card, title, body = page._cards["glossary"]
    assert title.text() == i18n.tr("help.topics.glossary.title")
    for term in ("Publisher", ".iflapp", "pm-sandbox", "HMAC-SHA256"):
        assert term in body.text(), term


def test_help_texts_are_translated_in_every_catalog():
    """La ayuda no puede caer al inglés: issue #22 afecta a todos los idiomas."""
    from lib.help_page import TOPIC_IDS

    catalogs = {
        path.stem: _flat(json.loads(path.read_text(encoding="utf-8")))
        for path in sorted((ROOT / "lang").glob("*.json"))
    }
    english = catalogs["en"]
    keys = [
        f"help.topics.{topic_id}.{field}"
        for topic_id in TOPIC_IDS
        for field in ("title", "body")
    ]
    untranslated = {
        name: [key for key in keys if flat.get(key) == english[key]]
        for name, flat in catalogs.items()
        if name not in ("en", "es")
    }
    assert all(not missing for missing in untranslated.values()), untranslated


def test_search_without_matches_shows_the_empty_state(page):
    page.search_input.setText("zzzz-no-existe")
    assert page.visible_topic_ids() == []
    assert not page.empty_label.isHidden()

    page.search_input.clear()
    assert page.empty_label.isHidden()


def test_retranslate_follows_the_active_language(page):
    try:
        assert page.bar_title.text() == "Ayuda"
        assert page.index_label.text().startswith("Índice:")
        assert i18n.i18n.load_translation("en")
        page.retranslate()
        assert page.bar_title.text() == "Help"
        assert page.search_input.placeholderText() == "Search help"
        assert page._cards["build"][1].text() == "Build a package"
        assert page.index_label.text().startswith("Index:")
        assert "Build a package" in page.index_label.text()
    finally:
        i18n.i18n.load_translation("es")
        page.retranslate()
    assert page.bar_title.text() == "Ayuda"
    assert page.index_label.text().startswith("Índice:")
