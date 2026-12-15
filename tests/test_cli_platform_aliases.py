# -*- coding: utf-8 -*-
"""``--platform`` acepta los nombres canónicos y sus alias en cualquier grafía.

``create`` sólo aceptaba ``win``/``linux``/``all`` y ``compile`` sólo
``Linux``/``Windows``: la misma etiqueta no valía en los dos subcomandos y los
nombres canónicos de la ley (``Danenone``/``Knosthalij``/``AlphaCube``)
abortaban con «invalid choice» aunque
``lib.platform_detect.normalize_platform()`` los conoce y el resto de la
aplicación los usa.
"""

import pytest

from lib.cliHandler import CLIHandler

PROJECT = ["--name", "Demo", "--shortname", "demo", "--publisher", "Acme"]


@pytest.fixture
def handler(tmp_path):
    return CLIHandler(base_dir=str(tmp_path))


def _action(handler, argv):
    return handler.get_action(handler.parser.parse_args(argv))


@pytest.mark.parametrize(
    "label,expected",
    [
        ("Danenone", "Danenone"),
        ("danenone", "Danenone"),
        ("Linux", "Danenone"),
        ("linux", "Danenone"),
        ("Knosthalij", "Knosthalij"),
        ("Windows", "Knosthalij"),
        ("win", "Knosthalij"),
        ("AlphaCube", "AlphaCube"),
        ("multi", "AlphaCube"),
        ("all", "AlphaCube"),
    ],
)
def test_create_accepts_every_platform_label(handler, label, expected):
    _name, data, _options = _action(handler, ["create", *PROJECT, "--platform", label])
    assert data["platform"] == expected


@pytest.mark.parametrize(
    "label,expected",
    [
        ("Danenone", "Linux"),
        ("linux", "Linux"),
        ("Linux", "Linux"),
        ("Knosthalij", "Windows"),
        ("windows", "Windows"),
        ("Windows", "Windows"),
        ("AlphaCube", None),
        ("multi", None),
        ("all", None),
    ],
)
def test_compile_accepts_every_platform_label(handler, label, expected):
    _name, _data, options = _action(handler, ["compile", *PROJECT, "--platform", label])
    assert options["platform"] == expected


def test_compile_platform_before_the_subcommand_is_normalized(handler):
    _name, _data, options = _action(
        handler, ["--platform", "Knosthalij", "compile", *PROJECT]
    )
    assert options["platform"] == "Windows"


def test_compile_accepts_auto(handler):
    _name, _data, options = _action(handler, ["compile", *PROJECT, "--platform", "auto"])
    assert options["platform"] is None


@pytest.mark.parametrize("argv", [["create", *PROJECT], ["compile", *PROJECT]])
def test_unknown_platform_is_rejected(handler, argv):
    with pytest.raises(SystemExit):
        handler.parser.parse_args([*argv, "--platform", "beos"])


def test_create_rejects_auto(handler):
    """Un proyecto necesita una plataforma concreta: ``auto`` no vale aquí."""
    with pytest.raises(SystemExit):
        handler.parser.parse_args(["create", *PROJECT, "--platform", "auto"])
