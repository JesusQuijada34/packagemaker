# -*- coding: utf-8 -*-
"""El icono elegido al crear un proyecto debe acabar siendo un ICO real.

La página Crear copiaba el archivo elegido tal cual sobre ``app/app-icon.ico``:
un PNG o un JPG (ruta escrita a mano o descargada por URL) quedaba con
extensión ICO y el ``.iflapp`` embebía un icono que el shell no puede pintar
(R-5c1a9e42). ``lib.project_icon`` normaliza el archivo antes de empaquetarlo.
"""

import tempfile
import unittest
from pathlib import Path

from PIL import Image

from lib.blindcubeEngine.iflapp_format import pack_iflapp, read_iflapp_header
from lib.project_icon import (
    ICO_MAGIC,
    PNG_MAGIC,
    apply_project_icon,
    apply_project_logo,
    apply_updater_icon,
    convert_image_to_ico,
    downloaded_icon_name,
    find_project_icon,
    is_ico_bytes,
)



def _make_image(path: Path, size=(64, 64), fmt="PNG") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGBA", size, (0, 120, 212, 255))
    if fmt == "JPEG":
        image = image.convert("RGB")
    image.save(path, format=fmt)
    return path


def _project(tmp: Path, icon_bytes: bytes = ICO_MAGIC + b"TEMPLATE") -> Path:
    project = tmp / "project"
    (project / "app").mkdir(parents=True)
    (project / "app" / "app-icon.ico").write_bytes(icon_bytes)
    return project


