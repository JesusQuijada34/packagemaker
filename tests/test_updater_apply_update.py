# -*- coding: utf-8 -*-
"""Aplicación de actualizaciones por diferencias y reversión (R-5b7c2e19)."""

from __future__ import annotations

import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TIMEOUT = 60


def _write(root: Path, relative: str, text: str) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(ROOT / "updater.py"), *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=TIMEOUT,
    )


def test_cli_applies_a_tree_by_differences_and_preserves_data(tmp_path):
    target = tmp_path / "app"
    source = tmp_path / "nueva"
    _write(target, "main.py", "viejo\n")
    _write(target, "obsoleto.py", "fuera\n")
    _write(target, "data/usuario.db", "datos\n")
    _write(source, "main.py", "nuevo\n")
    _write(source, "nuevo.py", "añadido\n")

    result = _run("--apply-update", str(source), "--target", str(target))

    assert result.returncode == 0, result.stdout + result.stderr
    assert "OK: +1 ~1 -1" in result.stdout
    assert (target / "main.py").read_text(encoding="utf-8") == "nuevo\n"
    assert (target / "nuevo.py").is_file()
    assert not (target / "obsoleto.py").exists()
    assert (target / "data/usuario.db").read_text(encoding="utf-8") == "datos\n"
    assert (target / "data" / "update_report.json").is_file()


def test_cli_refuses_to_wipe_an_installed_app_with_a_foreign_tree(tmp_path):
    """Una carpeta que no es un paquete no puede vaciar la app instalada."""
    target = tmp_path / "app"
    source = tmp_path / "nueva"
    _write(target, "details.xml", "<app><app>Demo</app></app>\n")
    _write(target, "autorun", "#!/bin/sh\n")
    _write(target, "main.py", "viejo\n")
    _write(target, "data/usuario.db", "datos\n")
    source.mkdir()

    result = _run("--apply-update", str(source), "--target", str(target))

    assert result.returncode == 1, result.stdout + result.stderr
    assert "ERROR:" in result.stdout
    assert (target / "main.py").read_text(encoding="utf-8") == "viejo\n"
    assert (target / "details.xml").is_file()
    assert (target / "autorun").is_file()
    assert not (target / "data" / "update-backup").exists()
    assert not (target / "data" / "update_report.json").exists()


def test_cli_reports_a_failed_backup_without_a_traceback(tmp_path):
    """Con el respaldo imposible, el CLI informa y no imprime el traceback."""
    target = tmp_path / "app"
    source = tmp_path / "nueva"
    _write(target, "main.py", "viejo\n")
    _write(source, "main.py", "nuevo\n")
    (target / "data").write_text("bloqueado\n", encoding="utf-8")

    result = _run("--apply-update", str(source), "--target", str(target))

    assert result.returncode == 1, result.stdout + result.stderr
    assert "ERROR: backup_failed" in result.stdout
    assert "Traceback" not in result.stdout + result.stderr
    assert (target / "main.py").read_text(encoding="utf-8") == "viejo\n"


def test_cli_applies_a_package_tree_over_an_installed_app(tmp_path):
    target = tmp_path / "app"
    source = tmp_path / "nueva"
    _write(target, "details.xml", "<app><app>Demo</app></app>\n")
    _write(target, "main.py", "viejo\n")
    _write(target, "obsoleto.py", "fuera\n")
    _write(source, "details.xml", "<app><app>Demo</app></app>\n")
    _write(source, "main.py", "nuevo\n")

    result = _run("--apply-update", str(source), "--target", str(target))

    assert result.returncode == 0, result.stdout + result.stderr
    assert "OK: +0 ~1 -1" in result.stdout
    assert (target / "main.py").read_text(encoding="utf-8") == "nuevo\n"
    assert not (target / "obsoleto.py").exists()


def test_cli_rolls_back_a_previous_update(tmp_path):
    target = tmp_path / "app"
    source = tmp_path / "nueva"
    _write(target, "main.py", "viejo\n")
    _write(source, "main.py", "nuevo\n")
    _write(source, "nuevo.py", "añadido\n")

    applied = _run("--apply-update", str(source), "--target", str(target))
    assert applied.returncode == 0, applied.stdout + applied.stderr
    backups = list((target / "data" / "update-backup").iterdir())
    assert len(backups) == 1

    rolled = _run("--rollback", str(backups[0]), "--target", str(target))

    assert rolled.returncode == 0, rolled.stdout + rolled.stderr
    assert "OK:" in rolled.stdout
    assert (target / "main.py").read_text(encoding="utf-8") == "viejo\n"
    assert not (target / "nuevo.py").exists()


def test_installer_worker_applies_differences_instead_of_overwriting(
    tmp_path, monkeypatch
):
    from lib.coreUpdater import workers

    target = tmp_path / "app"
    _write(target, "main.py", "viejo\n")
    _write(target, "obsoleto.py", "fuera\n")
    _write(target, "data/usuario.db", "datos\n")

    package = tmp_path / "update.zip"
    with zipfile.ZipFile(package, "w") as archive:
        archive.writestr("main.py", "nuevo\n")
        archive.writestr("nuevo.py", "añadido\n")
    payload = package.read_bytes()

    class FakeResponse:
        headers = {"content-length": str(len(payload))}

        def iter_content(self, size):
            yield payload

        def raise_for_status(self):
            pass

        def close(self):
            pass

    class FakeRequests:
        @staticmethod
        def get(url, stream=True, timeout=None):
            return FakeResponse()

    monkeypatch.chdir(target)
    monkeypatch.setattr(workers, "requests", FakeRequests)
    monkeypatch.setattr(workers.KillerLogic, "kill_target", lambda app: None)

    worker = workers.InstallerWorker(
        "https://example.invalid/demo.zip", {"app": "Demo"}, target=str(target)
    )
    assert worker.run() is True

    assert (target / "main.py").read_text(encoding="utf-8") == "nuevo\n"
    assert (target / "nuevo.py").is_file()
    assert not (target / "obsoleto.py").exists()
    assert (target / "data/usuario.db").read_text(encoding="utf-8") == "datos\n"
    assert (target / "data" / "update_report.json").is_file()


def test_iflapp_worker_applies_differences_instead_of_overwriting(tmp_path):
    from lib.coreUpdater.workers import IFLAPPInstallerWorker

    target = tmp_path / "app"
    _write(target, "main.py", "viejo\n")
    _write(target, "obsoleto.py", "fuera\n")
    _write(target, "data/usuario.db", "datos\n")

    package = tmp_path / "update.zip"
    with zipfile.ZipFile(package, "w") as archive:
        archive.writestr("main.py", "nuevo\n")
        archive.writestr("nuevo.py", "añadido\n")
        archive.writestr("details.xml", "<app><app>Demo</app></app>")

    worker = IFLAPPInstallerWorker(str(package), str(target))
    assert worker.run() is True

    assert (target / "main.py").read_text(encoding="utf-8") == "nuevo\n"
    assert (target / "nuevo.py").is_file()
    assert not (target / "obsoleto.py").exists()
    assert (target / "data/usuario.db").read_text(encoding="utf-8") == "datos\n"
    assert (target / "data" / "update_report.json").is_file()
