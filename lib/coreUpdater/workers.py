#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Worker classes for background installation tasks.
"""
import os
import sys
import shutil
import tempfile
import zipfile
import time
import traceback

try:
    from PyQt6.QtCore import QObject, pyqtSignal
except ImportError:
    # Los workers se ejecutan también sin PyQt6 (``updater.py --install
    # --silent``): las señales sólo sirven para la interfaz.
    class QObject:
        def __init__(self, *args, **kwargs):
            pass

    class pyqtSignal:
        def __init__(self, *args, **kwargs):
            pass

        def connect(self, *args, **kwargs):
            pass

        def emit(self, *args, **kwargs):
            pass

from .core import log, KillerLogic, cache_get, cache_set
from lib.safe_zip import safe_extract_zip
from lib.i18n import tr

# requests con fallback a urllib
try:
    import requests
except ImportError:
    requests = None

class InstallerWorker(QObject):
    finished = pyqtSignal(bool, str)
    progress = pyqtSignal(int)
    status = pyqtSignal(str)

    def __init__(self, url, app_data):
        super().__init__()
        self.url = url
        self.app = app_data["app"]
        self._running = True
        self.error = ""

    def run(self):
        temp_zip = "pending_update.zip"
        ext_dir = "update_temp_extracted"
        self.error = ""
        try:
            self.status.emit(tr("updater.status_connecting"))
            
            if requests:
                r = requests.get(self.url, stream=True)
                total = int(r.headers.get("content-length", 0))
                down = 0
                with open(temp_zip, "wb") as f:
                    for chunk in r.iter_content(8192):
                        if not self._running:
                            return False
                        f.write(chunk)
                        down += len(chunk)
                        if total: self.progress.emit(int(down * 100 / total))
            else:
                # Fallback usando urllib
                import urllib.request
                with urllib.request.urlopen(self.url, timeout=60) as response:
                    total = int(response.headers.get("Content-Length", 0))
                    down = 0
                    with open(temp_zip, "wb") as f:
                        while True:
                            chunk = response.read(8192)
                            if not chunk or not self._running: break
                            f.write(chunk)
                            down += len(chunk)
                            if total: self.progress.emit(int(down * 100 / total))

            self.status.emit(tr("updater.status_extracting"))
            if os.path.exists(ext_dir): shutil.rmtree(ext_dir)
            with zipfile.ZipFile(temp_zip, "r") as z:
                safe_extract_zip(z, ext_dir)

            self.status.emit(tr("updater.status_closing"))
            KillerLogic.kill_target(self.app)
            time.sleep(2) 

            self.status.emit(tr("updater.status_overwriting"))
            # Aplicar por diferencias conserva ``data/``, elimina los archivos
            # obsoletos y deja respaldo reversible (R-5b7c2e19).
            from lib import update_supervisor

            result = update_supervisor.apply_tree(
                ext_dir, os.getcwd(), skip=(sys.argv[0],)
            )
            if not result.ok:
                self.error = result.detail or "No se pudo aplicar la actualización"
                self.finished.emit(False, self.error)
                return False
            update_supervisor.write_report(
                os.path.join("data", update_supervisor.REPORT_FILE),
                result.changes,
                target=os.getcwd(),
            )
            log(f"[UPDATE] Aplicado {result.summary()} en {os.getcwd()}")

            # Sincronizar plantillas antes de borrar
            try:
                from .installer import sync_templates_to_local
                self.status.emit(tr("updater.status_syncing"))
                sync_ok, sync_msg, sync_files = sync_templates_to_local()
                if sync_ok and sync_files:
                    log(f"[UPDATE] Plantillas sincronizadas: {len(sync_files)} archivos")
                elif not sync_ok:
                    log(f"[UPDATE] Sincronización de plantillas: {sync_msg}")
            except Exception as sync_err:
                log(f"[UPDATE] Error sincronizando plantillas: {sync_err}")

            try: shutil.rmtree(ext_dir)
            except OSError: pass
            try: os.remove(temp_zip)
            except OSError: pass
            
            self.status.emit(tr("updater.status_finishing"))
            self.finished.emit(True, "OK")
            return True

        except Exception as e:
            log(traceback.format_exc())
            self.error = str(e)
            self.finished.emit(False, str(e))
            return False


class IFLAPPInstallerWorker(QObject):
    """Worker para instalar archivos .iflapp en segundo plano."""

    finished = pyqtSignal(bool, str)
    progress = pyqtSignal(int)
    status = pyqtSignal(str)

    def __init__(self, iflapp_path, target_dir):
        super().__init__()
        self.iflapp_path = iflapp_path
        self.target_dir = target_dir
        self.error = ""

    def run(self):
        self.error = ""
        staging = None
        try:
            self.status.emit(tr("updater.status_unpacking"))

            # Crear directorio destino si no existe
            os.makedirs(self.target_dir, exist_ok=True)

            # Extraer a un directorio temporal y aplicar sólo las diferencias:
            # así se eliminan los archivos obsoletos, se conserva ``data/`` y
            # todo cambio queda respaldado para poder revertirlo (R-5b7c2e19).
            from lib.blindcubeEngine.iflapp_format import extract_iflapp, read_iflapp_header, sniff_format

            staging = tempfile.mkdtemp(prefix="pm_update_")
            label = ""
            if sniff_format(self.iflapp_path) == "iflapp2":
                extract_iflapp(self.iflapp_path, staging)
                header = read_iflapp_header(self.iflapp_path, include_blobs=False)
                identity = header.identity()
                label = identity.get("name") or identity.get("app") or ""
            else:
                with zipfile.ZipFile(self.iflapp_path, "r") as zf:
                    safe_extract_zip(zf, staging)

            self.progress.emit(60)
            self.status.emit(tr("updater.status_overwriting"))

            from lib import update_supervisor

            result = update_supervisor.apply_tree(staging, self.target_dir)
            if not result.ok:
                self.error = result.detail or "No se pudo aplicar la actualización"
                self.finished.emit(False, self.error)
                return False
            update_supervisor.write_report(
                os.path.join(self.target_dir, "data", update_supervisor.REPORT_FILE),
                result.changes,
                target=self.target_dir,
            )
            log(f"[IFLAPP] Aplicado {result.summary()} en {self.target_dir}")

            self.progress.emit(90)
            self.status.emit(tr("updater.status_configuring"))

            # Verificar details.xml
            import xml.etree.ElementTree as ET
            details_path = os.path.join(self.target_dir, "details.xml")
            if os.path.exists(details_path):
                tree = ET.parse(details_path)
                root = tree.getroot()
                app_name = root.findtext("app", "Aplicación")
                label = label or app_name
                self.status.emit(f"{app_name} instalado correctamente")
            elif label:
                self.status.emit(f"{label} instalado")

            self.progress.emit(100)
            self.finished.emit(True, "OK")
            return True

        except Exception as e:
            log(traceback.format_exc())
            self.error = str(e)
            self.finished.emit(False, str(e))
            return False
        finally:
            if staging:
                shutil.rmtree(staging, ignore_errors=True)


class EXEInstallerWorker(QObject):
    """Worker para descargar e instalar ejecutable setup."""
    
    finished = pyqtSignal(bool, str)
    progress = pyqtSignal(int)
    status = pyqtSignal(str)
    
    def __init__(self, url, filename, cache_in_memory=True):
        super().__init__()
        self.url = url
        self.filename = filename
        self.cache_in_memory = cache_in_memory
        self._running = True
        self.temp_exe_path = None
        self.error = ""

    def run(self):
        import subprocess
        import tempfile

        self.error = ""
        try:
            cache_key = f"exe_download_{self.url}"
            
            # Verificar caché en memoria
            if self.cache_in_memory:
                cached_data = cache_get(cache_key)
                if cached_data:
                    log("[CACHE] Usando ejecutable en caché de memoria")
                    self.status.emit(tr("updater.status_using_cache"))
                    exe_data = cached_data
                else:
                    # Descargar a memoria
                    self.status.emit(tr("updater.status_downloading"))
                    if requests:
                        r = requests.get(self.url, stream=True, timeout=60)
                        total = int(r.headers.get("content-length", 0))
                        
                        chunks = []
                        downloaded = 0
                        for chunk in r.iter_content(65536):  # 64KB chunks
                            if not self._running:
                                return False
                            chunks.append(chunk)
                            downloaded += len(chunk)
                            if total:
                                self.progress.emit(int(downloaded * 50 / total))  # 0-50% descarga
                        
                        exe_data = b"".join(chunks)
                    else:
                        # Fallback usando urllib
                        import urllib.request
                        with urllib.request.urlopen(self.url, timeout=60) as response:
                            total = int(response.headers.get("Content-Length", 0))
                            chunks = []
                            downloaded = 0
                            while True:
                                chunk = response.read(65536)
                                if not chunk or not self._running:
                                    break
                                chunks.append(chunk)
                                downloaded += len(chunk)
                                if total:
                                    self.progress.emit(int(downloaded * 50 / total))
                            exe_data = b"".join(chunks)
                    
                    cache_set(cache_key, exe_data)
                    log(f"[CACHE] Guardado en memoria: {len(exe_data)} bytes")
            else:
                # Descarga tradicional a archivo
                self.status.emit(tr("updater.status_downloading"))
                temp_file = os.path.join(tempfile.gettempdir(), f"download_{os.getpid()}.tmp")
                
                if requests:
                    r = requests.get(self.url, stream=True, timeout=60)
                    total = int(r.headers.get("content-length", 0))
                    
                    downloaded = 0
                    with open(temp_file, "wb") as f:
                        for chunk in r.iter_content(65536):
                            if not self._running:
                                return
                            f.write(chunk)
                            downloaded += len(chunk)
                            if total:
                                self.progress.emit(int(downloaded * 50 / total))
                    with open(temp_file, "rb") as f:
                        exe_data = f.read()
                else:
                    # Fallback usando urllib
                    import urllib.request
                    def reporthook(block_num, block_size, total_size):
                        if total_size > 0:
                            self.progress.emit(int(block_num * block_size * 50 / total_size))
                    urllib.request.urlretrieve(self.url, temp_file, reporthook)
                    with open(temp_file, "rb") as f:
                        exe_data = f.read()
            
            self.progress.emit(50)
            self.status.emit(tr("updater.status_preparing"))
            
            # Escribir a archivo temporal
            temp_dir = tempfile.gettempdir()
            self.temp_exe_path = os.path.join(temp_dir, self.filename)
            
            with open(self.temp_exe_path, "wb") as f:
                f.write(exe_data)
            
            log(f"[EXE] Guardado temporalmente: {self.temp_exe_path}")
            
            self.progress.emit(60)
            self.status.emit(tr("updater.status_running_silent"))
            
            # Ejecutar con --silent
            if sys.platform == "win32":
                # Windows: ejecutar con /SILENT o /VERYSILENT
                cmd = [self.temp_exe_path, "/SILENT", "/NORESTART", "/CLOSEAPPLICATIONS"]
            else:
                # Linux/Mac: ejecutar con --silent
                cmd = [self.temp_exe_path, "--silent"]
            
            # Ejecutar y esperar
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                shell=False
            )
            
            self.progress.emit(75)
            self.status.emit(tr("updater.status_installing"))
            
            stdout, stderr = process.communicate()
            
            if process.returncode == 0:
                self.progress.emit(100)
                self.status.emit(tr("updater.status_install_done"))
                log("[EXE] Instalación exitosa")
                ok, message = True, "OK"
            else:
                error_msg = stderr.decode("utf-8", errors="ignore")[:200] if stderr else f"Código: {process.returncode}"
                log(f"[EXE] Error: {error_msg}")
                self.error = f"Error en instalador: {error_msg}"
                ok, message = False, self.error

            # Limpiar archivo temporal
            try:
                if self.temp_exe_path and os.path.exists(self.temp_exe_path):
                    os.remove(self.temp_exe_path)
                    log(f"[EXE] Temporal eliminado: {self.temp_exe_path}")
            except OSError: pass

            self.finished.emit(ok, message)
            return ok

        except Exception as e:
            log(traceback.format_exc())
            self.error = str(e)
            self.finished.emit(False, str(e))
            return False
