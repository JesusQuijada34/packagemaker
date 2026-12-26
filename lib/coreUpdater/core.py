#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Core utilities and logic for the updater system.
"""
import sys
import os
import http.client
import subprocess
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

from lib.file_ops import read_xml_tolerant

# requests con fallback a urllib
try:
    import requests
except ImportError:
    requests = None


def install_root() -> Path:
    """Carpeta de la instalación: la del ejecutable, o la raíz del repositorio.

    ``details.xml`` y el destino de una actualización no pueden salir del
    directorio de trabajo: un acceso directo con otro «Iniciar en», una consola
    abierta en el escritorio o un ``--silent`` desde una tarea programada
    apuntaban a una carpeta ajena y ``apply_tree`` borraba lo que hubiera en
    ella (R-4b7e1d92). ``PM_INSTALL_ROOT`` permite fijarla en instalaciones
    portátiles.
    """
    override = os.environ.get("PM_INSTALL_ROOT", "").strip()
    if override:
        return Path(override).expanduser()
    compiled = globals().get("__compiled__")
    if compiled is not None:
        containing = str(getattr(compiled, "containing_dir", "") or "")
        if containing:
            return Path(containing)
    if getattr(sys, "frozen", False) or hasattr(sys, "_MEIPASS"):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


def details_xml_path() -> Path:
    """Ruta absoluta del ``details.xml`` de la instalación."""
    return install_root() / "details.xml"


# --- CONFIG ---
XML_PATH = str(details_xml_path())
#: El log vive junto a la instalación, no en la carpeta desde la que se lance.
LOG_PATH = str(install_root() / "updater_log.txt")
CHECK_INTERVAL = 60
GITHUB_API = "https://api.github.com"

# --- CACHE EN MEMORIA ---
_memory_cache = {}

def log(msg):
    ts = datetime.now().strftime("[%Y-%m-%d %H:%M:%S]")
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(f"{ts} {msg}\n")
    except OSError:
        pass
    print(f"{ts} {msg}")

def _rXml(path):
    try:
        root = read_xml_tolerant(path)
        return {
            "app": root.findtext("app", "").strip(),
            "version": root.findtext("version", "").strip(),
            "platform": root.findtext("platform", "").strip(),
            "author": root.findtext("author", "").strip(),
            "name": root.findtext("name", ""),
            "publisher": root.findtext("publisher", "").strip()
        }
    except (OSError, ET.ParseError):
        return {}

def _rXml_r(author, app):
    url = f"https://raw.githubusercontent.com/{author}/{app}/main/details.xml"
    try:
        if requests:
            r = requests.get(url, timeout=10)
            if r.status_code == 200:
                return ET.fromstring(r.text).findtext("version", "").strip()
        else:
            # Fallback usando urllib
            import urllib.request
            with urllib.request.urlopen(url, timeout=10) as response:
                if response.status == 200:
                    content = response.read().decode('utf-8')
                    return ET.fromstring(content).findtext("version", "").strip()
    except Exception:
        pass
    return ""

def _check_url_exists(url):
    """Verifica si una URL existe (HEAD request).

    Es una comprobación *best-effort*: los metadatos del proyecto pueden
    producir una URL imposible (acentos sin ``requests`` → ``UnicodeEncodeError``,
    espacios o byte NUL → ``InvalidURL``). Ninguno de esos casos debe tumbar al
    updater: se tratan como «no existe».
    """
    if requests:
        try:
            r = requests.head(url, timeout=15, allow_redirects=True)
            return r.status_code == 200
        except (requests.RequestException, ValueError):
            pass
    else:
        # Fallback usando urllib
        try:
            import urllib.error
            import urllib.request
            req = urllib.request.Request(url, method='HEAD')
            with urllib.request.urlopen(req, timeout=15) as response:
                return response.status == 200
        except (OSError, ValueError, urllib.error.URLError, http.client.HTTPException):
            pass
    return False

def _fR(author, app, version, platform, publisher):
    from lib.projectNameFormatter import ProjectNameFormatter
    try:
        filename = ProjectNameFormatter.format_iflapp_filename(publisher, app, version, platform)
    except ValueError as exc:
        # La versión, el publisher o el app remotos pueden no ser canónicos
        # (etiquetas como "1.0 beta"). Sin nombre canónico no hay asset que
        # descargar; antes la excepción escapaba y dejaba un traceback.
        log(f"[WARN] Metadatos remotos no canónicos; se omite el .iflapp: {exc}")
        return None
    url = f"https://github.com/{author}/{app}/releases/download/{version}/{filename}"
    if _check_url_exists(url):
        return url
    return None

def _fR_exe(author, app, version, platform, publisher):
    """Busca ejecutable setup con formato: Publisher.App-Version-Platform.exe"""
    # Formato largo de packagemaker: Publisher.App-Version-Platform.exe
    exe_patterns = [
        f"{publisher}.{app}-{version}-{platform}.exe",
        f"{publisher}.{app}.{version}-{platform}.exe",
        f"{publisher}-{app}-{version}-{platform}.exe",
        f"{app}-{version}-{platform}.exe",
        f"{publisher}.{app}-Setup-{version}.exe",
        f"{app}-Setup-{version}.exe",
        f"{publisher}.{app}-{version}.exe",
    ]
    
    for filename in exe_patterns:
        url = f"https://github.com/{author}/{app}/releases/download/{version}/{filename}"
        if _check_url_exists(url):
            log(f"[EXE] Setup encontrado: {filename}")
            return url, filename
    
    return None, None

def cache_get(key):
    """Obtiene valor de caché en memoria."""
    return _memory_cache.get(key)

def cache_set(key, value):
    """Guarda valor en caché en memoria."""
    _memory_cache[key] = value

def cache_clear():
    """Limpia caché en memoria."""
    _memory_cache.clear()

class KillerLogic:
    @staticmethod
    def kill_target(target_name):
        """Termina procesos por nombre sin interpolar comandos en un shell."""
        process_name = os.path.basename(str(target_name)).strip()
        if not process_name:
            log("Kill error: empty process name")
            return False

        try:
            if sys.platform == "win32":
                commands = [
                    ["taskkill", "/F", "/IM", f"{process_name}.exe"],
                    ["taskkill", "/F", "/IM", process_name],
                ]
            elif sys.platform == "darwin":
                commands = [["pkill", "-9", "-x", process_name]]
            else:
                commands = [["pkill", "-9", "-x", process_name]]

            for command in commands:
                result = subprocess.run(
                    command,
                    capture_output=True,
                    text=True,
                    shell=False,
                    check=False,
                )
                if result.returncode == 0:
                    log(f"Proceso terminado: {process_name}")
                    return True
            return False
        except (OSError, ValueError) as e:
            log(f"Kill error: {e}")
            return False
