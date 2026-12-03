# -*- coding: utf-8 -*-
"""Tokens de diseño y QSS del híbrido macOS + UWP.

Un solo lugar para la paleta, radios, espaciados y tipografía. Las páginas y
los widgets piden aquí sus estilos en vez de escribir colores a mano, de modo
que un cambio de acento o de radio se propaga a toda la interfaz.

Estructura visual:
- **macOS**: radios amplios en ventana/barra (12px), píldoras, títulos
  semibold, sidebar con margen superior para el "semáforo".
- **UWP**: materiales oscuros, inputs de borde sutil, foco de 2px en azul,
  controles planos sin degradados.

Sin dependencias de PyQt6: sólo devuelve cadenas QSS y números.
"""

from __future__ import annotations

import re
from pathlib import Path

from lib import qss_loader

_ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"

# --------------------------------------------------------------------------- #
# Paleta
# --------------------------------------------------------------------------- #
# Acento corporativo: el naranja de la marca (bugs.txt Fase 3.1). Sustituye al
# azul de Windows 11 en focos de teclado, bordes activos y selección.
ACCENT = "#FF6B00"
ACCENT_HOVER = "#FF8324"
ACCENT_PRESSED = "#D95A00"

WINDOW_BG = "#1C1C1E"
SURFACE = "#2D2D2D"
SURFACE_HOVER = "#3A3A3C"
BORDER = "#444444"
DIVIDER = "#333333"

# Sidebar translúcido (alfa 0,3–0,5): el efecto Mica/Acrylic de Leviathan
# (``WipeWindow``) se ve a través y el texto conserva contraste. El color se
# invierte con el tema: blanco en claro y negro en oscuro.
SIDEBAR_BG = "rgba(28, 28, 30, 0.45)"           # barra lateral, tema oscuro
SIDEBAR_BG_LIGHT = "rgba(255, 255, 255, 0.45)"  # barra lateral, tema claro
SIDEBAR_BG_SOLID = "#282828"                    # respaldo sin blur
# Separador derecho del sidebar (issue #21): gris en claro y blanco en oscuro.
# El gris ``#333333`` sobre ``#1C1C1E`` hacía el borde invisible en modo oscuro.
SIDEBAR_BORDER_DARK = "#FFFFFF"
SIDEBAR_BORDER_LIGHT = "#D1D1D6"

TITLEBAR_BG = "rgba(40, 40, 40, 0.85)"
CONTENT_BG = "rgba(28, 28, 30, 0.82)"
# Q-036 A (R-2f9b7c14): la superficie del contenido también se invierte con el
# tema; con ``CONTENT_BG`` fijo el stack seguía oscuro en modo claro.
CONTENT_BG_LIGHT = "rgba(245, 247, 251, 0.82)"

# Acabado "Liquid Glass" de la tarjeta de login: superficie translúcida con el
# borde superior iluminado, para que reaccione al fondo del escritorio.
GLASS_BG = "rgba(255, 255, 255, 0.10)"
GLASS_BORDER = "rgba(255, 255, 255, 0.18)"
GLASS_BORDER_TOP = "rgba(255, 255, 255, 0.42)"

TEXT = "#FFFFFF"
TEXT_MUTED = "#DDDDDD"
TEXT_DIM = "#8E8E93"

# --- Paleta de la barra lateral -------------------------------------------- #
# El texto y los iconos usan **el mismo gris oscuro** en ambos temas: antes el
# modo oscuro los pintaba en blanco y el claro en gris, y el usuario quiere un
# tratamiento uniforme. La selección se distingue por el fondo y por el
# indicador azul, no por cambiar el color del texto.
SIDEBAR_TEXT_GRAY = "#6E6E73"
SIDEBAR_ICON_LIGHT = SIDEBAR_TEXT_GRAY
SIDEBAR_ICON_DARK = SIDEBAR_TEXT_GRAY
SIDEBAR_TEXT_LIGHT = SIDEBAR_TEXT_GRAY
SIDEBAR_TEXT_DARK = SIDEBAR_TEXT_GRAY
SIDEBAR_TEXT_SELECTED_LIGHT = SIDEBAR_TEXT_GRAY
SIDEBAR_TEXT_SELECTED_DARK = SIDEBAR_TEXT_GRAY

