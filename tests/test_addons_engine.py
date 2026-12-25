# -*- coding: utf-8 -*-
"""Motor de addons: manifiestos YAML, orden y aislamiento de fallos."""

import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lib import addons_engine
from lib.addons_engine import (
    Addon,
    AddonError,
    load_addons,
    load_addons_from_dirs,
    parse_manifest,
    shipped_addons_dirs,
)


def _write(directory: Path, name: str, body: str) -> Path:
    path = directory / name
    path.write_text(textwrap.dedent(body), encoding="utf-8")
    return path


class ManifestValidationTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_minimal_manifest_is_accepted(self):
        path = _write(
            self.dir,
            "demo.yaml",
            """
            id: demo
            label: sidebar.demo
            builder: build_demo_page
            """,
        )
        addon = parse_manifest(
            addons_engine.yaml.safe_load(path.read_text(encoding="utf-8")), path
        )
        self.assertEqual(addon.id, "demo")
        self.assertEqual(addon.section, "tools")
        self.assertEqual(addon.order, 100)
        self.assertEqual(addon.kind, "builder")

    def test_id_must_match_filename(self):
        path = _write(
            self.dir,
            "demo.yaml",
            """
            id: otro
            label: sidebar.demo
            builder: build_demo_page
            """,
        )
        with self.assertRaises(AddonError) as ctx:
            parse_manifest(
                addons_engine.yaml.safe_load(path.read_text(encoding="utf-8")), path
            )
        self.assertIn("nombre del fichero", str(ctx.exception))

    def test_invalid_id_characters_are_rejected(self):
        path = _write(
            self.dir,
            "Demo-2.yaml",
            """
            id: Demo-2
            label: sidebar.demo
            builder: build_demo_page
            """,
        )
        with self.assertRaises(AddonError):
            parse_manifest(
                addons_engine.yaml.safe_load(path.read_text(encoding="utf-8")), path
            )

    def test_missing_label_is_reported(self):
        path = _write(self.dir, "demo.yaml", "id: demo\nbuilder: x\n")
        with self.assertRaises(AddonError) as ctx:
            parse_manifest(
                addons_engine.yaml.safe_load(path.read_text(encoding="utf-8")), path
            )
        self.assertIn("label", str(ctx.exception))

    def test_missing_builder_is_reported(self):
        path = _write(self.dir, "demo.yaml", "id: demo\nlabel: sidebar.demo\n")
        with self.assertRaises(AddonError) as ctx:
            parse_manifest(
                addons_engine.yaml.safe_load(path.read_text(encoding="utf-8")), path
            )
        self.assertIn("builder, class o plugin", str(ctx.exception))

    def test_two_construction_kinds_are_rejected(self):
        path = _write(
            self.dir,
            "demo.yaml",
            """
            id: demo
            label: sidebar.demo
            builder: build_demo_page
            class: "lib.x:Y"
            """,
        )
        with self.assertRaises(AddonError) as ctx:
            parse_manifest(
                addons_engine.yaml.safe_load(path.read_text(encoding="utf-8")), path
            )
        self.assertIn("sólo uno", str(ctx.exception))

    def test_unknown_section_is_rejected(self):
        path = _write(
            self.dir,
            "demo.yaml",
            """
            id: demo
            section: lateral
            label: sidebar.demo
            builder: build_demo_page
            """,
        )
        with self.assertRaises(AddonError):
            parse_manifest(
                addons_engine.yaml.safe_load(path.read_text(encoding="utf-8")), path
            )

    def test_disabled_addon_is_skipped(self):
        path = _write(
            self.dir,
            "demo.yaml",
            """
            id: demo
            enabled: false
            label: sidebar.demo
            builder: build_demo_page
            """,
        )
        self.assertIsNone(
            parse_manifest(
                addons_engine.yaml.safe_load(path.read_text(encoding="utf-8")), path
            )
        )


class LoadOrderTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def _manifest(self, name, section, order):
        _write(
            self.dir,
            f"{name}.yaml",
            f"""
            id: {name}
            section: {section}
            order: {order}
            label: sidebar.{name}
            builder: build_{name}_page
            """,
        )

    def test_sections_then_order(self):
        self._manifest("zulu", "footer", 10)
        self._manifest("alfa", "main", 20)
        self._manifest("bravo", "main", 10)
        self._manifest("charlie", "tools", 10)
        ids = [a.id for a in load_addons(self.dir, strict=True)]
        self.assertEqual(ids, ["bravo", "alfa", "charlie", "zulu"])

    def test_gaps_allow_inserting_without_renumbering(self):
        self._manifest("uno", "main", 10)
        self._manifest("tres", "main", 30)
        _write(
            self.dir,
            "dos.yaml",
            """
            id: dos
            section: main
            order: 20
            label: sidebar.dos
            builder: build_dos_page
            """,
        )
        self.assertEqual(
            [a.id for a in load_addons(self.dir, strict=True)], ["uno", "dos", "tres"]
        )

    def test_broken_manifest_is_skipped_but_others_load(self):
        self._manifest("bueno", "main", 10)
        _write(self.dir, "roto.yaml", "id: roto\nlabel: x\n")
        addons = load_addons(self.dir)
        self.assertEqual([a.id for a in addons], ["bueno"])
        self.assertTrue(Addon.skipped)
        self.assertIn("roto.yaml", Addon.skipped[0])

    def test_manifest_saved_in_utf16_still_loads(self):
        body = textwrap.dedent(
            """
            id: extra
            section: tools
            order: 30
            label: sidebar.extra
            builder: build_extra_page
            """
        ).lstrip()
        (self.dir / "extra.yaml").write_bytes(body.encode("utf-16"))
        addons = load_addons(self.dir, strict=True)
        self.assertEqual([a.id for a in addons], ["extra"])

    def test_manifest_saved_with_bom_still_loads(self):
        body = textwrap.dedent(
            """
            id: extra
            section: tools
            order: 30
            label: sidebar.extra
            builder: build_extra_page
            """
        ).lstrip()
        (self.dir / "extra.yaml").write_bytes(body.encode("utf-8-sig"))
        addons = load_addons(self.dir, strict=True)
        self.assertEqual([a.id for a in addons], ["extra"])

    def test_strict_mode_raises_on_broken_manifest(self):
        _write(self.dir, "roto.yaml", "id: roto\nlabel: x\n")
        with self.assertRaises(AddonError):
            load_addons(self.dir, strict=True)

    def test_manifest_with_missing_requirement_is_skipped(self):
        _write(
            self.dir,
            "con_dep.yaml",
            """
            id: con_dep
            label: sidebar.con_dep
            builder: build_con_dep_page
            requires: [pm_dependencia_inexistente]
            """,
        )
        self._manifest("bueno", "main", 10)
        addons = load_addons(self.dir)
        self.assertEqual([a.id for a in addons], ["bueno"])
        self.assertTrue(
            any("pm_dependencia_inexistente" in error for error in Addon.skipped),
            Addon.skipped,
        )

    def test_manifest_with_available_requirement_loads(self):
        _write(
            self.dir,
            "con_dep.yaml",
            """
            id: con_dep
            label: sidebar.con_dep
            builder: build_con_dep_page
            requires: [json]
            """,
        )
        self.assertEqual([a.id for a in load_addons(self.dir, strict=True)], ["con_dep"])

    def test_strict_mode_raises_on_missing_requirement(self):
        _write(
            self.dir,
            "con_dep.yaml",
            """
            id: con_dep
            label: sidebar.con_dep
            builder: build_con_dep_page
            requires: [pm_dependencia_inexistente]
            """,
        )
        with self.assertRaises(AddonError) as ctx:
            load_addons(self.dir, strict=True)
        self.assertIn("pm_dependencia_inexistente", str(ctx.exception))

    def test_missing_directory_falls_back_to_builtin_addons(self):
        # Un bundle sin addons/ no debe abrir la ventana con el sidebar vacío.
        addons = load_addons(self.dir / "no_existe")
        self.assertEqual(
            [a.id for a in addons],
            [
                "create", "build", "config", "moonfix", "report", "help",
                "aide", "profile", "about",
            ],
        )
        self.assertTrue(all(a.builder for a in addons))

    def test_empty_directory_falls_back_to_builtin_addons(self):
        self.assertEqual(len(load_addons(self.dir)), 9)

    def test_strict_mode_does_not_fall_back(self):
        self.assertEqual(load_addons(self.dir / "no_existe", strict=True), [])

    def test_equal_order_falls_back_to_id(self):
        self._manifest("zulu", "main", 10)
        self._manifest("alfa", "main", 10)
        self.assertEqual(
            [a.id for a in load_addons(self.dir, strict=True)], ["alfa", "zulu"]
        )


