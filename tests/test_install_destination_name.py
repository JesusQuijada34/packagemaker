# -*- coding: utf-8 -*-
"""El destino de una instalación sale de un nombre validado, no del archivo.

``install_iflapp_to_apps`` deriva la carpeta destino del nombre del paquete y
``install_folder_to_apps`` del nombre de la carpeta de origen. Un nombre ``..``
(``...iflapp`` o ``carpeta/..``) convertía el destino en la carpeta padre de
Fluthin Apps, y el aplicado por diferencias —que elimina los archivos que el
paquete no trae— borraba los documentos del usuario mientras informaba de una
instalación correcta.
"""

import zipfile
from pathlib import Path


def _package(path: Path, app: str = "demo") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(
            "details.xml",
            "<app><publisher>Acme</publisher>"
            f"<app>{app}</app><name>{app}</name><version>v1.0</version>"
            "<platform>Danenone</platform></app>",
        )
        archive.writestr("main.py", "print('hola')\n")
    return path


def _documents(tmp_path: Path) -> Path:
    documents = tmp_path / "home" / "Documents"
    apps = documents / "Fluthin Apps"
    apps.mkdir(parents=True)
    (documents / "notas.txt").write_text("datos del usuario", encoding="utf-8")
    return documents


def test_parent_named_package_does_not_touch_the_documents_folder(tmp_path):
    from lib.coreUpdater.installer import install_iflapp_to_apps

    documents = _documents(tmp_path)
    package = _package(documents / "Fluthin Apps" / "...iflapp")

    ok, detail, target = install_iflapp_to_apps(str(package), str(documents / "Fluthin Apps"))

    assert ok is False
    assert detail
    assert target == ""
    assert (documents / "notas.txt").is_file()
    assert not (documents / "details.xml").exists()
    assert not (documents / "main.py").exists()
    assert sorted(item.name for item in documents.iterdir()) == ["Fluthin Apps", "notas.txt"]


def test_dot_named_package_does_not_install_over_the_apps_folder(tmp_path):
    from lib.coreUpdater.installer import install_iflapp_to_apps

    documents = _documents(tmp_path)
    apps = documents / "Fluthin Apps"
    installed = apps / "otra-app"
    installed.mkdir()
    (installed / "keep.txt").write_text("instalación anterior", encoding="utf-8")
    package = _package(apps / "..iflapp")

    ok, detail, target = install_iflapp_to_apps(str(package), str(apps))

    assert ok is False
    assert detail
    assert target == ""
    assert (installed / "keep.txt").read_text(encoding="utf-8") == "instalación anterior"
    assert not (apps / "details.xml").exists()


def test_normal_package_installs_in_its_own_folder(tmp_path):
    from lib.coreUpdater.installer import install_iflapp_to_apps

    documents = _documents(tmp_path)
    apps = documents / "Fluthin Apps"
    package = _package(apps / "Acme.demo.v1.0-26.12-22.00-Danenone.iflapp")

    ok, detail, target = install_iflapp_to_apps(str(package), str(apps))

    assert ok is True, detail
    assert Path(target) == apps / "Acme.demo.v1.0-26.12-22.00-Danenone"
    assert (Path(target) / "main.py").is_file()
    assert (documents / "notas.txt").is_file()


def test_folder_path_ending_in_parent_does_not_replace_documents(tmp_path):
    from lib.coreUpdater.installer import install_folder_to_apps

    documents = _documents(tmp_path)
    apps = documents / "Fluthin Apps"
    project = tmp_path / "work" / "proyectos" / "Acme.demo.v1.0-26.12-22.00-Danenone"
    (project / "app").mkdir(parents=True)
    (project / "details.xml").write_text("<app><name>demo</name></app>", encoding="utf-8")

    ok, detail, target = install_folder_to_apps(str(project / ".."), str(apps))

    assert ok is True, detail
    assert Path(target) == apps / "proyectos"
    assert (documents / "notas.txt").is_file()
    assert not (documents / "details.xml").exists()


def test_destination_name_accepts_only_one_safe_component():
    from lib.coreUpdater.installer import _destination_name

    assert _destination_name("Acme.demo.v1.0-26.12-22.00-Danenone") == (
        "Acme.demo.v1.0-26.12-22.00-Danenone"
    )
    assert _destination_name("  demo  ") == "demo"
    for unsafe in ("", "   ", ".", "..", "a/b", "a\\b", None):
        assert _destination_name(unsafe) == ""
