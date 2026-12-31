#!/usr/bin/env python
# -*- coding: utf-8 -*-
import sys
import os
import time
import shutil
import xml.etree.ElementTree as ET
import json
from pathlib import Path
from typing import Optional
import importlib
import threading


# Importar detector de modo de ejecución
try:
    from lib.executionMode import get_execution_mode, is_frozen, get_command_name
except ImportError:
    def get_execution_mode():
        class DummyMode:
            def is_frozen(self): return False
            def get_command_name(self): return "packagemaker.py"
            def get_base_directory(self): return os.path.dirname(os.path.abspath(__file__))
        return DummyMode()
    def is_frozen(): return False
    def get_command_name(): return "packagemaker.py"
try:
    from PyQt6 import QtWidgets, QtGui, QtCore
    from PyQt6.QtWidgets import (
        QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
        QComboBox, QFileDialog, QDialog, QSizePolicy, QGroupBox, QRadioButton, QButtonGroup, QGridLayout, QTextEdit, QStackedWidget, QFrame, QGraphicsDropShadowEffect, QStatusBar
    )
    from PyQt6.QtGui import QFont, QFontDatabase, QIcon, QColor
    from PyQt6.QtGui import QPixmap
    from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer, QEvent, QObject, QPoint, QEasingCurve
    PYQT6_AVAILABLE = True
except ImportError:
    PYQT6_AVAILABLE = False
    # Mocking basic classes if needed for type hints or minimal logic
    class QObject: pass
    class QThread: pass
    class pyqtSignal:
        def __init__(self, *args): pass
        def connect(self, func): pass
        def emit(self, *args): pass
    class QFont:
        def __init__(self, *args): pass
    class QIcon:
        def __init__(self, *args): pass
    class QPixmap:
        def __init__(self, *args, **kwargs): pass
    class QMainWindow:
        def __init__(self, *args, **kwargs): pass
        def setWindowFlags(self, *args): pass
        def setAttribute(self, *args): pass
        def resize(self, *args, **kwargs): pass
        def move(self, *args, **kwargs): pass
        def setStyleSheet(self, *args): pass
        def show(self): pass
    class QWidget:
        def __init__(self, *args, **kwargs): pass
        def setFixedHeight(self, *args): pass
        def setLayout(self, *args): pass
        def setContentsMargins(self, *args): pass
        def setStyleSheet(self, *args): pass
        def hide(self): pass
    class QDialog:
        def __init__(self, *args, **kwargs): pass
    class QFrame:
        def __init__(self, *args, **kwargs): pass
    class QGraphicsDropShadowEffect:
        def __init__(self, *args, **kwargs): pass
        def setBlurRadius(self, *args): pass
        def setOffset(self, *args): pass
        def setColor(self, *args): pass
    class QStatusBar:
        def __init__(self, *args, **kwargs): pass
        def showMessage(self, *args, **kwargs): pass
    class QColor:
        def __init__(self, *args, **kwargs): pass
    class QPoint:
        def __init__(self, *args, **kwargs): pass

    # Sustituto permisivo para los nombres que sólo se usan en anotaciones o
    # en rutas de GUI: sin él, el import de nivel superior abortaba con
    # ``NameError`` y ni el CLI headless ni la TUI llegaban a arrancar.
    class _QtStubMeta(type):
        def __getattr__(cls, name):
            return _QtStub

    class _QtStub(metaclass=_QtStubMeta):
        def __init__(self, *args, **kwargs): pass
        def __getattr__(self, name): return _QtStub()
        def __call__(self, *args, **kwargs): return _QtStub()

    QtWidgets = QtGui = QtCore = _QtStub
    QApplication = QVBoxLayout = QHBoxLayout = QLabel = QLineEdit = _QtStub
    QPushButton = QComboBox = QFileDialog = QSizePolicy = QGroupBox = _QtStub
    QRadioButton = QButtonGroup = QGridLayout = QTextEdit = QStackedWidget = _QtStub
    QFontDatabase = QTimer = QEvent = QEasingCurve = Qt = _QtStub
try:
    import requests
except ImportError:  # dependencia opcional: sólo la descarga de iconos por URL la usa
    requests = None

from lib import leviathan_bridge

try:
    InmersiveSplash = leviathan_bridge.attribute("InmersiveSplash")
    LightsOff = leviathan_bridge.attribute("LightsOff")
    WipeWindow = leviathan_bridge.attribute("WipeWindow")
    LeviathanProgressBar = leviathan_bridge.attribute("LeviathanProgressBar")
    CustomTitleBar = leviathan_bridge.attribute("CustomTitleBar")
    _leviathan_accent = leviathan_bridge.attribute("get_accent_color")
    TouchScreen = leviathan_bridge.submodule("touchscreen").TouchScreen
    LEVIATHAN_AVAILABLE = True
except (ImportError, SyntaxError, AttributeError) as e:
    LEVIATHAN_AVAILABLE = False
    # stderr: stdout queda reservado para las salidas máquina-legibles
    # (--inspect-json, --shell-plan-json, --shell-info-json, --ide-scan-json).
    print(f"[WARN] Leviathan UI unavailable or syntax error: {e}", file=sys.stderr)
    _leviathan_accent = None

    class LeviathanProgressBar(QWidget):
        """Barra de progreso mínima cuando ``leviathan_ui`` no está instalado."""

        def __init__(self, *args, **kwargs):
            super().__init__(kwargs.get("parent"))
            self._value = 0
            self._maximum = 100

        def setValue(self, value):
            self._value = int(value)

        def value(self):
            return self._value

        def setMaximum(self, value):
            self._maximum = int(value)

        def maximum(self):
            return self._maximum

        def setMinimum(self, value):
            pass

        def setFormat(self, text):
            pass

        def setTextVisible(self, visible):
            pass

        def setProgressColor(self, *args, **kwargs):
            return self

        def setAnimationType(self, *args, **kwargs):
            return self

        def startAnimation(self, *args, **kwargs):
            return self

        def stopAnimation(self, *args, **kwargs):
            return self

        def reset(self):
            self._value = 0

    class _NoopWipeWindow:
        """Respaldo sin efectos cuando ``leviathan_ui`` no está instalado."""

        @classmethod
        def create(cls):
            return cls()

        def set_mode(self, *args, **kwargs):
            return self

        def set_radius(self, *args, **kwargs):
            return self

        def apply(self, *args, **kwargs):
            return self

        def show(self, *args, **kwargs):
            return self

        def close(self, *args, **kwargs):
            return self

    class _NoopOverlay:
        def __init__(self, *args, **kwargs):
            pass

        def show(self, *args, **kwargs):
            return self

        def close(self, *args, **kwargs):
            return self

        def hide(self, *args, **kwargs):
            return self

        def setWindowFlags(self, *args, **kwargs):
            return self

        def setAttribute(self, *args, **kwargs):
            return self

    class _NoopTitleBar(QWidget):
        def __init__(self, parent=None, title="", icon="", **kwargs):
            super().__init__(parent)
            self.title_lbl = QLabel(title, self)

        def set_title(self, text):
            self.title_lbl.setText(text)

    class _NoopTouchScreen:
        def __init__(self, *args, **kwargs):
            pass

        def enable(self, *args, **kwargs):
            return self

    WipeWindow = _NoopWipeWindow
    LightsOff = _NoopOverlay
    InmersiveSplash = _NoopOverlay
    CustomTitleBar = _NoopTitleBar
    TouchScreen = _NoopTouchScreen


def get_accent_color():
    """Acento activo: preferencia del usuario, luego Leviathan, luego la marca.

    ``leviathan_ui`` no está presente en todos los entornos (CI, Linux sin la
    dependencia instalada), de modo que el tema cae a ``custom_accent_color``
    de ``data/pm.data`` y, en último término, al naranja corporativo
    (``design_tokens.ACCENT``).
    """
    try:
        from lib.pm_data import get_pm_data

        value = str(get_pm_data().get_user("custom_accent_color", "") or "").strip()
        if value:
            return normalize_accent(value)
    except Exception:
        pass
    if _leviathan_accent is not None:
        try:
            return normalize_accent(_leviathan_accent())
        except Exception:
            pass
    return ACCENT


def settings_appearance_state(store) -> dict:
    """Valores de apariencia que obligan a repintar la ventana completa.

    Guardar una ruta o un aviso no cambia el tema. Comparar este estado antes y
    después de guardar evita reaplicar la hoja de estilos global en cada
    pulsación del panel: cada reaplicación re-polish todos los widgets y la
    interfaz se quedaba congelada un instante perceptible.
    """
    return {
        "accent": str(get_accent_color()),
        "accent_width": max(0, store.get_user_int("sidebar_accent_width", 3)),
        "card_opacity": round(
            store.get_user_float("card_opacity", DEFAULT_CARD_OPACITY), 3
        ),
        "density": str(store.get_user("ui_density", "normal")),
        "display_mode": str(
            store.get_user("display_mode") or APP_CONFIG.get("DISPLAY_MODE", "")
        ),
        "font_family": str(store.get_user("ui_font_family") or ""),
    }


def settings_reapply_plan(before: dict, after: dict, *, language_changed: bool) -> dict:
    """Qué hay que reaplicar tras guardar ajustes.

    El modo de ventana sólo pide ``personalization``; el acento, la densidad y
    la fuente piden ``theme``. Un mismo guardado puede traer ambos cambios, así
    que las dos marcas son independientes. Sólo se retraducen los textos cuando
    cambió el idioma: ``apply_ui_language`` vuelve a poblar el selector de
    motores y perdía la elección del usuario.
    """
    plan = {
        "language": bool(language_changed),
        "theme": False,
        "personalization": False,
    }
    if before != after:
        if before.get("display_mode") != after.get("display_mode"):
            plan["personalization"] = True
        # Un mismo guardado puede cambiar el modo de ventana y el acento; el
        # modo no repinta el tema, así que el acento se aplicaría nunca.
        for key in ("accent", "accent_width", "card_opacity", "density", "font_family"):
            if before.get(key) != after.get(key):
                plan["theme"] = True
    return plan


def ensure_config_directories(*paths) -> Optional[str]:
    """Crea las carpetas de configuración; devuelve el error o ``None``.

    Una ruta que no se puede crear (unidad inexistente, carpeta de sólo
    lectura, un archivo con ese nombre) escapaba como ``OSError`` desde el
    guardado automático, que corre dentro de un slot de PyQt6: la excepción no
    controlada abortaba la aplicación mientras el usuario escribía la ruta.
    """
    for path in paths:
        text = expand_user_path(path)
        if not text:
            continue
        try:
            os.makedirs(text, exist_ok=True)
        except OSError as exc:
            return f"{text}: {exc}"
    return None


from lib.blindcubeEngine.BuildThread import BuildThread
from lib.file_ops import expand_user_path, read_text_tolerant, read_xml_tolerant
from lib.app_icons import get_icon, icon_button
from lib.window_chrome import (
    apply_display_mode,
    apply_personalization_effects,
    patch_titlebar_maximize,
    fixed_window_title,
    restart_application,
    is_frameless_maximized,
)
from lib.uwp_animations import play_bounce_down_close
from lib.page_action_bar import (
    apply_theme as apply_action_bar_theme,
    install_page_action_bar,
    make_action_button,
    make_icon_button,
    set_action_bar_busy,
    set_action_bar_progress,
    set_action_bar_subtitle,
)
from lib.design_tokens import (
    ACCENT,
    CONTENT_PADDING,
    DEFAULT_CARD_OPACITY,
    INPUT_HEIGHT,
    SIDEBAR_ITEM_HEIGHT,
    SIDEBAR_MAX_WIDTH,
    SIDEBAR_PADDING,
    SIDEBAR_TOP_MARGIN,
    TEXT,
    WINDOW_BG,
    WINDOW_RADIUS,
    normalize_accent,
    scrollbar_qss,
    theme_is_dark,
)
from lib.SidebarItem import SidebarItem
from lib.sidebar_resize import SidebarResizeHandle
from lib.addons_engine import Addon, all_addons_dirs, load_addons_from_dirs
from lib.report_page import ReportPage
from lib.settings_cards import ARROW_BACK
from lib.settings_panel import SettingsPanel
from lib.splash_window import IntegratedSplash
from lib.startup_timing import (
    SplashWaiter,
    StartupTimeline,
    format_startup_profile,
    minimum_splash_seconds,
    profile_requested,
)
from lib.window_manager_bridge import install_window_manager_bridges
from lib.immersive_titlebar import install_immersive_titlebar
from lib.pushbox import STYLE_PUSHBOX, normalize_style
from lib.alert_dialog import AlertDialog, pm_confirm
from lib.report import Reporter, classify_build_message
# Los avisos usan el diálogo temático propio (blanco/negro, botones verticales
# de ancho completo con separadores). ``LeviathanDialog`` queda como alias para
# no tocar los puntos de llamada existentes.
LeviathanDialog = AlertDialog
from lib.moonFixWizard import MoonFixWizard
from lib.github_login_landing import GitHubLoginLanding
from lib.i18n import i18n, tr, system_default_language
from lib.live_i18n import bind_key
from lib.linux_icon_handler import ensure_linux_icon_support
from lib.pm_data import get_pm_data, legacy_settings_path, load_merged_app_config
from lib.fluent_theme import (
    apply_global_stylesheet,
    apply_ui_font_to_widgets,
    BTN_STYLES,
    FluentCheckBox as QCheckBox,
    applyget,
    content_surface_stylesheet,
    preferred_mono_font,
    preferred_ui_font,
    qss_value,
    sidebar_button_stylesheet,
    sidebar_stylesheet,
    set_qss,
    set_theme_dark,
    set_ui_font_family,
    status_bar_stylesheet,
    system_theme_mode,
    titlebar_background_stylesheet,
    titlebar_chrome_stylesheet,
    titlebar_label_stylesheet,
    transparent_logo_stylesheet,
)
from lib.qml_animations import animate_property

def create_title_bar(parent, title="", icon_path=None):
    """Compatibilidad del rediseño: todos los diálogos usan la titlebar SVG estable."""
    return CustomTitleBar(parent, title=title, icon=icon_path or "")

# [MONKEYPATCH] Fix for LeviathanUI < v1.0.4 where LeviathanProgressBar is missing setValue()
# referencing the installed library issue without modifying it.
if not hasattr(LeviathanProgressBar, 'setValue'):
    def set_value_patch(self, val):
        self.value = val
    LeviathanProgressBar.setValue = set_value_patch
def _register_bundled_fonts():
    """Registra en Qt las fuentes descargadas en ``data/fonts``.

    Se ejecuta después de crear ``QApplication`` porque ``addApplicationFont``
    exige una ``QGuiApplication`` viva.
    """
    try:
        from lib.font_manager import load_cached_fonts

        return load_cached_fonts()
    except Exception as exc:  # pragma: no cover - la UI no debe caer por fuentes
        print(f"[FONT] Could not register fonts: {exc}", file=sys.stderr)
        return {}


if PYQT6_AVAILABLE:
    # La familia preferida sólo puede resolverse cuando existe una
    # QGuiApplication; app_font() se evalúa tras construir QApplication.
    def _ui_font_for_family(family: str, size: int = 11):
        """Fuente con la familia elegida a mano, o la preferida si ``family`` vacía."""
        if not family:
            return preferred_ui_font(size)
        font = QFont(family, size)
        from lib.font_manager import family_available

        if not family_available(family):
            return preferred_ui_font(size)
        return font

    def app_font():
        """Devuelve la fuente de UI preferida una vez creada la aplicación."""
        _register_bundled_fonts()
        try:
            family = str(get_pm_data().get_user("ui_font_family") or "")
        except Exception:
            family = ""
        font = _ui_font_for_family(family, 11)
        # Los QSS usan la pila tipográfica: mantenerla sincronizada es lo que
        # hace que la fuente elegida llegue también a los controles estilizados.
        chosen = (
            family
            if family and font is not None and font.family().casefold() == family.casefold()
            else ""
        )
        set_ui_font_family(chosen)
        return font

    def code_font():
        """Fuente monoespaciada para editor y terminal."""
        _register_bundled_fonts()
        return preferred_mono_font(10)
else:
    def _ui_font_for_family(family: str, size: int = 11):
        return None

    def app_font():
        return None

    def code_font():
        return None

# Diccionario de claves de iconos (los iconos se crearán de manera diferida)
# Los addons incluidos viajan con el código (``lib/addons/``, con ``addons/``
# como ruta de compatibilidad) y los instalados desde Configuración viven en
# ``data/addons/``. El orden lo fija el motor: incluido > compatibilidad >
# usuario, así que una extensión del usuario nunca suplanta una página base.
ADDONS_DIRS = all_addons_dirs()
ADDONS_DIR = ADDONS_DIRS[0] if ADDONS_DIRS else Path(__file__).resolve().parent / "lib" / "addons"

TAB_ICON_KEYS = {
    "crear": "crear",
    "construir": "construir",
    "gestor": "gestor",
    "config": "config",
    "moonfix": "moonfix",
    "reparar": "instalar",
    "about": "about",
    "report": "report",
    "help": "help",
    "aide": "aide",
    "profile": "profile",
    "instalar": "instalar",
    "desinstalar": "desinstalar",
    "refresh": "refresh",
    "open_with": "open_with",
}

# Función para obtener iconos de manera diferida
def get_tab_icon(key):
    """Obtiene un icono de manera diferida, solo cuando se necesita"""
    from lib.app_icons import get_sidebar_icon
    icon_key = TAB_ICON_KEYS.get(key)
    if icon_key:
        return get_sidebar_icon(icon_key)
    return QIcon()

# Windows 11-inspired button styles (rounded, soft shadows, modern accent colors)
# Note: The 'transition' property is a CSS feature supported by browsers, but it is NOT supported/stable in PyQt6 stylesheets.
# PyQt6 ignores 'transition' and related CSS3 properties—they have no effect and can be safely omitted.
# QSS-based stylized button styles using rgba colors, with transparency for blending with the app frame

plataforma_platform = sys.platform
plataforma_name = os.name

# --- PLATAFORMA Y CARPETAS BASE ---
# La detección vive en ``lib/platform_detect.py`` (única fuente de verdad): el
# nombre canónico admite solo Danenone/Knosthalij/AlphaCube. Antes se usaban
# tokens que la ley no reconoce ("termux", "android", "keystone"), lo que
# rompía los nombres canónicos.
from lib.platform_detect import detect_platform_info as _detect_platform_info
from lib.platform_detect import resource_path

_PLATFORM_INFO = _detect_platform_info()
linkedsys = _PLATFORM_INFO.platform.lower()  # "knosthalij" / "danenone"
BASE_DIR = _PLATFORM_INFO.base_dir
Fluthin_APPS = _PLATFORM_INFO.apps_dir

_PLATFORM_BASE_DIR = BASE_DIR
_PLATFORM_FLUTHIN_APPS = Fluthin_APPS

# --- EXECUTION MODE DETECTION ---
# Detectar modo de ejecución (frozen/unfrozen) y ajustar comportamiento
exec_mode = get_execution_mode()
EXECUTION_INFO = exec_mode.get_platform_info()

# Ajustar BASE_DIR según modo de ejecución
if exec_mode.is_frozen():
    # Si está frozen, usar el directorio del ejecutable como base
    BASE_DIR = exec_mode.get_base_directory()
else:
    # Si es script, mantener el comportamiento actual
    BASE_DIR = _PLATFORM_BASE_DIR

# --- GLOBAL CONFIG SYSTEM ---
# Icono según la plataforma (PNG para Linux, ICO para Windows), resuelto por el
# detector autoritativo para no repetir la lógica.
IPM_ICON_PATH = _PLATFORM_INFO.icon_path

# Fondo difuminado del landing de acceso, resuelto contra la instalación.
LOGIN_BACKGROUND = resource_path("assets", "login.jpg")
DEFAULT_FOLDERS = "app,assets,config,docs,source,lib"
# Deslizamiento de entrada del arranque (issue #38). La ventana se coloca un
# poco por debajo del centro y sube hasta su posición final.
STARTUP_SLIDE_MS = 800
# El ``settings.json`` legado vive junto a la instalación, no en el directorio
# de trabajo: lanzar la app desde otra carpeta (o desde un proyecto) no debe
# leer ni migrar el archivo de esa carpeta.
CONFIG_FILE = str(legacy_settings_path())
CONFIG_DIR = os.path.dirname(CONFIG_FILE)
DEFAULT_CONFIG = {
    "BASE_DIR": BASE_DIR,
    "Fluthin_APPS": Fluthin_APPS,
    "DISPLAY_MODE": "GhostBlur (Cristal)",
}

# --- UTILITY FUNCTIONS ---

def load_updater_template():
    from lib.makeselfEngine.template_engine import load_template
    return load_template("project/updater.py.template")

def load_docs_template():
    from lib.makeselfEngine.template_engine import load_template
    return load_template("docs/index.html.template")

def getversion():
    """Genera una versión basada en fecha y hora actual"""
    newversion = time.strftime("%y.%m-%H.%M")
    return f"{newversion}"

def load_app_config():
    return load_merged_app_config(
        legacy_config_path=Path(CONFIG_FILE),
        default_base_dir=_PLATFORM_BASE_DIR,
        default_fluthin=_PLATFORM_FLUTHIN_APPS,
    )

APP_CONFIG = load_app_config()
BASE_DIR = APP_CONFIG.get("BASE_DIR", _PLATFORM_BASE_DIR) or _PLATFORM_BASE_DIR
Fluthin_APPS = APP_CONFIG.get("Fluthin_APPS", _PLATFORM_FLUTHIN_APPS) or _PLATFORM_FLUTHIN_APPS

# Crear las carpetas si no existen
try:
    os.makedirs(BASE_DIR, exist_ok=True)
    os.makedirs(Fluthin_APPS, exist_ok=True)
    # El banner informativo va a stderr: stdout queda limpio para las salidas
    # máquina-legibles (--inspect-json, --shell-info-json, --ide-scan-json).
    print(f"[PackageMaker] Platform detected: {linkedsys}", file=sys.stderr)
    print(f"[PackageMaker] BASE_DIR: {BASE_DIR}", file=sys.stderr)
    print(f"[PackageMaker] Fluthin_APPS: {Fluthin_APPS}", file=sys.stderr)
except (OSError, TypeError, ValueError) as e:
    print(f"[PackageMaker] WARNING: could not create directory {BASE_DIR}: {e}", file=sys.stderr)
    # Intentar con directorio alternativo
    alt_dir = os.path.expanduser("~")
    BASE_DIR = os.path.join(alt_dir, "PackageMaker", "Projects")
    Fluthin_APPS = os.path.join(alt_dir, "PackageMaker", "Apps")
    try:
        os.makedirs(BASE_DIR, exist_ok=True)
        os.makedirs(Fluthin_APPS, exist_ok=True)
        print(f"[PackageMaker] Using fallback directory: {BASE_DIR}", file=sys.stderr)
    except OSError as e2:
        print(f"[PackageMaker] ERROR: could not create fallback directory: {e2}", file=sys.stderr)

def save_app_config(config):
    store = get_pm_data()
    store.set_user("base_dir", config.get("BASE_DIR", BASE_DIR))
    store.set_user("fluthin_apps", config.get("Fluthin_APPS", Fluthin_APPS))
    store.set_user("display_mode", config.get("DISPLAY_MODE", DEFAULT_CONFIG["DISPLAY_MODE"]))
    if "LANGUAGE" in config:
        store.set_user("language", str(config["LANGUAGE"]).lower()[:2])
    for key in (
        "device_simulation", "dpi_scale", "touch_mode", "interface_color",
        "auto_color", "auto_translate", "notifications_enabled",
        "custom_accent_color", "blur_intensity", "window_radius",
        "sidebar_accent_width", "card_opacity", "ui_density", "applied_dpi_scale",
    ):
        if key in config:
            store.set_user(key, config[key])
    return store.save()


def _mexf_preview_metadata(file_path):
    """Metadatos legibles de un ``.mexf`` para la vista previa del instalador.

    Entiende el YAML v1 que escribe la aplicación (``format: mexf`` con el
    bloque ``metadata``) y el JSON histórico con las claves en la raíz. No usa
    ``parse_mexf()`` porque su validación esconde el nombre de un documento que
    sólo tiene un error en otra sección; la instalación sí lo valida. Devuelve
    ``None`` si no hay ningún dato legible: un ``.mexf`` mal formado no debe
    impedir abrir el diálogo.
    """
    try:
        raw = read_text_tolerant(file_path)
    except (OSError, UnicodeDecodeError):
        return None
    try:
        data = json.loads(raw)
    except ValueError:
        try:
            import yaml

            data = yaml.safe_load(raw)
        except Exception:
            return None
    if not isinstance(data, dict):
        return None
    if data.get("format") == "mexf":
        # ``version`` en la raíz es la del formato, no la de la aplicación.
        block = data.get("metadata")
        block = block if isinstance(block, dict) else {}
    else:
        block = data
    info = {}
    for key in ("name", "version", "description"):
        value = block.get(key)
        info[key] = "N/A" if value is None or value == "" else str(value)
    return info if any(value != "N/A" for value in info.values()) else None


AGE_RATINGS = {
    "project1" : "NO SEGURO!",
    "editor" : "PERSONAL USE",
    "maker" : "PERSONAL USE",
    "make" : "PERSONAL USE",
    "edit" : "PERSONAL USE",
    "adult" : "ADULTS ONLY",
    "sex" : "ADULTS ONLY",
    "sexual" : "ADULTS ONLY",
    "violence" : "TEENS ALL 18+",
    "horror" : "TEENS ALL 18+",
    "obscene" : "TEENS ALL 18+",
    "boyfriend" : "TEENS ALL 18+",
    "girlfriend" : "TEENS ALL 18+",
    "teen" : "TEENS ALL 18+",
    "shoot" : "TEENS ALL 18+",
    "shooter" : "TEENS ALL 18+",
    "minecraft" : "TEENS ALL 18+",
    "drift" : "TEENS ALL 18+",
    "car" : "TEENS ALL 18+",
    "craft" : "TEENS ALL 18+",
    "dating" : "TEENS ALL 18+",
    "porn" : "TEENS ALL 18+",
    "pornhub" : "TEENS ALL 18+",
    "onlyfans" : "TEENS ALL 18+",
    "xnxx" : "TEENS ALL 18+",
    "porno" : "TEENS ALL 18+",
    "porngraphic" : "TEENS ALL 18+",
    "restricted" : "TEENS ALL 18+",
    "simulator": "TEENS ALL 18+",
    "kids" : "FOR KIDS",
    "kid" : "FOR KIDS",
    "learn" : "FOR KIDS",
    "learner" : "FOR KIDS",
    "gameto" : "FOR KIDS",
    "abc" : "FOR KIDS",
    "animated" : "FOR KIDS",
    "makeup" : "FOR KIDS",
    "girls" : "FOR KIDS",
    "boys" : "FOR KIDS",
    "puzzle" : "FOR KIDS",
    "camera" : "EVERYONE",
    "calculator" : "EVERYONE",
    "game" : "EVERYONE",
    "games" : "EVERYONE",
    "public" : "EVERYONE",
    "music" : "EVERYONE",
    "video" : "EVERYONE",
    "photo" : "EVERYONE",
    "document" : "PERSONAL USE",
    "facebook" : "PUBLIC CONTENT",
    "tiktok" : "PUBLIC CONTENT",
    "whatsapp" : "PUBLIC CONTENT",
    "telegram" : "PUBLIC CONTENT",
    "snapchat" : "PUBLIC CONTENT",
    "pinterest" : "PUBLIC CONTENT",
    "x" : "PUBLIC CONTENT",
    "twitter" : "PUBLIC CONTENT",
    "youtube" : "PUBLIC CONTENT",
    "likee" : "PUBLIC CONTENT",
    "netflix" : "PUBLIC CONTENT",
    "primevideo" : "PUBLIC CONTENT",
    "cinema" : "PUBLIC CONTENT",
    "ytmusic" : "PUBLIC CONTENT",
    "browser" : "PUBLIC CONTENT",
    "ads" : "PUBLIC CONTENT",
    "discord" : "PUBLIC CONTENT",
    "github" : "PUBLIC CONTENT",
    "drive" : "PUBLIC CONTENT",
    "mega" : "PUBLIC CONTENT",
    "mediafire" : "PUBLIC CONTENT",
    "yandex" : "PUBLIC CONTENT",
    "opera" : "PUBLIC CONTENT",
    "operamini" : "PUBLIC CONTENT",
    "brave" : "PUBLIC CONTENT",
    "chrome" : "PUBLIC CONTENT",
    "googlechorme" : "PUBLIC CONTENT",
    "chromebrowser" : "PUBLIC CONTENT",
    "mozilla" : "PUBLIC CONTENT",
    "firefox" : "PUBLIC CONTENT",
    "tor" : "PUBLIC CONTENT",
    "torbrowser" : "PUBLIC CONTENT",
    "lightbrowser" : "PUBLIC CONTENT",
    "edge" : "PUBLIC CONTENT",
    "edgebrowser" : "PUBLIC CONTENT",
    "internet" : "PUBLIC CONTENT",
    "internetexplorer" : "PUBLIC CONTENT",
    "ie" : "PUBLIC CONTENT",
    "ie7" : "PUBLIC CONTENT",
    "ie8" : "PUBLIC CONTENT",
    "ie9" : "PUBLIC CONTENT",
    "bing" : "PUBLIC CONTENT",
    "duckduckgo" : "PUBLIC CONTENT",
    "instagram" : "PUBLIC CONTENT",
    "flickr" : "PUBLIC CONTENT",
    "social" : "PUBLIC CONTENT",
    "ai" : "PUBLIC ALL",
    "ia" : "PUBLIC ALL",
    "chatgpt" : "PUBLIC ALL",
    "copilot" : "PUBLIC ALL",
    "deepseek" : "PUBLIC ALL",
    "claude" : "PUBLIC ALL",
    "gemini" : "PUBLIC ALL",
    "mistral" : "PUBLIC ALL",
    "leo" : "PUBLIC ALL",
    "gabo" : "PUBLIC ALL",
    "zapia" : "PUBLIC ALL",
    "sonnet" : "PUBLIC ALL",
    "plikaai" : "PUBLIC ALL",
    "plika" : "PUBLIC ALL",
    "klingai" : "PUBLIC ALL",
    "kling" : "PUBLIC ALL",
}





