# -*- coding: utf-8 -*-
"""Las integraciones de Linux escriben donde el escritorio lee (rutas XDG).

``XDG_DATA_HOME`` y ``XDG_CONFIG_HOME`` cambian la carpeta que consulta el
escritorio para los tipos MIME, los accesos directos, los menús contextuales de
KDE, los generadores de miniaturas y ``environment.d``. Escribir siempre en
``~/.local/share`` y ``~/.config`` instalaba la integración en una carpeta que el
escritorio no lee, así que «Instalar integración de shell» no mostraba nada.
"""
import os
from pathlib import Path

from lib import xdg_paths
from lib.mexf_shell import install_plan, load_shell_plan, uninstall_plan

ROOT = Path(__file__).resolve().parents[1]

MEXF = """format: mexf
version: 1
metadata:
  id: demo.xdg
  name: XDG Demo
  version: v1.0
icon: app/app-icon.ico
file_associations:
  - extension: .xdg
    prog_id: XdgDemo
    description: Archivo XDG
    open_command: packagemaker --open-package "%1"
context_menus:
  - target: file
    extensions: [".xdg"]
    label: Abrir con XDG
    command: packagemaker --open-package "%1"
environments:
  XDG_DEMO_HOME: /opt/xdg
"""


def _isolated_home(monkeypatch, tmp_path):
    home = tmp_path / "home"
    (home / ".local" / "share").mkdir(parents=True)
    (home / ".config").mkdir(parents=True)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("XDG_DATA_HOME", raising=False)
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    return home


def _plan(tmp_path):
    document = tmp_path / "demo.mexf"
    document.write_text(MEXF, encoding="utf-8")
    return load_shell_plan(document)


# --------------------------------------------------------------------------- #
# Resolución de las variables
# --------------------------------------------------------------------------- #
def test_data_home_honours_xdg_data_home(monkeypatch, tmp_path):
    _isolated_home(monkeypatch, tmp_path)
    custom = tmp_path / "xdg" / "data"
    monkeypatch.setenv("XDG_DATA_HOME", str(custom))

    assert xdg_paths.data_home() == custom
    assert xdg_paths.applications_dir() == custom / "applications"
    assert xdg_paths.mime_packages_dir() == custom / "mime" / "packages"
    assert xdg_paths.servicemenus_dir() == custom / "kio" / "servicemenus"
    assert xdg_paths.thumbnailers_dir() == custom / "thumbnailers"
    assert xdg_paths.icons_dir(64) == custom / "icons" / "hicolor" / "64x64" / "apps"


def test_data_home_ignores_a_relative_value(monkeypatch, tmp_path):
    home = _isolated_home(monkeypatch, tmp_path)
    monkeypatch.setenv("XDG_DATA_HOME", "datos-relativos")

    assert xdg_paths.data_home() == home / ".local" / "share"


def test_data_home_falls_back_to_local_share(monkeypatch, tmp_path):
    home = _isolated_home(monkeypatch, tmp_path)

    assert xdg_paths.data_home() == home / ".local" / "share"


def test_config_home_honours_xdg_config_home(monkeypatch, tmp_path):
    _isolated_home(monkeypatch, tmp_path)
    custom = tmp_path / "xdg" / "config"
    monkeypatch.setenv("XDG_CONFIG_HOME", str(custom))

    assert xdg_paths.config_home() == custom
    assert xdg_paths.environment_d_dir() == custom / "environment.d"


def test_config_home_ignores_a_relative_value(monkeypatch, tmp_path):
    home = _isolated_home(monkeypatch, tmp_path)
    monkeypatch.setenv("XDG_CONFIG_HOME", "config-relativa")

    assert xdg_paths.config_home() == home / ".config"


# --------------------------------------------------------------------------- #
# Integración de shell del .mexf
# --------------------------------------------------------------------------- #
def test_install_plan_writes_under_xdg_data_home(monkeypatch, tmp_path):
    home = _isolated_home(monkeypatch, tmp_path)
    data = tmp_path / "xdg" / "data"
    config = tmp_path / "xdg" / "config"
    monkeypatch.setenv("XDG_DATA_HOME", str(data))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(config))

    written = [Path(item) for item in install_plan(
        _plan(tmp_path), platform_name="linux"
    )["written"]]

    assert data / "mime" / "packages" / "demo.xdg.xml" in written
    assert data / "applications" / "demo.xdg--XdgDemo.desktop" in written
    assert any(path.parent.name == "servicemenus" for path in written)
    assert config / "environment.d" / "demo.xdg.conf" in written
    for path in written:
        assert path.is_file()
        assert data in path.parents or config in path.parents
    assert not (home / ".local" / "share" / "mime" / "packages" / "demo.xdg.xml").exists()


def test_uninstall_plan_removes_what_install_plan_wrote_under_xdg(monkeypatch, tmp_path):
    _isolated_home(monkeypatch, tmp_path)
    data = tmp_path / "xdg" / "data"
    config = tmp_path / "xdg" / "config"
    monkeypatch.setenv("XDG_DATA_HOME", str(data))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(config))

    plan = _plan(tmp_path)
    written = [Path(item) for item in install_plan(plan, platform_name="linux")["written"]]
    removed = [Path(item) for item in uninstall_plan(plan, platform_name="linux")["removed"]]

    assert set(written) <= set(removed)
    for path in written:
        assert not path.exists()


