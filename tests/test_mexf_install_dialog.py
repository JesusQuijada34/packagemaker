# -*- coding: utf-8 -*-
"""Diálogo de instalación de extensiones ``.mexf`` (R-8f4d2a71).

El botón «Instalar extensiones» leía el documento como JSON plano y sólo
contaba sus secciones: un ``.mexf`` canónico (YAML v1, el formato que escribe
la aplicación) abortaba con ``JSONDecodeError`` y un documento JSON anunciaba
«instaladas» sin escribir un solo archivo. Ahora instala con el mismo
instalador que ``--install-mexf-shell``.
"""
from pathlib import Path

import pytest

import packagemaker
from lib.mexf_shell import install_file


ROOT = Path(__file__).resolve().parents[1]

YAML_V1 = """\
format: mexf
version: 1
metadata:
  id: com.demo.shell
  name: Demo Shell
  version: '1.0'
runtime:
  launcher: argv
icon: app/app-icon.ico
file_associations:
  - extension: .demo
    prog_id: DemoFile
    description: Archivo Demo
    open_command: demo --open "%1"
context_menus:
  - target: file
    extensions: [".demo"]
    label: Abrir con Demo
    command: demo --open "%1"
environments:
  DEMO_HOME: /opt/demo
"""

JSON_LEGACY = """{
  "app_id": "com.demo.json",
  "app_name": "Demo JSON",
  "version": "1.0",
  "file_associations": [{"extension": ".demo", "mime_type": "application/x-demo"}]
}
"""


class _Log:
    def __init__(self):
        self.lines = []

    def append(self, text):
        self.lines.append(str(text))

    @property
    def text(self):
        return "\n".join(self.lines)


class _Progress:
    def __init__(self):
        self.values = []

    def setValue(self, value):
        self.values.append(value)


class _Button:
    def __init__(self):
        self.enabled = None

    def setEnabled(self, value):
        self.enabled = value


class _Dialogs:
    """Sustituto de ``LeviathanDialog`` que sólo recuerda las llamadas."""

    calls = []

    @classmethod
    def launch(cls, parent, title, message, mode="info"):
        cls.calls.append({"title": title, "message": message, "mode": mode})


def _run_dialog(monkeypatch, file_path):
    monkeypatch.setattr(packagemaker, "LeviathanDialog", _Dialogs)
    _Dialogs.calls = []
    log = _Log()
    progress = _Progress()
    install = _Button()
    close = _Button()
    packagemaker.PackageTodoGUI._ejecutarInstalacionMexf(
        object(), file_path, progress, log, install, close
    )
    return log, progress, install, close


@pytest.fixture(autouse=True)
def _isolated_home(monkeypatch, tmp_path):
    """``install_plan`` escribe ``environment.d`` en ``Path.home()``."""
    monkeypatch.setenv("HOME", str(tmp_path / "home"))


def test_canonical_yaml_installs_the_shell_integration(tmp_path):
    """El ``example.mexf`` del repositorio se instala de verdad."""
    base = tmp_path / "share"

    plan, result = install_file(
        ROOT / "example.mexf",
        base_dir=base,
        platform_name="linux",
        thumbnailer=False,
    )

    assert plan.identifier == "com.fluthin.packagemaker"
    assert result["skipped"] == []
    written = [Path(item) for item in result["written"]]
    mime = base / "mime" / "packages" / "com.fluthin.packagemaker.xml"
    assert mime in written
    assert ".iflapp" in mime.read_text(encoding="utf-8")
    assert any(path.parent.name == "servicemenus" for path in written)


def test_install_file_writes_associations_menus_and_environment(tmp_path):
    document = tmp_path / "demo.mexf"
    document.write_text(YAML_V1, encoding="utf-8")
    base = tmp_path / "share"

    plan, result = install_file(
        document, base_dir=base, platform_name="linux", thumbnailer=False
    )

    assert plan.name == "Demo Shell"
    assert result["written"]
    desktop = base / "applications" / "com.demo.shell--DemoFile.desktop"
    assert desktop.is_file()
    assert "application/x-demo" in desktop.read_text(encoding="utf-8")
    assert (base / "kio" / "servicemenus").is_dir()
    environment = Path.home() / ".config" / "environment.d" / "com.demo.shell.conf"
    assert environment.is_file()
    assert "DEMO_HOME=/opt/demo" in environment.read_text(encoding="utf-8")