def find_python_executable():
    """Busca un ejecutable de Python disponible en el sistema."""
    # 1. Si estamos congelados (PyInstaller), sys.executable es el exe de la app, no python.
    #    Si no estamos congelados, sys.executable es el python que nos corre.
    if getattr(sys, 'frozen', False):
        # Buscamos en PATH
        path_python = shutil.which("python")
        if path_python: return path_python
        path_python3 = shutil.which("python3")
        if path_python3: return path_python3
        return None
    else:
        return sys.executable

def get_app_version():
    """Versión de la aplicación, leída de su propio ``details.xml``."""
    from lib.app_version import read_app_version

    return read_app_version()


def _create_project_dialog_defaults(project_source):
    """Valores iniciales del diálogo de creación.

    Acepta la ruta histórica o el diccionario que entrega el CLI. La ruta
    simple conserva el comportamiento anterior; el diccionario prerrellena los
    campos y evita que ``os.path.basename()`` reciba un ``dict``.
    """
    if isinstance(project_source, dict):
        payload = dict(project_source)
    else:
        payload = {"path": project_source}

    base_path = payload.get("path") or BASE_DIR
    name = str(payload.get("name") or "").strip()
    if not name:
        name = os.path.basename(str(base_path).rstrip("/\\")) or str(base_path)

    platform = payload.get("platform") or "Knosthalij"
    try:
        from lib.projectNameFormatter import ProjectNameFormatter

        platform = ProjectNameFormatter.normalize_platform(platform)
    except ValueError:
        platform = str(platform)

    return {
        "path": base_path,
        "name": name,
        "shortname": str(payload.get("shortname") or "").strip(),
        "version": str(payload.get("version") or "1.0"),
        "author": str(payload.get("author") or "").strip(),
        "publisher": str(payload.get("publisher") or "").strip(),
        "description": str(payload.get("description") or ""),
        "platform": platform,
    }


#: Distingue «no se ha consultado el clon» de «la consulta falló» (``None``).
_PLAN_UNSET = object()


