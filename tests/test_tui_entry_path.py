# -*- coding: utf-8 -*-
"""El TUI debe relanzar el ``packagemaker.py`` real, no uno bajo el CWD.

Lanzado como ``python /ruta/packagemaker.py --tui`` desde otra carpeta, el TUI
construía el comando con ``Path(os.getcwd()) / "packagemaker.py"``, una ruta
inexistente, así que crear, compilar o reparar fallaba con «no such file».
"""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from lib import tui

REPO_ROOT = Path(__file__).resolve().parent.parent
ENTRY = REPO_ROOT / "packagemaker.py"


class TuiEntryPathTests(unittest.TestCase):
    def test_entry_is_the_repo_script_not_the_cwd(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(tui.os, "getcwd", return_value=tmp):
                entry = tui._packagemaker_entry()

        self.assertEqual(entry, ENTRY)
        self.assertTrue(entry.is_file())
        self.assertNotEqual(entry.parent, Path(tmp))

    def test_cli_prefix_uses_real_entry_from_any_cwd(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(tui.os, "getcwd", return_value=tmp):
                prefix = tui._cli_prefix("python")

        self.assertEqual(prefix[0], "python")
        self.assertEqual(Path(prefix[1]), ENTRY)
        self.assertTrue(Path(prefix[1]).is_file())

    def test_build_command_survives_other_cwd(self):
        project = Path("/projects/demo")
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(tui.os, "getcwd", return_value=tmp):
                command = tui._build_project_command(project, python_exe="python")

        self.assertEqual(command[0], "python")
        self.assertEqual(Path(command[1]), ENTRY)
        self.assertEqual(command[2:], ["--buildthis", str(project)])

    def test_create_command_survives_other_cwd(self):
        answers = ["Influent", "demo-app", "Demo App", "1.0.0", "Jesus", ""]
        commands = []

        def fake_prompt(label, default=""):
            return answers.pop(0) if answers else default

        def fake_run(cmd):
            commands.append(cmd)
            return 0

        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(tui.os, "getcwd", return_value=tmp), \
                 patch.object(tui, "_clear"), patch.object(tui, "_banner"), \
                 patch.object(tui, "_prompt", side_effect=fake_prompt), \
                 patch.object(tui, "_prompt_choice", return_value=0), \
                 patch.object(tui, "_prompt_bool", return_value=True), \
                 patch.object(tui, "_run_live", side_effect=fake_run), \
                 patch.object(tui, "_find_python", return_value="python"), \
                 patch.object(tui, "_base_dir", return_value=Path("/projects")), \
                 patch.object(tui, "_pause"), patch.object(tui, "_ok"), \
                 patch.object(tui, "_warn"):
                tui._screen_create()

        self.assertEqual(len(commands), 1, commands)
        self.assertEqual(commands[0][0], "python")
        self.assertEqual(Path(commands[0][1]), ENTRY)
        self.assertEqual(commands[0][2], "create")

    def test_moonfix_command_survives_other_cwd(self):
        commands = []

        def fake_run(cmd):
            commands.append(cmd)
            return 0

        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "Influent.demo.v1.0-26.08-15.38-Danenone"
            (project / "app").mkdir(parents=True)
            (project / "details.xml").write_text(
                "<app><publisher>Influent</publisher><app>demo</app>"
                "<name>Demo</name><author>Jesus</author>"
                "<version>v1.0-26.08-15.38</version></app>",
                encoding="utf-8",
            )
            other_cwd = Path(tmp) / "elsewhere"
            other_cwd.mkdir()

            with patch.object(tui.os, "getcwd", return_value=str(other_cwd)), \
                 patch.object(tui, "_run_live", side_effect=fake_run), \
                 patch.object(tui, "_find_python", return_value="python"), \
                 patch.object(tui, "_info"), patch.object(tui, "_ok"), \
                 patch.object(tui, "_err"), patch.object(tui, "_pause"):
                tui._moonfix_project_direct(project)

        self.assertEqual(len(commands), 1, commands)
        self.assertEqual(commands[0][0], "python")
        self.assertEqual(Path(commands[0][1]), ENTRY)
        self.assertEqual(commands[0][2:4], ["--headless", "moonfix"])

    def test_frozen_mode_reuses_the_binary(self):
        with patch.object(sys, "frozen", True, create=True), \
             patch.object(sys, "executable", "/opt/app/packagemaker"):
            self.assertEqual(
                tui._cli_prefix(),
                ["/opt/app/packagemaker"],
            )


if __name__ == "__main__":
    unittest.main()
