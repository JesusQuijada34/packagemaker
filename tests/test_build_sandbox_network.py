# -*- coding: utf-8 -*-
"""Issue #132: sin internet la instalación remota se informa como error.

Antes el fallo de ``pip`` por falta de conexión salía como ``[WARN]``. Ahora se
detecta, se registra como ``[ERROR]`` y se compila con el backend embebido y
las dependencias locales (modo de red de uso medido).
"""

import types

import pytest

from lib.blindcubeEngine import build_sandbox
from lib.blindcubeEngine.build_sandbox import (
    BuildSandbox,
    IsolatedBackend,
    NETWORK_METERED,
    is_network_failure,
    is_offline_failure,
    plan_sandbox,
    switch_to_metered_mode,
    wrap_backend,
)


@pytest.mark.parametrize(
    "detail",
    [
        "[Errno 11001] getaddrinfo failed",
        "Temporary failure in name resolution",
        "Network is unreachable",
        "Max retries exceeded with url",
        "Could not find a version that satisfies the requirement",
    ],
)
def test_network_markers_are_detected(detail):
    assert is_network_failure(detail) is True


@pytest.mark.parametrize(
    "detail",
    ["ERROR: No matching distribution found for foo==9.9", "permiso denegado"],
)
def test_non_network_failures_are_not_flagged(detail):
    assert is_network_failure(detail) is False


def _sandbox(tmp_path):
    plan = plan_sandbox(tmp_path, backend="pyinstaller")
    plan.interpreter.parent.mkdir(parents=True, exist_ok=True)
    plan.interpreter.write_text("")
    return BuildSandbox(plan)


def test_prepare_marks_a_missing_connection_as_network_error(tmp_path):
    sandbox = _sandbox(tmp_path)
    sandbox._run = types.MethodType(
        lambda self, argv, *, timeout: (False, "[Errno 11001] getaddrinfo failed"),
        sandbox,
    )

    assert sandbox.prepare() is False
    assert sandbox.network_error is True
    assert "sin conexión" in sandbox.last_error


def test_prepare_keeps_other_failures_as_plain_errors(tmp_path):
    sandbox = _sandbox(tmp_path)
    sandbox._run = types.MethodType(
        lambda self, argv, *, timeout: (False, "ERROR: no matching distribution"),
        sandbox,
    )

    assert sandbox.prepare() is False
    assert sandbox.network_error is False
    assert sandbox.last_error.startswith("pip install falló")


def test_missing_connection_is_logged_as_error_and_falls_back(tmp_path):
    class FakeSandbox:
        last_error = "sin conexión a internet para instalar las dependencias"
        network_error = True

        def prepare(self):
            return False

    messages = []
    switched = []
    inner = types.SimpleNamespace(
        name="pyinstaller", display_name="PyInstaller", pip_packages=()
    )
    backend = IsolatedBackend(
        inner,
        project_path=tmp_path,
        log_callback=messages.append,
        sandbox_factory=lambda plan: FakeSandbox(),
        switch_mode=lambda: switched.append(True) or True,
    )

    assert backend._open_sandbox() is None
    assert messages
    assert messages[0].startswith("[ERROR]")
    assert "uso medido" in messages[0]
    assert switched == [True]
    assert "Configuración → Red" in messages[0]


def test_offline_markers_are_stricter_than_network_markers():
    """Un paquete inexistente no debe cambiar la preferencia de red."""
    assert is_offline_failure("[Errno 11001] getaddrinfo failed") is True
    assert is_offline_failure("Temporary failure in name resolution") is True
    assert is_offline_failure("Network is unreachable") is True
    assert is_offline_failure("sin conexión a internet") is True
    assert (
        is_offline_failure("Could not find a version that satisfies the requirement")
        is False
    )
    assert is_offline_failure("ERROR: No matching distribution found") is False


def test_switch_to_metered_mode_persists_the_preference(tmp_path, monkeypatch):
    from lib import pm_data

    store = pm_data.PMDataStore(tmp_path / "pm.data")
    monkeypatch.setattr(pm_data, "get_pm_data", lambda: store)
    assert store.get_user("network_mode") != NETWORK_METERED

    assert switch_to_metered_mode() is True
    assert store.get_user("network_mode") == NETWORK_METERED
    # Una segunda llamada no reescribe ni miente sobre el cambio.
    assert switch_to_metered_mode() is False


def test_switch_to_metered_mode_survives_an_unavailable_store(monkeypatch):
    from lib import pm_data

    def broken():
        raise RuntimeError("sin almacén")

    monkeypatch.setattr(pm_data, "get_pm_data", broken)
    assert switch_to_metered_mode() is False


def test_offline_failure_switches_to_metered_only_when_offline(tmp_path):
    class FakeSandbox:
        def __init__(self, detail):
            self.last_error = detail
            self.network_error = True

        def prepare(self):
            return False

    calls = []

    def backend(detail):
        inner = types.SimpleNamespace(
            name="pyinstaller", display_name="PyInstaller", pip_packages=()
        )
        return IsolatedBackend(
            inner,
            project_path=tmp_path,
            log_callback=lambda _m: None,
            sandbox_factory=lambda plan: FakeSandbox(detail),
            switch_mode=lambda: calls.append(detail) or True,
        )

    backend("[Errno 11001] getaddrinfo failed")._open_sandbox()
    backend("Could not find a version that satisfies the requirement")._open_sandbox()

    assert calls == ["[Errno 11001] getaddrinfo failed"]


def test_offline_failure_switches_the_stored_preference_by_default(
    tmp_path, monkeypatch
):
    """Sin inyección, el backend guarda de verdad el modo de uso medido."""
    from lib import pm_data

    store = pm_data.PMDataStore(tmp_path / "pm.data")
    monkeypatch.setattr(pm_data, "get_pm_data", lambda: store)

    class FakeSandbox:
        last_error = "sin conexión a internet: [Errno 11001] getaddrinfo failed"
        network_error = True

        def prepare(self):
            return False

    inner = types.SimpleNamespace(
        name="pyinstaller", display_name="PyInstaller", pip_packages=()
    )
    messages = []
    backend = IsolatedBackend(
        inner,
        project_path=tmp_path,
        log_callback=messages.append,
        sandbox_factory=lambda plan: FakeSandbox(),
    )

    assert backend._open_sandbox() is None
    assert store.get_user("network_mode") == NETWORK_METERED
    assert "Configuración → Red" in messages[0]


def test_metered_preference_skips_the_sandbox_on_the_next_build(tmp_path, monkeypatch):
    """Tras el cambio, el build siguiente no vuelve a esperar el fallo de pip."""
    from lib import pm_data

    store = pm_data.PMDataStore(tmp_path / "pm.data")
    store.set_user("network_mode", NETWORK_METERED)
    store.save()
    monkeypatch.setattr(pm_data, "get_pm_data", lambda: store)
    monkeypatch.delenv(build_sandbox.DISABLE_ENV, raising=False)

    inner = types.SimpleNamespace(
        name="pyinstaller", display_name="PyInstaller", pip_packages=()
    )
    messages = []
    assert wrap_backend(inner, tmp_path, log_callback=messages.append) is inner
    assert "uso medido" in messages[0].lower()

