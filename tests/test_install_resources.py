# -*- coding: utf-8 -*-
"""Los recursos de la instalación no dependen del directorio de trabajo.

``LOGIN_BACKGROUND`` y los iconos que copia el asistente de creación se
resolvían con rutas relativas. Al abrir PackageMaker desde otra carpeta el
fondo del landing desaparecía y el proyecto nacía sin icono (R-5a1c9e73).
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from lib import platform_detect

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_resource_path_ignores_the_working_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    resolved = platform_detect.resource_path("assets", "login.jpg")

    assert os.path.isabs(resolved)
    assert Path(resolved).is_file()
    assert Path(resolved).resolve() == (REPO_ROOT / "assets" / "login.jpg").resolve()


def test_resource_path_prefers_the_installation_root(tmp_path):
    install = tmp_path / "install"
    (install / "assets").mkdir(parents=True)
    (install / "assets" / "login.jpg").write_bytes(b"install")
    working = tmp_path / "working"
    (working / "assets").mkdir(parents=True)
    (working / "assets" / "login.jpg").write_bytes(b"working")

    resolved = platform_detect.resource_path(
        "assets", "login.jpg", roots=[install, working]
    )

    assert resolved == str(install / "assets" / "login.jpg")


def test_resource_path_falls_back_to_an_absolute_path(tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()

    resolved = platform_detect.resource_path("assets", "login.jpg", roots=[empty])

    assert os.path.isabs(resolved)
    assert resolved == str(empty / "assets" / "login.jpg")


def test_login_background_is_resolved_against_the_installation():
    pytest.importorskip("PyQt6.QtWidgets")
    import packagemaker as pm

    assert os.path.isabs(pm.LOGIN_BACKGROUND)
    assert Path(pm.LOGIN_BACKGROUND).is_file()
