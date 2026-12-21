import shutil
import stat
import os
import tempfile
import unittest
import zipfile
from pathlib import Path

from lib.safe_zip import UnsafeZipMemberError, safe_extract_zip


class SafeZipTests(unittest.TestCase):
    def _archive(self, name: str, payload: bytes = b"payload") -> zipfile.ZipFile:
        fd, archive_path = tempfile.mkstemp(suffix=".zip")
        os.close(fd)
        with zipfile.ZipFile(archive_path, "w") as archive:
            archive.writestr(name, payload)
        return zipfile.ZipFile(archive_path, "r")

    def test_extracts_members_inside_destination(self):
        with tempfile.TemporaryDirectory() as temp, self._archive("nested/file.txt") as archive:
            destination = Path(temp) / "destination"
            extracted = safe_extract_zip(archive, destination)
            self.assertTrue((destination / "nested/file.txt").is_file())
            self.assertEqual(extracted[-1], destination / "nested/file.txt")

    def test_rejects_parent_traversal_before_writing(self):
        with tempfile.TemporaryDirectory() as temp, self._archive("../outside.txt") as archive:
            destination = Path(temp) / "destination"
            outside = Path(temp) / "outside.txt"
            with self.assertRaises(UnsafeZipMemberError):
                safe_extract_zip(archive, destination)
            self.assertFalse(outside.exists())

    def test_rejects_absolute_and_windows_traversal_names(self):
        for member_name in ("/tmp/outside.txt", "C:/outside.txt", r"..\\outside.txt"):
            with (
                self.subTest(member_name=member_name),
                tempfile.TemporaryDirectory() as temp,
                self._archive(member_name) as archive,
                self.assertRaises(UnsafeZipMemberError),
            ):
                safe_extract_zip(archive, Path(temp) / "destination")

    def test_rejects_symlink_members(self):
        with tempfile.TemporaryDirectory() as temp:
            fd, archive_path = tempfile.mkstemp(suffix=".zip")
            os.close(fd)
            info = zipfile.ZipInfo("link")
            info.create_system = 3
            info.external_attr = (0o120777 << 16) | 0xA000
            with zipfile.ZipFile(archive_path, "w") as archive:
                archive.writestr(info, "../../outside")
            with (
                zipfile.ZipFile(archive_path, "r") as archive,
                self.assertRaises(UnsafeZipMemberError),
            ):
                safe_extract_zip(archive, Path(temp) / "destination")

    def _extract_member(self, info: zipfile.ZipInfo, payload: bytes = b"data"):
        """Extrae un único miembro y devuelve su modo POSIX."""
        temp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, temp, True)
        archive_path = Path(temp) / "package.zip"
        with zipfile.ZipFile(archive_path, "w") as archive:
            archive.writestr(info, payload)
        destination = Path(temp) / "destination"
        with zipfile.ZipFile(archive_path, "r") as archive:
            safe_extract_zip(archive, destination)
        return stat.S_IMODE((destination / info.filename).stat().st_mode)

    def test_preserves_executable_mode_of_posix_members(self):
        info = zipfile.ZipInfo("autorun")
        info.create_system = 3
        info.external_attr = 0o100755 << 16
        self.assertEqual(self._extract_member(info), 0o755)

    def test_drops_special_bits_from_posix_members(self):
        info = zipfile.ZipInfo("tool")
        info.create_system = 3
        info.external_attr = (0o100000 | 0o4755) << 16
        self.assertEqual(self._extract_member(info), 0o755)

    def test_windows_members_keep_the_default_mode(self):
        info = zipfile.ZipInfo("readme.txt")
        info.create_system = 0
        info.external_attr = 0x20
        self.assertFalse(self._extract_member(info) & 0o111)


if __name__ == "__main__":
    unittest.main()
