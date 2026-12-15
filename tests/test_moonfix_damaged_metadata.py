# -*- coding: utf-8 -*-
"""MoonFix reconstruye ``config/settings.json`` cuando está corrupto.

La reparación sólo escribía los archivos ausentes, así que un
``config/settings.json`` truncado (corte de energía, edición a mano) seguía
ilegible después de «reparar» y el build abortaba con «No se pudo leer
config/settings.json». Un JSON inválido no contiene nada que conservar; uno
válido, aunque tenga claves propias, se respeta.
"""

import json
import tempfile
import unittest
from pathlib import Path

from lib.makeselfEngine.templates import (
    create_project_from_templates,
    repair_project_from_templates,
)


def _create(root: Path) -> Path:
    project = root / "Acme.demo.v1.0-26.12-16.00-Danenone"
    create_project_from_templates(
        project,
        "Acme",
        "demo",
        "Demo",
        "Tester",
        "Danenone",
        version_base="1.0",
        timestamp="26.12-16.00",
    )
    return project


def _repair(project: Path) -> list:
    return repair_project_from_templates(
        project,
        "Acme",
        "demo",
        "Demo",
        "Tester",
        "Danenone",
        version_base="1.0",
        timestamp="26.12-16.00",
    )["files"]


class DamagedSettingsRepairTests(unittest.TestCase):
    def test_corrupt_settings_json_is_rebuilt(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = _create(Path(tmp))
            settings = project / "config" / "settings.json"
            settings.write_text("{broken", encoding="utf-8")

            repaired = _repair(project)

            self.assertIn("config/settings.json", repaired)
            payload = json.loads(settings.read_text(encoding="utf-8"))
            self.assertIsInstance(payload, dict)

    def test_valid_settings_json_is_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = _create(Path(tmp))
            settings = project / "config" / "settings.json"
            custom = {"build": {"scripts": ["demo"]}, "custom": True}
            settings.write_text(json.dumps(custom), encoding="utf-8")

            repaired = _repair(project)

            self.assertNotIn("config/settings.json", repaired)
            self.assertEqual(json.loads(settings.read_text(encoding="utf-8")), custom)

    def test_settings_json_with_non_object_payload_is_rebuilt(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = _create(Path(tmp))
            settings = project / "config" / "settings.json"
            settings.write_text("[1, 2]", encoding="utf-8")

            repaired = _repair(project)

            self.assertIn("config/settings.json", repaired)
            self.assertIsInstance(
                json.loads(settings.read_text(encoding="utf-8")), dict
            )


if __name__ == "__main__":
    unittest.main()
