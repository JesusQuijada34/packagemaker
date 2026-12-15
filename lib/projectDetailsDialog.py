import os
import sys
import shutil
import zipfile
import subprocess
try:
    from PyQt6.QtCore import Qt
    from PyQt6 import QtCore
    from PyQt6.QtWidgets import QDialog, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QPushButton
    from PyQt6.QtGui import QPixmap, QIcon
    PYQT6_AVAILABLE = True
except (ImportError, SyntaxError):
    PYQT6_AVAILABLE = False
    Qt = QtCore = None
    class QDialog:
        def __init__(self, *args, **kwargs): pass
        def setWindowFlags(self, *args): pass
        def setAttribute(self, *args): pass
        def resize(self, *args, **kwargs): pass
        def accept(self): pass
        def reject(self): pass
    class QWidget:
        def __init__(self, *args, **kwargs): pass
    QVBoxLayout = QHBoxLayout = QLabel = QListWidget = QListWidgetItem = QPushButton = object
    QPixmap = QIcon = object

from lib import leviathan_bridge

# ``leviathan_ui`` se importa aparte del bloque de PyQt6: si se acoplaba y el
# paquete no estaba instalado, se perdía también Qt y el diálogo crasheaba en
# ``setWindowFlags``.
try:
    CustomTitleBar = leviathan_bridge.attribute("CustomTitleBar")
except (ImportError, SyntaxError):
    class CustomTitleBar(QWidget):
        """Barra de título mínima cuando ``leviathan_ui`` no está instalado.

        Hereda de ``QWidget`` porque se inserta en un layout con ``addWidget``.
        """

        def __init__(self, parent=None, title="", icon="", **kwargs):
            super().__init__(parent)
            self.title_lbl = QLabel(title, self)

        def set_title(self, text):
            self.title_lbl.setText(text)
try:
    from lib.alert_dialog import AlertDialog as LeviathanDialog
except (ImportError, SyntaxError):
    class LeviathanDialog:
        @staticmethod
        def launch(*args, **kwargs): pass
from lib.blindcubeEngine.BuildThread import BuildThread
from lib.file_ops import remove_tree
from lib.outputTerminalDialog import OutputTerminalDialog
from lib.notificationSystem import warning, error, success, NotificationAction
from lib.safe_zip import safe_extract_zip
from lib.design_tokens import active_accent
from lib.i18n import tr


ACCENT_COLOR = active_accent()

# Default empty - icons should be passed from caller if needed
TAB_ICONS = {}


def _open_path_in_file_manager(path):
    """Abre una carpeta con el explorador nativo sin invocar un shell."""
    target = os.path.abspath(os.fspath(path))
    if sys.platform.startswith("win"):
        os.startfile(target)  # type: ignore[attr-defined]
        return
    command = ["open", target] if sys.platform == "darwin" else ["xdg-open", target]
    subprocess.Popen(command, close_fds=True)

def find_python_executable():
    """Busca un ejecutable de Python disponible en el sistema."""
    if getattr(sys, 'frozen', False):
        path_python = shutil.which("python")
        if path_python:
            return path_python
        path_python3 = shutil.which("python3")
        if path_python3:
            return path_python3
        return None
    else:
        return sys.executable

