import os
import json
import sys
import platform
import fnmatch
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, Optional, List, Sequence

from lib.projectNameFormatter import ProjectNameFormatter
from lib.i18n import tr

# requests con fallback a urllib
try:
    import requests
except ImportError:
    requests = None

try:
    from PyQt6.QtCore import QThread, pyqtSignal
    PYQT6_AVAILABLE = True
except ImportError:
    PYQT6_AVAILABLE = False
    class QThread:
        def __init__(self, *args, **kwargs): pass
    class pyqtSignal:
        def __init__(self, *args, **kwargs): pass
        def connect(self, func): pass
        def emit(self, *args, **kwargs): pass

from lib.blindcubeEngine import iflapp_format
from lib.blindcubeEngine.compilers import (
    CompilerUnavailableError,
    available_backends,
    ensure_backend,
    resolve_backend,
)
from lib.file_ops import (
    copy_file,
    copy_tree,
    list_directory,
    read_json_tolerant,
    read_text_tolerant,
    read_xml_tolerant,
    remove_tree,
)
from lib.linux_icon_handler import convert_ico_to_png, discard_invalid_png, is_png_file
from lib.blindcubeEngine.hardware_sandbox import HardwareSandbox
from lib.blindcubeEngine.source_io import SourceEncodingError, read_python_source
from lib.mexf_compiler import MexfCompiler
from lib.package_scripts import declared_script_name, is_infra_script
from lib.project_locator import describe_available, locate_project


#: Entradas que nunca viajan al paquete, ni siquiera si una negación del
#: ``.gitignore`` las vuelve a incluir: git tampoco permite re-incluir ``.git``.
#: Sin esta regla, un ``!*`` (o cualquier negación que casara con el nombre)
#: metía el historial completo —incluida la URL remota con su token— dentro del
#: ``.iflapp`` (R-5b8e3a72).
NEVER_PACKAGED_NAMES = (".git",)


def package_identity(
    metadata: Dict[str, str], details_bytes: Optional[bytes]
) -> Dict[str, str]:
    """Alinea la identidad de la cabecera con el ``details.xml`` empaquetado.

    ``create_package`` reescribe ``<platform>`` con la plataforma objetivo (p.
    ej. ``Danenone`` al compilar un proyecto ``AlphaCube`` en Linux). La
    cabecera conservaba la plataforma declarada del proyecto, así que
    ``--inspect`` y ``--shell-info`` mostraban una plataforma distinta de la del
    ``details.xml`` incluido en el mismo contenedor.
    """
    identity = dict(metadata)
    if not details_bytes:
        return identity
    try:
        root = ET.fromstring(details_bytes)
    except ET.ParseError:
        return identity
    platform_value = (root.findtext("platform") or "").strip()
    if platform_value:
        identity["platform"] = platform_value
    return identity