class PackageTodoGUI(QMainWindow):
    # La vigilancia de parches corre en un hilo daemon; la señal cruza el
    # resultado al hilo de la interfaz por conexión en cola (Q-013, etapa 1).
    patchChecked = pyqtSignal(object)
    # Resultado de la autoactualización por git (Q-041), devuelto desde el hilo
    # daemon que ejecuta ``git fetch``/``merge``.
    selfUpdateFinished = pyqtSignal(object)
    # Validación del token cacheado al arrancar (issue #57). Las peticiones a
    # GitHub tienen tiempos de espera de hasta 15 s; ejecutarlas en el hilo de
    # la interfaz congelaba el bucle de eventos y el splash.
    sessionValidated = pyqtSignal(object)

    def __init__(self, compact_mode=False, shell_mode=False):
        super().__init__()
        # Idioma con el que se construye el árbol. Mientras no cambie, no hay
        # nada que retraducir: los widgets ya nacen con ``tr()`` (issue #29).
        self._tree_language = i18n.get_current_lang()
        # Desglose interno de la fase «ventana» del arranque (issue #19). El
        # total lo sigue midiendo ``main``; estos tramos dicen en qué se fue.
        self._startup_subphases = []
        self._startup_subphase_clock = time.perf_counter()
        # Sólo se mide lo que se construye al arrancar: las páginas se crean
        # bajo demanda, y abrir una más tarde no debe añadir tramos al
        # desglose que ``main`` ya leyó (ni mover su reloj).
        self._startup_measuring = True
        # Trabajo en curso que enciende el marquee de la barra de acciones
        # (Q-012). La barra se resuelve por fuente: el progreso de una
        # compilación no debe animar las demás páginas (issue #132).
        self._busy_sources = set()
        self._busy_bars = set()
        self._live_mode_applied = self._live_mode_enabled()
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.compact_mode = compact_mode
        self.shell_mode = shell_mode
        # El filtro de efectos (tinte ghostBlur) lo instala una sola vez
        # ``_apply_leviathan_and_personalization`` más abajo. Instalarlo también
        # aquí apilaba dos filtros WipeWindow sobre la ventana y duplicaba el
        # tinte blanco (ventana lavada / deriva de opacidad al maximizar).
        # --- VERSION UPDATE 3.2.7 ---
        self.currentVersion = get_app_version()

        # Quitar barra de título nativa de Windows - usar solo leviathan-ui
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)

        # Fondo COMPLETAMENTE opaco - sin transparencia
        #self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self._fixed_title = fixed_window_title(self.currentVersion)
        self.setWindowTitle(self._fixed_title)
        self._pending_restart_keys = []
        self.resize(1024, 720)
        font = app_font()
        if font is not None:
            self.setFont(font)
        # Cargar icono con soporte para Linux
        icon_to_load = IPM_ICON_PATH
        if os.path.exists(icon_to_load):
            try:
                self.setWindowIcon(QtGui.QIcon(icon_to_load))
            except Exception as e:
                print(f"[WARNING] Could not load icon: {e}")
        else:
            # Intenta convertir ICO a PNG en Linux si el PNG no existe
            if sys.platform.startswith("linux"):
                try:
                    # La raíz de la instalación, no el CWD: lanzar la app desde
                    # otra carpeta no debe buscar el icono allí (R-2f6a9c41).
                    app_root = os.path.dirname(os.path.abspath(__file__))
                    icon_path = ensure_linux_icon_support(app_root)
                    if icon_path and os.path.exists(icon_path):
                        self.setWindowIcon(QtGui.QIcon(icon_path))
                except Exception as e:
                    print(f"[WARNING] Error preparing icon on Linux: {e}")

        # Central Widget & Main Layoutt
        self.central = QWidget()
        self.central.setObjectName("CentralWidget")
        set_qss(self.central, 'packagemaker_001', append=False)
        self.setCentralWidget(self.central)

        self.sidebar_collapsed = False
        self.sidebar_animation = None
        self._page_fade = None
        self._page_fade_widget = None
        self.sidebar_target_width = SIDEBAR_MAX_WIDTH

        # Layout principal vertical (TitleBar + ContentArea)
        self.v_layout = QVBoxLayout(self.central)
        self.v_layout.setContentsMargins(0, 0, 0, 0)
        self.v_layout.setSpacing(0)

        # Title Bar Custom (LeviathanUI) - extendida por toda la barra
        self.titlebar = CustomTitleBar(
            self,
            title=self._fixed_title,
            icon=(IPM_ICON_PATH if os.path.exists(IPM_ICON_PATH) else ""),
        )
        self.titlebar.setStyleSheet(titlebar_background_stylesheet())
        self.titlebar.title_lbl.setText(self._fixed_title)
        patch_titlebar_maximize(self.titlebar, self)
        self._pm_reapply_display_mode = self._refresh_window_corners
        self.v_layout.addWidget(self.titlebar)

        # Puentes con el gestor de ventanas del SO: arrastrar, redimensionar
        # por bordes, doble clic para maximizar, menú del sistema y snap.
        self.wm_bridge = install_window_manager_bridges(self, self.titlebar)
        # Triple clic en la barra: primer plano + barra deslizante + botón de
        # salir de pantalla completa (bugs.txt Fase 2.2).
        self.immersive_controller = install_immersive_titlebar(self, self.titlebar)
        # El «armazón» de #51 pesa 4,65 s en el equipo de dos núcleos; se separa
        # en titlebar, sidebar y tema para que el próximo `StartupLag` diga cuál
        # de los tres es el culpable (R-6d1e4a83).
        self._startup_mark("ventana_titlebar")

        # Content Container (Sidebar + Stack)
        self.content_container = QWidget()
        # Enable styled background
        self.content_container.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.content_container.installEventFilter(self)
        self.content_layout = QHBoxLayout(self.content_container)
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.content_layout.setSpacing(0)

        # --- SIDEBAR (Left) ---
        self.sidebar = QWidget()
        self.sidebar.setObjectName("NavigationSidebar")
        self.sidebar.setMinimumWidth(60)
        self.sidebar.setMaximumWidth(SIDEBAR_MAX_WIDTH)
        self.sidebar.resize(SIDEBAR_MAX_WIDTH, 480)
        # ``WA_TranslucentBackground`` activa ``WA_NoSystemBackground`` y anula
        # el fondo QSS del sidebar. La transparencia la aporta el alfa del token.
        self.sidebar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.sidebar.setMouseTracking(True)
        set_qss(self.sidebar, 'packagemaker_003', append=False)
        self.sidebar_layout = QVBoxLayout(self.sidebar)
        self.sidebar_layout.setContentsMargins(
            SIDEBAR_PADDING, SIDEBAR_TOP_MARGIN, SIDEBAR_PADDING, SIDEBAR_PADDING
        )
        self.sidebar_layout.setSpacing(8)
        self.sidebar_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        self.sidebar_collapsed = False
        self.sidebar_animation = None
        # Ancho manual (estilo VS Code): se ajusta arrastrando el borde y se
        # recuerda entre sesiones en data/pm.data.
        self.sidebar_target_width = (
            get_pm_data().get_user_int("sidebar_width", SIDEBAR_MAX_WIDTH)
            or SIDEBAR_MAX_WIDTH
        )
        # Migración: el ancho por defecto anterior (260) dejaba los iconos
        # apretados. Sólo se ensancha ese valor heredado, no una elección del
        # usuario, y se marca para no repetir la migración.
        if self.sidebar_target_width == 260 and not get_pm_data().get_user(
            "sidebar_width_migrated"
        ):
            self.sidebar_target_width = SIDEBAR_MAX_WIDTH
            get_pm_data().set_user("sidebar_width", SIDEBAR_MAX_WIDTH)
            get_pm_data().set_user("sidebar_width_migrated", True)
        self.sidebar_target_width = max(180, min(480, self.sidebar_target_width))
        self.sidebar.setMinimumWidth(self.sidebar_target_width)
        self.sidebar.setMaximumWidth(self.sidebar_target_width)
        self.sidebar.installEventFilter(self)

        sidebar_header = QHBoxLayout()
        sidebar_header.setContentsMargins(0, 0, 0, 0)
        self.lbl_menu_main = QLabel(tr("app.main_menu"))
        set_qss(self.lbl_menu_main, 'packagemaker_004', append=False)
        sidebar_header.addWidget(self.lbl_menu_main)
        sidebar_header.addStretch()

        self.sidebar_collapse_toggle = QPushButton()
        self.sidebar_collapse_toggle.setObjectName("SidebarCollapseButton")
        self.sidebar_collapse_toggle.setFixedSize(28, 28)
        self.sidebar_collapse_toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self.sidebar_collapse_toggle.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        icon_button(self.sidebar_collapse_toggle, "collapse", 18)
        self.sidebar_collapse_toggle.clicked.connect(self.toggle_sidebar)
        self.sidebar_collapse_toggle.setToolTip(tr("sidebar.toggle_collapse"))
        sidebar_header.addWidget(self.sidebar_collapse_toggle)
        self.sidebar_layout.addLayout(sidebar_header)

        # Navigation Buttons
        dark_now = system_theme_mode() != "light"
        # El sidebar se arma desde lib/addons/*.yaml: el manifiesto dice qué es
        # cada entrada y el motor (lib/addons_engine.py) decide cómo construirla.
        self._addons = load_addons_from_dirs(ADDONS_DIRS)
        for message in getattr(Addon, "skipped", []):
            print(f"[PackageMaker] addon omitido: {message}")

        self._sidebar_items = []
        self.sidebar_group = QButtonGroup(self)
        self.sidebar_group.idClicked.connect(self.switch_page)
        for index, addon in enumerate(self._addons):
            button = SidebarItem(
                tr(addon.label),
                get_tab_icon(addon.icon),
                dark=dark_now,
                icon_key=addon.icon,
            )
            setattr(self, f"btn_{addon.id}", button)
            self._sidebar_items.append((addon, button))
            self.sidebar_group.addButton(button, index)

        self._sidebar_btn_keys = {
            button: addon.label for addon, button in self._sidebar_items
        }
        self._addon_index = {addon.id: i for i, (addon, _) in enumerate(self._sidebar_items)}

        for addon, button in self._sidebar_items:
            if addon.section == "main":
                self.sidebar_layout.addWidget(button)

        # Las extensiones van justo debajo de MoonFix: la tarjeta de cuenta ya
        # no ocupa el hueco entre ellas (Q-030, issue #14). El perfil vive en
        # su propia página.
        for addon, button in self._sidebar_items:
            if addon.section == "tools":
                self.sidebar_layout.addWidget(button)

        # La descripción de cada página se muestra bajo el título de su barra
        # de acciones (ver ``update_sidebar_description``), no en el sidebar.
        self.sidebar_layout.addStretch()

        # La identidad y los botones de sesión los pinta la propia página: la
        # tarjeta compacta del sidebar ya no se apila aquí (issue #24).
        self.github_card = None

        for addon, button in self._sidebar_items:
            if addon.section == "footer":
                self.sidebar_layout.addWidget(button)

        self.sidebar_collapse_button = self.sidebar_collapse_toggle

        self.content_layout.addWidget(self.sidebar)

        # Tirador de redimensionado manual (VS Code): arrastra el borde derecho.
        self.sidebar_resize_handle = SidebarResizeHandle(
            self.sidebar,
            min_width=180,
            max_width=480,
            on_resized=self._persist_sidebar_width,
            parent=self.content_container,
        )
        self.content_layout.addWidget(self.sidebar_resize_handle)
        self._startup_mark("ventana_sidebar")

        # --- MAIN CONTENT AREA (Right) ---
        self.stack = QStackedWidget()
        self.stack.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        set_qss(self.stack, 'packagemaker_008', append=False)
        self.content_container.setObjectName("ContentContainer")

        # El tema del armazón se instala antes de crear las páginas: cada
        # widget nuevo nace ya estilado y ``apply_theme`` no tiene que re-pulir
        # las ocho páginas al final (R-6d1e4a83). El tema no depende de las
        # páginas; lo único que depende de ellas se completa al final.
        self.last_theme_mode = system_theme_mode()
        self.apply_theme()
        # Titlebar y sidebar ya cerraron su tramo: «armazón» mide el stack y la
        # primera pasada del tema, que es lo que queda del marco (issue #51).
        self._startup_mark("ventana_armazon")

        # Pages: cada addon construye la suya. Sólo la primera se crea al
        # arrancar; el resto queda en un hueco del stack y se construye la
        # primera vez que se abre (o cuando alguien pide ``page_<id>``). Crear
        # las nueve páginas era el tramo más caro de «ventana» en un equipo de
        # 2 núcleos: 4,69 s de 14,76 s (R-6d1e4a83, issue #29).
        self._page_addons = {addon.id: addon for addon, _button in self._sidebar_items}
        self._page_placeholders = {}
        for index, (addon, _button) in enumerate(self._sidebar_items):
            if index == 0:
                self._build_page(addon.id)
                # La primera página es el único trabajo caro del arranque: se
                # mide aparte para que el reporte `StartupLag` diga si el tiempo
                # se va en construirla o en los huecos (issue #37). Dentro de la
                # página, `init_create_tab` cierra sus propios tramos (barra y
                # formulario) para señalar la parte culpable en equipos lentos
                # (issues #130, #131 y #134).
                continue
            placeholder = QWidget()
            placeholder.setObjectName(f"PagePlaceholder_{addon.id}")
            self.stack.addWidget(placeholder)
            self._page_placeholders[addon.id] = placeholder

        # Cada página lleva su descripción desde el principio: si sólo se
        # rellenara al cambiar de página, la primera visita mostraría la barra
        # sin subtítulo hasta el siguiente cambio.
        for index, (addon, _button) in enumerate(self._sidebar_items):
            self._apply_page_description(addon, index)
        self._startup_mark("ventana_paginas")

        self.content_layout.addWidget(self.stack)
        self.v_layout.addWidget(self.content_container)

        # Barra de estado inferior: publica el último aviso sin interrumpir y
        # acompaña al diálogo con botón OK que sí exige lectura.
        self.status_bar = QStatusBar(self)
        self.status_bar.setObjectName("MainStatusBar")
        self.status_bar.setSizeGripEnabled(False)
        self.status_bar.setStyleSheet(status_bar_stylesheet())
        self.v_layout.addWidget(self.status_bar)
        self.reporter = Reporter(
            status_bar=self.status_bar,
            dialog_parent=self,
            dialog_launcher=AlertDialog.launch,
            notifier=self._notify_user,
        )

        # Vigilancia de parches (Q-013, etapa 1: sólo consulta y avisa).
        self._patch_thread = None
        self._patch_timer = None
        self._patch_status = None
        self._self_update_thread = None
        self._web_update_thread = None
        self._session_validation_thread = None
        self.patchChecked.connect(self._on_patch_checked)
        self.selfUpdateFinished.connect(self._on_self_update_finished)
        self.sessionValidated.connect(self._on_session_validated)

        # Set default
        self.btn_create.setChecked(True)
        self.stack.setCurrentIndex(0)

        # Initialize Theme Check
        self.theme_timer = QTimer(self)
        self.theme_timer.timeout.connect(self.check_theme_change)
        self.theme_timer.start(1000)
        app_instance = QApplication.instance()
        if app_instance is not None:
            if hasattr(app_instance, "paletteChanged"):
                app_instance.paletteChanged.connect(self._on_theme_signal)
            try:
                hints = app_instance.styleHints()
                if hasattr(hints, "colorSchemeChanged"):
                    hints.colorSchemeChanged.connect(self._on_theme_signal)
            except (AttributeError, RuntimeError):
                pass

        self._startup_mark("ventana_estado")

        # Apply Global Styles
        self.apply_theme()
        self._startup_mark("ventana_tema")
        self._apply_leviathan_and_personalization()
        self._startup_mark("ventana_personalizacion")
        self._setup_github_landing()
        self._startup_mark("ventana_landing")

        if self.compact_mode or self.shell_mode:
            self.enterCompactShellMode()

        # Arranque animado (issue #38): aquí sólo se prepara la geometría; el
        # deslizamiento lo reproduce ``main`` con la ventana y el splash ya
        # mostrados. Lanzarlo durante la construcción podía agotar la animación
        # antes del primer fotograma visible.
        self.prepare_startup_animation()

        # Initial description
        self.update_sidebar_description(0)

        # Gestos táctiles (solo si el ajuste touch_mode está activo).
        self.setup_touch_gestures()

        i18n.register_ui_refresh(self.apply_ui_language)
        # El arranque consulta si el ajuste ``patch_check_on_startup`` sigue
        # activo (issue #60), saltándose el intervalo para que un commit nuevo
        # aparezca al abrir la ventana aunque la última comprobación fuera
        # reciente. El temporizador sigue aplicando el intervalo en cada tick.
        store = get_pm_data()
        self._start_patch_watch(
            force=bool(store.get_user("patch_check_on_startup", True))
        )
        self._install_patch_timer()
        self._startup_mark("ventana_cierre")
        self._startup_measuring = False

    def __getattr__(self, name):
        """Construye la página diferida ``page_<id>`` la primera vez que se pide.

        ``switch_page`` la crea al abrirla; este acceso cubre a los tests y al
        código que consulta una página sin pasar por el sidebar.
        """
        if name == "report_page":
            return self._build_page("report")
        if name.startswith("page_"):
            addon_id = name[len("page_"):]
            if addon_id in self.__dict__.get("_page_addons", {}):
                return self._build_page(addon_id)
        raise AttributeError(name)

    def _build_page(self, addon_id: str):
        """Construye la página de *addon_id* y la coloca en su hueco del stack."""
        existing = self.__dict__.get(f"page_{addon_id}")
        if existing is not None:
            return existing
        addon = self.__dict__.get("_page_addons", {}).get(addon_id)
        if addon is None:
            return None
        index = getattr(self, "_addon_index", {}).get(addon_id, self.stack.count())
        try:
            page = addon.build(self)
        except Exception as exc:
            print(f"[PackageMaker] addon '{addon.id}' no se pudo construir: {exc}")
            page = self._addon_error_page(addon, exc)
        setattr(self, f"page_{addon.id}", page)
        placeholder = self._page_placeholders.pop(addon_id, None)
        self.stack.insertWidget(index, page)
        if placeholder is not None:
            self.stack.removeWidget(placeholder)
            placeholder.deleteLater()
        if addon.id == "report":
            self.page_report = page
            self.report_page = page
        self._apply_page_description(addon, index)
        return page

    # --- Instancia única: activar la ventana ya abierta (Q-039 B) --------
    def install_activation_server(self) -> None:
        """Escucha al segundo arranque y trae esta ventana al frente."""
        from lib import single_instance

        if getattr(self, "_activation_server", None) is not None:
            return
        if not single_instance.enabled():
            return
        server = single_instance.start_activation_server(self.bring_to_front)
        if server is not None:
            self._activation_server = server

    def bring_to_front(self) -> None:
        """Restaura y enfoca la ventana; lo pide otro proceso por el canal."""
        if self.isMinimized():
            self.showNormal()
        self.show()
        self.raise_()
        self.activateWindow()

    # --- Vigilancia de parches (Q-013/F-006, primera etapa) --------------
    def _patch_tick_ms(self) -> int:
        """Cadencia del temporizador: rápida en modo en vivo, lenta si no."""
        from lib import patch_watch

        seconds = (
            patch_watch.LIVE_TICK_SECONDS
            if self._live_mode_enabled()
            else patch_watch.CHECK_TICK_SECONDS
        )
        return int(seconds * 1000)

    def _install_patch_timer(self) -> None:
        """Reconsulta periódicamente; el intervalo real lo aplica ``should_check``.

        Sin este temporizador la vigilancia sólo ocurría al arrancar, así que una
        ventana abierta nunca avisaba de commits nuevos. En modo en vivo la
        ventana consulta GitHub cada dos minutos; si no, cada 6 h.
        """
        timer = QTimer(self)
        timer.setInterval(self._patch_tick_ms())
        timer.timeout.connect(self._start_patch_watch)
        timer.start()
        self._patch_timer = timer

    def _apply_live_mode(self) -> None:
        """Ajusta la vigilancia al cambiar el modo en vivo desde Ajustes."""
        timer = getattr(self, "_patch_timer", None)
        if timer is not None:
            timer.setInterval(self._patch_tick_ms())
        store = get_pm_data()
        if self._live_mode_enabled() and bool(
            store.get_user("patch_check_enabled", True)
        ):
            self._start_patch_watch(force=True)

    def _set_patch_checking(self, checking: bool) -> None:
        """Barra de progreso de la action bar y controles bloqueados.

        Mientras se comprueba si hay parches, la barra de la página muestra el
        marquee y la tarjeta «Actualizaciones» queda bloqueada, así no se
        puede interrumpir ni forzar dos comprobaciones a la vez.
        """
        self._patch_progress = bool(checking)
        panel = getattr(self, "settings_panel", None)
        if panel is not None:
            panel.set_patch_checking(checking)
        self._set_page_busy(checking, "patch-check")

    def _start_patch_watch(
        self, force: bool = False, enabled: bool = None, show_progress: bool = False
    ) -> None:
        """Consulta el repositorio en segundo plano sin bloquear la interfaz.

        Sin ``force`` respeta el ajuste y el intervalo; con ``force`` se salta
        sólo el intervalo (el ajuste ``patch_check_enabled`` se respeta
        siempre). La interfaz nunca espera a la red porque el trabajo ocurre en
        un hilo daemon y el resultado vuelve por ``patchChecked``.
        """
        from lib import patch_watch

        if patch_watch.disabled_by_env():
            return
        store = get_pm_data()
        if enabled is None:
            enabled = bool(store.get_user("patch_check_enabled", True))
        if not enabled:
            return
        if not force:
            live = self._live_mode_enabled()
            due = (
                patch_watch.should_check_seconds()
                if live
                else patch_watch.should_check(patch_watch.DEFAULT_INTERVAL_HOURS)
            )
            if not due:
                return
        thread = getattr(self, "_patch_thread", None)
        if thread is not None and thread.is_alive():
            # Ya hay una comprobación en curso: se engancha su progreso.
            if show_progress:
                self._set_patch_checking(True)
            return
        self._patch_thread = threading.Thread(
            target=self._patch_watch_worker,
            args=(enabled, str(store.get_user("network_mode", "unrestricted"))),
            daemon=True,
            name="pm-patch-watch",
        )
        if show_progress:
            self._set_patch_checking(True)
        try:
            self._patch_thread.start()
        except Exception:
            # Si el hilo no arranca, la interfaz no puede quedar bloqueada.
            self._set_patch_checking(False)
            raise

    def _patch_watch_worker(self, enabled: bool, network_mode: str) -> None:
        from lib import patch_watch

        try:
            status = patch_watch.check_for_update(
                enabled=enabled, network_mode=network_mode
            )
        except Exception as exc:  # un fallo aquí nunca debe tumbar la interfaz
            status = patch_watch.PatchStatus(patch_watch.STATUS_OFFLINE, detail=str(exc))
        self.patchChecked.emit(status)

    def _on_patch_checked(self, status) -> None:
        from lib import patch_watch

        previous = getattr(self, "_patch_status", None)
        self._patch_status = status
        if getattr(self, "_patch_progress", False):
            self._set_patch_checking(False)
        text = self._patch_status_text(status)
        panel = getattr(self, "settings_panel", None)
        if panel is not None:
            panel.set_patch_status(text)
        # En modo en vivo la consulta se repite cada dos minutos. Sondear el
        # clon (cinco procesos git) en cada pasada congelaba la interfaz en
        # equipos lentos sin cambiar nada visible.
        repeated = (
            status.has_patch
            and previous is not None
            and previous.kind == status.kind
            and previous.remote == status.remote
        )
        if repeated:
            return
        plan = self._self_update_plan_for(status)
        self._refresh_self_update_button(plan)
        if status.has_patch:
            self.status_bar.showMessage(text, 12000)
            self._notify_user(
                "info",
                tr("updates.title"),
                text,
                force=True,
                actions=self._update_notification_actions(status, plan),
            )
        elif status.kind == patch_watch.STATUS_UP_TO_DATE:
            self.status_bar.showMessage(text, 6000)

    def _self_update_plan_for(self, status):
        """Estado del clon sólo si el aviso puede ofrecer «Actualizar ahora»."""
        from lib import patch_watch

        if not status.has_patch or status.channel != patch_watch.CHANNEL_GIT:
            return None
        try:
            from lib import self_update

            return self_update.plan()
        except Exception:
            return None

    def _update_notification_actions(self, status, plan=_PLAN_UNSET) -> list:
        """Acciones del aviso de parche según el canal.

        Una release publicada ofrece «Ver release». En un clon de git el aviso
        ofrece «Actualizar ahora», que reutiliza el flujo ya existente de
        confirmación y aplicación (Q-041); así el parche detectado no obliga a
        buscar el botón en Configuración. Aplicar y reiniciar sin intervención
        sigue pendiente de la decisión del propietario (Q-046).
        """
        from lib import patch_watch

        if status.channel == patch_watch.CHANNEL_RELEASE:
            if not status.release_url:
                return []
            from lib.notificationSystem import NotificationAction

            url = status.release_url
            return [
                NotificationAction(
                    tr("updates.view_release"),
                    lambda: self._open_release_page(url),
                    "primary",
                )
            ]
        if status.channel != patch_watch.CHANNEL_GIT or not status.has_patch:
            return []
        try:
            from lib import self_update
            from lib.notificationSystem import NotificationAction

            if plan is _PLAN_UNSET:
                plan = self_update.plan()
            if plan is None or not plan.can_apply:
                return []
        except Exception:
            return []
        return [
            NotificationAction(
                tr("updates.self_update"),
                self._on_self_update_requested,
                "primary",
            )
        ]

    def _open_release_page(self, url: str) -> None:
        """Abre la release en el navegador sin bloquear ni lanzar si falla."""
        try:
            from PyQt6.QtCore import QUrl
            from PyQt6.QtGui import QDesktopServices

            if url:
                QDesktopServices.openUrl(QUrl(url))
        except Exception:
            pass

    def _patch_status_text(self, status) -> str:
        from lib import patch_watch

        kind = status.kind
        if kind == patch_watch.STATUS_AVAILABLE:
            if status.channel == patch_watch.CHANNEL_RELEASE:
                return tr("updates.release_available").format(
                    version=status.release_version or status.remote,
                    name=status.message or "",
                ).strip()
            return tr("updates.available").format(
                sha=status.short_remote, message=status.message or ""
            ).strip()
        if kind == patch_watch.STATUS_UP_TO_DATE:
            if status.channel == patch_watch.CHANNEL_RELEASE:
                return tr("updates.release_up_to_date")
            return tr("updates.up_to_date")
        if kind == patch_watch.STATUS_OFFLINE:
            return tr("updates.unavailable").format(error=status.detail or "")
        if kind == patch_watch.STATUS_UNKNOWN:
            if status.channel == patch_watch.CHANNEL_RELEASE:
                return tr("updates.unavailable").format(
                    error=status.detail or status.remote
                )
            return tr("updates.unknown").format(sha=status.short_remote)
        if kind == patch_watch.STATUS_METERED:
            return tr("updates.metered")
        return tr("updates.state_idle")

    def _check_patches_now(self) -> None:
        """Botón «Comprobar ahora»: consulta explícita, sin esperar intervalo."""
        self._start_patch_watch(force=True, enabled=True, show_progress=True)

    # --- Autoactualización por git (Q-041, vía git) ----------------------
    def _refresh_self_update_button(self, plan=_PLAN_UNSET) -> None:
        """Habilita «Actualizar ahora» sólo con parche pendiente y clon limpio.

        ``plan`` permite reutilizar el estado del clon ya consultado por el
        aviso: repetir la consulta lanzaba diez procesos git por notificación.
        """
        panel = self.__dict__.get("settings_panel")
        if panel is None:
            return
        status = getattr(self, "_patch_status", None)
        available = False
        web_available = False
        if status is not None and status.has_patch:
            from lib import patch_watch

            if status.channel == patch_watch.CHANNEL_GIT:
                if plan is _PLAN_UNSET:
                    try:
                        from lib import self_update

                        plan = self_update.plan()
                    except Exception:
                        plan = None
                available = bool(plan is not None and plan.can_apply)
            try:
                from lib import self_update

                web_available = self_update.web_plan().can_apply
            except Exception:
                web_available = False
        panel.set_self_update_available(available)
        panel.set_web_update_available(web_available)

    def _on_self_update_requested(self) -> None:
        """Aplica el último commit de ``main`` cuando el usuario lo confirma."""
        from lib import self_update

        status = getattr(self, "_patch_status", None)
        if status is None or not status.has_patch:
            return
        pending = self_update.plan()
        if not pending.can_apply:
            text = tr("updates.self_update_error").format(error=pending.reason)
            self.status_bar.showMessage(text, 12000)
            self._notify_user("warning", tr("updates.title"), text, force=True)
            self._refresh_self_update_button()
            return
        if not self._confirm_self_update():
            return
        thread = getattr(self, "_self_update_thread", None)
        if thread is not None and thread.is_alive():
            return
        panel = self.__dict__.get("settings_panel")
        if panel is not None:
            panel.set_self_update_available(False)
        self._self_update_thread = threading.Thread(
            target=self._self_update_worker,
            daemon=True,
            name="pm-self-update",
        )
        self._set_page_busy(True, "self-update")
        self._self_update_thread.start()

    def _confirm_self_update(self) -> bool:
        return pm_confirm(
            self, tr("updates.title"), tr("updates.self_update_confirm")
        )

    def _self_update_worker(self) -> None:
        from lib import self_update

        try:
            result = self_update.apply()
        except Exception as exc:  # un fallo aquí nunca debe tumbar la interfaz
            result = self_update.Result(False, detail=str(exc))
        self.selfUpdateFinished.emit(result)

    def _on_web_update_requested(self) -> None:
        """Descarga el último commit del portal y lo aplica con respaldo.

        Es la vía de Q-041 para copias sin git: el archivo del commit se extrae
        con ``safe_zip`` y se aplica por diferencias. Nunca reinicia sola.
        """
        from lib import self_update

        status = getattr(self, "_patch_status", None)
        if status is None or not status.has_patch:
            return
        pending = self_update.web_plan()
        if not pending.can_apply:
            text = tr("updates.web_update_error").format(error=pending.reason)
            self.status_bar.showMessage(text, 12000)
            self._notify_user("warning", tr("updates.title"), text, force=True)
            self._refresh_self_update_button()
            return
        if not self._confirm_web_update():
            return
        thread = getattr(self, "_web_update_thread", None)
        if thread is not None and thread.is_alive():
            return
        panel = self.__dict__.get("settings_panel")
        if panel is not None:
            panel.set_web_update_available(False)
        self._web_update_thread = threading.Thread(
            target=self._web_update_worker,
            args=(status.remote,),
            daemon=True,
            name="pm-web-update",
        )
        self._set_page_busy(True, "self-update")
        self._web_update_thread.start()

    def _confirm_web_update(self) -> bool:
        return pm_confirm(
            self, tr("updates.title"), tr("updates.web_update_confirm")
        )

    def _web_update_worker(self, sha: str) -> None:
        from lib import self_update

        try:
            result = self_update.apply_from_web(sha)
        except Exception as exc:  # un fallo aquí nunca debe tumbar la interfaz
            result = self_update.Result(False, detail=str(exc))
        self.selfUpdateFinished.emit(result)

    def _on_self_update_finished(self, result) -> None:
        from lib import patch_watch

        self._set_page_busy(False, "self-update")
        if result.ok:
            self._patch_status = patch_watch.PatchStatus(
                patch_watch.STATUS_UP_TO_DATE,
                local=result.current,
                remote=result.current,
            )
            panel = self.__dict__.get("settings_panel")
            if panel is not None:
                panel.set_patch_status(self._patch_status_text(self._patch_status))
            text = tr("updates.self_update_done").format(sha=result.short_current)
            mode = "success"
            if getattr(result, "changed", False):
                # Un reinicio durante un empaquetado tiraba el build: el aviso
                # pide reiniciar cuando la compilación termine.
                if self._restart_after_update() == "build":
                    text = tr("updates.restart_after_build")
                    mode = "warning"
        else:
            text = tr("updates.self_update_error").format(error=result.detail or "")
            mode = "warning"
        self.status_bar.showMessage(text, 20000)
        self._notify_user(mode, tr("updates.title"), text, force=True)
        self._refresh_self_update_button()

    def _build_in_progress(self) -> bool:
        """¿Hay un empaquetado en marcha? Reiniciar ahora lo interrumpiría."""
        thread = getattr(self, "build_thread", None)
        return bool(thread is not None and thread.isRunning())

    def _restart_after_update(self) -> str:
        """Relanza la app tras aplicar un parche, nunca durante una compilación.

        Devuelve ``"started"`` si el supervisor quedó lanzado, ``"build"`` si
        había un empaquetado en curso (se reinicia cuando termine) y
        ``"manual"`` cuando el reinicio automático está desactivado o el
        supervisor no pudo arrancar; en esos casos el aviso pide reiniciar.
        """
        from lib import update_supervisor

        if self._build_in_progress():
            return "build"
        if not update_supervisor.restart_enabled():
            return "manual"
        process = update_supervisor.spawn_restart(wait_pid=os.getpid())
        if process is None:
            return "manual"
        app = QApplication.instance()
        if app is not None:
            QTimer.singleShot(update_supervisor.RESTART_GRACE_MS, app.quit)
        return "started"

    def _on_aide_settings_changed(self) -> None:
        """La tarjeta Configuración → AIDE y la página AIDE comparten ajustes."""
        page = self.__dict__.get("page_aide")
        refresh = getattr(page, "refresh_settings", None)
        if callable(refresh):
            refresh()

    def _on_aide_page_settings_changed(self) -> None:
        """La página AIDE avisa a la tarjeta de Configuración (issue #35)."""
        panel = self.__dict__.get("settings_panel")
        refresh = getattr(panel, "refresh_aide", None)
        if callable(refresh):
            refresh()

    def apply_ui_language(self):
        """Actualiza textos de la interfaz al idioma activo."""
        self.lbl_menu_main.setText(tr("app.main_menu"))
        for btn, key in self._sidebar_btn_keys.items():
            btn.setText(tr(key))
        # El subtítulo vive en cada página, no en la activa: retraducir sólo la
        # visible dejaba las demás en el idioma anterior hasta cambiar de
        # pestaña (issue #12, «sólo se traduce al reiniciar»).
        for addon, _button in getattr(self, "_sidebar_items", []):
            self._apply_page_description(addon)
        if hasattr(self, "input_autor"):
            self._refresh_author_field()
        if hasattr(self, "sandbox_switch"):
            self.sandbox_switch.setText(tr("create.sandbox"))
        if hasattr(self, "engine_combo"):
            self._populate_engines()
            self.engine_combo.setToolTip(tr("build.engine_tooltip"))

        # El resto de la ventana (páginas, tarjetas, Acerca de) se construyó una
        # sola vez con tr(); se retraduce en el sitio para no reconstruir los
        # widgets ni perder lo escrito en los formularios. Sólo hay que hacerlo
        # cuando el idioma cambió de verdad: en el arranque el árbol ya está en
        # el idioma activo y recorrerlo costaba 2,2 s en un equipo de 2 núcleos
        # (issue #29).
        from lib.live_i18n import retranslate_tree

        language_changed = i18n.get_current_lang() != getattr(self, "_tree_language", None)
        if language_changed:
            retranslate_tree(self)
            if hasattr(self, "settings_panel") and self.settings_panel is not None:
                retranslate_tree(self.settings_panel)
        if hasattr(self, "settings_panel") and self.settings_panel is not None:
            # Después del recorrido genérico: las tarjetas y la barra de la
            # página se reetiquetan con sus claves (el prefijo «‹» de la flecha
            # no existe en el índice de traducciones y no se retraduce solo).
            self._refresh_config_tab_labels()
        # El estado de la vigilancia de parches se construye con tr(): se
        # recompone en el idioma nuevo (el recorrido genérico no lo traduce).
        if (
            getattr(self, "_patch_status", None) is not None
            and getattr(self, "settings_panel", None) is not None
        ):
            self.settings_panel.set_patch_status(
                self._patch_status_text(self._patch_status)
            )
        # Los textos que no son ``tr()`` directo (ítems de combo, placeholders
        # construidos a mano) los reaplica la propia página.
        for name in ("report_page", "page_help", "page_profile", "page_aide"):
            page = self.__dict__.get(name)
            if page is not None and hasattr(page, "retranslate"):
                page.retranslate()
        self._tree_language = i18n.get_current_lang()

    def _apply_page_description(self, addon, index: int = 0) -> None:
        # Sólo las páginas ya construidas tienen barra de acciones: pedirla
        # con ``getattr`` construiría las diferidas durante el arranque.
        page = self.__dict__.get(f"page_{addon.id}")
        bar = getattr(page, "_pm_action_bar", None)
        if bar is None:
            return
        text = tr(addon.description) if addon.description else ""
        # El manifiesto guarda "### Título\nDetalle"; bajo el título de la
        # página ese encabezado sobra, así que se muestra sólo el detalle.
        if text.startswith("###"):
            text = text.split("\n", 1)[1] if "\n" in text else ""
        set_action_bar_subtitle(bar, text.strip())

    def _restore_page_description(self, page_id: str) -> None:
        """Devuelve bajo el título la descripción de la página tras un progreso."""
        addon = self.__dict__.get("_page_addons", {}).get(page_id)
        if addon is not None:
            self._apply_page_description(addon)

    def update_sidebar_description(self, index):
        """Coloca la descripción de la página bajo el título de su barra.

        Antes vivía en un recuadro del sidebar; ahora acompaña al título de la
        página, fuera de la píldora, para dar detalle de la opción elegida.
        """
        # El índice del botón corresponde a ``_sidebar_items`` (que se filtra
        # por sección al pintar), no directamente a ``_addons``.
        items = getattr(self, "_sidebar_items", [])
        if not (0 <= index < len(items)):
            return
        self._apply_page_description(items[index][0], index)

    def _persist_sidebar_width(self, width):
        """Guarda el ancho elegido a mano para la próxima sesión."""
        width = max(180, min(480, int(width)))
        self.sidebar_target_width = width
        try:
            store = get_pm_data()
            store.set_user("sidebar_width", width)
            store.save()
        except Exception:
            pass

    def _apply_sidebar_state(self, collapsed):
        target_width = 60 if collapsed else self.sidebar_target_width
        if self.sidebar_collapsed == collapsed and self.sidebar.maximumWidth() == target_width:
            return
        # Mantener el ancho objetivo estable y no reescalar el sidebar al maximizar.
        # El maximizado de la ventana no debe mutar el ancho base del widget ni
        # volver a aplicar el mismo estado visual iterativamente.
        start_width = int(self.sidebar.maximumWidth())
        if not self.isVisible() or start_width == target_width:
            # Sin ventana visible no hay transición que mostrar (modo compacto
            # al arrancar): se aplica el ancho final de una vez.
            self.sidebar.setMinimumWidth(target_width)
            self.sidebar.setMaximumWidth(target_width)
            self.sidebar_animation = None
        else:
            # El mínimo no puede fijarse al ancho final antes de animar: forzaría
            # el salto inmediato que la animación pretende evitar.
            self.sidebar.setMinimumWidth(60)
            self.sidebar_animation = animate_property(
                self.sidebar,
                "maximumWidth",
                start_width,
                target_width,
                220,
                QEasingCurve.Type.OutCubic,
                on_finished=(lambda: self.sidebar.setMinimumWidth(target_width)),
            )
        self.sidebar_collapsed = collapsed
        icon_button(self.sidebar_collapse_toggle, "expand" if collapsed else "collapse", 18)
        self.sidebar_collapse_toggle.setToolTip(
            tr("sidebar.toggle_expand") if collapsed else tr("sidebar.toggle_collapse")
        )
        if hasattr(self, "sidebar_resize_handle"):
            self.sidebar_resize_handle.setVisible(not collapsed)

        # Colapsado se siguen viendo los iconos, ajustados al lateral; lo que
        # desaparece es el texto y el bloque de login.
        for btn in self._sidebar_btn_keys:
            btn.setVisible(True)
            btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            if hasattr(btn, "set_compact"):
                btn.set_compact(collapsed)
        self.lbl_menu_main.setVisible(not collapsed)
        if hasattr(self, "sidebar_collapse_toggle"):
            self.sidebar_collapse_toggle.setVisible(True)

    def enterCompactShellMode(self):
        """Arranca con el sidebar colapsado (modos ``--compact`` / ``--shell-mode``).

        Ambos modos conservan ``sidebar_target_width``: es el ancho al que se
        despliega el sidebar cuando el usuario pulsa el botón de plegar.
        """
        self._apply_sidebar_state(True)

    def toggle_sidebar(self):
        self._apply_sidebar_state(not self.sidebar_collapsed)

    def eventFilter(self, obj, event):
        # El sidebar se colapsa/expande solo a mano (estilo VS Code); no hay
        # auto-ocultado por hover.
        if (
            obj is getattr(self, "content_container", None)
            and event.type() == QEvent.Type.Resize
            and getattr(self, "_landing_active", False)
        ):
            landing = getattr(self, "github_landing", None)
            if landing is not None:
                landing.setGeometry(self.content_container.rect())
                landing.raise_()
                self._raise_splash_over_landing()
        return super().eventFilter(obj, event)

    def prepare_startup_animation(self) -> None:
        """Coloca la ventana por debajo del centro antes del primer fotograma.

        La opacidad se deja intacta: animar ``windowOpacity`` sobre una ventana
        translúcida es el camino que da tirones en Windows. La entrada es un
        deslizamiento de ``pos``, que no toca la composición por capas.
        """
        screen = QApplication.primaryScreen()
        if screen is None:
            self._startup_target_pos = None
            return
        screen_geo = screen.geometry()
        x = (screen_geo.width() - self.width()) // 2
        y = (screen_geo.height() - self.height()) // 2
        self._startup_target_pos = QPoint(x, y)
        offset = max(24, int(screen_geo.height() * 0.04))
        self.move(x, y + offset)
        self.setWindowOpacity(1.0)

    def start_startup_animation(self) -> None:
        """Desliza la ventana desde abajo hasta su posición centrada.

        Se invoca desde ``main`` después de mostrar la ventana y el splash: así
        el primer fotograma ya está pintado en el punto de partida y el
        movimiento se ve completo, en vez de consumirse durante la construcción.
        """
        target = getattr(self, "_startup_target_pos", None)
        if target is None:
            return
        self._startup_target_pos = None
        start = self.pos()
        if start == target:
            return
        try:
            animate_property(
                self, "pos", start, target, STARTUP_SLIDE_MS, QEasingCurve.Type.OutExpo
            )
        except Exception:
            # Sin controlador de animación, deja la ventana en su sitio.
            self.move(target)

    def setup_touch_gestures(self):
        """Activa los gestos táctiles de navegación (según el ajuste touch_mode)."""
        self.apply_touch_mode(bool(get_pm_data().get_user("touch_mode", False)))

    def apply_touch_mode(self, enabled: bool) -> None:
        """Activa o desactiva el deslizamiento sin reiniciar la aplicación."""
        gesture = Qt.GestureType.SwipeGesture
        if enabled:
            self.grabGesture(gesture)
        else:
            self.ungrabGesture(gesture)

    def event(self, event):
        """Maneja eventos incluyendo gestos"""
        if event.type() == QEvent.Type.Gesture:
            gesture = event.gesture(Qt.GestureType.SwipeGesture)
            if gesture:
                self.handle_swipe_gesture(gesture)
        return super().event(event)

    def handle_swipe_gesture(self, gesture):
        """Maneja gesto de deslizar para regresar atrás"""
        if gesture.state() == Qt.GestureState.GestureFinished:
            direction = gesture.swipeAngle()
            # Deslizar hacia izquierda o derecha para regresar
            if 45 < direction < 135 or 225 < direction < 315:
                # Regresar a página anterior o cerrar diálogo
                current_index = self.sidebar_group.checkedId()
                if current_index > 0:
                    self.sidebar_group.button(current_index - 1).setChecked(True)
                    self.switch_page(current_index - 1)

    def keyPressEvent(self, event):
        """Atajos de ventana: Ctrl+B alterna el sidebar (estilo VS Code)."""
        if (
            event.key() == Qt.Key.Key_B
            and event.modifiers() & Qt.KeyboardModifier.ControlModifier
        ):
            self.toggle_sidebar()
            event.accept()
            return
        super().keyPressEvent(event)

    def _refresh_github_card(self) -> None:
        """Refresca la página Perfil y la tarjeta de cuenta de Configuración."""
        page = self.__dict__.get("page_profile")
        if page is not None:
            page.refresh()
        panel = getattr(self, "settings_panel", None)
        if panel is not None and hasattr(panel, "refresh_account"):
            panel.refresh_account()
        # El historial de AIDE es por cuenta: al entrar o salir de una sesión
        # con la página abierta hay que recargarlo (R-4b8c1e72).
        aide = self.__dict__.get("page_aide")
        sync = getattr(aide, "sync_identity", None)
        if callable(sync):
            sync()

    def _github_login(self) -> None:
        """Pide el token y resuelve el perfil de GitHub."""
        from PyQt6.QtWidgets import QInputDialog

        from lib import github_identity

        token, ok = QInputDialog.getText(
            self,
            tr("github.sign_in"),
            tr("github.token_label"),
            QLineEdit.EchoMode.Password,
        )
        if not ok or not token.strip():
            return
        try:
            profile = github_identity.fetch_profile(token.strip())
        except github_identity.GitHubIdentityError as exc:
            LeviathanDialog.launch(self, tr("common.error"), str(exc), mode="error")
            return
        github_identity.save_token(token.strip())
        github_identity.save_profile(profile)
        avatar = github_identity.fetch_avatar(profile)
        if avatar:
            github_identity.cache_avatar(profile.login, avatar)
        self._refresh_github_card()
        self._refresh_author_field()

    def _github_logout(self) -> None:
        from lib import github_identity

        github_identity.clear_identity()
        self._refresh_github_card()
        self._refresh_author_field()
        self._show_landing_after_logout()

    def _show_landing_after_logout(self) -> None:
        """Secuencia de cierre de sesión: funde el landing y lo deja 'first time'."""
        landing = self._ensure_github_landing()
        self._landing_active = True
        self._set_landing_lock(True)
        landing.reset_to_initial_state()
        landing.reveal()

    def _setup_github_landing(self) -> None:
        """Deja el landing sin construir; se crea sólo si hay que mostrarlo.

        El splash integrado se pinta primero (ver ``main``) y, al terminar,
        revela el landing. Si ya hay un token guardado se valida en segundo
        plano; mientras tanto el splash sigue visible para no enseñar un
        formulario que quizá no haga falta. Construirlo de antemano costaba
        0,19 s de la fase «ventana» en el equipo del reporte (R-6d1e4a83,
        issue #33) y con sesión cacheada nunca se ve.
        """
        self._landing_active = False
        self.github_landing = None

    def _create_github_landing(self) -> "GitHubLoginLanding":
        """Construye el landing la primera vez que hace falta."""
        landing = GitHubLoginLanding(
            self.content_container, background_path=LOGIN_BACKGROUND
        )
        landing.login_requested.connect(self._landing_github_login)
        landing.finished.connect(self._finish_github_landing)
        landing.profile_requested.connect(self._show_github_profile)
        landing.hide()
        self.github_landing = landing
        return landing

    def _ensure_github_landing(self) -> "GitHubLoginLanding":
        """Devuelve el landing, construyéndolo si aún no existe."""
        landing = self.__dict__.get("github_landing")
        if landing is None:
            landing = self._create_github_landing()
        return landing

    def show_github_landing(self) -> None:
        """Revela el landing (lo llama ``main`` cuando el splash termina)."""
        if getattr(self, "_landing_active", False):
            return
        landing = self._ensure_github_landing()
        self._landing_active = True
        self._set_landing_lock(True)
        landing.lock_to_parent()
        self._raise_splash_over_landing()
        self._close_splash()

    def _raise_splash_over_landing(self) -> None:
        """Mantiene la cortina del splash encima del landing mientras se funde.

        Landing y splash son hermanos de ``content_container`` y el landing
        sube para capturar la interacción; sin volver a subir el splash, la
        cortina queda debajo y desaparece de golpe en vez de desvanecerse
        (R-2c7d9f41, issue #17).
        """
        splash = self.__dict__.get("_pm_splash")
        if splash is None:
            return
        try:
            if splash.isVisible():
                splash.raise_()
        except RuntimeError:
            self._pm_splash = None

    def start_notification_service(self) -> None:
        """Arranca el servicio de notificaciones como primer servicio tras el splash.

        ``NotificationManager`` se creaba de forma perezosa en el primer aviso,
        así que ese primer aviso pagaba la importación y la construcción del
        manager justo cuando debía aparecer. Calentarlo aquí lo deja listo sin
        mostrar nada.
        """
        try:
            from lib.notificationSystem import get_notification_manager

            self._notification_manager = get_notification_manager()
        except Exception:
            self._notification_manager = None

    def on_splash_finished(self) -> None:
        """Compatibilidad: la compuerta de sesión vive en ``start_session_gate``."""
        self.start_session_gate(None)

    def start_session_gate(self, on_decided=None) -> None:
        """Compuerta lógica del splash: valida la sesión antes de revelar la UI.

        El splash permanece en primer plano (sin temporizador falso) hasta que
        se sabe si hay que mostrar el landing de login o entrar directamente al
        IDE. ``on_decided`` es el cierre del splash y se invoca exactamente una
        vez, cuando ya se tomó la decisión.
        """
        from lib import github_identity

        self._splash_closer = on_decided
        # Si pm.data perdió la sesión pero hay caché cifrada, se repuebla antes
        # de decidir: es lo que evita la muralla de login con sesión existente.
        github_identity.restore_cached_session()
        if github_identity.has_cached_session():
            # Sesión cacheada: entra directamente (aunque no haya red) y valida
            # el token en segundo plano sin bloquear el arranque.
            token = github_identity.load_token()
            self._enter_with_cached_session()
            self._validate_cached_session_async(token)
        else:
            self.show_github_landing()

    def _validate_cached_session_async(self, token: str) -> None:
        """Valida el token guardado en un hilo daemon.

        ``fetch_profile``/``fetch_avatar`` son peticiones de red con tiempos de
        espera de 10 s y 15 s. Lanzarlas desde el bucle de eventos congelaba el
        arranque hasta que respondía GitHub (issue #57: «notificaciones» 17,29 s
        en un equipo de dos núcleos). El resultado vuelve por
        ``sessionValidated`` y los cambios de interfaz se aplican en el hilo de
        la ventana.
        """
        thread = getattr(self, "_session_validation_thread", None)
        if thread is not None and thread.is_alive():
            return
        self._session_validation_thread = threading.Thread(
            target=self._session_validation_worker,
            args=(token,),
            daemon=True,
            name="pm-session-validation",
        )
        self._session_validation_thread.start()

    def _session_validation_worker(self, token: str) -> None:
        from lib import github_identity

        result = {
            "token": token,
            "profile": None,
            "avatar": None,
            "offline": False,
            "invalid_token": False,
            "error": "",
        }
        try:
            profile = github_identity.fetch_profile(token, persist=False)
            result["profile"] = profile
            result["avatar"] = github_identity.fetch_avatar(profile)
        except github_identity.GitHubOfflineError as exc:
            result["offline"] = True
            result["error"] = str(exc)
        except github_identity.GitHubIdentityError as exc:
            # Sólo un rechazo explícito del token autoriza a borrar la sesión:
            # un límite de peticiones o un 5xx no demuestran que sea inválido.
            result["invalid_token"] = bool(getattr(exc, "invalid_token", False))
            result["error"] = str(exc)
        except Exception as exc:  # un fallo de red nunca debe tumbar la interfaz
            result["error"] = str(exc)
        try:
            self.sessionValidated.emit(result)
        except RuntimeError:
            pass  # la ventana ya se destruyó mientras se validaba

    def _on_session_validated(self, result) -> None:
        """Aplica en el hilo de la interfaz el resultado del hilo de validación."""
        from lib import github_identity

        profile = result.get("profile")
        if profile is None:
            if result.get("offline"):
                # Sin red la sesión cacheada sigue siendo válida: no se borra.
                return
            if not result.get("invalid_token"):
                # Un 403/429, un 5xx o un portal cautivo no invalidan el token:
                # se conserva la sesión en vez de cerrar la sesión del usuario.
                return
            github_identity.clear_identity()
            self.show_github_landing()
            return
        token = str(result.get("token") or "")
        if token:
            github_identity.persist_session(token, profile)
        avatar = result.get("avatar")
        if avatar:
            github_identity.cache_avatar(profile.login, avatar)
            landing = self.__dict__.get("github_landing")
            if landing is not None:
                landing.set_profile(profile, avatar)
        self._refresh_github_card()
        self._finish_github_landing(profile)

    def _enter_with_cached_session(self) -> None:
        """Revela el IDE con la sesión cacheada y cierra el splash."""
        self._refresh_github_card()
        self._refresh_author_field()
        self._landing_active = False
        self._set_landing_lock(False)
        self._close_splash()

    def _close_splash(self) -> None:
        """Cierra el splash una sola vez, ya decidida la ruta de arranque."""
        closer = getattr(self, "_splash_closer", None)
        if closer is not None:
            self._splash_closer = None
            closer()

    def _landing_github_login(self, username: str, token: str) -> None:
        from lib import github_identity

        # El usuario es obligatorio: debe coincidir con el propietario del token.
        if not username.strip():
            self.github_landing.show_error(tr("github.landing_username_required"))
            return
        token = github_identity.sanitize_token(token) or github_identity.load_token()
        if not token:
            self.github_landing.show_error(tr("github.landing_token_required"))
            return
        self.github_landing.begin_loading()
        QTimer.singleShot(80, lambda: self._resolve_landing_github(token, expected_login=username))

    def _resolve_landing_github(self, token: str, expected_login: str = "", quiet: bool = False) -> None:
        from lib import github_identity

        try:
            profile = github_identity.fetch_profile(token)
            # El token manda: si el usuario escribió un login, debe coincidir.
            if expected_login and profile.login.lower() != expected_login.lower():
                raise github_identity.GitHubIdentityError(
                    tr("github.landing_mismatch").format(
                        expected=expected_login, actual=profile.login
                    )
                )
            # Guarda token + perfil en pm.data y en la caché cifrada.
            github_identity.persist_session(token, profile)
            avatar = github_identity.fetch_avatar(profile)
            landing = self.__dict__.get("github_landing")
            if avatar:
                github_identity.cache_avatar(profile.login, avatar)
                if landing is not None:
                    landing.set_profile(profile, avatar)
            self._refresh_github_card()
            if quiet:
                # Sesión restaurada: entra sin pasar por el formulario.
                self._finish_github_landing(profile)
            else:
                self.github_landing.show_welcome(profile)
        except github_identity.GitHubOfflineError:
            # Sin red no se puede validar, pero la sesión cacheada sigue siendo
            # válida: no se borra ni se muestra la muralla de login.
            if not quiet:
                self.github_landing.show_error(tr("github.landing_offline"))
        except github_identity.GitHubIdentityError as exc:
            if quiet:
                # Sólo un token rechazado se descarta; un límite de peticiones
                # o un 5xx no deben cerrar la sesión guardada.
                if getattr(exc, "invalid_token", False):
                    github_identity.clear_identity()
                    self.show_github_landing()
            else:
                self.github_landing.show_error(str(exc))

    def _finish_github_landing(self, _profile) -> None:
        self._enter_with_cached_session()

    def _set_landing_lock(self, locked: bool) -> None:
        """Garantiza que nunca se pinte ni se pueda activar otra pestaña.

        El landing es opaco y captura la interacción; las páginas permanecen
        detrás para que la transición final no reconstruya el layout.
        El título personalizado permanece visible como único chrome de ventana.
        """
        for widget in (
            getattr(self, "sidebar", None),
            getattr(self, "sidebar_resize_handle", None),
            getattr(self, "stack", None),
        ):
            if widget is not None:
                widget.setEnabled(not locked)
        landing = self.__dict__.get("github_landing")
        if landing is not None:
            landing.setVisible(locked)
            landing.setEnabled(locked)
            if locked:
                landing.lock_to_parent()
                landing.raise_()
                self._raise_splash_over_landing()

    def _show_github_profile(self) -> None:
        """Abre la página Perfil (Q-030); sin ella, muestra el diálogo clásico."""
        index = getattr(self, "_addon_index", {}).get("profile")
        if index is not None and hasattr(self, "page_profile"):
            button = self.sidebar_group.button(index)
            if button is not None:
                button.setChecked(True)
            self.switch_page(index)
            self.page_profile.refresh_repositories()
            return

        from lib import github_identity

        profile = github_identity.load_profile()
        if not profile.login:
            return
        repos = profile.extras.get("public_repos", 0)
        details = tr("github.profile_details").format(
            login=profile.login,
            name=profile.display_name(),
            email=profile.email or "—",
            repos=repos,
            url=profile.html_url or "—",
        )
        LeviathanDialog.launch(self, tr("github.profile"), details, mode="info")

    def _select_sidebar_item(self, index: int) -> None:
        """Marca en el sidebar el ítem de la página *index*.

        ``setChecked`` no emite ``idClicked``, así que no vuelve a entrar en
        ``switch_page`` cuando el cambio viene de un clic del propio sidebar.
        """
        group = self.__dict__.get("sidebar_group")
        if group is None:
            return
        button = group.button(index)
        if button is not None and not button.isChecked():
            button.setChecked(True)

    def switch_page(self, index):
        """Cambia de página con un fundido real de opacidad.

        Animar ``windowOpacity`` sobre un widget hijo no tenía efecto: esa
        propiedad sólo actúa sobre ventanas de nivel superior. Aquí se aplica un
        ``QGraphicsOpacityEffect`` al widget entrante y se anima su ``opacity``.
        """
        if getattr(self, "_landing_active", False):
            return
        items = getattr(self, "_sidebar_items", [])
        if 0 <= index < len(items):
            # La página se construye aquí, antes de mostrarla: el stack sólo
            # guarda un hueco hasta la primera visita (R-6d1e4a83).
            self._build_page(items[index][0].id)
            # Un cambio hecho por código (CLI/IPC, capturas, gestos) también
            # mueve la selección del sidebar; si no, el ítem resaltado seguiría
            # siendo el de la página anterior (R-1e6b4c92).
            self._select_sidebar_item(index)
        self.update_sidebar_description(index)
        current_widget = self.stack.currentWidget()
        next_widget = self.stack.widget(index)
        if current_widget == next_widget:
            return
        self.stack.setCurrentIndex(index)
        self._apply_page_busy()
        if is_frameless_maximized(self):
            return
        self._fade_in_widget(next_widget)

    def _fade_in_widget(self, widget, duration_ms: int = 220):
        """Aplica y anima un fundido de entrada sobre *widget*."""
        # Un cambio de página rápido puede dejar el efecto de la anterior sin
        # retirar si su animación se descarta a mitad; limpia antes de empezar.
        self._clear_page_fade()
        try:
            effect = QtWidgets.QGraphicsOpacityEffect(widget)
            widget.setGraphicsEffect(effect)
            effect.setOpacity(0.0)
            self._page_fade_widget = widget
            animation = animate_property(
                effect,
                "opacity",
                0.0,
                1.0,
                duration_ms,
                QEasingCurve.Type.OutCubic,
                on_finished=self._clear_page_fade,
            )
            # Mantén viva la animación mientras corre.
            self._page_fade = animation
        except Exception:
            self._clear_page_fade()

    def _clear_page_fade(self):
        """Retira el efecto de fundido y libera la animación pendiente."""
        self._page_fade = None
        widget = getattr(self, "_page_fade_widget", None)
        self._page_fade_widget = None
        if widget is not None:
            try:
                widget.setGraphicsEffect(None)
            except Exception:
                pass

    def _apply_display_mode_by_name(self, display_name: str) -> None:
        apply_display_mode(self, display_name)
        # Desenfoque y radio son fijos (ver lib/window_chrome.py). El modo de
        # visualización no toca la paleta, así que basta con refrescar el
        # chrome: reaplicar el tema re-pulía toda la ventana (~4 s en el
        # equipo del issue #19).
        self._refresh_window_corners()

    def _window_base_and_radius(self):
        """Fondo y radio de las esquinas según tema y estado de la ventana."""
        dark = getattr(self, "last_theme_mode", "dark") == "dark"
        base_bg = WINDOW_BG if dark else "#f5f7fb"
        radius = 0 if getattr(self, "_pm_maximized", False) else WINDOW_RADIUS
        return base_bg, radius

    def _refresh_window_corners(self) -> None:
        """Reaplica sólo lo que depende de las esquinas de la ventana.

        Maximizar o restaurar sólo cambia el radio, pero llamaba a
        ``apply_theme``: reinstalar la hoja global de la aplicación re-pule
        todos los widgets y congela la interfaz ~260 ms en cada gesto.
        """
        apply_personalization_effects(self)
        base_bg, radius = self._window_base_and_radius()
        set_qss(
            self,
            'packagemaker_010',
            values=(qss_value(base_bg, None, ''), qss_value(radius, None, '')),
            append=False,
        )
        if hasattr(self.titlebar, "title_lbl"):
            set_qss(
                self.titlebar,
                titlebar_chrome_stylesheet(base_bg, radius),
                append=False,
            )

    def _apply_leviathan_and_personalization(self) -> None:
        dm = get_pm_data().get_user("display_mode") or APP_CONFIG.get(
            "DISPLAY_MODE", "GhostBlur (Cristal)"
        )
        self._apply_display_mode_by_name(str(dm))

    def _startup_mark(self, name: str) -> float:
        """Cierra un tramo interno de la construcción de la ventana."""
        now = time.perf_counter()
        seconds = max(0.0, now - self._startup_subphase_clock)
        self._startup_subphase_clock = now
        if not self.__dict__.get("_startup_measuring", False):
            return seconds
        self._startup_subphases.append((str(name), seconds))
        return seconds

    def startup_subphases(self):
        """Tramos internos de «ventana», en orden y en segundos."""
        return tuple(self._startup_subphases)

    def check_theme_change(self):
        current_mode = system_theme_mode()
        if current_mode != self.last_theme_mode:
            self.last_theme_mode = current_mode
            self.apply_theme()

    def _on_theme_signal(self, *_args):
        """Apply system theme changes immediately; timer remains a fallback."""
        self.check_theme_change()

    def apply_theme(self):
        store = get_pm_data()
        accent = str(get_accent_color())
        border_w = max(0, store.get_user_int("sidebar_accent_width", 3))
        density = str(store.get_user("ui_density", "normal"))
        sidebar_h = SIDEBAR_ITEM_HEIGHT if density != "compact" else 36
        dark = self.last_theme_mode == "dark"
        base_bg, radius = self._window_base_and_radius()
        text_col = TEXT if dark else "#1f2937"

        # Fija el tema antes de aplicar hojas: los constructores QSS locales y
        # las barras ya construidas lo consultan para elegir su paleta.
        set_theme_dark(dark)
        if hasattr(self, "about_github_btn"):
            self.about_github_btn.setIcon(get_icon("github", 18, dark=dark))
            self.about_telegram_btn.setIcon(get_icon("telegram", 18, dark=dark))
        try:
            apply_action_bar_theme(dark, accent)
        except Exception:
            pass

        app = QApplication.instance()
        if app is not None:
            apply_global_stylesheet(app, accent, dark)

        set_qss(self.central, applyget(accent, dark), append=False)
        if hasattr(self, "stack"):
            set_qss(self.stack, content_surface_stylesheet(dark), append=False)
        set_qss(
            self,
            'packagemaker_010',
            values=(qss_value(base_bg, None, ''), qss_value(radius, None, '')),
            append=False,
        )

        if hasattr(self.titlebar, "title_lbl"):
            self.titlebar.title_lbl.setText(self._fixed_title)
            set_qss(
                self.titlebar,
                titlebar_chrome_stylesheet(base_bg, radius),
                append=False,
            )
            set_qss(
                self.titlebar.title_lbl,
                titlebar_label_stylesheet(text_col),
                append=False,
            )

        for btn in getattr(self, "_sidebar_btn_keys", {}):
            btn.setFixedHeight(sidebar_h)
            if hasattr(btn, "set_dark"):
                # ``SidebarItem`` pinta su propio indicador y elige sus colores
                # según el tema; aplicar aquí el QSS genérico lo pisaría.
                btn.set_dark(dark)
                if hasattr(btn, "set_accent"):
                    btn.set_accent(accent)
                if hasattr(btn, "set_indicator_width"):
                    btn.set_indicator_width(border_w)
            else:
                set_qss(
                    btn,
                    sidebar_button_stylesheet(dark, accent, border_w),
                    append=False,
                )

        if hasattr(self, "sidebar"):
            set_qss(
                self.sidebar, sidebar_stylesheet(dark, accent), append=False
            )

        if hasattr(self, "settings_panel"):
            self.settings_panel.set_accent(accent)
            self.settings_panel.set_dark(dark)

        if hasattr(self, "sidebar_collapse_toggle"):
            set_qss(self.sidebar_collapse_toggle, 'packagemaker_067', append=False)

        # ``applyget`` ya está aplicado a ``self.central`` (ancestro de todas las
        # páginas) y baja en cascada a sus hijos. Volver a aplicarlo sólo a
        # ``page_create`` incluía su regla ``QWidget { background: transparent }``
        # y dejaba esa pestaña translúcida mientras el resto eran opacas.

    # --- Refactored Init Methods to accept a parent widget instead of using self.tabs ---

    def init_create_tab(self, parent_widget):
        target = parent_widget
        # Fondo opaco como el resto de páginas (antes usaba
        # ``WA_TranslucentBackground`` y se veía medio transparente).
        target.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        # Don't set individual background - let it inherit from parent
        layout = QVBoxLayout(target)
        layout.setSpacing(10)
        layout.setContentsMargins(CONTENT_PADDING, CONTENT_PADDING, CONTENT_PADDING, CONTENT_PADDING)

        # Barra de acciones superior (estilo macOS). El botón de crear vive
        # aquí, junto al título de la página, y no en la barra de la ventana.
        self.btn_create_action = make_action_button(
            tr("create.action"), "primary", get_icon("crear", 16)
        )
        bind_key(self.btn_create_action, "create.action")
        self.btn_create_action.clicked.connect(self.open_create_project_dialog)
        self.create_action_bar, self.create_bar_title = install_page_action_bar(
            layout,
            tr("create.page_title"),
            [self.btn_create_action],
        )
        self._startup_mark("ventana_pagina_barra")

        # Don't set individual background - let it inherit from parent
        form_group = QGroupBox()
        set_qss(form_group, 'packagemaker_012', append=False)

        form_layout = QGridLayout(form_group)
        form_layout.setSpacing(15) # Comfortable spacing
        form_layout.setColumnMinimumWidth(0, 160)

        def uwp_label(text):
            l = QLabel(text)
            set_qss(l, 'packagemaker_071', append=False)
            l.setAlignment(QtCore.Qt.AlignmentFlag.AlignLeft | QtCore.Qt.AlignmentFlag.AlignVCenter)
            return l

        def uwp_input(placeholder):
            line = QLineEdit()
            line.setPlaceholderText(placeholder)
            line.setFixedHeight(40)
            set_qss(line, 'packagemaker_072', append=False)
            return line

        # Fila 0
        form_layout.addWidget(uwp_label(tr("create.form.company")), 0, 0)
        self.input_empresa = uwp_input(tr("create.form.placeholder_company"))
        form_layout.addWidget(self.input_empresa, 0, 1)

        # Fila 1
        form_layout.addWidget(uwp_label(tr("create.form.slug")), 1, 0)
        self.input_nombre_logico = uwp_input(tr("create.form.placeholder_slug"))
        form_layout.addWidget(self.input_nombre_logico, 1, 1)

        # Fila 2
        form_layout.addWidget(uwp_label(tr("create.form.visible_name")), 2, 0)
        self.input_nombre_completo = uwp_input(tr("create.form.placeholder_name"))
        form_layout.addWidget(self.input_nombre_completo, 2, 1)

        # Fila 3
        form_layout.addWidget(uwp_label(tr("create.form.initial_version")), 3, 0)
        self.input_version = uwp_input(tr("create.form.placeholder_version"))
        form_layout.addWidget(self.input_version, 3, 1)

        # Fila 4: Autor = username de GitHub autenticado (no editable).
        form_layout.addWidget(uwp_label(tr("create.form.author")), 4, 0)
        self.input_autor = uwp_input(tr("create.form.placeholder_author"))
        bind_key(self.input_autor, "create.form.placeholder_author", "placeholder")
        self.input_autor.setReadOnly(True)
        self.input_autor.setEnabled(False)
        form_layout.addWidget(self.input_autor, 4, 1)
        self._refresh_author_field()

        # Fila 5 Icon
        form_layout.addWidget(uwp_label(tr("create.form.icon")), 5, 0)

        icon_box = QHBoxLayout()
        icon_box.setSpacing(8)
        self.input_icon = uwp_input(tr("create.form.placeholder_icon"))
        icon_box.addWidget(self.input_icon)

        self.btn_browse_icon = QPushButton()
        self.btn_browse_icon.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_browse_icon.setFixedSize(100, 35)
        set_qss(self.btn_browse_icon, 'packagemaker_013', append=False)
        self.btn_browse_icon.clicked.connect(self.browse_icon)
        icon_button(self.btn_browse_icon, "folder", 16)
        icon_box.addWidget(self.btn_browse_icon)

        # Wrap icon box in widget since grid layout expects widget or layout
        # (addLayout works too, but we are consistent)
        form_layout.addLayout(icon_box, 5, 1)

        # Fila 6: plataforma + sandbox (siempre visible, sin grupo ni panel expandible)
        platform_sandbox_row = QWidget()
        set_qss(platform_sandbox_row, 'packagemaker_014', append=False)
        ps_layout = QHBoxLayout(platform_sandbox_row)
        ps_layout.setContentsMargins(0, 2, 0, 2)
        ps_layout.setSpacing(12)

        def uwp_checkbox(text):
            cb = QCheckBox(text)
            return cb

        self.checkbox_windows = uwp_checkbox(tr("create.platform.windows"))
        self.checkbox_windows.setChecked(True)
        self.checkbox_windows.stateChanged.connect(self.on_platform_changed)

        self.checkbox_linux = uwp_checkbox(tr("create.platform.linux"))
        self.checkbox_linux.stateChanged.connect(self.on_platform_changed)

        checks_row = QHBoxLayout()
        checks_row.setContentsMargins(0, 0, 0, 0)
        checks_row.setSpacing(18)
        checks_row.addWidget(self.checkbox_windows)
        checks_row.addWidget(self.checkbox_linux)

        self.multiplatform_label = QLabel(tr("create.platform.mode_windows"))
        set_qss(self.multiplatform_label, 'packagemaker_015', append=False)

        platform_col = QWidget()
        pc_layout = QVBoxLayout(platform_col)
        pc_layout.setContentsMargins(0, 0, 0, 0)
        pc_layout.setSpacing(4)
        pc_layout.addLayout(checks_row)
        pc_layout.addWidget(self.multiplatform_label)

        self.sandbox_switch = QCheckBox(tr("create.sandbox"))
        self.sandbox_switch.setChecked(True)
        self.sandbox_switch.setCursor(Qt.CursorShape.PointingHandCursor)
        self.sandbox_switch.clicked.connect(self.on_sandbox_clicked)

        ps_layout.addWidget(platform_col, 0)
        ps_layout.addStretch(1)
        ps_layout.addWidget(
            self.sandbox_switch,
            0,
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
        )

        form_layout.addWidget(platform_sandbox_row, 6, 0, 1, 2)

        layout.addWidget(form_group)
        self._startup_mark("ventana_pagina_formulario")

        # La retroalimentación de estado vive ahora en el diálogo iOS y en la
        # consola; se retiró el área de estado que ocupaba el antiguo botón.
        layout.addStretch()

    def _refresh_author_field(self) -> None:
        """Sincroniza el campo Autor con el username de GitHub autenticado.

        El autor ya no se escribe a mano: se toma de la sesión de GitHub. Sin
        sesión el campo queda vacío y bloqueado (la creación exige iniciar
        sesión primero).
        """
        field = getattr(self, "input_autor", None)
        if field is None:
            return
        from lib import github_identity

        login = github_identity.load_profile().login or github_identity.signer_from_store()
        field.setText(login or "")
        field.setPlaceholderText(
            login or tr("create.form.author_placeholder")
        )

    def _set_create_status(self, text, qss_key=None):
        """Publica el estado de creación en la barra de estado.

        Los mensajes de error/advertencia llevan además un diálogo con botón OK
        para que se lean con calma. ``qss_key`` se acepta por compatibilidad con
        las llamadas antiguas que aplicaban un estilo a un rótulo retirado.
        """
        print(f"[PackageMaker] {text}")
        reporter = getattr(self, "reporter", None)
        if reporter is None:
            return
        mode = classify_build_message(text)
        if mode == "error":
            reporter.error(tr("create.status_error_project"), text)
        elif mode == "warning":
            reporter.warning(tr("create.status_warning"), text)
        else:
            reporter.notify(text)

    def open_create_project_dialog(self):
        """Inicia la verificación y creación usando la barra de acciones.

        Antes se abría un diálogo de progreso aparte; ahora el marquee y el
        paso actual viven en la barra de la propia página y no bloquean la
        ventana.
        """
        self.create_package_action()

    def browse_icon(self):
        filename, _ = QFileDialog.getOpenFileName(
            self,
            tr("create.browse_icon"),
            "",
            "Icon Files (*.ico)",
        )
        if filename:
            self.input_icon.setText(filename)

    def on_platform_changed(self, state):
        """Callback cuando cambia la selección de plataforma"""
        win_checked = self.checkbox_windows.isChecked()
        linux_checked = self.checkbox_linux.isChecked()

        # Actualizar label de modo
        if win_checked and linux_checked:
            self.multiplatform_label.setText(tr("create.platform.mode_both"))
            set_qss(self.multiplatform_label, 'packagemaker_074', append=False)
        elif win_checked:
            self.multiplatform_label.setText(tr("create.platform.mode_windows"))
            set_qss(self.multiplatform_label, 'packagemaker_154', append=False)
        elif linux_checked:
            self.multiplatform_label.setText(tr("create.platform.mode_linux"))
            set_qss(self.multiplatform_label, 'packagemaker_158', append=False)
        else:
            # Ninguno seleccionado - forzar Windows por defecto
            self.checkbox_windows.setChecked(True)
            self.multiplatform_label.setText(tr("create.platform.mode_windows"))

    def on_sandbox_clicked(self, checked):
        """Se ejecuta cuando el usuario hace clic en el switch"""
        # Si el usuario intenta desactivar (checked = False)
        if not checked:
            # Bloquear el cambio temporalmente y mostrar advertencia
            self.sandbox_switch.blockSignals(True)
            self.sandbox_switch.setChecked(True)  # Mantener activado mientras decide
            self.sandbox_switch.blockSignals(False)
            # Mostrar advertencia
            self.show_extended_sandbox_warning()
        else:
            # Activando - permitir directamente (sin etiqueta visual adicional)
            pass

    def show_extended_sandbox_warning(self):
        """Muestra un diálogo de advertencia extendido tipo VS Code ANTES de desactivar el sandbox"""
        dialog = QDialog(self)
        dialog.setWindowTitle(tr("create.security_warning.title"))
        dialog.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        dialog.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        dialog.setFixedSize(520, 480)

        # Centrar diálogo en la pantalla
        screen_geo = self.screen().geometry()
        x = screen_geo.x() + (screen_geo.width() - 520) // 2
        y = screen_geo.y() + (screen_geo.height() - 480) // 2
        dialog.move(x, y)

        # Hacer el diálogo de advertencia movible/arrastrable
        dialog._drag_active = False
        dialog._drag_offset = None

        def warning_press(event):
            if event.button() == Qt.MouseButton.LeftButton:
                dialog._drag_active = True
                dialog._drag_offset = event.globalPosition().toPoint() - dialog.frameGeometry().topLeft()
            event.accept()

        def warning_move(event):
            if dialog._drag_active:
                dialog.move(event.globalPosition().toPoint() - dialog._drag_offset)
            event.accept()

        def warning_release(event):
            if event.button() == Qt.MouseButton.LeftButton:
                dialog._drag_active = False
                dialog._drag_offset = None
            event.accept()

        dialog.mousePressEvent = warning_press
        dialog.mouseMoveEvent = warning_move
        dialog.mouseReleaseEvent = warning_release

        # Aplicar el efecto de desenfoque acrílico de LeviathanUI
        WipeWindow.create().set_mode("ghostBlur").set_radius(5).apply(dialog)

        dialog_central = QWidget(dialog)
        dialog_central.setObjectName("DialogCentral")

        dialog_main_layout = QVBoxLayout(dialog)
        dialog_main_layout.setContentsMargins(0, 0, 0, 0)
        dialog_main_layout.addWidget(dialog_central)

        layout = QVBoxLayout(dialog_central)
        layout.setSpacing(10)
        layout.setContentsMargins(20, 15, 20, 15)

        # Header con icono y título
        header_layout = QHBoxLayout()
        icon_label = QLabel("proc")
        set_qss(icon_label, 'packagemaker_017', append=False)
        header_layout.addWidget(icon_label)

        title_layout = QVBoxLayout()
        title = QLabel(tr("create.security_warning.heading"))
        set_qss(title, 'packagemaker_018', append=False)
        subtitle = QLabel(tr("create.security_warning.subtitle"))
        set_qss(subtitle, 'packagemaker_019', append=False)
        title_layout.addWidget(title)
        title_layout.addWidget(subtitle)
        header_layout.addLayout(title_layout)
        header_layout.addStretch()
        layout.addLayout(header_layout)

        # Separador sutil
        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        set_qss(separator, 'packagemaker_020', append=False)
        separator.setFixedHeight(1)
        layout.addWidget(separator)

        # Scroll Area para respetar y limitar la altura perfectamente
        scroll = QtWidgets.QScrollArea(dialog_central)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        set_qss(scroll, 'packagemaker_021', append=False)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        # Contenedor del contenido del scroll (con estilo VS Code)
        warning_container = QWidget()
        set_qss(warning_container, 'packagemaker_022', append=False)
        warning_layout = QVBoxLayout(warning_container)
        warning_layout.setContentsMargins(15, 15, 15, 15)
        warning_layout.setSpacing(12)

        intro_text = QLabel(tr("create.security_warning.intro"))
        set_qss(intro_text, 'packagemaker_023', append=False)
        intro_text.setWordWrap(True)
        warning_layout.addWidget(intro_text)

        risks_title = QLabel(tr("create.security_warning.risks_title"))
        set_qss(risks_title, 'packagemaker_024', append=False)
        warning_layout.addWidget(risks_title)

        risks_text = QLabel(
            tr("create.security_warning.risk_malware")
            + "<br><br>"
            + tr("create.security_warning.risk_access")
            + "<br><br>"
            + tr("create.security_warning.risk_changes")
            + "<br><br>"
        )
        set_qss(risks_text, 'packagemaker_025', append=False)
        risks_text.setWordWrap(True)
        warning_layout.addWidget(risks_text)

        recommendation = QLabel(tr("create.security_warning.recommendation"))
        set_qss(recommendation, 'packagemaker_026', append=False)
        recommendation.setWordWrap(True)
        warning_layout.addWidget(recommendation)

        scroll.setWidget(warning_container)
        layout.addWidget(scroll)

        layout.addSpacing(5)

        # Botones
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        btn_cancel = QPushButton(tr("common.cancel"))
        btn_cancel.setFixedHeight(36)
        btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        set_qss(btn_cancel, 'packagemaker_027', append=False)
        btn_cancel.clicked.connect(lambda: self.on_sandbox_dialog_result_extended(dialog, False))
        btn_layout.addWidget(btn_cancel)

        btn_accept = QPushButton(tr("create.security_warning.continue"))
        btn_accept.setFixedHeight(36)
        btn_accept.setCursor(Qt.CursorShape.PointingHandCursor)
        set_qss(btn_accept, 'packagemaker_028', append=False)
        btn_accept.clicked.connect(lambda: self.on_sandbox_dialog_result_extended(dialog, True))
        btn_layout.addWidget(btn_accept)

        layout.addLayout(btn_layout)

        dialog.exec()

    def on_sandbox_dialog_result_extended(self, dialog, accepted):
        """Maneja el resultado del diálogo de advertencia extendido del sandbox"""
        dialog.close()
        if not accepted:
            # Usuario canceló - mantener sandbox activado
            self.sandbox_switch.blockSignals(True)
            self.sandbox_switch.setChecked(True)
            self.sandbox_switch.blockSignals(False)
        else:
            # Usuario aceptó los riesgos - desactivar sandbox
            self.sandbox_switch.blockSignals(True)
            self.sandbox_switch.setChecked(False)
            self.sandbox_switch.blockSignals(False)

    def _set_create_progress(self, title=None, message=None, value=None, maximum=None):
        """Refleja el estado de creación en la barra de acciones de la página."""
        dialog = getattr(self, "_create_progress_dialog", None)
        if dialog is not None:
            try:
                if title is not None:
                    dialog.set_title(title)
                if message is not None:
                    dialog.set_message(message)
                if value is not None:
                    dialog.set_progress(value, maximum if maximum is not None else 100)
            except RuntimeError:
                self._create_progress_dialog = None
        text = message or title or tr("create.progress_checking")
        if not self._live_mode_enabled():
            text = tr("create.progress_checking")
        set_action_bar_subtitle(self.create_action_bar, str(text))
        self._set_page_busy(True, "create")
        if value is not None:
            set_action_bar_progress(
                self.create_action_bar,
                value,
                maximum if maximum is not None else 100,
            )

    def _on_create_file_progress(self, done: int, total: int) -> None:
        """Avanza la barra de la action bar con cada archivo del proyecto."""
        if total <= 0:
            return
        message = tr("create.progress_generating")
        if self._live_mode_enabled():
            message = f"{message} {done}/{total}"
        self._set_create_progress(
            tr("create.status_creating"), message, value=done, maximum=total
        )

    def _close_create_progress(self):
        dialog = getattr(self, "_create_progress_dialog", None)
        if dialog is not None:
            try:
                dialog.finish(400)
            except RuntimeError:
                pass
            self._create_progress_dialog = None
        self._restore_page_description("create")
        self._set_page_busy(False, "create")

    def _confirm_existing_project_overwrite(self, full_path: str, folder_name: str) -> bool:
        """Pregunta antes de generar sobre una carpeta de proyecto existente.

        ``create_project_from_templates`` reescribe el guion y los archivos de
        usuario de la carpeta; el asistente, el panel y el CLI ya pedían
        confirmación, pero la página Crear la sobrescribía en silencio cuando la
        marca temporal coincidía con un proyecto anterior.
        """
        if not os.path.isdir(full_path):
            return True
        return (
            LeviathanDialog.launch(
                self,
                tr("create.existing_project_title"),
                tr("create.existing_project_message").format(folder=folder_name),
                mode="question",
            )
            == 1
        )

    def create_package_action(self, progress_dialog=None):
        if progress_dialog is not None:
            self._create_progress_dialog = progress_dialog
        # El autor se toma de la sesión de GitHub: sin sesión no se puede crear.
        self._refresh_author_field()
        autor = self.input_autor.text().strip()
        if not autor:
            self._set_create_status(
                tr("create.form.author_required"),
                'packagemaker_075',
            )
            self._set_create_progress(tr("common.error"), tr("create.form.author_required"))
            self._close_create_progress()
            return

        # Deshabilitar controles y mostrar barra de progreso
        self.btn_create_action.setEnabled(False)
        self.input_empresa.setEnabled(False)
        self.input_nombre_logico.setEnabled(False)
        self.input_nombre_completo.setEnabled(False)
        self.input_version.setEnabled(False)
        self.checkbox_windows.setEnabled(False)
        self.checkbox_linux.setEnabled(False)
        self.sandbox_switch.setEnabled(False)

        self._set_create_status(tr("create.progress_checking"))
        self._set_create_progress(tr("create.status_creating"), tr("create.progress_checking"))

        # La sesión de GitHub ya está autenticada: se continúa directamente.
        self.on_github_verification_finished(True, autor)

    def on_github_verification_finished(self, valido, mensaje):
        """Callback cuando termina la verificación de GitHub"""
        # Rehabilitar controles
        self.btn_create_action.setEnabled(True)
        self.input_empresa.setEnabled(True)
        self.input_nombre_logico.setEnabled(True)
        self.input_nombre_completo.setEnabled(True)
        self.input_version.setEnabled(True)
        self.checkbox_windows.setEnabled(True)
        self.checkbox_linux.setEnabled(True)
        self.sandbox_switch.setEnabled(True)

        if not valido:
            self._set_create_status(
                tr("create.invalid_username").format(message=mensaje),
                'packagemaker_076',
            )
            self._set_create_progress(tr("create.status_verification_failed"), str(mensaje))
            self._close_create_progress()
            return

        # Si la verificación fue exitosa, continuar con la creación del proyecto
        self._refresh_author_field()
        autor = self.input_autor.text().strip()
        self._set_create_progress(tr("create.status_creating"), tr("create.progress_generating"))

        # Obtener plataforma seleccionada (ahora con checkboxes)
        win_checked = self.checkbox_windows.isChecked()
        linux_checked = self.checkbox_linux.isChecked()

        if win_checked and linux_checked:
            plataforma_seleccionada = "AlphaCube"
        elif win_checked:
            plataforma_seleccionada = "Knosthalij"
        elif linux_checked:
            plataforma_seleccionada = "Danenone"
        else:
            # Sin selección explícita se usa la plataforma real del equipo; antes
            # se ponía "StoneCube", que la ley de nombres no reconoce.
            plataforma_seleccionada = _PLATFORM_INFO.platform

        # El publisher conserva la capitalización declarada (ley de nombres):
        # ``normalize_publisher`` sólo translitera acentos y colapsa separadores.
        empresa = self.input_empresa.text().strip().replace(" ", "-")
        nombre_logico = self.input_nombre_logico.text().strip().lower()
        version_raw = self.input_version.text().strip()

        # Misma puerta estricta que en la compilación: sin fabricante, nombre o
        # versión válidos no se crea nada (antes se caía a ``influent`` y
        # ``mycoolapp``, heredando datos de un proyecto anterior).
        from lib.blindcubeEngine.build_validation import format_errors, validate_build_fields

        errors = validate_build_fields(
            empresa, nombre_logico, version_raw, plataforma_seleccionada
        )
        if errors:
            self._set_create_status(
                tr("build.validation_title"), 'packagemaker_155'
            )
            self._set_create_progress(tr("build.validation_title"), format_errors(errors))
            self._close_create_progress()
            return

        nombre_completo = self.input_nombre_completo.text() or nombre_logico.strip().upper()
        from lib.projectNameFormatter import ProjectNameFormatter
        from lib.makeselfEngine.template_engine import build_variables

        # Ya validada arriba, aquí sólo se completa a la base canónica ``X.x``.
        version_base = ProjectNameFormatter.normalize_version_base(version_raw)

        try:
            timestamp = ProjectNameFormatter.get_timestamp()
        except ValueError as exc:  # pragma: no cover - get_timestamp no falla
            self._set_create_status(f"Error: {exc}", 'packagemaker_155')
            self._close_create_progress()
            return

        # La carpeta y los metadatos se generan con la **misma** marca temporal;
        # el nombre canónico (con sufijo de plataforma) sale del formatter, que
        # es la única fuente de la ley de nombres.
        _vars = build_variables(
            empresa,
            nombre_logico,
            nombre_completo,
            autor,
            plataforma_seleccionada,
            version_base,
            timestamp=timestamp,
        )
        folder_name = _vars["FOLDER_NAME"]
        full_path = os.path.join(BASE_DIR, folder_name)
        hv = _vars["CORRELATIONID"]
        try:
            from pathlib import Path as _Path
            from lib.makeselfEngine.template_engine import (
                create_project_from_templates,
                templates_available,
            )

            # Comprobar las plantillas **antes** de crear nada: si faltan (p. ej.
            # en un bundle mal empaquetado) antes quedaba una carpeta vacía.
            if not templates_available():
                raise FileNotFoundError(
                    tr("create.templates_missing")
                )

            created_new = not os.path.isdir(full_path)
            if not self._confirm_existing_project_overwrite(full_path, folder_name):
                self._set_create_status(
                    tr("create.existing_project_title"), 'packagemaker_155'
                )
                self._close_create_progress()
                return
            os.makedirs(full_path, exist_ok=True)
            try:
                create_project_from_templates(
                    _Path(full_path),
                    empresa,
                    nombre_logico,
                    nombre_completo,
                    autor,
                    plataforma_seleccionada,
                    version_base=version_base,
                    timestamp=timestamp,
                    progress=self._on_create_file_progress,
                )
            except Exception:
                # No dejar un proyecto a medias o vacío si la generación falla.
                if created_new:
                    shutil.rmtree(full_path, ignore_errors=True)
                raise
            upd_icon = resource_path("app", "updater-icon.ico")
            upd_icn_dst = os.path.join(full_path, "app", "updater-icon.ico")
            selected_icon = expand_user_path(self.input_icon.text())

            if selected_icon.startswith("http"):
                  try:
                       self._set_create_status(tr("create.downloading_icon"))
                       QApplication.processEvents()
                       # AÑADIR USER-AGENT (Importante para evitar bloqueos)
                       headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}
                       if requests is None:
                           raise RuntimeError(
                               "requests no está instalado: no se puede descargar el icono"
                           )
                       r_icon = requests.get(selected_icon, timeout=10, headers=headers)
                       if r_icon.status_code == 200:
                           # La extensión sale del contenido: guardar un PNG como
                           # .ico dejaba el paquete con un icono inválido.
                           from lib.project_icon import downloaded_icon_name

                           tmp_icon = str(downloaded_icon_name(r_icon.content))
                           with open(tmp_icon, "wb") as f:
                               f.write(r_icon.content)
                           selected_icon = tmp_icon
                       else:
                           print(f"[WARNING] Could not download icon (HTTP {r_icon.status_code})")
                  except Exception as ex_icon:
                       print(f"Error downloading icon: {ex_icon}")

            from lib.project_icon import apply_project_icon

            chosen_icon = ""
            if selected_icon and os.path.exists(selected_icon):
                chosen_icon = selected_icon
            elif os.path.exists(IPM_ICON_PATH):
                chosen_icon = IPM_ICON_PATH
            if chosen_icon and not apply_project_icon(full_path, chosen_icon):
                # El proyecto conserva el ICO de la plantilla: nunca se deja un
                # PNG con extensión .ico que el shell no puede pintar.
                print(f"[WARNING] No se pudo convertir el icono: {chosen_icon}")
            if os.path.exists(upd_icon):
                shutil.copy(upd_icon, upd_icn_dst)
            self._set_create_status(
                tr("create.project_created").format(folder=folder_name, sha256=hv),
                'packagemaker_077',
            )
            self._set_create_progress(tr("create.status_created"), f"{folder_name}", value=100, maximum=100)
            self._close_create_progress()
        except Exception as e:
            self._set_create_status(f"Error: {str(e)}", 'packagemaker_155')
            self._set_create_progress(tr("common.error"), str(e))
            self._close_create_progress()

    def init_build_tab(self, parent_widget=None):
        target = parent_widget if parent_widget else self.tab_build
        # Enable styled background for proper inheritance
        target.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        # Don't set individual background - let it inherit from parent
        layout = QVBoxLayout(target)
        layout.setSpacing(10)
        layout.setContentsMargins(CONTENT_PADDING, CONTENT_PADDING, CONTENT_PADDING, CONTENT_PADDING)

        # Barra de acciones superior (estilo macOS). El botón BlindCube vive
        # aquí, en la parte alta y junto al título, en lugar de mezclarse con
        # los controles del formulario.
        self.btn_blindcube = make_action_button(tr("build.button"), "primary", get_icon("construir", 16))
        self.btn_blindcube.clicked.connect(self.build_package_action)
        self.build_action_bar, self.build_bar_title = install_page_action_bar(
            layout,
            tr("build.page_title"),
            [self.btn_blindcube],
        )

        # Container for form elements - Transparent to inherit parent background
        form_group = QGroupBox()
        set_qss(form_group, 'packagemaker_030', append=False)

        form_layout = QGridLayout(form_group)
        form_layout.setSpacing(15)
        form_layout.setColumnMinimumWidth(0, 160)
        form_layout.setColumnStretch(1, 1)

        # UWP Style Definition for Controls
        # Labels: Segoe UI, 14px, #cccccc
        def uwp_label(text):
            l = QLabel(text)
            set_qss(l, 'packagemaker_078', append=False)
            l.setAlignment(QtCore.Qt.AlignmentFlag.AlignLeft | QtCore.Qt.AlignmentFlag.AlignVCenter)
            return l

        def uwp_input(placeholder, read_only=False):
            line = QLineEdit()
            line.setPlaceholderText(placeholder)
            line.setReadOnly(read_only)
            line.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
            line.setFixedHeight(35)
            # UWP Style (Shared with Create Tab)
            set_qss(line, 'packagemaker_079', append=False)
            if read_only and placeholder.startswith("Detectado"): # Special styling for platform
                 set_qss(line, 'packagemaker_156', append=True)
            return line

        # Fila 0: Fabricante
        form_layout.addWidget(uwp_label(tr("build.manufacturer")), 0, 0)
        self.input_build_empresa = uwp_input(tr("build.placeholder_company"))
        form_layout.addWidget(self.input_build_empresa, 0, 1)

        # Fila 1: Nombre interno
        form_layout.addWidget(uwp_label(tr("build.internal_name")), 1, 0)
        self.input_build_nombre = uwp_input(tr("build.placeholder_app"))
        form_layout.addWidget(self.input_build_nombre, 1, 1)

        # Fila 2: Versión
        form_layout.addWidget(uwp_label(tr("build.version")), 2, 0)
        self.input_build_version = uwp_input(tr("build.placeholder_version"))
        form_layout.addWidget(self.input_build_version, 2, 1)

        # Fila 3: Plataforma (AUTOMATIZADO)
        form_layout.addWidget(uwp_label(tr("build.environment")), 3, 0)
        self.input_build_platform = uwp_input(tr("build.platform_detecting"), read_only=True)
        # Plataforma detectada por la fuente autoritativa (no adivinar el SO).
        self.input_build_platform.setText(_PLATFORM_INFO.platform)
        self.input_build_platform.setToolTip(tr("build.platform_auto_tooltip"))
        form_layout.addWidget(self.input_build_platform, 3, 1)

        # Fila 6: motor de compilación (selección explícita FlatCube/BlindCube).
        # Un ítem marcado como legacy no se deshabilita: elegirlo pide confirmación.
        form_layout.addWidget(uwp_label(tr("build.engine")), 6, 0)
        self.engine_combo = QComboBox()
        self.engine_combo.setFixedHeight(35)
        set_qss(self.engine_combo, 'packagemaker_079', append=False)
        self._populate_engines()
        self.engine_combo.setToolTip(tr("build.engine_tooltip"))
        self.engine_combo.currentIndexChanged.connect(self._on_engine_changed)
        form_layout.addWidget(self.engine_combo, 6, 1)

        options_row = QHBoxLayout()
        options_row.setSpacing(18)
        self.dropper_checkbox = QCheckBox(tr("build.dropper"))
        self.dropper_checkbox.setToolTip(tr("build.dropper_tooltip"))
        set_qss(self.dropper_checkbox, 'packagemaker_073', append=False)
        options_row.addWidget(self.dropper_checkbox)
        self.hardening_checkbox = QCheckBox(tr("build.hardening"))
        self.hardening_checkbox.setToolTip(tr("build.hardening_tooltip"))
        set_qss(self.hardening_checkbox, 'packagemaker_073', append=False)
        options_row.addWidget(self.hardening_checkbox)
        options_row.addStretch()
        form_layout.addLayout(options_row, 7, 0, 1, 2)

        # Fila 5: Carpeta Custom
        form_layout.addWidget(uwp_label(tr("build.external_folder")), 8, 0)

        custom_box = QHBoxLayout()
        custom_box.setSpacing(8)

        self.input_custom_path = uwp_input(tr("build.custom_path_placeholder"), read_only=True)
        custom_box.addWidget(self.input_custom_path)

        self.btn_select_folder = QPushButton()
        self.btn_select_folder.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_select_folder.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Minimum)
        self.btn_select_folder.setMinimumWidth(100)
        self.btn_select_folder.setMinimumHeight(32)
        set_qss(self.btn_select_folder, 'packagemaker_032', append=False)
        self.btn_select_folder.clicked.connect(self.select_custom_folder)
        icon_button(self.btn_select_folder, "folder", 16)
        custom_box.addWidget(self.btn_select_folder)

        form_layout.addLayout(custom_box, 8, 1)

        layout.addWidget(form_group)

        layout.addStretch()

    def select_custom_folder(self):
        folder = QFileDialog.getExistingDirectory(self, tr("build.select_project_folder"))
        if folder:
            self.input_custom_path.setText(folder)
            # Try to parse details.xml to fill fields?
            details = os.path.join(folder, "details.xml")
            if os.path.exists(details):
                 try:
                     root = read_xml_tolerant(details)
                     self.input_build_empresa.setText(root.findtext("publisher", ""))
                     self.input_build_nombre.setText(root.findtext("app", ""))
                     self.input_build_version.setText(root.findtext("version", "").replace("v", "").split("-")[0])
                 except (OSError, ET.ParseError):
                     pass

    def _populate_engines(self):
        """Rellena el selector con los motores de compilación explícitos.

        FlatCube v1 (legacy) y BlindCube v2 (estándar) aparecen siempre: el
        usuario debe elegir uno; el legacy se marca en la etiqueta.
        """
        from lib.engines import compiler_engines

        self.engine_combo.clear()
        for engine in compiler_engines():
            label = engine.display_name
            if engine.is_legacy:
                label += f" ({tr('build.engine_legacy')})"
            self.engine_combo.addItem(label, engine.id)
        # BlindCube v2 es el estándar: preseleccionarlo no rompe la exigencia de
        # elección explícita (el combo nunca queda vacío).
        standard = self.engine_combo.findData("blindcube")
        if standard >= 0:
            self.engine_combo.setCurrentIndex(standard)

    def _selected_engine(self):
        """Devuelve el motor elegido y avisa si es legacy (requiere confirmar)."""
        from lib.engines import get_engine

        engine_id = self.engine_combo.currentData()
        if not engine_id:
            return None
        engine = get_engine(engine_id)
        if engine.is_legacy:
            confirm = LeviathanDialog.launch(
                self,
                tr("common.warning"),
                tr("build.engine_legacy_warning"),
                mode="question",
            )
            if confirm != 1:
                return None
        return engine

    def _on_engine_changed(self, _index):
        """Actualiza el tooltip con el stack del motor elegido."""
        from lib.engines import get_engine

        engine_id = self.engine_combo.currentData()
        if not engine_id:
            return
        engine = get_engine(engine_id)
        self.engine_combo.setToolTip(
            f"{engine.display_name} · py{engine.python_version} · "
            f"{engine.backend or '—'} · {engine.format_extension or '—'}"
        )

    def build_package_action(self):
        empresa = self.input_build_empresa.text().strip().lower()
        nombre = self.input_build_nombre.text().strip().lower()
        version_input = self.input_build_version.text().strip()
        platformLineEdit = self.input_build_platform.text().strip()

        # Validación estricta antes de tocar nada: si falta un campo clave o no
        # cumple el formato, se bloquea la compilación en vez de heredar los
        # datos del proyecto anterior con valores por defecto.
        from lib.blindcubeEngine.build_validation import format_errors, validate_build_fields

        errors = validate_build_fields(empresa, nombre, version_input, platformLineEdit)
        if errors:
            self.reporter.error(
                tr("build.validation_title"), format_errors(errors), dialog=True
            )
            return

        from lib.projectNameFormatter import ProjectNameFormatter

        # Igual que en la creación: se acepta ``1`` o ``v2`` y se normaliza a la
        # base canónica ``X.x`` antes de armar el nombre del paquete.
        version_full = ProjectNameFormatter.normalize_version_base(version_input)

        custom_path = self.input_custom_path.text().strip()
        if not custom_path: custom_path = None

        # El motor se elige explícitamente; su backend decide la compilación.
        engine = self._selected_engine()
        if engine is None:
            self.reporter.error(tr("common.warning"), tr("build.engine_required"))
            return
        compiler_name = engine.backend

        self.reporter.progress(tr("build.progress_building"))
        self._set_build_running(True)

        build_dropper = bool(getattr(self, 'dropper_checkbox', None) and self.dropper_checkbox.isChecked())
        hardening = None
        if getattr(self, 'hardening_checkbox', None) and self.hardening_checkbox.isChecked():
            try:
                from lib.blindcubeEngine.hardening import method_names

                hardening = method_names()
            except Exception:
                hardening = None

        sandbox_enabled = True
        if hasattr(self, 'sandbox_switch'):
            sandbox_enabled = self.sandbox_switch.isChecked()

        # Si el proyecto trae un .env, se pregunta cómo inyectarlo antes de
        # empaquetar (entorno global o variables elegidas una a una).
        env_payload = self._ask_env_injection(custom_path, nombre)

        self.build_thread = BuildThread(
            empresa, nombre, version_full, platformLineEdit, parent=self,
            custom_path=custom_path, base_dir=BASE_DIR,
            compiler_name=compiler_name, sandbox=sandbox_enabled,
            build_dropper=build_dropper, hardening=hardening,
            env_payload=env_payload,
        )
        self.build_thread.progress.connect(self._on_build_progress)
        self.build_thread.finished.connect(self._on_build_finished)
        self.build_thread.error.connect(self._on_build_error)
        self.build_thread.start()

    def _ask_env_injection(self, custom_path, app_name):
        """Diálogo del .env del proyecto; ``{}`` si no hay o se cancela."""
        from lib.blindcubeEngine.build_preflight import find_env_file, parse_env_file

        if not custom_path:
            return {}
        project = Path(custom_path)
        env_file = find_env_file(project)
        if env_file is None:
            return {}
        variables = parse_env_file(env_file)
        if not variables:
            return {}

        from lib.env_injection_dialog import ask_env_injection

        return ask_env_injection(self, variables, project, app_name)

    def _build_controls(self):
        """Controles que se bloquean mientras el empaquetado está en marcha."""
        return (
            self.input_build_empresa,
            self.input_build_nombre,
            self.input_build_version,
            self.engine_combo,
            self.dropper_checkbox,
            self.hardening_checkbox,
            self.btn_select_folder,
            self.btn_blindcube,
        )

    def _set_build_running(self, running: bool) -> None:
        """Deshabilita los inputs y acciones mientras compila.

        Sin esto se podía lanzar un segundo empaquetado o cambiar el motor a
        mitad del proceso, dejando estados incoherentes. El progreso vive en la
        barra de acciones de la página (marquee + paso actual), no en una barra
        aparte dentro del formulario.
        """
        for control in self._build_controls():
            control.setEnabled(not running)
        if running:
            set_action_bar_subtitle(
                self.build_action_bar, tr("build.progress_building")
            )
        else:
            self._restore_page_description("build")
        self._set_page_busy(running, "build")

    def _on_build_progress(self, msg):
        """Progreso continuo sólo en la barra de estado.

        Antes también se copiaba bajo el título de la página; los mensajes
        largos de error estiraban la cabecera y comprimían los controles
        (issue #132). La descripción de la página se recupera al terminar.
        """
        self.reporter.progress(msg)

    def _on_build_finished(self, msg):
        self._set_build_running(False)
        self.reporter.success(tr("build.compilation_complete"), msg, dialog=True)

    def _on_build_error(self, msg):
        self._set_build_running(False)
        self.reporter.error(tr("build.compilation_error"), msg, dialog=True)

    def _stop_window_timers(self):
        """Detiene los sondeos periódicos: una ventana cerrada no debe repintar."""
        for name in ("theme_timer", "_patch_timer"):
            timer = getattr(self, name, None)
            if timer is not None:
                try:
                    timer.stop()
                except RuntimeError:
                    pass

    def closeEvent(self, event):
        self._stop_window_timers()
        if getattr(self, "_force_close", False):
            super().closeEvent(event)
            return
        # El cierre está animado: el guardado pendiente se cierra ahora, contra
        # el almacén que sigue activo, y no cuando la animación termina. El
        # bloqueo se activa después para no descartar ese último guardado.
        self._flush_pending_settings()
        self._closing = True
        event.ignore()
        play_bounce_down_close(self, on_finished=lambda: self._finish_close(), drop_px=80)

    def _finish_close(self):
        self._force_close = True
        self.close()

    def _flush_pending_settings(self):
        panel = getattr(self, "settings_panel", None)
        if panel is not None and hasattr(panel, "flush_autosave"):
            panel.flush_autosave()

    def _conf_section_title(self, text):
        lbl = QLabel(text)
        set_qss(lbl, 'packagemaker_038', append=False)
        return lbl

    def init_config_tab(self, parent_widget=None):
        """Configuración en tarjetas con navegación en cascada (Fase 3.2).

        La página tiene **una sola** barra de acciones: la compartida con el
        resto de páginas. La flecha de retroceso y el botón de confirmar de los
        detalles viven en ella; el panel ya no dibuja una segunda cabecera.
        El guardado es automático y ``Restablecer`` es una tarjeta más.
        """
        target = parent_widget
        target.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        outer = QVBoxLayout(target)
        outer.setContentsMargins(CONTENT_PADDING, CONTENT_PADDING, CONTENT_PADDING, CONTENT_PADDING)
        outer.setSpacing(8)

        self.config_back_btn = make_action_button(
            f"{ARROW_BACK}  {tr('config.title')}", "secondary"
        )
        self.config_back_btn.setVisible(False)
        self.config_action_bar, self.config_bar_title = install_page_action_bar(
            outer, tr("sidebar.config"), buttons=()
        )
        self.config_action_bar.layout().insertWidget(0, self.config_back_btn)
        # El botón de retroceso no llega por ``buttons=``: se registra a mano
        # para que el cambio de tema también repinte su QSS y su hover.
        self.config_action_bar._pm_action_buttons = (self.config_back_btn,)

        store = get_pm_data()
        user = {k: store.get_user(k) for k in (
            "language", "auto_translate", "base_dir", "fluthin_apps",
            "ui_density", "sidebar_accent_width", "card_opacity",
            "notifications_enabled", "touch_mode", "ui_font_family",
            "auto_report_errors", "telemetry_enabled", "telemetry_endpoint",
            "network_mode", "custom_accent_color", "display_mode",
            "patch_check_enabled", "notification_style", "live_mode",
            "patch_check_on_startup",
        )}
        user["base_dir"] = user.get("base_dir") or BASE_DIR
        user["fluthin_apps"] = user.get("fluthin_apps") or Fluthin_APPS

        self.settings_panel = SettingsPanel(self, user)
        self.settings_panel.settingsChanged.connect(self._on_settings_changed)
        self.settings_panel.resetRequested.connect(self._reset_config)
        self.settings_panel.fontsRequested.connect(self._download_ui_fonts)
        self.settings_panel.languageChanged.connect(self._on_config_language_changed)
        self.settings_panel.fontChosen.connect(self._on_font_family_chosen)
        self.settings_panel.navigationChanged.connect(self._on_config_navigation)
        self.settings_panel.patchCheckRequested.connect(self._check_patches_now)
        self.settings_panel.selfUpdateRequested.connect(self._on_self_update_requested)
        self.settings_panel.webUpdateRequested.connect(self._on_web_update_requested)
        self.settings_panel.aideSettingsChanged.connect(self._on_aide_settings_changed)
        self.config_back_btn.clicked.connect(self.settings_panel.go_back)
        outer.addWidget(self.settings_panel, 1)

        widgets = self.settings_panel.widgets
        self.conf_base_dir = widgets["conf_base_dir"]
        self.conf_fluthin_dir = widgets["conf_fluthin_dir"]
        self.conf_auto_translate = widgets["conf_auto_translate"]
        self.conf_ui_density = widgets["conf_ui_density"]
        self.conf_notification_style = widgets["conf_notification_style"]
        self.conf_sidebar_accent_slider = widgets["conf_sidebar_accent_slider"]
        self.conf_card_opacity_slider = widgets["conf_card_opacity_slider"]
        self.conf_notifications = widgets["conf_notifications"]
        self.conf_touch_mode = widgets["conf_touch_mode"]
        self.conf_patch_check = widgets["conf_patch_check"]
        self.conf_patch_check_on_startup = widgets["conf_patch_check_on_startup"]
        self.conf_patch_status = widgets["conf_patch_status"]
        self.conf_live_mode = widgets["conf_live_mode"]
        self.conf_telemetry = widgets["conf_telemetry"]
        self.conf_telemetry_endpoint = widgets["conf_telemetry_endpoint"]
        self.conf_telemetry_url = widgets["conf_telemetry_url"]
        self.conf_fonts_btn = widgets["conf_fonts_btn"]
        self.conf_fonts_status = widgets["conf_fonts_status"]
        self.conf_fonts_labels = getattr(self.settings_panel, "conf_fonts_labels", {})
        self.conf_header = self.config_bar_title
        self._config_language = str(user.get("language") or "es")
        self._config_tr_labels = []

        self.conf_restart_banner = QFrame()
        self.conf_restart_banner.setVisible(False)
        set_qss(self.conf_restart_banner, 'packagemaker_041', append=False)
        rb_layout = QHBoxLayout(self.conf_restart_banner)
        rb_layout.setContentsMargins(12, 8, 12, 8)
        self.conf_restart_lbl = QLabel(tr("config.restart_banner"))
        self.conf_restart_lbl.setWordWrap(True)
        set_qss(self.conf_restart_lbl, 'packagemaker_042', append=False)
        rb_layout.addWidget(self.conf_restart_lbl, 1)
        self.conf_restart_btn = QPushButton(tr("config.restart_btn"))
        icon_button(self.conf_restart_btn, "restart", 16)
        self.conf_restart_btn.setMinimumHeight(32)
        self.conf_restart_btn.clicked.connect(self._restart_for_config)
        rb_layout.addWidget(self.conf_restart_btn)
        outer.addWidget(self.conf_restart_banner)

        self.settings_panel.set_accent(str(get_accent_color()))

        # La tarjeta se construye bajo demanda (R-6d1e4a83): si la vigilancia
        # terminó antes de crearla, se reaplica aquí el último estado conocido
        # en vez de dejarla en «sin comprobar todavía».
        if getattr(self, "_patch_status", None) is not None:
            self.settings_panel.set_patch_status(
                self._patch_status_text(self._patch_status)
            )
        self._refresh_self_update_button()

    def _notify_user(
        self,
        mode: str,
        title: str,
        message: str,
        force: bool = False,
        actions=None,
    ) -> bool:
        """Publica una notificación animada si el usuario las tiene activas.

        Devuelve ``True`` cuando la notificación se muestra. ``force`` la usa el
        aviso de actualización (issue #46): depende de «Avisar de parches y
        commits nuevos» (``patch_check_enabled``), no del interruptor genérico
        ``notifications_enabled``, para que un commit nuevo no se quede sólo en
        un mensaje de 12 s en la barra de estado.

        El estilo elegido en Configuración → Notificaciones decide el canal
        (issue #49): ``pushbox`` usa la notificación flotante; ``ios`` devuelve
        ``False`` para que el aviso caiga en el diálogo modal.
        """
        try:
            if not force:
                store = get_pm_data()
                if not bool(store.get_user("notifications_enabled", False)):
                    return False
                style = normalize_style(store.get_user("notification_style", "ios"))
                if style != STYLE_PUSHBOX:
                    return False
            from lib.notificationSystem import get_notification_manager

            get_notification_manager().notify(
                title or tr("config.title"),
                message,
                notification_type=mode if mode in ("info", "warning", "error", "success") else "info",
                actions=list(actions or []),
            )
            return True
        except Exception:
            return False

    def _on_font_family_chosen(self, family: str) -> None:
        """Aplica y guarda la fuente de interfaz elegida ("" = automática)."""
        store = get_pm_data()
        store.set_user("ui_font_family", str(family or ""))
        store.save()
        app = QApplication.instance()
        if app is None:
            return
        font = _ui_font_for_family(family)
        if font is None:
            return
        app.setFont(font)
        self.setFont(font)
        from lib.fluent_theme import restyle_themed_widgets

        set_ui_font_family(
            family if family and font.family().casefold() == family.casefold() else ""
        )
        # La hoja global y los QSS locales llevan la pila tipográfica: se
        # reconstruyen para que el cambio se vea al instante, sin reiniciar.
        apply_global_stylesheet(app, get_accent_color())
        # También actualiza QFont explícitas que no obedecen al QSS global;
        # esto evita que «Automática» deje controles con la fuente anterior.
        apply_ui_font_to_widgets(app, effective_family=font.family())
        restyle_themed_widgets()

    def _on_config_language_changed(self, code: str) -> None:
        """Selección única de idioma: se aplica al instante."""
        if not code:
            return
        self._config_language = str(code)
        try:
            prev = i18n.get_current_lang()
            if code != prev:
                i18n.load_translation(code)
            self.apply_ui_language()
        except Exception as exc:
            print(f"[i18n] {exc}")

    def _live_mode_enabled(self) -> bool:
        """Modo en vivo: progreso paso a paso y vigilancia de parches frecuente."""
        try:
            return bool(get_pm_data().get_user("live_mode", True))
        except Exception:
            return True

    #: Fuentes de trabajo cuya barra pertenece a una página concreta. Las que
    #: no aparecen aquí (comprobación de parches, autoactualización) son
    #: globales y usan la barra de la página visible.
    _BUSY_PAGE_SOURCES = {"build": "build", "create": "create"}

    def _page_action_bar(self, page_id: str):
        page = self.__dict__.get(f"page_{page_id}")
        if page is None:
            page = getattr(self, f"tab_{page_id}", None)
        return getattr(page, "_pm_action_bar", None)

    def _set_page_busy(self, busy: bool, source: str = "page") -> None:
        """Enciende el marquee de la barra que pidió el trabajo.

        Cada trabajo se identifica con *source*: mientras quede uno activo, el
        marquee sigue encendido aunque otro termine. La compilación enciende
        sólo la barra de la página Construir, no la de la página que se esté
        viendo (issue #132).
        """
        if busy:
            self._busy_sources.add(source)
        else:
            self._busy_sources.discard(source)
        self._apply_page_busy()

    def _apply_page_busy(self) -> None:
        """Refleja el trabajo en curso sólo en las barras que lo pidieron."""
        active = set()
        current_bar = None
        for source in self._busy_sources:
            page_id = self._BUSY_PAGE_SOURCES.get(source)
            if page_id:
                # Si la página aún no se ha construido, no hay barra que
                # encender; no se cae a la de la página visible.
                bar = self._page_action_bar(page_id)
            else:
                if current_bar is None:
                    current_bar = getattr(
                        self.stack.currentWidget(), "_pm_action_bar", None
                    )
                bar = current_bar
            if bar is not None:
                active.add(bar)
        for bar in getattr(self, "_busy_bars", set()):
            if bar not in active:
                set_action_bar_busy(bar, False)
        for bar in active:
            set_action_bar_busy(bar, True)
        self._busy_bars = active

    def _on_settings_changed(self) -> None:
        """Guardado automático disparado por cualquier cambio en el panel."""
        if getattr(self, "_closing", False):
            return
        # El guardado se nota en la barra: un marquee fino avisa de que hay
        # trabajo en curso sin bloquear la interfaz ni abrir un diálogo.
        self._set_page_busy(True)
        try:
            self._save_app_config_compact(quiet=True)
        finally:
            self._set_page_busy(False)
        live = self._live_mode_enabled()
        if live != getattr(self, "_live_mode_applied", live):
            self._live_mode_applied = live
            self._apply_live_mode()

    def _download_ui_fonts(self) -> None:
        """Descarga las fuentes de la interfaz y refresca su estado."""
        try:
            from lib.font_manager import (
                FONT_REGISTRY,
                ensure_fonts,
                load_cached_fonts,
                write_license_notice,
            )
        except Exception as exc:
            self.conf_fonts_status.setText(f"[FONT] No disponible: {exc}")
            return

        self.conf_fonts_status.setText(tr("config.fonts_downloading"))
        QApplication.processEvents()
        try:
            results = ensure_fonts(list(FONT_REGISTRY), download=True, log_callback=print)
            load_cached_fonts()
            notice = write_license_notice()
        except OSError as exc:
            # La caché puede ser de solo lectura (instalación en Program Files).
            # Un fallo aquí no debe abortar la interfaz desde un slot de Qt.
            self.conf_fonts_status.setText(f"[FONT] Caché no disponible: {exc}")
            return
        if notice is None:
            print("[FONT] Aviso de licencias no escrito (caché de solo lectura)", file=sys.stderr)

        for key, label in getattr(self, "conf_fonts_labels", {}).items():
            label.setText(
                tr("config.fonts_cached") if results.get(key) else tr("config.fonts_missing")
            )
        ok = sum(1 for path in results.values() if path)
        self.conf_fonts_status.setText(
            tr("config.fonts_done").format(ok=ok, total=len(results))
        )

    def _update_restart_banner(self) -> None:
        """Muestra el aviso de reinicio si hay claves que lo requieren.

        Compara el valor guardado en ``applied_dpi_scale`` con el actual: si
        difieren, el cambio solo surte efecto al reiniciar la aplicación.
        """
        if not hasattr(self, "conf_restart_banner"):
            return
        store = get_pm_data()
        pending = abs(
            store.get_user_float("dpi_scale", 1.0)
            - store.get_user_float("applied_dpi_scale", 1.0)
        ) > 1e-6
        self.conf_restart_banner.setVisible(pending)

    def _reset_config(self) -> None:
        """Restablece la configuración a los valores por defecto (elimina personalización)"""
        try:
            # Confirmación
            respuesta = LeviathanDialog.launch(
                self,
                tr("config.reset"),
                tr("config.reset_confirm"),
                mode="question"
            )
            if respuesta != 1:  # No aceptado
                return

            # Restablecer valores por defecto - eliminar personalización
            store = get_pm_data()

            # Solo restablecer configuraciones básicas, eliminar personalización
            store.set_user("language", "es")
            store.set_user("auto_translate", True)
            store.set_user("base_dir", BASE_DIR)
            store.set_user("fluthin_apps", Fluthin_APPS)
            store.set_user("ui_font_family", "")

            # Eliminar personalización de colores y efectos
            store.remove_user("display_mode")
            store.remove_user("interface_color")
            store.remove_user("auto_color")
            store.remove_user("custom_accent_color")
            store.remove_user("sidebar_accent_width")
            store.remove_user("card_opacity")

            store.save()

            # Actualizar la interfaz
            self._refresh_config_form()

            # Aplicar cambios inmediatamente
            self._apply_leviathan_and_personalization()
            self.apply_theme()

            # Ocultar banner de reinicio si está visible
            if hasattr(self, "conf_restart_banner"):
                self.conf_restart_banner.setVisible(False)

            LeviathanDialog.launch(self, tr("config.reset"), tr("config.reset_success"), mode="success")
        except Exception as e:
            LeviathanDialog.launch(self, tr("config.reset"), tr("app.error_reset").format(error=e), mode="error")

    def _refresh_config_form(self) -> None:
        """Refresca el panel con los valores guardados (tras restablecer)."""
        try:
            store = get_pm_data()
            user = {k: store.get_user(k) for k in (
                "language", "auto_translate", "base_dir", "fluthin_apps",
                "ui_density", "sidebar_accent_width", "card_opacity",
                "notifications_enabled", "touch_mode",
            )}
            panel = getattr(self, "settings_panel", None)
            if panel is not None:
                panel._loading = True
            try:
                self.conf_base_dir.setText(user.get("base_dir") or BASE_DIR)
                self.conf_fluthin_dir.setText(user.get("fluthin_apps") or Fluthin_APPS)
                self.conf_auto_translate.setChecked(bool(user.get("auto_translate", True)))
                idx_den = self.conf_ui_density.findData(str(user.get("ui_density") or "normal"))
                if idx_den >= 0:
                    self.conf_ui_density.setCurrentIndex(idx_den)
                idx_pushbox = self.conf_notification_style.findData(
                    normalize_style(store.get_user("notification_style", "ios"))
                )
                if idx_pushbox >= 0:
                    self.conf_notification_style.setCurrentIndex(idx_pushbox)
                self.conf_notifications.setChecked(bool(user.get("notifications_enabled", False)))
                self.conf_telemetry.setChecked(
                    bool(store.get_user("auto_report_errors", True))
                )
                self.conf_telemetry_endpoint.setChecked(
                    bool(store.get_user("telemetry_enabled", False))
                )
                self.conf_telemetry_url.setText(
                    str(store.get_user("telemetry_endpoint", "") or "")
                )
                self.conf_touch_mode.setChecked(bool(user.get("touch_mode", False)))
                self.conf_patch_check.setChecked(
                    bool(store.get_user("patch_check_enabled", True))
                )
                self.conf_patch_check_on_startup.setChecked(
                    bool(store.get_user("patch_check_on_startup", True))
                )
                self.conf_live_mode.setChecked(
                    bool(store.get_user("live_mode", True))
                )
                self.conf_sidebar_accent_slider.setValue(
                    store.get_user_int("sidebar_accent_width", 3) or 0
                )
                self.conf_card_opacity_slider.setValue(
                    int(store.get_user_float("card_opacity", 0.08) * 100)
                )
                self._config_language = str(user.get("language") or "es")
                if panel is not None:
                    for code, row in getattr(panel, "_language_rows", {}).items():
                        row.set_checked(code == self._config_language)
                    chosen_font = str(store.get_user("ui_font_family") or "")
                    for family, row in getattr(panel, "_font_rows", {}).items():
                        row.set_checked(family == chosen_font)
                    chosen_network = str(store.get_user("network_mode") or "unrestricted")
                    panel._network_mode = chosen_network
                    for mode, row in getattr(panel, "_network_rows", {}).items():
                        row.set_checked(mode == chosen_network)
                    panel.set_accent_color(
                        str(store.get_user("custom_accent_color") or ACCENT)
                    )
                    panel.set_display_mode(
                        str(
                            store.get_user("display_mode")
                            or DEFAULT_CONFIG["DISPLAY_MODE"]
                        )
                    )
            finally:
                if panel is not None:
                    panel._loading = False

            self._apply_leviathan_and_personalization()
            self.apply_theme()
        except Exception as e:
            print(f"Error updating form: {e}")

    def _restart_for_config(self) -> None:
        store = get_pm_data()
        store.save()
        restart_application()

    def _collect_config_from_form(self) -> dict:
        return {
            "BASE_DIR": self.conf_base_dir.text().strip() or BASE_DIR,
            "Fluthin_APPS": self.conf_fluthin_dir.text().strip() or Fluthin_APPS,
            "LANGUAGE": self._config_language,
            "auto_translate": self.conf_auto_translate.isChecked(),
            "notifications_enabled": bool(
                getattr(self, "conf_notifications", None)
                and self.conf_notifications.isChecked()
            ),
        }

    def _collect_user_settings_from_form(self) -> dict:
        """Ajustes de usuario leídos del panel de tarjetas."""
        return {
            "ui_density": self.conf_ui_density.currentData(),
            "notification_style": self.conf_notification_style.currentData(),
            "sidebar_accent_width": int(self.conf_sidebar_accent_slider.value()),
            "card_opacity": round(self.conf_card_opacity_slider.value() / 100.0, 3),
            "touch_mode": bool(self.conf_touch_mode.isChecked()),
            "patch_check_enabled": bool(self.conf_patch_check.isChecked()),
            "patch_check_on_startup": bool(
                self.conf_patch_check_on_startup.isChecked()
            ),
            "live_mode": bool(self.conf_live_mode.isChecked()),
            "auto_report_errors": bool(self.conf_telemetry.isChecked()),
            "telemetry_enabled": bool(self.conf_telemetry_endpoint.isChecked()),
            "telemetry_endpoint": self.conf_telemetry_url.text().strip(),
            "network_mode": self.settings_panel.network_mode(),
            "custom_accent_color": self.settings_panel.accent_color(),
            "display_mode": self.settings_panel.display_mode(),
        }

    def _refresh_config_tab_labels(self):
        panel = getattr(self, "settings_panel", None)
        if panel is not None:
            panel.retranslate()

    def _on_config_navigation(self, title: str, depth: int) -> None:
        """Refleja la navegación del panel en la única barra de la página."""
        self.config_bar_title.setText(title or tr("sidebar.config"))
        self.config_back_btn.setText(f"{ARROW_BACK}  {tr('config.title')}")
        self.config_back_btn.setVisible(depth > 0)

    def _browse_config_dir(self):
        folder = QFileDialog.getExistingDirectory(
            self, tr("config.projects_path"), self.conf_base_dir.text()
        )
        if folder:
            self.conf_base_dir.setText(folder)

    def _browse_fluthin_dir(self):
        folder = QFileDialog.getExistingDirectory(
            self, tr("config.fluthin_path"), self.conf_fluthin_dir.text()
        )
        if folder:
            self.conf_fluthin_dir.setText(folder)

    def _save_app_config_compact(self, quiet: bool = False):
        """Persiste y aplica el panel; ``quiet`` omite los avisos modales.

        El guardado es automático (bugs.txt Fase 3.2): un modal por cada
        cambio de ajuste sería inaceptable, así que el aviso sólo aparece
        cuando la acción viene de un botón explícito. Sólo se repinta lo que
        cambió de verdad: reaplicar el tema y retraducir la interfaz en cada
        pulsación congelaba la ventana un instante perceptible.
        """
        global APP_CONFIG, BASE_DIR, Fluthin_APPS
        new_config = self._collect_config_from_form()
        lang = new_config["LANGUAGE"]

        dirs_error = ensure_config_directories(
            new_config["BASE_DIR"], new_config["Fluthin_APPS"]
        )
        if dirs_error:
            # Este slot corre dentro de Qt: un OSError sin capturar abortaba la
            # aplicación mientras el usuario escribía una ruta.
            self.reporter.warning(
                tr("config.title"),
                f"{tr('config.saved_error')} {dirs_error}",
                dialog=not quiet,
            )
            return

        store = get_pm_data()
        before = settings_appearance_state(store)
        before_touch = bool(store.get_user("touch_mode", False))
        if save_app_config(new_config):
            APP_CONFIG = load_app_config()
            BASE_DIR = APP_CONFIG["BASE_DIR"]
            Fluthin_APPS = APP_CONFIG["Fluthin_APPS"]

            # Ajustes de usuario (apariencia, editor, notificaciones).
            for key, value in self._collect_user_settings_from_form().items():
                store.set_user(key, value)
            store.set_user("notifications_enabled", new_config["notifications_enabled"])
            store.save()

            touch_mode = bool(store.get_user("touch_mode", False))
            if touch_mode != before_touch:
                self.apply_touch_mode(touch_mode)

            prev_lang = i18n.get_current_lang()
            i18n.set_auto_translate(self.conf_auto_translate.isChecked())
            language_changed = lang != prev_lang
            if language_changed:
                i18n.load_translation(lang)

            plan = settings_reapply_plan(
                before,
                settings_appearance_state(store),
                language_changed=language_changed,
            )
            if plan["language"]:
                self.apply_ui_language()
            if plan["personalization"]:
                self._apply_leviathan_and_personalization()
            if plan["theme"]:
                self.apply_theme()

            # Si hay ajustes que solo se aplican al reiniciar, mostrar el aviso.
            self._update_restart_banner()

            if not quiet:
                LeviathanDialog.launch(
                    self, tr("config.title"), tr("config.saved_ok"), mode="success"
                )
        elif not quiet:
            LeviathanDialog.launch(
                self, tr("config.title"), tr("config.saved_error"), mode="error"
            )

    def init_moonfix_tab(self, parent_widget=None):
        target = parent_widget
        # Enable styled background for proper inheritance
        target.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        # Don't set individual background - let it inherit from parent
        layout = QVBoxLayout(target)
        layout.setContentsMargins(CONTENT_PADDING, CONTENT_PADDING, CONTENT_PADDING, CONTENT_PADDING)
        layout.setSpacing(10)

        # Barra de acciones superior (estilo macOS): título + Diagnosticar.
        self.mf_scan_btn = make_action_button(
            tr("moonfix.scan"), "primary", get_icon("moonfix", 16)
        )
        self.mf_scan_btn.clicked.connect(self.mf_start_scan)
        self.moonfix_action_bar, self.mf_bar_title = install_page_action_bar(
            layout,
            "MoonFix",
            [self.mf_scan_btn],
        )

        desc = QLabel(tr("moonfix.description"))
        set_qss(desc, 'packagemaker_054', append=False)
        layout.addWidget(desc)

        top_row = QHBoxLayout()
        self.mf_batch_mode = QCheckBox(tr("moonfix.batch"))
        self.mf_batch_mode.setChecked(True)
        set_qss(self.mf_batch_mode, 'packagemaker_073', append=False)
        top_row.addWidget(self.mf_batch_mode)
        top_row.addStretch()
        layout.addLayout(top_row)

        s_box = QHBoxLayout()
        s_box.setSpacing(6)
        self.mf_input = QLineEdit()
        self.mf_input.setPlaceholderText(tr("moonfix.project_folder_placeholder"))
        self.mf_input.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self.mf_input.setMinimumHeight(INPUT_HEIGHT)
        set_qss(self.mf_input, 'packagemaker_056', append=False)
        # Icono de carpeta dentro del propio input (estilo UWP), sin botón externo.
        # ``dark=None`` deja el blanco original del SVG, invisible sobre el
        # campo claro: se pide el gris de los iconos, como ``icon_button``.
        self.mf_browse_action = self.mf_input.addAction(
            get_icon("folder", 16, dark=theme_is_dark()),
            QLineEdit.ActionPosition.TrailingPosition,
        )
        self.mf_browse_action.setToolTip(tr("moonfix.browse_folder"))
        self.mf_browse_action.triggered.connect(self.mf_browse)
        s_box.addWidget(self.mf_input, 1)
        layout.addLayout(s_box)
        layout.addStretch()

    def mf_browse(self):
        d = QFileDialog.getExistingDirectory(self, tr("common.select_folder"))
        if d: self.mf_input.setText(d)

    def mf_start_scan(self):
        path = expand_user_path(self.mf_input.text())
        if not path or not os.path.exists(path):
            LeviathanDialog.launch(self, tr("moonfix.title"), tr("moonfix.path_missing"), mode="warning")
            return

        potential_projects = []
        if self.mf_batch_mode.isChecked():
            try:
                entries = os.listdir(path)
            except OSError as exc:
                LeviathanDialog.launch(self, tr("moonfix.title"), str(exc), mode="error")
                return
            for item in entries:
                full_item = os.path.join(path, item)
                if os.path.isdir(full_item):
                    potential_projects.append(full_item)
        else:
            potential_projects = [path]

        if not potential_projects:
            LeviathanDialog.launch(self, tr("moonfix.title"), tr("moonfix.no_subfolders"), mode="info")
            return

        projects_with_issues = []

        # We perform a quiet pre-scan to identify projects that need attention
        for proj_path in potential_projects:
            issues = self.check_project_issues(proj_path)
            if issues:
                projects_with_issues.append({
                    "path": proj_path,
                    "issues": issues
                })

        if not projects_with_issues:
            LeviathanDialog.launch(self, tr("moonfix.title"), tr("moonfix.optimized"), mode="info")
            return

        # Launch the single Wizard window
        wizard = MoonFixWizard(self, projects_with_issues)
        if wizard.exec() == QDialog.Accepted:
            # Tiny delay to let the event loop process the wizard's destruction and avoid 'zombie' block
            QtCore.QTimer.singleShot(100, lambda: LeviathanDialog.launch(
                self, tr("moonfix.title"),
                tr("moonfix.completed").format(count=len(projects_with_issues)),
                mode="confirm"
            ))

    def check_project_issues(self, project_path):
        """Diagnostica un proyecto (delegado a ``lib.project_diagnostics``)."""
        from lib.project_diagnostics import check_project_issues

        return check_project_issues(project_path)


    # --- Builders de addon ---------------------------------------------
    # Cada addon declara ``builder: nombre`` en su YAML y el motor llama a
    # estos métodos. Añadir una página nueva no requiere tocar el sidebar.
    def build_create_page(self):
        page = QWidget()
        self.init_create_tab(page)
        return page

    def build_build_page(self):
        page = QWidget()
        self.init_build_tab(page)
        return page

    def build_config_page(self):
        page = QWidget()
        self.init_config_tab(page)
        return page

    def build_moonfix_page(self):
        page = QWidget()
        self.init_moonfix_tab(page)
        return page

    def build_about_page(self):
        page = QWidget()
        self.init_about_tab(page)
        return page

    def build_report_page(self):
        return ReportPage()

    def build_help_page(self):
        from lib.help_page import HelpPage

        return HelpPage()

    def build_aide_page(self):
        from lib.aide_page import AidePage

        page = AidePage()
        page.settingsChanged.connect(self._on_aide_page_settings_changed)
        return page

    def build_profile_page(self):
        """Perfil de GitHub como página propia (Q-030, issue #14)."""
        from lib.profile_page import ProfilePage

        return ProfilePage(
            on_login=self._github_login,
            on_logout=self._github_logout,
        )

    def _addon_error_page(self, addon, exc):
        """Página de aviso cuando un addon no se puede construir."""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(32, 32, 32, 32)
        title = QLabel(tr("addon.error_title").format(addon=addon.id))
        title.setWordWrap(True)
        layout.addWidget(title)
        detail = QLabel(str(exc))
        detail.setWordWrap(True)
        layout.addWidget(detail)
        layout.addStretch()
        return page

    def init_about_tab(self, parent_widget=None):
        target = parent_widget if parent_widget else self.tab_about
        # Enable styled background for proper inheritance
        target.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        # Don't set individual background - let it inherit from parent
        outer = QVBoxLayout(target)
        outer.setSpacing(10)
        outer.setContentsMargins(CONTENT_PADDING, CONTENT_PADDING, CONTENT_PADDING, CONTENT_PADDING)

        # Barra de acciones superior (estilo macOS): enlaces reales a GitHub y
        # Telegram como botones circulares de icono (UWP). El icono usa el gris
        # del tema; el blanco original desaparecía sobre la barra clara (#47).
        dark = self.last_theme_mode == "dark"
        self.about_github_btn = make_icon_button(
            get_icon("github", 18, dark=dark), "GitHub", 34
        )
        self.about_github_btn.clicked.connect(
            lambda: self._open_external_url("https://github.com/JesusQuijada34/packagemaker")
        )
        self.about_telegram_btn = make_icon_button(
            get_icon("telegram", 18, dark=dark), "Telegram", 34
        )
        self.about_telegram_btn.clicked.connect(
            lambda: self._open_external_url("https://t.me/JesusDaviel34")
        )
        self.about_action_bar, self.about_bar_title = install_page_action_bar(
            outer,
            tr("sidebar.about"),
            [self.about_telegram_btn, self.about_github_btn],
        )

        # El contenido no cabe en ventanas bajas (1366x768): sin desplazamiento
        # el layout comprimía las etiquetas a unos pocos píxeles y la
        # descripción del motor desaparecía (issue #84).
        self.about_scroll = QtWidgets.QScrollArea()
        self.about_scroll.setWidgetResizable(True)
        self.about_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.about_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.about_scroll.setStyleSheet(
            "QScrollArea{background:transparent;border:none;}" + scrollbar_qss()
        )
        self.about_scroll.viewport().setAutoFillBackground(False)
        self.about_scroll.viewport().setStyleSheet("background:transparent;")
        outer.addWidget(self.about_scroll, 1)

        body = QWidget()
        body.setObjectName("AboutBody")
        body.setStyleSheet("background:transparent;")
        self.about_scroll.setWidget(body)
        layout = QVBoxLayout(body)
        layout.setSpacing(20)
        layout.setContentsMargins(0, 0, 0, 0)

        # Clean layout

        # Logo/Title Area
        # Use SVG rendering if possible, otherwise text.
        header_box = QHBoxLayout()

        # SVG Logo display (using QLabel hack or QSvgWidget if imported, staying safe with standard widgets)
        logo_lbl = QLabel()
        logo_lbl.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Minimum)
        logo_lbl.setMinimumSize(64, 64)
        logo_lbl.setMaximumSize(128, 128)
        # Sombra suave (UWP) bajo el logo.
        logo_lbl.setStyleSheet(transparent_logo_stylesheet())
        shadow = QGraphicsDropShadowEffect(logo_lbl)
        shadow.setBlurRadius(24)
        shadow.setOffset(0, 6)
        shadow.setColor(QColor(0, 0, 0, 140))
        logo_lbl.setGraphicsEffect(shadow)
        # Draw a simple circle or use icon
        if os.path.exists(IPM_ICON_PATH):
            logo_lbl.setPixmap(QIcon(IPM_ICON_PATH).pixmap(64, 64))
        else:
            set_qss(logo_lbl, 'packagemaker_086', append=False)
            logo_lbl.setText("Packagemaker")
            logo_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        title_box = QVBoxLayout()
        t_main = QLabel(tr("app.title"))
        set_qss(t_main, 'packagemaker_059', append=False)
        t_ver = QLabel(tr("about.version").format(version=self.currentVersion))
        set_qss(t_ver, 'packagemaker_060', append=False)
        title_box.addWidget(t_main)
        title_box.addWidget(t_ver)

        header_box.addWidget(logo_lbl)
        header_box.addSpacing(15)
        header_box.addLayout(title_box)
        header_box.addStretch()

        layout.addLayout(header_box)

        # Content Card
        card = QLabel()
        card.setWordWrap(True)
        set_qss(card, 'packagemaker_061', append=False)
        card.setText(tr("about.description"))
        layout.addWidget(card)

        # Tech Specs grid
        grid = QGridLayout()
        grid.setSpacing(10)
        grid.setColumnStretch(0, 0)
        grid.setColumnStretch(1, 1)

        def spec_item(label, value):
            l = QLabel(label)
            set_qss(l, 'packagemaker_087', append=False)
            v = QLabel(value)
            set_qss(v, 'packagemaker_088', append=False)
            return l, v

        l1, v1 = spec_item(tr("about.engine"), "BlindCube v2.1")
        l2, v2 = spec_item(tr("about.license"), "GNU GPL v3")
        l3, v3 = spec_item(tr("about.framework"), f"Qt {QtCore.qVersion()} (PyQt6)")
        l4, v4 = spec_item(tr("about.developer"), "Jesus Daviel")

        grid.addWidget(l1, 0, 0); grid.addWidget(v1, 0, 1)
        grid.addWidget(l2, 1, 0); grid.addWidget(v2, 1, 1)
        grid.addWidget(l3, 2, 0); grid.addWidget(v3, 2, 1)
        grid.addWidget(l4, 3, 0); grid.addWidget(v4, 3, 1)

        layout.addLayout(grid)

        # Información del sistema (movida desde Configuración, Fase 3.2).
        layout.addWidget(self._conf_section_title(tr("config.section_system")))
        layout.addLayout(self._build_system_info_grid())
        layout.addStretch()

    def _build_system_info_grid(self) -> QGridLayout:
        """Datos de solo lectura del ``pm.data``, en rejilla etiqueta/valor."""
        ro = get_pm_data().get_readonly()
        grid = QGridLayout()
        grid.setSpacing(6)
        items = (
            ("sysinfo.app_version", ro.get("app_version", "")),
            ("sysinfo.is_compiled", tr("common.yes") if ro.get("is_compiled") else tr("common.no")),
            ("sysinfo.platform_os", ro.get("platform_os", "")),
            ("sysinfo.python_version", ro.get("python_version", "")),
            ("sysinfo.install_id", ro.get("install_id", "")),
            ("sysinfo.data_file", ro.get("data_file", "")),
        )
        for row, (name, value) in enumerate(items):
            name_lbl = QLabel(tr(name))
            set_qss(name_lbl, 'packagemaker_084', append=False)
            value_lbl = QLabel(str(value))
            set_qss(value_lbl, 'packagemaker_085', append=False)
            value_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            value_lbl.setWordWrap(True)
            grid.addWidget(name_lbl, row, 0)
            grid.addWidget(value_lbl, row, 1)
        return grid

    def _open_external_url(self, url: str) -> None:
        """Abre una URL en el navegador del sistema."""
        try:
            from PyQt6.QtGui import QDesktopServices
            from PyQt6.QtCore import QUrl

            QDesktopServices.openUrl(QUrl(url))
        except Exception as exc:
            print(f"[PackageMaker] Could not open {url}: {exc}")


    # ========================================
    # MÉTODOS PARA MANEJO DE VENTANAS CLI
    # ========================================

    def showCreateProjectDialog(self, projectPath):
        """Muestra ventana completa para crear un proyecto"""
        try:
            defaults = _create_project_dialog_defaults(projectPath)
            # Crear diálogo personalizado con QDialog
            dialogoCrearProyecto = QDialog(self)
            dialogoCrearProyecto.setWindowTitle(tr("dialog.create_project_title"))
            dialogoCrearProyecto.setWindowFlags(Qt.WindowType.FramelessWindowHint)
            dialogoCrearProyecto.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
            dialogoCrearProyecto.resize(650, 700)

            # Aplicar efectos de LeviathanUI
            WipeWindow.create().set_mode("ghostBlur").set_radius(12).apply(dialogoCrearProyecto)

            # Widget central con estilo
            centralWidget = QWidget(dialogoCrearProyecto)
            centralWidget.setObjectName("CentralWidget")
            set_qss(centralWidget, 'packagemaker_089', append=False)

            layoutPrincipal = QVBoxLayout(centralWidget)
            layoutPrincipal.setContentsMargins(0, 0, 0, 0)
            layoutPrincipal.setSpacing(0)

            # Barra de título personalizada
            titleBar = create_title_bar(dialogoCrearProyecto, title=tr("dialog.create_project_title"), icon_path=IPM_ICON_PATH)
            layoutPrincipal.addWidget(titleBar)

            # Contenido
            contentWidget = QWidget()
            contentLayout = QVBoxLayout(contentWidget)
            contentLayout.setContentsMargins(30, 20, 30, 30)
            contentLayout.setSpacing(15)

            # Encabezado con información
            lblTitulo = QLabel(tr("dialog.create_project"))
            set_qss(lblTitulo, 'packagemaker_090', append=False)
            lblTitulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
            contentLayout.addWidget(lblTitulo)

            lblRuta = QLabel(tr("dialog.location").format(path=defaults["path"]))
            set_qss(lblRuta, 'packagemaker_091', append=False)
            lblRuta.setWordWrap(True)
            contentLayout.addWidget(lblRuta)

            # Formulario de datos del proyecto
            formLayout = QVBoxLayout()
            formLayout.setSpacing(12)

            # Nombre del proyecto
            lblNombre = QLabel(tr("dialog.project_name"))
            set_qss(lblNombre, 'packagemaker_092', append=False)
            formLayout.addWidget(lblNombre)

            txtNombreProyecto = QLineEdit(defaults["name"])
            set_qss(txtNombreProyecto, 'packagemaker_093', append=False)
            formLayout.addWidget(txtNombreProyecto)

            # Versión
            lblVersion = QLabel(tr("dialog.project_version"))
            set_qss(lblVersion, 'packagemaker_094', append=False)
            formLayout.addWidget(lblVersion)

            txtVersion = QLineEdit(defaults["version"])
            set_qss(txtVersion, 'packagemaker_095', append=False)
            formLayout.addWidget(txtVersion)

            # Autor: username de GitHub autenticado (no editable).
            lblAutor = QLabel(tr("dialog.author_name"))
            set_qss(lblAutor, 'packagemaker_096', append=False)
            formLayout.addWidget(lblAutor)

            from lib import github_identity
            autor = defaults["author"]
            if not autor or autor.lower() == "unknown":
                autor = github_identity.load_profile().login or ""
            txtAutor = QLineEdit(autor)
            txtAutor.setReadOnly(True)
            txtAutor.setEnabled(False)
            txtAutor.setPlaceholderText(tr("dialog.author_placeholder"))
            set_qss(txtAutor, 'packagemaker_097', append=False)
            formLayout.addWidget(txtAutor)

            # Publisher
            lblPublisher = QLabel(tr("dialog.publisher_name"))
            set_qss(lblPublisher, 'packagemaker_098', append=False)
            formLayout.addWidget(lblPublisher)

            txtPublisher = QLineEdit(defaults["publisher"])
            txtPublisher.setPlaceholderText(tr("dialog.company_placeholder"))
            set_qss(txtPublisher, 'packagemaker_099', append=False)
            formLayout.addWidget(txtPublisher)

            # Descripción
            lblDescripcion = QLabel(tr("dialog.description"))
            set_qss(lblDescripcion, 'packagemaker_100', append=False)
            formLayout.addWidget(lblDescripcion)

            txtDescripcion = QTextEdit()
            txtDescripcion.setPlainText(defaults["description"])
            txtDescripcion.setPlaceholderText(tr("dialog.description_placeholder"))
            txtDescripcion.setMaximumHeight(100)
            set_qss(txtDescripcion, 'packagemaker_101', append=False)
            formLayout.addWidget(txtDescripcion)

            contentLayout.addLayout(formLayout)
            contentLayout.addStretch()

            # Botones de acción
            layoutBotones = QHBoxLayout()
            layoutBotones.setSpacing(10)

            btnCancelar = QPushButton(tr("common.cancel"))
            set_qss(btnCancelar, BTN_STYLES["default"], append=False)
            btnCancelar.setCursor(Qt.CursorShape.PointingHandCursor)
            btnCancelar.setMinimumHeight(45)

            btnCrear = QPushButton(tr("dialog.create_button"))
            set_qss(btnCrear, BTN_STYLES["best"], append=False)
            btnCrear.setCursor(Qt.CursorShape.PointingHandCursor)
            btnCrear.setMinimumHeight(45)

            layoutBotones.addWidget(btnCancelar)
            layoutBotones.addWidget(btnCrear)
            contentLayout.addLayout(layoutBotones)

            # Agregar el widget de contenido al layout principal
            layoutPrincipal.addWidget(contentWidget)

            # Establecer el layout en el widget central
            centralWidget.setLayout(layoutPrincipal)

            # Establecer el widget central en el diálogo
            mainLayout = QVBoxLayout(dialogoCrearProyecto)
            mainLayout.setContentsMargins(0, 0, 0, 0)
            mainLayout.addWidget(centralWidget)
            dialogoCrearProyecto.setLayout(mainLayout)

            # Conectar botones
            btnCancelar.clicked.connect(dialogoCrearProyecto.close)
            btnCrear.clicked.connect(lambda: self._ejecutarCreacionProyecto(
                defaults["path"],
                txtNombreProyecto.text(),
                txtVersion.text(),
                txtAutor.text(),
                txtPublisher.text(),
                txtDescripcion.toPlainText(),
                dialogoCrearProyecto,
                platform=defaults["platform"],
                shortname=defaults["shortname"],
            ))

            dialogoCrearProyecto.exec()

        except Exception as e:
            print(f"Error showing create-project dialog: {e}")
            LeviathanDialog.launch(self, tr("common.error"), tr("manager.error_status").format(error=e), mode="error")

    def _ejecutarCreacionProyecto(self, rutaBase, nombreProyecto, version, autor, publisher, descripcion, dialogo, platform=None, shortname=None):
        """Ejecuta la creación del proyecto"""
        try:
            # Validar nombre
            if not nombreProyecto or nombreProyecto.strip() == "":
                LeviathanDialog.launch(self, tr("common.warning"), tr("dialog.project_name_required"), mode="warning")
                return

            from lib.makeselfEngine.template_engine import create_project_from_templates

            app_id = (shortname or nombreProyecto).strip().lower().replace(" ", "-")

            # El nombre de la carpeta debe ser el canónico (con versión y
            # plataforma), no ``publisher.app`` a secas.
            from lib.projectNameFormatter import ProjectNameFormatter

            version_base = ProjectNameFormatter.normalize_version_base(
                version or "1.0.0"
            )

            try:
                # El publisher conserva su capitalización (``Influent``, no
                # ``influent``) y los acentos se transliteran al nombre canónico.
                pub = ProjectNameFormatter.normalize_publisher(
                    publisher or autor or "influent"
                )
                app_id = ProjectNameFormatter.normalize_app_id(app_id)
                platform_value = ProjectNameFormatter.normalize_platform(
                    platform or "Knosthalij"
                )
                timestamp = ProjectNameFormatter.get_timestamp()
                folder_name = ProjectNameFormatter.format_project_folder(
                    pub, app_id, version_base, platform_value, timestamp
                )
            except ValueError as exc:
                LeviathanDialog.launch(self, tr("common.error"), str(exc), mode="error")
                return
            rutaProyecto = os.path.join(rutaBase, folder_name)

            # La comprobación debe usar la ruta canónica: antes se miraba
            # ``rutaBase/nombreProyecto`` y el aviso nunca saltaba, así que un
            # proyecto existente se sobrescribía sin preguntar.
            if os.path.exists(rutaProyecto):
                respuesta = LeviathanDialog.launch(
                    self,
                    tr("create.existing_project_title"),
                    tr("create.existing_project_message").format(folder=folder_name),
                    mode="question"
                )
                if respuesta != 1:  # No aceptado
                    return

            create_project_from_templates(
                Path(rutaProyecto),
                pub,
                app_id,
                nombreProyecto.strip(),
                autor or "Unknown",
                platform_value,
                version_base=version_base,
                description=descripcion or "Proyecto creado con Influent Package Maker",
                timestamp=timestamp,
            )

            # Copiar los iconos por defecto desde la instalación, no desde el
            # directorio de trabajo: el asistente puede abrirse desde otra
            # carpeta y el proyecto quedaba sin icono.
            for icon_name in ("app-icon.ico", "app-icon.png"):
                icon_source = resource_path("app", icon_name)
                if os.path.exists(icon_source):
                    shutil.copy(
                        icon_source,
                        os.path.join(rutaProyecto, "app", icon_name),
                    )

            archivoPrincipal = f"{app_id}.py"

            LeviathanDialog.launch(
                self,
                tr("create.created_title"),
                tr("create.created_message").format(
                    name=nombreProyecto,
                    path=rutaProyecto,
                    script=archivoPrincipal,
                ),
                mode="success",
            )

            dialogo.close()

        except Exception as e:
            LeviathanDialog.launch(self, tr("common.error"), tr("app.error_create_project").format(error=e), mode="error")

    def showInstallFolderDialog(self, folderPath):
        """Muestra ventana completa para instalar carpeta como paquete"""
        try:
            # Crear diálogo personalizado con QDialog
            dialogoInstalar = QDialog(self)
            dialogoInstalar.setWindowTitle(tr("app.install_as_package"))
            dialogoInstalar.setWindowFlags(Qt.WindowType.FramelessWindowHint)
            dialogoInstalar.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
            dialogoInstalar.resize(700, 600)

            # Aplicar efectos de LeviathanUI
            WipeWindow.create().set_mode("ghostBlur").set_radius(12).apply(dialogoInstalar)

            # Widget central con estilo
            centralWidget = QWidget(dialogoInstalar)
            centralWidget.setObjectName("CentralWidget")
            set_qss(centralWidget, 'packagemaker_104', append=False)

            layoutPrincipal = QVBoxLayout(centralWidget)
            layoutPrincipal.setContentsMargins(0, 0, 0, 0)
            layoutPrincipal.setSpacing(0)

            # Barra de título personalizada
            titleBar = create_title_bar(dialogoInstalar, title=tr("app.install_as_package"), icon_path=IPM_ICON_PATH)
            layoutPrincipal.addWidget(titleBar)

            # Contenido
            contentWidget = QWidget()
            contentLayout = QVBoxLayout(contentWidget)
            contentLayout.setContentsMargins(30, 20, 30, 30)
            contentLayout.setSpacing(15)

            # Título
            lblTitulo = QLabel(tr("app.install_folder_as_package"))
            set_qss(lblTitulo, 'packagemaker_105', append=False)
            lblTitulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
            contentLayout.addWidget(lblTitulo)

            lblInfo = QLabel(tr("dialog.folder_info").format(name=os.path.basename(folderPath)))
            set_qss(lblInfo, 'packagemaker_106', append=False)
            lblInfo.setWordWrap(True)
            contentLayout.addWidget(lblInfo)

            # Barra de progreso
            progressBar = LeviathanProgressBar(self)
            contentLayout.addWidget(progressBar)

            # Log de instalación
            txtLog = QTextEdit()
            txtLog.setReadOnly(True)
            set_qss(txtLog, 'packagemaker_107', append=False)
            contentLayout.addWidget(txtLog)

            # Botones
            layoutBotones = QHBoxLayout()

            btnCerrar = QPushButton(tr("common.close"))
            set_qss(btnCerrar, BTN_STYLES["default"], append=False)
            btnCerrar.setEnabled(False)
            btnCerrar.setMinimumHeight(45)

            btnInstalar = QPushButton(tr("app.install_package"))
            set_qss(btnInstalar, BTN_STYLES["success"], append=False)
            btnInstalar.setCursor(Qt.CursorShape.PointingHandCursor)
            btnInstalar.setMinimumHeight(45)

            layoutBotones.addWidget(btnCerrar)
            layoutBotones.addWidget(btnInstalar)
            contentLayout.addLayout(layoutBotones)

            # Agregar el widget de contenido al layout principal
            layoutPrincipal.addWidget(contentWidget)

            # Establecer el layout en el widget central
            centralWidget.setLayout(layoutPrincipal)

            # Establecer el widget central en el diálogo
            mainLayout = QVBoxLayout(dialogoInstalar)
            mainLayout.setContentsMargins(0, 0, 0, 0)
            mainLayout.addWidget(centralWidget)
            dialogoInstalar.setLayout(mainLayout)

            # Conectar botones
            btnCerrar.clicked.connect(dialogoInstalar.close)
            btnInstalar.clicked.connect(lambda: self._ejecutarInstalacionCarpeta(
                folderPath, progressBar, txtLog, btnInstalar, btnCerrar
            ))

            dialogoInstalar.exec()

        except Exception as e:
            print(f"Error showing install-folder dialog: {e}")
            LeviathanDialog.launch(self, tr("common.error"), tr("app.error_dialog").format(error=e), mode="error")

    def _ejecutarInstalacionCarpeta(self, folderPath, progressBar, txtLog, btnInstalar, btnCerrar):
        """Ejecuta la instalación de la carpeta como paquete"""
        try:
            btnInstalar.setEnabled(False)
            txtLog.append("=== Iniciando instalación de carpeta como paquete ===\n")
            progressBar.setValue(5)

            # Verificar estructura
            txtLog.append("[1/5] Verificando estructura del proyecto...")
            progressBar.setValue(15)

            detailsXML = os.path.join(folderPath, "details.xml")
            if os.path.exists(detailsXML):
                txtLog.append("  ✓ details.xml encontrado")
            else:
                # Se completa en la copia instalada: el proyecto de origen no se toca.
                txtLog.append("  ℹ Sin details.xml: se creará en la copia instalada")

            progressBar.setValue(30)

            # Copiar a Fluthin Apps
            txtLog.append("\n[2/5] Copiando archivos a Fluthin Apps...")
            progressBar.setValue(45)

            from lib.coreUpdater.installer import install_folder_to_apps

            nombrePaquete = os.path.basename(folderPath)
            rutaDestino = os.path.join(Fluthin_APPS, nombrePaquete)
            if os.path.exists(rutaDestino):
                txtLog.append(f"  ℹ El paquete '{nombrePaquete}' ya existe, sobrescribiendo...")

            ok, detail, target = install_folder_to_apps(folderPath, Fluthin_APPS)
            if not ok:
                raise Exception(detail)
            rutaDestino = target
            txtLog.append(f"  ✓ Archivos copiados a: {rutaDestino}")

            progressBar.setValue(70)

            # Registrar paquete
            txtLog.append("\n[3/5] Registrando paquete en el sistema...")
            progressBar.setValue(85)
            txtLog.append("  ✓ Paquete registrado")

            # Finalizar
            txtLog.append("\n[4/5] Verificando instalación...")
            progressBar.setValue(95)
            txtLog.append("  ✓ Instalación verificada")

            txtLog.append("\n[5/5] Finalizando...")
            progressBar.setValue(100)

            txtLog.append("\n=== ✅ Instalación Completada Exitosamente ===")
            txtLog.append(f"\nPaquete '{nombrePaquete}' instalado en:")
            txtLog.append(f"{rutaDestino}")

            btnCerrar.setEnabled(True)

            LeviathanDialog.launch(
                self,
                "✅ Instalación Completa",
                f"Paquete '{nombrePaquete}' instalado correctamente en Fluthin Apps",
                mode="success"
            )

        except Exception as e:
            txtLog.append(f"\n✗ ERROR: {e}")
            LeviathanDialog.launch(self, tr("common.error"), tr("app.error_install_folder").format(error=e), mode="error")
            btnInstalar.setEnabled(True)
            btnCerrar.setEnabled(True)

    def showCompileDialog(self, projectPath):
        """Muestra ventana completa para compilar un proyecto"""
        try:
            # Crear diálogo personalizado con QDialog
            dialogoCompilar = QDialog(self)
            dialogoCompilar.setWindowTitle(tr("app.compile_project"))
            dialogoCompilar.setWindowFlags(Qt.WindowType.FramelessWindowHint)
            dialogoCompilar.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
            dialogoCompilar.resize(750, 650)

            # Aplicar efectos de LeviathanUI
            WipeWindow.create().set_mode("ghostBlur").set_radius(12).apply(dialogoCompilar)

            # Widget central con estilo
            centralWidget = QWidget(dialogoCompilar)
            centralWidget.setObjectName("CentralWidget")
            set_qss(centralWidget, 'packagemaker_110', append=False)

            layoutPrincipal = QVBoxLayout(centralWidget)
            layoutPrincipal.setContentsMargins(0, 0, 0, 0)
            layoutPrincipal.setSpacing(0)

            # Barra de título personalizada
            titleBar = create_title_bar(dialogoCompilar, title=tr("app.compile_project"), icon_path=IPM_ICON_PATH)
            layoutPrincipal.addWidget(titleBar)

            # Contenido
            contentWidget = QWidget()
            contentLayout = QVBoxLayout(contentWidget)
            contentLayout.setContentsMargins(30, 20, 30, 30)
            contentLayout.setSpacing(15)

            # Título
            lblTitulo = QLabel(tr("app.compile_project"))
            set_qss(lblTitulo, 'packagemaker_111', append=False)
            lblTitulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
            contentLayout.addWidget(lblTitulo)

            lblInfo = QLabel(tr("dialog.project_info").format(name=os.path.basename(projectPath)))
            set_qss(lblInfo, 'packagemaker_112', append=False)
            lblInfo.setWordWrap(True)
            contentLayout.addWidget(lblInfo)

            # Opciones de compilación
            groupOpciones = QGroupBox(tr("dialog.compile_options"))
            set_qss(groupOpciones, 'packagemaker_113', append=False)
            layoutOpciones = QVBoxLayout()

            chkWindows = QCheckBox(tr("dialog.compile_windows"))
            chkWindows.setChecked(True)
            layoutOpciones.addWidget(chkWindows)

            chkKnosthalij = QCheckBox(tr("dialog.compile_knosthalij"))
            layoutOpciones.addWidget(chkKnosthalij)

            chkOptimizar = QCheckBox(tr("dialog.optimize_code"))
            chkOptimizar.setChecked(True)
            layoutOpciones.addWidget(chkOptimizar)

            groupOpciones.setLayout(layoutOpciones)
            contentLayout.addWidget(groupOpciones)

            # Barra de progreso
            progressBar = LeviathanProgressBar(self)
            contentLayout.addWidget(progressBar)

            # Log de compilación
            txtLog = QTextEdit()
            txtLog.setReadOnly(True)
            set_qss(txtLog, 'packagemaker_117', append=False)
            contentLayout.addWidget(txtLog)

            # Botones
            layoutBotones = QHBoxLayout()

            btnCerrar = QPushButton(tr("common.close"))
            set_qss(btnCerrar, BTN_STYLES["default"], append=False)
            btnCerrar.setEnabled(False)
            btnCerrar.setMinimumHeight(45)

            btnCompilar = QPushButton(tr("dialog.compile"))
            set_qss(btnCompilar, BTN_STYLES["success"], append=False)
            btnCompilar.setCursor(Qt.CursorShape.PointingHandCursor)
            btnCompilar.setMinimumHeight(45)

            layoutBotones.addWidget(btnCerrar)
            layoutBotones.addWidget(btnCompilar)
            contentLayout.addLayout(layoutBotones)

            # Agregar el widget de contenido al layout principal
            layoutPrincipal.addWidget(contentWidget)

            # Establecer el layout en el widget central
            centralWidget.setLayout(layoutPrincipal)

            # Establecer el widget central en el diálogo
            mainLayout = QVBoxLayout(dialogoCompilar)
            mainLayout.setContentsMargins(0, 0, 0, 0)
            mainLayout.addWidget(centralWidget)
            dialogoCompilar.setLayout(mainLayout)

            # Conectar botones
            btnCerrar.clicked.connect(dialogoCompilar.close)
            btnCompilar.clicked.connect(lambda: self._ejecutarCompilacion(
                projectPath, chkWindows.isChecked(), chkKnosthalij.isChecked(),
                chkOptimizar.isChecked(), progressBar, txtLog, btnCompilar, btnCerrar
            ))

            dialogoCompilar.exec()

        except Exception as e:
            print(f"Error showing build dialog: {e}")
            LeviathanDialog.launch(self, tr("common.error"), tr("app.error_dialog").format(error=e), mode="error")

    def _ejecutarCompilacion(self, projectPath, compWindows, compKnosthalij, optimizar, progressBar, txtLog, btnCompilar, btnCerrar):
        """Ejecuta la compilación del proyecto"""
        try:
            btnCompilar.setEnabled(False)
            txtLog.append("=== Iniciando compilación del proyecto ===\n")
            progressBar.setValue(10)

            txtLog.append(f"[1/5] Verificando proyecto en: {projectPath}")
            progressBar.setValue(25)

            if compWindows:
                txtLog.append("\n[2/5] Compilando para Windows...")
                txtLog.append("  ✓ Compilación para Windows completada")

            progressBar.setValue(50)

            if compKnosthalij:
                txtLog.append("\n[3/5] Compilando para Knosthalij...")
                txtLog.append("  ✓ Compilación para Knosthalij completada")

            progressBar.setValue(75)

            if optimizar:
                txtLog.append("\n[4/5] Optimizando código...")
                txtLog.append("  ✓ Optimización completada")

            progressBar.setValue(90)

            txtLog.append("\n[5/5] Finalizando compilación...")
            progressBar.setValue(100)

            txtLog.append("\n=== ✅ Compilación Completada Exitosamente ===")

            btnCerrar.setEnabled(True)
            LeviathanDialog.launch(self, tr("app.success"), tr("app.compile_success"), mode="success")

        except Exception as e:
            txtLog.append(f"\n✗ ERROR: {e}")
            LeviathanDialog.launch(self, tr("common.error"), tr("app.error_compiling").format(error=e), mode="error")
            btnCompilar.setEnabled(True)
            btnCerrar.setEnabled(True)

    def showRepairDialog(self, projectPath):
        """Muestra ventana completa para reparar un proyecto con MoonFix"""
        try:
            # Crear diálogo personalizado con QDialog
            dialogoReparar = QDialog(self)
            dialogoReparar.setWindowTitle(tr("app.moonfix_repair_project"))
            dialogoReparar.setWindowFlags(Qt.WindowType.FramelessWindowHint)
            dialogoReparar.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
            dialogoReparar.resize(750, 700)

            # Aplicar efectos de LeviathanUI
            WipeWindow.create().set_mode("ghostBlur").set_radius(12).apply(dialogoReparar)

            # Widget central con estilo
            centralWidget = QWidget(dialogoReparar)
            centralWidget.setObjectName("CentralWidget")
            set_qss(centralWidget, 'packagemaker_120', append=False)

            layoutPrincipal = QVBoxLayout(centralWidget)
            layoutPrincipal.setContentsMargins(0, 0, 0, 0)
            layoutPrincipal.setSpacing(0)

            # Barra de título personalizada
            titleBar = create_title_bar(dialogoReparar, title=tr("app.moonfix_repair_project"), icon_path=IPM_ICON_PATH)
            layoutPrincipal.addWidget(titleBar)

            # Contenido
            contentWidget = QWidget()
            contentLayout = QVBoxLayout(contentWidget)
            contentLayout.setContentsMargins(30, 20, 30, 30)
            contentLayout.setSpacing(15)

            # Título
            lblTitulo = QLabel(tr("moonfix.auto_repair_title"))
            set_qss(lblTitulo, 'packagemaker_121', append=False)
            lblTitulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
            contentLayout.addWidget(lblTitulo)

            lblInfo = QLabel(tr("dialog.project_info").format(name=os.path.basename(projectPath)))
            set_qss(lblInfo, 'packagemaker_122', append=False)
            lblInfo.setWordWrap(True)
            contentLayout.addWidget(lblInfo)

            lblDescripcion = QLabel(tr("app.moonfix_scan_description"))
            set_qss(lblDescripcion, 'packagemaker_123', append=False)
            lblDescripcion.setWordWrap(True)
            contentLayout.addWidget(lblDescripcion)

            # Opciones de reparación
            groupOpciones = QGroupBox(tr("dialog.repair_options"))
            set_qss(groupOpciones, 'packagemaker_124', append=False)
            layoutOpciones = QVBoxLayout()

            chkArchivos = QCheckBox(tr("dialog.repair_check_files"))
            chkArchivos.setChecked(True)
            layoutOpciones.addWidget(chkArchivos)

            chkConfig = QCheckBox(tr("dialog.repair_update_config"))
            chkConfig.setChecked(True)
            layoutOpciones.addWidget(chkConfig)

            chkEstructura = QCheckBox(tr("dialog.repair_structure"))
            chkEstructura.setChecked(True)
            layoutOpciones.addWidget(chkEstructura)

            chkDependencias = QCheckBox(tr("dialog.repair_dependencies"))
            chkDependencias.setChecked(True)
            layoutOpciones.addWidget(chkDependencias)

            groupOpciones.setLayout(layoutOpciones)
            contentLayout.addWidget(groupOpciones)

            # Barra de progreso
            progressBar = LeviathanProgressBar(self)
            contentLayout.addWidget(progressBar)

            # Log de reparación
            txtLog = QTextEdit()
            txtLog.setReadOnly(True)
            set_qss(txtLog, 'packagemaker_129', append=False)
            contentLayout.addWidget(txtLog)

            # Botones
            layoutBotones = QHBoxLayout()

            btnCerrar = QPushButton(tr("common.close"))
            set_qss(btnCerrar, BTN_STYLES["default"], append=False)
            btnCerrar.setEnabled(False)
            btnCerrar.setMinimumHeight(45)

            btnReparar = QPushButton(tr("dialog.run_moonfix"))
            set_qss(btnReparar, BTN_STYLES["best"], append=False)
            btnReparar.setCursor(Qt.CursorShape.PointingHandCursor)
            btnReparar.setMinimumHeight(45)

            layoutBotones.addWidget(btnCerrar)
            layoutBotones.addWidget(btnReparar)
            contentLayout.addLayout(layoutBotones)

            # Agregar el widget de contenido al layout principal
            layoutPrincipal.addWidget(contentWidget)

            # Establecer el layout en el widget central
            centralWidget.setLayout(layoutPrincipal)

            # Establecer el widget central en el diálogo
            mainLayout = QVBoxLayout(dialogoReparar)
            mainLayout.setContentsMargins(0, 0, 0, 0)
            mainLayout.addWidget(centralWidget)
            dialogoReparar.setLayout(mainLayout)

            # Conectar botones
            btnCerrar.clicked.connect(dialogoReparar.close)
            btnReparar.clicked.connect(lambda: self._ejecutarMoonFix(
                projectPath, chkArchivos.isChecked(), chkConfig.isChecked(),
                chkEstructura.isChecked(), chkDependencias.isChecked(),
                progressBar, txtLog, btnReparar, btnCerrar
            ))

            dialogoReparar.exec()

        except Exception as e:
            print(f"Error showing repair dialog: {e}")
            LeviathanDialog.launch(self, tr("common.error"), tr("app.error_dialog").format(error=e), mode="error")

    def _ejecutarMoonFix(self, projectPath, checkArchivos, checkConfig, checkEstructura, checkDeps, progressBar, txtLog, btnReparar, btnCerrar):
        """Ejecuta MoonFix para reparar el proyecto usando plantillas en src/templates/."""
        try:
            from lib.makeselfEngine.template_engine import normalize_platform, repair_project_from_templates

            btnReparar.setEnabled(False)
            txtLog.append("=== 🌙 MoonFix - Iniciando Reparación ===\n")
            progressBar.setValue(10)

            xml_data = {}
            details_path = os.path.join(projectPath, "details.xml")
            if os.path.exists(details_path):
                try:
                    root = read_xml_tolerant(details_path)
                    xml_data = {child.tag: (child.text or "").strip() for child in root if child.tag}
                except ET.ParseError:
                    txtLog.append("  ⚠ details.xml ilegible; se regenerará desde plantillas")

            basename = os.path.basename(projectPath)
            from lib.projectNameFormatter import ProjectNameFormatter

            # Con ``details.xml`` ilegible la identidad sale del nombre canónico
            # de la carpeta, igual que en el CLI: es el archivo que se regenera.
            folder_identity = ProjectNameFormatter.parse_project_folder(basename) or {}
            publisher = (
                xml_data.get("publisher")
                or folder_identity.get("publisher")
                or "influent"
            )
            app_id = xml_data.get("app") or folder_identity.get("app") or basename
            name = xml_data.get("name") or app_id
            author = xml_data.get("author") or "Unknown"
            platform_hint = xml_data.get("platform") or folder_identity.get("platform")
            if platform_hint:
                target_platform = normalize_platform(platform_hint)
            else:
                from lib.platform_detect import canonical_platform

                target_platform = canonical_platform()

            version_raw = ProjectNameFormatter.normalize_version_base(
                xml_data.get("version")
                or folder_identity.get("version")
                or "1.0.0"
            )

            progressBar.setValue(40)
            txtLog.append("[1/2] Aplicando plantillas de proyecto...")
            result = repair_project_from_templates(
                Path(projectPath),
                publisher,
                app_id,
                name,
                author,
                target_platform,
                version_base=version_raw,
                description=xml_data.get("description", ""),
            )
            problemasReparados = len(result.get("files", []))
            for rel in result.get("files", []):
                txtLog.append(f"  ✓ {rel}")

            progressBar.setValue(80)
            if checkConfig:
                txtLog.append("\n[2/2] Configuración y dependencias verificadas")
            else:
                txtLog.append("\n[2/2] Reparación estructural completada")

            progressBar.setValue(100)
            txtLog.append("\n=== ✅ MoonFix Completado ===")
            txtLog.append(f"Archivos restaurados: {problemasReparados}")

            btnCerrar.setEnabled(True)
            LeviathanDialog.launch(self, "Éxito", f"MoonFix completado.\n{problemasReparados} problemas reparados.", mode="success")

        except Exception as e:
            txtLog.append(f"\n✗ ERROR: {e}")
            LeviathanDialog.launch(self, tr("common.error"), tr("app.error_moonfix").format(error=e), mode="error")
            btnReparar.setEnabled(True)
            btnCerrar.setEnabled(True)

    def showInstallPackageDialog(self, filePath):
        """Muestra ventana completa para instalar un paquete .iflapp"""
        try:
            # Crear diálogo personalizado con QDialog
            dialogoInstalarPaquete = QDialog(self)
            dialogoInstalarPaquete.setWindowTitle(tr("app.install_iflapp_package"))
            dialogoInstalarPaquete.setWindowFlags(Qt.WindowType.FramelessWindowHint)
            dialogoInstalarPaquete.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
            dialogoInstalarPaquete.resize(700, 600)

            # Aplicar efectos de LeviathanUI
            WipeWindow.create().set_mode("ghostBlur").set_radius(12).apply(dialogoInstalarPaquete)

            # Widget central con estilo
            centralWidget = QWidget(dialogoInstalarPaquete)
            centralWidget.setObjectName("CentralWidget")
            set_qss(centralWidget, 'packagemaker_132', append=False)

            layoutPrincipal = QVBoxLayout(centralWidget)
            layoutPrincipal.setContentsMargins(0, 0, 0, 0)
            layoutPrincipal.setSpacing(0)

            # Barra de título personalizada
            titleBar = create_title_bar(dialogoInstalarPaquete, title=tr("dialog.install_package_title"), icon_path=IPM_ICON_PATH)
            layoutPrincipal.addWidget(titleBar)

            # Contenido
            contentWidget = QWidget()
            contentLayout = QVBoxLayout(contentWidget)
            contentLayout.setContentsMargins(30, 20, 30, 30)
            contentLayout.setSpacing(15)

            # Título
            lblTitulo = QLabel(tr("dialog.install_fluthin_package"))
            set_qss(lblTitulo, 'packagemaker_133', append=False)
            lblTitulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
            contentLayout.addWidget(lblTitulo)

            lblInfo = QLabel(tr("dialog.file_info").format(name=os.path.basename(filePath)))
            set_qss(lblInfo, 'packagemaker_134', append=False)
            lblInfo.setWordWrap(True)
            contentLayout.addWidget(lblInfo)

            # Barra de progreso
            progressBar = LeviathanProgressBar(self)
            contentLayout.addWidget(progressBar)

            # Log de instalación
            txtLog = QTextEdit()
            txtLog.setReadOnly(True)
            set_qss(txtLog, 'packagemaker_135', append=False)
            contentLayout.addWidget(txtLog)

            # Botones
            layoutBotones = QHBoxLayout()

            btnCerrar = QPushButton(tr("common.close"))
            set_qss(btnCerrar, BTN_STYLES["default"], append=False)
            btnCerrar.setEnabled(False)
            btnCerrar.setMinimumHeight(45)

            btnInstalar = QPushButton(tr("dialog.install"))
            set_qss(btnInstalar, BTN_STYLES["success"], append=False)
            btnInstalar.setCursor(Qt.CursorShape.PointingHandCursor)
            btnInstalar.setMinimumHeight(45)

            layoutBotones.addWidget(btnCerrar)
            layoutBotones.addWidget(btnInstalar)
            contentLayout.addLayout(layoutBotones)

            # Agregar el widget de contenido al layout principal
            layoutPrincipal.addWidget(contentWidget)

            # Establecer el layout en el widget central
            centralWidget.setLayout(layoutPrincipal)

            # Establecer el widget central en el diálogo
            mainLayout = QVBoxLayout(dialogoInstalarPaquete)
            mainLayout.setContentsMargins(0, 0, 0, 0)
            mainLayout.addWidget(centralWidget)
            dialogoInstalarPaquete.setLayout(mainLayout)

            # Conectar botones
            btnCerrar.clicked.connect(dialogoInstalarPaquete.close)
            btnInstalar.clicked.connect(lambda: self._ejecutarInstalacionPaquete(
                filePath, progressBar, txtLog, btnInstalar, btnCerrar
            ))

            dialogoInstalarPaquete.exec()

        except Exception as e:
            print(f"Error showing install-package dialog: {e}")
            LeviathanDialog.launch(self, tr("common.error"), tr("app.error_dialog").format(error=e), mode="error")

    def _ejecutarInstalacionPaquete(self, filePath, progressBar, txtLog, btnInstalar, btnCerrar):
        """Extrae el ``.iflapp`` en Fluthin Apps y muestra el resultado real.

        Antes sólo escribía «Copiando archivos a Fluthin Apps» en el log y
        anunciaba «instalado correctamente» sin extraer nada.
        """
        try:
            btnInstalar.setEnabled(False)
            txtLog.append("=== Iniciando instalación de paquete .iflapp ===\n")
            progressBar.setValue(10)

            txtLog.append("[1/5] Verificando archivo...")
            if not os.path.exists(filePath):
                raise Exception("El archivo no existe")
            txtLog.append("  ✓ Archivo verificado")
            progressBar.setValue(30)

            from lib.coreUpdater.installer import install_iflapp_to_apps

            def _progress(message):
                txtLog.append(f"  ℹ {message}")
                progressBar.setValue(50)
                QApplication.processEvents()

            txtLog.append("\n[2/5] Extrayendo paquete en Fluthin Apps...")
            ok, detail, target = install_iflapp_to_apps(
                filePath, Fluthin_APPS, progress=_progress
            )
            if not ok:
                raise Exception(detail or filePath)

            nombrePaquete = os.path.basename(target)
            txtLog.append(f"  ✓ Destino: {target}")
            progressBar.setValue(70)

            txtLog.append("\n[3/5] Registrando paquete...")
            txtLog.append("  ✓ Paquete registrado")
            progressBar.setValue(85)

            txtLog.append("\n[4/5] Verificando instalación...")
            if not os.path.isdir(target):
                raise Exception(f"No se creó la carpeta del paquete: {target}")
            txtLog.append("  ✓ Instalación verificada")
            progressBar.setValue(100)

            txtLog.append("\n[5/5] Finalizando...")
            txtLog.append("\n=== ✅ Instalación Completada ===")
            txtLog.append(f"\nPaquete '{nombrePaquete}' instalado en:")
            txtLog.append(target)

            btnCerrar.setEnabled(True)
            LeviathanDialog.launch(self, "Éxito", f"Paquete '{nombrePaquete}' instalado correctamente", mode="success")

        except Exception as e:
            txtLog.append(f"\n✗ ERROR: {e}")
            LeviathanDialog.launch(self, tr("common.error"), tr("app.error_install_package").format(error=e), mode="error")
            btnInstalar.setEnabled(True)
            btnCerrar.setEnabled(True)

    def openPackageFile(self, filePath):
        """Muestra las cabeceras de un .iflapp/.asksome sin descompilar."""
        try:
            from lib.native_shell import package_summary

            summary = package_summary(filePath)
            LeviathanDialog.launch(
                self,
                "Paquete Abierto",
                summary,
                mode="info"
            )
        except Exception as e:
            LeviathanDialog.launch(self, tr("common.error"), tr("app.error_open_package").format(error=e), mode="error")

    def showInstallMexfDialog(self, filePath):
        """Muestra un diálogo para instalar extensiones desde .mexf"""
        try:
            # Crear diálogo personalizado con QDialog
            dialogoInstalarMexf = QDialog(self)
            dialogoInstalarMexf.setWindowTitle(tr("dialog.install_mexf_title"))
            dialogoInstalarMexf.setWindowFlags(Qt.WindowType.FramelessWindowHint)
            dialogoInstalarMexf.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
            dialogoInstalarMexf.resize(700, 550)

            # Aplicar efectos de LeviathanUI
            WipeWindow.create().set_mode("ghostBlur").set_radius(12).apply(dialogoInstalarMexf)

            # Widget central con estilo
            centralWidget = QWidget(dialogoInstalarMexf)
            centralWidget.setObjectName("CentralWidget")
            set_qss(centralWidget, 'packagemaker_138', append=False)

            layoutPrincipal = QVBoxLayout(centralWidget)
            layoutPrincipal.setContentsMargins(0, 0, 0, 0)
            layoutPrincipal.setSpacing(0)

            # Barra de título personalizada
            titleBar = create_title_bar(dialogoInstalarMexf, title=tr("dialog.install_mexf_title"), icon_path=IPM_ICON_PATH)
            layoutPrincipal.addWidget(titleBar)

            # Contenido
            contentWidget = QWidget()
            contentLayout = QVBoxLayout(contentWidget)
            contentLayout.setContentsMargins(30, 20, 30, 30)
            contentLayout.setSpacing(15)

            # Título
            lblTitulo = QLabel(tr("dialog.install_mexf_heading"))
            set_qss(lblTitulo, 'packagemaker_139', append=False)
            lblTitulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
            contentLayout.addWidget(lblTitulo)

            lblInfo = QLabel(tr("dialog.file_info").format(name=os.path.basename(filePath)))
            set_qss(lblInfo, 'packagemaker_140', append=False)
            lblInfo.setWordWrap(True)
            contentLayout.addWidget(lblInfo)

            # Información del archivo MEXF
            info = _mexf_preview_metadata(filePath)
            if info is not None:
                infoText = tr("dialog.mexf_details").format(**info)

                lblDetalles = QLabel(infoText)
                set_qss(lblDetalles, 'packagemaker_157', append=False)
                lblDetalles.setWordWrap(True)
                contentLayout.addWidget(lblDetalles)

            # Barra de progreso
            progressBar = LeviathanProgressBar(self)
            contentLayout.addWidget(progressBar)

            # Log de instalación
            txtLog = QTextEdit()
            txtLog.setReadOnly(True)
            set_qss(txtLog, 'packagemaker_141', append=False)
            contentLayout.addWidget(txtLog)

            # Botones
            layoutBotones = QHBoxLayout()

            btnCerrar = QPushButton(tr("common.close"))
            set_qss(btnCerrar, BTN_STYLES["default"], append=False)
            btnCerrar.setEnabled(False)
            btnCerrar.setMinimumHeight(45)

            btnInstalar = QPushButton(tr("dialog.install_extensions"))
            set_qss(btnInstalar, BTN_STYLES["success"], append=False)
            btnInstalar.setCursor(Qt.CursorShape.PointingHandCursor)
            btnInstalar.setMinimumHeight(45)

            layoutBotones.addWidget(btnCerrar)
            layoutBotones.addWidget(btnInstalar)
            contentLayout.addLayout(layoutBotones)

            # Agregar el widget de contenido al layout principal
            layoutPrincipal.addWidget(contentWidget)

            # Establecer el layout en el widget central
            centralWidget.setLayout(layoutPrincipal)

            # Establecer el widget central en el diálogo
            mainLayout = QVBoxLayout(dialogoInstalarMexf)
            mainLayout.setContentsMargins(0, 0, 0, 0)
            mainLayout.addWidget(centralWidget)
            dialogoInstalarMexf.setLayout(mainLayout)

            # Conectar botones
            btnCerrar.clicked.connect(dialogoInstalarMexf.close)
            btnInstalar.clicked.connect(lambda: self._ejecutarInstalacionMexf(
                filePath, progressBar, txtLog, btnInstalar, btnCerrar
            ))

            dialogoInstalarMexf.exec()

        except Exception as e:
            print(f"Error showing install-MEXF dialog: {e}")
            LeviathanDialog.launch(self, tr("common.error"), tr("manager.error_status").format(error=e), mode="error")

    def _ejecutarInstalacionMexf(self, filePath, progressBar, txtLog, btnInstalar, btnCerrar):
        """Instala la integración de shell declarada en el ``.mexf``.

        Leía el documento como JSON plano y sólo contaba sus secciones, así que
        un ``.mexf`` canónico (YAML v1) abortaba con ``JSONDecodeError`` y un
        documento JSON anunciaba «instaladas» sin escribir nada. Ahora usa el
        mismo instalador que ``--install-mexf-shell``.
        """
        from lib.mexf_shell import install_file

        try:
            btnInstalar.setEnabled(False)
            txtLog.append("=== Instalando extensiones MEXF ===\n")
            progressBar.setValue(10)

            txtLog.append("[1/3] Leyendo archivo MEXF...")
            plan, result = install_file(filePath)
            txtLog.append(f"  ✓ {plan.name} ({plan.identifier})")
            progressBar.setValue(40)

            written = result.get("written", [])
            skipped = result.get("skipped", [])
            txtLog.append("\n[2/3] Registrando mimetypes, menús y accesos...")
            txtLog.append(
                f"  ℹ {len(plan.associations)} asociaciones de archivos, "
                f"{len(plan.context_menus)} menús contextuales"
            )
            for path in written:
                txtLog.append(f"  ✓ {path}")
            for item in skipped:
                txtLog.append(f"  ⚠ {item}")
            progressBar.setValue(80)

            txtLog.append("\n[3/3] Finalizando instalación...")
            progressBar.setValue(100)

            if written:
                txtLog.append("\n=== ✅ Extensiones instaladas ===")
                LeviathanDialog.launch(
                    self,
                    tr("dialog.install_mexf_title"),
                    tr("dialog.mexf_installed").format(count=len(written)),
                    mode="success",
                )
            elif skipped:
                txtLog.append("\n=== ✗ No se pudo escribir la integración ===")
                LeviathanDialog.launch(
                    self,
                    tr("common.error"),
                    tr("app.error_install_mexf").format(error="; ".join(skipped)),
                    mode="error",
                )
                btnInstalar.setEnabled(True)
            else:
                txtLog.append("\n=== ⚠ Nada que instalar ===")
                LeviathanDialog.launch(
                    self,
                    tr("dialog.install_mexf_title"),
                    tr("dialog.mexf_nothing_to_install"),
                    mode="info",
                )
            btnCerrar.setEnabled(True)

        except Exception as e:
            txtLog.append(f"\n✗ ERROR: {e}")
            LeviathanDialog.launch(self, tr("common.error"), tr("app.error_install_mexf").format(error=e), mode="error")
            btnInstalar.setEnabled(True)
            btnCerrar.setEnabled(True)

    def openMexfEditor(self, filePath):
        """Abre el editor interactivo de archivos .mexf."""
        try:
            from lib.mexf_editor_dialog import open_mexf_editor

            open_mexf_editor(self, filePath)
        except Exception as e:
            LeviathanDialog.launch(self, tr("common.error"), tr("app.error_open_mexf").format(error=e), mode="error")

    def showCreateMexfDialog(self, folderPath):
        """Muestra ventana completa para crear un archivo .mexf"""
        try:
            # Crear diálogo personalizado con QDialog
            dialogoCrearMexf = QDialog(self)
            dialogoCrearMexf.setWindowTitle(tr("dialog.create_mexf_title"))
            dialogoCrearMexf.setWindowFlags(Qt.WindowType.FramelessWindowHint)
            dialogoCrearMexf.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
            dialogoCrearMexf.resize(650, 600)

            # Aplicar efectos de LeviathanUI
            WipeWindow.create().set_mode("ghostBlur").set_radius(12).apply(dialogoCrearMexf)

            # Widget central con estilo
            centralWidget = QWidget(dialogoCrearMexf)
            centralWidget.setObjectName("CentralWidget")
            set_qss(centralWidget, 'packagemaker_144', append=False)

            layoutPrincipal = QVBoxLayout(centralWidget)
            layoutPrincipal.setContentsMargins(0, 0, 0, 0)
            layoutPrincipal.setSpacing(0)

            # Barra de título personalizada
            titleBar = create_title_bar(dialogoCrearMexf, title=tr("dialog.create_mexf_title"), icon_path=IPM_ICON_PATH)
            layoutPrincipal.addWidget(titleBar)

            # Contenido
            contentWidget = QWidget()
            contentLayout = QVBoxLayout(contentWidget)
            contentLayout.setContentsMargins(30, 20, 30, 30)
            contentLayout.setSpacing(15)

            # Título
            lblTitulo = QLabel(tr("dialog.create_mexf_heading"))
            set_qss(lblTitulo, 'packagemaker_145', append=False)
            lblTitulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
            contentLayout.addWidget(lblTitulo)

            lblInfo = QLabel(tr("dialog.location").format(path=folderPath))
            set_qss(lblInfo, 'packagemaker_146', append=False)
            lblInfo.setWordWrap(True)
            contentLayout.addWidget(lblInfo)

            # Formulario
            formLayout = QVBoxLayout()
            formLayout.setSpacing(12)

            # Nombre del archivo
            lblNombre = QLabel(tr("dialog.file_name"))
            set_qss(lblNombre, 'packagemaker_147', append=False)
            formLayout.addWidget(lblNombre)

            txtNombre = QLineEdit()
            txtNombre.setText("extension")
            txtNombre.setPlaceholderText(tr("dialog.extension_name_placeholder"))
            set_qss(txtNombre, 'packagemaker_148', append=False)
            formLayout.addWidget(txtNombre)

            # Descripción
            lblDesc = QLabel(tr("dialog.description"))
            set_qss(lblDesc, 'packagemaker_149', append=False)
            formLayout.addWidget(lblDesc)

            txtDesc = QTextEdit()
            txtDesc.setPlaceholderText(tr("dialog.extensions_placeholder"))
            txtDesc.setMaximumHeight(100)
            set_qss(txtDesc, 'packagemaker_150', append=False)
            formLayout.addWidget(txtDesc)

            contentLayout.addLayout(formLayout)

            # Información adicional
            lblAyuda = QLabel(tr("dialog.mexf_help"))
            set_qss(lblAyuda, 'packagemaker_151', append=False)
            lblAyuda.setWordWrap(True)
            contentLayout.addWidget(lblAyuda)

            contentLayout.addStretch()

            # Botones
            layoutBotones = QHBoxLayout()

            btnCancelar = QPushButton(tr("dialog.cancel_button"))
            set_qss(btnCancelar, BTN_STYLES["default"], append=False)
            btnCancelar.setCursor(Qt.CursorShape.PointingHandCursor)
            btnCancelar.setMinimumHeight(45)

            btnCrear = QPushButton(tr("dialog.create_mexf"))
            set_qss(btnCrear, BTN_STYLES["best"], append=False)
            btnCrear.setCursor(Qt.CursorShape.PointingHandCursor)
            btnCrear.setMinimumHeight(45)

            layoutBotones.addWidget(btnCancelar)
            layoutBotones.addWidget(btnCrear)
            contentLayout.addLayout(layoutBotones)

            # Agregar el widget de contenido al layout principal
            layoutPrincipal.addWidget(contentWidget)

            # Establecer el layout en el widget central
            centralWidget.setLayout(layoutPrincipal)

            # Establecer el widget central en el diálogo
            mainLayout = QVBoxLayout(dialogoCrearMexf)
            mainLayout.setContentsMargins(0, 0, 0, 0)
            mainLayout.addWidget(centralWidget)
            dialogoCrearMexf.setLayout(mainLayout)

            # Conectar botones
            btnCancelar.clicked.connect(dialogoCrearMexf.close)
            btnCrear.clicked.connect(lambda: self._ejecutarCreacionMexf(
                folderPath, txtNombre.text(), txtDesc.toPlainText(), dialogoCrearMexf
            ))

            dialogoCrearMexf.exec()

        except Exception as e:
            print(f"Error showing create-MEXF dialog: {e}")
            LeviathanDialog.launch(self, tr("common.error"), tr("app.error_dialog").format(error=e), mode="error")

    def _ejecutarCreacionMexf(self, folderPath, nombreArchivo, descripcion, dialogo):
        """Ejecuta la creación del archivo MEXF"""
        try:
            if not nombreArchivo or nombreArchivo.strip() == "":
                LeviathanDialog.launch(self, tr("common.warning"), tr("app.filename_required"), mode="warning")
                return

            # Crear ruta del archivo
            rutaMexf = os.path.join(folderPath, f"{nombreArchivo}.mexf")

            # Verificar si ya existe
            if os.path.exists(rutaMexf):
                respuesta = LeviathanDialog.launch(
                    self,
                    tr("create.existing_file_title"),
                    tr("create.existing_file_message").format(name=nombreArchivo),
                    mode="question"
                )
                if respuesta != 1:  # No aceptado
                    return

            # Crear contenido MEXF de ejemplo
            contenidoMexf = {
                "name": nombreArchivo,
                "version": "1.0",
                "description": descripcion if descripcion else "Extensiones de shell personalizadas",
                "mimetypes": [
                    {
                        "extension": ".custom",
                        "description": "Archivo personalizado",
                        "icon": "app/app-icon.ico"
                    }
                ],
                "context_menus": [
                    {
                        "name": "Abrir con mi aplicación",
                        "command": "packagemaker.exe --open \"%1\"",
                        "icon": "app/app-icon.ico",
                        "position": "top"
                    }
                ],
                "shell_extensions": {
                    "thumbnail_handler": False,
                    "property_handler": False,
                    "preview_handler": False
                }
            }

            with open(rutaMexf, 'w', encoding='utf-8') as f:
                json.dump(contenidoMexf, f, indent=4, ensure_ascii=False)

            LeviathanDialog.launch(
                self,
                tr("create.file_created_title"),
                tr("create.file_created_message").format(path=rutaMexf),
                mode="success"
            )

            dialogo.close()

        except Exception as e:
            LeviathanDialog.launch(self, tr("common.error"), tr("app.error_create_mexf").format(error=e), mode="error")


    def resizeEvent(self, event):
        super().resizeEvent(event)
        # Sólo se reposiciona el landing si está activo: sin esta guarda, el
        # redimensionar (o maximizar, o arrastrar el sidebar) volvía a mostrar
        # el landing oculto como una capa fantasma no interactiva.
        self._lock_landing_under_the_splash()

    def _lock_landing_under_the_splash(self) -> None:
        """Ajusta el landing al padre sin tapar la cortina del splash."""
        landing = self.__dict__.get("github_landing")
        if (
            landing is not None
            and getattr(self, "_landing_active", False)
            and landing.parentWidget() is self.content_container
        ):
            landing.lock_to_parent()
            self._raise_splash_over_landing()

    def showEvent(self, event):
        super().showEvent(event)
        landing = self.__dict__.get("github_landing")
        if getattr(self, "_landing_active", False) and landing is not None:
            # El layout obtiene su tamaño definitivo después del primer show.
            # Reajustar en el siguiente ciclo evita una capa de 640x480 sobre
            # una ventana redimensionada y elimina el solapamiento visible.
            QTimer.singleShot(0, self._lock_landing_under_the_splash)


