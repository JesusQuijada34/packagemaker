# -*- coding: utf-8 -*-
"""MoonFix restaura los recursos elegidos y reparte bien los packs de iconos.

Dos fallos del asistente, ambos silenciosos:

- Los campos de recursos (``~/icono.ico``) se comprobaban con el texto literal,
  así que ``~`` no se expandía y el recurso se descartaba sin ningún aviso.
- Un ``*.ipm-iconpck`` con ``app-icon.ico`` y ``product_logo.png`` escribía el
  logo en el campo del icono: el proyecto acababa con un PNG guardado como
  ``app/app-icon.ico`` y el logo nunca llegaba a su campo.
"""

import json
import os
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path
from unittest.mock import patch

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtWidgets import QApplication  # noqa: E402

_APP = None

ASSET_ISSUES = [
    {"type": "missing_icon"},
    {"type": "missing_logo"},
    {"type": "missing_icon_updater"},
    {"type": "missing_splash"},
    {"type": "missing_splash_setup"},
]


def _app():
    global _APP
    if QApplication.instance() is None:
        _APP = QApplication([])
    return QApplication.instance()


def _project(root: Path) -> Path:
    project = root / "Acme.demo.v1.0-26.12-15.00-Danenone"
    project.mkdir()
    return project


def _wizard(project: Path, issues=None):
    from lib.moonFixWizard import MoonFixWizard

    return MoonFixWizard(None, [{"path": str(project), "issues": issues or ASSET_ISSUES}])


def _home(monkeypatch, root: Path) -> Path:
    home = root / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    return home


def _apply(wizard) -> None:
    wizard.results[0]["inputs"]["app"].setText("demo")
    with patch("lib.moonFixWizard.LeviathanDialog.launch") as launch:
        assert wizard.apply_project_fixes(0), launch.call_args
    assert not launch.called


@pytest.fixture
def no_temp_leak():
    before = set(Path(tempfile.gettempdir()).glob("ipm_*"))
    yield
    for leftover in set(Path(tempfile.gettempdir()).glob("ipm_*")) - before:
        shutil.rmtree(leftover, ignore_errors=True)


def test_apply_expands_tilde_in_asset_fields(tmp_path, monkeypatch, no_temp_leak):
    _app()
    project = _project(tmp_path)
    home = _home(monkeypatch, tmp_path)
    assets = {
        "elegido.ico": (b"ICO-DATA", "app/app-icon.ico"),
        "logo.png": (b"LOGO-DATA", "app/product_logo.png"),
        "updater.ico": (b"UPD-DATA", "app/updater-icon.ico"),
        "splash.png": (b"SPLASH-DATA", "assets/splash.png"),
        "setup.png": (b"SETUP-DATA", "assets/splash_Setup.png"),
    }
    for name, (data, _) in assets.items():
        (home / name).write_bytes(data)

    wizard = _wizard(project)
    inputs = wizard.results[0]["inputs"]
    for key, name in (
        ("extra_icon", "elegido.ico"),
        ("extra_logo", "logo.png"),
        ("extra_icon_updater", "updater.ico"),
        ("extra_splash", "splash.png"),
        ("extra_splash_setup", "setup.png"),
    ):
        inputs[key].setText(f"~/{name}")

    _apply(wizard)

    for name, (data, target) in assets.items():
        copied = project / target
        assert copied.is_file(), f"{name} no se copió a {target}"
        assert copied.read_bytes() == data


def test_icon_pack_keeps_app_icon_and_fills_logo(tmp_path, no_temp_leak):
    _app()
    project = _project(tmp_path)
    pack = tmp_path / "pack.ipm-iconpck"
    with zipfile.ZipFile(pack, "w") as archive:
        archive.writestr("app-icon.ico", b"ICO-DATA")
        archive.writestr("product_logo.png", b"LOGO-DATA")
        archive.writestr("updater-icon.ico", b"UPD-DATA")

    wizard = _wizard(project)
    wizard.stack.setCurrentIndex(1)
    wizard.process_ipm_iconpck(str(pack))

    inputs = wizard.results[0]["inputs"]
    assert inputs["extra_icon"].text().endswith("app-icon.ico")
    assert inputs["extra_logo"].text().endswith("product_logo.png")
    assert inputs["extra_icon_updater"].text().endswith("updater-icon.ico")

    _apply(wizard)
    assert (project / "app/app-icon.ico").read_bytes() == b"ICO-DATA"
    assert (project / "app/product_logo.png").read_bytes() == b"LOGO-DATA"


