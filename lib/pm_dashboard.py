"""
Dashboard UWP y asistente de nuevo proyecto para pmCodeEditor.
"""

import os
import sys
import json
import platform
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Optional, Callable

from lib.file_ops import expand_user_path, path_exists, write_json_atomic

try:
    from PyQt6.QtWidgets import (
        QMainWindow,
        QWidget,
        QVBoxLayout,
        QHBoxLayout,
        QLabel,
        QPushButton,
        QFileDialog,
        QMessageBox,
        QDialog,
        QLineEdit,
        QGroupBox,
        QListWidget,
        QListWidgetItem,
        QComboBox,
        QFormLayout,
        QGraphicsDropShadowEffect,
    )
    from PyQt6.QtGui import QColor
    from PyQt6.QtCore import Qt, pyqtSignal
    PYQT6_AVAILABLE = True
except ImportError:
    PYQT6_AVAILABLE = False

    class _QtStubMeta(type):
        def __getattr__(cls, name):
            return _QtStub

    class _QtStub(metaclass=_QtStubMeta):
        def __init__(self, *args, **kwargs): pass
        def __getattr__(self, name): return _QtStub()
        def __call__(self, *args, **kwargs): return _QtStub()

    QMainWindow = QWidget = QVBoxLayout = QHBoxLayout = QLabel = QPushButton = _QtStub
    QFileDialog = QMessageBox = QDialog = QLineEdit = QGroupBox = _QtStub
    QListWidget = QListWidgetItem = QComboBox = QFormLayout = _QtStub
    QGraphicsDropShadowEffect = QColor = Qt = pyqtSignal = _QtStub

EDITOR_CONFIG_PATH = Path(__file__).resolve().parent.parent / "data" / "pmCodeEditor" / "editor_config.json"

from lib.design_tokens import TEXT_ALT, accent_states, active_accent, with_alpha


ACCENT_COLOR = active_accent()
_, ACCENT_HOVER, ACCENT_PRESSED = accent_states(ACCENT_COLOR)
ACCENT_SOFT = with_alpha(ACCENT_COLOR, 0.25)

DARK_QSS = f"""
QMainWindow, QDialog, QWidget {{
    background-color: #1E1E2E;
    color: #D4D4D4;
}}
QLabel {{ color: #D4D4D4; }}
QPushButton {{
    background-color: {ACCENT_COLOR};
    color: white;
    border: none;
    padding: 8px 16px;
    border-radius: 4px;
}}
QPushButton:hover {{ background-color: {ACCENT_HOVER}; }}
QLineEdit, QComboBox {{
    background-color: #252526;
    color: #D4D4D4;
    border: 1px solid #3C3C3C;
    padding: 6px;
    border-radius: 4px;
}}
QGroupBox {{
    border: 1px solid #3C3C3C;
    border-radius: 8px;
    margin-top: 12px;
    padding-top: 10px;
    color: {ACCENT_COLOR};
    font-weight: bold;
}}
"""


class DashboardCard(QPushButton):
    """Tarjeta estilo UWP para el dashboard."""

    def __init__(self, title: str, description: str, icon: str, parent=None):
        super().__init__(parent)
        self.setFixedSize(280, 180)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet("""
            QPushButton {
                background-color: rgba(32, 32, 40, 0.85);
                border: 1px solid rgba(255, 255, 255, 0.08);
                border-radius: 12px;
                text-align: left;
            }
            QPushButton:hover {
                background-color: rgba(45, 45, 55, 0.95);
                border: 1px solid rgba(255, 87, 34, 0.35);
            }
            QPushButton:pressed {
                background-color: rgba(25, 25, 30, 0.95);
            }
        """)

        layout = QVBoxLayout(self)
        layout.setSpacing(8)
        layout.setContentsMargins(16, 16, 16, 16)

        icon_label = QLabel(icon)
        icon_label.setStyleSheet("font-size: 32px; border: none; background: transparent;")
        icon_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        layout.addWidget(icon_label)

        title_label = QLabel(title)
        title_label.setStyleSheet(
            "font-size: 17px; font-weight: bold; color: white; border: none; background: transparent;"
        )
        title_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        layout.addWidget(title_label)

        desc_label = QLabel(description)
        desc_label.setStyleSheet(
            f"font-size: 12px; color: {TEXT_ALT}; border: none; background: transparent;"
        )
        desc_label.setWordWrap(True)
        desc_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        layout.addWidget(desc_label)
        layout.addStretch()

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(18)
        shadow.setYOffset(4)
        shadow.setColor(QColor(0, 0, 0, 80))
        self.setGraphicsEffect(shadow)


