# -*- coding: utf-8 -*-
"""El subcomando ``compile`` debe respetar los flags globales del build.

``packagemaker.py --compiler zipapp compile ...`` elegía Nuitka igualmente: el
backend explícito, la contraseña, el sandbox, el dropper y el blindaje se
quedaban fuera de ``kwargs`` y el build caía en el valor por defecto (en Linux
sin ``patchelf`` fallaba aunque ``zipapp`` estuviera disponible).
"""

from lib.cliHandler import CLIHandler, _resolve_compiler_name

PROJECT = ["--name", "Demo", "--shortname", "demo", "--publisher", "Acme"]


def _options(argv, tmp_path):
    handler = CLIHandler(base_dir=str(tmp_path))
    args = handler.parser.parse_args(argv)
    action, _data, options = handler.get_action(args)
    assert action == "compile_project"
    return options


def test_compile_forwards_the_explicit_backend(tmp_path):
    options = _options(["--compiler", "zipapp", "compile", *PROJECT], tmp_path)
    assert options["compiler"] == "zipapp"


def test_compile_forwards_sandbox_password_dropper_and_hardening(tmp_path):
    options = _options(
        [
            "--no-sandbox",
            "--password",
            "s3cret",
            "--dropper",
            "--harden",
            "strip,checksum",
            "compile",
            *PROJECT,
        ],
        tmp_path,
    )
    assert options["sandbox"] is False
    assert options["password"] == "s3cret"
    assert options["dropper"] is True
    assert options["hardening"] == ["strip", "checksum"]


def test_compile_forwards_output_platform_and_engine(tmp_path):
    options = _options(
        [
            "--output",
            "/tmp/out",
            "--platform",
            "Windows",
            "--engine",
            "flatcube",
            "compile",
            *PROJECT,
        ],
        tmp_path,
    )
    assert options["output"] == "/tmp/out"
    assert options["platform"] == "Windows"
    assert options["engine"] == "flatcube"


def test_explicit_engine_wins_over_the_backend():
    assert _resolve_compiler_name(None, "flatcube") == "pyinstaller"
    assert _resolve_compiler_name("zipapp", "blindcube") == "nuitka"
    assert _resolve_compiler_name("zipapp", None) == "zipapp"


def test_a_backend_discarded_by_the_engine_is_warned(capsys):
    """``--engine`` descartaba ``--compiler`` sin decirlo."""
    assert _resolve_compiler_name("zipapp", "blindcube") == "nuitka"
    output = capsys.readouterr().out
    assert "--compiler zipapp" in output
    assert "nuitka" in output


def test_no_warning_when_the_backend_matches_or_is_absent(capsys):
    _resolve_compiler_name("nuitka", "blindcube")
    _resolve_compiler_name(None, "blindcube")
    _resolve_compiler_name("zipapp", None)
    assert "--compiler" not in capsys.readouterr().out


def test_compile_keeps_the_sandbox_and_defaults_when_not_given(tmp_path):
    options = _options(["compile", *PROJECT], tmp_path)
    assert options["compiler"] is None
    assert options["sandbox"] is True
    assert options["password"] is None
    assert options["dropper"] is False
    assert options["hardening"] is None
    assert options["output"] is None
    assert options["platform"] is None
    assert options["engine"] is None
