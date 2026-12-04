# -*- coding: utf-8 -*-
"""Issue #55: la fuente elegida debe alcanzar toda la interfaz al instante.

La hoja global usa ``FONT_STACK``, pero muchas hojas locales llevaban
``font-family: 'Segoe UI'`` o ``'Inter Regular'`` literales. Como una hoja
local gana a la global, el cambio de fuente se quedaba a medias hasta reiniciar.
"""

import pytest


@pytest.fixture
def qt_app():
    QtWidgets = pytest.importorskip("PyQt6.QtWidgets")
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    yield app
    app.processEvents()


def _restore(design_tokens, fluent_theme, tokens_stack, theme_stack, inline_styles):
    design_tokens.FONT_STACK = tokens_stack
    fluent_theme.FONT_STACK = theme_stack
    fluent_theme.INLINE_STYLES.clear()
    fluent_theme.INLINE_STYLES.update(inline_styles)


class TestRewrite:
    def test_ui_families_are_replaced_with_the_current_stack(self):
        from lib import design_tokens

        previous = design_tokens.FONT_STACK
        try:
            design_tokens.set_ui_font_family("Inter")
            result = design_tokens.rewrite_ui_font_family(
                "QLabel{font-family:'Segoe UI',sans-serif;color:red;}"
            )
            assert "'Inter'," in result
            assert "'Segoe UI',sans-serif" not in result
            assert "color:red" in result
        finally:
            design_tokens.FONT_STACK = previous

    def test_mono_and_emoji_stacks_are_respected(self):
        from lib import design_tokens

        mono = "QTextEdit{font-family:'Consolas','Courier New',monospace;}"
        emoji = "QLabel{font-family:'Segoe UI Emoji',sans-serif;}"
        assert design_tokens.rewrite_ui_font_family(mono) == mono
        assert design_tokens.rewrite_ui_font_family(emoji) == emoji


class TestThemeSetter:
    def test_hardcoded_ui_families_in_inline_styles_follow_the_change(self, qt_app):
        from lib import design_tokens, fluent_theme

        previous_tokens = design_tokens.FONT_STACK
        previous_theme = fluent_theme.FONT_STACK
        previous_inline = dict(fluent_theme.INLINE_STYLES)
        try:
            fluent_theme.set_ui_font_family("Inter")
            assert any(
                "'Inter'," in value for value in fluent_theme.INLINE_STYLES.values()
            )
            assert not any(
                "font-family:'Segoe UI',sans-serif" in value
                for value in fluent_theme.INLINE_STYLES.values()
            )
        finally:
            _restore(
                design_tokens,
                fluent_theme,
                previous_tokens,
                previous_theme,
                previous_inline,
            )


class TestWidgetPass:
    def test_local_stylesheets_are_rewritten_in_place(self, qt_app):
        from PyQt6.QtWidgets import QWidget

        from lib import design_tokens, fluent_theme

        previous_tokens = design_tokens.FONT_STACK
        previous_theme = fluent_theme.FONT_STACK
        previous_inline = dict(fluent_theme.INLINE_STYLES)
        widget = QWidget()
        try:
            design_tokens.set_ui_font_family("Inter")
            fluent_theme.FONT_STACK = design_tokens.FONT_STACK
            widget.setStyleSheet("QLabel{font-family:'Segoe UI',sans-serif;}")
            assert fluent_theme.apply_ui_font_to_widgets(qt_app) >= 1
            assert "'Inter'," in widget.styleSheet()
        finally:
            widget.deleteLater()
            _restore(
                design_tokens,
                fluent_theme,
                previous_tokens,
                previous_theme,
                previous_inline,
            )

    def test_explicit_ui_fonts_follow_the_effective_automatic_family(self, qt_app):
        from PyQt6.QtGui import QFont
        from PyQt6.QtWidgets import QWidget

        from lib import design_tokens, fluent_theme

        previous = design_tokens.FONT_STACK
        widget = QWidget()
        try:
            widget.setFont(QFont("Segoe UI", 11))
            changed = fluent_theme.apply_ui_font_to_widgets(
                qt_app, effective_family="Roboto"
            )
            assert changed >= 1
            assert widget.font().family() == "Roboto"
        finally:
            widget.deleteLater()
            design_tokens.FONT_STACK = previous


class TestRuntimeAccessor:
    def test_sidebar_reads_the_current_stack_when_it_styles_itself(self, qt_app):
        from lib import design_tokens
        from lib.SidebarItem import SidebarItem

        previous = design_tokens.FONT_STACK
        item = SidebarItem("Crear")
        try:
            design_tokens.set_ui_font_family("Inter")
            item._apply_style()
            assert "'Inter'," in item.styleSheet()
        finally:
            item.deleteLater()
            design_tokens.FONT_STACK = previous