class FlangCompiler:
    """Compilador principal unificado para el ecosistema Fluthin (Version Robusta)."""

    def __init__(
        self,
        repo_path: Path,
        output_path: Optional[Path] = None,
        log_callback=None,
        compiler_name: Optional[str] = None,
        sandbox: bool = True,
        package_password: Optional[str] = None,
        signing_key: Optional[bytes] = None,
        build_dropper: bool = False,
        hardening: Optional[List[str]] = None,
    ):
        self.repo_path = Path(repo_path).resolve()
        self.output_path = Path(output_path or "./releases").resolve()
        self.log_callback = log_callback
        self.details_xml_path = self.repo_path / "details.xml"
        self.metadata = {}
        self.scripts = []
        self.platform_type = None
        self.current_platform = platform.system()
        self.last_error = ""
        self.scripts_to_compile = self._load_scripts_to_compile()
        self.compiler_name = compiler_name
        self._backend = None
        self.package_password = package_password
        self.signing_key = signing_key or iflapp_format.DEFAULT_SIGNING_KEY
        self.build_dropper = build_dropper
        self.hardening_methods = list(hardening) if hardening else []
        self.sandbox_enabled = sandbox
        self._sandbox = HardwareSandbox(log_callback=self.log) if sandbox else None
        # Registro del procedimiento real detrás del ``.iflapp``: cada paso que
        # produce el artefacto final, para volcarlo al terminar la compilación.
        self.procedure: List[str] = []
        # Instantánea de lo que ya existía antes de compilar: la limpieza sólo
        # puede borrar los artefactos creados por este build. Un ``build/`` o
        # ``dist/`` previo puede contener archivos del usuario (issue #133).
        self._preexisting_artifacts = self._snapshot_build_artifacts()

        # La carpeta de salida puede ser inaccesible (ruta bajo un archivo,
        # permisos, unidad inexistente). Se registra el fallo en vez de lanzarlo
        # desde ``__init__``, que corre dentro de la QThread de la GUI.
        self.output_path_ready = True
        try:
            self.output_path.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            self.output_path_ready = False
            self.last_error = (
                f"No se pudo preparar la carpeta de salida {self.output_path}: {exc}"
            )
            self.log(f"[ERROR] {self.last_error}")
        self.log(f"[FlangCompiler IT] Inicializado en: {self.repo_path}")
        self.log(f"[FlangCompiler IT] Plataforma actual: {self.current_platform}")
        if self._sandbox:
            self.log(f"[FlangCompiler IT] Sandbox: {self._sandbox.backend}")

    def log(self, msg):
        if self.log_callback:
            self.log_callback(msg)

    def _record_procedure(self, step: str) -> None:
        """Añade un paso al procedimiento real y lo publica en la barra."""
        self.procedure.append(step)
        self.log(f"[STEP] {step}")

    def compile_mexf_artifacts(self) -> Optional[Path]:
        """Compila ``.mexf`` → ``.asksome`` antes del ``.iflapp`` si hay módulos.

        El artefacto ``.asksome`` (shell moderno) se genera y queda junto al
        ``.iflapp`` en la carpeta de releases. Si el proyecto no usa ``.mexf``,
        el paso se omite sin error. Es la entrada pública del paso: la usan
        ``run()`` y las dos ramas headless del CLI, que reproducen los pasos del
        build a mano y antes se saltaban justo este.
        """
        try:
            if not (self.repo_path / ".mexf").is_dir():
                return None
        except OSError as error:
            # El paso ``.mexf`` es opcional; una carpeta ilegible no debe abortar
            # el build del ``.iflapp``.
            self.last_error = f"No se pudo leer .mexf/ en {self.repo_path}: {error}"
            self.log(f"[WARN] {self.last_error}")
            return None
        compiler = MexfCompiler(
            self.repo_path, self.output_path, log_callback=self.log
        )
        result = compiler.run()
        for step in compiler.procedure:
            self._record_procedure(step)
        if result is None and compiler.last_error:
            self.log(f"[WARN] {compiler.last_error}")
        return result

    def _load_scripts_to_compile(self) -> Optional[List[str]]:
        """Carga una lista opcional de entry points desde config/settings.json.

        Sin la clave se conserva el descubrimiento histórico de todos los scripts.
        Si la clave está presente, sólo se compilan los nombres declarados para
        evitar publicar pruebas, utilidades o prototipos como binarios de la app.
        """
        settings_path = self.repo_path / "config" / "settings.json"
        try:
            if not settings_path.is_file():
                return None
        except OSError as error:
            # ``config/`` ilegible (permisos): se aborta el build con un error
            # legible en vez de dejar escapar ``PermissionError`` desde
            # ``__init__``, que corre dentro de la QThread de la GUI.
            self.last_error = f"No se pudo leer config/settings.json: {error}"
            self.log(f"[ERROR] {self.last_error}")
            return []
        try:
            settings = read_json_tolerant(settings_path)
        except (OSError, ValueError) as error:
            self.last_error = f"No se pudo leer config/settings.json: {error}"
            self.log(f"[ERROR] {self.last_error}")
            return []
        if not isinstance(settings, dict):
            return None
        build = settings.get("build")
        if not isinstance(build, dict) or "scripts" not in build:
            return None
        scripts = build.get("scripts")
        if not isinstance(scripts, list) or not scripts:
            self.last_error = tr("build_log.err_scripts_config")
            self.log(f"[ERROR] {self.last_error}")
            return []
        normalized = []
        for script in scripts:
            name = declared_script_name(script) if isinstance(script, str) else None
            if name is None:
                self.last_error = tr("build_log.err_unsafe_script")
                self.log(f"[ERROR] {self.last_error}")
                return []
            normalized.append(name)
        return normalized

    def _check_pyinstaller_installed(self) -> bool:
        """Compatibilidad: indica si el backend PyInstaller está disponible."""
        from lib.blindcubeEngine.compilers import PyInstallerBackend

        return PyInstallerBackend().is_available()

    def _ensure_pyinstaller(self) -> bool:
        """Compatibilidad: garantiza el backend PyInstaller."""
        if self._check_pyinstaller_installed():
            return True
        self.log("[INFO] " + tr("build_log.pyinstaller_install"))
        if ensure_backend("pyinstaller", log_callback=self.log):
            return True
        self.last_error = "No se pudo instalar PyInstaller automáticamente."
        self.log("[ERROR] " + tr("build_log.pyinstaller_failed"))
        return False

    def describe_compilers(self) -> dict:
        """Informe de compiladores disponibles para la interfaz y el CLI."""
        return available_backends(log_callback=self.log)

    def _isolated(self, backend):
        """Envuelve el backend con el entorno aislado del proyecto (Q-019)."""
        if backend is None:
            return None
        from lib.blindcubeEngine import build_sandbox

        return build_sandbox.wrap_backend(backend, self.repo_path, log_callback=self.log)

    def _ensure_compiler(self):
        """Resuelve y garantiza un backend de compilación operativo.

        Prioriza el backend solicitado (``compiler_name``), cae a Nuitka y, si
        no está disponible, intenta instalarlo; PyInstaller queda como último
        recurso de compatibilidad.
        """
        if self._backend is not None and self._backend.is_available():
            return self._backend

        # El motor fija su backend: BlindCube compila con Nuitka y FlatCube con
        # PyInstaller. Antes se caía en silencio al otro backend, de modo que un
        # paquete BlindCube podía acabar construido por PyInstaller.
        target = (self.compiler_name or "nuitka").strip().lower()
        try:
            self._backend = self._isolated(resolve_backend(target, log_callback=self.log))
            if self._backend.name == target:
                self.log(f"[INFO] Compilador seleccionado: {self._backend.display_name}")
                return self._backend
            self.log(
                f"[WARN] {target!r} resolvió a {self._backend.name!r}; "
                "se intenta instalar el backend del motor."
            )
        except CompilerUnavailableError:
            pass

        self.log(f"[INFO] Compilador {target!r} no disponible; instalando dependencias...")
        if ensure_backend(target, log_callback=self.log):
            self._backend = self._isolated(resolve_backend(target, log_callback=self.log))
            if self._backend.name == target:
                self.log(f"[INFO] Compilador seleccionado: {self._backend.display_name}")
                return self._backend

        self.last_error = (
            f"El motor requiere el backend {target!r} y no está disponible. "
            "Instala sus dependencias o cambia de motor."
        )
        self.log(f"[ERROR] {self.last_error}")
        return None

    @staticmethod
    def _canonical_version(version: str) -> str:
        """Repara una versión de ``details.xml`` que no cumple ``X.x``.

        ``1`` y ``v2`` son entradas válidas al crear el proyecto; si llegan sin
        normalizar, el nombre canónico revienta. Un valor ya canónico —también
        con timestamp, ``v1.0-26.12-02.03``— se conserva intacto para no perder
        la marca temporal del proyecto.
        """
        candidate = str(version or "").strip()
        try:
            ProjectNameFormatter.version_components(candidate)
        except ValueError:
            return ProjectNameFormatter.normalize_version_base(candidate)
        return candidate

    def parse_details_xml(self) -> bool:
        if not self.details_xml_path.exists():
            self.log("[ERROR] " + tr("build_log.details_missing").format(path=self.repo_path))
            return False
        try:
            root = read_xml_tolerant(self.details_xml_path)
            self.metadata = {
                'publisher': root.findtext('publisher') or root.findtext('empresa') or 'Unknown',
                'app': root.findtext('app') or root.findtext('name') or 'Unknown',
                'name': root.findtext('name') or root.findtext('titulo') or 'Unknown',
                'version': root.findtext('version') or 'v1.0',
                'platform': root.findtext('platform') or root.findtext('plataforma') or 'AlphaCube',
                'author': root.findtext('author') or root.findtext('autor') or 'Unknown',
            }
            # La creación y el formulario de compilación aceptan ``1`` y ``v2``
            # y los completan con ``normalize_version_base``. Un ``details.xml``
            # escrito a mano con esa forma no pasaba por ahí y el build abortaba
            # con «Versión inválida»; se repara aquí, en la frontera de los
            # metadatos, antes de que cualquier nombre canónico los use.
            self.metadata['version'] = self._canonical_version(
                self.metadata['version']
            )
            # Si hay sesión de GitHub, firma con el login del usuario sin
            # sobrescribir un firmante declarado en el propio details.xml.
            try:
                from lib.github_identity import apply_signer

                self.metadata = apply_signer(self.metadata)
            except Exception:
                pass
            raw_platform = self.metadata['platform']
            try:
                self.platform_type = ProjectNameFormatter.normalize_platform(
                    raw_platform
                )
            except ValueError:
                # Un valor desconocido se conserva para que el error del build
                # muestre exactamente lo que declara el proyecto.
                self.platform_type = raw_platform
            self.log(f"[INFO] Metadatos cargados: {self.metadata}")
            return True
        except Exception as e:
            self.last_error = str(e)
            self.log("[ERROR] " + tr("build_log.details_parse_error").format(error=e))
            return False

    def _find_icon(self, script_name: str):
        app_dir = self.repo_path / "app"
        if not app_dir.exists():
            return None
        specific_icon = app_dir / f"{script_name}-icon.ico"
        if specific_icon.exists():
            return specific_icon
        if script_name == self.metadata['app']:
            default_icon = app_dir / "app-icon.ico"
            if default_icon.exists():
                return default_icon
        return None

    def _detect_hidden_imports(self, script_path: Path) -> list:
        hidden_imports = []
        try:
            content, _ = read_python_source(script_path)
        except (OSError, SourceEncodingError):
            return hidden_imports
        if "PyQt6" in content:
            hidden_imports.append("PyQt6")
        if "leviathan_ui" in content:
            hidden_imports.append("leviathan_ui")
        if "requests" in content:
            hidden_imports.append("requests")
        return hidden_imports

    def find_scripts(self) -> bool:
        if self.scripts_to_compile is not None:
            self.scripts = []
            if not self.scripts_to_compile:
                if not self.last_error:
                    self.last_error = "No se declararon scripts de compilación."
                self.log(f"[ERROR] {self.last_error}")
                return False
            app_dir = self.repo_path / "app"
            reserved = False
            for declared in self.scripts_to_compile:
                script_name = declared_script_name(declared)
                if script_name is None:
                    self.last_error = tr("build_log.err_unsafe_script")
                    self.log(f"[ERROR] {self.last_error}")
                    return False
                if is_infra_script(f"{script_name}.py"):
                    reserved = True
                    self.log(
                        f"[WARN] Script reservado, no se compila como aplicación: {script_name}"
                    )
                    continue
                script_path = self.repo_path / f"{script_name}.py"
                if not script_path.exists() and app_dir.exists():
                    script_path = app_dir / f"{script_name}.py"
                if script_path.exists():
                    icon_path = self._find_icon(script_name)
                    self.scripts.append({
                        "name": script_name,
                        "path": script_path,
                        "icon": icon_path,
                        "is_main": script_name == self.metadata.get("app"),
                    })
                    self.log(f"[INFO] Script seleccionado: {script_name}")
            if not self.scripts:
                self.last_error = (
                    tr("build_log.err_no_py_scripts")
                    if reserved
                    else "No se encontraron los scripts indicados en scripts_to_compile."
                )
                self.log("[ERROR] " + tr("build_log.no_scripts"))
            return len(self.scripts) > 0

        main_script = f"{self.metadata['app']}.py"
        main_script_path = self.repo_path / main_script
        # Also check in app/ subdirectory
        app_dir = self.repo_path / "app"
        if not main_script_path.exists() and app_dir.exists():
            main_script_path = app_dir / main_script
        if main_script_path.exists():
            icon_path = self._find_icon(self.metadata['app'])
            self.scripts.append({
                'name': self.metadata['app'],
                'path': main_script_path,
                'icon': icon_path,
                'is_main': True,
            })
            self.log(f"[INFO] Main script: {main_script} | Icon: {icon_path.name if icon_path else 'None'}")
        # Search for secondary scripts in root and app/ subdirectory
        search_paths = [self.repo_path]
        if app_dir.exists():
            search_paths.append(app_dir)
        for search_path in search_paths:
            for file in search_path.glob("*.py"):
                if (
                    file.name != main_script
                    and not file.name.startswith("_")
                    and not is_infra_script(file.name)
                ):
                    # Avoid duplicates if same file found in both locations
                    if any(s['path'] == file for s in self.scripts):
                        continue
                    icon_path = self._find_icon(file.stem)
                    self.scripts.append({
                        'name': file.stem,
                        'path': file,
                        'icon': icon_path,
                        'is_main': False,
                    })
                    icon_name = icon_path.name if icon_path else 'None'
                    self.log(f"[INFO] Secondary script: {file.name} | Icon: {icon_name}")
        if not self.scripts:
            self.last_error = tr("build_log.err_no_py_scripts")
            self.log("[ERROR] " + tr("build_log.no_scripts"))
        return len(self.scripts) > 0

    def should_compile_for_platform(self, target_platform: str) -> bool:
        if self.platform_type == "AlphaCube":
            return True
        if self.platform_type == "Knosthalij":
            return target_platform == "Windows"
        if self.platform_type == "Danenone":
            return target_platform == "Linux"
        return False

    def compile_binaries(self, target_platform: str) -> bool:
        if not self.should_compile_for_platform(target_platform):
            self.last_error = tr("build_log.err_platform_compile").format(
                platform_type=self.platform_type, target=target_platform
            )
            self.log(f"[ERROR] {self.last_error}")
            return False
        if target_platform == "Windows" and self.current_platform != "Windows":
            self.last_error = tr("build_log.err_cross_windows").format(
                current=self.current_platform
            )
            self.log(f"[ERROR] {self.last_error}")
            return False
        if target_platform == "Linux" and self.current_platform != "Linux":
            self.last_error = tr("build_log.err_cross_linux").format(
                current=self.current_platform
            )
            self.log(f"[ERROR] {self.last_error}")
            return False
        backend = self._ensure_compiler()
        if backend is None:
            return False
        self.log("--- / --- - WORKING FOR SQUAREROOM - --- / ---")
        self.log("[INFO] " + tr("build_log.start_compiling").format(platform=target_platform, backend=backend.display_name))
        for script in self.scripts:
            self.log("[INFO] " + tr("build_log.compiling_script").format(name=script["name"]))
            if target_platform == "Windows":
                if not self._compile_windows_binary(script):
                    return False
            elif target_platform == "Linux":
                if not self._compile_linux_binary(script):
                    return False
        return True

    def _prepare_pyinstaller_data_dirs(self):
        assets_dir = self.repo_path / "assets"
        app_dir = self.repo_path / "app"
        assets_dir.mkdir(exist_ok=True)
        app_dir.mkdir(exist_ok=True)
        (assets_dir / ".assets-container").touch(exist_ok=True)
        (app_dir / ".app-container").touch(exist_ok=True)
        return assets_dir, app_dir

    def _compile_windows_binary(self, script: Dict) -> bool:
        return self._compile_binary(script, windowed=True)

    def _compile_linux_binary(self, script: Dict) -> bool:
        return self._compile_binary(script, windowed=False)

    def _prepare_linux_icon(self, icon_path, build_dir, script_name: str):
        """Devuelve el icono a pasar al compilador sin tocar el proyecto.

        Si ya hay un ``.png`` de verdad junto al ``.ico`` se usa tal cual (es el
        que creó la página Crear y puede ser el que subió el usuario). Si no, la
        conversión se escribe en ``build_dir``, que el compilador borra al
        terminar. Antes se escribía en ``app/app-icon.png`` del proyecto: un
        build dejaba un archivo nuevo en la fuente y, si ya existía, lo
        sustituía por un miniatura de 64 px (issue #133).
        """
        icon = Path(icon_path)
        sibling = icon.with_suffix(".png")
        if is_png_file(sibling):
            return sibling
        try:
            icon_dir = Path(build_dir) / "pm-icon"
            icon_dir.mkdir(parents=True, exist_ok=True)
            target = icon_dir / f"{script_name}.png"
            if convert_ico_to_png(str(icon), str(target)):
                self.log(f"[INFO] Icono convertido a PNG temporal: {target}")
                return target
        except Exception as exc:
            self.log("[WARNING] " + tr("build_log.icon_png_error").format(error=exc))
        return icon

    def _ensure_package_icon(self, package_path: Path, target_platform: str) -> None:
        """Genera ``app/app-icon.png`` dentro del paquete Linux si falta.

        El paquete necesita el PNG para el lanzador del escritorio, pero el
        proyecto no debe recibir archivos que no creó el usuario. La conversión
        se hace sobre la copia del paquete, no sobre la fuente (issue #133).
        """
        if target_platform != "Linux":
            return
        app_dir = package_path / "app"
        ico = app_dir / "app-icon.ico"
        png = app_dir / "app-icon.png"
        if is_png_file(png) or not ico.is_file():
            return
        try:
            if convert_ico_to_png(str(ico), str(png)):
                self.log(f"[INFO] Icono PNG generado en el paquete: {png}")
            else:
                # Sin un PNG real, el lanzador usa el ``.ico``; dejar el resto
                # de una conversión anterior rota lo dejaba sin icono
                # (R-9c2f4a18).
                discard_invalid_png(png)
        except Exception as exc:
            self.log("[WARNING] " + tr("build_log.icon_png_error").format(error=exc))

    def _compile_binary(self, script: Dict, windowed: bool) -> bool:
        script_path = script["path"]
        script_name = script["name"]
        try:
            assets_dir, app_dir = self._prepare_pyinstaller_data_dirs()
        except OSError as exc:
            self.last_error = f"No se pudo preparar el árbol del proyecto: {exc}"
            self.log(f"[ERROR] {self.last_error}")
            return False
        add_data = [(str(assets_dir), "assets"), (str(app_dir), "app")]
        # cliHandler y otros módulos cargan details.xml relativo a la raíz del bundle.
        # Incluirlo explícitamente es necesario para ejecutables onefile/frozen.
        try:
            if self.details_xml_path.is_file():
                add_data.append((str(self.details_xml_path), "."))
        except OSError:
            pass
        hidden_imports = self._detect_hidden_imports(script_path)

        # Fase 3: bootloader de splash. Se compila una copia inyectada del guion
        # (junto al original, para resolver assets relativos) y se copia la
        # librería de splash a ``lib/`` del proyecto.
        from lib.blindcubeEngine import bootloader_injection

        compile_path = script_path
        injected = bootloader_injection.prepare_for_build(script_path, self.repo_path)
        if injected is not None:
            compile_path = injected
            hidden_imports = sorted(set(hidden_imports) | {"lib.splash_bootloader"})
            lib_dir = self.repo_path / "lib"
            try:
                if lib_dir.is_dir():
                    add_data.append((str(lib_dir), "lib"))
            except OSError:
                pass
            self.log("[INFO] " + tr("build_log.splash_injected").format(name=injected.name))

        backend = self._ensure_compiler()
        if backend is None:
            bootloader_injection.cleanup_injected_copy(script_path, self.repo_path)
            return False

        dist_dir = self.repo_path / "dist"
        build_dir = None
        try:
            dist_dir.mkdir(exist_ok=True)
            build_dir = tempfile.mkdtemp(prefix=f"{backend.name}_build_")
            # Cada compilador puede limpiar su salida entre ejecuciones; compilar en
            # un directorio aislado y acumular el binario en `dist` que consume
            # create_package().
            script_dist_dir = Path(build_dir) / "dist"
            script_dist_dir.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            # Proyecto de solo lectura o ruta bloqueada: la GUI debe recibir un
            # mensaje y el CLI un fallo limpio, no un traceback de la QThread.
            self.last_error = f"No se pudo preparar el directorio de compilación: {exc}"
            self.log(f"[ERROR] {self.last_error}")
            if build_dir:
                remove_tree(build_dir)
            bootloader_injection.cleanup_injected_copy(script_path, self.repo_path)
            return False

        try:
            self.log(f"[DEBUG] Compilando {script_name} con {backend.display_name}...")
            
            # Preparar icono: convertir ICO a PNG en Linux si es necesario.
            # La conversión se hace en ``build_dir`` (que se borra en el
            # ``finally``), nunca junto al icono original: escribir
            # ``app/app-icon.png`` en el proyecto mutaba la fuente del usuario y
            # sustituía un PNG propio por el resultado de la conversión
            # (issue #133). Si ya existe un PNG junto al ICO, se usa ese.
            icon_to_use = script["icon"]
            if icon_to_use and sys.platform.startswith("linux") and str(icon_to_use).endswith(".ico"):
                icon_to_use = self._prepare_linux_icon(icon_to_use, build_dir, script_name)
            
            exe_path = backend.compile(
                script_path=str(compile_path),
                output_name=script_name,
                output_dir=str(script_dist_dir),
                icon_path=str(icon_to_use) if icon_to_use else None,
                windowed=windowed,
                onefile=True,
                add_data=add_data,
                hidden_imports=hidden_imports,
                build_dir=build_dir,
                cwd=str(self.repo_path),
            )
            if exe_path and os.path.exists(exe_path):
                accumulated_exe = dist_dir / Path(exe_path).name
                copy_file(exe_path, accumulated_exe)
                if not windowed:
                    try:
                        os.chmod(accumulated_exe, 0o755)
                    except OSError:
                        pass
                self.log("[OK] " + tr("build_log.compiled_ok").format(name=script_name))
                return True
            self.last_error = backend.last_error or tr("build_log.err_no_binary")
            self.log(f"[ERROR] {self.last_error}")
            return False
        except Exception as e:
            self.last_error = str(e)
            self.log("[ERROR] " + tr("build_log.compiler_exception").format(error=e))
            return False
        finally:
            backend.cleanup()
            remove_tree(build_dir)
            if injected is not None:
                bootloader_injection.cleanup_injected_copy(script_path, self.repo_path)

    @staticmethod
    def _platform_suffix(target_platform: str) -> str:
        return "Knosthalij" if target_platform == "Windows" else "Danenone"

    def _package_folder_name(self, target_platform: str) -> str:
        return ProjectNameFormatter.format_package_folder(
            self.metadata['publisher'],
            self.metadata['app'],
            self.metadata['version'],
            self._platform_suffix(target_platform)
        )

    def _package_path_is_project(self, package_path: Path) -> bool:
        """``True`` si la carpeta del paquete es el propio proyecto fuente.

        El nombre del paquete y el del proyecto comparten formato canónico, así
        que compilar con la salida en la carpeta que contiene el proyecto
        apunta al mismo directorio: ``_copy_package_files()`` borraba cada
        subcarpeta antes de copiarla sobre sí misma y la limpieza final
        eliminaba el proyecto entero (issue #133).
        """
        try:
            return Path(package_path).resolve() == self.repo_path
        except OSError:
            return False

    def create_package(self, target_platform: str) -> bool:
        if not self.should_compile_for_platform(target_platform):
            self.last_error = tr("build_log.err_platform_package").format(
                platform_type=self.platform_type, target=target_platform
            )
            self.log(f"[ERROR] {self.last_error}")
            return False
        package_path = self.output_path / self._package_folder_name(target_platform)
        if self.output_path == self.repo_path or self._package_path_is_project(package_path):
            self.last_error = tr("build_log.err_output_is_project").format(
                path=self.output_path
            )
            self.log(f"[ERROR] {self.last_error}")
            return False
        platform_suffix = self._platform_suffix(target_platform)
        try:
            package_path.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            self.last_error = f"No se pudo crear la carpeta del paquete {package_path}: {exc}"
            self.log(f"[ERROR] {self.last_error}")
            return False
        self.log(f"[INFO] Creando paquete en: {package_path}")
        self._copy_package_files(package_path, target_platform)
        self._update_and_copy_details_xml(package_path, platform_suffix)
        self._ensure_package_icon(package_path, target_platform)

        expected_suffix = ".exe" if target_platform == "Windows" else ""
        compiled_names = [item.name for item in list_directory(self.repo_path / "dist")]
        packaged_names = [item.name for item in list_directory(package_path)]
        self.log(f"[DEBUG] Binarios acumulados en dist: {compiled_names}")
        self.log(f"[DEBUG] Entradas copiadas al paquete: {packaged_names}")
        expected_binaries = []
        missing_binaries = []
        for script in self.scripts:
            expected_name = f"{script['name']}{expected_suffix}"
            # El backend zipapp entrega `<guion>.pyz`; sigue siendo el artefacto
            # compilado del guion aunque no sea un binario nativo.
            candidate_names = [expected_name, f"{script['name']}.pyz"]
            candidates = [
                location / name
                for name in candidate_names
                for location in (package_path, package_path / "bin")
            ]
            binary_path = next((candidate for candidate in candidates if candidate.is_file()), None)
            if binary_path is None:
                missing_binaries.append(expected_name)
            else:
                expected_binaries.append(binary_path)
        if missing_binaries:
            self.log(f"[DEBUG] Binarios faltantes: {missing_binaries}")
        if not expected_binaries or missing_binaries:
            self.last_error = tr("build_log.err_missing_binaries").format(
                target=target_platform
            )
            self.log(f"[ERROR] {self.last_error}")
            remove_tree(package_path)
            return False
        return True

    def optimize_binaries(self) -> bool:
        """Optimiza los binarios generados (Placeholder para compatibilidad con CLI)."""
        self.log("[INFO] " + tr("build_log.optimize_pending"))
        return True

    @staticmethod
    def _trim_trailing_spaces(line: str) -> str:
        """Quita los espacios finales sin escapar, como git.

        En ``.gitignore`` los espacios del final se ignoran salvo que vayan
        escapados con ``\\``; los del principio y los tabuladores forman parte
        del patrón. ``line.strip()`` borraba ambos extremos, así que un
        `` foo`` (que en git casa con un archivo llamado « foo») excluía
        ``foo`` y todo su contenido, y un ``foo\\ `` dejaba de casar con
        ``foo ``.
        """
        last_space = None
        index = 0
        while index < len(line):
            char = line[index]
            if char == " ":
                if last_space is None:
                    last_space = index
            elif char == "\\":
                index += 1
                if index >= len(line):
                    break
                last_space = None
            else:
                last_space = None
            index += 1
        return line[:last_space] if last_space is not None else line

    def _read_gitignore_lines(self, path: Path) -> List[str]:
        """Lee los patrones de un ``.gitignore`` concreto, sin los por defecto.

        El ``/`` final se conserva porque en git marca «sólo directorios»: un
        ``logs/`` excluye la carpeta pero no un archivo llamado ``logs``. El
        ``/`` inicial ancla el patrón a su carpeta.

        Se lee con la codificación real del archivo: guardado como «UTF-8 con
        BOM» el primer patrón quedaba con ``\\ufeff`` delante y ya no casaba, y
        en UTF-16 el ``UnicodeDecodeError`` descartaba todos los patrones, así
        que el paquete se llevaba archivos que el usuario había excluido.
        """
        try:
            text = read_text_tolerant(path)
        except (OSError, UnicodeDecodeError) as error:
            self.log("[WARN] " + tr("build_log.gitignore_error").format(error=error))
            return []
        patterns = []
        for line in text.splitlines():
            line = FlangCompiler._trim_trailing_spaces(line)
            if line and not line.startswith("#"):
                patterns.append(line)
        return patterns

    @staticmethod
    def _never_packaged(name: str) -> bool:
        """``True`` si *name* es metadato que jamás entra en el paquete.

        Las negaciones del ``.gitignore`` pueden re-incluir los patrones por
        defecto (`build`, `dist`, `__pycache__`…), pero no ``.git``: git
        tampoco lo permite y el paquete no debe llevar el historial ni la URL
        remota del repositorio (R-5b8e3a72).
        """
        return name in NEVER_PACKAGED_NAMES

    def _load_gitignore_patterns(self) -> List[str]:
        """Carga los patrones de .gitignore si existe.

        ``.git`` se lista aquí y además se refuerza en ``_never_packaged``,
        porque una negación posterior del ``.gitignore`` no debe poder
        devolverlo al paquete.
        """
        patterns = [
            "requirements.txt", "*.pyc", "__pycache__", ".git", ".gitignore", 
            "build", "dist", "*.spec", "*.py", ".idea", ".vscode", ".github"
        ]
        gitignore_path = self.repo_path / ".gitignore"
        if gitignore_path.exists():
            for p in self._read_gitignore_lines(gitignore_path):
                if p not in patterns:
                    patterns.append(p)
            self.log(f"[INFO] .gitignore cargado ({len(patterns)} patrones)")
        return patterns

    @staticmethod
    def _glob_matches_segments(
        segments: "Sequence[str]", parts: "Sequence[str]"
    ) -> bool:
        """¿Casa el patrón segmento a segmento contra la ruta?

        En ``.gitignore`` un ``*`` no cruza ``/``: ``docs/*.md`` no excluye
        ``docs/sub/a.md``. ``**`` sí cruza y casa cero o más carpetas; como
        último segmento exige al menos una, porque ``logs/**`` excluye lo que
        hay dentro de ``logs`` pero no la carpeta en sí. Un segmento formado
        sólo por tres o más asteriscos se comporta igual que ``**``, como en
        git: ``foo/***/bar.txt`` excluye ``foo/bar.txt``.
        """
        if not segments:
            return not parts
        head, rest = segments[0], segments[1:]
        if len(head) >= 2 and not head.strip("*"):
            if not rest:
                return bool(parts)
            return any(
                FlangCompiler._glob_matches_segments(rest, parts[index:])
                for index in range(len(parts) + 1)
            )
        if not parts:
            return False
        if not fnmatch.fnmatch(parts[0], head):
            return False
        return FlangCompiler._glob_matches_segments(rest, parts[1:])

    #: Comodín escapado -> clase de un carácter para que ``fnmatch`` lo trate
    #: como texto literal.
    _GLOB_LITERAL = {"*": "[*]", "?": "[?]", "[": "[[]", "]": "[]]"}

    @staticmethod
    def _unescape_gitignore_pattern(pattern: str) -> str:
        """Resuelve los escapes ``\\x`` de un patrón de ``.gitignore``.

        La barra invertida escapa el siguiente carácter, así que ``a\\ b.txt``
        casa con un archivo cuyo nombre lleva un espacio y ``foo\\[1\\].txt``
        con los corchetes literales. Los comodines escapados se convierten en
        clases de un solo carácter para que ``fnmatch`` no los expanda.
        """
        if "\\" not in pattern:
            return pattern
        out = []
        index = 0
        while index < len(pattern):
            char = pattern[index]
            if char == "\\" and index + 1 < len(pattern):
                escaped = pattern[index + 1]
                out.append(FlangCompiler._GLOB_LITERAL.get(escaped, escaped))
                index += 2
                continue
            out.append(char)
            index += 1
        return "".join(out)

    #: Clases POSIX que git reconoce dentro de una expresión de corchetes.
    #: ``fnmatch`` no las entiende, así que se expanden a rangos equivalentes.
    #: Se evita el ``]`` literal porque ``fnmatch`` no acepta escapes dentro de
    #: la clase; en ``punct`` el tramo que empieza en ``[`` llega hasta el
    #: acento grave y cubre ``]``. ``graph`` y ``punct`` no empiezan por ``!``
    #: para que no se lean como negación.
    _POSIX_CLASSES = {
        "alnum": "0-9A-Za-z",
        "alpha": "A-Za-z",
        "blank": " \t",
        "cntrl": "".join(chr(i) for i in range(32)) + "\x7f",
        "digit": "0-9",
        "graph": '"#-~!',
        "lower": "a-z",
        "print": " -~",
        "punct": ":-@[-\x60{-~!-/",
        "space": " \t\n\r\f\v",
        "upper": "A-Z",
        "xdigit": "0-9A-Fa-f",
    }

    @classmethod
    def _expand_posix_classes(cls, pattern: str) -> str:
        """Expande ``[[:alpha:]]`` y compañía a rangos que ``fnmatch`` entiende.

        ``fnmatch`` no soporta las clases POSIX de ``.gitignore``, así que un
        patrón como ``[[:digit:]]*.log`` no excluía nada y el paquete se
        llevaba archivos que git ignora. Sólo se traduce dentro de corchetes:
        un ``[:alpha:]`` suelto es una expresión de corchetes normal, como en
        git.
        """
        if "[:" not in pattern:
            return pattern
        out = []
        index = 0
        length = len(pattern)
        while index < length:
            if pattern[index] != "[":
                out.append(pattern[index])
                index += 1
                continue
            end = index + 1
            if end < length and pattern[end] in "!^":
                end += 1
            if end < length and pattern[end] == "]":
                end += 1
            while end < length:
                if pattern.startswith("[:", end):
                    close = pattern.find(":]", end + 2)
                    if close != -1:
                        end = close + 2
                        continue
                if pattern[end] == "]":
                    break
                end += 1
            if end >= length:
                out.append(pattern[index:])
                break
            out.append("[" + cls._expand_posix_body(pattern[index + 1:end]) + "]")
            index = end + 1
        return "".join(out)

    @classmethod
    def _expand_posix_body(cls, body: str) -> str:
        """Sustituye cada ``[:clase:]`` del cuerpo de un corchete por su rango."""
        out = []
        index = 0
        while index < len(body):
            if body.startswith("[:", index):
                close = body.find(":]", index + 2)
                if close != -1:
                    replacement = cls._POSIX_CLASSES.get(body[index + 2:close])
                    if replacement is not None:
                        out.append(replacement)
                        index = close + 2
                        continue
            out.append(body[index])
            index += 1
        return "".join(out)

    @staticmethod
    def _matches_gitignore(
        name: str,
        path: str,
        pattern: str,
        anchored: bool = False,
        *,
        directory_only: bool = False,
        is_dir: Optional[bool] = None,
    ) -> bool:
        """¿Coincide un patrón de ``.gitignore`` con esta entrada concreta?

        Los patrones sin barra se comparan con el nombre en cualquier nivel.
        Los que llevan barra (o el ``/`` inicial, que llega como ``anchored``)
        son relativos a la carpeta del ``.gitignore`` y se comparan por
        segmentos, como git: un ``*`` no cruza ``/`` y ``**`` casa cero o más
        carpetas.

        Sólo se juzga la entrada recibida, nunca sus carpetas antecesoras: que
        un patrón case con una carpeta ignora todo su contenido, pero una
        negación que casa con una carpeta que no estaba ignorada no puede
        rescatar los archivos de dentro. ``_excluded_in_scopes`` recorre las
        carpetas antecesoras por separado.

        ``directory_only`` (patrón con ``/`` final) sólo casa con carpetas. Si
        el tipo se desconoce (``is_dir=None``) la entrada también es candidata.
        """
        pattern = FlangCompiler._unescape_gitignore_pattern(pattern)
        # git acepta ``[^x]`` como clase negada, igual que ``[!x]``; fnmatch
        # sólo entiende la segunda forma.
        pattern = pattern.replace("[^", "[!")
        pattern = FlangCompiler._expand_posix_classes(pattern)
        parts = [part for part in path.split("/") if part not in ("", ".")]
        if directory_only and is_dir is False:
            return False
        if "/" not in pattern and not anchored:
            return fnmatch.fnmatch(name, pattern)
        segments = pattern.split("/")
        if not segments or any(part in ("", ".") for part in segments):
            return False
        return FlangCompiler._glob_matches_segments(segments, parts)

    def _scope_excluded(
        self,
        name: str,
        relative: Path,
        scopes: "Sequence[tuple[Path, List[str]]]",
        is_dir: Optional[bool] = None,
    ) -> bool:
        """Evalúa los patrones de cada ámbito contra una ruta, en orden."""
        excluded = False
        for base, patterns in scopes:
            try:
                path = relative.relative_to(base).as_posix()
            except ValueError:
                continue
            if path in ("", "."):
                continue
            for p in patterns:
                text = str(p)
                negated = text.startswith("!")
                pattern = text[1:] if negated else text
                directory_only = pattern.endswith("/")
                anchored = pattern.startswith("/")
                if anchored:
                    pattern = pattern[1:]
                if directory_only and pattern.endswith("/"):
                    pattern = pattern[:-1]
                if not pattern:
                    continue
                if self._matches_gitignore(
                    name,
                    path,
                    pattern,
                    anchored,
                    directory_only=directory_only,
                    is_dir=is_dir,
                ):
                    excluded = not negated
        return excluded

    def _excluded_in_scopes(
        self,
        name: str,
        relative: Path,
        scopes: "Sequence[tuple[Path, List[str]]]",
        is_dir: Optional[bool] = None,
    ) -> bool:
        """¿Excluye alguno de los ``.gitignore`` aplicables a esta ruta?

        Cada ámbito ``(carpeta, patrones)`` valúa sus patrones contra la ruta
        relativa a *su* carpeta. Los ámbitos se evalúan de la raíz hacia dentro
        y manda la última coincidencia, así que un ``.gitignore`` anidado puede
        excluir o volver a incluir lo que decidió el de la raíz, como en git.

        ``is_dir`` distingue los patrones con ``/`` final: en git ``logs/``
        excluye la carpeta y todo lo que contiene, pero no un archivo llamado
        ``logs``. Si se desconoce (``None``) el patrón se aplica, que es lo que
        espera el CLI al juzgar una ruta sin mirar el disco.

        Una negación no puede rescatar un archivo cuyo directorio está
        ignorado: git no desciende en esa carpeta. Por eso, si la entrada no
        está excluida por sí misma, se evalúa cada carpeta antecesora; si
        alguna queda excluida, la entrada también. Antes se hacía casar el
        patrón con los antecesores dentro de ``_matches_gitignore``, así que
        una negación como ``!deep/`` volvía a incluir archivos de ``deep`` que
        otro patrón (``*.log``) sí excluía, y el paquete conservaba ruido que
        git ignora.
        """
        if self._scope_excluded(name, relative, scopes, is_dir=is_dir):
            return True
        parts = [
            part for part in relative.as_posix().split("/")
            if part not in ("", ".")
        ]
        for end in range(1, len(parts)):
            prefix = Path(*parts[:end])
            if self._scope_excluded(
                parts[end - 1], prefix, scopes, is_dir=True
            ):
                return True
        return False

    def _should_exclude(
        self,
        name: str,
        patterns: List[str],
        relative: Optional[str] = None,
        is_dir: Optional[bool] = None,
    ) -> bool:
        """Verifica si un archivo o directorio debe ser excluido.

        Los patrones sin barra se comparan con el nombre, como en ``.gitignore``.
        Los que llevan barra se comparan con la ruta relativa al proyecto: antes
        bastaba con que coincidiera el primer o el último componente, así que un
        patrón anidado como ``docs/_build/`` excluía la carpeta ``docs`` entera
        del paquete (issue #133).

        Las líneas ``!patrón`` vuelven a incluir lo que un patrón anterior
        excluyó. Como en git, se evalúan en orden y manda la última coincidencia:
        un ``!importante.log`` después de ``*.log`` conserva ese archivo en el
        paquete (antes la negación se comparaba como texto literal y el archivo
        se perdía).
        """
        relative_path = Path(
            str(relative if relative is not None else name).replace("\\", "/")
        )
        if self._never_packaged(relative_path.name):
            return True
        return self._excluded_in_scopes(
            name, relative_path, [(Path(), patterns)], is_dir=is_dir
        )

    def _ignore_scopes_for(
        self,
        relative_dir: Path,
        root_patterns: List[str],
        cache: Dict[Path, List[str]],
    ) -> "List[tuple[Path, List[str]]]":
        """Ámbitos ``.gitignore`` que afectan a una carpeta del proyecto."""
        scopes = [(Path(), root_patterns)]
        current = Path()
        for part in relative_dir.parts:
            current = current / part
            if current not in cache:
                local = self.repo_path / current / ".gitignore"
                cache[current] = (
                    self._read_gitignore_lines(local) if local.is_file() else []
                )
            if cache[current]:
                scopes.append((current, cache[current]))
        return scopes

    def _copy_package_files(self, package_path: Path, target_platform: str) -> None:
        exclude_patterns = self._load_gitignore_patterns()
        nested_gitignore: Dict[Path, List[str]] = {}
        try:
            output_path = self.output_path.resolve()
        except OSError:
            output_path = self.output_path

        def is_output_entry(path: Path) -> bool:
            """``True`` si *path* es la carpeta de salida del build.

            La carpeta del paquete vive dentro de la salida, así que copiarla
            al paquete se copiaba a sí misma: con ``--output <proyecto>/releases``
            el ``.iflapp`` acababa con cientos de archivos anidados (issue
            #133). La salida nunca forma parte del contenido del paquete.
            """
            try:
                return path.resolve() == output_path
            except OSError:
                return False

        def ignore_func(directory, contents):
            try:
                relative_dir = Path(directory).relative_to(self.repo_path)
            except ValueError:
                relative_dir = Path()
            scopes = self._ignore_scopes_for(
                relative_dir, exclude_patterns, nested_gitignore
            )
            return [
                c
                for c in contents
                if is_output_entry(Path(directory) / c)
                or self._never_packaged(c)
                or self._excluded_in_scopes(
                    c,
                    relative_dir / c,
                    scopes,
                    is_dir=os.path.isdir(os.path.join(directory, c)),
                )
            ]

        for item in self.repo_path.iterdir():
            if is_output_entry(item):
                continue
            if self._should_exclude(
                item.name,
                exclude_patterns,
                relative=item.name,
                is_dir=item.is_dir(),
            ):
                continue

            dest = package_path / item.name
            if item.is_dir():
                if dest.exists() and not remove_tree(dest):
                    self.log(
                        "[WARN] "
                        + tr("build_log.folder_remove_failed").format(
                            name=item.name, error=tr("build_log.folder_locked")
                        )
                    )
                try:
                    copy_tree(item, dest, ignore=ignore_func)
                except OSError as e:
                    self.log("[WARN] " + tr("build_log.copy_error").format(name=item.name, error=e))
            elif item.is_file():
                try:
                    copy_file(item, dest)
                except OSError as e:
                    self.log("[WARN] " + tr("build_log.copy_error").format(name=item.name, error=e))
        # Los archivos estructurales de PackageMaker son parte del contrato del paquete.
        # Se copian explícitamente después de aplicar .gitignore para evitar que un
        # proyecto excluya accidentalmente sus propios metadatos MoonFix.
        mandatory_paths = [
            Path(".storedetail"), Path("version.res"), Path("autorun"),
            Path("autorun.bat"), Path("updater.py"), Path("iflapp_format.py"),
            Path("config/settings.json"),
            Path("app/.app-container"), Path("assets/.assets-container"),
            Path("config/.config-container"), Path("docs/.docs-container"),
            Path("source/.source-container"), Path("lib/.lib-container"),
        ]
        if (self.repo_path / "manifest.res").exists():
            mandatory_paths.append(Path("manifest.res"))
        for relative in mandatory_paths:
            source = self.repo_path / relative
            destination = package_path / relative
            try:
                if source.is_file():
                    copy_file(source, destination)
                elif source.is_dir():
                    destination.mkdir(parents=True, exist_ok=True)
            except OSError as e:
                self.log(
                    "[WARN] "
                    + tr("build_log.copy_error").format(name=str(relative), error=e)
                )

        dist_dir = self.repo_path / "dist"
        if dist_dir.exists():
            for binary in dist_dir.iterdir():
                if binary.is_dir():
                    continue
                is_native = (
                    (target_platform == "Windows" and binary.suffix == ".exe")
                    or (target_platform == "Linux" and binary.suffix == "")
                )
                # zipapp no produce binario nativo; su archivo portable (.pyz)
                # también debe viajar en el paquete.
                if is_native or binary.suffix == ".pyz":
                    destination = package_path / binary.name
                    # `app`, `config` y otros nombres pueden coincidir con
                    # carpetas obligatorias del contrato Fluthin.
                    if destination.exists() and destination.is_dir():
                        destination = package_path / "bin" / binary.name
                    try:
                        copy_file(binary, destination)
                    except OSError as e:
                        self.log(
                            "[WARN] "
                            + tr("build_log.copy_error").format(
                                name=binary.name, error=e
                            )
                        )
                        continue
                    try:
                        destination.chmod(0o755)
                    except OSError:
                        pass

    def _update_and_copy_details_xml(self, package_path: Path, platform_suffix: str) -> None:
        """Actualiza y copia details.xml con formateo correcto."""
        try:
            root = read_xml_tolerant(self.details_xml_path)
            pe = root.find('platform')
            if pe is None:
                pe = ET.SubElement(root, 'platform')
            pe.text = platform_suffix
            
            # Formatear y guardar XML
            self._save_pretty_xml(root, package_path / "details.xml")
        except Exception as e:
            self.log("[ERROR] " + tr("build_log.xml_update_error").format(error=e))
    
    def _save_pretty_xml(self, tree, filepath):
        """Guarda un XML formateado con indentación."""
        from xml.dom import minidom
        
        root = tree.getroot() if hasattr(tree, 'getroot') else tree
        rough_string = ET.tostring(root, 'utf-8')
        reparsed = minidom.parseString(rough_string)
        pretty = reparsed.toprettyxml(indent="  ")
        
        # Eliminar líneas vacías
        lines = [line for line in pretty.split('\n') if line.strip()]
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))

    def compress_to_iflapp(self, package_path: Path, output_file: Path) -> bool:
        """Crea el contenedor binario ``.iflapp`` v2 (reemplaza al ZIP histórico)."""
        self.log(f"[INFO] Creando .iflapp blindado: {output_file.name}")
        try:
            if not package_path.is_dir():
                self.last_error = f"No existe la carpeta de paquete: {package_path}"
                self.log(f"[ERROR] {self.last_error}")
                return False

            details_bytes = None
            details_path = package_path / "details.xml"
            if details_path.is_file():
                details_bytes = details_path.read_bytes()

            icon_bytes = None
            icon_name = "app-icon.ico"
            for candidate in (package_path / "app" / "app-icon.ico", package_path / "app-icon.ico"):
                if candidate.is_file():
                    icon_bytes = candidate.read_bytes()
                    break

            iflapp_format.pack_iflapp(
                package_path,
                output_file,
                icon=icon_bytes,
                icon_name=icon_name,
                details=details_bytes,
                identity=package_identity(self.metadata, details_bytes),
                password=self.package_password,
                signing_key=self.signing_key,
            )

            report = iflapp_format.verify_iflapp(output_file, signing_key=self.signing_key)
            if report.get("file_count", 0) <= 0:
                self.last_error = tr("build_log.err_empty_container")
                self.log(f"[ERROR] {self.last_error}")
                output_file.unlink(missing_ok=True)
                return False

            header = iflapp_format.read_iflapp_header(output_file, include_blobs=False)
            names = {entry["path"] for entry in header.manifest}
            if "details.xml" not in names:
                self.last_error = tr("build_log.err_no_details")
                self.log(f"[ERROR] {self.last_error}")
                output_file.unlink(missing_ok=True)
                return False

            self.log(
                f"[OK] Contenedor firmado ({report['file_count']} archivos, "
                f"{header.compression}, {header.encryption})."
            )
            return True
        except Exception as e:
            self.last_error = str(e)
            self.log("[ERROR] " + tr("build_log.pack_failed").format(error=e))
            return False

    def create_dropper(self, iflapp_path: Path, output_file: Optional[Path] = None) -> Optional[Path]:
        """Genera un dropper autoextraíble a partir del ``.iflapp`` validado."""
        from lib.blindcubeEngine.dropper import create_dropper

        output_file = output_file or Path(iflapp_path).with_suffix(".run")
        try:
            create_dropper(iflapp_path, output_file, password=self.package_password)
            self.log("[OK] " + tr("build_log.dropper_ok").format(name=output_file.name))
            return output_file
        except Exception as e:
            self.log("[WARN] " + tr("build_log.dropper_failed").format(error=e))
            return None

    def _hardening_target_names(self) -> List[str]:
        """Nombres del artefacto de la aplicación (el guion principal)."""
        main = next((script for script in self.scripts if script.get("is_main")), None)
        name = (main or {}).get("name") or str(self.metadata.get("app") or "").strip()
        return [name] if name else []

    def _package_artifact(
        self, package_path: Path, suffixes: Sequence[str]
    ) -> Optional[Path]:
        """Archivo del paquete que corresponde a la aplicación.

        El paquete trae ``autorun``, ``LICENSE``, ``updater.py`` e
        ``iflapp_format.py`` junto al artefacto compilado. Elegir "el primer
        archivo" aplicaba el sello, ``strip`` o el guardián anti-debug a un
        auxiliar y dejaba la aplicación sin blindar.
        """
        package_path = Path(package_path)
        for name in self._hardening_target_names():
            for suffix in suffixes:
                for location in (
                    package_path,
                    package_path / "bin",
                    package_path / "app",
                ):
                    candidate = location / f"{name}{suffix}"
                    if candidate.is_file():
                        return candidate
        return None

    def apply_hardening(self, package_path: Path) -> List:
        """Aplica los métodos de blindaje solicitados sobre el paquete.

        Se ejecuta antes del empaquetado final, cuando el árbol del paquete ya
        está construido y los binarios existen en disco.
        """
        from lib.blindcubeEngine import hardening as hardening_mod

        if not self.hardening_methods:
            return []

        binary = self._package_artifact(package_path, (".exe", ".pyz", ""))
        icon = None
        for candidate in (Path(package_path) / "app" / "app-icon.ico", Path(package_path) / "app-icon.ico"):
            if candidate.is_file():
                icon = candidate
                break
        script = self._package_artifact(package_path, (".py",))
        # `compile-only` retira los `.py` del paquete, salvo en zipapp, que
        # empaqueta módulos fuente por definición (Q-004/F-001).
        remove_source = getattr(self._backend, "name", None) != "zipapp"
        return hardening_mod.apply_all(
            binary=binary,
            script=script,
            package_dir=package_path,
            icon=icon,
            methods=self.hardening_methods,
            remove_source=remove_source,
            log_callback=self.log,
        )

    def verify_in_sandbox(self, iflapp_path: Path) -> bool:
        """Valida el paquete en un entorno virtualizado a nivel de hardware/CPU.

        La extracción y la comprobación del arranque se delegan al sandbox; la
        fuente original nunca se expone directamente al código del paquete.
        """
        if not self._sandbox:
            self.log("[INFO] " + tr("build_log.sandbox_off"))
            return True

        info = self._sandbox.describe()
        self.log(
            f"[INFO] Verificando paquete en sandbox '{info['selected']}' "
            f"(virtualización hardware: {info['hardware_virtualization']})."
        )
        workspace = None
        try:
            workspace = self._sandbox.prepare_workspace(self.output_path, writable=True)
            extract_script = Path(workspace) / "_iflapp_verify.py"
            extract_script.write_text(
                "\n".join(
                    [
                        "import os",
                        "import sys",
                        "from lib.blindcubeEngine.iflapp_format import extract_iflapp, verify_iflapp, read_iflapp_header",
                        "pkg = sys.argv[1]",
                        "dest = sys.argv[2]",
                        "verify_iflapp(pkg)",
                        "extract_iflapp(pkg, dest, password=os.environ.get('IFLAPP_VERIFY_PASSWORD') or None)",
                        "header = read_iflapp_header(pkg, include_blobs=False)",
                        "print('IFLAPP_OK', header.file_count, header.identity().get('app', ''))",
                    ]
                ),
                encoding="utf-8",
            )
            # El script aislado importa ``lib.iflapp_format``; hay que exponer el
            # directorio de PackageMaker en el entorno del sandbox.
            project_root = Path(__file__).resolve().parents[2]
            sandbox_env = {"PYTHONPATH": os.pathsep.join(
                [str(project_root), os.environ.get("PYTHONPATH", "")]
            ).rstrip(os.pathsep)}
            # La contraseña viaja por entorno, no por argv: el paquete cifrado
            # necesita descifrarse para extraerlo y verificar su arranque.
            if self.package_password:
                sandbox_env["IFLAPP_VERIFY_PASSWORD"] = self.package_password
            result = self._sandbox.run(
                [sys.executable, str(extract_script), str(iflapp_path), str(Path(workspace) / "unpacked")],
                workspace,
                env=sandbox_env,
            )
            if result.ok and "IFLAPP_OK" in result.stdout:
                self.log("[OK] " + tr("build_log.sandbox_ok").format(backend=result.backend))
                return True
            self.log("[WARN] " + tr("build_log.sandbox_incomplete").format(detail=result.stderr.strip()[:400]))
            return False
        except Exception as e:
            self.log("[WARN] " + tr("build_log.sandbox_unavailable").format(error=e))
            return False
        finally:
            if workspace:
                self._sandbox.cleanup(workspace)

    _NUITKA_ARTIFACT_PATTERNS = (
        "*.build", "*.onefile-build", "*.dist", "*.build-cache"
    )

    def _snapshot_build_artifacts(self) -> Dict[str, Optional[set]]:
        """Fotografía los artefactos que ya existen antes de compilar.

        ``dist``/``build`` valen ``None`` si la carpeta no existía; si existía,
        guardan los nombres de sus hijos para conservar los del usuario. Los
        ``*.spec`` y las carpetas de Nuitka se guardan por nombre.
        """
        snapshot: Dict[str, Optional[set]] = {
            "dist": None, "build": None, "spec": set(), "nuitka": set()
        }
        for name in ("dist", "build"):
            folder = self.repo_path / name
            try:
                if folder.is_dir():
                    snapshot[name] = {child.name for child in folder.iterdir()}
            except OSError:
                snapshot[name] = None
        try:
            snapshot["spec"] = {path.name for path in self.repo_path.glob("*.spec")}
            snapshot["nuitka"] = {
                path.name
                for pattern in self._NUITKA_ARTIFACT_PATTERNS
                for path in self.repo_path.glob(pattern)
                if path.is_dir()
            }
        except OSError:
            pass
        return snapshot

    def _remove_artifact(self, path: Path) -> bool:
        """Borra un artefacto y devuelve si ya no existe."""
        if self._contains_output_path(path):
            # La carpeta de salida (o una que la contiene) nunca es un
            # artefacto del compilador.
            return False
        try:
            if path.is_dir():
                if remove_tree(path):
                    self.log("[INFO] " + tr("build_log.folder_removed").format(name=path.name))
                    return True
                self.log(
                    "[WARN] "
                    + tr("build_log.folder_remove_failed").format(
                        name=path.name, error=tr("build_log.folder_locked")
                    )
                )
                return False
            path.unlink()
            self.log("[INFO] " + tr("build_log.file_removed").format(name=path.name))
            return True
        except OSError as exc:
            self.log(
                "[WARN] "
                + tr("build_log.file_remove_failed").format(
                    name=path.name, error=exc
                )
            )
            return False

    def _contains_output_path(self, folder: Path) -> bool:
        """``True`` si *folder* es la carpeta de salida o la contiene.

        ``--output`` puede apuntar dentro del proyecto (por ejemplo
        ``<proyecto>/dist`` o ``<proyecto>/build``). Esas carpetas parecen
        artefactos del compilador, pero son el destino del build: borrarlas en
        la limpieza eliminaba el ``.iflapp`` recién creado y el build
        terminaba «con éxito» con una ruta inexistente (issue #133).
        """
        try:
            output = self.output_path.resolve()
            base = folder.resolve()
        except OSError:
            return False
        return output == base or output.is_relative_to(base)

    def _cleanup_build_artifacts(self):
        """Limpia sólo los artefactos que creó esta compilación.

        Además de ``dist``/``build``/``*.spec`` de PyInstaller, Nuitka crea
        directorios ``*.build``, ``*.onefile-build`` y ``*.dist`` junto al
        script. Antes se borraban las carpetas completas aunque ya existieran:
        un ``build/`` o ``dist/`` con archivos del usuario desaparecía tras un
        build fallido (issue #133). Ahora se comparan con la instantánea tomada
        al construir el compilador y se conserva todo lo que no creó el build.
        """
        self.log("[INFO] " + tr("build_log.cleanup_start"))
        baseline = getattr(self, "_preexisting_artifacts", None)
        if baseline is None:
            baseline = {"dist": None, "build": None, "spec": set(), "nuitka": set()}

        for name in ("dist", "build"):
            folder = self.repo_path / name
            try:
                if not folder.is_dir():
                    continue
                if self._contains_output_path(folder):
                    # La carpeta de salida no es un artefacto: el .iflapp vive
                    # ahí. No se borra ni se vacía.
                    continue
                before = baseline.get(name)
                if before is None:
                    # No existía antes: todo su contenido lo creó este build.
                    self._remove_artifact(folder)
                    continue
                for child in list(folder.iterdir()):
                    if child.name not in before:
                        self._remove_artifact(child)
            except OSError as exc:
                self.log(
                    "[WARN] "
                    + tr("build_log.folder_remove_failed").format(
                        name=name, error=exc
                    )
                )

        before_specs = baseline.get("spec") or set()
        try:
            spec_files = list(self.repo_path.glob("*.spec"))
        except OSError:
            spec_files = []
        for spec_file in spec_files:
            if spec_file.name not in before_specs:
                self._remove_artifact(spec_file)

        before_nuitka = baseline.get("nuitka") or set()
        for pattern in self._NUITKA_ARTIFACT_PATTERNS:
            try:
                leftovers = list(self.repo_path.glob(pattern))
            except OSError:
                continue
            for leftover in leftovers:
                if leftover.is_dir() and leftover.name not in before_nuitka:
                    self._remove_artifact(leftover)

    def _cleanup_package_folder(self, package_path: Path, iflapp_path: Path):
        """Elimina la carpeta temporal del paquete tras crear el `.iflapp`."""
        if self._package_path_is_project(package_path):
            self.log(
                "[WARN] "
                + tr("build_log.err_output_is_project").format(path=package_path)
            )
            return
        if package_path.exists() and package_path.is_dir() and iflapp_path.exists():
            if remove_tree(package_path):
                self.log("[INFO] " + tr("build_log.package_folder_removed").format(name=package_path.name))
                self.log("[INFO] " + tr("build_log.only_iflapp_left").format(name=iflapp_path.name))
            else:
                self.log(
                    "[WARN] "
                    + tr("build_log.package_folder_remove_failed").format(
                        name=package_path.name, error=tr("build_log.folder_locked")
                    )
                )

    def cleanup_processed_project(self, iflapp_path: Path, allow_delete: bool = False) -> bool:
        """Elimina el proyecto fuente solo cuando el llamador lo autoriza.

        La conservación es el comportamiento seguro por defecto. Incluso con
        autorización, el archivo ``.iflapp`` debe existir, ser un contenedor
        válido (v2 o ZIP histórico) y quedar fuera del directorio fuente.
        """
        source_path = self.repo_path.resolve()
        artifact_path = Path(iflapp_path).resolve()
        if not allow_delete:
            self.log("[INFO] " + tr("build_log.source_kept"))
            return False
        if not artifact_path.is_file() or not iflapp_format.is_valid_container(artifact_path):
            self.log("[WARN] " + tr("build_log.source_kept_invalid"))
            return False
        if source_path == artifact_path.parent or source_path in artifact_path.parents:
            self.log("[WARN] " + tr("build_log.source_kept_inside"))
            return False
        if remove_tree(source_path):
            self.log("[INFO] " + tr("build_log.source_removed").format(name=source_path.name))
            return True
        self.log(
            "[WARN] "
            + tr("build_log.source_remove_failed").format(
                name=source_path.name, error=tr("build_log.folder_locked")
            )
        )
        return False

    def _validate_metadata_naming(self) -> bool:
        """Comprueba la ley de nombres antes de tocar el compilador.

        El CLI valida los metadatos de forma explícita, pero la GUI no: un
        publisher con acentos o una versión sin ``X.x`` reventaban al construir
        el nombre del paquete dentro de la QThread, que moría sin emitir
        ``error`` y dejaba la interfaz en «compilando».
        """
        platform_suffix = "Knosthalij" if self.current_platform == "Windows" else "Danenone"
        try:
            ProjectNameFormatter.format_package_folder(
                self.metadata.get("publisher", ""),
                self.metadata.get("app", ""),
                self.metadata.get("version", ""),
                platform_suffix,
            )
        except ValueError as exc:
            self.last_error = f"Metadatos de proyecto no válidos: {exc}"
            self.log(f"[ERROR] {self.last_error}")
            return False
        return True

    def run(self) -> Optional[Path]:
        if not self.output_path_ready:
            self.log(f"[ERROR] {self.last_error}")
            return None
        if not self.parse_details_xml():
            return None
        if not self._validate_metadata_naming():
            return None
        if not self.find_scripts():
            self.log("[WARN] No scripts found")
            return None
        platforms_to_compile = []
        if self.current_platform == "Windows":
            if self.should_compile_for_platform("Windows"):
                platforms_to_compile.append("Windows")
        elif self.current_platform == "Linux":
            if self.should_compile_for_platform("Linux"):
                platforms_to_compile.append("Linux")
        if not platforms_to_compile:
            # Knosthalij sólo se compila en Windows y Danenone sólo en Linux;
            # AlphaCube (multiplataforma) usa el sistema operativo anfitrión.
            self.last_error = tr("build_log.err_marked_platform").format(
                platform_type=self.platform_type, current=self.current_platform
            )
            self.log(f"[ERROR] {self.last_error}")
            return None
        final_iflapp = None
        try:
            self.compile_mexf_artifacts()
            for platform_name in platforms_to_compile:
                self._record_procedure(
                    tr("build_log.proc_compile").format(
                        platform=platform_name,
                        scripts=", ".join(script['name'] for script in self.scripts),
                    )
                )
                if not self.compile_binaries(platform_name):
                    return None
                self._record_procedure(tr("build_log.proc_package_folder").format(platform=platform_name))
                if not self.create_package(platform_name):
                    return None

                # Usar ProjectNameFormatter para formato consistente
                last_package_path = self.output_path / self._package_folder_name(platform_name)

                # Blindaje opcional del árbol de paquete antes de empaquetar.
                if self.hardening_methods:
                    self._record_procedure(
                        tr("build_log.proc_hardening").format(
                            methods=", ".join(self.hardening_methods)
                        )
                    )
                    self.apply_hardening(last_package_path)
                
                iflapp_name = ProjectNameFormatter.format_iflapp_filename(
                    self.metadata['publisher'],
                    self.metadata['app'],
                    self.metadata['version'],
                    self._platform_suffix(platform_name)
                )
                iflapp_path = self.output_path / iflapp_name
                
                self._record_procedure(
                    tr("build_log.proc_compress").format(name=iflapp_name)
                )
                if self.compress_to_iflapp(last_package_path, iflapp_path):
                    final_iflapp = iflapp_path
                    self.log(f"[SUCCESS] Package created: {iflapp_path}")
                    # Verificar el contenedor en el sandbox antes de publicarlo.
                    self._record_procedure(tr("build_log.proc_verify"))
                    self.verify_in_sandbox(iflapp_path)
                    if self.build_dropper:
                        self._record_procedure(tr("build_log.proc_dropper"))
                        self.create_dropper(iflapp_path)
                    # Limpiar la carpeta temporal y el proyecto fuente tras validar el .iflapp.
                    self._record_procedure(tr("build_log.proc_cleanup"))
                    self._cleanup_package_folder(last_package_path, iflapp_path)
                    self.cleanup_processed_project(iflapp_path)
        finally:
            # Limpiar siempre al finalizar, sea éxito o error
            self._cleanup_build_artifacts()
            
        if final_iflapp is not None:
            self._record_procedure(tr("build_log.proc_done"))
            self.log(tr("build_log.procedure_header"))
            for index, step in enumerate(self.procedure, 1):
                self.log(f"  {index}. {step}")
        return final_iflapp

