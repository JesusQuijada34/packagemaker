# -*- coding: utf-8 -*-
"""La instalación de ``.iflapp`` en modo gráfico ejecuta su bucle de eventos.

``install_iflapp(..., silent=False)`` creaba la ``QApplication`` y la ventana,
pero el ``app.exec()`` estaba detrás de ``if not QApplication.instance()``, que
nunca era verdadero porque la instancia ya se había creado unas líneas antes.
La función devolvía ``True`` al instante y ``updater.py --install paquete.iflapp``
terminaba sin instalar nada: la ventana desaparecía con el proceso.
"""
import inspect

import pytest

from lib.coreUpdater import installer


class _Signal:
    def __init__(self):
        self._slots = []

    def connect(self, slot):
        self._slots.append(slot)

    def emit(self, *args):
        for slot in list(self._slots):
            slot(*args)


class _FakeApp:
    instance_value = None
    exec_calls = 0

    def __init__(self, *args, **kwargs):
        type(self).instance_value = self

    @classmethod
    def instance(cls):
        return cls.instance_value

    def exec(self):
        type(self).exec_calls += 1
        return 0

    @staticmethod
    def processEvents():
        pass


class _FakeWindow:
    """Ventana que termina la instalación al mostrarse."""

    result = (True, "Instalación completada")

    def __init__(self, iflapp_path, target_dir=None):
        self.iflapp_path = iflapp_path
        self.target_dir = target_dir
        self.finished = _Signal()
        self.shown = False

    def show(self):
        self.shown = True
        if self.result is not None:
            self.finished.emit(*self.result)


@pytest.fixture
def package(tmp_path):
    path = tmp_path / "demo.iflapp"
    path.write_bytes(b"PK\x05\x06" + b"\x00" * 18)
    return path


@pytest.fixture(autouse=True)
def _reset_fakes(monkeypatch):
    _FakeApp.instance_value = None
    _FakeApp.exec_calls = 0
    monkeypatch.setattr(installer, "QApplication", _FakeApp)
    monkeypatch.setattr(installer, "HAS_LEVIATHAN", False)


def test_gui_install_runs_the_event_loop_and_reports_the_result(monkeypatch, package, tmp_path):
    monkeypatch.setattr(installer, "IFLAPPInstallerWindow", _FakeWindow)

    ok, message = installer.install_iflapp(str(package), str(tmp_path / "out"), silent=False)

    assert _FakeApp.exec_calls == 1, "sin app.exec() la ventana muere al salir de la función"
    assert (ok, message) == (True, "Instalación completada")


def test_gui_install_propagates_a_failed_installation(monkeypatch, package, tmp_path):
    class _FailingWindow(_FakeWindow):
        result = (False, "paquete corrupto")

    monkeypatch.setattr(installer, "IFLAPPInstallerWindow", _FailingWindow)

    ok, message = installer.install_iflapp(str(package), str(tmp_path / "out"), silent=False)

    assert (ok, message) == (False, "paquete corrupto")


def test_gui_install_reports_a_window_closed_before_finishing(monkeypatch, package, tmp_path):
    class _ClosedWindow(_FakeWindow):
        result = None

    monkeypatch.setattr(installer, "IFLAPPInstallerWindow", _ClosedWindow)

    ok, message = installer.install_iflapp(str(package), str(tmp_path / "out"), silent=False)

    assert ok is False
    assert message, "un cierre sin resultado no puede anunciarse como instalación correcta"


def test_gui_install_does_not_nest_a_second_event_loop(monkeypatch, package, tmp_path):
    existing = _FakeApp()
    _FakeApp.instance_value = existing
    monkeypatch.setattr(installer, "IFLAPPInstallerWindow", _FakeWindow)

    ok, message = installer.install_iflapp(str(package), str(tmp_path / "out"), silent=False)

    assert _FakeApp.exec_calls == 0, "la ventana ajena no debe abrir un segundo bucle"
    assert ok is True
    assert message


def test_splash_uses_the_leviathan_api(monkeypatch):
    """El splash del updater usaba ``brand``/``tagline``/``duration`` inexistentes."""
    captured = {}

    class _FakeSplash:
        def __init__(self, title="", subtitle=None, logo="", icon_text=None,
                     color="auto", bg_color=None, accent_color=None, is_exit=False,
                     splash_type="LV", parent=None, show_progress=True):
            captured["kwargs"] = dict(
                title=title, subtitle=subtitle, logo=logo, icon_text=icon_text,
                color=color, bg_color=bg_color, accent_color=accent_color,
                is_exit=is_exit, splash_type=splash_type, parent=parent,
                show_progress=show_progress,
            )
            self.launched = False
            self.closed = False

        def launch(self):
            self.launched = True
            return self

        def close(self):
            self.closed = True

    monkeypatch.setattr(installer, "HAS_LEVIATHAN", True)
    monkeypatch.setattr(installer, "InmersiveSplash", _FakeSplash)

    splash = installer._start_splash("Instalando paquete...", "demo.iflapp")

    assert splash is not None and splash.launched
    # Los argumentos deben caber en la firma real del framework vendorizado.
    from lib.leviathan_bridge import framework

    module = framework()
    if module is not None:
        inspect.signature(module.InmersiveSplash.__init__).bind(None, **captured["kwargs"])
