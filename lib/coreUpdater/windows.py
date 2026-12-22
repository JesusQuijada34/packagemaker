#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Window classes for the updater GUI.
"""
import os
import subprocess

# PyQt6 imports con fallback para entornos sin GUI
try:
    from PyQt6.QtWidgets import (
        QApplication, QMainWindow, QWidget, QVBoxLayout, QLabel, 
        QProgressBar, QPushButton, QTextEdit, QHBoxLayout, QCheckBox
    )
    from PyQt6.QtGui import QFont, QIcon, QPixmap, QGuiApplication
    from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer
    PYQT6_AVAILABLE = True
except ImportError:
    PYQT6_AVAILABLE = False
    QApplication = None
    QMainWindow = object
    QWidget = object
    QVBoxLayout = object
    QLabel = object
    QProgressBar = object
    QPushButton = object
    QTextEdit = object
    QHBoxLayout = object
    QCheckBox = object
    QFont = object
    QIcon = object
    QPixmap = object
    QGuiApplication = None
    Qt = None
    QThread = object
    class pyqtSignal:
        def __init__(self, *args): pass
        def connect(self, *args): pass
        def emit(self, *args): pass
    QTimer = object

from .core import install_root
from .workers import InstallerWorker, IFLAPPInstallerWorker, EXEInstallerWorker
from .system_tray import get_tray_icon, set_tray_icon, set_updater_window
from lib.i18n import tr
from lib import leviathan_bridge

try:
    from lib.alert_dialog import AlertDialog as LeviathanDialog
except (ImportError, SyntaxError):
    class LeviathanDialog:
        @staticmethod
        def launch(*args, **kwargs): print(f"[MOCK] LeviathanDialog: {args}")

# --- LEVIATHAN UI CHECK ---
try:
    WipeWindow = leviathan_bridge.attribute("WipeWindow")
    LeviathanProgressBar = leviathan_bridge.attribute("LeviathanProgressBar")
    CustomTitleBar = leviathan_bridge.attribute("CustomTitleBar")
    InmersiveSplash = leviathan_bridge.attribute("InmersiveSplash")
    HAS_LEVIATHAN = True
except ImportError:
    HAS_LEVIATHAN = False
    class WipeWindow:
        @staticmethod
        def create():
            class MockWipe:
                def set_mode(self, *args): return self
                def apply(self, *args): pass
            return MockWipe()
    class LeviathanProgressBar: pass
    class CustomTitleBar:
        def __init__(self, *args, **kwargs): pass
        def set_color(self, *args): pass
    class InmersiveSplash: pass


# LeviathanProgressBar expone ``value`` como propiedad y no tiene setValue().
if HAS_LEVIATHAN and not hasattr(LeviathanProgressBar, "setValue"):
    def _set_value_patch(self, value):
        self.value = value
    LeviathanProgressBar.setValue = _set_value_patch


def _tray_available() -> bool:
    """True si el escritorio puede mostrar el icono de la bandeja del sistema."""
    try:
        from PyQt6.QtWidgets import QSystemTrayIcon
    except ImportError:
        return False
    return bool(QSystemTrayIcon.isSystemTrayAvailable())


class ModernUpdaterWindow(QMainWindow):
    def __init__(self, app_data, url):
        super().__init__()
        self.app_data = app_data
        self.url = url
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(480, 320)
        if HAS_LEVIATHAN:
            WipeWindow.create().set_mode("ghostBlur").apply(self)
        self.init_ui()
        self.center()
        
        # Setup system tray
        from .system_tray import SystemTrayIcon
        set_updater_window(self)
        if not get_tray_icon():
            tray = SystemTrayIcon()
            set_tray_icon(tray)
            tray.show()
        
        QTimer.singleShot(500, self.start_install)

    def center(self):
        screen = QGuiApplication.primaryScreen()
        if screen:
            self.move(screen.availableGeometry().center() - self.rect().center())

    def init_ui(self):
        central = QWidget()
        central.setObjectName("Central")
        central.setStyleSheet("QWidget#Central { background: rgba(18, 24, 34, 0.85); border: 1px solid rgba(255,255,255,0.1); border-radius: 16px; }")
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        
        if HAS_LEVIATHAN:
            self.title_bar = CustomTitleBar(self, title=tr("updater.title_system"))
            layout.addWidget(self.title_bar)

        content = QWidget()
        c_lay = QVBoxLayout(content)
        c_lay.setContentsMargins(30, 10, 30, 30)
        c_lay.setSpacing(15)
        
        self.icon_lbl = QLabel("🔄")
        self.icon_lbl.setStyleSheet("font-size: 48px; color: #2486ff;")
        self.icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        c_lay.addWidget(self.icon_lbl)
        
        self.lbl_main = QLabel(
            tr("updater.updating_app").format(app=self.app_data["app"])
        )
        self.lbl_main.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_main.setStyleSheet("font-family: 'Segoe UI'; font-weight: 700; font-size: 18px; color: white;")
        c_lay.addWidget(self.lbl_main)
        
        self.lbl_status = QLabel(tr("updater.preparing"))
        self.lbl_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_status.setStyleSheet("color: #aaa; font-size: 13px;")
        c_lay.addWidget(self.lbl_status)
        
        if HAS_LEVIATHAN:
            self.pbar = LeviathanProgressBar(self)
        else:
            self.pbar = QProgressBar()
            self.pbar.setStyleSheet("QProgressBar { background: #333; border: none; height: 6px; } QProgressBar::chunk { background: #2486ff; }")
            self.pbar.setTextVisible(False)
        c_lay.addWidget(self.pbar)
        
        # Add hide button
        self.btn_hide = QPushButton(tr("updater.hide"))
        self.btn_hide.setStyleSheet("""
            QPushButton {
                background: rgba(255,255,255,0.1);
                color: white;
                border: 1px solid rgba(255,255,255,0.2);
                border-radius: 6px;
                padding: 8px 16px;
                font-size: 12px;
            }
            QPushButton:hover {
                background: rgba(255,255,255,0.2);
            }
        """)
        self.btn_hide.clicked.connect(self.hide_to_tray)
        c_lay.addWidget(self.btn_hide)
        
        layout.addWidget(content)

    def start_install(self):
        self.thread = QThread()
        self.worker = InstallerWorker(self.url, self.app_data)
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.progress.connect(self.pbar.setValue)
        self.worker.status.connect(self.lbl_status.setText)
        self.worker.finished.connect(self.on_fin)
        self.thread.start()

    def on_fin(self, ok, msg):
        self.thread.quit()
        if ok:
            self.lbl_status.setText(tr("updater.update_done"))
            # Relanzar con el supervisor (R-5b7c2e19): respeta autorun y evita
            # duplicar la lógica de arranque de cada plataforma.
            from lib import update_supervisor

            if update_supervisor.spawn_restart(install_root()) is None:
                exe = f"{self.app_data['app']}.exe"
                if os.path.exists(exe):
                    subprocess.Popen(exe)
            QTimer.singleShot(1500, self.close)
        else:
            self.lbl_status.setText(tr("updater.error").format(error=msg))
            self.lbl_status.setStyleSheet("color: #ff5252;")
    
    def hide_to_tray(self):
        """Hide window to system tray."""
        tray = get_tray_icon() if _tray_available() else None
        if tray is None:
            # Sin una bandeja visible el botón escondía la ventana sin forma de
            # recuperarla (R-2d7e5a94).
            self.lbl_status.setText(tr("updater.tray_unavailable"))
            return
        from PyQt6.QtWidgets import QSystemTrayIcon

        self.hide()
        tray.showMessage(
            tr("updater.title_system"),
            tr("updater.tray_background"),
            QSystemTrayIcon.MessageIcon.Information,
            3000
        )


class IFLAPPInstallerWindow(QMainWindow):
    """Ventana para instalar archivos .iflapp en un contenedor."""
    
    finished = pyqtSignal(bool, str)
    
    def __init__(self, iflapp_path, target_dir=None, parent=None):
        super().__init__(parent)
        self.iflapp_path = iflapp_path
        self.target_dir = target_dir or os.path.join(os.getcwd(), "installed_app")
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(480, 280)
        if HAS_LEVIATHAN:
            WipeWindow.create().set_mode("ghostBlur").apply(self)
        self.init_ui()
        self.center()
        QTimer.singleShot(500, self.start_installation)
    
    def center(self):
        screen = QGuiApplication.primaryScreen()
        if screen:
            self.move(screen.availableGeometry().center() - self.rect().center())
    
    def init_ui(self):
        central = QWidget()
        central.setObjectName("Central")
        central.setStyleSheet("QWidget#Central { background: rgba(18, 24, 34, 0.85); border: 1px solid rgba(255,255,255,0.1); border-radius: 16px; }")
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        
        if HAS_LEVIATHAN:
            self.title_bar = CustomTitleBar(
                self, title=tr("updater.title_iflapp_installer")
            )
            layout.addWidget(self.title_bar)
        
        content = QWidget()
        c_lay = QVBoxLayout(content)
        c_lay.setContentsMargins(30, 10, 30, 30)
        c_lay.setSpacing(15)
        
        self.icon_lbl = QLabel("📦")
        self.icon_lbl.setStyleSheet("font-size: 48px;")
        self.icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        c_lay.addWidget(self.icon_lbl)
        
        self.lbl_main = QLabel(tr("updater.installing_package"))
        self.lbl_main.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_main.setStyleSheet("font-family: 'Segoe UI'; font-weight: 700; font-size: 18px; color: white;")
        c_lay.addWidget(self.lbl_main)
        
        self.lbl_status = QLabel(
            tr("updater.destination").format(path=self.target_dir)
        )
        self.lbl_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_status.setStyleSheet("color: #aaa; font-size: 13px;")
        c_lay.addWidget(self.lbl_status)
        
        if HAS_LEVIATHAN:
            self.pbar = LeviathanProgressBar(self)
        else:
            self.pbar = QProgressBar()
            self.pbar.setStyleSheet("QProgressBar { background: #333; border: none; height: 6px; } QProgressBar::chunk { background: #2486ff; }")
            self.pbar.setTextVisible(False)
        self.pbar.setValue(0)
        c_lay.addWidget(self.pbar)
        
        layout.addWidget(content)
    
    def start_installation(self):
        """Inicia la instalación del archivo .iflapp."""
        self.thread = QThread()
        self.worker = IFLAPPInstallerWorker(self.iflapp_path, self.target_dir)
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.progress.connect(self.pbar.setValue)
        self.worker.status.connect(self.lbl_status.setText)
        self.worker.finished.connect(self.on_finished)
        self.thread.start()
    
    def on_finished(self, ok, msg):
        self.thread.quit()
        if ok:
            self.lbl_status.setText(tr("updater.install_done"))
            self.lbl_main.setText(tr("updater.package_installed"))
            self.icon_lbl.setText("✅")
            QTimer.singleShot(2000, self.close)
        else:
            self.lbl_status.setText(tr("updater.error").format(error=msg))
            self.lbl_status.setStyleSheet("color: #ff5252;")
        self.finished.emit(ok, msg)


class LicenseTermsDialog(QMainWindow):
    """Diálogo de aceptación de términos de licencia."""
    
    accepted = pyqtSignal()
    rejected = pyqtSignal()
    
    def __init__(self, app_name="Aplicación", license_text=None, parent=None):
        super().__init__(parent)
        self.app_name = app_name
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(600, 450)
        if HAS_LEVIATHAN:
            WipeWindow.create().set_mode("ghostBlur").apply(self)
        self.init_ui(license_text)
        self.center()
    
    def center(self):
        screen = QGuiApplication.primaryScreen()
        if screen:
            self.move(screen.availableGeometry().center() - self.rect().center())
    
    def init_ui(self, license_text):
        central = QWidget()
        central.setObjectName("Central")
        central.setStyleSheet("""
            QWidget#Central { 
                background: rgba(18, 24, 34, 0.95); 
                border: 1px solid rgba(255,255,255,0.1); 
                border-radius: 16px; 
            }
            QPushButton {
                background: #2486ff;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 12px 24px;
                font-weight: 600;
                font-size: 13px;
            }
            QPushButton:hover { background: #1a6fd4; }
            QPushButton:disabled { background: #555; color: #888; }
            QPushButton#rejectBtn {
                background: transparent;
                border: 1px solid rgba(255,255,255,0.2);
                color: #aaa;
            }
            QPushButton#rejectBtn:hover { 
                background: rgba(255,255,255,0.1); 
                color: white;
            }
            QTextEdit {
                background: rgba(0,0,0,0.3);
                border: 1px solid rgba(255,255,255,0.1);
                border-radius: 8px;
                color: #ddd;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 11px;
                padding: 10px;
            }
            QCheckBox {
                color: #ddd;
                font-size: 13px;
                spacing: 8px;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                border-radius: 4px;
                border: 2px solid #2486ff;
            }
            QCheckBox::indicator:checked {
                background: #2486ff;
            }
        """)
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        
        if HAS_LEVIATHAN:
            self.title_bar = CustomTitleBar(self, title=tr("updater.title_license"))
            layout.addWidget(self.title_bar)
        
        content = QWidget()
        c_lay = QVBoxLayout(content)
        c_lay.setContentsMargins(30, 20, 30, 30)
        c_lay.setSpacing(15)
        
        # Título
        lbl_title = QLabel(
            tr("updater.license_heading").format(app=self.app_name)
        )
        lbl_title.setStyleSheet("font-family: 'Segoe UI'; font-weight: 700; font-size: 16px; color: white;")
        lbl_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        c_lay.addWidget(lbl_title)
        
        # Texto de licencia
        default_license = f"""Licencia de Uso de {self.app_name}

