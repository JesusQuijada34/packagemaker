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
import weakref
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
    ACTION_BAR_BG,
    ACTION_BAR_BG_LIGHT,
    ACTION_BAR_BORDER,
    ACTION_BAR_BORDER_LIGHT,
    BORDER,
    TEXT_DIM,
    TEXT_LIGHT,
    BUTTON_HEIGHT,
    FONT_STACK,
    SIDEBAR_TEXT_GRAY,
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
)
from lib.activity_bar import ActivityBar
from lib.hover_animation import enable_hover_fade


ACCENT_COLOR = active_accent()
ACCENT_HOVER = accent_states(ACCENT_COLOR)[1]

# Color de resalte al pasar el ratón por cada tipo de botón. La animación parte
# del fondo declarado en el QSS del propio botón.
HOVER_COLORS = {
    "primary": ACCENT_HOVER,
    "secondary": SURFACE_HOVER,
    "destructive": "rgba(255, 69, 58, 0.28)",
}

# Geometría de la barra. Los botones van en la parte superior de cada página,
# con la misma altura y radios en todas (ver tests/test_page_action_bar.py).
BAR_HEIGHT = 48
BUTTON_MIN_WIDTH = 96
TITLE_FONT_PX = TITLE_SIZE

# Tema activo y barras construidas: ``apply_action_bar_theme()`` las repinta
# cuando el usuario cambia de tema, y las páginas creadas después de arrancar
# nacen ya con el tema vigente (se construyen bajo demanda).
_DARK = True
_BARS: list = []


def action_bar_qss(dark: bool = True) -> str:
    background = ACTION_BAR_BG if dark else ACTION_BAR_BG_LIGHT
    border = ACTION_BAR_BORDER if dark else ACTION_BAR_BORDER_LIGHT
    return (
        f"QWidget#PageActionBar{{background:{background};"
        f"border:1px solid {border};border-radius:{WINDOW_RADIUS}px;}}"
    )


def action_bar_title_qss(dark: bool = True) -> str:
    color = "#f5f7fb" if dark else TEXT_LIGHT
    return (
        f"color:{color};font-size:{TITLE_FONT_PX}px;font-weight:600;"
        f"background:transparent;font-family:{FONT_STACK};"
    )


def action_bar_subtitle_qss(dark: bool = True) -> str:
    color = TEXT_DIM if dark else SIDEBAR_TEXT_GRAY
    return (
        f"color:{color};font-size:12px;background:transparent;"
        f"font-family:{FONT_STACK};padding:0 2px;"
    )


def action_button_qss(kind: str = "secondary", dark: bool = True) -> str:
    if kind == "primary":
        return primary_button_qss(ACCENT_COLOR)
    if kind == "destructive":
        return destructive_button_qss()
    return secondary_button_qss(ACCENT_COLOR, dark=dark)


def _style_button(btn, kind: str, dark: bool) -> None:
    btn.setStyleSheet(action_button_qss(kind, dark))


def apply_action_bar_theme(dark: bool) -> None:
    """Repinta todas las barras y sus botones para el tema pedido."""
    global _DARK
    _DARK = bool(dark)
    alive = []
    for entry in list(_BARS):
        bar_ref, title_ref, subtitle_ref, button_refs = entry
        bar, title, subtitle = bar_ref(), title_ref(), subtitle_ref()
        if bar is None or title is None or subtitle is None:
            continue
        try:
            bar.setStyleSheet(action_bar_qss(dark))
            title.setStyleSheet(action_bar_title_qss(dark))
            subtitle.setStyleSheet(action_bar_subtitle_qss(dark))
            for btn in (ref() for ref in button_refs):
                if btn is not None:
                    _style_button(btn, getattr(btn, "_pm_action_kind", "secondary"), dark)
        except RuntimeError:
            # El objeto C++ del widget ya fue destruido: se retira del registro.
            continue
        alive.append(entry)
    _BARS[:] = alive


# Hojas del tema oscuro resueltas una vez; las páginas que no fijen tema usan
# éstas y ``apply_action_bar_theme()`` las repinta al cambiar (issue #34).
STYLE_PRIMARY = primary_button_qss(ACCENT_COLOR)
STYLE_SECONDARY = secondary_button_qss(ACCENT_COLOR)
STYLE_DESTRUCTIVE = destructive_button_qss()
STYLE_TITLE = action_bar_title_qss(True)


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
    btn._pm_action_kind = kind
    _style_button(btn, kind, _DARK)
    if icon is not None:
        try:
            btn.setIcon(icon)
        except Exception:
            pass
    enable_hover_fade(btn, HOVER_COLORS.get(kind, SURFACE_HOVER))
    return btn


def make_icon_button(icon, tooltip: str = "", size: int = 34) -> "QPushButton":
    """Botón circular que sólo muestra un icono (redes sociales, acciones)."""
    btn = QPushButton()
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    btn.setFixedSize(size, size)
    btn.setToolTip(tooltip or "")
    btn.setStyleSheet(
        f"QPushButton{{background:{SURFACE};border:1px solid {BORDER};"
        f"border-radius:{size // 2}px;}}"
        f"QPushButton:hover{{background:{SURFACE_HOVER};}}"
        f"QPushButton:pressed{{background:{SURFACE_PRESSED};}}"
    )
    if icon is not None:
        try:
            btn.setIcon(icon)
        except Exception:
            pass
    enable_hover_fade(btn, SURFACE_HOVER)
    return btn


def _apply_bar_shadow(bar) -> None:
    """Sombra suave bajo la barra superior (relieve del cristal, Fase 3.2)."""
    if not PYQT6_AVAILABLE:
        return
    try:
        from lib.settings_cards import apply_soft_shadow

        apply_soft_shadow(bar, blur=18, offset=4, alpha=90)
    except Exception:
        pass


SUBTITLE_STYLE = action_bar_subtitle_qss(True)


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
    bar = QWidget()
    bar.setObjectName("PageActionBar")
    bar.setFixedHeight(BAR_HEIGHT)
    bar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
    bar.setStyleSheet(action_bar_qss(_DARK))
    _apply_bar_shadow(bar)

    row = QHBoxLayout(bar)
    row.setContentsMargins(16, 0, 12, 0)
    row.setSpacing(8)

    title_lbl = QLabel(title)
    title_lbl.setStyleSheet(action_bar_title_qss(_DARK))
    row.addWidget(title_lbl)
    row.addStretch()

    for btn in buttons:
        if not hasattr(btn, "_pm_action_kind"):
            btn._pm_action_kind = "secondary"
        _style_button(btn, btn._pm_action_kind, _DARK)
        row.addWidget(btn)

    subtitle = QLabel("")
    subtitle.setObjectName("PageActionSubtitle")
    subtitle.setWordWrap(True)
    subtitle.setStyleSheet(action_bar_subtitle_qss(_DARK))
    subtitle.setVisible(False)
    bar.subtitle_label = subtitle

    activity = ActivityBar(bar)
    activity.setObjectName("PageActivityBar")
    bar.activity_bar = activity

    owner = parent_layout.parentWidget()
    if owner is not None:
        owner._pm_action_bar = bar

    _BARS.append(
        (
            weakref.ref(bar),
            weakref.ref(title_lbl),
            weakref.ref(subtitle),
            [weakref.ref(btn) for btn in buttons],
        )
    )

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