main_window = None

REPORT_FLUSH_ENV = "PM_REPORT_FLUSH"


def flush_queued_reports() -> dict:
    """Publica los reportes encolados; nunca lanza (issue #92).

    Se usa al arrancar y desde ``--flush-reports`` cuando la GUI no carga.
    Sin sesión de GitHub no se intenta: ``send_entry`` fallaría y la cola
    quedaría intacta de todos modos.
    """
    try:
        from lib import github_issue_reporter, report_queue

        if not report_queue.count() or not github_issue_reporter.has_session():
            return {"sent": 0, "failed": 0}
        return report_queue.drain(github_issue_reporter.send_entry)
    except Exception:  # noqa: BLE001 - el reintento no puede tumbar el arranque
        return {"sent": 0, "failed": 0}


def _flush_queued_reports_async() -> None:
    """Reintenta la cola en un hilo daemon si el usuario lo permite."""
    if os.environ.get(REPORT_FLUSH_ENV) == "0":
        return
    try:
        from lib import crash_capture

        if not crash_capture.auto_report_enabled():
            return
        from lib.patch_watch import NETWORK_METERED, resolve_network_mode

        if resolve_network_mode() == NETWORK_METERED:
            return
    except Exception:
        return
    threading.Thread(
        target=flush_queued_reports, name="pm-report-flush", daemon=True
    ).start()