Al instalar o utilizar este software, usted acepta los siguientes términos:

1. CONCESIÓN DE LICENCIA
   Se otorga una licencia no exclusiva para usar este software.

2. RESTRICCIONES
   - No distribuir sin autorización
   - No realizar ingeniería inversa
   - No eliminar avisos de copyright

3. ACTUALIZACIONES
   Este software puede conectarse a servidores para verificar actualizaciones.

4. EXENCIÓN DE RESPONSABILIDAD
   El software se proporciona "tal cual" sin garantías.

5. PRIVACIDAD
   No se recolecta información personal sin consentimiento.

Para continuar con la instalación, debe aceptar estos términos."""
        
        self.txt_license = QTextEdit()
        self.txt_license.setReadOnly(True)
        self.txt_license.setText(license_text or default_license)
        self.txt_license.setMinimumHeight(200)
        c_lay.addWidget(self.txt_license)
        
        # Checkbox de aceptación
        self.chk_accept = QCheckBox(tr("updater.license_accept"))
        self.chk_accept.stateChanged.connect(self.on_accept_changed)
        c_lay.addWidget(self.chk_accept)
        
        # Botones
        btn_layout = QHBoxLayout()
        
        self.btn_reject = QPushButton(tr("updater.reject_exit"))
        self.btn_reject.setObjectName("rejectBtn")
        self.btn_reject.clicked.connect(self.on_reject)
        btn_layout.addWidget(self.btn_reject)
        
        btn_layout.addStretch()
        
        self.btn_accept = QPushButton(tr("updater.accept_continue"))
        self.btn_accept.setEnabled(False)
        self.btn_accept.clicked.connect(self.on_accept)
        btn_layout.addWidget(self.btn_accept)
        
        c_lay.addLayout(btn_layout)
        layout.addWidget(content)
    
    def on_accept_changed(self, state):
        self.btn_accept.setEnabled(state == Qt.CheckState.Checked.value)
    
    def on_accept(self):
        self.accepted.emit()
        self.close()
    
    def on_reject(self):
        self.rejected.emit()
        self.close()


class EXEInstallerWindow(QMainWindow):
    """Ventana para instalar ejecutable setup descargado."""
    
    finished = pyqtSignal(bool, str)
    
    def __init__(self, url, filename, parent=None, cache_in_memory=True):
        super().__init__(parent)
        self.url = url
        self.filename = filename
        self.cache_in_memory = cache_in_memory
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(480, 280)
        if HAS_LEVIATHAN:
            WipeWindow.create().set_mode("ghostBlur").apply(self)
        self.init_ui()
        self.center()
        QTimer.singleShot(500, self.start_installation)
    
    def center(self):
        screen = QGuiApplication.primaryScreen()
        if screen:
            self.move(screen.availableGeometry().center() - self.rect().center())
    
    def init_ui(self):
        central = QWidget()
        central.setObjectName("Central")
        central.setStyleSheet("QWidget#Central { background: rgba(18, 24, 34, 0.85); border: 1px solid rgba(255,255,255,0.1); border-radius: 16px; }")
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        
        if HAS_LEVIATHAN:
            self.title_bar = CustomTitleBar(
                self, title=tr("updater.title_setup_installer")
            )
            layout.addWidget(self.title_bar)
        
        content = QWidget()
        c_lay = QVBoxLayout(content)
        c_lay.setContentsMargins(30, 10, 30, 30)
        c_lay.setSpacing(15)
        
        self.icon_lbl = QLabel("📥")
        self.icon_lbl.setStyleSheet("font-size: 48px;")
        self.icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        c_lay.addWidget(self.icon_lbl)
        
        self.lbl_main = QLabel(tr("updater.installing_from_setup"))
        self.lbl_main.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_main.setStyleSheet("font-family: 'Segoe UI'; font-weight: 700; font-size: 18px; color: white;")
        c_lay.addWidget(self.lbl_main)
        
        self.lbl_status = QLabel(
            tr("updater.file_label").format(name=self.filename)
        )
        self.lbl_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_status.setStyleSheet("color: #aaa; font-size: 13px;")
        c_lay.addWidget(self.lbl_status)
        
        if HAS_LEVIATHAN:
            self.pbar = LeviathanProgressBar(self)
        else:
            self.pbar = QProgressBar()
            self.pbar.setStyleSheet("QProgressBar { background: #333; border: none; height: 6px; } QProgressBar::chunk { background: #2486ff; }")
            self.pbar.setTextVisible(False)
        self.pbar.setValue(0)
        c_lay.addWidget(self.pbar)
        
        layout.addWidget(content)
    
    def start_installation(self):
        self.thread = QThread()
        self.worker = EXEInstallerWorker(self.url, self.filename, self.cache_in_memory)
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.progress.connect(self.pbar.setValue)
        self.worker.status.connect(self.lbl_status.setText)
        self.worker.finished.connect(self.on_finished)
        self.thread.start()
    
    def on_finished(self, ok, msg):
        self.thread.quit()
        if ok:
            self.lbl_status.setText(tr("updater.install_done"))
            self.lbl_main.setText(tr("updater.setup_installed"))
            self.icon_lbl.setText("✅")
            QTimer.singleShot(2000, self.close)
        else:
            self.lbl_status.setText(tr("updater.error").format(error=msg))
            self.lbl_status.setStyleSheet("color: #ff5252;")
        self.finished.emit(ok, msg)
