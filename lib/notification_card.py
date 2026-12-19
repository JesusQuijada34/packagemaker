# -*- coding: utf-8 -*-
"""Tarjeta flotante de notificaciones (issue #59).

La tarjeta es blanca y translúcida sobre su propia sombra, sin desenfoque de
fondo: el desenfoque de Windows se aplicaba a toda la ventana (incluidos los
márgenes de la sombra) y se veía un recuadro borroso mayor que la tarjeta
(issue #67). El mensaje se limita a tres líneas y un botón en el borde derecho
lo expande;
la «x» para cerrar queda encima. La altura se calcula con el texto real para
que nada quede recortado ni empuje los botones fuera de la tarjeta.
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Dict

from lib.design_tokens import active_accent, ui_font_stack
from lib.i18n import tr
from lib.notification_types import NotificationData

try:
    from PyQt6.QtCore import (
        QEasingCurve,
        QObject,
        QParallelAnimationGroup,
        QPoint,
        QPropertyAnimation,
        QRect,
        Qt,
        QTimer,
        pyqtProperty,
        pyqtSignal,
    )
    from PyQt6.QtGui import (
        QColor,
        QFont,
        QFontMetrics,
        QPainter,
        QPixmap,
        QTextDocument,
    )
    from PyQt6.QtWidgets import (
        QApplication,
        QFrame,
        QGraphicsDropShadowEffect,
        QHBoxLayout,
        QLabel,
        QPushButton,
        QSizePolicy,
        QVBoxLayout,
        QWidget,
    )

    PYQT6_AVAILABLE = True
except ImportError:  # pragma: no cover - entorno sin interfaz
    PYQT6_AVAILABLE = False

    class QObject:
        def __init__(self, *args, **kwargs):
            pass

    class QWidget:
        def __init__(self, *args, **kwargs):
            pass

    class QFrame:
        def __init__(self, *args, **kwargs):
            pass

    class QLabel:
        def __init__(self, *args, **kwargs):
            pass

    class QPushButton:
        def __init__(self, *args, **kwargs):
            pass

    class QGraphicsDropShadowEffect:
        def __init__(self, *args, **kwargs):
            pass

    class QPropertyAnimation:
        def __init__(self, *args, **kwargs):
            pass

    class QParallelAnimationGroup:
        def __init__(self, *args, **kwargs):
            pass

    class QPoint:
        def __init__(self, *args, **kwargs):
            pass

    class QRect:
        def __init__(self, *args, **kwargs):
            pass

    class QColor:
        def __init__(self, *args, **kwargs):
            pass

    class QFont:
        class Weight:
            DemiBold = 600
            Medium = 500

    class QFontMetrics:
        def __init__(self, *args, **kwargs):
            pass

    class QTextDocument:
        def __init__(self, *args, **kwargs):
            pass

    class QPixmap:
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

    class QHBoxLayout:
        def __init__(self, *args, **kwargs):
            pass

    class QVBoxLayout:
        def __init__(self, *args, **kwargs):
            pass

    class QSizePolicy:
        class Policy:
            Expanding = 0
            Fixed = 1

    class Qt:
        class WindowType:
            FramelessWindowHint = 0
            WindowStaysOnTopHint = 0
            Tool = 0
            WindowDoesNotAcceptFocus = 0

        class WidgetAttribute:
            WA_TranslucentBackground = 0
            WA_ShowWithoutActivating = 0

        class FocusPolicy:
            NoFocus = 0

        class AlignmentFlag:
            AlignVCenter = 0
            AlignTop = 0
            AlignBottom = 0
            AlignLeft = 0
            AlignHCenter = 0
            AlignCenter = 0

        class CursorShape:
            PointingHandCursor = 0

        class MouseButton:
            LeftButton = 0

        class TextFlag:
            TextWordWrap = 0

        class TextFormat:
            PlainText = 0

        class TextElideMode:
            ElideRight = 0

        class PenStyle:
            NoPen = 0

    class QEasingCurve:
        class Type:
            OutCubic = 0
            InCubic = 0

    def pyqtSignal(*args, **kwargs):
        return None

    def pyqtProperty(*args, **kwargs):
        return property()


if PYQT6_AVAILABLE:

    class _BadgeLabel(QLabel):
        """Distintivo del tipo pintado sobre el icono.

        Se dibuja a mano en lugar de usar un ``QGraphicsOpacityEffect``: el
        contenedor ya lleva una sombra gráfica y, al anidar dos efectos, Qt
        pintaba el distintivo desplazado lejos del icono (issue #136).
        """

        def __init__(self, pixmap, parent=None):
            super().__init__(parent)
            self._badge_pixmap = pixmap
            self._opacity = 1.0

        def pixmap(self):
            return self._badge_pixmap

        def opacity(self) -> float:
            return self._opacity

        def set_opacity(self, value) -> None:
            value = max(0.0, min(1.0, float(value)))
            if value != self._opacity:
                self._opacity = value
                self.update()

        badge_opacity = pyqtProperty(float, fget=opacity, fset=set_opacity)

        def paintEvent(self, event):  # noqa: N802 - firma de Qt
            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setOpacity(self._opacity)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#ffffff"))
            painter.drawEllipse(self.rect().adjusted(0, 0, -1, -1))
            pixmap = self._badge_pixmap
            if pixmap is not None and not pixmap.isNull():
                painter.drawPixmap(
                    (self.width() - pixmap.width()) // 2,
                    (self.height() - pixmap.height()) // 2,
                    pixmap,
                )

else:

    class _BadgeLabel:
        def __init__(self, *args, **kwargs):
            self._opacity = 1.0

        def setFixedSize(self, *args):  # noqa: N802
            pass

        def move(self, *args):
            pass

        def show(self):
            pass

        def opacity(self) -> float:
            return self._opacity


class NotificationWidget(QWidget):
    """Tarjeta flotante con cabecera, mensaje expandible y acciones."""

    closed = pyqtSignal()
    clicked = pyqtSignal()
    resized = pyqtSignal()

    _ACCENT = active_accent()
    COLORS = {
        "info": {
            "bg": "#ffffff",
            "border": "#e0e0e0",
            "accent": _ACCENT,
            "text": "#1f1f1f",
            "subtext": "#5f5f5f",
            "icon": _ACCENT,
        },
        "warning": {
            "bg": "#fffbf0",
            "border": "#f0d9a8",
            "accent": "#f59e0b",
            "text": "#1f1f1f",
            "subtext": "#6b5a35",
            "icon": "#f59e0b",
        },
        "error": {
            "bg": "#fff5f5",
            "border": "#f0c0c0",
            "accent": "#ef4444",
            "text": "#1f1f1f",
            "subtext": "#7a3b3b",
            "icon": "#ef4444",
        },
        "success": {
            "bg": "#f0fdf4",
            "border": "#b8e6c8",
            "accent": "#22c55e",
            "text": "#1f1f1f",
            "subtext": "#2f5f40",
            "icon": "#22c55e",
        },
    }

    #: Tipos que reclaman atención con un parpadeo finito del distintivo.
    BLINKING_TYPES = ("warning", "error")
    BADGE_SIZE = 16
    BADGE_INSET = 0
    BADGE_BLINK_LOOPS = 3

    CARD_WIDTH = 340
    CARD_HEIGHT = 100  # altura mínima; el contenido puede hacerla crecer
    SHADOW_BLUR = 24
    SHADOW_Y_OFFSET = 5
    SHADOW_BLUR_HOVER = 30
    SHADOW_Y_OFFSET_HOVER = 7
    #: Contracción del contenedor con el puntero encima, en píxeles por lado.
    HOVER_INSET = 2
    HOVER_MS = 150
    CARD_INSET = max(SHADOW_BLUR_HOVER, SHADOW_BLUR_HOVER - SHADOW_Y_OFFSET_HOVER)
    WINDOW_WIDTH = CARD_WIDTH + 2 * CARD_INSET
    WINDOW_HEIGHT = CARD_HEIGHT + 2 * CARD_INSET + SHADOW_Y_OFFSET_HOVER

    CARD_MARGIN_H = 14
    CARD_MARGIN_V = 12
    CONTENT_SPACING = 10
    TEXT_SPACING = 6
    ACCENT_BAR_WIDTH = 4
    ACCENT_BAR_HEIGHT = 28
    ICON_SIZE = 32
    TITLE_PIXEL_SIZE = 14
    CONTROL_SIZE = 20
    MAX_LINES = 3
    ACTION_HEIGHT = 24
    ACTION_SPACING = 8
    #: Relleno horizontal del botón en su QSS (``padding: 0 12px``).
    ACTION_PADDING_H = 12
    #: Reserva para que la tarjeta ampliada siga dentro de la pantalla: los
    #: márgenes que usa la bandeja (``NotificationManager``), su sombra y el
    #: hueco del contador de avisos. Sin este límite, expandir un mensaje muy
    #: largo empujaba la tarjeta y sus botones por encima del borde superior
    #: (issue #136).
    SCREEN_TOP_MARGIN = 8
    SCREEN_BOTTOM_MARGIN = 20
    COUNTER_RESERVE = 65
    #: Borde del contenedor en el QSS. El layout se coloca dentro del
    #: ``contentsRect``, así que el borde resta ancho a la columna de texto.
    CARD_BORDER = 1
    TEXT_WIDTH = (
        CARD_WIDTH
        - 2 * CARD_BORDER
        - 2 * CARD_MARGIN_H
        - ACCENT_BAR_WIDTH
        - ICON_SIZE
        - CONTROL_SIZE
        - 3 * CONTENT_SPACING
    )
    #: Ancho de la columna de texto con la tarjeta contraída bajo el puntero.
    #: El hover encoge el contenedor ``HOVER_INSET`` por lado y el layout se
    #: recoloca dentro, así que la columna pierde ese ancho. Todo lo que se mide
    #: o se abrevia (alto del mensaje, título elidido, cortes de tokens) usa
    #: este ancho, el más estrecho posible: medido con ``TEXT_WIDTH``, una línea
    #: que cabía en 224 px pero no en 220 se partía al pasar el ratón y la
    #: tarjeta la recortaba sin puntos suspensivos ni botón de ampliar.
    TEXT_WIDTH_HOVERED = TEXT_WIDTH - 2 * HOVER_INSET
    #: Punto de corte invisible que se inserta en los tokens más anchos que la
    #: columna de texto (``QLabel`` con ``setWordWrap`` sólo parte por espacios).
    BREAK_HINT = "\u200b"

    def __init__(self, data: NotificationData, parent=None):
        super().__init__(parent)
        self.data = data
        self.is_hovered = False
        self._opacity = 1.0
        self._expanded = False
        self._card_height = self.CARD_HEIGHT
        self._message_full_height = 0
        self._collapsed_height = 0
        self._message_clamped = False
        #: Alto máximo que la bandeja permite a esta tarjeta para que la pila
        #: entera quepa en el área útil (0 = sin límite de bandeja).
        self._height_limit = 0
        #: Gancho opcional de la bandeja: se llama al ampliar para que pliegue
        #: otro aviso abierto antes de calcular el hueco disponible.
        self.on_expand = None
        self._closing = False
        #: Un solo temporizador propiedad de la tarjeta para el cierre
        #: automático: así se puede pausar al expandir y no queda ningún
        #: sondeo periódico encendido mientras el aviso está en pantalla.
        self._close_timer = None
        if PYQT6_AVAILABLE:
            self._close_timer = QTimer(self)
            self._close_timer.setSingleShot(True)
            self._close_timer.timeout.connect(self.close_notification)

        self._setup_window()
        self._setup_ui()
        self._resize_to_content()
        self._setup_animations()
        self._setup_shadow()

    def _card_geometry(self):
        return QRect(
            self.CARD_INSET, self.CARD_INSET, self.CARD_WIDTH, self._card_height
        )

    def _hovered_geometry(self) -> QRect:
        """Rectángulo del contenedor mientras el puntero está encima."""
        inset = self.HOVER_INSET
        return self._card_geometry().adjusted(inset, inset, -inset, -inset)

    def _animate_container_to(self, target: QRect) -> None:
        """Lleva el contenedor a *target* con una animación reutilizada.

        Qt admite una sola animación por objeto y propiedad, así que el hover y
        su reverso comparten instancia: dos animaciones sobre
        ``container.geometry`` se detendrían la una a la otra.
        """
        if not PYQT6_AVAILABLE:
            self.container.setGeometry(target)
            return
        animation = getattr(self, "_hover_animation", None)
        if animation is None:
            animation = QPropertyAnimation(self.container, b"geometry", self)
            animation.setDuration(self.HOVER_MS)
            animation.setEasingCurve(QEasingCurve.Type.OutCubic)
            self._hover_animation = animation
        animation.stop()
        animation.setStartValue(self.container.geometry())
        animation.setEndValue(target)
        animation.start()

    def card_height(self) -> int:
        return int(self._card_height)

    def _setup_window(self):
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def _ui_font(self, pixel_size: int, weight=None):
        families = [
            part.strip().strip("'\"")
            for part in ui_font_stack().split(",")
            if part.strip()
        ]
        font = QFont()
        if families:
            font.setFamilies(families)
        font.setPixelSize(int(pixel_size))
        if weight is not None:
            font.setWeight(weight)
        return font

    def _header_height(self) -> int:
        """Alto de la línea que comparten el icono y el título.

        La descripción empieza justo en el borde inferior de esa línea, así que
        el alto sale de la fuente real del título: con una fuente más alta que
        el icono (equipos con otra tipografía o escala), un valor fijo dejaba
        el título en una línea más alta que el icono y la descripción se
        despegaba de su borde (issue #136).
        """
        metrics = QFontMetrics(
            self._ui_font(self.TITLE_PIXEL_SIZE, QFont.Weight.DemiBold)
        )
        return max(self.ICON_SIZE, metrics.height() + self.TEXT_SPACING)

    def _setup_ui(self):
        colors = self.COLORS.get(self.data.notification_type, self.COLORS["info"])
        self.progress_bar = None
        header_height = self._header_height()

        self.container = QFrame(self)
        self.container.setGeometry(self._card_geometry())
        self.container.setObjectName("notificationContainer")
        self.container.setStyleSheet(
            "#notificationContainer {"
            " background-color: rgba(255, 255, 255, 0.88);"
            f" border: {self.CARD_BORDER}px solid rgba(0, 0, 0, 0.08);"
            " border-radius: 12px; }"
        )

        layout = QHBoxLayout(self.container)
        layout.setContentsMargins(
            self.CARD_MARGIN_H,
            self.CARD_MARGIN_V,
            self.CARD_MARGIN_H,
            self.CARD_MARGIN_V,
        )
        layout.setSpacing(self.CONTENT_SPACING)

        self.accent_bar = QFrame()
        self.accent_bar.setObjectName("notificationAccentBar")
        self.accent_bar.setFixedSize(self.ACCENT_BAR_WIDTH, self.ACCENT_BAR_HEIGHT)
        self.accent_bar.setStyleSheet(
            "QFrame#notificationAccentBar {"
            f" background-color: {colors['accent']};"
            " border: none; border-radius: 2px; }"
        )
        layout.addWidget(self.accent_bar, alignment=Qt.AlignmentFlag.AlignVCenter)

        icon_label = QLabel()
        icon_label.setFixedSize(self.ICON_SIZE, header_height)
        # El icono se apoya en el borde inferior de la línea de cabecera, que es
        # donde empieza la descripción. Centrado, una fuente más alta que el
        # icono dejaba un hueco que crecía con la tipografía del equipo y el
        # texto parecía descolgado del icono (issue #136).
        icon_label.setAlignment(
            Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignBottom
        )
        icon_label.setStyleSheet("background: transparent;")
        self.icon_label = icon_label
        self.type_badge = None
        self._badge_animation = None
        self._header_line_height = header_height
        app_icon = self._app_icon_pixmap()
        if app_icon is not None:
            icon_label.setPixmap(app_icon)
            self._install_type_badge(colors["icon"])
        else:
            icon_label.setPixmap(
                self._type_pixmap(self.ICON_SIZE, colors["icon"])
            )
        layout.addWidget(icon_label, alignment=Qt.AlignmentFlag.AlignTop)

        content_layout = QVBoxLayout()
        content_layout.setSpacing(self.TEXT_SPACING)
        content_layout.setContentsMargins(0, 0, 0, 0)

        title_label = QLabel()
        # Texto plano: un título con `<b>`, `<br>` o `&` se interpretaba como
        # HTML y se pintaba distinto de lo medido (issue #136).
        title_label.setTextFormat(Qt.TextFormat.PlainText)
        title_label.setText(self.data.title)
        title_label.setFont(
            self._ui_font(self.TITLE_PIXEL_SIZE, QFont.Weight.DemiBold)
        )
        title_label.setStyleSheet(
            f"color: {colors['text']}; background: transparent;"
            " padding: 0; margin: 0;"
        )
        title_label.setWordWrap(False)
        title_label.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom
        )
        title_label.setFixedHeight(header_height - self.TEXT_SPACING)
        title_label.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        content_layout.addWidget(title_label)
        self.title_label = title_label
        self._elide_title()

        msg_label = QLabel()
        # Igual que el título: el mensaje de un aviso (traceback, log de build)
        # puede contener `<br>` o `<b>` y no debe interpretarse como HTML. Sin
        # esto, `<br>` añadía líneas que la medición no contaba y la tarjeta
        # recortaba el texto sin botón de ampliar (issue #136).
        msg_label.setTextFormat(Qt.TextFormat.PlainText)
        msg_label.setFont(self._ui_font(12))
        msg_label.setStyleSheet(
            f"color: {colors['subtext']}; background: transparent;"
            " padding: 0; margin: 0;"
        )
        msg_label.setWordWrap(True)
        msg_label.setAlignment(
            Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft
        )
        msg_label.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        content_layout.addWidget(msg_label)
        self.message_label = msg_label
        self._display_message = self._wrappable_text(self.data.message)
        msg_label.setText(self._display_message)

        if self.data.show_progress:
            from PyQt6.QtWidgets import QProgressBar

            self.progress_bar = QProgressBar()
            self.progress_bar.setFixedHeight(4)
            self.progress_bar.setTextVisible(False)
            if self.data.progress_value == -1:
                self.progress_bar.setRange(0, 0)
            else:
                self.progress_bar.setRange(0, 100)
                self.progress_bar.setValue(self.data.progress_value)
            accent_color = colors["accent"]
            self.progress_bar.setStyleSheet(
                "QProgressBar { background-color: rgba(0, 0, 0, 0.1);"
                " border: none; border-radius: 2px; }"
                "QProgressBar::chunk {"
                f" background-color: {accent_color}; border-radius: 2px; }}"
            )
            content_layout.addWidget(self.progress_bar)

        if self.data.actions:
            rows = self._action_rows(self.data.actions, colors)
            for row in rows:
                actions_layout = QHBoxLayout()
                actions_layout.setSpacing(self.ACTION_SPACING)
                for button in row:
                    actions_layout.addWidget(button)
                actions_layout.addStretch()
                content_layout.addLayout(actions_layout)
            self._actions_height = (
                self.TEXT_SPACING
                + len(rows) * self.ACTION_HEIGHT
                + (len(rows) - 1) * self.ACTION_SPACING
            )
        else:
            self._actions_height = 0

        # El espacio sobrante (tarjeta mínima más alta que el contenido) se
        # queda abajo: el título sigue alineado con el icono (issue #136).
        content_layout.addStretch(1)
        layout.addLayout(content_layout, stretch=1)

        controls = QWidget()
        controls.setFixedWidth(self.CONTROL_SIZE)
        controls_layout = QVBoxLayout(controls)
        controls_layout.setSpacing(2)
        controls_layout.setContentsMargins(0, 0, 0, 0)
        self.close_btn = None
        if self.data.show_close_button:
            self.close_btn = self._control_button("✕", colors)
            self.close_btn.clicked.connect(
                lambda: self.close_notification(force=True)
            )
            controls_layout.addWidget(self.close_btn)
        self.expand_btn = self._control_button("⌄", colors)
        self.expand_btn.setToolTip(tr("notifications.expand"))
        self.expand_btn.clicked.connect(self._toggle_expanded)
        self.expand_btn.setVisible(False)
        controls_layout.addWidget(self.expand_btn)
        controls_layout.addStretch()
        layout.addWidget(controls, alignment=Qt.AlignmentFlag.AlignTop)

        if self.data.clickable or self.data.on_click:
            self.container.setCursor(Qt.CursorShape.PointingHandCursor)

    @staticmethod
    def _default_app_icon_path() -> str:
        root = Path(__file__).resolve().parent.parent
        for name in ("app-icon.png", "app-icon.ico"):
            candidate = root / "app" / name
            if candidate.exists():
                return str(candidate)
        return ""

    def _app_icon_pixmap(self):
        """Icono de la aplicación que generó el aviso, si existe."""
        if not PYQT6_AVAILABLE:
            return None
        path = self.data.icon_path or self._default_app_icon_path()
        if not path or not os.path.exists(path):
            return None
        pixmap = QPixmap(path)
        if pixmap.isNull():
            return None
        return pixmap.scaled(
            self.ICON_SIZE,
            self.ICON_SIZE,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )

    def _type_pixmap(self, size: int, color: str):
        if not PYQT6_AVAILABLE:
            return QPixmap()
        from lib.app_icons import notification_type_pixmap

        return notification_type_pixmap(self.data.notification_type, size, color)

    def _icon_pixmap_rect(self) -> "QRect":
        """Rectángulo que ocupa el icono dentro de su etiqueta.

        ``QLabel`` centra el pixmap en horizontal y lo apoya en el borde
        inferior, así que con un icono no cuadrado el pixmap no llena la
        etiqueta. El distintivo se ancla a ese rectángulo, no a la etiqueta: en
        la esquina de la etiqueta quedaba flotando lejos del icono (issue #136).
        """
        pixmap = self.icon_label.pixmap()
        width = self.icon_label.width()
        height = self.icon_label.height()
        if pixmap is None or pixmap.isNull():
            return QRect(0, 0, width, height)
        return QRect(
            (width - pixmap.width()) // 2,
            height - pixmap.height(),
            pixmap.width(),
            pixmap.height(),
        )

    def _install_type_badge(self, color: str) -> None:
        """Distintivo SVG del tipo sobre el icono de la aplicación."""
        badge = _BadgeLabel(
            self._type_pixmap(self.BADGE_SIZE - 2, color), self.icon_label
        )
        badge.setFixedSize(self.BADGE_SIZE, self.BADGE_SIZE)
        icon_rect = self._icon_pixmap_rect()
        x = icon_rect.right() + 1 - self.BADGE_SIZE + self.BADGE_INSET
        y = icon_rect.bottom() + 1 - self.BADGE_SIZE + self.BADGE_INSET
        # Un icono más estrecho que el distintivo lo dejaría fuera de la
        # etiqueta; se mantiene dentro de la cabecera.
        x = max(0, min(x, self.icon_label.width() - self.BADGE_SIZE))
        y = max(0, min(y, self.icon_label.height() - self.BADGE_SIZE))
        badge.move(x, y)
        badge.show()
        self.type_badge = badge
        # Compatibilidad: antes el distintivo se animaba con un efecto gráfico.
        self._badge_effect = None
        if self.data.notification_type in self.BLINKING_TYPES:
            animation = QPropertyAnimation(badge, b"badge_opacity", self)
            animation.setDuration(420)
            animation.setLoopCount(self.BADGE_BLINK_LOOPS)
            animation.setKeyValueAt(0.0, 1.0)
            animation.setKeyValueAt(0.5, 0.25)
            animation.setKeyValueAt(1.0, 1.0)
            self._badge_animation = animation

    def blink_badge(self):
        """Inicia el parpadeo finito del distintivo (o ``None`` si no aplica)."""
        animation = getattr(self, "_badge_animation", None)
        if animation is None:
            return None
        animation.stop()
        animation.start()
        return animation

    def showEvent(self, event):
        super().showEvent(event)
        self.blink_badge()

    def _control_button(self, text: str, colors: Dict[str, str]) -> QPushButton:
        btn = QPushButton(text)
        btn.setFixedSize(self.CONTROL_SIZE, self.CONTROL_SIZE)
        btn.setFont(self._ui_font(11, QFont.Weight.Medium))
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setStyleSheet(
            "QPushButton { background: transparent; border: none;"
            f" color: {colors['subtext']}; border-radius: 4px;"
            " padding: 0; margin: 0; }"
            "QPushButton:hover { background-color: rgba(0, 0, 0, 0.08);"
            f" color: {colors['text']}; }}"
            "QPushButton:pressed { background-color: rgba(0, 0, 0, 0.15); }"
        )
        return btn

    def _wrappable_text(self, text: str) -> str:
        """Añade puntos de corte invisibles a los tokens que no caben.

        ``QLabel`` con ``setWordWrap`` sólo parte por espacios, así que una ruta
        de Windows, un SHA-256 o una URL más ancha que la columna se dibujaba en
        una sola línea que salía de la tarjeta y se perdía sin puntos
        suspensivos ni botón de ampliar (issue #136). ``data.message`` no
        cambia: el corte va sólo en la copia que se pinta y se mide.
        """
        if not text:
            return ""
        metrics = QFontMetrics(self.message_label.font())
        limit = self.TEXT_WIDTH_HOVERED
        if metrics.horizontalAdvance(text) <= limit:
            return text
        pieces = []
        for part in re.split(r"(\s+)", text):
            fits = metrics.horizontalAdvance(part) <= limit
            if not part or part.isspace() or fits:
                pieces.append(part)
                continue
            chunk = ""
            for char in part:
                # Se mide el trozo entero: el ancho de un carácter suelto se
                # redondea a entero y sumarlos se queda corto (31 «a» medían
                # 217 px por suma y 228 px de verdad), así que el corte
                # volvería a salirse de la columna.
                if chunk and metrics.horizontalAdvance(chunk + char) > limit:
                    pieces.append(chunk + self.BREAK_HINT)
                    chunk = char
                else:
                    chunk += char
            pieces.append(chunk)
        return "".join(pieces)

    def _document_message_height(self) -> int:
        """Alto que ocupa el mensaje en el documento con que lo pinta la etiqueta.

        ``QLabel`` pinta su texto plano con un ``QTextDocument``, así que ése es
        el alto real. ``QLabel.heightForWidth()`` no sirve: ignora los cortes
        invisibles de ``_wrappable_text()`` y, si la etiqueta ya tiene un alto
        fijo, devuelve ese alto en vez del que necesita el texto. Con él, un
        token largo como un SHA-256 se pintaba en seis líneas dentro de una
        etiqueta de dos, sin botón de ampliar (R-3b7d1c84), y un mensaje que
        acortaba conservaba las líneas viejas.
        """
        if not PYQT6_AVAILABLE:
            return 0
        document = QTextDocument()
        document.setDocumentMargin(0)
        document.setDefaultFont(self.message_label.font())
        document.setPlainText(self._display_message)
        document.setTextWidth(self.TEXT_WIDTH_HOVERED)
        return int(document.size().height())

    def _needed_message_height(self, metrics) -> int:
        """Alto que necesita la etiqueta al pintar el mensaje.

        Se mide con el documento que la etiqueta usa para pintar. Los dos
        respaldos sólo actúan en entornos sin interfaz: ``heightForWidth`` y,
        en último término, ``QFontMetrics.boundingRect``.
        """
        needed = self._document_message_height()
        if needed > 0:
            return max(needed, metrics.height())
        height_for_width = getattr(self.message_label, "heightForWidth", None)
        if callable(height_for_width):
            needed = int(height_for_width(self.TEXT_WIDTH_HOVERED))
            if needed > 0:
                return max(needed, metrics.height())
        rect = metrics.boundingRect(
            QRect(0, 0, self.TEXT_WIDTH_HOVERED, 10000),
            int(Qt.TextFlag.TextWordWrap),
            self._display_message,
        )
        return max(metrics.height(), rect.height())

    def _measure_message(self):
        metrics = QFontMetrics(self.message_label.font())
        line = max(1, metrics.lineSpacing())
        full = self._needed_message_height(metrics)
        collapsed = min(full, line * self.MAX_LINES)
        return int(full), int(collapsed)

    @staticmethod
    def _work_area():
        """Área útil de la pantalla, sin la barra de tareas.

        Se lee igual que en la bandeja: ``availableGeometry()`` cuando la
        pantalla lo ofrece y ``geometry()`` en las pantallas simuladas de las
        pruebas.
        """
        screen = QApplication.primaryScreen()
        if screen is None:
            return None
        available = getattr(screen, "availableGeometry", None)
        return available() if callable(available) else screen.geometry()

    def set_height_limit(self, limit: int) -> None:
        """Fija el alto máximo que la pila de avisos deja libre para la tarjeta.

        La tarjeta crece hacia arriba; con otros avisos encima, ampliarla los
        empujaba fuera de la pantalla. La bandeja calcula el hueco disponible y
        lo impone aquí.

        Si el hueco crece (otro aviso se ha cerrado) se vuelve a medir en el
        acto: el límite se guardaba para el siguiente ajuste de altura, así que
        un mensaje ampliado seguía recortado al tamaño antiguo, el espacio
        liberado quedaba en blanco y su texto no se podía leer (issue #136).
        Al encoger no se recalcula: la bandeja coloca el aviso nuevo con el
        alto real de las demás tarjetas, así que basta con esperar al siguiente
        cambio de contenido.
        """
        new_limit = max(0, int(limit or 0))
        previous = self._height_limit
        self._height_limit = new_limit
        if new_limit > previous and PYQT6_AVAILABLE and self.isVisible():
            self._resize_to_content()

    def _max_card_height(self) -> int:
        """Alto máximo de la tarjeta para que quepa en el área útil."""
        area = self._work_area()
        if area is None or area.height() <= 0:
            return 0
        return int(
            area.height()
            - self.SCREEN_TOP_MARGIN
            - self.SCREEN_BOTTOM_MARGIN
            - self.CARD_INSET
            - self.COUNTER_RESERVE
        )

    def _resize_to_content(self) -> None:
        self._message_full_height, self._collapsed_height = self._measure_message()
        overflow = self._message_full_height > self._collapsed_height + 1
        self.expand_btn.setVisible(overflow)
        if not overflow:
            self._expanded = False
            self.expand_btn.setText("⌄")
        message_height = (
            self._message_full_height
            if self._expanded or not overflow
            else self._collapsed_height
        )

        title_height = self.title_label.height()
        actions_height = self._actions_height
        progress_height = self.TEXT_SPACING + 4 if self.data.show_progress else 0
        inner_height = (
            title_height + self.TEXT_SPACING + actions_height + progress_height
        )
        max_card = self._max_card_height()
        if self._height_limit > 0:
            # ``_height_limit`` mide la ventana entera; el resto del cálculo
            # trabaja con el alto de la tarjeta, sin los márgenes transparentes
            # de la sombra.
            window_limit = max(
                0,
                self._height_limit
                - 2 * self.CARD_INSET
                - self.SHADOW_Y_OFFSET_HOVER,
            )
            max_card = (
                min(max_card, window_limit) if max_card > 0 else window_limit
            )
        if max_card > 0:
            line = max(1, QFontMetrics(self.message_label.font()).lineSpacing())
            allowed = max(line, max_card - (2 * self.CARD_MARGIN_V + 2) - inner_height)
            # Se recorta a líneas completas para no dejar media línea visible.
            allowed = max(line, (allowed // line) * line)
            # El alto mínimo de la tarjeta ya da cabida a las líneas plegadas:
            # recortar por debajo de ellas esconde texto sin liberar sitio.
            allowed = max(allowed, self._collapsed_height)
            self._message_clamped = message_height > allowed
            message_height = min(message_height, allowed)
        else:
            self._message_clamped = False
        self.message_label.setFixedHeight(message_height)

        content_height = inner_height + message_height
        controls_height = self.CONTROL_SIZE
        if overflow:
            controls_height += 2 + self.CONTROL_SIZE
        body_height = max(
            content_height,
            self.ICON_SIZE,
            controls_height,
            self.ACCENT_BAR_HEIGHT,
        )
        self._card_height = int(
            max(self.CARD_HEIGHT, body_height + 2 * self.CARD_MARGIN_V + 2)
        )
        previous_height = self.height()
        self.setFixedSize(
            self.WINDOW_WIDTH,
            self._card_height + 2 * self.CARD_INSET + self.SHADOW_Y_OFFSET_HOVER,
        )
        # Al crecer (o encogerse) la tarjeta se mantiene anclada por su borde
        # inferior: si sólo cambiara el alto, se expandiría hacia abajo en vez
        # de subir respetando el margen de la pantalla (issue #132).
        if self.isVisible() and previous_height:
            delta = self.height() - previous_height
            if delta:
                self.move(self.x(), self.y() - delta)
        # Un cambio de contenido (mensaje, progreso, ampliar) no debe perder el
        # recorte del hover: la tarjeta se quedaba a tamaño completo bajo el
        # puntero y ya no se contraía hasta volver a entrar. Detener la
        # animación evita que su valor final, medido con el tamaño anterior,
        # deje el contenedor descolocado.
        animation = getattr(self, "_hover_animation", None)
        if animation is not None:
            animation.stop()
        self.container.setGeometry(
            self._hovered_geometry() if self.is_hovered else self._card_geometry()
        )

    def _toggle_expanded(self) -> None:
        if self.expand_btn.isHidden():
            return
        self._expanded = not self._expanded
        # Leer el mensaje completo no debe cortarse por el cierre automático
        # (issue #136); al contraerlo vuelve a contar la duración.
        if self._close_timer is not None:
            if self._expanded:
                self._close_timer.stop()
            else:
                self._arm_auto_close()
        self.expand_btn.setText("⌃" if self._expanded else "⌄")
        self.expand_btn.setToolTip(
            tr("notifications.collapse")
            if self._expanded
            else tr("notifications.expand")
        )
        if self._expanded:
            # Un solo aviso ampliado a la vez: con dos abiertos no caben en la
            # pantalla y la bandeja tendría que recortar ambos. La bandeja
            # pliega el otro antes de que se calcule el hueco.
            hook = getattr(self, "on_expand", None)
            if callable(hook):
                hook(self)
        self._resize_to_content()
        self.resized.emit()

    def _elide_title(self) -> None:
        """Recorta el título con «…» en vez de cortarlo a media palabra.

        El título ocupa una sola línea y no se ensancha: sin elisión, un texto
        más largo que la columna desaparecía por el borde derecho sin
        ninguna pista de que faltaba información (issue #136). Se abrevia con
        el ancho del hover: la etiqueta se estrecha al pasar el ratón y, medida
        con ``TEXT_WIDTH``, la elisión se quedaba 4 px larga y se cortaba.
        """
        metrics = QFontMetrics(self.title_label.font())
        full = self.data.title or ""
        elided = metrics.elidedText(
            full, Qt.TextElideMode.ElideRight, self.TEXT_WIDTH_HOVERED
        )
        if self.title_label.text() != elided:
            self.title_label.setText(elided)
        self.title_label.setToolTip(full if elided != full else "")

    def set_title(self, text: str) -> None:
        self.data.title = text
        self._elide_title()

    def set_message(self, text: str) -> None:
        self.data.message = text
        self._display_message = self._wrappable_text(text)
        self.message_label.setText(self._display_message)
        previous = self._card_height
        self._resize_to_content()
        if self._card_height != previous:
            self.resized.emit()

    def set_indeterminate(self, enabled: bool = True) -> None:
        if self.progress_bar is None:
            return
        if enabled:
            self.progress_bar.setRange(0, 0)
        else:
            self.progress_bar.setRange(0, 100)

    def set_progress(self, value: int, maximum: int = 100) -> None:
        if self.progress_bar is None:
            return
        self.progress_bar.setMaximum(max(1, int(maximum)))
        self.progress_bar.setValue(int(value))

    def _action_rows(self, actions, colors):
        """Agrupa las acciones en filas que quepan en la columna de texto.

        ``QHBoxLayout`` reparte el ancho disponible entre los botones y los
        encoge por debajo de su tamaño mínimo: con dos o tres etiquetas largas
        el texto se cortaba a media palabra («pi error co») sin puntos
        suspensivos ni tooltip (issue #136). Cada botón conserva el ancho que
        necesita y las acciones que no caben pasan a otra fila; la tarjeta
        crece el alto de las filas añadidas.
        """
        rows = []
        row = []
        row_width = 0
        for action in actions:
            button = self._create_action_button(action, colors)
            hint = button.sizeHint().width()
            width = min(hint, self.TEXT_WIDTH_HOVERED)
            if width < hint:
                self._elide_action(button, width)
            button.setFixedWidth(width)
            needed = width if not row else row_width + self.ACTION_SPACING + width
            if row and needed > self.TEXT_WIDTH_HOVERED:
                rows.append(row)
                row = [button]
                row_width = width
            else:
                row.append(button)
                row_width = needed
        if row:
            rows.append(row)
        return rows

    def _elide_action(self, button, width: int) -> None:
        """Abrevia una etiqueta más ancha que la columna, con tooltip completo."""
        full = button.text()
        metrics = QFontMetrics(button.font())
        available = max(1, width - 2 * self.ACTION_PADDING_H)
        elided = metrics.elidedText(
            full, Qt.TextElideMode.ElideRight, available
        )
        button.setText(elided)
        button.setToolTip(full)

    def _create_action_button(self, action, colors: Dict[str, str]) -> QPushButton:
        btn = QPushButton(action.text)
        btn.setFixedHeight(self.ACTION_HEIGHT)
        btn.setFont(self._ui_font(11, QFont.Weight.Medium))
        btn.setCursor(Qt.CursorShape.PointingHandCursor)

        if action.style == "primary":
            bg = colors["accent"]
            text = "#ffffff"
            hover_bg = self._darken_color(colors["accent"], 0.9)
        elif action.style == "danger":
            bg = "#ef4444"
            text = "#ffffff"
            hover_bg = "#dc2626"
        else:
            bg = "transparent"
            text = colors["accent"]
            hover_bg = f"{colors['accent']}20"

        border = "none" if action.style != "default" else f"1px solid {colors['border']}"
        btn.setStyleSheet(
            "QPushButton {"
            f" background-color: {bg}; color: {text};"
            f" border: {border}; border-radius: 4px;"
            " padding: 0 12px; font-size: 11px; font-weight: 500; }"
            f"QPushButton:hover {{ background-color: {hover_bg}; }}"
            "QPushButton:pressed { opacity: 0.8; }"
        )
        btn.clicked.connect(lambda: self._handle_action(action))
        return btn

    def _darken_color(self, hex_color: str, factor: float) -> str:
        value = str(hex_color or "").strip().lstrip("#")
        if len(value) == 3:
            value = "".join(ch * 2 for ch in value)
        elif len(value) > 6:
            value = value[:6]
        if len(value) != 6:
            return hex_color
        try:
            rgb = tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))
        except ValueError:
            return hex_color
        darkened = tuple(max(0, min(255, int(c * factor))) for c in rgb)
        return f"#{darkened[0]:02x}{darkened[1]:02x}{darkened[2]:02x}"

    def _handle_action(self, action) -> None:
        try:
            action.callback()
        except Exception as e:
            print(tr("notifications.action_error").format(error=e))
        # Pulsar una acción es una orden explícita, igual que la «x»: si no se
        # fuerza, el cierre espera a que el puntero salga de la tarjeta y el
        # aviso se queda en pantalla con el ratón encima (issue #136).
        self.close_notification(force=True)

    def _setup_shadow(self):
        shadow = QGraphicsDropShadowEffect(self.container)
        shadow.setBlurRadius(self.SHADOW_BLUR)
        shadow.setXOffset(0)
        shadow.setYOffset(self.SHADOW_Y_OFFSET)
        shadow.setColor(QColor(0, 0, 0, 48))
        self.container.setGraphicsEffect(shadow)

    def _setup_animations(self):
        self.anim_group = QParallelAnimationGroup(self)
        self.anim_pos = QPropertyAnimation(self, b"pos")
        self.anim_pos.setDuration(350)
        self.anim_pos.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.anim_opacity = QPropertyAnimation(self, b"windowOpacity")
        self.anim_opacity.setDuration(300)
        self.anim_opacity.setStartValue(0.0)
        self.anim_opacity.setEndValue(1.0)
        self.anim_opacity.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.anim_group.addAnimation(self.anim_pos)
        self.anim_group.addAnimation(self.anim_opacity)

        self.anim_out = QParallelAnimationGroup()
        self.anim_out_pos = QPropertyAnimation(self, b"pos")
        self.anim_out_pos.setDuration(250)
        self.anim_out_pos.setEasingCurve(QEasingCurve.Type.InCubic)
        self.anim_out_opacity = QPropertyAnimation(self, b"windowOpacity")
        self.anim_out_opacity.setDuration(200)
        self.anim_out_opacity.setStartValue(1.0)
        self.anim_out_opacity.setEndValue(0.0)
        self.anim_out.addAnimation(self.anim_out_pos)
        self.anim_out.addAnimation(self.anim_out_opacity)
        self.anim_out.finished.connect(self._on_close_complete)

    def enterEvent(self, event):
        self.is_hovered = True
        # Un temporizador ya armado seguía contando bajo el puntero: disparaba
        # a mitad del hover y se reprogramaba cada 500 ms, así que al salir
        # quedaba ese grace en vez de la duración configurada. El cierre debe
        # esperar a que el ratón salga (``_arm_auto_close``).
        if self._close_timer is not None:
            self._close_timer.stop()
        self._animate_container_to(self._hovered_geometry())
        shadow = self.container.graphicsEffect()
        if shadow:
            shadow.setBlurRadius(self.SHADOW_BLUR_HOVER)
            shadow.setYOffset(self.SHADOW_Y_OFFSET_HOVER)
            shadow.setColor(QColor(0, 0, 0, 60))
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.is_hovered = False
        # Al contraer mientras el puntero estaba encima no se programó el
        # cierre; al salir de la tarjeta vuelve a contar la duración.
        if self._close_timer is not None and not self._close_timer.isActive():
            self._arm_auto_close()
        self._animate_container_to(self._card_geometry())
        shadow = self.container.graphicsEffect()
        if shadow:
            shadow.setBlurRadius(self.SHADOW_BLUR)
            shadow.setYOffset(self.SHADOW_Y_OFFSET)
            shadow.setColor(QColor(0, 0, 0, 48))
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if self.data.on_click:
                try:
                    self.data.on_click()
                except Exception as e:
                    print(tr("notifications.click_error").format(error=e))
            self.clicked.emit()
        super().mousePressEvent(event)

    def show_notification(self, target_pos: QPoint):
        screen = QApplication.primaryScreen().geometry()
        start_x = screen.width()
        self.anim_pos.setStartValue(QPoint(start_x + 50, target_pos.y()))
        self.anim_pos.setEndValue(target_pos)
        self.move(start_x + 50, target_pos.y())
        self.setWindowOpacity(0.0)
        self.show()
        self.anim_group.start()
        self._arm_auto_close()

    def _arm_auto_close(self) -> None:
        """Programa el cierre automático si el aviso tiene duración.

        Los avisos persistentes (``duration`` 0), los que están bajo el puntero
        y los expandidos no se programan: el cierre espera a que el usuario
        aparte el ratón o contraiga el mensaje.
        """
        if self._close_timer is None:
            return
        if (
            self._closing
            or self.data.duration <= 0
            or self.is_hovered
            or self._expanded
        ):
            return
        self._close_timer.start(int(self.data.duration))

    def close_notification(self, force: bool = False):
        """Cierra la tarjeta; ``force`` la cierra aunque el ratón esté encima.

        El cierre automático espera a que el puntero salga, pero la «x» es una
        orden explícita: antes no cerraba hasta mover el ratón (issue #132).
        """
        if getattr(self, "_closing", False):
            return
        if self._close_timer is not None:
            self._close_timer.stop()
        if self.is_hovered and not force:
            if self._close_timer is not None:
                self._close_timer.start(500)
            return
        self._closing = True
        current_pos = self.pos()
        self.anim_out_pos.setStartValue(current_pos)
        self.anim_out_pos.setEndValue(QPoint(current_pos.x() + 100, current_pos.y()))
        self.anim_out.start()

    def _on_close_complete(self):
        self.closed.emit()
        self.close()
        self.deleteLater()
