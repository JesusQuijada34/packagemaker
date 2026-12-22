# -*- coding: utf-8 -*-
"""El updater trabaja sobre la instalación, no sobre el directorio de trabajo.

R-4b7e1d92. Lanzado desde otra carpeta —un acceso directo con otro «Iniciar
en», una consola abierta en el escritorio, un ``--silent`` desde una tarea
programada— el actualizador leía ``details.xml`` del directorio de trabajo y
aplicaba el paquete sobre él. ``update_supervisor.apply_tree`` **elimina** los
archivos del destino ausentes en el paquete, así que la actualización borraba
los archivos del usuario, la app instalada seguía con la versión vieja y el
updater informaba de éxito sobre la carpeta equivocada.
"""

from __future__ import annotations

import io
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _write(root, relative: str, text: str) -> Path:
    path = Path(root) / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _zip_bytes(files: dict) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, text in files.items():
            archive.writestr(name, text)
    return buffer.getvalue()


class _FakeResponse:
    def __init__(self, payload: bytes):
        self.headers = {"content-length": str(len(payload))}
        self._payload = payload

    def raise_for_status(self):
        pass

    def iter_content(self, size):
        yield self._payload

    def close(self):
        pass


class _FakeRequests:
    def __init__(self, payload: bytes):
        self._payload = payload

    def get(self, url, stream=True, timeout=None):
        return _FakeResponse(self._payload)


def test_install_root_is_the_repository_in_source_mode(monkeypatch):
    from lib.coreUpdater import core

    monkeypatch.delenv("PM_INSTALL_ROOT", raising=False)

    assert core.install_root() == ROOT
    assert Path(core.XML_PATH).is_absolute()
    assert Path(core.XML_PATH) == ROOT / "details.xml"


def test_frozen_install_uses_the_executable_folder(monkeypatch, tmp_path):
    from lib.coreUpdater import core

    executable = tmp_path / "app" / "updater.exe"
    executable.parent.mkdir()
    executable.write_bytes(b"")
    monkeypatch.delenv("PM_INSTALL_ROOT", raising=False)
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(executable))

    assert core.install_root() == executable.parent


def test_nuitka_build_uses_the_compiled_binary_folder(monkeypatch, tmp_path):
    from lib.coreUpdater import core

    class _Compiled:
        containing_dir = str(tmp_path / "instalada")

    monkeypatch.delenv("PM_INSTALL_ROOT", raising=False)
    monkeypatch.setitem(core.__dict__, "__compiled__", _Compiled())

    assert core.install_root() == tmp_path / "instalada"


def test_the_install_root_can_be_overridden(monkeypatch, tmp_path):
    from lib.coreUpdater import core

    monkeypatch.setenv("PM_INSTALL_ROOT", str(tmp_path / "portable"))

    assert core.install_root() == tmp_path / "portable"


def test_installer_worker_applies_the_update_to_the_install_root(tmp_path, monkeypatch):
    from lib.coreUpdater import workers

    app = tmp_path / "app"
    _write(app, "details.xml", "<details><app>Demo</app></details>")
    _write(app, "main.py", "viejo\n")
    _write(app, "data/usuario.db", "datos\n")

    escritorio = tmp_path / "escritorio"
    _write(escritorio, "details.xml", "<details><app>Ajeno</app></details>")
    _write(escritorio, "notas.txt", "no tocar\n")

    payload = _zip_bytes({"main.py": "nuevo\n", "nuevo.py": "añadido\n"})
    monkeypatch.chdir(escritorio)
    monkeypatch.setattr(workers, "requests", _FakeRequests(payload))
    monkeypatch.setattr(workers, "install_root", lambda: app)
    monkeypatch.setattr(workers.KillerLogic, "kill_target", lambda name: None)
    monkeypatch.setattr(workers.time, "sleep", lambda seconds: None)

    worker = workers.InstallerWorker(
        "https://example.invalid/demo.zip", {"app": "Demo"}
    )

    assert worker.run() is True

    assert (app / "main.py").read_text(encoding="utf-8") == "nuevo\n"
    assert (app / "nuevo.py").is_file()
    assert (app / "data/usuario.db").read_text(encoding="utf-8") == "datos\n"
    assert (app / "data" / "update_report.json").is_file()

    assert (escritorio / "details.xml").is_file(), (
        "el paquete se aplicó sobre el directorio de trabajo"
    )
    assert (escritorio / "notas.txt").read_text(encoding="utf-8") == "no tocar\n"
    assert sorted(path.name for path in escritorio.iterdir()) == [
        "details.xml",
        "notas.txt",
    ]


def test_update_app_reads_details_xml_from_the_install_root(tmp_path, monkeypatch):
    from lib.coreUpdater import installer

    app = tmp_path / "app"
    _write(
        app,
        "details.xml",
        "<details><publisher>Influent</publisher><app>demo</app>"
        "<name>Demo</name><version>v1.0</version>"
        "<platform>AlphaCube</platform><author>Influent</author></details>",
    )
    escritorio = tmp_path / "escritorio"
    _write(
        escritorio,
        "details.xml",
        "<details><publisher>Otro</publisher><app>ajeno</app>"
        "<version>v9</version><author>Otro</author></details>",
    )

    calls = []

    def _remote(author, app_name):
        calls.append((author, app_name))
        return "v1.0"

    monkeypatch.chdir(escritorio)
    monkeypatch.setattr(installer, "install_root", lambda: app)
    monkeypatch.setattr(installer, "_rXml_r", _remote)

    assert installer.update_app(silent=True) is False
    assert calls == [("Influent", "demo")]


def test_silent_iflapp_update_installs_in_the_install_root(tmp_path, monkeypatch):
    from lib.coreUpdater import installer

    app = tmp_path / "app"
    app.mkdir()
    package = tmp_path / "update.iflapp"
    package.write_bytes(b"PK\x05\x06" + b"\x00" * 18)
    calls = {}

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(installer, "install_root", lambda: app)
    monkeypatch.setattr(installer, "_download_iflapp_package", lambda url: str(package))

    def fake_install(iflapp_path, target_dir=None, silent=False):
        calls.update(path=iflapp_path, target=target_dir, silent=silent)
        return True, "Instalación completada"

    monkeypatch.setattr(installer, "install_iflapp", fake_install)

    assert (
        installer._update_from_iflapp(
            {"app": "Demo"}, "https://example.invalid/demo.iflapp", silent=True
        )
        is True
    )
    assert calls == {"path": str(package), "target": str(app), "silent": True}


def test_template_sync_reads_the_extracted_folder(tmp_path, monkeypatch):
    from lib.coreUpdater import installer

    extracted = tmp_path / "extraida"
    _write(extracted, "src/templates/project/details.xml.template", "NUEVO")
    target = tmp_path / "app" / "src" / "templates"
    target.mkdir(parents=True)

    monkeypatch.chdir(tmp_path / "app")
    monkeypatch.setattr(installer, "get_templates_target_dir", lambda: target)

    ok, message, synced = installer.sync_templates_to_local(str(extracted))

    assert ok is True, message
    assert synced == ["details.xml.template"]
    assert (
        target / "project" / "details.xml.template"
    ).read_text(encoding="utf-8") == "NUEVO"
