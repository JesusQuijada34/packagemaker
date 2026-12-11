# -*- coding: utf-8 -*-
"""Etiquetas de los issues de reporte: sólo viajan las que existen.

GitHub valida ``labels`` al crear el issue y responde 422 si alguna no existe,
descartando el issue completo. El ``kind`` de un reporte automático es el
nombre de la excepción (``ZeroDivisionError``), que nunca es una etiqueta: sin
filtro, los reportes automáticos de fallos se quedaban en la cola y no llegaban
al repositorio.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lib import github_issue_reporter  # noqa: E402


def _report(**kwargs):
    return github_issue_reporter.Report(**kwargs)


class LabelsForTest(unittest.TestCase):
    def test_exception_kind_falls_back_to_bug(self):
        labels = github_issue_reporter._labels_for(
            _report(title="t", description="d", kind="ZeroDivisionError", fingerprint="abc")
        )
        self.assertEqual(labels, ["app-report", "bug", "auto-report"])

    def test_repository_kind_is_kept(self):
        labels = github_issue_reporter._labels_for(
            _report(title="t", description="d", kind="installation")
        )
        self.assertEqual(labels, ["app-report", "installation"])

    def test_unknown_explicit_label_is_dropped(self):
        labels = github_issue_reporter._labels_for(
            _report(title="t", description="d", kind="bug", labels=["NoExiste"])
        )
        self.assertNotIn("NoExiste", labels)
        self.assertIn("bug", labels)

    def test_known_explicit_label_is_not_duplicated(self):
        labels = github_issue_reporter._labels_for(
            _report(title="t", description="d", kind="StartupLag", labels=["StartupLag"])
        )
        self.assertEqual(labels.count("StartupLag"), 1)

    def test_unknown_kind_without_fingerprint_still_gets_bug(self):
        labels = github_issue_reporter._labels_for(
            _report(title="t", description="d", kind="KeyError")
        )
        self.assertEqual(labels, ["app-report", "bug"])


class CreateIssueLabelTest(unittest.TestCase):
    def setUp(self):
        self.calls = []

    def test_422_retries_without_labels(self):
        def _request(method, url, token, payload=None, **kwargs):
            self.calls.append((method, url, payload))
            if payload is not None and "labels" in payload:
                raise github_issue_reporter.GitHubAPIError(
                    "GitHub respondió 422: Validation Failed", 422
                )
            return {"number": 9, "html_url": "https://github.com/x/y/issues/9"}

        with unittest.mock.patch.object(
            github_issue_reporter, "_token", return_value="tok"
        ), unittest.mock.patch.object(github_issue_reporter, "_request", _request):
            result = github_issue_reporter.create_issue(
                _report(title="t", description="d", kind="bug")
            )

        self.assertTrue(result.ok)
        self.assertEqual(result.issue_number, 9)
        posts = [call for call in self.calls if call[0] == "POST"]
        self.assertEqual(len(posts), 2)
        self.assertIn("labels", posts[0][2])
        self.assertNotIn("labels", posts[1][2])

    def test_other_http_errors_are_not_retried(self):
        def _request(method, url, token, payload=None, **kwargs):
            self.calls.append((method, url, payload))
            raise github_issue_reporter.GitHubAPIError("GitHub respondió 500: boom", 500)

        with unittest.mock.patch.object(
            github_issue_reporter, "_token", return_value="tok"
        ), unittest.mock.patch.object(github_issue_reporter, "_request", _request):
            result = github_issue_reporter.create_issue(
                _report(title="t", description="d", kind="bug")
            )

        self.assertFalse(result.ok)
        self.assertEqual(len([c for c in self.calls if c[0] == "POST"]), 1)

    def test_crash_report_reaches_the_repository_on_the_first_post(self):
        """Reproduce el fallo: GitHub rechaza cualquier etiqueta inexistente."""
        existing = set(github_issue_reporter.REPO_LABELS)

        def _request(method, url, token, payload=None, **kwargs):
            self.calls.append((method, url, payload))
            unknown = set((payload or {}).get("labels", [])) - existing
            if unknown:
                raise github_issue_reporter.GitHubAPIError(
                    f"GitHub respondió 422: {sorted(unknown)}", 422
                )
            return {"number": 11, "html_url": "https://github.com/x/y/issues/11"}

        try:
            raise ZeroDivisionError("division by zero")
        except ZeroDivisionError:
            exc_info = sys.exc_info()

        with unittest.mock.patch.object(
            github_issue_reporter, "_token", return_value="tok"
        ), unittest.mock.patch.object(github_issue_reporter, "_request", _request):
            result = github_issue_reporter.report_exception(*exc_info)

        self.assertTrue(result.ok)
        posts = [call for call in self.calls if call[0] == "POST"]
        self.assertEqual(len(posts), 1, "no debería necesitar el reintento")
        self.assertEqual(
            posts[0][2]["labels"], ["app-report", "bug", "auto-report"]
        )


if __name__ == "__main__":
    unittest.main()
