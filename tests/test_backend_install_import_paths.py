# -*- coding: utf-8 -*-
"""Un backend instalado por ``pip`` debe quedar importable en la misma sesión.

Cuando ``pip`` instala en la carpeta del usuario (``site-packages`` del sistema
no escribible), el intérprete no la tiene en ``sys.path`` porque no existía al
arrancar. El build abortaba con «instalado pero no importable» y sólo el
siguiente arranque encontraba el backend (R-2c6f1a84).

Las pruebas ejecutan el código real en un subproceso con un ``HOME`` propio y
un paquete local, así que no necesitan red ni tocan los paquetes del usuario.
"""
import base64
import hashlib
import os
import subprocess
import sys
import textwrap
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _pip_available() -> bool:
    result = subprocess.run(
        [sys.executable, "-m", "pip", "--version"],
        capture_output=True,
        text=True,
        timeout=120,
    )
    return result.returncode == 0


def _module_importable_in_fresh_home(name: str, home: Path) -> bool:
    """¿El módulo se importa con una carpeta de usuario vacía?

    Es lo que verá el subproceso de la prueba: lo que viva sólo en la carpeta
    del usuario del intérprete de pruebas no cuenta.
    """
    home.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        [sys.executable, "-c", f"import {name}"],
        capture_output=True,
        text=True,
        timeout=120,
        env=_isolated_env(home),
    )
    return result.returncode == 0


pytestmark = pytest.mark.skipif(
    not _pip_available(), reason="pip no está disponible en este intérprete"
)


def _build_wheel(directory: Path, name: str, files: dict, version: str = "1.0") -> Path:
    """Rueda mínima instalable sin red: módulos + ``dist-info``."""
    dist = f"{name.replace('-', '_')}-{version}.dist-info"
    payload = dict(files)
    payload[f"{dist}/METADATA"] = (
        f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n"
    )
    payload[f"{dist}/WHEEL"] = (
        "Wheel-Version: 1.0\nGenerator: PackageMaker tests\n"
        "Root-Is-Purelib: true\nTag: py3-none-any\n"
    )
    record = []
    for path, content in payload.items():
        data = content.encode("utf-8")
        digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest())
        record.append(f"{path},sha256={digest.rstrip(b'=').decode()},{len(data)}")
    record.append(f"{dist}/RECORD,,")
    payload[f"{dist}/RECORD"] = "\n".join(record) + "\n"

    wheel = directory / f"{name.replace('-', '_')}-{version}-py3-none-any.whl"
    with zipfile.ZipFile(wheel, "w") as archive:
        for path, content in payload.items():
            archive.writestr(path, content)
    return wheel


def _isolated_env(home: Path) -> dict:
    """Entorno con la carpeta de usuario y pip aislados en *home*."""
    env = dict(os.environ)
    for variable in ("PIP_TARGET", "PIP_FIND_LINKS", "PYTHONNOUSERSITE",
                     "PIP_REQUIRE_VIRTUALENV", "PIP_INDEX_URL"):
        env.pop(variable, None)
    env.update(
        {
            "HOME": str(home),
            "USERPROFILE": str(home),
            "APPDATA": str(home),
            "XDG_DATA_HOME": str(home / "share"),
            "PYTHONPATH": str(ROOT),
            "PIP_USER": "1",
            "PIP_NO_INDEX": "1",
            "PIP_DISABLE_PIP_VERSION_CHECK": "1",
        }
    )
    return env


def _run(script: str, home: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, *args, "-c", textwrap.dedent(script)],
        capture_output=True,
        text=True,
        timeout=300,
        cwd=str(ROOT),
        env=_isolated_env(home),
    )


def test_user_site_created_after_startup_becomes_importable(tmp_path):
    """La carpeta del usuario creada durante la sesión debe entrar en sys.path."""
    script = """
        import pathlib, site, sys
        target = pathlib.Path(site.getusersitepackages())
        assert not target.exists(), target
        assert str(target) not in sys.path, sys.path
        target.mkdir(parents=True)
        (target / "pm_late_backend.py").write_text("VALUE = 42\\n", encoding="utf-8")
        try:
            import pm_late_backend
        except ImportError:
            pass
        else:
            raise SystemExit("la carpeta del usuario no debería ser importable aún")
        from lib.import_paths import refresh_after_pip_install
        added = refresh_after_pip_install()
        import pm_late_backend
        print("ADDED", [str(path) for path in added])
        print("VALUE", pm_late_backend.VALUE)
    """
    result = _run(script, tmp_path)
    assert result.returncode == 0, result.stderr
    assert "VALUE 42" in result.stdout
    assert str(tmp_path) in result.stdout


