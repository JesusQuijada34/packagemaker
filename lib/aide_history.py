# -*- coding: utf-8 -*-
"""Historial local de AIDE por usuario (R-2e7b9a43, issues #79 y #80).

La conversación vivía sólo en memoria y se perdía al cerrar la aplicación. Se
guarda en ``data/aide_history.json`` bajo una clave por usuario (el login de
GitHub, o ``local`` si no hay sesión). El archivo nunca sale del equipo y
«Nueva conversación» lo borra.

No se guardan estados que el proveedor no confirma: AIDE sólo conoce
«enviando» y «enviado»; no simula una lectura.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

MAX_TURNS = 50
MAX_CHARS = 8000
FILE_NAME = "aide_history.json"


def _data_dir() -> Path:
    from lib.pm_data import _data_dir as pm_data_dir

    return Path(pm_data_dir())


def history_path() -> Path:
    return _data_dir() / FILE_NAME


def user_key() -> str:
    """Login del usuario activo; ``local`` cuando no hay sesión."""
    try:
        from lib import github_identity

        login = str(github_identity.load_profile().login or "").strip()
    except Exception:
        login = ""
    return login.lower() or "local"


def _read_all() -> Dict[str, object]:
    try:
        data = json.loads(history_path().read_text(encoding="utf-8"))
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def _write_all(data: Dict[str, object]) -> None:
    path = history_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    os.replace(tmp, path)


def _clean(turns: Sequence[Tuple[str, str]]) -> List[List[str]]:
    clean: List[List[str]] = []
    for item in list(turns)[-MAX_TURNS:]:
        if not isinstance(item, (list, tuple)) or len(item) != 2:
            continue
        question, reply = item
        clean.append([str(question)[:MAX_CHARS], str(reply)[:MAX_CHARS]])
    return clean


def load_history(user: str = "") -> List[Tuple[str, str]]:
    """Turnos guardados del usuario, del más antiguo al más reciente."""
    key = (user or user_key()).lower()
    turns = _read_all().get(key)
    if not isinstance(turns, list):
        return []
    result: List[Tuple[str, str]] = []
    for item in turns[-MAX_TURNS:]:
        if not isinstance(item, (list, tuple)) or len(item) != 2:
            continue
        question, reply = item
        if not isinstance(question, str) or not isinstance(reply, str):
            continue
        result.append((question[:MAX_CHARS], reply[:MAX_CHARS]))
    return result


def save_history(turns: Sequence[Tuple[str, str]], user: str = "") -> None:
    key = (user or user_key()).lower()
    data = _read_all()
    data[key] = _clean(turns)
    _write_all(data)


def clear_history(user: str = "") -> None:
    key = (user or user_key()).lower()
    data = _read_all()
    if data.pop(key, None) is not None:
        _write_all(data)