TEXT_LIGHT = "#000000"
TEXT_MUTED_LIGHT = "#000000"

# --- Paleta clara para controles -------------------------------------------
# Los widgets que aplican QSS local (inputs, tarjetas, botones secundarios,
# etiquetas de formulario) deben elegir estos valores cuando el tema es claro.
# Antes los constructores QSS no tenían variante clara y el estilo local
# ——que gana al de la hoja raíz—— dejaba cajas y textos oscuros sobre el fondo
# blanco (issue #34).
LIGHT_SURFACE = "#FFFFFF"
LIGHT_SURFACE_HOVER = "#F2F2F7"
LIGHT_SURFACE_PRESSED = "#E5E5EA"
LIGHT_BORDER = "#D1D1D6"
LIGHT_TEXT = "#1F2937"
LIGHT_TEXT_MUTED = "#4B5563"
LIGHT_TEXT_DIM = "#6B7280"
LIGHT_TEXT_FAINT = "#9CA3AF"

# Tema vigente para los constructores que no reciben ``dark`` explícito. Lo
# fija ``fluent_theme.set_theme_dark`` desde ``apply_theme`` antes de construir
# las páginas, de modo que un widget creado después de un cambio de tema nace
# ya con la paleta correcta.
_THEME_DARK = True


def set_theme_dark(dark: bool) -> None:
    """Fija el tema que usan los constructores QSS por defecto."""
    global _THEME_DARK
    _THEME_DARK = bool(dark)


def theme_is_dark() -> bool:
    """Devuelve ``True`` si el tema vigente es oscuro."""
    return _THEME_DARK


def _resolve_dark(dark: "bool | None") -> bool:
    return _THEME_DARK if dark is None else bool(dark)


def combo_arrow_icon(dark: "bool | None" = None) -> str:
    """Ruta del chevron del combo para el tema dado (SVG con el color dentro)."""
    name = "chevron-down-dark.svg" if _resolve_dark(dark) else "chevron-down-light.svg"
    return str((_ASSETS_DIR / "icons" / name).resolve()).replace("\\", "/")


DANGER = "#FF453A"
DANGER_SOFT = "rgba(255, 69, 58, 0.16)"
DANGER_TEXT = "#FF6B60"

# --- Estados semánticos ---------------------------------------------------- #
# Centralizan los colores que los asistentes (p. ej. el wizard de MoonFix)
# escribían a mano en su QSS en línea. Un control de estado pide su color aquí
# en vez de incrustar el literal.
SUCCESS = "#28A745"          # acción correcta (fondo de botón)
SUCCESS_TEXT = "#4CAF50"     # confirmación en texto
ERROR_TEXT = "#F44336"       # error en texto
WARNING = "#FF9800"          # encabezado de aviso
WARNING_SOFT = "#FFB74D"     # aviso atenuado
CLOSE_HOVER = "#E81123"      # fondo del botón de cerrar al pasar el ratón

# --- Grises neutros de apoyo ----------------------------------------------- #
SURFACE_ELEVATED = "#333333"  # superficie elevada / control deshabilitado
SURFACE_PRESSED = "#242426"   # fondo de control al pulsar
TEXT_FAINT = "#777777"        # texto deshabilitado o muy tenue
TEXT_TERTIARY = "#888888"     # etiquetas atenuadas
TEXT_ALT = "#AAAAAA"          # descripciones de apoyo
TEXT_SOFT = "#BBBBBB"         # texto secundario suave
TITLEBAR_TEXT = "#EEEEEE"     # rótulo del título de la barra superior

# Anillo de foco del indicador de navegación por teclado. Comparte el acento
# corporativo para que el foco y la selección hablen el mismo idioma visual.
FOCUS_RING = ACCENT

# --------------------------------------------------------------------------- #
# Geometría
# --------------------------------------------------------------------------- #
WINDOW_RADIUS = 12
CONTROL_RADIUS = 6
CARD_RADIUS = 8
PILL_RADIUS = 18

