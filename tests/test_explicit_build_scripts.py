import json
import tempfile
import unittest
from pathlib import Path

from lib.blindcubeEngine.BuildThread import FlangCompiler


class ExplicitBuildScriptsTests(unittest.TestCase):
    def _project(self, root: Path, settings: dict | None = None) -> Path:
        project = root / "project"
        project.mkdir()
        (project / "details.xml").write_text(
            "<app><publisher>Influent</publisher><app>foundstore</app><version>v1.2</version><platform>Danenone</platform></app>",
            encoding="utf-8",
        )
        (project / "foundstore.py").write_text("print('main')", encoding="utf-8")
        (project / "test_foundstore_ui.py").write_text("print('test')", encoding="utf-8")
        if settings is not None:
            config = project / "config"
            config.mkdir()
            (config / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
        return project

    def test_declared_scripts_limit_compilation_to_the_application_entry_point(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            project = self._project(root, {"build": {"scripts": ["foundstore"]}})
            compiler = FlangCompiler(project, root / "output")

            self.assertTrue(compiler.parse_details_xml())
            self.assertTrue(compiler.find_scripts())
            self.assertEqual([script["name"] for script in compiler.scripts], ["foundstore"])

    def test_reserved_scripts_in_the_declaration_are_not_compiled(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            project = self._project(
                root,
                {
                    "build": {
                        "scripts": [
                            "foundstore.py",
                            "updater.py",
                            "iflapp_format.py",
                            "removeme.py",
                            "packagemaker.py",
                            "foundstore_pmboot.py",
                        ]
                    }
                },
            )
            for name in (
                "updater",
                "iflapp_format",
                "removeme",
                "packagemaker",
                "foundstore_pmboot",
            ):
                (project / f"{name}.py").write_text("print('reserved')", encoding="utf-8")
            compiler = FlangCompiler(project, root / "output")

            self.assertTrue(compiler.parse_details_xml())
            self.assertTrue(compiler.find_scripts())
            self.assertEqual(
                [script["name"] for script in compiler.scripts], ["foundstore"]
            )

    def test_declared_scripts_accept_the_filename_form_with_py_suffix(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            project = self._project(root, {"build": {"scripts": ["foundstore.py"]}})
            compiler = FlangCompiler(project, root / "output")

            self.assertEqual(compiler.scripts_to_compile, ["foundstore"])
            self.assertTrue(compiler.parse_details_xml())
            self.assertTrue(compiler.find_scripts())
            self.assertEqual(
                [script["name"] for script in compiler.scripts], ["foundstore"]
            )

    def test_scripts_outside_the_project_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            project = self._project(root)
            (root / "outside.py").write_text("print('outside')", encoding="utf-8")
            compiler = FlangCompiler(project, root / "output")
            compiler.scripts_to_compile = ["../outside"]

            self.assertTrue(compiler.parse_details_xml())
            self.assertFalse(compiler.find_scripts())
            self.assertEqual(compiler.scripts, [])
            self.assertIn("no seguro", compiler.last_error)

    def test_a_declaration_with_only_reserved_scripts_rejects_the_build(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            project = self._project(root, {"build": {"scripts": ["updater"]}})
            (project / "updater.py").write_text("print('reserved')", encoding="utf-8")
            compiler = FlangCompiler(project, root / "output")

            self.assertTrue(compiler.parse_details_xml())
            self.assertFalse(compiler.find_scripts())
            self.assertEqual(compiler.scripts, [])
            self.assertTrue(compiler.last_error)

    def test_invalid_declared_script_name_rejects_the_build_selection(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            project = self._project(root, {"build": {"scripts": ["../foundstore"]}})
            compiler = FlangCompiler(project, root / "output")

            self.assertFalse(compiler.find_scripts())
            self.assertIn("no seguro", compiler.last_error)

    def test_non_object_settings_fall_back_to_script_discovery(self):
        for settings in ([], "texto", 5, {"build": "texto"}):
            with self.subTest(settings=settings), tempfile.TemporaryDirectory() as temp_dir:
                root = Path(temp_dir)
                project = self._project(root, settings)
                compiler = FlangCompiler(project, root / "output")

                self.assertIsNone(compiler.scripts_to_compile)
                self.assertTrue(compiler.parse_details_xml())
                self.assertTrue(compiler.find_scripts())
                self.assertEqual(
                    sorted(script["name"] for script in compiler.scripts),
                    ["foundstore", "test_foundstore_ui"],
                )


if __name__ == "__main__":
    unittest.main()
