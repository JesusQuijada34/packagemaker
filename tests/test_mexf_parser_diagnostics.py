"""El rechazo de un ``.mexf`` debe decir qué falta.

``parse_mexf`` respondía «Formato .mexf desconocido; se esperaba YAML v1 o JSON
legacy» a cualquier documento que no encajara: un YAML con una llave sin
cerrar, uno al que le faltaba ``version: 1`` y un archivo vacío daban el mismo
mensaje. Al editar un ``.mexf`` a mano no había forma de saber qué corregir, y
el error salía igual en ``--shell-plan``, ``--compile-mexf`` y ``--debug-mexf``.
"""

import json
from pathlib import Path

import pytest

from lib import mexf_parser
from lib.mexf_parser import (
    MexfError,
    detect_mexf_format,
    parse_mexf,
    validate_mexf,
)
from lib.mexf_shell import load_shell_plan


def _reason(tmp_path: Path, name: str, text: str) -> str:
    source = tmp_path / name
    source.write_text(text, encoding="utf-8")
    assert detect_mexf_format(source) == "unknown"
    with pytest.raises(MexfError) as excinfo:
        parse_mexf(source)
    message = str(excinfo.value)
    assert message.startswith("Formato .mexf desconocido")
    return message


def test_invalid_yaml_names_the_line_and_column(tmp_path):
    message = _reason(tmp_path, "roto.mexf", "format: mexf\nmetadata: [1, 2\n")
    assert "YAML no válido" in message
    assert "línea 3" in message


def test_missing_format_is_named(tmp_path):
    message = _reason(tmp_path, "sinformato.mexf", "version: 1\nmetadata: {}\n")
    assert "falta `format: mexf`" in message


def test_another_format_value_is_shown(tmp_path):
    message = _reason(tmp_path, "otro.mexf", "format: json\nversion: 1\n")
    assert "`format: json`" in message
    assert "`format: mexf`" in message


def test_missing_version_is_named(tmp_path):
    message = _reason(tmp_path, "sinversion.mexf", "format: mexf\nmetadata: {}\n")
    assert "falta `version: 1`" in message


def test_quoted_version_explains_it_is_text(tmp_path):
    message = _reason(tmp_path, "concomillas.mexf", "format: mexf\nversion: '1'\n")
    assert "es texto" in message
    assert "sin comillas" in message


def test_empty_document_is_named(tmp_path):
    message = _reason(tmp_path, "vacio.mexf", "")
    assert "vacío" in message


def test_non_mapping_root_is_named(tmp_path):
    message = _reason(tmp_path, "lista.mexf", "- uno\n- dos\n")
    assert "objeto YAML" in message
    assert "list" in message


def test_valid_document_still_parses(tmp_path):
    source = tmp_path / "bueno.mexf"
    source.write_text(
        "format: mexf\nversion: 1\nmetadata:\n  id: com.example.demo\n"
        "  name: Demo\n  version: '1.0'\n",
        encoding="utf-8",
    )
    assert detect_mexf_format(source) == "yaml-v1"
    document = parse_mexf(source)
    assert document.metadata["id"] == "com.example.demo"


def test_compiler_surfaces_the_reason(tmp_path):
    """El motivo llega al usuario a través del compilador, sin traceback."""
    from lib.mexf_compiler import MexfCompileError, compile_mexf_project

    project = tmp_path / "proyecto"
    (project / ".mexf").mkdir(parents=True)
    (project / ".mexf" / "main.mexf").write_text(
        "format: mexf\nmetadata: {}\n", encoding="utf-8"
    )
    (project / "details.xml").write_text(
        "<app><publisher>P</publisher><app>a</app><version>v1.0</version>"
        "<platform>AlphaCube</platform></app>",
        encoding="utf-8",
    )
    with pytest.raises(MexfCompileError) as excinfo:
        compile_mexf_project(project, tmp_path / "out.asksome")
    assert "falta `version: 1`" in str(excinfo.value)


def _metadata_diagnostic(metadata: dict) -> str:
    data = {"format": "mexf", "version": 1, "metadata": metadata}
    messages = [item.message for item in validate_mexf(data) if item.path.startswith("metadata.")]
    assert messages, "se esperaba un diagnóstico de metadata"
    return messages[0]


def test_numeric_metadata_version_is_not_reported_as_missing():
    """``version: 1.0`` sin comillas se lee como número, no como campo ausente.

    El mensaje decía «metadata.version es obligatorio» aunque el campo estaba
    escrito: no había forma de saber que el problema eran las comillas.
    """
    message = _metadata_diagnostic({"id": "com.example.demo", "name": "Demo", "version": 1.0})
    assert "obligatorio" not in message
    assert "comillas" in message
    assert "número 1.0" in message


