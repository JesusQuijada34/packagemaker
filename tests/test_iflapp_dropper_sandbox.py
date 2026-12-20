import base64
import io
import os
import subprocess
import sys
import tempfile
import unittest
import uuid
import zipfile
from unittest.mock import patch
from pathlib import Path

from lib.blindcubeEngine import iflapp_format
from lib.blindcubeEngine.dropper import (
    DROPPER_END,
    DROPPER_MARKER,
    create_dropper,
    read_dropper_header,
)
from lib.blindcubeEngine.iflapp_format import IflappError
from lib.blindcubeEngine.hardware_sandbox import HardwareSandbox
from lib.blindcubeEngine import compilers

_UNREADABLE_SKIP = unittest.skipIf(
    os.name == "nt" or (hasattr(os, "geteuid") and os.geteuid() == 0),
    "los permisos POSIX no bloquean la lectura en Windows ni como root",
)


def _make_package(root: Path, *, password=None) -> Path:
    package = root / "pkg"
    package.mkdir(parents=True)
    (package / "details.xml").write_text("<app><app>demo</app></app>", encoding="utf-8")
    script = package / "demo.py"
    script.write_text("import sys\nprint('dropper-ok')\nsys.exit(0)\n", encoding="utf-8")
    out = root / "demo.iflapp"
    iflapp_format.pack_iflapp(package, out, identity={"app": "demo"}, password=password)
    return out


