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

from lib.requirement_lines import (
    has_requirement_options,
    join_continuations,
    requirement_lines,
    requirement_name,
    split_requirement_options,
    strip_comment,
)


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


def test_requirement_name_reads_direct_references():
    """Una URL o VCS no se llama ``https``/``git``: se deduce del archivo o egg."""
    wheel = (
        "https://files.pythonhosted.org/packages/aa/bb/"
        "PyQt6-6.7.0-cp39-abi3-manylinux_2_28_x86_64.whl"
    )
    assert requirement_name(wheel) == "pyqt6"
    assert requirement_name("git+https://example.com/app.git#egg=my-app") == "my-app"
    assert requirement_name("./local-1.0.tar.gz") == "local"
    assert requirement_name("../wheels/my-pkg-1.0-py3-none-any.whl") == "my-pkg"
    assert requirement_name("/opt/wheels/requests-2.31.0-py3-none-any.whl") == "requests"
    assert requirement_name("https://example.com/download") == ""


def test_requirement_name_reads_bare_archive_filenames():
    """Un archivo local sin prefijo también es una referencia para ``pip``.

    ``PyQt6-6.7.0-…whl`` (o ``wheels/…whl``) se nombraba con el nombre completo
    del archivo, así que ``_venv_has_pyqt6()`` no veía PyQt6 y Nuitka compilaba
    sin ``--enable-plugin=pyqt6`` (R-3f9c7a52).
    """
    assert requirement_name("requests-2.31.0-py3-none-any.whl") == "requests"
    assert requirement_name("PyQt6-6.7.0-cp39-cp39-win_amd64.whl") == "pyqt6"
    assert requirement_name("my-pkg-1.0.tar.gz") == "my-pkg"
    assert requirement_name("wheels/requests-2.31.0-py3-none-any.whl") == "requests"
    assert requirement_name("PyQt6-6.7.0-cp39-cp39-win_amd64.whl  # ventana") == "pyqt6"
    # PEP 508: ``nombre @ url`` se nombra por el nombre, no por el archivo.
    assert requirement_name("foo @ https://downloads.example/bar-1.0-py3-none-any.whl") == "foo"
    assert requirement_name("pkg[extra] @ https://x/otro-1.0.tar.gz#sha256=abc") == "pkg"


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


# --- Codificación del archivo (R-4f8c2e91) --------------------------------

from lib.requirement_lines import decode_requirements_bytes  # noqa: E402
from lib.blindcubeEngine.build_sandbox import project_requirements  # noqa: E402
from lib.engine_core import load_requirements  # noqa: E402

REQUIREMENTS_TEXT = "# dependencias\nPyQt6==6.7.0\nrequests>=2.31  # red\n"


def test_decode_reads_what_notepad_saves_as_unicode(tmp_path):
    assert decode_requirements_bytes(REQUIREMENTS_TEXT.encode("utf-16")) == (
        REQUIREMENTS_TEXT
    )


def test_decode_removes_the_utf8_bom(tmp_path):
    text = decode_requirements_bytes(REQUIREMENTS_TEXT.encode("utf-8-sig"))

    assert text == REQUIREMENTS_TEXT
    assert requirement_lines(text) == ["PyQt6==6.7.0", "requests>=2.31"]


def test_decode_guesses_utf16_without_bom_by_the_nul_pattern():
    for encoding in ("utf-16-le", "utf-16-be"):
        assert decode_requirements_bytes(REQUIREMENTS_TEXT.encode(encoding)) == (
            REQUIREMENTS_TEXT
        ), encoding


def test_decode_does_not_mistake_utf32_for_utf16():
    for encoding in ("utf-32-le", "utf-32-be"):
        assert decode_requirements_bytes(REQUIREMENTS_TEXT.encode(encoding)) == (
            REQUIREMENTS_TEXT
        ), encoding


def test_decode_falls_back_to_the_system_encoding():
    assert decode_requirements_bytes(b"# a\xf1os\n") == "# años\n"
    assert decode_requirements_bytes(b"") == ""


def test_stray_bom_never_reaches_pip():
    assert requirement_lines("\ufeffrequests==2.31\n") == ["requests==2.31"]


