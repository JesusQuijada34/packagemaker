# -*- coding: utf-8 -*-
"""Cola de reportes: deduplicado, ``--flush-reports`` y reintento al arrancar.

Issue #92 (R-7d4a2b86): un fallo interno que impide abrir la interfaz deja el
reporte encolado. Aquí se prueba que la cola no acumula la misma huella, que
el CLI puede vaciarla sin GUI y que el arranque sólo la reintenta cuando el
usuario lo permite (envío automático activo, red sin restricción y sesión).
"""

from __future__ import annotations

import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lib import github_issue_reporter, report_queue  # noqa: E402


@pytest.fixture()
def queue_file(tmp_path, monkeypatch):
    path = tmp_path / "report_queue.json"
    monkeypatch.setattr(report_queue, "_queue_path", lambda: path)
    return path


def test_enqueue_deduplicates_pending_fingerprint(queue_file):
    entry = {"title": "boom", "description": "d", "fingerprint": "abc"}

    assert report_queue.enqueue(entry) is True
    assert report_queue.enqueue(dict(entry)) is False

    assert report_queue.count() == 1
    assert report_queue.has_pending("abc") is True
    assert report_queue.has_pending("otra") is False


def test_enqueue_skips_already_sent_fingerprint(queue_file, monkeypatch):
    monkeypatch.setattr(
        report_queue, "already_sent", lambda fingerprint: fingerprint == "sent"
    )

    assert report_queue.enqueue({"title": "boom", "fingerprint": "sent"}) is False
    assert report_queue.count() == 0


def test_entries_without_fingerprint_are_not_deduplicated(queue_file):
    assert report_queue.enqueue({"title": "manual", "description": "d"}) is True
    assert report_queue.enqueue({"title": "manual", "description": "d"}) is True
    assert report_queue.count() == 2


