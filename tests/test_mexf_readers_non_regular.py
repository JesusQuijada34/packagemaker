# -*- coding: utf-8 -*-
"""R-7a3e5c92: un ``.mexf`` que no es un archivo regular no debe congelar.

``read_text_tolerant()`` abría la ruta con ``Path.read_bytes()`` sin mirar su
tipo. Sobre un FIFO sin escritor esa apertura espera indefinidamente, así que
``--shell-plan``, ``--debug-mexf`` y ``--install-mexf-shell`` se quedaban
colgados con una ruta que existía pero no era un archivo regular. Es la misma
familia que R-2f6e4b91, que sólo cubrió los lectores de paquetes.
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

from lib.file_ops import (
    read_json_tolerant,
    read_text_tolerant,
    read_xml_tolerant,
    require_regular_file,
)
from lib.mexf_parser import MexfError, detect_mexf_format, parse_mexf
from lib.mexf_shell import load_shell_plan

ROOT = Path(__file__).resolve().parents[1]

MAIN_MEXF = """format: mexf
version: 1
metadata:
  id: influent.demo
  name: Demo
  version: v1.0
runtime:
  launcher: argv
commands:
  - id: demo.hello
    executable: demo.exe
"""

_skip_no_fifo = pytest.mark.skipif(
    not hasattr(os, "mkfifo"), reason="el sistema no permite crear FIFOs"
)


@pytest.fixture
def tmp_root():
    root = Path(tempfile.mkdtemp(prefix="pm-mexf-nonregular-"))
    try:
        yield root
    finally:
        shutil.rmtree(root, ignore_errors=True)


@pytest.fixture
def fifo(tmp_root):
    if not hasattr(os, "mkfifo"):
        pytest.skip("el sistema no permite crear FIFOs")
    path = tmp_root / "main.mexf"
    os.mkfifo(path)
    return path


@pytest.fixture
def document(tmp_root):
    path = tmp_root / "main.mexf"
    path.write_text(MAIN_MEXF, encoding="utf-8")
    return path


@_skip_no_fifo
class TestTolerantReaders:
    def test_read_text_tolerant_rejects_fifo(self, fifo):
        with pytest.raises(OSError, match="No es un archivo regular"):
            read_text_tolerant(fifo)

    def test_read_json_tolerant_rejects_fifo(self, fifo):
        with pytest.raises(OSError, match="No es un archivo regular"):
            read_json_tolerant(fifo)

    def test_read_xml_tolerant_rejects_fifo(self, fifo):
        with pytest.raises(OSError, match="No es un archivo regular"):
            read_xml_tolerant(fifo)

    def test_require_regular_file_rejects_fifo(self, fifo):
        with pytest.raises(OSError, match="No es un archivo regular"):
            require_regular_file(fifo)


class TestOtherNonRegular:
    def test_directory_is_rejected(self, tmp_root):
        with pytest.raises(OSError, match="No es un archivo regular"):
            read_text_tolerant(tmp_root)
        with pytest.raises(OSError, match="No es un archivo regular"):
            read_json_tolerant(tmp_root)

    def test_missing_path_lets_open_report(self, tmp_root):
        missing = tmp_root / "no-existe.mexf"
        require_regular_file(missing)
        with pytest.raises(OSError):
            read_text_tolerant(missing)

    @pytest.mark.skipif(not hasattr(socket, "AF_UNIX"), reason="sin sockets AF_UNIX")
    def test_socket_is_rejected(self, tmp_root):
        path = tmp_root / "main.mexf"
        server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            server.bind(str(path))
            with pytest.raises(OSError, match="No es un archivo regular"):
                read_text_tolerant(path)
        finally:
            server.close()

    def test_regular_file_and_symlink_still_read(self, tmp_root, document):
        assert read_text_tolerant(document) == MAIN_MEXF
        link = tmp_root / "link.mexf"
        try:
            link.symlink_to(document)
        except OSError:
            pytest.skip("el sistema no permite crear enlaces simbólicos")
        assert read_text_tolerant(link) == MAIN_MEXF


@_skip_no_fifo
class TestMexfReaders:
    def test_detect_format_reports_unknown(self, fifo):
        assert detect_mexf_format(fifo) == "unknown"

    def test_parse_mexf_reports_instead_of_blocking(self, fifo):
        start = time.monotonic()
        with pytest.raises(MexfError, match="No es un archivo regular"):
            parse_mexf(fifo)
        assert time.monotonic() - start < 5

    def test_load_shell_plan_reports_instead_of_blocking(self, fifo):
        start = time.monotonic()
        with pytest.raises(MexfError, match="No es un archivo regular"):
            load_shell_plan(fifo)
        assert time.monotonic() - start < 5

    def test_regular_document_still_parses(self, document):
        assert detect_mexf_format(document) == "yaml-v1"
        assert parse_mexf(document).metadata["id"] == "influent.demo"
        assert load_shell_plan(document).name


@_skip_no_fifo
class TestCliNonRegular:
    def _run(self, tmp_root, *args):
        env = dict(
            os.environ,
            QT_QPA_PLATFORM="offscreen",
            PM_PATCH_CHECK="0",
            PM_SINGLE_INSTANCE="0",
            XDG_DATA_HOME=str(tmp_root / "xdg-data"),
            XDG_CONFIG_HOME=str(tmp_root / "xdg-config"),
        )
        return subprocess.run(
            [sys.executable, str(ROOT / "packagemaker.py"), *args],
            cwd=str(ROOT),
            env=env,
            capture_output=True,
            text=True,
            timeout=40,
        )

    def _assert_reports(self, tmp_root, flag, fifo):
        start = time.monotonic()
        result = self._run(tmp_root, flag, str(fifo))
        assert time.monotonic() - start < 30
        assert result.returncode == 1, result.stdout + result.stderr
        assert "No es un archivo regular" in result.stdout + result.stderr

    def test_shell_plan_reports_error(self, tmp_root, fifo):
        self._assert_reports(tmp_root, "--shell-plan", fifo)

    def test_debug_mexf_reports_error(self, tmp_root, fifo):
        self._assert_reports(tmp_root, "--debug-mexf", fifo)

    def test_install_mexf_shell_reports_error(self, tmp_root, fifo):
        self._assert_reports(tmp_root, "--install-mexf-shell", fifo)