def test_icon_pack_without_icon_uses_logo(tmp_path, no_temp_leak):
    _app()
    project = _project(tmp_path)
    pack = tmp_path / "pack.ipm-iconpck"
    with zipfile.ZipFile(pack, "w") as archive:
        archive.writestr("product_logo.png", b"LOGO-DATA")

    wizard = _wizard(project)
    wizard.stack.setCurrentIndex(1)
    wizard.process_ipm_iconpck(str(pack))

    assert wizard.results[0]["inputs"]["extra_icon"].text().endswith("product_logo.png")


def _png(path: Path, color) -> Path:
    from PIL import Image

    Image.new("RGBA", (64, 64), color).save(path, format="PNG")
    return path


def _asset_pack(root: Path, logo: Path) -> Path:
    splash = _png(root / "splash.png", (0, 255, 0, 255))
    setup = _png(root / "setup.png", (0, 0, 255, 255))
    pack = root / "pack.ipm-assetpck"
    with zipfile.ZipFile(pack, "w") as archive:
        archive.writestr(
            "metadata.json",
            json.dumps(
                {"splash": "splash.png", "storelogo": "logo.png", "setuplabel": "setup.png"}
            ),
        )
        archive.write(splash, "splash.png")
        archive.write(logo, "logo.png")
        archive.write(setup, "setup.png")
    return pack


def test_asset_pack_fills_logo_field_not_icon(tmp_path, no_temp_leak):
    _app()
    project = _project(tmp_path)
    logo = _png(tmp_path / "logo.png", (255, 0, 0, 255))
    pack = _asset_pack(tmp_path, logo)

    wizard = _wizard(project)
    wizard.stack.setCurrentIndex(1)
    wizard.process_ipm_assetpck(str(pack))

    inputs = wizard.results[0]["inputs"]
    assert inputs["extra_logo"].text().endswith("product_logo.png")
    assert not inputs["extra_icon"].text()

    _apply(wizard)
    saved = project / "app/product_logo.png"
    assert saved.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    from PIL import Image

    with Image.open(saved) as image:
        assert image.size == (64, 64)
    assert not (project / "app/app-icon.ico").exists()


def test_apply_normalizes_png_icon_to_real_ico(tmp_path, no_temp_leak):
    _app()
    project = _project(tmp_path)
    icon = _png(tmp_path / "icono.png", (10, 20, 30, 255))

    wizard = _wizard(project)
    wizard.results[0]["inputs"]["extra_icon"].setText(str(icon))

    _apply(wizard)
    ico = (project / "app/app-icon.ico").read_bytes()
    assert ico[:4] == b"\x00\x00\x01\x00"
    assert (project / "app/app-icon.png").read_bytes() == icon.read_bytes()


def test_asset_pack_uses_store_logo_as_icon_without_logo_field(tmp_path, no_temp_leak):
    _app()
    project = _project(tmp_path)
    logo = _png(tmp_path / "logo.png", (255, 0, 0, 255))
    pack = _asset_pack(tmp_path, logo)

    wizard = _wizard(project, issues=[{"type": "missing_icon"}])
    wizard.stack.setCurrentIndex(1)
    wizard.process_ipm_assetpck(str(pack))

    assert wizard.results[0]["inputs"]["extra_icon"].text().endswith("product_logo.png")

    _apply(wizard)
    assert (project / "app/app-icon.ico").read_bytes()[:4] == b"\x00\x00\x01\x00"
