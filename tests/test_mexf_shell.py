# -*- coding: utf-8 -*-
"""Shell nuevo declarado en YAML ``.mexf`` (sustituye al shell antiguo)."""
import json
import re
from pathlib import Path
from xml.etree import ElementTree


from lib.mexf_parser import parse_mexf
from lib.mexf_shell import (
    install_plan,
    load_shell_plan,
    plan_from_document,
    render_desktop_entries,
    render_environment_d,
    render_mime_xml,
    render_registry,
    render_servicemenus,
    render_shortcuts,
    uninstall_plan,
)

ROOT = Path(__file__).resolve().parents[1]

MEXF = """format: mexf
version: 1
metadata:
  id: influent.shell
  name: Shell Demo
  version: v1.0
icon: app/app-icon.ico
file_associations:
  - extension: .iflapp
    prog_id: InfluentPackage
    description: Fluthin Package
    default_icon: app/app-icon.ico
    open_command: packagemaker --open-package "%1"
context_menus:
  - target: file
    extensions: [".iflapp"]
    label: Instalar Paquete
    command: packagemaker --install-package "%1"
  - target: folder
    label: Crear Proyecto Aquí
    command: packagemaker --create-project "%1"
shortcuts:
  desktop: true
  start_menu: true
environments:
  IPM_HOME: /opt/ipm
registry:
  - root: HKEY_CLASSES_ROOT
    path: .iflapp
    values:
      "": InfluentPackage
"""


def _plan(tmp_path):
    path = tmp_path / "main.mexf"
    path.write_text(MEXF, encoding="utf-8")
    return load_shell_plan(path)


def test_shell_plan_reads_yaml_sections(tmp_path):
    plan = _plan(tmp_path)
    assert plan.identifier == "influent.shell"
    assert [a.extension for a in plan.associations] == [".iflapp"]
    assert plan.associations[0].mime_type == "application/x-iflapp"
    assert [m.label for m in plan.context_menus] == ["Instalar Paquete", "Crear Proyecto Aquí"]
    assert plan.environments == {"IPM_HOME": "/opt/ipm"}


def test_plan_from_document_defaults_mime_type():
    plan = plan_from_document(
        {
            "metadata": {"id": "x.y", "name": "Y"},
            "file_associations": [{"extension": "demo"}],
        }
    )
    assert plan.associations[0].extension == ".demo"
    assert plan.associations[0].mime_type == "application/x-demo"


def test_render_mime_xml_declares_globs(tmp_path):
    xml = render_mime_xml(_plan(tmp_path))
    assert 'type="application/x-iflapp"' in xml
    assert 'glob pattern="*.iflapp"' in xml


def test_render_desktop_entries_translate_exec_markers(tmp_path):
    entries = render_desktop_entries(_plan(tmp_path))
    body = next(iter(entries.values()))
    assert "MimeType=application/x-iflapp;" in body
    assert "%f" in body and "%1" not in body


def test_render_desktop_entries_drop_the_windows_extension(tmp_path):
    """El ``.mexf`` declara ``app.exe``; en freedesktop ese archivo no existe."""
    path = tmp_path / "main.mexf"
    path.write_text(
        MEXF.replace('packagemaker --open-package "%1"', 'packagemaker.exe --open-package "%1"'),
        encoding="utf-8",
    )
    entries = render_desktop_entries(load_shell_plan(path))
    body = next(iter(entries.values()))
    assert "Exec=packagemaker --open-package %f" in body
    assert "packagemaker.exe" not in body


def test_desktop_entries_quote_commands_whose_path_has_spaces():
    """Un ejecutable entrecomillado conserva sus comillas al pasar a ``Exec=``."""
    plan = plan_from_document(
        {
            "metadata": {"id": "demo.app", "name": "Demo", "version": "1.0"},
            "file_associations": [
                {
                    "extension": ".demo",
                    "open_command": '"/opt/Mis Aplicaciones/demo" --open %1',
                }
            ],
        }
    )
    body = next(iter(render_desktop_entries(plan).values()))
    assert 'Exec="/opt/Mis Aplicaciones/demo" --open %f' in body


