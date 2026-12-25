# -*- coding: utf-8 -*-
"""
Persistencia de configuración de PackageMaker en data/pm.data (JSON).
Separa valores editables por el usuario y metadatos de solo lectura (build/compilado).
"""

from __future__ import annotations

import json
import math
import os
import sys
import tempfile
import time
import uuid
from copy import deepcopy
from pathlib import Path
from typing import Any, Dict, Optional

from lib.design_tokens import ACCENT as _DEFAULT_ACCENT
from lib.file_ops import expand_user_path, path_is_file, replace_file
from lib.requirement_lines import decode_requirements_bytes

# Personalización visual bloqueada en ejecutable compilado (definir antes del build)
COMPILED_LOCKED_USER_KEYS = frozenset({
    "custom_accent_color",
    "blur_intensity",
    "window_radius",
    "sidebar_accent_width",
    "card_opacity",
    "ui_density",
})

# Cambios que requieren reiniciar la aplicación
RESTART_REQUIRED_KEYS = frozenset({
    "dpi_scale",
})

# Marca de que el ``config/settings.json`` antiguo ya se importó. Sin ella la
# migración se repetía en cada arranque y devolvía el idioma, las carpetas y la
# apariencia a los valores del archivo legado, pisando lo elegido después.
LEGACY_MIGRATION_KEY = "legacy_config_migrated"

#: Preferencias que son carpetas: se guardan con ``~`` ya expandido para que
#: el CLI, la GUI y la TUI usen la misma ruta real.
PATH_USER_KEYS = ("base_dir", "fluthin_apps")

DEFAULT_USER: Dict[str, Any] = {
    "language": "es",
    "auto_translate": True,
    "base_dir": "",
    "fluthin_apps": "",
    "display_mode": "GhostBlur (Cristal)",
    "touch_mode": False,
    "dpi_scale": 1.0,
    "applied_dpi_scale": 1.0,
    "device_simulation": "laptop",
    "interface_color": "#0d1117",
    "auto_color": True,
    "notifications_enabled": False,
    # Aviso de progreso de tareas largas (Q-012): «ios» usa el diálogo modal;
    # «pushbox» usa la notificación flotante no modal.
    "notification_style": "ios",
    "auto_report_errors": True,
    "default_editor": "",
    "custom_accent_color": _DEFAULT_ACCENT,
    "blur_intensity": 14,
    "window_radius": 12,
    "sidebar_accent_width": 3,
    "card_opacity": 0.08,
    "ui_density": "normal",
    "sidebar_width": 270,
    # Modo de red del build (Q-019): «unrestricted» compila en un entorno
    # aislado por proyecto; «metered» usa el backend embebido sin descargas.
    "network_mode": "unrestricted",
    # Telemetría opcional (Q-001): apagada salvo consentimiento explícito.
    "telemetry_enabled": False,
    "telemetry_endpoint": "",
    "telemetry_consent_at": "",
    # Vigilancia de parches (Q-013, etapa 1): sólo consulta el repositorio.
    "patch_check_enabled": True,
    # Issue #60: consultar también al abrir la ventana (sin esperar intervalo).
    "patch_check_on_startup": True,
    "live_mode": True,
    "ui_font_family": "",
}

_store: Optional["PMDataStore"] = None


def _app_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def _data_dir() -> Path:
    d = _app_root() / "data"
    try:
        d.mkdir(parents=True, exist_ok=True)
    except OSError:
        # Instalación de solo lectura sin carpeta ``data``: se arranca con los
        # valores por defecto y ``save()`` devolverá ``False`` sin romper nada.
        pass
    return d


def pm_data_path() -> Path:
    return _data_dir() / "pm.data"


def legacy_settings_path() -> Path:
    """Ruta del ``config/settings.json`` antiguo, junto a la instalación.

    Resolverla desde ``os.getcwd()`` hacía que un PackageMaker lanzado desde
    otra carpeta no encontrara su archivo legado (y que leyera el
    ``config/settings.json`` de un proyecto abierto).
    """
    return _app_root() / "config" / "settings.json"


