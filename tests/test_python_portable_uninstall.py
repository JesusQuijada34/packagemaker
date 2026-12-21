# -*- coding: utf-8 -*-
"""Desinstalar un Python portable no puede mentir ni romper la GUI.

``PythonPortableManager.uninstall_version`` usaba
``shutil.rmtree(..., ignore_errors=True)``: devolvía ``True`` ("Python X
desinstalado") aunque la carpeta siguiera en disco, y borraba el registro de la
instalación, que volvía a aparecer en el siguiente descubrimiento. Además
``Path.exists()`` propagaba ``PermissionError`` desde un slot de Qt.

Una entrada de ``config.json`` con una ruta ajena tampoco puede dirigir un
borrado recursivo fuera de ``python/`` (R-9c4f1a76).
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lib.python_portable_manager import PythonInstallation, PythonPortableManager

_POSIX_ONLY = unittest.skipIf(
    os.name == "nt" or (hasattr(os, "geteuid") and os.geteuid() == 0),
    "los permisos POSIX no bloquean la lectura en Windows ni como root",
)


class UninstallVersionTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.manager = PythonPortableManager(base_dir=Path(self._tmp.name))
        self.folder = self.manager.python_dir / "python312"
        self.folder.mkdir(parents=True, exist_ok=True)
        (self.folder / "python.exe").write_bytes(b"x")
        self.manager._discover_installations()
        self.assertIn("3.12", self.manager.installations)
        self.addCleanup(self._restore, self.manager.python_dir)

    @staticmethod
    def _restore(path: Path, mode: int = 0o755) -> None:
        try:
            path.chmod(mode)
        except OSError:
            pass

    def test_removes_the_tree_and_the_record(self):
        self.assertTrue(self.manager.uninstall_version("3.12"))
        self.assertFalse(self.folder.exists())
        self.assertNotIn("3.12", self.manager.installations)

    def test_unknown_version_returns_false(self):
        self.assertFalse(self.manager.uninstall_version("9.9"))

    @_POSIX_ONLY
    def test_blocked_tree_reports_failure_and_keeps_the_record(self):
        os.chmod(self.manager.python_dir, 0o500)
        try:
            self.assertFalse(self.manager.uninstall_version("3.12"))
        finally:
            self._restore(self.manager.python_dir)

        self.assertTrue(self.folder.exists())
        self.assertIn("3.12", self.manager.installations)

    @_POSIX_ONLY
    def test_unreadable_parent_does_not_raise(self):
        os.chmod(self.manager.python_dir, 0o000)
        try:
            self.assertFalse(self.manager.uninstall_version("3.12"))
        finally:
            self._restore(self.manager.python_dir)

        self.assertIn("3.12", self.manager.installations)


class UnmanagedRecordTests(unittest.TestCase):
    """``config.json`` no puede dirigir un borrado fuera de ``python/``."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)
        self.outside = self.base / "documentos"
        self.outside.mkdir()
        (self.outside / "informe.txt").write_text("datos del usuario", encoding="utf-8")

    def _write_config(self, path: Path) -> None:
        config = {
            "installations": {
                "3.12": {
                    "path": str(path),
                    "python_exe": str(path / "python.exe"),
                    "pip_exe": str(path / "pip.exe"),
                    "is_installed": True,
                    "size_mb": 0,
                }
            },
            "default_version": None,
        }
        (self.base / "config.json").write_text(json.dumps(config), encoding="utf-8")

    def test_foreign_record_is_not_listed(self):
        self._write_config(self.outside)

        manager = PythonPortableManager(base_dir=self.base)

        self.assertNotIn("3.12", manager.installations)
        self.assertFalse(manager.get_installation_status("3.12"))

    def test_foreign_record_is_not_deleted(self):
        self._write_config(self.outside)

        manager = PythonPortableManager(base_dir=self.base)

        self.assertFalse(manager.uninstall_version("3.12"))
        self.assertTrue((self.outside / "informe.txt").is_file())

    def test_foreign_record_injected_in_memory_is_not_deleted(self):
        manager = PythonPortableManager(base_dir=self.base)
        manager.installations["3.12"] = PythonInstallation(
            version="3.12",
            path=self.outside,
            python_exe=self.outside / "python.exe",
            pip_exe=self.outside / "pip.exe",
            is_installed=True,
        )

        self.assertFalse(manager.uninstall_version("3.12"))
        self.assertTrue((self.outside / "informe.txt").is_file())

    def test_managed_root_is_protected(self):
        (self.base / "python").mkdir()
        self._write_config(self.base / "python")

        manager = PythonPortableManager(base_dir=self.base)
        manager.installations["3.12"] = PythonInstallation(
            version="3.12",
            path=manager.python_dir,
            python_exe=manager.python_dir / "python.exe",
            pip_exe=manager.python_dir / "pip.exe",
            is_installed=True,
        )

        self.assertFalse(manager.uninstall_version("3.12"))
        self.assertTrue(manager.python_dir.is_dir())

    def test_legitimate_record_is_still_removed(self):
        folder = self.base / "python" / "python312"
        folder.mkdir(parents=True)
        (folder / "python.exe").write_bytes(b"x")
        self._write_config(folder)

        manager = PythonPortableManager(base_dir=self.base)

        self.assertIn("3.12", manager.installations)
        self.assertTrue(manager.uninstall_version("3.12"))
        self.assertFalse(folder.exists())


if __name__ == "__main__":
    unittest.main()
