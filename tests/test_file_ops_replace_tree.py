# -*- coding: utf-8 -*-
"""``replace_tree`` no debe borrar la instalación anterior antes del intercambio.

``lib.coreUpdater.installer.install_folder_to_apps()`` copia una carpeta de app
sobre la instalación existente y promete que «un fallo no deja la instalación
anterior a medias». El helper borraba el destino y sólo después renombraba la
copia: si el intercambio fallaba (destino bloqueado por otro proceso, antivirus,
permisos del padre), la app instalada ya no existía y el usuario se quedaba sin
ninguna de las dos versiones.
"""

import errno
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _tree(path: Path, marker: str) -> Path:
    (path / "app").mkdir(parents=True, exist_ok=True)
    (path / "app" / "marker.txt").write_text(marker, encoding="utf-8")
    (path / "details.xml").write_text(f"<app><name>{marker}</name></app>", encoding="utf-8")
    return path


def _siblings(destination: Path, tag: str):
    return sorted(
        child.name
        for child in destination.parent.iterdir()
        if f".pm-{tag}-" in child.name
    )


def test_replace_tree_swaps_the_new_copy_in(tmp_path):
    from lib.file_ops import replace_tree

    source = _tree(tmp_path / "source", "nueva")
    destination = _tree(tmp_path / "installed", "vieja")

    assert replace_tree(source, destination, attempts=1, delay=0.0) is True
    assert (destination / "app" / "marker.txt").read_text(encoding="utf-8") == "nueva"
    assert (source / "app" / "marker.txt").read_text(encoding="utf-8") == "nueva"
    assert _siblings(destination, "copy") == []
    assert _siblings(destination, "old") == []


def test_replace_tree_copies_when_the_destination_does_not_exist(tmp_path):
    from lib.file_ops import replace_tree

    source = _tree(tmp_path / "source", "nueva")
    destination = tmp_path / "apps" / "installed"

    assert replace_tree(source, destination, attempts=1, delay=0.0) is True
    assert (destination / "app" / "marker.txt").read_text(encoding="utf-8") == "nueva"
    assert _siblings(destination, "copy") == []
    assert _siblings(destination, "old") == []


def test_failed_swap_keeps_the_previous_installation(tmp_path, monkeypatch):
    """Si el intercambio falla, la versión instalada debe seguir completa."""
    import lib.file_ops as file_ops

    source = _tree(tmp_path / "source", "nueva")
    destination = _tree(tmp_path / "installed", "vieja")
    real_replace = file_ops.os.replace

    def failing_swap(src, dst):
        if ".pm-copy-" in Path(src).name:
            raise OSError(errno.EACCES, "sharing violation")
        return real_replace(src, dst)

    monkeypatch.setattr(file_ops.os, "replace", failing_swap)

    assert file_ops.replace_tree(source, destination, attempts=1, delay=0.0) is False
    assert (destination / "app" / "marker.txt").read_text(encoding="utf-8") == "vieja"
    assert _siblings(destination, "copy") == []
    assert _siblings(destination, "old") == []


def test_failed_backup_rename_leaves_the_installation_untouched(tmp_path, monkeypatch):
    """Si no se puede apartar el destino, no se toca nada."""
    import lib.file_ops as file_ops

    source = _tree(tmp_path / "source", "nueva")
    destination = _tree(tmp_path / "installed", "vieja")

    def failing_replace(src, dst):
        raise OSError(errno.EACCES, "sharing violation")

    monkeypatch.setattr(file_ops.os, "replace", failing_replace)

    assert file_ops.replace_tree(source, destination, attempts=1, delay=0.0) is False
    assert (destination / "app" / "marker.txt").read_text(encoding="utf-8") == "vieja"
    assert _siblings(destination, "copy") == []
    assert _siblings(destination, "old") == []


def test_unrestorable_swap_keeps_the_old_tree_as_backup(tmp_path, monkeypatch):
    """Último recurso: si no se puede devolver el destino, no se pierde el árbol."""
    import lib.file_ops as file_ops

    source = _tree(tmp_path / "source", "nueva")
    destination = _tree(tmp_path / "installed", "vieja")
    real_replace = file_ops.os.replace

    def failing_swap(src, dst):
        name = Path(src).name
        if ".pm-copy-" in name or ".pm-old-" in name:
            raise OSError(errno.EACCES, "sharing violation")
        return real_replace(src, dst)

    monkeypatch.setattr(file_ops.os, "replace", failing_swap)

    assert file_ops.replace_tree(source, destination, attempts=1, delay=0.0) is False
    backups = _siblings(destination, "old")
    assert len(backups) == 1
    kept = destination.parent / backups[0]
    assert (kept / "app" / "marker.txt").read_text(encoding="utf-8") == "vieja"
    assert _siblings(destination, "copy") == []


def test_missing_source_returns_false_without_touching_the_destination(tmp_path):
    from lib.file_ops import replace_tree

    destination = _tree(tmp_path / "installed", "vieja")

    assert replace_tree(tmp_path / "absent", destination, attempts=1, delay=0.0) is False
    assert (destination / "app" / "marker.txt").read_text(encoding="utf-8") == "vieja"
    assert _siblings(destination, "copy") == []
