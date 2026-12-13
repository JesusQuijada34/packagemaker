# -*- coding: utf-8 -*-
"""El aviso de sobrescritura del asistente mira la carpeta que se va a crear.

El diálogo comprobaba ``rutaBase/nombreProyecto`` pero escribía en la carpeta
canónica ``publisher.app.vX.x-YY.MM-HH.MM-Plataforma``, así que el aviso nunca
aparecía y un proyecto existente se sobrescribía en silencio (perdiendo el
guion del usuario).
"""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

pytest.importorskip("PyQt6.QtWidgets")

import packagemaker as pm  # noqa: E402
import lib.projectNameFormatter as formatter  # noqa: E402

TIMESTAMP = "26.11-05.00"
FOLDER = "Acme.demo.v1.0.0-26.11-05.00-Knosthalij"


class _Dialog:
    def __init__(self):
        self.closed = False

    def close(self):
        self.closed = True


def _answers(monkeypatch, answer):
    calls = []

    def launch(parent, title, message, mode="info", **kwargs):
        calls.append({"title": title, "message": message, "mode": mode})
        return answer

    monkeypatch.setattr(pm.LeviathanDialog, "launch", staticmethod(launch))
    monkeypatch.setattr(
        formatter.ProjectNameFormatter,
        "get_timestamp",
        staticmethod(lambda: TIMESTAMP),
    )
    return calls


def _create(base):
    pm.PackageTodoGUI._ejecutarCreacionProyecto(
        object(),  # self: el método sólo usa el padre para los avisos
        str(base),
        "Demo",
        "1.0.0",
        "JesusQuijada34",
        "Acme",
        "",
        _Dialog(),
    )


def test_existing_project_is_not_overwritten_without_confirmation(tmp_path, monkeypatch):
    calls = _answers(monkeypatch, 0)
    project = tmp_path / FOLDER
    project.mkdir()
    script = project / "demo.py"
    script.write_text("print('codigo del usuario')\n", encoding="utf-8")

    _create(tmp_path)

    assert script.read_text(encoding="utf-8") == "print('codigo del usuario')\n"
    assert [call["mode"] for call in calls] == ["question"]
    assert FOLDER in calls[0]["message"]


def test_existing_project_is_overwritten_after_confirmation(tmp_path, monkeypatch):
    calls = _answers(monkeypatch, 1)
    project = tmp_path / FOLDER
    project.mkdir()
    script = project / "demo.py"
    script.write_text("print('codigo del usuario')\n", encoding="utf-8")

    _create(tmp_path)

    assert "codigo del usuario" not in script.read_text(encoding="utf-8")
    assert [call["mode"] for call in calls] == ["question", "success"]


def test_new_project_is_created_without_asking(tmp_path, monkeypatch):
    calls = _answers(monkeypatch, 0)

    _create(tmp_path)

    assert (tmp_path / FOLDER / "demo.py").is_file()
    assert [call["mode"] for call in calls] == ["success"]


def test_new_project_gets_the_installed_icon_from_another_cwd(tmp_path, monkeypatch):
    _answers(monkeypatch, 0)
    monkeypatch.chdir(tmp_path)

    _create(tmp_path)

    project = tmp_path / FOLDER
    assert (project / "app" / "app-icon.ico").is_file()
    assert (project / "app" / "app-icon.png").is_file()


_APP = None


def _app():
    global _APP
    from PyQt6.QtWidgets import QApplication

    if QApplication.instance() is None:
        _APP = QApplication([])
    return QApplication.instance()


@pytest.fixture()
def english_ui(monkeypatch):
    """Interfaz en inglés sin red: ni caché de traducción ni traducción automática."""
    import lib.i18n as i18n_module
    import lib.pm_data as pm_data

    class _EmptyStore:
        def get_translation_cache(self, lang):
            return {}

        def set_translation_cache_entry(self, *args, **kwargs):
            return None

        def save(self):
            return True

    previous = i18n_module.i18n.get_current_lang()
    monkeypatch.setattr(pm_data, "get_pm_data", lambda: _EmptyStore())
    monkeypatch.setattr(i18n_module.i18n, "_auto_translate", False)
    monkeypatch.setattr(i18n_module.i18n, "_translator", None)
    i18n_module.i18n.initialize(_app(), "en")
    try:
        yield
    finally:
        i18n_module.i18n.load_translation(previous)


def test_overwrite_warning_follows_the_language(tmp_path, monkeypatch, english_ui):
    """Con la interfaz en inglés, el aviso de sobrescritura no puede estar en español."""
    calls = _answers(monkeypatch, 0)
    (tmp_path / FOLDER).mkdir()

    _create(tmp_path)

    assert calls[0]["title"] == "Existing Project"
    assert "already exists" in calls[0]["message"]
    assert "sobrescribir" not in calls[0]["message"]
    assert FOLDER in calls[0]["message"]


