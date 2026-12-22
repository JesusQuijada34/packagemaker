# -*- coding: utf-8 -*-
"""La descarga del actualizador no puede quedarse esperando para siempre.

``InstallerWorker`` pedía el paquete con ``requests.get(url, stream=True)`` sin
``timeout``. Un servidor que acepta la conexión y no responde dejaba el
actualizador en «Conectando con el servidor...» indefinidamente: el hilo nunca
volvía, no se emitía ningún error y el botón no daba forma de reintentar. La
ruta alternativa (``urllib``) ya tenía tope, pero su cancelación seguía al
``break`` y descomprimía el fichero a medias.
"""

from __future__ import annotations

import io
import json
import socket
import threading
import time
import zipfile
from pathlib import Path

from lib.i18n import tr

ROOT = Path(__file__).resolve().parents[1]
LANG_DIR = ROOT / "lang"


class _SilentServer:
    """Acepta la conexión y no envía nada: el intercambio queda colgado."""

    def __init__(self):
        self._socket = socket.socket()
        self._socket.bind(("127.0.0.1", 0))
        self._socket.listen(1)
        self.port = self._socket.getsockname()[1]
        self._held = []
        self._thread = threading.Thread(target=self._accept, daemon=True)

    def _accept(self):
        try:
            connection, _ = self._socket.accept()
            self._held.append(connection)
        except OSError:
            pass

    def __enter__(self):
        self._thread.start()
        return self

    def __exit__(self, *_exc):
        for connection in self._held:
            connection.close()
        self._socket.close()


class _FakeRequests:
    """``requests`` mínimo: ``get`` devuelve la respuesta preparada."""

    class exceptions:  # noqa: N801 - imita el módulo real
        class RequestException(Exception):
            pass

        class Timeout(RequestException):
            pass

        class HTTPError(RequestException):
            pass

    def __init__(self, response=None, error=None):
        self._response = response
        self._error = error
        self.calls = []

    def get(self, url, stream=True, timeout=None):
        self.calls.append({"url": url, "stream": stream, "timeout": timeout})
        if self._error is not None:
            raise self._error
        return self._response


class _FakeResponse:
    def __init__(self, chunks=(), status=200, error=None):
        self._chunks = list(chunks)
        self.status_code = status
        self.headers = {}
        self.closed = False
        self._error = error

    def raise_for_status(self):
        if self._error is not None:
            raise self._error

    def iter_content(self, size):
        yield from self._chunks

    def close(self):
        self.closed = True


def _make_worker(tmp_path, monkeypatch, url="https://example.invalid/demo.zip"):
    from lib.coreUpdater import workers

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(workers.KillerLogic, "kill_target", lambda app: None)
    monkeypatch.setattr(workers.time, "sleep", lambda seconds: None)
    return workers, workers.InstallerWorker(
        url, {"app": "Demo"}, target=str(tmp_path)
    )


def _stray_entries(root):
    """Archivos que el worker dejó fuera de lo que traía el paquete."""
    return sorted(
        path.name for path in Path(root).iterdir() if path.name != "main.py"
    )


def _run_with_deadline(worker, seconds=10.0):
    """Ejecuta el worker y falla (en vez de colgarse) si no termina a tiempo."""
    result = []
    thread = threading.Thread(target=lambda: result.append(worker.run()), daemon=True)
    started = time.monotonic()
    thread.start()
    thread.join(seconds)
    assert not thread.is_alive(), (
        f"la descarga siguió esperando más de {seconds} s: el tope de lectura no se aplica"
    )
    return result, time.monotonic() - started


def test_a_server_that_never_answers_reports_a_timeout(tmp_path, monkeypatch):
    workers, worker = _make_worker(tmp_path, monkeypatch)
    monkeypatch.setattr(workers, "DOWNLOAD_READ_TIMEOUT", 0.3)

    with _SilentServer() as server:
        worker.url = f"http://127.0.0.1:{server.port}/demo.zip"
        result, elapsed = _run_with_deadline(worker)

    assert result == [False]
    assert elapsed < 8, elapsed
    assert worker.error, "el fallo debe llegar al usuario, no quedarse en «pensando»"
    timeout_copy = tr("updater.error_timeout")
    assert worker.error.startswith(timeout_copy.split("{")[0].strip())
    assert "TimeoutError" not in worker.error


def test_the_download_is_bounded_and_the_response_is_closed(tmp_path, monkeypatch):
    workers, worker = _make_worker(tmp_path, monkeypatch)
    payload = _zip_bytes({"main.py": "nuevo\n"})
    response = _FakeResponse([payload])
    fake = _FakeRequests(response)
    monkeypatch.setattr(workers, "requests", fake)

    assert worker.run() is True

    assert fake.calls[0]["timeout"] == (
        workers.DOWNLOAD_CONNECT_TIMEOUT,
        workers.DOWNLOAD_READ_TIMEOUT,
    )
    assert response.closed, "la respuesta en streaming debe cerrarse"


