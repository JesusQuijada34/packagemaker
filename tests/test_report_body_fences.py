# -*- coding: utf-8 -*-
"""Cercas y tamaño del cuerpo de un reporte (issues de GitHub).

Un adjunto o una traza con su propio bloque cercado cerraba el bloque antes de
tiempo y el resto del issue se pintaba como Markdown; varios adjuntos largos
superaban el máximo de GitHub (65536 caracteres) y el issue no se publicaba.
Todo se prueba con ``build_issue_body`` real: cuerpo, saneado y entorno.
"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lib import github_issue_reporter, i18n  # noqa: E402


def _attachment_section(body: str) -> str:
    start = body.index("<details>")
    return body[start : body.index("</details>")]


class AttachmentFenceTest(unittest.TestCase):
    def setUp(self):
        self._previous_lang = i18n.i18n._current_lang
        i18n.i18n._current_lang = "es"

    def tearDown(self):
        i18n.i18n._current_lang = self._previous_lang

    def test_plain_attachment_keeps_the_short_fence(self):
        report = github_issue_reporter.Report(
            title="t", description="d", attachments=[("log.txt", "linea uno\nlinea dos")]
        )
        section = _attachment_section(github_issue_reporter.build_issue_body(report))
        self.assertIn("```txt\nlinea uno", section)
        self.assertIn("linea dos\n```", section)

    def test_fence_inside_attachment_does_not_close_the_block(self):
        content = (
            "antes\n"
            "```python\n"
            "print('hola')\n"
            "```\n"
            "despues\n"
        )
        report = github_issue_reporter.Report(
            title="t", description="d", attachments=[("log.txt", content)]
        )
        section = _attachment_section(github_issue_reporter.build_issue_body(report))
        self.assertIn("````txt", section, "la cerca debe ser más larga que la del log")
        self.assertIn("```python", section)
        self.assertTrue(section.rstrip().endswith("````"), section)

    def test_longer_run_in_attachment_gets_an_even_longer_fence(self):
        report = github_issue_reporter.Report(
            title="t", description="d", attachments=[("log.md", "`````\nx\n`````")]
        )
        section = _attachment_section(github_issue_reporter.build_issue_body(report))
        self.assertIn("``````md", section)
        self.assertTrue(section.rstrip().endswith("``````"), section)

    def test_automation_marker_stays_inside_the_fenced_block(self):
        """El marcador del log no debe quedar suelto como HTML del issue."""
        report = github_issue_reporter.Report(
            title="t",
            description="d",
            attachments=[("log.txt", "```\n<!-- openhands-reply -->\n```")],
        )
        body = github_issue_reporter.build_issue_body(report)
        opening = body.index("````txt")
        closing = body.index("\n````\n", opening)
        marker = body.index("<!-- openhands-reply -->")
        self.assertLess(opening, marker)
        self.assertLess(marker, closing)
        self.assertLess(closing, body.index("</details>"))

    def test_traceback_with_a_fence_is_wrapped_in_a_longer_fence(self):
        report = github_issue_reporter.Report(
            title="t",
            description="d",
            traceback_text="Traceback (most recent call last):\n```\nboom\n```",
        )
        body = github_issue_reporter.build_issue_body(report)
        trace = body[body.index("## Traza") : body.index("## Entorno")]
        self.assertIn("````python", trace)
        self.assertIn("```\nboom\n```", trace)
        self.assertIn("\n````\n", trace)


class BodySizeTest(unittest.TestCase):
    def setUp(self):
        self._previous_lang = i18n.i18n._current_lang
        i18n.i18n._current_lang = "es"

    def tearDown(self):
        i18n.i18n._current_lang = self._previous_lang

    def test_body_stays_within_the_github_limit_with_five_long_attachments(self):
        report = github_issue_reporter.Report(
            title="t",
            description="d" * 30000,
            traceback_text="T" * 30000,
            attachments=[(f"a{index}.log", "x" * 50000) for index in range(5)],
        )
        body = github_issue_reporter.build_issue_body(report)
        self.assertLessEqual(len(body), github_issue_reporter.MAX_BODY_CHARS)
        self.assertEqual(body.count("[contenido truncado]"), 5)
        self.assertTrue(body.rstrip().endswith("_"), "el pie debe conservarse")

    def test_short_attachments_are_never_truncated(self):
        report = github_issue_reporter.Report(
            title="t",
            description="d",
            attachments=[("log.txt", "x" * 1000)],
        )
        body = github_issue_reporter.build_issue_body(report)
        self.assertNotIn("[contenido truncado]", body)
        self.assertIn("x" * 1000, body)

    def test_body_without_attachments_is_unchanged_in_shape(self):
        report = github_issue_reporter.Report(title="t", description="d")
        body = github_issue_reporter.build_issue_body(report)
        self.assertNotIn("<details>", body)
        self.assertIn("## Descripción", body)
        self.assertTrue(body.rstrip().endswith("_"))


if __name__ == "__main__":
    unittest.main()
