# -*- coding: utf-8 -*-
"""Líneas de ``requirements.txt`` convertidas en argumentos válidos de ``pip``.

El sandbox del build y el entorno de los motores arman ``pip install`` con la
lista de líneas ya separada, así que la limpieza que hace ``pip`` con ``-r``
tiene que ocurrir aquí.
"""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lib.requirement_lines import requirement_lines, requirement_name, strip_comment


def test_inline_comments_are_removed_like_pip_does():
    assert strip_comment("PyQt6==6.7.0  # ventana") == "PyQt6==6.7.0"
    assert strip_comment("requests>=2.31\t# red") == "requests>=2.31"
    assert strip_comment("# sólo comentario") == ""
    assert strip_comment("requests") == "requests"


def test_hash_inside_a_reference_is_not_a_comment():
    url = "demo @ https://example.com/demo.whl#sha256=abc"
    assert strip_comment(url) == url
    assert strip_comment("pkg==1.0#local") == "pkg==1.0#local"


def test_escaped_hash_stays_literal():
    assert strip_comment(r"pkg==1.0\#1") == "pkg==1.0#1"


def test_requirement_name_ignores_comments_and_options():
    assert requirement_name("requests[security]==2.31  # red") == "requests"
    assert requirement_name("-r other.txt") == ""
    assert requirement_name("   # comentario") == ""
    assert requirement_name("") == ""
    assert requirement_name("demo @ https://example.com/demo.whl#sha256=abc") == "demo"


def test_requirement_lines_returns_clean_packages(tmp_path):
    text = (
        "# dependencias\n"
        "\n"
        "PyQt6==6.7.0  # ventana\n"
        "requests>=2.31\t# red\n"
        "demo @ https://example.com/demo.whl#sha256=abc\n"
    )
    assert requirement_lines(text, base_dir=tmp_path) == [
        "PyQt6==6.7.0",
        "requests>=2.31",
        "demo @ https://example.com/demo.whl#sha256=abc",
    ]


def test_option_paths_are_resolved_against_the_requirements_file(tmp_path):
    text = "-r requirements-dev.txt\n-e .\n-f ./wheels\n--requirement=base.txt\n"
    assert requirement_lines(text, base_dir=tmp_path, allow_options=True) == [
        "-r",
        str(tmp_path / "requirements-dev.txt"),
        "-e",
        str(tmp_path),
        "-f",
        str(tmp_path / "wheels"),
        "--requirement",
        str(tmp_path / "base.txt"),
    ]


def test_attached_short_option_is_split(tmp_path):
    assert requirement_lines("-rbase.txt\n", base_dir=tmp_path, allow_options=True) == [
        "-r",
        str(tmp_path / "base.txt"),
    ]


def test_references_and_absolute_paths_are_left_untouched(tmp_path):
    absolute = tmp_path / "otro.txt"
    text = f"-r {absolute}\n-e git+https://example.com/demo.git#egg=demo\n"
    assert requirement_lines(text, base_dir=tmp_path, allow_options=True) == [
        "-r",
        str(absolute),
        "-e",
        "git+https://example.com/demo.git#egg=demo",
    ]


def test_options_are_dropped_when_not_allowed(tmp_path):
    text = "requests\n-r dev.txt\n--index-url https://pypi.org/simple\n"
    assert requirement_lines(text, base_dir=tmp_path) == ["requests"]


def test_several_options_on_one_line_are_split_like_pip(tmp_path):
    text = "-r base.txt -c constraints.txt\n"
    assert requirement_lines(text, base_dir=tmp_path, allow_options=True) == [
        "-r",
        str(tmp_path / "base.txt"),
        "-c",
        str(tmp_path / "constraints.txt"),
    ]


def test_flag_options_on_one_line_stay_flags(tmp_path):
    text = "--no-index --pre\n"
    assert requirement_lines(text, base_dir=tmp_path, allow_options=True) == [
        "--no-index",
        "--pre",
    ]


def test_continued_option_line_is_joined_like_pip(tmp_path):
    text = "--find-links ./wheels \\\n    --trusted-host pypi.example.com\n"
    assert requirement_lines(text, base_dir=tmp_path, allow_options=True) == [
        "--find-links",
        str(tmp_path / "wheels"),
        "--trusted-host",
        "pypi.example.com",
    ]


def test_continued_requirement_line_is_joined_like_pip(tmp_path):
    text = "demo @ https://example.com/demo.whl \\\n    # comentario\n"
    assert requirement_lines(text, base_dir=tmp_path) == [
        "demo @ https://example.com/demo.whl",
    ]


def test_comment_line_ending_with_backslash_does_not_swallow_the_next_line(tmp_path):
    text = "# nota \\\nrequests==2.31\n"
    assert requirement_lines(text, base_dir=tmp_path) == ["requests==2.31"]


def test_quoted_option_value_with_spaces_is_kept_whole(tmp_path):
    text = '--find-links "./mis wheels"\n'
    assert requirement_lines(text, base_dir=tmp_path, allow_options=True) == [
        "--find-links",
        str(tmp_path / "mis wheels"),
    ]


def test_backslashes_in_option_values_are_not_escapes(tmp_path):
    text = "-f wheels\\win64\n"
    assert requirement_lines(text, base_dir=tmp_path, allow_options=True) == [
        "-f",
        os.path.join(str(tmp_path), "wheels\\win64"),
    ]
