# -*- coding: utf-8 -*-
"""Tipos de datos compartidos por el sistema de notificaciones."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List, Optional


@dataclass
class NotificationAction:
    """Acción personalizada para la notificación."""

    text: str
    callback: Callable[[], None]
    style: str = "default"  # default, primary, danger


@dataclass
class NotificationData:
    """Datos de una notificación."""

    title: str
    message: str
    notification_type: str = "info"  # info, warning, error, success
    icon_path: Optional[str] = None
    duration: int = 5000  # ms, 0 = persistente
    actions: List[NotificationAction] = field(default_factory=list)
    show_close_button: bool = True
    clickable: bool = False
    on_click: Optional[Callable[[], None]] = None
    show_progress: bool = False  # Mostrar barra de progreso/marquee
    progress_value: int = -1  # -1 = marquee/indeterminado, 0-100 = valor fijo
    #: Identificador opcional para retirar el aviso después (``dismiss_tag``).
    tag: Optional[str] = None
