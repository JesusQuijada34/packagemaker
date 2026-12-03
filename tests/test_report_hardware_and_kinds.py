# -*- coding: utf-8 -*-
"""Issue #42: más categorías de reporte y datos de hardware en el entorno."""

import json
import types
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


def test_hardware_labels_use_the_curated_translation_not_the_english_fallback():
    """Las etiquetas de hardware vivían en la raíz y ``env.*`` seguía en inglés."""
    from tools.translations_curated import _ENV_HARDWARE_KEYS, _ENV_HARDWARE_LABELS

    for code, values in _ENV_HARDWARE_LABELS.items():
        path = ROOT / "lang" / f"{code}.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        for key, expected in zip(_ENV_HARDWARE_KEYS, values):
            assert _nested(data, f"env.{key}") == expected, (code, key)
            assert key not in data, f"{path.name}: clave suelta en la raíz: {key}"


def test_windows_machine_and_cpu_prefer_the_registry(monkeypatch):
    """Issue #47: el registro evita el timeout de ``Get-CimInstance``."""
    from lib import report_telemetry

    monkeypatch.setattr(
        report_telemetry, "sys", types.SimpleNamespace(platform="win32")
    )
    values = {
        (r"HARDWARE\DESCRIPTION\System\BIOS", "SystemManufacturer"): "ACME",
        (r"HARDWARE\DESCRIPTION\System\BIOS", "SystemProductName"): "Laptop 1",
        (
            r"HARDWARE\DESCRIPTION\System\CentralProcessor\0",
            "ProcessorNameString",
        ): "Intel Core i5",
    }
    monkeypatch.setattr(
        report_telemetry,
        "_winreg_value",
        lambda path, name: values.get((path, name), ""),
    )
    called = []
    monkeypatch.setattr(
        report_telemetry, "_run_text", lambda *args, **kwargs: called.append(args) or ""
    )

    assert report_telemetry._machine_model() == "ACME Laptop 1"
    assert report_telemetry._cpu_model() == "Intel Core i5"
    assert called == [], "el registro no debe lanzar PowerShell"


def test_windows_hardware_falls_back_to_powershell(monkeypatch):
    from lib import report_telemetry

    monkeypatch.setattr(
        report_telemetry, "sys", types.SimpleNamespace(platform="win32")
    )
    monkeypatch.setattr(report_telemetry, "_winreg_value", lambda path, name: "")

    def fake_run(args, timeout=4.0):
        command = " ".join(str(part) for part in args)
        if "Win32_ComputerSystem" in command:
            return "ACME" if "Manufacturer" in command else "Laptop 2"
        if "Win32_Processor" in command:
            return "AMD Ryzen 5"
        return ""

    monkeypatch.setattr(report_telemetry, "_run_text", fake_run)

    assert report_telemetry._machine_model() == "ACME Laptop 2"
    assert report_telemetry._cpu_model() == "AMD Ryzen 5"


def test_hardware_cache_retries_a_probe_that_returned_empty(monkeypatch):
    from lib import report_telemetry

    monkeypatch.setattr(report_telemetry, "_hardware_cache", {})
    calls = {"cpu": 0}

    def flaky_cpu():
        calls["cpu"] += 1
        return "CPU" if calls["cpu"] > 1 else ""

    monkeypatch.setattr(report_telemetry, "_cpu_model", flaky_cpu)
    for name in (
        "_machine_model",
        "_gpu_model",
        "_total_ram_gb",
        "_screen_resolution",
        "_machine_id",
    ):
        monkeypatch.setattr(report_telemetry, name, lambda: "ok")

    first = report_telemetry._hardware()
    assert "cpu" not in first
    second = report_telemetry._hardware()
    assert second["cpu"] == "CPU"
    assert calls["cpu"] == 2


def test_windows_gpu_prefers_the_registry(monkeypatch):
    """El registro evita el timeout de ``Get-CimInstance`` también en la GPU."""
    from lib import report_telemetry

    monkeypatch.setattr(
        report_telemetry, "sys", types.SimpleNamespace(platform="win32")
    )
    monkeypatch.setattr(
        report_telemetry, "_winreg_subkeys", lambda path: ["0000", "0001", "Properties"]
    )
    descriptions = {
        "0000": "Intel UHD Graphics",
        "0001": "NVIDIA GeForce GTX 1650",
    }
    monkeypatch.setattr(
        report_telemetry,
        "_winreg_value",
        lambda path, name: descriptions.get(path.rsplit("\\", 1)[-1], ""),
    )
    called = []
    monkeypatch.setattr(
        report_telemetry, "_run_text", lambda *args, **kwargs: called.append(args) or ""
    )

    assert report_telemetry._gpu_model() == (
        "Intel UHD Graphics, NVIDIA GeForce GTX 1650"
    )
    assert called == [], "el registro no debe lanzar PowerShell"


def test_windows_gpu_falls_back_to_powershell(monkeypatch):
    from lib import report_telemetry

    monkeypatch.setattr(
        report_telemetry, "sys", types.SimpleNamespace(platform="win32")
    )
    monkeypatch.setattr(report_telemetry, "_winreg_subkeys", lambda path: [])
    timeouts = []

    def fake_run(args, timeout=4.0):
        timeouts.append(timeout)
        return "AMD Radeon RX 550 31.0.12027"

    monkeypatch.setattr(report_telemetry, "_run_text", fake_run)

    assert report_telemetry._gpu_model() == "AMD Radeon RX 550 31.0.12027"
    assert timeouts == [8.0]


def test_about_description_names_blindcube_in_every_catalog():
    root = Path(__file__).resolve().parents[1]
    for path in sorted((root / "lang").glob("*.json")):
        text = json.loads(path.read_text(encoding="utf-8"))["about"]["description"]
        assert "FLARM" not in text, path.name
        assert "BlindCube" in text, path.name
