#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Installation functions for the updater system.
"""
import os
import sys
import shutil
import tempfile
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

# PyQt6 imports con fallback
try:
    from PyQt6.QtWidgets import QApplication
    PYQT6_AVAILABLE = True
except ImportError:
    PYQT6_AVAILABLE = False
    QApplication = None

from .core import log, _rXml, _rXml_r, _fR, _fR_exe, install_root
from lib import leviathan_bridge
from lib.file_ops import (
    path_exists,
    path_is_dir,
    path_is_file,
    remove_tree,
    replace_tree,
    write_text_atomic,
)
from lib.i18n import tr
from lib.projectNameFormatter import ProjectNameFormatter

# Windows y GUI con fallback
try:
    from .windows import ModernUpdaterWindow, IFLAPPInstallerWindow, EXEInstallerWindow, LicenseTermsDialog
except ImportError:
    ModernUpdaterWindow = object
    IFLAPPInstallerWindow = object
    EXEInstallerWindow = object
    LicenseTermsDialog = object

# --- LEVIATHAN UI CHECK ---
try:
    InmersiveSplash = leviathan_bridge.attribute("InmersiveSplash")
    HAS_LEVIATHAN = True
except ImportError:
    HAS_LEVIATHAN = False


def get_templates_source_dir(source_dir=None):
    """Obtiene el directorio fuente de plantillas.

    Con *source_dir* busca sólo dentro de la carpeta extraída que le pasa el
    worker; sin él mantiene el respaldo histórico (``update_temp_extracted`` y
    el directorio de trabajo), que sólo servía cuando el updater se lanzaba
    desde la instalación.
    """
    if source_dir is not None:
        roots = [Path(source_dir)]
    else:
        roots = [Path("update_temp_extracted"), Path(".")]
    for root in roots:
        for relative in (Path("src") / "templates", Path("templates")):
            candidate = root / relative
            if candidate.is_dir():
                return candidate
    return None


def get_templates_target_dir():
    """Obtiene el directorio destino de plantillas."""
    if getattr(sys, "frozen", False):
        if hasattr(sys, "_MEIPASS"):
            return Path(sys._MEIPASS) / "src" / "templates"
        return Path(sys.executable).resolve().parent / "src" / "templates"
    # Desde el código fuente el destino es la misma raíz que lee el motor de
    # plantillas. ``lib/coreUpdater/installer.py`` está dos niveles por debajo de
    # ``lib/``, así que subir sólo dos dejaba las plantillas en ``lib/src``.
    from lib.makeselfEngine.templates import get_templates_root

    return get_templates_root()


def _same_content(first: Path, second: Path) -> bool:
    """``True`` si los dos archivos tienen el mismo contenido."""
    try:
        if first.stat().st_size != second.stat().st_size:
            return False
        return first.read_bytes() == second.read_bytes()
    except OSError:
        return False


def sync_templates_to_local(source_dir=None):
    """Sincroniza plantillas desde el directorio de actualización al directorio local.

    La actualización es la fuente de verdad: se copia lo que no existe y lo que
    cambió. La fecha no decide nada, porque el ZIP del parche conserva la fecha
    del equipo que lo generó y puede ser anterior a la del archivo instalado;
    comparar sólo ``st_mtime`` dejaba plantillas viejas tras actualizar.

    Returns:
        tuple: (success: bool, message: str, files_synced: list)
    """
    source = get_templates_source_dir(source_dir)
    target = get_templates_target_dir()
    files_synced = []
    
    if not source or not source.is_dir():
        return False, "No se encontró directorio de plantillas en actualización", []
    
    log(f"[TEMPLATE SYNC] Fuente: {source}")
    log(f"[TEMPLATE SYNC] Destino: {target}")
    
    try:
        target.mkdir(parents=True, exist_ok=True)
        
        # Estructura de carpetas a sincronizar
        template_folders = ["config", "docs", "lib", "project"]
        
        for folder in template_folders:
            src_folder = source / folder
            tgt_folder = target / folder
            
            if src_folder.is_dir():
                tgt_folder.mkdir(parents=True, exist_ok=True)
                
                for item in src_folder.rglob("*"):
                    if item.is_file():
                        rel_path = item.relative_to(src_folder)
                        tgt_file = tgt_folder / rel_path
                        
                        # Copiar lo que falta o cambió: la fecha no decide.
                        if not tgt_file.exists() or not _same_content(item, tgt_file):
                            tgt_file.parent.mkdir(parents=True, exist_ok=True)
                            shutil.copy2(item, tgt_file)
                            files_synced.append(str(rel_path))
                            log(f"[TEMPLATE SYNC] Sincronizado: {rel_path}")
        
        if files_synced:
            return True, f"Sincronizadas {len(files_synced)} plantillas", files_synced
        else:
            return True, "Plantillas ya actualizadas", []
            
    except Exception as e:
        log(f"[TEMPLATE SYNC] Error: {e}")
        return False, str(e), []


def _start_splash(title, subtitle=None):
    """Lanza el splash del updater o ``None`` si el framework no está.

    ``InmersiveSplash`` construye su interfaz en ``launch()`` y no acepta
    ``brand``/``tagline``/``duration``: con esos argumentos el ``TypeError`` se
    registraba en el log y el splash nunca aparecía.
    """
    if not HAS_LEVIATHAN:
        return None
    try:
        splash = InmersiveSplash(title=title, subtitle=subtitle)
        splash.launch()
        if QApplication is not None:
            QApplication.processEvents()
        return splash
    except Exception as e:
        log(f"[Splash Error] {e}")
        return None


def install_iflapp(iflapp_path, target_dir=None, silent=False):
    """Instala un archivo .iflapp en el directorio especificado.
    
    Args:
        iflapp_path: Ruta al archivo .iflapp
        target_dir: Directorio destino (opcional)
        silent: Si True, no muestra interfaz gráfica
    
    Returns:
        tuple: (success: bool, message: str)
    """
    from .workers import IFLAPPInstallerWorker
    
    if not os.path.exists(iflapp_path):
        return False, f"Archivo no encontrado: {iflapp_path}"
    
    if silent:
        # Modo silencioso: sin interfaz
        worker = IFLAPPInstallerWorker(iflapp_path, target_dir or os.path.join(os.getcwd(), "installed_app"))
        
        # Ejecutar síncronamente: el worker devuelve el resultado real, porque
        # antes un paquete corrupto se reportaba como "Instalación completada".
        try:
            installed = worker.run()
        except Exception as e:
            return False, str(e)
        if installed is False:
            return False, worker.error or "No se pudo instalar el paquete"
        return True, "Instalación completada"
    else:
        # Modo GUI: la ventana instala en un hilo, así que el bucle de eventos
        # debe correr hasta que termine. Antes el ``app.exec()`` colgaba de
        # ``if not QApplication.instance()``, que nunca se cumplía porque la
        # instancia se acababa de crear: ``updater.py --install`` salía sin
        # instalar nada.
        existing_app = QApplication.instance()
        app = existing_app or QApplication(sys.argv)

        splash = _start_splash(
            tr("updater.installing_package"), os.path.basename(str(iflapp_path))
        )
        window = IFLAPPInstallerWindow(iflapp_path, target_dir)
        if splash:
            splash.close()

        result = {}
        window.finished.connect(
            lambda ok, msg: result.update(ok=bool(ok), message=str(msg or ""))
        )
        window.show()

        if existing_app is None:
            app.exec()
        if result:
            return result["ok"], result["message"]
        if existing_app is not None:
            return True, "Ventana mostrada"
        return False, tr("updater.install_cancelled")


def _destination_name(name) -> str:
    """Nombre de carpeta válido derivado del paquete o de la carpeta de origen.

    ``Path("...iflapp").stem`` es ``".."`` y ``Path("carpeta/..").name`` también:
    el destino pasaba a ser la carpeta padre (o la propia carpeta de apps) y el
    aplicado por diferencias borraba los archivos que el paquete no traía.
    Devuelve ``""`` si el nombre no sirve como un único componente de ruta.
    """
    text = str(name or "").strip()
    if text in ("", ".", "..") or "/" in text or "\\" in text:
        return ""
    return text


def install_iflapp_to_apps(iflapp_path, apps_dir, *, progress=None):
    """Instala un ``.iflapp`` en la carpeta de apps: ``(ok, detalle, destino)``.

    Reutiliza ``install_iflapp`` en modo silencioso, que extrae el contenedor,
    aplica las diferencias sobre el destino y conserva ``data/``. El destino es
    ``<apps>/<nombre del paquete>``, es decir, el archivo sin ``.iflapp``.
    """
    source = Path(str(iflapp_path or "").strip()).expanduser()
    if not path_is_file(source):
        return False, f"Archivo no encontrado: {source}", ""
    if source.suffix.lower() != ".iflapp":
        return False, f"No es un paquete .iflapp: {source.name}", ""
    folder = _destination_name(source.stem)
    if not folder:
        return (
            False,
            f"El nombre del paquete no puede usarse como carpeta de la app: {source.name}",
            "",
        )
    target = Path(str(apps_dir or "").strip()).expanduser() / folder
    if progress is not None:
        progress(tr("updater.status_unpacking"))
    existed = path_exists(target)
    ok, detail = install_iflapp(str(source), str(target), silent=True)
    if not ok:
        # El instalador crea el destino antes de extraer: un paquete corrupto
        # dejaba una carpeta vacía en Fluthin Apps.
        if not existed:
            remove_tree(target)
        return False, detail, str(target)
    return True, "", str(target)


def write_missing_details_xml(destination):
    """Crea ``details.xml`` en *destination* si el paquete instalado no lo trae.

    Los metadatos salen del nombre canónico de la carpeta cuando lo es; si no,
    se usa el nombre tal cual. El proyecto de origen nunca se modifica.

    Los valores se escapan: el nombre de una carpeta puede llevar ``&`` o ``<``
    (``Tom & Jerry``) y el XML quedaba mal formado, así que el ``updater.py``
    instalado registraba «No se pudo leer details.xml» y no comprobaba
    actualizaciones (R-7a2c9f53). La versión sale completa
    (``vX.x[.z]-YY.MM-HH.MM``) cuando el nombre canónico aporta la marca
    temporal: sin ella el actualizador nunca la igualaba con la del repositorio
    y ofrecía la misma actualización en cada arranque.
    """
    root = Path(destination)
    path = root / "details.xml"
    if path_is_file(path):
        return False
    parsed = ProjectNameFormatter.parse_project_folder(root.name) or {}
    app_id = escape(str(parsed.get("app") or root.name))
    publisher = escape(str(parsed.get("publisher") or "Unknown"))
    version = str(parsed.get("version") or "1.0")
    timestamp = parsed.get("timestamp")
    version_full = f"v{version}-{timestamp}" if timestamp else f"v{version}"
    platform = escape(str(parsed.get("platform") or "Danenone"))
    content = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        "<app>\n"
        f"  <publisher>{publisher}</publisher>\n"
        f"  <app>{app_id}</app>\n"
        f"  <name>{app_id}</name>\n"
        f"  <version>{escape(version_full)}</version>\n"
        f"  <platform>{platform}</platform>\n"
        "  <author>Unknown</author>\n"
        "  <description>Paquete instalado desde carpeta</description>\n"
        "</app>\n"
    )
    write_text_atomic(path, content)
    return True


def install_folder_to_apps(folder_path, apps_dir, *, progress=None):
    """Copia una carpeta de proyecto a la carpeta de apps: ``(ok, detalle, destino)``.

    La copia se intercambia sólo cuando está completa (``replace_tree``), así un
    fallo no deja la instalación anterior a medias. El ``details.xml`` que falte
    se crea en la copia, nunca en el proyecto de origen.
    """
    source = Path(str(folder_path or "").strip()).expanduser()
    if not path_is_dir(source):
        return False, f"Carpeta no encontrada: {source}", ""
    folder = _destination_name(source.name)
    if not folder:
        # ``carpeta/..`` deja el nombre en ``..``: el destino quedaba en la
        # carpeta padre de Fluthin Apps en vez de en la carpeta del proyecto.
        try:
            folder = _destination_name(source.resolve().name)
        except OSError:
            folder = ""
    if not folder:
        return (
            False,
            f"El nombre de la carpeta no puede usarse como nombre de la app: {source}",
            "",
        )
    target = Path(str(apps_dir or "").strip()).expanduser() / folder
    try:
        # Copiar la carpeta de apps (o un ancestro suyo) dentro de sí misma
        # haría que la copia temporal se recursara sin fin.
        if target.resolve().is_relative_to(source.resolve()):
            return False, f"{source} ya contiene el destino {target}", str(target)
    except OSError:
        pass
    if progress is not None:
        progress(tr("updater.status_overwriting"))
    if not replace_tree(source, target):
        return False, f"No se pudo copiar {source.name} en {target.parent}", str(target)
    write_missing_details_xml(target)
    return True, "", str(target)


def update_app(silent=False, accept_license=False, cache_in_memory=True):
    """Verifica y realiza actualizaciones de la aplicación.
    
    Prioridad:
    1. Busca ejecutable setup (.exe) con formato de packagemaker
    2. Si no existe, usa paquete .iflapp como alternativa
    
    Args:
        silent: Si True, no muestra interfaz gráfica
        accept_license: Si True, acepta términos automáticamente (modo silent)
        cache_in_memory: Si True, usa caché en memoria para descargas
    
    Returns:
        bool: True si se actualizó correctamente
    """
    app_data = _rXml(install_root() / "details.xml")
    if not app_data:
        log(f"[ERROR] No se pudo leer details.xml en {install_root()}")
        return False
    
    remote_version = _rXml_r(app_data["author"], app_data["app"])
    if not remote_version or remote_version == app_data["version"]:
        log(f"[INFO] Ya estás en la última versión: {app_data['version']}")
        return False
    
    log(f"[INFO] Actualización disponible: {app_data['version']} -> {remote_version}")
    
    # PRIORIDAD 1: Buscar ejecutable setup
    exe_url, exe_filename = _fR_exe(
        app_data["author"], 
        app_data["app"], 
        remote_version, 
        app_data["platform"], 
        app_data["publisher"]
    )
    
    if exe_url:
        log(f"[EXE] Setup encontrado: {exe_filename}")
        return _update_from_exe(app_data, exe_url, exe_filename, silent, accept_license, cache_in_memory)
    
    # PRIORIDAD 2: Buscar paquete .iflapp como alternativa
    log("[IFLAPP] Buscando paquete alternativo...")
    url = _fR(app_data["author"], app_data["app"], remote_version, app_data["platform"], app_data["publisher"])
    
    if not url:
        log("[ERROR] No se encontró ni .exe ni .iflapp")
        return False
    
    log(f"[IFLAPP] Usando paquete: {url}")
    return _update_from_iflapp(app_data, url, silent)


def _update_from_exe(app_data, exe_url, exe_filename, silent=False, accept_license=False, cache_in_memory=True):
    """Realiza actualización desde ejecutable setup."""
    from .workers import EXEInstallerWorker
    
    app_name = app_data.get("app", "Aplicación")
    
    if silent:
        if not accept_license:
            log("[ERROR] Modo silencioso requiere --accept-license para setup .exe")
            return False
        
        log(f"[EXE] Iniciando instalación silenciosa de {exe_filename}...")
        # Modo silencioso sin GUI
        worker = EXEInstallerWorker(exe_url, exe_filename, cache_in_memory)
        try:
            installed = worker.run()
        except Exception as e:
            log(f"[EXE ERROR] {e}")
            return False
        if installed is False:
            log(f"[EXE ERROR] {worker.error or 'la instalación no terminó correctamente'}")
            return False
        return True
    
    # Modo GUI: Mostrar splash -> Términos de licencia -> Instalador
    app = QApplication(sys.argv)
    
    splash = _start_splash(
        tr("updater.title_system"),
        tr("updater.updating_app").format(app=app_name),
    )
    
    # Cerrar splash y mostrar términos de licencia
    if splash:
        splash.close()
    
    # Mostrar diálogo de términos de licencia
    license_dialog = LicenseTermsDialog(app_name=app_name)
    license_result = {"accepted": False}
    
    def on_accept():
        license_result["accepted"] = True
    
    def on_reject():
        license_result["accepted"] = False
        app.quit()
    
    license_dialog.accepted.connect(on_accept)
    license_dialog.rejected.connect(on_reject)
    license_dialog.show()
    app.exec()
    
    if not license_result["accepted"]:
        log("[LICENSE] Términos rechazados. Cancelando actualización.")
        return False
    
    log("[LICENSE] Términos aceptados. Continuando instalación...")
    
    # Mostrar ventana de instalación del .exe
    install_window = EXEInstallerWindow(exe_url, exe_filename, cache_in_memory=cache_in_memory)
    install_window.show()
    app.exec()
    
    return True


def _download_iflapp_package(url, dest_dir=None):
    """Descarga un paquete ``.iflapp`` remoto en un archivo temporal."""
    fd, path = tempfile.mkstemp(prefix="pm_update_", suffix=".iflapp", dir=dest_dir)
    os.close(fd)
    try:
        with urllib.request.urlopen(url, timeout=60) as response:
            with open(path, "wb") as out:
                shutil.copyfileobj(response, out)
    except Exception:
        try:
            os.remove(path)
        except OSError:
            pass
        raise
    return path


def _update_from_iflapp(app_data, url, silent=False):
    """Realiza actualización desde paquete .iflapp (método alternativo)."""
    if silent:
        log("Actualizando a través de .iflapp...")
        package = None
        try:
            package = _download_iflapp_package(url)
            ok, message = install_iflapp(package, str(install_root()), silent=True)
        except Exception as e:
            log(f"[IFLAPP ERROR] {e}")
            return False
        finally:
            if package:
                try:
                    os.remove(package)
                except OSError:
                    pass
        log(message)
        return ok
    else:
        app = QApplication(sys.argv)
        
        splash = _start_splash(
            tr("updater.title_system"),
            tr("updater.updating_app").format(app=app_data['app']),
        )
        window = ModernUpdaterWindow(app_data, url)
        if splash:
            splash.close()
        window.show()
        app.exec()
        return True
