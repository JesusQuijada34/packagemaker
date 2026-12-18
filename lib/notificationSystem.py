"""
Sistema de Notificaciones estilo Windows 11 para Package Maker
Notificaciones fluidas que aparecen desde el borde derecho con animaciones suaves.
"""
import sys
from typing import Callable, List, Optional

from lib.design_tokens import TEXT, active_accent, ui_font_stack
from lib.i18n import tr
from lib.notification_card import NotificationWidget
from lib.notification_types import NotificationAction, NotificationData

try:
    from PyQt6.QtCore import (
        QAbstractAnimation,
        QEasingCurve,
        QObject,
        QPoint,
        QPropertyAnimation,
        QRect,
        QTimer,
        Qt,
    )
    from PyQt6.QtGui import QFont
    from PyQt6.QtWidgets import (
        QApplication,
        QLabel,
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

    class QLabel:
        def __init__(self, *args, **kwargs):
            pass

    class QPushButton:
        def __init__(self, *args, **kwargs):
            pass

    class QPoint:
        def __init__(self, *args, **kwargs):
            pass

    class QRect:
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

    class QFont:
        class Weight:
            Medium = 500

    class QEasingCurve:
        class Type:
            OutCubic = 0
            InCubic = 0

    class QAbstractAnimation:
        class State:
            Stopped = 0
            Running = 1

    class Qt:
        class WindowType:
            Tool = 0
            FramelessWindowHint = 0
            WindowStaysOnTopHint = 0
            WindowDoesNotAcceptFocus = 0

        class WidgetAttribute:
            WA_TranslucentBackground = 0
            WA_ShowWithoutActivating = 0

        class FocusPolicy:
            NoFocus = 0

        class AlignmentFlag:
            AlignCenter = 0



class NotificationCounter(QWidget):
    """Contador independiente bajo la bandeja de notificaciones (issue #83).

    Es una ventana propia, no un hijo de la tarjeta, para que la bandeja pueda
    apilarse sin que el contador herede el cierre de una notificación concreta.
    Muestra un solo dígito y satura en ``9+``.
    """

    HEIGHT = 20
    MIN_WIDTH = 22
    PADDING_H = 7
    FONT_PX = 11

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.Tool
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setObjectName("NotificationCounter")

        self.label = QLabel("", self)
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        families = [
            part.strip().strip("'\"")
            for part in ui_font_stack().split(",")
            if part.strip()
        ]
        font = QFont()
        if families:
            font.setFamilies(families)
        font.setPixelSize(self.FONT_PX)
        font.setWeight(QFont.Weight.Medium)
        self.label.setFont(font)
        self.setStyleSheet(
            "QWidget#NotificationCounter{"
            f"background:{active_accent()};border-radius:{self.HEIGHT // 2}px;"
            "}"
            f"QLabel{{color:{TEXT};background:transparent;}}"
        )
        self._count = 0
        self.set_count(0)

    def set_count(self, count: int) -> None:
        self._count = max(0, int(count))
        text = "9+" if self._count > 9 else str(self._count)
        self.label.setText(text)
        width = max(
            self.MIN_WIDTH,
            self.label.fontMetrics().horizontalAdvance(text) + 2 * self.PADDING_H,
        )
        self.setFixedSize(width, self.HEIGHT)
        self.label.setGeometry(0, 0, width, self.HEIGHT)

    def count(self) -> int:
        return self._count

    def text(self) -> str:
        return self.label.text()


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
    #: Aire mínimo entre la tarjeta más alta y el borde superior de la
    #: pantalla. Una bandeja que crece por encima de este margen deja avisos
    #: fuera de la pantalla; el que no cabe espera en la cola.
    TOP_MARGIN = 8
    COUNTER_SPACING = 8
    # Espacio transparente que la ventana de una tarjeta reserva bajo la
    # tarjeta para su sombra; el contador queda por debajo para no solaparse
    # con otra ventana translúcida (issue #83).
    COUNTER_OVERHANG = (
        NotificationWidget.CARD_INSET + NotificationWidget.SHADOW_Y_OFFSET_HOVER
    )
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.notifications: List[NotificationWidget] = []
        self.queue: List[NotificationData] = []
        self._counter: Optional[NotificationCounter] = None
        self._counter_visible = False
        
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
        progress_value: int = -1,
        tag: Optional[str] = None,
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
            tag: Identificador para retirarlo después con ``dismiss_tag``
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
            progress_value=progress_value,
            tag=tag,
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
        
    def _show_notification(
        self, data: NotificationData, from_queue: bool = False
    ) -> NotificationWidget:
        """Crear y mostrar widget de notificacion.

        La bandeja es una cola FIFO: un aviso nuevo espera detrás de los que ya
        estaban encolados aunque en ese instante haya un hueco libre, que es el
        que acaba de dejar el cierre anterior. ``from_queue`` marca el aviso que
        saca ``_drain_queue`` para que no se reencole a sí mismo.
        """
        if self.queue and not from_queue:
            self.queue.append(data)
            # El hueco puede haber aparecido sin que nadie programara el
            # drenaje (una tarjeta que se pliega). Se reintenta el turno del
            # primero de la cola para que no se quede esperando para siempre.
            QTimer.singleShot(0, self._drain_queue)
            return None
        # Si hay demasiadas notificaciones, encolar. El aviso que sale del
        # drenaje conserva su turno: mandarlo al final lo posponía detrás de
        # los que llegaran después.
        if len(self.notifications) >= self.MAX_NOTIFICATIONS:
            if from_queue:
                self.queue.insert(0, data)
            else:
                self.queue.append(data)
            return None

        # Crear widget
        notification = NotificationWidget(data)
        notification.closed.connect(lambda: self._on_notification_closed(notification))
        notification.resized.connect(self._reposition_notifications)
        notification.resized.connect(self._retry_queue)
        notification.on_expand = self._before_expand

        # El límite fijo de avisos no basta: en una pantalla de 768 px cinco
        # tarjetas apilan la última por encima del borde superior y el usuario
        # no la ve. Se calcula la posición con el alto real y, si no cabe, el
        # aviso espera en la cola. El primero siempre se muestra para no dejar
        # la bandeja vacía en pantallas muy pequeñas.
        prospective_shift = self._bottom_shift_for(len(self.notifications) + 1)
        pos = self._calculate_position(
            len(self.notifications),
            card_height=notification.card_height(),
            preceding=self.notifications,
            bottom_shift=prospective_shift,
        )
        top_limit = self._work_area().y() + self.TOP_MARGIN
        if self.notifications and pos.y() < top_limit:
            notification.deleteLater()
            if from_queue:
                # Conserva su turno: volver al final de la cola lo posponía
                # detrás de los avisos que llegaran después.
                self.queue.insert(0, data)
            else:
                self.queue.append(data)
            return None

        # Agregar a lista, actualizar el contador y reacomodar las que ya
        # estaban visibles si el contador apareció o desapareció.
        self.notifications.append(notification)
        if self._sync_counter():
            self._reposition_notifications()

        # Recalcular con el contador ya visible (su alto desplaza la bandeja).
        pos = self._calculate_position(
            len(self.notifications) - 1,
            card_height=notification.card_height(),
            preceding=self.notifications[:-1],
            bottom_shift=self._bottom_shift(),
        )
        # El hueco que deja la pila limita cuánto puede crecer cada tarjeta al
        # ampliarse; sin esto, ampliar un aviso empujaba los de encima fuera de
        # la pantalla (issue #136). Se hace con el aviso ya visible: si se
        # calculara antes, su alto no contaría en el límite de las demás.
        notification.show_notification(pos)
        for item in self.notifications:
            item.set_height_limit(self._card_height_limit(item))

        return notification

    def _ensure_counter(self) -> NotificationCounter:
        if self._counter is None:
            self._counter = NotificationCounter()
        return self._counter

    def _bottom_shift(self) -> int:
        """Altura que se sube la bandeja para dejar sitio al contador."""
        return self._bottom_shift_for(len(self.notifications))

    def _bottom_shift_for(self, count: int) -> int:
        """Desplazamiento inferior que tendrá la bandeja con *count* avisos.

        El contador aparece a partir de dos avisos, así que el desplazamiento
        de un aviso que aún no se ha añadido no es el actual.
        """
        if count < 2:
            return 0
        counter = self._ensure_counter()
        return counter.height() + self.COUNTER_SPACING + self.COUNTER_OVERHANG

    def _work_area(self) -> QRect:
        """Rectángulo útil de la pantalla, sin la barra de tareas.

        Colocar la bandeja con ``geometry()`` la metía bajo la barra de tareas
        de Windows: el contador quedaba invisible y el pie de la tarjeta
        tapado (issue #136). El resto de ventanas de la aplicación ya usa
        ``availableGeometry()``.
        """
        screen = QApplication.primaryScreen()
        if screen is None:
            return QRect(0, 0, 0, 0)
        available = getattr(screen, "availableGeometry", None)
        if callable(available):
            return available()
        return screen.geometry()

    def _counter_position(self, counter: NotificationCounter) -> QPoint:
        area = self._work_area()
        return QPoint(
            area.x() + area.width() - self.MARGIN_RIGHT - counter.width(),
            area.y() + area.height() - self.MARGIN_BOTTOM - counter.height(),
        )

    def _sync_counter(self) -> bool:
        """Ajusta el contador al número de avisos visibles.

        Se oculta con cero o una notificación y satura en ``9+``. Devuelve si
        cambió la visibilidad, para que el llamador reacomode la bandeja.
        """
        count = len(self.notifications)
        counter = self._ensure_counter()
        counter.set_count(count)

        should_show = count >= 2
        changed = should_show != self._counter_visible
        self._counter_visible = should_show

        if should_show:
            counter.move(self._counter_position(counter))
            if not counter.isVisible():
                counter.show()
            counter.raise_()
        elif counter.isVisible():
            counter.hide()

        return changed

    def _calculate_position(
        self,
        index: int,
        card_height: int = None,
        preceding=None,
        bottom_shift: int = 0,
    ) -> QPoint:
        """Calcular posicion en pantalla para la notificacion.

        Con ``preceding`` apila por la altura real de cada ventana (issue #59);
        sin él conserva la rejilla fija de los avisos cortos. ``bottom_shift``
        sube la bandeja cuando el contador ocupa el borde inferior (issue #83).
        """
        area = self._work_area()

        # X: alineado a la derecha con margen
        # Se alinea el borde de la tarjeta, no el de la ventana, que reserva
        # un margen para la sombra.
        x = (
            area.x()
            + area.width()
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
            area.y()
            + area.height()
            - self.MARGIN_BOTTOM
            - NotificationWidget.CARD_INSET
            - height
            - int(bottom_shift)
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
        self._sync_counter()
        self._reposition_notifications()
        
        # Procesar cola
        if self.queue:
            QTimer.singleShot(100, self._drain_queue)

    def _drain_queue(self) -> None:
        """Muestra los avisos encolados mientras quede sitio.

        La entrada se toma al vencer el temporizador, no al programarlo: entre
        el cierre de una tarjeta y los 100 ms de espera la tarea puede terminar
        y ``dismiss_tag()`` retirar su aviso. Con la entrada ya capturada, el
        aviso retirado reaparecía terminado y se quedaba en pantalla para
        siempre (sin botón de cierre ni duración).

        Se saca el primero de la cola: el orden de llegada es el orden en que
        aparecen, aunque al intentarlo no quepa y tenga que volver a esperar.
        El bucle aprovecha un hueco que dé cabida a más de un aviso; si el
        intento no gasta la cola, el aviso volvió a su sitio y se espera a que
        se libere más espacio (si no, se reintentaría sin fin).
        """
        while self.queue:
            pending = len(self.queue)
            self._show_notification(self.queue.pop(0), from_queue=True)
            if len(self.queue) >= pending:
                return

    def _retry_queue(self) -> None:
        """Reintenta la cola cuando una tarjeta cambia de alto.

        Ampliar un aviso puede negarle el hueco al siguiente, que se queda
        esperando; al contraerlo vuelve a haber sitio, pero nadie programaba el
        drenaje y el aviso no aparecía hasta que se cerrara otro o llegara uno
        nuevo (issue #136). Sólo se reintenta si un aviso mínimo vuelve a caber:
        así una actualización de texto que no libera sitio no crea y descarta
        una tarjeta por cada cambio.
        """
        if not self.queue or len(self.notifications) >= self.MAX_NOTIFICATIONS:
            return
        pos = self._calculate_position(
            len(self.notifications),
            card_height=NotificationWidget.CARD_HEIGHT,
            preceding=self.notifications,
            bottom_shift=self._bottom_shift_for(len(self.notifications) + 1),
        )
        if pos.y() < self._work_area().y() + self.TOP_MARGIN:
            return
        QTimer.singleShot(0, self._drain_queue)

    def dismiss_tag(self, tag: Optional[str]) -> int:
        """Retira los avisos con *tag*: cierra los visibles y descarta los encolados.

        Un aviso de progreso (PushBox) puede quedar en la cola cuando la
        bandeja está llena y la tarea termina antes de que haya hueco. Sin esto
        reaparecía ya terminado, con marquesina, sin botón de cierre y sin
        duración, así que se quedaba en pantalla para siempre.

        Devuelve cuántos avisos se retiraron.
        """
        if not tag:
            return 0
        queued_before = len(self.queue)
        self.queue = [data for data in self.queue if data.tag != tag]
        removed = queued_before - len(self.queue)
        for notification in list(self.notifications):
            if getattr(notification.data, "tag", None) == tag:
                notification.close_notification(force=True)
                removed += 1
        return removed
            
    def _card_height_limit(self, notification) -> int:
        """Alto máximo de *notification* para que la pila entera quepa.

        La bandeja se apila desde el borde inferior: la suma de las ventanas
        visibles (alto real + separación) más la que se amplía no puede pasar
        del área útil. Sin este límite, ampliar un aviso empujaba los de encima
        por encima del borde superior y dejaban de poder leerse (issue #136).
        """
        area = self._work_area()
        if area.height() <= 0:
            return 0
        others = sum(
            other.height() + self.NOTIFICATION_SPACING
            for other in self.notifications
            if other is not notification and other.isVisible()
        )
        # Se despeja el alto de la tarjeta de la fórmula de
        # ``_calculate_position()``: la pila cabe mientras la ventana superior
        # no cruce ``TOP_MARGIN``. El resultado se devuelve como alto de
        # ventana, que es la unidad de ``set_height_limit()``.
        card = (
            area.height()
            - self.TOP_MARGIN
            - self.MARGIN_BOTTOM
            - NotificationWidget.CARD_INSET
            - self._bottom_shift()
            - others
        )
        return max(
            0,
            int(card)
            + 2 * NotificationWidget.CARD_INSET
            + NotificationWidget.SHADOW_Y_OFFSET_HOVER,
        )

    def _before_expand(self, notification) -> None:
        """Pliega cualquier otro aviso ampliado antes de abrir *notification*.

        Dos mensajes largos abiertos a la vez no caben en la pantalla y la
        bandeja tendría que recortar ambos. Se deja uno solo, el que el usuario
        acaba de abrir, y se refresca su límite con el hueco ya liberado.
        """
        for other in self.notifications:
            if other is notification:
                continue
            if getattr(other, "_expanded", False):
                other._toggle_expanded()
        notification.set_height_limit(self._card_height_limit(notification))

    def _reposition_notifications(self):
        """Animar reposicionamiento de notificaciones con alturas reales."""
        preceding = []
        for notification in self.notifications:
            if not notification.isVisible():
                continue
            notification.set_height_limit(self._card_height_limit(notification))
            # La animación de entrada y la de reacomodo escriben la misma
            # propiedad ``pos``; si la entrada sigue viva, su valor final gana
            # y la tarjeta salta sobre la anterior (issue #83). Parar sólo
            # ``anim_pos`` no basta: el grupo de entrada sigue corriendo y
            # vuelve a aplicar su posición final, así que se para el grupo y
            # se fija la opacidad final. Con la tarjeta cerrándose no se toca
            # la opacidad, que pertenece al fundido de salida.
            entrance = getattr(notification, "anim_pos", None)
            if entrance is not None:
                entrance.stop()
            entrance_group = getattr(notification, "anim_group", None)
            if (
                entrance_group is not None
                and entrance_group.state() != QAbstractAnimation.State.Stopped
            ):
                entrance_group.stop()
                if not getattr(notification, "_closing", False):
                    notification.setWindowOpacity(1.0)
            if getattr(notification, "_closing", False):
                # La tarjeta ya está saliendo: su animación de salida ocupa la
                # propiedad ``pos`` y Qt sólo admite una por objeto y propiedad,
                # así que arrancar aquí el reacomodo la detenía sin emitir
                # ``finished``. La tarjeta se quedaba en la lista, invisible y
                # sin poder cerrarse, gastando un hueco de la bandeja (issue
                # #136). Se conserva su sitio hasta que el cierre termine.
                preceding.append(notification)
                continue
            new_pos = self._calculate_position(
                len(preceding),
                card_height=notification.card_height(),
                preceding=list(preceding),
                bottom_shift=self._bottom_shift(),
            )
            # Una sola animación por tarjeta: el reacomodo ocurre cada vez que
            # se cierra un aviso, se expande o aparece el contador, y crear una
            # ``QPropertyAnimation`` nueva en cada pasada dejaba un objeto vivo
            # por tarjeta (su padre es la tarjeta) hasta cerrarla. En el equipo
            # del reporte (Celeron N2805, 1,9 GB de RAM) una sesión con avisos
            # acumulaba cientos de objetos.
            anim = getattr(notification, "_reposition_anim", None)
            if anim is None:
                anim = QPropertyAnimation(notification, b"pos", notification)
                anim.setDuration(250)
                anim.setEasingCurve(QEasingCurve.Type.OutCubic)
                notification._reposition_anim = anim
            else:
                anim.stop()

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
        success(
            tr("notifications.copy_done"),
            tr("notifications.copy_done_message"),
            duration=2000,
        )
    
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
