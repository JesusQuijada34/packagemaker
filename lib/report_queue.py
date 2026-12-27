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

from lib.file_ops import read_json_tolerant, replace_file, write_json_atomic

_MAX_ENTRIES = 50
_QUEUE_NAME = "report_queue.json"
# Serializa las lecturas-modificaciones-escrituras de la cola: el arranque la
# vacía en un hilo mientras la página de Reportes puede encolar o reintentar.
_LOCK = threading.Lock()
# Cerrojo del vaciado completo: dos drains a la vez publicarían el mismo issue.
# No se usa ``_LOCK`` para esto porque las llamadas de red son lentas y
# bloquearían ``enqueue`` durante todo el envío.
_DRAIN_LOCK = threading.Lock()


def _queue_path() -> Path:
    try:
        from lib.pm_data import pm_data_path

        return pm_data_path().with_name(_QUEUE_NAME)
    except Exception:
        return Path(__file__).resolve().parent.parent / "data" / _QUEUE_NAME


def _read() -> List[Dict[str, Any]]:
    path = _queue_path()
    try:
        raw = read_json_tolerant(path)
    except (OSError, ValueError):
        return []
    if not isinstance(raw, list):
        return []
    # La cola es un archivo del usuario: un elemento que no sea un objeto (un
    # número, una cadena, ``null``) hacía que ``drain``, ``enqueue`` y
    # ``has_pending`` reventaran con ``AttributeError`` al leer ``.get``, y que
    # ``_pending_reports_text`` rompiera el envío de un reporte. Se descartan
    # esos elementos, igual que los demás almacenes del usuario.
    return [item for item in raw if isinstance(item, dict)]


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


def _remove_entry(entry: Dict[str, Any]) -> None:
    """Retira *entry* de la cola sin tocar las que llegaron mientras tanto."""
    with _LOCK:
        entries = _read()
        for index, item in enumerate(entries):
            if item == entry:
                del entries[index]
                _write(entries)
                return


def drain(sender) -> Dict[str, int]:
    """Reintenta cada pendiente con ``sender(entry) -> bool``.

    Cada entrada se retira de la cola **después** de su envío: vaciarla antes
    perdía los pendientes si el proceso moría a mitad del envío —el reintento
    del arranque corre en un hilo daemon—. Las que fallan se quedan donde
    estaban y las que llegan durante el envío se conservan. Una entrada enviada
    con huella se marca como reportada: sin eso el siguiente arranque volvía a
    encolar el mismo tirón o la misma excepción y el issue recibía un comentario
    nuevo cada vez. Una huella ya marcada no se reenvía. Devuelve el recuento de
    enviados y fallidos.
    """
    if not _DRAIN_LOCK.acquire(blocking=False):
        # Otro hilo (arranque o página de Reportes) ya está vaciando la cola.
        return {"sent": 0, "failed": 0}
    try:
        sent = failed = 0
        for entry in _read():
            fingerprint = str(entry.get("fingerprint", "") or "")
            if fingerprint and already_sent(fingerprint):
                _remove_entry(entry)
                continue
            try:
                ok = bool(sender(entry))
            except Exception:
                ok = False
            if not ok:
                failed += 1
                continue
            sent += 1
            if fingerprint:
                record_sent(fingerprint)
            _remove_entry(entry)
        return {"sent": sent, "failed": failed}
    finally:
        _DRAIN_LOCK.release()


def _timestamp(value: Any) -> float:
    """Momento de una entrada del almacén; ``0.0`` si no es un número.

    El archivo lo puede editar el usuario: una fecha en texto, ``null`` o un
    objeto se ordenaban contra los números y ``sorted`` lanzaba ``TypeError``,
    que no capturaba ``except (OSError, ValueError)``. El vaciado de la cola
    llamaba a ``record_sent`` después del primer envío, así que el ``TypeError``
    lo abortaba y los pendientes no se reintentaban. Se conserva la huella
    (sigue contando como enviada) con el momento más antiguo.
    """
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def record_sent(fingerprint: str) -> None:
    """Marca una huella como ya reportada (anti-duplicado entre sesiones)."""
    if not fingerprint:
        return
    try:
        store = _sent_store()
        data = read_json_tolerant(store) if store.exists() else {}
        if not isinstance(data, dict):
            data = {}
        data[fingerprint] = time.time()
        # Conserva sólo las 200 huellas más recientes.
        ordered = sorted(
            ((str(key), _timestamp(moment)) for key, moment in data.items()),
            key=lambda kv: kv[1],
            reverse=True,
        )[:200]
        write_json_atomic(store, dict(ordered))
    except (OSError, ValueError, TypeError):
        pass


def _sent_store() -> Path:
    return _queue_path().with_name("report_sent.json")


def already_sent(fingerprint: str) -> bool:
    if not fingerprint:
        return False
    try:
        store = _sent_store()
        data = read_json_tolerant(store) if store.exists() else {}
    except (OSError, ValueError):
        return False
    return isinstance(data, dict) and fingerprint in data
