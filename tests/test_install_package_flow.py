# -*- coding: utf-8 -*-
"""Instalación de paquetes y carpetas en Fluthin Apps (R-4f8b2d71).

``_ejecutarInstalacionPaquete`` anunciaba «Paquete instalado correctamente» sin
extraer nada: sólo escribía pasos en el log. Estos casos ejercen los helpers
reales que ahora usan las dos pantallas de instalación.
"""
import ast
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

DETAILS = """<?xml version="1.0" encoding="utf-8"?>
<app>
  <publisher>Acme</publisher>
  <app>demo</app>
  <name>Demo</name>
  <version>v1.0-26.12-06.03</version>
  <platform>Danenone</platform>
  <author>Tester</author>
</app>
"""

_POSIX_PERMISSIONS = pytest.mark.skipif(
    os.name == "nt" or (hasattr(os, "geteuid") and os.geteuid() == 0),
    reason="los permisos POSIX no bloquean la lectura en Windows ni como root",
)


def _make_iflapp(directory: Path, name: str = "Acme.demo.v1.0-26.12-06.03-Danenone.iflapp") -> Path:
    from lib.blindcubeEngine import iflapp_format

    source = directory / "payload"
    source.mkdir(parents=True, exist_ok=True)
    (source / "demo.py").write_text("print('hola')\n", encoding="utf-8")
    (source / "details.xml").write_text(DETAILS, encoding="utf-8")
    return iflapp_format.pack_iflapp(
        source,
        directory / name,
        icon=b"ICON",
        details=DETAILS.encode("utf-8"),
    )


def test_install_iflapp_to_apps_extracts_the_package(tmp_path):
    from lib.coreUpdater.installer import install_iflapp_to_apps

    package = _make_iflapp(tmp_path)
    apps = tmp_path / "apps"
    messages = []

    ok, detail, target = install_iflapp_to_apps(package, apps, progress=messages.append)

    assert ok is True, detail
    assert detail == ""
    assert Path(target) == apps / package.stem
    assert (Path(target) / "demo.py").read_text(encoding="utf-8") == "print('hola')\n"
    assert (Path(target) / "details.xml").is_file()
    assert messages, "la pantalla de instalación necesita un aviso de progreso"


def test_install_iflapp_to_apps_rejects_a_corrupt_package(tmp_path):
    from lib.coreUpdater.installer import install_iflapp_to_apps

    corrupt = tmp_path / "roto.iflapp"
    corrupt.write_bytes(b"esto no es un contenedor")
    apps = tmp_path / "apps"

    ok, detail, _target = install_iflapp_to_apps(corrupt, apps)

    assert ok is False
    assert detail
    assert not (apps / "roto").exists()


def test_install_iflapp_to_apps_reports_a_missing_file(tmp_path):
    from lib.coreUpdater.installer import install_iflapp_to_apps

    ok, detail, target = install_iflapp_to_apps(tmp_path / "no-existe.iflapp", tmp_path / "apps")

    assert ok is False
    assert "no-existe.iflapp" in detail
    assert target == ""


def test_install_iflapp_to_apps_rejects_other_extensions(tmp_path):
    from lib.coreUpdater.installer import install_iflapp_to_apps

    other = tmp_path / "paquete.zip"
    other.write_bytes(b"PK\x03\x04")

    ok, detail, _target = install_iflapp_to_apps(other, tmp_path / "apps")

    assert ok is False
    assert ".iflapp" in detail


def test_install_folder_to_apps_completes_details_in_the_copy(tmp_path):
    from lib.coreUpdater.installer import install_folder_to_apps

    folder = tmp_path / "Acme.demo.v1.2-26.12-06.03-Danenone"
    folder.mkdir()
    (folder / "demo.py").write_text("print('hola')\n", encoding="utf-8")
    apps = tmp_path / "apps"

    ok, detail, target = install_folder_to_apps(folder, apps)

    assert ok is True, detail
    copied = Path(target) / "details.xml"
    assert copied.is_file()
    content = copied.read_text(encoding="utf-8")
    assert "<app>demo</app>" in content
    assert "<publisher>Acme</publisher>" in content
    assert "<platform>Danenone</platform>" in content
    assert "<version>v1.2-26.12-06.03</version>" in content
    assert not (folder / "details.xml").exists(), "el proyecto de origen no se modifica"


def test_install_folder_to_apps_keeps_the_existing_details_xml(tmp_path):
    from lib.coreUpdater.installer import install_folder_to_apps

    folder = tmp_path / "Acme.demo.v1.2-26.12-06.03-Danenone"
    folder.mkdir()
    original = DETAILS.replace("Acme", "Original")
    (folder / "details.xml").write_text(original, encoding="utf-8")

    ok, detail, target = install_folder_to_apps(folder, tmp_path / "apps")

    assert ok is True, detail
    assert (Path(target) / "details.xml").read_text(encoding="utf-8") == original


def test_install_folder_to_apps_rejects_the_apps_folder_itself(tmp_path):
    """Copiar la carpeta de apps dentro de sí misma no puede recursarse."""
    from lib.coreUpdater.installer import install_folder_to_apps

    apps = tmp_path / "apps"
    apps.mkdir()
    (apps / "algo.txt").write_text("x", encoding="utf-8")

    ok, detail, target = install_folder_to_apps(apps, apps)

    assert ok is False
    assert "destino" in detail
    assert str(target).endswith("apps")


def test_install_folder_to_apps_reports_a_missing_folder(tmp_path):
    from lib.coreUpdater.installer import install_folder_to_apps

    ok, detail, target = install_folder_to_apps(tmp_path / "no-existe", tmp_path / "apps")

    assert ok is False
    assert "no-existe" in detail
    assert target == ""


@_POSIX_PERMISSIONS
def test_install_folder_to_apps_keeps_the_previous_install_on_failure(tmp_path):
    """Si la copia falla, la instalación anterior no se destruye."""
    from lib.coreUpdater.installer import install_folder_to_apps

    folder = tmp_path / "Acme.demo.v1.2-26.12-06.03-Danenone"
    folder.mkdir()
    unreadable = folder / "secreto.txt"
    unreadable.write_text("x", encoding="utf-8")
    unreadable.chmod(0o000)

    apps = tmp_path / "apps"
    previous = apps / folder.name
    previous.mkdir(parents=True)
    marker = previous / "instalado.txt"
    marker.write_text("anterior", encoding="utf-8")

    try:
        ok, detail, _target = install_folder_to_apps(folder, apps)
    finally:
        unreadable.chmod(0o600)

    assert ok is False
    assert detail
    assert marker.read_text(encoding="utf-8") == "anterior"
    assert not list(apps.glob(".*pm-copy*")), "la copia temporal se retira"


def _function_source(name: str) -> str:
    source = (ROOT / "packagemaker.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    node = next(
        item
        for item in ast.walk(tree)
        if isinstance(item, ast.FunctionDef) and item.name == name
    )
    return ast.get_source_segment(source, node) or ""


def test_gui_install_package_uses_the_real_installer():
    body = _function_source("_ejecutarInstalacionPaquete")

    assert "install_iflapp_to_apps(" in body
    assert "shutil.copytree" not in body


def test_gui_install_folder_uses_the_real_installer():
    body = _function_source("_ejecutarInstalacionCarpeta")

    assert "install_folder_to_apps(" in body
    assert "shutil.rmtree" not in body
    assert "detailsXML, 'w'" not in body