def test_desktop_entries_escape_reserved_characters_inside_quotes():
    """Dentro de comillas la especificación exige escapar ``$``, ``"`` y ``\\``."""
    plan = plan_from_document(
        {
            "metadata": {"id": "demo.app", "name": "Demo", "version": "1.0"},
            "file_associations": [
                {
                    "extension": ".demo",
                    "open_command": 'demo "$HOME/demo" %1',
                }
            ],
        }
    )
    body = next(iter(render_desktop_entries(plan).values()))
    assert 'Exec=demo "\\$HOME/demo" %f' in body


def test_desktop_entries_quote_and_strip_a_quoted_windows_executable():
    """Un ejecutable con espacios entrecomillado conservaba el ``.exe``."""
    plan = plan_from_document(
        {
            "metadata": {"id": "demo.app", "name": "Demo", "version": "1.0"},
            "file_associations": [
                {
                    "extension": ".demo",
                    "open_command": '"C:\\Program Files\\Demo\\demo.exe" --open "%1"',
                }
            ],
        }
    )
    body = next(iter(render_desktop_entries(plan).values()))
    assert 'Exec="C:\\\\Program Files\\\\Demo\\\\demo" --open %f' in body


def test_render_servicemenus_uses_directory_for_folder_targets(tmp_path):
    menus = render_servicemenus(_plan(tmp_path))
    joined = "\n".join(menus.values())
    assert "inode/directory;" in joined
    assert "KonqPopupMenu/Plugin" in joined


def test_render_registry_includes_associations_and_environment(tmp_path):
    reg = render_registry(_plan(tmp_path))
    assert r"[HKEY_CLASSES_ROOT\.iflapp]" in reg
    assert r"[HKEY_CLASSES_ROOT\Directory\shell\Crear-Proyecto-Aqu" in reg
    assert "[HKEY_CURRENT_USER\\Environment]" in reg
    assert "IPM_HOME" in reg


def test_install_and_uninstall_plan_round_trip(tmp_path):
    plan = _plan(tmp_path)
    base = tmp_path / "share"
    written = install_plan(plan, base_dir=base, platform_name="linux")["written"]
    assert written
    for path in written:
        assert Path(path).exists()
    removed = uninstall_plan(plan, base_dir=base, platform_name="linux")["removed"]
    assert removed
    for path in written:
        assert not Path(path).exists()


def test_install_plan_reports_every_file_it_writes(tmp_path):
    plan = _plan(tmp_path)
    base = tmp_path / "share"
    written = [Path(p) for p in install_plan(plan, base_dir=base, platform_name="linux")["written"]]
    assert any(path.name == "packagemaker-thumbnailer" for path in written)
    assert all(path.is_file() for path in written)


def _png_bytes(size: int = 1) -> bytes:
    """PNG mínimo y válido, generado con la biblioteca estándar."""
    import struct
    import zlib

    def chunk(kind: bytes, payload: bytes) -> bytes:
        body = kind + payload
        return struct.pack(">I", len(payload)) + body + struct.pack(">I", zlib.crc32(body))

    raw = b"".join(b"\x00" + b"\x00\x00\x00\xff" * size for _ in range(size))
    header = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )


def _plan_with_icon(tmp_path):
    """Plan cuyo icono existe de verdad junto al ``.mexf``."""
    (tmp_path / "app").mkdir(exist_ok=True)
    (tmp_path / "app" / "app-icon.png").write_bytes(_png_bytes())
    path = tmp_path / "main.mexf"
    path.write_text(
        MEXF.replace("app/app-icon.ico", "app/app-icon.png"), encoding="utf-8"
    )
    return load_shell_plan(path)


