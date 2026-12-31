# AGENTS.md — PackageMaker

Identidad: `Influent.packagemaker.v3.2.7-26.05-20.13-AlphaCube` (JesusQuijada34).
Repo: `https://github.com/JesusQuijada34/packagemaker.git`, rama de trabajo `main`.

## Flujo de trabajo
- **Nunca crear ramas**: se trabaja y se sube directamente a `main`.
- Ejecutar la suite: `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`.
- Análisis estático: `python -m pyflakes $(git ls-files '*.py')` debe salir limpio.
  Limpiar imports muertos con
  `python -m autoflake --in-place --remove-all-unused-imports <archivos>`.
- Compilar sin arrancar la GUI: `python -m py_compile $(git ls-files '*.py')`.
- CLI headless (sin ventana): `--list-compilers`, `--list-hardening`,
  `--inspect <archivo>`, `--verify <archivo>`, `--list-fonts`. Cualquier acción
  nueva "de shell" debe añadirse a la lista headless de `main()` en
  `packagemaker.py`, o el flujo seguirá como si fuera una ventana.

## Sistema de diseño (macOS + UWP)
- `lib/design_tokens.py` es la **única fuente** de paleta, radios, espaciados y
  tipografía. Ningún widget debe escribir colores a mano: pide su QSS aquí
  (`input_qss`, `primary_button_qss`, `checkbox_qss`, `radio_qss`, `slider_qss`,
  `mono_value_qss`, ...). Cambiar `ACCENT` o un radio se propaga a toda la UI.
- **Los QSS viven en `source/qss/{qtcontrolid}.qss`** (un fichero por control:
  `qmainwindow`, `qlineedit`, `qcombobox`, `qpushbutton`, `qcheckbox`,
  `qradiobutton`, `qslider`, `qlabel`, `qframe`, `qwidget`). Son plantillas con
  marcadores `__NOMBRE__`; los builders de `design_tokens.py` los leen con
  `lib/qss_loader.py` y resuelven los marcadores. Editar un estilo es tocar el
  `.qss`, nunca el `.py`. Un control con variantes separa sus bloques con
  `/* @role: nombre */` y se leen con `qss("qpushbutton", role="primary")`.
- Híbrido: radios amplios y píldoras de macOS (ventana 12px, píldora 18px),
  materiales oscuros, foco de 2px y controles planos de UWP.
- Acento por defecto `#0078D4` (azul Windows 11), definido en
  `lib/pm_data.py` (`custom_accent_color`). `get_accent_color()` en
  `packagemaker.py` prioriza la preferencia del usuario, luego `leviathan_ui` y,
  en último término, ese azul.
- `lib/fluent_theme.py` mantiene los grupos de QSS por área
  (`WINDOW_CHROME_STYLES`, `PROJECT_CREATION_STYLES`, ...) pero sus valores
  salen de los tokens.
- **Ningún QSS con acento se escribe literal**: `pmCodeEditor.py`,
  `lib/pm_dashboard.py` e `lib/interpreter_config_dialog.py` exponen un
  `ACCENT_COLOR`/`EDITOR_ACCENT` calculado una vez (preferencia del usuario →
  token `ACCENT`) y lo interpolan con f-strings. Al añadir un bloque QSS con
  llaves, recuerda convertirlo a `f"""..."""` y duplicar las llaves (`{{ }}`).
- `lib/hover_animation.py` aplica un desvanecido de fondo al pasar el ratón.
  Reescribe **sólo** la regla `:hover` pura y respeta `:checked:hover`. Para
  saltarte un estado usa `only_when` (p. ej. el ítem de la barra lateral
  seleccionado no se anima). El animador **reutiliza una sola
  `QPropertyAnimation`** creada en `__init__`: con
  `DeletionPolicy.DeleteWhenStopped` Qt destruía el objeto C++ al terminar y el
  siguiente `stop()` lanzaba
  `RuntimeError: wrapped C/C++ object of type QPropertyAnimation has been deleted`.
- `lib/app_icons.py` genera los SVG con un color incrustado. `get_sidebar_icon(key,
  size, dark=...)` lo sustituye por el **gris uniforme** `SIDEBAR_TEXT_GRAY`
  (`#6E6E73`), el mismo en tema claro y oscuro. `SidebarItem(..., icon_key=...)`
  guarda la clave para poder repintar el icono en `set_dark()`; sin `icon_key` el
  icono se queda con el color fijo `#ffffff` y desaparece en tema claro.
- `lib/SidebarItem.py` pinta el indicador azul en `paintEvent` con un progreso
  animado (`indicatorProgress`, 0→1). La selección **no** cambia el color del
  texto: el texto y el icono son siempre gris y lo que distingue al ítem activo
  es el fondo más el indicador. La animación se crea de forma perezosa y se
  reutiliza (misma razón que en `hover_animation`).
- `lib/window_manager_bridge.py`: la titlebar queda **excluida** del área de
  redimensionado (`_position_over_titlebar`) y el cursor se **restaura** al salir
  de un borde o de la ventana (`_reset_cursor`). Sin eso el cursor de
  redimensionado se quedaba pegado al pasar el ratón por la titlebar, porque los
  hijos heredan el cursor de la ventana. El filtro se instala también sobre la
  titlebar.

## Ley de nombres canónicos y estructura
- Todo artefacto público debe ser exactamente
  `publisher.appname.vX.x[.z]-YY.MM-HH.MM-Platform`. Las tres únicas
  plataformas válidas son `Danenone`, `Knosthalij` y `AlphaCube` (los alias
  `Linux`/`Windows`/`multi` se normalizan a ellas). El publisher conserva su
  capitalización; el appname se pasa a minúsculas. El sufijo de plataforma
  **pertenece al nombre, no a la versión** (`version_full` nunca lo lleva).
