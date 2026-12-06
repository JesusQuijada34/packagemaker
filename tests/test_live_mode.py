# -*- coding: utf-8 -*-
"""Issue #43: modo en vivo para el updater, la creación y la compilación."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_should_check_seconds_uses_live_interval(monkeypatch):
    from lib import patch_watch

    monkeypatch.setattr(patch_watch, "last_check", lambda path=None: 1000.0)
    assert not patch_watch.should_check_seconds(60, now=1030.0)
    assert patch_watch.should_check_seconds(60, now=1060.0)
    # El modo normal sigue midiendo en horas.
    assert not patch_watch.should_check(6.0, now=1000.0 + 60)
    assert patch_watch.should_check(6.0, now=1000.0 + 6 * 3600)


def test_live_mode_preference_defaults_to_enabled(monkeypatch):
    import packagemaker as pm

    class _Store:
        def get_user(self, key, default=None):
            assert key == "live_mode"
            return default

    monkeypatch.setattr(pm, "get_pm_data", lambda: _Store())

    class _Window:
        pass

    assert pm.PackageTodoGUI._live_mode_enabled(_Window()) is True


def test_build_progress_stays_in_the_status_bar(monkeypatch):
    """El progreso no se copia bajo el título: los errores largos lo estiraban (#132)."""
    import packagemaker as pm

    class _Label:
        def __init__(self):
            self.text = None
            self.visible = None

        def setText(self, value):  # noqa: N802
            self.text = value

        def setVisible(self, value):  # noqa: N802
            self.visible = value

    class _Bar:
        subtitle_label = _Label()

    class _Reporter:
        def __init__(self):
            self.messages = []

        def progress(self, msg):
            self.messages.append(msg)

    class _Window:
        build_action_bar = _Bar()
        reporter = _Reporter()

        def _live_mode_enabled(self):
            return True

    window = _Window()
    pm.PackageTodoGUI._on_build_progress(window, "Compilando con Nuitka…")

    assert window.reporter.messages == ["Compilando con Nuitka…"]
    assert window.build_action_bar.subtitle_label.text is None
    assert window.build_action_bar.subtitle_label.visible is None


def test_live_mode_keys_exist_in_every_catalog():
    for path in sorted((ROOT / "lang").glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        config = data["config"]
        assert config.get("live_mode"), path.name
        assert config.get("live_mode_hint"), path.name


def test_build_page_no_longer_has_its_own_progress_bar():
    source = (ROOT / "packagemaker.py").read_text(encoding="utf-8")
    assert "self.build_progress" not in source
    assert "set_action_bar_subtitle(" in source


def test_template_creation_reports_progress_per_file(tmp_path):
    from lib.makeselfEngine.templates import create_project_from_templates

    calls = []
    create_project_from_templates(
        tmp_path / "proj",
        "acme",
        "demo",
        "Demo",
        "tester",
        "Danenone",
        version_base="1.0.0",
        timestamp="26.12-12.00",
        progress=lambda done, total: calls.append((done, total)),
    )

    assert calls
    assert [done for done, _ in calls] == list(range(1, len(calls) + 1))
    assert calls[-1][0] == calls[-1][1]


def test_activity_bar_determinate_progress():
    try:
        from PyQt6.QtWidgets import QApplication
    except ImportError:
        import pytest

        pytest.skip("PyQt6 no disponible")
    from lib.activity_bar import ActivityBar

    app = QApplication.instance() or QApplication([])
    assert app is not None
    bar = ActivityBar()
    bar.set_progress(2, 10)
    assert bar.is_determinate() is True
    assert abs(bar._progress - 0.2) < 1e-6
    bar.start()
    assert bar.is_determinate() is False
    bar.set_progress(5, 10)
    bar.stop()
    assert bar.is_determinate() is False
    assert bar.is_active() is False
