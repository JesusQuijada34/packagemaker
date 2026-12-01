# -*- coding: utf-8 -*-
"""El CLI headless sigue el idioma de la interfaz (R-9f3c1d58, issue #14).

``lib/cliHandler.py`` imprimía sus mensajes en español escrito a mano y nunca
inicializaba ``i18n``: con la interfaz en inglés, ``--list-compilers``,
``--list-hardening`` y ``--list-fonts`` seguían respondiendo en español. El CLI
corre sin ``QApplication``, así que ``load_translation()`` no servía; ahora
``initialize_headless()`` carga el catálogo sin ventana.
"""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

LANG_DIR = ROOT / "lang"
LANGUAGES = (
    "es",
    "en",
    "fr",
    "de",
    "it",
    "pt",
    "nl",
    "pl",
    "tr",
    "ru",
    "ja",
    "ko",
    "zh",
    "ar",
)

#: Palabras que se escriben igual en el idioma de destino y en inglés.
_COGNATES = {
    "cli.engines_standard",
    "cli.label_format",
    "cli.label_section",
    "cli.err_generic",
    "cli.pkg_version",
    "cli.build_project",
    "cli.shell_info_mime",
}


def _flatten(data, prefix=""):
    flat = {}
    for key, value in data.items():
        if key.startswith("_"):
            continue
        full = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            flat.update(_flatten(value, full))
        else:
            flat[full] = value
    return flat


def _catalog(code):
    return _flatten(json.loads((LANG_DIR / f"{code}.json").read_text(encoding="utf-8")))


@pytest.fixture()
def cli_language():
    """Fija el idioma del proceso y lo restaura al terminar."""
    from lib import i18n as i18n_module

    previous = i18n_module.i18n.get_current_lang()

    def _set(code):
        i18n_module.i18n.initialize_headless(code)

    try:
        yield _set
    finally:
        i18n_module.i18n.initialize_headless(previous)


def test_headless_initialization_needs_no_application():
    from lib.i18n import i18n, tr

    assert i18n.initialize_headless("en") == "en"
    assert i18n.get_current_lang() == "en"
    # Sin red: la traducción automática queda apagada en el CLI.
    assert i18n._auto_translate is False
    assert tr("cli.build_done") == "[OK] Build completed successfully"


def test_compiler_report_follows_the_language(cli_language, capsys):
    from lib.cliHandler import CompilerReportHelper

    cli_language("en")
    compiler_report_helper = CompilerReportHelper()
    compiler_report_helper.report()
    out = capsys.readouterr().out
    assert "Available compilers:" in out
    assert "Compiladores disponibles:" not in out


def test_hardening_and_font_reports_follow_the_language(cli_language, capsys):
    from lib.cliHandler import FontReportHelper, HardeningReportHelper

    cli_language("en")
    HardeningReportHelper.report()
    FontReportHelper.report()
    out = capsys.readouterr().out
    assert "Available hardening methods:" in out
    assert "Interface fonts:" in out
    for spanish in ("Métodos de blindaje disponibles:", "Fuentes de la interfaz:"):
        assert spanish not in out


def test_cli_reads_the_saved_language_preference(monkeypatch):
    import lib.pm_data as pm_data
    from lib import cliHandler, i18n as i18n_module

    class _Store:
        def get_user(self, key, default=None):
            return "fr" if key == "language" else default

    monkeypatch.setattr(pm_data, "get_pm_data", lambda: _Store())
    try:
        assert cliHandler._init_cli_language() == "fr"
        assert i18n_module.i18n.get_current_lang() == "fr"
        assert i18n_module.tr("cli.build_done").startswith("[OK] Compilation terminée")
    finally:
        i18n_module.i18n.initialize_headless("es")


def test_cli_falls_back_to_spanish_without_a_store(monkeypatch):
    import lib.pm_data as pm_data
    from lib import cliHandler, i18n as i18n_module

    def _broken():
        raise OSError("sin data/pm.data")

    monkeypatch.setattr(pm_data, "get_pm_data", _broken)
    try:
        assert cliHandler._init_cli_language() == "es"
    finally:
        i18n_module.i18n.initialize_headless("es")


def test_every_cli_key_exists_in_all_catalogs():
    from tools.translations_cli import CLI_SOURCE

    missing = {}
    for code in LANGUAGES:
        catalog = _catalog(code)
        absent = sorted(key for key in CLI_SOURCE if key not in catalog)
        if absent:
            missing[code] = absent
    assert missing == {}


def test_every_cli_key_has_a_real_translation():
    from tools.translations_cli import CLI_SOURCE

    english = _catalog("en")
    offenders = {}
    for code in LANGUAGES:
        if code in ("es", "en"):
            continue
        catalog = _catalog(code)
        untranslated = sorted(
            key
            for key in CLI_SOURCE
            if key not in _COGNATES and catalog.get(key) == english.get(key)
        )
        if untranslated:
            offenders[code] = untranslated
    assert offenders == {}


