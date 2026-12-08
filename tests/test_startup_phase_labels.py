# -*- coding: utf-8 -*-
"""Las fases del arranque deben tener etiqueta en los 14 catálogos.

R-7f4a2c63: el tramo ``ventana_pagina_inicial`` se añadió en el ciclo 127 sin
entrada en ``lang/*.json``, así que el reporte de tirones mostraba la clave
cruda (o una traducción automática de la clave) en vez de un nombre legible.
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LANGS = (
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


def _emitted_phases():
    """Nombres que el arranque puede publicar, extraídos de su código."""
    source = (ROOT / "packagemaker.py").read_text(encoding="utf-8")
    names = set(re.findall(r'_startup_mark\("([^"]+)"\)', source))
    names |= set(re.findall(r'timeline\.mark\("([^"]+)"\)', source))
    names |= set(re.findall(r'timeline\.add\("([^"]+)"', source))
    return names


def test_every_startup_phase_has_a_label_in_every_catalog():
    names = _emitted_phases()
    assert "ventana_pagina_barra" in names
    assert "ventana_pagina_formulario" in names
    assert "espera_extra" in names
    assert "splash_fade" in names
    for code in LANGS:
        catalog = json.loads(
            (ROOT / "lang" / f"{code}.json").read_text(encoding="utf-8")
        )
        labels = catalog.get("startup", {}).get("phase", {})
        missing = sorted(name for name in names if name not in labels)
        assert not missing, f"{code}: fases sin etiqueta: {missing}"


def test_the_first_page_phase_is_reported_with_its_label():
    from lib import i18n
    from lib.startup_timing import StartupTimeline, startup_lag_report

    class Clock:
        def __init__(self):
            self.now = 0.0

        def __call__(self):
            return self.now

        def advance(self, seconds):
            self.now += seconds

    previous_lang = i18n.i18n._current_lang
    previous_auto = i18n.i18n._auto_translate
    i18n.i18n._current_lang = "en"
    i18n.i18n._auto_translate = False
    try:
        clock = Clock()
        timeline = StartupTimeline.start(clock=clock)
        clock.advance(2.0)
        timeline.mark("ventana_pagina_inicial")
        entry = startup_lag_report(timeline, minimum=0.1, ready=2.0)
    finally:
        i18n.i18n._current_lang = previous_lang
        i18n.i18n._auto_translate = previous_auto

    assert entry is not None
    assert "window: first page" in entry["title"]
    assert "window: first page" in entry["description"]
    assert "ventana_pagina_inicial" not in entry["description"]
    assert "startup.phase." not in entry["description"]


def test_window_measures_its_inner_phases_in_order(_qt_app):
    import lib.i18n as i18n
    import packagemaker as pm

    i18n.i18n.initialize(_qt_app, "es")
    window = pm.PackageTodoGUI()
    try:
        phases = window.startup_subphases()
        assert [name for name, _seconds in phases] == [
            "ventana_titlebar",
            "ventana_sidebar",
            "ventana_armazon",
            "ventana_pagina_barra",
            "ventana_pagina_formulario",
            "ventana_paginas",
            "ventana_estado",
            "ventana_tema",
            "ventana_personalizacion",
            "ventana_landing",
            "ventana_cierre",
        ]
        assert all(seconds >= 0 for _name, seconds in phases)
    finally:
        window.deleteLater()


def test_pages_built_after_startup_do_not_add_subphases(_qt_app):
    """El desglose es del arranque: abrir una página luego no lo alarga."""
    import lib.i18n as i18n
    import packagemaker as pm

    i18n.i18n.initialize(_qt_app, "es")
    window = pm.PackageTodoGUI()
    try:
        before = window.startup_subphases()
        page = window.page_build
        assert page is not None
        assert window.startup_subphases() == before
    finally:
        window.deleteLater()
