# -*- coding: utf-8 -*-
"""R-2f6e4b91: una ruta que no es un archivo normal no debe congelar los lectores.

``open()`` sobre un FIFO sin escritor espera a que alguien abra el otro extremo,
así que ``--inspect`` y ``--verify`` se quedaban esperando para siempre. Los
lectores ahora miran el tipo con ``os.stat`` antes de abrir; una ruta ausente o
sin permiso se deja pasar para que ``open()`` informe del motivo exacto.
"""

import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pytest

from lib.blindcubeEngine import asksome_format, iflapp_format
from lib.blindcubeEngine.asksome_format import AsksomeError
from lib.blindcubeEngine.iflapp_format import IflappError

ROOT = Path(__file__).resolve().parents[1]

DETAILS = """<?xml version="1.0" encoding="utf-8"?>
<app>
  <publisher>Influent</publisher>
  <app>demo</app>
  <name>demo</name>
  <version>1.0.0</version>
  <platform>Danenone</platform>
  <author>JesusQuijada34</author>
</app>
"""

_skip_no_fifo = pytest.mark.skipif(
    not hasattr(os, "mkfifo"), reason="el sistema no permite crear FIFOs"
)


def _make_iflapp(directory: Path, name: str = "demo.iflapp") -> Path:
    source = directory / "src"
    source.mkdir(exist_ok=True)
    (source / "app.py").write_text("print('hi')\n", encoding="utf-8")
    return iflapp_format.pack_iflapp(
        source,
        directory / name,
        icon=b"ICON",
        details=DETAILS.encode("utf-8"),
    )


@pytest.fixture
def tmp_root():
    root = Path(tempfile.mkdtemp(prefix="pm-nonregular-"))
    try:
        yield root
    finally:
        shutil.rmtree(root, ignore_errors=True)


@pytest.fixture
def fifo(tmp_root):
    if not hasattr(os, "mkfifo"):
        pytest.skip("el sistema no permite crear FIFOs")
    path = tmp_root / "paquete.iflapp"
    os.mkfifo(path)
    return path


@_skip_no_fifo
class TestFifoReaders:
    def test_sniff_format_reports_unknown(self, fifo):
        assert iflapp_format.sniff_format(fifo) == "unknown"
        assert not iflapp_format.is_valid_container(fifo)
        assert not iflapp_format.is_iflapp_v2(fifo)

    def test_read_header_rejects_without_opening(self, fifo):
        with pytest.raises(IflappError, match="No es un archivo regular"):
            iflapp_format.read_iflapp_header(fifo)

    def test_verify_rejects_without_opening(self, fifo):
        with pytest.raises(IflappError, match="No es un archivo regular"):
            iflapp_format.verify_iflapp(fifo)

    def test_list_and_payload_and_assets_reject(self, fifo, tmp_root):
        with pytest.raises(IflappError, match="No es un archivo regular"):
            iflapp_format.list_iflapp(fifo)
        with pytest.raises(IflappError, match="No es un archivo regular"):
            iflapp_format.read_iflapp_payload(fifo)
        with pytest.raises(IflappError, match="No es un archivo regular"):
            iflapp_format.export_header_assets(fifo, tmp_root / "out")

    def test_extract_rejects_unknown_container(self, fifo, tmp_root):
        with pytest.raises(IflappError):
            iflapp_format.extract_iflapp(fifo, tmp_root / "out")

    def test_asksome_header_rejects(self, fifo):
        with pytest.raises(AsksomeError, match="No es un archivo regular"):
            asksome_format.read_asksome_header(fifo)
        with pytest.raises(AsksomeError, match="No es un archivo regular"):
            asksome_format.verify_asksome(fifo)

    def test_installer_worker_reports_instead_of_blocking(self, fifo, tmp_root):
        from lib.coreUpdater.workers import IFLAPPInstallerWorker

        target = tmp_root / "apps" / "Demo"
        worker = IFLAPPInstallerWorker(str(fifo), str(target))
        found = []
        worker.finished.connect(lambda ok, message: found.append((ok, message)))

        start = time.monotonic()
        assert worker.run() is False
        assert time.monotonic() - start < 5
        assert worker.error
        assert not target.exists()
        if found:
            assert found[0][0] is False


class TestOtherNonRegular:
    def test_directory_is_rejected(self, tmp_root):
        with pytest.raises(IflappError, match="No es un archivo regular"):
            iflapp_format.read_iflapp_header(tmp_root)
        with pytest.raises(AsksomeError, match="No es un archivo regular"):
            asksome_format.read_asksome_header(tmp_root)

    def test_missing_path_lets_open_report(self, tmp_root):
        missing = tmp_root / "no-existe.iflapp"
        assert iflapp_format.sniff_format(missing) == "unknown"
        with pytest.raises(OSError):
            iflapp_format.read_iflapp_header(missing)
        with pytest.raises(AsksomeError):
            asksome_format.read_asksome_header(missing)

    @pytest.mark.skipif(not hasattr(socket, "AF_UNIX"), reason="sin sockets AF_UNIX")
    def test_socket_is_rejected(self, tmp_root):
        path = tmp_root / "paquete.sock"
        server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            server.bind(str(path))
            assert iflapp_format.sniff_format(path) == "unknown"
            with pytest.raises(IflappError, match="No es un archivo regular"):
                iflapp_format.read_iflapp_header(path)
        finally:
            server.close()

    def test_regular_package_still_reads(self, tmp_root):
        package = _make_iflapp(tmp_root)
        header = iflapp_format.read_iflapp_header(package)
        assert header.identity()["app"] == "demo"
        assert iflapp_format.verify_iflapp(package)["valid"] is True
        assert iflapp_format.sniff_format(package) == "iflapp2"


@_skip_no_fifo
class TestCliNonRegular:
    def _run(self, *args):
        env = dict(os.environ, QT_QPA_PLATFORM="offscreen", PM_PATCH_CHECK="0")
        return subprocess.run(
            [sys.executable, str(ROOT / "packagemaker.py"), *args],
            cwd=str(ROOT),
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )

    def test_inspect_reports_error(self, fifo):
        result = self._run("--inspect", str(fifo))
        assert result.returncode == 1
        assert "No es un archivo regular" in result.stdout + result.stderr

    def test_verify_reports_error(self, fifo):
        result = self._run("--verify", str(fifo))
        assert result.returncode == 1
        assert "No es un archivo regular" in result.stdout + result.stderr
