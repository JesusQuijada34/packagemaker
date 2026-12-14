# -*- coding: utf-8 -*-
"""Acerca de y Ayuda deben enlazar al repositorio real (R-7d2c5a91).

La TUI imprimía ``https://github.com/Influent-PackageMaker``, una organización
que no existe (404), y el cuerpo de la ayuda repetía el mismo enlace en los
catorce catálogos. El repositorio real es ``JesusQuijada34/packagemaker``.
"""

import contextlib
import io
import unittest
from unittest.mock import patch

from lib import tui

_REAL_URL = "https://github.com/JesusQuijada34/packagemaker"
_DEAD_URL = "https://github.com/Influent-PackageMaker"


class TuiAboutLinkTests(unittest.TestCase):
    def test_about_points_to_the_real_repository(self):
        output = io.StringIO()
        with patch("lib.tui._clear"), patch("lib.tui._banner"), patch(
            "lib.tui._pause"
        ), patch("lib.tui._info"), contextlib.redirect_stdout(output):
            tui._screen_about()

        text = output.getvalue()
        self.assertIn(_REAL_URL, text)
        self.assertNotIn(_DEAD_URL, text)

    def test_help_body_points_to_the_real_repository(self):
        body = tui.tr("tui.help_body")
        self.assertIn(_REAL_URL, body)
        self.assertNotIn(_DEAD_URL, body)


if __name__ == "__main__":
    unittest.main()
