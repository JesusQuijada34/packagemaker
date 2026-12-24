# -*- coding: utf-8 -*-
"""Aplicación del icono elegido a un proyecto recién creado.

La página Crear copiaba el archivo elegido tal cual sobre ``app/app-icon.ico``.
Un PNG o un JPG (ruta escrita a mano en el campo o descargada por URL) quedaba
con extensión ICO, así que el contenedor ``.iflapp`` embebía como icono unos
bytes que el shell no puede pintar y Windows mostraba el icono genérico
(R-5c1a9e42). Aquí se normaliza: el ICO se copia y cualquier otra imagen se
guarda como PNG y se convierte a un ICO real de varios tamaños.

La decisión se toma por el **contenido**, nunca por la extensión (R-3d7e5a94):
un archivo que no es una imagen no se escribe en el proyecto y la escritura
pasa por un temporal con ``os.replace`` para no dejar restos ni pisar el icono
de la plantilla.
"""

from __future__ import annotations

import io
import os
import sys
import tempfile
from pathlib import Path
from typing import Optional, Sequence, Tuple

from lib.file_ops import path_is_file

ICON_SIZES: Tuple[Tuple[int, int], ...] = (
    (16, 16),
    (32, 32),
    (48, 48),
    (64, 64),
    (128, 128),
    (256, 256),
)
ICO_MAGIC = b"\x00\x00\x01\x00"
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"

#: Iconos que un proyecto puede traer en ``app/``: ICO en Windows, PNG en Linux.
PROJECT_ICON_NAMES = ("app-icon.ico", "app-icon.png")


def find_project_icon(project_path) -> Optional[Path]:
    """Primer icono del proyecto que exista, ICO y luego PNG.

    Un proyecto Linux puede tener sólo ``app/app-icon.png``; darlo por dañado
    abría el asistente de MoonFix aunque el icono estuviera ahí.
    """
    app_dir = Path(project_path) / "app"
    for name in PROJECT_ICON_NAMES:
        candidate = app_dir / name
        if path_is_file(candidate):
            return candidate
    return None


def is_ico_bytes(data: bytes) -> bool:
    """¿Los bytes empiezan como un ICO? (cabecera 00 00 01 00)."""
    return bytes(data or b"")[:4] == ICO_MAGIC


def is_png_bytes(data: bytes) -> bool:
    """¿Los bytes empiezan como un PNG?"""
    return bytes(data or b"")[:8] == PNG_MAGIC


def _read_bytes(source: Path) -> Optional[bytes]:
    try:
        return source.read_bytes()
    except OSError:
        return None


def _atomic_write(target: Path, data: bytes) -> bool:
    """Escribe *data* en *target* sin dejar restos ni contenido a medias."""
    tmp_name: Optional[str] = None
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(
            dir=str(target.parent), prefix=f".{target.name}.", suffix=".tmp"
        )
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        os.replace(tmp_name, target)
        tmp_name = None
        return True
    except OSError:
        return False
    finally:
        if tmp_name:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass


def _png_bytes(source: Path) -> Optional[bytes]:
    """PNG normalizado de *source*, o ``None`` si Pillow no puede abrirlo."""
    try:
        from PIL import Image

        with Image.open(source) as image:
            buffer = io.BytesIO()
            image.convert("RGBA").save(buffer, format="PNG")
            return buffer.getvalue()
    except Exception:
        return None


def _ico_bytes(
    source: Path, sizes: Sequence[Tuple[int, int]] = ICON_SIZES
) -> Optional[bytes]:
    """ICO multi-tamaño de *source*, o ``None`` si no es una imagen legible."""
    try:
        from PIL import Image

        with Image.open(source) as image:
            buffer = io.BytesIO()
            image.save(buffer, format="ICO", sizes=list(sizes))
            return buffer.getvalue()
    except Exception:
        return None


def convert_image_to_ico(
    source: Path, target: Path, sizes: Sequence[Tuple[int, int]] = ICON_SIZES
) -> bool:
    """Convierte cualquier imagen que entienda Pillow a un ICO multi-tamaño."""
    data = _ico_bytes(Path(source), sizes)
    if data is None:
        return False
    return _atomic_write(Path(target), data)