def coerce_int(value: Any, default: int) -> int:
    """Convierte ``value`` a entero y cae a ``default`` si no es numérico.

    ``data/pm.data`` es editable a mano: un texto, una lista o ``None`` en una
    clave numérica no debe impedir que arranque la interfaz. ``1e400`` es JSON
    válido pero se decodifica como infinito, y ``int(inf)`` lanza
    ``OverflowError``; por eso los valores no finitos se descartan.
    """
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return int(default)
    if not math.isfinite(number):
        return int(default)
    try:
        return int(number)
    except (OverflowError, ValueError):
        return int(default)


def coerce_float(value: Any, default: float) -> float:
    """Convierte ``value`` a flotante y cae a ``default`` si no es numérico."""
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return float(default)
    if not math.isfinite(number):
        return float(default)
    return number


def coerce_text(value: Any, default: str = "") -> str:
    """Devuelve ``value`` si es texto; si no, ``default``.

    ``data/pm.data`` es editable a mano: una ruta o un idioma guardado como
    número, lista u objeto reventaba en ``os.makedirs`` (``TypeError``) o en
    ``str.lower`` (``AttributeError``) antes de pintar la interfaz.
    """
    return value if isinstance(value, str) else default


def is_compiled_build() -> bool:
    return bool(getattr(sys, "frozen", False))


def _read_json_file(path: Path) -> Any:
    """JSON de un archivo que el usuario puede editar a mano.

    ``data/pm.data`` y el ``config/settings.json`` legado se abren con un editor
    de texto, así que pueden acabar guardados como «UTF-8 con BOM» o «Unicode»
    (UTF-16). Leerlos siempre como UTF-8 descartaba el contenido en silencio
    (``json`` responde ``Unexpected UTF-8 BOM`` o salta ``UnicodeDecodeError``),
    la aplicación arrancaba con los valores por defecto y el siguiente guardado
    borraba el idioma, las carpetas y la sesión del usuario.
    """
    return json.loads(decode_requirements_bytes(path.read_bytes()))


