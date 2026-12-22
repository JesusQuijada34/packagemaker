"""
Gestor de dependencias automático para pmCodeEditor.
Detecta imports, genera requirements.txt, instala librerías faltantes.
"""

import ast
import re
import subprocess
import sys
from pathlib import Path
from typing import Callable, Iterable, List, Optional, Set, Tuple

from lib.file_ops import write_text_atomic

try:
    from PyQt6.QtCore import QThread, pyqtSignal
    PYQT6_AVAILABLE = True
except ImportError:
    PYQT6_AVAILABLE = False
    class QThread: pass
    class pyqtSignal:
        def __init__(self, *args): pass
        def connect(self, func): pass
        def emit(self, *args): pass

IMPORT_TO_PIP = {
    "PIL": "Pillow",
    "cv2": "opencv-python",
    "sklearn": "scikit-learn",
    "yaml": "PyYAML",
    "dotenv": "python-dotenv",
    "bs4": "beautifulsoup4",
    "dateutil": "python-dateutil",
    "OpenSSL": "pyOpenSSL",
    "gi": "PyGObject",
}

STDLIB_MODULES = {
    "sys", "os", "re", "json", "csv", "time", "datetime", "math", "random",
    "collections", "itertools", "functools", "typing", "pathlib", "tempfile",
    "subprocess", "threading", "multiprocessing", "socket", "ssl", "hashlib",
    "base64", "codecs", "io", "struct", "xml", "html", "urllib", "http",
    "argparse", "logging", "unittest", "doctest", "pickle", "shelve", "sqlite3",
    "zlib", "gzip", "zipfile", "tarfile", "shutil", "glob", "fnmatch", "locale",
    "string", "pprint", "copy", "weakref", "abc", "enum", "dataclasses",
    "contextlib", "ast", "tokenize", "traceback", "warnings", "inspect",
    "importlib", "pkgutil", "platform", "errno", "stat", "queue", "heapq",
    "bisect", "array", "secrets", "uuid", "configparser", "getpass", "textwrap",
}

# ``sys.stdlib_module_names`` (3.10+) es la autoridad; la lista anterior solo
# cubre intérpretes antiguos. Sin esto, imports como ``hmac``, ``asyncio``,
# ``email`` o ``tomllib`` se trataban como dependencias de PyPI y se intentaban
# instalar (y se escribían en requirements.txt).
_STDLIB_MODULES = frozenset(STDLIB_MODULES) | frozenset(
    getattr(sys, "stdlib_module_names", ())
)

IDE_BUNDLED_MODULES = {
    "PyQt6", "PyQt5", "PyQt", "PySide6", "PySide2", "PySide",
    "leviathan_ui", "leviathan",
}


def is_ide_bundled_module(module_name: str, exclude_pyqt: bool = True) -> bool:
    if not exclude_pyqt:
        return module_name in {"leviathan_ui", "leviathan"}
    if module_name in IDE_BUNDLED_MODULES:
        return True
    if module_name.startswith("PyQt6") or module_name.startswith("PyQt5"):
        return True
    if module_name.startswith("PyQt") or module_name.startswith("PySide"):
        return True
    if module_name.startswith("leviathan_ui"):
        return True
    return False


def is_local_module(module_name: str, project_dirs: List[Path]) -> bool:
    for directory in project_dirs:
        if not directory.is_dir():
            continue
        if (directory / f"{module_name}.py").is_file():
            return True
        if (directory / module_name / "__init__.py").is_file():
            return True
    return False


def collect_project_search_dirs(script_path: Optional[str]) -> List[Path]:
    if not script_path:
        return []
    script = Path(script_path).resolve()
    dirs = [script.parent]
    root = script.parent
    for _ in range(4):
        dirs.append(root)
        for sub in ("app", "lib", "src"):
            candidate = root / sub
            if candidate.is_dir():
                dirs.append(candidate)
        if root.parent == root:
            break
        root = root.parent
    unique: List[Path] = []
    seen = set()
    for d in dirs:
        key = str(d)
        if key not in seen:
            seen.add(key)
            unique.append(d)
    return unique


