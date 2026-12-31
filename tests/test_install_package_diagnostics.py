# -*- coding: utf-8 -*-
"""Un paquete ilegible se informa sin volcar la traza ni tocar el destino.

``IFLAPPInstallerWorker`` abría cualquier archivo que no fuera el contenedor
v2 con ``zipfile.ZipFile``. Un ``.iflapp`` a medias, una página de error
guardada con esa extensión, un archivo vacío o un ``.asksome`` lanzaban
``BadZipFile`` —que no es ``OSError``—, y el manejador genérico del worker
volcaba la traza completa en el registro de la ventana y en la salida de
``updater.py --install``. Una cabecera truncada y un ZIP con ``..`` hacían lo
mismo con ``IflappError`` y ``UnsafeZipMemberError``.
"""
import os
import stat
import zipfile
from pathlib import Path

import pytest

DETAILS = """<?xml version="1.0" encoding="utf-8"?>
<app>
  <publisher>Acme</publisher>
  <app>demo</app>
  <name>Demo</name>
  <version>v1.0-26.12-06.03</version>
  <platform>Danenone</platform>
  <author>Tester</author>
</app>
"""


def _write(root: Path, relative: str, text: str) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _installed_app(tmp_path: Path) -> Path:
    target = tmp_path / "apps" / "Acme.demo.v1.0-26.12-06.03-Danenone"
    _write(target, "details.xml", DETAILS)
    _write(target, "main.py", "print('demo')\n")
    _write(target, "data/usuario.db", "datos\n")
    return target


def _failed_install(package: Path, target: Path, capsys) -> str:
    """Ejecuta el worker y devuelve el aviso, exigiendo que no haya traza."""
    from lib.coreUpdater.workers import IFLAPPInstallerWorker

    worker = IFLAPPInstallerWorker(str(package), str(target))
    assert worker.run() is False
    assert worker.error
    captured = capsys.readouterr()
    assert "Traceback" not in captured.out
    assert "Traceback" not in captured.err
    return worker.error


def _valid_container(tmp_path: Path) -> Path:
    from lib.blindcubeEngine.iflapp_format import pack_iflapp

    source = tmp_path / "source"
    _write(source, "details.xml", DETAILS)
    _write(source, "main.py", "print('demo')\n")
    package = tmp_path / "Acme.demo.v1.0-26.12-06.03-Danenone.iflapp"
    pack_iflapp(source, package)
    return package


def test_plain_text_file_is_reported_as_not_a_package(tmp_path, capsys):
    package = tmp_path / "pagina.iflapp"
    package.write_text("<html>404</html>", encoding="utf-8")

    message = _failed_install(package, tmp_path / "apps", capsys)

    assert "no es un paquete .iflapp" in message
    assert "No se ha modificado nada" in message


def test_empty_file_is_reported_as_not_a_package(tmp_path, capsys):
    package = tmp_path / "vacio.iflapp"
    package.write_bytes(b"")

    message = _failed_install(package, tmp_path / "apps", capsys)

    assert "no es un paquete .iflapp" in message


def test_asksome_is_named_and_points_to_its_own_command(tmp_path, capsys):
    package = tmp_path / "Demo.asksome"
    package.write_bytes(b"ASKSOME1\x00" + b"\x00" * 64)

    message = _failed_install(package, tmp_path / "apps", capsys)

    assert ".asksome" in message
    assert "--install-asksome" in message


def test_truncated_container_is_reported_without_touching_the_install(
    tmp_path, capsys
):
    target = _installed_app(tmp_path)
    container = _valid_container(tmp_path)
    truncated = tmp_path / "cortado.iflapp"
    truncated.write_bytes(container.read_bytes()[:120])

    message = _failed_install(truncated, target, capsys)

    assert "no se pudo extraer" in message
    assert (target / "main.py").read_text(encoding="utf-8") == "print('demo')\n"
    assert (target / "data" / "usuario.db").read_text(encoding="utf-8") == "datos\n"
    assert not (target / "data" / "update-backup").exists()


def test_zip_traversal_is_rejected_before_writing(tmp_path, capsys):
    package = tmp_path / "malo.iflapp"
    with zipfile.ZipFile(package, "w") as archive:
        archive.writestr("details.xml", DETAILS)
        archive.writestr("../fuera.txt", "x")

    message = _failed_install(package, tmp_path / "apps", capsys)

    assert "Path traversal" in message
    assert not (tmp_path / "fuera.txt").exists()


def test_fifo_does_not_block_and_is_reported(tmp_path, capsys):
    if not hasattr(os, "mkfifo"):
        pytest.skip("sin FIFO en esta plataforma")
    package = tmp_path / "tuberia.iflapp"
    os.mkfifo(package)

    message = _failed_install(package, tmp_path / "apps", capsys)

    # ``os.path.isfile`` ya descarta la tubería antes de abrirla, así que el
    # aviso es el de un archivo de paquete inválido (lo importante es que no
    # se quede esperando a un escritor que nunca llega).
    assert "archivo de paquete válido" in message
    assert stat.S_ISFIFO(os.stat(package).st_mode)


def test_valid_package_still_installs(tmp_path):
    from lib.coreUpdater.workers import IFLAPPInstallerWorker

    package = _valid_container(tmp_path)
    target = tmp_path / "apps" / "Demo"

    worker = IFLAPPInstallerWorker(str(package), str(target))

    assert worker.run() is True
    assert (target / "details.xml").is_file()
    assert (target / "main.py").is_file()


def test_downloaded_html_is_reported_without_touching_the_install(
    tmp_path, capsys, monkeypatch
):
    from lib.coreUpdater.workers import InstallerWorker

    target = _installed_app(tmp_path)
    worker = InstallerWorker(
        "https://example.invalid/patch.zip", {"app": "Demo"}, target
    )

    def fake_download(destination):
        Path(destination).write_text("<html>404</html>", encoding="utf-8")
        return True

    killed = []
    monkeypatch.setattr(worker, "_download", fake_download)
    monkeypatch.setattr(
        "lib.coreUpdater.workers.KillerLogic.kill_target",
        lambda app: killed.append(app),
    )

    assert worker.run() is False
    captured = capsys.readouterr()
    assert "Traceback" not in captured.out
    assert "Traceback" not in captured.err
    assert "no se pudo extraer" in worker.error
    assert killed == [], "no se cierra la app por una descarga ilegible"
    assert (target / "main.py").read_text(encoding="utf-8") == "print('demo')\n"
    assert (target / "data" / "usuario.db").read_text(encoding="utf-8") == "datos\n"
