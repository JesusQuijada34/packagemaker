# -*- coding: utf-8 -*-
"""Q-037: rastreo de proyectos por los campos de ``details.xml``.

El reporte del issue #26 pide el método de la 3.2.6, que armaba el nombre
canónico y comparaba los datos del proyecto con los campos guardados. Aquí se
fija ese comportamiento: los campos mandan sobre el nombre de la carpeta, la
versión elige entre proyectos hermanos y los alias de plataforma se aceptan.
"""

import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


DETAILS_TEMPLATE = """<?xml version="1.0" encoding="utf-8"?>
<app>
  <publisher>{publisher}</publisher>
  <app>{app}</app>
  <name>{app}</name>
  <version>{version}</version>
  <platform>{platform}</platform>
  <author>Autor</author>
</app>
"""


def _write_project(base, folder, *, publisher, app, version, platform, mtime=None):
    project = base / folder
    project.mkdir(parents=True, exist_ok=True)
    (project / "details.xml").write_text(
        DETAILS_TEMPLATE.format(
            publisher=publisher, app=app, version=version, platform=platform
        ),
        encoding="utf-8",
    )
    if mtime is not None:
        os.utime(project / "details.xml", (mtime, mtime))
    return project


class FieldTrackingTests(unittest.TestCase):
    def test_fields_win_over_folder_name(self):
        from lib.project_locator import locate_project

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            _write_project(
                base, "Influent.demo.v1.0-26.05-20.13-AlphaCube",
                publisher="Influent", app="otra", version="1.0", platform="AlphaCube",
            )
            by_fields = _write_project(
                base, "Influent.otra.v1.0-26.05-20.13-AlphaCube",
                publisher="Influent", app="demo", version="1.0", platform="AlphaCube",
            )
            found = locate_project(base, publisher="Influent", app_id="demo")
            self.assertEqual(found, by_fields)

    def test_folder_name_still_repairs_wrong_fields(self):
        from lib.project_locator import locate_project

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            project = _write_project(
                base, "Influent.demo.v1.0-26.05-20.13-AlphaCube",
                publisher="Influent", app="vieja", version="1.0", platform="AlphaCube",
            )
            found = locate_project(base, publisher="Influent", app_id="demo")
            self.assertEqual(found, project)

    def test_folder_platform_repairs_missing_field(self):
        """La carpeta canónica suple la plataforma que falta en ``details.xml``."""
        from lib.project_locator import locate_project

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            project = base / "Influent.demo.v1.0-26.05-20.13-AlphaCube"
            project.mkdir()
            (project / "details.xml").write_text(
                "<?xml version='1.0' encoding='utf-8'?><app>"
                "<publisher>Influent</publisher><app>demo</app>"
                "<version>v1.0-26.05-20.13</version></app>",
                encoding="utf-8",
            )
            self.assertEqual(
                locate_project(
                    base, publisher="Influent", app_id="demo", platform="AlphaCube"
                ),
                project,
            )
            self.assertEqual(
                locate_project(
                    base, publisher="Influent", app_id="demo", platform="Danenone"
                ),
                None,
            )

    def test_platform_aliases_match_the_fields(self):
        from lib.project_locator import locate_project

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            project = _write_project(
                base, "Influent.demo.v1.0-26.05-20.13-Danenone",
                publisher="Influent", app="demo", version="1.0", platform="Danenone",
            )
            self.assertEqual(
                locate_project(base, publisher="Influent", app_id="demo", platform="Linux"),
                project,
            )
            self.assertEqual(
                locate_project(base, publisher="Influent", app_id="demo", platform="Windows"),
                None,
            )


