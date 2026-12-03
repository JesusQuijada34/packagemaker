"""
Sistema de Notificaciones estilo Windows 11 para Package Maker
Notificaciones fluidas que aparecen desde el borde derecho con animaciones suaves.
"""
import sys
from typing import Callable, List, Optional

from lib.i18n import tr
from lib.notification_card import NotificationWidget
from lib.notification_types import NotificationAction, NotificationData

try:
    from PyQt6.QtCore import (
        QEasingCurve,
        QObject,
        QPoint,
        QPropertyAnimation,
        QTimer,
    )
    from PyQt6.QtWidgets import (
        QApplication,
        QPushButton,
        QVBoxLayout,
        QWidget,
    )

    PYQT6_AVAILABLE = True
except ImportError:
    PYQT6_AVAILABLE = False

    class QObject:
        pass

    class QWidget:
        def __init__(self, *args, **kwargs):
            pass

    class QPushButton:
        def __init__(self, *args, **kwargs):
            pass

    class QPoint:
        def __init__(self, *args, **kwargs):
            pass

    class QPropertyAnimation:
        def __init__(self, *args, **kwargs):
            pass

    class QTimer:
        @staticmethod
        def singleShot(*args, **kwargs):
            pass

    class QApplication:
        @staticmethod
        def primaryScreen():
            return None

    class QVBoxLayout:
        def __init__(self, *args, **kwargs):
            pass

    class QEasingCurve:
        class Type:
            OutCubic = 0
            InCubic = 0



