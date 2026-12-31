"""Integración con el shell nativo del SO para paquetes ``.iflapp`` / ``.asksome``.

Expone, sin descifrar ni descomprimir el payload, la información que el sistema
operativo necesita para mostrar metadatos y vistas previas de iconos al pasar el
cursor (hover) y en el panel de propiedades:

* :func:`package_info` — identidad, formato y recuento de ficheros de la cabecera.
* :func:`export_icon_preview` — vuelca el icono a PNG para el *thumbnailer*.
* :func:`install_shell_integration` — registra la asociación de tipo MIME y el
  generador de miniaturas (``.thumbnailer`` en freedesktop, ``.reg`` en Windows).

Todo el módulo es puro salvo la escritura de los ficheros de integración, de modo
que es verificable sin GUI ni red.
"""
from __future__ import annotations

import base64
import binascii
import shlex
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence
from urllib.parse import unquote, urlsplit
from xml.sax.saxutils import escape

from lib import xdg_paths

IFLAPP_MIME = "application/x-iflapp"
ASKSOME_MIME = "application/x-asksome"
MIME_TYPES = (IFLAPP_MIME, ASKSOME_MIME)

#: Tipo MIME, patrón de archivo y descripción de cada formato de paquete.
MIME_ENTRIES = (
    (IFLAPP_MIME, "*.iflapp", "Paquete Fluthin (.iflapp)"),
    (ASKSOME_MIME, "*.asksome", "Extensión Fluthin (.asksome)"),
)

MIME_PACKAGE_NAME = "packagemaker.xml"
MIME_ICON = "application-x-executable"

THUMBNAILER_ENTRY_NAME = "packagemaker.thumbnailer"
THUMBNAILER_RUNNER_NAME = "packagemaker-thumbnailer"


def _read_head(path: Path, size: int = 16) -> bytes:
    """Lee sólo el principio del archivo.

    ``Path.read_bytes()[:16]`` cargaba el paquete entero en memoria: con un
    ``.iflapp`` de cientos de MB el *hover* del escritorio y el generador de
    miniaturas reservaban ese tamaño sólo para mirar la firma.
    """
    with path.open("rb") as handle:
        return handle.read(size)


def detect_kind(path: Path | str) -> str:
    """Devuelve ``"iflapp"``, ``"asksome"`` o ``"unknown"`` según la cabecera."""
    target = Path(path)
    if not target.is_file():
        return "unknown"
    data = _read_head(target)
    if data.startswith(b"ASKSOME1\x00"):
        return "asksome"
    if data.startswith(b"IFLAPP"):
        return "iflapp"
    return "unknown"


def _decoded_icon(header: Dict) -> Optional[bytes]:
    encoded = header.get("icon")
    if not isinstance(encoded, str) or not encoded:
        return None
    try:
        return base64.b64decode(encoded)
    except (binascii.Error, ValueError):
        return None


def _asksome_header(path: Path) -> Dict:
    from lib.blindcubeEngine.asksome_format import read_asksome_header

    return read_asksome_header(path)


def _iflapp_reader(path: Path):
    from lib.blindcubeEngine.iflapp_reader import IflappReader

    return IflappReader(path)


