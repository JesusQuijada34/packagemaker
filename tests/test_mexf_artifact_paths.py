"""Rutas del artefacto ``.asksome`` derivadas de ``details.xml``.

R-4a6c2e71 (ciclo 412): ``compile_mexf_project()`` construía el nombre del
artefacto por defecto con el ``<app>`` de ``details.xml`` tal cual. Un valor con
separadores o ``..`` guardaba el ``.asksome`` fuera del proyecto
(``../../otro`` → ``<padre>/otro.asksome``) y hacía que la búsqueda del icono
leyera archivos de fuera. Además, un asset con caracteres de control reventaba
``--shell-plan`` con ``ValueError: embedded null character`` en vez de dar un
diagnóstico.
"""
import json
from pathlib import Path

import pytest

from lib.blindcubeEngine.asksome_format import verify_asksome
from lib.mexf_compiler import MexfCompileError, compile_mexf_project
from lib.mexf_parser import MexfError, parse_mexf, validate_mexf

DETAILS_TEMPLATE = """<?xml version="1.0" encoding="UTF-8"?>
<app>
  <publisher>Influent</publisher>
  <app>{app}</app>
  <name>Demo App</name>
  <version>v1.0-25.01-10.00</version>
  <author>JesusQuijada34</author>
  <platform>AlphaCube</platform>
</app>
"""

MAIN_MEXF = """format: mexf
version: 1
metadata:
  id: influent.demo
  name: Demo App
  version: v1.0
runtime:
  launcher: argv
"""


def _make_project(tmp_path: Path, app: str) -> Path:
    root = tmp_path / "proj"
    (root / ".mexf").mkdir(parents=True)
    (root / "details.xml").write_text(
        DETAILS_TEMPLATE.format(app=app), encoding="utf-8"
    )
    (root / ".mexf" / "main.mexf").write_text(MAIN_MEXF, encoding="utf-8")
    return root


def test_default_artifact_stays_inside_project_with_traversal_app(tmp_path):
    root = _make_project(tmp_path, "../../escaped")

    result = compile_mexf_project(root)

    assert result.output.parent == root.resolve()
    assert result.output.name == "escaped.asksome"
    assert result.output.is_file()
    assert not (tmp_path / "escaped.asksome").exists()


def test_default_artifact_uses_single_component_for_nested_app(tmp_path):
    root = _make_project(tmp_path, "sub/demo")

    result = compile_mexf_project(root)

    assert result.output.parent == root.resolve()
    assert result.output.name == "demo.asksome"
    assert not (root / "sub").exists()


def test_default_artifact_falls_back_when_app_has_no_name(tmp_path):
    root = _make_project(tmp_path, "..")

    result = compile_mexf_project(root)

    assert result.output.parent == root.resolve()
    assert result.output.name == "app.asksome"


def test_icon_lookup_does_not_read_outside_the_project(tmp_path):
    root = _make_project(tmp_path, "../../escaped")
    (root / "app").mkdir()
    (tmp_path / "escaped-icon.png").write_bytes(b"icono ajeno")

    result = compile_mexf_project(root)

    assert not verify_asksome(result.output).get("icon")


def test_icon_lookup_still_finds_the_project_icon(tmp_path):
    root = _make_project(tmp_path, "demo")
    (root / "app").mkdir()
    (root / "app" / "app-icon.png").write_bytes(b"icono propio")

    result = compile_mexf_project(root)

    assert verify_asksome(result.output).get("icon")


def _project_with_asset(tmp_path: Path, asset_path: str) -> Path:
    root = _make_project(tmp_path, "demo")
    document = {
        "format": "mexf",
        "version": 1,
        "metadata": {"id": "influent.demo", "name": "Demo App", "version": "v1.0"},
        "assets": [{"path": asset_path}],
    }
    (root / ".mexf" / "main.mexf").write_text(
        json.dumps(document), encoding="utf-8"
    )
    return root


def test_asset_with_control_characters_is_a_diagnostic(tmp_path):
    root = _project_with_asset(tmp_path, "a\u0000b")

    diagnostics = validate_mexf(
        json.loads((root / ".mexf" / "main.mexf").read_text(encoding="utf-8")),
        project_root=root,
    )

    assert [item.path for item in diagnostics] == ["assets[0].path"]
    assert "caracteres de control" in diagnostics[0].message


def test_parse_mexf_reports_control_characters_instead_of_raising_value_error(tmp_path):
    root = _project_with_asset(tmp_path, "a\u0000b")

    with pytest.raises(MexfError) as error:
        parse_mexf(root / ".mexf" / "main.mexf", project_root=root)

    assert "caracteres de control" in str(error.value)


def test_compile_reports_control_characters_instead_of_raising_value_error(tmp_path):
    root = _project_with_asset(tmp_path, "a\u0000b")

    with pytest.raises(MexfCompileError) as error:
        compile_mexf_project(root)

    assert "caracteres de control" in str(error.value)


@pytest.mark.parametrize(
    ("app", "expected"),
    [("../../escaped", "escaped.asksome"), ("sub/demo", "demo.asksome")],
)
def test_build_wrapper_names_the_artifact_with_a_single_component(
    tmp_path, app, expected
):
    from lib.mexf_compiler import MexfCompiler

    root = _make_project(tmp_path, app)
    output = tmp_path / "releases"

    artifact = MexfCompiler(root, output).run()

    assert artifact == output / expected
    assert artifact.parent == output.resolve()
    assert artifact.is_file()
