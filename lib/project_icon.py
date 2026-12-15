# -*- coding: utf-8 -*-
"""Aplicación del icono elegido a un proyecto recién creado.

La página Crear copiaba el archivo elegido tal cual sobre ``app/app-icon.ico``.
Un PNG o un JPG (ruta escrita a mano en el campo o descargada por URL) quedaba
con extensión ICO, así que el contenedor ``.iflapp`` embebía como icono unos
bytes que el shell no puede pintar y Windows mostraba el icono genérico
(R-5c1a9e42). Aquí se normaliza: el ICO se copia y cualquier otra imagen se
guarda como PNG y se convierte a un ICO real de varios tamaños.
"""

from __future__ import annotations

import shutil
import sys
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
IMAGE_SUFFIXES = frozenset(
    {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp", ".tif", ".tiff"}
)
ICO_MAGIC = b"\x00\x00\x01\x00"


def is_ico_bytes(data: bytes) -> bool:
    """¿Los bytes empiezan como un ICO? (cabecera 00 00 01 00)."""
    return bytes(data or b"")[:4] == ICO_MAGIC


def _write_png(source: Path, target: Path) -> bool:
    """Guarda *source* como PNG real (una imagen con otra extensión incluida)."""
    try:
        from PIL import Image

        with Image.open(source) as image:
            image.convert("RGBA").save(target, format="PNG")
        return True
    except Exception:
        pass
    try:
        shutil.copyfile(source, target)
        return True
    except OSError:
        return False


def convert_image_to_ico(
    source: Path, target: Path, sizes: Sequence[Tuple[int, int]] = ICON_SIZES
) -> bool:
    """Convierte cualquier imagen que entienda Pillow a un ICO multi-tamaño."""
    try:
        from PIL import Image

        with Image.open(source) as image:
            image.save(target, format="ICO", sizes=list(sizes))
    except Exception:
        return False
    return path_is_file(target)


def apply_project_icon(project_path, icon_path) -> bool:
    """Copia y normaliza el icono elegido en ``<proyecto>/app``.

    Devuelve ``True`` si el proyecto quedó con un ``app-icon.ico`` válido. Un
    archivo ilegible o una imagen que Pillow no puede abrir devuelve ``False``
    sin lanzar: la creación del proyecto ya terminó y no debe fallar por el
    icono.
    """
    source = Path(icon_path).expanduser()
    if not path_is_file(source):
        return False
    app_dir = Path(project_path) / "app"
    try:
        app_dir.mkdir(parents=True, exist_ok=True)
    except OSError:
        return False

    ico = app_dir / "app-icon.ico"
    png = app_dir / "app-icon.png"
    try:
        if source.suffix.lower() in IMAGE_SUFFIXES:
            if not _write_png(source, png):
                return False
            return convert_image_to_ico(source, ico)
        shutil.copyfile(source, ico)
    except OSError:
        return False

    if sys.platform.startswith("linux") and not path_is_file(png):
        try:
            from lib.linux_icon_handler import convert_ico_to_png

            convert_ico_to_png(str(ico), str(png))
        except Exception:
            pass
    return True


def apply_project_logo(project_path, logo_path) -> bool:
    """Guarda el logo del producto como PNG real en ``<proyecto>/app``.

    Un logo con extensión ICO copiado tal cual dejaba ``product_logo.png`` con
    bytes que ninguna vista puede pintar; sólo se convierte cuando la imagen no
    es ya un PNG.
    """
    source = Path(logo_path).expanduser()
    if not path_is_file(source):
        return False
    app_dir = Path(project_path) / "app"
    try:
        app_dir.mkdir(parents=True, exist_ok=True)
    except OSError:
        return False
    target = app_dir / "product_logo.png"
    if source.suffix.lower() == ".png":
        try:
            shutil.copyfile(source, target)
        except OSError:
            return False
        return True
    return _write_png(source, target)


def downloaded_icon_name(data: bytes, directory: Optional[Path] = None) -> Path:
    """Ruta temporal con la extensión que corresponde al contenido descargado.

    Guardar siempre como ``.ico`` dejaba un PNG con extensión ICO, que después
    se copiaba al proyecto sin convertir (R-5c1a9e42).
    """
    import tempfile

    base = Path(directory) if directory is not None else Path(tempfile.gettempdir())
    suffix = ".ico" if is_ico_bytes(data) else ".png"
    return base / f"downloaded_icon{suffix}"
