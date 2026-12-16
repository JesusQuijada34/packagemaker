# -*- coding: utf-8 -*-
"""MoonFix no toca un ``details.xml`` sano y conserva sus etiquetas propias.

La reparación regeneraba ``details.xml`` siempre, aunque el contenido fuese el
mismo. Eso tenía tres consecuencias: informaba de una reparación inexistente,
borraba los metadatos que el autor hubiese añadido (``homepage``, ``email``…) y
actualizaba el ``mtime`` que ``locate_project()`` usa para elegir el proyecto
más reciente, así que reparar un proyecto viejo lo convertía en el candidato del
siguiente ``compile``.
"""

import os
import tempfile
import time
import unittest
from pathlib import Path

from lib.makeselfEngine.templates import (
    create_project_from_templates,
    repair_project_from_templates,
)
from lib.project_locator import locate_project


def _create(root: Path, version: str, timestamp: str) -> Path:
    project = root / f"Acme.demo.v{version}-{timestamp}-Danenone"
    create_project_from_templates(
        project,
        "Acme",
        "demo",
        "Demo",
        "Tester",
        "Danenone",
        version_base=version,
        timestamp=timestamp,
    )
    return project


def _repair(project: Path, version: str = "1.0") -> list:
    return repair_project_from_templates(
        project,
        "Acme",
        "demo",
        "Demo",
        "Tester",
        "Danenone",
        version_base=version,
    )["files"]


def _add_custom_tags(project: Path) -> None:
    details = project / "details.xml"
    text = details.read_text(encoding="utf-8").rstrip()
    assert text.endswith("</app>")
    text = (
        text[: -len("</app>")]
        + "  <homepage>https://example.org</homepage>\n"
        + "  <email>me@example.org</email>\n"
        + "</app>\n"
    )
    details.write_text(text, encoding="utf-8")


class HealthyDetailsTests(unittest.TestCase):
    def test_healthy_project_is_not_reported_as_repaired(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = _create(Path(tmp), "1.0", "26.12-16.00")
            details = project / "details.xml"
            before = details.read_bytes()
            before_mtime = details.stat().st_mtime_ns

            repaired = _repair(project)

            self.assertNotIn("details.xml", repaired)
            self.assertEqual(details.read_bytes(), before)
            self.assertEqual(details.stat().st_mtime_ns, before_mtime)

    def test_custom_tags_survive_a_repair(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = _create(Path(tmp), "1.0", "26.12-16.00")
            _add_custom_tags(project)

            _repair(project)

            text = (project / "details.xml").read_text(encoding="utf-8")
            self.assertIn("<homepage>https://example.org</homepage>", text)
            self.assertIn("<email>me@example.org</email>", text)

    def test_wrong_identity_is_fixed_without_losing_custom_tags(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = _create(Path(tmp), "1.0", "26.12-16.00")
            _add_custom_tags(project)
            details = project / "details.xml"
            text = details.read_text(encoding="utf-8")
            details.write_text(
                text.replace("<publisher>Acme</publisher>", "<publisher>Wrong</publisher>"),
                encoding="utf-8",
            )

            repaired = _repair(project)

            self.assertIn("details.xml", repaired)
            text = details.read_text(encoding="utf-8")
            self.assertIn("<publisher>Acme</publisher>", text)
            self.assertIn("<homepage>https://example.org</homepage>", text)

    def test_missing_details_is_rebuilt_and_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = _create(Path(tmp), "1.0", "26.12-16.00")
            (project / "details.xml").unlink()

            repaired = _repair(project)

            self.assertIn("details.xml", repaired)
            self.assertTrue((project / "details.xml").is_file())


class RepairRecencyTests(unittest.TestCase):
    def test_repairing_an_old_project_does_not_make_it_the_newest(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            older = _create(base, "1.0", "26.12-16.00")
            newer = _create(base, "2.0", "26.12-17.00")
            now = time.time()
            os.utime(older / "details.xml", (now - 3600, now - 3600))
            os.utime(newer / "details.xml", (now - 60, now - 60))

            _repair(older)

            self.assertEqual(
                locate_project(base, publisher="Acme", app_id="demo"), newer
            )


if __name__ == "__main__":
    unittest.main()
