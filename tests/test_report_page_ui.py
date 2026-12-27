# -*- coding: utf-8 -*-
"""UI de la página de Reportes: formulario, validación y envío simulado."""

import sys
import unittest
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtCore import Qt  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

from lib import github_issue_reporter, report_queue  # noqa: E402
from lib.report_page import KIND_KEYS, ReportPage, _environment_html  # noqa: E402

_APP = None


def _ensure_app():
    global _APP
    if _APP is None:
        _APP = QApplication.instance() or QApplication(sys.argv)
    return _APP


@pytest.fixture()
def notifications():
    return []


@pytest.fixture()
def page(notifications):
    _ensure_app()
    widget = ReportPage(
        notifier=lambda kind, title, message: notifications.append((kind, message))
    )
    yield widget
    widget.deleteLater()


def _wait_send(page):
    """Espera al hilo de envío y deja que lleguen sus señales."""
    app = _ensure_app()
    worker = page._worker
    if worker is not None:
        worker.wait(5000)
    for _ in range(5):
        app.processEvents()


@pytest.fixture()
def isolated_queue(tmp_path, monkeypatch):
    path = tmp_path / "queue.json"
    monkeypatch.setattr(report_queue, "_queue_path", lambda: path)
    return path


def test_page_builds_with_all_sections(page):
    assert page.title_input is not None
    assert page.description_input is not None
    assert page.kind_combo.count() == len(KIND_KEYS)
    assert page.send_btn.text()
    assert "PackageMaker" in page.env_label.text()


def test_empty_form_is_rejected(page):
    assert page.build_report() is None
    assert page.feedback.text(), "debe explicar qué falta"


def test_form_without_description_is_rejected(page):
    page.title_input.setText("Algo falla")
    assert page.build_report() is None


def test_valid_form_builds_report(page):
    page.title_input.setText("Algo falla")
    page.description_input.setPlainText("Paso X y ocurre Y")
    page.include_logs.setChecked(False)
    report = page.build_report()
    assert report is not None
    assert report.title == "Algo falla"
    assert report.kind == "bug"
    assert report.environment is not None


def test_kind_combo_selects_report_kind(page):
    page.kind_combo.setCurrentIndex(2)
    page.title_input.setText("Idea")
    page.description_input.setPlainText("Podría añadirse…")
    report = page.build_report()
    assert report.kind == "suggestion"


def test_pending_reports_are_attached_with_their_content(
    page, isolated_queue
):
    """Issue #83: la casilla adjunta los reportes pendientes completos."""
    report_queue.enqueue(
        {
            "title": "ValueError en el arranque",
            "description": "Fallo al leer la configuración.",
            "kind": "crash",
            "traceback": "Traceback (most recent call last):\nValueError: bad",
            "environment": {"app_version": "v3.2.7-26.05-20.13", "os": "Windows"},
            "auto": True,
        }
    )
    page.title_input.setText("Algo falla")
    page.description_input.setPlainText("Paso X y ocurre Y")
    page.include_logs.setChecked(True)
    report = page.build_report()
    names = [name for name, _ in report.attachments]
    assert "reportes_pendientes.txt" in names
    content = dict(report.attachments)["reportes_pendientes.txt"]
    assert "ValueError en el arranque" in content
    assert "Fallo al leer la configuración." in content
    assert "ValueError: bad" in content
    assert "v3.2.7-26.05-20.13" in content


def test_attachment_is_read_with_its_real_encoding(page, tmp_path, monkeypatch):
    """R-4d2b9e71: un adjunto en «Unicode» (UTF-16) llegaba al issue con NUL."""
    from PyQt6.QtWidgets import QFileDialog

    log = tmp_path / "salida.log"
    log.write_bytes("Hola\nlínea dos\n".encode("utf-16"))
    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileName",
        staticmethod(lambda *args, **kwargs: (str(log), "")),
    )
    page._on_attach_clicked()
    assert page._attachment_text == "Hola\nlínea dos\n"
    assert "\x00" not in page._attachment_text


def test_pending_reports_are_not_attached_when_unchecked(
    page, isolated_queue
):
    report_queue.enqueue(
        {"title": "ValueError", "description": "x", "kind": "crash", "auto": True}
    )
    page.title_input.setText("Algo falla")
    page.description_input.setPlainText("Paso X y ocurre Y")
    page.include_logs.setChecked(False)
    report = page.build_report()
    assert all(name != "reportes_pendientes.txt" for name, _ in report.attachments)


def test_send_without_session_does_not_call_api(
    page, notifications, isolated_queue, monkeypatch
):
    calls = []
    monkeypatch.setattr(github_issue_reporter, "has_session", lambda: False)
    monkeypatch.setattr(
        github_issue_reporter, "create_issue", lambda *a, **k: calls.append(1)
    )
    page.title_input.setText("t")
    page.description_input.setPlainText("d")
    page._on_send_clicked()
    assert calls == []
    assert page.feedback.text()
    assert notifications and notifications[-1][0] == "warning"


