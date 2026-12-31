#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
CLI handler for Influent Package Maker.
This is a library module, not an entry point.
"""

import os
import sys
import argparse
import re
from pathlib import Path

# Constantes
import xml.etree.ElementTree as ET

from lib.file_ops import (
    path_exists,
    path_is_dir,
    path_is_file,
    read_xml_tolerant,
)
from lib.i18n import i18n, tr
from lib.platform_detect import normalize_platform
from lib.projectNameFormatter import ProjectNameFormatter
from lib.project_locator import locate_project

#: Nombres canónicos de plataforma que acepta ``--platform``.
PLATFORM_CHOICES = ("Danenone", "Knosthalij", "AlphaCube")


def _platform_label(value: str) -> str:
    """Traduce cualquier alias de plataforma a su nombre canónico.

    ``argparse`` sólo aceptaba una grafía por subcomando (``win``/``linux``/
    ``all`` en ``create`` y ``Linux``/``Windows`` en ``compile``), así que
    ``create --platform Linux`` y ``compile --platform linux`` abortaban con
    «invalid choice» aunque ``normalize_platform()`` conoce esos alias. Un
    valor desconocido se devuelve tal cual para que ``choices`` lo rechace.
    """
    text = str(value).strip()
    if text.lower() in ("auto", "default"):
        return text.lower()
    try:
        return normalize_platform(text)
    except ValueError:
        return text


def _init_cli_language():
    """Fija el idioma del CLI con el que el usuario eligió en la interfaz.

    El CLI corre sin ``QApplication``, así que nunca inicializaba ``i18n`` y
    todos sus mensajes salían en español aunque la preferencia fuera otra
    (R-9f3c1d58). Sin ventana ni red: sólo se carga ``lang/<código>.json``.
    """
    lang = "es"
    try:
        from lib.pm_data import get_pm_data

        lang = get_pm_data().get_user("language", "es") or "es"
    except Exception:
        lang = "es"
    return i18n.initialize_headless(lang)


def _safe_print(message, stream=None):
    """Imprime mensajes de forma segura incluso si la consola no soporta Unicode."""
    target = stream or sys.stdout
    if target is None:
        return

    mapping = {
        '✔': '[OK]',
        '✖': '[ERROR]',
        '⚠': '[WARN]',
        'ℹ': '[INFO]',
        '●': '*',
        '○': 'o',
        '›': '>',
    }

    safe_message = ''.join(mapping.get(char, char) for char in str(message))
    encoding = getattr(target, 'encoding', None) or 'utf-8'
    try:
        print(safe_message, file=target)
    except UnicodeEncodeError:
        fallback = safe_message.encode(encoding, errors='replace').decode(encoding, errors='replace')
        print(fallback, file=target)


def _find_details_xml() -> Path:
    """Localiza details.xml tanto en fuente como en bundles PyInstaller."""
    candidates = []
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        bundle_root = Path(sys._MEIPASS)
        candidates.extend((bundle_root / "_internal", bundle_root))
    candidates.extend((Path(__file__).resolve().parent.parent, Path.cwd()))
    for root in candidates:
        candidate = root / "details.xml"
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(
        "No se encontró details.xml en las raíces de recursos: "
        + ", ".join(str(path) for path in candidates)
    )


def _bundled_app_asset(name: str) -> Path | None:
    """Localiza un recurso de ``app/`` sin depender del CWD."""
    roots = []
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        bundle_root = Path(sys._MEIPASS)
        roots.extend((bundle_root / "_internal", bundle_root))
    roots.extend((
        Path(__file__).resolve().parent.parent,
        Path(sys.executable).resolve().parent,
        Path.cwd(),
    ))
    for root in roots:
        candidate = root / "app" / name
        if candidate.is_file():
            return candidate
    return None


def _bundled_app_icon() -> Path | None:
    """Localiza el icono por defecto del producto sin depender del CWD."""
    return _bundled_app_asset("app-icon.ico")


def _canonical_folder_or_exit(publisher, app_id, version, platform, timestamp=None):
    """Devuelve el nombre canónico o aborta con un error legible.

    La validación ocurre antes de compilar: un publisher o identificador fuera
    de la ley de nombres reventaba al final del build con un traceback y sin
    artefacto.
    """
    try:
        return ProjectNameFormatter.format_project_folder(
            publisher, app_id, version, platform, timestamp
        )
    except ValueError as exc:
        print(tr("cli.err_invalid_metadata").format(error=exc))
        sys.exit(1)


def _normalize_publisher_or_exit(publisher):
    """Normaliza el publisher conservando su capitalización o aborta con aviso."""
    try:
        return ProjectNameFormatter.normalize_publisher(publisher)
    except ValueError as exc:
        print(tr("cli.err_invalid_metadata").format(error=exc))
        sys.exit(1)


def _safe_publisher(publisher):
    """Normaliza para *localizar* un proyecto; ante metadatos raros no aborta.

    Las acciones ``compile``/``repair`` no crean nombres: sólo buscan el
    proyecto por sus metadatos. Un publisher fuera de la ley no debe reventar
    el CLI, así que se degrada al formato histórico en minúsculas.
    """
    try:
        return ProjectNameFormatter.normalize_publisher(publisher)
    except ValueError:
        return str(publisher or "influent").strip().lower().replace(" ", "-")


def _identity_hints(project_source):
    """Publisher y app con los que localizar un proyecto ya existente.

    Devuelve ``(publisher, app_id)``, con ``None`` en los datos que el usuario
    no indicó: ``locate_project()`` ignora esos campos y busca sólo por el
    resto. El valor por defecto de ``--author`` en ``create`` es ``Unknown``,
    que no identifica ningún proyecto; usarlo como publisher hacía que
    ``compile --shortname demo`` buscase ``Unknown.demo`` y no encontrara nada.
    ``--author`` sigue sirviendo de publisher cuando se escribe, porque ``create``
    usa el autor como publisher si no se indica otro.
    """
    publisher_hint = (
        project_source.get('publisher') or project_source.get('author') or ''
    ).strip()
    app_hint = project_source.get('shortname') or (
        (project_source.get('name') or '').strip().lower().replace(' ', '-')
    )
    return (_safe_publisher(publisher_hint) if publisher_hint else None), (app_hint or None)


def _identity_label(publisher, app_id):
    """Identidad legible para los avisos de «no se encontró el proyecto»."""
    return f"{publisher}.{app_id}" if publisher else str(app_id or '?')


#: Archivos que la ley de estructura exige a todo proyecto. Un proyecto dañado
#: puede haber perdido ``details.xml``; cualquiera de ellos demuestra que la
#: carpeta es un proyecto y no una carpeta cualquiera.
_PROJECT_ARTIFACTS = (
    "version.res",
    "autorun",
    "autorun.bat",
    "updater.py",
    ".storedetail",
    "config/settings.json",
)


def _looks_like_project(project_path: Path) -> bool:
    """True si la carpeta es un proyecto aunque falte ``details.xml``.

    MoonFix existe para reconstruir metadatos dañados; rechazar la reparación
    porque falta el archivo que hay que regenerar dejaba al usuario sin salida
    (la interfaz gráfica sí lo regenera). El nombre canónico o los archivos
    obligatorios identifican el proyecto; una carpeta vacía se sigue rechazando.
    """
    if ProjectNameFormatter.parse_project_folder(project_path.name):
        return True
    return any(path_is_file(project_path / rel) for rel in _PROJECT_ARTIFACTS)


def _validate_compiler_metadata(compiler, target_platform):
    """Comprueba los campos estrictos y la ley de nombres del proyecto.

    Q-035 (opción A): el build headless aborta con código 1 si ``details.xml``
    no pasa ``validate_build_fields``. Antes sólo se juzgaba la forma del
    nombre canónico, así que una versión sin números llegaba al compilador.
    """
    platform = "Knosthalij" if target_platform == "Windows" else "Danenone"
    metadata = getattr(compiler, "metadata", None) or {}

    from lib.blindcubeEngine.build_validation import (
        format_errors,
        validate_build_fields,
    )

    errors = validate_build_fields(
        metadata.get("publisher", ""),
        metadata.get("app", ""),
        metadata.get("version", ""),
        metadata.get("platform") or platform,
    )
    if errors:
        print(tr("cli.err_invalid_metadata_header"))
        print(format_errors(errors))
        sys.exit(1)

    _canonical_folder_or_exit(
        metadata.get("publisher", ""),
        metadata.get("app", ""),
        metadata.get("version", ""),
        platform,
    )


def _resolve_compiler_name(compiler_name, engine_id):
    """El motor explícito manda sobre el backend; sin motor, el backend pedido."""
    if not engine_id:
        return compiler_name
    from lib.engines import get_engine

    engine = get_engine(engine_id)
    print(
        tr("cli.engine_info").format(
            name=engine.display_name,
            version=engine.python_version,
            backend=engine.backend,
        )
    )
    if engine.is_legacy:
        print(tr("cli.warn_flatcube_legacy"))
    resolved = engine.backend or compiler_name
    # ``--engine`` fija el backend del motor, así que un ``--compiler`` distinto
    # se descartaba en silencio y el build usaba otro backend del pedido.
    if compiler_name and resolved and compiler_name != resolved:
        print(
            tr("cli.warn_engine_backend").format(
                engine=engine.display_name,
                backend=resolved,
                requested=compiler_name,
            )
        )
    return resolved


def _prepare_output_directory(output_path: Path) -> Path:
    """Crea la carpeta de salida o aborta con un error legible.

    Una ruta bajo un archivo, sin permisos o en una unidad inexistente lanzaba
    ``FileNotFoundError``/``NotADirectoryError`` como traceback antes de
    siquiera compilar.
    """
    try:
        output_path.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        print(tr("cli.err_output_dir").format(path=output_path, error=exc))
        sys.exit(1)
    return output_path


def _read_details_version(path: Path) -> str:
    """Versión del ``details.xml`` de la aplicación, con su codificación real.

    Se ejecuta al importar el módulo para que ``--version`` tenga la versión sin
    arrancar la GUI. Leerlo con ``open(..., encoding="utf-8")`` y ``ET.parse``
    convertía un archivo guardado como «Unicode» (UTF-16) en un
    ``UnicodeDecodeError`` **al importar**: el arranque entero (CLI y GUI) moría
    antes de leer los argumentos. Un archivo ilegible deja la versión vacía para
    que la aplicación siga arrancando.
    """
    try:
        root = read_xml_tolerant(path)
    except (OSError, ET.ParseError, ValueError):
        return ""
    return (root.findtext("version", "") or "").strip()


_DETAILS_XML_PATH = _find_details_xml()
__version__ = _read_details_version(_DETAILS_XML_PATH)


class CLIHandler:
    """Maneja los argumentos de línea de comandos."""

    def __init__(self, base_dir=None):
        self.base_dir = base_dir or os.path.join(os.path.expanduser("~"), "Documents", "Packagemaker Projects")
        # El parser se construye aquí, y ``--help`` lo consume ``parse()`` antes
        # de que ``handle_cli_action`` inicialice el idioma. Sin esta llamada la
        # ayuda salía siempre en español (R-9f3c1d58).
        _init_cli_language()
        self.parser = argparse.ArgumentParser(
            description='\033[94m' + tr("cli.help_app_description") + '\033[0m',
            epilog=(
                "\n\033[96m" + tr("cli.help_examples") + ":\033[0m\n"
                '  \033[1m\033[94mpython packagemaker.py create --name "Mi App" --shortname "mi-app" --author "GitHub" --publisher "Tesla-Inc" --version "1.0" --platform win\033[0m\n'
                '  \033[1m\033[94mpython packagemaker.py compile --name "Mi App" --shortname "mi-app" --author "GitHub" --publisher "Tesla-Inc" --version "1.0"\033[0m\n'
                '  \033[1m\033[94mpython packagemaker.py moonfix --name "Mi App" --shortname "mi-app" --author "GitHub" --publisher "Tesla-Inc" --version "1.0"\033[0m\n'
                "  \033[1m\033[94mpython packagemaker.py --shell-plan example.mexf\033[0m\n"
                "  \033[1m\033[94mpython packagemaker.py --install-mexf-shell example.mexf\033[0m\n"
                "  \033[1m\033[94mpython packagemaker.py --app-version\033[0m\n"
            ),
            formatter_class=argparse.RawTextHelpFormatter
        )
        self._setup_arguments()

    def _add_build_arguments(self, target, *, suppress_defaults=False):
        """Flags del build compartidos por el parser global y el subcomando `compile`.

        En el subcomando se registran con ``SUPPRESS`` para que un flag ausente no
        pise el valor que ya leyó el parser principal: así ``--compiler zipapp
        compile ...`` y ``compile --compiler zipapp ...`` hacen lo mismo.
        """
        def default(value):
            return argparse.SUPPRESS if suppress_defaults else value

        target.add_argument('--output', metavar='PATH', default=default(None), help=tr("cli.help_output"))
        target.add_argument(
            '--platform', type=_platform_label,
            choices=[*PLATFORM_CHOICES, 'auto', 'default'],
            default=default(None), help=tr("cli.help_platform")
        )
        target.add_argument('--compiler', choices=self._compiler_choices, default=default(None), help=tr("cli.help_compiler"))
        target.add_argument('--engine', choices=self._engine_choices, default=default(None), help=tr("cli.help_engine"))
        target.add_argument('--password', metavar='PASS', default=default(None), help=tr("cli.help_password"))
        target.add_argument('--no-sandbox', action='store_true', default=default(False), help=tr("cli.help_no_sandbox"))
        target.add_argument('--dropper', action='store_true', default=default(False), help=tr("cli.help_dropper"))
        target.add_argument(
            '--harden', metavar='METHODS', default=default(None),
            help=tr("cli.help_harden")
        )

    def _setup_arguments(self):
        # === Opciones de Modo ===
        mode_group = self.parser.add_argument_group(tr("cli.help_group_mode"))
        mode_group.add_argument('--compact', action='store_true', help=tr("cli.help_compact"))
        mode_group.add_argument('--shell-mode', action='store_true', help=tr("cli.help_shell_mode"))
        mode_group.add_argument('--headless', action='store_true', help=tr("cli.help_headless"))
        mode_group.add_argument('--tui', action='store_true', help=tr("cli.help_tui"))

        # === Información ===
        info_group = self.parser.add_argument_group(tr("cli.help_group_info"))
        # ``--version`` es un alias explícito de ``--app-version``: sin él,
        # argparse lo tomaba como abreviatura de ``--version-update`` y el
        # comando lanzaba el updater (red y posible reemplazo) en vez de
        # imprimir la versión (R-4d2a7e18).
        info_group.add_argument(
            '--app-version', '--version', dest='app_version', action='store_true',
            help=tr("cli.help_app_version")
        )
        info_group.add_argument('--version-update', action='store_true', help=tr("cli.help_version_update"))

        try:
            from lib.blindcubeEngine.compilers import backend_names as _backend_names

            self._compiler_choices = _backend_names()
        except Exception:
            self._compiler_choices = ['nuitka', 'pyinstaller']
        try:
            from lib.engines import compiler_engines as _compiler_engines

            self._engine_choices = [e.id for e in _compiler_engines()]
        except Exception:
            self._engine_choices = ['flatcube', 'blindcube']

        # === Subparsers modernos ===
        subparsers = self.parser.add_subparsers(dest='command', help=tr("cli.help_commands"))

        create_parser = subparsers.add_parser('create', help=tr("cli.help_cmd_create"))
        create_parser.add_argument('--name', required=True, help=tr("cli.help_name"))
        create_parser.add_argument('--shortname', required=True, help=tr("cli.help_shortname"))
        create_parser.add_argument('--author', default='Unknown', help=tr("cli.help_author"))
        create_parser.add_argument('--publisher', help=tr("cli.help_publisher"))
        create_parser.add_argument('--version', default='1.0.0', help=tr("cli.help_project_version"))
        # SUPPRESS: con un default propio el subparser pisaba el `--platform` y el
        # `--headless` que ya había leído el parser principal.
        create_parser.add_argument(
            '--platform', type=_platform_label, choices=list(PLATFORM_CHOICES),
            default=argparse.SUPPRESS, help=tr("cli.help_create_platform")
        )
        create_parser.add_argument('--description', default='Proyecto creado con Influent Package Maker', help=tr("cli.help_description"))
        create_parser.add_argument('--headless', action='store_true', default=argparse.SUPPRESS, help=tr("cli.help_create_headless"))
        create_parser.add_argument('--force', action='store_true', help=tr("cli.help_force"))

        compile_parser = subparsers.add_parser('compile', help=tr("cli.help_cmd_compile"))
        # ``--name`` es el nombre visible de ``create``; ``compile`` lee los
        # metadatos del propio ``details.xml`` y localiza el proyecto por
        # ``--shortname``, así que exigirlo obligaba a repetir un dato que el
        # proyecto ya tiene. Sin ``--author`` tampoco se inventa un publisher:
        # su valor por defecto en ``create`` es ``Unknown``.
        compile_parser.add_argument('--name', help=tr("cli.help_name"))
        compile_parser.add_argument('--shortname', required=True, help=tr("cli.help_shortname"))
        compile_parser.add_argument('--author', default=None, help=tr("cli.help_author"))
        compile_parser.add_argument('--publisher', help=tr("cli.help_publisher"))
        compile_parser.add_argument('--version', default='1.0.0', help=tr("cli.help_project_version"))
        compile_parser.add_argument('--optimize', action='store_true', help=tr("cli.help_optimize"))
        compile_parser.add_argument('--scripts', help=tr("cli.help_scripts"))
        compile_parser.add_argument('--headless', action='store_true', default=argparse.SUPPRESS, help=tr("cli.help_compile_headless"))
        self._add_build_arguments(compile_parser, suppress_defaults=True)

        repair_parser = subparsers.add_parser('moonfix', aliases=['repair'], help=tr("cli.help_cmd_moonfix"))
        # Opcionales: con ``--project`` la identidad sale del nombre canónico de
        # la carpeta y, si falta, de ``details.xml``; pedirla a mano obligaba a
        # recordar unos datos que el proyecto dañado quizá ya no tiene.
        repair_parser.add_argument('--name', help=tr("cli.help_name"))
        repair_parser.add_argument('--shortname', help=tr("cli.help_shortname"))
        # Igual que en ``compile``: el autor no se inventa para localizar.
        repair_parser.add_argument('--author', default=None, help=tr("cli.help_author"))
        repair_parser.add_argument('--publisher', help=tr("cli.help_publisher"))
        repair_parser.add_argument('--version', default='1.0.0', help=tr("cli.help_project_version"))
        repair_parser.add_argument('--project', metavar='DIR', help=tr("cli.help_moonfix_project"))
        repair_parser.add_argument('--headless', action='store_true', default=argparse.SUPPRESS, help=tr("cli.help_repair_headless"))

        # === Shell Integration (declarada en .mexf) ===
        shell_group = self.parser.add_argument_group(tr("cli.help_group_shell"))
        shell_group.add_argument('--shell-plan', metavar='MEXF', help=tr("cli.help_shell_plan"))
        shell_group.add_argument('--shell-plan-json', action='store_true', help=tr("cli.help_shell_plan_json"))
        shell_group.add_argument('--install-mexf-shell', metavar='MEXF', help=tr("cli.help_install_mexf_shell"))
        shell_group.add_argument('--uninstall-mexf-shell', metavar='MEXF', help=tr("cli.help_uninstall_mexf_shell"))

        # Acciones que la integración de shell declara en su ``.mexf``. Sin
        # estos flags, los menús contextuales del ``example.mexf`` abrían una
        # ventana de uso en vez del diálogo, y ``--install-mexf`` caía por
        # prefijo en ``--install-mexf-shell`` (R-4d1f8a62).
        actions_group = self.parser.add_argument_group(tr("cli.help_group_actions"))
        actions_group.add_argument('--open-package', metavar='FILE', help=tr("cli.help_open_package"))
        actions_group.add_argument('--install-package', metavar='FILE', help=tr("cli.help_install_package"))
        actions_group.add_argument('--install-folder', metavar='DIR', help=tr("cli.help_install_folder"))
        actions_group.add_argument('--create-project', metavar='DIR', help=tr("cli.help_create_project"))
        actions_group.add_argument('--repair-project', metavar='DIR', help=tr("cli.help_repair_project"))
        actions_group.add_argument('--edit-mexf', metavar='FILE', help=tr("cli.help_edit_mexf"))
        actions_group.add_argument('--create-mexf', metavar='DIR', help=tr("cli.help_create_mexf"))
        actions_group.add_argument('--install-mexf', metavar='FILE', help=tr("cli.help_install_mexf"))

        # === Compatibilidad legacy ===
        legacy_group = self.parser.add_argument_group(tr("cli.help_group_legacy"))
        legacy_group.add_argument(
            '--compile-project', metavar='PATH',
            help=tr("cli.help_buildthis_legacy")
        )

        # === Build This ===
        buildthis_group = self.parser.add_argument_group(tr("cli.help_group_buildthis"))
        buildthis_group.add_argument('--buildthis', nargs='?', const='.', metavar='PATH', help=tr("cli.help_buildthis"))
        self._add_build_arguments(buildthis_group)

        # === Inspección de paquetes ===
        inspect_group = self.parser.add_argument_group(tr("cli.help_group_inspect"))
        inspect_group.add_argument('--inspect', metavar='IFLAPP', help=tr("cli.help_inspect"))
        inspect_group.add_argument(
            '--inspect-json', nargs='?', const=True, metavar='IFLAPP',
            help=tr("cli.help_inspect_json"),
        )
        inspect_group.add_argument('--inspect-extract', metavar='DIR', help=tr("cli.help_inspect_extract"))
        inspect_group.add_argument('--verify', metavar='IFLAPP', help=tr("cli.help_verify"))
        inspect_group.add_argument(
            '--verify-json', nargs='?', const=True, metavar='IFLAPP',
            help=tr("cli.help_verify_json"),
        )
        inspect_group.add_argument('--shell-info', metavar='FILE', help=tr("cli.help_shell_info"))
        inspect_group.add_argument('--shell-info-json', action='store_true', help=tr("cli.help_shell_info_json"))
        inspect_group.add_argument('--shell-preview', metavar='DIR', help=tr("cli.help_shell_preview"))
        inspect_group.add_argument('--install-shell-integration', action='store_true', help=tr("cli.help_install_shell_integration"))
        inspect_group.add_argument('--list-compilers', action='store_true', help=tr("cli.help_list_compilers"))
        inspect_group.add_argument(
            '--flush-reports', action='store_true',
            help=tr("cli.help_flush_reports")
        )
        inspect_group.add_argument('--list-engines', action='store_true', help=tr("cli.help_list_engines"))
        inspect_group.add_argument('--list-hardening', action='store_true', help=tr("cli.help_list_hardening"))

        mexf_group = self.parser.add_argument_group(tr("cli.help_group_mexf"))
        mexf_group.add_argument('--compile-mexf', metavar='PATH', help=tr("cli.help_compile_mexf"))
        mexf_group.add_argument('--mexf-output', metavar='FILE', help=tr("cli.help_mexf_output"))
        mexf_group.add_argument('--mexf-password', metavar='PASS', help=tr("cli.help_mexf_password"))
        mexf_group.add_argument('--mexf-wrappers', action='store_true', help=tr("cli.help_mexf_wrappers"))
        mexf_group.add_argument('--install-asksome', metavar='FILE', help=tr("cli.help_install_asksome"))
        mexf_group.add_argument('--uninstall-asksome', metavar='APP_ID', help=tr("cli.help_uninstall_asksome"))
        mexf_group.add_argument('--install-root', metavar='DIR', help=tr("cli.help_install_root"))
        mexf_group.add_argument('--asksome-password', metavar='PASS', help=tr("cli.help_asksome_password"))
        mexf_group.add_argument('--removeme-binary', action='store_true', help=tr("cli.help_removeme_binary"))
        mexf_group.add_argument('--removeme-backend', choices=['nuitka', 'pyinstaller', 'zipapp', 'cxfreeze', 'pyoxidizer'], help=tr("cli.help_removeme_backend"))
        mexf_group.add_argument('--build-removeme', metavar='APP_ID', help=tr("cli.help_build_removeme"))
        mexf_group.add_argument('--list-asksome', action='store_true', help=tr("cli.help_list_asksome"))
        mexf_group.add_argument('--no-shortcuts', action='store_true', help=tr("cli.help_no_shortcuts"))
        mexf_group.add_argument('--debug-mexf', metavar='MEXF', help=tr("cli.help_debug_mexf"))
        mexf_group.add_argument('--debug-run', action='store_true', help=tr("cli.help_debug_run"))
        mexf_group.add_argument('--debug-break', metavar='IDS', help=tr("cli.help_debug_break"))

        ide_group = self.parser.add_argument_group(tr("cli.help_group_ide"))
        ide_group.add_argument('--ide-scan', metavar='PATH', help=tr("cli.help_ide_scan"))
        ide_group.add_argument('--ide-scan-json', action='store_true', help=tr("cli.help_ide_scan_json"))
        ide_group.add_argument('--ide-compile', metavar='PATH', help=tr("cli.help_ide_compile"))
        ide_group.add_argument('--ide-backend', choices=['auto', 'nuitka', 'pyinstaller', 'zipapp', 'cxfreeze', 'pyoxidizer'], help=tr("cli.help_ide_backend"))
        ide_group.add_argument('--ide-output', metavar='DIR', help=tr("cli.help_ide_output"))
        ide_group.add_argument('--ide-run', metavar='SCRIPT', help=tr("cli.help_ide_run"))
        ide_group.add_argument('--ide-debug', metavar='SCRIPT', help=tr("cli.help_ide_debug"))
        ide_group.add_argument('--ide-break', metavar='LINES', help=tr("cli.help_ide_break"))

        font_group = self.parser.add_argument_group(tr("cli.help_group_fonts"))
        font_group.add_argument('--list-fonts', action='store_true', help=tr("cli.help_list_fonts"))
        font_group.add_argument('--list-addons', action='store_true', help=tr("cli.help_list_addons"))
        font_group.add_argument('--download-fonts', nargs='?', const='all', metavar='KEYS', help=tr("cli.help_download_fonts"))
        font_group.add_argument('--force-fonts', action='store_true', help=tr("cli.help_force_fonts"))

    @staticmethod
    def _parse_hardening(value):
        """Convierte la lista de métodos de blindaje separada por comas.

        ``None`` desactiva el blindaje; ``'all'`` o una cadena vacía solicitan
        todos los métodos soportados.
        """
        if value is None:
            return None
        from lib.blindcubeEngine.hardening import method_names

        text = str(value).strip().lower()
        if text in ('', 'all', 'todos'):
            return method_names()
        requested = [part.strip() for part in text.split(',') if part.strip()]
        valid = set(method_names())
        unknown = [name for name in requested if name not in valid]
        if unknown:
            print(
                tr("cli.warn_unknown_hardening").format(methods=", ".join(unknown)),
                file=sys.stderr,
            )
        selected = [name for name in requested if name in valid]
        if not selected:
            print(tr("cli.warn_hardening_disabled"), file=sys.stderr)
        return selected

    def parse(self, argv=None):
        argv = list(sys.argv[1:] if argv is None else argv)
        return self.parser.parse_args(self._normalize_bare_package(argv))

    def has_cli_args(self):
        return len(sys.argv) > 1

    #: Sufijos que el gestor de archivos entrega como único argumento
    #: (``Exec=… --open-package %f`` y las versiones anteriores, que pasaban el
    #: archivo suelto). Un ``.iflapp``/``.asksome`` suelto se atiende como
    #: ``--open-package``; ``argparse`` lo tomaba por un subcomando y el doble
    #: clic terminaba con el uso y el código 2 sin abrir nada (R-2a7c9d54).
    BARE_PACKAGE_SUFFIXES = (".iflapp", ".asksome")
    SUBCOMMAND_NAMES = ("create", "compile", "moonfix", "repair")

    def _normalize_bare_package(self, argv):
        """Convierte un paquete suelto en ``["--open-package", ruta]``."""
        if len(argv) != 1:
            return argv
        candidate = argv[0]
        if candidate.startswith("-") or candidate in self.SUBCOMMAND_NAMES:
            return argv
        if Path(candidate).suffix.lower() not in self.BARE_PACKAGE_SUFFIXES:
            return argv
        return ["--open-package", candidate]

    #: Modificadores que sólo tienen sentido junto a la acción que los lee.
    #: Sin esta comprobación se ignoraban en silencio y el flujo caía en la
    #: GUI/TUI: en un equipo sin pantalla (SSH, CI) la ventana se queda
    #: esperando para siempre en vez de avisar del error (R-4d8f1a63).
    MODIFIER_ACTIONS = (
        ("inspect_json", "--inspect"),
        ("inspect_extract", "--inspect"),
        ("verify_json", "--verify"),
        ("shell_info_json", "--shell-info"),
        ("shell_preview", "--shell-info"),
        ("shell_plan_json", "--shell-plan"),
        ("mexf_output", "--compile-mexf"),
        ("mexf_password", "--compile-mexf"),
        ("mexf_wrappers", "--compile-mexf"),
        ("debug_run", "--debug-mexf"),
        ("debug_break", "--debug-mexf"),
        ("ide_scan_json", "--ide-scan"),
        ("ide_backend", "--ide-compile"),
        ("ide_output", "--ide-compile"),
        ("ide_break", "--ide-debug"),
        ("install_root", "--install-asksome / --list-asksome / --uninstall-asksome"),
        ("asksome_password", "--install-asksome"),
        ("no_shortcuts", "--install-asksome"),
        ("removeme_binary", "--install-asksome"),
        ("removeme_backend", "--install-asksome / --build-removeme"),
        ("output", "--buildthis / compile / --compile-project"),
        ("platform", "--buildthis / compile / --compile-project / create"),
        ("compiler", "--buildthis / compile / --compile-project"),
        ("engine", "--buildthis / compile / --compile-project"),
        ("password", "--buildthis / compile / --compile-project"),
        ("no_sandbox", "--buildthis / compile / --compile-project"),
        ("dropper", "--buildthis / compile / --compile-project"),
        ("harden", "--buildthis / compile / --compile-project"),
    )

    #: Modificadores que además aceptan la ruta del paquete como valor, la forma
    #: documentada en el README (``--verify-json paquete.iflapp``). Cuando llega
    #: una ruta, el propio flag trae su acción y no es un modificador huérfano.
    PATH_MODIFIERS = frozenset({"inspect_json", "verify_json"})

    def _orphan_modifier(self, args):
        """Primer modificador pasado sin su acción, como ``(flag, requires)``."""
        for dest, requires in self.MODIFIER_ACTIONS:
            value = getattr(args, dest, None)
            if dest in self.PATH_MODIFIERS and isinstance(value, str):
                continue
            if value not in (None, False, ""):
                return f"--{dest.replace('_', '-')}", requires
        return None

    def _normalize_target_platform(self, platform_value):
        """Normaliza plataforma de destino (win/linux/all -> Windows/Linux/None)"""
        if not platform_value:
            if sys.platform.startswith('darwin'):
                return 'Linux'
            if sys.platform.startswith('win'):
                return 'Windows'
            if sys.platform.startswith('linux'):
                return 'Linux'
        p = str(platform_value).strip().lower()
        if p in ('auto', 'default'):
            return None
        if p in ('win', 'windows', 'knosthalij'):
            return 'Windows'
        if p in ('linux', 'danenone'):
            return 'Linux'
        if p in ('all', 'multi', 'multicube', 'alphacube', 'alpha'):
            return None
        return 'Windows' if 'win' in p else 'Linux' if 'lin' in p else None

    def _build_target_platform(self, platform_value):
        """Plataforma de build (``Windows``/``Linux``/``None``) de un nombre canónico."""
        if not platform_value:
            return None
        return self._normalize_target_platform(platform_value)

    def _normalize_project_platform(self, platform_value):
        """Normaliza plataforma de proyecto (win/linux/all -> Knosthalij/Danenone/AlphaCube)"""
        if not platform_value:
            if sys.platform.startswith('win'):
                return 'Knosthalij'
            elif sys.platform.startswith('linux'):
                return 'Danenone'
            else:
                return 'AlphaCube'
        p = str(platform_value).strip().lower()
        if p in ('win', 'windows', 'knosthalij'):
            return 'Knosthalij'
        if p in ('linux', 'danenone'):
            return 'Danenone'
        if p in ('all', 'multi', 'multiplataforma', 'alphacube', 'alpha'):
            return 'AlphaCube'
        return platform_value

    #: Flags que la integración de shell declara y la acción que los atiende.
    #: Los de diálogo llevan nombre propio (``*_dialog``) porque ``main()``
    #: ejecuta ``create_project``/``repair_project`` en headless.
    SHELL_ACTION_FLAGS = (
        ("open_package", "open_package"),
        ("install_package", "install_package"),
        ("install_folder", "install_folder"),
        ("create_project", "create_project_dialog"),
        ("repair_project", "repair_project_dialog"),
        ("edit_mexf", "edit_mexf"),
        ("create_mexf", "create_mexf"),
        ("install_mexf", "install_mexf"),
    )

    def get_action(self, args):
        """
        Determina la acción a ejecutar basada en los argumentos.
        Retorna: (action_name, data, action_options)
        """
        # Opciones para acciones shell (sin GUI). ``headless`` viaja siempre:
        # ``main()`` decide con esta clave entre el flujo sin ventana y el flujo
        # con ventana, así que sin ella ``--headless`` se perdía en todas las
        # acciones de diálogo (R-4c8f2a91).
        shell_options = {
            'compact': False,
            'shell_mode': False,
            'headless': bool(getattr(args, 'headless', False)),
        }

        # === Acciones de shell declaradas en el .mexf ===
        for flag, action_name in self.SHELL_ACTION_FLAGS:
            path = getattr(args, flag, None)
            if path:
                return (action_name, path, shell_options)

        # === Subparsers modernos ===
        if getattr(args, 'command', None) == 'create':
            # Sin `--platform` el proyecto se crea para Windows, como antes de
            # que el subparser usara SUPPRESS.
            target_platform = self._normalize_project_platform(getattr(args, 'platform', None) or 'win')
            return (
                'create_project',
                {
                    'path': self.base_dir,  # Usar ruta predeterminada
                    'name': getattr(args, 'name', None),
                    'shortname': getattr(args, 'shortname', None),
                    'version': getattr(args, 'version', '1.0.0'),
                    'author': getattr(args, 'author', 'Unknown'),
                    'publisher': getattr(args, 'publisher', None),
                    'description': getattr(args, 'description', 'Proyecto creado con Influent Package Maker'),
                    'platform': target_platform,
                },
                {
                    'compact': args.compact,
                    'shell_mode': args.shell_mode,
                    'headless': getattr(args, 'headless', False),
                    'force': getattr(args, 'force', False),
                }
            )
        elif getattr(args, 'command', None) == 'compile':
            return (
                'compile_project',
                {
                    'path': self.base_dir,  # Usar ruta predeterminada
                    'name': getattr(args, 'name', None),
                    'shortname': getattr(args, 'shortname', None),
                    'version': getattr(args, 'version', '1.0.0'),
                    'author': getattr(args, 'author', 'Unknown'),
                    'publisher': getattr(args, 'publisher', None),
                },
                {
                    'compact': args.compact,
                    'shell_mode': args.shell_mode,
                    'headless': getattr(args, 'headless', False),
                    'scripts': getattr(args, 'scripts', None),
                    'optimize': getattr(args, 'optimize', False),
                    # Los flags globales del build se perdían aquí: el
                    # subcomando compile siempre compilaba con el backend por
                    # defecto y en la carpeta por defecto.
                    'output': getattr(args, 'output', None),
                    'platform': self._build_target_platform(getattr(args, 'platform', None)),
                    'compiler': getattr(args, 'compiler', None),
                    'engine': getattr(args, 'engine', None),
                    'password': getattr(args, 'password', None),
                    'sandbox': not getattr(args, 'no_sandbox', False),
                    'dropper': getattr(args, 'dropper', False),
                    'hardening': self._parse_hardening(getattr(args, 'harden', None)),
                }
            )
        elif getattr(args, 'command', None) in ('moonfix', 'repair'):
            return (
                'repair_project',
                {
                    'path': self.base_dir,  # Usar ruta predeterminada
                    'project': getattr(args, 'project', None),
                    'name': getattr(args, 'name', None),
                    'shortname': getattr(args, 'shortname', None),
                    'version': getattr(args, 'version', '1.0.0'),
                    'author': getattr(args, 'author', 'Unknown'),
                    'publisher': getattr(args, 'publisher', None),
                },
                {
                    'compact': args.compact,
                    'shell_mode': args.shell_mode,
                    'headless': getattr(args, 'headless', False),
                },
            )
        
        # === Shell Integration (declarada en .mexf) ===
        elif getattr(args, 'shell_plan', None):
            return (
                'shell_plan',
                {
                    'path': args.shell_plan,
                    'json': getattr(args, 'shell_plan_json', False),
                },
                shell_options,
            )
        elif getattr(args, 'install_mexf_shell', None):
            return (
                'install_mexf_shell',
                {'path': args.install_mexf_shell},
                shell_options,
            )
        elif getattr(args, 'uninstall_mexf_shell', None):
            return (
                'uninstall_mexf_shell',
                {'path': args.uninstall_mexf_shell},
                shell_options,
            )
        
        # === Versión ===
        elif args.app_version:
            return ('show_version', None, shell_options)

        # === Inspección de paquetes ===
        elif getattr(args, 'inspect', None) or isinstance(
            getattr(args, 'inspect_json', None), str
        ):
            return (
                'inspect_iflapp',
                {
                    'path': args.inspect or args.inspect_json,
                    'json': bool(getattr(args, 'inspect_json', False)),
                    'extract': getattr(args, 'inspect_extract', None),
                },
                shell_options,
            )

        elif getattr(args, 'verify', None) or isinstance(
            getattr(args, 'verify_json', None), str
        ):
            return (
                'verify_iflapp',
                {
                    'path': args.verify or args.verify_json,
                    'json': bool(getattr(args, 'verify_json', False)),
                },
                shell_options,
            )

        elif getattr(args, 'list_compilers', False):
            return ('list_compilers', None, shell_options)

        elif getattr(args, 'flush_reports', False):
            return ('flush_reports', None, shell_options)

        elif getattr(args, 'list_engines', False):
            return ('list_engines', None, shell_options)

        elif getattr(args, 'shell_info', None):
            return (
                'shell_info',
                {
                    'path': args.shell_info,
                    'json': getattr(args, 'shell_info_json', False),
                    'preview': getattr(args, 'shell_preview', None),
                },
                shell_options,
            )

        elif getattr(args, 'install_shell_integration', False):
            return ('install_shell_integration', None, shell_options)

        elif getattr(args, 'list_hardening', False):
            return ('list_hardening', None, shell_options)

        elif getattr(args, 'list_fonts', False):
            return ('list_fonts', None, shell_options)

        elif getattr(args, 'list_addons', False):
            return ('list_addons', None, shell_options)

        elif getattr(args, 'compile_mexf', None):
            return (
                'compile_mexf',
                {
                    'path': args.compile_mexf,
                    'output': getattr(args, 'mexf_output', None),
                    'password': getattr(args, 'mexf_password', None),
                    'wrappers': getattr(args, 'mexf_wrappers', False),
                },
                shell_options,
            )

        elif getattr(args, 'install_asksome', None):
            return (
                'install_asksome',
                {
                    'path': args.install_asksome,
                    'root': getattr(args, 'install_root', None),
                    'shortcuts': not getattr(args, 'no_shortcuts', False),
                    'password': getattr(args, 'asksome_password', None),
                    'removeme_binary': getattr(args, 'removeme_binary', False),
                    'removeme_backend': getattr(args, 'removeme_backend', None),
                },
                shell_options,
            )

        elif getattr(args, 'build_removeme', None):
            return (
                'build_removeme',
                {
                    'app_id': args.build_removeme,
                    'root': getattr(args, 'install_root', None),
                    'backend': getattr(args, 'removeme_backend', None),
                },
                shell_options,
            )

        elif getattr(args, 'uninstall_asksome', None):
            return (
                'uninstall_asksome',
                {
                    'app_id': args.uninstall_asksome,
                    'root': getattr(args, 'install_root', None),
                },
                shell_options,
            )

        elif getattr(args, 'debug_mexf', None):
            return (
                'debug_mexf',
                {
                    'path': args.debug_mexf,
                    'execute': getattr(args, 'debug_run', False),
                    'breakpoints': getattr(args, 'debug_break', None),
                },
                shell_options,
            )

        elif getattr(args, 'list_asksome', False):
            return (
                'list_asksome',
                {'root': getattr(args, 'install_root', None)},
                shell_options,
            )

        elif getattr(args, 'ide_scan', None):
            return (
                'ide_scan',
                {
                    'path': args.ide_scan,
                    'as_json': getattr(args, 'ide_scan_json', False),
                },
                shell_options,
            )

        elif getattr(args, 'ide_compile', None):
            return (
                'ide_compile',
                {
                    'path': args.ide_compile,
                    'backend': getattr(args, 'ide_backend', None),
                    'output': getattr(args, 'ide_output', None),
                },
                shell_options,
            )

        elif getattr(args, 'ide_run', None):
            return (
                'ide_run',
                {
                    'path': args.ide_run,
                    'debug': False,
                    'breakpoints': None,
                },
                shell_options,
            )

        elif getattr(args, 'ide_debug', None):
            return (
                'ide_debug',
                {
                    'path': args.ide_debug,
                    'debug': True,
                    'breakpoints': getattr(args, 'ide_break', None),
                },
                shell_options,
            )

        elif getattr(args, 'download_fonts', None) or getattr(args, 'force_fonts', False):
            # ``--force-fonts`` solo tenía sentido junto a ``--download-fonts``;
            # sin esta rama se ignoraba y el flujo caía en la TUI/GUI. Ahora
            # implica descargar todas las fuentes forzando la caché.
            return (
                'download_fonts',
                {
                    'keys': getattr(args, 'download_fonts', None) or 'all',
                    'force': getattr(args, 'force_fonts', False),
                },
                shell_options,
            )

        # === Version Update ===
        elif args.version_update:
            return ('version_update', None, shell_options)
        
        # === Compatibilidad legacy: compile-project ===
        elif getattr(args, 'compile_project', None):
            return (
                'buildthis',
                {'path': args.compile_project},
                {
                    'compact': False,
                    'shell_mode': False,
                    'headless': True,
                    'output': getattr(args, 'output', None),
                    'platform': self._build_target_platform(getattr(args, 'platform', None)),
                    'compiler': getattr(args, 'compiler', None),
                    'engine': getattr(args, 'engine', None),
                    'password': getattr(args, 'password', None),
                    'sandbox': not getattr(args, 'no_sandbox', False),
                    'dropper': getattr(args, 'dropper', False),
                    'hardening': self._parse_hardening(getattr(args, 'harden', None)),
                }
            )

        # === Build This ===
        elif getattr(args, 'buildthis', None) is not None:
            project_path = getattr(args, 'buildthis', '.')
            # Si es '.', usar el directorio actual
            if project_path == '.':
                project_path = os.getcwd()
            return (
                'buildthis',
                {'path': project_path},
                {
                    'compact': False,
                    'shell_mode': False,
                    'headless': True,
                    'output': getattr(args, 'output', None),
                    'platform': self._build_target_platform(getattr(args, 'platform', None)),
                    'compiler': getattr(args, 'compiler', None),
                    'engine': getattr(args, 'engine', None),
                    'password': getattr(args, 'password', None),
                    'sandbox': not getattr(args, 'no_sandbox', False),
                    'dropper': getattr(args, 'dropper', False),
                    'hardening': self._parse_hardening(getattr(args, 'harden', None)),
                }
            )
        
        # Sin acción: un modificador suelto no debe abrir la ventana.
        else:
            orphan = self._orphan_modifier(args)
            if orphan:
                return (
                    'usage_error',
                    {'flag': orphan[0], 'requires': orphan[1]},
                    shell_options,
                )
            return (None, None, shell_options)


# === Shell Integration Helper (declarada en .mexf) ===
class MexfShellHelper:
    """Instala/inspecciona la integración de shell declarada en un ``.mexf``."""

    @staticmethod
    def plan(data):
        import json

        from lib.mexf_parser import MexfError
        from lib.mexf_shell import load_shell_plan

        errors = sys.stderr if data.get('json') else sys.stdout
        try:
            plan = load_shell_plan(data['path'])
        except (MexfError, FileNotFoundError, OSError) as exc:
            print(tr("cli.err_shell_plan").format(error=exc), file=errors)
            return False
        payload = plan.to_dict()
        if data.get('json'):
            print(json.dumps(payload, indent=2, ensure_ascii=False))
            return True
        print(tr("cli.shell_plan_title").format(name=payload['name'], id=payload['id']))
        print(tr("cli.shell_plan_associations").format(count=len(payload['file_associations'])))
        for assoc in payload['file_associations']:
            print(f"  - {assoc['extension']}  {assoc['mime_type']}")
        print(tr("cli.shell_plan_menus").format(count=len(payload['context_menus'])))
        for menu in payload['context_menus']:
            print(f"  - [{menu['target']}] {menu['label']}")
        if payload['environments']:
            print(tr("cli.shell_plan_environment").format(count=len(payload['environments'])))
        return True

    @staticmethod
    def _install_or_remove(action, data):
        from lib.mexf_parser import MexfError
        from lib.mexf_shell import install_plan, load_shell_plan, uninstall_plan

        errors = sys.stderr if data.get('json') else sys.stdout
        try:
            plan = load_shell_plan(data['path'])
        except (MexfError, FileNotFoundError, OSError) as exc:
            print(tr("cli.err_shell_plan").format(error=exc), file=errors)
            return False
        try:
            if action == 'install':
                result = install_plan(plan)
                done_key = "cli.shell_written"
            else:
                result = uninstall_plan(plan)
                done_key = "cli.shell_removed"
        except OSError as exc:
            print(tr("cli.err_generic").format(error=exc), file=sys.stderr if data.get('json') else sys.stdout)
            return False
        for path in result.get('written', result.get('removed', [])):
            print(tr(done_key).format(path=path))
        for skipped in result.get('skipped', []):
            print(tr("cli.warn_skipped").format(item=skipped))
        return True

    @classmethod
    def install(cls, data):
        return cls._install_or_remove('install', data)

    @classmethod
    def uninstall(cls, data):
        return cls._install_or_remove('uninstall', data)


# === Version Update Helper ===
class VersionUpdateHelper:
    """Helper para manejar actualización de versión usando la lógica del updater."""
    
    @staticmethod
    def update():
        """Ejecuta la actualización usando la lógica de updater.py"""
        try:
            # Importar updater.py
            import updater
            
            print(tr("cli.update_start"))
            print(tr("cli.update_checking"))
            
            # Ejecutar update_app con GUI (no silent)
            success = updater.update_app(silent=False, accept_license=False, cache_in_memory=True)
            
            if success:
                print(tr("cli.update_done"))
                return True
            else:
                print(tr("cli.update_none"))
                return True  # Return True even if no update found, as it's not an error
                
        except Exception as e:
            print(tr("cli.update_error").format(error=e))
            import traceback
            traceback.print_exc()
            return False


# === Report Queue Helper ===
class ReportFlushHelper:
    """Reintenta la cola de reportes sin abrir la interfaz (issue #92).

    Sirve cuando la GUI no arranca: el fallo quedó encolado por
    ``crash_capture`` y aquí se publica con la sesión de GitHub del usuario.
    """

    @staticmethod
    def flush(data=None):
        from lib import github_issue_reporter, report_queue

        if not github_issue_reporter.has_session():
            print(tr("cli.reports_no_session"))
            return False
        if not report_queue.count():
            print(tr("cli.reports_empty"))
            return True
        outcome = report_queue.drain(github_issue_reporter.send_entry)
        print(
            tr("cli.reports_result").format(
                sent=int(outcome.get("sent", 0) or 0),
                failed=int(outcome.get("failed", 0) or 0),
            )
        )
        return int(outcome.get("failed", 0) or 0) == 0


# === Compiler Report Helper ===
class CompilerReportHelper:
    """Lista los backends de compilación disponibles."""

    @staticmethod
    def report():
        from lib.blindcubeEngine.compilers import available_backends

        report = available_backends(log_callback=_safe_print)
        print(tr("cli.compilers_available"))
        for name, info in report.items():
            status = "OK" if info["available"] else tr("cli.status_unavailable")
            version = info["version"]
            if not info["available"] and version == "no instalado":
                version = tr("cli.status_not_installed")
            print(f"  - {name:12s} {status:15s} {version} ({tr(info['display_name'])})")
        return True


# === Engine Report Helper ===
class EngineReportHelper:
    """Lista los motores de Package Maker (MakeSelf / FlatCube v1 / BlindCube v2)."""

    @staticmethod
    def report():
        from lib.engines import describe_engines

        print(tr("cli.engines_title"))
        for row in describe_engines():
            legacy = row["status"] == "legacy"
            status = tr("cli.engines_legacy") if legacy else tr("cli.engines_standard")
            print(
                f"  - {row['id']:10s} {row['name']:14s} {row['role']:10s} "
                f"{status:22s} py{row['python']} backend={row['backend']} "
                f"{tr('cli.label_format')}{row['format']}"
            )
            print(f"      {tr(row['notes'])}")
        # Los descriptores declaran el contenedor del motor, pero el build
        # todavía empaqueta con ``pack_iflapp()``: sin esta nota el listado
        # hacía creer que compilar produce un ``.blindkpkg`` (issue #133).
        print(tr("cli.engines_output_note"))
        return True


# === Hardening Report Helper ===
class HardeningReportHelper:
    """Lista los métodos de blindaje disponibles."""

    @staticmethod
    def report():
        from lib.blindcubeEngine.hardening import available_methods, method_names

        status = available_methods()
        print(tr("cli.hardening_available"))
        for name in method_names():
            state = "OK" if status.get(name) else tr("cli.status_no_tool")
            print(f"  - {name:12s} {state}")
        return True


# === Font Report Helper ===
class AddonReportHelper:
    """Lista las extensiones que componen el sidebar, en su orden real."""

    @staticmethod
    def report():
        from lib.addons_engine import all_addons_dirs, load_addons_from_dirs

        addons = load_addons_from_dirs(all_addons_dirs())
        skipped = getattr(type(addons[0]) if addons else None, "skipped", []) or []
        print(tr("cli.addons_title").format(count=len(addons)))
        for addon in addons:
            print(
                f"  - {addon.id:10s} {tr('cli.label_section')}{addon.section:6s} "
                f"{tr('cli.label_order')}{addon.order:<3d} "
                f"{tr('cli.label_icon')}{addon.icon:10s} builder={addon.builder}"
            )
        for error in skipped:
            print(f"  ! {error}")
        return True


class FontReportHelper:
    """Lista y descarga las fuentes de la interfaz."""

    @staticmethod
    def report():
        from lib.font_manager import available_fonts_report

        print(tr("cli.fonts_title"))
        for key, info in available_fonts_report().items():
            cache = tr("cli.font_cached") if info["cached"] else tr("cli.font_missing")
            registered = info["registered"] or "-"
            print(
                f"  - {key:14s} {info['family']:14s} {cache:9s} "
                f"{tr('cli.label_license')}{info['license']:11s} "
                f"{tr('cli.label_registered')}{registered}"
            )
        return True

    @staticmethod
    def download(data):
        from lib.font_manager import (
            FONT_REGISTRY,
            ensure_fonts,
            write_license_notice,
        )

        raw = (data or {}).get("keys") or "all"
        text = str(raw).strip().lower()
        if text in ("", "all", "todas"):
            keys = list(FONT_REGISTRY)
        else:
            keys = [part.strip() for part in text.split(",") if part.strip()]
            unknown = [key for key in keys if key not in FONT_REGISTRY]
            if unknown:
                print(tr("cli.fonts_unknown").format(fonts=", ".join(unknown)))
                print(tr("cli.fonts_known").format(fonts=", ".join(FONT_REGISTRY)))
                return False

        force = bool((data or {}).get("force"))
        print(tr("cli.fonts_downloading").format(count=len(keys)))
        results = ensure_fonts(
            keys,
            download=True,
            force=force,
            log_callback=_safe_print,
        )
        ok = [key for key, path in results.items() if path]
        missing = [key for key, path in results.items() if not path]
        if ok:
            notice = write_license_notice()
            print(tr("cli.fonts_ready").format(fonts=", ".join(ok)))
            if notice:
                print(tr("cli.fonts_license_notice").format(notice=notice))
            else:
                print(tr("cli.fonts_license_write_error"))
        if missing:
            print(tr("cli.fonts_missing").format(fonts=", ".join(missing)))
        return not missing


# === Package Inspect Helper ===
class PackageInspectHelper:
    """Lee la cabecera de un .iflapp sin descomprimir ni descifrar."""

    @staticmethod
    def inspect(data):
        import json as _json

        from lib.blindcubeEngine import iflapp_format

        path = data.get("path")
        # En modo JSON stdout es el documento: los errores van a stderr para que
        # `--inspect-json` siga siendo parseable.
        errors = sys.stderr if data.get("json") else sys.stdout
        if not path:
            print(tr("cli.err_missing_iflapp"), file=errors)
            return False
        try:
            header = iflapp_format.read_iflapp_header(path)
        except Exception as exc:
            print(tr("cli.err_read_header").format(error=exc), file=errors)
            return False

        identity = header.identity()
        if data.get("json"):
            print(
                _json.dumps(
                    {
                        "identity": identity,
                        "format_version": header.format_version,
                        "compression": header.compression,
                        "encryption": header.encryption,
                        "file_count": header.file_count,
                        "icon_bytes": len(header.icon),
                        "details": header.details_text(),
                        "manifest": header.manifest,
                    },
                    indent=2,
                    ensure_ascii=False,
                )
            )
        else:
            print(tr("cli.pkg_package").format(path=path))
            print(
                tr("cli.pkg_format").format(
                    version=header.format_version,
                    compression=header.compression,
                    encryption=header.encryption,
                )
            )
            print(tr("cli.pkg_publisher").format(publisher=identity["publisher"]))
            print(tr("cli.pkg_app").format(app=identity["app"], name=identity["name"]))
            print(tr("cli.pkg_version").format(version=identity["version"]))
            print(tr("cli.pkg_author").format(author=identity["author"]))
            print(tr("cli.pkg_platform").format(platform=identity["platform"]))
            print(tr("cli.pkg_icon").format(bytes=len(header.icon)))
            print(tr("cli.pkg_files").format(count=header.file_count))
            print(tr("cli.pkg_details"))
            for line in header.details_text().splitlines():
                print(f"  {line}")

        extract_dir = data.get("extract")
        if extract_dir:
            stream = sys.stderr if data.get("json") else sys.stdout
            try:
                written = iflapp_format.export_header_assets(path, extract_dir)
            except (iflapp_format.IflappError, OSError) as exc:
                print(tr("cli.err_generic").format(error=exc), file=stream)
                return False
            # En modo JSON stdout ya lleva el documento; los avisos van a stderr
            # para no invalidar la salida que consume la automatización.
            print(tr("cli.header_resources_exported").format(path=written), file=stream)
        return True

    @staticmethod
    def verify(data):
        """Comprueba integridad y firma de un ``.iflapp`` sin extraerlo."""
        import json as _json

        from lib.blindcubeEngine import iflapp_format

        path = data.get("path")
        # Igual que en --inspect: en modo JSON stdout es el documento y los
        # errores van a stderr para que la salida siga siendo parseable.
        errors = sys.stderr if data.get("json") else sys.stdout
        if not path:
            print(tr("cli.err_missing_verify"), file=errors)
            return False
        try:
            report = iflapp_format.verify_iflapp(path)
        except Exception as exc:
            print(tr("cli.verify_failed").format(error=exc), file=errors)
            return False

        if data.get("json"):
            print(_json.dumps(report, indent=2, ensure_ascii=False))
            return True

        identity = report.get("identity", {})
        print(tr("cli.pkg_package").format(path=path))
        print(
            tr("cli.pkg_format").format(
                version=report.get("format_version"),
                compression=report.get("compression"),
                encryption=report.get("encryption"),
            )
        )
        print(tr("cli.pkg_publisher").format(publisher=identity.get("publisher", "")))
        print(
            tr("cli.pkg_app").format(
                app=identity.get("app", ""), name=identity.get("name", "")
            )
        )
        print(tr("cli.pkg_version").format(version=identity.get("version", "")))
        print(
            tr("cli.verify_ok").format(
                files=report.get("file_count", 0),
                payload=report.get("payload_size", 0),
                raw=report.get("raw_size", 0),
            )
        )
        return True


class NativeShellHelper:
    """Expone metadatos de shell y registra la integración del SO."""

    @staticmethod
    def info(data):
        import json as _json
        from pathlib import Path

        from lib import native_shell

        path = data.get("path")
        errors = sys.stderr if data.get("json") else sys.stdout
        if not path:
            print(tr("cli.err_shell_info_arg"), file=errors)
            return False
        target = Path(path).expanduser()
        if not path_is_file(target):
            print(tr("cli.err_file_unavailable").format(path=target), file=errors)
            return False
        try:
            info = native_shell.package_info(target)
        except (ValueError, OSError) as exc:
            print(tr("cli.err_generic").format(error=exc), file=errors)
            return False

        if data.get("json"):
            print(_json.dumps(info, indent=2, ensure_ascii=False))
        else:
            identity = info["identity"]
            print(tr("cli.pkg_package").format(path=info['path']))
            print(tr("cli.shell_info_type").format(
                kind=info['kind'],
                version=info['format_version'],
                compression=info['compression'],
                encryption=info['encryption'],
            ))
            print(tr("cli.pkg_publisher").format(publisher=identity.get('publisher', '')))
            print(tr("cli.pkg_app").format(app=identity.get('app', ''), name=identity.get('name', '')))
            print(tr("cli.pkg_version").format(version=identity.get('version', '')))
            if identity.get("signer"):
                print(tr("cli.shell_info_signer").format(signer=identity['signer']))
            print(tr("cli.shell_info_mime").format(mime=info['mime_type']))
            print(tr("cli.pkg_icon").format(bytes=info['icon_bytes']))
            print(tr("cli.pkg_files").format(count=info['file_count']))

        preview_dir = data.get("preview")
        if preview_dir:
            # Igual que en --inspect: los avisos no deben romper --shell-info-json.
            stream = sys.stderr if data.get("json") else sys.stdout
            try:
                png = native_shell.export_icon_preview(target, preview_dir)
            except (ValueError, OSError) as exc:
                print(tr("cli.err_preview_export").format(error=exc), file=stream)
                return False
            if png:
                print(tr("cli.preview_exported").format(path=png), file=stream)
            else:
                print(tr("cli.preview_no_icon"), file=stream)
        return True

    @staticmethod
    def install():
        from lib import native_shell

        result = native_shell.install_shell_integration()
        for path in result["written"]:
            print(tr("cli.shell_integration_written").format(path=path))
        for item in result["skipped"]:
            print(tr("cli.warn_skipped").format(item=item))
        if not result["written"]:
            print(tr("cli.err_shell_integration"))
            return False
        return True


class MexfCompileHelper:
    """Compila un proyecto ``.mexf`` a un artefacto ``.asksome`` firmado."""

    @staticmethod
    def compile(data):
        from pathlib import Path

        from lib.mexf_compiler import MexfCompileError, compile_mexf_project

        path = data.get("path")
        if not path:
            print(tr("cli.mexf_compile_arg"))
            return False

        project_root = Path(path).expanduser().resolve()
        if not path_is_dir(project_root):
            print(tr("cli.err_not_a_folder").format(path=project_root))
            return False

        output = data.get("output")
        output_path = Path(output).expanduser().resolve() if output else None
        try:
            result = compile_mexf_project(
                project_root,
                output_path,
                password=data.get("password"),
                wrappers=bool(data.get("wrappers")),
            )
        except (MexfCompileError, OSError) as exc:
            print(tr("cli.err_mexf_compile").format(error=exc))
            return False

        print(tr("cli.mexf_project").format(path=project_root))
        print(tr("cli.mexf_modules").format(modules=", ".join(result.modules)))
        print(tr("cli.pkg_publisher").format(publisher=result.metadata['publisher']))
        print(tr("cli.pkg_app").format(
            app=result.metadata['app'], name=result.metadata['name']
        ))
        print(tr("cli.pkg_version").format(version=result.metadata['version']))
        print(tr("cli.pkg_platform").format(platform=result.metadata['platform']))
        print(tr("cli.mexf_generated").format(path=result.output))
        return True


class MexfDebugHelper:
    """Depura el plan declarado en un ``.mexf`` (pasos, puntos de ruptura)."""

    @staticmethod
    def debug(data):
        from pathlib import Path

        from lib.mexf_debugger import MexfDebugger
        from lib.mexf_parser import MexfError, parse_mexf

        path = data.get("path")
        if not path:
            print(tr("cli.mexf_debug_arg"))
            return False
        source = Path(path).expanduser().resolve()
        project_root = source.parent.parent if source.parent.name == ".mexf" else source.parent
        try:
            document = parse_mexf(source, project_root=project_root)
        except (MexfError, FileNotFoundError, OSError) as exc:
            print(tr("cli.err_mexf_read").format(error=exc))
            return False

        debugger = MexfDebugger(document, dry_run=not data.get("execute"))
        breakpoints = data.get("breakpoints") or ""
        for command_id in (item.strip() for item in breakpoints.split(",")):
            if command_id:
                debugger.set_breakpoint(command_id)

        mode = tr("cli.mexf_debug_mode_real") if data.get("execute") else tr("cli.mexf_debug_mode_dry")
        print(tr("cli.mexf_debug_header").format(
            script=source.name, mode=mode, count=len(debugger.commands)
        ))
        if debugger.breakpoints:
            print(tr("cli.mexf_debug_breakpoints").format(ids=", ".join(debugger.breakpoints)))
        debugger.start()
        while debugger.state != "finished":
            debugger.resume()
            if debugger.state == "paused":
                current = debugger.current_command()
                print(tr("cli.mexf_debug_paused").format(id=current['id']))
        for frame in debugger.frames:
            print(f"  [{frame.status:>7}] {frame.command_id}: {frame.executable} {' '.join(frame.args)}")
            if frame.output.strip():
                print(f"            {frame.output.strip()}")
        variables = debugger.variables()
        print(tr("cli.mexf_debug_state").format(
            state=variables['state'], pc=variables['pc'], total=variables['total']
        ))
        if debugger.error:
            print(tr("cli.err_generic").format(error=debugger.error))
            return False
        return True


class IflappIdeHelper:
    """Acciones headless del IDE de proyectos ``iflapp``."""

    @staticmethod
    def scan(data):
        import json

        from lib.iflapp_ide import scan_project

        path = data.get("path")
        errors = sys.stderr if data.get("as_json") else sys.stdout
        if not path:
            print(tr("cli.err_ide_scan_arg"), file=errors)
            return False
        try:
            project = scan_project(path)
        except (FileNotFoundError, OSError) as exc:
            print(tr("cli.err_generic").format(error=exc), file=errors)
            return False
        info = project.as_dict()
        if data.get("as_json"):
            print(json.dumps(info, ensure_ascii=False, indent=2))
            return True
        meta = info["metadata"]
        scripts = ", ".join(info["scripts"]) or tr("cli.ide_none")
        print(tr("cli.ide_project").format(path=info["root"]))
        print(tr("cli.ide_identity").format(
            identity=f"{meta.get('publisher', '?')}.{meta.get('app', '?')} {meta.get('version', '?')}"
        ))
        print(tr("cli.ide_platform").format(platform=meta.get("platform", "?")))
        print(tr("cli.ide_scripts").format(scripts=scripts))
        print(tr("cli.ide_entry").format(entry=info["entry"] or tr("cli.ide_no_entry")))
        print(tr("cli.ide_mexf_present" if info["has_mexf"] else "cli.ide_mexf_absent"))
        print(tr("cli.ide_icon").format(icon=info["icon"] or tr("cli.ide_no_icon")))
        if info["missing"]:
            print(tr("cli.ide_missing").format(items=", ".join(info["missing"])))
        return True

    @staticmethod
    def compile(data):
        from lib.iflapp_ide import compile_project

        path = data.get("path")
        if not path:
            print(tr("cli.err_ide_compile_arg"))
            return False
        backend = data.get("backend")
        try:
            outcome = compile_project(
                path,
                backend=None if backend in (None, "auto") else backend,
                output_dir=data.get("output"),
            )
        except OSError as exc:
            print(tr("cli.err_ide_compile").format(error=exc))
            return False
        for line in outcome.log:
            print(line)
        print(tr("cli.ide_backend").format(backend=outcome.backend))
        print(tr("cli.ide_artifacts").format(count=len(outcome.outputs)))
        if outcome.failures:
            for failure in outcome.failures:
                print(tr("cli.err_generic").format(error=failure))
            return False
        return True

    @staticmethod
    def execute(data):
        from pathlib import Path

        from lib.iflapp_ide import debug_script, run_script

        path = data.get("path")
        if not path:
            print(tr("cli.err_ide_run_arg"))
            return False
        script = Path(path).expanduser().resolve()
        if not path_is_file(script):
            print(tr("cli.err_script_unavailable").format(script=script))
            return False
        if data.get("debug"):
            breaks = data.get("breakpoints")
            lines = None
            if breaks:
                lines = [int(item) for item in str(breaks).split(",") if str(item).strip().isdigit()]
            outcome = debug_script(script, breakpoints=lines)
            if outcome.error:
                print(tr("cli.err_generic").format(error=outcome.error))
                return False
            print(tr("cli.ide_debugging").format(script=script.name, count=len(outcome.stops)))
            for stop in outcome.stops:
                variables = ", ".join(f"{k}={v!r}" for k, v in list(stop.locals.items())[:6])
                print(f"  L{stop.line} {stop.function}  {variables}")
            return True
        code, output = run_script(script)
        print(output)
        print(tr("cli.ide_exit_code").format(status="OK" if code == 0 else "ERROR", code=code))
        return code == 0


class AsksomeInstallHelper:
    """Instala, desinstala y lista artefactos ``.asksome``."""

    @staticmethod
    def _root(data):
        from pathlib import Path

        root = data.get("root")
        if root:
            return Path(root).expanduser().resolve()
        return Path.home() / ".packagemaker" / "apps"

    @staticmethod
    def install(data):
        from pathlib import Path

        from lib.blindcubeEngine.asksome_format import AsksomeError
        from lib.blindcubeEngine.asksome_installer import AsksomeInstallError, install_asksome
        from lib.blindcubeEngine.iflapp_format import IflappError

        path = data.get("path")
        if not path:
            print(tr("cli.asksome_install_arg"))
            return False
        artifact = Path(path).expanduser().resolve()
        if not path_is_file(artifact):
            print(tr("cli.err_artifact_missing").format(path=artifact))
            return False
        root = AsksomeInstallHelper._root(data)
        try:
            record = install_asksome(
                artifact,
                root,
                create_desktop_shortcuts=bool(data.get("shortcuts", True)),
                password=data.get("password"),
                removeme_binary=bool(data.get("removeme_binary", False)),
                backend=data.get("removeme_backend"),
                log_callback=print,
            )
        except (AsksomeError, AsksomeInstallError, IflappError) as exc:
            print(tr("cli.err_asksome_install").format(error=exc))
            return False
        print(tr("cli.pkg_app").format(app=record.name, name=record.app_id))
        print(tr("cli.pkg_version").format(version=record.version))
        print(tr("cli.asksome_installed").format(path=record.install_dir))
        if record.shortcuts:
            print(tr("cli.asksome_shortcuts").format(items=", ".join(record.shortcuts)))
        print(tr("cli.asksome_remover").format(
            path=f"{record.install_dir}/{record.remover}"
        ))
        return True

    @staticmethod
    def build_removeme(data):
        from lib.blindcubeEngine.asksome_installer import AsksomeInstallError, build_removeme

        app_id = data.get("app_id")
        if not app_id:
            print(tr("cli.asksome_build_arg"))
            return False
        root = AsksomeInstallHelper._root(data)
        try:
            binary = build_removeme(
                app_id,
                root,
                preferred_backend=data.get("backend"),
                log_callback=print,
            )
        except AsksomeInstallError as exc:
            print(tr("cli.err_remover_compile").format(error=exc))
            return False
        if binary is None:
            print(tr("cli.err_no_backend"))
            return False
        print(tr("cli.asksome_remover_built").format(path=binary))
        return True

    @staticmethod
    def uninstall(data):
        from lib.blindcubeEngine.asksome_installer import AsksomeInstallError, uninstall_asksome

        app_id = data.get("app_id")
        if not app_id:
            print(tr("cli.asksome_uninstall_arg"))
            return False
        root = AsksomeInstallHelper._root(data)
        try:
            removed = uninstall_asksome(app_id, root)
        except AsksomeInstallError as exc:
            print(tr("cli.err_asksome_uninstall").format(error=exc))
            return False
        for item in removed:
            print(tr("cli.asksome_removed_item").format(item=item))
        print(tr("cli.asksome_uninstalled").format(app_id=app_id))
        return True

    @staticmethod
    def list_installed(data):
        from lib.blindcubeEngine.asksome_installer import list_installed

        root = AsksomeInstallHelper._root(data)
        records = list_installed(root)
        if not records:
            print(tr("cli.asksome_none").format(path=root))
            return True
        print(tr("cli.asksome_installed_title").format(path=root))
        for record in records:
            print(f"  - {record.app_id}  {record.name}  {record.version}")
        return True


# === Action Handlers ===
def _handle_shell_actions(action, data=None):
    """Maneja acciones de shell que no requieren GUI. Retorna True si se manejó."""
    if action == 'usage_error':
        payload = data or {}
        print(
            tr("cli.err_orphan_flag").format(
                flag=payload.get('flag', ''), requires=payload.get('requires', '')
            )
        )
        return False

    elif action == 'shell_plan':
        return MexfShellHelper.plan(data or {})

    elif action == 'install_mexf_shell':
        return MexfShellHelper.install(data or {})

    elif action == 'uninstall_mexf_shell':
        return MexfShellHelper.uninstall(data or {})

    elif action == 'show_version':
        version = str(__version__ or "").strip().lstrip("vV") or "desconocida"
        print(f"Influent Package Maker v{version}")
        print("https://github.com/JesusQuijada34/packagemaker")
        return True

    elif action == 'version_update':
        return VersionUpdateHelper.update()

    elif action == 'list_compilers':
        return CompilerReportHelper.report()

    elif action == 'flush_reports':
        return ReportFlushHelper.flush(data or {})

    elif action == 'list_engines':
        return EngineReportHelper.report()

    elif action == 'list_hardening':
        return HardeningReportHelper.report()

    elif action == 'list_fonts':
        return FontReportHelper.report()

    elif action == 'list_addons':
        return AddonReportHelper.report()

    elif action == 'download_fonts':
        return FontReportHelper.download(data or {})

    elif action == 'inspect_iflapp':
        return PackageInspectHelper.inspect(data or {})

    elif action == 'verify_iflapp':
        return PackageInspectHelper.verify(data or {})

    elif action == 'shell_info':
        return NativeShellHelper.info(data or {})

    elif action == 'install_shell_integration':
        return NativeShellHelper.install()

    elif action == 'compile_mexf':
        return MexfCompileHelper.compile(data or {})

    elif action == 'debug_mexf':
        return MexfDebugHelper.debug(data or {})

    elif action == 'install_asksome':
        return AsksomeInstallHelper.install(data or {})

    elif action == 'build_removeme':
        return AsksomeInstallHelper.build_removeme(data or {})

    elif action == 'uninstall_asksome':
        return AsksomeInstallHelper.uninstall(data or {})

    elif action == 'list_asksome':
        return AsksomeInstallHelper.list_installed(data or {})

    elif action == 'ide_scan':
        return IflappIdeHelper.scan(data or {})

    elif action == 'ide_compile':
        return IflappIdeHelper.compile(data or {})

    elif action in ('ide_run', 'ide_debug'):
        return IflappIdeHelper.execute(data or {})

    return None  # No es acción de shell


#: Acciones que sólo saben abrir un diálogo modal. ``create_project``,
#: ``compile_project`` y ``repair_project`` no están aquí porque
#: :func:`handle_cli_action` tiene una rama sin ventana para ellas.
GUI_ONLY_ACTIONS = frozenset({
    'create_project_dialog',
    'repair_project_dialog',
    'install_folder',
    'install_package',
    'install_mexf',
    'edit_mexf',
    'create_mexf',
    'open_package',
})

#: Cómo hacer la misma tarea sin ventana, cuando existe esa vía.
HEADLESS_ALTERNATIVES = {
    'install_mexf': '--install-mexf-shell <documento.mexf>',
    'create_project_dialog': 'create --name <nombre> --shortname <id>',
    'repair_project_dialog': 'moonfix --project <carpeta>',
    'open_package': '--inspect <paquete.iflapp>',
}


def _handle_gui_actions(window, action, data):
    """Maneja acciones que requieren GUI."""
    action_map = {
        'create_project': (0, 'showCreateProjectDialog'),
        # Acciones de shell: abren el diálogo con la ruta recibida, no el flujo
        # headless que ``main()`` fuerza para ``create_project``/``repair_project``.
        'create_project_dialog': (0, 'showCreateProjectDialog'),
        'repair_project_dialog': (3, 'showRepairDialog'),
        'install_folder': (None, 'showInstallFolderDialog'),
        'compile_project': (1, 'showCompileDialog'),
        'repair_project': (3, 'showRepairDialog'),
        'install_package': (None, 'showInstallPackageDialog'),
        'install_mexf': (None, 'showInstallMexfDialog'),
        'edit_mexf': (None, 'openMexfEditor'),
        'create_mexf': (None, 'showCreateMexfDialog'),
        'open_package': (None, 'openPackageFile'),
    }
    
    if action not in action_map:
        return False
    
    page_idx, method_name = action_map[action]
    
    # Cambiar página si aplica
    if page_idx is not None:
        window.switch_page(page_idx)
    
    # Llamar método con data si existe
    if data and hasattr(window, method_name):
        method = getattr(window, method_name)
        method(data)
    elif hasattr(window, method_name):
        method = getattr(window, method_name)
        method()
    
    return True


def _find_project_path(base_dir, project_name=None):
    """
    Encuentra la ruta de un proyecto en base_dir.
    Si project_name es None, retorna el proyecto más reciente modificado.
    Si project_name es especificado, busca el proyecto que coincida con el nombre.
    """
    if not base_dir or not base_dir.exists():
        return None
    
    projects = []
    for item in base_dir.iterdir():
        if item.is_dir() and (item / 'details.xml').exists():
            projects.append((item, item.stat().st_mtime))
    
    if not projects:
        return None
    
    if project_name:
        # Buscar proyecto por nombre
        project_name_lower = project_name.lower()
        for project_path, _ in projects:
            if project_name_lower in project_path.name.lower():
                return project_path
        return None
    else:
        # Retornar el proyecto más reciente
        projects.sort(key=lambda x: x[1], reverse=True)
        return projects[0][0]


def handle_cli_action(action, data, gui_class, compact=False, shell_mode=False, **kwargs):
    """
    Maneja una acción CLI.
    
    Args:
        action: Nombre de la acción
        data: Datos asociados a la acción
        gui_class: Clase GUI a instanciar (None para acciones sin GUI)
        compact: Modo compacto
        shell_mode: Modo shell
        **kwargs: Opciones adicionales (headless, output, platform, etc.)

    Returns:
        Instancia de ventana GUI, True/False para acciones de shell o None

    """
    _init_cli_language()

    # Acción de diálogo en modo sin ventana: no hay nada que abrir y un modal
    # invisible deja el proceso esperando para siempre (R-4c8f2a91).
    if kwargs.get('headless') and action in GUI_ONLY_ACTIONS:
        print(tr("cli.err_headless_dialog_only").format(action=action))
        alternative = HEADLESS_ALTERNATIVES.get(action)
        if alternative:
            print(tr("cli.err_headless_dialog_alternative").format(alternative=alternative))
        return False

    # Primero intentar manejar como acción de shell (sin GUI)
    shell_result = _handle_shell_actions(action, data)
    if shell_result is not None:
        # Es acción de shell, no requiere GUI; propagar True/False al entrypoint.
        return shell_result
    
    # Manejar acciones headless (create, compile, repair)
    if action == 'create_project' and kwargs.get('headless'):
        from lib.makeselfEngine.template_engine import create_project_from_templates, normalize_platform
        project_source = data if isinstance(data, dict) else {'path': data}
        base_path = Path(project_source.get('path')).resolve()
        
        # Obtener valores de proyecto
        publisher = _normalize_publisher_or_exit(
            project_source.get('publisher') or project_source.get('author') or 'influent'
        )
        app_id = project_source.get('shortname') or (project_source.get('name') or base_path.name).strip().lower().replace(' ', '-')
        # ``--name`` es el nombre visible; ``--shortname`` sólo identifica la
        # carpeta y el ejecutable. Antes se pasaba el slug como nombre visible y
        # details.xml, el README y el ProductName perdían el nombre del usuario.
        display_name = (project_source.get('name') or '').strip() or app_id
        version_base = ProjectNameFormatter.normalize_version_base(project_source.get('version') or '1.0.0')
        platform_value = normalize_platform(project_source.get('platform')) if project_source.get('platform') else normalize_platform('Knosthalij')
        description = project_source.get('description') or 'Proyecto creado con Influent Package Maker'
        author_val = project_source.get('author') or 'Unknown'
        
        # Usar ProjectNameFormatter para formato consistente
        timestamp = ProjectNameFormatter.get_timestamp()
        folder_name = _canonical_folder_or_exit(
            publisher, app_id, version_base, platform_value, timestamp
        )
        project_path = base_path / folder_name

        # La carpeta canónica puede existir si se repite `create` con el mismo
        # publisher/app/versión dentro del mismo minuto. Sobrescribirla en
        # silencio borra el trabajo del usuario, así que hace falta `--force`.
        if path_exists(project_path):
            if not kwargs.get('force'):
                print(tr("cli.err_project_exists").format(path=project_path))
                print(tr("cli.project_exists_hint"))
                sys.exit(1)
            print(tr("cli.warn_project_overwrite").format(path=project_path))

        print(tr("cli.project_creating").format(path=project_path))
        try:
            create_project_from_templates(
                project_path,
                publisher,
                app_id,
                display_name,
                author_val,
                platform_value,
                version_base=version_base,
                description=description,
                timestamp=timestamp,
            )
        
            # Copiar icono por defecto. La ruta se resuelve contra la raíz del
            # repositorio y el ejecutable: `create` debe funcionar desde cualquier
            # directorio de trabajo, no solo desde la raíz del proyecto.
            icon_dest = project_path / "app" / "app-icon.ico"
            icon_source = _bundled_app_icon()
            if icon_source is not None:
                import shutil
                shutil.copy(str(icon_source), str(icon_dest))
                print(tr("cli.icon_copied").format(path=icon_dest))
            else:
                print(tr("cli.warn_no_icon"))

            # El updater del proyecto usa su propio icono. La página Crear lo
            # copia, pero el CLI no: MoonFix marcaba como dañado todo proyecto
            # creado desde consola por la falta de ``app/updater-icon.ico``.
            updater_icon = _bundled_app_asset("updater-icon.ico")
            if updater_icon is not None:
                import shutil
                updater_dest = project_path / "app" / "updater-icon.ico"
                shutil.copy(str(updater_icon), str(updater_dest))
                print(tr("cli.icon_copied").format(path=updater_dest))
        except OSError as exc:
            # Carpeta base sin permisos, ruta bajo un archivo o unidad ausente:
            # sin este límite el CLI moría con traceback tras crear a medias.
            print(tr("cli.err_project_create").format(path=project_path, error=exc))
            sys.exit(1)
        
        _safe_print("\n" + tr("cli.project_created").format(path=project_path) + "\n")
        return None
    
    elif action == 'compile_project' and kwargs.get('headless'):
        from lib.blindcubeEngine.BuildThread import FlangCompiler
        
        project_source = data if isinstance(data, dict) else {'path': data}
        base_path = Path(project_source.get('path')).resolve()
        
        # Construir nombre de carpeta para buscar el proyecto
        publisher, app_id = _identity_hints(project_source)
        version_base = ProjectNameFormatter.normalize_version_base(project_source.get('version') or '1.0.0')
        
        # Buscar el proyecto por sus metadatos, no por subcadena del nombre de
        # carpeta: con ``demo`` y ``demo2`` el prefijo elegía el proyecto
        # equivocado. ``locate_project`` compara publisher/app exactos y, si la
        # carpeta base no existe, devuelve None en lugar de reventar.
        project_path = locate_project(
            base_path, publisher=publisher, app_id=app_id, version=version_base
        )
        
        if not project_path:
            print(
                tr("cli.err_project_not_found").format(
                    identity=_identity_label(publisher, app_id), base=base_path
                )
            )
            sys.exit(1)
        
        # Salida explícita si se pidió; si no, la compartida con `--buildthis`:
        # en Termux/Android el artefacto debe quedar en el almacenamiento
        # visible (Download), no en el home privado de la app.
        output_arg = kwargs.get('output')
        if output_arg:
            output_path = Path(output_arg).expanduser().resolve()
        else:
            from lib.platform_detect import compile_output_directory

            output_path = Path(compile_output_directory()).expanduser().resolve()
        _prepare_output_directory(output_path)

        # Plataforma explícita o la del sistema operativo.
        target_platform = kwargs.get('platform') or (
            'Windows' if sys.platform.startswith('win') else 'Linux'
        )
        scripts = kwargs.get('scripts')
        optimize = kwargs.get('optimize')
        compiler_name = _resolve_compiler_name(
            kwargs.get('compiler'), kwargs.get('engine')
        )

        print(tr("cli.build_start_headless"))
        print(tr("cli.build_project").format(path=project_path))
        print(tr("cli.build_output").format(path=output_path))
        print(tr("cli.build_target").format(platform=target_platform))
        compiler = FlangCompiler(
            project_path,
            output_path,
            log_callback=print,
            compiler_name=compiler_name,
            sandbox=kwargs.get('sandbox', True),
            package_password=kwargs.get('password'),
            build_dropper=kwargs.get('dropper', False),
            hardening=kwargs.get('hardening'),
        )
        if scripts:
            compiler.scripts_to_compile = [s.strip() for s in scripts.split(',') if s.strip()]

        if not compiler.parse_details_xml():
            sys.exit(1)

        _validate_compiler_metadata(compiler, target_platform)

        if not compiler.find_scripts():
            sys.exit(1)
        try:
            compiler.compile_mexf_artifacts()
            if not compiler.compile_binaries(target_platform):
                sys.exit(1)
            if not compiler.create_package(target_platform):
                sys.exit(1)

            publisher = compiler.metadata['publisher']
            app = compiler.metadata['app']
            version = compiler.metadata['version']
            platform_suffix = "Knosthalij" if target_platform == "Windows" else "Danenone"
            
            # Usar ProjectNameFormatter para formato consistente
            package_name = ProjectNameFormatter.format_package_folder(publisher, app, version, platform_suffix)
            package_path = output_path / package_name
            iflapp_file = output_path / ProjectNameFormatter.format_iflapp_filename(publisher, app, version, platform_suffix)

            if compiler.hardening_methods:
                print(
                    tr("cli.build_hardening").format(
                        methods=", ".join(compiler.hardening_methods)
                    )
                )
                compiler.apply_hardening(package_path)

            if not compiler.compress_to_iflapp(package_path, iflapp_file):
                sys.exit(1)

            if optimize:
                print(tr("cli.build_optimizing"))
                if not compiler.optimize_binaries():
                    sys.exit(1)

            compiler.verify_in_sandbox(iflapp_file)
            if kwargs.get('dropper'):
                compiler.create_dropper(iflapp_file)

            print(tr("cli.build_done"))
            print(tr("cli.build_package").format(path=iflapp_file))
            
            # El artefacto ya existe; limpiar paquete temporal y proyecto fuente.
            compiler._cleanup_package_folder(package_path, iflapp_file)
            compiler.cleanup_processed_project(iflapp_file)
        except OSError as exc:
            # Proyecto de solo lectura, `dist/` bloqueado o ruta bajo un archivo:
            # el CLI informa y sale con código 1 en lugar de mostrar un traceback.
            print(tr("cli.err_build_filesystem").format(error=exc))
            sys.exit(1)
        finally:
            if hasattr(compiler, '_cleanup_build_artifacts'):
                compiler._cleanup_build_artifacts()
        return None
    
    elif action == 'buildthis' and kwargs.get('headless'):
        from lib.blindcubeEngine.BuildThread import FlangCompiler
        
        project_source = data if isinstance(data, dict) else {'path': data}
        project_path = Path(project_source.get('path')).resolve()
        
        # Verificar que la ruta existe y tiene details.xml
        if not path_exists(project_path):
            print(tr("cli.err_path_missing").format(path=project_path))
            sys.exit(1)
        
        if not path_is_file(project_path / 'details.xml'):
            print(tr("cli.err_not_a_project").format(path=project_path))
            sys.exit(1)
        
        # Usar la salida explícita de CI cuando se proporciona; de lo contrario,
        # conservar la ruta predeterminada de la GUI.
        output_arg = kwargs.get('output')
        if output_arg:
            output_path = Path(output_arg).expanduser().resolve()
        else:
            from lib.platform_detect import compile_output_directory

            output_path = Path(compile_output_directory()).expanduser().resolve()
        _prepare_output_directory(output_path)

        # Detectar plataforma automáticamente salvo que el llamador la fije.
        target_platform = kwargs.get('platform') or (
            'Windows' if sys.platform.startswith('win') else 'Linux'
        )

        print(tr("cli.build_start_current"))

        # Motor explícito: si se indica, su backend manda; si no, se conserva el
        # comportamiento previo (backend por defecto, Nuitka).
        compiler_name = _resolve_compiler_name(
            kwargs.get('compiler'), kwargs.get('engine')
        )

        print(tr("cli.build_project").format(path=project_path))
        print(tr("cli.build_output").format(path=output_path))
        print(tr("cli.build_target_detected").format(platform=target_platform))
        compiler = FlangCompiler(
            project_path,
            output_path,
            log_callback=print,
            compiler_name=compiler_name,
            sandbox=kwargs.get('sandbox', True),
            package_password=kwargs.get('password'),
            build_dropper=kwargs.get('dropper', False),
            hardening=kwargs.get('hardening'),
        )

        if not compiler.parse_details_xml():
            sys.exit(1)

        _validate_compiler_metadata(compiler, target_platform)

        if not compiler.find_scripts():
            sys.exit(1)
        try:
            compiler.compile_mexf_artifacts()
            if not compiler.compile_binaries(target_platform):
                sys.exit(1)
            if not compiler.create_package(target_platform):
                sys.exit(1)

            publisher = compiler.metadata['publisher']
            app = compiler.metadata['app']
            version = compiler.metadata['version']
            platform_suffix = "Knosthalij" if target_platform == "Windows" else "Danenone"
            
            # Usar ProjectNameFormatter para formato consistente
            package_name = ProjectNameFormatter.format_package_folder(publisher, app, version, platform_suffix)
            package_path = output_path / package_name
            iflapp_file = output_path / ProjectNameFormatter.format_iflapp_filename(publisher, app, version, platform_suffix)

            if compiler.hardening_methods:
                print(
                    tr("cli.build_hardening").format(
                        methods=", ".join(compiler.hardening_methods)
                    )
                )
                compiler.apply_hardening(package_path)

            if not compiler.compress_to_iflapp(package_path, iflapp_file):
                sys.exit(1)

            compiler.verify_in_sandbox(iflapp_file)
            if kwargs.get('dropper'):
                compiler.create_dropper(iflapp_file)

            print(tr("cli.build_done"))
            print(tr("cli.build_package").format(path=iflapp_file))
            
            # El artefacto ya existe; limpiar paquete temporal y proyecto fuente.
            compiler._cleanup_package_folder(package_path, iflapp_file)
            compiler.cleanup_processed_project(iflapp_file)
        except OSError as exc:
            # Proyecto de solo lectura, `dist/` bloqueado o ruta bajo un archivo:
            # el CLI informa y sale con código 1 en lugar de mostrar un traceback.
            print(tr("cli.err_build_filesystem").format(error=exc))
            sys.exit(1)
        finally:
            if hasattr(compiler, '_cleanup_build_artifacts'):
                compiler._cleanup_build_artifacts()
        return None
    
    elif action == 'repair_project' and kwargs.get('headless'):
        from lib.makeselfEngine.template_engine import normalize_platform, repair_project_from_templates
        
        project_source = data if isinstance(data, dict) else {'path': data}
        base_path = Path(project_source.get('path')).resolve()
        
        # Construir nombre de carpeta para buscar el proyecto
        publisher, app_id = _identity_hints(project_source)
        version_raw_input = str(project_source.get('version') or '1.0.0').strip()
        try:
            version_base, _ = ProjectNameFormatter.version_components(version_raw_input)
        except ValueError:
            # Compatibilidad con proyectos antiguos: v1-YY.MM-HH.MM-platform,
            # que todavía no tienen una versión base con punto.
            match = re.match(r'^v?(\d+)(?:\.(\d+))?(?:\.(\d+))?', version_raw_input)
            if match:
                major, minor, patch = match.groups()
                version_base = f"{major}.{minor or '0'}"
                if patch is not None:
                    version_base += f".{patch}"
            else:
                version_base = '1.0'
        
        # Buscar el proyecto por sus metadatos, no por subcadena del nombre de
        # carpeta: con ``demo`` y ``demo2`` el prefijo elegía el proyecto
        # equivocado. ``locate_project`` compara publisher/app exactos y, si la
        # carpeta base no existe, devuelve None en lugar de reventar.
        # ``--project`` apunta a la carpeta exacta y permite reparar proyectos
        # fuera de la carpeta base (la TUI lo usa con la ruta manual).
        explicit_project = project_source.get('project')
        if not explicit_project and not app_id:
            # Sin ruta ni identidad no hay proyecto que localizar; el aviso lo
            # dice en vez de buscar ``influent.`` en la carpeta base.
            print(tr("cli.err_moonfix_identity"))
            sys.exit(1)
        if explicit_project:
            project_path = Path(explicit_project).expanduser().resolve()
            if not path_exists(project_path):
                print(tr("cli.err_path_missing").format(path=project_path))
                sys.exit(1)
            if not path_is_file(project_path / 'details.xml') and not _looks_like_project(
                project_path
            ):
                print(tr("cli.err_not_a_project").format(path=project_path))
                sys.exit(1)
        else:
            project_path = locate_project(
                base_path, publisher=publisher, app_id=app_id, version=version_base
            )
        
        if not project_path:
            print(
                tr("cli.err_project_not_found").format(
                    identity=_identity_label(publisher, app_id), base=base_path
                )
            )
            sys.exit(1)
        
        details_path = project_path / 'details.xml'
        name = project_source.get('name') or project_path.name
        author = project_source.get('author') or 'Unknown'
        platform_value = None
        # Reparar no debe borrar lo que escribió el autor: sin ``description``
        # explícita, la reparación conserva la del propio ``details.xml``.
        description = ''

        # La carpeta canónica es la fuente de identidad cuando ``details.xml``
        # falta **o no se puede leer**: es justo el archivo que la reparación
        # reconstruye, así que un ``ParseError`` no puede dejar la identidad
        # vacía mientras el nombre sí la declara.
        folder_identity = (
            ProjectNameFormatter.parse_project_folder(project_path.name) or {}
        )
        details_readable = False
        details_name = ''

        if path_exists(details_path):
            try:
                # ``ET.parse`` resuelve la codificación por los bytes y un
                # ``details.xml`` guardado como «Unicode» (UTF-16) conserva la
                # declaración ``encoding="utf-8"``: el analizador abortaba con
                # «encoding specified in the XML declaration is incorrect» y la
                # reparación perdía la descripción y el nombre del autor.
                root = read_xml_tolerant(details_path)
                publisher = root.findtext('publisher') or root.findtext('empresa') or publisher
                app_id = root.findtext('app') or root.findtext('name') or app_id
                details_name = (root.findtext('name') or '').strip()
                name = details_name or name
                author = root.findtext('author') or root.findtext('autor') or author
                description = (root.findtext('description') or '').strip()
                version_raw = (root.findtext('version') or version_raw_input).strip()
                try:
                    version_base, _ = ProjectNameFormatter.version_components(version_raw)
                except ValueError:
                    match = re.match(r'^v?(\d+)(?:\.(\d+))?(?:\.(\d+))?', version_raw)
                    if match:
                        major, minor, patch = match.groups()
                        version_base = f"{major}.{minor or '0'}"
                        if patch is not None:
                            version_base += f".{patch}"
                # Los proyectos antiguos pueden declarar la plataforma como <with>
                # o <target> en lugar de usar <platform>. No asumir Windows cuando
                # el metadato Linux ya está presente.
                platform_text = (
                    root.findtext('platform')
                    or root.findtext('with')
                    or root.findtext('target')
                    or ''
                ).strip()
                # Sin plataforma declarada no se asume Windows: la carpeta
                # canónica la lleva en el sufijo y, si tampoco, decide el SO.
                if platform_text:
                    platform_value = normalize_platform(platform_text)
                details_readable = True
            except Exception as e:
                # _safe_print degrada el símbolo en consolas cp1252; sin él el
                # aviso lanzaba UnicodeEncodeError y abortaba MoonFix.
                _safe_print(
                    tr("cli.warn_details_unreadable").format(error=e),
                    stream=sys.stderr,
                )

        if details_readable:
            # Un ``details.xml`` legible manda; la carpeta sólo completa lo que
            # falte (proyectos antiguos sin ``<publisher>`` o ``<app>``).
            publisher = publisher or folder_identity.get('publisher')
            app_id = app_id or folder_identity.get('app')
            if not platform_value:
                platform_value = folder_identity.get('platform')
            if not project_source.get('name') and not details_name:
                name = app_id or name
        else:
            # MoonFix reconstruye ``details.xml``: sin identidad legible, ésta
            # sale del nombre canónico de la carpeta y, como respaldo, de los
            # argumentos del CLI.
            publisher = folder_identity.get('publisher') or publisher
            app_id = folder_identity.get('app') or app_id
            version_base = folder_identity.get('version') or version_base
            if folder_identity.get('platform'):
                platform_value = folder_identity['platform']
            if not project_source.get('name'):
                name = app_id or name

        if not app_id:
            # Sin ``details.xml`` y con una carpeta no canónica no hay de dónde
            # sacar la identidad: antes se pasaba ``None`` a la plantilla y el
            # CLI moría con un AttributeError en build_variables().
            print(tr("cli.err_moonfix_unknown_identity").format(path=project_path))
            sys.exit(1)

        if not platform_value:
            if sys.platform.startswith('linux'):
                platform_value = 'Danenone'
            elif sys.platform.startswith('win'):
                platform_value = 'Knosthalij'
            else:
                platform_value = 'AlphaCube'

        print(tr("cli.moonfix_start").format(path=project_path))
        print(tr("cli.moonfix_target").format(platform=platform_value))

        # Un proyecto sin ``details.xml`` y con carpeta no canónica no declara
        # publisher en ningún sitio: se usa el de la ley de nombres, igual que
        # ``normalize_publisher('')``, en vez de pasar ``None`` a la plantilla.
        publisher = publisher or 'Influent'

        try:
            result = repair_project_from_templates(
                project_path,
                publisher,
                app_id,
                name,
                author,
                platform_value,
                version_base=version_base,
                description=description,
            )
        except ValueError as exc:
            print(tr("cli.err_invalid_metadata").format(error=exc))
            sys.exit(1)
        except OSError as exc:
            # Proyecto de solo lectura, carpeta borrada a mitad o ruta bajo un
            # archivo: el CLI no debe terminar con traceback.
            print(tr("cli.err_project_repair").format(path=project_path, error=exc))
            sys.exit(1)
        repaired_files = result.get('files', [])
        print(tr("cli.moonfix_done").format(count=len(repaired_files)))
        for item in repaired_files:
            print(f"  - {item}")
        return None
    
    # Si no es shell action ni headless, necesitamos GUI
    if gui_class is None:
        print(tr("cli.err_needs_gui").format(action=action))
        return None
    
    from PyQt6.QtWidgets import QApplication
    
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    
    window = gui_class(compact_mode=compact, shell_mode=shell_mode)
    
    # Manejar acción GUI
    if not _handle_gui_actions(window, action, data):
        print(tr("cli.warn_unknown_action").format(action=action))
    
    return window