class PMDataStore:
    """Lectura/escritura de data/pm.data."""

    SCHEMA_VERSION = 1

    def __init__(self, path: Optional[Path] = None):
        self.path = path or pm_data_path()
        self._data: Dict[str, Any] = {}
        self.load()

    def load(self) -> Dict[str, Any]:
        data: Any = {}
        if path_is_file(self.path):
            try:
                data = _read_json_file(self.path)
            except (ValueError, OSError):
                data = {}
        # Un pm.data editado a mano (o truncado por un corte de energía) puede
        # seguir siendo JSON válido pero no ser un objeto. Antes eso reventaba
        # en _ensure_structure y la aplicación no arrancaba ni en modo CLI.
        self._data = data if isinstance(data, dict) else {}
        self._ensure_structure()
        self._refresh_readonly()
        return self._data

    def _ensure_structure(self) -> None:
        if not isinstance(self._data, dict):
            self._data = {}
        if "schema_version" not in self._data:
            self._data["schema_version"] = self.SCHEMA_VERSION
        for section in ("user", "readonly", "translation_cache"):
            if not isinstance(self._data.get(section), dict):
                self._data[section] = {}
        user = self._data["user"]
        for key, val in DEFAULT_USER.items():
            if key not in user:
                user[key] = deepcopy(val)

    def _refresh_readonly(self) -> None:
        root = _app_root()
        if not isinstance(self._data.get("readonly"), dict):
            self._data["readonly"] = {}
        ro = self._data["readonly"]
        ro["is_compiled"] = is_compiled_build()
        ro["app_version"] = self._detect_app_version()
        ro["executable_path"] = str(Path(sys.executable).resolve())
        ro["platform_os"] = sys.platform
        ro["python_version"] = sys.version.split()[0]
        ro["data_file"] = str(self.path.resolve())
        ro["app_root"] = str(root)
        if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
            ro["bundle_path"] = str(sys._MEIPASS)
        else:
            ro["bundle_path"] = ""
        if "install_id" not in ro or not ro["install_id"]:
            ro["install_id"] = str(uuid.uuid4())

    def _detect_app_version(self) -> str:
        details = _app_root() / "details.xml"
        if path_is_file(details):
            try:
                import xml.etree.ElementTree as ET
                root = ET.parse(details).getroot()
                v = (root.findtext("version") or "").strip()
                if v.startswith("v"):
                    v = v[1:]
                if v:
                    return v
            except Exception:
                pass
        return "0.0.0"

    def save(self) -> bool:
        """Guarda ``data/pm.data`` de forma atómica.

        Escribir directo sobre el archivo dejaba un JSON truncado si el proceso
        moría a mitad (corte de energía, cierre forzado o un valor que ``json``
        no puede serializar); la sesión siguiente arrancaba con los valores por
        defecto, sin preferencias ni sesión de GitHub. Se escribe en un
        temporal de la misma carpeta y se sustituye con ``os.replace``, que es
        atómico dentro del mismo sistema de archivos.
        """
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self._refresh_readonly()
            fd, temp_name = tempfile.mkstemp(
                dir=str(self.path.parent), prefix=f"{self.path.name}.", suffix=".tmp"
            )
        except OSError:
            return False
        temp_path = Path(temp_name)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(self._data, f, indent=2, ensure_ascii=False)
                f.flush()
                try:
                    os.fsync(f.fileno())
                except OSError:
                    pass
            replace_file(temp_path, self.path)
            return True
        except OSError:
            return False
        finally:
            try:
                temp_path.unlink()
            except OSError:
                pass

    def get_user(self, key: str, default: Any = None) -> Any:
        user = self._data.get("user")
        return user.get(key, default) if isinstance(user, dict) else default

    def get_user_int(self, key: str, default: int) -> int:
        """Lee una preferencia numérica entera con un valor por defecto seguro."""
        return coerce_int(self.get_user(key, default), default)

    def get_user_float(self, key: str, default: float) -> float:
        """Lee una preferencia numérica con un valor por defecto seguro."""
        return coerce_float(self.get_user(key, default), default)

    def set_user(self, key: str, value: Any) -> None:
        if not isinstance(self._data.get("user"), dict):
            self._data["user"] = {}
        if key in PATH_USER_KEYS and isinstance(value, (str, os.PathLike)):
            value = expand_user_path(value)
        self._data["user"][key] = value

    def remove_user(self, key: str) -> None:
        """Elimina una clave de la configuración del usuario."""
        user = self._data.get("user")
        if isinstance(user, dict):
            user.pop(key, None)

    def reset_user_configuration(self) -> bool:
        """Elimina preferencias y cachés de usuario y restaura los valores base.

        No elimina proyectos, paquetes ni la sección de solo lectura necesaria
        para identificar la instalación actual.
        """
        self._data["user"] = deepcopy(DEFAULT_USER)
        self._data["translation_cache"] = {}
        return self.save()

    def get_readonly(self) -> Dict[str, Any]:
        self._refresh_readonly()
        return dict(self._data.get("readonly", {}))

    def is_key_editable(self, key: str) -> bool:
        if key in COMPILED_LOCKED_USER_KEYS and is_compiled_build():
            return False
        return True

    def get_translation_cache(self, lang: str) -> Dict[str, str]:
        cache = self._data.get("translation_cache")
        if not isinstance(cache, dict):
            return {}
        entries = cache.get(lang)
        return dict(entries) if isinstance(entries, dict) else {}

    def set_translation_cache_entry(self, lang: str, key: str, text: str) -> None:
        if not isinstance(self._data.get("translation_cache"), dict):
            self._data["translation_cache"] = {}
        tc = self._data["translation_cache"]
        lang_map = tc.setdefault(lang, {})
        if not isinstance(lang_map, dict):
            lang_map = tc[lang] = {}
        lang_map[key] = text

    def merge_translation_cache(self, lang: str, entries: Dict[str, str]) -> None:
        if not isinstance(self._data.get("translation_cache"), dict):
            self._data["translation_cache"] = {}
        tc = self._data["translation_cache"]
        lang_map = tc.setdefault(lang, {})
        if not isinstance(lang_map, dict):
            lang_map = tc[lang] = {}
        lang_map.update(entries)

    def migrate_from_legacy_config(self, legacy: Dict[str, Any]) -> None:
        """Importa config/settings.json antiguo una sola vez."""
        if not isinstance(legacy, dict):
            return
        mapping = {
            "BASE_DIR": "base_dir",
            "Fluthin_APPS": "fluthin_apps",
            "DISPLAY_MODE": "display_mode",
            "LANGUAGE": "language",
            "device_simulation": "device_simulation",
            "dpi_scale": "dpi_scale",
            "touch_mode": "touch_mode",
            "interface_color": "interface_color",
            "auto_color": "auto_color",
            "auto_translate": "auto_translate",
        }
        text_keys = {"base_dir", "fluthin_apps", "display_mode", "language", "interface_color"}
        for old, new in mapping.items():
            if old not in legacy or legacy[old] is None:
                continue
            if new in text_keys and not isinstance(legacy[old], str):
                # Un settings.json corrupto no debe importar una ruta o un
                # idioma que después rompa el arranque.
                continue
            self.set_user(new, legacy[old])
        if isinstance(legacy.get("LANGUAGE"), str) and legacy["LANGUAGE"]:
            self.set_user("language", legacy["LANGUAGE"].lower()[:2])

    def to_legacy_app_config(self) -> Dict[str, Any]:
        """Compatibilidad con código que espera BASE_DIR en mayúsculas."""
        u = self._data.get("user")
        if not isinstance(u, dict):
            u = {}
        return {
            "BASE_DIR": expand_user_path(coerce_text(u.get("base_dir"), "")),
            "Fluthin_APPS": expand_user_path(coerce_text(u.get("fluthin_apps"), "")),
            "DISPLAY_MODE": coerce_text(u.get("display_mode"), DEFAULT_USER["display_mode"]),
            "LANGUAGE": coerce_text(u.get("language"), "es") or "es",
            "device_simulation": u.get("device_simulation", "laptop"),
            "dpi_scale": u.get("dpi_scale", 1.0),
            "touch_mode": u.get("touch_mode", False),
            "interface_color": coerce_text(u.get("interface_color"), "#0d1117"),
            "auto_color": u.get("auto_color", True),
            "auto_translate": u.get("auto_translate", True),
            "notifications_enabled": u.get("notifications_enabled", False),
            "custom_accent_color": coerce_text(u.get("custom_accent_color"), _DEFAULT_ACCENT),
            "blur_intensity": u.get("blur_intensity", 14),
            "window_radius": u.get("window_radius", 12),
            "sidebar_accent_width": u.get("sidebar_accent_width", 3),
            "card_opacity": u.get("card_opacity", 0.08),
            "ui_density": coerce_text(u.get("ui_density"), "normal"),
            "applied_dpi_scale": u.get("applied_dpi_scale", 1.0),
        }


