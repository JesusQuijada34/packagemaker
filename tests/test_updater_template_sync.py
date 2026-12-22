# -*- coding: utf-8 -*-
"""Sincronización de plantillas del actualizador (R-5c3e9a17).

El actualizador copia ``src/templates`` al terminar de aplicar una
actualización. Dos defectos la dejaban sin efecto:

* desde el código fuente el destino era ``lib/src/templates`` —una carpeta que
  nadie lee— porque ``installer.py`` subía dos niveles en vez de tres;
* la copia se decidía por fecha, así que una plantilla **cambiada** cuyo ZIP
  traía una fecha anterior a la instalada se descartaba en silencio y la
  aplicación seguía usando la vieja.
"""

import os
import sys
import time
from pathlib import Path

import pytest

from lib.coreUpdater import installer
from lib.makeselfEngine.templates import get_templates_root


def _tree(root: Path, files: dict) -> Path:
    for relative, content in files.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return root


@pytest.fixture()
def sync_dirs(tmp_path, monkeypatch):
    """Apunta el sincronizador a un árbol de actualización y a una instalación."""
    source = tmp_path / "update_temp_extracted" / "src" / "templates"
    target = tmp_path / "app" / "src" / "templates"
    source.mkdir(parents=True)
    target.mkdir(parents=True)
    monkeypatch.setattr(
        installer, "get_templates_source_dir", lambda source_dir=None: source
    )
    monkeypatch.setattr(installer, "get_templates_target_dir", lambda: target)
    return source, target


def test_source_checkout_targets_the_root_the_engine_reads():
    """El destino del código fuente es la misma raíz que lee el motor."""
    target = installer.get_templates_target_dir()

    assert target == get_templates_root()
    assert target.parts[-2:] == ("src", "templates")
    assert "lib" not in target.parts[:-2], (
        "el destino volvió a caer en lib/src/templates, que nadie lee"
    )


def test_frozen_bundle_targets_the_temporary_extraction(monkeypatch, tmp_path):
    bundle = tmp_path / "_MEIPASS"
    bundle.mkdir()
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(bundle), raising=False)

    assert installer.get_templates_target_dir() == bundle / "src" / "templates"


def test_frozen_install_without_meipass_uses_the_executable_folder(monkeypatch, tmp_path):
    executable = tmp_path / "app" / "packagemaker.exe"
    executable.parent.mkdir()
    executable.write_bytes(b"")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.delattr(sys, "_MEIPASS", raising=False)
    monkeypatch.setattr(sys, "executable", str(executable))

    assert installer.get_templates_target_dir() == executable.parent / "src" / "templates"


def test_changed_template_with_an_older_date_is_synced(sync_dirs):
    """Un ZIP con fechas anteriores al archivo instalado no puede dejar la vieja."""
    source, target = sync_dirs
    new = _tree(source, {"project/details.xml.template": "NUEVO"})
    old = _tree(target, {"project/details.xml.template": "VIEJO"})
    old_file = old / "project" / "details.xml.template"
    new_file = new / "project" / "details.xml.template"
    now = time.time()
    # El paquete conserva la fecha del equipo que lo generó: más antigua.
    time_shift = (now - 1000, now - 1000)
    os.utime(new_file, time_shift)
    os.utime(old_file, (now, now))

    ok, message, synced = installer.sync_templates_to_local()

    assert ok is True
    assert synced == ["details.xml.template"]
    assert old_file.read_text(encoding="utf-8") == "NUEVO"
    assert "Sincronizadas 1" in message


def test_identical_template_is_not_copied_again(sync_dirs):
    source, target = sync_dirs
    _tree(source, {"config/settings.json.template": "{}"})
    _tree(target, {"config/settings.json.template": "{}"})
    target_file = target / "config" / "settings.json.template"
    target_file.touch()
    before = target_file.stat().st_mtime_ns

    ok, message, synced = installer.sync_templates_to_local()

    assert ok is True
    assert synced == []
    assert message == "Plantillas ya actualizadas"
    assert target_file.stat().st_mtime_ns == before


def test_new_template_keeps_its_relative_path(sync_dirs):
    source, target = sync_dirs
    _tree(source, {"lib/nested/requirements.txt.template": "PyQt6"})

    ok, _message, synced = installer.sync_templates_to_local()

    assert ok is True
    assert synced == ["nested/requirements.txt.template"]
    assert (target / "lib" / "nested" / "requirements.txt.template").read_text(
        encoding="utf-8"
    ) == "PyQt6"


def test_missing_templates_directory_is_reported(tmp_path, monkeypatch):
    monkeypatch.setattr(
        installer, "get_templates_source_dir", lambda source_dir=None: tmp_path / "nope"
    )
    monkeypatch.setattr(installer, "get_templates_target_dir", lambda: tmp_path / "out")

    ok, message, synced = installer.sync_templates_to_local()

    assert ok is False
    assert synced == []
    assert "plantillas" in message.lower()
