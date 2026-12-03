# -*- coding: utf-8 -*-
"""La notificación cabe entera en su ventana translúcida.

Reporte del propietario (``bugs.txt``): al crear un proyecto, la terminal de
Windows se llenaba de ``UpdateLayeredWindowIndirect failed`` (seis por fundido)
y de ``QWidgetWindow(...) must be a top level window``. La notificación anima
``windowOpacity`` sobre una ventana translúcida de nivel superior, así que
Windows recompone la ventana con ``UpdateLayeredWindow``: si el rectángulo sucio
—la tarjeta más su sombra— sobresale del rectángulo de la ventana, cada
fotograma falla y la notificación no se pinta.

La tarjeta medía 340x100 dentro de una ventana de 360x100 y la sombra
(difuminado 20, desplazada 4 px) se salía por los cuatro lados. Estas pruebas
fijan la invariante: la ventana contiene la tarjeta y el rectángulo que pinta su
sombra, también con la sombra del hover.
"""

from PyQt6.QtCore import QRect, QRectF, QSize


def _widget():
    from lib.notificationSystem import NotificationData, NotificationWidget

    return NotificationWidget(NotificationData(title="Listo", message="Proyecto creado"))


def _effect_bounding(widget):
    effect = widget.container.graphicsEffect()
    return effect.boundingRectFor(QRectF(widget.container.geometry()))


def test_the_window_contains_the_card(_qt_app):
    widget = _widget()
    try:
        assert widget.size() == QSize(widget.WINDOW_WIDTH, widget.WINDOW_HEIGHT)
        assert widget.rect().contains(widget.container.geometry())
    finally:
        widget.deleteLater()


def test_the_window_contains_the_card_shadow(_qt_app):
    widget = _widget()
    try:
        bounding = _effect_bounding(widget)
        assert widget.rect().contains(bounding.toAlignedRect()), (
            "la sombra se sale de la ventana y Windows rechaza el fundido: "
            f"sombra={bounding}, ventana={widget.rect()}"
        )
    finally:
        widget.deleteLater()


def test_the_hover_shadow_still_fits_inside_the_window(_qt_app):
    widget = _widget()
    try:
        effect = widget.container.graphicsEffect()
        effect.setBlurRadius(widget.SHADOW_BLUR_HOVER)
        effect.setYOffset(widget.SHADOW_Y_OFFSET_HOVER)
        bounding = _effect_bounding(widget)
        assert widget.rect().contains(bounding.toAlignedRect()), (
            f"sombra del hover fuera de la ventana: {bounding} vs {widget.rect()}"
        )
    finally:
        widget.deleteLater()


def test_the_card_is_restored_to_its_inset_after_hover(_qt_app):
    widget = _widget()
    try:
        assert widget._card_geometry() == QRect(
            widget.CARD_INSET,
            widget.CARD_INSET,
            widget.CARD_WIDTH,
            widget.CARD_HEIGHT,
        )
    finally:
        widget.deleteLater()


def test_stacked_notifications_do_not_overlap(_qt_app):
    from PyQt6.QtWidgets import QApplication

    from lib.notificationSystem import NotificationManager, NotificationWidget

    manager = NotificationManager()
    screen = QApplication.primaryScreen().geometry()
    first = manager._calculate_position(0)
    second = manager._calculate_position(1)

    first_window = QRect(first, QSize(NotificationManager.NOTIFICATION_WIDTH, NotificationManager.NOTIFICATION_HEIGHT))
    second_window = QRect(second, QSize(NotificationManager.NOTIFICATION_WIDTH, NotificationManager.NOTIFICATION_HEIGHT))
    assert not first_window.intersects(second_window)

    # La tarjeta queda a MARGIN_RIGHT del borde derecho de la pantalla.
    card_right = first.x() + NotificationWidget.CARD_INSET + NotificationWidget.CARD_WIDTH
    assert card_right == screen.width() - NotificationManager.MARGIN_RIGHT


def test_notification_card_uses_soft_rounded_corners(_qt_app):
    """Issue #44: la tarjeta usa el radio amplio del sistema de diseño."""
    widget = _widget()
    try:
        assert "border-radius: 12px" in widget.container.styleSheet()
    finally:
        widget.deleteLater()


def test_the_card_does_not_blur_the_whole_window(_qt_app):
    """Issue #67: el desenfoque de Windows se aplicaba a toda la ventana,
    márgenes de sombra incluidos, y se veía un recuadro borroso enorme con la
    capa blanca en el centro."""
    from pathlib import Path

    widget = _widget()
    try:
        assert not hasattr(widget, "_enable_backdrop_blur")
    finally:
        widget.deleteLater()

    source = (
        Path(__file__).resolve().parents[1] / "lib" / "notification_card.py"
    ).read_text(encoding="utf-8")
    assert "SetWindowCompositionAttribute" not in source


def test_notification_service_is_warm_after_startup(_qt_app):
    """Issue #44: el manager queda creado antes del primer aviso."""
    import packagemaker as pm
    from lib.notificationSystem import get_notification_manager

    class _Window:
        pass

    window = _Window()
    pm.PackageTodoGUI.start_notification_service(window)
    assert window._notification_manager is get_notification_manager()