def test_numeric_metadata_id_is_reported_with_its_type():
    message = _metadata_diagnostic({"id": 123, "name": "Demo", "version": "1.0"})
    assert "metadata.id" in message
    assert "número 123" in message


def test_missing_metadata_field_is_still_reported_as_mandatory():
    message = _metadata_diagnostic({"name": "Demo", "version": "1.0"})
    assert message == "metadata.id es obligatorio."


def test_blank_metadata_field_is_reported_as_empty():
    message = _metadata_diagnostic({"id": "  ", "name": "Demo", "version": "1.0"})
    assert message == "metadata.id no puede estar vacío."


def test_valid_metadata_has_no_diagnostics():
    data = {
        "format": "mexf",
        "version": 1,
        "metadata": {"id": "com.example.demo", "name": "Demo", "version": "1.0"},
    }
    assert validate_mexf(data) == []


def _without_pyyaml(monkeypatch):
    monkeypatch.setattr(mexf_parser, "yaml", None)


def test_canonical_json_document_parses_without_pyyaml(tmp_path, monkeypatch):
    """El ``main.mexf`` que escribe el empaquetador es JSON y no necesita PyYAML."""
    _without_pyyaml(monkeypatch)
    source = tmp_path / "main.mexf"
    source.write_text(
        json.dumps(
            {
                "format": "mexf",
                "version": 1,
                "metadata": {"id": "a.b", "name": "Demo", "version": "1.0"},
            }
        ),
        encoding="utf-8",
    )
    document = parse_mexf(source)
    assert document.source_format == "yaml-v1"
    assert document.metadata["id"] == "a.b"


def test_yaml_document_without_pyyaml_names_the_missing_dependency(tmp_path, monkeypatch):
    _without_pyyaml(monkeypatch)
    source = tmp_path / "main.mexf"
    source.write_text(
        "format: mexf\nversion: 1\nmetadata:\n  id: a.b\n  name: Demo\n  version: '1.0'\n",
        encoding="utf-8",
    )
    with pytest.raises(MexfError) as excinfo:
        parse_mexf(source)
    assert "PyYAML" in str(excinfo.value)


CANONICAL_JSON_SOURCE = json.dumps(
    {
        "format": "mexf",
        "version": 1,
        "metadata": {"id": "a.b", "name": "Demo", "version": "1.0"},
    }
)


def test_editor_lint_reads_a_canonical_json_document_without_pyyaml(monkeypatch):
    """El editor valida el JSON canónico sin PyYAML (R-6d4a8f31)."""
    _without_pyyaml(monkeypatch)
    from lib import mexf_editor

    monkeypatch.setattr(mexf_editor, "yaml", None)
    assert mexf_editor.lint_source(CANONICAL_JSON_SOURCE) == []
    assert mexf_editor.is_valid_source(CANONICAL_JSON_SOURCE)


def test_editor_lint_names_pyyaml_only_for_yaml_text(monkeypatch):
    _without_pyyaml(monkeypatch)
    from lib import mexf_editor

    monkeypatch.setattr(mexf_editor, "yaml", None)
    issues = mexf_editor.lint_source("format: mexf\nversion: 1\nmetadata: {}\n")
    assert len(issues) == 1
    assert "PyYAML" in issues[0].message


def test_editor_compile_builds_asksome_from_json_without_pyyaml(tmp_path, monkeypatch):
    """Compilar desde el editor no puede depender de PyYAML con un documento JSON."""
    _without_pyyaml(monkeypatch)
    from lib import mexf_editor
    from lib.blindcubeEngine.asksome_format import verify_asksome

    monkeypatch.setattr(mexf_editor, "yaml", None)
    output = mexf_editor.compile_source(CANONICAL_JSON_SOURCE, tmp_path / "editor.asksome")
    assert output.is_file()
    assert verify_asksome(output)["metadata"]["id"] == "a.b"


def test_shell_plan_reads_a_canonical_json_document_without_pyyaml(tmp_path, monkeypatch):
    _without_pyyaml(monkeypatch)
    source = tmp_path / "main.mexf"
    source.write_text(
        json.dumps(
            {
                "format": "mexf",
                "version": 1,
                "metadata": {"id": "a.b", "name": "Demo", "version": "1.0"},
            }
        ),
        encoding="utf-8",
    )
    plan = load_shell_plan(source)
    assert plan.identifier == "a.b"
    assert plan.name == "Demo"
