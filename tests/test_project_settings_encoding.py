# -*- coding: utf-8 -*-
"""Un ``config/settings.json`` con BOM o en UTF-16 conserva la configuración.

El archivo lo puede abrir el usuario con un editor: guarda la lista de guiones
que se compilan (``build.scripts``), las variables del ``.env`` y claves
propias. Todos sus lectores usaban ``read_text(encoding="utf-8-sig")``, que
acepta el BOM pero no «Unicode» (UTF-16): el build se detenía con
``UnicodeDecodeError``, el IDE compilaba todos los ``.py`` de la raíz en vez de
los declarados, MoonFix lo reconstruía desde la plantilla y, al guardar la
inyección del ``.env``, el archivo se sustituía por ``{"environment": …}``,
perdiendo el resto de la configuración.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

pytest.importorskip("PyQt6.QtWidgets")

ENCODINGS = ("utf-16", "utf-8-sig")
SETTINGS = {"build": {"scripts": ["app"]}, "custom": {"keep": True}}
ENV_PAYLOAD = {"mode": "global", "environment": {"TOKEN": "x"}}


def _write_settings(path: Path, payload: dict, encoding: str) -> None:
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    if encoding == "utf-16":
        path.write_bytes(text.encode("utf-16"))
    else:
        path.write_bytes(b"\xef\xbb\xbf" + text.encode("utf-8"))


def _project(root: Path) -> Path:
    project = root / "Influent.demo.v1.0.0-26.01-12.00-Danenone"
    (project / "config").mkdir(parents=True)
    (project / "details.xml").write_text(
        "<app><publisher>Influent</publisher><app>demo</app>"
        "<version>v1.0.0</version><platform>Danenone</platform></app>",
        encoding="utf-8",
    )
    (project / "app.py").write_text("print('app')\n", encoding="utf-8")
    (project / "test_app.py").write_text("print('test')\n", encoding="utf-8")
    return project


@pytest.mark.parametrize("encoding", ENCODINGS)
def test_build_keeps_declared_scripts(tmp_path, encoding):
    from lib.blindcubeEngine.BuildThread import FlangCompiler

    project = _project(tmp_path)
    _write_settings(project / "config" / "settings.json", SETTINGS, encoding)

    compiler = FlangCompiler(project, tmp_path / "out")

    assert compiler.scripts_to_compile == ["app"]
    assert not compiler.last_error


@pytest.mark.parametrize("encoding", ENCODINGS)
def test_env_payload_preserves_the_rest_of_the_settings(tmp_path, encoding):
    from lib.blindcubeEngine.BuildThread import BuildThread

    project = _project(tmp_path)
    settings = project / "config" / "settings.json"
    _write_settings(settings, SETTINGS, encoding)
    thread = BuildThread(
        "Influent", "demo", "1.0", "Danenone", preflight=False, env_payload=ENV_PAYLOAD
    )

    thread._persist_env_payload(project)

    raw = settings.read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf")
    data = json.loads(raw.decode("utf-8"))
    assert data["build"] == SETTINGS["build"]
    assert data["custom"] == SETTINGS["custom"]
    assert data["environment"] == ENV_PAYLOAD


def test_env_payload_does_not_overwrite_an_unreadable_settings(tmp_path):
    from lib.blindcubeEngine.BuildThread import BuildThread

    project = _project(tmp_path)
    settings = project / "config" / "settings.json"
    settings.write_bytes(b'{"build": ')
    thread = BuildThread(
        "Influent", "demo", "1.0", "Danenone", preflight=False, env_payload=ENV_PAYLOAD
    )
    messages = []
    thread.progress.connect(messages.append)

    thread._persist_env_payload(project)

    assert settings.read_bytes() == b'{"build": '
    assert any("No se pudo leer config/settings.json" in message for message in messages)


@pytest.mark.parametrize("encoding", ENCODINGS)
def test_ide_only_compiles_the_declared_scripts(tmp_path, encoding):
    from lib.iflapp_ide import find_scripts

    project = _project(tmp_path)
    _write_settings(
        project / "config" / "settings.json", {"build": {"scripts": ["app.py"]}}, encoding
    )

    assert find_scripts(project) == ["app.py"]


@pytest.mark.parametrize("encoding", ENCODINGS)
def test_moonfix_keeps_a_readable_settings(tmp_path, encoding):
    from lib.makeselfEngine.templates import repair_project_from_templates

    project = _project(tmp_path)
    settings = project / "config" / "settings.json"
    _write_settings(settings, SETTINGS, encoding)

    repaired = repair_project_from_templates(
        project, "Influent", "demo", "Demo", "Tester", "Danenone", version_base="1.0"
    )

    assert "config/settings.json" not in repaired["files"]
    from lib.file_ops import read_json_tolerant

    assert read_json_tolerant(settings)["custom"] == SETTINGS["custom"]


def test_moonfix_rebuilds_a_truncated_settings(tmp_path):
    from lib.makeselfEngine.templates import repair_project_from_templates

    project = _project(tmp_path)
    settings = project / "config" / "settings.json"
    settings.write_bytes(b'{"build": ')

    repaired = repair_project_from_templates(
        project, "Influent", "demo", "Demo", "Tester", "Danenone", version_base="1.0"
    )

    assert "config/settings.json" in repaired["files"]
    assert isinstance(json.loads(settings.read_text(encoding="utf-8")), dict)
