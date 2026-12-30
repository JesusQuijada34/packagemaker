# -*- coding: utf-8 -*-
"""Supervisor de reinicio y aplicación por diferencias (R-5b7c2e19).

Tercera etapa de **Q-041** (issue #32) y punto 3 del reporte #83: al terminar
una actualización, comparar la versión nueva con la instalada (archivos nuevos,
cambiados y eliminados), aplicarla respetando la estructura del paquete y
conservar los datos del usuario. Después, un proceso supervisor espera a que la
aplicación actual termine y la vuelve a arrancar.

Reglas de seguridad:

* ``data/`` nunca se sobrescribe ni se elimina: son los datos del usuario.
* Los artefactos de compilación y cachés (``build/``, ``__pycache__``, ``.git``,
  ``node_modules``...) tampoco se tocan.
* Todo archivo cambiado o eliminado se copia antes a una carpeta de respaldo con
  un manifiesto JSON, de modo que ``rollback()`` pueda dejar la instalación como
  estaba.
* Nunca se ejecuta ``git reset``, ``git rebase`` ni ``git push``. El diff de git
  sólo se lee para informar.
* El reinicio se desactiva con ``PM_UPDATE_RESTART=0`` (lo usa la suite).

El módulo se puede ejecutar como supervisor::

    python -m lib.update_supervisor --wait-pid 1234 --launch /ruta/app
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Optional, Sequence

from lib.file_ops import read_json_tolerant

KIND_ADDED = "added"
KIND_CHANGED = "changed"
KIND_REMOVED = "removed"

PRESERVED_TOP_LEVEL = ("data",)
EXCLUDED_PARTS = frozenset(
    {
        ".git",
        ".hg",
        ".svn",
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        ".tox",
        ".venv",
        "venv",
        "node_modules",
        "build",
        "dist",
        "update_temp_extracted",
    }
)
EXCLUDED_SUFFIXES = (".pyc", ".pyo")

DISABLE_ENV = "PM_UPDATE_RESTART"
REPORT_FILE = "update_report.json"
BACKUP_FOLDER = "update-backup"
DEFAULT_WAIT_TIMEOUT = 60.0
RESTART_GRACE_MS = 400
SUPERVISOR_FLAG = "--pm-supervisor"

_SHA_RE = re.compile(r"^[0-9a-f]{7,40}$")


@dataclass(frozen=True)
class Change:
    """Un archivo nuevo, cambiado o eliminado entre dos versiones."""

    path: str
    kind: str


@dataclass(frozen=True)
class ApplyResult:
    ok: bool
    added: tuple = ()
    changed: tuple = ()
    removed: tuple = ()
    backup_dir: str = ""
    detail: str = ""

    @property
    def total(self) -> int:
        return len(self.added) + len(self.changed) + len(self.removed)

    @property
    def changes(self) -> tuple:
        return tuple(
            [Change(path, KIND_ADDED) for path in self.added]
            + [Change(path, KIND_CHANGED) for path in self.changed]
            + [Change(path, KIND_REMOVED) for path in self.removed]
        )

    def summary(self) -> str:
        return (
            f"+{len(self.added)} ~{len(self.changed)} -{len(self.removed)}"
        )


def app_root(root: Optional[os.PathLike] = None) -> Path:
    if root is not None:
        return Path(root).resolve()
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False)) or hasattr(sys, "_MEIPASS")


def restart_enabled() -> bool:
    return os.environ.get(DISABLE_ENV, "1").strip() != "0"


def is_preserved(path: os.PathLike | str, preserve: Sequence[str] = PRESERVED_TOP_LEVEL) -> bool:
    parts = Path(path).parts
    return bool(parts) and parts[0] in preserve


def _is_excluded(path: os.PathLike | str) -> bool:
    parts = Path(path).parts
    if any(part in EXCLUDED_PARTS for part in parts):
        return True
    name = parts[-1] if parts else ""
    if name.endswith(EXCLUDED_SUFFIXES):
        return True
    return ".old." in name


def _skipped(path: os.PathLike | str, preserve: Sequence[str]) -> bool:
    return is_preserved(path, preserve) or _is_excluded(path)


def _safe_relative(path: os.PathLike | str) -> Optional[Path]:
    """Normaliza una ruta relativa y rechaza escapes del árbol."""
    try:
        candidate = Path(str(path))
    except (TypeError, ValueError):
        return None
    if candidate.is_absolute() or candidate.drive:
        return None
    parts = [part for part in candidate.parts if part not in ("", ".")]
    if not parts or ".." in parts:
        return None
    return Path(*parts)


def _inside(base: Path, relative: os.PathLike | str) -> Optional[Path]:
    """Ruta absoluta dentro de ``base``, o ``None`` si se sale del árbol."""
    safe = _safe_relative(relative)
    if safe is None:
        return None
    try:
        root = base.resolve()
        destination = (root / safe).resolve()
        if not destination.is_relative_to(root):
            return None
    except (OSError, ValueError):
        return None
    return destination


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def snapshot(
    root: Optional[os.PathLike] = None,
    *,
    preserve: Sequence[str] = PRESERVED_TOP_LEVEL,
) -> Dict[str, str]:
    """Huella SHA-256 de cada archivo relevante de ``root``."""
    base = Path(root) if root is not None else Path(".")
    if not base.is_dir():
        return {}
    result: Dict[str, str] = {}
    for path in base.rglob("*"):
        if path.is_symlink() or not path.is_file():
            continue
        relative = path.relative_to(base)
        if _skipped(relative, preserve):
            continue
        try:
            result[relative.as_posix()] = _sha256(path)
        except OSError:
            continue
    return result


def diff_snapshots(
    before: Mapping[str, str], after: Mapping[str, str]
) -> List[Change]:
    """Compara dos huellas y devuelve los archivos nuevos, cambiados y eliminados."""
    changes: List[Change] = []
    for path in sorted(set(before) | set(after)):
        if path not in before:
            changes.append(Change(path, KIND_ADDED))
        elif path not in after:
            changes.append(Change(path, KIND_REMOVED))
        elif before[path] != after[path]:
            changes.append(Change(path, KIND_CHANGED))
    return changes


def _git(args: Sequence[str], cwd: Path, timeout: float = 60.0):
    env = dict(os.environ)
    env["GIT_TERMINAL_PROMPT"] = "0"
    try:
        completed = subprocess.run(
            ["git", *args],
            cwd=str(cwd),
            capture_output=True,
            timeout=timeout,
            check=False,
            env=env,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return 127, b"", str(exc)
    return (
        completed.returncode,
        completed.stdout or b"",
        (completed.stderr or b"").decode("utf-8", errors="replace").strip(),
    )


def git_changes(
    root: Optional[os.PathLike], previous: str, current: str
) -> List[Change]:
    """Diff ``previous..current`` de un clon de git, sin tocar el árbol."""
    base = app_root(root)
    if not _SHA_RE.match(str(previous or "")) or not _SHA_RE.match(str(current or "")):
        return []
    code, out, _ = _git(
        ["diff", "--name-status", "-z", "--find-renames", previous, current], base
    )
    if code != 0:
        return []
    tokens = out.decode("utf-8", errors="replace").split("\0")
    changes: List[Change] = []
    index = 0
    while index < len(tokens):
        status = tokens[index].strip()
        index += 1
        if not status:
            continue
        code = status[0]
        if code in ("R", "C"):
            if index + 1 >= len(tokens):
                break
            old_path, new_path = tokens[index], tokens[index + 1]
            index += 2
            if code == "R" and not _skipped(old_path, PRESERVED_TOP_LEVEL):
                changes.append(Change(old_path, KIND_REMOVED))
            if not _skipped(new_path, PRESERVED_TOP_LEVEL):
                changes.append(Change(new_path, KIND_ADDED))
            continue
        if index >= len(tokens):
            break
        path = tokens[index]
        index += 1
        if _skipped(path, PRESERVED_TOP_LEVEL):
            continue
        kind = {
            "A": KIND_ADDED,
            "D": KIND_REMOVED,
            "M": KIND_CHANGED,
            "T": KIND_CHANGED,
        }.get(code, KIND_CHANGED)
        changes.append(Change(path, kind))
    return changes


def _write_manifest(backup: Path, target: Path, changes: Sequence[Change]) -> bool:
    payload = {
        "target": str(target),
        "created_at": time.time(),
        "rolled_back": False,
        "changes": [{"path": change.path, "kind": change.kind} for change in changes],
    }
    try:
        backup.mkdir(parents=True, exist_ok=True)
        (backup / "manifest.json").write_text(
            json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        return True
    except OSError:
        return False


def _read_manifest(backup: Path) -> Optional[dict]:
    """Manifiesto del respaldo con la codificación real del archivo.

    ``data/update-backup/<marca>/manifest.json`` vive bajo ``data/``, así que
    puede acabar guardado como «UTF-8 con BOM» o «Unicode» (UTF-16) si el
    usuario lo abre y lo guarda. Leerlo como UTF-8 estricto devolvía ``None`` y
    ``rollback()`` no restauraba nada: la instalación se quedaba en la versión
    rota aunque el respaldo estuviera completo.
    """
    try:
        payload = read_json_tolerant(backup / "manifest.json")
    except (OSError, ValueError):
        return None
    return payload if isinstance(payload, dict) else None


def _manifest_changes(manifest: dict) -> Optional[List[dict]]:
    """Lista de cambios del manifiesto, o ``None`` si el valor no es una lista.

    Un ``changes`` editado a mano (un número, un objeto) hacía que
    ``reversed(...)`` lanzara ``TypeError`` y el traceback escapara del CLI y de
    la ventana; las entradas que no son objetos se descartan al recorrer.
    """
    changes = manifest.get("changes")
    if changes is None:
        return []
    if not isinstance(changes, list):
        return None
    return changes


def _default_backup_dir(target: Path) -> Path:
    """Carpeta de respaldo ``data/update-backup/<marca>``, ya creada.

    Puede fallar con ``OSError`` (instalación de sólo lectura, ``data`` ocupado
    por un archivo, disco lleno); ``apply_tree`` lo traduce a
    ``ApplyResult(False, "backup_failed: …")``.
    """
    parent = target / "data" / BACKUP_FOLDER
    parent.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S-")
    return Path(tempfile.mkdtemp(prefix=stamp, dir=parent))


def apply_tree(
    source: os.PathLike,
    target: os.PathLike,
    *,
    backup_dir: Optional[os.PathLike] = None,
    preserve: Sequence[str] = PRESERVED_TOP_LEVEL,
    skip: Sequence[os.PathLike] = (),
) -> ApplyResult:
    """Aplica ``source`` sobre ``target`` por diferencias, con respaldo reversible.

    ``skip`` excluye rutas concretas (por ejemplo, el ejecutable que está en
    uso). Devuelve el detalle de archivos nuevos, cambiados y eliminados. Si algo
    falla a mitad, intenta revertir con el respaldo antes de devolver ``ok=False``.
    """
    src = Path(source)
    dst = Path(target)
    try:
        source_is_dir = src.is_dir()
    except OSError as exc:
        # Desde Python 3.13 ``is_dir()`` propaga ``PermissionError`` cuando la
        # carpeta padre no es legible (una ruta de red caída, una carpeta
        # ajena). El contrato de ``apply_tree`` es devolver ``ApplyResult`` y no
        # lanzar, así que el fallo se informa con su motivo.
        return ApplyResult(False, detail=f"source_unavailable: {exc}")
    if not source_is_dir:
        return ApplyResult(False, detail="source_missing")
    try:
        dst.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        return ApplyResult(False, detail=f"target_unavailable: {exc}")

    base = dst.resolve()
    skip_paths = set()
    for item in skip:
        try:
            candidate = Path(item).resolve()
            if candidate.is_relative_to(base):
                skip_paths.add(candidate.relative_to(base).as_posix())
        except (OSError, ValueError):
            continue

    before = snapshot(dst, preserve=preserve)
    source_files: Dict[str, Path] = {}
    for path in src.rglob("*"):
        if path.is_symlink() or not path.is_file():
            continue
        relative = path.relative_to(src)
        if _skipped(relative, preserve) or relative.as_posix() in skip_paths:
            continue
        source_files[relative.as_posix()] = path

    added = sorted(path for path in source_files if path not in before)
    changed = []
    for path in source_files:
        if path not in before:
            continue
        try:
            digest = _sha256(source_files[path])
        except OSError:
            # Un archivo del origen ilegible se trata como cambiado: la copia
            # falla después y ``_abort`` deja el destino como estaba.
            digest = ""
        if digest != before[path]:
            changed.append(path)
    changed.sort()
    removed = sorted(
        path for path in before if path not in source_files and path not in skip_paths
    )

    if not (added or changed or removed):
        return ApplyResult(True)

    backup = None
    if changed or removed:
        if backup_dir is not None:
            backup = Path(backup_dir)
        else:
            try:
                backup = _default_backup_dir(dst)
            except OSError as exc:
                return ApplyResult(False, detail=f"backup_failed: {exc}")
        try:
            backup.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            return ApplyResult(False, detail=f"backup_failed: {exc}")

        for relative in changed + removed:
            origin = _inside(dst, relative)
            destination = _inside(backup, relative)
            if origin is None or destination is None:
                return ApplyResult(
                    False,
                    detail=f"unsafe_path: {relative}",
                    backup_dir=str(backup),
                )
            try:
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(origin, destination)
            except OSError as exc:
                return ApplyResult(
                    False,
                    detail=f"backup_failed: {relative}: {exc}",
                    backup_dir=str(backup),
                )

        changes = (
            [Change(path, KIND_ADDED) for path in added]
            + [Change(path, KIND_CHANGED) for path in changed]
            + [Change(path, KIND_REMOVED) for path in removed]
        )
        if not _write_manifest(backup, dst, changes):
            return ApplyResult(False, detail="manifest_failed", backup_dir=str(backup))

    def _abort(detail: str) -> ApplyResult:
        if backup is not None:
            rollback(backup, dst)
        else:
            for relative in added:
                target_path = _inside(dst, relative)
                if target_path is None:
                    continue
                try:
                    target_path.unlink()
                except OSError:
                    pass
        return ApplyResult(False, detail=detail, backup_dir=str(backup or ""))

    for relative in added + changed:
        destination = _inside(dst, relative)
        if destination is None:
            return _abort(f"unsafe_path: {relative}")
        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source_files[relative], destination)
        except OSError as exc:
            return _abort(f"copy_failed: {relative}: {exc}")
    for relative in removed:
        destination = _inside(dst, relative)
        if destination is None:
            return _abort(f"unsafe_path: {relative}")
        try:
            destination.unlink()
        except OSError as exc:
            return _abort(f"remove_failed: {relative}: {exc}")

    return ApplyResult(
        True,
        added=tuple(added),
        changed=tuple(changed),
        removed=tuple(removed),
        backup_dir=str(backup or ""),
    )


def rollback(backup_dir: os.PathLike, target: Optional[os.PathLike] = None) -> bool:
    """Deshace un ``apply_tree`` usando su respaldo. Idempotente."""
    backup = Path(backup_dir)
    manifest = _read_manifest(backup)
    if manifest is None:
        return False
    base = Path(target) if target is not None else Path(str(manifest.get("target") or ""))
    if not str(base) or str(base) == ".":
        return False
    changes = _manifest_changes(manifest)
    if changes is None:
        return False
    ok = True
    for change in reversed(changes):
        if not isinstance(change, dict):
            ok = False
            continue
        relative = _safe_relative(str(change.get("path") or ""))
        if relative is None:
            # Un manifiesto manipulado no puede tocar nada fuera del destino.
            ok = False
            continue
        if is_preserved(relative):
            continue
        destination = _inside(base, relative)
        if destination is None:
            ok = False
            continue
        if change.get("kind") == KIND_ADDED:
            try:
                if destination.exists():
                    destination.unlink()
            except OSError:
                ok = False
            continue
        origin = _inside(backup, relative)
        if origin is None or not origin.exists():
            ok = False
            continue
        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(origin, destination)
        except OSError:
            ok = False
    manifest["rolled_back"] = ok
    try:
        (backup / "manifest.json").write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
        )
    except OSError:
        pass
    return ok


def write_report(
    path: Optional[os.PathLike],
    changes: Iterable[Change],
    *,
    previous: str = "",
    current: str = "",
    target: str = "",
    extra: Optional[Mapping[str, object]] = None,
) -> bool:
    """Guarda el diff aplicado para que la interfaz y el supervisor lo consulten."""
    if path is None:
        return False
    destination = Path(path)
    payload = {
        "created_at": time.time(),
        "previous": previous,
        "current": current,
        "target": target,
        "changes": [
            {"path": change.path, "kind": change.kind} for change in changes
        ],
    }
    if extra:
        payload.update({str(key): value for key, value in extra.items()})
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        return True
    except OSError:
        return False


def read_report(path: Optional[os.PathLike]) -> dict:
    """Último informe de actualización con la codificación real del archivo.

    ``data/update_report.json`` es un almacén del usuario: guardado como «UTF-8
    con BOM» o «Unicode» (UTF-16), leerlo como UTF-8 lo descartaba y la interfaz
    olvidaba la última actualización aplicada.
    """
    if path is None:
        return {}
    try:
        payload = read_json_tolerant(path)
    except (OSError, ValueError):
        return {}
    return payload if isinstance(payload, dict) else {}


def restart_command(root: Optional[os.PathLike] = None) -> List[str]:
    """Línea de comandos para volver a abrir la aplicación de ``root``."""
    base = app_root(root)
    if os.name == "nt":
        launcher = base / "autorun.bat"
        if launcher.is_file():
            return ["cmd", "/c", str(launcher)]
    launcher = base / "autorun"
    if launcher.is_file() and os.access(launcher, os.X_OK):
        return [str(launcher)]
    if not is_frozen():
        for name in ("packagemaker.py", "main.py"):
            entry = base / name
            if entry.is_file():
                return [sys.executable, str(entry)]
        return [sys.executable, "-m", "packagemaker"]
    return [sys.executable]


def _detached_kwargs() -> dict:
    kwargs = {
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
        "close_fds": True,
    }
    if os.name == "nt":
        # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
        kwargs["creationflags"] = 0x00000008 | 0x00000200
    else:
        kwargs["start_new_session"] = True
    return kwargs


def _supervisor_command(base: Path, wait_pid: int, delay: float, timeout: float) -> List[str]:
    if is_frozen():
        command = [sys.executable, SUPERVISOR_FLAG]
    else:
        command = [sys.executable, "-m", "lib.update_supervisor"]
    command += ["--wait-pid", str(int(wait_pid)), "--launch", str(base)]
    if delay > 0:
        command += ["--delay", str(delay)]
    if timeout > 0:
        command += ["--timeout", str(timeout)]
    return command


def spawn_restart(
    root: Optional[os.PathLike] = None,
    *,
    wait_pid: Optional[int] = None,
    delay: float = 0.0,
    timeout: float = DEFAULT_WAIT_TIMEOUT,
):
    """Arranca la aplicación, o un supervisor que espera a ``wait_pid`` y la arranca."""
    base = app_root(root)
    command = (
        _supervisor_command(base, wait_pid, delay, timeout)
        if wait_pid is not None
        else restart_command(base)
    )
    try:
        return subprocess.Popen(command, cwd=str(base), **_detached_kwargs())
    except (OSError, ValueError):
        return None


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name == "nt":
        try:
            import ctypes

            handle = ctypes.windll.kernel32.OpenProcess(0x1000, False, int(pid))
            if not handle:
                return False
            ctypes.windll.kernel32.CloseHandle(handle)
            return True
        except Exception:
            return False
    try:
        os.kill(int(pid), 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def wait_for_exit(
    pid: int, *, timeout: float = DEFAULT_WAIT_TIMEOUT, interval: float = 0.2
) -> bool:
    """Espera a que el proceso termine. ``False`` si se agota el tiempo."""
    deadline = time.monotonic() + timeout if timeout > 0 else None
    while _pid_alive(pid):
        if deadline is not None and time.monotonic() >= deadline:
            return False
        time.sleep(interval)
    return True


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="update_supervisor",
        description="Espera a que la aplicación termine y la vuelve a arrancar.",
    )
    parser.add_argument("--wait-pid", type=int, default=None)
    parser.add_argument("--launch", default=None)
    parser.add_argument("--delay", type=float, default=0.0)
    parser.add_argument("--timeout", type=float, default=DEFAULT_WAIT_TIMEOUT)
    args = parser.parse_args(list(argv) if argv is not None else None)

    if args.wait_pid is not None:
        if not wait_for_exit(args.wait_pid, timeout=args.timeout):
            return 1
    if args.delay > 0:
        time.sleep(args.delay)
    base = Path(args.launch).resolve() if args.launch else app_root()
    try:
        subprocess.Popen(restart_command(base), cwd=str(base), **_detached_kwargs())
    except (OSError, ValueError):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