# Velo blanco de las tarjetas en tema oscuro. El control «Opacidad tarjetas
# UI» guarda ``card_opacity`` entre 0 y 0,40; el valor por defecto reproduce la
# tarjeta translúcida del sistema de diseño.
DEFAULT_CARD_OPACITY = 0.08
CARD_OPACITY_MAX = 0.40

SIDEBAR_MIN_WIDTH = 250
SIDEBAR_MAX_WIDTH = 270
SIDEBAR_TOP_MARGIN = 48
SIDEBAR_PADDING = 16
SIDEBAR_ITEM_HEIGHT = 40
SIDEBAR_ICON_INSET = 16
SIDEBAR_ICON_TEXT_GAP = 12
# Indicador de selección: barra corta y redondeada pegada al borde izquierdo,
# centrada verticalmente (no un ``border-left`` de altura completa).
SIDEBAR_INDICATOR_WIDTH = 3
SIDEBAR_INDICATOR_HEIGHT = 18

CONTENT_PADDING = 32
TITLE_SIZE = 20
TITLE_BOTTOM_MARGIN = 24

INPUT_HEIGHT = 38
INPUT_PADDING = 10
FORM_ROW_GAP = 16

BUTTON_HEIGHT = 36
BUTTON_PADDING_H = 24

# Avatar del landing: el tamaño vive aquí y el QSS deriva el radio y el
# tamaño de fuente de estos tokens. Antes el radio era un literal (``44px``)
# en ``qlabel.qss`` y cambiar ``AVATAR_SIZE`` no movía el círculo.
AVATAR_SIZE = 88
AVATAR_RADIUS = AVATAR_SIZE // 2
AVATAR_ICON_SIZE = 46
AVATAR_FONT_SIZE = 30

SECTION_LABEL_SIZE = 12

# --------------------------------------------------------------------------- #
# Tipografía
# --------------------------------------------------------------------------- #
DEFAULT_FONT_STACK = "'Roboto','Segoe UI Variable Display','SF Pro Display','Segoe UI','Inter Regular',sans-serif"
FONT_STACK = DEFAULT_FONT_STACK
MONO_STACK = "'Cascadia Code','Consolas','JetBrains Mono','DejaVu Sans Mono',monospace"


def set_ui_font_family(family: str) -> str:
    """Fija la familia elegida a mano al frente de la pila tipográfica.

    Los QSS se construyen con ``FONT_STACK``; dejarlo estático hacía que la
    fuente elegida en Configuración no llegara a los controles estilizados
    (issue #49). La familia se sanea para no romper la cadena QSS.
    """
    global FONT_STACK
    raw = str(family or "").strip()
    cleaned = "".join(ch for ch in raw if ch.isalnum() or ch in " ._-").strip()
    if cleaned:
        FONT_STACK = f"'{cleaned}'," + DEFAULT_FONT_STACK
    else:
        FONT_STACK = DEFAULT_FONT_STACK
    return FONT_STACK


def ui_font_stack() -> str:
    """Pila tipográfica vigente para módulos que construyen QSS en ejecución.

    ``from lib.design_tokens import FONT_STACK`` guarda el valor del momento de
    la importación; quien aplique estilos después de un cambio de fuente debe
    preguntar aquí para no quedarse con la pila anterior (issue #55).
    """
    return FONT_STACK


# Familias que representan la tipografía de interfaz. Una declaración
# ``font-family`` compuesta sólo por ellas se reescribe a ``FONT_STACK``; las
# monoespaciadas y las de emoji se respetan.
_UI_FONT_FAMILIES = frozenset({
    "-apple-system",
    "arial",
    "blinkmacsystemfont",
    "helvetica neue",
    "inter",
    "inter regular",
    "roboto",
    "sans-serif",
    "segoe ui",
    "segoe ui variable",
    "segoe ui variable display",
    "segoe ui variable text",
    "sf pro display",
    "sf pro text",
    "system-ui",
})
_MONO_FONT_HINTS = ("mono", "consolas", "courier", "cascadia")
_EMOJI_FONT_HINTS = ("emoji",)
_FONT_FAMILY_DECLARATION = re.compile(r"font-family\s*:\s*([^;}\n]+)")


