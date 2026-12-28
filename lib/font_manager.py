# -*- coding: utf-8 -*-
"""Descarga, caché y registro versátil de las fuentes de la interfaz.

Las familias preferidas (Roboto, Inter, Noto Sans, Open Sans) no están
instaladas en todos los sistemas. Este módulo las obtiene de Google Fonts,
las guarda en ``data/fonts/`` y las registra en Qt con
``QFontDatabase.addApplicationFont``, de modo que la interfaz use siempre la
tipografía prevista sin depender de lo que traiga el sistema operativo.

Garantías:

* **Integridad**: cada fuente tiene un SHA-256 esperado; una descarga que no
  coincida se descarta.
* **Espejos**: se prueban varias URL (raw.githubusercontent + CDN jsDelivr)
  antes de rendirse.
* **Sin bloqueos**: si no hay red, se usan las copias en caché o el sistema.
* **Sin efectos en import**: el registro en Qt sólo ocurre tras crear
  ``QGuiApplication``.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
import tempfile
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from lib.file_ops import read_json_tolerant

try:  # pragma: no cover - dependencia opcional en entornos headless
    from PyQt6.QtGui import QFontDatabase, QGuiApplication

    QT_AVAILABLE = True
except ImportError:  # pragma: no cover
    QFontDatabase = None
    QGuiApplication = None
    QT_AVAILABLE = False


_GF = "https://raw.githubusercontent.com/google/fonts/main"
_CDN = "https://cdn.jsdelivr.net/gh/google/fonts@main"
_USER_AGENT = "PackageMaker/3.2.7 (+https://github.com/JesusQuijada34/packagemaker)"


@dataclass(frozen=True)
class FontSpec:
    """Fuente descargable con sus espejos y su huella de integridad."""

    key: str
    family: str
    filename: str
    sha256: str
    size: int
    license: str
    license_url: str
    paths: Sequence[str] = field(default_factory=tuple)
    kind: str = "ui"

    def urls(self) -> List[str]:
        """URLs candidatas, en orden de preferencia."""
        urls: List[str] = []
        for path in self.paths:
            urls.append(f"{_GF}/{path}")
        for path in self.paths:
            urls.append(f"{_CDN}/{path}")
        return urls


# Variantes variables (un solo archivo cubre todos los pesos).
FONT_REGISTRY: Dict[str, FontSpec] = {
    "roboto": FontSpec(
        key="roboto",
        family="Roboto",
        filename="Roboto[wdth,wght].ttf",
        sha256="d7598e12c5dbef095ff8272cfc55da0250bd07fbdecbac8a530b9b277872a134",
        size=488584,
        license="Apache-2.0",
        license_url="https://github.com/google/fonts/blob/main/ofl/roboto/LICENSE.txt",
        paths=("ofl/roboto/Roboto%5Bwdth,wght%5D.ttf",),
        kind="ui",
    ),
    "inter": FontSpec(
        key="inter",
        family="Inter",
        filename="Inter[opsz,wght].ttf",
        sha256="29160a80ff49ddcab2c97711247e08b1fab27a484a329ce8b813d820dc559031",
        size=876576,
        license="OFL-1.1",
        license_url="https://github.com/google/fonts/blob/main/ofl/inter/OFL.txt",
        paths=("ofl/inter/Inter%5Bopsz,wght%5D.ttf",),
        kind="ui",
    ),
    "notosans": FontSpec(
        key="notosans",
        family="Noto Sans",
        filename="NotoSans[wdth,wght].ttf",
        sha256="bfb7bb691513f12e734dc346c03a03f784912432d7e3fa8e56efcf906fe86b3d",
        size=2049096,
        license="OFL-1.1",
        license_url="https://github.com/google/fonts/blob/main/ofl/notosans/OFL.txt",
        paths=("ofl/notosans/NotoSans%5Bwdth,wght%5D.ttf",),
        kind="ui",
    ),
    "opensans": FontSpec(
        key="opensans",
        family="Open Sans",
        filename="OpenSans[wdth,wght].ttf",
        sha256="36643644f318a812aab2d2ed3bb98f8cf0872527f835fe9398d95fe6b9adb878",
        size=532636,
        license="OFL-1.1",
        license_url="https://github.com/google/fonts/blob/main/ofl/opensans/OFL.txt",
        paths=("ofl/opensans/OpenSans%5Bwdth,wght%5D.ttf",),
        kind="ui",
    ),
    "jetbrainsmono": FontSpec(
        key="jetbrainsmono",
        family="JetBrains Mono",
        filename="JetBrainsMono[wght].ttf",
        sha256="48715a42ec242c21e9f02692891e147d022299a52e48d5e413e1a942193ffeda",
        size=187208,
        license="OFL-1.1",
        license_url="https://github.com/google/fonts/blob/main/ofl/jetbrainsmono/OFL.txt",
        paths=("ofl/jetbrainsmono/JetBrainsMono%5Bwght%5D.ttf",),
        kind="mono",
    ),
}

# Orden de preferencia de las familias de interfaz.
UI_PREFERENCE: Sequence[str] = ("roboto", "inter", "notosans", "opensans")
# Orden de preferencia de las familias monoespaciadas.
MONO_PREFERENCE: Sequence[str] = ("jetbrainsmono",)

# Familias registradas desde disco en esta sesión (key -> familia Qt).
_loaded: Dict[str, str] = {}
# Rutas de archivos ya registrados, para no repetir addApplicationFont.
_registered_paths: set = set()
# Familia que devolvió Qt al registrar cada ruta (ruta -> familia).
_registered_families: Dict[str, str] = {}
# Firma (ruta, tamaño, mtime) de la caché en el último escaneo completo. El
# arranque resuelve la fuente tres veces (``app_font`` dos veces y
# ``code_font``); sin ella cada resolución releía y hasheaba los 4 MB de
# fuentes en caché.
_scan_signature: Optional[tuple] = None
# Familias que conoce Qt (sistema + registradas). ``QFontDatabase.families()``
# es la llamada más cara de la fase «fuente» en Windows; se enumera una vez.
_system_families: Optional[frozenset] = None
# Resultado de ``family_available()`` por familia (clave en minúsculas). El
# arranque resuelve la tipografía dos veces (``main`` y la ventana) y pregunta
# por las mismas familias; sin esta caché cada resolución repetía el sondeo.
_family_availability: Dict[str, bool] = {}
# Familia resuelta que se conserva entre arranques. En Windows
# ``QFontDatabase.families()`` es la llamada más cara de la fase «fuente»
# (7,19 s en el equipo del issue #134); recordar la familia elegida evita
# enumerar el catálogo del sistema en cada inicio. La entrada caduca y se
# invalida sola si cambia la caché de fuentes descargadas.
_PREFERENCE_CACHE_NAME = ".preferred_families.json"
_PREFERENCE_CACHE_TTL_SECONDS = 7 * 24 * 60 * 60


def _cache_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def font_cache_dir(*, create: bool = True) -> Path:
    """Directorio de caché de fuentes (``data/fonts``).

    Con ``create=False`` no se toca el disco, para poder consultar el estado en
    instalaciones de solo lectura sin lanzar ``OSError``.
    """
    directory = _cache_root() / "data" / "fonts"
    if create:
        directory.mkdir(parents=True, exist_ok=True)
    return directory


def spec_for(key: str) -> FontSpec:
    try:
        return FONT_REGISTRY[key]
    except KeyError as exc:
        raise KeyError(f"Fuente desconocida: {key!r}") from exc


def cached_path(key: str, *, create: bool = True) -> Path:
    return font_cache_dir(create=create) / spec_for(key).filename


def verify_file(path: Path, expected_sha256: str) -> bool:
    """Comprueba la huella SHA-256 de un archivo."""
    digest = hashlib.sha256()
    try:
        if not path.is_file():
            return False
        with open(path, "rb") as handle:
            for chunk in iter(lambda: handle.read(1 << 20), b""):
                digest.update(chunk)
    except OSError:
        return False
    return digest.hexdigest().lower() == expected_sha256.lower()


def is_cached(key: str) -> bool:
    """True si la fuente está en caché y su integridad es correcta."""
    spec = spec_for(key)
    try:
        return verify_file(cached_path(key, create=False), spec.sha256)
    except OSError:
        return False


def cached_keys() -> List[str]:
    return [key for key in FONT_REGISTRY if is_cached(key)]


def _fetch(url: str, timeout: float) -> Optional[bytes]:
    request = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read()
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError):
        return None


def download_font(
    key: str,
    *,
    timeout: float = 30.0,
    force: bool = False,
    log_callback=None,
) -> Optional[Path]:
    """Descarga una fuente a la caché verificando su SHA-256.

    Devuelve la ruta local o ``None`` si ningún espejo sirvió un archivo
    íntegro. La escritura es atómica: se descarga a un temporal y se renombra
    sólo tras validar la huella.
    """
    spec = spec_for(key)

    def log(message: str) -> None:
        if log_callback:
            log_callback(message)

    destination = cached_path(key, create=False)
    if not force and is_cached(key):
        log(f"[FONT] {spec.family}: ya en caché ({destination.name})")
        return destination

    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        log(f"[FONT] {spec.family}: caché no escribible ({exc})")
        return None

    for url in spec.urls():
        payload = _fetch(url, timeout)
        if not payload:
            log(f"[FONT] {spec.family}: fallo al descargar desde {url}")
            continue
        digest = hashlib.sha256(payload).hexdigest()
        if digest.lower() != spec.sha256.lower():
            log(f"[FONT] {spec.family}: huella inválida desde {url}, se descarta")
            continue

        try:
            handle, tmp_name = tempfile.mkstemp(
                dir=str(destination.parent), prefix=f".{spec.key}.", suffix=".part"
            )
        except OSError as exc:
            log(f"[FONT] {spec.family}: no se pudo escribir en caché ({exc})")
            return None
        try:
            with os.fdopen(handle, "wb") as tmp_file:
                tmp_file.write(payload)
            shutil.move(tmp_name, destination)
        except OSError as exc:
            log(f"[FONT] {spec.family}: no se pudo guardar ({exc})")
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
            continue
        log(f"[FONT] {spec.family}: descargada y verificada ({len(payload)} bytes)")
        return destination

    log(f"[FONT] {spec.family}: no disponible (sin red o espejos caídos)")
    return None


def ensure_fonts(
    keys: Optional[Sequence[str]] = None,
    *,
    download: bool = True,
    timeout: float = 30.0,
    force: bool = False,
    log_callback=None,
) -> Dict[str, Optional[Path]]:
    """Garantiza que las fuentes indicadas estén en caché.

    Con ``download=False`` sólo se consideran las copias ya presentes, lo que
    permite arranques totalmente offline.
    """
    selected = list(keys) if keys else list(UI_PREFERENCE) + list(MONO_PREFERENCE)
    result: Dict[str, Optional[Path]] = {}
    for key in selected:
        spec_for(key)  # valida que la clave exista
        try:
            if is_cached(key):
                result[key] = cached_path(key, create=False)
                continue
            if not download:
                result[key] = None
                continue
            result[key] = download_font(
                key, timeout=timeout, force=force, log_callback=log_callback
            )
        except OSError:
            result[key] = None
    return result


def register_font_file(path: Path) -> Optional[str]:
    """Registra un archivo de fuente en Qt. Devuelve la familia o ``None``.

    Requiere una ``QGuiApplication`` viva: ``addApplicationFont`` no funciona
    sin ella.
    """
    if not QT_AVAILABLE or QGuiApplication.instance() is None:
        return None
    resolved = str(Path(path).resolve())
    if resolved in _registered_paths:
        return _registered_families.get(resolved)
    font_id = QFontDatabase.addApplicationFont(resolved)
    if font_id == -1:
        return None
    families = QFontDatabase.applicationFontFamilies(font_id)
    if not families:
        return None
    _registered_paths.add(resolved)
    _registered_families[resolved] = families[0]
    # La familia recién registrada pasa a formar parte de ``families()``.
    global _system_families
    _system_families = None
    _family_availability.clear()
    return families[0]


def _cache_signature() -> tuple:
    """Firma barata de la caché: nombre, tamaño y mtime de cada fuente.

    Cambia si una fuente aparece, se reemplaza o se borra, de modo que la
    caché de familias se invalida sola sin leer los archivos.
    """
    signature = []
    for key in FONT_REGISTRY:
        try:
            path = cached_path(key, create=False)
            stat = path.stat()
            signature.append((key, str(path), stat.st_size, stat.st_mtime_ns))
        except OSError:
            signature.append((key, None, None, None))
    return tuple(signature)


def preference_cache_path() -> Path:
    """Archivo donde se recuerda la familia resuelta entre arranques."""
    return font_cache_dir(create=False) / _PREFERENCE_CACHE_NAME


def _signature_tokens() -> list:
    """Firma serializable de la caché de fuentes descargadas."""
    return [list(item) for item in _cache_signature()]


def _read_preference_cache() -> dict:
    try:
        payload = read_json_tolerant(preference_cache_path())
    except (OSError, ValueError):
        return {}
    return payload if isinstance(payload, dict) else {}


def cached_resolved_family(kind: str = "ui") -> Optional[str]:
    """Familia resuelta en un arranque anterior, si la caché sigue vigente.

    Sólo se devuelve cuando la caché de fuentes descargadas no cambió y la
    entrada no ha caducado; en cualquier otro caso se vuelve a resolver. Así
    una fuente nueva (descargada o eliminada) se nota en el siguiente arranque.
    """
    if not QT_AVAILABLE or QGuiApplication.instance() is None:
        return None
    entry = _read_preference_cache().get(str(kind))
    if not isinstance(entry, dict):
        return None
    if entry.get("signature") != _signature_tokens():
        return None
    try:
        checked_at = float(entry.get("checked_at") or 0)
    except (TypeError, ValueError):
        return None
    if time.time() - checked_at > _PREFERENCE_CACHE_TTL_SECONDS:
        return None
    family = str(entry.get("family") or "").strip()
    return family or None


def remember_resolved_family(kind: str, family: str) -> None:
    """Guarda la familia elegida para no enumerar el catálogo en cada inicio."""
    family = str(family or "").strip()
    if not family or not QT_AVAILABLE:
        return
    path = preference_cache_path()
    payload = _read_preference_cache()
    signature = _signature_tokens()
    now = time.time()
    current = payload.get(str(kind))
    try:
        current_checked = (
            float(current.get("checked_at") or 0)
            if isinstance(current, dict)
            else 0.0
        )
    except (TypeError, ValueError):
        current_checked = 0.0
    if (
        isinstance(current, dict)
        and current.get("family") == family
        and current.get("signature") == signature
        and now - current_checked <= _PREFERENCE_CACHE_TTL_SECONDS
    ):
        return
    payload[str(kind)] = {
        "family": family,
        "signature": signature,
        "checked_at": now,
    }
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_name(path.name + ".tmp")
        temporary.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        os.replace(temporary, path)
    except OSError:
        pass


def load_cached_fonts(log_callback=None, *, force: bool = False) -> Dict[str, str]:
    """Registra en Qt todas las fuentes disponibles en caché.

    Debe invocarse **después** de crear ``QApplication``. Devuelve el mapa
    ``key -> familia Qt`` de las fuentes registradas. Si la caché no cambió
    desde el último escaneo se devuelve el resultado guardado, para no repetir
    el hash de cada archivo en cada resolución de fuente del arranque.
    """
    if not QT_AVAILABLE or QGuiApplication.instance() is None:
        return dict(_loaded)
    global _scan_signature
    signature = _cache_signature()
    if not force and _scan_signature == signature:
        return dict(_loaded)
    for key, spec in FONT_REGISTRY.items():
        try:
            path = cached_path(key, create=False)
            if not verify_file(path, spec.sha256):
                continue
            family = register_font_file(path)
        except OSError:
            continue
        if family:
            _loaded[key] = family
            if log_callback:
                log_callback(f"[FONT] Registrada {family} desde {path.name}")
    _scan_signature = signature
    return dict(_loaded)


def loaded_families() -> Dict[str, str]:
    """Familias registradas desde disco en esta sesión."""
    return dict(_loaded)


def installed_system_families() -> set:
    """Familias conocidas por Qt (sistema + registradas).

    Se enumeran una sola vez por proceso: en Windows la consulta recorre todas
    las fuentes instaladas y el arranque la pedía seis veces (dos por cada
    ``app_font``/``code_font``), lo que dominaba la fase «fuente».
    """
    if not QT_AVAILABLE or QGuiApplication.instance() is None:
        return set()
    global _system_families
    if _system_families is None:
        _system_families = frozenset(
            name.casefold() for name in QFontDatabase.families()
        )
    return set(_system_families)


def family_available(family: str) -> bool:
    """True si Qt conoce *family* (instalada o registrada en esta sesión).

    La consulta se resuelve contra la lista de familias, enumerada **una sola
    vez** por proceso, y el resultado se guarda por familia. Sondear cada
    familia con ``QFontInfo`` parecía más barato, pero en Windows resuelve la
    fuente completa en cada consulta: la fase «fuente» pasó de 0,63 s (issue
    #37, enumeración cacheada) a 13,79 s (issue #51, ``QFontInfo``) en el mismo
    equipo de dos núcleos.
    """
    if not QT_AVAILABLE or QGuiApplication.instance() is None:
        return False
    name = str(family or "").strip()
    if not name:
        return False
    key = name.casefold()
    known = _family_availability.get(key)
    if known is not None:
        return known
    available = key in installed_system_families()
    _family_availability[key] = available
    return available


def resolve_family(preference: Sequence[str], kind: str = "ui") -> Optional[str]:
    """Devuelve la mejor familia disponible para ``preference``.

    Prioriza las fuentes registradas desde la caché del proyecto sobre las del
    sistema, para que el aspecto sea idéntico en cualquier máquina.
    """
    for key in preference:
        family = _loaded.get(key)
        if family:
            return family
    for key in preference:
        spec = FONT_REGISTRY.get(key)
        if spec and family_available(spec.family):
            return spec.family
    return None


def available_fonts_report() -> Dict[str, Dict[str, object]]:
    """Estado de cada fuente: caché, integridad y registro en Qt."""
    report: Dict[str, Dict[str, object]] = {}
    for key, spec in FONT_REGISTRY.items():
        try:
            path = cached_path(key, create=False)
            cached = verify_file(path, spec.sha256)
        except OSError:
            path, cached = None, False
        report[key] = {
            "family": spec.family,
            "kind": spec.kind,
            "license": spec.license,
            "cached": cached,
            "path": str(path) if cached else None,
            "registered": _loaded.get(key),
            "expected_size": spec.size,
        }
    return report


def write_license_notice(directory: Optional[Path] = None) -> Optional[Path]:
    """Escribe el aviso de licencias de las fuentes descargadas.

    Devuelve ``None`` si la caché no se puede escribir (instalación de solo
    lectura): un aviso ausente no debe tumbar la descarga ni la interfaz.
    """
    try:
        target_dir = Path(directory) if directory else font_cache_dir()
        target_dir.mkdir(parents=True, exist_ok=True)
        notice = target_dir / "FONT-LICENSES.txt"
        lines = [
            "Fuentes descargadas por PackageMaker (Google Fonts)",
            "=" * 60,
            "",
        ]
        for spec in FONT_REGISTRY.values():
            lines.append(f"{spec.family} ({spec.filename})")
            lines.append(f"  Licencia: {spec.license}")
            lines.append(f"  Texto:    {spec.license_url}")
            lines.append("")
        notice.write_text("\n".join(lines), encoding="utf-8")
        return notice
    except OSError:
        return None
