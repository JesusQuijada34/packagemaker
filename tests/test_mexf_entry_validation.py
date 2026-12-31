# -*- coding: utf-8 -*-
"""Una entrada mal escrita de la integración de shell se explica, no se pierde.

R-8a5f2c14: ``validate_mexf()`` sólo miraba que ``file_associations``,
``context_menus`` y ``registry`` fueran listas. ``plan_from_document()``
normaliza con ``str()`` y descarta lo que no reconoce, así que una entrada
escrita como texto —o un campo con una lista— desaparecía sin aviso: el
documento declaraba una asociación, ``--shell-plan`` informaba «Asociaciones: 0»
y ``--install-mexf-shell`` daba la instalación por buena sin asociar el tipo de
archivo. Un ``open_command: [1, 2]`` llegaba incluso a escribirse tal cual en el
``Exec=`` del ``.desktop`` instalado.
"""
import json

import pytest

from lib.mexf_editor import lint_source
from lib.mexf_parser import MexfError, parse_mexf, validate_mexf
from lib.mexf_shell import install_file, load_shell_plan

HEADER = (
    "format: mexf\n"
    "version: 1\n"
    "metadata: {id: influent.demo, name: Demo, version: '1.0'}\n"
)


def _write(tmp_path, body: str):
    source = tmp_path / "main.mexf"
    source.write_text(HEADER + body, encoding="utf-8")
    return source


def _messages(tmp_path, body: str):
    source = tmp_path / "main.mexf"
    source.write_text(HEADER + body, encoding="utf-8")
    with pytest.raises(MexfError) as excinfo:
        parse_mexf(source)
    return str(excinfo.value)


def test_entry_written_as_text_is_reported(tmp_path):
    message = _messages(tmp_path, "file_associations:\n  - texto\n")
    assert "file_associations[0]" in message
    assert "objeto YAML" in message


def test_association_without_extension_is_reported(tmp_path):
    message = _messages(
        tmp_path,
        "file_associations:\n  - prog_id: Demo\n    open_command: demo %1\n",
    )
    assert "file_associations[0]" in message
    assert "extension" in message


def test_numeric_extension_names_the_type(tmp_path):
    message = _messages(
        tmp_path,
        "file_associations:\n  - extension: 5\n    open_command: demo %1\n",
    )
    assert "file_associations[0].extension" in message
    assert "número 5" in message


def test_list_open_command_is_reported(tmp_path):
    message = _messages(
        tmp_path,
        "file_associations:\n  - extension: .txt\n    open_command: [1, 2]\n",
    )
    assert "file_associations[0].open_command" in message
    assert "lista" in message


def test_context_menu_without_command_is_reported(tmp_path):
    message = _messages(
        tmp_path,
        "context_menus:\n  - target: file\n    label: Instalar\n",
    )
    assert "context_menus[0]" in message
    assert "command" in message


def test_context_menu_extensions_must_be_a_list(tmp_path):
    message = _messages(
        tmp_path,
        "context_menus:\n"
        "  - target: file\n"
        "    label: Instalar\n"
        "    command: demo %1\n"
        "    extensions: .txt\n",
    )
    assert "context_menus[0].extensions" in message
    assert "lista" in message


def test_context_menu_extension_items_must_be_text(tmp_path):
    message = _messages(
        tmp_path,
        "context_menus:\n"
        "  - target: file\n"
        "    label: Instalar\n"
        "    command: demo %1\n"
        "    extensions: ['.txt', 5]\n",
    )
    assert "context_menus[0].extensions[1]" in message
    assert "número 5" in message


def test_registry_entry_needs_a_path(tmp_path):
    message = _messages(tmp_path, "registry:\n  - root: HKEY_CLASSES_ROOT\n    values: {}\n")
    assert "registry[0]" in message
    assert "path" in message


def test_registry_values_must_be_an_object(tmp_path):
    message = _messages(
        tmp_path,
        "registry:\n  - path: .txt\n    values: [1, 2]\n",
    )
    assert "registry[0].values" in message
    assert "objeto" in message


def test_environment_value_must_be_simple(tmp_path):
    message = _messages(tmp_path, "environments:\n  IPM_HOME: [1, 2]\n")
    assert "environments.IPM_HOME" in message
    assert "lista" in message


def test_empty_environment_value_is_reported(tmp_path):
    message = _messages(tmp_path, "environments:\n  IPM_HOME:\n")
    assert "environments.IPM_HOME" in message
    assert "vacío" in message


def test_empty_registry_value_is_reported(tmp_path):
    message = _messages(
        tmp_path,
        "registry:\n  - path: .txt\n    values:\n      \"\":\n",
    )
    assert "registry[0].values[]" in message
    assert "vacío" in message


def test_empty_optional_fields_are_still_accepted(tmp_path):
    source = _write(
        tmp_path,
        "file_associations:\n"
        "  - extension: .txt\n"
        "    icon:\n"
        "    description:\n"
        "    open_command: demo %1\n"
        "environments:\n"
        "  IPM_HOME: /opt/ipm\n"
        "  IPM_PORT: 8080\n",
    )

    plan = load_shell_plan(source)

    assert [assoc.extension for assoc in plan.associations] == [".txt"]
    assert plan.environments == {"IPM_HOME": "/opt/ipm", "IPM_PORT": "8080"}


def test_valid_document_has_no_diagnostics(tmp_path):
    data = {
        "format": "mexf",
        "version": 1,
        "metadata": {"id": "influent.demo", "name": "Demo", "version": "1.0"},
        "file_associations": [
            {"extension": ".iflapp", "prog_id": "InfluentPackage", "open_command": 'demo "%1"'}
        ],
        "context_menus": [
            {"target": "file", "label": "Instalar", "command": 'demo "%1"', "extensions": [".iflapp"]}
        ],
        "registry": [{"path": ".iflapp", "values": {"": "InfluentPackage"}}],
        "environments": {"IPM_HOME": "/opt/ipm", "IPM_DEBUG": True},
    }

    assert validate_mexf(data) == []


def test_legacy_json_with_text_fields_still_parses(tmp_path):
    source = tmp_path / "legacy.mexf"
    source.write_text(
        json.dumps(
            {
                "version": "1.0",
                "app_name": "Legacy",
                "app_id": "com.example.legacy",
                "extensions": [{"extension": ".iflapp", "open_command": "demo %1"}],
            }
        ),
        encoding="utf-8",
    )

    document = parse_mexf(source)

    assert document.source_format == "legacy-json"
    assert document.data["file_associations"][0]["extension"] == ".iflapp"


def test_nothing_is_installed_for_an_invalid_document(tmp_path):
    source = _write(tmp_path, "file_associations:\n  - texto\n")

    with pytest.raises(MexfError):
        install_file(
            source,
            base_dir=tmp_path / "data",
            config_dir=tmp_path / "config",
            platform_name="linux",
        )

    assert not (tmp_path / "data").exists()


def test_editor_lint_points_at_the_broken_entry():
    issues = lint_source(HEADER + "file_associations:\n  - texto\n")

    assert [issue.message for issue in issues]
    assert any("objeto YAML" in issue.message for issue in issues)
    assert all(issue.line == 4 for issue in issues)
    assert all(issue.severity == "error" for issue in issues)