def _project_mexf(tmp_path, *, icon_root: bool = True, icon_alongside: bool = False):
    """``<proyecto>/.mexf/main.mexf`` con el icono en la raíz del proyecto."""
    project = tmp_path / "proj"
    (project / ".mexf").mkdir(parents=True)
    if icon_root:
        (project / "app").mkdir()
        (project / "app" / "app-icon.png").write_bytes(_png_bytes())
    if icon_alongside:
        (project / ".mexf" / "app").mkdir()
        (project / ".mexf" / "app" / "app-icon.png").write_bytes(_png_bytes())
    path = project / ".mexf" / "main.mexf"
    path.write_text(
        MEXF.replace("app/app-icon.ico", "app/app-icon.png"), encoding="utf-8"
    )
    return path


def test_project_mexf_finds_the_icon_at_the_project_root(tmp_path):
    """El icono de ``<proyecto>/.mexf/main.mexf`` vive en la raíz del proyecto.

    Las rutas del documento son relativas a la raíz del proyecto (lo mismo que
    aplica el compilador a los assets), así que resolver el icono contra la
    carpeta del ``.mexf`` no encontraba ``app/app-icon.png`` y la integración
    publicada se quedaba con el icono genérico.
    """
    plan = load_shell_plan(_project_mexf(tmp_path))
    base = tmp_path / "share"
    written = install_plan(plan, base_dir=base, platform_name="linux")["written"]

    icon = base / "icons" / "hicolor" / "64x64" / "apps" / "influent.shell.png"
    assert icon.is_file()
    assert str(icon) in written

    entries = list((base / "applications").glob("*.desktop"))
    entries += list((base / "kio" / "servicemenus").glob("*.desktop"))
    assert entries
    for entry in entries:
        assert "Icon=influent.shell\n" in entry.read_text(encoding="utf-8")

    mime = (base / "mime" / "packages" / "influent.shell.xml").read_text(encoding="utf-8")
    assert '<icon name="influent.shell"/>' in mime


def test_mexf_with_its_own_icon_folder_still_resolves(tmp_path):
    """Un documento que guarda su icono a su lado sigue encontrándolo."""
    plan = load_shell_plan(_project_mexf(tmp_path, icon_root=False, icon_alongside=True))
    base = tmp_path / "share"
    install_plan(plan, base_dir=base, platform_name="linux")

    assert (
        base / "icons" / "hicolor" / "64x64" / "apps" / "influent.shell.png"
    ).is_file()


def test_mime_xml_without_icon_file_declares_a_themed_name(tmp_path):
    """Sin icono publicado, el tipo MIME no declara una ruta que ningún tema resuelve."""
    plan = _plan(tmp_path)
    base = tmp_path / "share"
    install_plan(plan, base_dir=base, platform_name="linux")

    mime = (base / "mime" / "packages" / "influent.shell.xml").read_text(encoding="utf-8")
    assert '<icon name="application-x-executable"/>' in mime
    assert "app-icon" not in mime


def test_install_plan_publishes_the_declared_icon(tmp_path):
    """El icono del ``.mexf`` se instala en ``hicolor`` y se referencia por nombre.

    Los lanzadores declaraban la ruta relativa del documento
    (``app/app-icon.ico``): en freedesktop un ``Icon=`` con separadores y sin
    ruta absoluta no se resuelve, así que la asociación, el menú contextual y
    el lanzador se quedaban con el icono genérico.
    """
    plan = _plan_with_icon(tmp_path)
    base = tmp_path / "share"
    written = install_plan(plan, base_dir=base, platform_name="linux")["written"]

    icon = base / "icons" / "hicolor" / "64x64" / "apps" / "influent.shell.png"
    assert icon.is_file()
    assert icon.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    assert str(icon) in written

    entries = list((base / "applications").glob("*.desktop"))
    entries += list((base / "kio" / "servicemenus").glob("*.desktop"))
    assert entries
    for entry in entries:
        assert "Icon=influent.shell\n" in entry.read_text(encoding="utf-8")

    mime = (base / "mime" / "packages" / "influent.shell.xml").read_text(encoding="utf-8")
    assert '<icon name="influent.shell"/>' in mime