def test_project_requirements_reads_utf16_and_bom_files(tmp_path):
    for encoding in ("utf-16", "utf-8-sig", "utf-16-le"):
        project = tmp_path / encoding
        project.mkdir()
        (project / "requirements.txt").write_text(REQUIREMENTS_TEXT, encoding=encoding)

        assert project_requirements(project) == (
            "PyQt6==6.7.0",
            "requests>=2.31",
        ), encoding


def test_project_requirements_still_resolves_option_paths_in_utf16(tmp_path):
    (tmp_path / "requirements.txt").write_text(
        "-r base.txt -c constraints.txt\nrequests==2.31\n", encoding="utf-16"
    )

    assert project_requirements(tmp_path) == (
        "-r",
        str(tmp_path / "base.txt"),
        "-c",
        str(tmp_path / "constraints.txt"),
        "requests==2.31",
    )


def test_engine_load_requirements_reads_utf16(tmp_path):
    path = tmp_path / "requirements.txt"
    path.write_text(REQUIREMENTS_TEXT, encoding="utf-16")

    assert load_requirements(path) == ["PyQt6==6.7.0", "requests>=2.31"]


def test_split_requirement_options_follows_the_pip_rule():
    """La opción empieza en el primer token que abre con ``-``, como ``pip``."""
    assert split_requirement_options("pkg==1.0 --hash=sha256:abc") == (
        "pkg==1.0",
        ["--hash=sha256:abc"],
    )
    assert split_requirement_options("pkg==1.0 --hash sha256:abc --hash sha256:def") == (
        "pkg==1.0",
        ["--hash", "sha256:abc", "--hash", "sha256:def"],
    )
    assert split_requirement_options("pkg==1.0") == ("pkg==1.0", [])
    assert split_requirement_options('pkg; python_version >= "3.8"') == (
        'pkg; python_version >= "3.8"',
        [],
    )
    url = "demo @ https://example.com/demo.whl#sha256=abc"
    assert split_requirement_options(url) == (url, [])


def test_requirement_lines_drops_options_that_only_exist_in_a_file():
    """``pip install`` no admite ``--hash``; el archivo se entrega con ``-r``."""
    text = "requests==2.31.0 \\\n    --hash=sha256:" + "a" * 64 + "\nPyQt6==6.7  # ventana\n"

    assert requirement_lines(text, allow_options=True) == ["requests==2.31.0", "PyQt6==6.7"]
    assert has_requirement_options(text) is True


def test_has_requirement_options_ignores_plain_files_and_option_lines():
    assert has_requirement_options("requests==2.31\n# --hash=sha256:abc\n") is False
    assert has_requirement_options("-r base.txt --trusted-host pypi.example.com\n") is False
    assert has_requirement_options("") is False
    assert has_requirement_options("pkg==1.0 --config-settings=--build-option=--fast\n") is True


def test_pip_rejects_the_flattened_hash_line_and_accepts_the_file(tmp_path):
    """La línea aplanada abortaba el ``pip install`` del entorno aislado.

    ``pip`` sólo entiende ``--hash`` al leer un archivo de requisitos; con la
    línea unida como argumento suelto responde ``Invalid requirement``.
    """
    import subprocess

    requirements = tmp_path / "requirements.txt"
    requirements.write_text(
        "requests==2.31.0 \\\n    --hash=sha256:" + "a" * 64 + "\n", encoding="utf-8"
    )
    # La forma que devolvía la versión anterior: la línea lógica entera, con la
    # opción pegada al requisito.
    flattened = join_continuations(requirements.read_text(encoding="utf-8"))[0]
    base = [sys.executable, "-m", "pip", "install", "--dry-run", "--no-deps", "--no-index"]
    env = dict(os.environ, PIP_DISABLE_PIP_VERSION_CHECK="1")

    rejected = subprocess.run([*base, flattened], capture_output=True, text=True, env=env)
    accepted = subprocess.run(
        [*base, "-r", str(requirements)], capture_output=True, text=True, env=env
    )

    assert "Invalid requirement" in rejected.stdout + rejected.stderr
    assert "Invalid requirement" not in accepted.stdout + accepted.stderr
