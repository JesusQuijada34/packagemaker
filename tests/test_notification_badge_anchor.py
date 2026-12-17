# -*- coding: utf-8 -*-
"""R-5c2a7f14: el distintivo de tipo se ancla a la esquina del icono.

``QLabel`` escala el icono conservando la proporción, así que un icono no
cuadrado no llena su etiqueta. El distintivo se colocaba en la esquina de la
etiqueta: con un icono vertical (o una captura ancha) quedaba flotando lejos
del icono, que es justo lo que describe el issue #136.
"""

import pytest

from lib.notification_types import NotificationData


@pytest.fixture
def app():
    QtWidgets = pytest.importorskip("PyQt6.QtWidgets")
    application = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    yield application
    application.processEvents()


@pytest.fixture
def icons(tmp_path):
    QtGui = pytest.importorskip("PyQt6.QtGui")

    def _make(name, width, height):
        pixmap = QtGui.QPixmap(width, height)
        pixmap.fill(QtGui.QColor("#3355ff"))
        path = tmp_path / f"{name}.png"
        assert pixmap.save(str(path))
        return str(path)

    return {
        "square": _make("square", 64, 64),
        "wide": _make("wide", 120, 40),
        "tall": _make("tall", 40, 120),
    }


def _painted_icon_rect(widget):
    """Rectángulo del icono dentro de su etiqueta, sin usar la corrección."""
    from PyQt6.QtCore import QRect

    pixmap = widget.icon_label.pixmap()
    label = widget.icon_label
    return QRect(
        (label.width() - pixmap.width()) // 2,
        label.height() - pixmap.height(),
        pixmap.width(),
        pixmap.height(),
    )


def _widget(icon_path, notification_type="error"):
    from lib.notification_card import NotificationWidget

    widget = NotificationWidget(
        NotificationData(
            title="Aviso",
            message="Mensaje",
            notification_type=notification_type,
            icon_path=icon_path,
        )
    )
    widget.show()
    return widget


class TestBadgeAnchor:
    def test_square_icon_keeps_the_badge_in_its_corner(self, app, icons):
        from lib.notification_card import NotificationWidget

        widget = _widget(icons["square"])
        try:
            app.processEvents()
            icon_rect = _painted_icon_rect(widget)
            badge = widget.type_badge.geometry()
            assert badge.right() == icon_rect.right()
            assert badge.bottom() == icon_rect.bottom()
            assert badge.width() == NotificationWidget.BADGE_SIZE
        finally:
            widget.deleteLater()

    @pytest.mark.parametrize("shape", ["wide", "tall"])
    def test_badge_stays_on_the_painted_icon(self, app, icons, shape):
        widget = _widget(icons[shape])
        try:
            app.processEvents()
            icon_rect = _painted_icon_rect(widget)
            badge = widget.type_badge.geometry()
            assert icon_rect.intersects(badge)
            assert widget.icon_label.rect().contains(badge)
            assert badge.right() <= icon_rect.right()
        finally:
            widget.deleteLater()

    def test_badge_never_leaves_the_header(self, app, icons):
        for shape in icons:
            widget = _widget(icons[shape])
            try:
                app.processEvents()
                badge = widget.type_badge.geometry()
                assert widget.icon_label.rect().contains(badge), shape
            finally:
                widget.deleteLater()
