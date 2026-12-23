# -*- coding: utf-8 -*-
"""El icono de la aplicación se resuelve contra la instalación (R-2f6a9c41).

``platform_detect._icon_path()`` devolvía ``app/app-icon.png`` relativo al
directorio de trabajo. Al lanzar PackageMaker desde otra carpeta el archivo «no
existía»: la ventana y la titlebar quedaban sin icono y el build no copiaba el
icono al paquete. Ahora se buscan las raíces de la instalación (bundle, módulo)
y se devuelve una ruta absoluta.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from lib import platform_detect

REPO_ROOT = Path(__file__).resolve().parents[1]


PNG_HEADER = b"\x89PNG\r\n\x1a\n"
ICO_HEADER = b"\x00\x00\x01\x00"


def _make_icon_tree(root: Path, *names: str) -> Path:
    app = root / "app"
    app.mkdir(parents=True, exist_ok=True)
    for name in names:
        # El formato se decide por el contenido: un ``.png`` con bytes que no
        # son de PNG no se puede pintar y se ignora (R-9c2f4a18).
        header = PNG_HEADER if name.endswith(".png") else ICO_HEADER
        (app / name).write_bytes(header + b"\x00" * 16)
    return app


def test_icon_path_is_absolute_and_ignores_the_working_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    info = platform_detect.detect_platform_info()
    assert os.path.isabs(info.icon_path)
    assert Path(info.icon_path).is_file()


def test_linux_prefers_png(tmp_path):
    app = _make_icon_tree(tmp_path, "app-icon.png", "app-icon.ico")
    assert platform_detect._icon_path("linux", roots=[tmp_path]) == str(
        app / "app-icon.png"
    )


def test_linux_ignores_a_png_that_is_not_a_png(tmp_path):
    app = _make_icon_tree(tmp_path, "app-icon.ico")
    (app / "app-icon.png").write_bytes(ICO_HEADER + b"\x00" * 16)
    assert platform_detect._icon_path("linux", roots=[tmp_path]) == str(
        app / "app-icon.ico"
    )


def test_linux_falls_back_to_ico(tmp_path):
    app = _make_icon_tree(tmp_path, "app-icon.ico")
    assert platform_detect._icon_path("linux", roots=[tmp_path]) == str(
        app / "app-icon.ico"
    )


def test_windows_prefers_ico(tmp_path):
    app = _make_icon_tree(tmp_path, "app-icon.png", "app-icon.ico")
    assert platform_detect._icon_path("windows", roots=[tmp_path]) == str(
        app / "app-icon.ico"
    )


def test_searches_each_installation_root_in_order(tmp_path):
    install = tmp_path / "install"
    install.mkdir()
    bundle = _make_icon_tree(tmp_path / "bundle", "app-icon.png")
    assert platform_detect._icon_path("linux", roots=[install, bundle.parent]) == str(
        bundle / "app-icon.png"
    )


def test_missing_icon_returns_an_absolute_fallback(tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    path = platform_detect._icon_path("linux", roots=[empty])
    assert os.path.isabs(path)
    assert path == str(empty / "app" / "app-icon.ico")


def test_main_module_icon_constant_survives_another_cwd(tmp_path):
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(
        filter(None, [str(REPO_ROOT), env.get("PYTHONPATH", "")])
    )
    env["QT_QPA_PLATFORM"] = "offscreen"
    env["PM_PATCH_CHECK"] = "0"
    env["PM_SINGLE_INSTANCE"] = "0"
    code = (
        "import os, packagemaker\n"
        "print('PM_ICON=' + packagemaker.IPM_ICON_PATH)\n"
        "print('PM_ABS=' + str(os.path.isabs(packagemaker.IPM_ICON_PATH)))\n"
        "print('PM_EXISTS=' + str(os.path.exists(packagemaker.IPM_ICON_PATH)))\n"
    )
    completed = subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(tmp_path),
        env=env,
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert completed.returncode == 0, completed.stderr
    values = {}
    for line in completed.stdout.splitlines():
        if line.startswith("PM_"):
            key, _, value = line.partition("=")
            values[key] = value
    assert values.get("PM_ABS") == "True"
    assert values.get("PM_EXISTS") == "True"
    assert os.path.isabs(values.get("PM_ICON", ""))