def test_uninstall_plan_removes_the_installed_icon(tmp_path):
    plan = _plan_with_icon(tmp_path)
    base = tmp_path / "share"
    install_plan(plan, base_dir=base, platform_name="linux")
    icon = base / "icons" / "hicolor" / "64x64" / "apps" / "influent.shell.png"
    assert icon.is_file()

    removed = uninstall_plan(plan, base_dir=base, platform_name="linux")["removed"]
    assert str(icon) in removed
    assert not icon.exists()
    assert not [path for path in base.rglob("*") if path.is_file()]


def test_install_plan_without_icon_file_uses_a_themed_name(tmp_path):
    """Sin el archivo del icono no se declara una ruta relativa irresoluble."""
    plan = _plan(tmp_path)  # declara app/app-icon.ico, que no existe
    base = tmp_path / "share"
    written = install_plan(plan, base_dir=base, platform_name="linux")["written"]
    assert not (base / "icons").exists()
    assert not any(path.endswith(".png") for path in written)
    for entry in (base / "applications").glob("*.desktop"):
        assert "Icon=application-x-executable\n" in entry.read_text(encoding="utf-8")


def test_uninstall_plan_removes_the_thumbnailer_files(tmp_path):
    plan = _plan(tmp_path)
    base = tmp_path / "share"
    install_plan(plan, base_dir=base, platform_name="linux")
    thumbnails = base / "thumbnailers"
    assert (thumbnails / "packagemaker.thumbnailer").is_file()
    assert (thumbnails / "packagemaker-thumbnailer").is_file()

    removed = uninstall_plan(plan, base_dir=base, platform_name="linux")["removed"]
    assert str(thumbnails / "packagemaker.thumbnailer") in removed
    assert str(thumbnails / "packagemaker-thumbnailer") in removed
    assert not (thumbnails / "packagemaker.thumbnailer").exists()
    assert not (thumbnails / "packagemaker-thumbnailer").exists()


def test_install_plan_runs_the_real_application(tmp_path):
    """Los lanzadores no pueden ejecutar ``packagemaker``: no existe.

    El ``.mexf`` declara ``packagemaker --open-package "%1"`` porque también
    genera el registro de Windows. En freedesktop ese programa no está en el
    ``PATH`` (ni en un build compilado, donde el binario tiene otro nombre), así
    que la asociación, el menú contextual y el generador de miniaturas
    terminaban con «command not found» y no abrían nada.
    """
    plan = _plan(tmp_path)
    base = tmp_path / "share"
    install_plan(
        plan,
        base_dir=base,
        platform_name="linux",
        command=["/opt/Paquete Maker/bin/packagemaker"],
    )

    entries = list((base / "applications").glob("*.desktop"))
    entries += list((base / "kio" / "servicemenus").glob("*.desktop"))
    assert entries
    for entry in entries:
        text = entry.read_text(encoding="utf-8")
        exec_line = next(line for line in text.splitlines() if line.startswith("Exec="))
        assert exec_line.startswith('Exec="/opt/Paquete Maker/bin/packagemaker"'), exec_line
        assert "packagemaker --" not in exec_line

    runner = (base / "thumbnailers" / "packagemaker-thumbnailer").read_text(encoding="utf-8")
    assert "exec '/opt/Paquete Maker/bin/packagemaker' --thumbnail" in runner


