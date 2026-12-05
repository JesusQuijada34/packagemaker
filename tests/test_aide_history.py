# -*- coding: utf-8 -*-
"""Historial local de AIDE por usuario (R-2e7b9a43, issues #79 y #80)."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lib import aide_history, pm_data  # noqa: E402


@pytest.fixture()
def isolated_data(tmp_path, monkeypatch):
    monkeypatch.setattr(pm_data, "_data_dir", lambda: tmp_path)
    return tmp_path


def test_roundtrip_is_per_user(isolated_data):
    aide_history.save_history([("q1", "a1")], user="Alice")
    aide_history.save_history([("q2", "a2")], user="bob")

    assert aide_history.load_history("alice") == [("q1", "a1")]
    assert aide_history.load_history("BOB") == [("q2", "a2")]
    assert aide_history.load_history("carol") == []


def test_clear_removes_only_that_user(isolated_data):
    aide_history.save_history([("q1", "a1")], user="alice")
    aide_history.save_history([("q2", "a2")], user="bob")

    aide_history.clear_history("alice")

    assert aide_history.load_history("alice") == []
    assert aide_history.load_history("bob") == [("q2", "a2")]


def test_limits_turns_and_characters(isolated_data):
    turns = [(f"p{i}", "r" * (aide_history.MAX_CHARS + 20)) for i in range(80)]
    aide_history.save_history(turns, user="alice")

    restored = aide_history.load_history("alice")

    assert len(restored) == aide_history.MAX_TURNS
    assert all(len(reply) == aide_history.MAX_CHARS for _question, reply in restored)
    assert restored[0][0] == f"p{80 - aide_history.MAX_TURNS}"


def test_corrupt_file_is_ignored(isolated_data):
    aide_history.history_path().write_text("no es json", encoding="utf-8")

    assert aide_history.load_history("alice") == []


def test_malformed_turns_are_skipped(isolated_data):
    payload = {
        "alice": [
            ["buena", "respuesta"],
            ["sin pareja"],
            [1, 2],
            ["otra", "válida"],
        ]
    }
    aide_history.history_path().write_text(
        json.dumps(payload, ensure_ascii=False), encoding="utf-8"
    )

    assert aide_history.load_history("alice") == [
        ("buena", "respuesta"),
        ("otra", "válida"),
    ]


def test_user_key_uses_the_login_or_local(isolated_data, monkeypatch):
    from lib import github_identity

    class Profile:
        login = "Alice"

    monkeypatch.setattr(github_identity, "load_profile", lambda: Profile())
    assert aide_history.user_key() == "alice"

    def broken():
        raise RuntimeError("sin sesión")

    monkeypatch.setattr(github_identity, "load_profile", broken)
    assert aide_history.user_key() == "local"


def test_every_language_has_the_message_status():
    lang_dir = ROOT / "lang"
    catalogs = {
        path.stem: json.loads(path.read_text(encoding="utf-8"))
        for path in lang_dir.glob("*.json")
    }
    assert len(catalogs) == 14
    english = catalogs["en"]["aide"]
    for code, catalog in catalogs.items():
        aide = catalog["aide"]
        for key in ("status_sending", "status_sent"):
            assert aide.get(key), f"{code} no traduce {key}"
        if code != "en":
            assert aide["status_sent"] != english["status_sent"], (
                f"{code} deja el estado en inglés"
            )
