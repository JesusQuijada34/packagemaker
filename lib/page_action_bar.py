# -*- coding: utf-8 -*-
"""Barra de acciones superior estilo macOS, independiente por página.

Cada página de la aplicación coloca su propia barra en la parte **superior**
del contenido: el título de la página a la izquierda y sus botones de acción
alineados a la derecha, con el aspecto de píldora translúcida de macOS.

La barra es autocontenida: recibe los botones que le pertenecen y no comparte
ningún widget con otras páginas, de modo que los controles de una página nunca
quedan enlazados (ni sobrescritos) por los de otra.
"""

from __future__ import annotations

import html
import re
from typing import Sequence, Tuple

try:
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QWidget

    PYQT6_AVAILABLE = True
except ImportError:  # pragma: no cover - entorno sin Qt
    PYQT6_AVAILABLE = False

    class QWidget:  # type: ignore[no-redef]
        def __init__(self, *args, **kwargs):
            pass


from lib.design_tokens import (
    BORDER,
    TEXT_DIM,
    BUTTON_HEIGHT,
    ui_font_stack,
    LIGHT_BORDER,
    LIGHT_SURFACE_HOVER,
    LIGHT_SURFACE_PRESSED,
    LIGHT_TEXT,
    LIGHT_TEXT_DIM,
    SURFACE,
    SURFACE_HOVER,
    SURFACE_PRESSED,
    TITLE_SIZE,
    WINDOW_RADIUS,
    accent_states,
    active_accent,
    destructive_button_qss,
    primary_button_qss,
    secondary_button_qss,
    theme_is_dark,
)
from lib.activity_bar import ActivityBar
from lib.hover_animation import enable_hover_fade
from lib.fluent_theme import apply_widget_style


ACCENT_COLOR = active_accent()
ACCENT_HOVER = accent_states(ACCENT_COLOR)[1]

# Color de resalte al pasar el ratón por cada tipo de botón. La animación parte
# del fondo declarado en el QSS del propio botón.
HOVER_COLORS = {
    "primary": ACCENT_HOVER,
    "secondary": SURFACE_HOVER,
    "destructive": "rgba(255, 69, 58, 0.28)",
}


def hover_color(kind: str, dark: "bool | None" = None) -> str:
    """Resalte coherente con el tema: el gris oscuro sólo sirve en oscuro.

    ``HOVER_COLORS['secondary']`` es un token oscuro; usarlo en tema claro
    teñía el botón de gris casi negro y parecía que la página se apagaba.
    """
    if kind == "secondary":
        dark = theme_is_dark() if dark is None else bool(dark)
        return SURFACE_HOVER if dark else LIGHT_SURFACE_HOVER
    return HOVER_COLORS.get(kind, SURFACE_HOVER)


# Geometría de la barra. Los botones van en la parte superior de cada página,
# con la misma altura y radios en todas (ver tests/test_page_action_bar.py).
BAR_HEIGHT = 48
BUTTON_MIN_WIDTH = 96
TITLE_FONT_PX = TITLE_SIZE

# Colores macOS translúcidos. Las constantes conservan la variante oscura para
# los consumidores que las consultan; el tema real lo resuelve cada constructor
# en el momento de aplicarlo.
STYLE_PRIMARY = primary_button_qss(ACCENT_COLOR)
STYLE_SECONDARY = secondary_button_qss(ACCENT_COLOR)
STYLE_DESTRUCTIVE = destructive_button_qss()
STYLE_TITLE = (
    f"color:#f5f7fb;font-size:{TITLE_FONT_PX}px;font-weight:600;"
    f"background:transparent;font-family:{ui_font_stack()};"
)


def _bar_qss(dark: "bool | None" = None) -> str:
    """Fondo de la barra: gris sólido en claro, cristal en oscuro."""
    dark = theme_is_dark() if dark is None else bool(dark)
    bg = "rgba(255,255,255,0.04)" if dark else LIGHT_SURFACE_HOVER
    border = "rgba(255,255,255,0.07)" if dark else LIGHT_BORDER
    return (
        "QWidget#PageActionBar{"
        f"background:{bg};border:1px solid {border};"
        f"border-radius:{WINDOW_RADIUS}px;}}"
    )


def _title_qss(dark: "bool | None" = None) -> str:
    dark = theme_is_dark() if dark is None else bool(dark)
    color = "#f5f7fb" if dark else LIGHT_TEXT
    return (
        f"color:{color};font-size:{TITLE_FONT_PX}px;font-weight:600;"
        f"background:transparent;font-family:{ui_font_stack()};"
    )