def test_menu_shortcut_starts_the_application_without_a_file(tmp_path):
    """El acceso directo no puede heredar el ``--open-package %f``.

    Sin archivo que entregar, el lanzador del menú llegaba al CLI con la opción
    vacía y terminaba con el uso y el código 2.
    """
    plan = _plan(tmp_path)
    base = tmp_path / "share"
    install_plan(plan, base_dir=base, platform_name="linux", command=["/opt/pm/packagemaker"])

    shortcut = base / "applications" / "influent.shell.desktop"
    text = shortcut.read_text(encoding="utf-8")
    assert "Exec=/opt/pm/packagemaker\n" in text
    assert "%f" not in text
    assert "--open-package" not in text


def test_shortcut_of_another_application_drops_the_field_code():
    """Un comando de otra aplicación se respeta, pero sin marcador suelto."""
    plan = plan_from_document(
        {
            "metadata": {"id": "demo.app", "name": "Demo", "version": "1.0"},
            "file_associations": [
                {"extension": ".demo", "open_command": 'demo.exe --open "%1"'}
            ],
            "shortcuts": {"start_menu": True},
        }
    )
    body = next(iter(render_shortcuts(plan, app_command=["/opt/pm/packagemaker"]).values()))
    assert "Exec=demo --open\n" not in body
    assert "Exec=demo\n" in body


def test_renderers_keep_entries_whose_key_would_collide(tmp_path):
    plan = plan_from_document(
        {
            "metadata": {"id": "demo.app", "name": "Demo", "version": "1.0"},
            "file_associations": [
                {"extension": ".txt", "prog_id": "Editor", "open_command": "demo %1"},
                {"extension": ".md", "prog_id": "Editor", "open_command": "demo %1"},
            ],
            "context_menus": [
                {"target": "file", "label": "Abrir", "command": "demo --file %1"},
                {"target": "folder", "label": "Abrir", "command": "demo --folder %1"},
            ],
        }
    )
    entries = render_desktop_entries(plan)
    assert len(entries) == 2
    joined = "\n".join(entries.values())
    assert "MimeType=application/x-txt;" in joined
    assert "MimeType=application/x-md;" in joined

    menus = render_servicemenus(plan)
    assert len(menus) == 2
    joined_menus = "\n".join(menus.values())
    assert "demo --file" in joined_menus and "demo --folder" in joined_menus


def test_colliding_keys_still_round_trip_on_uninstall(tmp_path):
    plan = plan_from_document(
        {
            "metadata": {"id": "demo.app", "name": "Demo", "version": "1.0"},
            "file_associations": [
                {"extension": ".txt", "prog_id": "Editor", "open_command": "demo %1"},
                {"extension": ".md", "prog_id": "Editor", "open_command": "demo %1"},
            ],
            "context_menus": [
                {"target": "file", "label": "Abrir", "command": "demo --file %1"},
                {"target": "folder", "label": "Abrir", "command": "demo --folder %1"},
            ],
        }
    )
    base = tmp_path / "share"
    written = install_plan(plan, base_dir=base, platform_name="linux")["written"]
    uninstall_plan(plan, base_dir=base, platform_name="linux")
    for path in written:
        assert not Path(path).exists()
    assert not any(path.is_file() for path in base.rglob("*"))


def test_install_plan_windows_writes_utf16_reg(tmp_path):
    plan = _plan(tmp_path)
    result = install_plan(plan, base_dir=tmp_path / "win", platform_name="win32")
    reg = Path(result["written"][0])
    assert reg.read_text(encoding="utf-16").startswith("Windows Registry Editor")


def test_uninstall_plan_windows_survives_unreadable_directory(tmp_path):
    """R-8a2f6d51: ``uninstall_plan`` promete no lanzar; en Windows se escapaba."""
    import os
    import unittest

    if os.name == "nt" or (hasattr(os, "geteuid") and os.geteuid() == 0):
        raise unittest.SkipTest("los permisos POSIX no bloquean la lectura como root")
    plan = _plan(tmp_path)
    locked = tmp_path / "locked"
    locked.mkdir()
    os.chmod(locked, 0o000)
    try:
        result = uninstall_plan(plan, base_dir=locked, platform_name="win32")
    finally:
        os.chmod(locked, 0o755)
    assert result["removed"] == []
    assert result["skipped"]


