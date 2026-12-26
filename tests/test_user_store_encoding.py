# -*- coding: utf-8 -*-
"""Almacenes locales de usuario guardados con BOM o en UTF-16 (R-3b8e5d14).

``data/report_queue.json`` y ``data/aide_history.json`` se abren con un editor
de texto o llegan de otro equipo, así que pueden estar guardados como «UTF-8
con BOM» o «Unicode» (UTF-16). Leerlos siempre como UTF-8 descartaba el
contenido en silencio y el siguiente guardado lo sobrescribía: la cola perdía
los reportes pendientes y el historial de AIDE perdía las conversaciones de los
demás usuarios.
"""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lib import aide_history, report_queue, patch_watch, update_supervisor  # noqa: E402

#: Codificaciones con las que el Bloc de notas y otros editores de Windows
#: guardan un archivo de texto. ``utf-16-le`` cubre el UTF-16 sin BOM.
ENCODINGS = ("utf-8-sig", "utf-16", "utf-16-le")


@pytest.fixture()
def queue_path(tmp_path, monkeypatch):
    path = tmp_path / "report_queue.json"
    monkeypatch.setattr(report_queue, "_queue_path", lambda: path)
    return path


@pytest.fixture()
def history_path(tmp_path, monkeypatch):
    path = tmp_path / "aide_history.json"
    monkeypatch.setattr(aide_history, "history_path", lambda: path)
    return path


def _write_json(path: Path, payload, encoding: str) -> None:
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding=encoding
    )


@pytest.mark.parametrize("encoding", ENCODINGS)
def test_pending_report_is_read_with_its_real_encoding(queue_path, encoding):
    entry = {
        "title": "[auto] ValueError: fallo",
        "description": "detalle",
        "fingerprint": "huella-1",
    }
    _write_json(queue_path, [entry], encoding)

    assert report_queue.count() == 1
    assert report_queue.pending()[0]["title"] == entry["title"]
    assert report_queue.has_pending("huella-1")


@pytest.mark.parametrize("encoding", ENCODINGS)
def test_enqueue_does_not_discard_pending_reports(queue_path, encoding):
    _write_json(queue_path, [{"title": "viejo", "description": "d"}], encoding)

    assert report_queue.enqueue({"title": "nuevo", "description": "d"}) is True

    titles = [item["title"] for item in report_queue.pending()]
    assert titles == ["viejo", "nuevo"]


@pytest.mark.parametrize("encoding", ENCODINGS)
def test_sent_fingerprints_survive_the_encoding(queue_path, encoding):
    store = queue_path.with_name("report_sent.json")
    _write_json(store, {"huella-1": 1700000000.0}, encoding)

    assert report_queue.already_sent("huella-1") is True

    report_queue.record_sent("huella-2")

    assert report_queue.already_sent("huella-1") is True
    assert report_queue.already_sent("huella-2") is True


def test_corrupt_queue_is_still_ignored(queue_path):
    queue_path.write_text("no es json", encoding="utf-8")

    assert report_queue.count() == 0


@pytest.mark.parametrize("encoding", ENCODINGS)
def test_aide_history_reads_the_real_encoding(history_path, encoding):
    _write_json(history_path, {"alice": [["q1", "a1"]]}, encoding)

    assert aide_history.load_history("alice") == [("q1", "a1")]


@pytest.mark.parametrize("encoding", ENCODINGS)
def test_aide_history_keeps_other_users_when_saving(history_path, encoding):
    _write_json(history_path, {"alice": [["q1", "a1"]]}, encoding)

    aide_history.save_history([("q2", "a2")], user="bob")

    assert aide_history.load_history("alice") == [("q1", "a1")]
    assert aide_history.load_history("bob") == [("q2", "a2")]


def test_aide_history_still_ignores_corrupt_files(history_path):
    history_path.write_text("no es json", encoding="utf-8")

    assert aide_history.load_history("alice") == []


def test_plain_utf8_roundtrip_is_unchanged(queue_path, history_path):
    assert report_queue.enqueue({"title": "uno", "description": "d"}) is True
    aide_history.save_history([("q", "a")], user="alice")

    assert report_queue.count() == 1
    assert aide_history.load_history("alice") == [("q", "a")]
    # El archivo se sigue escribiendo en UTF-8 sin BOM.
    assert not queue_path.read_bytes().startswith(b"\xef\xbb\xbf")
    assert not history_path.read_bytes().startswith(b"\xef\xbb\xbf")


@pytest.fixture()
def patch_state_path(tmp_path):
    return tmp_path / "patch_state.json"


@pytest.mark.parametrize("encoding", ENCODINGS)
def test_patch_state_reads_the_real_encoding(patch_state_path, encoding):
    # ``write_state`` mezcla sobre ``read_state``; si el archivo con BOM o en
    # UTF-16 se leía como ``{}``, el siguiente guardado borraba estas claves.
    _write_json(
        patch_state_path,
        {"applied_commit": "abc1234", "last_check": 1700000000.0},
        encoding,
    )

    state = patch_watch.read_state(patch_state_path)

    assert state["applied_commit"] == "abc1234"
    assert state["last_check"] == 1700000000.0


@pytest.mark.parametrize("encoding", ENCODINGS)
def test_patch_state_write_keeps_previous_keys(patch_state_path, encoding):
    _write_json(
        patch_state_path,
        {"applied_commit": "abc1234", "last_check": 1700000000.0},
        encoding,
    )

    assert patch_watch.write_state({"last_check": 1700003600.0}, patch_state_path) is True

    state = patch_watch.read_state(patch_state_path)
    assert state["applied_commit"] == "abc1234"
    assert state["last_check"] == 1700003600.0


def test_patch_state_still_ignores_corrupt_files(patch_state_path):
    patch_state_path.write_text("no es json", encoding="utf-8")

    assert patch_watch.read_state(patch_state_path) == {}


@pytest.mark.parametrize("encoding", ENCODINGS)
def test_update_report_reads_the_real_encoding(tmp_path, encoding):
    report = tmp_path / "update_report.json"
    _write_json(report, {"added": ["a.py"], "changed": [], "removed": []}, encoding)

    data = update_supervisor.read_report(report)

    assert data["added"] == ["a.py"]


def test_update_report_ignores_corrupt_files(tmp_path):
    report = tmp_path / "update_report.json"
    report.write_text("no es json", encoding="utf-8")

    assert update_supervisor.read_report(report) == {}


def test_update_report_accepts_no_path():
    assert update_supervisor.read_report(None) == {}
