"""
Panel de configuración de intérpretes Python para pmCodeEditor.
"""

import os
import sys
import shutil
from typing import List, Optional, Tuple

try:
    from PyQt6.QtWidgets import (
        QDialog,
        QVBoxLayout,
        QHBoxLayout,
        QLabel,
        QListWidget,
        QListWidgetItem,
        QPushButton,
        QMessageBox,
        QProgressBar,
        QGroupBox,
        QComboBox,
        QCheckBox,
    )
    from PyQt6.QtCore import Qt, pyqtSignal
    PYQT6_AVAILABLE = True
except ImportError:
    PYQT6_AVAILABLE = False
    class QDialog:
        def __init__(self, *args, **kwargs): pass
    class pyqtSignal:
        def __init__(self, *args): pass
        def connect(self, func): pass
        def emit(self, *args): pass

from lib.python_portable_manager import get_python_manager
from lib.design_tokens import TEXT_ALT, accent_states, active_accent
from lib.i18n import tr


ACCENT_COLOR = active_accent()
_, ACCENT_HOVER, ACCENT_PRESSED = accent_states(ACCENT_COLOR)

DARK_PANEL_QSS = f"""
QDialog {{
    background-color: #1e1e2e;
    color: #d4d4d4;
}}
QGroupBox {{
    border: 1px solid #3c3c3c;
    border-radius: 8px;
    margin-top: 12px;
    padding-top: 8px;
    font-weight: bold;
    color: {ACCENT_COLOR};
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 8px;
}}
QListWidget {{
    background-color: #252526;
    border: 1px solid #3c3c3c;
    border-radius: 6px;
    padding: 5px;
}}
QListWidget::item {{
    padding: 8px;
    border-radius: 4px;
}}
QListWidget::item:selected {{
    background-color: {ACCENT_COLOR};
    color: white;
}}
QPushButton {{
    background-color: #2d2d2d;
    color: #cccccc;
    border: 1px solid #3c3c3c;
    border-radius: 4px;
    padding: 8px 16px;
    font-weight: bold;
}}
QPushButton:hover {{
    background-color: #3c3c3c;
}}
QPushButton#primary {{
    background-color: {ACCENT_COLOR};
    color: white;
    border: none;
}}
QPushButton#primary:hover {{
    background-color: {ACCENT_HOVER};
}}
QPushButton#danger {{
    background-color: #d32f2f;
    color: white;
}}
QPushButton#danger:hover {{
    background-color: #f44336;
}}
QProgressBar {{
    background-color: #333;
    border: none;
    border-radius: 4px;
    height: 6px;
}}
QProgressBar::chunk {{
    background-color: {ACCENT_COLOR};
    border-radius: 4px;
}}
QComboBox {{
    color: #cccccc;
}}
"""


