# -*- coding: utf-8 -*-
"""AIDE como chatbot de la base del código (R-8f2e5b13, issue #23).

El reporte pedía «un chatbot parecido a chatgpt» donde se pueda hablar con la
IA sobre el código. Antes la página era un formulario de una sola pregunta con
una única respuesta: cada envío machacaba la anterior y no había conversación.

Estas pruebas fijan el contrato nuevo: cada pregunta y cada respuesta quedan en
la transcripción, la conversación viaja al proveedor en los turnos siguientes y
un fallo no ensucia el historial.
"""

import json
import sys
from pathlib import Path
from unittest import mock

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


@pytest.fixture(autouse=True)
def no_external_aide_requests(request, monkeypatch):
    """Las pruebas de UI no deben abrir sesiones reales ni tocar Copilot."""
    from lib import aide_backend

    if "qt_app" in getattr(request, "fixturenames", ()) or "qt_app" in request.node.fixturenames:
        monkeypatch.setattr(
            aide_backend,
            "ask_async",
            lambda *args, **kwargs: None,
        )
        monkeypatch.setattr(
            aide_backend,
            "availability",
            lambda *args, **kwargs: aide_backend.Availability(False, "test"),
        )


def _make_page():
    from lib.aide_page import AidePage

    return AidePage()


def _answer(text="", ok=True, error="", provider="copilot", model="m", **extra):
    from lib import aide_backend

    return aide_backend.Answer(
        ok, text=text, error=error, provider=provider, model=model, **extra
    )


# --- transcripción ----------------------------------------------------------
def test_question_and_answer_become_two_turns(qt_app, isolated_store):
    page = _make_page()
    try:
        page.prompt_input.setPlainText("¿dónde se compila?")
        page._on_send()
        assert page.transcript.count() == 1, "la pregunta debe quedar visible"
        page._on_answer(_answer("en lib/compilers.py"))
        assert page.transcript.count() == 2
        assert page.history == [("¿dónde se compila?", "en lib/compilers.py")]
        text = page.transcript.plain_text()
        assert "¿dónde se compila?" in text
        assert "lib/compilers.py" in text
    finally:
        page.deleteLater()


def test_second_question_does_not_erase_the_first(qt_app, isolated_store):
    """El fallo original: la respuesta nueva sustituía la anterior."""
    page = _make_page()
    try:
        page.prompt_input.setPlainText("primera")
        page._on_send()
        page._on_answer(_answer("respuesta uno"))
        page.prompt_input.setPlainText("segunda")
        page._on_send()
        page._on_answer(_answer("respuesta dos"))
        text = page.transcript.plain_text()
        assert "primera" in text and "respuesta uno" in text
        assert "segunda" in text and "respuesta dos" in text
    finally:
        page.deleteLater()


def test_follow_up_carries_the_conversation_to_the_provider(
    qt_app, isolated_store, monkeypatch
):
    from lib import aide_backend

    calls = []
    monkeypatch.setattr(
        aide_backend,
        "ask_async",
        lambda message, on_done, **kwargs: calls.append((message, kwargs)),
    )
    page = _make_page()
    try:
        page.prompt_input.setPlainText("uno")
        page._on_send()
        page._on_answer(_answer("respuesta uno"))
        page.prompt_input.setPlainText("dos")
        page._on_send()

        assert calls[0][1]["history"] == []
        assert calls[1][1]["history"] == [("uno", "respuesta uno")]
    finally:
        page.deleteLater()


def test_failed_answer_leaves_the_history_clean(qt_app, isolated_store):
    page = _make_page()
    try:
        page.prompt_input.setPlainText("¿y el blindaje?")
        page._on_send()
        page._on_answer(_answer(ok=False, error="sin red"))

        assert page.history == []
        assert page.transcript.count() == 0
        # La pregunta vuelve al cuadro para reintentar sin reescribirla.
        assert page.prompt_input.toPlainText() == "¿y el blindaje?"
        assert "sin red" in page.status.text()
    finally:
        page.deleteLater()


def test_provider_error_is_not_interpreted_as_html(qt_app, isolated_store):
    from PyQt6.QtCore import Qt

    page = _make_page()
    try:
        page.prompt_input.setPlainText("hola")
        page._on_send()
        page._on_answer(_answer(ok=False, error="fallo <b>del proveedor</b>"))

        assert page.status.textFormat() == Qt.TextFormat.PlainText
        assert "<b>del proveedor</b>" in page.status.text()
    finally:
        page.deleteLater()


def test_model_failure_explains_how_to_fix_it(qt_app, isolated_store):
    """R-6f2a9d17: el usuario debe saber qué modelo elegir (issues #71/#77)."""
    page = _make_page()
    try:
        page.prompt_input.setPlainText("hola")
        page._on_send()
        answer = _answer(ok=False, error='Model "gpt-5.4" is not available')
        answer.error_key = "aide.model_unavailable_hint"
        answer.error_params = {"model": "gpt-5.4"}
        page._on_answer(answer)

        status = page.status.text()
        assert "gpt-5.4" in status
        assert "Ajustes" in status
        assert "not available" not in status
    finally:
        page.deleteLater()