def apply_project_icon(project_path, icon_path) -> bool:
    """Copia y normaliza el icono elegido en ``<proyecto>/app``.

    Devuelve ``True`` si el proyecto quedó con un ``app-icon.ico`` válido. Un
    archivo ilegible o que no sea una imagen devuelve ``False`` sin lanzar y sin
    escribir nada: la creación del proyecto ya terminó y no debe fallar por el
    icono.
    """
    source = Path(icon_path).expanduser()
    if not path_is_file(source):
        return False
    data = _read_bytes(source)
    if data is None:
        return False

    app_dir = Path(project_path) / "app"
    ico = app_dir / "app-icon.ico"
    png = app_dir / "app-icon.png"

    wrote_png = False
    if is_ico_bytes(data):
        if not _atomic_write(ico, data):
            return False
    else:
        png_data = _png_bytes(source)
        ico_data = _ico_bytes(source)
        if png_data is None or ico_data is None:
            return False
        if not _atomic_write(png, png_data) or not _atomic_write(ico, ico_data):
            return False
        wrote_png = True

    if sys.platform.startswith("linux") and not wrote_png:
        try:
            from lib.linux_icon_handler import convert_ico_to_png

            # En Linux el ``.png`` gana sobre el ``.ico``, así que un PNG válido
            # del icono anterior tapaba el ICO recién elegido (R-7c1e5b42). Se
            # regenera siempre; la conversión tampoco deja bytes de ICO con
            # nombre ``.png`` (R-9c2f4a18).
            convert_ico_to_png(str(ico), str(png))
        except Exception:
            pass
    return True


def apply_project_logo(project_path, logo_path) -> bool:
    """Guarda el logo del producto como PNG real en ``<proyecto>/app``.

    Un logo con extensión ICO copiado tal cual dejaba ``product_logo.png`` con
    bytes que ninguna vista puede pintar. Sólo se escribe si el contenido es un
    PNG o una imagen que Pillow pueda convertir.
    """
    source = Path(logo_path).expanduser()
    if not path_is_file(source):
        return False
    data = _read_bytes(source)
    if data is None:
        return False
    data = _verified_png_bytes(source, data)
    if data is None:
        return False
    return _atomic_write(Path(project_path) / "app" / "product_logo.png", data)


def _verified_png_bytes(source: Path, data: bytes) -> Optional[bytes]:
    """PNG que se puede pintar: tal cual si Pillow lo abre; sin Pillow, por cabecera.

    Un archivo con la cabecera PNG y el cuerpo truncado pasaba el filtro de
    ``is_png_bytes`` y se copiaba al proyecto; la vista lo descartaba y el splash
    se quedaba en blanco (mismo criterio que R-9c2f4a18 con ``app-icon.png``).
    """
    if not is_png_bytes(data):
        return _png_bytes(source)
    try:
        from PIL import Image
    except Exception:
        return data
    try:
        with Image.open(source) as image:
            image.verify()
    except Exception:
        return None
    return data


def apply_project_splash(
    project_path, splash_path, filename: str = "splash.png"
) -> bool:
    """Guarda *splash_path* como PNG real en ``<proyecto>/assets``.

    MoonFix copiaba el archivo elegido con ``shutil.copy``: un `.txt`, un SVG o
    un PNG truncado acababa como ``assets/splash.png`` y el arranque del paquete
    no podía pintarlo. Se decide por contenido, se convierte con Pillow y la
    escritura es atómica, igual que con los iconos.
    """
    name = str(filename or "")
    if not name or Path(name).name != name:
        return False
    source = Path(splash_path).expanduser()
    if not path_is_file(source):
        return False
    data = _read_bytes(source)
    if data is None:
        return False
    png_data = _verified_png_bytes(source, data)
    if png_data is None:
        return False
    return _atomic_write(Path(project_path) / "assets" / name, png_data)


def apply_updater_icon(project_path, icon_path) -> bool:
    """Guarda el icono del actualizador como ICO real en ``<proyecto>/app``.

    MoonFix copiaba el archivo elegido con ``shutil.copy``, así que un PNG
    acababa como ``updater-icon.ico`` con bytes que el shell no puede pintar.
    """
    source = Path(icon_path).expanduser()
    if not path_is_file(source):
        return False
    data = _read_bytes(source)
    if data is None:
        return False
    if not is_ico_bytes(data):
        data = _ico_bytes(source)
        if data is None:
            return False
    return _atomic_write(Path(project_path) / "app" / "updater-icon.ico", data)


def downloaded_icon_name(data: bytes, directory: Optional[Path] = None) -> Path:
    """Ruta temporal con la extensión que corresponde al contenido descargado.

    Guardar siempre como ``.ico`` dejaba un PNG con extensión ICO, que después
    se copiaba al proyecto sin convertir (R-5c1a9e42).
    """
    base = Path(directory) if directory is not None else Path(tempfile.gettempdir())
    suffix = ".ico" if is_ico_bytes(data) else ".png"
    return base / f"downloaded_icon{suffix}"