def rewrite_ui_font_family(stylesheet: str) -> str:
    """Reescribe las declaraciones de fuente de interfaz a la pila vigente.

    Las hojas locales se construyeron con ``'Segoe UI'`` o ``'Inter Regular'``
    literales; como ganan a la hoja global, el cambio de fuente no las alcanzaba
    (issue #55). El reemplazo respeta las pilas monoespaciadas y de emoji.
    """
    if not stylesheet or "font-family" not in stylesheet:
        return stylesheet

    def _replace(match: "re.Match[str]") -> str:
        value = match.group(1)
        lowered = value.casefold()
        if any(hint in lowered for hint in _MONO_FONT_HINTS):
            return match.group(0)
        if any(hint in lowered for hint in _EMOJI_FONT_HINTS):
            return match.group(0)
        tokens = {part.strip().strip("'\"").casefold() for part in value.split(",")}
        if tokens & _UI_FONT_FAMILIES:
            return f"font-family: {FONT_STACK}"
        return match.group(0)

    return _FONT_FAMILY_DECLARATION.sub(_replace, stylesheet)


# --------------------------------------------------------------------------- #
# Constructores QSS
# --------------------------------------------------------------------------- #
def shade_color(color: str, factor: float) -> str:
    """Aclara (``factor > 1``) u oscurece (``factor < 1``) un ``#RRGGBB``.

    Devuelve la entrada sin cambios si no es un color reconocible, para que un
    valor raro del usuario no rompa la hoja de estilos.
    """
    try:
        red = int(color[1:3], 16)
        green = int(color[3:5], 16)
        blue = int(color[5:7], 16)
    except (ValueError, IndexError):
        return color
    clamp = lambda v: max(0, min(255, int(v * factor)))
    return f"#{clamp(red):02X}{clamp(green):02X}{clamp(blue):02X}"


def tint_color(color: str, amount: float) -> str:
    """Mezcla ``color`` hacia blanco en la proporción ``amount`` (0..1).

    Se usa para fondos tenues del acento (hover del botón secundario, badges).
    Multiplicar los canales saturaba a cian/blanco puro en lugar de aclarar.
    """
    try:
        red = int(color[1:3], 16)
        green = int(color[3:5], 16)
        blue = int(color[5:7], 16)
    except (ValueError, IndexError):
        return color
    amount = max(0.0, min(1.0, amount))
    blend = lambda channel: int(channel + (255 - channel) * amount)
    return f"#{blend(red):02X}{blend(green):02X}{blend(blue):02X}"


def with_alpha(color: str, alpha: float) -> str:
    """Convierte ``#RRGGBB`` en ``rgba(r, g, b, alpha)`` (para fondos suaves)."""
    try:
        red = int(color[1:3], 16)
        green = int(color[3:5], 16)
        blue = int(color[5:7], 16)
    except (ValueError, IndexError):
        return color
    return f"rgba({red}, {green}, {blue}, {max(0.0, min(1.0, alpha)):.2f})"


def accent_states(accent: str = ACCENT) -> tuple[str, str, str]:
    """Devuelve ``(base, hover, pressed)`` coherentes con *accent*.

    Para el azul por defecto se conservan los valores curados de Windows 11; con
    un acento personalizado, hover y pressed se derivan del propio color. Antes
    eran azules fijos y el acento del usuario sólo teñía el estado base.
    """
    value = (accent or "").strip()
    if not value:
        return ACCENT, ACCENT_HOVER, ACCENT_PRESSED
    if value.upper() == ACCENT.upper():
        return ACCENT, ACCENT_HOVER, ACCENT_PRESSED
    return value, shade_color(value, 1.12), shade_color(value, 0.82)


def normalize_accent(value: object, default: str = ACCENT) -> str:
    """Devuelve *value* si es un color ``#RRGGBB``; si no, *default*.

    El acento se guarda en ``pm.data`` y se interpola en QSS y en el cálculo
    del hover de los botones: un valor corrupto (texto libre, lista, ``""``)
    reventaba al parsear el hexadecimal dentro de un slot de Qt.
    """
    text = str(value or "").strip()
    if (
        len(text) == 7
        and text.startswith("#")
        and all(ch in "0123456789abcdefABCDEF" for ch in text[1:])
    ):
        return text
    return default


