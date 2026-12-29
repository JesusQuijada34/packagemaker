"""Pruebas del shell nativo (§5.2): metadatos hover, vista previa e integración."""
import hashlib
import hmac
import json
import subprocess
import sys
import urllib.parse
from pathlib import Path
from unittest.mock import patch

import pytest

from lib.blindcubeEngine import asksome_format
from lib.blindcubeEngine.asksome_format import pack_asksome

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def _catalogs_loaded():
    """Carga el catálogo de idioma antes de cada caso.

    Los casos de paquete ilegible sustituyen ``Path.open`` entero para simular
    el error; si el catálogo aún no está en memoria, ``tr()`` intenta leerlo con
    ese ``open`` parcheado y la salida acaba mostrando la clave cruda. El
    resultado dependía del orden de ejecución de la suite.
    """
    from lib import i18n

    i18n._load_lang_file("es")


def _craft_signed_asksome(path, **header_extra):
    """Contenedor mínimo firmado con la clave local para probar el lector."""
    payload = b""
    header = {
        "format": "asksome",
        "format_version": 1,
        "manifest": [],
        "metadata": {},
        "compression": "lzma",
        "encryption": "none",
        "payload_sha256": hashlib.sha256(payload).hexdigest(),
    }
    header.update(header_extra)
    signature = hmac.new(
        asksome_format.KEY, asksome_format._canonical(header) + payload, hashlib.sha256
    ).hexdigest()
    header["signature"] = signature
    header_bytes = asksome_format._canonical(header)
    Path(path).write_bytes(
        asksome_format.MAGIC + len(header_bytes).to_bytes(4, "little") + header_bytes + payload
    )
    return Path(path)


def _make_staging(tmp_path):
    staging = tmp_path / "stage"
    staging.mkdir()
    (staging / "launcher.py").write_text("print('hi')\n", encoding="utf-8")
    return staging


def test_detect_kind(tmp_path):
    from lib.native_shell import detect_kind

    staging = _make_staging(tmp_path)
    artifact = pack_asksome(staging, tmp_path / "a.asksome", metadata={"app": "x"})
    assert detect_kind(artifact) == "asksome"
    other = tmp_path / "plain.txt"
    other.write_text("nope", encoding="utf-8")
    assert detect_kind(other) == "unknown"


def test_package_info_reads_asksome_header(tmp_path):
    from lib.native_shell import package_info

    staging = _make_staging(tmp_path)
    icon = b"\x89PNG\r\n\x1a\nfakeicon"
    artifact = pack_asksome(
        staging,
        tmp_path / "a.asksome",
        metadata={"publisher": "Influent", "app": "demo", "name": "Demo", "version": "v1.0", "platform": "AlphaCube", "signer": "octocat"},
        icon=icon,
    )
    info = package_info(artifact)
    assert info["kind"] == "asksome"
    assert info["identity"]["app"] == "demo"
    assert info["identity"]["signer"] == "octocat"
    assert info["icon_bytes"] == len(icon)
    assert info["mime_type"] == "application/x-asksome"


def test_package_info_survives_encrypted_payload(tmp_path):
    from lib.native_shell import package_info

    staging = _make_staging(tmp_path)
    artifact = pack_asksome(
        staging,
        tmp_path / "enc.asksome",
        metadata={"app": "demo", "name": "Demo", "version": "v1.0"},
        password="s3cret",
        icon=b"ICON",
    )
    info = package_info(artifact)
    assert info["encryption"] != "none"
    assert info["identity"]["app"] == "demo"
    assert info["icon_bytes"] == 4


def test_package_info_rejects_unknown(tmp_path):
    from lib.native_shell import package_info

    plain = tmp_path / "plain.bin"
    plain.write_bytes(b"not a package")
    with pytest.raises(ValueError):
        package_info(plain)


def test_icon_bytes_and_preview_png_passthrough(tmp_path):
    from lib.native_shell import export_icon_preview, icon_bytes

    staging = _make_staging(tmp_path)
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 16
    artifact = pack_asksome(staging, tmp_path / "a.asksome", metadata={"app": "x"}, icon=png)
    assert icon_bytes(artifact) == png
    out = export_icon_preview(artifact, tmp_path / "previews", size=64)
    assert out is not None
    assert out.read_bytes().startswith(b"\x89PNG")