def detect_imports_from_source(
    content: str,
    script_path: Optional[str] = None,
    exclude_pyqt: bool = True,
    exclude_local: bool = True,
) -> Set[str]:
    """Módulos de terceros que importa *content*.

    El análisis sintáctico con ``ast`` evita dos fallos del escaneo por líneas:
    ``import os, requests`` sólo veía ``os`` (la dependencia real no se
    instalaba) y un ``import pandas`` dentro de un docstring o de un comentario
    contaba como import real (el editor lo escribía en ``requirements.txt`` e
    intentaba instalarlo). Un fuente que aún no compila cae al escaneo por
    líneas para no perder lo que sí se puede leer.
    """
    project_dirs = collect_project_search_dirs(script_path) if exclude_local else []
    found: Set[str] = set()
    for module in _import_modules(content):
        if not module or module in _STDLIB_MODULES:
            continue
        if exclude_pyqt and is_ide_bundled_module(module, exclude_pyqt=True):
            continue
        if exclude_local and is_local_module(module, project_dirs):
            continue
        found.add(module)
    return found


def _import_modules(content: str) -> Set[str]:
    """Módulos de nivel superior importados; usa ``ast`` y cae a líneas."""
    try:
        tree = ast.parse(str(content or ""))
    except (SyntaxError, ValueError):
        return _import_modules_by_line(content)
    modules: Set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            modules.add(node.module.split(".")[0])
    return modules


_IMPORT_LINE = re.compile(r"^\s*import\s+(.+)$", re.MULTILINE)
_FROM_LINE = re.compile(r"^\s*from\s+([\w.]+)\s+import\b", re.MULTILINE)
_MODULE_TOKEN = re.compile(r"[A-Za-z_][\w.]*")


def _import_modules_by_line(content: str) -> Set[str]:
    """Respaldo para fuentes incompletas: módulos de las líneas ``import``."""
    modules: Set[str] = set()
    for match in _IMPORT_LINE.finditer(str(content or "")):
        for token in match.group(1).split(","):
            name = _MODULE_TOKEN.match(token.strip())
            if name:
                modules.add(name.group(0).split(".")[0])
    for match in _FROM_LINE.finditer(str(content or "")):
        modules.add(match.group(1).split(".")[0])
    return modules


def pip_package_name(import_name: str) -> str:
    return IMPORT_TO_PIP.get(import_name, import_name)


_REQUIREMENT_LINE = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)")


def requirement_name(line: str) -> str:
    """Nombre del paquete declarado en una línea de ``requirements.txt``.

    Devuelve ``""`` para líneas vacías, comentarios y opciones (``-r``,
    ``--index-url``). ``requests[security]==2.31`` y ``requests>=2`` cuentan
    como ``requests``, que es lo que importa para no duplicar la dependencia.
    """
    stripped = str(line or "").strip()
    if not stripped or stripped.startswith(("#", "-")):
        return ""
    match = _REQUIREMENT_LINE.match(stripped)
    return match.group(1).lower() if match else ""


def merge_requirements(existing: str, packages: Iterable[str]) -> str:
    """Añade a *existing* sólo los paquetes que aún no estén declarados.

    Antes, ``_write_requirements_txt()`` reemplazaba el archivo completo por la
    lista generada: abrir un script en el editor podía borrar los pines de
    versión, los comentarios y las dependencias escritas a mano. La comparación
    es por nombre de paquete, así que ``requests==2.31.0`` ya cubre
    ``requests`` y no se añade una segunda línea.
    """
    original = str(existing or "")
    seen = {requirement_name(line) for line in original.splitlines()}
    seen.discard("")
    missing: List[str] = []
    for package in sorted(
        {str(item).strip() for item in packages if str(item).strip()}
    ):
        name = requirement_name(package)
        if not name or name in seen:
            continue
        seen.add(name)
        missing.append(package)
    if not missing:
        return original
    if not original.strip():
        return "# Generado automáticamente por pmCodeEditor\n" + "\n".join(missing) + "\n"
    separator = "" if original.endswith(("\n", "\r")) else "\n"
    return original + separator + "\n".join(missing) + "\n"


