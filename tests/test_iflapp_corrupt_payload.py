# -*- coding: utf-8 -*-
"""Un ``.iflapp`` con el payload dañado debe dar un error del dominio.

El contenedor v2 se puede firmar con la clave por defecto, así que un paquete
de terceros o una versión antigua del empaquetador puede traer un payload
cuyo digest y firma son correctos y que, aun así, no se puede descomprimir o
no es un TAR. Antes, ``read_iflapp_payload()`` y ``extract_iflapp()`` dejaban
escapar ``lzma.LZMAError``/``tarfile.ReadError`` —que no son ``IflappError``—,
así que la instalación mostraba un mensaje de códec en vez de explicar que el
paquete está dañado (misma clase que R-8c4e1a72 en ``.blindkpkg``/``.flatkpkg``).
"""

import hashlib
import lzma
import struct
import tempfile
import unittest
from pathlib import Path

from lib.blindcubeEngine import iflapp_format


def _write_signed_container(path: Path, payload: bytes, *, compression: str = "lzma") -> Path:
    """Contenedor v2 con firma y digest válidos pero payload arbitrario."""
    header_len = 8192
    payload_offset = len(iflapp_format.MAGIC) + 4 + header_len
    digest = hashlib.sha256(payload).hexdigest()
    header = {
        "format": "iflapp",
        "format_version": iflapp_format.FORMAT_VERSION,
        "sections": {
            "icon": {"offset": payload_offset, "size": 0},
            "details": {"offset": payload_offset, "size": 0},
            "signature": {"alg": "hmac-sha256", "offset": payload_offset, "size": 0, "value": ""},
        },
        "payload": {
            "offset": payload_offset,
            "size": len(payload),
            "compression": compression,
            "encryption": "none",
            "sha256": digest,
            "file_count": 0,
        },
        "manifest": [],
    }
    header["sections"]["signature"]["value"] = iflapp_format._sign(
        header, digest, iflapp_format.DEFAULT_SIGNING_KEY
    )["value"]
    blob = iflapp_format._header_payload(header)
    assert len(blob) <= header_len
    path.write_bytes(
        iflapp_format.MAGIC
        + struct.pack("<I", header_len)
        + blob
        + b" " * (header_len - len(blob))
        + payload
    )
    return path


class CorruptIflappPayloadTests(unittest.TestCase):
    def test_non_lzma_payload_raises_domain_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = _write_signed_container(root / "bad.iflapp", b"this-is-not-lzma")
            self.assertTrue(iflapp_format.verify_iflapp(path)["valid"])
            with self.assertRaises(iflapp_format.IflappError):
                iflapp_format.read_iflapp_payload(path)
            with self.assertRaises(iflapp_format.IflappError):
                iflapp_format.extract_iflapp(path, root / "out")

    def test_payload_that_is_not_a_tar_raises_domain_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = lzma.compress(b"no es un tar", format=lzma.FORMAT_ALONE)
            path = _write_signed_container(root / "bad.iflapp", payload)
            self.assertTrue(iflapp_format.verify_iflapp(path)["valid"])
            with self.assertRaises(iflapp_format.IflappError):
                iflapp_format.extract_iflapp(path, root / "out")

    def test_uncompressed_non_tar_payload_raises_domain_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = _write_signed_container(
                root / "bad.iflapp", b"tampoco es un tar", compression="none"
            )
            with self.assertRaises(iflapp_format.IflappError):
                iflapp_format.extract_iflapp(path, root / "out")

    def test_truncated_legacy_zip_raises_domain_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "legacy.iflapp"
            path.write_bytes(b"PK\x03\x04" + b"\x00" * 12)
            with self.assertRaises(iflapp_format.IflappError):
                iflapp_format.extract_iflapp(path, root / "out")
            with self.assertRaises(iflapp_format.IflappError):
                iflapp_format.list_iflapp(path)

    def test_valid_package_still_round_trips(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = root / "pkg"
            (package / "app").mkdir(parents=True)
            (package / "details.xml").write_text(
                "<app><publisher>Acme</publisher><app>demo</app></app>", encoding="utf-8"
            )
            out = root / "demo.iflapp"
            iflapp_format.pack_iflapp(package, out)
            self.assertTrue(iflapp_format.verify_iflapp(out)["valid"])
            files = iflapp_format.extract_iflapp(out, root / "out")
            self.assertIn(root / "out" / "details.xml", files)


if __name__ == "__main__":
    unittest.main()