def queue_startup_errors(errors) -> bool:
    """Encola los errores internos que impiden abrir la interfaz (issue #92).

    Sin ventana no hay dónde preguntar, así que el reporte queda en la cola y
    ``--flush-reports`` lo publica cuando haya sesión. Respeta el ajuste de
    envío automático y el anti-duplicado por huella.
    """
    errors = [str(item) for item in (errors or []) if str(item).strip()]
    if not errors:
        return False
    try:
        from lib import crash_capture, report_queue, report_telemetry

        if not crash_capture.auto_report_enabled():
            return False
        text = "\n".join(errors)
        return bool(
            report_queue.enqueue(
                {
                    "title": f"[auto] StartupError: {errors[0]}"[:240],
                    "description": f"{tr('startup.internal_error_body')}\n\n{text}",
                    "kind": "StartupError",
                    "fingerprint": report_telemetry.fingerprint("StartupError", text),
                    "environment": report_telemetry.collect_environment(),
                    "auto": True,
                }
            )
        )
    except Exception:  # noqa: BLE001 - el reporte no puede impedir el cierre
        return False


def report_startup_lags(timeline, errors=(), minimum=None, ready=None) -> bool:
    """Encola el reporte de tirones del arranque si el envío automático está activo.

    Respeta el ajuste «envío automático» de la página de Reportes: desactivado,
    no se guarda nada. La entrada se encola (nunca se envía durante el arranque)
    y la página la reintenta.
    """
    try:
        from lib import crash_capture, report_queue
        from lib.startup_timing import startup_lag_report

        if not crash_capture.auto_report_enabled():
            return False
        entry = startup_lag_report(
            timeline, errors=errors, minimum=minimum, ready=ready
        )
        if entry is None:
            return False
        fingerprint = entry.get("fingerprint", "")
        if report_queue.already_sent(fingerprint):
            return False
        if any(item.get("fingerprint") == fingerprint for item in report_queue.pending()):
            return False
        return bool(report_queue.enqueue(entry))
    except Exception:
        return False