class DependencyChecker(QThread):
    progress = pyqtSignal(str, int)
    status = pyqtSignal(str)
    finished = pyqtSignal(bool, str)
    package_installed = pyqtSignal(str, bool)

    def __init__(
        self,
        script_path: str,
        python_path: Optional[str] = None,
        project_dir: Optional[str] = None,
        exclude_pyqt: bool = True,
        exclude_local: bool = True,
    ):
        super().__init__()
        self.setObjectName("pm-dependency-checker")
        self.script_path = script_path
        self.python_path = python_path or sys.executable
        self.project_dir = Path(project_dir or Path(script_path).parent)
        self.exclude_pyqt = exclude_pyqt
        self.exclude_local = exclude_local
        self.detected_imports: Set[str] = set()
        self.missing_packages: Set[str] = set()
        self.installed_packages: Set[str] = set()

    def run(self):
        try:
            self.status.emit("Analizando imports del script...")
            self.progress.emit("Analizando código", 10)
            self._detect_imports()

            if not self.detected_imports:
                self.finished.emit(True, "No se detectaron dependencias externas")
                return

            self._write_requirements_txt()
            self.status.emit(f"Detectados {len(self.detected_imports)} imports")
            self.progress.emit("Verificando dependencias", 30)
            self._check_installed_packages()

            if not self.missing_packages:
                self.finished.emit(
                    True,
                    f"Todas las dependencias instaladas ({len(self.detected_imports)} paquetes)",
                )
                return

            self.status.emit(f"Instalando {len(self.missing_packages)} paquetes...")
            self.progress.emit("Instalando dependencias", 50)
            self._install_missing_packages()
            self.progress.emit("Completado", 100)
            self.finished.emit(*self._install_outcome())
        except Exception as e:
            self.finished.emit(False, str(e))

    def _install_outcome(self) -> Tuple[bool, str]:
        """Resultado del tramo de instalación: ``(éxito, mensaje)``.

        El editor marcaba las dependencias como resueltas aunque ``pip`` no
        hubiera instalado nada: el mensaje decía «Instalados 0/1 paquetes» pero
        llegaba con éxito y la barra anunciaba «Dependencias OK». Al ejecutar,
        el guion moría con ``ModuleNotFoundError`` y el usuario no sabía por
        qué. El éxito exige que no quede ningún paquete sin instalar, y el
        mensaje nombra los que fallaron.
        """
        total = len(self.missing_packages)
        installed = len(self.installed_packages)
        failed = sorted(
            pip_package_name(name)
            for name in self.missing_packages - self.installed_packages
        )
        if failed:
            return (
                False,
                f"Instalados {installed}/{total} paquetes; fallaron: "
                + ", ".join(failed),
            )
        return True, f"Instalados {installed}/{total} paquetes"

    def _detect_imports(self):
        from lib.blindcubeEngine.source_io import SourceEncodingError, read_python_source

        try:
            content, _ = read_python_source(self.script_path)
        except SourceEncodingError:
            # Fuente no decodificable con su declaración: se escanea como texto
            # en UTF-8 tolerante para no perder imports legibles.
            content = Path(self.script_path).read_bytes().decode("utf-8", errors="replace")
        self.detected_imports = detect_imports_from_source(
            content,
            script_path=self.script_path,
            exclude_pyqt=self.exclude_pyqt,
            exclude_local=self.exclude_local,
        )

    def _write_requirements_txt(self):
        req_path = self.project_dir / "requirements.txt"
        packages = sorted(pip_package_name(m) for m in self.detected_imports)
        if not packages:
            return
        try:
            if req_path.exists():
                try:
                    existing = req_path.read_text(encoding="utf-8")
                except UnicodeDecodeError:
                    # Un archivo antiguo en otra codificación se conserva con
                    # reemplazos y se reescribe en UTF-8: reemplazarlo entero
                    # borraba las dependencias y los pines del usuario.
                    existing = req_path.read_text(encoding="utf-8", errors="replace")
            else:
                existing = ""
        except OSError:
            # Sin poder leer lo que había no se toca.
            self.status.emit(f"No se pudo leer {req_path.name}; no se modifica")
            return
        merged = merge_requirements(existing, packages)
        if merged == existing:
            return
        try:
            write_text_atomic(req_path, merged, mode=0o666)
        except OSError as error:
            self.status.emit(f"No se pudo actualizar {req_path.name}: {error}")
            return
        self.status.emit(f"Actualizado {req_path.name}")

    def _is_installed(self, import_name: str) -> bool:
        try:
            result = subprocess.run(
                [self.python_path, "-c", f"import {import_name}"],
                capture_output=True,
                timeout=30,
            )
            return result.returncode == 0
        except (subprocess.TimeoutExpired, OSError):
            return False

    def _check_installed_packages(self):
        for package in sorted(self.detected_imports):
            if self._is_installed(package):
                self.progress.emit(f"OK {package}", 35)
            else:
                self.missing_packages.add(package)
                self.status.emit(f"Falta: {package}")

    def _install_missing_packages(self):
        total = len(self.missing_packages)
        for i, package in enumerate(sorted(self.missing_packages)):
            pip_name = pip_package_name(package)
            self.status.emit(f"Instalando {pip_name} ({i + 1}/{total})...")
            self.package_installed.emit(package, False)
            try:
                result = subprocess.run(
                    [self.python_path, "-m", "pip", "install", pip_name],
                    capture_output=True,
                    text=True,
                    timeout=180,
                )
                if result.returncode == 0:
                    self.installed_packages.add(package)
                    self.package_installed.emit(package, True)
                    self.status.emit(f"{pip_name} instalado")
                else:
                    err = (result.stderr or result.stdout or "")[:200]
                    self.status.emit(f"Error {pip_name}: {err}")
            except subprocess.TimeoutExpired:
                self.status.emit(f"Timeout instalando {pip_name}")
            except OSError as e:
                self.status.emit(f"Error: {e}")
            progress = 50 + int((i + 1) * 50 / total)
            self.progress.emit(f"{i + 1}/{total}", progress)


