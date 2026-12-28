# -*- coding: utf-8 -*-
"""
Internacionalización para PackageMaker.
- Traducciones por clave en lang/<código>.json
- Caché y traducción automática en data/pm.data
"""

from __future__ import annotations

import http.client
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, Optional

from lib.file_ops import read_json_tolerant

try:
    from PyQt6.QtCore import QCoreApplication, QLocale, QTranslator
    PYQT6_AVAILABLE = True
except ImportError:
    PYQT6_AVAILABLE = False
    class QCoreApplication:
        @staticmethod
        def translate(*args): return args[1] if len(args) > 1 else ""

SUPPORTED_LANGUAGES = {
    "es": "Español",
    "en": "English",
    "pt": "Português",
    "fr": "Français",
    "de": "Deutsch",
    "it": "Italiano",
    "ru": "Русский",
    "zh": "中文",
    "ja": "日本語",
    "ko": "한국어",
    "ar": "العربية",
    "nl": "Nederlands",
    "pl": "Polski",
    "tr": "Türkçe",
}

_translation_cache: Dict[str, Dict[str, str]] = {}
#: Catálogo aplanado por idioma, junto al diccionario crudo del que salió. La
#: referencia al crudo permite invalidar por identidad cuando se recarga el
#: fichero (o un test sustituye ``_translation_cache``). Aplanar el catálogo en
#: cada ``tr()`` era cuadrático: 24.816 aplanados durante la construcción de la
#: ventana (issue #19).
_flat_cache: Dict[str, tuple[Dict[str, Any], Dict[str, str]]] = {}
_ui_refresh_callbacks = []

#: Ventana durante la que no se reintenta leer un catálogo que falló al abrirse.
#: Memorizar el fallo para siempre dejaba toda la interfaz con la clave cruda
#: hasta reiniciar si el primer ``tr()`` coincidía con un bloqueo transitorio
#: (antivirus, actualización en curso); no memorizarlo lo reintentaba en cada
#: ``tr()`` y el aviso se repetía miles de veces. Un fallo se recuerda este
#: tiempo y después se vuelve a intentar.
_CATALOG_RETRY_SECONDS = 30.0
_catalog_failures: Dict[str, float] = {}

#: Ventana durante la que no se reintenta la traducción automática tras un fallo
#: de transporte. Sin ella cada ``tr()`` sin traducir pagaba el timeout completo
#: (8 s) y la interfaz se congelaba con la red caída o tras un portal cautivo.
_AUTO_TRANSLATE_COOLDOWN_SECONDS = 60.0
_auto_translate_cooldowns: Dict[tuple[str, str], float] = {}


def _reset_auto_translate_cooldowns() -> None:
    """Olvida los enfriamientos (cambio de idioma explícito o pruebas)."""
    _auto_translate_cooldowns.clear()


def _app_root() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _get_lang_dir() -> str:
    return os.path.join(_app_root(), "lang")


def _load_lang_file(lang_code: str) -> Dict[str, Any]:
    """Catálogo crudo del idioma, memorizado salvo que la lectura falle.

    Un fallo de lectura no se guarda como catálogo vacío: sólo se recuerda
    durante ``_CATALOG_RETRY_SECONDS`` para no repetir el aviso en cada
    ``tr()``. Así un bloqueo transitorio del archivo se recupera sin reiniciar
    la aplicación, y un archivo realmente ilegible no inunda la salida.
    """
    if lang_code in _translation_cache:
        return _translation_cache[lang_code]
    failed_at = _catalog_failures.get(lang_code)
    if failed_at is not None and time.monotonic() - failed_at < _CATALOG_RETRY_SECONDS:
        return {}
    lang_dir = _get_lang_dir()
    file_path = os.path.join(lang_dir, f"{lang_code}.json")
    data: Dict[str, Any] = {}
    try:
        if os.path.exists(file_path):
            loaded = read_json_tolerant(file_path)
            if isinstance(loaded, dict):
                data = loaded
            else:
                print(f"[i18n] {file_path} no contiene un objeto JSON; se ignora")
    except (OSError, ValueError) as e:
        print(f"[i18n] Error cargando {file_path}: {e}")
        _catalog_failures[lang_code] = time.monotonic()
        return {}
    _catalog_failures.pop(lang_code, None)
    _translation_cache[lang_code] = data
    return data


def _flatten_translations(data: Dict[str, Any], prefix: str = "") -> Dict[str, str]:
    result: Dict[str, str] = {}
    if not isinstance(data, dict):
        return result
    for key, value in data.items():
        if key.startswith("_"):
            continue
        full_key = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            result.update(_flatten_translations(value, full_key))
        else:
            result[full_key] = str(value)
    return result