class NotificationManager(QObject):
    """
    Manager de notificaciones. Gestiona posicionamiento, cola, 
    y multiples notificaciones en pantalla.
    """
    
    MAX_NOTIFICATIONS = 5
    NOTIFICATION_WIDTH = NotificationWidget.WINDOW_WIDTH
    NOTIFICATION_HEIGHT = NotificationWidget.WINDOW_HEIGHT
    NOTIFICATION_SPACING = 10
    MARGIN_RIGHT = 20
    MARGIN_BOTTOM = 20
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.notifications: List[NotificationWidget] = []
        self.queue: List[NotificationData] = []
        
    def notify(
        self,
        title: str,
        message: str,
        notification_type: str = "info",
        icon_path: Optional[str] = None,
        duration: int = 5000,
        actions: List[NotificationAction] = None,
        show_close: bool = True,
        on_click: Optional[Callable[[], None]] = None,
        clickable: bool = False,
        show_progress: bool = False,
        progress_value: int = -1
    ) -> NotificationWidget:
        """
        Mostrar una notificacion.
        
        Args:
            title: Titulo de la notificacion
            message: Mensaje/descripcion
            notification_type: info, warning, error, success
            icon_path: Ruta a icono personalizado (opcional)
            duration: Duracion en ms (0 = persistente)
            actions: Lista de acciones/botones
            show_close: Mostrar boton X
            on_click: Callback al hacer click
            clickable: Si es clickable
            show_progress: Mostrar barra de progreso/marquee
            progress_value: Valor del progreso (-1 = marquee)
        """
        data = NotificationData(
            title=title,
            message=message,
            notification_type=notification_type,
            icon_path=icon_path,
            duration=duration,
            actions=actions or [],
            show_close_button=show_close,
            on_click=on_click,
            clickable=clickable,
            show_progress=show_progress,
            progress_value=progress_value
        )
        
        return self._show_notification(data)
        
    def info(self, title: str, message: str, **kwargs) -> NotificationWidget:
        """Notificacion informativa"""
        return self.notify(title, message, "info", **kwargs)
        
    def warning(self, title: str, message: str, **kwargs) -> NotificationWidget:
        """Notificacion de advertencia"""
        return self.notify(title, message, "warning", **kwargs)
        
    def error(self, title: str, message: str, **kwargs) -> NotificationWidget:
        """Notificacion de error"""
        return self.notify(title, message, "error", **kwargs)
        
    def success(self, title: str, message: str, **kwargs) -> NotificationWidget:
        """Notificacion de exito"""
        return self.notify(title, message, "success", **kwargs)
        
    def _show_notification(self, data: NotificationData) -> NotificationWidget:
        """Crear y mostrar widget de notificacion"""
        # Si hay demasiadas notificaciones, encolar
        if len(self.notifications) >= self.MAX_NOTIFICATIONS:
            self.queue.append(data)
            return None
            
        # Crear widget
        notification = NotificationWidget(data)
        notification.closed.connect(lambda: self._on_notification_closed(notification))
        notification.resized.connect(self._reposition_notifications)

        # Calcular posicion con el alto real de esta tarjeta y de las previas.
        pos = self._calculate_position(
            len(self.notifications),
            card_height=notification.card_height(),
            preceding=self.notifications,
        )

        # Agregar a lista y mostrar
        self.notifications.append(notification)
        notification.show_notification(pos)

        return notification

    def _calculate_position(
        self, index: int, card_height: int = None, preceding=None
    ) -> QPoint:
        """Calcular posicion en pantalla para la notificacion.

        Con ``preceding`` apila por la altura real de cada ventana (issue #59);
        sin él conserva la rejilla fija de los avisos cortos.
        """
        screen = QApplication.primaryScreen().geometry()

        # X: alineado a la derecha con margen
        # Se alinea el borde de la tarjeta, no el de la ventana, que reserva
        # un margen para la sombra.
        x = (
            screen.width()
            - self.MARGIN_RIGHT
            - NotificationWidget.CARD_INSET
            - NotificationWidget.CARD_WIDTH
        )

        # Y: desde abajo hacia arriba.
        height = (
            NotificationWidget.CARD_HEIGHT
            if card_height is None
            else int(card_height)
        )
        y = (
            screen.height()
            - self.MARGIN_BOTTOM
            - NotificationWidget.CARD_INSET
            - height
        )
        if preceding is None:
            y -= index * (self.NOTIFICATION_HEIGHT + self.NOTIFICATION_SPACING)
        else:
            for other in preceding:
                y -= other.height() + self.NOTIFICATION_SPACING

        return QPoint(x, y)
        
    def _on_notification_closed(self, notification: NotificationWidget):
        """Manejar cierre de notificacion"""
        if notification in self.notifications:
            self.notifications.remove(notification)
            
        # Reposicionar notificaciones restantes
        self._reposition_notifications()
        
        # Procesar cola
        if self.queue:
            next_data = self.queue.pop(0)
            QTimer.singleShot(100, lambda: self._show_notification(next_data))
            
    def _reposition_notifications(self):
        """Animar reposicionamiento de notificaciones con alturas reales."""
        preceding = []
        for notification in self.notifications:
            new_pos = self._calculate_position(
                len(preceding),
                card_height=notification.card_height(),
                preceding=list(preceding),
            )

            # Animar a nueva posicion
            anim = QPropertyAnimation(notification, b"pos")
            anim.setDuration(250)
            anim.setEasingCurve(QEasingCurve.Type.OutCubic)
            anim.setStartValue(notification.pos())
            anim.setEndValue(new_pos)
            anim.start()
            preceding.append(notification)


# Instancia global del manager
_notification_manager: Optional[NotificationManager] = None


def get_notification_manager() -> NotificationManager:
    """Obtener instancia global del manager de notificaciones"""
    global _notification_manager
    if _notification_manager is None:
        _notification_manager = NotificationManager()
    return _notification_manager


# Funciones de conveniencia para usar facilmente
def notify(
    title: str,
    message: str,
    notification_type: str = "info",
    duration: int = 5000,
    **kwargs
) -> NotificationWidget:
    """Mostrar notificacion"""
    return get_notification_manager().notify(
        title, message, notification_type, duration=duration, **kwargs
    )


def info(title: str, message: str, duration: int = 5000, **kwargs) -> NotificationWidget:
    """Notificacion informativa"""
    return get_notification_manager().info(title, message, duration=duration, **kwargs)


def warning(title: str, message: str, duration: int = 5000, **kwargs) -> NotificationWidget:
    """Notificacion de advertencia"""
    return get_notification_manager().warning(title, message, duration=duration, **kwargs)