def get_github_style(is_dark):
    """Genera estilos CSS para botones al estilo GitHub (Action Naranja, Normal B/W)"""
    if is_dark:
        # Action (Orange) - Dark
        action_style = """
            QPushButton {
                background-color: #d2691e;
                color: #ffffff;
                border: 1px solid #c15c1d;
                border-radius: 6px;
                padding: 5px 16px;
                font-family: 'Segoe UI', sans-serif;
                font-weight: 600;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #e07b3e;
                border-color: #d96d27;
            }
            QPushButton:pressed {
                background-color: #bd5a17;
            }
        """
        # Normal (Black/Dark Grey) - Dark
        normal_style = """
            QPushButton {
                background-color: #21262d;
                color: #c9d1d9;
                border: 1px solid rgba(240, 246, 252, 0.1);
                border-radius: 6px;
                padding: 5px 16px;
                font-family: 'Segoe UI', sans-serif;
                font-weight: 600;
                font-size: 13px;
            }
            QPushButton:hover {
                color: #d96d27;
                border: 1px solid #d96d27;
                background-color: transparent;
            }
        """
    else:
        # Action (Orange) - Light
        action_style = """
            QPushButton {
                background-color: #d2691e;
                color: #ffffff;
                border: 1px solid #c15c1d;
                border-radius: 6px;
                padding: 5px 16px;
                font-family: 'Segoe UI', sans-serif;
                font-weight: 600;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #e07b3e;
                border-color: #d96d27;
            }
            QPushButton:pressed {
                background-color: #bd5a17;
            }
        """
        # Normal (Black/Dark Grey) - Light
        normal_style = """
            QPushButton {
                background-color: #f6f8fa;
                color: #24292e;
                border: 1px solid #e1e4e8;
                border-radius: 6px;
                padding: 5px 16px;
                font-family: 'Segoe UI', sans-serif;
                font-weight: 600;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #e1e4e8;
                border-color: #d1d5da;
            }
        """
    return action_style, normal_style