class DependencyManager:
    def __init__(self, parent=None):
        self.parent = parent
        self.checker: Optional[DependencyChecker] = None
        self.exclude_pyqt = True
        self.exclude_local = True

    def check_and_install(
        self,
        script_path: str,
        python_path: Optional[str] = None,
        callback: Optional[Callable[[bool, str], None]] = None,
    ) -> DependencyChecker:
        project_dir = str(Path(script_path).parent)
        self.checker = DependencyChecker(
            script_path,
            python_path,
            project_dir,
            exclude_pyqt=self.exclude_pyqt,
            exclude_local=self.exclude_local,
        )
        self.checker.progress.connect(self._on_progress)
        self.checker.status.connect(self._on_status)
        self.checker.package_installed.connect(self._on_package_installed)
        self.checker.finished.connect(lambda ok, msg: self._on_finished(ok, msg, callback))
        self.checker.start()
        return self.checker

    def _on_progress(self, message: str, percent: int):
        if self.parent and hasattr(self.parent, "status_bar"):
            self.parent.status_bar.showMessage(f"📦 {message}")
        if self.parent and hasattr(self.parent, "progress_bar"):
            self.parent.progress_bar.setVisible(True)
            self.parent.progress_bar.setValue(percent)

    def _on_status(self, message: str):
        if self.parent and hasattr(self.parent, "console_panel"):
            self.parent.console_panel.append_output(f"[DEP] {message}")

    def _on_package_installed(self, package: str, success: bool):
        if self.parent and hasattr(self.parent, "console_panel"):
            mark = "OK" if success else "ERR"
            self.parent.console_panel.append_output(f"[DEP] [{mark}] {package}")

    def _on_finished(self, success: bool, message: str, callback: Optional[Callable]):
        if self.parent:
            if hasattr(self.parent, "deps_label"):
                self.parent.deps_label.setText(f"Deps: {'OK' if success else 'Error'}")
            if hasattr(self.parent, "progress_bar"):
                self.parent.progress_bar.setVisible(False)
            if hasattr(self.parent, "status_bar"):
                prefix = "✅" if success else "❌"
                self.parent.status_bar.showMessage(f"{prefix} {message}", 8000)
        if callback:
            callback(success, message)


_dependency_manager: Optional[DependencyManager] = None


def get_dependency_manager(parent=None) -> DependencyManager:
    global _dependency_manager
    if _dependency_manager is None:
        _dependency_manager = DependencyManager(parent)
    elif parent is not None:
        _dependency_manager.parent = parent
    return _dependency_manager
