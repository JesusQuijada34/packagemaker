# -*- coding: utf-8 -*-
"""Supervisor de reinicio y aplicación por diferencias (R-5b7c2e19)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from lib import update_supervisor


def _write(root: Path, relative: str, text: str) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _git(cwd: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=str(cwd), capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stderr
    return result.stdout.strip()


def test_snapshot_ignores_user_data_and_build_artifacts(tmp_path):
    _write(tmp_path, "app.py", "print('hola')\n")
    _write(tmp_path, "data/pm.data", "usuario\n")
    _write(tmp_path, "__pycache__/app.pyc", "binario\n")
    _write(tmp_path, "build/salida.o", "objeto\n")

    assert set(update_supervisor.snapshot(tmp_path)) == {"app.py"}


def test_diff_snapshots_reports_new_changed_and_deleted():
    before = {"a.py": "1", "b.py": "2", "c.py": "3"}
    after = {"a.py": "1", "b.py": "9", "d.py": "4"}

    changes = update_supervisor.diff_snapshots(before, after)

    assert [(change.path, change.kind) for change in changes] == [
        ("b.py", update_supervisor.KIND_CHANGED),
        ("c.py", update_supervisor.KIND_REMOVED),
        ("d.py", update_supervisor.KIND_ADDED),
    ]


def test_apply_tree_reports_changes_and_preserves_user_data(tmp_path):
    target = tmp_path / "app"
    source = tmp_path / "nueva"
    _write(target, "main.py", "viejo\n")
    _write(target, "obsoleto.py", "se elimina\n")
    _write(target, "data/usuario.db", "datos\n")
    _write(source, "main.py", "nuevo\n")
    _write(source, "nuevo.py", "se añade\n")
    _write(source, "data/usuario.db", "datos del paquete\n")

    result = update_supervisor.apply_tree(source, target)

    assert result.ok is True
    assert result.added == ("nuevo.py",)
    assert result.changed == ("main.py",)
    assert result.removed == ("obsoleto.py",)
    assert result.summary() == "+1 ~1 -1"
    assert (target / "main.py").read_text(encoding="utf-8") == "nuevo\n"
    assert (target / "nuevo.py").is_file()
    assert not (target / "obsoleto.py").exists()
    assert (target / "data/usuario.db").read_text(encoding="utf-8") == "datos\n"

    backup = Path(result.backup_dir)
    assert (backup / "main.py").read_text(encoding="utf-8") == "viejo\n"
    assert (backup / "obsoleto.py").read_text(encoding="utf-8") == "se elimina\n"
    manifest = update_supervisor.read_report(backup / "manifest.json")
    assert {entry["kind"] for entry in manifest["changes"]} == {
        update_supervisor.KIND_ADDED,
        update_supervisor.KIND_CHANGED,
        update_supervisor.KIND_REMOVED,
    }


def test_rollback_restores_the_previous_tree(tmp_path):
    target = tmp_path / "app"
    source = tmp_path / "nueva"
    _write(target, "main.py", "viejo\n")
    _write(target, "obsoleto.py", "se elimina\n")
    _write(target, "data/usuario.db", "datos\n")
    _write(source, "main.py", "nuevo\n")
    _write(source, "nuevo.py", "se añade\n")

    result = update_supervisor.apply_tree(source, target)
    assert result.ok is True

    assert update_supervisor.rollback(result.backup_dir) is True

    assert (target / "main.py").read_text(encoding="utf-8") == "viejo\n"
    assert (target / "obsoleto.py").read_text(encoding="utf-8") == "se elimina\n"
    assert not (target / "nuevo.py").exists()
    assert (target / "data/usuario.db").read_text(encoding="utf-8") == "datos\n"
    manifest = update_supervisor.read_report(
        Path(result.backup_dir) / "manifest.json"
    )
    assert manifest["rolled_back"] is True


def test_rollback_rejects_a_directory_without_manifest(tmp_path):
    assert update_supervisor.rollback(tmp_path) is False


def test_rollback_reads_a_manifest_saved_as_unicode(tmp_path):
    """El manifiesto lo puede guardar el usuario en «Unicode» (UTF-16)."""
    target = tmp_path / "app"
    source = tmp_path / "nueva"
    _write(target, "main.py", "viejo\n")
    _write(source, "main.py", "nuevo\n")
    _write(source, "nuevo.py", "se añade\n")
    result = update_supervisor.apply_tree(source, target)
    assert result.ok is True

    manifest = Path(result.backup_dir) / "manifest.json"
    manifest.write_text(manifest.read_text(encoding="utf-8"), encoding="utf-16")

    assert update_supervisor.rollback(result.backup_dir) is True
    assert (target / "main.py").read_text(encoding="utf-8") == "viejo\n"
    assert not (target / "nuevo.py").exists()


def test_rollback_rejects_a_manifest_whose_changes_is_not_a_list(tmp_path):
    target = tmp_path / "app"
    target.mkdir()
    backup = tmp_path / "backup"
    _write_manifest(backup, target, 5)

    assert update_supervisor.rollback(backup) is False


def test_rollback_ignores_manifest_entries_that_are_not_objects(tmp_path):
    target = tmp_path / "app"
    target.mkdir()
    _write(target, "main.py", "intacto\n")
    backup = tmp_path / "backup"
    _write_manifest(backup, target, ["boom", {"path": "main.py", "kind": "removed"}])

    assert update_supervisor.rollback(backup) is False
    assert (target / "main.py").read_text(encoding="utf-8") == "intacto\n"


def _write_manifest(backup: Path, target: Path, changes) -> None:
    backup.mkdir(parents=True, exist_ok=True)
    (backup / "manifest.json").write_text(
        json.dumps({"target": str(target), "changes": changes}), encoding="utf-8"
    )


def test_rollback_never_touches_files_outside_the_target(tmp_path):
    target = tmp_path / "app"
    target.mkdir()
    victim = tmp_path / "victima.txt"
    victim.write_text("importante\n", encoding="utf-8")
    backup = tmp_path / "backup"
    _write_manifest(
        backup,
        target,
        [{"path": "../victima.txt", "kind": update_supervisor.KIND_ADDED}],
    )

    assert update_supervisor.rollback(backup) is False
    assert victim.read_text(encoding="utf-8") == "importante\n"


def test_rollback_rejects_absolute_paths_in_the_manifest(tmp_path):
    target = tmp_path / "app"
    target.mkdir()
    victim = tmp_path / "victima.txt"
    victim.write_text("importante\n", encoding="utf-8")
    backup = tmp_path / "backup"
    _write_manifest(
        backup,
        target,
        [{"path": str(victim), "kind": update_supervisor.KIND_ADDED}],
    )

    assert update_supervisor.rollback(backup) is False
    assert victim.read_text(encoding="utf-8") == "importante\n"


def test_rollback_does_not_follow_a_symlink_out_of_the_target(tmp_path):
    target = tmp_path / "app"
    target.mkdir()
    outside = tmp_path / "fuera"
    outside.mkdir()
    victim = outside / "victima.txt"
    victim.write_text("importante\n", encoding="utf-8")
    (target / "enlace").symlink_to(outside, target_is_directory=True)
    backup = tmp_path / "backup"
    _write_manifest(
        backup,
        target,
        [{"path": "enlace/victima.txt", "kind": update_supervisor.KIND_ADDED}],
    )

    assert update_supervisor.rollback(backup) is False
    assert victim.read_text(encoding="utf-8") == "importante\n"


def test_apply_tree_without_changes_does_not_create_a_backup(tmp_path):
    target = tmp_path / "app"
    source = tmp_path / "nueva"
    _write(target, "main.py", "igual\n")
    _write(source, "main.py", "igual\n")

    result = update_supervisor.apply_tree(source, target)

    assert result.ok is True
    assert result.total == 0
    assert result.backup_dir == ""
    assert not (target / "data" / update_supervisor.BACKUP_FOLDER).exists()


def test_apply_tree_rejects_a_missing_source(tmp_path):
    result = update_supervisor.apply_tree(tmp_path / "no-existe", tmp_path / "app")
    assert result.ok is False
    assert result.detail == "source_missing"


def test_apply_tree_reports_a_failed_backup_instead_of_raising(tmp_path):
    """Un respaldo imposible no puede escapar como excepción cruda.

    ``data`` ocupado por un archivo (o una instalación de sólo lectura) hacía
    que ``_default_backup_dir`` lanzara ``NotADirectoryError``/``PermissionError``
    desde ``apply_tree``, y el CLI y la ventana mostraban el traceback en vez de
    un resultado con el motivo.
    """
    target = tmp_path / "app"
    source = tmp_path / "nueva"
    _write(target, "main.py", "viejo\n")
    _write(source, "main.py", "nuevo\n")
    (target / "data").write_text("bloqueado\n", encoding="utf-8")

    result = update_supervisor.apply_tree(source, target)

    assert result.ok is False
    assert result.detail.startswith("backup_failed")
    assert result.total == 0
    assert (target / "main.py").read_text(encoding="utf-8") == "viejo\n"
    assert (target / "data").is_file()


@pytest.mark.skipif(
    os.name != "posix" or os.geteuid() == 0,
    reason="los permisos POSIX no aplican en Windows ni como root",
)
def test_apply_tree_reports_an_unwritable_target(tmp_path):
    target = tmp_path / "app"
    source = tmp_path / "nueva"
    _write(target, "main.py", "viejo\n")
    _write(source, "main.py", "nuevo\n")
    os.chmod(target, 0o555)
    try:
        result = update_supervisor.apply_tree(source, target)
    finally:
        os.chmod(target, 0o755)

    assert result.ok is False
    assert result.detail.startswith("backup_failed")
    assert (target / "main.py").read_text(encoding="utf-8") == "viejo\n"


@pytest.mark.skipif(
    os.name != "posix" or os.geteuid() == 0,
    reason="los permisos POSIX no aplican en Windows ni como root",
)
def test_apply_tree_reports_an_unreadable_source_parent(tmp_path):
    """Un origen bajo una carpeta ilegible no escapa como excepción (R-4d8b2e73).

    Desde Python 3.13 ``Path.is_dir()`` propaga ``PermissionError`` cuando la
    carpeta padre no es legible (una ruta de red caída, una carpeta ajena).
    ``apply_tree`` promete devolver ``ApplyResult`` y no lanzar, así que
    ``updater.py --apply-update`` y ``self_update.apply_from_web`` mostraban el
    traceback en vez del motivo.
    """
    locked = tmp_path / "locked"
    source = locked / "nueva"
    target = tmp_path / "app"
    _write(source, "main.py", "nuevo\n")
    _write(target, "main.py", "viejo\n")
    os.chmod(locked, 0)
    try:
        result = update_supervisor.apply_tree(source, target)
    finally:
        os.chmod(locked, 0o755)

    assert result.ok is False
    assert result.detail.startswith("source_unavailable")
    assert (target / "main.py").read_text(encoding="utf-8") == "viejo\n"


def test_apply_tree_reports_an_unreadable_source_file(tmp_path, monkeypatch):
    """Un origen ilegible se informa como cambio, no escapa como excepción."""
    target = tmp_path / "app"
    source = tmp_path / "nueva"
    _write(target, "main.py", "viejo\n")
    _write(source, "main.py", "nuevo\n")
    real_digest = update_supervisor._sha256

    def flaky_digest(path):
        if Path(path).parent == source:
            raise PermissionError("sin permiso")
        return real_digest(path)

    monkeypatch.setattr(update_supervisor, "_sha256", flaky_digest)

    result = update_supervisor.apply_tree(source, target)

    assert result.ok is True
    assert result.changed == ("main.py",)
    assert (target / "main.py").read_text(encoding="utf-8") == "nuevo\n"


def test_a_failed_copy_rolls_back_the_partial_update(tmp_path, monkeypatch):
    target = tmp_path / "app"
    source = tmp_path / "nueva"
    _write(source, "a_ok.py", "nuevo\n")
    _write(source, "z_boom.py", "falla\n")
    real_copy = shutil.copy2

    def flaky_copy(src, dst, *args, **kwargs):
        if str(dst).endswith("z_boom.py"):
            raise OSError("disco lleno")
        return real_copy(src, dst, *args, **kwargs)

    monkeypatch.setattr(update_supervisor.shutil, "copy2", flaky_copy)

    result = update_supervisor.apply_tree(source, target)

    assert result.ok is False
    assert "copy_failed" in result.detail
    assert not (target / "a_ok.py").exists()
    assert not (target / "z_boom.py").exists()


def test_write_and_read_report(tmp_path):
    path = tmp_path / "data" / update_supervisor.REPORT_FILE
    changes = [
        update_supervisor.Change("a.py", update_supervisor.KIND_ADDED),
        update_supervisor.Change("b.py", update_supervisor.KIND_REMOVED),
    ]

    assert update_supervisor.write_report(
        path, changes, previous="a" * 40, current="b" * 40, target="/app"
    )
    report = update_supervisor.read_report(path)

    assert report["previous"] == "a" * 40
    assert report["current"] == "b" * 40
    assert report["target"] == "/app"
    assert report["changes"] == [
        {"path": "a.py", "kind": update_supervisor.KIND_ADDED},
        {"path": "b.py", "kind": update_supervisor.KIND_REMOVED},
    ]


def test_restart_command_source_and_frozen(tmp_path, monkeypatch):
    _write(tmp_path, "packagemaker.py", "print('app')\n")

    command = update_supervisor.restart_command(tmp_path)
    assert command == [sys.executable, str(tmp_path / "packagemaker.py")]

    monkeypatch.setattr(sys, "frozen", True, raising=False)
    assert update_supervisor.restart_command(tmp_path) == [sys.executable]


def test_spawn_restart_uses_the_supervisor_when_waiting_for_a_pid(tmp_path, monkeypatch):
    captured = {}

    class FakeProcess:
        pass

    def fake_popen(command, **kwargs):
        captured["command"] = command
        captured["kwargs"] = kwargs
        return FakeProcess()

    monkeypatch.setattr(update_supervisor.subprocess, "Popen", fake_popen)

    process = update_supervisor.spawn_restart(tmp_path, wait_pid=1234, delay=1.5)

    assert isinstance(process, FakeProcess)
    command = captured["command"]
    assert command[0] == sys.executable
    assert "-m" in command and "lib.update_supervisor" in command
    assert "--wait-pid" in command and "1234" in command
    assert "--launch" in command and str(tmp_path) in command
    assert "--delay" in command and "1.5" in command
    assert captured["kwargs"]["stdin"] == subprocess.DEVNULL
    assert captured["kwargs"]["stdout"] == subprocess.DEVNULL


def test_spawn_restart_without_pid_relaunches_directly(tmp_path, monkeypatch):
    captured = {}

    def fake_popen(command, **kwargs):
        captured["command"] = command
        return object()

    monkeypatch.setattr(update_supervisor.subprocess, "Popen", fake_popen)

    update_supervisor.spawn_restart(tmp_path)

    assert captured["command"] == update_supervisor.restart_command(tmp_path)


def test_supervisor_main_waits_then_launches(tmp_path, monkeypatch):
    calls = {}

    monkeypatch.setattr(
        update_supervisor,
        "wait_for_exit",
        lambda pid, timeout: calls.update(wait=(pid, timeout)) or True,
    )

    def fake_popen(command, **kwargs):
        calls["command"] = command
        return object()

    monkeypatch.setattr(update_supervisor.subprocess, "Popen", fake_popen)

    code = update_supervisor.main(
        ["--wait-pid", "4321", "--launch", str(tmp_path), "--timeout", "9"]
    )

    assert code == 0
    assert calls["wait"] == (4321, 9.0)
    assert calls["command"] == update_supervisor.restart_command(tmp_path)


def test_supervisor_main_gives_up_when_the_pid_does_not_exit(tmp_path, monkeypatch):
    monkeypatch.setattr(update_supervisor, "wait_for_exit", lambda *a, **k: False)
    monkeypatch.setattr(
        update_supervisor.subprocess,
        "Popen",
        lambda *a, **k: (_ for _ in ()).throw(
            AssertionError("no debe relanzar si el proceso sigue vivo")
        ),
    )

    assert update_supervisor.main(["--wait-pid", "4321", "--launch", str(tmp_path)]) == 1


@pytest.mark.skipif(shutil.which("git") is None, reason="git no disponible")
def test_git_changes_reports_the_diff_and_ignores_user_data(tmp_path):
    _git(tmp_path, "init")
    _git(tmp_path, "config", "user.email", "tests@example.com")
    _git(tmp_path, "config", "user.name", "Tests")
    _write(tmp_path, "keep.py", "uno\n")
    _write(tmp_path, "change.py", "viejo\n")
    _write(tmp_path, "remove.py", "fuera\n")
    _write(tmp_path, "data/pm.data", "usuario\n")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-m", "primero")
    first = _git(tmp_path, "rev-parse", "HEAD")

    _write(tmp_path, "change.py", "nuevo\n")
    (tmp_path / "remove.py").unlink()
    _write(tmp_path, "added.py", "nuevo\n")
    _write(tmp_path, "data/pm.data", "datos del usuario cambiados\n")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-m", "segundo")
    second = _git(tmp_path, "rev-parse", "HEAD")

    changes = update_supervisor.git_changes(tmp_path, first, second)

    assert [(change.path, change.kind) for change in changes] == [
        ("added.py", update_supervisor.KIND_ADDED),
        ("change.py", update_supervisor.KIND_CHANGED),
        ("remove.py", update_supervisor.KIND_REMOVED),
    ]


def test_git_changes_rejects_a_bad_sha(tmp_path):
    assert update_supervisor.git_changes(tmp_path, "no-es-sha", "tampoco") == []