- `lib/projectNameFormatter.py` es la autoridad; `parse_project_folder()`
  devuelve `None` si el nombre no es canónico (p. ej. sin sufijo de plataforma).
- Estructura obligatoria del proyecto/paquete: `details.xml`, `version.res`,
  `autorun`, `autorun.bat`, `.storedetail`, `updater.py`,
  `config/settings.json` y los marcadores `.container` de cada subdirectorio.
- `tests/test_canonical_law_and_structure.py` ejerce la ley de extremo a extremo
  con las funciones reales: `format_*` → `create_project_from_templates()` →
  `pack_iflapp()` → `read_iflapp_header()` → `verify_iflapp()`, incluyendo que el
  payload cifrado no filtre texto en claro y que el manifiesto no acepte
  traversal.

## Arquitectura relevante
- Los motores viven en dos paquetes: `lib/flatcubeEngine/` (contenedor y
  PyInstaller embebido) y `lib/blindcubeEngine/` (Nuitka, blindaje, formato
  `.iflapp`, dropper, sandbox y `BuildThread`).
- `lib/blindcubeEngine/compilers.py` — backends de compilación: `nuitka` (por defecto, traduce
  a C/C++), `pyinstaller` (bytecode), `zipapp` (stdlib, siempre disponible),
  `cxfreeze` y `pyoxidizer` (herramientas externas). `available_backends()`
  reporta estado real. `resolve_backend()` cae a Nuitka → PyInstaller → zipapp,
  así que siempre hay un backend operativo.
- `lib/import_paths.py` — `refresh_after_pip_install()` añade a `sys.path` las
  carpetas de paquetes del intérprete que existen y faltaban (la del usuario,
  `purelib` y `platlib`), respetando `ENABLE_USER_SITE`, e invalida las cachés.
  Sin él, un backend que `pip` instala en la carpeta del usuario durante la
  sesión quedaba invisible (esa carpeta sólo entra en `sys.path` al arrancar y
  si ya existía) y el build abortaba con «instalado pero no importable»
  (R-2c6f1a84). Lo llaman `ensure_backend()`, `ensure_pyinstaller()` y
  `ensure_nuitka()` antes de revalidar la disponibilidad.
- `lib/blindcubeEngine/nuitka_embedded.py` — backend Nuitka embebido (`build_arguments()`
  construye la línea de comandos sin lanzar procesos).
- `lib/blindcubeEngine/build_sandbox.py` — entorno de compilación aislado por
  proyecto (Q-019): `plan_sandbox()` describe
  `<proyecto>/build/pm-sandbox/<backend>/venv`; `BuildSandbox` crea el venv,
  instala las dependencias del proyecto y del backend y compila por subproceso;
  `wrap_backend()` envuelve el backend en `FlangCompiler._ensure_compiler()` y
  en `iflapp_ide.compile_project()`, y si el entorno falla se compila con el
  backend embebido. La tarjeta Configuración → Red (`network_mode` en
  `data/pm.data`) elige «sin restricción» (aislado) o «uso medido» (embebido,
  sin descargas). Si `pip` falla con un error que demuestra que no hay conexión
  (`is_offline_failure`: `getaddrinfo`, `errno 11001`/`101`, red inalcanzable…),
  `switch_to_metered_mode()` guarda «uso medido» para que los builds siguientes
  no repitan la descarga; un paquete inexistente no cambia la preferencia.
  `PM_BUILD_ISOLATION=0` lo desactiva (`tests/conftest.py`).
- `lib/requirement_lines.py` — lectura de un `requirements.txt` como la hace
  `pip -r`: `strip_comment()` quita el comentario en línea con sus reglas (un
  `#` al principio o tras espacio; `...whl#sha256=…` se conserva y `\#` escapa),
  `requirement_name()` da el nombre del paquete y `requirement_lines()` parte
  las opciones en sus argumentos (`-r`, `ruta`) y resuelve las rutas locales de
  `-r/--requirement`, `-c/--constraint`, `-e/--editable` y `-f/--find-links`
  contra la carpeta del archivo. Una referencia directa (URL de wheel o línea
  VCS) se nombra por su `#egg=` o por el archivo (`PyQt6-6.7.0-…whl` →
  `pyqt6`); devolver `https`/`git` hacía que `_venv_has_pyqt6()` no viera PyQt6
  y Nuitka compilara sin `--enable-plugin=pyqt6` (R-3f9c7a52). Lo usan
  `build_sandbox.project_requirements()`
  (con opciones), `engine_core.load_requirements()` (sin opciones) y
  `dependency_manager.requirement_name()`. Nunca pases una línea cruda a
  `pip install`: `PyQt6==6.7  # ventana` aborta con `Invalid requirement` y el
  build pierde el entorno aislado (R-9a4c7b28). Las opciones **por requisito**
  (`--hash`, que genera `pip-compile --generate-hashes`) sólo existen dentro del
  archivo, así que `requirement_lines()` las descarta y
  `build_sandbox.project_requirements_file()` devuelve el archivo que el sandbox
  entrega a `pip` con `-r` (`SandboxPlan.requirements_file`); aplanarlas dejaba
  el build sin dependencias (R-5c7e2b94). El modo de huellas obligatorias que
  activa ese archivo exige versiones fijadas, así que los paquetes del backend
  van en una orden `pip install` aparte (`BuildSandbox._install_steps()`).
  La **codificación** la resuelve
  `decode_requirements_bytes()` a partir del contenido (BOM de
  UTF-32/UTF-8/UTF-16, UTF-16/UTF-32 sin BOM por el patrón de NUL por posición
  módulo 4 y la codificación del sistema como respaldo): leer siempre con
  `read_text(encoding="utf-8")` dejaba el build sin dependencias con un archivo
  guardado por el Bloc de notas en UTF-16 (R-4f8c2e91).