def package_info(path: Path | str) -> Dict:
    """Resumen de cabecera listo para el panel de propiedades del SO.

    No descifra el payload: para ``.asksome`` cifrado la información sigue
    disponible porque la cabecera va en claro.
    """
    target = Path(path).resolve()
    kind = detect_kind(target)
    if kind == "unknown":
        raise ValueError(f"No es un paquete .iflapp/.asksome: {target}")

    if kind == "iflapp":
        info = _iflapp_reader(target).info()
        return {
            "path": str(target),
            "kind": "iflapp",
            "format": info.format,
            "format_version": info.format_version,
            "compression": info.compression,
            "encryption": info.encryption,
            "file_count": info.file_count,
            "icon_bytes": info.icon_bytes,
            "identity": dict(info.identity),
            "mime_type": IFLAPP_MIME,
        }

    header = _asksome_header(target)
    metadata = dict(header.get("metadata", {}))
    icon = _decoded_icon(header) or b""
    identity = {
        key: str(metadata.get(key, "") or "")
        for key in (
            "publisher",
            "app",
            "name",
            "version",
            "author",
            "platform",
            "signer",
        )
    }
    return {
        "path": str(target),
        "kind": "asksome",
        "format": header.get("format", "asksome"),
        "format_version": header.get("format_version", 1),
        "compression": header.get("compression", ""),
        "encryption": header.get("encryption", "none"),
        "file_count": len(header.get("manifest", [])),
        "icon_bytes": len(icon),
        "identity": identity,
        "mime_type": ASKSOME_MIME,
    }


def package_summary(path: Path | str) -> str:
    """Resumen legible de un paquete, para el diálogo «Paquete Abierto».

    Usa :func:`package_info`, así que sirve para ``.iflapp`` y ``.asksome`` con
    la misma lectura de cabecera. Antes el diálogo sólo entendía ``.iflapp`` y
    el doble clic en un ``.asksome`` acababa en un error.
    """
    info = package_info(path)
    ident = info.get("identity") or {}
    return "\n".join(
        [
            f"Paquete    : {info['path']}",
            f"Formato    : {info['format']} v{info['format_version']} "
            f"({info['compression']}/{info['encryption']})",
            f"Publisher  : {ident.get('publisher', '')}",
            f"App        : {ident.get('app', '')} ({ident.get('name', '')})",
            f"Version    : {ident.get('version', '')}",
            f"Autor      : {ident.get('author', '')}",
            f"Plataforma : {ident.get('platform', '')}",
            f"Icono      : {info['icon_bytes']} bytes",
            f"Archivos   : {info['file_count']}",
        ]
    )


def icon_bytes(path: Path | str) -> Optional[bytes]:
    """Devuelve los bytes del icono de la cabecera, o ``None`` si no hay."""
    target = Path(path)
    kind = detect_kind(target)
    if kind == "iflapp":
        return _iflapp_reader(target).icon_bytes()
    if kind == "asksome":
        return _decoded_icon(_asksome_header(target))
    return None


def export_icon_preview(
    path: Path | str,
    out_dir: Path | str,
    *,
    size: int = 256,
    destination: Optional[Path | str] = None,
) -> Optional[Path]:
    """Vuelca el icono a PNG en ``out_dir`` para el generador de miniaturas.

    Con ``destination`` escribe exactamente en esa ruta (el protocolo de
    thumbnailers de freedesktop impone el archivo de salida); sin ella usa
    ``<paquete>-<tamaño>.png`` dentro de ``out_dir``.

    Requiere Pillow para redimensionar; sin él, si el icono ya es PNG se copia
    tal cual y en cualquier otro caso se devuelve ``None``.
    """
    data = icon_bytes(path)
    if not data:
        return None
    if destination is None:
        target = Path(out_dir)
        target.mkdir(parents=True, exist_ok=True)
        destination = target / f"{Path(path).stem}-{size}.png"
    else:
        destination = Path(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)
    is_png = data[:8] == b"\x89PNG\r\n\x1a\n"
    try:
        from io import BytesIO

        from PIL import Image

        with Image.open(BytesIO(data)) as image:
            image.convert("RGBA").resize((size, size)).save(destination, "PNG")
        return destination
    except (ImportError, OSError, ValueError):
        # Sin Pillow, o icono no reconocido: sólo se puede reenviar si ya es PNG.
        if is_png:
            destination.write_bytes(data)
            return destination
        return None


def _is_frozen() -> bool:
    """``True`` cuando el programa corre como ejecutable compilado."""
    return bool(getattr(sys, "frozen", False)) or "__compiled__" in globals()