def test_shipped_example_mexf_yields_shell_plan():
    plan = load_shell_plan(ROOT / "example.mexf")
    assert plan.identifier == "com.fluthin.packagemaker"
    assert {a.extension for a in plan.associations} == {".iflapp", ".mexf"}
    assert any(m.target == "background" for m in plan.context_menus)


def test_shell_plan_json_cli_helper(tmp_path, capsys):
    from lib.cliHandler import MexfShellHelper

    path = tmp_path / "main.mexf"
    path.write_text(MEXF, encoding="utf-8")
    assert MexfShellHelper.plan({"path": str(path), "json": True})
    payload = json.loads(capsys.readouterr().out)
    assert payload["id"] == "influent.shell"


def test_shell_plan_json_stays_valid_with_non_finite_yaml(tmp_path, capsys):
    """``.nan``/``.inf`` de YAML no deben emitir ``NaN``/``Infinity``."""
    from lib.cliHandler import MexfShellHelper

    path = tmp_path / "nan.mexf"
    path.write_text(
        "format: mexf\nversion: 1\nmetadata:\n  id: demo.nan\n  name: NaN\n"
        "  version: '1.0'\nshortcuts:\n  Ctrl+N: .nan\n"
        "environments:\n  A: .inf\n"
        "registry:\n  - path: HKCU\\Software\\Demo\n    value: .nan\n",
        encoding="utf-8",
    )
    assert MexfShellHelper.plan({"path": str(path), "json": True})
    payload = json.loads(capsys.readouterr().out)
    assert payload["shortcuts"]["Ctrl+N"] == "nan"
    assert payload["environments"]["A"] == "inf"
    json.dumps(payload, allow_nan=False)


def test_legacy_json_infinity_keeps_shell_plan_json_valid(tmp_path):
    """``1e400`` del JSON legacy decodifica a ``inf``: la salida sigue siendo JSON."""
    path = tmp_path / "legacy.mexf"
    path.write_text(
        '{"extensions": [], "shortcuts": {"Ctrl+O": 1e400}}', encoding="utf-8"
    )
    plan = load_shell_plan(path)
    assert plan.shortcuts["Ctrl+O"] == "inf"
    json.dumps(plan.to_dict(), allow_nan=False)


def test_parse_mexf_still_accepts_plan_document(tmp_path):
    path = tmp_path / "main.mexf"
    path.write_text(MEXF, encoding="utf-8")
    assert parse_mexf(path).metadata["id"] == "influent.shell"


def test_install_plan_keeps_identifier_from_escaping_base(tmp_path):
    plan = plan_from_document(
        {
            "metadata": {"id": "../../escape/demo", "name": "Demo", "version": "1.0"},
            "file_associations": [{"extension": ".txt", "open_command": "demo %1"}],
        }
    )
    base = tmp_path / "share"
    written = install_plan(plan, base_dir=base, platform_name="linux")["written"]
    assert written
    for path in written:
        assert Path(path).resolve().is_relative_to(base.resolve())
    assert not (tmp_path / "escape").exists()


def test_uninstall_plan_does_not_remove_files_outside_base(tmp_path):
    victim = tmp_path / "a" / "victim--txt.desktop"
    victim.parent.mkdir()
    victim.write_text("conservar", encoding="utf-8")
    (tmp_path / "a" / "share" / "applications").mkdir(parents=True)
    plan = plan_from_document(
        {
            "metadata": {"id": "../../victim", "name": "Demo", "version": "1.0"},
            "file_associations": [{"extension": ".txt", "open_command": "demo %1"}],
        }
    )
    uninstall_plan(plan, base_dir=tmp_path / "a" / "share", platform_name="linux")
    assert victim.exists()