def test_config_dir_redirects_environment_d(tmp_path):
    """``config_dir`` deja la configuración fuera del HOME real (pruebas y comprobaciones)."""
    base = tmp_path / "share"
    config = tmp_path / "config"

    written = [Path(item) for item in install_plan(
        _plan(tmp_path),
        base_dir=base,
        config_dir=config,
        platform_name="linux",
    )["written"]]

    environment = config / "demo.xdg.conf"
    assert environment in written
    assert environment.is_file()
    assert not (base / "environment.d").exists()


def test_environment_d_only_plan_writes_nothing_under_data_home(monkeypatch, tmp_path):
    """Un plan con sólo variables no deja carpetas vacías en ``XDG_DATA_HOME``."""
    _isolated_home(monkeypatch, tmp_path)
    data = tmp_path / "xdg" / "data"
    monkeypatch.setenv("XDG_DATA_HOME", str(data))
    document = tmp_path / "env.mexf"
    document.write_text(
        "format: mexf\nversion: 1\nmetadata:\n  id: demo.env\n  name: Demo\n"
        "  version: '1.0'\nenvironments:\n  DEMO: '1'\n",
        encoding="utf-8",
    )

    result = install_plan(load_shell_plan(document), platform_name="linux", thumbnailer=False)

    assert result["skipped"] == []
    assert [Path(item).name for item in result["written"]] == ["demo.env.conf"]
    assert not data.exists()


# --------------------------------------------------------------------------- #
# Otras integraciones del escritorio
# --------------------------------------------------------------------------- #
def test_default_shortcut_dirs_uses_xdg_data_home(monkeypatch, tmp_path):
    from lib.blindcubeEngine import asksome_installer

    _isolated_home(monkeypatch, tmp_path)
    custom = tmp_path / "xdg" / "data"
    monkeypatch.setenv("XDG_DATA_HOME", str(custom))
    monkeypatch.setattr(asksome_installer.sys, "platform", "linux")

    assert asksome_installer.default_shortcut_dirs() == [custom / "applications"]


def test_install_icon_to_system_uses_xdg_data_home(monkeypatch, tmp_path):
    from lib.linux_icon_handler import install_icon_to_system

    home = _isolated_home(monkeypatch, tmp_path)
    custom = tmp_path / "xdg" / "data"
    monkeypatch.setenv("XDG_DATA_HOME", str(custom))

    assert install_icon_to_system(str(ROOT / "app" / "app-icon.ico"), "xdg-demo", 64)

    installed = custom / "icons" / "hicolor" / "64x64" / "apps" / "xdg-demo.png"
    assert installed.is_file()
    assert not list((home / ".local" / "share" / "icons").rglob("xdg-demo.png"))


def test_create_desktop_file_uses_xdg_data_home(monkeypatch, tmp_path):
    from lib.linux_icon_handler import create_desktop_file

    home = _isolated_home(monkeypatch, tmp_path)
    custom = tmp_path / "xdg" / "data"
    monkeypatch.setenv("XDG_DATA_HOME", str(custom))

    created = create_desktop_file(
        str(tmp_path / "proyecto"), "xdg-demo", "XDG Demo", "/opt/xdg/xdg-demo"
    )

    assert created is not None
    assert Path(created) == custom / "applications" / "xdg-demo.desktop"
    assert Path(created).is_file()
    assert not (home / ".local" / "share" / "applications" / "xdg-demo.desktop").exists()


def test_install_shell_integration_uses_xdg_data_home(monkeypatch, tmp_path):
    from lib.native_shell import install_shell_integration

    home = _isolated_home(monkeypatch, tmp_path)
    custom = tmp_path / "xdg" / "data"
    monkeypatch.setenv("XDG_DATA_HOME", str(custom))

    written = [Path(item) for item in install_shell_integration(platform_name="linux")["written"]]

    assert custom / "thumbnailers" / "packagemaker.thumbnailer" in written
    assert custom / "applications" / "packagemaker-package.desktop" in written
    for path in written:
        assert path.is_file()
    assert not (home / ".local" / "share" / "thumbnailers").exists()


def test_xdg_data_home_is_used_by_the_cli_install_path(monkeypatch, tmp_path):
    """El CLI escribe la integración en ``XDG_DATA_HOME``, no en el HOME real."""
    from lib import cliHandler

    home = _isolated_home(monkeypatch, tmp_path)
    data = tmp_path / "xdg" / "data"
    monkeypatch.setenv("XDG_DATA_HOME", str(data))

    result = cliHandler.handle_cli_action(
        "install_mexf_shell", {"path": str(ROOT / "example.mexf"), "json": False}, None
    )

    assert result is not False
    assert (data / "mime" / "packages" / "com.fluthin.packagemaker.xml").is_file()
    assert not (home / ".local" / "share" / "mime" / "packages" / "com.fluthin.packagemaker.xml").exists()
    assert os.environ["XDG_DATA_HOME"] == str(data)