def active_accent(default: str = ACCENT) -> str:
    """Acento activo según la preferencia del usuario y, si no, *default*.

    Fuente única para las páginas y diálogos que antes repetían su propio
    ``_accent()``. El paso por ``leviathan_ui`` vive en
    ``packagemaker.get_accent_color`` (nivel de aplicación); aquí basta la
    preferencia guardada en ``pm_data``.
    """
    try:
        from lib.pm_data import get_pm_data

        value = str(get_pm_data().get_user("custom_accent_color", "") or "").strip()
        if value:
            return normalize_accent(value, default)
    except Exception:
        pass
    return default


def window_qss(accent: str = ACCENT) -> str:
    """Fondo de ventana y reglas globales de foco."""
    return qss_loader.qss("qmainwindow", WINDOW_BG=WINDOW_BG)


def input_qss(accent: str = ACCENT, dark: "bool | None" = None) -> str:
    """Inputs y combos: borde sutil y foco de 2px en el acento."""
    dark = _resolve_dark(dark)
    return qss_loader.qss(
        "qlineedit",
        role="component",
        SURFACE=SURFACE if dark else LIGHT_SURFACE,
        BORDER=BORDER if dark else LIGHT_BORDER,
        CONTROL_RADIUS=CONTROL_RADIUS,
        INPUT_PADDING=INPUT_PADDING,
        INPUT_MIN_HEIGHT=INPUT_HEIGHT - 2,
        TEXT=TEXT if dark else LIGHT_TEXT,
        TEXT_DIM=TEXT_DIM if dark else LIGHT_TEXT_DIM,
        DISABLED_BG="#242426" if dark else LIGHT_SURFACE_PRESSED,
        FONT_STACK=FONT_STACK,
        ACCENT=accent,
    )


def combo_qss(accent: str = ACCENT, dark: "bool | None" = None) -> str:
    """Combo plano con chevron minimalista a la derecha."""
    dark = _resolve_dark(dark)
    return input_qss(accent, dark) + qss_loader.qss(
        "qcombobox",
        role="component",
        SURFACE=SURFACE if dark else LIGHT_SURFACE,
        BORDER=BORDER if dark else LIGHT_BORDER,
        CONTROL_RADIUS=CONTROL_RADIUS,
        TEXT=TEXT if dark else LIGHT_TEXT,
        TEXT_MUTED=TEXT_MUTED if dark else LIGHT_TEXT_MUTED,
        ARROW_ICON=combo_arrow_icon(dark),
        ACCENT=accent,
    )


def primary_button_qss(accent: str = ACCENT) -> str:
    """Botón primario en píldora (macOS/UWP)."""
    base, hover, pressed = accent_states(accent)
    return qss_loader.qss(
        "qpushbutton",
        role="primary",
        ACCENT=base,
        ACCENT_HOVER=hover,
        ACCENT_PRESSED=pressed,
        TEXT=TEXT,
        TEXT_DIM=TEXT_DIM,
        PILL_RADIUS=PILL_RADIUS,
        BUTTON_PADDING_H=BUTTON_PADDING_H,
        FONT_STACK=FONT_STACK,
    )


def secondary_button_qss(accent: str = ACCENT, dark: "bool | None" = None) -> str:
    """Botón secundario: superficie gris con borde sutil; realce tenue del acento."""
    dark = _resolve_dark(dark)
    return qss_loader.qss(
        "qpushbutton",
        role="secondary",
        SURFACE=SURFACE if dark else LIGHT_SURFACE,
        SURFACE_HOVER=SURFACE_HOVER if dark else LIGHT_SURFACE_HOVER,
        BORDER=BORDER if dark else LIGHT_BORDER,
        CONTROL_RADIUS=CONTROL_RADIUS,
        TEXT=TEXT if dark else LIGHT_TEXT,
        TEXT_DIM=TEXT_DIM if dark else LIGHT_TEXT_DIM,
        ACCENT=accent,
        ACCENT_SOFT=with_alpha(accent, 0.16),
        FONT_STACK=FONT_STACK,
    )


