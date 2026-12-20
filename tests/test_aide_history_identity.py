# -*- coding: utf-8 -*-
"""El historial de AIDE sigue a la cuenta activa (R-4b8c1e72).

La página se construye una sola vez y carga el historial del usuario en ese
momento. Si después se cerraba sesión o se entraba con otra cuenta, la
transcripción seguía mostrando la conversación anterior y el siguiente turno la
guardaba bajo la clave del usuario nuevo: una cuenta veía y heredaba la
conversación de otra.
"""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtWidgets import QApplication  # noqa: E402

import lib.i18n as i18n  # noqa: E402
from lib import pm_data  # noqa: E402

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
def isolated_store(tmp_path, monkeypatch):
    monkeypatch.setattr(pm_data, "_data_dir", lambda: tmp_path)
    store = pm_data.PMDataStore(path=tmp_path / "pm.data")
    monkeypatch.setattr(pm_data, "_store", store)
    return store


@pytest.fixture()
def identity(monkeypatch):
    """Simula la cuenta activa sin tocar la sesión real del equipo."""
    from lib import github_identity

    state = {"login": "alice"}

    def _profile():
        login = state["login"]
        return github_identity.GitHubProfile(
            login=login,
            name=login,
            email="",
            avatar_url="",
            html_url="",
        )

    monkeypatch.setattr(github_identity, "load_profile", _profile)
    return state


@pytest.fixture(autouse=True)
def offline_backend(monkeypatch):
    """La página no debe consultar el catálogo real al construirse."""
    from lib import aide_backend

    monkeypatch.setattr(
        aide_backend, "availability", lambda *a, **k: aide_backend.Availability(False, "test")
    )
    monkeypatch.setattr(aide_backend, "ask_async", lambda *a, **k: None)


def _make_page():
    from lib.aide_page import AidePage

    return AidePage()


def test_switching_account_reloads_the_conversation(qt_app, isolated_store, identity):
    from lib import aide_history

    aide_history.save_history([("pregunta de alice", "respuesta de alice")], user="alice")
    aide_history.save_history([("pregunta de bob", "respuesta de bob")], user="bob")

    page = _make_page()
    try:
        assert page.history == [("pregunta de alice", "respuesta de alice")]

        identity["login"] = "bob"
        page.sync_identity()

        assert page.history == [("pregunta de bob", "respuesta de bob")]
        text = page.transcript.plain_text()
        assert "bob" in text
        assert "alice" not in text
    finally:
        page.deleteLater()


def test_showing_the_page_syncs_the_account(qt_app, isolated_store, identity):
    from lib import aide_history

    aide_history.save_history([("pregunta de alice", "respuesta de alice")], user="alice")

    page = _make_page()
    try:
        identity["login"] = "bob"
        page.show()
        qt_app.processEvents()

        assert page.history == []
        assert page.transcript.count() == 0
        assert "alice" not in page.transcript.plain_text()
    finally:
        page.hide()
        page.deleteLater()


def test_previous_account_turns_are_not_saved_for_the_new_one(
    qt_app, isolated_store, identity
):
    from lib import aide_backend, aide_history

    aide_history.save_history([("pregunta de alice", "respuesta de alice")], user="alice")

    page = _make_page()
    try:
        page.prompt_input.setPlainText("pregunta en vuelo")
        page._on_send()
        assert page._busy is True

        # La sesión cambia mientras la consulta está en vuelo.
        identity["login"] = "bob"
        page.answered.emit(aide_backend.Answer(ok=True, text="respuesta nueva", provider="p", model="m"))

        stored = aide_history.load_history("bob")
        assert stored == [], "los turnos de alice no pueden acabar en la cuenta de bob"
        assert "respuesta nueva" in page.transcript.plain_text()
    finally:
        page.deleteLater()


def test_sync_waits_while_a_request_is_in_flight(qt_app, isolated_store, identity):
    from lib import aide_history

    aide_history.save_history([("pregunta de alice", "respuesta de alice")], user="alice")

    page = _make_page()
    try:
        page.prompt_input.setPlainText("pregunta en vuelo")
        page._on_send()
        identity["login"] = "bob"

        page.sync_identity()

        assert page.history == [("pregunta de alice", "respuesta de alice")]
        assert page._pending_question == "pregunta en vuelo"
    finally:
        page.deleteLater()


def test_new_chat_clears_the_account_on_screen(qt_app, isolated_store, identity):
    from lib import aide_history

    aide_history.save_history([("pregunta de alice", "respuesta de alice")], user="alice")
    aide_history.save_history([("pregunta de bob", "respuesta de bob")], user="bob")

    page = _make_page()
    try:
        identity["login"] = "bob"  # aún no se ha sincronizado la página
        page.clear_conversation()

        assert aide_history.load_history("alice") == []
        assert aide_history.load_history("bob") == [("pregunta de bob", "respuesta de bob")]
    finally:
        page.deleteLater()


def test_login_and_logout_refresh_the_open_page(qt_app, isolated_store, identity):
    """`_refresh_github_card` es la ruta que corre tras entrar o salir."""
    from types import SimpleNamespace

    import packagemaker as pm

    calls = []
    window = SimpleNamespace(
        page_aide=SimpleNamespace(sync_identity=lambda: calls.append("aide"))
    )

    pm.PackageTodoGUI._refresh_github_card(window)

    assert calls == ["aide"]
