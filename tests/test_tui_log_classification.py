# -*- coding: utf-8 -*-
"""Color del log en vivo de la TUI (auditoría interna, ciclo 220).

El runner buscaba ``"X"`` u ``"OK"`` como subcadena, así que ``XML`` salía en
rojo, ``BROKEN`` en verde y ``build failed`` sin resaltar. La clasificación va
ahora por etiquetas ``[TIPO]`` y por palabras completas, con prioridad
error > aviso > información.
"""

import sys
import unittest

from lib import tui


class ClassifyLogLineTests(unittest.TestCase):
    def test_plain_text_is_not_classified(self):
        self.assertEqual(tui._classify_log_line("Compilando XML de recursos"), "")
        self.assertEqual(tui._classify_log_line("Token refresh"), "")
        self.assertEqual(tui._classify_log_line(""), "")

    def test_broken_is_not_a_success(self):
        self.assertEqual(tui._classify_log_line("BROKEN enlace"), "")

    def test_lowercase_failure_is_an_error(self):
        self.assertEqual(tui._classify_log_line("build failed"), "error")
        self.assertEqual(tui._classify_log_line("fatal error: sin red"), "error")
        self.assertEqual(tui._classify_log_line("Traceback (most recent call last):"), "error")

    def test_bracket_tags(self):
        self.assertEqual(tui._classify_log_line("[ERROR] pip falló"), "error")
        self.assertEqual(tui._classify_log_line("[WARN] sin conexión"), "warning")
        self.assertEqual(tui._classify_log_line("[OK] paquete creado"), "info")
        self.assertEqual(tui._classify_log_line("[INFO] compilando"), "info")

    def test_words_are_matched_whole(self):
        self.assertEqual(tui._classify_log_line("warning: unused import"), "warning")
        self.assertEqual(tui._classify_log_line("2 errors found"), "error")
        self.assertEqual(tui._classify_log_line("OK"), "info")
        self.assertEqual(tui._classify_log_line("success"), "info")
        self.assertEqual(tui._classify_log_line("compiled done"), "info")
        # Subcadenas que no son la palabra: ni rojo ni verde.
        self.assertEqual(tui._classify_log_line("okapi"), "")
        self.assertEqual(tui._classify_log_line("tokenizer"), "")
        self.assertEqual(tui._classify_log_line("warnings_are_off"), "")

    def test_error_wins_over_warning_and_info(self):
        self.assertEqual(tui._classify_log_line("[OK] pero failed al final"), "error")
        self.assertEqual(tui._classify_log_line("warning: error de enlace"), "error")


class RunLiveColourTests(unittest.TestCase):
    def test_run_live_paints_each_line_by_its_kind(self):
        painted = []

        def fake_colour(name):
            def paint(text):
                painted.append((name, text))
                return f"<{name}>{text}</{name}>"

            return paint

        original = (tui.red, tui.yellow, tui.green)
        tui.red, tui.yellow, tui.green = (
            fake_colour("red"),
            fake_colour("yellow"),
            fake_colour("green"),
        )
        try:
            code = tui._run_live(
                [
                    sys.executable,
                    "-c",
                    "print('Compilando XML'); print('[ERROR] fallo'); "
                    "print('warning: lento'); print('[OK] listo')",
                ]
            )
        finally:
            tui.red, tui.yellow, tui.green = original

        self.assertEqual(code, 0)
        self.assertEqual(
            painted,
            [
                ("red", "[ERROR] fallo"),
                ("yellow", "warning: lento"),
                ("green", "[OK] listo"),
            ],
        )


if __name__ == "__main__":
    unittest.main()