def uwp_button_qss(accent: str = ACCENT, dark: "bool | None" = None) -> str:
    """Botón de acción con geometría UWP: esquinas de 4px y acento del sistema.

    Se usa en los controles secundarios del panel de configuración para
    mantener la coherencia con el instalador (flarmhandler) sin arrastrar la
    píldora de macOS.
    """
    dark = _resolve_dark(dark)
    base, hover, pressed = accent_states(accent)
    return qss_loader.qss(
        "qpushbutton",
        role="uwp",
        ACCENT=base,
        ACCENT_HOVER=hover,
        ACCENT_PRESSED=pressed,
        TEXT=TEXT if dark else "#FFFFFF",
        TEXT_DIM=TEXT_DIM if dark else LIGHT_TEXT_DIM,
        FONT_STACK=FONT_STACK,
    )


def accent_swatch_qss(color: str) -> str:
    """Muestra del color de acento: fondo del color elegido y texto legible.

    El texto se elige por luminancia para que un acento claro (amarillo, blanco)
    no deje la etiqueta ilegible.
    """
    accent = normalize_accent(color)
    try:
        red, green, blue = (int(accent[i:i + 2], 16) for i in (1, 3, 5))
    except (ValueError, IndexError):
        return uwp_button_qss(accent)
    luminance = 0.299 * red + 0.587 * green + 0.114 * blue
    text = "#000000" if luminance > 150 else "#FFFFFF"
    return (
        f"QPushButton{{background:{accent};color:{text};"
        "border:1px solid rgba(255,255,255,0.25);border-radius:8px;"
        "padding:0 12px;font-size:12px;}"
        "QPushButton:disabled{color:rgba(128,128,128,0.9);}"
    )


def destructive_button_qss() -> str:
    """Botón destructivo: rojo suave, texto rojo."""
    return qss_loader.qss(
        "qpushbutton",
        role="destructive",
        DANGER_SOFT=DANGER_SOFT,
        DANGER_TEXT=DANGER_TEXT,
        CONTROL_RADIUS=CONTROL_RADIUS,
        FONT_STACK=FONT_STACK,
    )


def checkbox_qss(
    accent: str = ACCENT,
    color: "str | None" = None,
    size: int = 13,
    dark: "bool | None" = None,
) -> str:
    """Load the shared checkbox QSS and resolve theme-specific values."""
    dark = _resolve_dark(dark)
    text_color = color or (TEXT_MUTED if dark else LIGHT_TEXT_MUTED)
    return qss_loader.qss(
        "qcheckbox",
        ACCENT=accent,
        ACCENT_SOFT=with_alpha(accent, 0.24),
        TEXT_COLOR=text_color,
        FONT_STACK=FONT_STACK,
        FONT_SIZE=int(size),
        CHECK_ICON=str((_ASSETS_DIR / "icons" / "checkbox-check.svg").resolve()).replace("\\", "/"),
        PARTIAL_ICON=str((_ASSETS_DIR / "icons" / "checkbox-indeterminate.svg").resolve()).replace("\\", "/"),
    )


def radio_qss(accent: str = ACCENT, dark: "bool | None" = None) -> str:
    """Radio UWP: círculo gris, hover con relleno de acento y pressed interior."""
    dark = _resolve_dark(dark)
    return qss_loader.qss(
        "qradiobutton",
        TEXT_MUTED=TEXT_MUTED if dark else LIGHT_TEXT_MUTED,
        TEXT_DIM=TEXT_DIM if dark else LIGHT_TEXT_DIM,
        TEXT_FAINT=TEXT_FAINT if dark else LIGHT_TEXT_FAINT,
        FONT_STACK=FONT_STACK,
        SURFACE=SURFACE if dark else LIGHT_SURFACE,
        ACCENT=accent,
        ACCENT_HOVER=ACCENT_HOVER,
    )


def slider_qss(accent: str = ACCENT, dark: "bool | None" = None) -> str:
    """Slider estilo macOS: pista fina y pulgar blanco de 16px."""
    dark = _resolve_dark(dark)
    return qss_loader.qss(
        "qslider", BORDER=BORDER if dark else LIGHT_BORDER, ACCENT=accent
    )


