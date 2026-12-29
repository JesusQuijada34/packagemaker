# -*- coding: utf-8 -*-
"""Q-034 (opción A): el updater de los proyectos instala contenedores ``.iflapp``.

La plantilla sólo sabía extraer ZIP, mientras que las releases de PackageMaker
son contenedores ``.iflapp`` v2, así que una actualización nunca se aplicaba
(R-7f2b9c41). Ahora cada proyecto recibe el mismo lector de biblioteca estándar
que usa PackageMaker y el updater lo emplea en ``--install``.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import uuid
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lib.blindcubeEngine.iflapp_format import pack_iflapp  # noqa: E402
from lib.makeselfEngine.template_engine import (  # noqa: E402
    create_project_from_templates,
    templates_available,
)

pytestmark = pytest.mark.skipif(
    not templates_available(),
    reason="sin plantillas de proyecto (bundle sin src/templates)",
)

TIMEOUT = 60
VERSION = "v1.0-26.11-10.05"
IDENTITY = {
    "publisher": "Influent",
    "app": "demo",
    "version": VERSION,
    "platform": "Danenone",
}


def _project(tmp_path: Path) -> Path:
    target = tmp_path / f"influent.demo.{VERSION}-Danenone"
    create_project_from_templates(
        target,
        publisher="Influent",
        app_id="demo",
        name="Demo",
        author="JesusQuijada34",
        platform="Danenone",
        version_base="1.0",
        description="Demo",
        timestamp="26.11-10.05",
    )
    return target


def _run(project: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(project / "updater.py"), *args],
        cwd=project,
        capture_output=True,
        text=True,
        timeout=TIMEOUT,
    )


def test_project_ships_the_reader_used_by_packagemaker(tmp_path: Path):
    project = _project(tmp_path)
    copied = project / "iflapp_format.py"
    assert copied.is_file()
    assert copied.read_bytes() == (
        ROOT / "lib" / "blindcubeEngine" / "iflapp_format.py"
    ).read_bytes()


def test_install_iflapp_package(tmp_path: Path):
    project = _project(tmp_path)
    package = tmp_path / "demo.iflapp"
    pack_iflapp(project, package, identity=IDENTITY)
    target = tmp_path / "installed"

    result = _run(project, "--install", str(package), "--target", str(target))

    assert result.returncode == 0, result.stdout + result.stderr
    assert "OK:" in result.stdout
    assert (target / "details.xml").is_file()
    assert (target / "updater.py").is_file()
    assert (target / "iflapp_format.py").is_file()


def test_install_encrypted_iflapp_needs_the_password(tmp_path: Path):
    project = _project(tmp_path)
    package = tmp_path / "demo.iflapp"
    pack_iflapp(project, package, identity=IDENTITY, password="s3cret")
    target = tmp_path / "installed"

    rejected = _run(project, "--install", str(package), "--target", str(target))
    assert rejected.returncode == 1
    assert "ERROR:" in rejected.stdout
    assert not (target / "details.xml").exists()

    accepted = _run(
        project,
        "--install",
        str(package),
        "--target",
        str(target),
        "--password",
        "s3cret",
    )
    assert accepted.returncode == 0, accepted.stdout + accepted.stderr
    assert (target / "details.xml").is_file()


def _package_from(tmp_path: Path, name: str, files: dict) -> Path:
    source = tmp_path / name
    for relative, text in files.items():
        path = source / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    package = tmp_path / f"{name}.iflapp"
    pack_iflapp(source, package, identity=IDENTITY)
    return package


def test_install_applies_only_the_differences_and_preserves_data(tmp_path: Path):
    project = _project(tmp_path)
    details = "<details><app>demo</app></details>"
    first = _package_from(
        tmp_path,
        "v1",
        {"details.xml": details, "main.py": "viejo\n", "obsoleto.py": "fuera\n"},
    )
    second = _package_from(
        tmp_path,
        "v2",
        {"details.xml": details, "main.py": "nuevo\n", "nuevo.py": "añadido\n"},
    )
    target = tmp_path / "installed"

    initial = _run(project, "--install", str(first), "--target", str(target))
    assert initial.returncode == 0, initial.stdout + initial.stderr
    (target / "data").mkdir(exist_ok=True)
    (target / "data" / "usuario.db").write_text("datos\n", encoding="utf-8")

    updated = _run(project, "--install", str(second), "--target", str(target))

    assert updated.returncode == 0, updated.stdout + updated.stderr
    assert (target / "main.py").read_text(encoding="utf-8") == "nuevo\n"
    assert (target / "nuevo.py").is_file()
    assert not (target / "obsoleto.py").exists()
    assert (target / "data" / "usuario.db").read_text(encoding="utf-8") == "datos\n"
    assert list((target / "data" / "update-backup").iterdir())


def test_install_rejects_archive_without_app_markers(tmp_path: Path):
    """Un ZIP legible que no es un paquete no puede vaciar la app instalada.

    ``_apply_tree`` elimina los archivos del destino que el paquete no trae, así
    que instalar una descarga equivocada (un ZIP cualquiera renombrado) borraba
    la aplicación y aun así informaba de éxito (R-4c8b9e72).
    """
    project = _project(tmp_path)
    target = tmp_path / "installed"
    target.mkdir()
    (target / "details.xml").write_text("<app>demo</app>", encoding="utf-8")
    (target / "main.py").write_text("original\n", encoding="utf-8")

    junk = tmp_path / "descarga.zip"
    with zipfile.ZipFile(junk, "w") as archive:
        archive.writestr("otro.txt", "no es una app\n")

    result = _run(project, "--install", str(junk), "--target", str(target))

    assert result.returncode == 1, result.stdout + result.stderr
    assert "ERROR:" in result.stdout
    assert (target / "details.xml").is_file()
    assert (target / "main.py").read_text(encoding="utf-8") == "original\n"
    assert not (target / "otro.txt").exists()
    assert not (target / "data" / "update-backup").exists()


def test_looks_like_package_accepts_every_canonical_marker(tmp_path: Path):
    project = _project(tmp_path)
    spec = importlib.util.spec_from_file_location(
        "pm_template_updater_markers", project / "updater.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    for index, marker in enumerate(
        (
            "details.xml",
            "version.res",
            "autorun",
            "autorun.bat",
            ".storedetail",
            "updater.py",
            Path("config") / "settings.json",
        )
    ):
        root = tmp_path / f"marcador{index}"
        path = root / marker
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x", encoding="utf-8")
        assert module._looks_like_package(str(root)) is True, marker

    vacio = tmp_path / "vacio"
    vacio.mkdir()
    assert module._looks_like_package(str(vacio)) is False


def test_template_markers_match_the_installer_markers(tmp_path: Path):
    """La plantilla y el instalador de PackageMaker comparten los marcadores."""
    from lib.coreUpdater.workers import PACKAGE_MARKERS

    project = _project(tmp_path)
    spec = importlib.util.spec_from_file_location(
        "pm_template_updater_sync", project / "updater.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    assert set(module._PACKAGE_MARKERS) == set(PACKAGE_MARKERS)


def test_install_rejects_corrupt_iflapp(tmp_path: Path):
    project = _project(tmp_path)
    package = tmp_path / "broken.iflapp"
    package.write_bytes(b"IFLAPP2\x00\x00" + b"\x00" * 64)

    result = _run(project, "--install", str(package))

    assert result.returncode == 1
    assert "ERROR:" in result.stdout
    assert ".iflapp" in result.stdout


def test_install_rejects_zip_slip_before_writing_outside(tmp_path: Path):
    """Regresión: un ZIP de actualización con ``../`` escribía fuera del destino."""
    project = _project(tmp_path)
    escaped_name = f"pm_template_zip_slip_{uuid.uuid4().hex}.txt"
    escaped = Path(tempfile.gettempdir()) / escaped_name
    package = tmp_path / "malicious.zip"
    with zipfile.ZipFile(package, "w") as archive:
        archive.writestr(f"../{escaped_name}", "fuera\n")
        archive.writestr("main.py", "nuevo\n")
    target = tmp_path / "installed"
    try:
        result = _run(project, "--install", str(package), "--target", str(target))
        assert result.returncode == 1
        assert "ERROR:" in result.stdout
        assert not escaped.exists()
        assert not (target / "main.py").exists()
    finally:
        escaped.unlink(missing_ok=True)


def test_template_rollback_reads_a_manifest_saved_as_unicode(tmp_path: Path):
    """El manifiesto del respaldo se puede guardar en «Unicode» (UTF-16)."""
    project = _project(tmp_path)
    spec = importlib.util.spec_from_file_location(
        "pm_template_updater", project / "updater.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    target = tmp_path / "installed"
    target.mkdir()
    (target / "main.py").write_text("viejo\n", encoding="utf-8")
    source = tmp_path / "nueva"
    source.mkdir()
    (source / "main.py").write_text("nuevo\n", encoding="utf-8")
    (source / "nuevo.py").write_text("añadido\n", encoding="utf-8")

    applied, detail = module._apply_tree(str(source), str(target))
    assert applied is True, detail
    backups = list((target / "data" / "update-backup").iterdir())
    assert len(backups) == 1
    manifest = backups[0] / "manifest.json"
    manifest.write_text(manifest.read_text(encoding="utf-8"), encoding="utf-16")

    assert module._rollback_tree(str(backups[0]), str(target)) is True
    assert (target / "main.py").read_text(encoding="utf-8") == "viejo\n"
    assert not (target / "nuevo.py").exists()


def test_template_rollback_rejects_a_manifest_whose_changes_is_not_a_list(
    tmp_path: Path,
):
    project = _project(tmp_path)
    spec = importlib.util.spec_from_file_location(
        "pm_template_updater", project / "updater.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    target = tmp_path / "installed"
    target.mkdir()
    (target / "main.py").write_text("intacto\n", encoding="utf-8")
    backup = tmp_path / "backup"
    backup.mkdir()
    (backup / "manifest.json").write_text(
        json.dumps({"target": str(target), "changes": 5}), encoding="utf-8"
    )

    assert module._rollback_tree(str(backup), str(target)) is False
    assert (target / "main.py").read_text(encoding="utf-8") == "intacto\n"


def test_template_rollback_never_touches_files_outside_the_target(tmp_path: Path):
    project = _project(tmp_path)
    spec = importlib.util.spec_from_file_location(
        "pm_template_updater", project / "updater.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    target = tmp_path / "installed"
    target.mkdir()
    victim = tmp_path / "victima.txt"
    victim.write_text("importante\n", encoding="utf-8")
    backup = tmp_path / "backup"
    backup.mkdir()
    (backup / "manifest.json").write_text(
        json.dumps(
            {
                "target": str(target),
                "changes": [{"path": "../victima.txt", "kind": "added"}],
            }
        ),
        encoding="utf-8",
    )

    assert module._rollback_tree(str(backup), str(target)) is False
    assert victim.read_text(encoding="utf-8") == "importante\n"


def test_install_reports_a_target_that_is_a_file(tmp_path: Path):
    """Un ``--target`` que es un archivo informa del error, no un traceback."""
    project = _project(tmp_path)
    package = _package_from(tmp_path, "v1", {"details.xml": "<details/>"})
    target = tmp_path / "target-file"
    target.write_text("no es una carpeta\n", encoding="utf-8")

    result = _run(project, "--install", str(package), "--target", str(target))

    assert result.returncode == 1
    assert "ERROR:" in result.stdout
    assert "Traceback" not in result.stderr
    assert target.is_file()
    assert target.read_text(encoding="utf-8") == "no es una carpeta\n"


def test_apply_tree_treats_an_unreadable_source_file_as_changed(tmp_path: Path):
    """Un archivo del origen que no se puede leer no escapa como ``OSError``."""
    project = _project(tmp_path)
    spec = importlib.util.spec_from_file_location(
        "pm_template_updater_unreadable", project / "updater.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    source = tmp_path / "source"
    source.mkdir()
    (source / "main.py").write_text("nuevo\n", encoding="utf-8")
    target = tmp_path / "installed"
    target.mkdir()
    (target / "main.py").write_text("viejo\n", encoding="utf-8")

    original = module._sha256

    def flaky(path):
        if Path(path) == source / "main.py":
            raise PermissionError("archivo bloqueado")
        return original(path)

    module._sha256 = flaky

    ok, detail = module._apply_tree(str(source), str(target))

    assert ok is True, detail
    assert (target / "main.py").read_text(encoding="utf-8") == "nuevo\n"