class VersionTrackingTests(unittest.TestCase):
    def _siblings(self, base):
        older = _write_project(
            base, "Influent.demo.v2.0-26.01-10.00-AlphaCube",
            publisher="Influent", app="demo", version="v2.0-26.01-10.00",
            platform="AlphaCube", mtime=1_700_000_000,
        )
        newer = _write_project(
            base, "Influent.demo.v1.0-26.05-20.13-AlphaCube",
            publisher="Influent", app="demo", version="v1.0-26.05-20.13",
            platform="AlphaCube", mtime=1_800_000_000,
        )
        return older, newer

    def test_version_selects_the_requested_project(self):
        from lib.project_locator import locate_project

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            older, _newer = self._siblings(base)
            found = locate_project(
                base, publisher="Influent", app_id="demo", version="2.0"
            )
            self.assertEqual(found, older)

    def test_version_ignores_trailing_zero_components(self):
        from lib.project_locator import locate_project

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            older, _newer = self._siblings(base)
            found = locate_project(
                base, publisher="Influent", app_id="demo", version="2.0.0"
            )
            self.assertEqual(found, older)

    def test_unknown_version_falls_back_to_the_newest(self):
        from lib.project_locator import locate_project

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            _older, newer = self._siblings(base)
            found = locate_project(
                base, publisher="Influent", app_id="demo", version="9.9"
            )
            self.assertEqual(found, newer)

    def test_version_with_the_timestamp_of_the_metadata(self):
        """``details.xml`` guarda ``vX.x-YY.MM-HH.MM``: el timestamp no es versión."""
        from lib.project_locator import locate_project

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            older, newer = self._siblings(base)
            self.assertEqual(
                locate_project(base, publisher="Influent", app_id="demo", version="2.0"),
                older,
            )
            self.assertEqual(
                locate_project(base, publisher="Influent", app_id="demo", version="1.0"),
                newer,
            )

    def test_without_version_the_newest_wins(self):
        from lib.project_locator import locate_project

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            _older, newer = self._siblings(base)
            self.assertEqual(
                locate_project(base, publisher="Influent", app_id="demo"), newer
            )


class RecencyTests(unittest.TestCase):
    def _saved_last_but_created_first(self, base):
        """El proyecto guardado después se creó antes: la carpeta miente."""
        saved_last = _write_project(
            base, "Influent.demo.v2.0-26.01-10.00-AlphaCube",
            publisher="Influent", app="demo", version="v2.0-26.01-10.00",
            platform="AlphaCube", mtime=1_800_000_000,
        )
        created_last = _write_project(
            base, "Influent.demo.v1.0-26.05-20.13-AlphaCube",
            publisher="Influent", app="demo", version="v1.0-26.05-20.13",
            platform="AlphaCube", mtime=1_700_000_000,
        )
        os.utime(saved_last, (1_700_000_000, 1_700_000_000))
        os.utime(created_last, (1_800_000_000, 1_800_000_000))
        return saved_last, created_last

    def test_newest_uses_the_saved_metadata_not_the_folder_creation_time(self):
        """La carpeta se crea una vez; ``details.xml`` cambia al guardar el proyecto."""
        from lib.project_locator import locate_project

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            saved_last, _created_last = self._saved_last_but_created_first(base)
            found = locate_project(base, publisher="Influent", app_id="demo")
            self.assertEqual(found, saved_last)

    def test_unknown_version_falls_back_to_the_saved_metadata(self):
        from lib.project_locator import locate_project

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            saved_last, _created_last = self._saved_last_but_created_first(base)
            found = locate_project(
                base, publisher="Influent", app_id="demo", version="9.9"
            )
            self.assertEqual(found, saved_last)

    def test_tui_lists_projects_in_saved_order(self):
        from lib import tui

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            saved_last, created_last = self._saved_last_but_created_first(base)
            self.assertEqual(tui._list_projects(base), [saved_last, created_last])


class BuildThreadVersionWiringTests(unittest.TestCase):
    def test_build_thread_tracks_the_requested_version(self):
        from lib.blindcubeEngine.BuildThread import BuildThread

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            older = _write_project(
                base, "Influent.demo.v2.0-26.01-10.00-AlphaCube",
                publisher="Influent", app="demo", version="v2.0-26.01-10.00",
                platform="AlphaCube", mtime=1_700_000_000,
            )
            _write_project(
                base, "Influent.demo.v1.0-26.05-20.13-AlphaCube",
                publisher="Influent", app="demo", version="v1.0-26.05-20.13",
                platform="AlphaCube", mtime=1_800_000_000,
            )
            thread = BuildThread(
                empresa="Influent",
                nombre="demo",
                version="2.0",
                plataforma="AlphaCube",
                base_dir=base,
                preflight=False,
            )
            thread.run()
            self.assertEqual(Path(thread.repo_path).resolve(), older.resolve())


if __name__ == "__main__":
    unittest.main()
