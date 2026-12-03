# -*- coding: utf-8 -*-
"""La validación del token cacheado no bloquea el bucle de eventos.

Issue #57: el reporte `StartupLag` del equipo de dos núcleos dejó
«notificaciones» en 17,29 s. El arranque entraba con la sesión cacheada y
programaba `_resolve_landing_github(quiet=True)` con un `QTimer`; dentro,
`fetch_profile` (10 s) y `fetch_avatar` (15 s) corrían en el hilo de la
interfaz, así que el temporizador del splash no podía dispararse hasta que
GitHub respondía. Estas pruebas fijan el contrato: la red va en un hilo y el
resultado vuelve por señal.
"""

import sys
import threading
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtCore import QTimer  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

import lib.i18n as i18n  # noqa: E402
from lib import pm_data, session_cache  # noqa: E402

_APP = None


def _ensure_app():
    """Qt aborta el proceso si la QApplication se recolecta a mitad de test."""
    global _APP
    if _APP is None:
        _APP = QApplication.instance() or QApplication(sys.argv)
    return _APP


@pytest.fixture(scope="session")
def qt_app():
    app = _ensure_app()
    i18n.i18n.initialize(app, "es")
    return app


@pytest.fixture()
def isolated_session(tmp_path, monkeypatch):
    """Aísla pm.data y la caché cifrada en un directorio temporal."""
    monkeypatch.setattr(pm_data, "_data_dir", lambda: tmp_path)
    monkeypatch.setattr(session_cache, "_data_dir", lambda: tmp_path)
    store = pm_data.PMDataStore(path=tmp_path / "pm.data")
    monkeypatch.setattr(pm_data, "_store", store)
    return store


def test_cached_session_validation_runs_off_the_gui_thread(
    qt_app, isolated_session, monkeypatch
):
    from lib import github_identity
    from lib.github_identity import GitHubProfile

    import packagemaker as pm

    profile = GitHubProfile(login="octocat", name="The Octocat")
    monkeypatch.setattr(github_identity, "restore_cached_session", lambda: profile)
    monkeypatch.setattr(github_identity, "has_cached_session", lambda: True)
    monkeypatch.setattr(github_identity, "load_token", lambda: "ghp_token")
    monkeypatch.setattr(github_identity, "fetch_avatar", lambda *_a, **_k: None)

    fetch_threads = []

    def slow_fetch(token, *, persist=True, **_kwargs):
        fetch_threads.append(threading.current_thread().name)
        time.sleep(0.4)
        return profile

    monkeypatch.setattr(github_identity, "fetch_profile", slow_fetch)

    window = pm.PackageTodoGUI()
    try:
        ticks = []
        QTimer.singleShot(50, lambda: ticks.append(time.perf_counter()))
        started = time.perf_counter()
        window.start_session_gate(lambda: None)
        assert time.perf_counter() - started < 1.0, (
            "la compuerta de sesión no debe esperar a la red"
        )

        # Con la red «esperando» 0,4 s, el bucle de eventos debe seguir vivo:
        # el temporizador de 50 ms tiene que dispararse igualmente.
        deadline = time.perf_counter() + 0.15
        while time.perf_counter() < deadline:
            qt_app.processEvents()
            time.sleep(0.01)

        assert ticks, "el bucle de eventos quedó bloqueado por la validación"
        assert fetch_threads, "la validación no llegó a ejecutarse"
        assert fetch_threads[0] != threading.main_thread().name, (
            "fetch_profile no debe correr en el hilo de la interfaz"
        )
    finally:
        thread = getattr(window, "_session_validation_thread", None)
        if thread is not None:
            thread.join(2.0)
        qt_app.processEvents()
        window.deleteLater()
        qt_app.processEvents()


def test_offline_validation_keeps_the_cached_session(
    qt_app, isolated_session, monkeypatch
):
    from lib import github_identity

    import packagemaker as pm

    cleared = []
    monkeypatch.setattr(
        github_identity, "clear_identity", lambda: cleared.append(True)
    )

    window = pm.PackageTodoGUI()
    try:
        window._on_session_validated(
            {"token": "ghp_token", "profile": None, "offline": True, "error": "sin red"}
        )
        assert not cleared, "sin red no se debe borrar una sesión válida"
    finally:
        window.deleteLater()
        qt_app.processEvents()