def _subtitle_qss(dark: "bool | None" = None) -> str:
    dark = theme_is_dark() if dark is None else bool(dark)
    color = TEXT_DIM if dark else LIGHT_TEXT_DIM
    return (
        f"color:{color};font-size:12px;background:transparent;"
        f"font-family:{ui_font_stack()};padding:0 2px;"
    )


def _button_qss(kind: str, accent: str, dark: bool) -> str:
    if kind == "primary":
        return primary_button_qss(accent)
    if kind == "destructive":
        return destructive_button_qss()
    return secondary_button_qss(accent, dark)


def _set_if_changed(widget, stylesheet: str) -> None:
    """Reinstalar la misma hoja re-pule el árbol sin cambiar un píxel."""
    if widget.styleSheet() != stylesheet:
        widget.setStyleSheet(stylesheet)


def _apply_button_theme(btn, accent: str, dark: bool) -> None:
    kind = getattr(btn, "_pm_action_kind", "secondary")
    _set_if_changed(btn, _button_qss(kind, accent, dark))
    fade = getattr(btn, "_hover_fade", None)
    if fade is not None:
        fade.set_hover_color(hover_color(kind, dark))
    if hasattr(btn, "set_dark"):
        try:
            btn.set_dark(dark)
        except Exception:
            pass


_BARS: "list" = []


def apply_theme(dark: bool, accent: str = "") -> None:
    """Repinta todas las barras de acción construidas para el tema dado."""
    accent = accent or active_accent()
    alive = []
    for bar in _BARS:
        try:
            if bar is None:
                continue
            _apply_bar_theme(bar, accent, dark)
            alive.append(bar)
        except RuntimeError:
            # El widget C++ ya fue destruido.
            continue
    _BARS[:] = alive


def _apply_bar_theme(bar, accent: str, dark: bool) -> None:
    _set_if_changed(bar, _bar_qss(dark))
    title = getattr(bar, "title_label", None)
    if title is not None:
        _set_if_changed(title, _title_qss(dark))
    subtitle = getattr(bar, "subtitle_label", None)
    if subtitle is not None:
        _set_if_changed(subtitle, _subtitle_qss(dark))
    for btn in getattr(bar, "_pm_action_buttons", ()):
        _apply_button_theme(btn, accent, dark)
    activity = getattr(bar, "activity_bar", None)
    if activity is not None and hasattr(activity, "set_accent"):
        activity.set_accent(accent)


def make_action_button(text: str, kind: str = "primary", icon=None) -> "QPushButton":
    """Crea un botón de la barra con el estilo macOS pedido.

    ``kind`` es uno de ``primary`` (azul), ``secondary`` (gris translúcido) o
    ``destructive`` (rojo translúcido).
    """
    btn = QPushButton(text)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    btn.setFixedHeight(BUTTON_HEIGHT)
    btn.setMinimumWidth(BUTTON_MIN_WIDTH)
    btn._pm_action_kind = kind if kind in ("primary", "secondary", "destructive") else "secondary"
    dark = theme_is_dark()
    btn.setStyleSheet(_button_qss(btn._pm_action_kind, ACCENT_COLOR, dark))
    if icon is not None:
        try:
            btn.setIcon(icon)
        except Exception:
            pass
    enable_hover_fade(btn, hover_color(btn._pm_action_kind, dark))
    return btn


def _icon_button_qss(size: int, dark: "bool | None" = None) -> str:
    dark = theme_is_dark() if dark is None else bool(dark)
    surface = SURFACE if dark else LIGHT_SURFACE_HOVER
    hover = SURFACE_HOVER if dark else LIGHT_SURFACE_PRESSED
    pressed = SURFACE_PRESSED if dark else LIGHT_BORDER
    border = BORDER if dark else LIGHT_BORDER
    return (
        f"QPushButton{{background:{surface};border:1px solid {border};"
        f"border-radius:{size // 2}px;}}"
        f"QPushButton:hover{{background:{hover};}}"
        f"QPushButton:pressed{{background:{pressed};}}"
    )


def make_icon_button(icon, tooltip: str = "", size: int = 34) -> "QPushButton":
    """Botón circular que sólo muestra un icono (redes sociales, acciones)."""
    btn = QPushButton()
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    btn.setFixedSize(size, size)
    btn.setToolTip(tooltip or "")
    apply_widget_style(btn, _icon_button_qss, size)
    if icon is not None:
        try:
            btn.setIcon(icon)
        except Exception:
            pass
    enable_hover_fade(
        btn, SURFACE_HOVER if theme_is_dark() else LIGHT_SURFACE_PRESSED
    )
    return btn


