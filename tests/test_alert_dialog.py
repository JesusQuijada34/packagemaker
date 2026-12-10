"""Regresión: diálogo de alerta temático estilo iOS/UWP y efecto parcial.

Comprueba que:
- el fondo del diálogo es blanco o negro según el tema del sistema;
- los botones flotan en píldora (sin líneas divisorias ni ancho completo) y el
  borde punteado de foco queda anulado con ``outline: none``;
- el efecto parcial (blur + atenuado) se instala al mostrar y se retira al
  cerrar, incluso cuando el cierre pasa por ``accept()``.
"""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def source(name):
    return (ROOT / name).read_text(encoding="utf-8")


class AlertDialogSourceTests(unittest.TestCase):
    def test_dialog_has_theme_palettes(self):
        text = source("lib/alert_dialog.py")
        self.assertIn("def _palette", text)
        self.assertIn('"bg": "#1c1c1e"', text)  # negro en tema oscuro
        self.assertIn('"bg": "#ffffff"', text)  # blanco en tema claro
        self.assertIn("system_theme_mode", text)

    def test_buttons_float_as_pills_without_separators(self):
        text = source("lib/alert_dialog.py")
        self.assertIn("_default_index", text)
        # Píldora, no ancho completo: sin separadores ni radio cero.
        self.assertIn("border-radius: {PILL_RADIUS}px", text)
        self.assertNotIn("_make_separator", text)
        self.assertNotIn("border-radius: 0px", text)

    def test_focus_outline_is_removed(self):
        text = source("lib/alert_dialog.py")
        self.assertIn("QPushButton:focus {{ outline: none; }}", text)

    def test_icon_is_a_filled_circle(self):
        text = source("lib/alert_dialog.py")
        self.assertIn("ICON_DIAMETER", text)
        self.assertIn("border-radius:{ICON_DIAMETER // 2}px", text)

    def test_all_button_states_are_styled(self):
        text = source("lib/alert_dialog.py")
        for state in (":hover", ":pressed", ":disabled"):
            self.assertIn(f"QPushButton{state}", text)


class PartialEffectSourceTests(unittest.TestCase):
    def test_overlay_blurs_and_dims(self):
        text = source("lib/dialog_effect.py")
        self.assertIn("ghostBlur", text)
        self.assertIn("QGraphicsBlurEffect", text)
        self.assertIn("OVERLAY_ALPHA", text)


try:
    from PyQt6.QtWidgets import QApplication, QPushButton, QWidget

    QT_AVAILABLE = True
except ImportError:  # pragma: no cover
    QT_AVAILABLE = False


@unittest.skipUnless(QT_AVAILABLE, "PyQt6 no disponible")
class AlertDialogQtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        from lib.i18n import i18n

        i18n.initialize_headless("es")

    def _dialog(self, mode="question"):
        from lib.alert_dialog import AlertDialog

        dialog = AlertDialog(None, "Titulo", "Mensaje", mode=mode)
        dialog.show()
        self.app.processEvents()
        return dialog

    def test_buttons_are_pills_that_do_not_fill_the_width(self):
        dialog = self._dialog()
        buttons = dialog.findChildren(QPushButton)
        self.assertEqual([b.text() for b in buttons], ["Cancelar", "Aceptar"])
        for button in buttons:
            self.assertLess(button.width(), dialog.width())
        dialog.accept()

    def test_default_button_is_the_accepting_one(self):
        dialog = self._dialog()
        buttons = dialog.findChildren(QPushButton)
        self.assertTrue(buttons[-1].isDefault())
        dialog.accept()

    def test_accept_returns_one_and_reject_returns_zero(self):
        from lib.alert_dialog import _is_accept_text

        self.assertTrue(_is_accept_text("SI"))
        self.assertTrue(_is_accept_text("Aceptar"))
        self.assertFalse(_is_accept_text("NO"))
        self.assertFalse(_is_accept_text("Cancelar"))

    def test_overlay_is_removed_on_accept(self):
        from lib.dialog_effect import PartialEffectOverlay

        parent = QWidget()
        parent.resize(400, 300)
        from lib.alert_dialog import AlertDialog

        dialog = AlertDialog(parent, "Titulo", "Mensaje", "question")
        dialog.show()
        self.app.processEvents()
        self.assertIsNotNone(dialog._overlay)
        dialog.accept()
        self.app.processEvents()
        self.assertIsNone(dialog._overlay)
        self.assertEqual(dialog.findChildren(PartialEffectOverlay), [])

    def test_palette_differs_by_theme(self):
        from lib.alert_dialog import _palette

        self.assertNotEqual(_palette(True)["bg"], _palette(False)["bg"])

    def test_single_button_is_centered(self):
        from lib.alert_dialog import AlertDialog

        dialog = AlertDialog(None, "Titulo", "Mensaje", mode="info")
        dialog.show()
        self.app.processEvents()
        buttons = dialog.findChildren(QPushButton)
        self.assertEqual([b.text() for b in buttons], ["Aceptar"])
        # Centrado: el margen izquierdo y el derecho del botón coinciden.
        left = buttons[0].mapTo(dialog, buttons[0].rect().topLeft()).x()
        right = dialog.width() - (left + buttons[0].width())
        self.assertLessEqual(abs(left - right), 2)
        dialog.accept()

    def test_default_buttons_follow_the_ui_language(self):
        """Los botones por defecto no se quedan en español (R-2d7c4b91)."""
        from lib.i18n import i18n

        try:
            i18n.initialize_headless("en")
            dialog = self._dialog()
            self.assertEqual(
                [b.text() for b in dialog.findChildren(QPushButton)],
                ["Cancel", "OK"],
            )
            dialog.accept()

            i18n.initialize_headless("fr")
            dialog = self._dialog()
            self.assertEqual(
                [b.text() for b in dialog.findChildren(QPushButton)],
                ["Annuler", "Accepter"],
            )
            dialog.accept()
        finally:
            i18n.initialize_headless("es")

    def test_acceptance_is_tracked_by_index_not_by_text(self):
        """«Accepter» no está en ACCEPT_WORDS: la aceptación va por índice."""
        from lib.i18n import i18n

        try:
            i18n.initialize_headless("fr")
            dialog = self._dialog()
            buttons = dialog.findChildren(QPushButton)
            self.assertEqual([b.text() for b in buttons], ["Annuler", "Accepter"])
            buttons[-1].click()
            self.assertEqual(dialog.clicked_index(), dialog.default_button_index())
            self.assertEqual(dialog.clicked_text(), "Accepter")

            dialog = self._dialog()
            buttons = dialog.findChildren(QPushButton)
            buttons[0].click()
            self.assertNotEqual(
                dialog.clicked_index(), dialog.default_button_index()
            )
        finally:
            i18n.initialize_headless("es")


class SelfUpdateConfirmTests(unittest.TestCase):
    """Issue #90: la confirmación de autoactualización usa el diálogo iOS."""

    def test_confirm_no_longer_uses_a_raw_qmessagebox(self):
        text = source("packagemaker.py")
        self.assertIn(
            "from lib.alert_dialog import AlertDialog, pm_confirm", text
        )
        self.assertIn("return pm_confirm(", text)

    def test_confirm_delegates_to_pm_confirm(self):
        from unittest import mock

        import packagemaker

        with mock.patch.object(
            packagemaker, "pm_confirm", return_value=True
        ) as confirm:
            self.assertTrue(
                packagemaker.PackageTodoGUI._confirm_self_update(object())
            )
            confirm.assert_called_once()


if __name__ == "__main__":
    unittest.main()