def app_command(
    *,
    executable: Optional[str] = None,
    script: Optional[Path | str] = None,
    frozen: Optional[bool] = None,
) -> List[str]:
    """Orden real que arranca la aplicación desde este mismo programa.

    En un build compilado (PyInstaller/Nuitka) es el binario; desde el árbol de
    fuentes es el intérprete actual con ``packagemaker.py``. El ``.desktop`` y
    el lanzador de miniaturas declaraban ``packagemaker``, un programa que no
    existe, así que ninguno de los dos arrancaba la aplicación.
    """
    if frozen is None:
        frozen = _is_frozen()
    executable = executable or sys.executable
    if frozen:
        return [str(executable)]
    if script is None:
        script = Path(__file__).resolve().parent.parent / "packagemaker.py"
    return [str(executable), str(script)]


# Caracteres que la especificación Desktop Entry obliga a citar en ``Exec``.
_DESKTOP_RESERVED = frozenset(' \t\n"\'\\><~|&;$*?#()`')


def _desktop_quote(argument: str, *, field_codes: bool = True) -> str:
    if field_codes:
        argument = argument.replace("%", "%%")
    if argument and not (set(argument) & _DESKTOP_RESERVED):
        return argument
    escaped = (
        argument.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("`", "\\`")
        .replace("$", "\\$")
    )
    return f'"{escaped}"'


def desktop_exec(command: Sequence[str]) -> str:
    """``Exec=`` de una orden, con cada argumento citado según la especificación."""
    return " ".join(_desktop_quote(str(part)) for part in command)


def _runner_script(command: Sequence[str]) -> str:
    line = " ".join(shlex.quote(str(part)) for part in command)
    return f'#!/bin/sh\nexec {line} --thumbnail "$@"\n'


def thumbnailer_files(directory: Path | str) -> List[Path]:
    """Las dos rutas que escribe :func:`write_thumbnailer` (entrada y lanzador)."""
    directory = Path(directory)
    return [
        directory / THUMBNAILER_ENTRY_NAME,
        directory / THUMBNAILER_RUNNER_NAME,
    ]


def write_thumbnailer(
    directory: Path | str,
    *,
    command: Optional[Sequence[str]] = None,
) -> Path:
    """Escribe un ``.thumbnailer`` de freedesktop que genera PNG de 256 px.

    ``command`` es la orden real de la aplicación (por omisión,
    :func:`app_command`); el lanzador la ejecuta con ``--thumbnail``, así que el
    binario compilado y el árbol de fuentes usan la misma vía.
    """
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    command = list(command) if command is not None else app_command()
    if not command:
        raise ValueError("command vacío")
    runner = directory / THUMBNAILER_RUNNER_NAME
    runner.write_text(_runner_script(command), encoding="utf-8")
    runner.chmod(0o755)
    thumbnailer = directory / THUMBNAILER_ENTRY_NAME
    thumbnailer.write_text(
        "[Thumbnailer Entry]\n"
        f"TryExec={_desktop_quote(command[0], field_codes=False)}\n"
        f"Exec={desktop_exec([str(runner)])} %i %o %s\n"
        f"MimeType={';'.join(MIME_TYPES)};\n",
        encoding="utf-8",
    )
    return thumbnailer


def write_desktop_entry(
    directory: Path | str,
    *,
    exec_cmd: str,
    icon: str = "application-x-executable",
    name: str = "PackageMaker Package",
    open_flag: str = "--open-package",
) -> Path:
    """Escribe un ``.desktop`` que asocia los tipos MIME de los paquetes.

    El paquete se entrega a la acción ``--open-package`` (``open_flag``), no
    como argumento suelto: ``argparse`` lo tomaba por un subcomando, así que el
    doble clic terminaba con el uso y el código 2 sin abrir nada.
    """
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    entry = directory / "packagemaker-package.desktop"
    action = f"{open_flag} " if open_flag else ""
    entry.write_text(
        "[Desktop Entry]\n"
        "Type=Application\n"
        f"Name={name}\n"
        f"Exec={exec_cmd} {action}%f\n"
        f"Icon={icon}\n"
        f"MimeType={';'.join(MIME_TYPES)};\n"
        "NoDisplay=true\n"
        "Terminal=false\n",
        encoding="utf-8",
    )
    return entry