def _flat_catalog(lang_code: str) -> Dict[str, str]:
    """Catálogo del idioma ya aplanado, reutilizado entre llamadas."""
    data = _load_lang_file(lang_code)
    cached = _flat_cache.get(lang_code)
    if cached is not None and cached[0] is data:
        return cached[1]
    flat = _flatten_translations(data)
    _flat_cache[lang_code] = (data, flat)
    return flat


def _auto_translate_google(text: str, source: str, target: str) -> Optional[str]:
    """Traduce con el endpoint público de Google, o ``None`` si no es posible.

    Un fallo de transporte deja el par de idiomas en enfriamiento: reintentar en
    cada cadena sin traducir multiplicaba el timeout por el número de etiquetas.
    """
    if not text or source == target:
        return text
    cooling_key = (source, target)
    if time.monotonic() < _auto_translate_cooldowns.get(cooling_key, 0.0):
        return None
    q = urllib.parse.quote(text)
    url = (
        "https://translate.googleapis.com/translate_a/single"
        f"?client=gtx&sl={source}&tl={target}&dt=t&q={q}"
    )
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "PackageMaker/1.0"},
        )
        with urllib.request.urlopen(req, timeout=8) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        # La respuesta esperada es [[[texto, ...], ...], ...]; un portal cautivo
        # o un proxy puede devolver 200 con un escalar o con listas de números.
        if not isinstance(payload, list) or not payload:
            return None
        segments = payload[0]
        if not isinstance(segments, list):
            return None
        parts = [
            item[0]
            for item in segments
            if isinstance(item, (list, tuple)) and item and isinstance(item[0], str) and item[0]
        ]
        return "".join(parts) if parts else None
    except (OSError, ValueError, TypeError, KeyError, IndexError, http.client.HTTPException):
        # ``ValueError`` cubre un cuerpo que no es UTF-8 (``UnicodeDecodeError``)
        # o que no es JSON; ``HTTPException``, una respuesta truncada. Antes
        # escapaban hasta ``tr()`` y abortaban la construcción de la interfaz.
        _auto_translate_cooldowns[cooling_key] = (
            time.monotonic() + _AUTO_TRANSLATE_COOLDOWN_SECONDS
        )
        return None
    return None