def section_label_qss(dark: "bool | None" = None) -> str:
    """Etiqueta de sección: mayúsculas, 12px, atenuada."""
    dark = _resolve_dark(dark)
    return qss_loader.qss(
        "qlabel",
        role="section",
        TEXT_DIM=TEXT_DIM if dark else LIGHT_TEXT_DIM,
        SECTION_LABEL_SIZE=SECTION_LABEL_SIZE,
        FONT_STACK=FONT_STACK,
    )


def title_qss(dark: "bool | None" = None) -> str:
    """Título de página: 20px semibold."""
    dark = _resolve_dark(dark)
    return qss_loader.qss(
        "qlabel",
        role="title",
        TITLE_SIZE=TITLE_SIZE,
        TITLE_COLOR="#F5F7FB" if dark else LIGHT_TEXT,
        FONT_STACK=FONT_STACK,
    )


def mono_value_qss(dark: "bool | None" = None) -> str:
    """Valor monoespaciado para la información del sistema."""
    dark = _resolve_dark(dark)
    return qss_loader.qss(
        "qlabel",
        role="mono",
        MONO_STACK=MONO_STACK,
        MONO_COLOR="#C7C7CC" if dark else LIGHT_TEXT_MUTED,
    )


def sidebar_qss(dark: bool = True, accent: str = ACCENT) -> str:
    """Barra lateral: fondo translúcido, borde de 1px y margen para el semáforo."""
    return qss_loader.qss(
        "qwidget",
        role="sidebar-dark" if dark else "sidebar-light",
        SIDEBAR_BG=SIDEBAR_BG,
        SIDEBAR_BG_LIGHT=SIDEBAR_BG_LIGHT,
        SIDEBAR_BORDER_DARK=SIDEBAR_BORDER_DARK,
        SIDEBAR_BORDER_LIGHT=SIDEBAR_BORDER_LIGHT,
        DIVIDER=DIVIDER,
        TEXT_MUTED=TEXT_MUTED,
        TEXT=TEXT,
        SIDEBAR_ICON_INSET=SIDEBAR_ICON_INSET,
        CONTROL_RADIUS=CONTROL_RADIUS,
        FONT_STACK=FONT_STACK,
        ACCENT=accent,
        ACCENT_SOFT=with_alpha(accent, 0.16),
    )


def card_opacity(default: float = DEFAULT_CARD_OPACITY) -> float:
    """Opacidad del velo de las tarjetas, tomada de la preferencia del usuario.

    En tema oscuro las tarjetas son un velo blanco sobre el contenido y este
    valor es su alfa; en tema claro la tarjeta usa la superficie opaca del
    sistema de diseño. Un valor corrupto en ``pm.data`` cae al valor por
    defecto y el resultado siempre queda dentro de ``0``–``CARD_OPACITY_MAX``.
    """
    try:
        from lib.pm_data import get_pm_data

        value = get_pm_data().get_user_float("card_opacity", default)
    except Exception:
        return default
    return max(0.0, min(CARD_OPACITY_MAX, value))


def card_qss(dark: "bool | None" = None) -> str:
    """Tarjeta/panel con radio de macOS."""
    dark = _resolve_dark(dark)
    return qss_loader.qss(
        "qframe",
        role="card",
        WINDOW_RADIUS=WINDOW_RADIUS,
        CARD_BG=with_alpha("#FFFFFF", card_opacity()) if dark else LIGHT_SURFACE,
        CARD_BORDER="rgba(255,255,255,0.08)" if dark else LIGHT_BORDER,
    )


def scrollbar_qss(dark: bool = True) -> str:
    """Barra de desplazamiento de alto contraste para páginas con scroll."""
    return qss_loader.qss(
        "qscrollbar",
        role="prominent",
        SCROLL_HANDLE=with_alpha(TEXT if dark else TEXT_LIGHT, 0.42 if dark else 0.34),
        SCROLL_HANDLE_HOVER=with_alpha(
            TEXT if dark else TEXT_LIGHT, 0.62 if dark else 0.52
        ),
    )