def test_an_http_error_is_reported_instead_of_unzipped(tmp_path, monkeypatch):
    workers, worker = _make_worker(tmp_path, monkeypatch)
    (tmp_path / "main.py").write_text("viejo\n", encoding="utf-8")
    http_error = _FakeRequests.exceptions.HTTPError("404 Client Error: Not Found")
    fake = _FakeRequests(_FakeResponse([b"<html>404</html>"], status=404, error=http_error))
    monkeypatch.setattr(workers, "requests", fake)

    assert worker.run() is False

    assert worker.error.startswith(tr("updater.error_download").split("{")[0].strip())
    assert (tmp_path / "main.py").read_text(encoding="utf-8") == "viejo\n"
    assert _stray_entries(tmp_path) == [], "el worker dejó restos en el destino"


def test_cancelling_the_download_does_not_unzip_a_partial_file(tmp_path, monkeypatch):
    workers, worker = _make_worker(tmp_path, monkeypatch)
    (tmp_path / "main.py").write_text("viejo\n", encoding="utf-8")

    class _CancellingResponse(_FakeResponse):
        def iter_content(self, size):
            worker._running = False
            yield b"PK\x03\x04"

    fake = _FakeRequests(_CancellingResponse([b"PK\x03\x04"]))
    monkeypatch.setattr(workers, "requests", fake)

    assert worker.run() is False
    assert _stray_entries(tmp_path) == [], "el worker dejó restos en el destino"
    assert (tmp_path / "main.py").read_text(encoding="utf-8") == "viejo\n"


def test_the_urllib_fallback_also_stops_on_cancel(tmp_path, monkeypatch):
    import urllib.request

    workers, worker = _make_worker(tmp_path, monkeypatch)
    (tmp_path / "main.py").write_text("viejo\n", encoding="utf-8")

    class _CancellingResponse:
        headers = {"Content-Length": "4"}

        def __enter__(self):
            return self

        def __exit__(self, *_exc):
            return False

        def read(self, size):
            worker._running = False
            return b"PK\x03\x04"

    monkeypatch.setattr(workers, "requests", None)
    monkeypatch.setattr(urllib.request, "urlopen", lambda url, timeout=None: _CancellingResponse())

    assert worker.run() is False
    assert _stray_entries(tmp_path) == [], "el worker dejó restos en el destino"
    assert (tmp_path / "main.py").read_text(encoding="utf-8") == "viejo\n"


def test_a_locked_temporary_folder_does_not_abort_the_update(tmp_path, monkeypatch):
    """Un temporal bloqueado al borrarlo no puede tumbar una actualización ya aplicada."""
    import shutil

    workers, worker = _make_worker(tmp_path, monkeypatch)
    (tmp_path / "main.py").write_text("viejo\n", encoding="utf-8")
    temp_root = tmp_path / "temporal"
    temp_root.mkdir()

    real_rmtree = shutil.rmtree
    failures = []

    def _flaky_rmtree(path, *args, **kwargs):
        if not failures and Path(path).resolve() == temp_root.resolve():
            failures.append(path)
            raise PermissionError(13, "acceso denegado", str(path))
        return real_rmtree(path, *args, **kwargs)

    payload = _zip_bytes({"main.py": "nuevo\n"})
    monkeypatch.setattr(workers, "requests", _FakeRequests(_FakeResponse([payload])))
    monkeypatch.setattr(workers.tempfile, "mkdtemp", lambda **kwargs: str(temp_root))
    monkeypatch.setattr(shutil, "rmtree", _flaky_rmtree)

    assert worker.run() is True
    assert failures, "el caso debe provocar el bloqueo que se quiere cubrir"
    assert (tmp_path / "main.py").read_text(encoding="utf-8") == "nuevo\n"
    assert not temp_root.exists(), "el temporal se borra al reintentar"


def test_every_catalog_translates_the_download_errors():
    def flatten(data, prefix=""):
        flat = {}
        for key, value in data.items():
            if key.startswith("_"):
                continue
            full = f"{prefix}.{key}" if prefix else key
            if isinstance(value, dict):
                flat.update(flatten(value, full))
            else:
                flat[full] = value
        return flat

    codes = sorted(path.stem for path in LANG_DIR.glob("*.json"))
    catalogs = {
        code: flatten(json.loads((LANG_DIR / f"{code}.json").read_text(encoding="utf-8")))
        for code in codes
    }
    english = catalogs["en"]
    for key in ("updater.error_download", "updater.error_timeout"):
        assert "{error}" in english[key]
        for code in codes:
            assert key in catalogs[code], f"{code} no traduce {key}"
            assert "{error}" in catalogs[code][key], f"{code} pierde el marcador de {key}"
            if code != "en":
                assert catalogs[code][key] != english[key], f"{code} deja {key} en inglés"


def _zip_bytes(files):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, text in files.items():
            archive.writestr(name, text)
    return buffer.getvalue()