class RealAddonsTest(unittest.TestCase):
    """Los manifiestos que viajan con la app deben ser válidos."""

    def test_shipped_addons_are_valid(self):
        directory = Path(__file__).resolve().parents[1] / "lib" / "addons"
        self.assertTrue(directory.is_dir(), "falta el directorio addons/")
        problems = addons_engine.validate_directory(directory)
        self.assertEqual(problems, [])

    def test_shipped_addons_have_expected_ids(self):
        directory = Path(__file__).resolve().parents[1] / "lib" / "addons"
        ids = [a.id for a in load_addons(directory, strict=True)]
        self.assertEqual(
            ids, [
                "create", "build", "config", "moonfix", "report", "help",
                "aide", "profile", "about",
            ]
        )

    def test_every_shipped_addon_points_to_a_real_builder(self):
        directory = Path(__file__).resolve().parents[1] / "lib" / "addons"
        for addon in load_addons(directory, strict=True):
            self.assertEqual(addon.kind, "builder", addon.id)
            self.assertTrue(addon.builder.startswith("build_"), addon.id)
            self.assertTrue(addon.label.startswith("sidebar."), addon.id)


class ShippedDirsTest(unittest.TestCase):
    """``lib/addons/`` es la ubicación actual; ``addons/`` queda de respaldo."""

    def test_shipped_dir_is_lib_addons(self):
        dirs = shipped_addons_dirs()
        self.assertTrue(dirs)
        self.assertEqual(dirs[0], Path(addons_engine.SHIPPED_ADDONS_DIR))
        self.assertEqual(dirs[0].name, "addons")
        self.assertEqual(dirs[0].parent.name, "lib")

    def test_merged_loader_reads_shipped_manifests(self):
        ids = [a.id for a in load_addons_from_dirs(shipped_addons_dirs(), strict=True)]
        self.assertEqual(
            ids, [
                "create", "build", "config", "moonfix", "report", "help",
                "aide", "profile", "about",
            ]
        )

    def test_first_directory_wins_and_ids_are_not_duplicated(self):
        with tempfile.TemporaryDirectory() as one, tempfile.TemporaryDirectory() as two:
            first, second = Path(one), Path(two)
            _write(first, "uno.yaml", "id: uno\nsection: main\norder: 10\nlabel: sidebar.uno\nbuilder: build_uno_page\n")
            _write(second, "uno.yaml", "id: uno\nsection: main\norder: 90\nlabel: sidebar.otro\nbuilder: build_otro_page\n")
            _write(second, "dos.yaml", "id: dos\nsection: tools\norder: 10\nlabel: sidebar.dos\nbuilder: build_dos_page\n")
            addons = load_addons_from_dirs([first, second], strict=True)
            self.assertEqual([a.id for a in addons], ["uno", "dos"])
            self.assertEqual(addons[0].order, 10)  # gana el primero

    def test_merged_loader_ignores_missing_directories(self):
        ids = [a.id for a in load_addons_from_dirs([Path("/no/existe")])]
        self.assertEqual(len(ids), 9)  # respaldo integrado, nunca un sidebar vacío


class PluginTest(unittest.TestCase):
    def test_python_plugin_receives_host(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / "extra.py").write_text(
                textwrap.dedent(
                    """
                    def build(host):
                        return ("plugin", host)
                    """
                ),
                encoding="utf-8",
            )
            _write(
                directory,
                "extra.yaml",
                """
                id: extra
                label: sidebar.extra
                plugin: extra.py
                """,
            )
            addon = load_addons(directory, strict=True)[0]
            self.assertEqual(addon.kind, "plugin")
            self.assertEqual(addon.build("host-falso"), ("plugin", "host-falso"))

    def test_plugin_without_build_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / "vacio.py").write_text("X = 1\n", encoding="utf-8")
            _write(
                directory,
                "vacio.yaml",
                """
                id: vacio
                label: sidebar.vacio
                plugin: vacio.py
                """,
            )
            addon = load_addons(directory, strict=True)[0]
            with self.assertRaises(AddonError):
                addon.build("host")

    def test_missing_builder_on_host_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            _write(
                directory,
                "fantasma.yaml",
                """
                id: fantasma
                label: sidebar.fantasma
                builder: no_existe
                """,
            )
            addon = load_addons(directory, strict=True)[0]

            class Host:
                pass

            with self.assertRaises(AddonError) as ctx:
                addon.build(Host())
            self.assertIn("no_existe", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