def error(title: str, message: str, duration: int = 0, **kwargs) -> NotificationWidget:
    """Notificacion de error (persistente por defecto)"""
    return get_notification_manager().error(title, message, duration=duration, **kwargs)


def success(title: str, message: str, duration: int = 5000, **kwargs) -> NotificationWidget:
    """Notificacion de exito"""
    return get_notification_manager().success(title, message, duration=duration, **kwargs)


def loading(title: str, message: str, **kwargs) -> NotificationWidget:
    """Notificacion de carga con marquee animado (persistente)"""
    return get_notification_manager().notify(
        title, message, "info", duration=0, show_progress=True, progress_value=-1, **kwargs
    )


def error_handler(title: str, error_message: str, error_details: str = "", duration: int = 0, **kwargs) -> NotificationWidget:
    """Notificacion de error con boton para copiar al portapapeles"""
    full_error = f"{error_message}\n{error_details}" if error_details else error_message
    
    def copy_error():
        try:
            try:
                import pyperclip
            except ImportError:
                # pyperclip no viaja en requirements: el portapapeles de Qt
                # siempre está disponible dentro de la interfaz.
                clipboard = QApplication.clipboard()
                if clipboard is None:
                    raise RuntimeError("sin portapapeles")
                clipboard.setText(full_error)
            else:
                pyperclip.copy(full_error)
        except Exception as e:
            print(tr("notifications.copy_error_log").format(error=e))
            return
        success("Copiado", "Error copiado al portapapeles", duration=2000)
    
    actions = kwargs.pop('actions', [])
    actions.insert(0, NotificationAction(tr("notifications.copy_error"), copy_error, "primary"))
    
    return get_notification_manager().error(title, error_message, duration=duration, actions=actions, **kwargs)


# Ejemplo de uso:
if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # Ventana de prueba
    window = QWidget()
    window.setWindowTitle("Test Notificaciones Windows 11")
    window.resize(400, 300)
    
    layout = QVBoxLayout()
    
    def test_info():
        info(
            "Descarga completada",
            "El archivo 'proyecto_v2.iflapp' se ha descargado correctamente.",
            actions=[
                NotificationAction("Abrir", lambda: print("Abriendo..."), "primary"),
                NotificationAction("Ver carpeta", lambda: print("Abriendo carpeta..."))
            ]
        )
        
    def test_warning():
        warning(
            "Espacio bajo",
            "Quedan menos de 500MB de espacio en disco."
        )
        
    def test_error():
        error(
            "Error de compilacion",
            "No se pudo compilar el proyecto. Revisa los logs.",
            actions=[
                NotificationAction("Ver logs", lambda: print("Abriendo logs..."), "primary")
            ]
        )
        
    def test_success():
        success(
            "Instalacion exitosa",
            "La aplicacion se ha instalado correctamente en Fluthin Apps."
        )
        
    def test_multiple():
        # Mostrar multiples notificaciones
        for i in range(3):
            QTimer.singleShot(i * 300, lambda idx=i: info(
                f"Notificacion {idx + 1}",
                f"Esta es la notificacion numero {idx + 1}"
            ))
    
    btn_info = QPushButton("Notificacion Info")
    btn_info.clicked.connect(test_info)
    layout.addWidget(btn_info)
    
    btn_warning = QPushButton("Notificacion Warning")
    btn_warning.clicked.connect(test_warning)
    layout.addWidget(btn_warning)
    
    btn_error = QPushButton("Notificacion Error")
    btn_error.clicked.connect(test_error)
    layout.addWidget(btn_error)
    
    btn_success = QPushButton("Notificacion Success")
    btn_success.clicked.connect(test_success)
    layout.addWidget(btn_success)
    
    btn_multiple = QPushButton("Multiples Notificaciones")
    btn_multiple.clicked.connect(test_multiple)
    layout.addWidget(btn_multiple)
    
    window.setLayout(layout)
    window.show()
    
    sys.exit(app.exec())
