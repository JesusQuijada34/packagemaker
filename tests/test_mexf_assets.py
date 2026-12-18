"""Los assets de un ``.mexf`` viajan con ruta relativa al proyecto.

Una ruta absoluta pasaba la validación si apuntaba dentro de la raíz, pero al
preparar el staging ``Path.join`` la dejaba mandar: el archivo se copiaba sobre
sí mismo (cambiaba su mtime) y no entraba en el ``.asksome``. El usuario veía
un paquete sin su asset y un archivo fuente reescrito por el build.
"""

from pathlib import Path

import pytest

from lib.mexf_compiler import MexfCompileError, _stage_assets, compile_mexf_project
from lib.mexf_parser import (
    MexfError,
    is_absolute_asset_path,
    parse_mexf,
    validate_mexf,
)


def _details(project: Path) -> None:
    (project / "details.xml").write_text(
        "<app><publisher>Influent</publisher><app>demo</app>"
        "<version>v1.0</version><platform>AlphaCube</platform></app>",
        encoding="utf-8",
    )


def _project(tmp_path: Path, asset_path: str) -> Path:
    project = tmp_path / "proyecto"
    (project / ".mexf").mkdir(parents=True)
    (project / "assets").mkdir()
    (project / "assets" / "a.txt").write_text("hola", encoding="utf-8")
    (project / ".mexf" / "main.mexf").write_text(
        "format: mexf\n"
        "version: 1\n"
        "metadata:\n"
        "  id: com.example.demo\n"
        "  name: Demo\n"
        "  version: '1.0'\n"
        "assets:\n"
        f"  - path: {asset_path!r}\n",
        encoding="utf-8",
    )
    return project


@pytest.mark.parametrize(
    "path",
    [
        "/etc/passwd",
        "/tmp/proyecto/assets/a.txt",
        "C:/proyecto/assets/a.txt",
        "C:assets/a.txt",
        "\\\\servidor\\recurso\\a.txt",
        "\\assets\\a.txt",
    ],
)
def test_absolute_or_drive_paths_are_detected(path):
    assert is_absolute_asset_path(path)


@pytest.mark.parametrize(
    "path", ["assets/a.txt", "assets\\a.txt", "./assets/a.txt", "a.txt", ""]
)
def test_relative_paths_are_not_detected(path):
    assert not is_absolute_asset_path(path)


def test_validation_rejects_an_absolute_asset(tmp_path):
    project = _project(tmp_path, str(tmp_path / "proyecto" / "assets" / "a.txt"))
    data = {
        "format": "mexf",
        "version": 1,
        "metadata": {"id": "demo", "name": "Demo", "version": "1.0"},
        "assets": [{"path": "/etc/passwd"}],
    }
    diagnostics = validate_mexf(data, project_root=project)
    assert any("ruta absoluta" in item.message for item in diagnostics)


def test_validation_accepts_a_relative_asset(tmp_path):
    project = _project(tmp_path, "assets/a.txt")
    data = {
        "format": "mexf",
        "version": 1,
        "metadata": {"id": "demo", "name": "Demo", "version": "1.0"},
        "assets": [{"path": "assets/a.txt"}],
    }
    assert validate_mexf(data, project_root=project) == []


def test_parse_surfaces_the_absolute_asset_reason(tmp_path):
    project = _project(tmp_path, str(tmp_path / "proyecto" / "assets" / "a.txt"))
    with pytest.raises(MexfError) as excinfo:
        parse_mexf(project / ".mexf" / "main.mexf", project_root=project)
    assert "ruta absoluta" in str(excinfo.value)


def test_staging_rejects_an_absolute_asset_without_rewriting_it(tmp_path):
    project = _project(tmp_path, "assets/a.txt")
    asset = project / "assets" / "a.txt"
    before = asset.stat().st_mtime_ns
    staging = tmp_path / "staging"

    with pytest.raises(MexfCompileError):
        _stage_assets(project, staging, {"assets": [{"path": str(asset)}]})

    assert asset.read_text(encoding="utf-8") == "hola"
    assert asset.stat().st_mtime_ns == before
    assert not staging.exists() or not any(staging.rglob("*"))


def test_relative_asset_is_staged_with_its_content(tmp_path):
    project = _project(tmp_path, "assets/a.txt")
    staging = tmp_path / "staging"

    _stage_assets(project, staging, {"assets": [{"path": "assets/a.txt"}]})

    staged = [path for path in staging.rglob("a.txt")]
    assert len(staged) == 1
    assert staged[0].read_text(encoding="utf-8") == "hola"


def test_compile_refuses_an_absolute_asset_before_writing_output(tmp_path):
    project = _project(tmp_path, str(tmp_path / "proyecto" / "assets" / "a.txt"))
    _details(project)
    output = tmp_path / "demo.asksome"

    with pytest.raises(MexfCompileError) as excinfo:
        compile_mexf_project(project, output)

    assert "ruta absoluta" in str(excinfo.value)
    assert not output.exists()
