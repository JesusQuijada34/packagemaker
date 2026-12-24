# -*- coding: utf-8 -*-
"""La conversión ICO→PNG nunca deja un ``.png`` con bytes de ICO (R-9c2f4a18).

``convert_ico_to_png()`` copiaba el ``.ico`` sobre el destino cuando ni
ImageMagick ni Pillow podían leerlo, así que ``app/app-icon.png`` quedaba con
bytes que ninguna vista puede pintar. En Linux ese archivo gana sobre el
``.ico``, de modo que la ventana, las notificaciones, el menú de aplicaciones y
el lanzador del paquete se quedaban sin icono aunque el ``.ico`` fuese válido.
"""

from __future__ import annotations

import sys
import types

import pytest

from lib import linux_icon_handler, platform_detect, project_icon
from lib.blindcubeEngine.BuildThread import FlangCompiler
from lib.linux_icon_handler import (
    convert_ico_to_png,
    discard_invalid_png,
    get_linux_icon_path,
    is_png_file,
)

ICO_MAGIC = b"\x00\x00\x01\x00"
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
LINUX_ONLY = pytest.mark.skipif(
    not sys.platform.startswith("linux"),
    reason="la conversión ICO→PNG sólo se hace en Linux",
)


def _no_imagemagick(monkeypatch) -> None:
    """Deja la conversión en manos de Pillow, como en un equipo sin ImageMagick."""
    monkeypatch.setattr(linux_icon_handler.shutil, "which", lambda name: None)


def _truncated_ico(path) -> "object":
    path.write_bytes(ICO_MAGIC + b"\x00" * 20)
    return path


def _real_ico(path):
    Image = pytest.importorskip("PIL.Image")
    image = Image.new("RGBA", (64, 64), (200, 30, 40, 255))
    image.save(path, format="ICO", sizes=[(16, 16), (32, 32), (64, 64)])
    return path


def test_unreadable_ico_is_not_copied_as_png(tmp_path, monkeypatch):
    _no_imagemagick(monkeypatch)
    bad = _truncated_ico(tmp_path / "bad.ico")
    target = tmp_path / "out.png"

    assert convert_ico_to_png(str(bad), str(target)) is False
    assert not target.exists()


def test_valid_ico_becomes_a_real_png(tmp_path, monkeypatch):
    _no_imagemagick(monkeypatch)
    ico = _real_ico(tmp_path / "ok.ico")
    target = tmp_path / "ok.png"

    assert convert_ico_to_png(str(ico), str(target)) is True
    assert is_png_file(target)


def test_discard_invalid_png_never_removes_a_valid_png(tmp_path):
    good = tmp_path / "good.png"
    good.write_bytes(PNG_MAGIC + b"\x00" * 16)

    discard_invalid_png(good)

    assert good.exists()


def test_get_linux_icon_path_regenerates_a_broken_png(tmp_path, monkeypatch):
    _no_imagemagick(monkeypatch)
    app = tmp_path / "proj" / "app"
    app.mkdir(parents=True)
    _real_ico(app / "app-icon.ico")
    (app / "app-icon.png").write_bytes(ICO_MAGIC + b"\x00" * 20)

    resolved = get_linux_icon_path(str(app.parent), "proj")

    assert resolved == str(app / "app-icon.png")
    assert is_png_file(app / "app-icon.png")


def test_get_linux_icon_path_skips_a_broken_png_without_ico(tmp_path):
    app = tmp_path / "proj" / "app"
    app.mkdir(parents=True)
    (app / "app-icon.png").write_bytes(ICO_MAGIC + b"\x00" * 20)

    assert get_linux_icon_path(str(app.parent), "proj") is None


@LINUX_ONLY
def test_apply_project_icon_does_not_leave_ico_bytes_in_the_png(tmp_path, monkeypatch):
    _no_imagemagick(monkeypatch)
    project = tmp_path / "proj"
    (project / "app").mkdir(parents=True)
    bad = _truncated_ico(tmp_path / "bad.ico")

    assert project_icon.apply_project_icon(project, bad) is True
    png = project / "app" / "app-icon.png"
    assert not png.exists() or is_png_file(png)


@LINUX_ONLY
def test_apply_project_icon_repairs_a_stale_broken_png(tmp_path, monkeypatch):
    _no_imagemagick(monkeypatch)
    project = tmp_path / "proj"
    (project / "app").mkdir(parents=True)
    (project / "app" / "app-icon.png").write_bytes(ICO_MAGIC + b"\x00" * 20)
    good = _real_ico(tmp_path / "good.ico")

    assert project_icon.apply_project_icon(project, good) is True
    assert is_png_file(project / "app" / "app-icon.png")


@LINUX_ONLY
def test_apply_project_icon_refreshes_a_valid_but_stale_png(tmp_path, monkeypatch):
    """Un PNG válido del icono anterior no debe tapar el ICO recién elegido."""
    _no_imagemagick(monkeypatch)
    Image = pytest.importorskip("PIL.Image")
    project = tmp_path / "proj"
    (project / "app").mkdir(parents=True)
    Image.new("RGBA", (32, 32), (255, 0, 0, 255)).save(
        project / "app" / "app-icon.png", format="PNG"
    )
    source = tmp_path / "nuevo.ico"
    Image.new("RGBA", (64, 64), (0, 0, 255, 255)).save(source, format="ICO")

    assert project_icon.apply_project_icon(project, source) is True

    png = project / "app" / "app-icon.png"
    assert is_png_file(png)
    with Image.open(png) as image:
        red, _green, blue, _alpha = image.convert("RGBA").getpixel((0, 0))
    assert blue > 200 and red < 60


def test_platform_detect_ignores_a_png_that_cannot_be_painted(tmp_path):
    app = tmp_path / "app"
    app.mkdir()
    (app / "app-icon.ico").write_bytes(ICO_MAGIC + b"\x00" * 16)
    (app / "app-icon.png").write_bytes(ICO_MAGIC + b"\x00" * 20)

    assert platform_detect._icon_path("linux", roots=[tmp_path]) == str(
        app / "app-icon.ico"
    )


@LINUX_ONLY
def test_package_icon_is_regenerated_when_it_is_not_a_png(tmp_path, monkeypatch):
    _no_imagemagick(monkeypatch)
    package = tmp_path / "package"
    app = package / "app"
    app.mkdir(parents=True)
    _real_ico(app / "app-icon.ico")
    (app / "app-icon.png").write_bytes(ICO_MAGIC + b"\x00" * 20)
    host = types.SimpleNamespace(log=lambda message: None)

    FlangCompiler._ensure_package_icon(host, package, "Linux")

    assert is_png_file(app / "app-icon.png")


@LINUX_ONLY
def test_prepare_linux_icon_ignores_a_broken_sibling(tmp_path, monkeypatch):
    _no_imagemagick(monkeypatch)
    ico = _real_ico(tmp_path / "app-icon.ico")
    broken = tmp_path / "app-icon.png"
    broken.write_bytes(ICO_MAGIC + b"\x00" * 20)
    host = types.SimpleNamespace(log=lambda message: None)

    result = FlangCompiler._prepare_linux_icon(host, ico, tmp_path / "build", "app")

    assert result != broken
    assert is_png_file(result)
