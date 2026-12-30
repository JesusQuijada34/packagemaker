"""El acceso directo de un ``.asksome`` instalado declara el icono del artefacto.

R-6a1c9d38 (ciclo 411): el icono viaja en claro en la cabecera del ``.asksome``,
pero ``install_asksome()`` nunca lo leía, el ``.desktop`` se escribía sin
``Icon=`` y el menú de aplicaciones mostraba el icono genérico.
"""
import json
import struct
import subprocess
import sys
import zlib
from pathlib import Path

import pytest

from lib.blindcubeEngine import asksome_installer
from lib.mexf_compiler import compile_mexf_project

DETAILS_XML = """<?xml version="1.0" encoding="UTF-8"?>
<app>
  <publisher>Influent</publisher>
  <app>demo</app>
  <name>Demo App</name>
  <version>v1.0-25.01-10.00</version>
  <author>JesusQuijada34</author>
  <platform>AlphaCube</platform>
</app>
"""

MAIN_MEXF = """format: mexf
version: 1
metadata:
  id: influent.demo
  name: Demo App
  version: v1.0
runtime:
  launcher: argv
"""


def _png_bytes(size=8):
    """PNG RGBA válido sin depender de Pillow."""

    def chunk(tag, payload):
        crc = zlib.crc32(tag + payload) & 0xFFFFFFFF
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", crc)

    raw = b"".join(b"\x00" + bytes((0, 120, 212, 255)) * size for _ in range(size))
    header = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )


def _make_project(tmp_path, icon=True, icon_bytes=None):
    root = tmp_path / "proj"
    (root / ".mexf").mkdir(parents=True)
    (root / "details.xml").write_text(DETAILS_XML, encoding="utf-8")
    (root / ".mexf" / "main.mexf").write_text(MAIN_MEXF, encoding="utf-8")
    if icon:
        (root / "app").mkdir()
        (root / "app" / "app-icon.png").write_bytes(
            _png_bytes() if icon_bytes is None else icon_bytes
        )
    return root


def _installed(tmp_path, monkeypatch, **project_kwargs):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg"))
    root = _make_project(tmp_path, **project_kwargs)
    artifact = compile_mexf_project(root, tmp_path / "demo.asksome").output
    shortcuts = tmp_path / "shortcuts"
    shortcuts.mkdir()
    record = asksome_installer.install_asksome(
        artifact, tmp_path / "installed", shortcut_dirs=[shortcuts]
    )
    desktop = Path(record.shortcuts[0])
    icon = (
        tmp_path / "xdg" / "icons" / "hicolor" / "64x64" / "apps" / "influent.demo.png"
    )
    return record, desktop, icon


def test_install_publishes_icon_and_desktop_declares_it(tmp_path, monkeypatch):
    record, desktop, icon = _installed(tmp_path, monkeypatch)

    assert icon.is_file()
    assert icon.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    assert "Icon=influent.demo\n" in desktop.read_text(encoding="utf-8")
    assert record.icon == str(icon)
    saved = asksome_installer.read_record(record.app_id, tmp_path / "installed")
    assert saved.icon == str(icon)


def test_uninstall_removes_the_published_icon(tmp_path, monkeypatch):
    record, desktop, icon = _installed(tmp_path, monkeypatch)
    assert icon.is_file()

    removed = asksome_installer.uninstall_asksome(record.app_id, tmp_path / "installed")

    assert not icon.exists()
    assert not desktop.exists()
    assert str(icon) in removed


def test_artifact_without_icon_does_not_declare_one(tmp_path, monkeypatch):
    record, desktop, icon = _installed(tmp_path, monkeypatch, icon=False)

    assert "Icon=" not in desktop.read_text(encoding="utf-8")
    assert not icon.exists()
    assert record.icon == ""


def test_unreadable_icon_keeps_the_install_working(tmp_path, monkeypatch):
    record, desktop, icon = _installed(
        tmp_path, monkeypatch, icon_bytes=b"esto no es una imagen"
    )

    assert "Icon=" not in desktop.read_text(encoding="utf-8")
    assert not icon.exists()
    assert record.icon == ""
    assert Path(record.install_dir, "launcher.py").is_file()


def test_malformed_header_icon_is_ignored():
    assert asksome_installer.header_icon_bytes({"icon": "%%%"}) is None
    assert asksome_installer.header_icon_bytes({}) is None


def test_edited_record_cannot_delete_a_foreign_file(tmp_path, monkeypatch):
    record, _desktop, _icon = _installed(tmp_path, monkeypatch)
    victim = tmp_path / "victim.png"
    victim.write_bytes(b"no me borres")
    record_path = Path(record.install_dir) / "install.json"
    payload = json.loads(record_path.read_text(encoding="utf-8"))
    payload["icon"] = str(victim)
    record_path.write_text(json.dumps(payload), encoding="utf-8")

    asksome_installer.uninstall_asksome(record.app_id, tmp_path / "installed")

    assert victim.is_file()


def test_standalone_remover_removes_the_icon(tmp_path, monkeypatch):
    record, _desktop, icon = _installed(tmp_path, monkeypatch)
    assert icon.is_file()
    remover = Path(record.install_dir) / "removeme.py"

    result = subprocess.run(
        [sys.executable, str(remover), "--silent"],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
    assert not icon.exists()
    assert not Path(record.install_dir).exists()


def test_icon_is_normalized_to_64_pixels(tmp_path, monkeypatch):
    Image = pytest.importorskip("PIL.Image")

    _record, _desktop, icon = _installed(tmp_path, monkeypatch)

    with Image.open(icon) as image:
        assert image.size == (64, 64)
