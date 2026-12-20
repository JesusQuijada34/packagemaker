# -*- coding: utf-8 -*-
"""La ayuda de ``--help`` sigue el idioma del CLI (R-9f3c1d58, issue #14).

Las descripciones de ``argparse`` eran el último tramo del CLI headless que
seguía en español. El parser se construye en ``CLIHandler.__init__``, antes de
que ``handle_cli_action`` inicializara ``i18n``, así que ``--help`` nunca veía
el catálogo. Español e inglés están curados; el resto de idiomas hereda el
inglés de los catálogos generados, nunca el español.
"""

import contextlib
import io
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

LANG_DIR = ROOT / "lang"
LANGUAGES = (
    "es",
    "en",
    "fr",
    "de",
    "it",
    "pt",
    "nl",
    "pl",
    "tr",
    "ru",
    "ja",
    "ko",
    "zh",
    "ar",
)

#: Cadenas que son iguales en español y en inglés por ser nombres propios.
_COGNATES = {"cli.help_group_buildthis"}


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
def language(monkeypatch):
    """Fija el idioma antes de construir el parser y lo restaura al terminar."""
    from lib import cliHandler, i18n as i18n_module

    previous = i18n_module.i18n.get_current_lang()

    def _set(code):
        monkeypatch.setattr(
            cliHandler,
            "_init_cli_language",
            lambda: i18n_module.i18n.initialize_headless(code),
        )

    try:
        yield _set
    finally:
        i18n_module.i18n.initialize_headless(previous)


def _help_text(handler):
    buffer = io.StringIO()
    try:
        with contextlib.redirect_stdout(buffer):
            handler.parser.parse_args(["--help"])
    except SystemExit:
        pass
    return buffer.getvalue()


def test_help_keys_exist_in_every_catalog():
    from tools.translations_cli_help import HELP_SOURCE

    missing = {}
    for code in LANGUAGES:
        catalog = _catalog(code)
        absent = sorted(key for key in HELP_SOURCE if key not in catalog)
        if absent:
            missing[code] = absent
    assert missing == {}


def test_help_falls_back_to_english_instead_of_spanish():
    from tools.translations_cli_help import HELP_ENGLISH, HELP_SOURCE

    offenders = {}
    for code in LANGUAGES:
        if code in ("es", "en"):
            continue
        catalog = _catalog(code)
        wrong = sorted(
            key
            for key in HELP_SOURCE
            if key not in _COGNATES
            and catalog.get(key) != HELP_ENGLISH.get(key)
        )
        if wrong:
            offenders[code] = wrong
    assert offenders == {}


def test_parser_help_follows_the_language(language):
    from lib.cliHandler import CLIHandler

    language("en")
    english = CLIHandler()
    text = _help_text(english)
    assert "Fluthin package management system" in english.parser.description
    assert "External directory for the `.iflapp` artifact" in text
    assert "Directorio externo para el artefacto" not in text
    assert "Mode options" in text

    language("es")
    spanish = CLIHandler()
    text = _help_text(spanish)
    assert "Sistema de gestión de paquetes Fluthin" in spanish.parser.description
    assert "Directorio externo para el artefacto `.iflapp`" in text
    assert "External directory for the" not in text
    assert "Opciones de Modo" in text


def test_uncurated_language_shows_english_help_not_spanish(language):
    from lib.cliHandler import CLIHandler

    language("fr")
    handler = CLIHandler()
    text = _help_text(handler)
    assert "External directory for the `.iflapp` artifact" in text
    assert "Directorio externo para el artefacto" not in text
    assert "Mode options" in text


def test_group_titles_and_subcommands_are_translated(language):
    from lib.cliHandler import CLIHandler

    language("en")
    handler = CLIHandler()
    titles = [group.title for group in handler.parser._action_groups]
    for expected in (
        "Mode options",
        "Information",
        "Shell integration",
        "Legacy compatibility",
        "Package inspection",
        ".mexf projects",
        "iflapp project IDE",
        "Fonts",
    ):
        assert expected in titles

    enum_action = next(
        action for action in handler.parser._actions if action.dest == "command"
    )
    assert enum_action._choices_actions[0].help.startswith("Create a new project")


def test_constructor_initializes_the_saved_language_before_parsing(monkeypatch):
    """Sin esta llamada el parser nace en español y ``--help`` lo hereda."""
    import lib.pm_data as pm_data
    from lib import i18n as i18n_module

    class _Store:
        def get_user(self, key, default=None):
            return "en" if key == "language" else default

    monkeypatch.setattr(pm_data, "get_pm_data", lambda: _Store())
    try:
        from lib.cliHandler import CLIHandler

        handler = CLIHandler()
        assert "Fluthin package management system" in handler.parser.description
        assert "External directory for the" in _help_text(handler)
    finally:
        i18n_module.i18n.initialize_headless("es")


def test_harden_help_matches_the_disabled_default(language):
    """La ayuda no puede prometer blindaje por defecto si está desactivado.

    ``--harden`` nace en ``None`` (sin métodos) y sólo ``all``/``todos`` o una
    lista los activa. La ayuda decía «por defecto: todos», así que un build sin
    la opción se quedaba sin blindar aunque el usuario creyera lo contrario.
    """
    import argparse

    from lib.cliHandler import CLIHandler

    language("en")
    handler = CLIHandler()
    action = next(
        action for action in handler.parser._actions
        if "--harden" in action.option_strings
    )
    assert action.default in (None, argparse.SUPPRESS)
    assert "default: all" not in action.help
    assert "none is applied" in action.help
