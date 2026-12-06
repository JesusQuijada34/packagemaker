# -*- coding: utf-8 -*-
"""Autoactualización de PackageMaker por git (Q-041, vía git).

Segunda etapa de **Q-041** (issue #32): llevar una instalación de código fuente
a su último commit de ``main``. La etapa de aviso vive en
``lib/patch_watch.py``; este módulo sólo *aplica* el cambio cuando el usuario lo
pide de forma explícita.

Sólo actúa sobre un clon de git limpio en la rama ``main``:

* ``git fetch origin main`` y después ``git merge --ff-only FETCH_HEAD``.
* Nunca hace force, rebase ni reescribe el historial.
* Si el árbol tiene cambios locales o la rama es otra, se niega sin tocar nada.
* Si el merge falla, intenta ``merge --abort`` y deja el árbol como estaba.
* Guarda el commit anterior, de modo que ``rollback()`` pueda revertir el
  cambio (``git reset --hard`` sobre un árbol limpio).

La descarga y sustitución de archivos por portal web (la otra vía de Q-041)
queda fuera de esta etapa: exige verificación de integridad y un plan de
reversión propios. Tampoco se envían credenciales: usa el git del usuario.

Se desactiva con ``PM_SELF_UPDATE=0`` y se salta en modo red «uso medido».
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

DISABLE_ENV = "PM_SELF_UPDATE"
DEFAULT_TIMEOUT = 120.0
METERED = "metered"

REASON_OK = "ok"
REASON_DISABLED = "disabled"
REASON_METERED = "metered"
REASON_NO_GIT = "no_git"
REASON_NOT_REPO = "not_a_repo"
REASON_DIRTY = "dirty"
REASON_BRANCH = "branch"
REASON_NO_REMOTE = "no_remote"

_SHA_RE = re.compile(r"^[0-9a-f]{7,40}$")


@dataclass(frozen=True)
class RepoState:
    is_repo: bool = False
    root: str = ""
    branch: str = ""
    head: str = ""
    dirty: bool = False
    reason: str = REASON_NOT_REPO


@dataclass(frozen=True)
class Plan:
    can_apply: bool
    reason: str
    head: str = ""
    branch: str = ""


@dataclass(frozen=True)
class Result:
    ok: bool
    previous: str = ""
    current: str = ""
    detail: str = ""
    changes: tuple = ()

    @property
    def changed(self) -> bool:
        return bool(self.previous and self.current and self.previous != self.current)

    @property
    def short_current(self) -> str:
        return self.current[:7]


def app_root(root: Optional[os.PathLike] = None) -> Path:
    if root is not None:
        return Path(root)
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def disabled_by_env() -> bool:
    return os.environ.get(DISABLE_ENV, "1").strip() == "0"


def _git_env() -> dict:
    env = dict(os.environ)
    # Sin terminal interactiva: si faltan credenciales, git falla en vez de
    # quedarse esperando una contraseña que nadie puede escribir.
    env["GIT_TERMINAL_PROMPT"] = "0"
    return env


def _run(args, cwd: Path, timeout: float = DEFAULT_TIMEOUT):
    try:
        completed = subprocess.run(
            args,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
            env=_git_env(),
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return 127, "", str(exc)
    return completed.returncode, (completed.stdout or "").strip(), (
        completed.stderr or ""
    ).strip()


def repo_state(root: Optional[os.PathLike] = None) -> RepoState:
    """Estado del clon; ``reason`` dice si se puede actualizar."""
    base = app_root(root)
    if shutil.which("git") is None:
        return RepoState(root=str(base), reason=REASON_NO_GIT)
    if not (base / ".git").exists():
        return RepoState(root=str(base), reason=REASON_NOT_REPO)
    code, _, _ = _run(["git", "rev-parse", "--is-inside-work-tree"], base)
    if code != 0:
        return RepoState(root=str(base), reason=REASON_NOT_REPO)

    _, branch, _ = _run(["git", "rev-parse", "--abbrev-ref", "HEAD"], base)
    _, head, _ = _run(["git", "rev-parse", "HEAD"], base)
    _, status, _ = _run(["git", "status", "--porcelain"], base)
    dirty = bool(status)
    _, remotes, _ = _run(["git", "remote"], base)

    if not remotes:
        reason = REASON_NO_REMOTE
    elif branch != "main":
        reason = REASON_BRANCH
    elif dirty:
        reason = REASON_DIRTY
    else:
        reason = REASON_OK
    return RepoState(
        is_repo=True,
        root=str(base),
        branch=branch,
        head=head,
        dirty=dirty,
        reason=reason,
    )


def plan(
    root: Optional[os.PathLike] = None,
    *,
    network_mode: object = None,
    enabled: bool = True,
) -> Plan:
    """Describe si la actualización por git puede aplicarse ahora mismo."""
    if not enabled or disabled_by_env():
        return Plan(False, REASON_DISABLED)
    if network_mode is None:
        try:
            from lib.pm_data import get_pm_data

            network_mode = get_pm_data().get_user("network_mode", "unrestricted")
        except Exception:
            network_mode = "unrestricted"
    if str(network_mode or "").strip().lower() == METERED:
        return Plan(False, REASON_METERED)
    state = repo_state(root)
    return Plan(
        can_apply=state.is_repo and state.reason == REASON_OK,
        reason=state.reason,
        head=state.head,
        branch=state.branch,
    )


def apply(
    root: Optional[os.PathLike] = None,
    *,
    network_mode: object = None,
    timeout: float = DEFAULT_TIMEOUT,
) -> Result:
    """Trae ``origin/main`` y avanza por fast-forward. Nunca reescribe historia."""
    current_plan = plan(root, network_mode=network_mode)
    if not current_plan.can_apply:
        return Result(False, previous=current_plan.head, detail=current_plan.reason)

    base = app_root(root)
    previous = current_plan.head

    code, out, err = _run(["git", "fetch", "--quiet", "origin", "main"], base, timeout)
    if code != 0:
        return Result(False, previous=previous, detail=err or out or f"git fetch ({code})")

    code, out, err = _run(["git", "merge", "--ff-only", "FETCH_HEAD"], base, timeout)
    if code != 0:
        _run(["git", "merge", "--abort"], base, 15.0)
        return Result(
            False, previous=previous, detail=err or out or f"git merge ({code})"
        )

    _, head, _ = _run(["git", "rev-parse", "HEAD"], base)
    if not _SHA_RE.match(head or ""):
        return Result(False, previous=previous, detail="commit_unknown")

    try:
        from lib import patch_watch

        patch_watch.mark_applied(head, patch_watch.state_path(base))
    except Exception:
        pass

    changes = ()
    try:
        from lib import update_supervisor

        changes = tuple(update_supervisor.git_changes(base, previous, head))
        update_supervisor.write_report(
            base / "data" / update_supervisor.REPORT_FILE,
            changes,
            previous=previous,
            current=head,
            target=str(base),
        )
    except Exception:
        changes = ()
    return Result(True, previous=previous, current=head, changes=changes)


def rollback(
    sha: str, root: Optional[os.PathLike] = None, *, timeout: float = DEFAULT_TIMEOUT
) -> bool:
    """Vuelve al commit indicado si el árbol está limpio. Uso manual."""
    value = str(sha or "").strip()
    if not _SHA_RE.match(value):
        return False
    state = repo_state(root)
    if not state.is_repo or state.dirty:
        return False
    code, _, _ = _run(["git", "reset", "--hard", value], app_root(root), timeout)
    return code == 0