class ApplyProjectIconTests(unittest.TestCase):
    def test_png_becomes_a_real_ico(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            project = _project(base)
            source = _make_image(base / "elegido.png")

            self.assertTrue(apply_project_icon(project, source))

            ico = (project / "app" / "app-icon.ico").read_bytes()
            self.assertEqual(ico[:4], ICO_MAGIC)
            self.assertGreater(len(ico), 4)
            with Image.open(project / "app" / "app-icon.png") as png:
                self.assertEqual(png.format, "PNG")
            with Image.open(project / "app" / "app-icon.ico") as converted:
                self.assertEqual(converted.format, "ICO")

    def test_jpg_is_normalised_to_png_and_ico(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            project = _project(base)
            source = _make_image(base / "elegido.jpg", fmt="JPEG")

            self.assertTrue(apply_project_icon(project, source))

            with Image.open(project / "app" / "app-icon.png") as png:
                self.assertEqual(png.format, "PNG")
            self.assertEqual(
                (project / "app" / "app-icon.ico").read_bytes()[:4], ICO_MAGIC
            )

    def test_existing_ico_is_copied_untouched(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            project = _project(base)
            source = base / "elegido.ico"
            source.write_bytes(ICO_MAGIC + b"USER-ICON")

            self.assertTrue(apply_project_icon(project, source))

            self.assertEqual(
                (project / "app" / "app-icon.ico").read_bytes(), source.read_bytes()
            )

    def test_unreadable_image_keeps_the_template_icon(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            project = _project(base)
            source = base / "roto.png"
            source.write_bytes(b"no soy una imagen")

            self.assertFalse(apply_project_icon(project, source))

            # Nunca se deja un "ICO" con bytes que no son un ICO.
            self.assertEqual(
                (project / "app" / "app-icon.ico").read_bytes(),
                ICO_MAGIC + b"TEMPLATE",
            )

    def test_missing_source_does_not_create_anything(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            project = base / "sin-app"
            project.mkdir()

            self.assertFalse(apply_project_icon(project, base / "no-existe.png"))
            self.assertFalse((project / "app").exists())

    def test_convert_image_to_ico_reports_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            source = base / "roto.png"
            source.write_bytes(b"basura")
            self.assertFalse(convert_image_to_ico(source, base / "out.ico"))
            self.assertFalse((base / "out.ico").exists())


class ContentBasedIconTests(unittest.TestCase):
    """La decisión se toma por el contenido, no por la extensión (R-3d7e5a94)."""

    def test_text_file_is_rejected_and_keeps_the_template_icon(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            project = _project(base)
            source = base / "icona.txt"
            source.write_text("no soy un icono", encoding="utf-8")

            self.assertFalse(apply_project_icon(project, source))
            self.assertEqual(
                (project / "app" / "app-icon.ico").read_bytes(),
                ICO_MAGIC + b"TEMPLATE",
            )
            self.assertFalse((project / "app" / "app-icon.png").exists())

    def test_svg_is_rejected_without_touching_the_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            project = _project(base)
            source = base / "icona.svg"
            source.write_text("<svg xmlns='http://www.w3.org/2000/svg'></svg>", encoding="utf-8")

            self.assertFalse(apply_project_icon(project, source))
            self.assertEqual(
                (project / "app" / "app-icon.ico").read_bytes(),
                ICO_MAGIC + b"TEMPLATE",
            )

    def test_corrupt_png_leaves_no_leftovers(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            project = _project(base)
            source = base / "roto.png"
            source.write_bytes(b"no soy una imagen")

            self.assertFalse(apply_project_icon(project, source))
            self.assertFalse((project / "app" / "app-icon.png").exists())
            self.assertEqual(
                (project / "app" / "app-icon.ico").read_bytes(),
                ICO_MAGIC + b"TEMPLATE",
            )

    def test_image_content_wins_over_a_wrong_suffix(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            project = _project(base)
            source = base / "icona.txt"
            _make_image(source)

            self.assertTrue(apply_project_icon(project, source))
            self.assertEqual(
                (project / "app" / "app-icon.ico").read_bytes()[:4], ICO_MAGIC
            )

    def test_ico_content_wins_over_a_wrong_suffix(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            project = _project(base)
            source = base / "icona.dat"
            source.write_bytes(ICO_MAGIC + b"USER-ICON")

            self.assertTrue(apply_project_icon(project, source))
            self.assertEqual(
                (project / "app" / "app-icon.ico").read_bytes(), source.read_bytes()
            )


class ProjectLogoTests(unittest.TestCase):
    def test_jpeg_content_named_png_becomes_a_real_png(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            project = _project(base)
            source = _make_image(base / "logo.png", fmt="JPEG")

            self.assertTrue(apply_project_logo(project, source))
            target = project / "app" / "product_logo.png"
            self.assertEqual(target.read_bytes()[:8], PNG_MAGIC)
            with Image.open(target) as image:
                self.assertEqual(image.format, "PNG")

    def test_text_file_is_not_written_as_logo(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            project = _project(base)
            source = base / "logo.txt"
            source.write_text("no soy un icono", encoding="utf-8")

            self.assertFalse(apply_project_logo(project, source))
            self.assertFalse((project / "app" / "product_logo.png").exists())

    def test_corrupt_png_is_not_written_as_logo(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            project = _project(base)
            source = base / "logo.png"
            source.write_bytes(b"no soy una imagen")

            self.assertFalse(apply_project_logo(project, source))
            self.assertFalse((project / "app" / "product_logo.png").exists())

    def test_truncated_png_with_magic_is_not_written_as_logo(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            project = _project(base)
            source = base / "logo.png"
            source.write_bytes(PNG_MAGIC + b"cuerpo truncado")

            self.assertFalse(apply_project_logo(project, source))
            self.assertFalse((project / "app" / "product_logo.png").exists())

    def test_truncated_png_does_not_replace_the_existing_logo(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            project = _project(base)
            target = project / "app" / "product_logo.png"
            target.write_bytes(b"LOGO DE LA PLANTILLA")
            source = base / "logo.png"
            source.write_bytes(PNG_MAGIC + b"cuerpo truncado")

            self.assertFalse(apply_project_logo(project, source))
            self.assertEqual(target.read_bytes(), b"LOGO DE LA PLANTILLA")


class UpdaterIconTests(unittest.TestCase):
    def test_png_becomes_a_real_ico(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            project = _project(base)
            source = _make_image(base / "updater.png")

            self.assertTrue(apply_updater_icon(project, source))
            target = project / "app" / "updater-icon.ico"
            self.assertEqual(target.read_bytes()[:4], ICO_MAGIC)
            with Image.open(target) as image:
                self.assertEqual(image.format, "ICO")

    def test_ico_is_copied_untouched(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            project = _project(base)
            source = base / "updater.ico"
            source.write_bytes(ICO_MAGIC + b"USER-UPDATER")

            self.assertTrue(apply_updater_icon(project, source))
            self.assertEqual(
                (project / "app" / "updater-icon.ico").read_bytes(),
                source.read_bytes(),
            )

    def test_text_file_is_not_written_as_updater_icon(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            project = _project(base)
            source = base / "updater.txt"
            source.write_text("no soy un icono", encoding="utf-8")

            self.assertFalse(apply_updater_icon(project, source))
            self.assertFalse((project / "app" / "updater-icon.ico").exists())


class DownloadedIconNameTests(unittest.TestCase):
    def test_ico_content_keeps_ico_suffix(self):
        path = downloaded_icon_name(ICO_MAGIC + b"rest", Path("/tmp"))
        self.assertEqual(path.suffix, ".ico")

    def test_other_content_is_saved_as_png(self):
        png_bytes = b"\x89PNG\r\n\x1a\n" + b"rest"
        self.assertFalse(is_ico_bytes(png_bytes))
        self.assertEqual(downloaded_icon_name(png_bytes, Path("/tmp")).suffix, ".png")


class FindProjectIconTests(unittest.TestCase):
    def test_png_only_project_is_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "project"
            (project / "app").mkdir(parents=True)
            (project / "app" / "app-icon.png").write_bytes(PNG_MAGIC + b"png")

            self.assertEqual(
                find_project_icon(project), project / "app" / "app-icon.png"
            )

    def test_ico_wins_over_png(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "project"
            (project / "app").mkdir(parents=True)
            (project / "app" / "app-icon.ico").write_bytes(ICO_MAGIC + b"ico")
            (project / "app" / "app-icon.png").write_bytes(PNG_MAGIC + b"png")

            self.assertEqual(
                find_project_icon(project), project / "app" / "app-icon.ico"
            )

    def test_project_without_icon_returns_none(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "project"
            (project / "app").mkdir(parents=True)

            self.assertIsNone(find_project_icon(project))


class PackedHeaderIconTests(unittest.TestCase):
    def test_iflapp_header_carries_a_valid_ico(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            project = _project(base)
            self.assertTrue(apply_project_icon(project, _make_image(base / "i.png")))
            (project / "main.py").write_text("print('hola')\n", encoding="utf-8")
            (project / "details.xml").write_text(
                "<details><publisher>Acme</publisher><app>demo</app></details>",
                encoding="utf-8",
            )

            output = base / "demo.iflapp"
            pack_iflapp(project, output, compression="lzma")
            header = read_iflapp_header(output)

            self.assertEqual(header.icon[:4], ICO_MAGIC)
            self.assertGreater(len(header.icon), 4)


if __name__ == "__main__":
    unittest.main()
