# -*- coding: utf-8 -*-
"""El editor no debe borrar el ``requirements.txt`` del usuario.

Abrir un script con la comprobación automática de dependencias reescribía el
archivo entero con la lista generada: se perdían los pines de versión, los
comentarios y las dependencias escritas a mano. ``merge_requirements()`` sólo
añade lo que falta y ``_write_requirements_txt()`` escribe de forma atómica.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lib import dependency_manager  # noqa: E402


class _Status:
    def __init__(self):
        self.messages = []

    def emit(self, message):
        self.messages.append(str(message))


def _checker(tmp_path, imports):
    checker = dependency_manager.DependencyChecker.__new__(
        dependency_manager.DependencyChecker
    )
    checker.project_dir = tmp_path
    checker.detected_imports = set(imports)
    checker.status = _Status()
    return checker


def test_merge_keeps_pins_comments_and_manual_dependencies():
    existing = (
        "# dependencias del proyecto\n"
        "requests==2.31.0  # versión fijada\n"
        "numpy\n"
    )

    merged = dependency_manager.merge_requirements(existing, ["requests", "flask"])

    assert merged.startswith(existing)
    assert "requests==2.31.0" in merged
    assert "# versión fijada" in merged
    assert merged.count("requests") == 1
    assert merged.splitlines()[-1] == "flask"


def test_merge_does_nothing_when_every_package_is_declared():
    existing = "requests==2.31.0\nflask>=3\n"

    assert dependency_manager.merge_requirements(existing, ["requests", "flask"]) == existing


def test_merge_accepts_extras_and_version_specifiers():
    existing = "requests[security]>=2\n"

    assert dependency_manager.merge_requirements(existing, ["requests"]) == existing


def test_merge_ignores_options_comments_and_blank_lines():
    existing = "# base\n-r base.txt\n--index-url https://example.invalid/simple\n\n"

    merged = dependency_manager.merge_requirements(existing, ["flask"])

    assert merged.startswith(existing)
    assert merged.splitlines()[-1] == "flask"


def test_merge_handles_a_file_without_trailing_newline():
    assert dependency_manager.merge_requirements("requests", ["flask"]) == (
        "requests\nflask\n"
    )


def test_merge_writes_a_header_only_for_a_new_file():
    assert dependency_manager.merge_requirements("", ["flask"]) == (
        "# Generado automáticamente por pmCodeEditor\nflask\n"
    )


def test_merge_recognizes_a_local_wheel_as_installed():
    """Un wheel local del paquete ya cubre el nombre: no se añade otra línea."""
    existing = "requests-2.31.0-py3-none-any.whl\n"

    assert dependency_manager.merge_requirements(existing, ["requests"]) == existing


def test_merge_compares_names_without_case():
    existing = "Requests==2.31.0\n"

    assert dependency_manager.merge_requirements(existing, ["requests"]) == existing


def test_merge_deduplicates_generated_names():
    merged = dependency_manager.merge_requirements("", ["flask", "Flask", "flask"])

    assert merged.count("flask") + merged.count("Flask") == 1


def test_write_requirements_preserves_the_user_file(tmp_path):
    req = tmp_path / "requirements.txt"
    req.write_text(
        "# mis dependencias\nrequests==2.31.0\n", encoding="utf-8"
    )
    checker = _checker(tmp_path, ["requests", "flask"])

    checker._write_requirements_txt()

    assert req.read_text(encoding="utf-8") == (
        "# mis dependencias\nrequests==2.31.0\nflask\n"
    )
    assert checker.status.messages == ["Actualizado requirements.txt"]
    assert [p.name for p in tmp_path.iterdir()] == ["requirements.txt"]


def test_write_requirements_leaves_the_file_untouched_when_nothing_is_missing(
    tmp_path,
):
    req = tmp_path / "requirements.txt"
    original = "# pin\nrequests==2.31.0\n"
    req.write_text(original, encoding="utf-8")
    checker = _checker(tmp_path, ["requests"])

    checker._write_requirements_txt()

    assert req.read_text(encoding="utf-8") == original
    assert checker.status.messages == []


def test_write_failure_keeps_the_previous_file(tmp_path, monkeypatch):
    req = tmp_path / "requirements.txt"
    original = "# pin\nrequests==2.31.0\n"
    req.write_text(original, encoding="utf-8")
    checker = _checker(tmp_path, ["flask"])

    def _boom(*_args, **_kwargs):
        raise OSError("destino bloqueado")

    monkeypatch.setattr(dependency_manager, "write_text_atomic", _boom)
    checker._write_requirements_txt()

    assert req.read_text(encoding="utf-8") == original
    assert "No se pudo actualizar" in checker.status.messages[0]


def test_write_requirements_preserves_a_utf16_file(tmp_path):
    req = tmp_path / "requirements.txt"
    req.write_text("# mis dependencias\nrequests==2.31.0\n", encoding="utf-16")
    checker = _checker(tmp_path, ["flask"])

    checker._write_requirements_txt()

    assert req.read_text(encoding="utf-8") == (
        "# mis dependencias\nrequests==2.31.0\nflask\n"
    )
    assert "requests" in dependency_manager.merge_requirements(
        req.read_text(encoding="utf-8"), []
    )


def test_write_requirements_preserves_a_file_with_utf8_bom(tmp_path):
    req = tmp_path / "requirements.txt"
    req.write_text("# pin\nrequests==2.31.0\n", encoding="utf-8-sig")
    checker = _checker(tmp_path, ["flask"])

    checker._write_requirements_txt()

    assert req.read_text(encoding="utf-8") == "# pin\nrequests==2.31.0\nflask\n"
