# -*- coding: utf-8 -*-
"""Regresiones de las pruebas previas y de la inyección del .env (Fase 1.4)."""

import json
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def test_discover_scripts_finds_root_and_source(tmp_path):
    from lib.blindcubeEngine.build_preflight import discover_scripts

    (tmp_path / "app.py").write_text("print(1)\n", encoding="utf-8")
    (tmp_path / "source").mkdir()
    (tmp_path / "source" / "helper.py").write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "venv").mkdir()
    (tmp_path / "venv" / "ignored.py").write_text("x = 1\n", encoding="utf-8")

    names = [p.name for p in discover_scripts(tmp_path)]
    assert names == ["app.py", "helper.py"]


def test_discover_scripts_ignores_ancestor_names(tmp_path):
    """Un proyecto bajo ``build/`` o ``dist/`` no se queda sin guiones."""
    from lib.blindcubeEngine.build_preflight import discover_scripts

    project = tmp_path / "build" / "dist" / "proyecto"
    project.mkdir(parents=True)
    (project / "app.py").write_text("print(1)\n", encoding="utf-8")
    (project / "build").mkdir()
    (project / "build" / "generated.py").write_text("x = 1\n", encoding="utf-8")

    names = [p.name for p in discover_scripts(project)]
    assert names == ["app.py"]


def test_syntax_check_passes_on_valid_scripts(tmp_path):
    from lib.blindcubeEngine.build_preflight import check_syntax

    script = tmp_path / "ok.py"
    script.write_text("def f():\n    return 1\n", encoding="utf-8")
    result = check_syntax([script])
    assert result.ok


def test_syntax_check_reports_line_and_message(tmp_path):
    from lib.blindcubeEngine.build_preflight import check_syntax

    script = tmp_path / "broken.py"
    script.write_text("def f(:\n", encoding="utf-8")
    result = check_syntax([script])
    assert not result.ok
    assert "broken.py:1" in result.detail


def test_syntax_check_without_scripts_is_not_a_failure(tmp_path):
    from lib.blindcubeEngine.build_preflight import check_syntax

    assert check_syntax([]).ok


def test_offscreen_check_detects_import_errors(tmp_path):
    from lib.blindcubeEngine.build_preflight import check_offscreen

    script = tmp_path / "boom.py"
    script.write_text("import modulo_que_no_existe\n", encoding="utf-8")
    result = check_offscreen([script], timeout=30)
    assert not result.ok
    assert "boom.py" in result.detail


def test_offscreen_check_accepts_clean_script(tmp_path):
    from lib.blindcubeEngine.build_preflight import check_offscreen

    script = tmp_path / "fine.py"
    script.write_text("print('ok')\n", encoding="utf-8")
    assert check_offscreen([script], timeout=30).ok


def test_offscreen_check_skips_infra_scripts(tmp_path):
    """Los auxiliares reservados no son aplicaciones: no se ejecutan (R-8f3a6d21)."""
    from lib.blindcubeEngine.build_preflight import check_offscreen, executable_scripts

    app = tmp_path / "app.py"
    app.write_text("print('ok')\n", encoding="utf-8")
    updater = tmp_path / "updater.py"
    updater.write_text("raise SystemExit(3)\n", encoding="utf-8")
    iflapp = tmp_path / "iflapp_format.py"
    iflapp.write_text("raise SystemExit(3)\n", encoding="utf-8")

    assert executable_scripts([app, updater, iflapp]) == [app]
    assert check_offscreen([app, updater, iflapp], timeout=30).ok


def test_offscreen_check_does_not_wait_for_updater_window(tmp_path):
    """El updater de plantilla abre su ventana; el preflight no debe esperarla."""
    from lib.blindcubeEngine.build_preflight import check_offscreen

    updater = tmp_path / "updater.py"
    updater.write_text(
        "import time\nwhile True:\n    time.sleep(0.1)\n", encoding="utf-8"
    )
    started = time.monotonic()
    result = check_offscreen([updater], timeout=30)
    elapsed = time.monotonic() - started

    assert result.ok
    assert elapsed < 5


