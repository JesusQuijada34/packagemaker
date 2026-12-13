# -*- coding: utf-8 -*-
"""La TUI debe usar la carpeta de proyectos que el usuario configuró.

``_base_dir()`` devolvía siempre la carpeta por defecto del detector de
plataforma e ignoraba ``base_dir`` de ``data/pm.data``. El CLI ``create`` sí
crea el proyecto en la carpeta configurada, así que tras cambiar la carpeta en
Configuración el TUI mostraba una ruta inexistente al crear y el gestor/build
no listaban los proyectos del usuario.
"""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from lib import pm_data, tui


class TuiBaseDirTests(unittest.TestCase):
    def _store(self, root: Path, base_dir: str) -> pm_data.PMDataStore:
        store = pm_data.PMDataStore(root / "pm.data")
        store.set_user("base_dir", base_dir)
        return store

    def test_base_dir_uses_configured_projects_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            configured = root / "custom-projects"
            configured.mkdir()
            store = self._store(root, str(configured))
            with patch("lib.pm_data.get_pm_data", return_value=store), patch(
                "lib.tui.detect_platform_info"
            ) as detect:
                detect.return_value.base_dir = str(root / "default-projects")
                self.assertEqual(tui._base_dir(), configured)

    def test_base_dir_falls_back_to_platform_default_when_unset(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = self._store(root, "")
            default = root / "default-projects"
            with patch("lib.pm_data.get_pm_data", return_value=store), patch(
                "lib.tui.detect_platform_info"
            ) as detect:
                detect.return_value.base_dir = str(default)
                self.assertEqual(tui._base_dir(), default)

    def test_base_dir_survives_a_broken_store(self):
        default = Path("/tmp/default-projects")
        with patch(
            "lib.pm_data.get_pm_data", side_effect=RuntimeError("boom")
        ), patch("lib.tui.detect_platform_info") as detect:
            detect.return_value.base_dir = str(default)
            self.assertEqual(tui._base_dir(), default)

    def test_base_dir_ignores_non_text_preference(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = self._store(root, 123)
            default = root / "default-projects"
            with patch("lib.pm_data.get_pm_data", return_value=store), patch(
                "lib.tui.detect_platform_info"
            ) as detect:
                detect.return_value.base_dir = str(default)
                self.assertEqual(tui._base_dir(), default)

    def test_screen_build_finds_project_in_configured_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            configured = root / "custom-projects"
            project = configured / "Acme.demo.v1.0-26.12-16.00-Danenone"
            project.mkdir(parents=True)
            (project / "details.xml").write_text(
                "<app><publisher>Acme</publisher><app>demo</app>"
                "<version>v1.0-26.12-16.00</version></app>",
                encoding="utf-8",
            )
            store = self._store(root, str(configured))
            with patch("lib.pm_data.get_pm_data", return_value=store), patch(
                "lib.tui.detect_platform_info"
            ) as detect, patch("lib.tui._clear"), patch(
                "lib.tui._banner"
            ), patch("lib.tui._pause"), patch(
                "lib.tui._info"
            ), patch(
                "lib.tui._ok"
            ), patch(
                "lib.tui._detect_platform", return_value="Danenone"
            ), patch(
                "lib.tui._prompt_choice", return_value=0
            ), patch(
                "lib.tui._run_live", return_value=0
            ) as run_live:
                detect.return_value.base_dir = str(root / "default-projects")
                tui._screen_build()

            run_live.assert_called_once()
            command = run_live.call_args[0][0]
            self.assertEqual(command[2:], ["--buildthis", str(project)])


if __name__ == "__main__":
    unittest.main()
