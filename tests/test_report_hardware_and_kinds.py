# -*- coding: utf-8 -*-
"""Issue #42: más categorías de reporte y datos de hardware en el entorno."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _nested(data, dotted: str):
    value = data
    for part in dotted.split("."):
        value = value[part]
    return value


def test_environment_includes_hardware_identity():
    from lib import report_telemetry

    env = report_telemetry.collect_environment()
    for key in ("machine", "cpu", "gpu", "ram_gb", "screen", "machine_id"):
        assert key in env, key

    machine_id = env["machine_id"]
    assert machine_id == "" or (
        len(machine_id) == 12 and all(c in "0123456789abcdef" for c in machine_id)
    ), machine_id

    table = report_telemetry.environment_markdown(env)
    if env["cpu"]:
        assert env["cpu"] in table
    if machine_id:
        assert machine_id in table


def test_hardware_probes_are_cached(monkeypatch):
    from lib import report_telemetry

    monkeypatch.setattr(report_telemetry, "_hardware_cache", {})
    calls = []

    def fake_machine():
        calls.append(1)
        return "Equipo de prueba"

    monkeypatch.setattr(report_telemetry, "_machine_model", fake_machine)
    first = report_telemetry._hardware()
    second = report_telemetry._hardware()

    assert first is second
    assert len(calls) == 1


def test_report_kinds_include_ui_performance_and_installation():
    from lib.report_page import KIND_KEYS

    assert KIND_KEYS[:3] == ("bug", "crash", "suggestion")
    for kind in ("ui", "performance", "installation"):
        assert kind in KIND_KEYS


def test_every_catalog_translates_the_new_report_kinds():
    keys = ("report.kind.ui", "report.kind.performance", "report.kind.installation")
    catalogs = sorted((ROOT / "lang").glob("*.json"))
    assert catalogs
    for path in catalogs:
        data = json.loads(path.read_text(encoding="utf-8"))
        for key in keys:
            value = _nested(data, key)
            assert value and value != key, (path.name, key, value)


def test_every_catalog_translates_the_hardware_labels():
    keys = (
        "env.machine",
        "env.cpu",
        "env.gpu",
        "env.ram_gb",
        "env.screen",
        "env.machine_id",
    )
    for path in sorted((ROOT / "lang").glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        for key in keys:
            value = _nested(data, key)
            assert value and value != key, (path.name, key, value)
