# -*- coding: utf-8 -*-
"""PushBox: notificaciones de progreso no modales (Q-012).

El diálogo iOS atenúa y bloquea la ventana mientras dura una tarea larga. La
preferencia ``notification_style`` permite cambiarlo por **PushBox**, una
notificación de la ventana flotante que ya usa la aplicación
(``lib/notificationSystem.py``) y que se actualiza en vivo sin detener el hilo
de la interfaz.

Ambos estilos exponen la misma interfaz —``set_title``, ``set_message``,
``set_indeterminate``, ``set_progress`` y ``finish``—, así que el llamador no
necesita saber cuál está activo. El estilo por defecto es el diálogo iOS para
no cambiar el comportamiento existente.
"""

from __future__ import annotations

from typing import Any, Optional

from lib.pm_data import get_pm_data

PREF_KEY = "notification_style"
STYLE_IOS = "ios"
STYLE_PUSHBOX = "pushbox"
DEFAULT_STYLE = STYLE_IOS
VALID_STYLES = (STYLE_IOS, STYLE_PUSHBOX)


def normalize_style(value: Any) -> str:
    """Devuelve un estilo válido; cualquier otro valor cae al de por defecto."""
    style = value if isinstance(value, str) else ""
    return style if style in VALID_STYLES else DEFAULT_STYLE


def current_style(store: Optional[Any] = None) -> str:
    """Lee el estilo elegido por el usuario (``ios`` o ``pushbox``)."""
    try:
        store = store or get_pm_data()
        return normalize_style(store.get_user(PREF_KEY, DEFAULT_STYLE))
    except Exception:
        return DEFAULT_STYLE


class PushBoxProgress:
    """Adaptador de ``NotificationWidget`` con la API del diálogo iOS."""

    def __init__(self, parent=None, title: str = "", message: str = ""):
        from lib.notificationSystem import notify

        # La etiqueta permite retirar el aviso de la cola si la tarea termina
        # antes de que la bandeja tenga hueco para mostrarlo.
        self._tag = f"pushbox-{id(self):x}"
        self._widget = notify(
            title,
            message,
            "info",
            duration=0,
            show_close=False,
            show_progress=True,
            progress_value=-1,
            tag=self._tag,
        )

    def set_title(self, text: str) -> None:
        if self._widget is not None:
            self._widget.set_title(text)

    def set_message(self, text: str) -> None:
        if self._widget is not None:
            self._widget.set_message(text)

    def set_indeterminate(self, enabled: bool = True) -> None:
        if self._widget is not None:
            self._widget.set_indeterminate(enabled)

    def set_progress(self, value: int, maximum: int = 100) -> None:
        if self._widget is not None:
            self._widget.set_progress(value, maximum)

    def finish(self, delay_ms: int = 0) -> None:
        """Cierra la notificación, con retardo opcional para dejar leerla."""
        widget = self._widget
        self._widget = None
        if widget is None:
            # Nunca llegó a mostrarse: seguía en la cola. Se descarta para que
            # no aparezca terminado cuando otro aviso libere el hueco.
            from lib.notificationSystem import get_notification_manager

            get_notification_manager().dismiss_tag(self._tag)
            return
        if delay_ms > 0:
            from PyQt6.QtCore import QTimer

            QTimer.singleShot(delay_ms, widget.close_notification)
        else:
            widget.close_notification()

    def isVisible(self) -> bool:  # noqa: N802 (API Qt)
        return self._widget is not None and self._widget.isVisible()


def show_progress(parent, title: str, message: str = ""):
    """Muestra el aviso de progreso con el estilo elegido por el usuario."""
    if current_style() == STYLE_PUSHBOX:
        try:
            return PushBoxProgress(parent, title, message)
        except Exception:
            # Sin sistema de notificaciones disponible, el diálogo iOS sigue
            # siendo la única forma de mostrar el progreso.
            pass
    from lib.ios_progress_dialog import show_ios_progress

    return show_ios_progress(parent, title, message)
