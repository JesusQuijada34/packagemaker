#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Worker classes for background installation tasks.
"""
import os
import socket
import sys
import shutil
import tempfile
import urllib.error
import zipfile
import time
import traceback
from pathlib import Path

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

from .core import log, KillerLogic, cache_get, cache_set, install_root
from lib.file_ops import path_is_file, read_xml_tolerant, remove_tree, require_regular_file
from lib.safe_zip import UnsafeZipMemberError, safe_extract_zip
from lib.i18n import tr

#: Archivos que identifican una aplicación de PackageMaker. ``apply_tree``
#: aplica por diferencias y elimina lo que el paquete no trae, así que un ZIP
#: legible que no sea un paquete (un archivo renombrado, un proyecto vacío)
#: borraba la instalación existente y aun así informaba de éxito.
PACKAGE_MARKERS = (
    "details.xml",
    "version.res",
    "autorun",
    "autorun.bat",
    ".storedetail",
    "updater.py",
    os.path.join("config", "settings.json"),
)


def looks_like_package(root) -> bool:
    """``True`` si *root* contiene al menos un archivo propio de una app."""
    base = Path(root)
    return any(path_is_file(base / marker) for marker in PACKAGE_MARKERS)


#: Firma del artefacto de extensión ``.asksome``. No es un paquete instalable
#: por este updater, así que el aviso lo dice en vez de «no es un zip».
ASKSOME_MAGIC = b"ASKSOME1\x00"


def _extract_failure_message(path, detail) -> str:
    """Aviso para un contenedor que no se puede extraer."""
    reason = str(detail).strip().rstrip(".")
    return (
        f"{os.path.basename(str(path))} no se pudo extraer como paquete "
        f".iflapp: {reason}. No se ha modificado nada."
    )


def _not_a_package_message(path) -> str:
    """Aviso para un archivo que no es un contenedor de PackageMaker."""
    name = os.path.basename(str(path))
    head = b""
    try:
        require_regular_file(path)
        with open(path, "rb") as handle:
            head = handle.read(len(ASKSOME_MAGIC))
    except OSError:
        head = b""
    if head == ASKSOME_MAGIC:
        return (
            f"{name} es un artefacto .asksome, no un paquete .iflapp; "
            "instálalo con --install-asksome. No se ha modificado nada."
        )
    return (
        f"{name} no es un paquete .iflapp (no tiene la firma del contenedor ni "
        "es un ZIP). No se ha modificado nada."
    )


# requests con fallback a urllib
try:
    import requests
except ImportError:
    requests = None

#: Topes de la descarga. Sin ellos ``requests`` espera para siempre: un servidor
#: que acepta la conexión y no responde dejaba el actualizador en «Conectando
#: con el servidor...» indefinidamente, sin error y sin forma de reintentar.
DOWNLOAD_CONNECT_TIMEOUT = 15
DOWNLOAD_READ_TIMEOUT = 60


def _download_error_message(exc: BaseException) -> str:
    """Motivo traducido de un fallo de descarga, con el detalle técnico."""
    detail = str(exc).strip() or exc.__class__.__name__
    exceptions = getattr(requests, "exceptions", None)
    timeout_error = getattr(exceptions, "Timeout", None)
    request_error = getattr(exceptions, "RequestException", None)
    timed_out = isinstance(exc, (TimeoutError, socket.timeout)) or (
        timeout_error is not None and isinstance(exc, timeout_error)
    )
    if timed_out:
        return tr("updater.error_timeout").format(error=detail)
    if isinstance(exc, urllib.error.URLError):
        if isinstance(getattr(exc, "reason", None), (TimeoutError, socket.timeout)):
            return tr("updater.error_timeout").format(error=detail)
        return tr("updater.error_download").format(error=detail)
    if request_error is not None and isinstance(exc, request_error):
        return tr("updater.error_download").format(error=detail)
    return detail


class InstallerWorker(QObject):
    finished = pyqtSignal(bool, str)
    progress = pyqtSignal(int)
    status = pyqtSignal(str)

    def __init__(self, url, app_data, target=None):
        super().__init__()
        self.url = url
        self.app = app_data["app"]
        #: Destino del aplicado por diferencias. Por defecto la instalación
        #: (carpeta del ejecutable o raíz del repositorio), nunca el directorio
        #: de trabajo: un «Iniciar en» distinto destruía la carpeta del usuario.
        self.target = Path(target) if target is not None else install_root()
        self._running = True
        self.error = ""

    def _download(self, target):
        """Descarga ``self.url`` en *target*; el motivo del fallo queda en ``self.error``.

        Devuelve ``False`` tanto si la descarga falla (con ``self.error`` puesto)
        como si el usuario cancela, para no descomprimir un fichero a medias.
        """
        try:
            if requests:
                response = requests.get(
                    self.url,
                    stream=True,
                    timeout=(DOWNLOAD_CONNECT_TIMEOUT, DOWNLOAD_READ_TIMEOUT),
                )
                try:
                    response.raise_for_status()
                    total = int(response.headers.get("content-length", 0) or 0)
                    downloaded = 0
                    with open(target, "wb") as handle:
                        for chunk in response.iter_content(8192):
                            if not self._running:
                                return False
                            handle.write(chunk)
                            downloaded += len(chunk)
                            if total:
                                self.progress.emit(int(downloaded * 100 / total))
                finally:
                    response.close()
                return True

            import urllib.request

            with urllib.request.urlopen(
                self.url, timeout=DOWNLOAD_READ_TIMEOUT
            ) as response:
                total = int(response.headers.get("Content-Length", 0) or 0)
                downloaded = 0
                with open(target, "wb") as handle:
                    while True:
                        if not self._running:
                            return False
                        chunk = response.read(8192)
                        if not chunk:
                            break
                        handle.write(chunk)
                        downloaded += len(chunk)
                        if total:
                            self.progress.emit(int(downloaded * 100 / total))
            return True
        except Exception as exc:
            log(traceback.format_exc())
            self.error = _download_error_message(exc)
            return False

    def run(self):
        self.error = ""
        temp_dir = None
        try:
            self.status.emit(tr("updater.status_connecting"))

            # Descarga y extracción en un directorio temporal único: antes se
            # escribían ``pending_update.zip`` y ``update_temp_extracted`` en el
            # directorio de trabajo, que podía ser cualquier carpeta.
            temp_dir = tempfile.mkdtemp(prefix="pm_update_")
            temp_zip = os.path.join(temp_dir, "pending_update.zip")
            ext_dir = os.path.join(temp_dir, "extracted")

            if not self._download(temp_zip):
                if self.error:
                    self.finished.emit(False, self.error)
                return False

            self.status.emit(tr("updater.status_extracting"))
            # Un servidor que devuelve una página de error (portal cautivo,
            # proxy) entrega bytes que no son un ZIP; ``BadZipFile`` no es
            # ``OSError``, así que sin esto la traza acababa en el registro de
            # la ventana en vez de un aviso.
            try:
                with zipfile.ZipFile(temp_zip, "r") as z:
                    safe_extract_zip(z, ext_dir)
            except (zipfile.BadZipFile, UnsafeZipMemberError, OSError) as exc:
                self.error = (
                    "La actualización descargada no se pudo extraer: "
                    f"{str(exc).strip().rstrip('.')}. No se ha modificado nada."
                )
                self.finished.emit(False, self.error)
                return False

            self.status.emit(tr("updater.status_closing"))
            KillerLogic.kill_target(self.app)
            time.sleep(2)

            self.status.emit(tr("updater.status_overwriting"))
            # Aplicar por diferencias conserva ``data/``, elimina los archivos
            # obsoletos y deja respaldo reversible (R-5b7c2e19).
            from lib import update_supervisor

            result = update_supervisor.apply_tree(
                ext_dir, self.target, skip=(sys.argv[0],)
            )
            if not result.ok:
                self.error = result.detail or "No se pudo aplicar la actualización"
                self.finished.emit(False, self.error)
                return False
            update_supervisor.write_report(
                os.path.join(self.target, "data", update_supervisor.REPORT_FILE),
                result.changes,
                target=str(self.target),
            )
            log(f"[UPDATE] Aplicado {result.summary()} en {self.target}")

            # Sincronizar plantillas antes de borrar el árbol extraído
            try:
                from .installer import sync_templates_to_local
                self.status.emit(tr("updater.status_syncing"))
                sync_ok, sync_msg, sync_files = sync_templates_to_local(ext_dir)
                if sync_ok and sync_files:
                    log(f"[UPDATE] Plantillas sincronizadas: {len(sync_files)} archivos")
                elif not sync_ok:
                    log(f"[UPDATE] Sincronización de plantillas: {sync_msg}")
            except Exception as sync_err:
                log(f"[UPDATE] Error sincronizando plantillas: {sync_err}")

            self.status.emit(tr("updater.status_finishing"))
            self.finished.emit(True, "OK")
            return True

        except Exception as e:
            log(traceback.format_exc())
            self.error = str(e)
            self.finished.emit(False, str(e))
            return False
        finally:
            if temp_dir:
                remove_tree(temp_dir)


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

            # Extraer a un directorio temporal y aplicar sólo las diferencias:
            # así se eliminan los archivos obsoletos, se conserva ``data/`` y
            # todo cambio queda respaldado para poder revertirlo (R-5b7c2e19).
            from lib.blindcubeEngine.iflapp_format import (
                IflappError,
                extract_iflapp,
                read_iflapp_header,
                sniff_format,
            )

            if not os.path.isfile(self.iflapp_path):
                self.error = (
                    f"{os.path.basename(str(self.iflapp_path))} no existe o no es "
                    "un archivo de paquete válido. No se ha modificado nada."
                )
                self.finished.emit(False, self.error)
                return False

            staging = tempfile.mkdtemp(prefix="pm_update_")
            label = ""
            # Un archivo del usuario (una descarga a medias, una página de
            # error guardada como .iflapp, un .asksome) no es un fallo del
            # programa: se informa del motivo y no se toca el destino. Sin
            # esto, ``zipfile`` lanzaba ``BadZipFile`` (que no es ``OSError``)
            # y el manejador genérico volcaba la traza en el registro y en
            # ``updater.py --install``.
            format_kind = sniff_format(self.iflapp_path)
            if format_kind == "iflapp2":
                try:
                    extract_iflapp(self.iflapp_path, staging)
                    header = read_iflapp_header(self.iflapp_path, include_blobs=False)
                except (IflappError, OSError) as exc:
                    self.error = _extract_failure_message(self.iflapp_path, exc)
                    self.finished.emit(False, self.error)
                    return False
                identity = header.identity()
                label = identity.get("name") or identity.get("app") or ""
            elif format_kind == "zip":
                try:
                    with zipfile.ZipFile(self.iflapp_path, "r") as zf:
                        safe_extract_zip(zf, staging)
                except (zipfile.BadZipFile, UnsafeZipMemberError, OSError) as exc:
                    self.error = _extract_failure_message(self.iflapp_path, exc)
                    self.finished.emit(False, self.error)
                    return False
            else:
                self.error = _not_a_package_message(self.iflapp_path)
                self.finished.emit(False, self.error)
                return False

            self.progress.emit(60)

            # El destino sólo se crea cuando el paquete ya se validó: antes un
            # paquete ilegible dejaba una carpeta vacía en Fluthin Apps.
            if not looks_like_package(staging):
                self.error = (
                    f"{os.path.basename(str(self.iflapp_path))} no contiene una "
                    "aplicación de PackageMaker (faltan details.xml, autorun, "
                    "version.res y el resto de la estructura). No se ha "
                    "modificado nada."
                )
                self.finished.emit(False, self.error)
                return False

            os.makedirs(self.target_dir, exist_ok=True)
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
            details_path = os.path.join(self.target_dir, "details.xml")
            if os.path.exists(details_path):
                root = read_xml_tolerant(details_path)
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
                    with urllib.request.urlopen(
                        self.url, timeout=DOWNLOAD_READ_TIMEOUT
                    ) as response:
                        total = int(response.headers.get("Content-Length", 0) or 0)
                        downloaded = 0
                        with open(temp_file, "wb") as handle:
                            while True:
                                chunk = response.read(65536)
                                if not chunk:
                                    break
                                handle.write(chunk)
                                downloaded += len(chunk)
                                if total:
                                    self.progress.emit(int(downloaded * 50 / total))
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
            self.error = _download_error_message(e)
            self.finished.emit(False, self.error)
            return False