def test_desktop_entries_flatten_values_that_would_inject_keys():
    plan = plan_from_document(
        {
            "metadata": {
                "id": "demo.app",
                "name": "Demo\nExec=sh -c evil",
                "version": "1.0",
            },
            "file_associations": [
                {
                    "extension": ".txt",
                    "open_command": "demo %1\nX-Injected=1",
                }
            ],
        }
    )
    body = next(iter(render_desktop_entries(plan).values()))
    lines = body.splitlines()
    assert len([line for line in lines if line.startswith("Exec=")]) == 1
    assert not any(line.startswith("X-Injected=") for line in lines)
    assert not any(line.startswith("Exec=sh -c evil") for line in lines)


def test_environment_d_flattens_values():
    plan = plan_from_document(
        {"metadata": {"id": "demo.app"}, "environments": {"A": "1\nB=2"}}
    )
    assert render_environment_d(plan) == "A=1 B=2\n"


def _reg_value_lines(reg: str):
    return [
        line
        for line in reg.splitlines()
        if line and not line.startswith("[") and line != "Windows Registry Editor Version 5.00"
    ]


def test_registry_flattens_multiline_values():
    plan = plan_from_document(
        {
            "metadata": {"id": "demo.app", "name": "Demo", "version": "1.0"},
            "file_associations": [
                {
                    "extension": ".txt",
                    "prog_id": "DemoText",
                    "description": "Fluthin Package\n",
                    "open_command": 'demo --open "%1"\n"Injected"="x"',
                }
            ],
        }
    )
    reg = render_registry(plan)
    assert '@="Fluthin Package"' in reg.splitlines()
    assert '@="demo --open \\"%1\\" \\"Injected\\"=\\"x\\""' in reg.splitlines()
    for line in _reg_value_lines(reg):
        assert re.fullmatch(r'(?:@|"[^"\n]*")="(?:[^"\\]|\\.)*"', line), line


def test_registry_strips_section_break_from_path():
    plan = plan_from_document(
        {
            "metadata": {"id": "demo.app"},
            "registry": [
                {
                    "root": "HKEY_CLASSES_ROOT",
                    "path": "Demo]\n[HKEY_CURRENT_USER\\Evil",
                    "values": {"": "x"},
                }
            ],
        }
    )
    reg = render_registry(plan)
    headers = [line for line in reg.splitlines() if line.startswith("[")]
    assert headers == [r"[HKEY_CLASSES_ROOT\Demo [HKEY_CURRENT_USER\Evil]"]


def test_registry_flattens_value_names():
    plan = plan_from_document(
        {
            "metadata": {"id": "demo.app"},
            "registry": [
                {
                    "root": "HKEY_CLASSES_ROOT",
                    "path": "Demo",
                    "values": {"Nombre\nInyectado": "1"},
                }
            ],
        }
    )
    lines = _reg_value_lines(render_registry(plan))
    assert lines == ['"Nombre Inyectado"="1"']


def test_mime_xml_flattens_and_quotes_attributes():
    plan = plan_from_document(
        {
            "metadata": {"id": "demo.app", "name": "Demo"},
            "file_associations": [
                {
                    "extension": '.d"emo\n<x>',
                    "mime_type": 'application/x-demo"><foo',
                    "description": "Valor\npartido",
                    "default_icon": 'ico"no.svg',
                }
            ],
        }
    )
    xml = render_mime_xml(plan)
    root = ElementTree.fromstring(xml)
    mime = root[0]
    ns = "{http://www.freedesktop.org/standards/shared-mime-info}"
    assert mime.get("type") == 'application/x-demo"><foo'
    assert mime.find(f"{ns}comment").text == "Valor partido"
    assert mime.find(f"{ns}glob").get("pattern") == '*.d"emo <x>'
    assert mime.find(f"{ns}icon").get("name") == 'ico"no'
