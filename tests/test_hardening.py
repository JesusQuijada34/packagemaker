import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from lib.blindcubeEngine import hardening


class HardeningTests(unittest.TestCase):
    def test_method_names_and_availability(self):
        self.assertEqual(
            hardening.method_names(),
            [
                "strip",
                "upx",
                "checksum",
                "anti-debug",
                "obfuscate",
                "resource",
                "sign",
                "integrity",
                "compile-only",
                "rename-symbols",
            ],
        )
        status = hardening.available_methods()
        self.assertTrue(status["checksum"])
        self.assertTrue(status["anti-debug"])
        self.assertTrue(status["obfuscate"])
        self.assertTrue(status["sign"])
        self.assertTrue(status["integrity"])
        self.assertTrue(status["compile-only"])

    def test_checksum_manifest_is_written_and_stable(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.txt").write_text("alpha", encoding="utf-8")
            (root / "b.txt").write_text("beta", encoding="utf-8")
            report = hardening.write_checksum_manifest(root)
            self.assertTrue(report.applied)
            manifest = Path(report.artifacts[0])
            self.assertTrue(manifest.is_file())
            first = manifest.read_text(encoding="utf-8")
            hardening.write_checksum_manifest(root)
            self.assertEqual(first, manifest.read_text(encoding="utf-8"))

    def test_anti_debug_guard_is_idempotent_and_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "app.py"
            script.write_text("print('guarded')\n", encoding="utf-8")
            self.assertTrue(hardening.inject_anti_debug(script).applied)
            second = hardening.inject_anti_debug(script)
            self.assertTrue(second.applied)
            self.assertEqual(script.read_text(encoding="utf-8").count("_iflapp_guard()"), 2)
            result = subprocess.run([sys.executable, str(script)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("guarded", result.stdout)

    def test_anti_debug_keeps_future_imports_at_the_top(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "app.py"
            script.write_text(
                '"""Demo."""\n'
                "from __future__ import annotations\n"
                "import sys\n"
                "\n"
                "def main():\n"
                "    print('guarded future')\n"
                "\n"
                "if __name__ == '__main__':\n"
                "    main()\n",
                encoding="utf-8",
            )
            report = hardening.inject_anti_debug(script)
            self.assertTrue(report.applied, report.detail)
            text = script.read_text(encoding="utf-8")
            self.assertLess(text.index("from __future__ import annotations"), text.index("_iflapp_guard"))
            result = subprocess.run([sys.executable, str(script)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("guarded future", result.stdout)

    def test_anti_debug_keeps_the_coding_cookie_in_the_first_two_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "app.py"
            script.write_bytes(
                "# -*- coding: cp1252 -*-\n# Año\nprint('codificación')\n".encode("cp1252")
            )
            report = hardening.inject_anti_debug(script)
            self.assertTrue(report.applied, report.detail)
            lines = script.read_bytes().decode("cp1252").splitlines()
            self.assertIn("coding: cp1252", lines[0])
            result = subprocess.run([sys.executable, str(script)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("codificación", result.stdout)

    def test_anti_debug_works_with_an_ascii_declared_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "app.py"
            script.write_text(
                "# -*- coding: ascii -*-\nprint('ascii guarded')\n", encoding="ascii"
            )
            report = hardening.inject_anti_debug(script)
            self.assertTrue(report.applied, report.detail)
            result = subprocess.run([sys.executable, str(script)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("ascii guarded", result.stdout)

    def test_obfuscate_preserves_semantics(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "app.py"
            script.write_text("VALUE = 'a-very-long-secret-value'\nprint(VALUE)\n", encoding="utf-8")
            report = hardening.obfuscate_strings(script)
            self.assertTrue(report.applied)
            self.assertIn("b64decode", script.read_text(encoding="utf-8"))
            result = subprocess.run([sys.executable, str(script)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("a-very-long-secret-value", result.stdout)

    def test_apply_all_never_raises_on_missing_artifacts(self):
        with tempfile.TemporaryDirectory() as tmp:
            reports = hardening.apply_all(package_dir=Path(tmp), methods=hardening.method_names())
            self.assertEqual(len(reports), len(hardening.method_names()))
            self.assertTrue(all(isinstance(r.applied, bool) for r in reports))

    def test_strip_reports_missing_tool_or_binary(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = hardening.strip_binary(Path(tmp) / "missing")
            self.assertFalse(report.applied)


if __name__ == "__main__":
    unittest.main()


class NewHardeningMethodTests(unittest.TestCase):
    def test_sign_writes_a_verifiable_seal(self):
        import hashlib
        import hmac

        with tempfile.TemporaryDirectory() as tmp:
            binary = Path(tmp) / "demo.bin"
            binary.write_bytes(b"\x7fELF" + b"\x00" * 64)
            report = hardening.sign_binary(binary)
            self.assertTrue(report.applied, report.detail)
            seal = json.loads(Path(report.artifacts[0]).read_text(encoding="utf-8"))
            expected = hmac.new(
                b"influent-hardening-signature", binary.read_bytes(), hashlib.sha256
            ).hexdigest()
            self.assertEqual(seal["hmac_sha256"], expected)

    def test_integrity_manifest_records_a_merkle_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.txt").write_text("uno", encoding="utf-8")
            (root / "b.txt").write_text("dos", encoding="utf-8")
            report = hardening.embed_integrity_manifest(root)
            self.assertTrue(report.applied, report.detail)
            manifest = json.loads((root / ".iflapp.integrity").read_text(encoding="utf-8"))
            self.assertEqual(manifest["count"], 2)
            self.assertEqual(len(manifest["root_sha256"]), 64)

    def test_integrity_manifest_is_idempotent_and_skips_itself(self):
        """Volver a aplicar ``integrity`` no debe describir el manifiesto anterior.

        Se escribía dentro del paquete, así que la segunda pasada lo registraba
        con el digest que tenía antes de reescribirse: la raíz cambiaba sin que
        hubiera cambiado ningún archivo y la entrada del propio manifiesto
        nunca coincidía con su contenido.
        """
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.txt").write_text("uno", encoding="utf-8")
            self.assertTrue(hardening.embed_integrity_manifest(root).applied)
            first = json.loads((root / ".iflapp.integrity").read_text(encoding="utf-8"))
            self.assertTrue(hardening.embed_integrity_manifest(root).applied)
            second = json.loads((root / ".iflapp.integrity").read_text(encoding="utf-8"))
            self.assertEqual([entry["path"] for entry in second["files"]], ["a.txt"])
            self.assertEqual(first["root_sha256"], second["root_sha256"])
            self.assertEqual(first, second)

    def test_integrity_manifest_streams_the_files_it_hashes(self):
        """Un archivo grande se hashea por bloques, no se carga entero en memoria.

        El equipo del reporte tiene 1,9 GB de RAM; ``read_bytes()`` reservaba el
        tamaño del archivo más grande del paquete en cada build.
        """
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = "x" * (3 * 1024 * 1024)
            (root / "big.bin").write_text(payload, encoding="utf-8")
            original = Path.read_bytes

            def _explode(path):
                raise AssertionError(f"se cargó el archivo entero: {path}")

            Path.read_bytes = _explode
            try:
                report = hardening.embed_integrity_manifest(root)
            finally:
                Path.read_bytes = original
            self.assertTrue(report.applied, report.detail)
            manifest = json.loads((root / ".iflapp.integrity").read_text(encoding="utf-8"))
            self.assertEqual(manifest["files"][0]["size"], len(payload))
            self.assertEqual(
                manifest["files"][0]["sha256"],
                hashlib.sha256(payload.encode("utf-8")).hexdigest(),
            )

    def test_checksum_manifest_inside_the_tree_skips_itself(self):
        """Un manifiesto de digests escrito dentro del árbol no se registra a sí mismo."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.txt").write_text("alpha", encoding="utf-8")
            output = root / "checksums.json"
            self.assertTrue(hardening.write_checksum_manifest(root, output=output).applied)
            first = json.loads(output.read_text(encoding="utf-8"))
            self.assertTrue(hardening.write_checksum_manifest(root, output=output).applied)
            second = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual([entry["path"] for entry in second["files"]], ["a.txt"])
            self.assertEqual(first["global"], second["global"])
            self.assertEqual(first, second)

    def test_digest_manifests_are_reproducible_across_runs(self):
        """Dos pasadas de blindaje sobre la misma carpeta dejan los mismos manifiestos."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "paquete"
            (root / "sub").mkdir(parents=True)
            (root / "a.txt").write_text("alpha", encoding="utf-8")
            (root / "sub" / "b.txt").write_text("beta", encoding="utf-8")
            checksum_path = root.with_suffix(root.suffix + ".manifest.json")

            hardening.apply_all(package_dir=root, methods=["checksum", "integrity"])
            first_integrity = (root / ".iflapp.integrity").read_text(encoding="utf-8")
            first_checksum = checksum_path.read_text(encoding="utf-8")

            hardening.apply_all(package_dir=root, methods=["checksum", "integrity"])
            self.assertEqual(
                first_integrity, (root / ".iflapp.integrity").read_text(encoding="utf-8")
            )
            self.assertEqual(first_checksum, checksum_path.read_text(encoding="utf-8"))

    def test_compile_only_emits_optimized_bytecode(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "app.py"
            script.write_text("print('hola')\n", encoding="utf-8")
            report = hardening.compile_to_bytecode(script)
            self.assertTrue(report.applied, report.detail)
            self.assertTrue(Path(report.artifacts[0]).is_file())


class ObfuscateRobustnessTests(unittest.TestCase):
    SCRIPT = '''"""Docstring del modulo con "una cita larga" dentro."""
from typing import Literal

name = "mundo"
mensaje = ("parte uno " "parte dos")
print(f"Hola {name}")
print(mensaje)


def saluda(valor="valor por defecto"):
    """Docstring de la funcion con "comillas" largas."""
    return valor


print(saluda())
clave = "alfa"
match clave:
    case "alfabeto largo":
        print("patron")
    case _:
        print("otro")
anotado: Literal["literal largo"] = "literal largo"
print(anotado)
'''

    def test_obfuscate_keeps_valid_python_for_concatenation_and_fstrings(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "app.py"
            script.write_text(self.SCRIPT, encoding="utf-8")
            expected = subprocess.run(
                [sys.executable, str(script)], capture_output=True, text=True
            )
            self.assertEqual(expected.returncode, 0, expected.stderr)

            report = hardening.obfuscate_strings(script)
            self.assertTrue(report.applied, report.detail)
            result = subprocess.run(
                [sys.executable, str(script)], capture_output=True, text=True
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, expected.stdout)

    def test_obfuscate_skips_docstrings_fstrings_patterns_and_literal_annotations(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "app.py"
            script.write_text(self.SCRIPT, encoding="utf-8")
            hardening.obfuscate_strings(script)
            text = script.read_text(encoding="utf-8")
            self.assertIn('"""Docstring del modulo con "una cita larga" dentro."""', text)
            self.assertIn('"""Docstring de la funcion con "comillas" largas."""', text)
            self.assertIn('print(f"Hola {name}")', text)
            self.assertIn('case "alfabeto largo":', text)
            self.assertIn('Literal["literal largo"]', text)
            self.assertIn("b64decode", text)

    PATTERNS_SCRIPT = '''from typing import Literal

Modo = Literal["production", "staging", "development"]


def entorno(evento):
    match evento:
        case {"kind": "deploy", "environment": entorno}:
            return entorno
        case {"kind": "rollback"}:
            return "rollback"
        case _:
            return None


print(entorno({"kind": "deploy", "environment": "prod"}))
print(entorno({"kind": "rollback"}))
print(entorno({}))
'''

    def test_obfuscate_keeps_match_mapping_patterns_valid(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "app.py"
            script.write_text(self.PATTERNS_SCRIPT, encoding="utf-8")
            expected = subprocess.run(
                [sys.executable, str(script)], capture_output=True, text=True
            )
            self.assertEqual(expected.returncode, 0, expected.stderr)

            report = hardening.obfuscate_strings(script)
            self.assertTrue(report.applied, report.detail)
            text = script.read_text(encoding="utf-8")
            self.assertIn('case {"kind": "deploy", "environment": entorno}:', text)
            result = subprocess.run(
                [sys.executable, str(script)], capture_output=True, text=True
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, expected.stdout)

    def test_obfuscate_skips_literal_annotation_with_several_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "app.py"
            script.write_text(self.PATTERNS_SCRIPT, encoding="utf-8")
            hardening.obfuscate_strings(script)
            text = script.read_text(encoding="utf-8")
            self.assertIn(
                'Literal["production", "staging", "development"]', text
            )

    def test_obfuscate_refuses_unparsable_source_without_touching_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "app.py"
            broken = "print('sin cerrar'\n"
            script.write_text(broken, encoding="utf-8")
            report = hardening.obfuscate_strings(script)
            self.assertFalse(report.applied)
            self.assertEqual(script.read_text(encoding="utf-8"), broken)


class CompileOnlySourceRemovalTests(unittest.TestCase):
    """Q-004/F-001: `compile-only` no deja fuentes legibles en el paquete.

    El `.pyc` O2 se escribe en la ubicación clásica (junto al `.py`), que Python
    importa sin fuente. La única excepción son los builds `zipapp`, que
    empaquetan módulos `.py` por definición, y el `updater.py` obligatorio del
    contrato de estructura del paquete.
    """

    def _package(self, tmp: str) -> Path:
        root = Path(tmp)
        (root / "app.py").write_text("print('hola')\n", encoding="utf-8")
        (root / "helpers").mkdir()
        (root / "helpers" / "mod.py").write_text("VALUE = 1\n", encoding="utf-8")
        (root / "updater.py").write_text("print('updater')\n", encoding="utf-8")
        return root

    def test_compile_to_bytecode_removes_the_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "app.py"
            script.write_text("print('hola')\n", encoding="utf-8")
            report = hardening.compile_to_bytecode(script)
            self.assertTrue(report.applied, report.detail)
            self.assertFalse(script.exists())
            self.assertTrue(Path(report.artifacts[0]).is_file())

    def test_compile_to_bytecode_can_keep_the_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "app.py"
            script.write_text("print('hola')\n", encoding="utf-8")
            report = hardening.compile_to_bytecode(script, remove_source=False)
            self.assertTrue(report.applied, report.detail)
            self.assertTrue(script.is_file())
            self.assertTrue(Path(report.artifacts[0]).is_file())

    def test_apply_all_removes_project_sources_but_keeps_updater(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._package(tmp)
            reports = hardening.apply_all(package_dir=root, methods=["compile-only"])
            self.assertTrue(reports[0].applied, reports[0].detail)
            self.assertFalse((root / "app.py").exists())
            self.assertFalse((root / "helpers" / "mod.py").exists())
            self.assertTrue((root / "app.pyc").is_file())
            self.assertTrue((root / "helpers" / "mod.pyc").is_file())
            self.assertTrue((root / "updater.py").is_file())

    def test_apply_all_keeps_sources_for_zipapp_builds(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._package(tmp)
            reports = hardening.apply_all(
                package_dir=root, methods=["compile-only"], remove_source=False
            )
            self.assertTrue(reports[0].applied, reports[0].detail)
            self.assertTrue((root / "app.py").is_file())
            self.assertTrue((root / "helpers" / "mod.py").is_file())

    def test_apply_hardening_keeps_sources_when_the_backend_is_zipapp(self):
        import types

        from lib.blindcubeEngine.BuildThread import FlangCompiler

        with tempfile.TemporaryDirectory() as tmp:
            root = self._package(tmp)
            thread = FlangCompiler(
                Path(tmp) / "repo",
                output_path=Path(tmp) / "out",
                sandbox=False,
                hardening=["compile-only"],
            )
            thread._backend = types.SimpleNamespace(name="zipapp")
            thread.apply_hardening(root)
            self.assertTrue((root / "app.py").is_file())

    def test_apply_hardening_removes_sources_for_native_backends(self):
        import types

        from lib.blindcubeEngine.BuildThread import FlangCompiler

        with tempfile.TemporaryDirectory() as tmp:
            root = self._package(tmp)
            thread = FlangCompiler(
                Path(tmp) / "repo",
                output_path=Path(tmp) / "out",
                sandbox=False,
                hardening=["compile-only"],
            )
            thread._backend = types.SimpleNamespace(name="nuitka")
            thread.apply_hardening(root)
            self.assertFalse((root / "app.py").exists())
            self.assertTrue((root / "app.pyc").is_file())
            self.assertTrue((root / "updater.py").is_file())

    def test_digest_manifests_describe_the_tree_after_compile_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._package(tmp)
            reports = hardening.apply_all(
                package_dir=root, methods=hardening.method_names()
            )
            self.assertEqual([report.method for report in reports], hardening.method_names())

            integrity = json.loads((root / ".iflapp.integrity").read_text(encoding="utf-8"))
            integrity_paths = {entry["path"] for entry in integrity["files"]}
            self.assertNotIn("app.py", integrity_paths)
            self.assertIn("app.pyc", integrity_paths)
            self.assertIn("updater.py", integrity_paths)

            checksum_path = root.with_suffix(root.suffix + ".manifest.json")
            checksum = json.loads(checksum_path.read_text(encoding="utf-8"))
            checksum_paths = {entry["path"] for entry in checksum["files"]}
            self.assertNotIn("app.py", checksum_paths)
            self.assertIn("app.pyc", checksum_paths)


class HardeningTargetSelectionTests(unittest.TestCase):
    """El blindaje se aplica al artefacto de la aplicación, no a un auxiliar.

    El paquete trae ``autorun``, ``LICENSE``, ``updater.py`` e
    ``iflapp_format.py`` junto al artefacto compilado. Elegir "el primer
    archivo" dejaba el guardián anti-debug dentro del lector que importa el
    updater, saltaba la ofuscación (el lector ya usa ``b64decode``) y sellaba
    ``autorun`` en vez del binario.
    """

    def _package(self, tmp: str) -> Path:
        root = Path(tmp) / "pkg"
        root.mkdir()
        (root / "iflapp_format.py").write_text(
            "DATA = __import__('base64').b64decode('aGVsbG8=')\nprint(DATA)\n",
            encoding="utf-8",
        )
        (root / "updater.py").write_text("print('updater')\n", encoding="utf-8")
        (root / "autorun").write_text("#!/bin/sh\npython3 demo.pyz\n", encoding="utf-8")
        (root / "LICENSE").write_text("MIT\n", encoding="utf-8")
        return root

    def _thread(self, tmp: str, *, app: str = "demo", methods=None):
        import types

        from lib.blindcubeEngine.BuildThread import FlangCompiler

        thread = FlangCompiler(
            Path(tmp) / "repo",
            output_path=Path(tmp) / "out",
            sandbox=False,
            hardening=methods or ["anti-debug", "obfuscate", "sign"],
        )
        thread._backend = types.SimpleNamespace(name="zipapp")
        thread.metadata = {"app": app}
        return thread

    def test_helper_modules_are_not_hardened_as_the_app(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._package(tmp)
            (root / "demo.pyz").write_bytes(b"PK\x03\x04")
            helper_before = (root / "iflapp_format.py").read_text(encoding="utf-8")
            reports = {report.method: report for report in self._thread(tmp).apply_hardening(root)}

            self.assertFalse(reports["anti-debug"].applied, reports["anti-debug"].detail)
            self.assertFalse(reports["obfuscate"].applied, reports["obfuscate"].detail)
            self.assertEqual(
                (root / "iflapp_format.py").read_text(encoding="utf-8"), helper_before
            )
            self.assertNotIn(
                "_iflapp_guard", (root / "updater.py").read_text(encoding="utf-8")
            )
            self.assertFalse((root / "autorun.sig").exists())

    def test_main_script_is_the_source_hardening_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._package(tmp)
            (root / "demo.py").write_text('print("hola mundo cruel")\n', encoding="utf-8")
            helper_before = (root / "iflapp_format.py").read_text(encoding="utf-8")
            reports = {report.method: report for report in self._thread(tmp).apply_hardening(root)}

            self.assertTrue(reports["anti-debug"].applied, reports["anti-debug"].detail)
            self.assertIn(
                "_iflapp_guard", (root / "demo.py").read_text(encoding="utf-8")
            )
            self.assertEqual(
                (root / "iflapp_format.py").read_text(encoding="utf-8"), helper_before
            )

    def test_signature_covers_the_compiled_artifact(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._package(tmp)
            (root / "demo.pyz").write_bytes(b"PK\x03\x04payload")
            reports = {
                report.method: report
                for report in self._thread(tmp, methods=["sign"]).apply_hardening(root)
            }

            self.assertTrue(reports["sign"].applied, reports["sign"].detail)
            self.assertTrue((root / "demo.pyz.sig").is_file())
            self.assertFalse((root / "autorun.sig").exists())
            self.assertFalse((root / "LICENSE.sig").exists())

