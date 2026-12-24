# -*- coding: utf-8 -*-
"""Entorno de compilación aislado por proyecto (Q-019).

Cada proyecto compila dentro de su propio entorno virtual, creado con el
intérprete del sistema en ``<proyecto>/build/pm-sandbox/<backend>/venv``. El
entorno instala las dependencias del proyecto y las del backend, comprueba que
el backend se importa dentro del entorno y ejecuta el compilador como
subproceso; así la compilación no comparte los módulos del proceso de
PackageMaker. El binario se copia después fuera del entorno.

El modo de red **uso medido** (``metered``) desactiva el aislamiento y compila
con el backend embebido: no descarga nada, pero exige el Python del sistema.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from lib.requirement_lines import (
    decode_requirements_bytes,
    has_requirement_options,
    requirement_lines,
    requirement_name,
)

NETWORK_UNRESTRICTED = "unrestricted"
NETWORK_METERED = "metered"
NETWORK_MODES = (NETWORK_UNRESTRICTED, NETWORK_METERED)

# Interruptor de emergencia para pruebas y entornos sin red.
DISABLE_ENV = "PM_BUILD_ISOLATION"

SANDBOX_DIRNAME = "pm-sandbox"
SANDBOX_PARENT = "build"

_ISOLATABLE_BACKENDS = ("nuitka", "pyinstaller")
_BACKEND_MODULES = {"nuitka": "nuitka", "pyinstaller": "PyInstaller"}
_DISPLAY_NAMES = {
    "nuitka": "Nuitka (C/C++ nativo, entorno aislado)",
    "pyinstaller": "PyInstaller (entorno aislado)",
}
_REQUIREMENT_FILES = ("requirements.txt", "lib/requirements.txt")
_MARKER = "installed.json"

_VENV_TIMEOUT = 900
_PIP_TIMEOUT = 1800
_COMPILE_TIMEOUT = 3600
_CHECK_TIMEOUT = 120


def resolve_network_mode(value: object) -> str:
    """Normaliza el modo de red; cualquier valor raro cae en ``unrestricted``."""
    text = str(value or "").strip().lower()
    if text in {"metered", "medido", "uso medido", "measured", "ahorro", "low"}:
        return NETWORK_METERED
    return NETWORK_UNRESTRICTED


def isolation_enabled(network_mode: object = NETWORK_UNRESTRICTED, env=None) -> bool:
    """Indica si se puede compilar en un entorno aislado."""
    environment = os.environ if env is None else env
    flag = str(environment.get(DISABLE_ENV, "")).strip().lower()
    if flag in {"0", "false", "no", "off"}:
        return False
    # Un ejecutable congelado no puede crear un venv con ``sys.executable``.
    if getattr(sys, "frozen", False):
        return False
    return resolve_network_mode(network_mode) == NETWORK_UNRESTRICTED


def network_mode_from_preferences() -> str:
    """Modo de red guardado en Configuración (por defecto, sin restricción)."""
    try:
        from lib.pm_data import get_pm_data

        return resolve_network_mode(get_pm_data().get_user("network_mode", NETWORK_UNRESTRICTED))
    except Exception:
        return NETWORK_UNRESTRICTED


def _requirements_path(project_path: Path) -> Optional[Path]:
    """Archivo de dependencias del proyecto, o ``None`` si no declara ninguno."""
    root = Path(project_path)
    for relative in _REQUIREMENT_FILES:
        candidate = root / relative
        if candidate.is_file():
            return candidate
    return None


def project_requirements(project_path: Path) -> Tuple[str, ...]:
    """Dependencias declaradas por el proyecto, listas para ``pip install``.

    Las líneas se limpian con las reglas de ``pip``: se quitan los comentarios
    en línea y las rutas de ``-r``/``-e``/``--find-links`` se resuelven contra
    la carpeta del propio archivo. Sin eso, un ``PyQt6==6.7  # ventana`` llegaba
    como requisito inválido y el entorno aislado se descartaba. La codificación
    se deduce del propio archivo (BOM y UTF-16 sin BOM): leerlo como UTF-8 dejaba
    el build sin las dependencias de un ``requirements.txt`` del Bloc de notas.

    Las opciones propias de un requisito (``--hash``) se descartan porque no
    existen en la línea de órdenes de ``pip install``; :func:`project_requirements_file`
    señala el archivo que hay que entregar con ``-r`` para conservarlas.
    """
    candidate = _requirements_path(project_path)
    if candidate is None:
        return ()
    try:
        data = candidate.read_bytes()
    except OSError:
        return ()
    return tuple(
        requirement_lines(
            decode_requirements_bytes(data),
            base_dir=candidate.parent,
            allow_options=True,
        )
    )


def project_requirements_file(project_path: Path) -> Optional[Path]:
    """Archivo de dependencias que hay que pasar a ``pip`` con ``-r``.

    Un ``requirements.txt`` con opciones por requisito (``--hash``, que genera
    ``pip-compile --generate-hashes``) no se puede aplanar: ``pip install`` no
    admite ``--hash`` en la línea de órdenes y rechazaba la línea entera con
    ``Invalid requirement``, así que el build perdía el entorno aislado. Con el
    archivo, ``pip`` aplica sus propias reglas y verifica las huellas.
    """
    candidate = _requirements_path(project_path)
    if candidate is None:
        return None
    try:
        text = decode_requirements_bytes(candidate.read_bytes())
    except OSError:
        return None
    return candidate if has_requirement_options(text) else None


_NETWORK_FAILURE_MARKERS = (
    "errno 11001",
    "errno 101",
    "getaddrinfo",
    "name resolution",
    "temporary failure",
    "network is unreachable",
    "connection refused",
    "connection reset",
    "newconnectionerror",
    "max retries exceeded",
    "urlopen error",
    "proxyerror",
    "sslerror",
    "could not find a version",
)


def is_network_failure(detail: object) -> bool:
    """Distingue un fallo de red de un fallo real de dependencias.

    Cuando no hay internet, ``pip`` falla con ``[Errno 11001]`` o similares.
    Ese caso no es un aviso: se corta, se informa como error y se sigue con el
    backend embebido y las dependencias locales (issue #132).
    """
    text = str(detail or "").lower()
    return any(marker in text for marker in _NETWORK_FAILURE_MARKERS)


#: Marcadores que demuestran que no hay conexión. Son más estrictos que los de
#: ``is_network_failure``: «Could not find a version» también aparece cuando el
#: paquete no existe con internet disponible y no debe cambiar la preferencia.
_OFFLINE_MARKERS = (
    "errno 11001",
    "errno 101",
    "getaddrinfo",
    "name resolution",
    "network is unreachable",
    "no route to host",
    "urlopen error",
    "connection refused",
    "sin conexión",
    "sin conexion",
)


def is_offline_failure(detail: object) -> bool:
    """Indica si el fallo prueba que el equipo no tiene conexión a internet."""
    text = str(detail or "").lower()
    return any(marker in text for marker in _OFFLINE_MARKERS)


def switch_to_metered_mode() -> bool:
    """Pasa la preferencia de red a «uso medido» tras quedarse sin conexión.

    El reporte del issue #132 pide que, al no haber internet, el build corte la
    descarga y cambie al modo de uso medido para usar las dependencias locales.
    Guardarlo evita que cada compilación vuelva a esperar el fallo de ``pip``.
    Devuelve si la preferencia cambió; se revierte en Configuración → Red.
    """
    try:
        from lib.pm_data import get_pm_data

        store = get_pm_data()
        current = store.get_user("network_mode", NETWORK_UNRESTRICTED)
        if resolve_network_mode(current) == NETWORK_METERED:
            return False
        store.set_user("network_mode", NETWORK_METERED)
        return bool(store.save())
    except Exception:
        return False


@dataclass(frozen=True)
class SandboxPlan:
    """Descripción inspeccionable del entorno aislado de un proyecto."""

    project_path: Path
    root: Path
    venv_dir: Path
    interpreter: Path
    backend: str
    requirements: Tuple[str, ...]
    network_mode: str
    base_python: str
    # Sólo cuando el archivo lleva opciones por requisito (``--hash``): ``pip``
    # las aplica al leerlo y no existen en la línea de órdenes.
    requirements_file: Optional[Path] = None

    def as_dict(self) -> Dict[str, object]:
        return {
            "project": str(self.project_path),
            "root": str(self.root),
            "venv": str(self.venv_dir),
            "interpreter": str(self.interpreter),
            "backend": self.backend,
            "requirements": list(self.requirements),
            "requirements_file": (
                str(self.requirements_file) if self.requirements_file else None
            ),
            "network": self.network_mode,
        }


def plan_sandbox(
    project_path: Path,
    *,
    backend: str = "nuitka",
    network_mode: object = NETWORK_UNRESTRICTED,
    base_python: Optional[str] = None,
) -> SandboxPlan:
    """Plan del entorno aislado; ``build/pm-sandbox`` ya queda fuera del paquete."""
    root_project = Path(project_path).resolve()
    root = root_project / SANDBOX_PARENT / SANDBOX_DIRNAME / (backend or "nuitka")
    venv_dir = root / "venv"
    interpreter = venv_dir / ("Scripts/python.exe" if sys.platform.startswith("win") else "bin/python")
    return SandboxPlan(
        project_path=root_project,
        root=root,
        venv_dir=venv_dir,
        interpreter=interpreter,
        backend=(backend or "nuitka").strip().lower(),
        requirements=project_requirements(root_project),
        network_mode=resolve_network_mode(network_mode),
        base_python=base_python or sys.executable,
        requirements_file=project_requirements_file(root_project),
    )


class BuildSandbox:
    """Entorno virtual del proyecto y compilación por subproceso."""

    def __init__(
        self,
        plan: SandboxPlan,
        *,
        log: Optional[Callable[[str], None]] = None,
        runner: Optional[Callable[..., object]] = None,
    ):
        self.plan = plan
        self.last_error = ""
        self.network_error = False
        # ``True`` sólo si el fallo prueba que no hay conexión; es lo único que
        # autoriza a guardar «uso medido» en las preferencias.
        self.offline_error = False
        self._log = log or (lambda _message: None)
        self._runner = runner or subprocess.run
        self._prepared = False

    # -- preparación ------------------------------------------------------ #
    def _backend_packages(self) -> List[str]:
        from lib.blindcubeEngine.compilers import get_backend

        try:
            return list(get_backend(self.plan.backend).pip_packages)
        except Exception:
            return []

    def _install_steps(self) -> List[List[str]]:
        """Órdenes de ``pip install`` del entorno, en el orden en que se lanzan.

        Un archivo con ``--hash`` activa el modo de huellas obligatorias de
        ``pip``, que exige que **todos** los requisitos lleven versión fijada:
        los paquetes del backend viajan en una orden aparte para no romperlo.
        """
        requirements_file = self.plan.requirements_file
        backend_packages = self._backend_packages()
        if requirements_file is not None:
            steps = [["-r", str(requirements_file)]]
            if backend_packages:
                steps.append(backend_packages)
            return steps
        combined = list(self.plan.requirements)
        for package in backend_packages:
            if package not in combined:
                combined.append(package)
        return [combined] if combined else []

    def _install_arguments(self) -> List[str]:
        """Argumentos de todas las órdenes, aplanados (marcador e inspección)."""
        return [argument for step in self._install_steps() for argument in step]

    def _run(self, argv: Sequence[str], *, timeout: int) -> Tuple[bool, str]:
        try:
            proc = self._runner(list(argv), capture_output=True, text=True, timeout=timeout)
        except (OSError, subprocess.SubprocessError, ValueError) as exc:
            return False, f"{type(exc).__name__}: {exc}"
        output = f"{getattr(proc, 'stdout', '') or ''}{getattr(proc, 'stderr', '') or ''}".strip()
        if getattr(proc, "returncode", 1) != 0:
            return False, output[-1500:] or f"código {proc.returncode}"
        return True, output

    def _marker_path(self) -> Path:
        return self.plan.root / _MARKER

    def _installed_packages(self) -> List[str]:
        try:
            data = json.loads(self._marker_path().read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []
        packages = data.get("packages") if isinstance(data, dict) else None
        return [str(item) for item in packages] if isinstance(packages, list) else []

    def _requirements_digest(self) -> str:
        """Huella del archivo que se entrega con ``-r``.

        Sin ella, el marcador sólo ve la ruta y un cambio en el archivo no
        reinstalaría nada: el entorno se quedaría con las dependencias viejas.
        """
        path = self.plan.requirements_file
        if path is None:
            return ""
        try:
            return hashlib.sha256(Path(path).read_bytes()).hexdigest()
        except OSError:
            return ""

    def _installed_digest(self) -> str:
        try:
            data = json.loads(self._marker_path().read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return ""
        digest = data.get("requirements_digest") if isinstance(data, dict) else None
        return str(digest) if isinstance(digest, str) else ""

    def _write_marker(self, packages: Sequence[str]) -> None:
        try:
            self._marker_path().write_text(
                json.dumps(
                    {
                        "packages": list(packages),
                        "requirements_digest": self._requirements_digest(),
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
        except OSError:
            pass

    def prepare(self) -> bool:
        """Crea el venv, instala dependencias y comprueba el backend."""
        self.last_error = ""
        try:
            self.plan.root.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            self.last_error = f"no se pudo crear el entorno aislado: {exc}"
            return False

        if not self.plan.interpreter.is_file():
            self._log(f"[INFO] Creando entorno aislado en {self.plan.venv_dir}...")
            ok, detail = self._run(
                [self.plan.base_python, "-m", "venv", str(self.plan.venv_dir)],
                timeout=_VENV_TIMEOUT,
            )
            if not ok:
                self.last_error = f"no se pudo crear el venv: {detail}"
                return False
            # El marcador vive junto al venv, no dentro: al recrear el entorno
            # describe paquetes que ya no están y el pip install se saltaba.
            self._write_marker(())

        steps = self._install_steps()
        packages = self._install_arguments()
        stale = self._installed_packages() != packages or (
            self._requirements_digest() != self._installed_digest()
        )
        if steps and stale:
            self._log(f"[INFO] Instalando dependencias en el entorno aislado ({len(packages)})...")
            for step in steps:
                ok, detail = self._run(
                    [
                        str(self.plan.interpreter),
                        "-m",
                        "pip",
                        "install",
                        "--disable-pip-version-check",
                        *step,
                    ],
                    timeout=_PIP_TIMEOUT,
                )
                if ok:
                    continue
                self.network_error = is_network_failure(detail)
                # Un fallo de red no demuestra que el equipo esté sin conexión:
                # «Could not find a version» también aparece con internet y un
                # paquete mal escrito. Sólo el segundo caso puede cambiar la
                # preferencia de red, y el mensaje no debe anunciar lo primero.
                self.offline_error = self.network_error and is_offline_failure(detail)
                if self.offline_error:
                    self.last_error = (
                        "sin conexión a internet para instalar las "
                        f"dependencias: {detail}"
                    )
                else:
                    self.last_error = f"pip install falló: {detail}"
                return False
            self._write_marker(packages)

        module = _BACKEND_MODULES.get(self.plan.backend, self.plan.backend)
        ok, detail = self._run(
            [str(self.plan.interpreter), "-c", f"import {module}"],
            timeout=_CHECK_TIMEOUT,
        )
        if not ok:
            self.last_error = f"{module} no se importa en el entorno aislado: {detail}"
            return False
        self._prepared = True
        return True

    # -- compilación ------------------------------------------------------ #
    def _venv_has_pyqt6(self) -> bool:
        return any(
            requirement_name(requirement) in {"pyqt6", "pyqt6-qt6"}
            for requirement in self.plan.requirements
        )

    def _nuitka_arguments(self, **kwargs) -> List[str]:
        from lib.blindcubeEngine.nuitka_embedded import EmbeddedNuitka

        accepted = {
            key: kwargs[key]
            for key in (
                "script_path",
                "output_name",
                "output_dir",
                "icon_path",
                "windowed",
                "onefile",
                "add_data",
                "hidden_imports",
                "excludes",
            )
            if key in kwargs
        }
        args = EmbeddedNuitka().build_arguments(**accepted)
        if self._venv_has_pyqt6():
            return args
        # ``build_arguments`` decide el plugin por el entorno del proceso; el
        # venv puede no tener PyQt6 y Nuitka abortaría al pedirle el plugin.
        return [
            arg
            for arg in args
            if not arg.startswith("--enable-plugin=pyqt6")
            and not arg.startswith("--include-qt-plugins")
        ]

    def _pyinstaller_arguments(self, *, build_dir: Path, **kwargs) -> List[str]:
        add_data = kwargs.get("add_data") or []
        hidden_imports = kwargs.get("hidden_imports") or []
        excludes = set(kwargs.get("excludes") or ())
        excludes.update({"matplotlib", "numpy", "scipy", "pandas", "sklearn", "tf", "keras"})
        args = [
            "--onefile" if kwargs.get("onefile", True) else "--onedir",
            "--name",
            str(kwargs["output_name"]),
            "--distpath",
            os.path.abspath(str(kwargs["output_dir"])),
            "--workpath",
            str(build_dir / "work"),
            "--specpath",
            str(build_dir / "spec"),
            "--noconfirm",
            "--windowed" if kwargs.get("windowed", True) else "--console",
        ]
        icon_path = kwargs.get("icon_path")
        if icon_path and os.path.isfile(str(icon_path)):
            args.extend(["--icon", os.path.abspath(str(icon_path))])
        for source, destination in add_data:
            args.extend(["--add-data", f"{os.path.abspath(str(source))}{os.pathsep}{destination}"])
        for module in hidden_imports:
            args.extend(["--hidden-import", str(module)])
        for module in sorted(excludes):
            args.extend(["--exclude-module", str(module)])
        args.append(os.path.abspath(str(kwargs["script_path"])))
        return args

    def _artifact(self, output_dir: Path, output_name: str) -> Optional[Path]:
        for candidate in (
            output_dir / output_name,
            output_dir / f"{output_name}.exe",
            output_dir / f"{output_name}.bin",
        ):
            if candidate.is_file():
                return candidate
        return None

    def compile(self, **kwargs) -> Optional[str]:
        """Compila el guion dentro del entorno aislado y devuelve el binario."""
        if not self._prepared and not self.prepare():
            return None
        script_path = Path(str(kwargs["script_path"])).resolve()
        if not script_path.is_file():
            self.last_error = f"Script no encontrado: {script_path}"
            return None
        output_dir = Path(str(kwargs["output_dir"])).resolve()
        build_dir = Path(str(kwargs.get("build_dir") or self.plan.root / "build"))
        try:
            output_dir.mkdir(parents=True, exist_ok=True)
            build_dir.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            self.last_error = f"no se pudo preparar la salida: {exc}"
            return None

        options = dict(kwargs)
        options.pop("build_dir", None)
        options["script_path"] = str(script_path)
        options["output_dir"] = str(output_dir)
        module = _BACKEND_MODULES.get(self.plan.backend, self.plan.backend)
        if self.plan.backend == "pyinstaller":
            args = self._pyinstaller_arguments(build_dir=build_dir, **options)
        else:
            args = self._nuitka_arguments(**options)

        self._log(f"[INFO] Compilando en el entorno aislado ({self.plan.backend})...")
        ok, detail = self._run([str(self.plan.interpreter), "-m", module, *args], timeout=_COMPILE_TIMEOUT)
        if not ok:
            hint = ""
            if self.plan.backend == "nuitka" and "patchelf" in detail:
                hint = (
                    " (Nuitka --onefile en Linux necesita patchelf: "
                    "'sudo apt install patchelf' y repetir el build)"
                )
            self.last_error = f"{self.plan.backend} falló en el entorno aislado: {detail}{hint}"
            return None
        artifact = self._artifact(output_dir, str(kwargs["output_name"]))
        if artifact is None:
            self.last_error = f"{self.plan.backend} no generó el binario esperado en {output_dir}"
            return None
        return str(artifact)

    def purge(self) -> None:
        """Elimina el entorno aislado del proyecto."""
        from lib.file_ops import remove_tree

        remove_tree(self.plan.root)


class IsolatedBackend:
    """Backend envuelto que compila dentro del entorno aislado del proyecto.

    Si el entorno no se puede preparar o la compilación falla, delega en el
    backend embebido para que el build no se quede sin salida.
    """

    def __init__(
        self,
        inner,
        *,
        project_path: Path,
        network_mode: object = NETWORK_UNRESTRICTED,
        log_callback: Optional[Callable[[str], None]] = None,
        sandbox_factory: Optional[Callable[[SandboxPlan], BuildSandbox]] = None,
        switch_mode: Optional[Callable[[], bool]] = None,
    ):
        self.inner = inner
        self.name = inner.name
        self.display_name = _DISPLAY_NAMES.get(inner.name, inner.display_name)
        self.pip_packages = tuple(getattr(inner, "pip_packages", ()))
        self.embedded = False
        self._project_path = Path(project_path)
        self._network_mode = resolve_network_mode(network_mode)
        self._log = log_callback or (lambda _message: None)
        self._sandbox_factory = sandbox_factory or (lambda plan: BuildSandbox(plan, log=log_callback))
        self._switch_mode = switch_mode or switch_to_metered_mode
        self._sandbox: Optional[BuildSandbox] = None
        self._sandbox_failed = False
        self._last_error = ""

    @property
    def last_error(self) -> str:
        return self._last_error or getattr(self.inner, "last_error", "")

    @last_error.setter
    def last_error(self, value: str) -> None:
        self._last_error = value

    def is_available(self) -> bool:
        return self.inner.is_available()

    def version(self) -> str:
        return self.inner.version()

    def _open_sandbox(self) -> Optional[BuildSandbox]:
        if self._sandbox is not None:
            return self._sandbox
        if self._sandbox_failed:
            return None
        plan = plan_sandbox(
            self._project_path,
            backend=self.name,
            network_mode=self._network_mode,
        )
        sandbox = self._sandbox_factory(plan)
        if not sandbox.prepare():
            self._sandbox_failed = True
            if getattr(sandbox, "network_error", False):
                offline = getattr(sandbox, "offline_error", None)
                if offline is None:
                    offline = is_offline_failure(sandbox.last_error)
                switched = offline and self._switch_mode()
                if offline:
                    self._log(
                        f"[ERROR] {sandbox.last_error}. Se corta la instalación "
                        "remota y se compila con el backend embebido y las "
                        "dependencias locales (modo de red de uso medido)."
                        + (
                            " La preferencia de red queda en «uso medido» para no "
                            "reintentar la descarga; puedes volver a «sin "
                            "restricción» en Configuración → Red."
                            if switched
                            else ""
                        )
                    )
                else:
                    self._log(
                        f"[WARN] {sandbox.last_error}. Se compila con el backend "
                        "embebido y las dependencias locales; la preferencia de "
                        "red no cambia."
                    )
            else:
                self._log(
                    f"[WARN] Entorno aislado no disponible ({sandbox.last_error}); "
                    "se compila con el backend embebido."
                )
            return None
        self._sandbox = sandbox
        return sandbox

    def compile(self, **kwargs) -> Optional[str]:
        sandbox = self._open_sandbox()
        if sandbox is not None:
            result = sandbox.compile(**kwargs)
            if result:
                return result
            self._log(
                f"[WARN] La compilación aislada falló ({sandbox.last_error}); "
                "se reintenta con el backend embebido."
            )
        return self.inner.compile(**kwargs)

    def cleanup(self) -> None:
        self.inner.cleanup()


def wrap_backend(
    backend,
    project_path: Path,
    *,
    network_mode: object = None,
    log_callback: Optional[Callable[[str], None]] = None,
    sandbox_factory: Optional[Callable[[SandboxPlan], BuildSandbox]] = None,
    switch_mode: Optional[Callable[[], bool]] = None,
):
    """Envuelve el backend con el entorno aislado cuando el modo de red lo permite."""
    name = getattr(backend, "name", "")
    if name not in _ISOLATABLE_BACKENDS:
        return backend
    mode = network_mode_from_preferences() if network_mode is None else resolve_network_mode(network_mode)
    if not isolation_enabled(mode):
        if log_callback:
            log_callback(
                "[INFO] Modo de red de uso medido: se compila con el backend embebido "
                f"({name}). Necesita el Python del sistema instalado; sin conexión, "
                "instala el backend con pip y repite el build."
            )
        return backend
    return IsolatedBackend(
        backend,
        project_path=project_path,
        network_mode=mode,
        log_callback=log_callback,
        sandbox_factory=sandbox_factory,
        switch_mode=switch_mode,
    )


__all__ = [
    "BuildSandbox",
    "DISABLE_ENV",
    "IsolatedBackend",
    "NETWORK_METERED",
    "NETWORK_MODES",
    "NETWORK_UNRESTRICTED",
    "SandboxPlan",
    "is_network_failure",
    "is_offline_failure",
    "isolation_enabled",
    "network_mode_from_preferences",
    "plan_sandbox",
    "project_requirements",
    "project_requirements_file",
    "resolve_network_mode",
    "switch_to_metered_mode",
    "wrap_backend",
]