class BuildThread(QThread):
    progress = pyqtSignal(str)
    finished = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(
        self,
        empresa,
        nombre,
        version,
        plataforma,
        parent=None,
        custom_path=None,
        base_dir=None,
        compiler_name=None,
        sandbox=True,
        build_dropper=False,
        hardening=None,
        env_payload=None,
        preflight=True,
    ):
        super().__init__(parent)
        self.setObjectName("pm-build")
        self.empresa = empresa
        self.nombre = nombre
        self.version = version
        self.plataforma = plataforma
        self.custom_path = custom_path
        self.base_dir = base_dir
        self.compiler_name = compiler_name
        self.sandbox = sandbox
        self.build_dropper = build_dropper
        self.hardening = list(hardening) if hardening else []
        self.env_payload = dict(env_payload) if env_payload else {}
        self.preflight = preflight
        self.repo_path = None

    def run(self):
        if self.custom_path:
            repo_path = Path(self.custom_path)
            try:
                exists = repo_path.exists()
            except OSError as exc:
                # Una carpeta inaccesible no debe matar la QThread (PyQt6 aborta
                # el proceso ante una excepción no capturada en ``run``).
                self.error.emit(
                    tr("build_log.err_custom_path").format(path=self.custom_path)
                    + f" ({exc})"
                )
                return
            if not exists:
                self.error.emit(tr("build_log.err_custom_path").format(path=self.custom_path))
                return
        else:
            base_dir = Path(self.base_dir or Path.cwd())
            # El nombre de la carpeta lleva la marca temporal de creación, así que
            # reconstruirlo a mano no coincide con el proyecto real: se localiza
            # leyendo los metadatos de cada candidato.
            repo_path = locate_project(
                base_dir,
                publisher=self.empresa,
                app_id=self.nombre,
                version=self.version,
            )
            if repo_path is None:
                self.error.emit(
                    tr("build_log.err_project_not_found").format(
                        app=f"{self.empresa}.{self.nombre}",
                        base=base_dir,
                        available=describe_available(base_dir),
                    )
                )
                return
        # BlindCube ejecuta las pruebas previas (sintaxis + arranque offscreen)
        # y detiene el empaquetado si el proyecto no arranca.
        self.repo_path = repo_path
        if self.preflight:
            from lib.blindcubeEngine.build_preflight import run_preflight

            self.progress.emit(tr("build.preflight_title"))
            try:
                report = run_preflight(repo_path)
            except OSError as exc:
                self.error.emit(tr("build.preflight_failed").format(detail=str(exc)))
                return
            for check in report.checks:
                state = "OK" if check.ok else "ERROR"
                self.progress.emit(f"[{state}] {check.name}: {check.detail}")
            if not report.ok:
                self.error.emit(
                    tr("build.preflight_failed").format(detail=report.summary())
                )
                return

        # Una QThread no debe morir en silencio: sin este límite, cualquier
        # excepción no prevista dejaba la GUI en «compilando» sin mensaje.
        try:
            if self.env_payload:
                self._persist_env_payload(repo_path)

            compiler = FlangCompiler(
                repo_path,
                Path(self.base_dir or Path.cwd()),
                log_callback=self.handle_compiler_log,
                compiler_name=self.compiler_name,
                sandbox=self.sandbox,
                build_dropper=self.build_dropper,
                hardening=self.hardening,
            )
            result = compiler.run()
        except Exception as exc:  # noqa: BLE001 - se informa al usuario
            self.error.emit(f"Error inesperado durante la compilación: {exc}")
            return
        if result:
            summary = f"Paquete construido con exito: {result.name}"
            if compiler.procedure:
                steps = "\n".join(
                    f"{index}. {step}" for index, step in enumerate(compiler.procedure, 1)
                )
                summary += f"\n\nProcedimiento detrás del .iflapp:\n{steps}"
            self.finished.emit(summary)
        else:
            error_message = compiler.last_error or tr("build_log.fail_generic")
            self.error.emit(error_message)

    def _persist_env_payload(self, repo_path: Path) -> None:
        """Guarda la elección del ``.env`` en ``config/settings.json``.

        El lanzador lee ``environment`` al arrancar; así la inyección viaja con
        el paquete sin recompilar el guion.
        """
        settings_path = Path(repo_path) / "config" / "settings.json"
        try:
            settings_path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            self.progress.emit(f"[WARN] No se pudo guardar la inyección .env: {error}")
            return
        try:
            exists = settings_path.is_file()
        except OSError as error:
            self.progress.emit(f"[WARN] No se pudo guardar la inyección .env: {error}")
            return
        if exists:
            try:
                settings = read_json_tolerant(settings_path)
            except (OSError, ValueError) as error:
                # No se sobrescribe un archivo ilegible: el respaldo anterior
                # ({"environment": …}) borraba el resto de la configuración.
                self.progress.emit(
                    f"[WARN] No se pudo leer config/settings.json: {error}"
                )
                return
        else:
            settings = {}
        if not isinstance(settings, dict):
            settings = {}
        settings["environment"] = self.env_payload
        try:
            settings_path.write_text(
                json.dumps(settings, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            self.progress.emit(
                f"[INFO] Variables de entorno inyectadas ({self.env_payload.get('mode')})"
            )
        except OSError as error:
            self.progress.emit(f"[WARN] No se pudo guardar la inyección .env: {error}")

    def handle_compiler_log(self, msg):
        """Publica el log real del compilador, sin relleno."""
        self.progress.emit(msg)