def test_export_preview_returns_none_without_icon(tmp_path):
    from lib.native_shell import export_icon_preview

    staging = _make_staging(tmp_path)
    artifact = pack_asksome(staging, tmp_path / "a.asksome", metadata={"app": "x"})
    assert export_icon_preview(artifact, tmp_path / "previews") is None


def test_write_thumbnailer_and_desktop_entry(tmp_path):
    from lib.native_shell import write_desktop_entry, write_thumbnailer

    thumbnailer = write_thumbnailer(
        tmp_path / "thumbnailers",
        command=["/usr/bin/python3", str(ROOT / "packagemaker.py")],
    )
    content = thumbnailer.read_text(encoding="utf-8")
    assert "[Thumbnailer Entry]" in content
    assert "application/x-asksome" in content
    assert "application/x-iflapp" in content

    desktop = write_desktop_entry(tmp_path / "applications", exec_cmd="packagemaker")
    desktop_content = desktop.read_text(encoding="utf-8")
    assert "MimeType=application/x-iflapp;application/x-asksome;" in desktop_content


def test_install_shell_integration_freedesktop(tmp_path):
    from lib.native_shell import install_shell_integration

    result = install_shell_integration(target_dir=tmp_path, platform_name="linux")
    assert result["skipped"] == []
    written = [Path(p) for p in result["written"]]
    assert any(p.name == "packagemaker.thumbnailer" for p in written)
    assert any(p.name == "packagemaker-thumbnailer" for p in written)
    assert any(p.name == "packagemaker-package.desktop" for p in written)
    assert all(p.is_file() for p in written)


def test_app_command_uses_the_script_from_the_source_tree():
    from lib.native_shell import app_command

    command = app_command(
        frozen=False,
        executable="/usr/bin/python3",
        script=ROOT / "packagemaker.py",
    )
    assert command == ["/usr/bin/python3", str(ROOT / "packagemaker.py")]


def test_desktop_exec_quotes_paths_with_spaces_and_percent():
    from lib.native_shell import desktop_exec

    assert desktop_exec(["/usr/bin/python3"]) == "/usr/bin/python3"
    assert (
        desktop_exec(["/opt/Mis Programas/PackageMaker"])
        == '"/opt/Mis Programas/PackageMaker"'
    )
    assert desktop_exec(["/opt/100% app"]) == '"/opt/100%% app"'


def test_install_shell_integration_uses_the_real_program(tmp_path):
    from lib import native_shell

    result = native_shell.install_shell_integration(
        target_dir=tmp_path, platform_name="linux"
    )
    assert result["skipped"] == []
    desktop = (tmp_path / "applications" / "packagemaker-package.desktop").read_text(
        encoding="utf-8"
    )
    runner = (tmp_path / "thumbnailers" / "packagemaker-thumbnailer").read_text(
        encoding="utf-8"
    )
    assert "Exec=packagemaker %f" not in desktop
    assert "packagemaker.py" in desktop
    assert "-m lib.native_shell" not in runner
    assert "packagemaker.py" in runner
    assert "--thumbnail" in runner


def test_frozen_integration_points_to_the_binary(tmp_path):
    from lib import native_shell

    binary = "/opt/Package Maker/Influent.packagemaker.v3.2.7-26.05-20.13-AlphaCube"
    native_shell.install_shell_integration(
        target_dir=tmp_path, platform_name="linux", command=[binary]
    )
    desktop = (tmp_path / "applications" / "packagemaker-package.desktop").read_text(
        encoding="utf-8"
    )
    entry = (tmp_path / "thumbnailers" / "packagemaker.thumbnailer").read_text(
        encoding="utf-8"
    )
    runner = (tmp_path / "thumbnailers" / "packagemaker-thumbnailer").read_text(
        encoding="utf-8"
    )
    assert f'Exec="{binary}" --open-package %f' in desktop
    assert f'TryExec="{binary}"' in entry
    assert binary in runner
    assert "-m lib.native_shell" not in runner


