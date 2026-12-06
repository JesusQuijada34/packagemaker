# -*- coding: utf-8 -*-
"""Autoactualización por git (Q-041, vía git) con repositorios reales.

No se simula git: cada caso crea un remoto, un clon limpio y aplica el
fast-forward con el mismo código que ejecuta la ventana. La carpeta ``data`` va
ignorada para que el estado de la vigilancia no ensucie el árbol.
"""

import shutil
import subprocess
from pathlib import Path

import pytest

from lib import patch_watch, self_update, update_supervisor

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="git no disponible")


def _git(cwd, *args):
    result = subprocess.run(
        ["git", *args], cwd=str(cwd), capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stderr
    return result.stdout.strip()


@pytest.fixture()
def clone(tmp_path):
    origin = tmp_path / "origin.git"
    _git(tmp_path, "-c", "init.defaultBranch=main", "init", "--bare", str(origin))

    work = tmp_path / "work"
    work.mkdir()
    _git(work, "init")
    _git(work, "config", "user.email", "tests@example.com")
    _git(work, "config", "user.name", "Tests")
    (work / ".gitignore").write_text("/data\n", encoding="utf-8")
    (work / "app.py").write_text("VERSION = 1\n", encoding="utf-8")
    _git(work, "add", ".")
    _git(work, "commit", "-m", "first")
    _git(work, "branch", "-M", "main")
    _git(work, "remote", "add", "origin", str(origin))
    _git(work, "push", "-u", "origin", "main")

    local = tmp_path / "clone"
    _git(tmp_path, "clone", str(origin), str(local))
    _git(local, "checkout", "-B", "main", "origin/main")
    return work, local


def _publish(work: Path, version: int) -> str:
    (work / "app.py").write_text(f"VERSION = {version}\n", encoding="utf-8")
    _git(work, "commit", "-am", f"version {version}")
    _git(work, "push", "origin", "main")
    return _git(work, "rev-parse", "HEAD")


def _version(local: Path) -> str:
    return (local / "app.py").read_text(encoding="utf-8").strip()


def test_apply_fast_forwards_a_clean_clone(clone):
    work, local = clone
    previous = _git(local, "rev-parse", "HEAD")
    remote = _publish(work, 2)

    result = self_update.apply(local)

    assert result.ok is True
    assert result.previous == previous
    assert result.current == remote
    assert result.changed is True
    assert result.short_current == remote[:7]
    assert _version(local) == "VERSION = 2"


def test_apply_refuses_a_dirty_tree_and_touches_nothing(clone):
    work, local = clone
    remote = _publish(work, 2)
    (local / "app.py").write_text("VERSION = 99\n", encoding="utf-8")

    state = self_update.repo_state(local)
    assert state.reason == self_update.REASON_DIRTY

    result = self_update.apply(local)
    assert result.ok is False
    assert result.detail == self_update.REASON_DIRTY
    assert _version(local) == "VERSION = 99"
    assert _git(local, "rev-parse", "HEAD") != remote


def test_apply_is_skipped_in_metered_mode(clone):
    work, local = clone
    _publish(work, 2)

    pending = self_update.plan(local, network_mode="metered")
    assert pending.can_apply is False
    assert pending.reason == self_update.REASON_METERED

    result = self_update.apply(local, network_mode="metered")
    assert result.ok is False
    assert _version(local) == "VERSION = 1"


def test_env_switch_disables_the_update(clone, monkeypatch):
    work, local = clone
    _publish(work, 2)
    monkeypatch.setenv(self_update.DISABLE_ENV, "0")

    result = self_update.apply(local)
    assert result.ok is False
    assert result.detail == self_update.REASON_DISABLED
    assert _version(local) == "VERSION = 1"


def test_not_a_repo_cannot_be_updated(tmp_path):
    pending = self_update.plan(tmp_path, network_mode="unrestricted")
    assert pending.can_apply is False
    assert pending.reason == self_update.REASON_NOT_REPO


def test_rollback_returns_to_the_previous_commit(clone):
    work, local = clone
    _publish(work, 2)
    result = self_update.apply(local)
    assert result.ok is True
    assert _version(local) == "VERSION = 2"
    _publish(work, 3)
    second = self_update.apply(local)
    assert second.ok is True
    assert _version(local) == "VERSION = 3"

    assert self_update.rollback(second.previous, local) is True
    assert _version(local) == "VERSION = 2"


def test_apply_when_already_current_reports_no_change(clone):
    _, local = clone
    result = self_update.apply(local)
    assert result.ok is True
    assert result.changed is False


def test_rollback_rejects_a_bad_sha(clone):
    _, local = clone
    assert self_update.rollback("no-es-un-sha", local) is False


def test_apply_records_the_git_diff_report(clone):
    work, local = clone
    remote = _publish(work, 2)

    result = self_update.apply(local)

    assert result.ok is True
    assert [(change.path, change.kind) for change in result.changes] == [
        ("app.py", update_supervisor.KIND_CHANGED)
    ]
    report = update_supervisor.read_report(
        local / "data" / update_supervisor.REPORT_FILE
    )
    assert report["previous"] == result.previous
    assert report["current"] == remote
    assert report["changes"] == [{"path": "app.py", "kind": "changed"}]


def test_local_commit_prefers_head_over_an_old_marker(clone, tmp_path):
    _, local = clone
    head = _git(local, "rev-parse", "HEAD")
    state = tmp_path / "patch_state.json"
    patch_watch.mark_applied("f" * 40, state)

    assert patch_watch.local_commit(local, state) == head
