# -*- coding: utf-8 -*-
"""El armazón se estiliza antes de construir las páginas (R-6d1e4a83).

En el equipo del issue #19 la fase «ventana: tema» consumía 4,16 s: el tema se
aplicaba al final, cuando las ocho páginas ya existían, y cada hoja del armazón
re-pulía todo el árbol. Instalar el tema antes de crear las páginas deja que
cada widget nazca estilado y evita ese repaso completo.
"""

import lib.addons_engine as addons_engine
from lib.fluent_theme import content_surface_stylesheet


def test_shell_theme_is_installed_before_the_pages_are_built(_qt_app, monkeypatch):
    import packagemaker as pm

    seen = []
    real_build = addons_engine.Addon.build

    def spy_build(self, window):
        seen.append(window.stack.styleSheet())
        return real_build(self, window)

    monkeypatch.setattr(addons_engine.Addon, "build", spy_build)

    window = pm.PackageTodoGUI()
    try:
        assert seen, "el motor de addons no construyó ninguna página"
        expected = content_surface_stylesheet(window.last_theme_mode != "light")
        assert seen[0] == expected, "la primera página nació sin la superficie del tema"
        assert all(sheet == expected for sheet in seen)
    finally:
        window.deleteLater()


def test_changing_the_display_mode_does_not_reapply_the_theme(_qt_app, monkeypatch):
    import packagemaker as pm

    window = pm.PackageTodoGUI()
    calls = []
    monkeypatch.setattr(window, "apply_theme", lambda: calls.append("theme"))
    try:
        window._apply_display_mode_by_name("GhostBlur (Cristal)")
        assert calls == [], "cambiar el modo de visualización re-pulía toda la ventana"
    finally:
        window.deleteLater()


def test_restyle_skips_widgets_whose_stylesheet_did_not_change(_qt_app):
    """El arranque aplica el tema dos veces; la segunda no debe re-pulir nada.

    ``restyle_themed_widgets`` reinstalaba la hoja calculada aunque fuera
    idéntica, así que la segunda pasada del tema repulía todos los controles
    del armazón y de la primera página (issue #37).
    """
    from lib import fluent_theme

    class Recorder:
        def __init__(self):
            self.sheet = ""
            self.calls = []

        def styleSheet(self):
            return self.sheet

        def setStyleSheet(self, sheet):
            self.calls.append(sheet)
            self.sheet = sheet

    widget = Recorder()
    fluent_theme.apply_widget_style(
        widget,
        lambda dark: "QWidget{color:red}" if dark else "QWidget{color:blue}",
        True,
    )
    assert widget.calls == ["QWidget{color:red}"]

    fluent_theme.restyle_themed_widgets()
    assert widget.calls == ["QWidget{color:red}"], (
        "se re-pulido un widget cuya hoja no cambió"
    )

    widget._pm_theme_factory = (lambda: "QWidget{color:green}", (), {})
    fluent_theme.restyle_themed_widgets()
    assert widget.calls[-1] == "QWidget{color:green}"