def test_desktop_entry_hands_the_package_to_the_open_action(tmp_path):
    """El ``.desktop`` pasa el paquete a ``--open-package``, no suelto.

    ``Exec=… %f`` entregaba el archivo como único argumento y ``argparse`` lo
    tomaba por un subcomando: el doble clic terminaba con el uso y el código 2
    sin abrir nada (R-2a7c9d54).
    """
    from lib import native_shell
    from lib.cliHandler import CLIHandler

    desktop = native_shell.write_desktop_entry(
        tmp_path / "applications",
        exec_cmd=native_shell.desktop_exec(["/usr/bin/python3", "packagemaker.py"]),
    )
    body = desktop.read_text(encoding="utf-8")
    assert "Exec=/usr/bin/python3 packagemaker.py --open-package %f" in body

    command = body.split("Exec=", 1)[1].splitlines()[0]
    argv = [part.replace("%f", "/tmp/demo.iflapp") for part in command.split()]
    # argv[0] es el intérprete y argv[1] el guion; el resto es lo que ve argparse.
    args = CLIHandler(base_dir=tmp_path).parse(argv[2:])
    action, data, _options = CLIHandler(base_dir=tmp_path).get_action(args)
    assert action == "open_package"
    assert data == "/tmp/demo.iflapp"


def test_package_summary_reads_asksome_headers(tmp_path):
    """El diálogo «Paquete Abierto» entiende los dos formatos."""
    from lib.native_shell import package_summary

    staging = _make_staging(tmp_path)
    artifact = pack_asksome(
        staging,
        tmp_path / "a.asksome",
        metadata={
            "publisher": "Influent",
            "app": "demo",
            "name": "Demo",
            "version": "v1.0",
            "platform": "AlphaCube",
        },
        icon=b"\x89PNG\r\n\x1a\nfakeicon",
    )
    summary = package_summary(artifact)
    assert "Publisher  : Influent" in summary
    assert "App        : demo (Demo)" in summary
    assert "Plataforma : AlphaCube" in summary
    assert "Icono      : 16 bytes" in summary


def test_cli_thumbnail_generates_the_preview(tmp_path):
    staging = _make_staging(tmp_path)
    png = b"\x89PNG\r\n\x1a\n" + b"3" * 8
    artifact = pack_asksome(
        staging, tmp_path / "a.asksome", metadata={"app": "x"}, icon=png
    )
    destination = tmp_path / "cli.png"
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "packagemaker.py"),
            "--thumbnail",
            str(artifact),
            str(destination),
            "128",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert result.returncode == 0, result.stderr
    assert destination.read_bytes().startswith(b"\x89PNG")


def test_install_shell_integration_windows_scaffold(tmp_path):
    from lib.native_shell import install_shell_integration

    result = install_shell_integration(target_dir=tmp_path, platform_name="win32")
    assert result["written"], result
    reg = Path(result["written"][0])
    assert reg.name == "packagemaker-shell.reg"
    assert reg.read_bytes()[:2] == b"\xff\xfe"  # BOM UTF-16 LE para regedit


def test_thumbnail_main_writes_requested_output(tmp_path):
    from lib.native_shell import thumbnail_main

    staging = _make_staging(tmp_path)
    png = b"\x89PNG\r\n\x1a\n" + b"1" * 8
    artifact = pack_asksome(staging, tmp_path / "a.asksome", metadata={"app": "x"}, icon=png)
    destination = tmp_path / "out.png"
    rc = thumbnail_main([str(artifact), str(destination), "128"])
    assert rc == 0
    assert destination.read_bytes().startswith(b"\x89PNG")


def test_thumbnail_main_leaves_only_the_requested_file(tmp_path):
    from lib.native_shell import thumbnail_main

    staging = _make_staging(tmp_path)
    png = b"\x89PNG\r\n\x1a\n" + b"1" * 8
    artifact = pack_asksome(staging, tmp_path / "a.asksome", metadata={"app": "x"}, icon=png)
    out_dir = tmp_path / "thumbs"
    destination = out_dir / "thumb.png"
    assert thumbnail_main([str(artifact), str(destination), "128"]) == 0
    # Antes quedaba también <paquete>-<tamaño>.png en la caché de miniaturas.
    assert sorted(p.name for p in out_dir.iterdir()) == ["thumb.png"]


def test_thumbnail_main_accepts_the_file_uris_of_the_protocol(tmp_path):
    """El protocolo pasa URIs ``file://`` (``%i`` y ``%o``), no rutas."""
    from lib.native_shell import thumbnail_main

    staging = _make_staging(tmp_path)
    png = b"\x89PNG\r\n\x1a\n" + b"2" * 8
    folder = tmp_path / "mis paquetes"
    folder.mkdir()
    artifact = pack_asksome(staging, folder / "a.asksome", metadata={"app": "x"}, icon=png)
    destination = folder / "vista previa.png"
    source_uri = "file://" + urllib.parse.quote(str(artifact))
    out_uri = "file://" + urllib.parse.quote(str(destination))
    assert thumbnail_main([source_uri, out_uri, "128"]) == 0
    assert destination.read_bytes().startswith(b"\x89PNG")