class ProjectDetailsDialog(QDialog):
    """Dialogo detallado para gestion de proyectos/apps"""
    def __init__(self, parent, pkg_data, is_app=False, manager_ref=None, base_dir=None, fluthin_apps=None):
        super().__init__(parent)
        self.pkg = pkg_data
        self.is_app = is_app
        self.manager = manager_ref
        self.base_dir = base_dir or os.path.expanduser("~/Documents/Packagemaker Projects")
        self.fluthin_apps = fluthin_apps or os.path.expanduser("~/Documents/Fluthin Apps")
        # Fix: Ensure Qt.WindowType.Dialog flag is present
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(550, 450) # Reduced size slightly
        self.init_ui()

    def init_ui(self):
        self.container = QWidget(self)
        self.container.setObjectName("DetailsContainer")
        # Base container style - siempre gris
        self.container.setStyleSheet(f"""
            #DetailsContainer {{
                background-color: #2d2d2d;
                border: 1px solid #404040;
                border-radius: 8px;
                color: #c9d1d9;
            }}
            QLabel {{ color: #c9d1d9; font-family: 'Segoe UI', sans-serif; }}
            QListWidget {{
                background-color: #1f1f1f;
                border: 1px solid #404040;
                color: #c9d1d9;
                border-radius: 6px;
                padding: 4px;
            }}
            QListWidget::item {{
                padding: 5px;
            }}
            QListWidget::item:selected {{
                background-color: #404040;
                border: 1px solid {ACCENT_COLOR};
                border-radius: 4px;
            }}
        """)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(self.container)

        layout = QVBoxLayout(self.container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Title Bar
        project_name = self.pkg.get('titulo') or tr("common.unknown")
        title_key = "manager.title_app" if self.is_app else "manager.title_project"
        title = tr(title_key).format(name=project_name)
        icon_path = self.pkg.get("icon")
        self.titlebar = CustomTitleBar(self, title=title, icon=icon_path or "")
        # Usamos el estilo nativo de LeviathanUI
        # self.titlebar.setStyleSheet(...)
        layout.addWidget(self.titlebar)

        # Contenido
        content_layout = QVBoxLayout()
        content_layout.setContentsMargins(20, 20, 20, 20)
        content_layout.setSpacing(15)

        # Info Header
        header_layout = QHBoxLayout()
        header_layout.setSpacing(15)

        # Icono grande
        icon_lbl = QLabel()
        pm = QPixmap(icon_path) if icon_path else QPixmap(80, 80)
        if not icon_path: pm.fill(Qt.GlobalColor.transparent)
        icon_lbl.setPixmap(pm.scaled(80, 80, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        icon_lbl.setFixedSize(80, 80)
        header_layout.addWidget(icon_lbl)

        info_layout = QVBoxLayout()
        info_layout.setSpacing(4)

        title_lbl = QLabel(f"<h2 style='margin:0; font-size: 20px;'>{self.pkg.get('titulo')}</h2>")
        title_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        ver = self.pkg.get('version', '0.0')
        # El publisher conserva la capitalización declarada en los metadatos.
        pub = self.pkg.get('empresa') or tr("common.unknown")
        categ = (self.pkg.get('rating') or tr("common.unknown")) if not self.is_app else tr("manager.installed")

        # Determine colors for meta text - siempre modo oscuro
        color_pub = "#58a6ff"
        color_meta = "#8b949e"

        meta_html = f"<span style='color:{color_pub}; font-weight:bold;'>{pub}</span> &bull; <span style='color:{color_meta};'>{ver}</span> &bull; <span style='color:{color_meta};'>{categ}</span>"
        meta_lbl = QLabel(meta_html)
        meta_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        folder_path = self.pkg.get('folder', '')
        # Truncate path if too long for display nicely
        short_path = (folder_path[:60] + '...') if len(folder_path) > 60 else folder_path

        folder_lbl = QLabel(short_path)
        folder_lbl.setToolTip(folder_path)
        folder_lbl.setStyleSheet(f"color: {color_meta}; font-size: 11px;")
        folder_lbl.setWordWrap(True)
        folder_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        info_layout.addWidget(title_lbl)
        info_layout.addWidget(meta_lbl)
        info_layout.addWidget(folder_lbl)
        info_layout.addStretch()

        header_layout.addLayout(info_layout)
        header_layout.addStretch() # Push everything to left
        content_layout.addLayout(header_layout)

        content_layout.addWidget(QLabel(f"<b>{tr('manager.scripts')}</b>"))

        self.scripts_list = QListWidget()
        self.scripts_list.setIconSize(QtCore.QSize(20,20))
        # Populamos
        if os.path.exists(self.pkg["folder"]):
            for root, _, files in os.walk(self.pkg["folder"]):
                for f in files:
                    if f.endswith(".py"):
                        full_p = os.path.join(root, f)
                        rel_p = os.path.relpath(full_p, self.pkg["folder"])
                        item = QListWidgetItem(QIcon("app/python-icon.png"), rel_p) # Placeholder icon if null
                        item.setData(QtCore.Qt.ItemDataRole.UserRole, full_p)
                        self.scripts_list.addItem(item)

        # Limit list height to avoid taking too much space
        self.scripts_list.setFixedHeight(120)
        content_layout.addWidget(self.scripts_list)

        content_layout.addWidget(self.scripts_list)

        # Botones de accion
        # Obtener estilos GitHub - siempre modo oscuro
        action_style, normal_style = get_github_style(True)

        # Helper/Closure para botones
        def mk_btn(text, is_primary=False, icon_str=None):
            btn = QPushButton(text)
            btn.setFixedHeight(36)
            # No establecemos font aqui porque el stylesheet lo maneja mejor para coherencia
            if icon_str and icon_str in TAB_ICONS:
                # Opcional: Podriamos no usar iconos para ser mas fiel al estilo "limpio" de GitHub,
                # pero los conservamos por usabilidad.
                btn.setIcon(QIcon(TAB_ICONS[icon_str]))

            btn.setStyleSheet(action_style if is_primary else normal_style)
            return btn

        self.btn_run = mk_btn(tr("manager.run"), is_primary=False, icon_str="construir")
        self.btn_run.clicked.connect(self.run_selected_script)

        # Layout principal de botones
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)

        # Botones izquierdos
        btn_layout.addWidget(self.btn_run)

        if self.is_app:
            self.btn_uninstall = mk_btn(tr("manager.uninstall"), is_primary=False, icon_str="desinstalar")
            self.btn_uninstall.clicked.connect(self.uninstall_action)
            btn_layout.addWidget(self.btn_uninstall)
        else:
            self.btn_install = mk_btn(tr("manager.install"), is_primary=False, icon_str="instalar")
            self.btn_install.clicked.connect(self.install_action)

            self.btn_delete = mk_btn(tr("manager.delete"), is_primary=False, icon_str="desinstalar")
            self.btn_delete.clicked.connect(self.delete_action)

            btn_layout.addWidget(self.btn_install)
            btn_layout.addWidget(self.btn_delete)

        content_layout.addLayout(btn_layout)

        # Boton de compilar (Solo para proyectos locales)
        if not self.is_app:
            content_layout.addSpacing(10)
            self.btn_compile = mk_btn(tr("manager.compile_project"), is_primary=True, icon_str="construir")
            self.btn_compile.setFixedHeight(40)
            self.btn_compile.clicked.connect(self.compile_action)
            content_layout.addWidget(self.btn_compile)

        self.lbl_status = QLabel("")
        self.lbl_status.setAlignment(Qt.AlignmentFlag.AlignCenter)

        content_layout.addWidget(self.lbl_status) # Add status label below buttons
        content_layout.addStretch()
        layout.addLayout(content_layout)

    def run_selected_script(self):
        item = self.scripts_list.currentItem()
        if not item:
            return
        script_path = item.data(QtCore.Qt.ItemDataRole.UserRole)

        python = find_python_executable()
        if not python:
             LeviathanDialog.launch(self, tr("manager.python_missing_title"), tr("manager.python_missing_msg"), mode="error")
             return

        # Abrir terminal
        self.terminal = OutputTerminalDialog(script_path, python, self)
        self.terminal.exec()

    def install_action(self):
        """Compila primero, luego instala como paquete Fluthin. Muestra consola de progreso."""
        from lib.installConsoleDialog import InstallConsoleDialog

        if getattr(self, "_building", False):
            return
        self._set_building(True, tr("manager.compiling_status"))

        # Abrir consola de instalacion para mostrar progreso
        self.install_console = InstallConsoleDialog(self)
        self.install_console.show()
        self.install_console.log(tr("manager.install_start_log"))
        
        # Primero compilar
        self.install_console.log(tr("manager.step_compile"))
        self._compile_then_install()
    
    def _compile_then_install(self):
        """Compila y luego instala el paquete"""
        empresa = self.pkg.get('empresa', 'influent')
        nombre = self.pkg.get('app', self.pkg.get('name', 'unknown'))
        version = self.pkg.get('version', '1.0').replace("v", "").split("-")[0]
        plataforma = self.pkg.get('platform', 'Windows')
        
        self.build_thread = BuildThread(
            empresa,
            nombre,
            version,
            plataforma,
            parent=self,
            custom_path=self.pkg.get('folder'),
            base_dir=self.base_dir,
        )
        
        # Conectar senales a la consola
        self.build_thread.progress.connect(lambda msg: self.install_console.log(f"[BUILD] {msg}"))
        self.build_thread.finished.connect(self._on_compile_finished_for_install)
        self.build_thread.error.connect(self._on_compile_error_for_install)
        self.build_thread.start()
    
    def _on_compile_finished_for_install(self, msg):
        """Cuando termina compilacion, proceder a instalar"""
        self._set_building(False)
        self.install_console.log(tr("manager.compile_success_log").format(msg=msg))
        self.install_console.log(tr("manager.step_install"))
        
        # Buscar el .iflapp generado (en base_dir y en releases/)
        base_name = self.pkg.get("name", "")
        valid_file = None
        
        search_paths = [
            self.base_dir,
            os.path.join(self.base_dir, "releases"),
            os.path.dirname(self.pkg.get("folder", "")),
        ]
        
        try:
            for search_path in search_paths:
                if search_path and os.path.exists(search_path):
                    self.install_console.log(tr("manager.searching_in").format(path=search_path))
                    for f in os.listdir(search_path):
                        if (f.endswith(".iflapp") or f.endswith(".iflappb")) and base_name in f:
                            valid_file = os.path.join(search_path, f)
                            self.install_console.log(tr("manager.found").format(name=f))
                            break
                    if valid_file:
                        break
        except Exception as e:
            self.install_console.log(tr("manager.error_searching").format(error=e))
            return
        
        if not valid_file:
            self.install_console.log(tr("manager.package_not_found"))
            self.install_console.log(tr("manager.package_not_found_tip"))
            return
        
        # Instalar
        try:
            target_dir = os.path.join(self.fluthin_apps, self.pkg['name'])
            os.makedirs(target_dir, exist_ok=True)
            
            self.install_console.log(tr("manager.extracting_to").format(path=target_dir))
            from lib.blindcubeEngine.iflapp_format import extract_iflapp, sniff_format

            if sniff_format(valid_file) == "iflapp2":
                extract_iflapp(valid_file, target_dir)
            else:
                with zipfile.ZipFile(valid_file, 'r') as zf:
                    safe_extract_zip(zf, target_dir)
            
            self.install_console.log(tr("manager.install_done_log"))
            if hasattr(self.manager, "load_manager_lists"): 
                self.manager.load_manager_lists()
            # Notificacion de exito Windows 11
            success(
                tr("manager.install_success_title"),
                tr("manager.install_success_msg").format(name=self.pkg.get("name") or tr("common.unknown")),
                duration=6000,
                actions=[
                    NotificationAction(tr("manager.run"), self._run_installed_app),
                    NotificationAction(tr("manager.view_in_folder"), lambda: self._open_folder(target_dir))
                ]
            )
        except Exception as e:
            self.install_console.log(tr("manager.install_error_log").format(error=e))
            # Notificacion de error
            error(
                tr("manager.install_error_title"),
                tr("manager.install_error_msg").format(error=str(e)),
                duration=0  # Persistente
            )
    
    def _on_compile_error_for_install(self, msg):
        """Error durante compilacion"""
        self._set_building(False)
        self.install_console.log(tr("manager.compile_error_log").format(error=msg))
        self.install_console.log(tr("manager.install_cancelled"))

    def uninstall_action(self):
         def do_uninstall(res):
             if res == "SI":
                 try:
                     if not remove_tree(self.pkg["folder"]):
                         raise OSError(
                             f"No se pudo borrar {self.pkg['folder']}: "
                             "algún archivo sigue bloqueado o es de sólo lectura."
                         )
                     self.accept()
                     if hasattr(self.manager, "load_manager_lists"): self.manager.load_manager_lists()
                 except Exception as e:
                     LeviathanDialog.launch(self, tr("common.error"), str(e), mode="error")

         LeviathanDialog.launch(self, tr("manager.uninstall"), tr("manager.uninstall_confirm"), mode="warning", buttons=["SI", "NO"], callback=do_uninstall)

    def delete_action(self):
         def do_delete(res):
             if res == "SI":
                 try:
                     if not remove_tree(self.pkg["folder"]):
                         raise OSError(
                             f"No se pudo borrar {self.pkg['folder']}: "
                             "algún archivo sigue bloqueado o es de sólo lectura."
                         )
                     self.accept()
                     if hasattr(self.manager, "load_manager_lists"): self.manager.load_manager_lists()
                 except Exception as e:
                     LeviathanDialog.launch(self, tr("common.error"), str(e), mode="error")

         LeviathanDialog.launch(self, tr("manager.delete"), tr("manager.delete_confirm"), mode="error", buttons=["SI", "NO"], callback=do_delete)

    def _build_action_buttons(self):
        """Botones que no deben usarse mientras hay una compilación en curso."""
        buttons = []
        for name in (
            "btn_run",
            "btn_install",
            "btn_delete",
            "btn_uninstall",
            "btn_compile",
        ):
            button = getattr(self, name, None)
            if button is not None:
                buttons.append(button)
        return buttons

    def _set_building(self, building: bool, status: str = "") -> None:
        """Bloquea instalar, borrar, ejecutar y compilar durante el build (#135).

        Antes sólo se deshabilitaba el botón de compilar: se podía lanzar un
        segundo empaquetado o borrar la carpeta del proyecto mientras el hilo
        seguía copiando archivos.
        """
        self._building = bool(building)
        for button in self._build_action_buttons():
            button.setEnabled(not building)
        if building and status:
            self.lbl_status.setText(status)

    def compile_action(self):
        if getattr(self, "_building", False):
            return
        self._set_building(True, tr("manager.compiling_status"))

        # Extract metadata
        empresa = self.pkg.get('empresa', 'influent')
        nombre = self.pkg.get('app', self.pkg.get('name', 'unknown'))
        version = self.pkg.get('version', '1.0').replace("v", "").split("-")[0]
        plataforma = self.pkg.get('platform', 'Windows')

        self.build_thread = BuildThread(
            empresa,
            nombre,
            version,
            plataforma,
            parent=self,
            custom_path=self.pkg.get('folder'),
            base_dir=self.base_dir,
        )
        self.build_thread.progress.connect(lambda msg: self.lbl_status.setText(msg))
        self.build_thread.finished.connect(self.on_compile_finished)
        self.build_thread.error.connect(self.on_compile_error)
        self.build_thread.start()

    def on_compile_finished(self, msg):
        self._set_building(False)
        self.lbl_status.setText(msg)
        # Mostrar notificacion Windows 11
        success(
            tr("manager.compile_success_title"),
            tr("manager.compile_success_msg").format(name=self.pkg.get("name") or tr("common.unknown")),
            duration=5000,
            actions=[
                NotificationAction(tr("manager.open_folder"), self._open_project_folder)
            ]
        )

    def on_compile_error(self, msg):
        self._set_building(False)
        self.lbl_status.setText(tr("manager.error_status").format(error=msg))
        # Mostrar notificacion de error
        error(
            tr("manager.compile_error_title"),
            tr("manager.compile_error_msg").format(error=msg),
            duration=8000,
            actions=[
                NotificationAction(tr("manager.view_details"), lambda: LeviathanDialog.launch(self, tr("common.error"), msg, mode="error"), "primary")
            ]
        )
        
    def _open_project_folder(self):
        """Abrir carpeta del proyecto en el explorador."""
        folder = self.pkg.get("folder", "")
        if folder and os.path.exists(folder):
            try:
                _open_path_in_file_manager(folder)
            except OSError as exc:
                warning(tr("manager.open_folder_failed_title"), str(exc))
        else:
            warning(tr("manager.folder_not_found_title"), tr("manager.folder_not_found_msg"))
            
    def _run_installed_app(self):
        """Ejecutar la aplicacion instalada"""
        import subprocess
        target_dir = os.path.join(self.fluthin_apps, self.pkg.get('name', ''))
        if not os.path.exists(target_dir):
            warning(tr("manager.app_not_found_title"), tr("manager.app_not_found_msg"))
            return
        try:
            # Buscar .exe o .py
            for f in os.listdir(target_dir):
                if f.endswith('.exe') and not f.startswith('python'):
                    subprocess.Popen([os.path.join(target_dir, f)], cwd=target_dir)
                    return
            # Si no hay exe, buscar main.py o app.py
            for main_file in ['main.py', 'app.py', f"{self.pkg.get('name', 'app')}.py"]:
                if os.path.exists(os.path.join(target_dir, main_file)):
                    python = sys.executable
                    subprocess.Popen([python, os.path.join(target_dir, main_file)], cwd=target_dir)
                    return
            warning(tr("manager.no_executable_title"), tr("manager.no_executable_msg"))
        except OSError as exc:
            # Carpeta sin permisos o ejecutable bloqueado: el slot no puede
            # dejar escapar la excepción porque PyQt6 aborta el proceso.
            warning(tr("common.error"), tr("manager.error_status").format(error=exc))
            
    def _open_folder(self, folder):
        """Abrir una carpeta especificada en el explorador."""
        if folder and os.path.exists(folder):
            try:
                _open_path_in_file_manager(folder)
            except OSError as exc:
                warning(tr("manager.open_folder_failed_title"), str(exc))
        else:
            warning(tr("manager.folder_not_found_title"), tr("manager.folder_missing_msg"))