def test_success_dialog_follows_the_language(tmp_path, monkeypatch, english_ui):
    """El aviso de proyecto creado también sale del catálogo."""
    calls = _answers(monkeypatch, 0)

    _create(tmp_path)

    assert calls[0]["title"] == "✅ Project Created"
    assert "created successfully" in calls[0]["message"]
    assert "creado exitosamente" not in calls[0]["message"]
    assert "demo.py" in calls[0]["message"]


# --------------------------------------------------------------------------- #
# Página Crear (``on_github_verification_finished``)
# --------------------------------------------------------------------------- #
PAGE_FOLDER = "Acme.demoapp.v1.0-26.11-05.00-Knosthalij"


@pytest.fixture
def isolated_store(tmp_path, monkeypatch):
    from lib import pm_data

    monkeypatch.setattr(pm_data, "_data_dir", lambda: tmp_path)
    store = pm_data.PMDataStore(path=tmp_path / "pm.data")
    monkeypatch.setattr(pm_data, "_store", store)
    return store


def _create_from_page(monkeypatch, tmp_path):
    """Ejecuta el flujo real de la página Crear con una marca temporal fija."""
    projects = tmp_path / "projects"
    monkeypatch.setattr(pm, "BASE_DIR", str(projects))
    monkeypatch.setattr(
        pm.PackageTodoGUI,
        "_refresh_author_field",
        lambda self: self.input_autor.setText("JesusQuijada34"),
    )
    monkeypatch.setattr(
        formatter.ProjectNameFormatter,
        "get_timestamp",
        staticmethod(lambda: TIMESTAMP),
    )

    window = pm.PackageTodoGUI()
    try:
        window.input_empresa.setText("Acme")
        window.input_nombre_logico.setText("demoapp")
        window.input_nombre_completo.setText("Demo App")
        window.input_version.setText("1.0")
        window.input_icon.setText("")
        window.checkbox_windows.setChecked(True)
        window.checkbox_linux.setChecked(False)
        window.on_github_verification_finished(True, "")
        _app().processEvents()
    finally:
        window.close()
        _app().processEvents()
    return projects / PAGE_FOLDER


def _launch_calls(monkeypatch, answer):
    calls = []

    def launch(parent, title, message, mode="info", **kwargs):
        calls.append({"title": title, "message": message, "mode": mode})
        return answer

    monkeypatch.setattr(pm.LeviathanDialog, "launch", staticmethod(launch))
    return calls


def test_create_page_asks_before_overwriting_an_existing_project(
    isolated_store, tmp_path, monkeypatch
):
    """La página Crear no puede reescribir el guion de un proyecto existente."""
    project = _create_from_page(monkeypatch, tmp_path)
    script = project / "demoapp.py"
    assert script.is_file()
    script.write_text("# CODIGO DEL USUARIO\n", encoding="utf-8")

    calls = _launch_calls(monkeypatch, 0)
    _create_from_page(monkeypatch, tmp_path)

    assert script.read_text(encoding="utf-8") == "# CODIGO DEL USUARIO\n"
    questions = [call for call in calls if call["mode"] == "question"]
    assert len(questions) == 1
    assert PAGE_FOLDER in questions[0]["message"]


def test_create_page_overwrites_after_confirmation(isolated_store, tmp_path, monkeypatch):
    project = _create_from_page(monkeypatch, tmp_path)
    script = project / "demoapp.py"
    script.write_text("# CODIGO DEL USUARIO\n", encoding="utf-8")

    calls = _launch_calls(monkeypatch, 1)
    _create_from_page(monkeypatch, tmp_path)

    assert "# CODIGO DEL USUARIO" not in script.read_text(encoding="utf-8")
    assert [call["mode"] for call in calls].count("question") == 1


def test_create_page_does_not_ask_for_a_new_project(isolated_store, tmp_path, monkeypatch):
    calls = _launch_calls(monkeypatch, 0)

    project = _create_from_page(monkeypatch, tmp_path)

    assert (project / "demoapp.py").is_file()
    assert [call["mode"] for call in calls].count("question") == 0


def test_create_page_copies_the_updater_icon_from_another_cwd(
    isolated_store, tmp_path, monkeypatch
):
    _launch_calls(monkeypatch, 0)
    monkeypatch.chdir(tmp_path)

    project = _create_from_page(monkeypatch, tmp_path)

    assert (project / "app" / "updater-icon.ico").is_file()


def _create_mexf(folder, name):
    pm.PackageTodoGUI._ejecutarCreacionMexf(object(), str(folder), name, "", _Dialog())


def test_mexf_dialogs_follow_the_language(tmp_path, monkeypatch, english_ui):
    """El asistente de archivos MEXF usa las mismas claves traducidas."""
    calls = _answers(monkeypatch, 0)
    (tmp_path / "demo.mexf").write_text("{}", encoding="utf-8")

    _create_mexf(tmp_path, "demo")
    assert calls[0]["title"] == "Existing File"
    assert "already exists" in calls[0]["message"]
    assert "sobrescribirlo" not in calls[0]["message"]

    calls.clear()
    _create_mexf(tmp_path, "otro")
    assert calls[0]["title"] == "✅ File Created"
    assert "created successfully" in calls[0]["message"]
    assert "creado exitosamente" not in calls[0]["message"]
