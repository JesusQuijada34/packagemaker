# -*- coding: utf-8 -*-
"""La cola de reportes tolera elementos que no son objetos.

``data/report_queue.json`` es un almacén del usuario: puede quedar editado a
mano o con elementos que no son objetos (un número, una cadena, ``null``). Con
una lista así, ``drain``, ``enqueue`` y ``has_pending`` llamaban a ``.get`` y
reventaban con ``AttributeError``, y el envío de un reporte con los pendientes
adjuntos también fallaba. ``_read`` debe quedarse sólo con los objetos.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lib import report_queue  # noqa: E402


@pytest.fixture()
def queue_file(tmp_path, monkeypatch):
    path = tmp_path / "report_queue.json"
    monkeypatch.setattr(report_queue, "_queue_path", lambda: path)
    return path


def _write_queue(path: Path, entries) -> None:
    path.write_text(json.dumps(entries), encoding="utf-8")


def test_pending_keeps_only_objects(queue_file):
    _write_queue(
        queue_file,
        [1, "texto", None, {"title": "ok", "fingerprint": "abc"}],
    )

    assert report_queue.pending() == [{"title": "ok", "fingerprint": "abc"}]
    assert report_queue.count() == 1


def test_has_pending_survives_non_object_entries(queue_file):
    _write_queue(queue_file, [1, None])

    assert report_queue.has_pending("abc") is False


def test_drain_survives_non_object_entries(queue_file):
    _write_queue(
        queue_file,
        [1, {"title": "pendiente", "fingerprint": "abc"}, "texto"],
    )
    sent = []

    def sender(entry):
        sent.append(entry)
        return True

    outcome = report_queue.drain(sender)

    assert outcome == {"sent": 1, "failed": 0}
    assert sent == [{"title": "pendiente", "fingerprint": "abc"}]


def test_enqueue_survives_non_object_entries(queue_file):
    _write_queue(queue_file, [1, "texto", None])

    assert report_queue.enqueue({"title": "nuevo", "fingerprint": "xyz"}) is True
    assert report_queue.count() == 1
    stored = json.loads(queue_file.read_text(encoding="utf-8"))
    assert len(stored) == 1 and stored[0]["title"] == "nuevo"
    assert all(isinstance(item, dict) for item in stored)
