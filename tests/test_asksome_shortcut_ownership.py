"""La desinstalación de un ``.asksome`` sólo borra sus propios accesos directos.

R-9c4b1e72 (ciclo 414): ``install.json`` es un archivo del usuario, así que una
entrada ``shortcuts`` editada a mano —o dañada— hacía que ``--uninstall-asksome``
y el ``removeme`` autónomo borraran cualquier archivo del disco. La instalación
sólo publica ``<app_id>.desktop`` (POSIX) y ``<app_id>.cmd`` (Windows), igual que
sólo publica ``<app_id>.png`` de icono.
"""
import json
import subprocess
import sys
from pathlib import Path

from tests.test_mexf_asksome import _install_fixture

APP_ID = "influent.demo"


def _install(tmp_path):
    from lib.blindcubeEngine.asksome_installer import install_asksome

    artifact, install_root, shortcuts = _install_fixture(tmp_path)
    record = install_asksome(artifact, install_root, shortcut_dirs=[shortcuts])
    return record, install_root, shortcuts


def _rewrite_shortcuts(record, values):
    register = Path(record.install_dir) / "install.json"
    data = json.loads(register.read_text(encoding="utf-8"))
    data["shortcuts"] = [str(item) for item in values]
    register.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def _foreign_file(tmp_path):
    victim = tmp_path / "documentos" / "informe.txt"
    victim.parent.mkdir(exist_ok=True)
    victim.write_text("datos del usuario", encoding="utf-8")
    return victim


def test_uninstall_keeps_a_foreign_file_recorded_as_shortcut(tmp_path):
    from lib.blindcubeEngine.asksome_installer import uninstall_asksome

    record, install_root, _shortcuts = _install(tmp_path)
    victim = _foreign_file(tmp_path)
    _rewrite_shortcuts(record, [victim])

    removed = uninstall_asksome(APP_ID, install_root)

    assert victim.is_file()
    assert removed == [str(Path(record.install_dir))]
    assert not Path(record.install_dir).exists()


def test_uninstall_still_removes_the_installed_shortcut(tmp_path):
    from lib.blindcubeEngine.asksome_installer import uninstall_asksome

    record, install_root, _shortcuts = _install(tmp_path)
    assert record.shortcuts, "la instalación debe crear su acceso directo"
    published = Path(record.shortcuts[0])
    victim = _foreign_file(tmp_path)
    _rewrite_shortcuts(record, [published, victim])

    removed = uninstall_asksome(APP_ID, install_root)

    assert not published.exists()
    assert victim.is_file()
    assert str(published) in removed


def test_generated_removeme_keeps_a_foreign_file_recorded_as_shortcut(tmp_path):
    record, _install_root, _shortcuts = _install(tmp_path)
    script = Path(record.install_dir) / "removeme.py"
    victim = _foreign_file(tmp_path)
    _rewrite_shortcuts(record, [victim])

    result = subprocess.run(
        [sys.executable, str(script), "--console"],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
    assert victim.is_file()
    assert not Path(record.install_dir).exists()


def test_generated_removeme_still_removes_the_installed_shortcut(tmp_path):
    record, _install_root, _shortcuts = _install(tmp_path)
    script = Path(record.install_dir) / "removeme.py"
    published = Path(record.shortcuts[0])
    victim = _foreign_file(tmp_path)
    _rewrite_shortcuts(record, [published, victim])

    result = subprocess.run(
        [sys.executable, str(script), "--console"],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
    assert not published.exists()
    assert victim.is_file()
    assert "eliminado" in result.stdout
