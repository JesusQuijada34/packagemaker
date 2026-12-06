# -*- coding: utf-8 -*-
"""Issue #135: la ficha del proyecto bloquea sus acciones durante el build.

Sólo se deshabilitaba el botón «Compilar»; con el hilo en marcha se podía
pulsar otra vez, instalar o borrar la carpeta del proyecto mientras el motor
seguía copiando archivos.
"""

import types

import pytest


class _Button:
    def __init__(self):
        self.enabled = True

    def setEnabled(self, value):  # noqa: N802 - firma de Qt
        self.enabled = value


class _Status:
    def __init__(self):
        self.text = ""

    def setText(self, value):  # noqa: N802 - firma de Qt
        self.text = value


def _harness():
    pytest.importorskip("PyQt6.QtWidgets")
    from lib.projectDetailsDialog import ProjectDetailsDialog

    class Harness:
        def __init__(self):
            self.btn_run = _Button()
            self.btn_install = _Button()
            self.btn_delete = _Button()
            self.btn_uninstall = _Button()
            self.btn_compile = _Button()
            self.lbl_status = _Status()

    harness = Harness()
    for name in ("_build_action_buttons", "_set_building"):
        setattr(
            harness,
            name,
            types.MethodType(getattr(ProjectDetailsDialog, name), harness),
        )
    return harness


def test_building_disables_every_action_button():
    harness = _harness()
    harness._set_building(True, "Compilando")

    assert all(
        not button.enabled
        for button in (
            harness.btn_run,
            harness.btn_install,
            harness.btn_delete,
            harness.btn_uninstall,
            harness.btn_compile,
        )
    )
    assert harness.lbl_status.text == "Compilando"


def test_finishing_re_enables_every_action_button():
    harness = _harness()
    harness._set_building(True, "Compilando")
    harness._set_building(False)

    assert all(
        button.enabled
        for button in (
            harness.btn_run,
            harness.btn_install,
            harness.btn_delete,
            harness.btn_uninstall,
            harness.btn_compile,
        )
    )


def test_compile_action_refuses_a_second_concurrent_build():
    pytest.importorskip("PyQt6.QtWidgets")
    from lib.projectDetailsDialog import ProjectDetailsDialog

    class Harness:
        _building = True

    harness = Harness()
    harness.compile_action = types.MethodType(
        ProjectDetailsDialog.compile_action, harness
    )
    # Si el guardia no corta, se intentaría leer ``pkg`` y lanzaría.
    harness.compile_action()
    assert not hasattr(harness, "build_thread")