def test_send_success_clears_form(page, notifications, isolated_queue, monkeypatch):
    monkeypatch.setattr(github_issue_reporter, "has_session", lambda: True)
    monkeypatch.setattr(
        github_issue_reporter,
        "create_issue",
        lambda report, **k: github_issue_reporter.Result(
            ok=True, issue_number=15, url="https://example/15"
        ),
    )
    page.title_input.setText("t")
    page.description_input.setPlainText("d")
    page._on_send_clicked()
    _wait_send(page)
    assert page.title_input.text() == ""
    assert page.feedback.text() == ""
    assert any("15" in message for _kind, message in notifications)


def test_failed_send_is_queued(page, notifications, isolated_queue, monkeypatch):
    monkeypatch.setattr(github_issue_reporter, "has_session", lambda: True)
    monkeypatch.setattr(
        github_issue_reporter,
        "create_issue",
        lambda report, **k: github_issue_reporter.Result(ok=False, error="sin red"),
    )
    page.title_input.setText("t")
    page.description_input.setPlainText("d")
    page._on_send_clicked()
    _wait_send(page)
    assert report_queue.count() == 1
    assert notifications and notifications[-1][0] == "warning"


def test_resend_queue_uses_real_sender(page, notifications, isolated_queue, monkeypatch):
    report_queue.enqueue({"title": "pendiente", "description": "d"})
    sent = []

    def _fake_create(report, **kwargs):
        sent.append(report.title)
        return github_issue_reporter.Result(ok=True, issue_number=3)

    monkeypatch.setattr(github_issue_reporter, "has_session", lambda: True)
    monkeypatch.setattr(github_issue_reporter, "create_issue", _fake_create)
    page._on_resend_queue()
    _wait_send(page)
    assert sent == ["pendiente"]
    assert report_queue.count() == 0
    assert notifications and notifications[-1][0] == "success"


def test_sending_lights_the_action_bar_and_disables_controls(page):
    """Issue #68: la barra muestra el envío y nada puede interrumpirlo."""
    page._set_busy(True)
    try:
        assert page.action_bar.activity_bar.is_active() is True
        assert not page.send_btn.isEnabled()
        assert not page.refresh_btn.isEnabled()
        assert not page.title_input.isEnabled()
        assert not page.description_input.isEnabled()
        assert not page.resend_btn.isEnabled()
        assert not page.discard_btn.isEnabled()
    finally:
        page._set_busy(False)
    assert page.action_bar.activity_bar.is_active() is False
    assert page.send_btn.isEnabled()
    assert page.title_input.isEnabled()


def test_retranslate_keeps_state(page):
    page.title_input.setText("texto escrito")
    page.retranslate()
    assert page.title_input.text() == "texto escrito"


def test_page_uses_two_columns_with_grouped_cards(page):
    """Issue #10: dos columnas para no tener que bajar hasta el formulario."""
    assert page.left_column.indexOf(page.session_card) >= 0
    assert page.left_column.indexOf(page.form_card) >= 0
    assert page.right_column.indexOf(page.queue_card) >= 0
    assert page.right_column.indexOf(page.environment_card) >= 0
    assert page.left_column.count() == 3  # dos tarjetas + stretch
    assert page.right_column.count() == 3


def _settle(widget):
    app = _ensure_app()
    widget.show()
    for _ in range(3):
        app.processEvents()


def test_narrow_page_stacks_columns_and_keeps_margins(page):
    """Issue #31: en ventana normal las dos columnas no caben y el contenido
    se salía del viewport, empujando los márgenes laterales."""
    from PyQt6.QtWidgets import QBoxLayout

    page.resize(690, 640)
    _settle(page)
    viewport = page.scroll.viewport().width()
    body = page.scroll.widget()
    assert viewport > 0
    assert page.columns.direction() == QBoxLayout.Direction.TopToBottom
    assert body.width() <= viewport, "el contenido no debe exceder el viewport"


def test_wide_page_keeps_two_columns(page):
    from PyQt6.QtWidgets import QBoxLayout

    page.resize(1200, 700)
    _settle(page)
    assert page.columns.direction() == QBoxLayout.Direction.LeftToRight
    assert page.scroll.widget().width() <= page.scroll.viewport().width()


def test_environment_is_rendered_as_rich_table(page):
    """Issue #10: la tabla markdown del entorno se muestra enriquecida."""
    text = page.env_label.text()
    assert page.env_label.textFormat() == Qt.TextFormat.RichText
    assert "<table" in text
    assert "PackageMaker" in text
    assert "|---|" not in text


def test_scroll_area_is_transparent_with_visible_scrollbar(page):
    """Issue #10: sin banda de fondo distinta y con scrollbar legible."""
    assert page.scroll.viewport().autoFillBackground() is False
    sheet = page.scroll.styleSheet()
    assert "QScrollBar::handle:vertical" in sheet
    assert "QScrollArea{background:transparent" in sheet


def test_environment_html_escapes_values():
    rendered = _environment_html(
        "| Dato | Valor |\n|---|---|\n| App | <b>inyectado</b> |"
    )
    assert "<table" in rendered
    assert "&lt;b&gt;inyectado&lt;/b&gt;" in rendered


if __name__ == "__main__":
    unittest.main()