def test_create_guard_message_follows_the_language(tmp_path, cli_language, capsys, monkeypatch):
    """El aviso de «el proyecto ya existe» también sale traducido."""
    from lib import cliHandler

    templates = ROOT / "src" / "templates"
    if not templates.is_dir():
        pytest.skip("plantillas no disponibles en este bundle")

    cli_language("en")
    monkeypatch.setattr(cliHandler, "_init_cli_language", lambda: "en")
    data = {
        "path": str(tmp_path),
        "name": "I18n Demo",
        "shortname": "i18n-demo",
        "publisher": "Influent",
        "author": "Influent",
        "version": "1.0.0",
        "platform": "Knosthalij",
    }
    cliHandler.handle_cli_action("create_project", data, None, headless=True)
    # Segunda creación con el mismo nombre canónico: sin --force debe abortar.
    with pytest.raises(SystemExit):
        cliHandler.handle_cli_action("create_project", data, None, headless=True)
    out = capsys.readouterr().out
    assert "The project already exists:" in out
    assert "Usa --force para sobrescribirlo." not in out


def test_shell_plan_error_follows_the_language(cli_language, capsys):
    """``--shell-plan`` ya no responde en español (R-9f3c1d58, ciclo 122)."""
    from lib.cliHandler import MexfShellHelper

    cli_language("en")
    assert MexfShellHelper.plan({"path": "/nonexistent/app.mexf", "json": True}) is False
    err = capsys.readouterr().err
    assert "Could not read the shell plan" in err
    assert "No se pudo leer el plan de shell" not in err


def test_shell_info_messages_follow_the_language(cli_language, capsys):
    """``--shell-info`` traduce tanto el argumento ausente como el archivo perdido."""
    from lib.cliHandler import NativeShellHelper

    cli_language("en")
    assert NativeShellHelper.info({"json": True}) is False
    err = capsys.readouterr().err
    assert "You must provide a file with --shell-info" in err

    assert NativeShellHelper.info({"path": "/nonexistent/paquete.iflapp", "json": True}) is False
    err = capsys.readouterr().err
    assert "The file does not exist or is not accessible" in err
    assert "No existe el archivo" not in err


def test_shell_labels_follow_the_language(cli_language):
    """Las etiquetas del plan y del registro del shell salen del catálogo."""
    from lib.i18n import tr

    cli_language("en")
    assert tr("cli.shell_plan_title").format(name="Demo", id="demo") == "Shell plan: Demo  (demo)"
    assert tr("cli.shell_plan_associations").format(count=2).startswith("Associations")
    assert tr("cli.shell_plan_menus").format(count=1).startswith("Menus")
    assert tr("cli.shell_plan_environment").format(count=3).startswith("Environment")
    assert tr("cli.shell_written").format(path="/x").startswith("[OK] written:")
    assert tr("cli.shell_removed").format(path="/x").startswith("[OK] removed:")
    assert tr("cli.warn_skipped").format(item="x").startswith("[WARN] Skipped:")
    assert tr("cli.shell_integration_written").format(path="/x").startswith("[OK] Integration written:")
    assert tr("cli.preview_exported").format(path="/x").startswith("[OK] Preview exported:")
    assert tr("cli.err_shell_integration").startswith("[ERROR] Could not register the shell integration")


def test_ide_arguments_follow_the_language(cli_language, capsys):
    """La familia ``--ide-*`` ya no responde en español (R-9f3c1d58, ciclo 123)."""
    from lib.cliHandler import IflappIdeHelper

    cli_language("en")
    assert IflappIdeHelper.scan({"path": None}) is False
    out = capsys.readouterr().out
    assert "You must provide the project folder with --ide-scan" in out

    assert IflappIdeHelper.compile({"path": None}) is False
    out = capsys.readouterr().out
    assert "You must provide the project folder with --ide-compile" in out

    assert IflappIdeHelper.execute({"path": None}) is False
    out = capsys.readouterr().out
    assert "You must provide the script with --ide-run or --ide-debug" in out

    assert IflappIdeHelper.execute({"path": "/nonexistent/guion.py"}) is False
    out = capsys.readouterr().out
    assert "The script does not exist or is not accessible" in out
    for spanish in (
        "Debes indicar la carpeta",
        "Debes indicar el guion",
        "No existe el guion",
    ):
        assert spanish not in out


def test_ide_labels_follow_the_language(cli_language):
    """Las etiquetas del escaneo y del compilado del IDE salen del catálogo."""
    from lib.i18n import tr

    cli_language("en")
    assert tr("cli.ide_project").format(path="/x").startswith("Project")
    assert tr("cli.ide_identity").format(identity="a.b 1.0").startswith("Identity")
    assert tr("cli.ide_scripts").format(scripts="main.py").startswith("Scripts")
    assert tr("cli.ide_none") == "(none)"
    assert tr("cli.ide_no_entry") == "(no entry point)"
    assert tr("cli.ide_no_icon") == "(no icon)"
    assert tr("cli.ide_mexf_present").endswith("yes")
    assert tr("cli.ide_mexf_absent").endswith("no")
    assert tr("cli.ide_backend").format(backend="zipapp").startswith("Compiler")
    assert tr("cli.ide_artifacts").format(count=2).startswith("Artifacts")
    assert tr("cli.ide_debugging").format(script="main.py", count=3).startswith("Debugging")
    assert tr("cli.ide_exit_code").format(status="OK", code=0).startswith("[OK] exit code")
    assert tr("cli.ide_missing").format(items="x").startswith("[WARN] Missing")