def get_pm_data() -> PMDataStore:
    global _store
    if _store is None:
        _store = PMDataStore()
    return _store


def load_merged_app_config(
    legacy_config_path: Optional[Path] = None,
    default_base_dir: str = "",
    default_fluthin: str = "",
) -> Dict[str, Any]:
    """Carga pm.data y migra settings.json si hace falta."""
    store = get_pm_data()
    u = store._data.get("user")
    if not isinstance(u, dict):
        u = store._data["user"] = {}
    for key, default in (("base_dir", default_base_dir), ("fluthin_apps", default_fluthin)):
        value = u.get(key)
        if not isinstance(value, str) or not value.strip() or "\x00" in value:
            if default:
                store.set_user(key, default)

    # Una configuración guardada antes de normalizar las rutas puede contener
    # ``~/proyectos`` literal. Se expande al cargar para que BASE_DIR no apunte
    # a una carpeta ``~`` dentro del directorio de trabajo.
    for key in PATH_USER_KEYS:
        value = u.get(key)
        if isinstance(value, (str, os.PathLike)) and str(value).strip():
            expanded = expand_user_path(value)
            if expanded != value:
                store.set_user(key, expanded)

    legacy_path = (
        Path(legacy_config_path)
        if legacy_config_path is not None
        else legacy_settings_path()
    )
    if not store._data.get(LEGACY_MIGRATION_KEY) and path_is_file(legacy_path):
        legacy = None
        try:
            legacy = _read_json_file(legacy_path)
        except (ValueError, OSError):
            legacy = None
        if isinstance(legacy, dict):
            store.migrate_from_legacy_config(legacy)
            # Sólo un archivo legible se marca como migrado: si estaba roto, el
            # siguiente arranque lo vuelve a intentar tras repararlo.
            store._data[LEGACY_MIGRATION_KEY] = time.time()

    store.save()
    return store.to_legacy_app_config()
