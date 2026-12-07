# -*- coding: utf-8 -*-
"""Issue #133: los auxiliares del proyecto no se compilan como aplicaciones.

``find_scripts`` recorría todos los ``.py`` de la raíz, así que compilaba
``updater.py`` y ``iflapp_format.py`` como binarios propios. Al inyectar el
bootloader en ``updater.py`` quedaba un ``updater_pmboot.py`` y el paquete se
llenaba de artefactos que no son la aplicación.
"""
from pathlib import Path

from lib.blindcubeEngine.BuildThread import FlangCompiler


def _compiler(project: Path, output: Path) -> FlangCompiler:
    return FlangCompiler(project, output, sandbox=False, log_callback=lambda _m: None)


def _details(project: Path) -> None:
    (project / "details.xml").write_text(
        "<app><publisher>Influent</publisher><app>demo</app>"
        "<version>v1.0</version><platform>AlphaCube</platform></app>",
        encoding="utf-8",
    )


def test_find_scripts_skips_project_infrastructure(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    _details(project)
    (project / "demo.py").write_text("print('demo')\n", encoding="utf-8")
    (project / "helper.py").write_text("print('helper')\n", encoding="utf-8")
    (project / "updater.py").write_text("import PyQt6\n", encoding="utf-8")
    (project / "iflapp_format.py").write_text("# lector\n", encoding="utf-8")
    (project / "removeme.py").write_text("# limpieza\n", encoding="utf-8")

    compiler = _compiler(project, tmp_path / "out")

    assert compiler.parse_details_xml()
    assert compiler.find_scripts()
    assert [script["name"] for script in compiler.scripts] == ["demo", "helper"]


def test_package_keeps_the_reader_used_by_the_updater(tmp_path):
    project = tmp_path / "project"
    (project / "config").mkdir(parents=True)
    (project / "dist").mkdir()
    (project / "app").mkdir()
    _details(project)
    (project / "demo.py").write_text("print('demo')\n", encoding="utf-8")
    (project / "updater.py").write_text("import iflapp_format\n", encoding="utf-8")
    (project / "iflapp_format.py").write_text("# lector\n", encoding="utf-8")
    (project / "config" / "settings.json").write_text("{}", encoding="utf-8")
    (project / "app" / "data.txt").write_text("datos", encoding="utf-8")
    (project / "dist" / "demo").write_bytes(b"bin")

    compiler = _compiler(project, tmp_path / "out")
    package = tmp_path / "package"
    package.mkdir()

    compiler._copy_package_files(package, "Linux")

    assert (package / "updater.py").is_file()
    # ``*.py`` se excluye del paquete, pero el lector que importa el updater
    # debe viajar con él o la actualización falla al ejecutarse.
    assert (package / "iflapp_format.py").is_file()
    assert not (package / "demo.py").exists()
    assert (package / "demo").read_bytes() == b"bin"
