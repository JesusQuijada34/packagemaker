# -*- coding: utf-8 -*-
"""``data/pm.data`` se sustituye de forma atómica (R-6c3b1e48).

``PMDataStore.save()`` escribía directo sobre el archivo. Si el proceso moría a
mitad (corte de energía, cierre forzado, o un valor que ``json`` no puede
serializar) el archivo quedaba truncado y la sesión siguiente arrancaba con los
valores por defecto: sin preferencias, sin carpeta de proyectos y sin sesión de
GitHub. La escritura pasa por un temporal de la misma carpeta y ``os.replace``.
"""

import json

import pytest

from lib import pm_data


def _store(tmp_path):
    return pm_data.PMDataStore(tmp_path / "pm.data")


def test_save_round_trips_and_leaves_no_temp_file(tmp_path):
    store = _store(tmp_path)
    store.set_user("language", "en")
    assert store.save() is True

    assert pm_data.PMDataStore(tmp_path / "pm.data").get_user("language") == "en"
    leftovers = [p.name for p in tmp_path.iterdir() if p.name != "pm.data"]
    assert leftovers == [], f"quedaron temporales: {leftovers}"


def test_unserializable_value_keeps_the_previous_file(tmp_path):
    store = _store(tmp_path)
    store.set_user("language", "en")
    assert store.save() is True
    before = (tmp_path / "pm.data").read_text(encoding="utf-8")

    store.set_user("imposible", {"un", "conjunto"})
    with pytest.raises(TypeError):
        store.save()

    assert (tmp_path / "pm.data").read_text(encoding="utf-8") == before
    assert json.loads(before)["user"]["language"] == "en"
    assert [p.name for p in tmp_path.iterdir() if p.name != "pm.data"] == []


def test_replace_failure_keeps_the_previous_file(tmp_path, monkeypatch):
    store = _store(tmp_path)
    store.set_user("language", "en")
    assert store.save() is True
    before = (tmp_path / "pm.data").read_text(encoding="utf-8")

    def _boom(*_args, **_kwargs):
        raise OSError("destino bloqueado")

    monkeypatch.setattr(pm_data, "replace_file", _boom)
    store.set_user("language", "fr")
    assert store.save() is False

    assert (tmp_path / "pm.data").read_text(encoding="utf-8") == before
    assert [p.name for p in tmp_path.iterdir() if p.name != "pm.data"] == []


def test_save_uses_a_temp_file_next_to_the_target(tmp_path, monkeypatch):
    store = _store(tmp_path)
    seen = []
    real_replace = pm_data.replace_file

    def _spy(source, destination):
        seen.append((str(source), str(destination)))
        return real_replace(source, destination)

    monkeypatch.setattr(pm_data, "replace_file", _spy)
    assert store.save() is True

    assert len(seen) == 1
    source, destination = seen[0]
    assert destination == str(tmp_path / "pm.data")
    assert source.startswith(str(tmp_path / "pm.data"))
