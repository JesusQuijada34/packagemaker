# -*- coding: utf-8 -*-
"""El asistente de creación del TUI debe reflejar lo que realmente creó.

``_screen_create`` reconstruía el nombre de la carpeta después de llamar a la
CLI, pero el nombre canónico lleva la marca temporal del minuto de creación:
al cruzar el minuto (o tardar más de uno) el TUI mostraba una ruta que no
existía. Además pedía un icono y un «aislamiento» que luego no aplicaba.
"""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from lib import tui


def _write_project(base: Path, name: str, publisher="Influent", app="demo-app",
                   platform="Knosthalij", version="v1.0-01.01-00.00") -> Path:
    project = base / name
    (project / "app").mkdir(parents=True)
    (project / "details.xml").write_text(
        f"<root><publisher>{publisher}</publisher><app>{app}</app>"
        f"<platform>{platform}</platform><version>{version}</version></root>",
        encoding="utf-8",
    )
    return project


class TuiCreateFlowTests(unittest.TestCase):
    def _run_create(self, base: Path, icon: str = ""):
        answers = ["Influent", "demo-app", "Demo App", "1.0.0", "Jesus", icon]
        commands = []
        ok_calls = []
        warn_calls = []
        bool_labels = []

        def fake_prompt(label, default=""):
            return answers.pop(0) if answers else default

        def fake_bool(label, default=False):
            bool_labels.append(label)
            return default

        def fake_run(cmd):
            commands.append(cmd)
            return 0

        with patch("lib.tui._clear"), patch("lib.tui._banner"), \
             patch("lib.tui._prompt", side_effect=fake_prompt), \
             patch("lib.tui._prompt_choice", return_value=0), \
             patch("lib.tui._prompt_bool", side_effect=fake_bool), \
             patch("lib.tui._run_live", side_effect=fake_run), \
             patch("lib.tui._find_python", return_value="python"), \
             patch("lib.tui._base_dir", return_value=base), \
             patch("lib.tui._pause"), \
             patch("lib.tui._ok", side_effect=lambda msg: ok_calls.append(msg)), \
             patch("lib.tui._warn", side_effect=lambda msg: warn_calls.append(msg)):
            tui._screen_create()

        return commands, ok_calls, warn_calls, bool_labels

    def test_reports_the_real_folder_when_the_minute_rolled_over(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            # La carpeta real se creó en otro minuto: reconstruir el nombre
            # ahora produce una ruta distinta que no existe.
            real = _write_project(
                base, "Influent.demo-app.v1.0-01.01-00.00-Knosthalij"
            )

            _, ok_calls, warn_calls, _ = self._run_create(base)

        self.assertFalse(warn_calls, warn_calls)
        self.assertEqual(len(ok_calls), 1, ok_calls)
        self.assertIn(str(real), ok_calls[0])

    def test_selected_icon_is_copied_into_the_created_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            real = _write_project(
                base, "Influent.demo-app.v1.0-01.01-00.00-Knosthalij"
            )
            icon = base / "chosen.ico"
            Image.new("RGBA", (32, 32), (0, 120, 212, 255)).save(icon, format="ICO")

            _, ok_calls, warn_calls, _ = self._run_create(base, str(icon))

            copied = (real / "app" / "app-icon.ico").read_bytes()
            expected = icon.read_bytes()

        self.assertFalse(warn_calls, warn_calls)
        self.assertEqual(len(ok_calls), 1, ok_calls)
        self.assertEqual(copied, expected)

    def test_icon_that_is_not_an_image_is_reported_and_keeps_the_template(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            real = _write_project(
                base, "Influent.demo-app.v1.0-01.01-00.00-Knosthalij"
            )
            icon = base / "chosen.ico"
            icon.write_bytes(b"ICON-BYTES")

            _, ok_calls, warn_calls, _ = self._run_create(base, str(icon))

            copied = (real / "app" / "app-icon.ico")

        self.assertIn(tui.tr("tui.icon_not_applied"), warn_calls)
        self.assertEqual(len(ok_calls), 1, ok_calls)
        self.assertFalse(copied.exists())

    def test_missing_icon_is_reported_and_creation_continues(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            _write_project(base, "Influent.demo-app.v1.0-01.01-00.00-Knosthalij")
            missing = str(base / "no-existe.ico")

            commands, ok_calls, warn_calls, _ = self._run_create(base, missing)

        self.assertEqual(len(commands), 1, commands)
        self.assertEqual(len(ok_calls), 1, ok_calls)
        self.assertIn(tui.tr("tui.invalid_path"), warn_calls)

    def test_create_does_not_ask_for_a_no_op_sandbox_toggle(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            _write_project(base, "Influent.demo-app.v1.0-01.01-00.00-Knosthalij")

            _, _, _, bool_labels = self._run_create(base)

        self.assertNotIn(tui.tr("tui.sandbox_secure"), bool_labels)
        self.assertIn(tui.tr("tui.confirm_create"), bool_labels)


if __name__ == "__main__":
    unittest.main()