def test_concurrent_drains_do_not_send_the_same_entry_twice(queue_file):
    report_queue.enqueue({"title": "t", "fingerprint": "f"})
    sent = []
    barrier = threading.Barrier(2)

    def sender(entry):
        sent.append(entry)
        return True

    def worker():
        barrier.wait()
        report_queue.drain(sender)

    threads = [threading.Thread(target=worker) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert len(sent) == 1
    assert report_queue.count() == 0


def test_drain_records_successful_fingerprints(queue_file):
    """Un reporte encolado y enviado no debe volver a encolarse al arrancar.

    ``crash_capture`` registra la huella cuando envía en directo, pero el
    camino de la cola (``drain``) la descartaba: tras publicar el issue, el
    siguiente arranque veía ``already_sent`` en falso y volvía a encolar el
    mismo tirón de arranque o la misma excepción. El issue recibía un comentario
    nuevo en cada inicio.
    """
    report_queue.enqueue({"title": "t", "fingerprint": "f"})

    assert report_queue.drain(lambda entry: True) == {"sent": 1, "failed": 0}

    assert report_queue.already_sent("f") is True
    assert report_queue.enqueue({"title": "t", "fingerprint": "f"}) is False


def test_drain_keeps_failed_fingerprints_pending(queue_file):
    """Si el envío falla, la huella no puede quedar marcada como enviada."""
    report_queue.enqueue({"title": "t", "fingerprint": "f"})

    assert report_queue.drain(lambda entry: False) == {"sent": 0, "failed": 1}

    assert report_queue.already_sent("f") is False
    assert report_queue.count() == 1


def test_drain_without_fingerprint_still_sends(queue_file):
    """Los reportes manuales no llevan huella y no deben tocarse."""
    report_queue.enqueue({"title": "manual", "description": "d"})

    assert report_queue.drain(lambda entry: True) == {"sent": 1, "failed": 0}
    assert report_queue.count() == 0


def test_report_from_entry_keeps_every_field():
    entry = {
        "title": "t",
        "description": "d",
        "kind": "warning",
        "attachments": [("log.txt", "texto")],
        "environment": {"app_version": "3.2.7"},
        "fingerprint": "f",
        "traceback": "Traceback",
    }

    report = github_issue_reporter.report_from_entry(entry)

    assert report.title == "t"
    assert report.description == "d"
    assert report.kind == "warning"
    assert report.attachments == [("log.txt", "texto")]
    assert report.environment == {"app_version": "3.2.7"}
    assert report.fingerprint == "f"
    assert report.traceback_text == "Traceback"


def test_send_entry_publishes_through_create_issue(monkeypatch):
    seen = {}

    def fake_create(report, token=""):
        seen["report"] = report
        return github_issue_reporter.Result(ok=True, issue_number=7)

    monkeypatch.setattr(github_issue_reporter, "create_issue", fake_create)

    assert github_issue_reporter.send_entry(
        {"title": "t", "description": "d", "fingerprint": "f"}
    )
    assert seen["report"].fingerprint == "f"


def test_send_entry_returns_false_when_the_api_fails(monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("sin red")

    monkeypatch.setattr(github_issue_reporter, "create_issue", boom)

    assert github_issue_reporter.send_entry({"title": "t"}) is False


def test_cli_flag_maps_to_the_flush_action(monkeypatch):
    from lib.cliHandler import CLIHandler

    monkeypatch.setattr(sys, "argv", ["packagemaker.py", "--flush-reports"])
    handler = CLIHandler(base_dir=ROOT)
    action, data, options = handler.get_action(handler.parse())

    assert action == "flush_reports"
    assert data is None
    assert options["compact"] is False


def test_handle_cli_action_dispatches_the_flush(monkeypatch):
    from lib.cliHandler import ReportFlushHelper, handle_cli_action

    calls = []
    monkeypatch.setattr(
        ReportFlushHelper,
        "flush",
        staticmethod(lambda data=None: calls.append(data) or True),
    )

    assert handle_cli_action("flush_reports", None, None) is True
    assert calls == [{}]


def test_flush_without_session_keeps_the_queue(queue_file, monkeypatch, capsys):
    from lib.cliHandler import ReportFlushHelper

    report_queue.enqueue({"title": "t", "fingerprint": "f"})
    monkeypatch.setattr(github_issue_reporter, "has_session", lambda: False)

    assert ReportFlushHelper.flush() is False
    assert report_queue.count() == 1
    assert capsys.readouterr().out.strip()


def test_flush_with_session_drains_the_queue(queue_file, monkeypatch):
    from lib.cliHandler import ReportFlushHelper

    report_queue.enqueue({"title": "t", "fingerprint": "f"})
    monkeypatch.setattr(github_issue_reporter, "has_session", lambda: True)
    monkeypatch.setattr(github_issue_reporter, "send_entry", lambda entry: True)

    assert ReportFlushHelper.flush() is True
    assert report_queue.count() == 0


def test_failed_send_stays_queued(queue_file, monkeypatch):
    from lib.cliHandler import ReportFlushHelper

    report_queue.enqueue({"title": "t", "fingerprint": "f"})
    monkeypatch.setattr(github_issue_reporter, "has_session", lambda: True)
    monkeypatch.setattr(github_issue_reporter, "send_entry", lambda entry: False)

    assert ReportFlushHelper.flush() is False
    assert report_queue.count() == 1


# --- La cola no se vacía antes de enviar (R-5a8d3f72) ----------------------
#
# ``drain()`` llamaba a ``take_all()``: vaciaba ``report_queue.json`` y luego
# enviaba. El reintento del arranque corre en un hilo daemon, así que cerrar la
# ventana a mitad de un envío mata el hilo con la cola ya borrada y los
# reportes pendientes se perdían sin publicarse. Ahora cada entrada se retira
# sólo cuando su envío termina; las que fallan se quedan en el archivo.


def test_crash_during_drain_keeps_the_pending_reports(queue_file):
    report_queue.enqueue({"title": "a", "fingerprint": "a"})
    report_queue.enqueue({"title": "b", "fingerprint": "b"})

    def sender(entry):
        raise SystemExit("proceso terminado a mitad del envío")

    with pytest.raises(SystemExit):
        report_queue.drain(sender)

    assert [e["fingerprint"] for e in report_queue.pending()] == ["a", "b"]


def test_drain_only_removes_the_entry_it_sent(queue_file):
    report_queue.enqueue({"title": "a", "fingerprint": "a"})
    report_queue.enqueue({"title": "b", "fingerprint": "b"})

    def sender(entry):
        report_queue.enqueue({"title": "c", "fingerprint": "c"})
        return entry["fingerprint"] == "a"

    assert report_queue.drain(sender) == {"sent": 1, "failed": 1}
    assert [e["fingerprint"] for e in report_queue.pending()] == ["b", "c"]


def test_drain_skips_an_entry_already_marked_as_sent(queue_file):
    report_queue.enqueue({"title": "a", "fingerprint": "a"})
    report_queue.record_sent("a")

    def sender(entry):  # pragma: no cover - no debe ejecutarse
        raise AssertionError("no debía reenviarse")

    assert report_queue.drain(sender) == {"sent": 0, "failed": 0}
    assert report_queue.count() == 0


def test_flush_queued_reports_skips_without_session(queue_file, monkeypatch):
    import packagemaker as pm

    report_queue.enqueue({"title": "t", "fingerprint": "f"})
    monkeypatch.setattr(github_issue_reporter, "has_session", lambda: False)

    assert pm.flush_queued_reports() == {"sent": 0, "failed": 0}
    assert report_queue.count() == 1


def test_flush_queued_reports_sends_with_session(queue_file, monkeypatch):
    import packagemaker as pm

    report_queue.enqueue({"title": "t", "fingerprint": "f"})
    monkeypatch.setattr(github_issue_reporter, "has_session", lambda: True)
    monkeypatch.setattr(github_issue_reporter, "send_entry", lambda entry: True)

    assert pm.flush_queued_reports() == {"sent": 1, "failed": 0}
    assert report_queue.count() == 0


def test_startup_errors_are_queued_once(queue_file, monkeypatch):
    import packagemaker as pm
    from lib import crash_capture

    monkeypatch.setattr(crash_capture, "auto_report_enabled", lambda: True)

    assert pm.queue_startup_errors(["faltan plantillas"]) is True
    assert pm.queue_startup_errors(["faltan plantillas"]) is False
    assert report_queue.count() == 1
    entry = report_queue.pending()[0]
    assert entry["kind"] == "StartupError"
    assert "faltan plantillas" in entry["description"]


def test_startup_errors_respect_the_auto_report_setting(queue_file, monkeypatch):
    import packagemaker as pm
    from lib import crash_capture

    monkeypatch.setattr(crash_capture, "auto_report_enabled", lambda: False)

    assert pm.queue_startup_errors(["faltan plantillas"]) is False
    assert report_queue.count() == 0


def test_startup_errors_without_errors_do_nothing(queue_file):
    import packagemaker as pm

    assert pm.queue_startup_errors([]) is False
    assert report_queue.count() == 0


class _FakeThread:
    def __init__(self, target=None, name="", daemon=False):
        self.target = target
        self.name = name
        self.daemon = daemon
        self.started = False

    def start(self):
        self.started = True


def _capture_thread(monkeypatch, module):
    created = []

    def factory(*args, **kwargs):
        thread = _FakeThread(*args, **kwargs)
        created.append(thread)
        return thread

    monkeypatch.setattr(module.threading, "Thread", factory)
    return created


def test_startup_flush_is_disabled_by_env(monkeypatch):
    import packagemaker as pm

    monkeypatch.setenv(pm.REPORT_FLUSH_ENV, "0")
    created = _capture_thread(monkeypatch, pm)

    pm._flush_queued_reports_async()

    assert created == []


def test_startup_flush_respects_auto_report_setting(monkeypatch):
    import packagemaker as pm
    from lib import crash_capture

    monkeypatch.delenv(pm.REPORT_FLUSH_ENV, raising=False)
    monkeypatch.setattr(crash_capture, "auto_report_enabled", lambda: False)
    created = _capture_thread(monkeypatch, pm)

    pm._flush_queued_reports_async()

    assert created == []


def test_startup_flush_respects_metered_network(monkeypatch):
    import packagemaker as pm
    from lib import crash_capture, patch_watch

    monkeypatch.delenv(pm.REPORT_FLUSH_ENV, raising=False)
    monkeypatch.setattr(crash_capture, "auto_report_enabled", lambda: True)
    monkeypatch.setattr(
        patch_watch, "resolve_network_mode", lambda *args: patch_watch.NETWORK_METERED
    )
    created = _capture_thread(monkeypatch, pm)

    pm._flush_queued_reports_async()

    assert created == []


def test_startup_flush_runs_in_a_daemon_thread(monkeypatch):
    import packagemaker as pm
    from lib import crash_capture, patch_watch

    monkeypatch.delenv(pm.REPORT_FLUSH_ENV, raising=False)
    monkeypatch.setattr(crash_capture, "auto_report_enabled", lambda: True)
    monkeypatch.setattr(
        patch_watch,
        "resolve_network_mode",
        lambda *args: patch_watch.NETWORK_UNRESTRICTED,
    )
    created = _capture_thread(monkeypatch, pm)

    pm._flush_queued_reports_async()

    assert len(created) == 1
    assert created[0].target is pm.flush_queued_reports
    assert created[0].name == "pm-report-flush"
    assert created[0].daemon is True
    assert created[0].started is True


# --- Escritura atómica de la cola (R-7d4e2a61) ---------------------------
#
# ``_write()`` escribía directo sobre ``report_queue.json``: un proceso que
# muere a mitad (corte de energía, cierre forzado) deja un JSON truncado que
# ``_read()`` interpreta como cola vacía y los reportes pendientes desaparecen
# sin aviso. Ahora se escribe en un temporal y se sustituye con ``os.replace``.


def test_queue_write_leaves_no_temp_file(queue_file):
    assert report_queue.enqueue({"title": "t", "fingerprint": "f"}) is True

    leftovers = [p.name for p in queue_file.parent.iterdir() if p.name != queue_file.name]
    assert leftovers == [], f"quedaron temporales: {leftovers}"


def test_unserializable_entry_keeps_the_previous_queue(queue_file):
    import json

    assert report_queue.enqueue({"title": "primero", "fingerprint": "a"}) is True
    before = queue_file.read_text(encoding="utf-8")

    with pytest.raises(TypeError):
        report_queue.enqueue({"title": "roto", "fingerprint": "b", "extra": {"x"}})

    assert queue_file.read_text(encoding="utf-8") == before
    assert [item["fingerprint"] for item in json.loads(before)] == ["a"]
    assert [p.name for p in queue_file.parent.iterdir() if p.name != queue_file.name] == []


def test_replace_failure_keeps_the_previous_queue(queue_file, monkeypatch):
    assert report_queue.enqueue({"title": "primero", "fingerprint": "a"}) is True
    before = queue_file.read_text(encoding="utf-8")

    def _boom(*_args, **_kwargs):
        raise OSError("destino bloqueado")

    monkeypatch.setattr(report_queue, "replace_file", _boom)
    assert report_queue.enqueue({"title": "segundo", "fingerprint": "b"}) is False

    assert queue_file.read_text(encoding="utf-8") == before
    assert [p.name for p in queue_file.parent.iterdir() if p.name != queue_file.name] == []
