# -*- coding: utf-8 -*-
"""Instalar un archivo que no es una app no puede vaciar la instalación.

``IFLAPPInstallerWorker`` extrae el paquete y lo aplica con
``update_supervisor.apply_tree``, que **elimina** los archivos del destino
ausentes en el paquete. Un ZIP legible renombrado a ``.iflapp`` (o un paquete
empaquetado desde una carpeta equivocada) borraba la app instalada y aun así
informaba de éxito. La validación exige al menos un archivo propio de una app.
"""
from pathlib import Path
import zipfile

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

PACKAGE_NAME = "Acme.demo.v1.0-26.12-06.03-Danenone.iflapp"


def _write(root: Path, relative: str, text: str) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _installed_app(tmp_path: Path) -> Path:
    """Instalación existente con la app, un archivo del usuario y sus datos."""
    target = tmp_path / "apps" / Path(PACKAGE_NAME).stem
    _write(target, "details.xml", DETAILS)
    _write(target, "main.py", "print('demo')\n")
    _write(target, "notas.txt", "archivo del usuario\n")
    _write(target, "data/usuario.db", "datos\n")
    return target


def _bogus_package(tmp_path: Path) -> Path:
    """ZIP legible que no es un paquete: sólo un archivo cualquiera."""
    package = tmp_path / PACKAGE_NAME
    with zipfile.ZipFile(package, "w") as archive:
        archive.writestr("readme.txt", "hola\n")
    return package


def test_invalid_package_does_not_touch_an_existing_install(tmp_path):
    from lib.coreUpdater.installer import install_iflapp_to_apps

    target = _installed_app(tmp_path)

    ok, detail, destination = install_iflapp_to_apps(
        _bogus_package(tmp_path), tmp_path / "apps"
    )

    assert ok is False
    assert "no contiene una aplicación" in detail
    assert Path(destination) == target
    assert (target / "details.xml").read_text(encoding="utf-8") == DETAILS
    assert (target / "main.py").read_text(encoding="utf-8") == "print('demo')\n"
    assert (target / "notas.txt").read_text(encoding="utf-8") == "archivo del usuario\n"
    assert (target / "data" / "usuario.db").read_text(encoding="utf-8") == "datos\n"
    assert not (target / "readme.txt").exists()
    assert not (target / "data" / "update-backup").exists(), "no se aplicó nada"


def test_invalid_package_does_not_create_the_destination(tmp_path):
    from lib.coreUpdater.installer import install_iflapp_to_apps

    apps = tmp_path / "apps"

    ok, detail, target = install_iflapp_to_apps(_bogus_package(tmp_path), apps)

    assert ok is False
    assert "no contiene una aplicación" in detail
    assert not Path(target).exists()
    assert not apps.exists() or not any(apps.iterdir())


def test_a_minimal_package_with_details_xml_still_installs(tmp_path):
    from lib.blindcubeEngine import iflapp_format
    from lib.coreUpdater.installer import install_iflapp_to_apps

    source = tmp_path / "payload"
    _write(source, "demo.py", "print('hola')\n")
    _write(source, "details.xml", DETAILS)
    package = iflapp_format.pack_iflapp(
        source,
        tmp_path / PACKAGE_NAME,
        icon=b"ICON",
        details=DETAILS.encode("utf-8"),
    )

    ok, detail, target = install_iflapp_to_apps(package, tmp_path / "apps")

    assert ok is True, detail
    assert (Path(target) / "demo.py").is_file()
    assert (Path(target) / "details.xml").is_file()


def test_a_valid_package_still_removes_obsolete_files(tmp_path):
    from lib.blindcubeEngine import iflapp_format
    from lib.coreUpdater.installer import install_iflapp_to_apps

    target = _installed_app(tmp_path)
    _write(target, "obsoleto.py", "fuera\n")
    source = tmp_path / "payload"
    _write(source, "details.xml", DETAILS)
    _write(source, "main.py", "print('nuevo')\n")
    package = iflapp_format.pack_iflapp(
        source,
        tmp_path / PACKAGE_NAME,
        icon=b"ICON",
        details=DETAILS.encode("utf-8"),
    )

    ok, detail, _target = install_iflapp_to_apps(package, tmp_path / "apps")

    assert ok is True, detail
    assert (target / "main.py").read_text(encoding="utf-8") == "print('nuevo')\n"
    assert not (target / "obsoleto.py").exists(), "el paquete define el contenido"
    assert (target / "data" / "usuario.db").read_text(encoding="utf-8") == "datos\n"


def test_looks_like_package_accepts_every_canonical_marker(tmp_path):
    from lib.coreUpdater.workers import looks_like_package

    for marker in (
        "details.xml",
        "version.res",
        "autorun",
        "autorun.bat",
        ".storedetail",
        "updater.py",
        "config/settings.json",
    ):
        root = tmp_path / marker.replace("/", "_")
        _write(root, marker, "x\n")
        assert looks_like_package(root) is True, marker

    assert looks_like_package(tmp_path / "vacio") is False
