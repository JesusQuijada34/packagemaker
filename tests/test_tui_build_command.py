import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from lib import tui


class TuiBuildCommandTests(unittest.TestCase):
    def test_build_project_command_uses_project_path(self):
        project_path = Path("C:/tmp/demo-project")
        command = tui._build_project_command(project_path, python_exe="python")

        self.assertEqual(command[0], "python")
        self.assertEqual(
            Path(command[1]),
            Path(__file__).resolve().parent.parent / "packagemaker.py",
        )
        self.assertEqual(command[2:], ["--buildthis", str(project_path)])

    @patch("lib.tui._run_live")
    @patch("lib.tui._detect_platform")
    @patch("lib.tui._pause")
    @patch("lib.tui._info")
    @patch("lib.tui._ok")
    def test_build_project_direct_uses_correct_command(
        self, mock_ok, mock_info, mock_pause, mock_detect_platform, mock_run_live
    ):
        project_path = Path("C:/tmp/demo-project")
        mock_detect_platform.return_value = "Knosthalij"
        mock_run_live.return_value = 0

        tui._build_project_direct(project_path)

        mock_run_live.assert_called_once()
        command = mock_run_live.call_args[0][0]
        self.assertTrue(Path(command[0]).name.lower().startswith("python"))
        self.assertIn("packagemaker.py", command[1])
        self.assertEqual(command[2:], ["--buildthis", str(project_path)])
        mock_pause.assert_called_once()
        mock_ok.assert_called_once()

    @patch("lib.tui._run_live", return_value=0)
    @patch("lib.tui._detect_platform", return_value="Knosthalij")
    @patch("lib.tui._pause")
    @patch("lib.tui._prompt")
    @patch("lib.tui._prompt_choice", return_value=0)
    @patch("lib.tui._base_dir")
    def test_screen_build_auto_mode_skips_manual_prompts(
        self,
        mock_base_dir,
        mock_prompt_choice,
        mock_prompt,
        mock_pause,
        mock_detect_platform,
        mock_run_live,
    ):
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir) / "projects"
            project = base / "Acme.demo.v1.0-26.08-15.38-Danenone"
            project.mkdir(parents=True)
            (project / "details.xml").write_text(
                "<app><publisher>Acme</publisher><app>demo</app>"
                "<version>v1.0-26.08-15.38</version></app>",
                encoding="utf-8",
            )
            mock_base_dir.return_value = base

            tui._screen_build()

            mock_prompt_choice.assert_called_once()
            mock_prompt.assert_not_called()
            mock_run_live.assert_called_once()
            mock_pause.assert_called_once()
            command = mock_run_live.call_args[0][0]
            self.assertEqual(command[2:], ["--buildthis", str(project)])

    @patch("lib.tui._run_live", return_value=0)
    @patch("lib.tui._detect_platform", return_value="Danenone")
    @patch("lib.tui._prompt_bool", return_value=True)
    @patch("lib.tui._prompt")
    @patch("lib.tui._base_dir")
    @patch("lib.tui._pause")
    @patch("lib.tui._info")
    @patch("lib.tui._ok")
    @patch("lib.tui._banner")
    @patch("lib.tui._clear")
    def test_screen_build_manual_mode_uses_chosen_output_dir(
        self,
        mock_clear,
        mock_banner,
        mock_ok,
        mock_info,
        mock_pause,
        mock_base_dir,
        mock_prompt,
        mock_prompt_bool,
        mock_detect_platform,
        mock_run_live,
    ):
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir) / "projects"
            base.mkdir()
            project = Path(temp_dir) / "outside" / "demo"
            project.mkdir(parents=True)
            (project / "details.xml").write_text(
                "<app><publisher>Acme</publisher><app>demo</app>"
                "<version>v1.0-26.08-15.38</version></app>",
                encoding="utf-8",
            )
            output_dir = Path(temp_dir) / "artifacts"
            mock_base_dir.return_value = base
            # Sólo se pregunta la ruta del proyecto y la carpeta de salida:
            # los metadatos salen de details.xml y no se pueden sobreescribir.
            mock_prompt.side_effect = [str(project), str(output_dir)]

            tui._screen_build()

            self.assertEqual(mock_prompt.call_count, 2)
            mock_run_live.assert_called_once()
            command = mock_run_live.call_args[0][0]
            self.assertEqual(
                command[2:],
                ["--buildthis", str(project), "--output", str(output_dir)],
            )

    @patch("lib.tui._run_live", return_value=0)
    @patch("lib.tui._detect_platform", return_value="Danenone")
    @patch("lib.tui._prompt_bool", return_value=True)
    @patch("lib.tui._prompt")
    @patch("lib.tui._base_dir")
    @patch("lib.tui._pause")
    @patch("lib.tui._info")
    @patch("lib.tui._ok")
    @patch("lib.tui._banner")
    @patch("lib.tui._clear")
    def test_screen_build_manual_mode_expands_the_home_directory(
        self,
        mock_clear,
        mock_banner,
        mock_ok,
        mock_info,
        mock_pause,
        mock_base_dir,
        mock_prompt,
        mock_prompt_bool,
        mock_detect_platform,
        mock_run_live,
    ):
        with tempfile.TemporaryDirectory() as temp_dir:
            home = Path(temp_dir) / "home"
            project = home / "demo"
            project.mkdir(parents=True)
            (project / "details.xml").write_text(
                "<app><publisher>Acme</publisher><app>demo</app>"
                "<version>v1.0-26.08-15.38</version></app>",
                encoding="utf-8",
            )
            base = Path(temp_dir) / "projects"
            base.mkdir()
            mock_base_dir.return_value = base
            mock_prompt.side_effect = ["~/demo", ""]

            with patch.dict(
                "os.environ", {"HOME": str(home), "USERPROFILE": str(home)}
            ):
                tui._screen_build()

            mock_run_live.assert_called_once()
            command = mock_run_live.call_args[0][0]
            self.assertEqual(command[2:], ["--buildthis", str(project)])

    @patch("lib.tui._run_live", return_value=0)
    @patch("lib.tui._detect_platform", return_value="Danenone")
    @patch("lib.tui._prompt_bool", return_value=True)
    @patch("lib.tui._prompt")
    @patch("lib.tui._prompt_choice", return_value=10)
    @patch("lib.tui._base_dir")
    @patch("lib.tui._pause")
    @patch("lib.tui._info")
    @patch("lib.tui._ok")
    @patch("lib.tui._banner")
    @patch("lib.tui._clear")
    def test_screen_build_manual_entry_with_more_than_ten_projects(
        self,
        mock_clear,
        mock_banner,
        mock_ok,
        mock_info,
        mock_pause,
        mock_base_dir,
        mock_prompt_choice,
        mock_prompt,
        mock_prompt_bool,
        mock_detect_platform,
        mock_run_live,
    ):
        """La entrada manual es la última de la lista, no ``projects[10]``."""
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            base = root / "projects"
            for index in range(12):
                project = base / f"Acme.demo{index}.v1.0-26.12-16.00-Danenone"
                project.mkdir(parents=True)
                (project / "details.xml").write_text(
                    f"<app><publisher>Acme</publisher><app>demo{index}</app>"
                    "<version>v1.0-26.12-16.00</version></app>",
                    encoding="utf-8",
                )
            manual = root / "manual" / "my-project"
            manual.mkdir(parents=True)
            (manual / "details.xml").write_text(
                "<app><publisher>Acme</publisher><app>manual</app>"
                "<version>v1.0-26.12-16.00</version></app>",
                encoding="utf-8",
            )
            output_dir = root / "artifacts"
            mock_base_dir.return_value = base
            mock_prompt.side_effect = [str(manual), str(output_dir)]

            tui._screen_build()

            self.assertEqual(mock_prompt.call_count, 2)
            mock_run_live.assert_called_once()
            command = mock_run_live.call_args[0][0]
            self.assertEqual(
                command[2:],
                ["--buildthis", str(manual), "--output", str(output_dir)],
            )

    @patch("lib.tui._moonfix_project_direct")
    @patch("lib.tui._prompt_bool", return_value=True)
    @patch("lib.tui._prompt_choice", return_value=0)
    @patch("lib.tui._base_dir")
    @patch("lib.tui._pause")
    @patch("lib.tui._info")
    @patch("lib.tui._banner")
    @patch("lib.tui._clear")
    def test_screen_moonfix_delegates_to_supported_cli_path(
        self,
        mock_clear,
        mock_banner,
        mock_info,
        mock_pause,
        mock_base_dir,
        mock_prompt_choice,
        mock_prompt_bool,
        mock_moonfix,
    ):
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir) / "projects"
            project = base / "Influent.demo.v1.2-26.08-15.38-Danenone"
            project.mkdir(parents=True)
            (project / "details.xml").write_text(
                "<app><publisher>Influent</publisher><app>demo</app>"
                "<name>Demo</name><version>v1.2-26.08-15.38</version></app>",
                encoding="utf-8",
            )
            mock_base_dir.return_value = base

            tui._screen_moonfix()

            mock_moonfix.assert_called_once_with(project)

    @patch("lib.tui._moonfix_project_direct")
    @patch("lib.tui._prompt_bool", return_value=True)
    @patch("lib.tui._prompt")
    @patch("lib.tui._prompt_choice", return_value=10)
    @patch("lib.tui._base_dir")
    @patch("lib.tui._pause")
    @patch("lib.tui._info")
    @patch("lib.tui._banner")
    @patch("lib.tui._clear")
    def test_screen_moonfix_manual_entry_with_more_than_ten_projects(
        self,
        mock_clear,
        mock_banner,
        mock_info,
        mock_pause,
        mock_base_dir,
        mock_prompt_choice,
        mock_prompt,
        mock_prompt_bool,
        mock_moonfix,
    ):
        """MoonFix también debe pedir la ruta al elegir la entrada manual."""
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            base = root / "projects"
            for index in range(12):
                project = base / f"Acme.demo{index}.v1.0-26.12-16.00-Danenone"
                project.mkdir(parents=True)
                (project / "details.xml").write_text(
                    f"<app><publisher>Acme</publisher><app>demo{index}</app>"
                    "<version>v1.0-26.12-16.00</version></app>",
                    encoding="utf-8",
                )
            manual = root / "manual" / "my-project"
            manual.mkdir(parents=True)
            mock_base_dir.return_value = base
            mock_prompt.return_value = str(manual)

            tui._screen_moonfix()

            mock_prompt.assert_called_once()
            mock_moonfix.assert_called_once_with(manual)

    @patch("lib.tui._moonfix_project_direct")
    @patch("lib.tui._prompt_bool", return_value=True)
    @patch("lib.tui._prompt")
    @patch("lib.tui._prompt_choice", return_value=10)
    @patch("lib.tui._base_dir")
    @patch("lib.tui._pause")
    @patch("lib.tui._info")
    @patch("lib.tui._banner")
    @patch("lib.tui._clear")
    def test_screen_moonfix_manual_mode_expands_the_home_directory(
        self,
        mock_clear,
        mock_banner,
        mock_info,
        mock_pause,
        mock_base_dir,
        mock_prompt_choice,
        mock_prompt,
        mock_prompt_bool,
        mock_moonfix,
    ):
        """Una ruta ``~/…`` en MoonFix debe resolverse igual que en Construir."""
        with tempfile.TemporaryDirectory() as temp_dir:
            home = Path(temp_dir) / "home"
            project = home / "demo"
            project.mkdir(parents=True)
            (project / "details.xml").write_text(
                "<app><publisher>Acme</publisher><app>demo</app>"
                "<version>v1.0-26.08-15.38</version></app>",
                encoding="utf-8",
            )
            base = Path(temp_dir) / "projects"
            base.mkdir()
            mock_base_dir.return_value = base
            mock_prompt.return_value = "~/demo"

            with patch.dict(
                "os.environ", {"HOME": str(home), "USERPROFILE": str(home)}
            ):
                tui._screen_moonfix()

            mock_moonfix.assert_called_once_with(project)

    @patch("lib.tui._run_live", return_value=0)
    @patch("lib.tui._pause")
    @patch("lib.tui._info")
    @patch("lib.tui._ok")
    def test_moonfix_project_direct_passes_the_project_path(
        self, mock_ok, mock_info, mock_pause, mock_run_live
    ):
        """La reparación debe apuntar a la carpeta elegida, no sólo a BASE_DIR."""
        with tempfile.TemporaryDirectory() as temp_dir:
            project = Path(temp_dir) / "Acme.demo.v1.0-26.12-16.00-Danenone"
            project.mkdir()
            (project / "details.xml").write_text(
                "<app><publisher>Acme</publisher><app>demo</app>"
                "<name>Demo</name><author>Tester</author>"
                "<version>v1.0-26.12-16.00</version></app>",
                encoding="utf-8",
            )

            tui._moonfix_project_direct(project)

        command = mock_run_live.call_args[0][0]
        self.assertIn("moonfix", command)
        self.assertEqual(command[command.index("--project") + 1], str(project))
        mock_ok.assert_called_once()


if __name__ == "__main__":
    unittest.main()
