# -*- coding: utf-8 -*-
"""Formato binario ``.iflapp`` v2 (contenedor blindado).

Reemplaza el ZIP histórico por un contenedor propio con cabecera indexada.
La cabecera se escribe en claro y contiene el icono, los metadatos
(``details.xml``) y el manifiesto de archivos, de modo que un lector puede
mostrar la identidad del paquete **sin descifrar ni descomprimir** la carga
útil.

Disposición del archivo::

    [MAGIC 8B][header_len uint32 LE][CABECERA JSON (rellena a header_len)]
    [ICONO][DETAILS][FIRMA][PAYLOAD][COLA REDUNDANTE]

La cola redundante repite ``[TRAILER_MAGIC][header_len][CABECERA][FIRMA]`` para
recuperar el contenedor si la cabecera delantera se daña; ``verify_iflapp()``
exige que sea idéntica a la delantera.

La cabecera JSON declara los desplazamientos absolutos de cada sección. El
``payload`` es un TAR comprimido con LZMA y opcionalmente cifrado con un flujo
de clave derivado de HMAC-SHA256 en modo contador (encrypt-then-MAC). Si el
paquete ``cryptography`` está instalado se prefiere AES-256-GCM. Todo el
mecanismo funciona con la biblioteca estándar.

Este módulo no depende de PyQt6 ni de terceros obligatorios.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import io
import json
import lzma
import os
import stat
import struct
import tarfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

MAGIC = b"IFLAPP2\x00"
TRAILER_MAGIC = b"IFLAPPTR"
FORMAT_NAME = "iflapp"
FORMAT_VERSION = 2
HEADER_ALIGN = 4096
# Tope de la cabecera y tamaño de la firma hex que cierra la cola redundante.
_HEADER_LIMIT = 64 * 1024 * 1024
_TRAILER_SIGNATURE_LEN = 64
_TRAILER_SCAN_CHUNK = 64 * 1024
_FLAG_COMPRESSED = 0x01
_FLAG_ENCRYPTED = 0x02
_FLAG_SIGNED = 0x04

DEFAULT_SIGNING_KEY = b"Influent.iflapp.default.integrity.key"


class IflappError(ValueError):
    """Error de formato o de integridad de un contenedor ``.iflapp``."""


class IflappSignatureError(IflappError):
    """La firma o el HMAC de integridad no coincide."""


# --------------------------------------------------------------------------- #
# Utilidades internas
# --------------------------------------------------------------------------- #
def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _mapping(value) -> Dict:
    """Devuelve *value* si es un objeto JSON; si no, un diccionario vacío."""
    return value if isinstance(value, dict) else {}


def _int_or_default(value, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _require_int(value, what: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise IflappError(f"Cabecera .iflapp inválida: {what} debe ser numérico.") from exc


def _validate_header_shape(header: Dict) -> None:
    """Valida los tipos de los campos que el lector consume.

    La cabecera llega de un archivo externo: un ``manifest`` que no sea lista o
    un ``payload`` que no sea objeto reventaba con ``TypeError``/``AttributeError``
    en las propiedades y en ``--inspect``. Se rechazan con ``IflappError`` para
    que el diagnóstico sea legible.
    """
    if "format_version" in header:
        _require_int(header["format_version"], "format_version")
    for key in ("sections", "payload"):
        if key in header and not isinstance(header[key], dict):
            raise IflappError(f"Cabecera .iflapp inválida: {key!r} debe ser un objeto.")
    if "manifest" in header and not isinstance(header["manifest"], list):
        raise IflappError("Cabecera .iflapp inválida: 'manifest' debe ser una lista.")
    payload = header.get("payload")
    if isinstance(payload, dict):
        for field in ("offset", "size", "file_count", "raw_size"):
            if field in payload:
                _require_int(payload[field], f"payload.{field}")
    sections = header.get("sections")
    if isinstance(sections, dict):
        for name, section in sections.items():
            if not isinstance(section, dict):
                raise IflappError(
                    f"Cabecera .iflapp inválida: la sección {name!r} debe ser un objeto."
                )
            for field in ("offset", "size"):
                if field in section:
                    _require_int(section[field], f"sections.{name}.{field}")


def _parse_details_identity(details: bytes) -> Dict[str, str]:
    """Extrae la identidad de un ``details.xml`` ya leído de la cabecera.

    Tolera XML malformado: devuelve lo que pueda y nunca lanza, porque se usa
    en la ruta de lectura de cabecera que debe funcionar incluso con archivos
    parcialmente dañados.
    """
    if not details:
        return {}
    try:
        import xml.etree.ElementTree as ET

        root = ET.fromstring(details)
    except Exception:
        return {}
    out: Dict[str, str] = {}
    for child in root:
        tag = str(child.tag).split("}")[-1].strip().lower()
        text = (child.text or "").strip()
        if tag and text:
            out[tag] = text
    return out


def _as_bytes(value, *, what: str) -> bytes:
    """Normaliza un blob de cabecera: acepta ``bytes`` o una ruta a archivo.

    ``icon`` y ``details`` se documentan como bytes, pero desde la GUI es fácil
    pasar una ruta. Sin esta coerción el error sería un ``TypeError`` críptico
    en ``len(icon)``.
    """
    if value is None:
        return b""
    if isinstance(value, (bytes, bytearray)):
        return bytes(value)
    path = Path(value)
    if path.is_file():
        return path.read_bytes()
    raise IflappError(f"{what} debe ser bytes o una ruta existente: {value!r}")


def _align_up(value: int, alignment: int) -> int:
    if alignment <= 1:
        return value
    return ((value + alignment - 1) // alignment) * alignment


def _keystream(key: bytes, nonce: bytes, length: int) -> bytes:
    """Flujo de clave HMAC-SHA256 en modo contador (estándar, sin terceros).

    Cada bloque es ``HMAC-SHA256(key, nonce || counter_be64)``. Es un cifrado
    de flujo simétrico determinista; la confidencialidad se complementa con el
    HMAC de autenticación calculado por separado (encrypt-then-MAC).
    """
    blocks = bytearray()
    counter = 0
    while len(blocks) < length:
        blocks.extend(hmac.new(key, nonce + counter.to_bytes(8, "big"), hashlib.sha256).digest())
        counter += 1
    return bytes(blocks[:length])


def _xor(data: bytes, stream: bytes) -> bytes:
    return bytes(a ^ b for a, b in zip(data, stream))


def _derive_key(password: str, salt: bytes) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200_000, dklen=32)


def _try_aesgcm():
    try:  # pragma: no cover - depende del entorno
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM

        return AESGCM
    except Exception:
        return None


# --------------------------------------------------------------------------- #
# Modelo de cabecera
# --------------------------------------------------------------------------- #
@dataclass
class IflappHeader:
    """Cabecera legible sin descomprimir ni descifrar el payload."""

    raw: Dict
    icon: bytes = b""
    details: bytes = b""

    @property
    def format_version(self) -> int:
        return _int_or_default(self.raw.get("format_version"), 0)

    @property
    def compression(self) -> str:
        return str(_mapping(self.raw.get("payload")).get("compression", "none"))

    @property
    def encryption(self) -> str:
        return str(_mapping(self.raw.get("payload")).get("encryption", "none"))

    @property
    def manifest(self) -> List[Dict]:
        value = self.raw.get("manifest", [])
        return list(value) if isinstance(value, list) else []

    @property
    def file_count(self) -> int:
        payload = _mapping(self.raw.get("payload"))
        if "file_count" in payload:
            return _int_or_default(payload["file_count"], 0)
        return len(self.manifest)

    def identity(self) -> Dict[str, str]:
        """Identidad del paquete tomada de la cabecera (sin descompilar).

        Los campos planos de la cabecera tienen prioridad; si faltan (por
        ejemplo, cuando se empaquetó sin pasar ``identity``), se completan
        parseando el ``details.xml`` que viaja en claro en la cabecera. Así un
        lector puede mostrar la identidad real del paquete sin descifrar ni
        descomprimir nada.
        """
        fields = ("publisher", "app", "name", "version", "author", "platform", "correlationid")
        data = {key: str(self.raw.get(key, "") or "") for key in fields}
        data["created"] = str(self.raw.get("created", "") or "")
        data["generator"] = str(self.raw.get("generator", "") or "")
        # Los campos planos tienen prioridad; los que falten se completan con el
        # ``details.xml`` en claro. Antes bastaba con que hubiera un campo plano
        # para no completar el resto, y un paquete con identidad parcial
        # mostraba el autor vacío aunque lo declarara.
        for key, value in _parse_details_identity(self.details).items():
            if not data.get(key):
                data[key] = value
        return data

    def details_text(self) -> str:
        try:
            return self.details.decode("utf-8")
        except UnicodeDecodeError:
            return self.details.decode("latin-1", errors="replace")


# --------------------------------------------------------------------------- #
# Detección de formato
# --------------------------------------------------------------------------- #
def _is_non_regular(path: Path | str) -> bool:
    """True sólo si la ruta existe y no es un archivo normal.

    ``open()`` sobre un FIFO sin escritor espera indefinidamente, así que los
    lectores nunca deben abrirlo. Una ruta ausente o sin permiso devuelve False
    para que ``open()`` informe del motivo exacto.
    """
    try:
        return not stat.S_ISREG(os.stat(path).st_mode)
    except OSError:
        return False


def sniff_format(path: Path | str) -> str:
    """Devuelve ``iflapp2``, ``zip`` o ``unknown``."""
    if _is_non_regular(path):
        return "unknown"
    try:
        with open(path, "rb") as handle:
            head = handle.read(8)
            if head == MAGIC:
                return "iflapp2"
            if head[:2] == b"PK":
                return "zip"
            # La cabecera delantera puede estar dañada; la cola redundante
            # identifica el contenedor igual que ``read_iflapp_header()``.
            # Una ventana fija junto al final no la ve: el marcador queda
            # ``header_len + 68`` bytes antes del final y la cabecera está
            # alineada a 4 KiB.
            if _read_trailer(handle) is not None:
                return "iflapp2"
    except OSError:
        return "unknown"
    return "unknown"


def is_iflapp_v2(path: Path | str) -> bool:
    return sniff_format(path) == "iflapp2"


def is_valid_container(path: Path | str) -> bool:
    """Acepta el formato v2 y, por compatibilidad, el ZIP histórico."""
    return sniff_format(path) in ("iflapp2", "zip")


# --------------------------------------------------------------------------- #
# Empaquetado (payload TAR + compresión + cifrado)
# --------------------------------------------------------------------------- #
def _iter_package_files(package_dir: Path) -> Iterable[Tuple[Path, str]]:
    for root, dirs, files in os.walk(package_dir):
        dirs.sort()
        for name in sorted(files):
            full = Path(root) / name
            rel = full.relative_to(package_dir).as_posix()
            yield full, rel


def _build_payload(package_dir: Path) -> Tuple[bytes, List[Dict]]:
    """Empaqueta *package_dir* en un TAR y devuelve (bytes_tar, manifiesto)."""
    buffer = io.BytesIO()
    manifest: List[Dict] = []
    with tarfile.open(fileobj=buffer, mode="w", format=tarfile.PAX_FORMAT) as tar:
        for full, rel in _iter_package_files(package_dir):
            info = tar.gettarinfo(str(full), arcname=rel)
            info.uid = info.gid = 0
            info.uname = info.gname = ""
            info.mtime = 0
            try:
                with open(full, "rb") as handle:
                    tar.addfile(info, handle)
            except OSError as exc:
                raise IflappError(f"No se pudo leer {rel}: {exc}") from exc
            manifest.append(
                {
                    "path": rel,
                    "size": info.size,
                    "mode": int(info.mode),
                    "sha256": _sha256(full.read_bytes()),
                }
            )
    return buffer.getvalue(), manifest


def _compress(data: bytes, codec: str) -> bytes:
    if codec == "none":
        return data
    if codec == "lzma":
        return lzma.compress(data, format=lzma.FORMAT_ALONE, preset=6)
    raise IflappError(f"Códec de compresión no soportado: {codec!r}")


def _decompress(data: bytes, codec: str) -> bytes:
    if codec == "none":
        return data
    if codec == "lzma":
        try:
            return lzma.decompress(data, format=lzma.FORMAT_ALONE)
        except (lzma.LZMAError, EOFError) as exc:
            raise IflappError("El payload del paquete está dañado (LZMA inválido).") from exc
    raise IflappError(f"Códec de compresión no soportado: {codec!r}")


def _encrypt_payload(data: bytes, password: Optional[str]) -> Tuple[bytes, Dict]:
    if not password:
        return data, {"encryption": "none"}
    salt = os.urandom(16)
    nonce = os.urandom(12)
    key = _derive_key(password, salt)
    aes = _try_aesgcm()
    if aes is not None:
        sealed = aes(key).encrypt(nonce, data, None)
        return sealed, {
            "encryption": "aes-256-gcm",
            "kdf": "pbkdf2-sha256",
            "iterations": 200_000,
            "salt": base64.b64encode(salt).decode("ascii"),
            "nonce": base64.b64encode(nonce).decode("ascii"),
        }
    stream = _keystream(key, nonce, len(data))
    mac = hmac.new(key, nonce + data, hashlib.sha256).hexdigest()
    return _xor(data, stream), {
        "encryption": "hmac-sha256-ctr",
        "kdf": "pbkdf2-sha256",
        "iterations": 200_000,
        "salt": base64.b64encode(salt).decode("ascii"),
        "nonce": base64.b64encode(nonce).decode("ascii"),
        "mac": mac,
    }


def _decode_parameter(params: Dict, field: str) -> bytes:
    """Decodifica en base64 un parámetro de cifrado o lanza un error legible."""
    value = params.get(field)
    if not isinstance(value, str):
        raise IflappError("Parámetros de cifrado incompletos o inválidos.")
    try:
        return base64.b64decode(value)
    except ValueError as exc:
        raise IflappError("Parámetros de cifrado incompletos o inválidos.") from exc


def _decrypt_payload(data: bytes, password: Optional[str], params: Dict) -> bytes:
    mode = params.get("encryption", "none")
    if mode == "none":
        return data
    if not password:
        raise IflappError("El paquete está cifrado y no se proporcionó contraseña.")
    salt = _decode_parameter(params, "salt")
    nonce = _decode_parameter(params, "nonce")
    key = _derive_key(password, salt)
    if mode == "aes-256-gcm":
        aes = _try_aesgcm()
        if aes is None:
            raise IflappError("Se requiere el paquete 'cryptography' para abrir AES-256-GCM.")
        try:
            return aes(key).decrypt(nonce, data, None)
        except Exception as exc:
            # cryptography raises ``InvalidTag`` for a wrong password or a
            # tampered payload. Keep the public API independent of the
            # optional backend and expose the project's domain exception.
            raise IflappSignatureError(
                "La contraseña no es válida o el payload cifrado fue alterado."
            ) from exc
    if mode == "hmac-sha256-ctr":
        expected = params.get("mac")
        if not isinstance(expected, str):
            expected = ""
        actual = hmac.new(key, nonce + _xor(data, _keystream(key, nonce, len(data))), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, actual):
            raise IflappSignatureError("El MAC del payload cifrado no coincide.")
        return _xor(data, _keystream(key, nonce, len(data)))
    raise IflappError(f"Modo de cifrado no soportado: {mode!r}")


# --------------------------------------------------------------------------- #
# Firma
# --------------------------------------------------------------------------- #
def _canonical_signing_bytes(header: Dict, payload_digest: str) -> bytes:
    """Entrada de firma: cabecera sin el valor de firma + digest del payload."""
    trimmed = json.loads(json.dumps(header))
    sig = trimmed.get("sections", {}).get("signature")
    if isinstance(sig, dict):
        sig.pop("value", None)
    canonical = json.dumps(trimmed, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return canonical + b"\n" + payload_digest.encode("ascii")


def _sign(header: Dict, payload_digest: str, key: bytes) -> Dict:
    message = _canonical_signing_bytes(header, payload_digest)
    return {"alg": "hmac-sha256", "value": hmac.new(key, message, hashlib.sha256).hexdigest()}


def _verify(header: Dict, payload_digest: str, key: bytes) -> bool:
    sig = header.get("sections", {}).get("signature")
    if not isinstance(sig, dict) or sig.get("alg") != "hmac-sha256":
        return False
    expected = sig.get("value", "")
    actual = _sign(header, payload_digest, key)["value"]
    return hmac.compare_digest(expected, actual)


# --------------------------------------------------------------------------- #
# Escritura del contenedor
# --------------------------------------------------------------------------- #
def _header_payload(header: Dict) -> bytes:
    return json.dumps(header, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _build_header_blob(header: Dict, header_len: int) -> bytes:
    blob = _header_payload(header)
    if len(blob) > header_len:
        raise IflappError("La cabecera excede el tamaño reservado.")
    return blob + b" " * (header_len - len(blob))


def pack_iflapp(
    package_dir: Path | str,
    output_file: Path | str,
    *,
    icon: Optional[bytes] = None,
    icon_name: str = "app-icon.ico",
    details: Optional[bytes] = None,
    details_name: str = "details.xml",
    identity: Optional[Dict[str, str]] = None,
    compression: str = "lzma",
    password: Optional[str] = None,
    signing_key: bytes = DEFAULT_SIGNING_KEY,
    generator: str = "Influent Package Maker",
) -> Path:
    """Crea un ``.iflapp`` v2 a partir de *package_dir*."""
    package_dir = Path(package_dir)
    output_file = Path(output_file)
    if not package_dir.is_dir():
        raise IflappError(f"No existe la carpeta de paquete: {package_dir}")

    tar_bytes, manifest = _build_payload(package_dir)
    if not manifest:
        raise IflappError("El paquete está vacío; no se generó ningún .iflapp.")

    if details is None:
        candidate = package_dir / details_name
        if candidate.is_file():
            details = candidate.read_bytes()
    if icon is None:
        for candidate in (package_dir / "app" / icon_name, package_dir / icon_name):
            if candidate.is_file():
                icon = candidate.read_bytes()
                break
    icon = _as_bytes(icon, what="icon")
    details = _as_bytes(details, what="details")

    compressed = _compress(tar_bytes, compression)
    payload_bytes, enc_params = _encrypt_payload(compressed, password)
    payload_digest = _sha256(payload_bytes)

    meta = dict(identity or {})
    # Los campos que no vengan en la identidad explícita se completan con el
    # ``details.xml`` en claro, de modo que la cabecera siempre permita leer el
    # paquete sin descifrar. Una identidad parcial (p. ej. sin ``author``, como
    # la del propio repositorio) perdía esos campos.
    for key, value in _parse_details_identity(details).items():
        if not meta.get(key):
            meta[key] = value
    flags = 0
    if compression != "none":
        flags |= _FLAG_COMPRESSED
    if enc_params["encryption"] != "none":
        flags |= _FLAG_ENCRYPTED
    flags |= _FLAG_SIGNED

    header_len = HEADER_ALIGN
    header: Dict = {}
    for _ in range(8):
        sections_start = 8 + 4 + header_len
        icon_off = sections_start
        details_off = icon_off + len(icon)
        signature_off = details_off + len(details)
        payload_off = signature_off + 64  # firma hex sha256 = 64 bytes

        header = {  # type: ignore[assignment]
            "format": FORMAT_NAME,
            "format_version": FORMAT_VERSION,
            "generator": generator,
            "created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "flags": flags,
            "publisher": meta.get("publisher", ""),
            "app": meta.get("app", ""),
            "name": meta.get("name", ""),
            "version": meta.get("version", ""),
            "author": meta.get("author", ""),
            "platform": meta.get("platform", ""),
            "correlationid": meta.get("correlationid", ""),
            "sections": {
                "icon": {"name": icon_name, "offset": icon_off, "size": len(icon), "sha256": _sha256(icon)},
                "details": {
                    "name": details_name,
                    "offset": details_off,
                    "size": len(details),
                    "sha256": _sha256(details),
                },
                "signature": {"alg": "hmac-sha256", "offset": signature_off, "size": 64, "value": ""},
            },
            "payload": {
                "offset": payload_off,
                "size": len(payload_bytes),
                "sha256": payload_digest,
                "raw_size": len(tar_bytes),
                "compression": compression,
                "file_count": len(manifest),
                **enc_params,
            },
            "manifest": manifest,
        }
        # Reserva 64 caracteres más para la firma hex, que se escribe tras el
        # bucle; medir el JSON crudo permite ampliar antes de que lance.
        needed = len(_header_payload(header)) + 64
        if needed <= header_len:
            break
        header_len = _align_up(needed, HEADER_ALIGN)
    else:
        raise IflappError("La cabecera no cabe ni ampliada.")

    signature = _sign(header, payload_digest, signing_key)
    header["sections"]["signature"]["value"] = signature["value"]
    header_blob = _build_header_blob(header, header_len)

    output_file.parent.mkdir(parents=True, exist_ok=True)
    with open(output_file, "wb") as handle:
        handle.write(MAGIC)
        handle.write(struct.pack("<I", header_len))
        handle.write(header_blob)
        handle.write(icon)
        handle.write(details)
        handle.write(signature["value"].encode("ascii"))
        handle.write(payload_bytes)
        # Cola redundante: permite recuperar la cabecera aunque la parte
        # delantera se corrompa (resistencia a daño parcial).
        handle.write(TRAILER_MAGIC)
        handle.write(struct.pack("<I", header_len))
        handle.write(header_blob)
        handle.write(signature["value"].encode("ascii"))
    return output_file


# --------------------------------------------------------------------------- #
# Lectura de cabecera (sin descomprimir ni descifrar)
# --------------------------------------------------------------------------- #
def read_iflapp_header(path: Path | str, *, include_blobs: bool = True) -> IflappHeader:
    """Lee la cabecera y devuelve icono y metadatos sin tocar el payload."""
    path = Path(path)
    if _is_non_regular(path):
        raise IflappError(f"No es un archivo regular: {path}")
    with open(path, "rb") as handle:
        magic = handle.read(len(MAGIC))
        if magic == MAGIC:
            raw_len = handle.read(4)
            if len(raw_len) != 4:
                raise IflappError("Cabecera .iflapp truncada.")
            (header_len,) = struct.unpack("<I", raw_len)
            if header_len <= 0 or header_len > _HEADER_LIMIT:
                raise IflappError("Longitud de cabecera inválida.")
            blob = handle.read(header_len)
            if len(blob) != header_len:
                raise IflappError("Cabecera .iflapp truncada.")
        else:
            # Recuperación: la cabecera delantera está dañada; usar la cola.
            trailer = _read_trailer(handle)
            if trailer is None:
                raise IflappError("El archivo no es un contenedor .iflapp v2.")
            header_len, blob = trailer
        try:
            header = json.loads(blob.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise IflappError(f"Cabecera JSON corrupta: {exc}") from exc
        if not isinstance(header, dict):
            raise IflappError("Cabecera .iflapp inválida: se esperaba un objeto JSON.")
        _validate_header_shape(header)

        icon = details = b""
        if include_blobs:
            icon = _read_section(handle, header, "icon")
            details = _read_section(handle, header, "details")
    return IflappHeader(raw=header, icon=icon, details=details)


def _read_trailer(handle) -> Optional[Tuple[int, bytes]]:
    """Localiza la cabecera redundante al final del contenedor.

    El bloque es ``MAGIC + longitud + cabecera + firma``, así que el magic queda
    a ``longitud + 76`` bytes del final: con la cabecera alineada a 4 KiB nunca
    entra en una ventana fija de 256 bytes. Se busca hacia atrás y se valida que
    la longitud declarada encaje con el final del archivo, de modo que un
    ``IFLAPPTR`` dentro del manifiesto no se confunda con el marcador.
    """
    handle.seek(0, os.SEEK_END)
    total = handle.tell()
    overhead = len(TRAILER_MAGIC) + 4 + _TRAILER_SIGNATURE_LEN
    if total < overhead:
        return None
    lowest = max(0, total - _HEADER_LIMIT - overhead)
    end = total
    while end > lowest:
        start = max(lowest, end - _TRAILER_SCAN_CHUNK)
        handle.seek(start)
        window = handle.read(end - start)
        index = window.rfind(TRAILER_MAGIC)
        while index >= 0:
            length_at = start + index + len(TRAILER_MAGIC)
            if length_at + 4 + _TRAILER_SIGNATURE_LEN <= total:
                handle.seek(length_at)
                raw_len = handle.read(4)
                if len(raw_len) == 4:
                    (header_len,) = struct.unpack("<I", raw_len)
                    if (
                        0 < header_len <= _HEADER_LIMIT
                        and length_at + 4 + header_len + _TRAILER_SIGNATURE_LEN
                        == total
                    ):
                        blob = handle.read(header_len)
                        if len(blob) == header_len:
                            return header_len, blob
            index = window.rfind(TRAILER_MAGIC, 0, index)
        if start <= lowest:
            break
        end = start + len(TRAILER_MAGIC) - 1
    return None


def _read_section(handle, header: Dict, key: str) -> bytes:
    sections = header.get("sections")
    if not isinstance(sections, dict):
        return b""
    section = sections.get(key)
    if not isinstance(section, dict):
        return b""
    try:
        size = int(section.get("size", 0))
        offset = int(section.get("offset", 0))
    except (TypeError, ValueError, OverflowError) as exc:
        raise IflappError(f"Sección {key!r} inválida.") from exc
    if offset < 0 or size < 0:
        raise IflappError(f"Sección {key!r} inválida: desplazamiento o tamaño negativo.")
    if size == 0:
        return b""
    handle.seek(0, os.SEEK_END)
    total = handle.tell()
    if offset + size > total:
        raise IflappError(f"La sección {key!r} excede el tamaño del archivo.")
    handle.seek(offset)
    data = handle.read(size)
    if len(data) != size:
        raise IflappError(f"La sección {key!r} está truncada.")
    expected = section.get("sha256")
    if expected and _sha256(data) != expected:
        raise IflappError(f"La sección {key!r} no coincide con su digest.")
    return data


def _payload_bounds(handle, header: Dict) -> Tuple[Dict, int, int]:
    """Valida que el payload declarado quepa en el archivo y devuelve sus datos."""
    payload = header.get("payload")
    if not isinstance(payload, dict):
        raise IflappError("Cabecera .iflapp inválida: 'payload' debe ser un objeto.")
    offset = _require_int(payload.get("offset", 0), "payload.offset")
    size = _require_int(payload.get("size", 0), "payload.size")
    if offset < 0 or size < 0:
        raise IflappError("Cabecera .iflapp inválida: el payload tiene límites negativos.")
    handle.seek(0, os.SEEK_END)
    total = handle.tell()
    if offset + size > total:
        raise IflappError("El payload declarado excede el tamaño del archivo.")
    return payload, offset, size


def _front_header_bytes(handle) -> Optional[bytes]:
    """Cabecera delantera cruda; ``None`` si no se puede leer."""
    handle.seek(0)
    if handle.read(len(MAGIC)) != MAGIC:
        return None
    raw_len = handle.read(4)
    if len(raw_len) != 4:
        return None
    (header_len,) = struct.unpack("<I", raw_len)
    if header_len <= 0 or header_len > _HEADER_LIMIT:
        return None
    blob = handle.read(header_len)
    return blob if len(blob) == header_len else None


def _check_trailer(handle, payload_end: int, header: Dict) -> None:
    """Comprueba que la cola redundante sea una copia de la cabecera principal.

    La cola repite cabecera y firma para poder recuperar el contenedor cuando
    la parte delantera se daña, pero quedaba fuera del digest del payload y del
    HMAC: un byte cambiado en los últimos KB, o un bloque de bytes añadido al
    final, pasaba ``verify_iflapp()`` sin aviso.
    """
    handle.seek(0, os.SEEK_END)
    total = handle.tell()
    trailer = _read_trailer(handle)
    if trailer is None:
        if total != payload_end:
            raise IflappError(
                "El paquete tiene datos después del payload que no forman una cola válida."
            )
        return
    header_len, trailer_blob = trailer
    expected = len(TRAILER_MAGIC) + 4 + header_len + _TRAILER_SIGNATURE_LEN
    if total != payload_end + expected:
        raise IflappError("El paquete tiene datos entre el payload y la cola.")
    front_blob = _front_header_bytes(handle)
    if front_blob is None:
        # Cabecera delantera dañada: la cola es la única fuente y su firma se
        # comprueba con el HMAC, igual que la delantera.
        return
    if front_blob != trailer_blob:
        raise IflappSignatureError(
            "La cabecera redundante no coincide con la principal."
        )
    signature = str(
        _mapping(_mapping(header.get("sections")).get("signature")).get("value") or ""
    ).encode("ascii", "replace")
    handle.seek(total - _TRAILER_SIGNATURE_LEN)
    if signature and handle.read(_TRAILER_SIGNATURE_LEN) != signature:
        raise IflappSignatureError(
            "La firma de la cola redundante no coincide con la principal."
        )


def verify_iflapp(path: Path | str, *, signing_key: bytes = DEFAULT_SIGNING_KEY) -> Dict:
    """Verifica estructura, digests y firma sin extraer el payload."""
    path = Path(path)
    # ``include_blobs=True`` lee icono y ``details.xml`` de la cabecera (van en
    # claro, no son el payload), de modo que la identidad se puede reconstruir
    # aun cuando el empaquetador no escribió los campos planos.
    header = read_iflapp_header(path, include_blobs=True)
    with open(path, "rb") as handle:
        payload, payload_off, payload_size = _payload_bounds(handle, header.raw)
        handle.seek(payload_off)
        payload_bytes = handle.read(payload_size)
        digest = _sha256(payload_bytes)
        if digest != payload.get("sha256"):
            raise IflappError("El digest del payload no coincide.")
        signed = _verify(header.raw, digest, signing_key)
        if not signed:
            raise IflappSignatureError("La firma del paquete no es válida.")
        # Después del digest y del HMAC: así el daño en el payload se reporta
        # con su propio mensaje y esta comprobación sólo señala la cola.
        _check_trailer(handle, payload_off + payload_size, header.raw)
    return {
        "valid": True,
        "signed": signed,
        "format_version": header.format_version,
        "file_count": header.file_count,
        "identity": header.identity(),
        "payload_size": payload_size,
        "raw_size": _int_or_default(payload.get("raw_size", 0), 0),
        "compression": header.compression,
        "encryption": header.encryption,
    }


# --------------------------------------------------------------------------- #
# Extracción
# --------------------------------------------------------------------------- #
def _safe_member_target(destination: Path, member_name: str) -> Path:
    normalized = member_name.replace("\\", "/")
    if not normalized or normalized == ".":
        return destination
    if normalized.startswith("/") or (len(normalized) >= 2 and normalized[0].isalpha() and normalized[1] == ":"):
        raise IflappError(f"Ruta absoluta no permitida: {member_name!r}")
    parts = [part for part in normalized.split("/") if part not in ("", ".")]
    if any(part == ".." for part in parts):
        raise IflappError(f"Path traversal detectado: {member_name!r}")
    target = destination.joinpath(*parts)
    try:
        target.resolve().relative_to(destination)
    except ValueError as exc:
        raise IflappError(f"La entrada escapa del destino: {member_name!r}") from exc
    return target


def read_iflapp_payload(path: Path | str, *, password: Optional[str] = None) -> bytes:
    """Devuelve el TAR descomprimido (y descifrado si aplica) en memoria."""
    path = Path(path)
    header = read_iflapp_header(path, include_blobs=False)
    with open(path, "rb") as handle:
        payload, payload_off, payload_size = _payload_bounds(handle, header.raw)
        handle.seek(payload_off)
        stored = handle.read(payload_size)
    if payload.get("sha256") and _sha256(stored) != payload["sha256"]:
        raise IflappError("El digest del payload no coincide.")
    decrypted = _decrypt_payload(stored, password, payload)
    return _decompress(decrypted, payload.get("compression", "none"))


def extract_iflapp(
    path: Path | str,
    destination: Path | str,
    *,
    password: Optional[str] = None,
    verify_signature: bool = True,
    signing_key: bytes = DEFAULT_SIGNING_KEY,
) -> List[Path]:
    """Extrae un ``.iflapp`` v2 (o ZIP histórico) en *destination*."""
    path = Path(path)
    fmt = sniff_format(path)
    if fmt == "zip":
        return _extract_legacy_zip(path, destination)
    if fmt != "iflapp2":
        raise IflappError(f"Formato de contenedor no reconocido: {path}")

    if verify_signature:
        verify_iflapp(path, signing_key=signing_key)

    destination_path = Path(destination)
    destination_path.mkdir(parents=True, exist_ok=True)
    destination_path = destination_path.resolve()

    tar_bytes = read_iflapp_payload(path, password=password)
    try:
        with tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r") as tar:
            return _extract_tar_members(tar, destination_path)
    except tarfile.TarError as exc:
        raise IflappError("El contenido del paquete está dañado (TAR inválido).") from exc


def _extract_tar_members(tar: tarfile.TarFile, destination_path: Path) -> List[Path]:
    """Vuelca los miembros regulares del TAR validando enlaces y rutas."""
    extracted: List[Path] = []
    for member in tar.getmembers():
        if member.issym() or member.islnk():
            raise IflappError(f"Enlaces no permitidos en el paquete: {member.name!r}")
        if not (member.isfile() or member.isdir()):
            continue
        target = _safe_member_target(destination_path, member.name)
        if member.isdir():
            target.mkdir(parents=True, exist_ok=True)
            extracted.append(target)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        source = tar.extractfile(member)
        if source is None:
            continue
        with target.open("wb") as output:
            output.write(source.read())
        mode = member.mode & 0o777
        if mode:
            try:
                os.chmod(target, mode)
            except OSError:
                pass
        extracted.append(target)
    return extracted


def _extract_legacy_zip(path: Path, destination: Path | str) -> List[Path]:
    """Compatibilidad: extrae el ZIP histórico con las salvaguardas de lib.safe_zip."""
    import zipfile

    from lib.safe_zip import safe_extract_zip

    try:
        with zipfile.ZipFile(path, "r") as archive:
            return safe_extract_zip(archive, destination)
    except zipfile.BadZipFile as exc:
        raise IflappError("El ZIP histórico del paquete está dañado.") from exc


def list_iflapp(path: Path | str) -> List[Dict]:
    """Lista el contenido usando sólo la cabecera (sin descomprimir)."""
    path = Path(path)
    if sniff_format(path) == "zip":
        import zipfile

        try:
            with zipfile.ZipFile(path, "r") as archive:
                return [
                    {"path": info.filename, "size": info.file_size}
                    for info in archive.infolist()
                ]
        except zipfile.BadZipFile as exc:
            raise IflappError("El ZIP histórico del paquete está dañado.") from exc
    header = read_iflapp_header(path, include_blobs=False)
    return header.manifest


def export_header_assets(path: Path | str, out_dir: Path | str) -> Dict[str, Optional[str]]:
    """Extrae sólo el icono y los detalles leídos de la cabecera."""
    out = Path(out_dir)
    written: Dict[str, Optional[str]] = {"icon": None, "details": None}
    try:
        header = read_iflapp_header(path)
        sections = _mapping(header.raw.get("sections"))
        icon_name = Path(str(_mapping(sections.get("icon")).get("name", "app-icon.ico"))).name
        details_name = Path(str(_mapping(sections.get("details")).get("name", "details.xml"))).name
        out.mkdir(parents=True, exist_ok=True)
        if header.icon:
            icon_path = out / (icon_name or "app-icon.ico")
            icon_path.write_bytes(header.icon)
            written["icon"] = str(icon_path)
        if header.details:
            details_path = out / (details_name or "details.xml")
            details_path.write_bytes(header.details)
            written["details"] = str(details_path)
    except OSError as exc:
        raise IflappError(f"No se pudieron exportar los recursos de la cabecera: {exc}") from exc
    return written
