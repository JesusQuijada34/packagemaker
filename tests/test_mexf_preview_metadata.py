"""Vista previa del instalador de extensiones ``.mexf`` (R-2e9a7c41).

El formato canónico de un ``.mexf`` es el YAML v1 (``format: mexf``,
``version: 1``) que escribe la propia aplicación, pero la vista previa del
diálogo de instalación sólo entendía JSON con las claves en la raíz. Con un
``.mexf`` real no aparecía ni el nombre ni la versión.
"""
import json

import pytest

import packagemaker


YAML_V1 = """\
format: mexf
version: 1
metadata:
  id: com.demo.app
  name: Demo YAML
  version: '2.0'
  description: desde YAML
runtime:
  launcher: argv
"""


def test_preview_reads_the_canonical_yaml_v1_document(tmp_path):
    document = tmp_path / "demo.mexf"
    document.write_text(YAML_V1, encoding="utf-8")

    assert packagemaker._mexf_preview_metadata(document) == {
        "name": "Demo YAML",
        "version": "2.0",
        "description": "desde YAML",
    }


def test_preview_reads_a_yaml_v1_document_saved_with_bom(tmp_path):
    document = tmp_path / "bom.mexf"
    document.write_text(YAML_V1, encoding="utf-8-sig")

    assert packagemaker._mexf_preview_metadata(document)["name"] == "Demo YAML"


def test_preview_reads_a_json_document_saved_with_bom(tmp_path):
    document = tmp_path / "bom-json.mexf"
    document.write_text(
        "\ufeff" + json.dumps({"name": "Demo", "version": "1.0", "description": "detalle"}),
        encoding="utf-8",
    )

    assert packagemaker._mexf_preview_metadata(document)["name"] == "Demo"


def test_preview_reads_the_repository_example():
    from pathlib import Path

    example = Path(packagemaker.__file__).resolve().parent / "example.mexf"
    info = packagemaker._mexf_preview_metadata(example)

    assert info is not None
    assert info["name"] == "Influent Package Maker"
    assert info["description"] == "Archivo de extensiones para Influent Package Maker"


def test_preview_keeps_reading_top_level_json_keys(tmp_path):
    document = tmp_path / "bueno.mexf"
    document.write_text(
        json.dumps({"name": "Demo", "version": "1.0", "description": "detalle"}),
        encoding="utf-8",
    )

    assert packagemaker._mexf_preview_metadata(document) == {
        "name": "Demo",
        "version": "1.0",
        "description": "detalle",
    }


def test_preview_fills_missing_metadata_fields(tmp_path):
    document = tmp_path / "parcial.mexf"
    document.write_text(
        "format: mexf\nversion: 1\nmetadata:\n  id: com.demo\n  name: Sólo nombre\n",
        encoding="utf-8",
    )

    info = packagemaker._mexf_preview_metadata(document)

    assert info["name"] == "Sólo nombre"
    assert info["version"] == "N/A"
    assert info["description"] == "N/A"


@pytest.mark.parametrize("payload", ["", "no-json", "format: mexf\nversion: 1\n"])
def test_preview_returns_none_when_there_is_no_metadata(tmp_path, payload):
    document = tmp_path / "vacio.mexf"
    document.write_text(payload, encoding="utf-8")

    assert packagemaker._mexf_preview_metadata(document) is None
