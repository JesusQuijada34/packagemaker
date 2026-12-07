# -*- coding: utf-8 -*-
"""Issue #133: un patrón anidado de ``.gitignore`` no debe vaciar su carpeta.

El motor comparaba los patrones con barra contra el primer o el último
componente del nombre, así que ``docs/_build/`` excluía la carpeta ``docs``
entera del paquete. El resultado se veía como «borra todas las carpetas y sólo
queda ``dist``».
"""
from pathlib import Path

from lib.blindcubeEngine.BuildThread import FlangCompiler


def _compiler(project: Path, output: Path) -> FlangCompiler:
    return FlangCompiler(project, output, sandbox=False, log_callback=lambda _m: None)


def _project(tmp_path: Path) -> Path:
    project = tmp_path / "project"
    (project / "docs" / "_build").mkdir(parents=True)
    (project / "docs" / "guide.txt").write_text("guia", encoding="utf-8")
    (project / "docs" / "_build" / "out.txt").write_text("basura", encoding="utf-8")
    (project / "releases").mkdir()
    (project / "releases" / "old.zip").write_bytes(b"old")
    (project / "app").mkdir()
    (project / "app" / "data.txt").write_text("datos", encoding="utf-8")
    (project / "details.xml").write_text("<app />", encoding="utf-8")
    (project / ".gitignore").write_text(
        "docs/_build/\nreleases/\n", encoding="utf-8"
    )
    return project


def test_nested_gitignore_pattern_keeps_its_parent_directory(tmp_path):
    project = _project(tmp_path)
    compiler = _compiler(project, tmp_path / "out")
    package = tmp_path / "package"
    package.mkdir()

    compiler._copy_package_files(package, "Linux")

    assert (package / "docs" / "guide.txt").read_text(encoding="utf-8") == "guia"
    assert not (package / "docs" / "_build").exists()
    assert not (package / "releases").exists()
    assert (package / "app" / "data.txt").is_file()


def test_should_exclude_matches_nested_patterns_by_relative_path(tmp_path):
    compiler = _compiler(_project(tmp_path), tmp_path / "out")
    patterns = compiler._load_gitignore_patterns()

    assert compiler._should_exclude("docs", patterns) is False
    assert compiler._should_exclude("_build", patterns, relative="docs/_build") is True
    assert (
        compiler._should_exclude(
            "out.txt", patterns, relative="docs/_build/out.txt"
        )
        is True
    )
    assert (
        compiler._should_exclude("guide.txt", patterns, relative="docs/guide.txt")
        is False
    )
    # Los artefactos del compilador siguen excluyéndose por nombre.
    assert compiler._should_exclude("build", patterns) is True
    assert compiler._should_exclude("main.py", patterns) is True