def test_thumbnail_main_refuses_a_remote_uri(tmp_path):
    from lib.native_shell import thumbnail_main

    destination = tmp_path / "out.png"
    assert thumbnail_main(["https://example.com/a.iflapp", str(destination), "128"]) == 1
    assert not destination.exists()


def test_export_preview_honours_explicit_destination(tmp_path):
    from lib.native_shell import export_icon_preview

    staging = _make_staging(tmp_path)
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 16
    artifact = pack_asksome(staging, tmp_path / "a.asksome", metadata={"app": "x"}, icon=png)
    destination = tmp_path / "custom" / "vista.png"
    out = export_icon_preview(
        artifact, tmp_path / "previews", size=32, destination=destination
    )
    assert out == destination
    assert destination.read_bytes().startswith(b"\x89PNG")
    assert not (tmp_path / "previews").exists()


def test_package_info_exposes_the_asksome_author(tmp_path):
    """El resumen del paquete mostraba ``Autor`` vacío en un ``.asksome`` (R-3d8c5a11)."""
    from lib.native_shell import package_info, package_summary

    artifact = _craft_signed_asksome(
        tmp_path / "autor.asksome",
        metadata={"app": "demo", "name": "Demo", "author": "JesusQuijada34"},
    )
    info = package_info(artifact)
    assert info["identity"]["author"] == "JesusQuijada34"
    assert "JesusQuijada34" in package_summary(artifact)


def test_asksome_header_reads_only_the_header(tmp_path):
    """Leer la cabecera no puede cargar el payload en memoria (R-6b9e2d47)."""
    artifact = _craft_signed_asksome(tmp_path / "grande.asksome", metadata={"app": "demo"})
    with artifact.open("ab") as handle:
        handle.truncate(artifact.stat().st_size + 32 * 1024 * 1024)
    data = artifact.read_bytes()
    reads = []

    class _Handle:
        def __init__(self):
            self.pos = 0

        def read(self, size=-1):
            reads.append(size)
            chunk = data[self.pos:] if size < 0 else data[self.pos:self.pos + size]
            self.pos += len(chunk)
            return chunk

        def __enter__(self):
            return self

        def __exit__(self, *exc_info):
            return False

    with patch.object(Path, "open", return_value=_Handle()):
        header = asksome_format.read_asksome_header(artifact)
    assert header["metadata"]["app"] == "demo"
    assert -1 not in reads
    assert sum(size for size in reads if size > 0) < 4096


def test_package_info_of_a_large_asksome_does_not_load_the_payload(tmp_path):
    """El *hover* del escritorio no puede reservar el tamaño del paquete entero."""
    import tracemalloc

    from lib.native_shell import package_info

    artifact = _craft_signed_asksome(
        tmp_path / "grande.asksome", metadata={"app": "demo"}, icon="SUlDT04="
    )
    with artifact.open("ab") as handle:
        handle.truncate(artifact.stat().st_size + 32 * 1024 * 1024)
    tracemalloc.start()
    try:
        info = package_info(artifact)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert info["identity"]["app"] == "demo"
    assert peak < 1024 * 1024


def test_asksome_reader_rejects_an_absurd_header_length(tmp_path):
    artifact = tmp_path / "largo.asksome"
    artifact.write_bytes(asksome_format.MAGIC + (1 << 30).to_bytes(4, "little"))
    with pytest.raises(ValueError):
        asksome_format.read_asksome_header(artifact)


def test_detect_kind_reads_only_the_header(tmp_path):
    """Mirar la firma no puede cargar el paquete entero en memoria."""
    from lib import native_shell

    target = tmp_path / "grande.iflapp"
    target.write_bytes(b"IFLAPP2\x00" + b"\x00" * 4096)
    data = target.read_bytes()
    reads = []

    class _Handle:
        def read(self, size=-1):
            reads.append(size)
            return data if size < 0 else data[:size]

        def __enter__(self):
            return self

        def __exit__(self, *exc_info):
            return False

    with patch.object(Path, "open", return_value=_Handle()):
        assert native_shell.detect_kind(target) == "iflapp"
    assert reads == [16]