class InterpreterConfigDialog(QDialog):
    interpreter_changed = pyqtSignal(str)

    def __init__(self, parent=None, current_interpreter: Optional[str] = None):
        super().__init__(parent)
        self.current_interpreter = current_interpreter
        self.manager = get_python_manager()
        self._download_version: Optional[str] = None
        self.init_ui()
        self.load_interpreters()

    def init_ui(self):
        self.setWindowTitle(tr("dialog.interpreter_config_title"))
        self.setMinimumSize(650, 500)
        self.setStyleSheet(DARK_PANEL_QSS)

        layout = QVBoxLayout(self)
        layout.setSpacing(15)

        title = QLabel(tr("interpreter.title"))
        title.setStyleSheet(f"font-size: 20px; font-weight: bold; color: {ACCENT_COLOR};")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        installed_group = QGroupBox(tr("interpreter.installed"))
        installed_layout = QVBoxLayout(installed_group)

        self.interpreters_list = QListWidget()
        self.interpreters_list.currentItemChanged.connect(self._update_buttons)
        installed_layout.addWidget(self.interpreters_list)

        btn_layout = QHBoxLayout()
        self.btn_set_default = QPushButton(tr("interpreter.set_default"))
        self.btn_set_default.setObjectName("primary")
        self.btn_set_default.clicked.connect(self.set_as_default)

        self.btn_uninstall = QPushButton(tr("interpreter.uninstall"))
        self.btn_uninstall.setObjectName("danger")
        self.btn_uninstall.clicked.connect(self.uninstall_interpreter)

        btn_layout.addWidget(self.btn_set_default)
        btn_layout.addWidget(self.btn_uninstall)
        btn_layout.addStretch()
        installed_layout.addLayout(btn_layout)
        layout.addWidget(installed_group)

        download_group = QGroupBox(tr("interpreter.download_new"))
        download_layout = QVBoxLayout(download_group)

        version_layout = QHBoxLayout()
        version_layout.addWidget(QLabel(tr("interpreter.version_label")))
        self.version_combo = QComboBox()
        self.version_combo.setMinimumWidth(150)
        version_layout.addWidget(self.version_combo)
        version_layout.addStretch()
        download_layout.addLayout(version_layout)

        self.download_progress = QProgressBar()
        self.download_progress.setVisible(False)
        download_layout.addWidget(self.download_progress)

        self.download_status = QLabel("")
        self.download_status.setStyleSheet(f"color: {TEXT_ALT}; font-size: 12px;")
        download_layout.addWidget(self.download_status)

        self.btn_download = QPushButton(tr("interpreter.download_install"))
        self.btn_download.setObjectName("primary")
        self.btn_download.clicked.connect(self.download_interpreter)
        download_layout.addWidget(self.btn_download)
        layout.addWidget(download_group)

        settings_group = QGroupBox(tr("interpreter.detection_config"))
        settings_layout = QVBoxLayout(settings_group)

        self.check_pyqt = QCheckBox(tr("interpreter.exclude_pyqt"))
        self.check_pyqt.setChecked(True)
        settings_layout.addWidget(self.check_pyqt)

        self.check_local = QCheckBox(tr("interpreter.exclude_local"))
        self.check_local.setChecked(True)
        settings_layout.addWidget(self.check_local)

        self.auto_check = QCheckBox(tr("interpreter.auto_check"))
        self.auto_check.setChecked(True)
        settings_layout.addWidget(self.auto_check)
        layout.addWidget(settings_group)

        final_btn_layout = QHBoxLayout()
        btn_close = QPushButton(tr("common.close"))
        btn_close.clicked.connect(self.accept)
        final_btn_layout.addStretch()
        final_btn_layout.addWidget(btn_close)
        layout.addLayout(final_btn_layout)

        self._load_available_versions()

    def apply_editor_settings(self, settings: dict):
        self.check_pyqt.setChecked(settings.get("exclude_pyqt", True))
        self.check_local.setChecked(settings.get("exclude_local", True))
        self.auto_check.setChecked(settings.get("auto_check", True))
        if settings.get("default_interpreter"):
            self.current_interpreter = settings["default_interpreter"]

    def _load_available_versions(self):
        self.version_combo.clear()
        for ver in self.manager.get_available_versions():
            info = self.manager.get_all_versions_info().get(ver, {})
            suffix = tr("interpreter.installed_suffix") if info.get("installed") else ""
            self.version_combo.addItem(f"Python {ver}{suffix}", ver)

    def load_interpreters(self):
        self.interpreters_list.clear()
        current_norm = os.path.normpath(self.current_interpreter) if self.current_interpreter else ""

        for name, path, version, is_portable in self._get_all_interpreters():
            is_default = os.path.normpath(path) == current_norm
            mark = "* " if is_default else "  "
            item = QListWidgetItem(f"{mark}{name}\n{path}")
            item.setData(
                Qt.ItemDataRole.UserRole,
                {"name": name, "path": path, "version": version, "portable": is_portable},
            )
            self.interpreters_list.addItem(item)
            if is_default:
                item.setSelected(True)

        self._update_buttons()

    def _get_all_interpreters(self) -> List[Tuple[str, str, Optional[str], bool]]:
        rows: List[Tuple[str, str, Optional[str], bool]] = []
        seen = set()

        for version in self.manager.get_installed_versions():
            python_exe = self.manager.get_python_exe(version)
            if python_exe and python_exe.exists():
                path = str(python_exe)
                if path not in seen:
                    rows.append((f"Python {version} (Portable)", path, version, True))
                    seen.add(path)

        for label, finder in (
            (tr("interpreter.system_python"), "python"),
            (tr("interpreter.system_python3"), "python3"),
        ):
            found = shutil.which(finder)
            if found and found not in seen:
                rows.append((label, found, None, False))
                seen.add(found)

        if sys.executable not in seen:
            rows.append(
                (
                    tr("interpreter.editor_python").format(
                        major=sys.version_info.major,
                        minor=sys.version_info.minor,
                    ),
                    sys.executable,
                    None,
                    False,
                )
            )
        return rows

    def _update_buttons(self):
        item = self.interpreters_list.currentItem()
        has_selection = item is not None
        portable = False
        if item:
            portable = item.data(Qt.ItemDataRole.UserRole).get("portable", False)
        self.btn_set_default.setEnabled(has_selection)
        self.btn_uninstall.setEnabled(has_selection and portable)

    def set_as_default(self):
        item = self.interpreters_list.currentItem()
        if not item:
            return
        data = item.data(Qt.ItemDataRole.UserRole)
        path = data["path"]
        self.current_interpreter = path
        self.interpreter_changed.emit(path)
        self.load_interpreters()
        QMessageBox.information(
            self,
            tr("interpreter.default_title"),
            tr("interpreter.active_message").format(name=data["name"], path=path),
        )

    def uninstall_interpreter(self):
        item = self.interpreters_list.currentItem()
        if not item:
            return
        data = item.data(Qt.ItemDataRole.UserRole)
        if not data.get("portable") or not data.get("version"):
            QMessageBox.warning(
                self,
                tr("interpreter.cannot_uninstall_title"),
                tr("interpreter.cannot_uninstall_message"),
            )
            return

        reply = QMessageBox.question(
            self,
            tr("interpreter.confirm_uninstall_title"),
            tr("interpreter.confirm_uninstall_message").format(
                name=data["name"], path=data["path"]
            ),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            if self.manager.uninstall_version(data["version"]):
                if self.current_interpreter == data["path"]:
                    self.current_interpreter = None
                self.load_interpreters()
                self._load_available_versions()
                QMessageBox.information(
                    self,
                    tr("interpreter.uninstalled_title"),
                    tr("interpreter.uninstalled_message").format(name=data["name"]),
                )
            else:
                QMessageBox.warning(
                    self,
                    tr("interpreter.uninstall_failed_title"),
                    tr("interpreter.uninstall_failed_message").format(
                        name=data["name"], path=data["path"]
                    ),
                )

    def download_interpreter(self):
        version = self.version_combo.currentData()
        if not version:
            return
        if self.manager.get_installation_status(version):
            QMessageBox.information(
                self,
                tr("interpreter.already_installed_title"),
                tr("interpreter.already_installed_message").format(version=version),
            )
            return

        self._download_version = version
        self.btn_download.setEnabled(False)
        self.download_progress.setVisible(True)
        self.download_progress.setValue(0)

        self.manager.installation_progress.connect(self._on_download_progress)
        self.manager.installation_finished.connect(self._on_download_finished)
        self.manager.status_message.connect(self.download_status.setText)
        self.manager.install_version(version)

    def _on_download_progress(self, ver: str, percent: int):
        if ver == self._download_version:
            self.download_progress.setValue(percent)

    def _on_download_finished(self, ver: str, success: bool):
        if ver != self._download_version:
            return
        self.download_progress.setVisible(False)
        self.btn_download.setEnabled(True)
        if success:
            self.download_status.setText(
                tr("interpreter.installed_ok").format(ver=ver)
            )
            exe = self.manager.get_python_exe(ver)
            if exe:
                self.current_interpreter = str(exe)
                self.interpreter_changed.emit(str(exe))
            self.load_interpreters()
            self._load_available_versions()
        else:
            self.download_status.setText(tr("interpreter.install_error").format(ver=ver))

    def get_settings(self) -> dict:
        return {
            "exclude_pyqt": self.check_pyqt.isChecked(),
            "exclude_local": self.check_local.isChecked(),
            "auto_check": self.auto_check.isChecked(),
            "default_interpreter": self.current_interpreter,
        }