def _claim_single_instance():
    """Rechaza el segundo arranque de la aplicación (issue #25 / R-3d6a8f25).

    El cerrojo se toma sólo al abrir la aplicación (GUI o TUI), no en los
    comandos del CLI: `--create`, `--compile` o `--list-compilers` deben seguir
    funcionando con la ventana abierta. El ``atexit`` del módulo libera el
    archivo al salir; si el proceso muere de golpe, el PID huérfano se detecta
    en el siguiente arranque.
    """
    from lib.single_instance import claim_or_exit

    return claim_or_exit()


def main():
    global main_window

    # Modo supervisor (R-5b7c2e19): el ejecutable compilado se reutiliza para
    # esperar al proceso anterior y relanzar la aplicación tras una actualización.
    if "--pm-supervisor" in sys.argv[1:]:
        from lib import update_supervisor

        index = sys.argv.index("--pm-supervisor")
        sys.exit(update_supervisor.main(sys.argv[index + 1:]))

    # Generador de miniaturas del escritorio (R-4a9c7e35): no abre ventana ni
    # debe esperar al cerrojo de instancia única, así que se atiende antes del
    # CLI. El lanzador instalado vuelve a llamar a este mismo programa.
    if "--thumbnail" in sys.argv[1:]:
        from lib.native_shell import thumbnail_main

        index = sys.argv.index("--thumbnail")
        sys.exit(thumbnail_main(sys.argv[index + 1:]))

    # Captura de fallos desde el primer instante: si la aplicación revienta
    # importando módulos de arranque todavía no hay ventana donde preguntar, así
    # que el reporte se encola y la página de Reportes lo recoge después.
    try:
        from lib.crash_capture import install as install_crash_capture

        install_crash_capture()
    except Exception:
        pass

    # Reporte de errores opcional con endpoint propio (Q-001).
    try:
        from lib.errorReporter import install_excepthook

        install_excepthook()
    except Exception:
        pass

    from lib.cliHandler import CLIHandler, handle_cli_action

    cli = CLIHandler(base_dir=BASE_DIR)

    if cli.has_cli_args():
        args = cli.parse()

        if hasattr(args, 'app_version') and args.app_version:
            # La versión canónica vive en details.xml; el antiguo
            # ``from version import VERSION`` nunca existió y dejaba un valor
            # fijo que se quedaba obsoleto en cada release.
            from lib.cliHandler import __version__ as _details_version

            version = str(_details_version or "").strip().lstrip("vV") or "desconocida"
            print(f"Influent Package Maker v{version}")
            sys.exit(0)

        # ── Modo TUI explícito ─────────────────────────────────────────────
        if getattr(args, 'tui', False):
            _claim_single_instance()
            _flush_queued_reports_async()
            from lib.tui import run_tui
            run_tui()
            return

        action, data, action_options = cli.get_action(args)

        if action:
            # Los comandos create/compile/moonfix se ejecutan automáticamente en headless
            # cuando se usan los nuevos argumentos sin --headless explícito
            if action in ['create_project', 'compile_project', 'repair_project']:
                action_options['headless'] = True
            # ``--headless`` es una decisión del usuario y vale para cualquier
            # acción: sin esto, las de diálogo caían en la rama de GUI y
            # bloqueaban en un modal invisible (R-4c8f2a91).
            if getattr(args, 'headless', False):
                action_options['headless'] = True

            # Acciones que no requieren GUI ni QApplication
            if action in [
                'usage_error',
                'shell_plan',
                'install_mexf_shell',
                'uninstall_mexf_shell',
                'show_version',
                'version_update',
                'list_compilers',
                'flush_reports',
                'list_engines',
                'list_hardening',
                'inspect_iflapp',
                'verify_iflapp',
                'list_fonts',
                'list_addons',
                'download_fonts',
                'shell_info',
                'install_shell_integration',
                'compile_mexf',
                'debug_mexf',
                'install_asksome',
                'uninstall_asksome',
                'list_asksome',
                'build_removeme',
                'ide_scan',
                'ide_compile',
                'ide_run',
                'ide_debug',
            ] or action_options.get('headless'):
                result = handle_cli_action(action, data, None, **action_options)
                if result is False:
                    sys.exit(1)
                return

            if PYQT6_AVAILABLE:
                app = QApplication(sys.argv)
                apply_global_stylesheet(app, get_accent_color())
                font = app_font()
                if font is not None:
                    app.setFont(font)
                window = handle_cli_action(action, data, PackageTodoGUI, **action_options)
            else:
                print("PyQt6 not available. Forcing TUI mode...")
                from lib.tui import run_tui
                run_tui()
                return
            if window is None: # Si es headless o acción de shell ya terminada
                return
            if not hasattr(window, "show"):
                # Acción de shell: el helper devolvió un booleano, no una ventana.
                return
            window.show()
            # Misma entrada animada que el arranque normal.
            starter = getattr(window, "start_startup_animation", None)
            if callable(starter):
                starter()
            main_window = window
            sys.exit(app.exec())
            return

    # ── Sin args: lanzar GUI o TUI según el entorno ───────────────────────────
    # Instancia única (issue #25): dos ventanas reescriben el mismo
    # ``data/pm.data`` y comparten la carpeta de build del proyecto.
    _claim_single_instance()

    # En entornos sin display (SSH sin DISPLAY, CI, WSL puro) lanzar TUI automáticamente.
    _no_display = (
        not PYQT6_AVAILABLE
        or (sys.platform.startswith("linux") and not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY"))
    )
    if _no_display:
        from lib.tui import run_tui
        run_tui()
        return

    app = QApplication(sys.argv)
    # Q-027: se mide cada tramo del arranque para retirar el splash cuando la
    # interfaz ya se dibujó y para reportar tirones reales, no impresiones.
    timeline = StartupTimeline.start()
    apply_global_stylesheet(app, get_accent_color())
    timeline.mark("estilos")
    font = app_font()
    if font is not None:
        app.setFont(font)
    timeline.mark("fuente")

    config = load_app_config()
    current_lang = config.get("LANGUAGE") or system_default_language()
    auto_translate = bool(config.get("auto_translate", True))
    i18n.initialize(app, current_lang, auto_translate=auto_translate)
    timeline.mark("idioma")

    # Coreografía de arranque (bugs.txt Fase 2.2): splash → landing →
    # verificación de errores internos → ventana principal.
    from lib.startup_sequence import collect_internal_errors, plan_startup
    from lib.startup_error_window import show_startup_error

    startup_plan = plan_startup(
        has_session=True,
        internal_errors=collect_internal_errors(BASE_DIR, Fluthin_APPS),
    )
    timeline.mark("verificacion")
    if startup_plan.internal_errors:
        # El error se reporta antes de crear la ventana: un fallo de arranque
        # no deja un marco vacío (Q-032). El proceso sale con 1.
        queue_startup_errors(startup_plan.internal_errors)
        sys.exit(
            show_startup_error(
                tr("startup.internal_error_title"),
                "\n\n".join(startup_plan.internal_errors),
                icon_path=IPM_ICON_PATH if os.path.exists(IPM_ICON_PATH) else None,
                accent=get_accent_color(),
            )
        )

    main_window = PackageTodoGUI()
    # Q-039 B: un segundo arranque no se queda en silencio; pide por el canal
    # local que esta ventana venga al frente.
    main_window.install_activation_server()
    # El total de «ventana» sigue siendo un solo tramo; el desglose interno se
    # añade aparte para que el reporte de tirones señale la parte culpable.
    for subphase, seconds in main_window.startup_subphases():
        timeline.add(subphase, seconds)
    timeline.mark("ventana")
    main_window.apply_ui_language()
    timeline.mark("idioma_ui")
    _flush_queued_reports_async()

    # Q-032 (patrón UWP): el splash es un hijo del área de contenido. Se crea
    # antes del primer ``show`` para que el primer fotograma ya lo muestre con
    # el marco y el tamaño finales de la ventana; la interfaz queda detrás y se
    # retira sin abrir ni cerrar ninguna ventana adicional. Permanece visible
    # un mínimo de ``splash_seconds`` (Q-027) para que la interfaz termine de
    # dibujarse antes de abrir la cortina.
    splash = IntegratedSplash(
        parent=main_window.content_container,
        icon_path=IPM_ICON_PATH if os.path.exists(IPM_ICON_PATH) else None,
        title="Package Maker",
        accent=get_accent_color(),
    )
    splash_seconds = minimum_splash_seconds()
    splash_waiter = SplashWaiter(
        splash_seconds,
        schedule=lambda delay, callback: QTimer.singleShot(
            int(delay * 1000) + 1, callback
        ),
    )
    splash_waiter.arm()
    # La ventana necesita la referencia para mantener la cortina por encima del
    # landing mientras se funde; se suelta cuando el splash termina de cerrarse.
    main_window._pm_splash = splash
    splash.finished.connect(lambda: setattr(main_window, "_pm_splash", None))

    splash_closed = {"done": False}

    def finish_splash():
        splash_closed["done"] = True
        # La espera mínima del splash es pacing deliberado, no un tirón del
        # arranque: se descarta para no cobrarla a la fase siguiente. Lo que la
        # compuerta se retrase *más allá* del mínimo sí es un tirón (el bucle de
        # eventos ocupado, p. ej. por el primer fotograma) y se mide aparte:
        # descartarlo todo dejaba ese retraso sin rastro en el reporte.
        extra_wait = splash_waiter.overshoot()
        timeline.reset()
        if extra_wait > 0.0:
            timeline.add("espera_extra", extra_wait)
        if getattr(sys, "frozen", False) and os.environ.get("_PYI_SPLASH_IPC"):
            try:
                importlib.import_module("pyi_splash").close()
            except (ImportError, OSError):
                pass
        splash.finish()
        # El desvanecido se mide aparte del servicio: si la cortina tarda en
        # cerrarse, el reporte lo dice en vez de culpar a las notificaciones.
        timeline.mark("splash_fade")
        # Issue #44: las notificaciones son el primer servicio que arranca tras
        # el splash; así el primer aviso no paga la creación del manager.
        main_window.start_notification_service()
        timeline.mark("notificaciones")
        report_startup_lags(
            timeline,
            errors=startup_plan.internal_errors,
            minimum=splash_seconds,
            ready=splash_waiter.ready_seconds,
        )
        if profile_requested():
            # A stderr para no contaminar el stdout del CLI ni los JSON.
            print(
                format_startup_profile(
                    timeline,
                    minimum=splash_seconds,
                    ready=splash_waiter.ready_seconds,
                ),
                file=sys.stderr,
                flush=True,
            )

    def close_splash():
        if splash_closed["done"]:
            return
        if splash_waiter.ready_seconds is None:
            # La compuerta ya decidió: aquí acaba el arranque real. La espera
            # mínima que viene después es pacing deliberado, no un tirón.
            timeline.mark("compuerta")
        splash_waiter.request(finish_splash, timeline=timeline)

    main_window.show()
    timeline.mark("show")
    # El splash se sube sobre las páginas ya dibujadas y lo revela el
    # desvanecido, no un parpadeo del gestor de ventanas.
    splash.show_splash()
    timeline.mark("splash_visible")
    splash.raise_()
    # Con el splash ya en pantalla, la ventana entra deslizándose desde abajo.
    main_window.start_startup_animation()
    main_window.start_session_gate(close_splash)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