def test_offscreen_check_still_runs_application_scripts(tmp_path):
    """El filtro no puede tapar un fallo real del punto de entrada."""
    from lib.blindcubeEngine.build_preflight import check_offscreen

    app = tmp_path / "app.py"
    app.write_text("raise SystemExit(3)\n", encoding="utf-8")
    result = check_offscreen([app], timeout=30)
    assert not result.ok
    assert "app.py" in result.detail


def test_preflight_report_aggregates_failures(tmp_path):
    from lib.blindcubeEngine.build_preflight import run_preflight

    (tmp_path / "bad.py").write_text("def f(:\n", encoding="utf-8")
    report = run_preflight(tmp_path, offscreen=False)
    assert not report.ok
    assert len(report.failures) == 1
    assert report.summary()


def test_env_file_found_in_root_and_config(tmp_path):
    from lib.blindcubeEngine.build_preflight import find_env_file

    assert find_env_file(tmp_path) is None
    (tmp_path / "config").mkdir()
    env = tmp_path / "config" / ".env"
    env.write_text("A=1\n", encoding="utf-8")
    assert find_env_file(tmp_path) == env


def test_parse_env_ignores_comments_and_quotes(tmp_path):
    from lib.blindcubeEngine.build_preflight import parse_env_file

    env = tmp_path / ".env"
    env.write_text(
        "# comentario\n\nA=1\nB=\"dos\"\nexport C='tres'\nSIN_IGUAL\n",
        encoding="utf-8",
    )
    assert parse_env_file(env) == {"A": "1", "B": "dos", "C": "tres"}


def test_parse_env_strips_inline_comments(tmp_path):
    """Un comentario en línea no debe viajar dentro del valor (R-3b8e5c72)."""
    from lib.blindcubeEngine.build_preflight import parse_env_file

    env = tmp_path / ".env"
    env.write_text(
        "A=1 # nota\n"
        'B="dos" # nota\n'
        "C='tres'  # nota\n"
        "D=a#b\n"
        'E="a # b"\n'
        "F='valor # literal'\n"
        "G=#solo\n"
        "export H=8 # nota\n",
        encoding="utf-8",
    )
    assert parse_env_file(env) == {
        "A": "1",
        "B": "dos",
        "C": "tres",
        "D": "a#b",
        "E": "a # b",
        "F": "valor # literal",
        "G": "#solo",
        "H": "8",
    }


def test_parse_env_handles_quotes_and_escapes(tmp_path):
    from lib.blindcubeEngine.build_preflight import parse_env_file

    env = tmp_path / ".env"
    env.write_text(
        'A="line\\nbreak"\n'
        'B="tab\\there"\n'
        "C='sin\\nescape'\n"
        "D='a\\'b'\n"
        'E="comillas \\"dobles\\""\n',
        encoding="utf-8",
    )
    assert parse_env_file(env) == {
        "A": "line\nbreak",
        "B": "tab\there",
        "C": "sin\\nescape",
        "D": "a'b",
        "E": 'comillas "dobles"',
    }


def test_parse_env_reads_a_file_saved_with_bom_or_utf16(tmp_path):
    """Un ``.env`` del Bloc de notas entrega las variables reales (R-4d7b1a96)."""
    import codecs

    from lib.blindcubeEngine.build_preflight import parse_env_file

    text = "API_URL=https://example.com\nTOKEN=abc123\n"
    expected = {"API_URL": "https://example.com", "TOKEN": "abc123"}
    cases = {
        "utf-8-bom": codecs.BOM_UTF8 + text.encode("utf-8"),
        "utf-16-le-bom": codecs.BOM_UTF16_LE + text.encode("utf-16-le"),
        "utf-16-be-bom": codecs.BOM_UTF16_BE + text.encode("utf-16-be"),
        "utf-16-le-sin-bom": text.encode("utf-16-le"),
    }
    for name, data in cases.items():
        env = tmp_path / f"{name}.env"
        env.write_bytes(data)
        assert parse_env_file(env) == expected, name


def test_global_payload_carries_every_variable():
    from lib.blindcubeEngine.build_preflight import INJECTION_GLOBAL, build_env_payload

    payload = build_env_payload({"A": "1", "B": "2"}, INJECTION_GLOBAL)
    assert payload["mode"] == "global"
    assert payload["environment"] == {"A": "1", "B": "2"}


