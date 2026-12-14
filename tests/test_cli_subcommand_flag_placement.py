# -*- coding: utf-8 -*-
"""Los flags del build valen antes o después del subcomando.

``packagemaker.py --platform Linux create ...`` creaba un proyecto Knosthalij
(Windows) porque el subparser ``create`` redefinía ``--platform`` con su propio
default y pisaba el valor que ya había leído el parser principal; ``--headless``
sufría lo mismo. En ``compile`` el problema era el contrario: los flags del
build sólo existían en el parser global, así que ``compile --compiler zipapp``
abortaba con «unrecognized arguments».
"""

import pytest

from lib.cliHandler import CLIHandler

PROJECT = ["--name", "Demo", "--shortname", "demo", "--publisher", "Acme"]


@pytest.fixture
def handler(tmp_path):
    return CLIHandler(base_dir=str(tmp_path))


def _action(handler, argv):
    return handler.get_action(handler.parser.parse_args(argv))


def test_build_flags_are_accepted_after_the_compile_subcommand(handler):
    _name, _data, options = _action(
        handler,
        [
            "compile",
            *PROJECT,
            "--compiler",
            "zipapp",
            "--output",
            "/tmp/out",
            "--platform",
            "Windows",
            "--engine",
            "flatcube",
            "--password",
            "s3cret",
            "--dropper",
            "--no-sandbox",
            "--harden",
            "strip,checksum",
        ],
    )
    assert options["compiler"] == "zipapp"
    assert options["output"] == "/tmp/out"
    assert options["platform"] == "Windows"
    assert options["engine"] == "flatcube"
    assert options["password"] == "s3cret"
    assert options["dropper"] is True
    assert options["sandbox"] is False
    assert options["hardening"] == ["strip", "checksum"]


def test_build_flags_before_the_subcommand_survive_its_defaults(handler):
    _name, _data, options = _action(
        handler,
        ["--compiler", "zipapp", "--output", "/tmp/out", "compile", *PROJECT],
    )
    assert options["compiler"] == "zipapp"
    assert options["output"] == "/tmp/out"


def test_compile_defaults_do_not_leak_a_backend(handler):
    _name, _data, options = _action(handler, ["compile", *PROJECT])
    assert options["compiler"] is None
    assert options["output"] is None
    assert options["platform"] is None
    assert options["sandbox"] is True


def test_create_keeps_the_global_platform(handler):
    _name, data, _options = _action(handler, ["--platform", "Linux", "create", *PROJECT])
    assert data["platform"] == "Danenone"


def test_create_accepts_the_platform_after_the_subcommand(handler):
    _name, data, _options = _action(handler, ["create", *PROJECT, "--platform", "linux"])
    assert data["platform"] == "Danenone"


def test_create_without_platform_still_targets_windows(handler):
    _name, data, _options = _action(handler, ["create", *PROJECT])
    assert data["platform"] == "Knosthalij"


def test_global_headless_reaches_create(handler):
    _name, _data, options = _action(handler, ["--headless", "create", *PROJECT])
    assert options["headless"] is True


def test_subcommands_accept_headless_after_the_name(handler):
    assert _action(handler, ["create", *PROJECT, "--headless"])[2]["headless"] is True
    assert _action(handler, ["compile", *PROJECT, "--headless"])[2]["headless"] is True
    assert _action(handler, ["moonfix", *PROJECT, "--headless"])[2]["headless"] is True


def test_moonfix_accepts_an_explicit_project_path(handler):
    _name, data, _options = _action(
        handler, ["moonfix", *PROJECT, "--project", "/tmp/elsewhere/project"]
    )
    assert data["project"] == "/tmp/elsewhere/project"