class DropperTests(unittest.TestCase):
    def test_dropper_is_valid_python_and_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = _make_package(root)
            dropper = create_dropper(package, root / "demo.run")
            self.assertTrue(dropper.is_file())
            header = read_dropper_header(dropper)
            self.assertEqual(header.identity()["app"], "demo")
            result = subprocess.run(
                [sys.executable, str(dropper), "--keep"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("dropper-ok", result.stdout)

    def test_dropper_launches_generic_main_entrypoint(self):
        # Regresión: con un ``main.py`` (sin ``app`` en la cabecera) el stub no
        # encontraba punto de entrada y sólo imprimía la ruta de extracción.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = root / "pkg"
            package.mkdir(parents=True)
            (package / "details.xml").write_text("<app><name>Demo</name></app>", encoding="utf-8")
            (package / "main.py").write_text("print('main-entrypoint-ok')\n", encoding="utf-8")
            out = root / "demo.iflapp"
            iflapp_format.pack_iflapp(package, out)
            dropper = create_dropper(out, root / "demo.run")
            result = subprocess.run(
                [sys.executable, str(dropper)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("main-entrypoint-ok", result.stdout)

    def test_dropper_launches_zipapp_entrypoint(self):
        # Regresión: el backend zipapp produce ``<guion>.pyz``. El stub no lo
        # reconocía como punto de entrada y el respaldo lanzaba un guion
        # auxiliar del paquete (``updater.py``), que no es la aplicación.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = root / "pkg"
            package.mkdir(parents=True)
            (package / "details.xml").write_text("<app><app>demo</app></app>", encoding="utf-8")
            with zipfile.ZipFile(package / "demo.pyz", "w") as archive:
                archive.writestr("__main__.py", "print('zipapp-entrypoint-ok')\n")
            (package / "aaa_updater.py").write_text(
                "print('wrong-entrypoint')\n", encoding="utf-8"
            )
            out = root / "demo.iflapp"
            iflapp_format.pack_iflapp(package, out, identity={"app": "demo"})
            dropper = create_dropper(out, root / "demo.run")
            result = subprocess.run(
                [sys.executable, str(dropper)],
                capture_output=True,
                text=True,
                timeout=60,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("zipapp-entrypoint-ok", result.stdout)
            self.assertNotIn("wrong-entrypoint", result.stdout)

    def test_dropper_with_encrypted_package(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = _make_package(root, password="pw")
            dropper = create_dropper(package, root / "demo.run")
            result = subprocess.run(
                [sys.executable, str(dropper), "--password", "pw", "--keep"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_dropper_runs_legacy_zip_payload(self):
        """El contenedor ZIP histórico sigue siendo un punto de entrada válido."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = _make_package(root)
            dropper = create_dropper(package, root / "demo.run")
            buffer = io.BytesIO()
            with zipfile.ZipFile(buffer, "w") as archive:
                archive.writestr("main.py", "print('legacy-zip-ok')\n")
            legacy = self._replace_embedded_payload(dropper, buffer.getvalue())
            result = subprocess.run(
                [sys.executable, str(legacy)],
                capture_output=True,
                text=True,
                timeout=60,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("legacy-zip-ok", result.stdout)

    def test_legacy_zip_payload_cannot_escape_the_work_directory(self):
        """Regresión: el ZIP histórico se extraía con ``extractall`` (zip slip)."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = _make_package(root)
            dropper = create_dropper(package, root / "demo.run")
            escaped_name = f"pm_dropper_zip_slip_{uuid.uuid4().hex}.txt"
            escaped = Path(tempfile.gettempdir()) / escaped_name
            buffer = io.BytesIO()
            with zipfile.ZipFile(buffer, "w") as archive:
                archive.writestr(f"../{escaped_name}", "fuera\n")
                archive.writestr("main.py", "print('no-debe-ejecutarse')\n")
            malicious = self._replace_embedded_payload(dropper, buffer.getvalue())
            try:
                result = subprocess.run(
                    [sys.executable, str(malicious)],
                    capture_output=True,
                    text=True,
                    timeout=60,
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn("Traceback", result.stderr)
                self.assertIn("Path traversal", result.stderr)
                self.assertFalse(escaped.exists())
            finally:
                escaped.unlink(missing_ok=True)

    @staticmethod
    def _replace_embedded_payload(dropper: Path, payload: bytes) -> Path:
        data = dropper.read_bytes()
        start = data.find(DROPPER_MARKER) + len(DROPPER_MARKER)
        end = data.find(DROPPER_END)
        encoded = base64.b64encode(payload).decode("ascii")
        lines = [("#" + encoded[i:i + 76]).encode("ascii") for i in range(0, len(encoded), 76)]
        corrupted = dropper.with_name(dropper.stem + "-corrupt.run")
        corrupted.write_bytes(data[:start] + b"\n".join(lines) + b"\n" + data[end:])
        return corrupted

    def test_corrupt_embedded_package_reports_clean_error(self):
        """Un ``.run`` con el ``.iflapp`` alterado no debe escupir un traceback."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = _make_package(root)
            dropper = create_dropper(package, root / "demo.run")
            corrupted = self._replace_embedded_payload(dropper, b"IFLAPP2\x00" + b"\xff" * 48)
            result = subprocess.run(
                [sys.executable, str(corrupted)],
                capture_output=True,
                text=True,
                timeout=60,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("Traceback", result.stderr)
            self.assertIn(".iflapp", result.stderr)

    def test_truncated_embedded_package_reports_clean_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = _make_package(root)
            dropper = create_dropper(package, root / "demo.run")
            corrupted = self._replace_embedded_payload(dropper, b"IFLAPP2\x00\x05\x00\x00\x00")
            result = subprocess.run(
                [sys.executable, str(corrupted)],
                capture_output=True,
                text=True,
                timeout=60,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("Traceback", result.stderr)
            self.assertIn("truncada", result.stderr)

    def test_password_without_value_reports_clean_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = _make_package(root)
            dropper = create_dropper(package, root / "demo.run")
            result = subprocess.run(
                [sys.executable, str(dropper), "--password"],
                capture_output=True,
                text=True,
                timeout=60,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("Traceback", result.stderr)
            self.assertIn("Falta el valor de --password", result.stderr)

    def test_read_dropper_header_rejects_corrupt_base64(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = _make_package(root)
            dropper = create_dropper(package, root / "demo.run")
            data = dropper.read_bytes()
            index = data.find(DROPPER_MARKER) + len(DROPPER_MARKER)
            broken = root / "broken.run"
            broken.write_bytes(data[:index] + b"#!!!!not-base64!!!!\n")
            with self.assertRaises(IflappError):
                read_dropper_header(broken)

    def test_read_dropper_header_translates_non_finite_header(self):
        """Un payload con ``1e400`` no debe escapar como OverflowError."""
        import json
        import struct

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = _make_package(root)
            dropper = create_dropper(package, root / "demo.run")
            header = {
                "format_version": 2,
                "payload": {"offset": 0, "size": 0},
                "sections": {"icon": {"offset": 0, "size": 1e400}},
                "manifest": [],
            }
            blob = json.dumps(header).encode("utf-8")
            payload = b"IFLAPP2\x00" + struct.pack("<I", len(blob)) + blob
            corrupted = self._replace_embedded_payload(dropper, payload)
            with self.assertRaises(IflappError):
                read_dropper_header(corrupted)

    def test_read_dropper_header_reports_missing_file(self):
        with self.assertRaises(IflappError):
            read_dropper_header(Path(tempfile.gettempdir()) / "no-existe-jamas.run")


class CompilerBackendTests(unittest.TestCase):
    def test_available_backends_reports_expected_names(self):
        report = compilers.available_backends()
        self.assertIn("nuitka", report)
        self.assertIn("pyinstaller", report)
        self.assertTrue(all("available" in info for info in report.values()))

    def test_unknown_backend_raises(self):
        with self.assertRaises(compilers.CompilerUnavailableError):
            compilers.get_backend("does-not-exist")


class HardwareSandboxTests(unittest.TestCase):
    def test_sandbox_selects_a_backend_and_runs(self):
        sandbox = HardwareSandbox()
        info = sandbox.describe()
        self.assertIn("selected", info)
        self.assertIn("backends", info)
        with tempfile.TemporaryDirectory() as tmp:
            workspace = sandbox.prepare_workspace(Path(tmp), writable=True)
            try:
                result = sandbox.run([sys.executable, "-c", "print('sandbox-ok')"], workspace)
                self.assertIn("sandbox-ok", result.stdout)
            finally:
                sandbox.cleanup(workspace)

    def test_cpu_prefix_avoids_a_cpu_the_process_cannot_use(self):
        """El núcleo por defecto sale de la afinidad permitida, no de «0»."""
        from lib.blindcubeEngine import hardware_sandbox

        sandbox = HardwareSandbox(backend="local")
        with patch.object(
            hardware_sandbox.os, "sched_getaffinity", return_value={4, 5}, create=True
        ), patch.object(
            hardware_sandbox.shutil,
            "which",
            side_effect=lambda name: "/usr/bin/taskset" if name == "taskset" else None,
        ):
            prefix = sandbox._cpu_prefix()
        self.assertEqual(prefix, ["/usr/bin/taskset", "-c", "4"])

    def test_run_does_not_pin_the_caller_process(self):
        """El límite de CPU es para el huésped; el proceso de la app no se toca."""
        from lib.blindcubeEngine import hardware_sandbox

        sandbox = HardwareSandbox(backend="local")
        with tempfile.TemporaryDirectory() as tmp, patch.object(
            hardware_sandbox.os, "sched_setaffinity", create=True
        ) as set_affinity:
            result = sandbox.run([sys.executable, "-c", "print('ok')"], Path(tmp))
        self.assertTrue(result.ok, result.stderr)
        set_affinity.assert_not_called()

    def test_qemu_not_advertised_without_guest_assets(self):
        """Sin kernel/initrd no se puede arrancar un huésped: no debe anunciarse."""
        from lib.blindcubeEngine import hardware_sandbox

        with patch.object(hardware_sandbox, "_qemu_guest_assets", return_value=None), \
                patch.object(hardware_sandbox.shutil, "which", return_value="/usr/bin/qemu-system-x86_64"), \
                patch.object(hardware_sandbox.Path, "exists", return_value=True), \
                patch.object(hardware_sandbox.os, "access", return_value=True):
            capabilities = hardware_sandbox.detect_capabilities()
        self.assertFalse(capabilities.backends["qemu-kvm"])

    def test_qemu_command_uses_kvm_and_shares_workspace(self):
        from lib.blindcubeEngine import hardware_sandbox

        sandbox = HardwareSandbox(backend="qemu-kvm")
        sandbox.capabilities.cpu_count = 2
        with patch.object(hardware_sandbox, "_qemu_guest_assets", return_value=("/boot/vmlinuz", "/boot/initrd.img")):
            command = sandbox._qemu_command(["/usr/bin/python", "x.py"], Path("/tmp/ws"))
        self.assertEqual(command[0], "qemu-system-x86_64")
        self.assertIn("-enable-kvm", command)
        self.assertIn("-kernel", command)
        joined = " ".join(command)
        self.assertIn("mount_tag=workspace", joined)

    def test_qemu_without_assets_returns_error_result(self):
        from lib.blindcubeEngine import hardware_sandbox

        sandbox = HardwareSandbox(backend="qemu-kvm")
        with patch.object(hardware_sandbox, "_qemu_guest_assets", return_value=None):
            result = sandbox.run([sys.executable, "-c", "print(1)"], Path("/tmp"))
        self.assertEqual(result.returncode, 127)
        self.assertIn("kernel/initrd", result.stderr)

    @_UNREADABLE_SKIP
    def test_run_returns_result_when_workspace_is_unreadable(self):
        """``run`` nunca propaga ``PermissionError``: contrato de resultado."""
        sandbox = HardwareSandbox(backend="local")
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp) / "ws"
            workspace.mkdir()
            workspace.chmod(0o000)
            try:
                result = sandbox.run(["/bin/echo", "hi"], workspace)
            finally:
                workspace.chmod(0o755)
        self.assertEqual(result.returncode, 126)
        self.assertFalse(result.ok)
        self.assertTrue(result.stderr)

    @_UNREADABLE_SKIP
    def test_run_and_verify_binary_reports_unreadable_binary(self):
        sandbox = HardwareSandbox(backend="local")
        with tempfile.TemporaryDirectory() as tmp:
            blocked = Path(tmp) / "blocked"
            blocked.mkdir()
            binary = blocked / "app"
            binary.write_bytes(b"\x7fELF")
            blocked.chmod(0o000)
            try:
                result = sandbox.run_and_verify_binary(binary, tmp)
            finally:
                blocked.chmod(0o755)
        self.assertEqual(result.returncode, -1)
        self.assertIn("no accesible", result.stderr)


class SandboxVerificationTests(unittest.TestCase):
    def test_verify_in_sandbox_exposes_lib_on_pythonpath(self):
        """El script aislado importa ``lib``; el entorno debe exponer el repo."""
        from lib.blindcubeEngine.BuildThread import FlangCompiler
        from lib.blindcubeEngine import iflapp_format

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / "proj"
            (project / "app").mkdir(parents=True)
            (project / "app" / "app-icon.ico").write_bytes(b"\x00\x00\x01\x00" + b"i" * 32)
            (project / "details.xml").write_text("<app><name>demo</name></app>", encoding="utf-8")
            (project / "main.py").write_text("print('x')", encoding="utf-8")
            releases = root / "releases"
            compiler = FlangCompiler(project, output_path=releases, log_callback=lambda _m: None)
            package = releases / "demo.iflapp"
            iflapp_format.pack_iflapp(project, package, identity={"app": "demo"})
            self.assertTrue(compiler.verify_in_sandbox(package))


if __name__ == "__main__":
    unittest.main()