from lib.i18n import tr
from lib.live_i18n import bind_key


class NewProjectWizard(QDialog):
    """Asistente para crear proyectos PackageMaker desde src/templates/."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("dashboard.new_project_title"))
        self.setMinimumSize(520, 560)
        self.setStyleSheet(DARK_QSS)
        self.project_path: Optional[str] = None
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)

        title = QLabel(tr("dashboard.create_new"))
        title.setStyleSheet(f"font-size: 22px; font-weight: bold; color: {ACCENT_COLOR};")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        form = QFormLayout()
        form.setSpacing(12)

        self.input_publisher = QLineEdit()
        self.input_publisher.setPlaceholderText(tr("dashboard.ph_publisher"))
        form.addRow(tr("dialog.publisher_name"), self.input_publisher)

        self.input_app = QLineEdit()
        self.input_app.setPlaceholderText(tr("dashboard.ph_app"))
        form.addRow(tr("dashboard.internal_id"), self.input_app)

        self.input_name = QLineEdit()
        self.input_name.setPlaceholderText(tr("dashboard.ph_name"))
        form.addRow(tr("dashboard.name"), self.input_name)

        self.input_version = QLineEdit("1.0.0")
        form.addRow(tr("common.version") + ":", self.input_version)

        self.input_author = QLineEdit()
        self.input_author.setPlaceholderText(tr("dashboard.ph_author"))
        bind_key(self.input_author, "dashboard.ph_author", "placeholder")
        form.addRow(tr("dialog.author_name"), self.input_author)

        self.input_platform = QComboBox()
        # La plataforma canónica viaja en los datos del ítem: derivarla del
        # texto visible fallaba en cuanto la interfaz no estaba en español
        # («Cross-platform» no coincidía con «Multiplataforma» y caía a
        # Knosthalij).
        for label_key, platform_id in (
            ("dashboard.platform_windows", "Knosthalij"),
            ("dashboard.platform_linux", "Danenone"),
            ("dashboard.platform_multi", "AlphaCube"),
        ):
            self.input_platform.addItem(tr(label_key), platform_id)
        form.addRow(tr("dashboard.platform"), self.input_platform)

        self.input_location = QLineEdit()
        default_loc = Path.home() / "Documents" / "Packagemaker Projects"
        self.input_location.setPlaceholderText(str(default_loc))
        btn_browse = QPushButton("...")
        btn_browse.setFixedWidth(36)
        btn_browse.clicked.connect(self.browse_location)
        loc_row = QHBoxLayout()
        loc_row.addWidget(self.input_location)
        loc_row.addWidget(btn_browse)
        form.addRow(tr("dashboard.location"), loc_row)

        layout.addLayout(form)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        btn_cancel = QPushButton(tr("common.cancel"))
        btn_cancel.clicked.connect(self.reject)
        btn_create = QPushButton(tr("dialog.create_button"))
        bind_key(btn_create, "dialog.create_button")
        btn_create.clicked.connect(self.create_project)
        btn_row.addWidget(btn_cancel)
        btn_row.addWidget(btn_create)
        layout.addLayout(btn_row)

    def browse_location(self):
        folder = QFileDialog.getExistingDirectory(self, tr("common.select_folder"))
        if folder:
            self.input_location.setText(folder)

    def create_project(self):
        publisher = self.input_publisher.text().strip()
        app_id = self.input_app.text().strip().replace(" ", "-")
        name = self.input_name.text().strip()
        version = self.input_version.text().strip() or "1.0.0"
        author = self.input_author.text().strip()

        if not publisher or not app_id or not name:
            self._notify(
                "warning", tr("common.warning"), tr("dashboard.required_fields")
            )
            return

        plat = self.input_platform.currentData() or "Knosthalij"

        # La carpeta se puede escribir a mano: ``~/Proyectos`` debe resolverse
        # como en el resto de la aplicación y no crear un directorio ``~``.
        base_dir = expand_user_path(self.input_location.text()) or str(
            Path.home() / "Documents" / "Packagemaker Projects"
        )
        # Nombre canónico completo (con versión y sufijo de plataforma), no
        # ``publisher.app`` a secas: la carpeta debe cumplir la ley de nombres.
        from lib.projectNameFormatter import ProjectNameFormatter

        try:
            # El publisher conserva su capitalización también en la carpeta.
            publisher = ProjectNameFormatter.normalize_publisher(publisher)
            # El resto de la aplicación acepta ``1`` o ``v2``; el asistente
            # pasaba la versión cruda y abortaba con «Versión inválida».
            version = ProjectNameFormatter.normalize_version_base(version)
            timestamp = ProjectNameFormatter.get_timestamp()
            folder_name = ProjectNameFormatter.format_project_folder(
                publisher, app_id, version, plat, timestamp
            )
        except ValueError as exc:
            self._notify("error", tr("common.error"), str(exc))
            return
        project_path = Path(base_dir) / folder_name

        if path_exists(project_path):
            self._notify(
                "warning",
                tr("common.warning"),
                tr("dashboard.folder_exists").format(path=project_path),
            )
            return

        try:
            from lib.makeselfEngine.template_engine import create_project_from_templates

            create_project_from_templates(
                project_path,
                publisher,
                app_id,
                name,
                author or "Unknown",
                plat,
                version_base=version,
                description="Aplicacion creada con PackageMaker IDE",
                timestamp=timestamp,
            )
            self.project_path = str(project_path)
            self.accept()
        except (OSError, FileNotFoundError) as e:
            self._notify(
                "error",
                tr("common.error"),
                tr("dashboard.create_failed").format(error=e),
            )

    def _notify(self, kind: str, title: str, message: str) -> None:
        """Avisa con la notificacion animada; cae a ``QMessageBox`` si falla.

        Las notificaciones son ventanas sin marco: si el manager no puede
        construirse (sin pantalla, Qt parcial) el aviso se perderia en
        silencio, y un error al crear el proyecto debe verse igualmente.
        """
        try:
            from lib.notificationSystem import error, warning

            (error if kind == "error" else warning)(title, message)
            return
        except Exception:  # noqa: BLE001 - cualquier fallo cae al dialogo
            pass
        if kind == "error":
            QMessageBox.critical(self, title, message)
        else:
            QMessageBox.warning(self, title, message)

    def get_project_path(self) -> Optional[str]:
        return self.project_path


class DashboardWindow(QMainWindow):
    """Ventana principal con dashboard estilo UWP."""

    def __init__(self, python_path: Optional[str] = None, launch_editor: Callable = None):
        super().__init__()
        self.python_path = python_path or os.environ.get("PM_PYTHON_PATH", sys.executable)
        self._launch_editor_func = launch_editor
        self.current_project: Optional[str] = None
        self.config: dict = {}
        self.setWindowTitle("PackageMaker IDE")
        self.setMinimumSize(1000, 700)
        self.resize(1200, 800)
        self.setStyleSheet(DARK_QSS)
        self._build_ui()
        self.load_config()

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(40, 32, 40, 32)
        layout.setSpacing(24)

        layout.addWidget(self._create_header())

        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(24)

        card_github = DashboardCard(
            tr("dashboard.card_repo_title"),
            tr("dashboard.card_repo_desc"),
            "📂",
        )
        card_github.clicked.connect(self.open_github_repo)
        cards_layout.addWidget(card_github)

        card_pm = DashboardCard(
            tr("dashboard.card_project_title"),
            tr("dashboard.card_project_desc"),
            "📦",
        )
        card_pm.clicked.connect(self.open_pm_project)
        cards_layout.addWidget(card_pm)

        card_new = DashboardCard(
            tr("dashboard.card_new_title"),
            tr("dashboard.card_new_desc"),
            "✨",
        )
        card_new.clicked.connect(self.new_project)
        cards_layout.addWidget(card_new)

        cards_layout.addStretch()
        layout.addLayout(cards_layout)

        layout.addWidget(self._create_recent_panel())
        layout.addStretch()

    def _create_header(self) -> QWidget:
        header = QWidget()
        row = QHBoxLayout(header)
        row.setContentsMargins(0, 0, 0, 8)

        title = QLabel("PackageMaker IDE")
        title.setStyleSheet(f"font-size: 30px; font-weight: bold; color: {ACCENT_COLOR};")
        row.addWidget(title)
        row.addStretch()

        py_label = QLabel(f"Python: {Path(self.python_path).name} | {platform.system()}")
        py_label.setStyleSheet(f"color: {TEXT_ALT}; font-size: 12px;")
        py_label.setToolTip(self.python_path)
        row.addWidget(py_label)

        config_btn = QPushButton("⚙")
        config_btn.setFixedSize(36, 36)
        config_btn.setStyleSheet("""
            QPushButton {
                background-color: rgba(255,255,255,0.06);
                border-radius: 18px;
                font-size: 16px;
            }
            QPushButton:hover { background-color: rgba(255,255,255,0.12); }
        """)
        config_btn.clicked.connect(self.show_interpreter_config)
        row.addWidget(config_btn)
        return header

    def _create_recent_panel(self) -> QGroupBox:
        group = QGroupBox(tr("dashboard.recent_projects"))
        box = QVBoxLayout(group)
        self.recent_list = QListWidget()
        self.recent_list.setMaximumHeight(140)
        self.recent_list.setStyleSheet(f"""
            QListWidget {{
                background: transparent;
                border: none;
                color: #cccccc;
            }}
            QListWidget::item {{ padding: 6px; border-radius: 4px; }}
            QListWidget::item:selected {{
                background: {ACCENT_SOFT};
                color: {ACCENT_COLOR};
            }}
        """)
        self.recent_list.itemDoubleClicked.connect(self._on_recent_double_click)
        box.addWidget(self.recent_list)
        return group

    def open_github_repo(self):
        default = Path.home() / "Documents" / "GitHub"
        if not path_exists(default):
            default = Path.home()
        repo_path = QFileDialog.getExistingDirectory(
            self, tr("dashboard.pick_repo"), str(default)
        )
        if repo_path:
            self._open_project(repo_path)

    def open_pm_project(self):
        default = Path.home() / "Documents" / "Packagemaker Projects"
        if not path_exists(default):
            default = Path.home()
        project_path = QFileDialog.getExistingDirectory(
            self, tr("dashboard.pick_project"), str(default)
        )
        if project_path:
            self._open_project(project_path, force_pm=True)

    def new_project(self):
        wizard = NewProjectWizard(self)
        if wizard.exec() == QDialog.DialogCode.Accepted:
            path = wizard.get_project_path()
            if path:
                self._add_to_recent(path)
                self._open_as_pm_project(path)

    def _open_project(self, path: str, force_pm: bool = False):
        self._add_to_recent(path)
        if force_pm or os.path.exists(os.path.join(path, "details.xml")):
            self._open_as_pm_project(path)
        else:
            self._open_as_generic_project(path)

    def _open_as_pm_project(self, path: str):
        main_script = None
        details_path = os.path.join(path, "details.xml")
        if os.path.exists(details_path):
            try:
                root = ET.parse(details_path).getroot()
                app_name = root.findtext("app", "")
                if app_name:
                    for candidate in (
                        os.path.join(path, f"{app_name}.py"),
                        os.path.join(path, "app", f"{app_name}.py"),
                    ):
                        if os.path.isfile(candidate):
                            main_script = candidate
                            break
            except (ET.ParseError, OSError):
                # Un details.xml bloqueado (Windows) o sin permiso de lectura no
                # debe abortar el slot: se cae al escaneo de guiones.
                pass

        if not main_script:
            for root_dir, _, files in os.walk(path):
                for fname in sorted(files):
                    if fname.endswith(".py") and fname not in ("setup.py",):
                        main_script = os.path.join(root_dir, fname)
                        break
                if main_script:
                    break

        self._launch_editor_func(main_script, path, self.python_path)

    def _open_as_generic_project(self, path: str):
        main_script = None
        try:
            entries = sorted(os.listdir(path))
        except OSError:
            entries = []
        for fname in entries:
            if fname.endswith(".py"):
                main_script = os.path.join(path, fname)
                break
        self._launch_editor_func(main_script, path, self.python_path)

    def _launch_editor(self, file_path: Optional[str], project_path: str):
        self.current_project = project_path
        if self._launch_editor_func:
            self._launch_editor_func(file_path, project_path, self.python_path)
        self.close()

    def _on_recent_double_click(self, item: QListWidgetItem):
        path = item.data(Qt.ItemDataRole.UserRole)
        if path and os.path.exists(path):
            self._open_project(path)

    def _add_to_recent(self, path: str):
        recents = self.config.get("recent_projects", [])
        if not isinstance(recents, list):
            recents = []
        if path in recents:
            recents.remove(path)
        recents.insert(0, path)
        self.config["recent_projects"] = recents[:10]
        self.save_config()
        self._update_recent_list()

    def _update_recent_list(self):
        self.recent_list.clear()
        recents = self.config.get("recent_projects", [])
        if not isinstance(recents, list):
            return
        for path in recents:
            if isinstance(path, str) and os.path.isdir(path):
                item = QListWidgetItem(f"{os.path.basename(path)}\n{path}")
                item.setData(Qt.ItemDataRole.UserRole, path)
                self.recent_list.addItem(item)

    def load_config(self):
        try:
            if EDITOR_CONFIG_PATH.is_file():
                with open(EDITOR_CONFIG_PATH, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                self.config = loaded if isinstance(loaded, dict) else {}
        except (json.JSONDecodeError, OSError):
            self.config = {}
        if not self.config:
            self.config = {
                "recent_projects": [],
                "default_interpreter": self.python_path,
                "exclude_pyqt": True,
                "exclude_local": True,
                "auto_check": True,
            }
        interpreter = self.config.get("default_interpreter")
        if isinstance(interpreter, str) and interpreter:
            self.python_path = interpreter
            os.environ["PM_PYTHON_PATH"] = interpreter
        self._update_recent_list()

    def save_config(self):
        self.config["default_interpreter"] = self.python_path
        try:
            write_json_atomic(EDITOR_CONFIG_PATH, self.config)
        except (OSError, TypeError) as error:
            print(f"[WARN] No se pudo guardar {EDITOR_CONFIG_PATH}: {error}")
            return False
        return True

    def show_interpreter_config(self):
        from lib.interpreter_config_dialog import InterpreterConfigDialog

        dialog = InterpreterConfigDialog(self, self.python_path)
        dialog.apply_editor_settings({
            "exclude_pyqt": self.config.get("exclude_pyqt", True),
            "exclude_local": self.config.get("exclude_local", True),
            "auto_check": self.config.get("auto_check", True),
            "default_interpreter": self.python_path,
        })

        def on_changed(path: str):
            self.python_path = path
            os.environ["PM_PYTHON_PATH"] = path
            self.save_config()

        dialog.interpreter_changed.connect(on_changed)
        dialog.exec()
        settings = dialog.get_settings()
        self.config.update(settings)
        if settings.get("default_interpreter"):
            self.python_path = settings["default_interpreter"]
        self.save_config()
