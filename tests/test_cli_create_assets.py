# -*- coding: utf-8 -*-
"""El proyecto creado desde el CLI queda completo, no «dañado».

La página Crear copiaba ``app/updater-icon.ico`` al proyecto, pero el CLI no.
MoonFix diagnostica el icono del updater como incidencia crítica, así que todo
proyecto creado con ``create`` aparecía como dañado y abría el asistente de
reparación (R-4a7d2c19).
"""

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from lib.cliHandler import handle_cli_action
from lib.project_diagnostics import check_project_issues


def _create_project(base: Path) -> Path:
    with redirect_stdout(io.StringIO()):
        handle_cli_action(
            "create_project",
            {
                "path": str(base),
                "name": "Asset Test",
                "shortname": "asset-test",
                "version": "1.0.0",
                "author": "JesusQuijada34",
                "publisher": "Influent",
                "platform": "Danenone",
                "description": "proyecto de prueba",
            },
            None,
            headless=True,
        )
    projects = list(base.glob("Influent.asset-test.*"))
    assert len(projects) == 1, "no se creó el proyecto"
    return projects[0]


class CliCreateAssetsTests(unittest.TestCase):
    def test_create_copies_updater_icon(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = _create_project(Path(tmp))
            updater_icon = project / "app" / "updater-icon.ico"
            self.assertTrue(updater_icon.is_file(), "falta el icono del updater")
            self.assertGreater(updater_icon.stat().st_size, 0)

    def test_created_project_is_not_reported_as_damaged(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = _create_project(Path(tmp))
            self.assertEqual(check_project_issues(str(project)), [])


if __name__ == "__main__":
    unittest.main()