- `packagemaker.py` — las páginas se construyen **bajo demanda**: al arrancar
  sólo se crea la primera y el resto ocupa un hueco `PagePlaceholder_<id>` en el
  `QStackedWidget`; `switch_page()` o el acceso a `page_<id>` la construyen y la
  colocan en su índice (R-6d1e4a83, issue #29). Las consultas internas del
  arranque usan `self.__dict__.get("page_…")`/`settings_panel` para no
  construirlas sin querer; `report_page` sigue siendo un alias válido.
- `lib/page_action_bar.py` — barra de acciones superior estilo macOS compartida
  por las 5 páginas (`install_page_action_bar`/`make_action_button`). Cada
  página instala la suya; no reutilices nombres de atributo entre páginas
  (p. ej. `btn_build` es del sidebar, el botón de la página es
  `btn_build_action`).
- `lib/blindcubeEngine/iflapp_format.py` — contenedor `.iflapp` v2 (cabecera en claro con icono
  y `details.xml`, firma HMAC-SHA256). `verify_iflapp()` devuelve clave `"valid"`.
  El archivo termina con una **cola redundante** (`IFLAPPTR` + longitud +
  cabecera + firma) que permite recuperar la cabecera si la parte delantera se
  daña; `_check_trailer()` exige que sea copia exacta de la delantera, así que
  `verify_iflapp()` también detecta un byte cambiado en esos últimos KB o un
  bloque añadido al final (R-2b7f4c19). Al escribir el contenedor, la firma va
  tras icono y `details`, no pegada a la cabecera.
- `lib/blindcubeEngine/iflapp_reader.py` — `IflappReader` lee cabecera sin descompilar.
- `lib/project_locator.py` — localiza el proyecto que se compila comparando
  primero los campos de `details.xml` (publisher, app, plataforma y versión, con
  alias y `1.0` == `1.0.0`) y dejando el nombre de la carpeta como respaldo para
  reparar metadatos antiguos. `BuildThread` y el CLI le pasan la versión, así
  que con varios proyectos del mismo publisher/app se elige el pedido y no el
  más reciente.
- `lib/patch_watch.py` — vigilancia de parches (Q-013/F-006, etapa 1): `GET`
  anónimo a `api.github.com` para comparar el último commit de `main` con el
  local (`data/patch_state.json` o `HEAD` de `.git`). Seis estados
  (`up_to_date`/`available`/`unknown`/`offline`/`metered`/`disabled`), sin
  descargas ni reemplazos. Corre en un hilo daemon de `packagemaker.py` y
  vuelve por la señal `patchChecked`; cada 6 h, se salta en modo red «uso
  medido» y se apaga con `PM_PATCH_CHECK=0` (`tests/conftest.py` lo apaga en la
  suite para que ningún test salga del equipo).
- `lib/update_supervisor.py` — aplicación por diferencias y reinicio
  (R-5b7c2e19, issue #91): `snapshot`/`diff_snapshots` y `git_changes` detectan
  archivos nuevos, cambiados y eliminados; `apply_tree` los aplica conservando
  `data/` y respaldando lo reemplazado para que `rollback` sea reversible;
  `spawn_restart` arranca un proceso supervisor que espera al PID actual y
  relanza la aplicación. `self_update.apply()` deja el diff en
  `data/update_report.json`; `updater.py` añade `--apply-update`, `--rollback`
  y `--restart`. Se apaga con `PM_UPDATE_RESTART=0` (la suite lo hace).
  **`apply_tree()` nunca lanza**: devuelve `ApplyResult`, y cualquier `OSError`
  (respaldo imposible, origen ilegible, copia fallida) se traduce a
  `ok=False` con el motivo en `detail` (`backup_failed`, `copy_failed`, …).
  Sus cuatro llamadores asumen ese contrato; una instalación de sólo lectura o
  `data/` ocupado por un archivo dejaba escapar `PermissionError`/
  `NotADirectoryError` hasta el CLI y la ventana (R-7b4e1c93, ciclo 401).
- `lib/single_instance.py` — instancia única (issue #25/R-3d6a8f25): bloqueo del
  sistema operativo sobre un archivo por usuario (`flock` en POSIX,
  `msvcrt.locking` en Windows) con el PID del dueño dentro; el kernel lo libera
  al morir el proceso, así que no quedan cerrojos huérfanos. `main()` llama a
  `_claim_single_instance()` al abrir la GUI y la `--tui`, **nunca** en los
  comandos del CLI (deben correr con la ventana abierta). `PM_SINGLE_INSTANCE=0`
  lo desactiva (`tests/conftest.py` lo apaga en la suite) y
  `PM_SINGLE_INSTANCE_DIR` cambia la carpeta del cerrojo.
- `lib/blindcubeEngine/hardware_sandbox.py` — aislamiento jerárquico
  (qemu-kvm → systemd-nspawn → docker/podman → bwrap/firejail → unshare → local).
  `qemu-kvm` sólo se anuncia con kernel/initrd (`IFLAPP_QEMU_KERNEL`/`_INITRD`).
- `lib/blindcubeEngine/hardening.py` — blindaje: `strip/upx/checksum/anti-debug/obfuscate/resource`
  más `sign` (sello HMAC-SHA256 + Authenticode opcional), `integrity` (manifiesto
  con raíz Merkle), `compile-only` (`.pyc` O2) y `rename-symbols`.
- `lib/blindcubeEngine/dropper.py` — dropper `.run` con el `.iflapp` embebido. El stub resuelve
  el punto de entrada probando `app`/`main`/`app`/`run`/`__main__`/`start` en
  raíz y `bin/`; sin esto sólo extraía e imprimía la ruta.
- `lib/blindcubeEngine/BuildThread.py` — orquesta build + `verify_in_sandbox()`.
  `compile_mexf_artifacts()` es la entrada pública del paso `.mexf` → `.asksome`:
  la llaman `run()` y las dos ramas headless del CLI antes de
  `compile_binaries()`. Las ramas del CLI reproducen los pasos a mano, así que
  cualquier paso nuevo del build hay que añadirlo también allí (R-7d5a2c18).
- `lib/blindcubeEngine/splash_bootloader.py` — bootloader de splash **autocontenido** (sólo
  stdlib + PyQt6 opcional; nunca importa módulos de PackageMaker). `arm()` lee
  el acento del SO y resuelve el icono del proyecto; `start()`/`finish()` crean
  y desvanecen la ventana. Se **copia** a la `lib/` de los proyectos compilados.
- `lib/blindcubeEngine/bootloader_injection.py` — inyección AST (Fase 3 del splash, issue #94):
  `inject_source()` inserta la cabecera post-imports y el cierre post-UI-init
  (antes de `app.exec()`/`exec_()` o tras el primer `.show()`), respetando la
  indentación e idempotente por la sentinela `_pm_splash`.
  `prepare_for_build()` escribe el sidecar `<guion>_pmboot.py` (junto al
  original para resolver assets relativos) y copia la librería de splash.
  Detecta `PyQt6`/`leviathan_ui` vía `FRAMEWORK_MODULES`; extensible a otros GUI.
  Cableada en `BuildThread._compile_binary` e `iflapp_ide.compile_project`.

- `lib/app_version.py` — resuelve la versión propia leyendo `details.xml` en
  el bundle congelado, la carpeta del ejecutable, la del módulo y, como último
  respaldo, el CWD. La GUI (`get_app_version()`) y la TUI (`_get_version()`)
  delegan aquí; leerlo desde `os.getcwd()` mostraba «Not available»/«3.x» al
  arrancar desde otra carpeta (R-9c4e7b21).

## Trampas conocidas
- **`--engine` manda sobre `--compiler`** (R-9d1f3b62, ciclo 301): cada motor
  fija su backend (BlindCube → `nuitka`, FlatCube → `pyinstaller`), así que
  `--engine blindcube --compiler zipapp` imprime `se ignora --compiler zipapp` y
  compila con Nuitka (en Linux sin `patchelf` termina con código 1). Para elegir
  backend a mano hay que omitir `--engine`.
- **Assets de `.mexf`** (R-2c8f4a96, ciclo 301): `path` debe ser relativo al
  proyecto. `validate_mexf()` rechaza rutas absolutas (POSIX, UNC y con unidad)
  con `is_absolute_asset_path()` y `_stage_assets()` las rechaza también; sin
  esa comprobación `Path.join` descartaba la base y el staging copiaba el
  archivo sobre sí mismo.
- **Instalar las extensiones de un `.mexf`** (R-8f4d2a71, ciclo 365): el
  documento canónico es YAML v1, así que ningún camino puede leerlo con
  `json.load`. `lib.mexf_shell.install_file()` carga el plan y lo instala en un
  paso; lo usan el diálogo «Instalar extensiones MEXF» (`--install-mexf`) y el
  CLI. Contar las claves del documento no instala nada: hay que escribir la
  integración (MIME, accesos, `servicemenus`, `environment.d`, miniaturas) y
  confirmar sólo si `written` no está vacío.
  `tests/test_mexf_install_dialog.py` cubre los desenlaces.
- **Rutas XDG de la integración de Linux** (R-7f4d2a68, ciclo 380): ninguna
  escritura de integración de escritorio compone `~/.local/share` ni `~/.config`
  a mano; pide la ruta a `lib/xdg_paths.py` (`data_home()`, `config_home()`,
  `applications_dir()`, `icons_dir(size)`, `mime_packages_dir()`,
  `servicemenus_dir()`, `thumbnailers_dir()`, `environment_d_dir()`), que respeta
  `XDG_DATA_HOME`/`XDG_CONFIG_HOME` y descarta los valores vacíos o relativos,
  como pide la especificación. Lo usan `lib/mexf_shell.py`,
  `lib/native_shell.py`, `lib/linux_icon_handler.py` y
  `lib/blindcubeEngine/asksome_installer.py`. Con las variables puestas, escribir
  en `~/.local/share` dejaba la integración (MIME, accesos, `servicemenus`,
  miniaturas, `environment.d`) en una carpeta que el escritorio no lee, así que
  «Instalar integración de shell» no mostraba nada. `install_plan`,
  `uninstall_plan` e `install_file` aceptan `config_dir` para que las pruebas no
  escriban `environment.d` en el HOME real. `tests/test_xdg_paths.py` lo cubre.
- **Rutas del `.mexf` e icono de la integración de shell** (R-8e5a3d17, ciclo
  407): las rutas que declara un `.mexf` (`icon`, `assets`) son relativas a la
  **raíz del proyecto**, no a la carpeta del documento. El documento canónico
  vive en `<proyecto>/.mexf/main.mexf`, así que resolver el icono contra
  `Path(source_path).parent` buscaba `<proyecto>/.mexf/app/app-icon.png` y los
  `.desktop` y el XML de MIME quedaban con el icono genérico. Usa
  `mexf_shell.document_root()` (o `mexf_compiler._stage_assets()` como
  referencia) y, si añades otra ruta declarada, resuélvela contra esa raíz. Sin
  icono publicado, el XML de MIME declara `application-x-executable`, nunca el
  nombre derivado de una ruta relativa. `tests/test_mexf_shell.py` lo cubre.
- **Registro de instalación de un `.asksome`** (R-9b7e2c14, ciclo 382): ningún
  lector de `install.json` puede usar `read_text(encoding="utf-8")`. Los tres
  lectores de `lib/blindcubeEngine/asksome_installer.py` (`read_record`,
  `list_installed` y `uninstall_asksome`) usan
  `lib.file_ops.read_json_tolerant()`. Con UTF-8 estricto, un registro guardado
  como «UTF-8 con BOM» o en «Unicode» (UTF-16) desaparecía de `--list-asksome`,
  la desinstalación borraba la carpeta pero dejaba los accesos directos
  huérfanos y el removedor autónomo se negaba a desinstalar su propia carpeta.
  La plantilla `_REMOVEME_TEMPLATE` es autocontenida (no importa `lib`), así que
  lleva su propio `_decode_text()` (BOM de UTF-8/16/32, patrón de NUL y
  codificación del sistema); es una cadena de `.format()`, de modo que cualquier
  llave literal que se añada debe ir duplicada. `tests/test_mexf_asksome.py` lo
  cubre.
- **Icono del `.asksome` instalado** (R-6a1c9d38, ciclo 411): el icono del
  artefacto viaja en claro en su cabecera, así que `install_asksome()` lo
  publica con `publish_icon()` en
  `xdg_paths.icons_dir(ICON_SIZE)/<app_id>.png` (PNG de 64 px, escritura
  atómica) y el `.desktop` declara `Icon=<app_id>`; `install.json` guarda la
  ruta en `icon`. Los temas de freedesktop no pintan un ICO, de modo que la
  conversión la hace Pillow y, sin ella, sólo se publica un PNG ya válido.
  `uninstall_asksome()` y el `removeme.py` autónomo retiran el PNG **sólo** si
  su nombre es `<app_id>.png`, para que un registro editado a mano no borre un
  archivo ajeno. Sin icono o con bytes ilegibles la instalación sigue igual,
  sólo que sin `Icon=`. `tests/test_asksome_install_icon.py` lo cubre.
- **Rutas del artefacto `.asksome` y assets del `.mexf`** (R-4a6c2e71 y
  R-9b3f5c82, ciclo 412): el `<app>` de `details.xml` y las rutas de `assets`
  las edita una persona, así que nunca compongas con ellas una ruta de disco
  sin reducirlas antes. `mexf_compiler._safe_app_segment()` deja el `<app>` en
  un único componente (sin separadores, sin `..`, sin caracteres no
  imprimibles) y se usa para el nombre por defecto del artefacto y para el
  prefijo del icono; sin él, `<app>../../otro</app>` escribía el `.asksome`
  fuera del proyecto y `_find_project_icon()` leía el icono de la carpeta padre.
  `validate_mexf()` informa de un asset con caracteres de control (un NUL hacía
  que `Path.resolve()` lanzara `ValueError` y `--shell-plan` terminara con el
  traceback) y captura `(OSError, ValueError)` al resolver la ruta;
  `_stage_assets()` traduce el mismo fallo a `MexfCompileError`. Pruebas:
  `tests/test_mexf_artifact_paths.py`.
- **Ventanas translúcidas y sombras** (R-2b9e4c17, ciclo 121): una
  ventana de nivel superior con `WA_TranslucentBackground` se compone en
  Windows con `UpdateLayeredWindow`, que exige que el rectángulo sucio de
  cada fotograma quepa dentro de la ventana. Si un `QGraphicsDropShadowEffect`
  o un hijo se sale del rectángulo, cada fundido de `windowOpacity` falla
  con `UpdateLayeredWindowIndirect failed` y la ventana no se pinta.
  `NotificationWidget` guarda su geometría en constantes (`CARD_INSET`,
  `WINDOW_WIDTH`, `WINDOW_HEIGHT`) y `tests/test_notification_window_geometry.py`
  comprueba que la tarjeta y su sombra (base y hover) caben.
- **Bandeja de notificaciones** (R-3f8a6c21, ciclo 186): `MAX_NOTIFICATIONS = 5`
  es sólo un tope. `NotificationManager._show_notification()` calcula la
  posición con el alto real de la tarjeta y el desplazamiento del contador
  (`_bottom_shift_for()`); si la pila cruzaría `TOP_MARGIN` (8 px) el aviso
  espera en `queue` y aparece al cerrar otro. No añadas tarjetas a
  `notifications` sin pasar por esa comprobación: en 1366x768 sólo caben
  cuatro. `tests/test_notification_stack_fit.py` cubre el caso. La entrada de
  la cola se toma en `_drain_queue()` **al vencer** el temporizador, no al
  programarlo: capturarla antes impedía que `dismiss_tag()` retirara un
  progreso que terminaba en esos 100 ms y la tarjeta reaparecía terminada y sin
  cierre (R-4e8b1d27). El cierre automático se pausa en `enterEvent()` y
  `leaveEvent()` lo rearma con la duración completa; sin la pausa el temporizador
  vencía bajo el puntero y `close_notification()` lo reprogramaba cada 500 ms,
  así que al salir quedaba ese grace en vez de la duración del aviso
  (R-3c8e1a74).
- **Retraducción de widgets no emparentados** (Q-020, ciclo 114):
  `live_i18n.retranslate_tree()` recorre el árbol de la ventana, así que no
  alcanza un widget construido pero todavía sin padre. `SettingsPanel` crea sus
  diez páginas de detalle de golpe y sólo las emparenta con el navegador al
  abrirlas: `_retranslate_pages()` las retraduce desde `self._pages` y sólo
  cuando el idioma cambió. Además, el índice inverso resuelve **por valor**, así
  que un rótulo guardado con `.upper()` («APARIENCIA») no encuentra su clave;
  `SectionCaption` guarda el texto sin transformar y aplica las mayúsculas al
  pintar. Cualquier texto derivado (prefijos, sufijos, mayúsculas) necesita el
  mismo tratamiento o se queda en el idioma anterior.
- **Modo inmersivo** (`lib/immersive_titlebar.py`): Qt no entrega `MouseMove`
  pasivos a widgets sin `WA_MouseTracking`, así que un filtro de eventos de la
  ventana **nunca** ve el cursor sobre las páginas de contenido (el síntoma es
  que la titlebar no se revela en pantalla completa). El borde superior se
  sondea con un `QTimer` de 80 ms que sólo corre mientras el modo está activo.
  Además, maximizar usa el **área disponible**, que excluye la barra de tareas:
  el modo inmersivo debe ajustar la geometría a `screen.geometry()` por su
  cuenta y volver al área disponible al salir.
- **Inyección bootloader**: el guion inyectado se compila como copia
  `<guion>_pmboot.py` junto al original (nunca se edita in situ) y se borra en el
  `finally` de `_compile_binary`. Un build interrumpido puede dejar esa copia en
  el proyecto; `lib/package_scripts.is_generated_script()` la excluye de
  `find_scripts` (GUI e IDE) para que no se compile como aplicación
  (R-6b8f1c93, issue #133). Los bloques deben indentarse al nivel de la
  línea de referencia o el cuerpo de las funciones se rompe (los inserts AST
  caían a columna 0). El módulo copiado a `lib/` sólo puede usar stdlib + PyQt6:
  un import de PackageMaker rompe el proyecto compilado (test
  `test_splash_module_is_self_contained`).
- El script de verificación del sandbox importa `lib`, por lo que se ejecuta con
  `PYTHONPATH` apuntando a la raíz del repo.
- `QDialog.accept()` no dispara `closeEvent`; la limpieza de overlay vive en
  `accept`/`reject`/`done`/`closeEvent` (idempotente) en `lib/alert_dialog.py`.
- `leviathan_ui` **no está instalado** en CI ni en Linux sin la dependencia. Todo
  módulo que use `WipeWindow`, `LightsOff`, `InmersiveSplash`, `CustomTitleBar`,
  `TouchScreen` o `LeviathanProgressBar` debe definir un respaldo no-op en su
  propio `except ImportError` (`packagemaker.py` y `lib/window_chrome.py` ya lo
  hacen). Sin ese respaldo la app revienta al construir la ventana.
- Los tests de UI necesitan `PyQt6` y las libs de sistema `libegl1`, `libgl1`,
  `libxkbcommon-x11-0` (en un contenedor Debian:
  `sudo apt-get update && sudo apt-get install -y libegl1 libgl1 libxkbcommon-x11-0`).
  `PyQt6` sin `libEGL.so.1` falla al importar `PyQt6.QtSvg`. El entorno puede
  reiniciarse y perder `pytest`/`pyflakes`/`requests`/`PyQt6`: reinstálalos con
  `pip install -r lib/requirements-dev.txt requests PyQt6`.
- En tests con Qt, conserva una referencia a la `QApplication` (patrón
  `_ensure_app`): si se recolecta, Qt aborta el proceso con *Fatal Python
  error: Aborted* en la siguiente llamada.
- `iflapp_format.pack_iflapp()` acepta `icon`/`details` como `bytes` **o** ruta
  (`_as_bytes` los normaliza); pasar una ruta sin coercer daba un `TypeError`
  críptico en `len(icon)`.
- `IflappHeader.identity()` deriva la identidad del `details.xml` de la cabecera
  cuando no hay campos planos (empaquetado sin `identity`); así `--inspect`
  muestra publisher/app reales sin descifrar. `IflappReader.summary()` existe y
  delega en `IflappInfo.summary()`.
- Las capturas de `assets/screenshots/` se regeneran con
  `QT_QPA_PLATFORM=offscreen python scripts/capture_screenshots.py`.
- **Ley de nombres**: el nombre de la carpeta de proyecto debe salir siempre de
  `ProjectNameFormatter.format_project_folder(...)` (o de la clave `FOLDER_NAME`
  de `build_variables(...)`). Nunca lo recompongas a mano con `f"{publisher}.{app}.{VERSION_FULL}"`:
  `VERSION_FULL` **no** lleva el sufijo de plataforma y el nombre deja de ser
  canónico (regresión histórica del commit `60c5cc0`). Toda ruta que cree un
  proyecto (`create_package_action`, `pm_dashboard`, diálogo de creación, CLI
  headless) debe pasar además el mismo `timestamp` a
  `create_project_from_templates` para que `details.xml` y el directorio
  compartan la marca temporal.
- `create_project_from_templates` valida `templates_available()` **antes** de
  crear la carpeta: sin plantillas (p. ej. bundle sin `src/templates`) lanza
  `FileNotFoundError` en vez de dejar un proyecto vacío.
- **Raíz de plantillas**: toda ruta de plantillas sale de
  `lib/makeselfEngine/templates.get_templates_root()`. Contar niveles a mano
  desde `lib/coreUpdater/installer.py` dejó el destino del actualizador en
  `lib/src/templates`, una copia que nadie lee, y las actualizaciones seguían
  creando proyectos con las plantillas viejas (R-5c3e9a17). Al sincronizar
  plantillas se compara el **contenido**, nunca `st_mtime`: el ZIP del parche
  conserva la fecha del equipo que lo generó.
- **Extracción de archivos recibidos** (R-8b4f2d61): ningún ZIP descargado o
  adjunto puede extraerse con `extractall`. Usa `lib/safe_zip.safe_extract_zip`
  cuando el módulo pueda importar `lib`; el stub del dropper y la plantilla
  `project/updater.py.template` son autocontenidos y llevan su propia validación
  (`_safe`/`_inside`, rechazo de enlaces simbólicos). `tests/test_safe_zip.py`,
  `tests/test_iflapp_dropper_sandbox.py` y `tests/test_template_updater_iflapp.py`
  cubren el traversal.
- **Archivos de datos que el usuario puede editar** (R-3b8e5d14, ciclo 363):
  nunca los abras con `read_text(encoding="utf-8")`. Un archivo guardado por el
  Bloc de notas como «UTF-8 con BOM» o en «Unicode» (UTF-16) se descarta en
  silencio y el siguiente guardado lo sobrescribe. Usa
  `lib.file_ops.read_json_tolerant()` (o `read_text_tolerant()`), que deduce la
  codificación del contenido con `decode_requirements_bytes()`. Lo aplican
  `data/pm.data`, el `config/settings.json` legado, la cola de reportes
  (`report_queue`), su almacén de huellas y el historial de AIDE
  (`aide_history`). Los archivos se siguen escribiendo en UTF-8 sin BOM.
  `tests/test_user_store_encoding.py` y `tests/test_pm_data_encoding.py` lo
  cubren.
- **Valores del almacén de huellas de reportes** (R-6e4a1c87, ciclo 389):
  `report_queue.record_sent()` no puede ordenar los valores de
  `data/report_sent.json` a pelo. Un valor editado a mano (una fecha en texto,
  `null`, una lista o un objeto) hacía que `sorted(..., key=lambda kv: kv[1])`
  lanzara `TypeError` y, como `drain()` marca la huella después de cada envío,
  el vaciado se detenía tras el primero: el arranque no vaciaba la cola,
  `--flush-reports` terminaba con la traza y el reporte enviado se reenviaba.
  Los valores pasan por `_timestamp()` (número o `0.0`, conservando la huella
  como enviada) y el `except` incluye `TypeError`.
  `tests/test_report_sent_store_values.py` lo cubre.
- **Documentos `.mexf`** (R-4d9f7a23, ciclo 374): el YAML v1 (y el JSON
  histórico) lo escribe una persona, así que `parse_mexf()`,
  `detect_mexf_format()`, la vista previa del instalador y el cargador del
  editor lo leen con `read_text_tolerant()`. `utf-8-sig` acepta el BOM pero no
  «Unicode» (UTF-16): un `.mexf` guardado así no se instalaba, no compilaba, no
  se previsualizaba y el editor ni abría. Pruebas:
  `tests/test_mexf_document_encoding.py`.
- **Catálogos de idioma** (R-7b3e9d14, ciclo 376): `lang/*.json` también lo
  edita una persona, así que `lib/i18n.py::_load_lang_file()` y los cuatro
  lectores de `lib/live_i18n.py` usan `read_json_tolerant()` y capturan
  `(OSError, ValueError)`. Con `open(..., encoding="utf-8")` + `json.load` un
  catálogo en «Unicode» (UTF-16) o con BOM se descartaba entero y toda la
  interfaz, el CLI y la TUI mostraban la clave cruda; el `UnicodeDecodeError`
  —que es `ValueError`, no `JSONDecodeError`— escapaba de
  `live_i18n._canonical_keys()` y abortaba la retraducción en vivo. Pruebas:
  `tests/test_language_catalog_encoding.py`.
- **El editor guarda cada fuente con su codificación declarada** (R-2f8d4a63,
  ciclo 383): `pmCodeEditor` leía los `.py` con `read_text_tolerant()` —que
  ignora la cookie PEP 263— y escribía siempre en UTF-8. Un guion en ANSI
  (`# -*- coding: cp1252 -*-`) abría el `€` como `U+0080` y, al guardarlo, los
  bytes pasaban a UTF-8 con la cookie de cp1252, así que Python lo releía como
  «Â€»; con una cookie estricta (`ascii`, `latin-1` ante un emoji) el guion ni
  compilaba. Ahora `_read_user_text_encoding()` decodifica los `.py`/`.pyw` con
  `read_python_source()` (el mismo que el motor) y `_encode_user_text()` guarda
  con la codificación que declara el búfer; si el texto no cabe en ella, escribe
  UTF-8 y reescribe la cookie en el archivo y en el búfer
  (`_retag_editor_cookie`). Sin cookie se guarda UTF-8 conservando el BOM
  (`utf-8-sig`). Pruebas: `tests/test_editor_source_encoding.py`.
- **`config/settings.json` del proyecto** (R-4a8d2e93, ciclo 370): guarda
  `build.scripts` y las claves propias del autor, así que también es un archivo
  del usuario. Sus cuatro lectores
  (`FlangCompiler._load_scripts_to_compile`, `BuildThread._persist_env_payload`,
  `iflapp_ide._declared_scripts` y `_json_object_readable` de MoonFix) usan
  `read_json_tolerant()`, nunca `read_text(encoding="utf-8-sig")`: en «Unicode»
  (UTF-16) el build se detenía con un error de códec, el IDE compilaba todos los
  `.py` de la raíz, MoonFix lo reconstruía desde la plantilla y guardar la
  inyección del `.env` lo dejaba en `{"environment": …}`. Si el archivo no se
  puede leer, `_persist_env_payload` avisa y **no** lo sobrescribe. Pruebas:
  `tests/test_project_settings_encoding.py`.
- **Manifiestos de extensión** (R-8c3a7f12, ciclo 369): los `.yaml` de
  `lib/addons/`, `addons/` y `data/addons/` los escribe una persona, así que
  `lib/addons_engine.py` los lee con `read_text_tolerant()`, nunca con
  `read_text(encoding="utf-8")`. En UTF-16 el `UnicodeDecodeError` no es
  `OSError`: el cargador descartaba el addon con un mensaje de códec y
  `install_addon()` lo dejaba escapar, así que `SettingsPanel._install_addon()`
  —que sólo captura `AddonError`— fallaba sin mensaje. La copia instalada se
  escribe en UTF-8, de modo que tampoco conserva el BOM del original.
  `tests/test_addons_engine.py` y `tests/test_addons_install.py` lo cubren.
- **Iconos del proyecto por contenido** (R-3d7e5a94, ciclo 338): `lib/project_icon.py`
  decide por los bytes, nunca por la extensión. Un ICO se detecta por su
  cabecera (`is_ico_bytes`) y se copia intacto; cualquier otra cosa se convierte
  con Pillow (`_png_bytes`/`_ico_bytes`) y, si no se puede abrir, no se escribe
  nada. Todas las escrituras pasan por `_atomic_write` (temporal + `os.replace`),
  así que un fallo no deja `app-icon.png` a medias ni pisa el icono de la
  plantilla. `apply_updater_icon()` cubre el icono del actualizador de MoonFix;
  no vuelvas a `shutil.copy` ni a decidir por sufijo. El TUI avisa con
  `tui.icon_not_applied`.
- **Instalar un `.iflapp`** (R-6f8a3d15): `IFLAPPInstallerWorker` aplica el
  paquete con `update_supervisor.apply_tree`, que **elimina** los archivos del
  destino ausentes en el paquete. Antes de crear el destino exige
  `looks_like_package(staging)` (al menos un marcador de app: `details.xml`,
  `version.res`, `autorun`, `autorun.bat`, `.storedetail`, `updater.py` o
  `config/settings.json`). Sin esa comprobación un ZIP legible renombrado a
  `.iflapp` vaciaba la app instalada y devolvía éxito
  (`tests/test_install_package_validation.py`).
- **El updater que viaja en cada paquete** (R-4c8b9e72, ciclo 384):
  `src/templates/project/updater.py.template` es autocontenido (sólo stdlib) y
  su `install_archive()` también aplica por diferencias, así que lleva su
  propia `_PACKAGE_MARKERS`/`_looks_like_package()` y rechaza el paquete antes
  de cerrar la app o crear el destino. Si añades un marcador nuevo a
  `lib/coreUpdater/workers.PACKAGE_MARKERS`, añádelo también aquí: sin la
  comprobación, `updater.py --install` de una descarga equivocada borraba la
  aplicación instalada e imprimía `OK:`
  (`tests/test_template_updater_iflapp.py`).
- **Doble clic de la titlebar** (Q-038 B, R-6c2e4d91):
  `WindowManagerBridge.schedule_maximize()` difiere el maximizado
  `DOUBLE_CLICK_MAXIMIZE_DELAY_MS` (300 ms) y `ImmersiveTitleBar.enter()` lo
  cancela vía `window._pm_wm_bridge`. La secuencia de Qt para un triple clic es
  pulsación → doble clic → pulsación: no devuelvas el `toggle_maximize()`
  inmediato ni quites la cancelación, o reaparece el maximizado intermedio
  antes de la pantalla completa.
- **Selección de archivos del paquete** (R-6b2d4f81): `_should_exclude()` de
  `BuildThread` evalúa los patrones de `.gitignore` **en orden** y manda la
  última coincidencia, así que `!patrón` vuelve a incluir. No vuelvas a salir
  en la primera coincidencia ni compares el `!` como texto literal: se perdían
  archivos que el usuario pedía conservar. El `/` inicial ancla el patrón a la
  raíz del proyecto (`/docs` no excluye `sub/docs`).
- **Perfil del arranque** (issues #131/#134): `PM_STARTUP_PROFILE=1` vuelca a
  stderr la espera mínima del splash, el tiempo hasta la interfaz lista y todas
  las fases medidas, de la más lenta a la más rápida
  (`lib/startup_timing.format_startup_profile`). Es la vía para diagnosticar
  tirones en la máquina del reporte; sin la variable la app sólo reporta cuando
  ya ha decidido que hay tirones.
- **Guiones declarados** (R-8d4a1c62, ciclo 391): `build.scripts` y
  `--scripts` aceptan `demo` y `demo.py`; el único intérprete es
  `lib/package_scripts.declared_script_name()`, que rechaza rutas, separadores
  y otros sufijos. `is_infra_script()` compara el nombre completo, así que con
  un nombre sin sufijo hay que pasarle `f"{nombre}.py"`: sin eso `updater`
  declarado se compilaba como aplicación. El CLI asigna `scripts_to_compile`
  después de `_load_scripts_to_compile()`, así que `find_scripts()` revalida
  siempre la lista.
- **MoonFix repara proyectos sin `details.xml`** (R-6e2f1a83): `repair
  --project` acepta una carpeta dañada si el nombre es canónico o si conserva
  cualquiera de los archivos obligatorios (`version.res`, `autorun`,
  `updater.py`, `.storedetail`, `config/settings.json`); sin `details.xml` la
  identidad y la marca temporal salen de `parse_project_folder()`, con los
  argumentos del CLI como respaldo. No vuelvas a exigir `details.xml` antes de
  reparar: es el archivo que la reparación reconstruye. La reparación también
  reconstruye un `config/settings.json` ilegible (R-4a8c1e07) y respeta uno
  válido con claves propias.

## Skills de agente

Las skills viven en `.agents/skills/` y se cargan automáticamente:

- `detective` — causa raíz.
- `ceo` — priorización.
- `owner-proxy` — criterio y autoaprobación delegada.
- `package-lifecycle` — crear, desarrollar, editar, compilar y probar proyectos/paquetes.
- `compiler` — FlatCube/BlindCube y backends.
- `testing` — suite, offscreen, pyflakes.
- `debugging` — solución de problemas.
- `release` — versión, ambos formatos, tag.
- `i18n` — traducciones.
- `ui-theme` — tokens, QSS y temas.
- `cli` — CLI headless.
- `repo-maintenance` — issues de GitHub, `CHANGELOG.md` y ciclo pull/push/revisión.

Úsalas antes de crear, editar, compilar, probar, depurar, publicar o mantener el
repositorio.

## Automatización de issues

- La app crea issues con `app-report`; la GitHub App `openhands-ai` entrega
  `issues` e `issue_comment`.
- No uses plugins locales en `/tmp` para automatizaciones: el directorio es
  efímero y el run falla con `Local plugin path does not exist`.
- Usa `automation/issues-bot/PROMPT.md` y
  `scripts/setup_issues_automation.py` para crear un prompt preset permanente.
- Verifica los runs con `python scripts/setup_issues_automation.py runs <id>`.
  Si el error es `401`, renueva `OPENHANDS_API_KEY`.
