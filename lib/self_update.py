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

La vía **portal web** (la otra mitad de Q-041) descarga el archivo del último
commit desde GitHub, lo extrae con ``safe_zip`` y lo aplica por diferencias con
el respaldo reversible de ``update_supervisor``. Sirve para copias sin git. Sólo
se ejecuta cuando el usuario lo pide; nunca aplica ni reinicia sola.

Ninguna de las dos vías envía credenciales: la descarga es un ``GET`` anónimo y
la vía git usa el git del usuario.

Se desactiva con ``PM_SELF_UPDATE=0`` y se salta en modo red «uso medido».
"""

from __future__ import annotations

import hashlib
import io
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

DISABLE_ENV = "PM_SELF_UPDATE"
DEFAULT_TIMEOUT = 120.0
METERED = "metered"

REPO_SLUG = "JesusQuijada34/packagemaker"
ARCHIVE_URL = f"https://api.github.com/repos/{REPO_SLUG}/zipball/{{sha}}"
USER_AGENT = "PackageMaker-self-update"
MAX_ARCHIVE_BYTES = 64 * 1024 * 1024
STAGING_FOLDER = "update-web"
REQUIRED_TREE_FILES = ("packagemaker.py", "details.xml")
REQUIRED_TREE_DIRS = ("lib",)

REASON_BAD_SHA = "bad_sha"
REASON_DOWNLOAD = "download_failed"
REASON_TOO_LARGE = "archive_too_large"
REASON_BAD_ARCHIVE = "bad_archive"
REASON_INCOMPLETE = "incomplete_archive"
REASON_MISMATCH = "archive_mismatch"
REASON_FROZEN = "frozen"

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
        if self.previous and self.current and self.previous != self.current:
            return True
        return bool(self.changes)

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


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False)) or hasattr(sys, "_MEIPASS")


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


# --- Vía portal web (Q-041, descarga del commit) -------------------------


@dataclass(frozen=True)
class Download:
    """Resultado de descargar y extraer el archivo de un commit."""

    ok: bool
    path: str = ""
    reason: str = REASON_OK
    detail: str = ""
    size: int = 0
    digest: str = ""


def staging_dir(root: Optional[os.PathLike] = None, sha: str = "") -> Path:
    """Carpeta de trabajo de la vía web; se borra al aplicar con éxito."""
    return app_root(root) / "data" / STAGING_FOLDER / str(sha or "")[:12]


def _default_archive_opener(url: str, timeout: float) -> bytes:
    request = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"}
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        declared = response.headers.get("Content-Length")
        if declared and declared.isdigit() and int(declared) > MAX_ARCHIVE_BYTES:
            raise ValueError(REASON_TOO_LARGE)
        return response.read(MAX_ARCHIVE_BYTES + 1)


def _fetch_archive(sha: str, opener, timeout: float, max_bytes: int) -> bytes:
    url = ARCHIVE_URL.format(sha=sha)
    fetch = opener or _default_archive_opener
    try:
        payload = fetch(url, timeout)
    except urllib.error.HTTPError as exc:
        raise ValueError(f"HTTP {exc.code}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ValueError(str(getattr(exc, "reason", exc))) from exc
    if isinstance(payload, str):
        payload = payload.encode("utf-8")
    if not isinstance(payload, (bytes, bytearray)):
        raise ValueError("respuesta ilegible del repositorio")
    if len(payload) > max_bytes:
        raise ValueError(REASON_TOO_LARGE)
    return bytes(payload)


def _single_root(folder: Path) -> tuple[Path, str]:
    """GitHub envuelve el archivo en ``<owner>-<repo>-<sha>/``; lo desenvuelve."""
    children = [child for child in folder.iterdir() if child.name != "__MACOSX"]
    if len(children) == 1 and children[0].is_dir():
        return children[0], children[0].name
    return folder, ""


def _wrapper_matches(wrapper: str, sha: str) -> bool:
    """El sufijo del envoltorio de GitHub debe ser el SHA pedido."""
    if not wrapper:
        return True
    tail = wrapper.rsplit("-", 1)[-1].lower()
    if len(tail) < 7 or any(ch not in "0123456789abcdef" for ch in tail):
        return True
    short = sha.lower()
    return short.startswith(tail) or tail.startswith(short)


def _looks_like_app(tree: Path) -> bool:
    if not all((tree / name).is_file() for name in REQUIRED_TREE_FILES):
        return False
    return all((tree / name).is_dir() for name in REQUIRED_TREE_DIRS)


def download_commit_archive(
    sha: str,
    destination: Optional[os.PathLike] = None,
    *,
    opener=None,
    timeout: float = DEFAULT_TIMEOUT,
    max_bytes: int = MAX_ARCHIVE_BYTES,
) -> Download:
    """Descarga el ZIP del commit y lo extrae validando cada entrada.

    La URL se construye con la constante del repositorio y un SHA hexadecimal:
    no se acepta ninguna URL del exterior. El ZIP se valida entero con
    ``safe_zip`` antes de escribir y debe contener la aplicación completa.
    """
    value = str(sha or "").strip()
    if not _SHA_RE.match(value):
        return Download(False, reason=REASON_BAD_SHA, detail=value)

    target = Path(destination) if destination is not None else staging_dir(sha=value)
    raw = target / "raw"
    try:
        if target.exists():
            shutil.rmtree(target)
        raw.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        return Download(False, reason=REASON_DOWNLOAD, detail=str(exc))

    try:
        payload = _fetch_archive(value, opener, timeout, max_bytes)
    except ValueError as exc:
        reason = (
            REASON_TOO_LARGE if str(exc) == REASON_TOO_LARGE else REASON_DOWNLOAD
        )
        return Download(False, reason=reason, detail=str(exc))

    try:
        from lib.safe_zip import safe_extract_zip

        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            safe_extract_zip(archive, raw)
    except (zipfile.BadZipFile, OSError, ValueError) as exc:
        return Download(False, reason=REASON_BAD_ARCHIVE, detail=str(exc))

    tree, wrapper = _single_root(raw)
    if not _wrapper_matches(wrapper, value):
        return Download(False, reason=REASON_MISMATCH, detail=wrapper)
    if not _looks_like_app(tree):
        return Download(False, reason=REASON_INCOMPLETE, detail=str(tree))
    return Download(
        True,
        path=str(tree),
        size=len(payload),
        digest=hashlib.sha256(payload).hexdigest(),
    )


def web_plan(
    root: Optional[os.PathLike] = None,
    *,
    network_mode: object = None,
    enabled: bool = True,
) -> Plan:
    """Describe si la vía web puede aplicarse: sólo mira red y conmutadores.

    Un ejecutable congelado no se toca: el archivo del commit es código fuente
    y reemplazarlo sobre la instalación compilada la dejaría inservible.
    """
    if not enabled or disabled_by_env():
        return Plan(False, REASON_DISABLED)
    if is_frozen():
        return Plan(False, REASON_FROZEN)
    if network_mode is None:
        try:
            from lib.pm_data import get_pm_data

            network_mode = get_pm_data().get_user("network_mode", "unrestricted")
        except Exception:
            network_mode = "unrestricted"
    if str(network_mode or "").strip().lower() == METERED:
        return Plan(False, REASON_METERED)
    # Sin consultar el clon: el estado de git lo necesita sólo la aplicación.
    return Plan(True, REASON_OK)


def apply_from_web(
    sha: str,
    root: Optional[os.PathLike] = None,
    *,
    network_mode: object = None,
    opener=None,
    timeout: float = DEFAULT_TIMEOUT,
    max_bytes: int = MAX_ARCHIVE_BYTES,
) -> Result:
    """Descarga el commit y lo aplica por diferencias, con respaldo reversible.

    No reinicia la aplicación: eso lo decide la ventana con
    ``update_supervisor.spawn_restart()``. Si algo falla, el respaldo deja la
    instalación como estaba.
    """
    current_plan = web_plan(root, network_mode=network_mode)
    if not current_plan.can_apply:
        return Result(False, previous=current_plan.head, detail=current_plan.reason)

    base = app_root(root)
    previous = repo_state(base).head
    downloaded = download_commit_archive(
        sha,
        staging_dir(base, sha),
        opener=opener,
        timeout=timeout,
        max_bytes=max_bytes,
    )
    if not downloaded.ok:
        return Result(False, previous=previous, detail=downloaded.reason)

    from lib import update_supervisor

    applied = update_supervisor.apply_tree(downloaded.path, base)
    if not applied.ok:
        return Result(False, previous=previous, detail=applied.detail)

    value = str(sha or "").strip()
    update_supervisor.write_report(
        base / "data" / update_supervisor.REPORT_FILE,
        applied.changes,
        previous=previous,
        current=value,
        target=str(base),
        extra={"archive_sha256": downloaded.digest, "source": "web"},
    )
    try:
        from lib import patch_watch

        patch_watch.mark_applied(value, patch_watch.state_path(base))
    except Exception:
        pass
    try:
        shutil.rmtree(staging_dir(base, value), ignore_errors=True)
    except OSError:
        pass
    return Result(
        True,
        previous=previous,
        current=value,
        changes=applied.changes,
    )

