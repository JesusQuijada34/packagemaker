"""El editor no anuncia dependencias resueltas cuando ``pip`` no instaló nada.

``DependencyChecker.run()`` emitía el resultado con éxito fijo: con un ``pip``
que rechaza todos los paquetes el editor escribía ``[DEP] [OK] Instalados 0/2
paquetes`` y ponía la etiqueta «Dependencias OK». Al ejecutar, el guion moría
con ``ModuleNotFoundError`` y no había pista de qué faltaba.

El intérprete se sustituye por un doble porque es el límite con un proceso
externo (``pip``/red) y el fallo que se prueba es la agregación del resultado,
no la instalación real.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from lib import dependency_manager
from lib.dependency_manager import DependencyChecker


class _FakeInterpreter:
    """``subprocess`` de un intérprete con paquetes ya instalados y pip que falla."""

    def __init__(self, installed=(), installable=(), install_returncode=1):
        self.installed = set(installed)
        self.installable = set(installable)
        self.install_returncode = install_returncode
        self.commands = []
        self.TimeoutExpired = subprocess.TimeoutExpired

    def run(self, args, **kwargs):
        self.commands.append(list(args))
        if "-c" in args:
            module = args[args.index("-c") + 1].removeprefix("import ").strip()
            return subprocess.CompletedProcess(args, 0 if module in self.installed else 1)
        package = args[-1]
        if package in self.installable:
            self.installed.add(package)
            return subprocess.CompletedProcess(args, 0, stdout="", stderr="")
        return subprocess.CompletedProcess(
            args, self.install_returncode, stdout="", stderr="no disponible"
        )


def _run_checker(tmp_path: Path, monkeypatch, source: str, interpreter):
    monkeypatch.setattr(dependency_manager, "subprocess", interpreter)
    script = tmp_path / "app.py"
    script.write_text(source, encoding="utf-8")
    outcome = []
    checker = DependencyChecker(str(script), "fake-python", str(tmp_path))
    checker.finished.connect(lambda ok, message: outcome.append((ok, message)))
    checker.run()
    assert len(outcome) == 1
    return outcome[0]


def test_failed_install_is_not_reported_as_success(tmp_path, monkeypatch):
    ok, message = _run_checker(
        tmp_path,
        monkeypatch,
        "import alpha_pkg\nimport beta_pkg\n",
        _FakeInterpreter(installable=()),
    )

    assert ok is False
    assert "0/2" in message
    assert "alpha_pkg" in message and "beta_pkg" in message


def test_partial_install_names_only_the_failed_packages(tmp_path, monkeypatch):
    ok, message = _run_checker(
        tmp_path,
        monkeypatch,
        "import alpha_pkg\nimport beta_pkg\n",
        _FakeInterpreter(installable={"alpha_pkg"}),
    )

    assert ok is False
    assert "1/2" in message
    assert "beta_pkg" in message
    assert "alpha_pkg" not in message


def test_complete_install_is_success(tmp_path, monkeypatch):
    ok, message = _run_checker(
        tmp_path,
        monkeypatch,
        "import alpha_pkg\nimport beta_pkg\n",
        _FakeInterpreter(installable={"alpha_pkg", "beta_pkg"}),
    )

    assert ok is True
    assert "2/2" in message


def test_already_installed_dependencies_are_success(tmp_path, monkeypatch):
    interpreter = _FakeInterpreter(installed={"alpha_pkg", "beta_pkg"})
    ok, message = _run_checker(
        tmp_path,
        monkeypatch,
        "import alpha_pkg\nimport beta_pkg\n",
        interpreter,
    )

    assert ok is True
    assert "Todas las dependencias instaladas" in message
    assert not [command for command in interpreter.commands if "-m" in command]


def test_missing_dependency_install_uses_pip_name(tmp_path, monkeypatch):
    ok, message = _run_checker(
        tmp_path,
        monkeypatch,
        "from PIL import Image\n",
        _FakeInterpreter(installable=()),
    )

    assert ok is False
    assert "Pillow" in message
