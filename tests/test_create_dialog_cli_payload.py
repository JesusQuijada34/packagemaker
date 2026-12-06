# -*- coding: utf-8 -*-
"""El diálogo de creación acepta el payload del CLI (R-7f2c4a91).

``_handle_gui_actions()`` entrega a ``showCreateProjectDialog()`` el diccionario
del CLI. El método llamaba a ``os.path.basename(dict)`` y terminaba en un
``TypeError``; además ignoraba nombre, versión, autor, publisher, descripción y
plataforma, y ``_ejecutarCreacionProyecto()`` forzaba siempre ``Knosthalij``.
"""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

pytest.importorskip("PyQt6.QtWidgets")

import packagemaker as pm  # noqa: E402
import lib.projectNameFormatter as formatter  # noqa: E402

TIMESTAMP = "26.12-06.20"


class _Dialog:
    def __init__(self):
        self.closed = False

    def close(self):
        self.closed = True


def _answers(monkeypatch, answer=1):
    calls = []

    def launch(parent, title, message, mode="info", **kwargs):
        calls.append({"title": title, "message": message, "mode": mode})
        return answer

    monkeypatch.setattr(pm.LeviathanDialog, "launch", staticmethod(launch))
    monkeypatch.setattr(
        formatter.ProjectNameFormatter,
        "get_timestamp",
        staticmethod(lambda: TIMESTAMP),
    )
    return calls


def test_defaults_from_cli_payload():
    defaults = pm._create_project_dialog_defaults(
        {
            "path": "/tmp/proyectos",
            "name": "Mi App",
            "shortname": "mi-app",
            "version": "2.1",
            "author": "JesusQuijada34",
            "publisher": "Acme",
            "description": "Una demo",
            "platform": "linux",
        }
    )

    assert defaults["path"] == "/tmp/proyectos"
    assert defaults["name"] == "Mi App"
    assert defaults["shortname"] == "mi-app"
    assert defaults["version"] == "2.1"
    assert defaults["author"] == "JesusQuijada34"
    assert defaults["publisher"] == "Acme"
    assert defaults["description"] == "Una demo"
    assert defaults["platform"] == "Danenone"


def test_defaults_from_simple_path_keep_the_old_behaviour(tmp_path):
    defaults = pm._create_project_dialog_defaults(str(tmp_path / "Demo"))

    assert defaults["path"] == str(tmp_path / "Demo")
    assert defaults["name"] == "Demo"
    assert defaults["shortname"] == ""
    assert defaults["version"] == "1.0"
    assert defaults["platform"] == "Knosthalij"


def test_dialog_accepts_the_cli_dict_and_prefills_the_fields(monkeypatch):
    from PyQt6.QtWidgets import QLineEdit, QMainWindow, QTextEdit

    captured = {}

    def fake_exec(dialog):
        captured["lineedits"] = [w.text() for w in dialog.findChildren(QLineEdit)]
        captured["textedits"] = [w.toPlainText() for w in dialog.findChildren(QTextEdit)]
        return 0

    monkeypatch.setattr(pm.QDialog, "exec", fake_exec)
    calls = _answers(monkeypatch)

    parent = QMainWindow()
    try:
        pm.PackageTodoGUI.showCreateProjectDialog(
            parent,
            {
                "path": "/tmp/proyectos",
                "name": "Mi App",
                "shortname": "mi-app",
                "version": "2.1",
                "author": "JesusQuijada34",
                "publisher": "Acme",
                "description": "Una demo",
                "platform": "linux",
            },
        )
    finally:
        parent.close()

    assert captured["lineedits"][:4] == [
        "Mi App",
        "2.1",
        "JesusQuijada34",
        "Acme",
    ]
    assert captured["textedits"] == ["Una demo"]
    assert not [call for call in calls if call["mode"] == "error"]


def test_creation_uses_the_cli_platform_and_shortname(tmp_path, monkeypatch):
    calls = _answers(monkeypatch)

    pm.PackageTodoGUI._ejecutarCreacionProyecto(
        object(),
        str(tmp_path),
        "Mi App",
        "1.0.0",
        "JesusQuijada34",
        "Acme",
        "Una demo",
        _Dialog(),
        platform="linux",
        shortname="mi-app",
    )

    folder = tmp_path / f"Acme.mi-app.v1.0.0-{TIMESTAMP}-Danenone"
    assert (folder / "mi-app.py").is_file()
    details = (folder / "details.xml").read_text(encoding="utf-8")
    assert "<platform>Danenone</platform>" in details
    assert "<publisher>Acme</publisher>" in details
    assert calls[-1]["mode"] == "success"


def test_creation_rejects_an_unknown_platform(tmp_path, monkeypatch):
    calls = _answers(monkeypatch)

    pm.PackageTodoGUI._ejecutarCreacionProyecto(
        object(),
        str(tmp_path),
        "Demo",
        "1.0.0",
        "JesusQuijada34",
        "Acme",
        "",
        _Dialog(),
        platform="StoneCube",
    )

    assert [call["mode"] for call in calls] == ["error"]
    assert not list(tmp_path.iterdir())
