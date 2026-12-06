# -*- coding: utf-8 -*-
"""Issue #132: sin internet la instalación remota se informa como error.

Antes el fallo de ``pip`` por falta de conexión salía como ``[WARN]``. Ahora se
detecta, se registra como ``[ERROR]`` y se compila con el backend embebido y
las dependencias locales (modo de red de uso medido).
"""

import types

import pytest

from lib.blindcubeEngine.build_sandbox import (
    BuildSandbox,
    IsolatedBackend,
    is_network_failure,
    plan_sandbox,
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
    inner = types.SimpleNamespace(
        name="pyinstaller", display_name="PyInstaller", pip_packages=()
    )
    backend = IsolatedBackend(
        inner,
        project_path=tmp_path,
        log_callback=messages.append,
        sandbox_factory=lambda plan: FakeSandbox(),
    )

    assert backend._open_sandbox() is None
    assert messages
    assert messages[0].startswith("[ERROR]")
    assert "uso medido" in messages[0]