def test_clear_starts_a_new_conversation(qt_app, isolated_store):
    page = _make_page()
    try:
        page.prompt_input.setPlainText("hola")
        page._on_send()
        page._on_answer(_answer("buenas"))
        page.clear_conversation()

        assert page.history == []
        assert page.transcript.count() == 0
        # Sin proveedor configurado el envío sigue deshabilitado, como antes.
        assert not page.send_button.isEnabled()
    finally:
        page.deleteLater()


def test_send_clears_the_prompt_box(qt_app, isolated_store, monkeypatch):
    from lib import aide_backend

    monkeypatch.setattr(aide_backend, "ask_async", lambda *a, **k: None)
    page = _make_page()
    try:
        page.prompt_input.setPlainText("pregunta")
        page._on_send()
        assert page.prompt_input.toPlainText() == ""
    finally:
        page.deleteLater()


def test_busy_send_button_cancels_and_restores_the_prompt(
    qt_app, isolated_store, monkeypatch
):
    from lib import aide_backend

    monkeypatch.setattr(aide_backend, "ask_async", lambda *a, **k: None)
    page = _make_page()
    try:
        page.prompt_input.setPlainText("pregunta")
        page._on_send()
        assert page.send_button.isEnabled()
        assert page.send_button.text() == i18n.tr("cancel")

        page._on_send()

        assert not page._busy
        assert page.prompt_input.toPlainText() == "pregunta"
        assert page.transcript.count() == 0
        assert page.send_button.text() == i18n.tr("aide.send")
    finally:
        page.deleteLater()


# --- transporte -------------------------------------------------------------
class _FakeResponse:
    def __init__(self, payload):
        self._payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self._payload


def test_openai_request_carries_the_history_as_messages():
    from lib import aide_backend

    captured = {}

    def fake_urlopen(request, timeout=None):
        captured["body"] = json.loads(request.data.decode("utf-8"))
        return _FakeResponse(b'{"choices": [{"message": {"content": "ok"}}]}')

    with mock.patch.object(aide_backend.urllib.request, "urlopen", fake_urlopen):
        answer = aide_backend.ask(
            "tercera",
            settings={
                "provider": "openai",
                "endpoint": "https://x/v1",
                "api_key": "k",
                "model": "m",
            },
            history=[("uno", "respuesta uno")],
        )

    assert answer.ok
    messages = captured["body"]["messages"]
    assert [m["role"] for m in messages] == ["system", "user", "assistant", "user"]
    assert messages[1]["content"] == "uno"
    assert messages[2]["content"] == "respuesta uno"
    assert messages[3]["content"] == "tercera"


def test_copilot_prompt_includes_previous_turns():
    from lib import aide_backend

    prompt = aide_backend.compose_prompt("segunda", history=[("primera", "respuesta")])
    assert "primera" in prompt
    assert "respuesta" in prompt
    assert prompt.rindex("segunda") > prompt.rindex("respuesta")


def test_history_block_is_sanitised():
    from lib import aide_backend

    secret = "ghp_" + "a" * 36
    block = aide_backend.build_history_block([(f"token={secret}", "fin")])
    assert secret not in block
    assert "fin" in block


def test_context_is_collected_in_the_background_thread(tmp_path):
    """Recorrer el proyecto no debe ocurrir en el hilo de la GUI (#79/#80)."""
    import threading

    from lib import aide_backend

    (tmp_path / "main.py").write_text("print(1)\n", encoding="utf-8")
    captured = {}
    done = threading.Event()

    def fake_ask(message, **kwargs):
        captured.update(kwargs)
        return aide_backend.Answer(True, text="ok")

    with mock.patch.object(aide_backend, "ask", fake_ask):
        aide_backend.ask_async(
            "hola", lambda _answer: done.set(), context_root=str(tmp_path)
        )
        assert done.wait(5)

    assert "main.py" in captured["files"]


def test_send_asks_the_backend_to_collect_the_context(qt_app, isolated_store, monkeypatch, tmp_path):
    from lib import aide_backend

    isolated_store.set_user("last_project_root", str(tmp_path))
    isolated_store.save()
    captured = {}
    monkeypatch.setattr(
        aide_backend,
        "ask_async",
        lambda message, on_done, **kwargs: captured.update(kwargs),
    )
    page = _make_page()
    try:
        page.context_check.setChecked(True)
        page.prompt_input.setPlainText("hola")
        page._on_send()
        assert captured["context_root"] == str(tmp_path)
        assert "files" not in captured
    finally:
        page.deleteLater()


def test_send_passes_the_real_app_version(qt_app, isolated_store, monkeypatch):
    """R-5f2a9b13: el prompt recibía la clave i18n ``app.version``, no la versión."""
    from lib import aide_backend
    from lib.app_version import read_app_version

    captured = {}
    monkeypatch.setattr(
        aide_backend,
        "ask_async",
        lambda message, on_done, **kwargs: captured.update(kwargs),
    )
    page = _make_page()
    try:
        page.prompt_input.setPlainText("hola")
        page._on_send()
        assert captured["app_version"] == read_app_version()
        assert captured["app_version"] != "app.version"
    finally:
        page.deleteLater()


