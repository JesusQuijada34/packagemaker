# -*- coding: utf-8 -*-
"""MoonFix no guarda como splash un archivo que no se puede pintar.

``_apply_project_fixes`` copiaba el splash con ``shutil.copy``, así que un
``.txt`` (o un PNG truncado) acababa como ``assets/splash.png`` y el arranque del
paquete se quedaba en blanco. Además, los resultados de ``apply_project_icon`` y
compañía se ignoraban: el asistente anunciaba la reparación aunque el recurso no
se hubiera aplicado. Es el mismo criterio por contenido de R-3d7e5a94 y
R-9c2f4a18, ahora para el splash y para el aviso al usuario.
"""

import os
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtWidgets import QApplication  # noqa: E402

_APP = None
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def _app():
    global _APP
    if QApplication.instance() is None:
        _APP = QApplication([])
    return QApplication.instance()


def _png(path: Path, color) -> Path:
    from PIL import Image

    Image.new("RGBA", (32, 32), color).save(path, format="PNG")
    return path


def _project(root: Path) -> Path:
    project = root / "Acme.demo.v1.0-26.12-15.00-Danenone"
    (project / "assets").mkdir(parents=True)
    return project


ASSET_ISSUES = [
    {"type": "missing_icon"},
    {"type": "missing_splash"},
]


def _wizard(project: Path, issues=None):
    from lib.moonFixWizard import MoonFixWizard

    return MoonFixWizard(
        None, [{"path": str(project), "issues": issues or ASSET_ISSUES}]
    )


def test_apply_project_splash_keeps_a_valid_png(tmp_path):
    from lib.project_icon import apply_project_splash

    project = _project(tmp_path)
    source = _png(tmp_path / "splash.png", (0, 200, 0, 255))

    assert apply_project_splash(project, source) is True
    saved = project / "assets" / "splash.png"
    assert saved.read_bytes() == source.read_bytes()


def test_apply_project_splash_rejects_text_without_writing(tmp_path):
    from lib.project_icon import apply_project_splash

    project = _project(tmp_path)
    source = tmp_path / "no-soy-imagen.txt"
    source.write_bytes(b"no soy una imagen")

    assert apply_project_splash(project, source) is False
    assert not (project / "assets" / "splash.png").exists()


def test_apply_project_splash_rejects_a_truncated_png(tmp_path):
    pytest.importorskip("PIL")
    from lib.project_icon import apply_project_splash

    project = _project(tmp_path)
    source = tmp_path / "roto.png"
    source.write_bytes(PNG_MAGIC + b"\x00\x00\x00\rIHDR sin cuerpo")

    assert apply_project_splash(project, source) is False
    assert not (project / "assets" / "splash.png").exists()


def test_apply_project_splash_converts_other_images_to_png(tmp_path):
    from PIL import Image

    from lib.project_icon import apply_project_splash

    project = _project(tmp_path)
    source = tmp_path / "fondo.jpg"
    Image.new("RGB", (48, 24), (10, 20, 30)).save(source, format="JPEG")

    assert apply_project_splash(project, source) is True
    saved = project / "assets" / "splash.png"
    assert saved.read_bytes()[:8] == PNG_MAGIC
    with Image.open(saved) as image:
        assert image.size == (48, 24)


def test_apply_project_splash_rejects_a_path_as_filename(tmp_path):
    from lib.project_icon import apply_project_splash

    project = _project(tmp_path)
    source = _png(tmp_path / "splash.png", (1, 2, 3, 255))

    assert apply_project_splash(project, source, "../fuera.png") is False
    assert not (tmp_path / "fuera.png").exists()


def test_moonfix_warns_about_assets_it_could_not_apply(tmp_path):
    _app()
    project = _project(tmp_path)
    bad = tmp_path / "no-soy-imagen.txt"
    bad.write_bytes(b"no soy una imagen")

    wizard = _wizard(project)
    inputs = wizard.results[0]["inputs"]
    inputs["app"].setText("demo")
    inputs["extra_icon"].setText(str(bad))
    inputs["extra_splash"].setText(str(bad))

    with patch("lib.moonFixWizard.LeviathanDialog.launch") as launch:
        assert wizard.apply_project_fixes(0) is True
    assert launch.called, "el asistente debe avisar de los recursos no aplicados"
    message = str(launch.call_args)
    assert "app/app-icon.ico" in message
    assert "assets/splash.png" in message
    assert not (project / "app" / "app-icon.ico").exists()
    assert not (project / "assets" / "splash.png").exists()