def test_detect_kind_recognises_iflapp(tmp_path):
    from lib.blindcubeEngine.iflapp_format import pack_iflapp
    from lib.native_shell import detect_kind

    staging = _make_staging(tmp_path)
    artifact = pack_iflapp(
        staging,
        tmp_path / "a.iflapp",
        details=b"<details><publisher>Acme</publisher><app>demo</app></details>",
    )
    assert detect_kind(artifact) == "iflapp"


def test_shell_info_cli_helper(tmp_path, capsys):
    from lib.cliHandler import NativeShellHelper

    staging = _make_staging(tmp_path)
    artifact = pack_asksome(
        staging,
        tmp_path / "a.asksome",
        metadata={"app": "demo", "name": "Demo", "version": "v1.0"},
        icon=b"ICON",
    )
    assert NativeShellHelper.info({"path": str(artifact), "json": True}) is True
    payload = json.loads(capsys.readouterr().out)
    assert payload["identity"]["app"] == "demo"


def test_package_info_rejects_malformed_header(tmp_path):
    from lib.native_shell import package_info

    artifact = _craft_signed_asksome(tmp_path / "bad.asksome", metadata=[])
    with pytest.raises(ValueError):
        package_info(artifact)


def test_invalid_base64_icon_does_not_break_shell_info(tmp_path):
    from lib.native_shell import icon_bytes, package_info

    artifact = _craft_signed_asksome(tmp_path / "icon.asksome", icon="abcde")
    assert icon_bytes(artifact) is None
    assert package_info(artifact)["icon_bytes"] == 0


def _run_native_shell(*args):
    return subprocess.run(
        [sys.executable, "-m", "lib.native_shell", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )


def test_info_cli_without_argument_reports_usage():
    result = _run_native_shell("--info")
    assert result.returncode == 2
    assert "uso:" in result.stderr
    assert "Traceback" not in result.stderr


def test_info_cli_with_unknown_file_reports_error(tmp_path):
    target = tmp_path / "desconocido.iflapp"
    target.write_bytes(b"no es un paquete")
    result = _run_native_shell("--info", str(target))
    assert result.returncode == 1
    assert "[ERROR]" in result.stderr
    assert "Traceback" not in result.stderr


def test_shell_info_reports_unreadable_package_without_traceback(tmp_path, capsys):
    from lib.cliHandler import NativeShellHelper

    target = tmp_path / "sin-permiso.iflapp"
    target.write_bytes(b"IFLAPP" + b"\x00" * 32)
    with patch.object(
        Path, "open", side_effect=PermissionError(13, "denegado", str(target))
    ):
        ok = NativeShellHelper.info({"path": str(target)})
    captured = capsys.readouterr()
    assert ok is False
    assert "[ERROR]" in captured.out
    assert "Traceback" not in captured.out


def test_shell_info_json_keeps_stdout_clean_when_package_unreadable(tmp_path, capsys):
    from lib.cliHandler import NativeShellHelper

    target = tmp_path / "sin-permiso.iflapp"
    target.write_bytes(b"IFLAPP" + b"\x00" * 32)
    with patch.object(
        Path, "open", side_effect=PermissionError(13, "denegado", str(target))
    ):
        ok = NativeShellHelper.info({"path": str(target), "json": True})
    captured = capsys.readouterr()
    assert ok is False
    assert captured.out == ""
    assert "[ERROR]" in captured.err


def test_shell_info_reports_blocked_preview_directory(tmp_path, capsys):
    from lib.cliHandler import NativeShellHelper

    staging = _make_staging(tmp_path)
    artifact = pack_asksome(
        staging,
        tmp_path / "a.asksome",
        icon=b"\x89PNG\r\n\x1a\n" + b"0" * 16,
    )
    blocked = tmp_path / "blocked"
    blocked.write_text("no es un directorio", encoding="utf-8")
    ok = NativeShellHelper.info({"path": str(artifact), "preview": str(blocked)})
    captured = capsys.readouterr()
    assert ok is False
    assert "No se pudo exportar la vista previa" in captured.out
    assert "Traceback" not in captured.out


def test_thumbnail_main_handles_unreadable_source(tmp_path):
    from lib import native_shell

    target = tmp_path / "sin-permiso.iflapp"
    target.write_bytes(b"IFLAPP" + b"\x00" * 32)
    with patch.object(
        Path, "open", side_effect=PermissionError(13, "denegado", str(target))
    ):
        code = native_shell.thumbnail_main([str(target), str(tmp_path / "out.png"), "64"])
    assert code == 1