def render_mime_xml(*, icon: str = MIME_ICON) -> str:
    """Paquete ``shared-mime-info`` que enseña al escritorio los dos formatos.

    Un ``.desktop`` con ``MimeType=`` no crea la asociación: el gestor de
    archivos deduce el tipo por las reglas ``glob`` de la base MIME. Sin este
    archivo, ``--install-shell-integration`` escribía el lanzador y el
    generador de miniaturas, pero ``.iflapp`` y ``.asksome`` seguían siendo
    ``application/octet-stream`` y el doble clic no abría nada.
    """
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<mime-info xmlns="http://www.freedesktop.org/standards/shared-mime-info">',
    ]
    for mime, pattern, comment in MIME_ENTRIES:
        lines += [
            f'  <mime-type type="{escape(mime)}">',
            f"    <comment>{escape(comment)}</comment>",
            f'    <glob pattern="{escape(pattern)}"/>',
            f'    <icon name="{escape(icon)}"/>',
            "  </mime-type>",
        ]
    lines.append("</mime-info>")
    return "\n".join(lines) + "\n"


def write_mime_package(directory: Path | str, *, icon: str = MIME_ICON) -> Path:
    """Escribe el paquete MIME en *directory* (``mime/packages``) y lo devuelve."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / MIME_PACKAGE_NAME
    target.write_text(render_mime_xml(icon=icon), encoding="utf-8")
    return target


def _reg_string(value: str) -> str:
    """Valor de texto de un ``.reg``, con las barras y comillas escapadas."""
    escaped = str(value).replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def _windows_open_command(command: Sequence[str]) -> str:
    """Orden de ``shell\\open\\command``; Explorer sustituye ``%1`` por la ruta."""
    parts = []
    for part in command:
        text = str(part)
        if any(char in text for char in " \t"):
            text = f'"{text}"'
        parts.append(text)
    return " ".join(parts) + ' --open-package "%1"'


def _registry_scaffold(command: Sequence[str] = ()) -> str:
    """Plantilla ``.reg`` con el tipo MIME, el icono real y la orden de apertura.

    Antes sólo declaraba la extensión y un ``DefaultIcon`` igual a ``%1``, que
    no es una ruta: Explorer mostraba el icono genérico y el doble clic no
    abría el paquete porque no existía ``shell\\open\\command``.
    """
    lines = ["Windows Registry Editor Version 5.00", ""]
    executable = str(command[0]) if command else ""
    for mime, _pattern, description in MIME_ENTRIES:
        extension = _pattern.lstrip("*")
        lines += [
            f"[HKEY_CLASSES_ROOT\\{extension}]",
            f"@={_reg_string(mime)}",
            f'"Content Type"={_reg_string(mime)}',
            "",
            f"[HKEY_CLASSES_ROOT\\{mime}]",
            f"@={_reg_string(description)}",
            "",
        ]
        if executable:
            lines += [
                f"[HKEY_CLASSES_ROOT\\{mime}\\DefaultIcon]",
                f"@={_reg_string(executable + ',0')}",
                "",
                f"[HKEY_CLASSES_ROOT\\{mime}\\shell\\open]",
                f"@={_reg_string('Abrir con Influent Package Maker')}",
                "",
                f"[HKEY_CLASSES_ROOT\\{mime}\\shell\\open\\command]",
                f"@={_reg_string(_windows_open_command(command))}",
                "",
            ]
    return "\n".join(lines) + "\n"


def install_shell_integration(
    *,
    target_dir: Optional[Path | str] = None,
    platform_name: Optional[str] = None,
    command: Optional[Sequence[str]] = None,
) -> Dict[str, List[str]]:
    """Registra la integración del shell y devuelve las rutas escritas.

    En Linux/macOS (freedesktop) escribe el paquete MIME con los dos tipos, el
    ``.thumbnailer`` y el ``.desktop``; en Windows genera un ``.reg`` para
    importar manualmente. Nunca lanza si el directorio destino no se puede
    escribir: informa en la lista ``skipped``. ``command`` es la orden real de
    la aplicación (por omisión, :func:`app_command`); antes se escribía
    ``packagemaker``, que no existe.
    """
    platform_name = platform_name or sys.platform
    command = list(command) if command is not None else app_command()
    written: List[str] = []
    skipped: List[str] = []

    if platform_name.startswith("win"):
        directory = Path(target_dir) if target_dir else Path.cwd()
        try:
            directory.mkdir(parents=True, exist_ok=True)
            reg = directory / "packagemaker-shell.reg"
            reg.write_text(_registry_scaffold(command), encoding="utf-16")
            written.append(str(reg))
        except OSError as exc:
            skipped.append(f"{directory}: {exc}")
        return {"written": written, "skipped": skipped}

    base = Path(target_dir) if target_dir else xdg_paths.data_home()
    try:
        written.append(str(write_mime_package(base / "mime" / "packages")))
        write_thumbnailer(base / "thumbnailers", command=command)
        written.extend(str(path) for path in thumbnailer_files(base / "thumbnailers"))
        desktop = write_desktop_entry(
            base / "applications",
            exec_cmd=desktop_exec(command),
        )
        written.append(str(desktop))
    except OSError as exc:
        skipped.append(f"{base}: {exc}")
    return {"written": written, "skipped": skipped}


def _local_path(value: str) -> Optional[Path]:
    """Ruta local de un argumento del generador de miniaturas.

    El protocolo de freedesktop pasa ``%i`` y ``%o`` como URIs (``file://…``),
    no como rutas. Tratarlas como rutas hacía que ``Path("file:///…").is_file()``
    fuera falso y el generador devolviera 1 siempre, así que el escritorio no
    mostraba ninguna vista previa. Un URI remoto no se puede leer en local.
    """
    parsed = urlsplit(str(value or ""))
    if parsed.scheme == "file":
        if parsed.netloc not in ("", "localhost"):
            return None
        return Path(unquote(parsed.path))
    # Una unidad de Windows (``C:\…``) parece un esquema de una letra.
    if len(parsed.scheme) > 1:
        return None
    return Path(str(value or ""))


def thumbnail_main(argv: List[str]) -> int:
    """Entrada del generador de miniaturas: ``--thumbnail IN OUT SIZE``."""
    if len(argv) < 3:
        print("uso: -m lib.native_shell --thumbnail IN OUT SIZE", file=sys.stderr)
        return 2
    source = _local_path(argv[0])
    try:
        size = int(argv[2])
    except (IndexError, ValueError):
        size = 256
    destination = _local_path(argv[1])
    if source is None or destination is None:
        return 1
    try:
        png = export_icon_preview(
            source, destination.parent, size=size, destination=destination
        )
        if not png:
            return 1
    except (ValueError, OSError):
        return 1
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "--thumbnail":
        raise SystemExit(thumbnail_main(args[1:]))
    if args and args[0] == "--info":
        import json

        if len(args) < 2:
            print("uso: -m lib.native_shell --info FILE", file=sys.stderr)
            raise SystemExit(2)
        try:
            payload = package_info(args[1])
        except (ValueError, OSError) as exc:
            print(f"[ERROR] {exc}", file=sys.stderr)
            raise SystemExit(1)
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        raise SystemExit(0)
    print("uso: -m lib.native_shell --thumbnail IN OUT SIZE | --info FILE", file=sys.stderr)
    raise SystemExit(2)
