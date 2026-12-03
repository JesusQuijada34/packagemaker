# -*- coding: utf-8 -*-
"""Tarjeta flotante de notificaciones (issue #59).

La tarjeta es blanca y translúcida sobre un desenfoque de fondo en Windows.
El mensaje se limita a tres líneas y un botón en el borde derecho lo expande;
la «x» para cerrar queda encima. La altura se calcula con el texto real para
que nada quede recortado ni empuje los botones fuera de la tarjeta.
"""

from __future__ import annotations

import os
import sys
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
        pyqtSignal,
    )
    from PyQt6.QtGui import QColor, QFont, QFontMetrics, QPixmap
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
            AlignLeft = 0

        class CursorShape:
            PointingHandCursor = 0

        class MouseButton:
            LeftButton = 0

        class TextFlag:
            TextWordWrap = 0

    class QEasingCurve:
        class Type:
            OutCubic = 0
            InCubic = 0

    def pyqtSignal(*args, **kwargs):
        return None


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

    ICONS = {
        "info": "ℹ️",
        "warning": "⚠️",
        "error": "❌",
        "success": "✅",
    }

    CARD_WIDTH = 340
    CARD_HEIGHT = 100  # altura mínima; el contenido puede hacerla crecer
    SHADOW_BLUR = 24
    SHADOW_Y_OFFSET = 5
    SHADOW_BLUR_HOVER = 30
    SHADOW_Y_OFFSET_HOVER = 7
    CARD_INSET = max(SHADOW_BLUR_HOVER, SHADOW_BLUR_HOVER - SHADOW_Y_OFFSET_HOVER)
    WINDOW_WIDTH = CARD_WIDTH + 2 * CARD_INSET
    WINDOW_HEIGHT = CARD_HEIGHT + 2 * CARD_INSET + SHADOW_Y_OFFSET_HOVER

    CARD_MARGIN_H = 14
    CARD_MARGIN_V = 12
    CONTENT_SPACING = 10
    ACCENT_BAR_WIDTH = 4
    ACCENT_BAR_HEIGHT = 28
    ICON_SIZE = 32
    CONTROL_SIZE = 20
    MAX_LINES = 3
    TEXT_WIDTH = (
        CARD_WIDTH
        - 2 * CARD_MARGIN_H
        - ACCENT_BAR_WIDTH
        - ICON_SIZE
        - CONTROL_SIZE
        - 3 * CONTENT_SPACING
    )

    def __init__(self, data: NotificationData, parent=None):
        super().__init__(parent)
        self.data = data
        self.is_hovered = False
        self._opacity = 1.0
        self._expanded = False
        self._card_height = self.CARD_HEIGHT
        self._message_full_height = 0
        self._collapsed_height = 0

        self._setup_window()
        self._setup_ui()
        self._resize_to_content()
        self._setup_animations()
        self._setup_shadow()

    def _card_geometry(self):
        return QRect(
            self.CARD_INSET, self.CARD_INSET, self.CARD_WIDTH, self._card_height
        )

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
        self._enable_backdrop_blur()

    def _enable_backdrop_blur(self) -> bool:
        """Desenfoque de fondo de Windows bajo la capa blanca."""
        if sys.platform != "win32":
            return False
        try:
            import ctypes

            class _AccentPolicy(ctypes.Structure):
                _fields_ = [
                    ("AccentState", ctypes.c_int),
                    ("AccentFlags", ctypes.c_int),
                    ("GradientColor", ctypes.c_int),
                    ("AnimationId", ctypes.c_int),
                ]

            class _WindowCompositionAttributeData(ctypes.Structure):
                _fields_ = [
                    ("Attribute", ctypes.c_int),
                    ("Data", ctypes.POINTER(ctypes.c_int)),
                    ("SizeOfData", ctypes.c_size_t),
                ]

            accent = _AccentPolicy(3, 2, 0x01000000, 0)
            data = _WindowCompositionAttributeData(
                19,
                ctypes.cast(ctypes.pointer(accent), ctypes.POINTER(ctypes.c_int)),
                ctypes.sizeof(accent),
            )
            ctypes.windll.user32.SetWindowCompositionAttribute(
                int(self.winId()), ctypes.byref(data)
            )
            return True
        except Exception:
            return False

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

    def _setup_ui(self):
        colors = self.COLORS.get(self.data.notification_type, self.COLORS["info"])
        self.progress_bar = None

        self.container = QFrame(self)
        self.container.setGeometry(self._card_geometry())
        self.container.setObjectName("notificationContainer")
        self.container.setStyleSheet(
            "#notificationContainer {"
            " background-color: rgba(255, 255, 255, 0.88);"
            " border: 1px solid rgba(0, 0, 0, 0.08);"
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
        if self.data.icon_path and os.path.exists(self.data.icon_path):
            pixmap = QPixmap(self.data.icon_path).scaled(
                self.ICON_SIZE,
                self.ICON_SIZE,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            icon_label.setPixmap(pixmap)
        else:
            icon_label.setText(self.ICONS.get(self.data.notification_type, "ℹ️"))
            icon_label.setStyleSheet(
                f"font-size: 24px; color: {colors['icon']}; background: transparent;"
            )
        icon_label.setFixedSize(self.ICON_SIZE, self.ICON_SIZE)
        layout.addWidget(icon_label, alignment=Qt.AlignmentFlag.AlignTop)

        content_layout = QVBoxLayout()
        content_layout.setSpacing(6)
        content_layout.setContentsMargins(0, 0, 0, 0)

        title_label = QLabel(self.data.title)
        title_label.setFont(self._ui_font(14, QFont.Weight.DemiBold))
        title_label.setStyleSheet(
            f"color: {colors['text']}; background: transparent;"
            " padding: 0; margin: 0;"
        )
        title_label.setWordWrap(False)
        content_layout.addWidget(title_label)
        self.title_label = title_label

        msg_label = QLabel(self.data.message)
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
            actions_layout = QHBoxLayout()
            actions_layout.setSpacing(8)
            for action in self.data.actions:
                actions_layout.addWidget(
                    self._create_action_button(action, colors)
                )
            actions_layout.addStretch()
            content_layout.addLayout(actions_layout)

        layout.addLayout(content_layout, stretch=1)

        controls = QWidget()
        controls.setFixedWidth(self.CONTROL_SIZE)
        controls_layout = QVBoxLayout(controls)
        controls_layout.setSpacing(2)
        controls_layout.setContentsMargins(0, 0, 0, 0)
        self.close_btn = None
        if self.data.show_close_button:
            self.close_btn = self._control_button("✕", colors)
            self.close_btn.clicked.connect(self.close_notification)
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

    def _measure_message(self):
        metrics = QFontMetrics(self.message_label.font())
        rect = metrics.boundingRect(
            QRect(0, 0, self.TEXT_WIDTH, 10000),
            int(Qt.TextFlag.TextWordWrap),
            self.data.message or "",
        )
        line = max(1, metrics.lineSpacing())
        full = max(metrics.height(), rect.height())
        collapsed = min(full, line * self.MAX_LINES)
        return int(full), int(collapsed)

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
        self.message_label.setFixedHeight(message_height)

        title_height = self.title_label.fontMetrics().height()
        actions_height = 6 + 24 if self.data.actions else 0
        progress_height = 6 + 4 if self.data.show_progress else 0
        content_height = (
            title_height + 6 + message_height + actions_height + progress_height
        )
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
        self.setFixedSize(
            self.WINDOW_WIDTH,
            self._card_height + 2 * self.CARD_INSET + self.SHADOW_Y_OFFSET_HOVER,
        )
        self.container.setGeometry(self._card_geometry())

    def _toggle_expanded(self) -> None:
        if self.expand_btn.isHidden():
            return
        self._expanded = not self._expanded
        self.expand_btn.setText("⌃" if self._expanded else "⌄")
        self.expand_btn.setToolTip(
            tr("notifications.collapse")
            if self._expanded
            else tr("notifications.expand")
        )
        self._resize_to_content()
        self.resized.emit()

    def set_title(self, text: str) -> None:
        self.data.title = text
        self.title_label.setText(text)

    def set_message(self, text: str) -> None:
        self.data.message = text
        self.message_label.setText(text)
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

    def _create_action_button(self, action, colors: Dict[str, str]) -> QPushButton:
        btn = QPushButton(action.text)
        btn.setFixedHeight(24)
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
        self.close_notification()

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
        self._scale_animation = QPropertyAnimation(self.container, b"geometry")
        self._scale_animation.setDuration(150)
        self._scale_animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        current_geo = self.container.geometry()
        self._scale_animation.setStartValue(current_geo)
        self._scale_animation.setEndValue(current_geo.adjusted(2, 2, -2, -2))
        self._scale_animation.start()
        shadow = self.container.graphicsEffect()
        if shadow:
            shadow.setBlurRadius(self.SHADOW_BLUR_HOVER)
            shadow.setYOffset(self.SHADOW_Y_OFFSET_HOVER)
            shadow.setColor(QColor(0, 0, 0, 60))
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.is_hovered = False
        if getattr(self, "_scale_animation", None):
            self._scale_animation.stop()
        self._restore_animation = QPropertyAnimation(self.container, b"geometry")
        self._restore_animation.setDuration(150)
        self._restore_animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._restore_animation.setStartValue(self.container.geometry())
        self._restore_animation.setEndValue(self._card_geometry())
        self._restore_animation.start()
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
        if self.data.duration > 0 and not self.is_hovered:
            QTimer.singleShot(self.data.duration, self.close_notification)
        self._check_hover_timer = QTimer(self)
        self._check_hover_timer.timeout.connect(self._check_hover)
        self._check_hover_timer.start(100)

    def _check_hover(self):
        return None

    def close_notification(self):
        if hasattr(self, "_check_hover_timer"):
            self._check_hover_timer.stop()
        if self.is_hovered:
            QTimer.singleShot(500, self.close_notification)
            return
        current_pos = self.pos()
        self.anim_out_pos.setStartValue(current_pos)
        self.anim_out_pos.setEndValue(QPoint(current_pos.x() + 100, current_pos.y()))
        self.anim_out.start()

    def _on_close_complete(self):
        self.closed.emit()
        self.close()
        self.deleteLater()
