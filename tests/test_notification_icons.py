# -*- coding: utf-8 -*-
"""Issue #90: iconos SVG y distintivo de tipo en las notificaciones."""

from pathlib import Path

import pytest

from lib.notification_types import NotificationData

REPO_ROOT = Path(__file__).resolve().parent.parent

TYPES = ("info", "warning", "error", "success", "question")


@pytest.fixture
def app():
    QtWidgets = pytest.importorskip("PyQt6.QtWidgets")
    application = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    yield application
    application.processEvents()


def _widget(**kwargs):
    from lib.notification_card import NotificationWidget

    data = NotificationData(title="Aviso", message="Mensaje", **kwargs)
    return NotificationWidget(data)


class TestTypeSvg:
    def test_every_type_renders_a_coloured_svg(self, app):
        from lib.app_icons import notification_type_svg, svg_to_pixmap

        for kind in TYPES:
            svg = notification_type_svg(kind, "#0078d4")
            assert svg.startswith("<svg")
            assert "#0078d4" in svg
            pixmap = svg_to_pixmap(svg, 16)
            assert not pixmap.isNull()

    def test_unknown_type_falls_back_to_info(self, app):
        from lib.app_icons import notification_type_svg

        assert notification_type_svg("desconocido", "#123456") == (
            notification_type_svg("info", "#123456")
        )


class TestCardIcon:
    def test_default_card_uses_the_app_icon_with_a_type_badge(self, app):
        widget = _widget(notification_type="warning")
        try:
            assert widget.icon_label.pixmap() is not None
            assert not widget.icon_label.pixmap().isNull()
            assert widget.icon_label.text() == ""
            assert widget.type_badge is not None
            assert widget.type_badge.pixmap() is not None
            assert not widget.type_badge.pixmap().isNull()
        finally:
            widget.deleteLater()

    def test_card_falls_back_to_the_type_svg_without_an_app_icon(
        self, app, monkeypatch
    ):
        from lib.notification_card import NotificationWidget

        monkeypatch.setattr(
            NotificationWidget, "_default_app_icon_path", staticmethod(lambda: "")
        )
        widget = _widget(notification_type="error")
        try:
            assert not widget.icon_label.pixmap().isNull()
            assert widget.type_badge is None
        finally:
            widget.deleteLater()

    def test_explicit_icon_path_wins_over_the_default_app_icon(self, app, tmp_path):
        icon = tmp_path / "custom.png"
        icon.write_bytes((REPO_ROOT / "app" / "app-icon.png").read_bytes())
        widget = _widget(icon_path=str(icon))
        try:
            assert not widget.icon_label.pixmap().isNull()
            assert widget.type_badge is not None
        finally:
            widget.deleteLater()

    def test_badge_stays_inside_the_icon(self, app):
        from lib.notification_card import NotificationWidget

        widget = _widget(notification_type="success")
        try:
            badge = widget.type_badge
            assert badge is not None
            assert badge.geometry().right() <= NotificationWidget.ICON_SIZE - 1
            assert badge.geometry().bottom() <= NotificationWidget.ICON_SIZE - 1
        finally:
            widget.deleteLater()

    def test_badge_starts_fully_opaque(self, app):
        widget = _widget(notification_type="warning")
        try:
            assert widget.type_badge.opacity() == 1.0
        finally:
            widget.deleteLater()

    def test_badge_is_painted_at_the_icon_corner(self, app):
        """El distintivo no puede quedar lejos del icono (issue #136).

        Un ``QGraphicsOpacityEffect`` anidado dentro de la sombra del
        contenedor desplazaba el distintivo hasta el texto.
        """
        from PyQt6.QtCore import QPoint, QRect
        from PyQt6.QtGui import QImage

        widget = _widget(notification_type="error")
        try:
            widget.show()
            app.processEvents()
            badge = widget.type_badge
            origin = badge.mapTo(widget, QPoint(0, 0))
            expected = widget.icon_label.mapTo(widget, QPoint(0, 0)) + QPoint(
                widget.ICON_SIZE - widget.BADGE_SIZE,
                widget.ICON_SIZE - widget.BADGE_SIZE,
            )
            assert origin == expected
            image = QImage(widget.size(), QImage.Format.Format_ARGB32)
            image.fill(0)
            widget.render(image)
            corner = QRect(
                origin.x() + badge.width() // 2,
                origin.y() + badge.height() // 2,
                1,
                1,
            )
            assert image.pixelColor(corner.center()).alpha() > 0
        finally:
            widget.close()
            widget.deleteLater()

    def test_card_no_longer_uses_emoji_text(self, app):
        from lib.notification_card import NotificationWidget

        assert not hasattr(NotificationWidget, "ICONS")
        widget = _widget()
        try:
            assert widget.icon_label.text() == ""
        finally:
            widget.deleteLater()


class TestBadgeBlink:
    def test_warning_and_error_blink_a_finite_number_of_times(self, app):
        from lib.notification_card import NotificationWidget

        for kind in ("warning", "error"):
            widget = _widget(notification_type=kind)
            try:
                animation = widget._badge_animation
                assert animation is not None
                assert animation.loopCount() == NotificationWidget.BADGE_BLINK_LOOPS
                assert animation.duration() > 0
                started = widget.blink_badge()
                assert started is animation
            finally:
                widget.deleteLater()

    def test_info_and_success_do_not_blink(self, app):
        for kind in ("info", "success"):
            widget = _widget(notification_type=kind)
            try:
                assert widget._badge_animation is None
                assert widget.blink_badge() is None
            finally:
                widget.deleteLater()