_BOLD = re.compile(r"\*\*(.+?)\*\*")
_CODE = re.compile(r"`([^`]+)`")


def inline_markup(text: str) -> str:
    """Markdown mínimo de los catálogos: ``**negrita**`` y `` `código` ``.

    El ``QLabel`` del subtítulo no interpreta Markdown, así que los asteriscos
    salían literales en la página de creación («el ecosistema **Influent OS**»).
    El texto se escapa antes de convertirlo: los catálogos no son HTML.
    """
    escaped = html.escape(text or "", quote=False)
    escaped = _BOLD.sub(r"<b>\1</b>", escaped)
    return _CODE.sub(r'<span style="font-family:monospace">\1</span>', escaped)


def set_action_bar_subtitle(bar, text: str) -> None:
    """Pone la descripción de la página bajo su título, fuera de la píldora.

    El texto vive en un ``QLabel`` propio colocado **después** de la barra, de
    modo que no comparte el fondo translúcido ni el borde de la misma.
    """
    label = getattr(bar, "subtitle_label", None)
    if label is None:
        return
    label.setText(inline_markup(text) if text else "")
    label.setVisible(bool(text))


def install_page_action_bar(
    parent_layout,
    title: str,
    buttons: Sequence["QPushButton"] = (),
) -> Tuple["QWidget", "QLabel"]:
    """Inserta una barra de acciones al principio de ``parent_layout``.

    Devuelve ``(bar, title_label)`` para que la página pueda actualizar el
    texto (traducciones en tiempo real) o reparentar sus botones. La barra
    expone además ``subtitle_label`` para la descripción de la página, que se
    dibuja debajo del título y fuera del recuadro de la barra.
    """
    dark = theme_is_dark()
    accent = active_accent()
    bar = QWidget()
    bar.setObjectName("PageActionBar")
    bar.setFixedHeight(BAR_HEIGHT)
    bar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
    apply_widget_style(bar, _bar_qss)
    _BARS.append(bar)

    row = QHBoxLayout(bar)
    row.setContentsMargins(16, 0, 12, 0)
    row.setSpacing(8)

    title_lbl = QLabel(title)
    apply_widget_style(title_lbl, _title_qss)
    row.addWidget(title_lbl)
    row.addStretch()

    for btn in buttons:
        row.addWidget(btn)
    bar._pm_action_buttons = tuple(buttons)
    for btn in buttons:
        _apply_button_theme(btn, accent, dark)

    subtitle = QLabel("")
    subtitle.setObjectName("PageActionSubtitle")
    subtitle.setWordWrap(True)
    apply_widget_style(subtitle, _subtitle_qss)
    subtitle.setVisible(False)
    bar.subtitle_label = subtitle
    bar.title_label = title_lbl

    activity = ActivityBar(bar)
    activity.setObjectName("PageActivityBar")
    bar.activity_bar = activity

    owner = parent_layout.parentWidget()
    if owner is not None:
        owner._pm_action_bar = bar

    parent_layout.insertWidget(0, bar)
    parent_layout.insertWidget(1, activity)
    parent_layout.insertWidget(2, subtitle)
    return bar, title_lbl


def set_action_bar_busy(bar, busy: bool) -> None:
    """Despierta o apacigua el marquee de la barra (trabajo en segundo plano)."""
    activity = getattr(bar, "activity_bar", None)
    if activity is None:
        return
    if busy:
        activity.start()
    else:
        activity.stop()


def set_action_bar_progress(bar, value: float, maximum: float = 100.0) -> None:
    """Muestra progreso determinado (creación de proyecto, paso a paso)."""
    activity = getattr(bar, "activity_bar", None)
    if activity is None:
        return
    activity.set_progress(value, maximum)


# Nombres públicos del tema de la barra (issue #34). Las páginas creadas bajo
# demanda y el cambio de tema usan estas mismas construcciones.
action_bar_qss = _bar_qss
action_bar_title_qss = _title_qss
action_bar_subtitle_qss = _subtitle_qss
apply_action_bar_theme = apply_theme


def action_button_qss(kind: str = "secondary", dark: bool = True) -> str:
    return _button_qss(kind, ACCENT_COLOR, bool(dark))
