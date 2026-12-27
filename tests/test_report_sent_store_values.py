# -*- coding: utf-8 -*-
"""Almacén de huellas enviadas: valores que no son números (R-6e4a1c87).

``data/report_sent.json`` lo puede editar el usuario. ``record_sent()``
ordenaba sus entradas por el valor con ``sorted(..., key=lambda kv: kv[1])``,
así que una entrada guardada como texto (``"2026-12-01"``), ``null``, una
lista o un objeto lanzaba ``TypeError`` —que no capturaba el ``except (OSError,
ValueError)``— y el vaciado de la cola se detenía después del primer envío.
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
def stores(tmp_path, monkeypatch):
    queue_path = tmp_path / "report_queue.json"
    monkeypatch.setattr(report_queue, "_queue_path", lambda: queue_path)
    return queue_path, queue_path.with_name("report_sent.json")


def _sent(stores):
    queue_path, sent_path = stores
    return json.loads(sent_path.read_text(encoding="utf-8"))


def test_drain_survives_a_sent_store_with_text_values(stores):
    queue_path, sent_path = stores
    sent_path.write_text(json.dumps({"otra": "2026-12-01"}), encoding="utf-8")
    report_queue.enqueue({"title": "a", "fingerprint": "a"})
    report_queue.enqueue({"title": "b", "fingerprint": "b"})

    assert report_queue.drain(lambda entry: True) == {"sent": 2, "failed": 0}
    assert report_queue.count() == 0

    data = _sent(stores)
    assert all(isinstance(value, (int, float)) for value in data.values())
    assert report_queue.already_sent("a") is True
    assert report_queue.already_sent("b") is True
    assert report_queue.already_sent("otra") is True


def test_record_sent_tolerates_values_that_are_not_numbers(stores):
    _, sent_path = stores
    sent_path.write_text(
        json.dumps(
            {
                "texto": "ayer",
                "nulo": None,
                "lista": [1, 2],
                "objeto": {"cuando": 1},
                "numero": 1700000000.0,
            }
        ),
        encoding="utf-8",
    )

    report_queue.record_sent("nueva")

    data = _sent(stores)
    assert all(isinstance(value, (int, float)) for value in data.values())
    for key in ("texto", "nulo", "lista", "objeto", "numero", "nueva"):
        assert key in data


def test_record_sent_keeps_the_two_hundred_most_recent(stores):
    _, sent_path = stores
    previous = {f"vieja-{index}": float(index) for index in range(205)}
    sent_path.write_text(json.dumps(previous), encoding="utf-8")

    report_queue.record_sent("nueva")

    data = _sent(stores)
    assert len(data) == 200
    assert data["nueva"] == max(data.values())
    assert "vieja-0" not in data
