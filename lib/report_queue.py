# -*- coding: utf-8 -*-
"""Cola local de reportes pendientes.

Un fallo puede ocurrir sin conexión, sin sesión de GitHub o antes de que exista
la ventana. En esos casos el reporte no se pierde: se guarda en
``data/report_queue.json`` y la página de Reportes lo reintenta.
"""

from __future__ import annotations

import json
import os
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Dict, List

from lib.file_ops import replace_file, write_json_atomic

_MAX_ENTRIES = 50
_QUEUE_NAME = "report_queue.json"
# El arranque vacía la cola en un hilo mientras la página de Reportes puede
# reintentarla: sin este cerrojo dos drains tomarían las mismas entradas.
_LOCK = threading.Lock()


def _queue_path() -> Path:
    try:
        from lib.pm_data import pm_data_path

        return pm_data_path().with_name(_QUEUE_NAME)
    except Exception:
        return Path(__file__).resolve().parent.parent / "data" / _QUEUE_NAME


def _read() -> List[Dict[str, Any]]:
    path = _queue_path()
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return raw if isinstance(raw, list) else []


def _write(entries: List[Dict[str, Any]]) -> bool:
    """Guarda la cola de forma atómica.

    Escribir directo sobre el archivo dejaba un JSON truncado si el proceso
    moría a mitad; ``_read()`` lo interpretaba como cola vacía y los reportes
    pendientes desaparecían sin aviso. Se escribe en un temporal de la misma
    carpeta y se sustituye con ``os.replace``.
    """
    path = _queue_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, temp_name = tempfile.mkstemp(
            dir=str(path.parent), prefix=f"{path.name}.", suffix=".tmp"
        )
    except OSError:
        return False
    temp_path = Path(temp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(entries[-_MAX_ENTRIES:], handle, ensure_ascii=False, indent=2)
            handle.flush()
            try:
                os.fsync(handle.fileno())
            except OSError:
                pass
        replace_file(temp_path, path)
        return True
    except OSError:
        return False
    finally:
        try:
            temp_path.unlink()
        except OSError:
            pass


def enqueue(entry: Dict[str, Any]) -> bool:
    """Guarda un reporte pendiente. Devuelve si se pudo persistir.

    Una huella ya enviada o ya encolada no se vuelve a guardar: un fallo que se
    repite en cada arranque llenaría la cola con la misma entrada.
    """
    if not isinstance(entry, dict) or not entry.get("title"):
        return False
    fingerprint = str(entry.get("fingerprint", "") or "")
    entry = dict(entry)
    entry.setdefault("queued_at", time.time())
    with _LOCK:
        entries = _read()
        if fingerprint and (
            already_sent(fingerprint)
            or any(
                str(item.get("fingerprint", "") or "") == fingerprint
                for item in entries
            )
        ):
            return False
        entries.append(entry)
        return _write(entries)


def has_pending(fingerprint: str) -> bool:
    """Indica si la huella ya espera en la cola."""
    if not fingerprint:
        return False
    return any(
        str(item.get("fingerprint", "") or "") == fingerprint for item in _read()
    )


def pending() -> List[Dict[str, Any]]:
    return _read()


def count() -> int:
    return len(_read())


def clear() -> None:
    _write([])


def remove(index: int) -> None:
    entries = _read()
    if 0 <= index < len(entries):
        del entries[index]
        _write(entries)


def take_all() -> List[Dict[str, Any]]:
    """Vacía la cola y devuelve lo que había (para reintentar el envío)."""
    with _LOCK:
        entries = _read()
        if entries:
            _write([])
        return entries


def drain(sender) -> Dict[str, int]:
    """Reintenta cada pendiente con ``sender(entry) -> bool``.

    Los que fallan se vuelven a encolar, así que un corte de red a mitad no
    pierde nada. Una entrada enviada con huella se marca como reportada:
    sin eso el siguiente arranque volvía a encolar el mismo tirón o la misma
    excepción y el issue recibía un comentario nuevo cada vez. Devuelve el
    recuento de enviados y fallidos.
    """
    entries = take_all()
    sent = failed = 0
    remaining: List[Dict[str, Any]] = []
    for entry in entries:
        try:
            ok = bool(sender(entry))
        except Exception:
            ok = False
        if ok:
            sent += 1
            fingerprint = str(entry.get("fingerprint", "") or "")
            if fingerprint:
                record_sent(fingerprint)
        else:
            failed += 1
            remaining.append(entry)
    if remaining:
        with _LOCK:
            _write(_read() + remaining)
    return {"sent": sent, "failed": failed}


def record_sent(fingerprint: str) -> None:
    """Marca una huella como ya reportada (anti-duplicado entre sesiones)."""
    if not fingerprint:
        return
    try:
        store = _sent_store()
        data = json.loads(store.read_text(encoding="utf-8")) if store.exists() else {}
        if not isinstance(data, dict):
            data = {}
        data[fingerprint] = time.time()
        # Conserva sólo las 200 huellas más recientes.
        ordered = sorted(data.items(), key=lambda kv: kv[1], reverse=True)[:200]
        write_json_atomic(store, dict(ordered))
    except (OSError, ValueError):
        pass


def _sent_store() -> Path:
    return _queue_path().with_name("report_sent.json")


def already_sent(fingerprint: str) -> bool:
    if not fingerprint:
        return False
    try:
        store = _sent_store()
        data = json.loads(store.read_text(encoding="utf-8")) if store.exists() else {}
    except (OSError, ValueError):
        return False
    return isinstance(data, dict) and fingerprint in data
