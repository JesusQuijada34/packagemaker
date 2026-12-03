# -*- coding: utf-8 -*-
"""«Opacidad tarjetas UI» llega a las tarjetas (R-4d8b1e73).

El control de Configuración → Apariencia guardaba ``card_opacity`` (0–40 %)
pero nadie leía el valor: las tarjetas del panel y las de Ayuda/Perfil/Reportes
seguían con su alfa fijo. Además, el guardado ni siquiera pedía repintar el
tema, así que mover el control no cambiaba un solo píxel.
"""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lib import design_tokens, pm_data  # noqa: E402


@pytest.fixture()
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(pm_data, "_data_dir", lambda: tmp_path)
    value = pm_data.PMDataStore(path=tmp_path / "pm.data")
    monkeypatch.setattr(pm_data, "_store", value)
    return value


class TestCardOpacityToken:
    def test_default_matches_the_design_token(self, store):
        assert design_tokens.card_opacity() == design_tokens.DEFAULT_CARD_OPACITY

    def test_reads_the_saved_preference(self, store):
        store.set_user("card_opacity", 0.25)
        assert design_tokens.card_opacity() == pytest.approx(0.25)

    def test_clamps_to_the_slider_range(self, store):
        store.set_user("card_opacity", -3)
        assert design_tokens.card_opacity() == 0.0
        store.set_user("card_opacity", 9)
        assert design_tokens.card_opacity() == design_tokens.CARD_OPACITY_MAX

    def test_corrupt_value_falls_back(self, store):
        store.set_user("card_opacity", "no es un número")
        assert design_tokens.card_opacity() == design_tokens.DEFAULT_CARD_OPACITY

    def test_dark_card_qss_uses_the_preference(self, store):
        store.set_user("card_opacity", 0.2)
        assert "rgba(255, 255, 255, 0.20)" in design_tokens.card_qss(True)
        store.set_user("card_opacity", 0)
        assert "rgba(255, 255, 255, 0.00)" in design_tokens.card_qss(True)

    def test_light_card_keeps_the_opaque_surface(self, store):
        store.set_user("card_opacity", 0)
        light = design_tokens.card_qss(False)
        assert design_tokens.LIGHT_SURFACE in light
        assert "rgba(255, 255, 255, 0.00)" not in light


class TestCardOpacitySettings:
    def test_appearance_state_includes_the_opacity(self, store):
        import packagemaker as pm

        store.set_user("card_opacity", 0.3)
        state = pm.settings_appearance_state(store)
        assert state["card_opacity"] == pytest.approx(0.3)

    def test_changing_only_the_opacity_repaints_the_theme(self, store):
        import packagemaker as pm

        before = {"accent": "#FF6B00", "accent_width": 3, "card_opacity": 0.08,
                  "density": "normal", "display_mode": "GhostBlur (Cristal)",
                  "font_family": ""}
        after = dict(before, card_opacity=0.25)
        plan = pm.settings_reapply_plan(before, after, language_changed=False)
        assert plan["theme"] is True
        assert plan["personalization"] is False
        assert plan["language"] is False


class TestSettingsCardFill:
    def test_dark_card_follows_the_preference(self, store):
        pytest.importorskip("PyQt6.QtWidgets")
        from lib.settings_cards import settings_card_fill

        store.set_user("card_opacity", 0.2)
        assert settings_card_fill(True).alphaF() == pytest.approx(0.2, abs=0.01)
        store.set_user("card_opacity", 0)
        assert settings_card_fill(True).alphaF() == pytest.approx(0.0, abs=0.01)

    def test_dark_hover_adds_a_little_more_white(self, store):
        pytest.importorskip("PyQt6.QtWidgets")
        from lib.settings_cards import settings_card_fill

        store.set_user("card_opacity", 0.1)
        normal = settings_card_fill(True).alphaF()
        hover = settings_card_fill(True, hovered=True).alphaF()
        assert hover > normal

    def test_light_card_is_opaque_and_ignores_the_preference(self, store):
        pytest.importorskip("PyQt6.QtWidgets")
        from lib.settings_cards import settings_card_fill

        store.set_user("card_opacity", 0)
        light = settings_card_fill(False)
        assert light.alphaF() == pytest.approx(1.0)
        assert light.name().upper() == "#FFFFFF"


class TestCardOpacityRepaint:
    def test_registered_card_qss_is_recomputed_on_restyle(self, store):
        pytest.importorskip("PyQt6.QtWidgets")
        from PyQt6.QtWidgets import QApplication, QFrame

        from lib.fluent_theme import apply_widget_style, restyle_themed_widgets

        app = QApplication.instance() or QApplication([])
        frame = QFrame()
        store.set_user("card_opacity", 0.1)
        apply_widget_style(frame, design_tokens.card_qss, True)
        assert "rgba(255, 255, 255, 0.10)" in frame.styleSheet()

        store.set_user("card_opacity", 0.3)
        restyle_themed_widgets()
        assert "rgba(255, 255, 255, 0.30)" in frame.styleSheet()
        assert app is not None
        frame.deleteLater()