def test_install_file_reads_the_historical_json_document(tmp_path):
    document = tmp_path / "legacy.mexf"
    document.write_text(JSON_LEGACY, encoding="utf-8")
    base = tmp_path / "share"

    plan, result = install_file(
        document, base_dir=base, platform_name="linux", thumbnailer=False
    )

    assert plan.name == "Demo JSON"
    assert plan.mime_types == ["application/x-demo"]
    assert result["written"]


def test_document_without_shell_sections_writes_nothing(tmp_path):
    document = tmp_path / "empty.mexf"
    document.write_text(
        "format: mexf\nversion: 1\nmetadata:\n  id: com.demo.empty\n"
        "  name: Vacío\n  version: '1.0'\n"
        "runtime:\n  launcher: argv\n",
        encoding="utf-8",
    )
    base = tmp_path / "share"

    _plan, result = install_file(
        document, base_dir=base, platform_name="linux", thumbnailer=False
    )

    assert result == {"written": [], "skipped": []}
    assert not base.exists()


def test_dialog_reports_the_written_files(monkeypatch, tmp_path):
    document = tmp_path / "demo.mexf"
    document.write_text(YAML_V1, encoding="utf-8")
    base = tmp_path / "share"

    def fake_install(path, **_kwargs):
        return install_file(
            path, base_dir=base, platform_name="linux", thumbnailer=False
        )

    monkeypatch.setattr("lib.mexf_shell.install_file", fake_install)

    log, _progress, install, close = _run_dialog(monkeypatch, document)

    assert install.enabled is False
    assert close.enabled is True
    assert "Demo Shell" in log.text
    assert str(base / "mime" / "packages" / "com.demo.shell.xml") in log.text
    assert _Dialogs.calls[-1]["mode"] == "success"
    assert "(4 archivos)" in _Dialogs.calls[-1]["message"]


def test_dialog_does_not_claim_success_when_nothing_was_installed(monkeypatch, tmp_path):
    document = tmp_path / "empty.mexf"
    document.write_text(
        "format: mexf\nversion: 1\nmetadata:\n  id: com.demo.empty\n"
        "  name: Vacío\n  version: '1.0'\n"
        "runtime:\n  launcher: argv\n",
        encoding="utf-8",
    )

    monkeypatch.setattr(
        "lib.mexf_shell.install_file",
        lambda path, **_kwargs: install_file(
            path, base_dir=tmp_path / "share", platform_name="linux", thumbnailer=False
        ),
    )

    log, _progress, _install, close = _run_dialog(monkeypatch, document)

    assert close.enabled is True
    assert "instaladas" not in log.text.lower()
    assert _Dialogs.calls[-1]["mode"] == "info"
    assert _Dialogs.calls[-1]["message"] == packagemaker.tr(
        "dialog.mexf_nothing_to_install"
    )


def test_dialog_reports_a_write_failure_instead_of_success(monkeypatch, tmp_path):
    """Si el plan se escribe a medias, el diálogo no da la instalación por buena."""

    class _Plan:
        name = "Demo Shell"
        identifier = "com.demo.shell"
        associations = ()
        context_menus = ()

    monkeypatch.setattr(
        "lib.mexf_shell.install_file",
        lambda path, **_kwargs: (
            _Plan(),
            {"written": [], "skipped": ["/root/share/x.xml: permiso denegado"]},
        ),
    )

    log, _progress, install, close = _run_dialog(monkeypatch, tmp_path / "demo.mexf")

    assert "No se pudo escribir la integración" in log.text
    assert _Dialogs.calls[-1]["mode"] == "error"
    assert install.enabled is True
    assert close.enabled is True


def test_dialog_shows_the_parse_error_and_re_enables_the_button(monkeypatch, tmp_path):
    document = tmp_path / "roto.mexf"
    document.write_text("esto: [no es un mexf", encoding="utf-8")

    log, _progress, install, close = _run_dialog(monkeypatch, document)

    assert "ERROR" in log.text
    assert install.enabled is True
    assert close.enabled is True
    assert _Dialogs.calls[-1]["mode"] == "error"