class I18nManager:
    _instance: Optional["I18nManager"] = None
    _translator: Optional['QTranslator'] = None
    _current_lang: str = "es"
    _app: Optional['QCoreApplication'] = None
    _auto_translate: bool = True
    _flat_es: Dict[str, str] = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def initialize(self, app: 'QCoreApplication', lang: str = "es", auto_translate: bool = True):
        self._app = app
        self._auto_translate = auto_translate
        self._flat_es = _flat_catalog("es")
        self.load_translation(lang)

    def initialize_headless(self, lang: str = "es") -> str:
        """Fija el idioma sin ``QApplication`` (CLI, TUI y scripts).

        ``load_translation()`` necesita un ``QCoreApplication`` para instalar el
        ``QTranslator``, así que el CLI headless se quedaba en español aunque el
        usuario hubiera elegido otro idioma. Aquí sólo se fija el catálogo de
        ``lang/<código>.json`` y se apaga la traducción automática para que
        ningún comando salga a la red.
        """
        self._app = None
        self._auto_translate = False
        self._flat_es = _flat_catalog("es")
        code = str(lang or "es").strip().lower()[:2] or "es"
        if code not in SUPPORTED_LANGUAGES:
            code = "es"
        if code != self._current_lang:
            _reset_auto_translate_cooldowns()
        self._current_lang = code
        _load_lang_file(code)
        return code

    def set_auto_translate(self, enabled: bool) -> None:
        self._auto_translate = enabled

    def load_translation(self, lang: str) -> bool:
        if not self._app:
            return False
        lang = str(lang or "es").strip().lower()[:2] or "es"
        if lang not in SUPPORTED_LANGUAGES:
            lang = "es"
        if self._translator:
            self._app.removeTranslator(self._translator)
            self._translator = None
        if lang != self._current_lang:
            # Cambiar de idioma es una petición explícita: se reintenta ya la
            # traducción automática aunque el idioma anterior estuviera en
            # enfriamiento por falta de red.
            _reset_auto_translate_cooldowns()
        self._current_lang = lang
        _load_lang_file(lang)
        if lang == "es":
            self._notify_ui_refresh()
            return True
        base_dir = _app_root()
        qm_path = os.path.join(base_dir, "translations", f"packagemaker_{lang}.qm")
        if os.path.exists(qm_path):
            self._translator = QTranslator()
            if self._translator.load(qm_path):
                self._app.installTranslator(self._translator)
        self._notify_ui_refresh()
        return True

    def _lookup_key(self, key: str) -> Optional[str]:
        flat = _flat_catalog(self._current_lang)
        if key in flat:
            return flat[key]
        if self._current_lang != "es":
            es_flat = _flat_catalog("es")
            if key in es_flat:
                return es_flat[key]
        return None

    def _lookup_by_spanish_text(self, text: str) -> Optional[str]:
        for k, v in self._flat_es.items():
            if v == text:
                return self._lookup_key(k)
        flat = _flat_catalog(self._current_lang)
        return flat.get(text)

    def _cache_get(self, key: str) -> Optional[str]:
        try:
            from lib.pm_data import get_pm_data
            return get_pm_data().get_translation_cache(self._current_lang).get(key)
        except Exception:
            return None

    def _cache_set(self, key: str, value: str) -> None:
        try:
            from lib.pm_data import get_pm_data
            store = get_pm_data()
            store.set_translation_cache_entry(self._current_lang, key, value)
            store.save()
        except Exception:
            pass

    def translate(self, text: str, context: str = "@default") -> str:
        if not text:
            return text
        is_key = "." in text and not text.startswith(" ") and len(text) < 120

        if not is_key:
            # Claves sueltas del grupo común ("cancel", "ok"): se resuelven sin
            # exigir el prefijo para que una clave suelta no caiga al inglés.
            common = self._lookup_key(f"common.{text}")
            if common:
                return common

        if is_key:
            resolved = self._lookup_key(text)
            if resolved:
                return resolved
            source = self._flat_es.get(text, text)
        else:
            if self._current_lang == "es":
                return text
            source = text
            for k, v in self._flat_es.items():
                if v == text:
                    resolved = self._lookup_key(k)
                    if resolved:
                        return resolved
                    text = k
                    is_key = True
                    break

        if self._current_lang == "es":
            return source if is_key else text

        cache_key = text if is_key else f"__text__:{source}"
        cached = self._cache_get(cache_key)
        if cached:
            return cached

        by_text = self._lookup_by_spanish_text(source)
        if by_text:
            return by_text

        if self._translator and self._app:
            qt_t = self._app.translate(context, source)
            if qt_t != source:
                return qt_t

        if self._auto_translate:
            auto = _auto_translate_google(source, "es", self._current_lang)
            if auto:
                self._cache_set(cache_key, auto)
                return auto

        return source

    def get_current_lang(self) -> str:
        return self._current_lang

    def get_supported_languages(self) -> dict:
        return SUPPORTED_LANGUAGES.copy()

    def register_ui_refresh(self, callback) -> None:
        if callback not in _ui_refresh_callbacks:
            _ui_refresh_callbacks.append(callback)

    def _notify_ui_refresh(self) -> None:
        for cb in list(_ui_refresh_callbacks):
            try:
                cb()
            except Exception as e:
                print(f"[i18n] UI refresh error: {e}")


i18n = I18nManager()


def tr(text: str, context: str = "@default") -> str:
    return i18n.translate(text, context)


def _lang_names() -> Dict[str, str]:
    """Nombre nativo de cada idioma (para el selector de Configuración)."""
    return dict(SUPPORTED_LANGUAGES)


def available_language_files() -> list:
    """Idiomas realmente presentes en disco, ordenados y con su nombre nativo.

    Sólo se ofrecen los idiomas cuyo ``lang/<código>.json`` existe; así el
    selector nunca muestra un idioma sin traducción local (antes la lista era
    fija y podía incluir códigos sin fichero).
    """
    lang_dir = _get_lang_dir()
    names = _lang_names()
    codes = []
    try:
        for entry in os.listdir(lang_dir):
            if not entry.endswith(".json"):
                continue
            code = entry[:-5].lower()
            if code in names:
                codes.append(code)
    except OSError:
        pass
    codes.sort(key=lambda c: (c != "es", c != "en", names.get(c, c)))
    return [(code, names[code]) for code in codes]


def get_available_languages() -> list:
    """Idiomas disponibles para la interfaz (sólo los que tienen fichero local)."""
    files = available_language_files()
    return files if files else [("es", SUPPORTED_LANGUAGES["es"])]


def system_default_language() -> str:
    loc = QLocale.system().name().lower()
    code = loc.split("_")[0] if loc else "es"
    available = {c for c, _ in available_language_files()}
    return code if code in available else "es"