def test_disabled_user_site_is_not_added(tmp_path):
    """Con ``-s`` el usuario desactivó su carpeta de paquetes: no se reabre."""
    script = """
        import pathlib, site, sys
        target = pathlib.Path(site.getusersitepackages())
        target.mkdir(parents=True)
        (target / "pm_late_backend.py").write_text("VALUE = 42\\n", encoding="utf-8")
        from lib.import_paths import refresh_after_pip_install
        print("ADDED", refresh_after_pip_install())
        try:
            import pm_late_backend
        except ImportError:
            print("NOT IMPORTABLE")
        else:
            raise SystemExit("no se debe reabrir una carpeta desactivada")
    """
    result = _run(script, tmp_path, "-s")
    assert result.returncode == 0, result.stderr
    assert "ADDED []" in result.stdout
    assert "NOT IMPORTABLE" in result.stdout


def test_ensure_backend_imports_what_pip_just_installed(tmp_path):
    """``ensure_backend`` instala en la carpeta del usuario y la usa al momento."""
    wheels = tmp_path / "wheels"
    wheels.mkdir()
    wheel = _build_wheel(
        wheels, "pm-fake-backend-mod", {"pm_fake_backend_mod.py": "VALUE = 42\n"}
    )
    script = f"""
        import sys
        sys.path.insert(0, {str(ROOT)!r})
        from lib.blindcubeEngine import compilers

        class FakeBackend(compilers.CompilerBackend):
            name = "pmfake"
            display_name = "Backend de prueba"
            pip_packages = ({str(wheel)!r},)

            def module_name(self):
                return "pm_fake_backend_mod"

        compilers._BACKENDS["pmfake"] = FakeBackend
        messages = []
        ok = compilers.ensure_backend("pmfake", messages.append)
        print("RESULT", ok)
        print("LOG", " | ".join(messages))
        import pm_fake_backend_mod
        print("VALUE", pm_fake_backend_mod.VALUE)
    """
    result = _run(script, tmp_path)
    assert result.returncode == 0, result.stderr
    assert "RESULT True" in result.stdout, result.stdout
    assert "VALUE 42" in result.stdout


def test_ensure_pyinstaller_imports_what_pip_just_installed(tmp_path):
    """El backend embebido de PyInstaller se importa tras instalarlo."""
    if _module_importable_in_fresh_home("PyInstaller", tmp_path / "probe"):
        pytest.skip("PyInstaller ya está instalado en este intérprete")
    wheels = tmp_path / "wheels"
    wheels.mkdir()
    _build_wheel(
        wheels,
        "pyinstaller",
        {
            "PyInstaller/__init__.py": '__version__ = "6.0.0"\n',
            "PyInstaller/__main__.py": "raise SystemExit(0)\n",
        },
        version="6.0.0",
    )
    script = """
        from lib.flatcubeEngine import pyinstaller_embedded as pe
        messages = []
        ok = pe.ensure_pyinstaller(messages.append)
        print("RESULT", ok, pe.pyi_version)
        print("LOG", " | ".join(messages))
    """
    env_home = tmp_path
    env = _isolated_env(env_home)
    env["PIP_FIND_LINKS"] = str(wheels)
    result = subprocess.run(
        [sys.executable, "-c", textwrap.dedent(script)],
        capture_output=True,
        text=True,
        timeout=300,
        cwd=str(ROOT),
        env=env,
    )
    assert result.returncode == 0, result.stderr
    assert "RESULT True 6.0.0" in result.stdout, result.stdout


def test_ensure_nuitka_imports_what_pip_just_installed(tmp_path):
    """El backend embebido de Nuitka se importa tras instalarlo."""
    if _module_importable_in_fresh_home("nuitka", tmp_path / "probe"):
        pytest.skip("Nuitka ya está instalado en este intérprete")
    wheels = tmp_path / "wheels"
    wheels.mkdir()
    _build_wheel(
        wheels,
        "nuitka",
        {
            "nuitka/__init__.py": "",
            "nuitka/Version.py": 'def getNuitkaVersion():\n    return "4.0.0"\n',
        },
        version="4.0.0",
    )
    _build_wheel(wheels, "ordered-set", {"ordered_set.py": ""}, version="4.1.0")
    _build_wheel(wheels, "zstandard", {"zstandard.py": ""}, version="0.23.0")
    script = """
        from lib.blindcubeEngine import nuitka_embedded as ne
        messages = []
        ok = ne.ensure_nuitka(messages.append)
        print("RESULT", ok, ne.nuitka_version)
        print("LOG", " | ".join(messages))
    """
    env = _isolated_env(tmp_path)
    env["PIP_FIND_LINKS"] = str(wheels)
    result = subprocess.run(
        [sys.executable, "-c", textwrap.dedent(script)],
        capture_output=True,
        text=True,
        timeout=300,
        cwd=str(ROOT),
        env=env,
    )
    assert result.returncode == 0, result.stderr
    assert "RESULT True 4.0.0" in result.stdout, result.stdout
