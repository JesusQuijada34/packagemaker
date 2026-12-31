"""Asociación MIME de la integración de shell (``--install-shell-integration``).

El ``.desktop`` declara ``MimeType=application/x-iflapp;application/x-asksome;``
y el ``.thumbnailer`` los pide, pero el gestor de archivos decide el tipo por las
reglas ``glob`` de la base ``shared-mime-info``. Sin un paquete MIME,
``.iflapp`` y ``.asksome`` se quedaban en ``application/octet-stream`` y el doble
clic no abría nada.
"""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIME_NS = {"m": "http://www.freedesktop.org/standards/shared-mime-info"}


def _mime_types(path: Path) -> dict:
    root = ET.parse(path).getroot()
    assert root.tag.endswith("mime-info")
    return {
        node.get("type"): node for node in root.findall("m:mime-type", MIME_NS)
    }


def test_freedesktop_integration_registers_the_package_mime_types(tmp_path):
    from lib import native_shell

    command = [sys.executable, str(ROOT / "packagemaker.py")]
    result = native_shell.install_shell_integration(
        target_dir=tmp_path, platform_name="linux", command=command
    )

    assert result["skipped"] == []
    mime_file = tmp_path / "mime" / "packages" / native_shell.MIME_PACKAGE_NAME
    assert str(mime_file) in result["written"]
    assert mime_file.is_file()

    types = _mime_types(mime_file)
    assert set(types) == {"application/x-iflapp", "application/x-asksome"}
    assert [glob.get("pattern") for glob in types["application/x-iflapp"].findall("m:glob", MIME_NS)] == ["*.iflapp"]
    assert [glob.get("pattern") for glob in types["application/x-asksome"].findall("m:glob", MIME_NS)] == ["*.asksome"]

    icon = types["application/x-iflapp"].find("m:icon", MIME_NS).get("name")
    assert icon and "/" not in icon

    desktop = (tmp_path / "applications" / "packagemaker-package.desktop").read_text(encoding="utf-8")
    desktop_types = desktop.split("MimeType=", 1)[1].splitlines()[0]
    thumbnailer = (tmp_path / "thumbnailers" / "packagemaker.thumbnailer").read_text(encoding="utf-8")
    for mime_type in types:
        assert f"{mime_type};" in desktop_types
        assert mime_type in thumbnailer


def test_cli_install_shell_integration_writes_the_mime_package(monkeypatch, tmp_path):
    from lib import cliHandler

    data = tmp_path / "data"
    config = tmp_path / "config"
    monkeypatch.setenv("XDG_DATA_HOME", str(data))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(config))

    assert cliHandler.handle_cli_action("install_shell_integration", {}, None) is not False
    mime_file = data / "mime" / "packages" / "packagemaker.xml"
    assert mime_file.is_file()
    assert "application/x-asksome" in mime_file.read_text(encoding="utf-8")


def test_mime_xml_escapes_values_and_accepts_an_icon_name():
    from lib import native_shell

    body = native_shell.render_mime_xml(icon="app&icon")
    assert '<icon name="app&amp;icon"/>' in body
    assert ET.fromstring(body) is not None


def test_windows_registry_opens_the_package_with_the_real_program(tmp_path):
    from lib import native_shell

    executable = r"C:\Program Files\Package Maker\packagemaker.exe"
    result = native_shell.install_shell_integration(
        target_dir=tmp_path, platform_name="win32", command=[executable]
    )

    assert result["skipped"] == []
    registry = Path(result["written"][0]).read_text(encoding="utf-16")

    for extension in (".iflapp", ".asksome"):
        assert f"[HKEY_CLASSES_ROOT\\{extension}]" in registry
    assert '"Content Type"="application/x-iflapp"' in registry
    assert '"Content Type"="application/x-asksome"' in registry
    assert "[HKEY_CLASSES_ROOT\\application/x-iflapp\\shell\\open\\command]" in registry
    assert "[HKEY_CLASSES_ROOT\\application/x-asksome\\shell\\open\\command]" in registry

    expected_icon = r'"C:\\Program Files\\Package Maker\\packagemaker.exe,0"'
    assert registry.count(expected_icon) == 2
    expected_command = (
        r'"\"C:\\Program Files\\Package Maker\\packagemaker.exe\" '
        r'--open-package \"%1\""'
    )
    assert registry.count(expected_command) == 2
    assert '@="%1"' not in registry


def test_windows_registry_without_a_command_still_declares_the_types():
    from lib import native_shell

    registry = native_shell._registry_scaffold(())
    assert "[HKEY_CLASSES_ROOT\\.iflapp]" in registry
    assert "[HKEY_CLASSES_ROOT\\application/x-asksome]" in registry
    assert "shell\\open\\command" not in registry
    assert "@=\"%1\"" not in registry