def test_routing_failure_is_explained_without_the_traceback(qt_app, isolated_store):
    page = _make_page()
    try:
        page.prompt_input.setPlainText("hola")
        page._on_send()
        answer = _answer(ok=False, error="Auto couldn't pick a model")
        answer.error_key = "aide.model_routing"
        page._on_answer(answer)

        status = page.status.text()
        assert "routing" in status.lower() or "modelo" in status.lower()
        assert "Traceback" not in status
    finally:
        page.deleteLater()


def test_assistant_bubbles_render_markdown(qt_app, isolated_store):
    from PyQt6.QtCore import Qt

    page = _make_page()
    try:
        page.prompt_input.setPlainText("hola")
        page._on_send()
        page._on_answer(_answer("**negrita** y `código`"))

        user_bubble = page.transcript._bubbles[0]
        assistant_bubble = page.transcript._bubbles[-1]
        assert user_bubble.textFormat() != Qt.TextFormat.MarkdownText
        assert assistant_bubble.textFormat() == Qt.TextFormat.MarkdownText
        assert "**negrita**" in assistant_bubble.text()
    finally:
        page.deleteLater()


def test_history_survives_a_new_page(qt_app, isolated_store):
    """R-2e7b9a43: la conversación no se pierde al cerrar la aplicación."""
    page = _make_page()
    try:
        page.prompt_input.setPlainText("¿dónde se compila?")
        page._on_send()
        page._on_answer(_answer("en lib/compilers.py"))
    finally:
        page.deleteLater()

    restored = _make_page()
    try:
        assert restored.history == [("¿dónde se compila?", "en lib/compilers.py")]
        assert restored.transcript.count() == 2
        assert "lib/compilers.py" in restored.transcript.plain_text()
    finally:
        restored.deleteLater()


def test_clear_removes_the_saved_history(qt_app, isolated_store):
    page = _make_page()
    try:
        page.prompt_input.setPlainText("hola")
        page._on_send()
        page._on_answer(_answer("buenas"))
        page.clear_conversation()
    finally:
        page.deleteLater()

    restored = _make_page()
    try:
        assert restored.history == []
        assert restored.transcript.count() == 0
    finally:
        restored.deleteLater()


def test_model_selector_lists_the_catalog(qt_app, isolated_store, monkeypatch):
    """Issue #85: el desplegable muestra los modelos que Copilot ofrece."""
    from lib import aide_backend

    callbacks = []
    monkeypatch.setattr(
        aide_backend, "models_async", lambda cb, **kwargs: callbacks.append(cb)
    )
    page = _make_page()
    try:
        assert callbacks, "la página debe pedir el catálogo al abrirse"
        callbacks[0](["gpt-5", "claude-sonnet-4.5"])
        items = [
            page.model_combo.itemText(index)
            for index in range(page.model_combo.count())
        ]
        assert "gpt-5" in items
        assert "claude-sonnet-4.5" in items
        assert page.model_combo.isEditable()
        assert page.model_input is page.model_combo.lineEdit()
    finally:
        page.deleteLater()


def test_rejected_model_refreshes_the_catalog(qt_app, isolated_store, monkeypatch):
    """Issue #85: si el modelo falla, se vuelve a pedir el catálogo."""
    from lib import aide_backend

    callbacks = []
    monkeypatch.setattr(
        aide_backend, "models_async", lambda cb, **kwargs: callbacks.append(cb)
    )
    page = _make_page()
    try:
        page._on_send()
        calls_before = len(callbacks)
        page._on_answer(
            _answer(
                ok=False,
                error="model unavailable",
                error_key="aide.model_unavailable",
            )
        )
        assert len(callbacks) == calls_before + 1
    finally:
        page.deleteLater()


def test_saving_a_new_model_refreshes_the_catalog(qt_app, isolated_store, monkeypatch):
    """Issue #85: al cambiar la configuración se vuelve a pedir el catálogo."""
    from lib import aide_backend

    callbacks = []
    monkeypatch.setattr(
        aide_backend, "models_async", lambda cb, **kwargs: callbacks.append(cb)
    )
    page = _make_page()
    try:
        calls_before = len(callbacks)
        aide_backend.save_settings(aide_model="gpt-5")
        page.refresh_settings()
        assert len(callbacks) == calls_before + 1
        # Sin cambios reales no se repite la consulta.
        page.refresh_settings()
        assert len(callbacks) == calls_before + 1
    finally:
        page.deleteLater()


def test_message_status_is_sending_then_sent_and_never_read(qt_app, isolated_store):
    """Sólo se muestran estados que el proveedor confirma (R-2e7b9a43)."""
    page = _make_page()
    try:
        page.prompt_input.setPlainText("hola")
        page._on_send()
        bubble = page._pending_bubble
        assert page.transcript.status_text(bubble) == "Enviando…"

        page._on_answer(_answer("buenas"))

        assert page.transcript.status_text(bubble) == "Enviado"
        assert "Leído" not in page.transcript.plain_text()
    finally:
        page.deleteLater()