def test_custom_payload_only_carries_selected_variables():
    from lib.blindcubeEngine.build_preflight import INJECTION_CUSTOM, build_env_payload

    payload = build_env_payload({"A": "1", "B": "2"}, INJECTION_CUSTOM, ["B"])
    assert payload["environment"] == {"B": "2"}


def test_unknown_injection_mode_is_rejected():
    from lib.blindcubeEngine.build_preflight import build_env_payload

    with pytest.raises(ValueError):
        build_env_payload({"A": "1"}, "inventado")


def test_build_thread_persists_env_payload_into_settings(tmp_path):
    from lib.blindcubeEngine.BuildThread import BuildThread

    thread = BuildThread(
        "acme", "demo", "1.0", "Danenone",
        env_payload={"mode": "global", "environment": {"TOKEN": "x"}},
    )
    settings = tmp_path / "config" / "settings.json"
    settings.parent.mkdir()
    settings.write_text(json.dumps({"build": {"scripts": ["app"]}}), encoding="utf-8")

    thread._persist_env_payload(tmp_path)

    data = json.loads(settings.read_text(encoding="utf-8"))
    assert data["environment"] == {"mode": "global", "environment": {"TOKEN": "x"}}
    assert data["build"] == {"scripts": ["app"]}


def test_build_thread_preflight_can_be_disabled():
    from lib.blindcubeEngine.BuildThread import BuildThread

    assert BuildThread("a", "b", "1.0", "Danenone", preflight=False).preflight is False
    assert BuildThread("a", "b", "1.0", "Danenone").preflight is True


def test_env_dialog_rows_expose_key_and_weight():
    from lib.env_injection_dialog import env_rows

    rows = env_rows(["API_KEY", "DEBUG"])
    assert [row["key"] for row in rows] == ["API_KEY", "DEBUG"]
    assert all(row["checked"] for row in rows)
    assert all(row["weight"] > 0 for row in rows)


def test_app_icon_prefers_app_directory(tmp_path):
    from lib.env_injection_dialog import app_icon_for

    (tmp_path / "app").mkdir()
    icon = tmp_path / "app" / "demo-icon.ico"
    icon.write_bytes(b"\x00")
    assert app_icon_for(tmp_path, "demo") == icon


def test_env_dialog_returns_global_payload(tmp_path):
    pytest.importorskip("PyQt6.QtWidgets")
    from PyQt6.QtWidgets import QApplication, QWidget

    app = QApplication.instance() or QApplication([])
    assert app is not None

    from lib.env_injection_dialog import EnvInjectionDialog

    parent = QWidget()
    dialog = EnvInjectionDialog(parent, {"A": "1", "B": "2"}, tmp_path, "demo")
    dialog._confirm()
    payload = dialog.payload()
    assert payload["mode"] == "global"
    assert payload["environment"] == {"A": "1", "B": "2"}
    dialog.deleteLater()
    parent.deleteLater()


def test_env_dialog_custom_mode_filters_variables(tmp_path):
    pytest.importorskip("PyQt6.QtWidgets")
    from PyQt6.QtWidgets import QApplication, QWidget

    app = QApplication.instance() or QApplication([])
    assert app is not None

    from lib.env_injection_dialog import EnvInjectionDialog

    parent = QWidget()
    dialog = EnvInjectionDialog(parent, {"A": "1", "B": "2"}, tmp_path, "demo")
    dialog._custom_radio.setChecked(True)
    dialog._checks["A"].setChecked(False)
    dialog._confirm()
    payload = dialog.payload()
    assert payload["mode"] == "custom"
    assert payload["environment"] == {"B": "2"}
    dialog.deleteLater()
    parent.deleteLater()


def test_build_flow_asks_env_only_for_external_projects():
    source = (ROOT / "packagemaker.py").read_text(encoding="utf-8")
    start = source.index("def _ask_env_injection")
    body = source[start : source.index("def _build_controls")]
    assert "if not custom_path:" in body
    assert "find_env_file" in body
    assert "ask_env_injection" in body


def test_build_thread_runs_preflight_before_compiling():
    source = (ROOT / "lib" / "blindcubeEngine" / "BuildThread.py").read_text(encoding="utf-8")
    assert source.index("run_preflight") < source.index("compiler = FlangCompiler(")
