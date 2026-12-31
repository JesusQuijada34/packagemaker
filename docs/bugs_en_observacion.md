# Bugs en observación

Última revisión: 2026-12-31 (ciclo 418).

Aquí se sigue lo que ya está corregido y probado pero necesita un periodo de
observación antes de darse por cerrado. Los pendientes activos viven en
`bugs.md`; la fuente de verdad y el detalle están en GitHub Issues.

## Entradas

**R-4c8f2a91** (auditoría interna del CLI, ciclo 418, issue #239, sin reporte
externo). `CLIHandler.get_action()` devolvía para las acciones de diálogo unas
opciones sin la clave `headless`, así que `main()` perdía el `--headless` y caía
en la rama de GUI: `--headless --install-mexf documento.mexf` bloqueaba en
`dialogoInstalarMexf.exec()` y el proceso no terminaba en un script, en CI o por
SSH. Ahora `main()` propaga `--headless` a todas las acciones y
`handle_cli_action()` responde con un mensaje traducido y código 1 para las
acciones que sólo tienen diálogo, indicando la vía sin ventana cuando existe
(`--install-mexf-shell`, `create`, `moonfix --project`, `--inspect`).
Observación: los ocho flags de diálogo con `--headless` deben terminar de
inmediato en español y en otro idioma de la interfaz, sin abrir ventana ni
importar `QtWidgets`, y `--install-mexf-shell`, `create` y `moonfix` deben
seguir funcionando igual. Pruebas: `tests/test_cli_headless_dialogs.py`.

**R-4f7d2b83** (auditoría interna de la integración de shell, ciclo 417, issue
#238, sin reporte externo). `install_shell_integration()` escribía el
`.desktop` con `MimeType=application/x-iflapp;application/x-asksome;`, pero no
publicaba el paquete `shared-mime-info`, así que el gestor de archivos seguía
viendo los dos formatos como `application/octet-stream` y el doble clic no
abría nada; el `.reg` de Windows tampoco tenía `shell\open\command` y su
`DefaultIcon` valía `"%1"`. Ahora se escribe `mime/packages/packagemaker.xml`
con los dos tipos y sus `glob`, y el `.reg` declara `Content Type`, el icono
real y la orden `--open-package "%1"`. Observación:
`--install-shell-integration` debe informar el XML de MIME, y
`update-mime-database` debe aceptarlo y listar
`application/x-iflapp:*.iflapp` / `application/x-asksome:*.asksome`; en Windows,
el `.reg` importado debe abrir los paquetes con el ejecutable y mostrar su
icono. Pruebas: `tests/test_shell_mime_registration.py`.

**R-8a5f2c14** (auditoría interna de la integración de shell del `.mexf`, ciclo
416, issue #237, sin reporte externo). `validate_mexf()` comprobaba que
`file_associations`, `context_menus` y `registry` fueran listas, pero no sus
entradas, y `plan_from_document()` normaliza con `str()` y descarta lo que no
reconoce: un documento con `file_associations: ["texto"]` informaba «Asociaciones:
0» e instalaba la integración sin asociar el tipo de archivo, y un
`open_command: [1, 2]` dejaba un `.desktop` con `Exec=[1, 2]`. Ahora cada entrada
se valida (objeto YAML, campos de texto, `extensions` como lista de textos,
`registry` con `path` y `values` como objeto, `environments` con valores
simples) y el diagnóstico nombra la entrada y el campo. Observación: los
documentos de prueba de la auditoría deben responder `[ERROR] … No se pudo leer
el plan de shell: file_associations[0]…` en `--shell-plan` e
`--install-mexf-shell`, sin escribir nada, y `example.mexf` debe seguir
planificando sus 2 asociaciones y 8 menús. Pruebas:
`tests/test_mexf_entry_validation.py`.

**R-9d2b7c41** (auditoría interna del instalador de paquetes, ciclo 415,
issue #236, sin reporte externo). `IFLAPPInstallerWorker.run()` abría con
`zipfile.ZipFile` cualquier archivo que `sniff_format()` no reconociera como
`iflapp2`, así que `updater.py --install` y el instalador de la ventana volcaban
la traza de `BadZipFile` —que no es `OSError`— antes del aviso; lo mismo pasaba
con un contenedor truncado (`IflappError`), con un ZIP que declara rutas `..`
(`UnsafeZipMemberError`) y con la actualización desde web cuando el servidor
devuelve una página de error. Ahora el worker elige por formato antes de abrir,
informa del motivo (`no es un paquete .iflapp`, `.asksome` →
`--install-asksome`, `no se pudo extraer: …`) y el destino no se toca.
Observación: `updater.py --install` de un `.iflapp` de texto, de un archivo
vacío, de un contenedor truncado y de un ZIP con `..` debe responder `ERROR: …
No se ha modificado nada.` sin traza, y el paquete válido debe seguir
instalando. Pruebas: `tests/test_install_package_diagnostics.py`.

**R-9c4b1e72** (auditoría interna de la desinstalación de `.asksome`, ciclo 414,
issue #235, sin reporte externo). `install.json` es un archivo del usuario y su
clave `shortcuts` se usaba tal cual para borrar archivos: `--uninstall-asksome`
y el `removeme.py` autónomo eliminaban cualquier ruta anotada ahí, no sólo el
acceso directo publicado por la instalación. Ahora `uninstall_asksome()` exige
`_is_installed_shortcut()` (`<app_id>.desktop` o `<app_id>.cmd`) y la plantilla
del removedor filtra igual con `_owned()`, tanto el registro como los accesos
directos incrustados. Observación: con un `install.json` cuyo `shortcuts` apunte
a un archivo ajeno, `--uninstall-asksome` debe conservar ese archivo, retirar el
acceso directo propio y purgar la instalación; el `removeme --console` debe
hacer lo mismo. Pruebas: `tests/test_asksome_shortcut_ownership.py` y
`tests/test_mexf_asksome.py`.

**R-7d5a2c18** (auditoría interna del paso `.mexf` del build, ciclo 413,
issue #234, sin reporte externo). `FlangCompiler.run()` llamaba al paso `.mexf`
antes de compilar los `.iflapp`, pero las dos ramas headless de
`lib/cliHandler.py` (`compile_project` y `buildthis`) reproducen los pasos a
mano y se saltaban justo ese: el mismo proyecto con `.mexf` dejaba el `.iflapp`
y el `.asksome` desde la ventana, y sólo el `.iflapp` desde el CLI o la TUI, así
que un build de CI nunca generaba el artefacto que instala `--install-asksome`.
Ahora `FlangCompiler.compile_mexf_artifacts()` es la entrada pública del paso y
la llaman las tres vías; un proyecto sin `.mexf` lo omite sin error y un `.mexf`
inválido sigue siendo un aviso que no aborta el `.iflapp`. Además
`MexfCompiler.run()` nombra el artefacto con `_safe_app_segment()`, así que un
`<app>` con separadores o `..` ya no puede escribir fuera de la carpeta de
salida. Observación: con un proyecto con `.mexf`, `--buildthis` y `compile
--headless` deben dejar `.asksome` + `.iflapp` en la carpeta de salida y mostrar
«Empaquetar .asksome firmado» en el registro. Pruebas:
`tests/test_cli_build_mexf_artifact.py` y `tests/test_mexf_artifact_paths.py`.

**R-4a6c2e71 y R-9b3f5c82** (auditoría interna del compilador `.mexf`, ciclo
412, issue #233, sin reporte externo). `compile_mexf_project()` construía el
nombre por defecto del artefacto y el prefijo del icono con el `<app>` de
`details.xml` tal cual: `<app>../../escaped</app>` dejaba `escaped.asksome` en
la carpeta padre del proyecto y `_find_project_icon()` leía
`<padre>/escaped-icon.png`. Ahora `_safe_app_segment()` reduce el valor a un
único componente (sin separadores, sin `..`, sin caracteres no imprimibles) y se
usa para ambas rutas; sin nombre se cae a `app.asksome`, y el nombre visible de
la app no cambia. Además, un asset con un carácter de control hacía que
`validate_mexf()` lanzara `ValueError` desde `Path.resolve()`, así que
`--shell-plan`, `--debug-mexf`, `--install-mexf-shell` y la compilación
terminaban con el traceback; ahora hay un diagnóstico («asset con caracteres de
control en la ruta.») y `_stage_assets()` traduce cualquier fallo de resolución
a `MexfCompileError`. Observación: con un proyecto cuyo `details.xml` tenga
`<app>../../escaped</app>`, `--compile-mexf` debe escribir el artefacto dentro
del proyecto; con un asset de ruta `"a\u0000b"`, los cuatro comandos deben
salir con código 1 y el diagnóstico, sin traceback. Pruebas:
`tests/test_mexf_artifact_paths.py`.

**R-6a1c9d38** (auditoría interna del instalador de `.asksome`, ciclo 411,
issue #232, sin reporte externo). `install_asksome()` verificaba la firma y
extraía el payload, pero nunca leía el icono que el artefacto lleva en claro en
su cabecera: `create_shortcuts()`/`_write_linux_desktop()` no tenían parámetro de
icono y `install.json` no guardaba ninguno, así que el `.desktop` se escribía
sin `Icon=`, no se publicaba nada en `icons/hicolor` y el menú de aplicaciones
mostraba el icono genérico. Ahora `publish_icon()` decodifica la cabecera,
normaliza a PNG de 64 px con Pillow y lo publica en
`icons/hicolor/64x64/apps/<app_id>.png` con escritura atómica; el lanzador
declara `Icon=<app_id>`; `install.json` guarda `icon` y tanto
`uninstall_asksome()` como el `removeme.py` autónomo retiran el PNG, sólo si su
nombre es `<app_id>.png`. Observación: instalar un `.asksome` con
`XDG_DATA_HOME` temporal y comprobar que el `.desktop` tiene `Icon=` y que el
PNG es de 64 px; desinstalar y comprobar que ambos desaparecen; repetir con un
artefacto sin icono y con uno con bytes ilegibles (la instalación debe seguir
funcionando sin `Icon=`). Pruebas: `tests/test_asksome_install_icon.py`.

**R-4d8b2e73** (auditoría interna del camino de actualización por diferencias,
ciclo 410, issue #231, sin reporte externo). `update_supervisor.apply_tree()` comprobaba el
origen con `Path.is_dir()`. Desde Python 3.13 ese método propaga
`PermissionError` cuando la carpeta padre no es legible (una ruta de red caída,
una carpeta de otro usuario), así que la excepción escapaba antes de cualquier
`try/except`: `updater.py --apply-update <origen> --target <destino>` con un
destino que aún no era paquete terminaba con el traceback en vez de un `ERROR:`
legible, y lo mismo podía ocurrir en `self_update.apply_from_web()`. Ahora la
comprobación va dentro de `try/except OSError` y devuelve
`ApplyResult(False, "source_unavailable: …")`; una ruta ausente sigue devolviendo
`source_missing` y el destino queda intacto. Observación: `updater.py
--apply-update` con un origen bajo una carpeta `chmod 000` y un destino vacío
debe imprimir `ERROR: source_unavailable: …` con código 1 y no tocar el destino.
Pruebas: `tests/test_update_supervisor.py::test_apply_tree_reports_an_unreadable_source_parent`.

**R-7a3e5c92** (auditoría interna de los lectores de texto, ciclo 409, issue
#230, sin reporte externo). `lib/file_ops.read_text_tolerant()` leía la ruta con
`Path.read_bytes()` sin mirar su tipo, así que un FIFO sin escritor —y también
un socket o un dispositivo— dejaba la apertura bloqueada para siempre:
`--shell-plan`, `--shell-plan-json`, `--debug-mexf` y `--install-mexf-shell` se
quedaban colgados (código 124 con `timeout`), y lo mismo cualquier lector de
archivos del usuario (`data/pm.data`, catálogos de idioma, manifiestos de
addon, cola de reportes). `require_regular_file()` consulta ahora `os.stat`
antes de abrir y lanza `OSError("No es un archivo regular: …")`; un enlace
simbólico a un archivo regular sigue leyéndose y una ruta ausente o sin permiso
se deja pasar para que `open()` informe del motivo. Observación: `mkfifo
/tmp/f.mexf` y comprobar que los tres comandos terminan con código 1 y el
mensaje en menos de un segundo; repetir con un socket y un directorio; después,
`--shell-plan` de un `.mexf` real debe seguir funcionando. Pruebas:
`tests/test_mexf_readers_non_regular.py`.

**R-5e8b3d41** (auditoría interna de la lectura de `requirements.txt`, ciclo
408, issue #229, sin reporte externo). `requirement_name()` sólo nombraba por el
archivo las referencias con prefijo (`.`, `/`, `\`, `~`) o las URLs/VCS; un
wheel o sdist **suelto** en el proyecto (`PyQt6-6.7.0-…whl`,
`wheels/requests-…whl`) se tomaba como nombre completo del archivo (o como su
carpeta), así que `build_sandbox._venv_has_pyqt6()` no veía PyQt6 y Nuitka
compilaba sin `--enable-plugin=pyqt6` (misma familia que R-3f9c7a52), y
`dependency_manager.merge_requirements()` añadía un `requests` duplicado cuando
el wheel local ya lo cubría. Ahora `_looks_like_reference()` reconoce cualquier
línea cuyo último segmento termine en un sufijo de archivo conocido y
`_reference_name()` reutiliza el mismo extractor; las rutas de las opciones
siguen resolviéndose contra la carpeta del archivo. Observación: un
`requirements.txt` con `PyQt6-6.7.0-…whl` (sin `./`) hace que el sandbox
detecte PyQt6 y pase `--enable-plugin=pyqt6`; y abrir en el editor un guion que
importa `requests` con ese wheel ya listado no agrega otra línea. Pruebas:
`tests/test_requirement_lines.py`, `tests/test_requirements_merge.py`.

**R-8e5a3d17** (auditoría interna de la integración de shell, ciclo 407, issue
#228, sin reporte externo). `mexf_shell._plan_icon_path()` resolvía el `icon`
declarado en el `.mexf` contra la carpeta del documento; en el documento
canónico de un proyecto (`<proyecto>/.mexf/main.mexf`) eso buscaba
`<proyecto>/.mexf/app/app-icon.png` y el icono real vive en
`<proyecto>/app/app-icon.png` (el resto de rutas del documento, como los
`assets` del compilador, son relativas a la raíz del proyecto). Resultado:
`--install-mexf-shell` no publicaba nada en `icons/hicolor`, los `.desktop`
quedaban con `Icon=application-x-executable` y el XML de MIME con
`<icon name="app-icon"/>`, un nombre que ningún tema resuelve. Ahora
`document_root()`/`_icon_search_dirs()` buscan en la raíz del proyecto y, como
respaldo, junto al documento, y el XML de MIME declara
`application-x-executable` cuando no hay icono publicado. Observación: instalar
la integración desde el `.mexf` de un proyecto con `app/app-icon.png` y
comprobar que aparece `icons/hicolor/64x64/apps/<id>.png` y que las entradas y
el XML usan `<id>`; desinstalar y comprobar que no quedan restos; repetir con un
`.mexf` suelto cuyo icono esté al lado del documento. Pruebas:
`tests/test_mexf_shell.py`.

**R-2f6e4b91** (auditoría interna de los lectores de paquetes, ciclo 406, issue
#227, sin reporte externo). `open()` sobre un FIFO sin escritor espera a que
alguien abra el otro extremo, así que `packagemaker.py --inspect` y `--verify`
se quedaban esperando para siempre con una ruta que existía pero no era un
archivo normal; en la ventana, la vista previa de cabecera, las miniaturas,
«Abrir paquete» y el worker de instalación también se bloqueaban. Los lectores
consultan ahora `os.stat`/`stat.S_ISREG` antes de abrir: `sniff_format()`
devuelve `unknown`, `read_iflapp_header()`/`verify_iflapp()`/`list_iflapp()`/
`read_iflapp_payload()`/`export_header_assets()` lanzan `IflappError` («No es un
archivo regular»), `asksome_format` lanza `AsksomeError` y el worker de
instalación informa sin crear el destino. Observación: `mkfifo
/tmp/paquete.iflapp` y comprobar que `--inspect`/`--verify` terminan con código 1
y el mensaje en menos de un segundo; repetir con un socket y con un directorio;
después, `--inspect`/`--verify` de un `.iflapp` real deben seguir funcionando.
Pruebas: `tests/test_package_readers_non_regular.py`.

**R-6d4a8f31** (auditoría interna del editor `.mexf`, ciclo 405, issue #226, sin
reporte externo). `lib/mexf_editor.py::lint_source()` devolvía el error de
PyYAML **antes** de mirar el texto, así que en un equipo sin PyYAML el editor
`.mexf` no podía verificar ni compilar el `main.mexf` canónico —el JSON que
escribe el empaquetador y que viaja dentro de cada `.asksome`—: «Verificar»
mostraba `L1:1  PyYAML no está instalado; no se puede validar el YAML.` y
«Compilar» se detenía en esa verificación previa (`run_compile()` llama primero
a `run_lint()`). El ciclo 403 corrigió la misma suposición en `mexf_parser`
(R-5c9a1f74), pero el editor tiene su propio analizador. Ahora `lint_source()`
analiza primero con `json.loads` y sólo el YAML real exige PyYAML. Observación:
en un equipo sin PyYAML, abrir con el editor `.mexf` el `main.mexf` canónico de
un `.asksome` (JSON), pulsar «Verificar» y comprobar que no hay diagnósticos, y
«Compilar» para obtener un `.asksome` que `--verify`/`verify_asksome()` acepta;
después, con un documento YAML, comprobar que sigue avisando de que falta
PyYAML. Pruebas: `tests/test_mexf_parser_diagnostics.py`
(`test_editor_lint_reads_a_canonical_json_document_without_pyyaml`,
`test_editor_compile_builds_asksome_from_json_without_pyyaml` y
`test_editor_lint_names_pyyaml_only_for_yaml_text`; los dos primeros fallan con
el código anterior).

**R-6f3d1a84** (auditoría interna del arranque del updater, ciclo 404, issue
#225, sin reporte externo). `updater.py::_require_gui()` sólo comprobaba que
PyQt6 estuviera instalado, así que en una máquina sin pantalla (SSH, CI, un
servidor, WSL sin X) `updater.py --install paquete.iflapp` y `updater.py` sin
argumentos morían con `Aborted` y código 134: `install_iflapp(..., silent=False)`
creaba la `QApplication` y el complemento de plataforma de Qt abortaba el proceso
con «Could not load the Qt platform plugin "xcb"», sin decir que la operación se
puede hacer con `--silent`, y la instalación no llegaba a ejecutarse. Ahora
`_display_available()` (Windows y macOS siempre, `QT_QPA_PLATFORM` como
disponible, `DISPLAY`/`WAYLAND_DISPLAY` en Linux) decide y `_require_gui()` sale
con código 1 explicando `--silent`/`--check` antes de crear ninguna ventana.
Observación: en una máquina sin pantalla, ejecutar `updater.py --install
paquete.iflapp` sin `--silent` y comprobar que imprime el aviso con código 1 (no
`Aborted`); después, `updater.py --install paquete.iflapp --silent` y verificar
que instala. En un escritorio, abrir `updater.py` y comprobar que la ventana de
información sigue apareciendo. La misma comprobación con el `updater.py` que
copia la plantilla a cada proyecto (`src/templates/project/updater.py.template`),
que abría la `QApplication` sin mirar la pantalla: debe avisar con
`--check`/`--silent`/`--install`. Pruebas: `tests/test_updater_headless_gui_guard.py`
(7 casos; 3 fallan con el código anterior y el subproceso termina con SIGABRT) y
`tests/test_template_updater_gui_thread.py` (2 casos nuevos; el de la sesión sin
pantalla falla con la plantilla anterior).

**R-5c9a1f74** (auditoría interna del lector de `.mexf`, ciclo 403, issue
#224, sin reporte externo). `parse_mexf()` clasificaba como `yaml-v1` todo
documento con `format: mexf` y `version: 1`, sea YAML o JSON, y llamaba a
`yaml.safe_load()` sin la comprobación `yaml is None` que sí tienen la rama de
formato desconocido del mismo módulo y `migrate_legacy_mexf()`. Sin PyYAML, el
`main.mexf` canónico —el JSON que escribe `canonicalize_mexf()` y que viaja
dentro de cada `.asksome`— reventaba con
`AttributeError: 'NoneType' object has no attribute 'safe_load'` en
`--shell-plan`, `--install-mexf-shell`, `--compile-mexf` y `--debug-mexf`, en
lugar de un mensaje. Ahora `_load_v1_document()` analiza el JSON con
`json.loads` (no necesita PyYAML) y sólo el YAML real exige la dependencia, con
`MexfError`. Observación: en un equipo sin PyYAML, ejecutar
`packagemaker.py --shell-plan <main.mexf canónico>` y comprobar que imprime el
plan (o el error de PyYAML si el documento es YAML), sin traceback; después,
`--compile-mexf` de un proyecto con `.mexf/main.mexf` en JSON y verificar que
genera el `.asksome`. Pruebas: `tests/test_mexf_parser_diagnostics.py` (3 casos
nuevos; los de JSON fallan con el código anterior).

**R-3e7c9a21** (auditoría interna del updater que viaja en cada proyecto,
ciclo 402, issue #223, sin reporte externo). `install_archive()` llamaba a
`os.makedirs(target, exist_ok=True)` fuera de cualquier `try/except OSError`, y
`_apply_tree()` calculaba la huella de los archivos cambiados en una comprensión
sin capturar `OSError`. Un `--target` que era un archivo terminaba con el
traceback `FileExistsError` en vez de `ERROR:` y código 1, y un archivo del
origen que dejaba de ser legible entre el recorrido y el hash escapaba como
`PermissionError`. La aplicación ya trataba un origen ilegible como cambiado
(R-7b4e1c93), pero la plantilla que se copia a cada proyecto no. Ahora la
creación del destino y `_apply_tree()` se envuelven en `try/except OSError` y el
hash ilegible se trata como cambio. Observación: en un equipo real, ejecutar
`updater.py --install paquete.iflapp --target <archivo>` y comprobar que imprime
`ERROR:` sin traceback y que el archivo sigue intacto; después, aplicar una
actualización normal y verificar que los archivos cambiados se copian.
Pruebas: `tests/test_template_updater_iflapp.py` (2 casos nuevos); el de
`--target` falla con el código anterior. Publicado en `main` en el commit
`6e6b011`.

**R-7b4e1c93** (auditoría interna del camino de actualización por diferencias,
ciclo 401, issue #222, sin reporte externo). `update_supervisor.apply_tree()`
documenta que devuelve un `ApplyResult` y sus cuatro llamadores lo tratan así,
pero llamaba a `_default_backup_dir()` fuera del `try/except OSError` que ya
protegía `backup.mkdir(...)`, así que una instalación de sólo lectura o una
carpeta `data/` ocupada por un archivo hacían saltar `PermissionError` /
`NotADirectoryError` en pleno `--apply-update`: el CLI imprimía el traceback y
«Actualizar ahora» (`self_update.apply_from_web`) propagaba la excepción a la
ventana. Ahora el fallo del respaldo se devuelve como
`ApplyResult(False, "backup_failed: …")` sin tocar el destino, y un archivo del
origen ilegible al calcular la huella se trata como cambiado en vez de lanzar.
Observación: en un equipo real, aplicar una actualización sobre una instalación
en una ruta protegida (`Program Files` en Windows, `/opt` en Linux) y comprobar
que el updater informa del motivo sin traceback y que el árbol sigue intacto.
Pruebas: `tests/test_update_supervisor.py` (3 casos nuevos) y
`tests/test_updater_apply_update.py` (1 caso nuevo); los cuatro fallan con el
código anterior. Publicado en `main` en el commit `8098534`.

**R-4b7f2c68 y R-8c1d3e75** (auditoría interna del camino de actualización por
diferencias, ciclo 400, issue #221, sin reporte externo). La primera hacía que
`updater.py --apply-update <carpeta> --target <app>` borrase la aplicación
instalada cuando la carpeta de origen no era un paquete: `apply_tree()` aplica
por espejo y una carpeta vacía o equivocada se llevaba `details.xml`, `autorun`
y el resto de la app, informando `OK` con código 0. Ahora el comando rechaza la
operación (código 1, sin escribir nada) cuando el destino ya es un paquete y el
origen no lo es, con el mismo `looks_like_package()` que usan el instalador de
`.iflapp` y el updater de cada paquete. La segunda impedía revertir una
actualización cuyo `manifest.json` estuviera guardado como «UTF-8 con BOM» o
«Unicode» (UTF-16), y un `changes` editado a mano lanzaba `TypeError` en la app
y `AttributeError` en la plantilla; ahora ambos leen el manifiesto con la
codificación real y validan la lista de cambios. Observación: en un equipo real,
aplicar una actualización con una carpeta equivocada y comprobar que la app
sigue intacta; revertir una actualización con `updater.py --rollback` después de
guardar el manifiesto desde el Bloc de notas en «Unicode», tanto en PackageMaker
como en el `updater.py` de un proyecto generado. Pruebas:
`tests/test_updater_apply_update.py` (2 casos nuevos),
`tests/test_update_supervisor.py` (3 casos nuevos) y
`tests/test_template_updater_iflapp.py` (2 casos nuevos); los cinco que cubren
los defectos fallan con el código anterior. Publicado en `main` en el commit
`23af842`.

**R-6b9e2d47 y R-3d8c5a11** (auditoría interna de la lectura de cabecera del
`.asksome`, ciclo 399, issue #220, sin reporte externo) hacen que consultar la
cabecera de un `.asksome` no cargue el paquete entero y conserve el autor.
Antes `read_asksome_header()` leía el archivo completo con `Path.read_bytes()`
(67,1 MB de pico con un paquete de 64 MB) y `package_info()` no copiaba
`metadata.author`, así que el panel de propiedades mostraba `Autor` vacío.
Ahora la cabecera se lee en streaming con el tope `_HEADER_LIMIT` (5,2 KB de
pico con el mismo paquete) y la identidad incluye `author`. Observación: en un
escritorio real (GNOME/KDE) pasar el cursor por un `.asksome` grande y
comprobar que el gestor de archivos no crece en memoria y que el panel de
propiedades muestra autor, publisher y plataforma; repetir con un `.asksome`
instalado desde el menú contextual y con un paquete cifrado. Pruebas:
`tests/test_native_shell.py` (4 casos; tres fallan con el código anterior) y
`tests/test_unreadable_paths.py`. Publicado en `main` en el commit `d1d1db1`.

**R-4f7b2e93** (auditoría interna de la integración de shell, ciclo 398, issue
#219, sin reporte externo) hace que los lanzadores instalados desde un `.mexf`
ejecuten la aplicación real. Antes la asociación de archivos, los
`servicemenus` y el acceso directo quedaban con `Exec=packagemaker …`, un
programa que no existe (código 127), y el lanzador del menú heredaba
`--open-package %f`, así que llegaba al CLI sin archivo. Ahora
`install_plan()`/`install_file()` usan `native_shell.app_command()` por omisión
y sólo sustituyen el ejecutable cuando el comando es de esta aplicación; el
acceso directo arranca la aplicación sin marcadores de campo. Observación: en
un escritorio real (GNOME/KDE), instalar `example.mexf`, abrir un `.iflapp`
desde el menú contextual «Instalar Paquete», comprobar que el acceso directo
del menú arranca la aplicación y que el generador de miniaturas sigue
funcionando; revisar una ruta con espacios y un `.mexf` que declare otro
ejecutable. Pruebas: `tests/test_mexf_shell.py` (3 casos nuevos; fallan con el
código anterior). Publicado en `main` en el commit `6f3c87f`.

**R-2a7c9d54** (auditoría interna de la integración de shell, ciclo 397, issue
#218, sin reporte externo) hace que el doble clic en un `.iflapp`/`.asksome`
abra la aplicación. Antes el `.desktop` entregaba el paquete suelto
(`Exec=<app> %f`) y `argparse` lo tomaba por un subcomando: el doble clic
terminaba con el uso y el código 2. Ahora el `.desktop` pasa
`--open-package %f`, `CLIHandler.parse()` convierte un paquete suelto en esa
acción (cubre los `.desktop` ya instalados) y `openPackageFile` usa
`native_shell.package_summary()`, que lee `.iflapp` y `.asksome`. Observación:
en un escritorio real (GNOME/KDE), doble clic en un `.iflapp` y en un
`.asksome` con la integración recién instalada y con una instalada antes del
cambio; revisar una ruta con espacios, un paquete borrado (debe salir el aviso
de error, no el uso) y que `packagemaker.py notas.txt` siga siendo un error de
uso. Pruebas: `tests/test_native_shell.py` y `tests/test_cli_shell_actions.py`
(5 casos nuevos; fallan con el código anterior). Publicado en `main` en el
commit `9bd6570`.

**R-4a9c7e35** (auditoría interna de la integración de shell, ciclo 396, issue
#217, sin reporte externo) hace que el `.desktop` y el lanzador de miniaturas
usen la orden real de la aplicación. Antes `install_shell_integration()`
escribía `Exec=packagemaker %f` y `python -m lib.native_shell --thumbnail`, que
no existen en un build compilado; `--thumbnail` ni siquiera estaba atendido
(código 2). Ahora `app_command()` resuelve el binario o el intérprete con
`packagemaker.py`, `desktop_exec()` cita las rutas y `packagemaker.py` atiende
`--thumbnail` antes del CLI y del cerrojo. Observación: instalar la integración
en un escritorio real (GNOME/KDE) desde un build compilado y desde el árbol de
fuentes, comprobar que el menú abre la aplicación y que el gestor de archivos
genera la miniatura de un `.iflapp`/`.asksome` con icono; revisar una ruta con
espacios y un `.desktop` sin campo `%f`. Pruebas: `tests/test_native_shell.py`
(5 casos nuevos; fallan con el código anterior). Publicado en `main` en el
commit `d875f25`.

**R-5c7e9a14** (auditoría interna del cargador de idioma, ciclo 395, issue #216,
sin reporte externo) hace que `_load_lang_file()` no memorice un fallo de lectura. Antes
guardaba el diccionario vacío del fallo en `_translation_cache`, así que un
bloqueo transitorio del archivo en la primera llamada dejaba la interfaz, el CLI
y la TUI con la clave cruda hasta reiniciar. Ahora el fallo se recuerda 30 s
(`_CATALOG_RETRY_SECONDS`) para no repetir el aviso en cada `tr()` y después se
vuelve a leer. Observación: arrancar con `lang/es.json` bloqueado (o con el
archivo sustituido a mitad de sesión) y comprobar que la interfaz se recupera
sin reiniciar y que un catálogo ilegible de verdad no inunda la salida; revisar
que el arranque no gana lecturas de catálogo. Pruebas:
`tests/test_local_config_robustness.py::TestLanguageFileShapes` (el caso nuevo
falla con el código anterior) y `tests/test_native_shell.py` (tres pruebas que
sólo pasaban según el orden de la suite). Publicado en `main` en el commit
`42ed570`.

**R-5f8a2c36** (auditoría interna de la integración de shell, ciclo 395, issue
#215, sin reporte externo) hace que `install_plan()` publique el icono declarado en el
`.mexf`. Antes los `.desktop` y el XML de MIME llevaban la ruta relativa del
documento (`Icon=app/app-icon.ico`, `<icon name="app-icon"/>`) y ningún archivo
se copiaba al tema, así que los `.iflapp`/`.asksome`, el lanzador y el tipo MIME
mostraban el icono genérico. Ahora el icono se convierte a PNG de 64 px en
`icons/hicolor/64x64/apps/<id>.png` y las entradas lo referencian por nombre;
`uninstall_plan()` lo retira y `_icon_reference()` cae a
`application-x-executable` cuando el archivo del icono no existe. Observación:
instalar y desinstalar la integración en un escritorio real (GNOME/KDE) y
comprobar que el icono aparece en el gestor de archivos y en el menú de
aplicaciones, que la desinstalación no deja restos y que un `.mexf` sin archivo
de icono sigue instalando sus asociaciones. Pruebas: `tests/test_mexf_shell.py`
(3 casos nuevos; fallan con el código anterior). Publicado en `main` en el
commit `5d085e4`.

**R-9f2b6a31** (auditoría interna del contexto de AIDE, ciclo 394, issue #214,
sin reporte externo) hace que `collect_project_context()` exija `entry.is_file()`
antes de leer. Antes leía toda entrada con sufijo de texto, así que un FIFO con
nombre `notas.txt` bloqueaba `read_text_tolerant()` esperando un escritor que no
llega: el hilo `pm-aide` se quedaba dentro de la lectura y el envío en
«Pensando…» para siempre. Observación: marcar «adjuntar el proyecto» en un
proyecto que contenga un FIFO o un socket con sufijo de texto (en Linux,
`mkfifo notas.txt`) debe enviar el resto del contexto y recibir respuesta;
comprobar que un enlace simbólico a un fichero normal se sigue adjuntando y que
los límites de ficheros, caracteres y entradas no cambian. Pruebas:
`tests/test_aide_backend.py::CollectContextSpecialFilesTest` (4 casos; los dos
del FIFO fallan con el código anterior). Publicado en `main` en el commit
`f0a6c7d`.

**R-7d4b3e91** (auditoría interna del instalador `.asksome`, ciclo 393, sin
reporte externo) hace que `install_asksome()` extraiga el artefacto en un
directorio temporal y sólo sustituya la instalación anterior con
`lib.file_ops.replace_tree()` cuando la extracción terminó. Antes borraba el
destino y lo recreaba **antes** de extraer, así que instalar sin la contraseña
—o con una equivocada— sobre una copia ya instalada dejaba la aplicación vacía
y sin `install.json`: `--list-asksome` decía que no había nada instalado.
Observación: instalar un `.asksome` cifrado con su contraseña, reinstalarlo sin
ella y con una equivocada (debe fallar, avisar y conservar `launcher.py` e
`install.json`), reinstalarlo con la correcta y desinstalarlo; comprobar que no
quedan carpetas `.<app_id>.pm-install-*` ni `.<app_id>.pm-old-*` en la raíz de
instalación. Pruebas: `tests/test_mexf_asksome.py` (3 casos nuevos; dos fallan
con el código anterior). Publicado en `main` en el commit `bd27557`.

**R-2b7f4c19** (auditoría interna del contenedor `.iflapp`, ciclo 392, sin
reporte externo) hace que `verify_iflapp()` compruebe la cola redundante del
contenedor. La cola (`IFLAPPTR` + longitud + cabecera + firma) existe para
recuperar la cabecera cuando la parte delantera se daña, pero quedaba fuera del
digest del payload y del HMAC: un byte cambiado en los últimos KB —o un bloque
añadido al final— pasaba `--verify` con `[OK]`. Ahora `_check_trailer()` exige
que la cola sea copia exacta de la cabecera principal (blob y firma), que el
archivo termine al final de la cola y que no haya bytes entre payload y cola;
si la cabecera delantera está dañada se mantiene la recuperación desde la cola,
cuya firma se sigue comprobando con el HMAC. Observación **completada en el
ciclo 393**: un proyecto de plantilla compilado con FlatCube (21 archivos) y con
BlindCube (21 archivos) se verifica con `[OK]` a través de `--verify`, y las
cinco alteraciones —byte cambiado en el JSON de la cola, byte cambiado en su
firma, byte añadido al final, byte alterado en el payload y archivo truncado en
un byte— fallan con mensaje legible en los dos paquetes. El empaquetador no se
tocó en el ciclo 392, así que los paquetes anteriores tienen la misma
estructura de cola y siguen verificándose. Pruebas:
`tests/test_iflapp_format.py` (4 casos nuevos). Publicado en `main`; queda
cerrado.


**R-8d4a1c62** (auditoría interna de la selección de guiones, ciclo 391,
issue #133) unifica la lectura de `build.scripts` y `--scripts` en
`lib/package_scripts.declared_script_name()`. El build de la GUI/CLI rechazaba
`["demo.py"]` («nombre de script no seguro») porque
`_load_scripts_to_compile()` exigía `script == Path(script).stem`, y compilaba
`updater`, `iflapp_format`, `removeme`, `packagemaker` o una copia
`demo_pmboot` como aplicaciones cuando la lista los declaraba sin sufijo: la
validación vivía sólo en el lector del `config/settings.json` y
`is_infra_script()` compara el nombre con `.py`. Además `--scripts
../fuera` se asignaba después de esa validación y `find_scripts()` compilaba el
guion de fuera del proyecto. Ahora ambos caminos aceptan `demo` y `demo.py`,
rechazan rutas y otros sufijos, omiten los auxiliares con un aviso y fallan si
la declaración sólo tenía auxiliares; el IDE canonicaliza igual a `demo.py`.
Observación: compilar un proyecto de plantilla con
`"build.scripts": ["demo.py"]` desde la GUI y desde `--scripts demo.py`, y
confirmar que `dist/` contiene sólo `demo.pyz`; repetir con
`["demo", "updater"]`, con `--scripts updater` (debe fallar con un error
legible) y con `--scripts ../fuera` (debe rechazarse sin compilar nada).
Pruebas: `tests/test_explicit_build_scripts.py` (3 casos nuevos) y
`tests/test_iflapp_ide.py` (2 casos nuevos); los seis fallan con el código
anterior. Publicado en `main` en el commit `9d4235e` (ciclo 391); la parte
`WIN32: ACCESO DENEGADO` del issue #133 sigue pendiente de evidencia.

**R-3c9f7e21** (auditoría interna de la caché de tipografía, ciclo 390,
issue #213) hace que `data/fonts/.preferred_families.json` se lea con la
codificación real del archivo. Antes `_read_preference_cache()` usaba
`read_text(encoding="utf-8")` y `json.loads`, así que un archivo guardado como
«UTF-8 con BOM» o en «Unicode» (UTF-16) —por ejemplo al copiar `data/` desde
otro equipo o al abrirlo con un editor— lanzaba `ValueError`; el
`except (OSError, ValueError)` lo trataba como caché vacía y
`cached_resolved_family()` devolvía `None`, de modo que el arranque volvía a
enumerar el catálogo de fuentes completo (la fase «fuente» que cuesta hasta
7,19 s en el equipo del issue #134). Ahora usa `read_json_tolerant()`, igual
que los demás almacenes de `data/`. Observación: guardar
`.preferred_families.json` en «Unicode» o como «UTF-8 con BOM» y comprobar que
el siguiente arranque conserva la familia recordada sin volver a enumerar;
repetir con un archivo válido en UTF-8 y confirmar que se sigue reescribiendo
sin BOM. Pruebas: `tests/test_font_startup_caching.py` (2 casos nuevos:
UTF-16 y UTF-8 con BOM; ambos fallan con el código anterior). Publicado en
`main` en el commit `244b982` (ciclo 390).

**R-6e4a1c87** (auditoría interna del almacén de huellas de reportes, ciclo 389,
issue #212) evita que un valor que no es un número detenga la cola de reportes.
`lib/report_queue.py::record_sent()` ordenaba las entradas de
`data/report_sent.json` con `key=lambda kv: kv[1]`, así que un valor guardado
como texto (una fecha, por ejemplo), `null`, una lista o un objeto lanzaba
`TypeError: '<' not supported between instances of 'str' and 'float'`, que el
`except (OSError, ValueError)` no capturaba. `drain()` marca la huella después
de cada envío, así que el vaciado se detenía tras el primero: el reintento del
arranque devolvía `{"sent": 0, "failed": 0}` y la cola no se vaciaba nunca,
`--flush-reports` terminaba con la traza, el botón de reintento no enviaba nada
y el reporte ya enviado se reenviaba en el arranque siguiente. Ahora
`_timestamp()` normaliza cada valor (número o `0.0`), la huella ilegible se
conserva como enviada y el `except` incluye `TypeError`. Observación: con una
`report_sent.json` que contenga un valor en texto, `null`, una lista o un
objeto, vaciar la cola desde el arranque, `--flush-reports` y el botón de la
página de Reportes, y confirmar que se envían todos los pendientes, que no se
duplica ninguno y que el archivo queda con valores numéricos. Pruebas:
`tests/test_report_sent_store_values.py` (3 casos; los 2 primeros fallan con el
código anterior). Publicado en `main` en el commit `4f72feb`.

**R-7a3f9c26** (auditoría interna de la cola de reportes, ciclo 388, issue #211)
hace que `data/report_queue.json` tolere elementos que no son objetos.
`report_queue._read()` sólo comprobaba que la raíz fuera una lista, así que un
elemento como `1`, `"texto"` o `null` hacía que `drain()`, `enqueue()` y
`has_pending()` lanzaran `AttributeError: 'int' object has no attribute 'get'`:
el reintento de los reportes pendientes al arrancar se detenía antes de enviar
nada, no se podía encolar un reporte nuevo y el envío con «adjuntar pendientes»
rompía al componer el texto. `pending()`/`count()` devolvían esos elementos como
si fueran reportes. Ahora `_read()` se queda sólo con los objetos, como ya hacen
`data/pm.data`, el registro de `.asksome` y `aide_history`. Observación: abrir la
página de Reportes y vaciar la cola con una `report_queue.json` que contenga
elementos no-objeto, y confirmar que la aplicación sigue funcionando, que no
aparecen reportes falsos y que se puede encolar uno nuevo. Pruebas:
`tests/test_report_queue_entries.py` (4 casos; los 4 fallan con el código
anterior). Publicado en `main` en el commit `9080a85`.

**R-4e7c1a95** (auditoría interna del contenedor `.iflapp`, ciclo 387,
issue #210) convierte en `IflappError` los fallos del decodificador del payload.
Antes, un contenedor v2 con firma y digest válidos pero payload corrupto
—posible porque la clave HMAC por defecto es pública, así que un tercero o una
versión antigua del empaquetador puede generarlo— hacía que
`read_iflapp_payload()` y `extract_iflapp()` lanzaran `_lzma.LZMAError`
(«Input format not supported by decoder»), `tarfile.ReadError` o
`zipfile.BadZipFile` en la instalación y en el CLI. Ahora `_decompress()` captura
`lzma.LZMAError`/`EOFError`, `extract_iflapp()` captura `tarfile.TarError`
alrededor de la apertura y lectura del TAR, y `_extract_legacy_zip()` y
`list_iflapp()` capturan `zipfile.BadZipFile`; la validación de enlaces y rutas
sigue lanzando `IflappError` y el formato y la API no cambian. Observación:
instalar y abrir con el CLI un `.iflapp` corrupto y un ZIP histórico truncado, y
comprobar que el mensaje dice que el paquete está dañado; repetir con un paquete
válido y confirmar que se extrae igual. Pruebas:
`tests/test_iflapp_corrupt_payload.py` (5 casos; 4 fallan con el código
anterior). `verify_iflapp()` sigue comprobando estructura, digest y firma sin
descomprimir, como documenta su contrato.

**R-2c6f1a84** (auditoría interna del arranque de los backends, ciclo 386,
issue #209) hace que el backend que `pip` acaba de instalar sea importable en la
misma sesión. Antes, si `pip` no podía escribir en el `site-packages` del
intérprete (PEP 668, imagen de sólo lectura, sin permisos) e instalaba en la
carpeta del usuario, esa carpeta quedaba fuera de `sys.path` porque no existía
al arrancar: el build abortaba con «instalado pero no importable» y sólo el
siguiente arranque encontraba Nuitka o PyInstaller. Ahora
`lib/import_paths.py::refresh_after_pip_install()` la añade con
`site.addsitedir()` —respetando `ENABLE_USER_SITE`— e invalida las cachés, y los
tres caminos que instalan y revalidan (`ensure_backend`, `ensure_pyinstaller`,
`ensure_nuitka`) lo llaman antes de comprobar. Observación: en un equipo con el
Python del sistema, borrar `~/.local/lib/pythonX.Y/site-packages` (o usar un
`HOME` vacío) y compilar con Nuitka y con PyInstaller: el primer build debe
instalar y compilar sin reiniciar la aplicación. Pruebas:
`tests/test_backend_install_import_paths.py` (5 casos).

**R-5b8e3a72** (auditoría interna del empaquetador, ciclo 385, issue #208)
impidió que `.git` viaje dentro del paquete. Antes, `.git` era un patrón por
defecto más y una negación del `.gitignore` que casara con él (`!*`, `!.*`,
`!.git`…) lo volvía a incluir, así que el `.iflapp` distribuido llevaba
`.git/HEAD`, `.git/objects/…` y `.git/config` —con la URL remota y su token si
viaja en ella—, cosa que git nunca permite. Ahora `NEVER_PACKAGED_NAMES` y
`_never_packaged()` lo excluyen en `_should_exclude()` y en el `ignore` de la
copia, en la raíz y en cualquier nivel (también el archivo `.git` de un
submódulo), sin tocar el resto de negaciones. Observación: compilar un proyecto
con `.gitignore` = `!*` y comprobar que el paquete conserva `debug.log` y no
lleva nada bajo `.git`; repetir con un `.gitignore` normal (`docs/_build/`,
`!keep.log`) y confirmar que la selección no cambió. Pruebas:
`tests/test_package_gitignore_paths.py` (39 casos, 3 nuevos) y una matriz
diferencial aleatoria contra `git ls-files -o --exclude-standard`.

**R-4c8b9e72** (auditoría interna de la plantilla de proyectos, ciclo 384,
issue #207) hace que el actualizador que viaja dentro de cada paquete exija que
el paquete sea de PackageMaker antes de aplicarlo. Antes
`updater.py --install archivo.zip` (y el mismo camino desde la GUI y desde la
actualización automática) aceptaba cualquier archivo legible y `_apply_tree()`
—que elimina los archivos del destino ausentes en el paquete— vaciaba la
aplicación instalada y aun así imprimía `OK:`. Ahora `install_archive()`
comprueba los marcadores (`details.xml`, `version.res`, `autorun`,
`autorun.bat`, `.storedetail`, `updater.py`, `config/settings.json`) después de
extraer y antes de cerrar la app o crear el destino, igual que la instalación de
PackageMaker desde R-6f8a3d15. Observación: instalar un paquete válido en una
carpeta, instalar encima un ZIP con un solo `otro.txt` y comprobar que devuelve
`ERROR:` sin borrar `details.xml` ni `main.py`; después repetir la actualización
con un paquete real y confirmar que sigue aplicando las diferencias. Pruebas:
`tests/test_template_updater_iflapp.py` (9 casos).

**R-2f8d4a63** (auditoría interna del editor de código, ciclo 383, issue #206)
hace que el editor lea y guarde cada fuente con la codificación que declara. Antes
`EditorWindow.open_file` leía con `read_text_tolerant()` —que deduce la
codificación por el contenido e ignora la cookie PEP 263— y `_write_file`
escribía siempre con `encoding="utf-8"`: un guion en ANSI
(`# -*- coding: cp1252 -*-`) abría el `€` como `U+0080`, al guardarlo sin
cambios pasaba a UTF-8 conservando la cookie (Python lo releía como cp1252 y el
paquete compilaba con «Â€») y con una cookie estricta (`ascii`, `latin-1` ante
un emoji) dejaba de compilar. Ahora los `.py`/`.pyw` se decodifican con
`lib/blindcubeEngine/source_io.read_python_source()`, `_encode_user_text()`
guarda con la codificación declarada y, si el texto no cabe en ella, escribe
UTF-8 reescribiendo la cookie (también en el búfer, con `QTextCursor`), y la
barra de estado muestra la codificación real. Observación: abrir un `.py` en
cp1252 con acentos y un `€`, guardarlo sin cambios y comprobar que el archivo
sigue siendo cp1252 y que `python archivo.py` muestra el texto original.
Pruebas: `tests/test_editor_source_encoding.py` (9 casos).

**R-9b7e2c14** (auditoría interna del registro de instalación de los `.asksome`,
ciclo 382, issue #205) hace que `install.json` se lea con la codificación real
del archivo. Antes `read_record()`, `list_installed()` y `uninstall_asksome()`
usaban `json.loads(path.read_text(encoding="utf-8"))`: un registro guardado como
«UTF-8 con BOM» o en «Unicode» (UTF-16) desaparecía de `--list-asksome`, la
desinstalación dejaba los accesos directos huérfanos y el removedor autónomo
`removeme.py` se negaba a desinstalar su propia carpeta. Ahora los tres lectores
usan `lib.file_ops.read_json_tolerant()` y la plantilla del removedor lleva su
propio `_decode_text()` (BOM de UTF-8/16/32, patrón de NUL y codificación del
sistema). Observación: instalar un `.asksome`, reescribir su `install.json` como
«Unicode» con el Bloc de notas y comprobar que `--list-asksome` sigue mostrando
la app, que `--uninstall-asksome` retira también los accesos directos y que el
`removeme.py` de la carpeta desinstala sin `--force`. Pruebas:
`tests/test_mexf_asksome.py::test_install_record_is_read_with_its_real_encoding`,
`::test_uninstall_removes_shortcuts_when_record_has_bom` y
`::test_generated_removeme_accepts_record_with_bom`.

**R-4d2b9e71** (auditoría interna de los archivos de texto del usuario, ciclo
381, issue #204) hace que el adjunto de la página Reportes y el contexto de AIDE
se lean con la codificación real del archivo. Antes `ReportPage._on_attach_clicked`
y `aide_backend.collect_project_context` usaban
`Path.read_text(encoding="utf-8", errors="replace")`: un `.log`/`.json`/`.txt`
guardado como «Unicode» (UTF-16), «UTF-8 con BOM» o en cp1252 se incrustaba en
el issue de GitHub lleno de NUL y signos de reemplazo, y el modelo de AIDE
recibía los ficheros del proyecto con `\x00` intercalados. Ahora ambas rutas usan
`lib.file_ops.read_text_tolerant()`. Observación: adjuntar un `.log` guardado
como «Unicode» y comprobar que el cuerpo del issue muestra el texto legible sin
NUL; marcar el contexto de AIDE sobre un proyecto con un fichero en UTF-16 y
comprobar que llega decodificado. Pruebas:
`tests/test_report_page_ui.py::test_attachment_is_read_with_its_real_encoding` y
`tests/test_aide_backend.py::CollectContextTest::test_file_in_utf16_is_decoded`.

**R-7f4d2a68** (auditoría interna de la integración de shell, ciclo 380,
issue #203) hace que la integración de shell de Linux respete `XDG_DATA_HOME` y
`XDG_CONFIG_HOME`. Antes `lib/mexf_shell.py`, `lib/native_shell.py`,
`lib/linux_icon_handler.py` y `lib/blindcubeEngine/asksome_installer.py`
escribían siempre en `~/.local/share` y `~/.config`: en un escritorio que
declara esas variables, la asociación de tipo MIME, el acceso directo, los
`servicemenus` de KDE, la miniatura de `.iflapp`/`.asksome`, el icono del
proyecto y las variables de `environment.d` acababan en una carpeta que el
escritorio no lee, así que «Instalar integración de shell» informaba de cada
archivo escrito y no aparecía nada. Ahora `lib/xdg_paths.py` resuelve las dos
variables (descartando valores vacíos o relativos, como pide la especificación)
y mantiene el valor por defecto cuando faltan. Observación: exportar
`XDG_DATA_HOME=/tmp/xdgdata` y ejecutar
`--install-mexf-shell example.mexf`; todos los archivos deben quedar bajo
`/tmp/xdgdata` y `--uninstall-mexf-shell example.mexf` debe retirarlos; repetir
sin las variables y comprobar que vuelven a `~/.local/share`. Pruebas:
`tests/test_xdg_paths.py`.

**R-3a4d9f61** (auditoría interna de los almacenes `data/`, ciclo 379,
issue #202) hace que el estado del vigilante de parches y el informe de
actualización se lean con la codificación real del archivo. Antes
`patch_watch.read_state()` y `update_supervisor.read_report()` usaban
`json.loads(<archivo>.read_text(encoding="utf-8"))`: un `data/patch_state.json`
o un `data/update_report.json` guardado como «Unicode» (UTF-16) o como «UTF-8
con BOM» caía en el `except (OSError, ValueError)` y se trataba como vacío. En
`patch_state.json` era peor porque `write_state()` mezcla sobre `read_state()`:
el siguiente guardado borraba `applied_commit` y `last_check`, así que una
instalación sin `.git` volvía a ofrecer un parche ya aplicado y el intervalo de
consulta se reiniciaba. Ahora los dos usan `read_json_tolerant()`. Observación:
guardar `data/patch_state.json` como «Unicode» con el Bloc de notas y comprobar
que el aviso de parche no se repite y que `applied_commit` se conserva al
actualizar el estado; repetir con «UTF-8 con BOM». Pruebas:
`tests/test_user_store_encoding.py`.

**R-2f8d5a34** (auditoría interna de la búsqueda de proyectos del editor,
ciclo 378, issue #201) hace que `pmCodeEditor.find_flarm_project()` encuentre el
proyecto aunque su `package_config.json` esté guardado como «Unicode» (UTF-16) o
como «UTF-8 con BOM». Antes los dos lectores usaban
`open(..., encoding="utf-8")` + `json.load`, y el `JSONDecodeError` del BOM o el
`UnicodeDecodeError` de UTF-16 —ambos `ValueError`— caían en el
`except (OSError, ValueError)`, así que el proyecto se descartaba en silencio y
el editor no lo encontraba por su título, empresa o id. Ahora usan
`read_json_tolerant()`. Observación: guardar el `package_config.json` de un
proyecto como «Unicode» con el Bloc de notas y comprobar que el editor lo
encuentra por su título; repetir con «UTF-8 con BOM». Pruebas:
`tests/test_startup_corruption_robustness.py`.

**R-3e9a7c15** (auditoría interna del editor de código, ciclo 377, issue #200)
hace que el
editor abra los archivos del usuario con su codificación real. Antes
`EditorWindow.open_file` y los dos lectores de `DiffDialog` usaban
`open(..., encoding="utf-8")`: un `.py` guardado como «UTF-8 con BOM» se cargaba
con `\ufeff` delante y `check_syntax` marcaba un error de sintaxis falso en la
línea 1 aunque el archivo fuera válido, y un archivo en «Unicode» (UTF-16) ni
abría. Ahora los tres usan el helper `_read_user_text()` (que llama a
`read_text_tolerant()` y normaliza los saltos de línea como el modo texto de
`open()`), así que un archivo CRLF no aparece entero cambiado en el diff; al
guardar se sigue escribiendo UTF-8 sin BOM. Observación: abrir en el editor un
`.py` guardado como «UTF-8 con BOM» y comprobar que no se marca ningún error de
sintaxis, y un `.txt` en «Unicode» (UTF-16) que abre con su contenido; comparar
con «Diferencias» un archivo CRLF. Pruebas:
`tests/test_editor_open_encoding.py`.

**R-7b3e9d14** (auditoría interna de los catálogos de idioma, ciclo 376,
issue #199) hace que los catálogos `lang/*.json` se lean con la codificación
real del archivo: `lib/i18n.py::_load_lang_file()` y los cuatro lectores de
`lib/live_i18n.py` usan `read_json_tolerant()` y capturan `(OSError, ValueError)`.
Antes, guardado como «Unicode» (UTF-16) o como «UTF-8 con BOM», el catálogo se
descartaba entero: toda la interfaz —y el CLI y la TUI, que pasan por
`initialize_headless()`— mostraba la clave cruda (`sidebar.create_project`), y
en `live_i18n` el `UnicodeDecodeError` (que es `ValueError`, no
`JSONDecodeError`) escapaba desde `_canonical_keys()` y abortaba la retraducción
en vivo; un catálogo que no fuera un objeto JSON también reventaba con
`AttributeError`. Observación: guardar `lang/es.json` como «Unicode» con el
Bloc de notas y comprobar que la interfaz sigue en español, que
`python packagemaker.py --list-compilers` y la TUI salen traducidos y que
cambiar de idioma en Configuración no lanza ningún error; repetir con «UTF-8
con BOM». Pruebas: `tests/test_language_catalog_encoding.py`.

**R-5e9d1c42** (auditoría interna de los metadatos de la instalación, ciclo 375,
issue #198) hace que el `details.xml` de la propia instalación se lea con su
codificación real. Antes, `lib/cliHandler.py` lo leía en el nivel de módulo con
`open(..., encoding="utf-8")` + `ET.parse`, `lib/app_version.py` con `ET.parse`
y `lib/pm_data.py::_detect_app_version` igual: guardado como «Unicode» (UTF-16),
el `UnicodeDecodeError` al importar `lib.cliHandler` impedía **arrancar la
aplicación** (`--app-version`, cualquier otro argumento y la GUI), la versión
aparecía como `Not available` / `desconocida` y `data/pm.data` guardaba
`readonly.app_version = "0.0.0"`. Ahora los tres usan `read_xml_tolerant()` y
`cliHandler._read_details_version()` devuelve `""` si el archivo es ilegible;
`scripts/ci_build.py::get_metadata()`, que empaqueta la aplicación en el
release, también había quedado con `ET.parse` y ya usa el mismo lector.
Observación: guardar el `details.xml` de la instalación como «Unicode» con el
Bloc de notas y comprobar que la aplicación arranca, que `--app-version` y la
TUI muestran la versión, que Configuración → Acerca de la muestra y que
`data/pm.data` registra la versión real; un `details.xml` corrupto debe seguir
arrancando con la versión vacía («desconocida»). Pruebas:
`tests/test_details_xml_readers_encoding.py`.

**R-4d9f7a23** (auditoría interna de los documentos `.mexf`, ciclo 374,
issue #197) hace que el documento `.mexf` se lea con la codificación real del
archivo: `parse_mexf()`, `detect_mexf_format()`,
`packagemaker._mexf_preview_metadata()` y el cargador del editor usan
`read_text_tolerant()`. Antes usaban `read_text(encoding="utf-8-sig")`, que
acepta el BOM de UTF-8 pero no «Unicode» (UTF-16): un `.mexf` válido guardado
así no se instalaba (`El documento .mexf no está en UTF-8`), la vista previa no
mostraba nombre ni versión, `--compile-mexf` rechazaba el proyecto,
`--shell-plan` y `--debug-mexf` no lo cargaban, `detect_mexf_format()` respondía
`unknown` y el editor ni abría el archivo. Observación: guardar un `.mexf` como
«Unicode» con el Bloc de notas y comprobar que la vista previa muestra sus
metadatos, que se instala, que compila a `.asksome`, que `--shell-plan` lo lee y
que el editor lo abre; un archivo binario debe seguir avisando de formato
desconocido. Pruebas: `tests/test_mexf_document_encoding.py`.

**R-5a8d3e72** (auditoría interna de los metadatos de proyecto, ciclo 373,
issue #196) hace que todos los lectores del `details.xml` de un proyecto lo
decodifiquen con la codificación real del archivo (`lib.file_ops.read_xml_tolerant()`).
Antes usaban `ET.parse`, que resuelve la codificación por los bytes: un archivo
guardado como «Unicode» (UTF-16) conserva la declaración `encoding="utf-8"` de
la plantilla y expat abortaba con «encoding specified in the XML declaration is
incorrect», así que el build se detenía, el IDE, el dashboard y la TUI mostraban
la identidad como `Unknown`, MoonFix lo marcaba como XML corrupto,
`locate_project()` no reconocía el proyecto, el compilador `.mexf` abortaba y el
actualizador no leía la versión instalada. Observación: guardar `details.xml`
como «Unicode» con el Bloc de notas y comprobar que el build arranca, que el IDE
y el dashboard muestran la identidad real, que MoonFix no lo marca como corrupto
y que el actualizador lee la versión; un XML realmente corrupto debe seguir
avisando. Pruebas: `tests/test_details_xml_readers_encoding.py`.

**R-7d4c1a85** (auditoría interna de la configuración de editores, ciclo 372,
issue #195) hace que `get_default_editor()`/`save_default_editor()`
(`lib/.walkcube/editorDetector.py`) lean y escriban el `config/settings.json`
de la aplicación con la codificación real del archivo y de forma atómica. Antes
se leía con `read_text(encoding="utf-8")` capturando sólo
`JSONDecodeError`/`OSError`: con BOM el contenido se descartaba y el guardado
dejaba el archivo sólo con `default_editor`, borrando `BASE_DIR`; en UTF-16 el
`UnicodeDecodeError` escapaba y «Abrir con» ni abría. Ahora un `_load_settings()`
usa `read_json_tolerant()` y la escritura va por `write_json_atomic()`.
Observación: guardar `config/settings.json` como «UTF-8 con BOM» y como
«Unicode» con el Bloc de notas, comprobar que «Abrir con» propone el editor
predeterminado y que elegir otro conserva `BASE_DIR` y las claves propias; un
JSON realmente corrupto debe seguir permitiendo guardar. Pruebas:
`tests/test_config_and_removeme_robustness.py`.

**R-3c7f9a24** (auditoría interna de la configuración local de «Abrir con»,
ciclo 372, issue #194) hace que `ProjectConfig.get_config()` lea
`config/project_config.json` con la codificación real del archivo. Antes se
abría con `open(..., encoding="utf-8")`: el BOM daba `Unexpected UTF-8 BOM
(decode using utf-8-sig)` y UTF-16 `'utf-8' codec can't decode byte 0xff in
position 0`, así que el diálogo olvidaba el editor de todos los proyectos y el
siguiente guardado reescribía el archivo sin las preferencias anteriores. Ahora
se lee con `read_json_tolerant()`. Observación: asignar un editor a dos
proyectos en «Abrir con», guardar `config/project_config.json` como «UTF-8 con
BOM» y como «Unicode» con el Bloc de notas, comprobar que ambos proyectos
recuerdan su editor y que asignar un editor a un tercero conserva las dos
entradas; un JSON realmente corrupto debe seguir cargando la configuración
vacía. Pruebas: `tests/test_local_config_robustness.py`.

**R-2b7e4c18** (auditoría interna de los packs de recursos de MoonFix, ciclo
371, issue #193) hace que `process_ipm_assetpck()` lea el `metadata.json` del
pack con la codificación real del archivo. Antes se abría con
`open(..., encoding="utf-8")`: el BOM daba `Unexpected UTF-8 BOM (decode using
utf-8-sig)` y UTF-16 `'utf-8' codec can't decode byte 0xff in position 0`, así
que un pack válido mostraba «Error de Pack» y no rellenaba ningún campo. Ahora
se lee con `read_json_tolerant()`. Observación: guardar el `metadata.json` de un
`.ipm-assetpck` como «UTF-8 con BOM» y como «Unicode» con el Bloc de notas y
cargarlo en MoonFix; debe rellenar los campos del splash, el logo y el splash
del instalador sin diálogo de error, y un pack con JSON corrupto debe seguir
avisando. Pruebas: `tests/test_moonfix_assets.py`.

**R-4a8d2e93** (auditoría interna de la configuración de proyecto, ciclo 370,
issue #192) hace que los cuatro lectores de `config/settings.json` usen la
codificación real del archivo. Antes se abría con `read_text(encoding=
"utf-8-sig")`, que acepta el BOM pero no «Unicode» (UTF-16): el build se
detenía con `No se pudo leer config/settings.json: 'utf-8' codec can't decode
byte 0xff…`, el IDE compilaba todos los `.py` de la raíz en vez de los
`build.scripts` declarados, MoonFix lo reconstruía desde la plantilla y guardar
la inyección del `.env` sustituía el archivo por `{"environment": …}`, borrando
`build.scripts` y las claves propias. Ahora los cuatro lectores usan
`read_json_tolerant()` y `_persist_env_payload()` avisa y no sobrescribe un
archivo ilegible. Observación: guardar el `config/settings.json` de un proyecto
como «UTF-8 con BOM» y como «Unicode» con el Bloc de notas, compilar con
BlindCube, abrir el IDE (debe compilar sólo el guion declarado) y guardar la
inyección del `.env`; comprobar que el resto de claves sigue ahí y que el
archivo queda en UTF-8 sin BOM. Pruebas:
`tests/test_project_settings_encoding.py`.

**R-8c3a7f12** (auditoría interna de las extensiones del sidebar, ciclo 369,
issue #191) hace que el cargador y el instalador de extensiones lean el
manifiesto `.yaml` con la codificación real del archivo. Antes se abría con
`read_text(encoding="utf-8")`: guardado como «Unicode» (UTF-16) el
`UnicodeDecodeError` —que no es `OSError`— hacía que la instalación terminara
sin mensaje (sólo se capturaba `AddonError`) y que el addon ya instalado
desapareciera del sidebar con un error de códec en `Addon.skipped`; con «UTF-8
con BOM» la copia instalada conservaba el BOM. Ahora los dos lectores usan
`read_text_tolerant()` y la copia instalada queda en UTF-8 sin BOM.
Observación: guardar un manifiesto válido como «UTF-8 con BOM» y como «Unicode»
con el Bloc de notas, instalarlo desde Configuración → Extensiones y comprobar
que aparece en el sidebar y que el archivo instalado no lleva BOM. Pruebas:
`tests/test_addons_engine.py`, `tests/test_addons_install.py`.

**R-9a7d3e61** (auditoría interna de la selección de archivos del paquete,
ciclo 368, issue #190) hace que el empaquetado lea el `.gitignore` con la
codificación real del archivo. Antes se abría con `read_text(encoding="utf-8")`:
guardado como «UTF-8 con BOM» el primer patrón quedaba como `\ufeffsecrets/` y
no casaba, y en «Unicode» (UTF-16) el `UnicodeDecodeError` descartaba todos los
patrones, así que el paquete se llevaba archivos y carpetas que el usuario había
excluido sin avisar. Los `.gitignore` anidados usaban la misma función, así que
el defecto se multiplicaba por carpeta. Ahora el lector usa
`read_text_tolerant()`, que deduce la codificación por el BOM y por el patrón de
NUL. Observación: guardar el `.gitignore` de un proyecto como «UTF-8 con BOM» y
como «Unicode» con el Bloc de notas, compilar con BlindCube y comprobar que el
paquete no lleva nada de lo excluido, también con `.gitignore` anidados.
Pruebas: `tests/test_package_gitignore_paths.py`.

**R-5f2a7b91** (auditoría interna de los almacenes locales del IDE, ciclo 367,
issue #189) hace que el dashboard y el editor lean sus ajustes compartidos
(`data/pmCodeEditor/editor_config.json`) y el registro de Pythons portables
(`data/pmCodeEditor/config.json`) con la codificación real del archivo. Antes se
leían siempre como UTF-8: un archivo guardado por el Bloc de notas como «UTF-8
con BOM» o en «Unicode» (UTF-16) hacía que el dashboard abortara con
`UnicodeDecodeError` —que no es `OSError`—, que guardar los ajustes del editor
fallara y que el gestor de Python portable no cargara sus instalaciones; con
BOM el contenido se descartaba y el siguiente guardado lo sobrescribía con los
valores por defecto, perdiendo los proyectos recientes y el intérprete elegido.
Ahora los cuatro lectores usan `read_json_tolerant()` y el archivo queda en
UTF-8 sin BOM al guardarse. Observación: guardar `editor_config.json` como
«UTF-8 con BOM» y como «Unicode» con el Bloc de notas y comprobar que el panel
«IDE de Proyectos» abre con sus proyectos recientes y su intérprete, que el
editor guarda los ajustes conservando las claves del dashboard y que el gestor
de Python portable lista sus instalaciones. Pruebas:
`tests/test_ide_config_encoding.py`.

**R-4b8e1d37** (auditoría interna de los metadatos de proyecto, ciclo 366,
issue #188) hace que MoonFix repare un `details.xml` guardado como «UTF-8 con
BOM» o «Unicode» (UTF-16). Antes la comparación con la plantilla usaba
`read_text(encoding="utf-8")` y el `UnicodeDecodeError` —que no es `OSError`—
escapaba del `except`: la reparación moría después de crear carpetas y el
archivo quedaba intacto; además `ET.parse(path)` rechazaba el archivo por la
declaración `encoding="utf-8"` y se perdían descripción, año, marca temporal y
etiquetas propias. Ahora el archivo se lee con `read_text_tolerant()` y se
reescribe en UTF-8 sin BOM, y la TUI muestra su contenido. Observación: reparar
con MoonFix (GUI, `--repair-project` y TUI) un proyecto cuyo `details.xml` se
haya guardado con el Bloc de notas como «UTF-8 con BOM» y como «Unicode», y
comprobar que el archivo queda en UTF-8, que conserva la descripción y las
etiquetas propias, que la carpeta no cambia de marca temporal y que el build
sigue leyendo la identidad. Pruebas: `tests/test_details_xml_encoding.py`.

**R-8f4d2a71** (auditoría interna de la instalación de extensiones, ciclo 365,
issue #187) hace que el diálogo «Instalar extensiones MEXF» instale de verdad
la integración de shell que declara el documento. Antes leía el `.mexf` con
`json.load` y sólo contaba sus claves: un `.mexf` canónico (YAML v1) abortaba
con `JSONDecodeError` y un documento JSON anunciaba «instaladas» sin escribir
nada. Ahora usa `lib.mexf_shell.install_file()`, el mismo instalador que
`--install-mexf-shell`, y confirma cuántos archivos escribió o avisa de que el
documento no declara extensiones. Observación: en un equipo de escritorio,
instalar `example.mexf` desde el menú contextual y comprobar que aparecen el
XML de MIME, los accesos y los `servicemenus`, que abrir un `.iflapp` con doble
clic lanza PackageMaker y que el diálogo no confirma nada cuando el documento
no declara secciones de shell. Pruebas: `tests/test_mexf_install_dialog.py`.

**R-7a2c9f53** (auditoría interna de los metadatos de instalación, ciclo 364,
issue #186) hace que el `details.xml` que se fabrica al instalar una carpeta en
Fluthin Apps escape sus valores y lleve la versión canónica. Antes se
interpolaban las cadenas sin escapar, así que una carpeta `Tom & Jerry` o
`A<B.app.…` dejaba el archivo mal formado: el `updater.py` instalado registraba
«No se pudo leer details.xml» y no comprobaba actualizaciones, y MoonFix y el
localizador de proyectos no podían leer su identidad. Además la versión perdía
la marca temporal (`v1.2` en vez de `v1.2-26.12-06.03`), de modo que el
actualizador —que da por al día cuando `remoto == datos["version"]`— ofrecía y
descargaba la misma actualización en cada arranque. El editor `.mexf` tenía el
mismo defecto en `compile_source()`. Observación: instalar desde carpeta un
proyecto cuyo nombre lleve `&` y comprobar que la aplicación arranca, que su
`updater.py` lee la identidad y que la versión coincide con la del repositorio,
también tras actualizar. Pruebas: `tests/test_details_xml_escaping.py`.

**R-3b8e5d14** (auditoría interna de los almacenes locales de usuario, ciclo
363, issue #185) hace que la cola de reportes (`data/report_queue.json`), el
almacén de huellas ya reportadas (`report_sent.json`) y el historial de AIDE
(`data/aide_history.json`) se lean con la codificación real del archivo,
deducida del contenido. Antes se leían siempre como UTF-8: un archivo guardado
por el Bloc de notas como «UTF-8 con BOM» o en «Unicode» (UTF-16) se
descartaba en silencio y el siguiente guardado lo sobrescribía, así que se
perdían los reportes pendientes de envío, un fallo ya reportado volvía a
encolarse y las conversaciones de los demás usuarios del equipo desaparecían al
guardar la del usuario activo. Observación: guardar la cola con reportes
pendientes en Windows con el Bloc de notas en cada una de esas codificaciones y
comprobar que la página de Reportes sigue mostrando el número pendiente, que
«Reintentar» los envía y que el historial de AIDE conserva la conversación.
Pruebas: `tests/test_user_store_encoding.py`.

**R-2e9a7c41** (auditoría interna de la vista previa de extensiones, ciclo 362,
issue #184) hace que `_mexf_preview_metadata()` lea el `.mexf` en su formato
canónico. Antes abría el archivo como JSON y buscaba `name`/`version`/
`description` en la raíz, así que un `.mexf` YAML v1 (el que escribe la propia
aplicación, con los datos en `metadata`) devolvía `None` y el diálogo de
instalación sólo mostraba el nombre del archivo, sin nombre, versión ni
descripción. Observación: instalar una extensión `.mexf` en el equipo del
reporte y comprobar que la línea de detalles aparece con el nombre y la versión
del documento, también con un archivo guardado con BOM. Pruebas:
`tests/test_mexf_preview_metadata.py`.

**R-6e4c1a92** (auditoría interna de la configuración persistente, ciclo 361,
issue #183) hace que `data/pm.data` y el `config/settings.json` legado se lean
con la codificación real del archivo, deducida del contenido. Antes se leían
siempre como UTF-8: un archivo guardado por el Bloc de notas como «UTF-8 con
BOM» respondía `Unexpected UTF-8 BOM` y uno en «Unicode» (UTF-16) lanzaba
`UnicodeDecodeError`, así que la aplicación arrancaba con los valores por
defecto (idioma `es`, carpetas vacías, sin sesión de GitHub) y el siguiente
guardado sobrescribía el archivo del usuario. Observación: editar `data/pm.data`
en Windows con el Bloc de notas en cada una de esas codificaciones y comprobar
que el idioma, las carpetas y la sesión se conservan y que el archivo no se
reescribe con los valores por defecto. Pruebas:
`tests/test_pm_data_encoding.py`.

**R-4d7b1a96** (auditoría interna de la inyección de entorno del build, ciclo
360, issue #182) hace que `parse_env_file()` lea el `.env` del proyecto con la
codificación real del archivo, deducida del contenido. Antes se leía siempre
como UTF-8: un `.env` guardado por el Bloc de notas como «UTF-8 con BOM» dejaba
la primera clave como `\ufeffAPI_URL`, «Unicode» (UTF-16 con BOM) devolvía `{}`
y UTF-16 sin BOM producía claves con `\x00`, así que el paquete arrancaba sin la
configuración. Observación: empaquetar un proyecto con un `.env` guardado en
cada una de esas codificaciones y comprobar que el diálogo muestra las claves
reales y que el payload de `config/settings.json` las conserva. Pruebas:
`tests/test_build_preflight.py::test_parse_env_reads_a_file_saved_with_bom_or_utf16`.

**R-5d9b3e71** (auditoría interna de la integración con el shell, ciclo 359,
issue #180) hace que el generador de miniaturas traduzca las URIs `file://` que
entrega el escritorio antes de leer el paquete. Antes, `_thumbnail_main()` hacía
`Path()` con `%i` y `%o`, `Path("file:///…").is_file()` era falso y el proceso
salía con 1: ningún `.iflapp`/`.asksome` mostraba la vista previa de su icono en
el escritorio. Observación: instalar la integración en un escritorio GNOME o KDE
y comprobar que un paquete con icono muestra su miniatura en el selector de
archivos y en el panel de propiedades. Pruebas:
`tests/test_native_shell.py::test_thumbnail_main_accepts_the_file_uris_of_the_protocol`
y `::test_thumbnail_main_refuses_a_remote_uri`.

**R-1f7c4a28** (auditoría interna de la integración con el shell, ciclo 359,
issue #181) hace que la línea `Exec=` de los `.desktop` quite el `.exe` del
ejecutable aunque vaya entrecomillado, emita `%f` como argumento propio y
entrecomille y escape los argumentos con caracteres reservados. Antes, un
`.mexf` con `'"C:\Program Files\Demo\demo.exe" --open "%1"'` generaba un
lanzador que apuntaba a un archivo inexistente y dejaba el código de campo
dentro de un argumento entrecomillado. Observación: generar el shell de un
`.mexf` con el ejecutable entrecomillado y abrir un archivo asociado desde el
escritorio. Pruebas:
`tests/test_mexf_shell.py::test_desktop_entries_quote_and_strip_a_quoted_windows_executable`
y `::test_desktop_entries_escape_reserved_characters_inside_quotes`.

**R-8c1d4f72** (auditoría interna del compilador `.mexf`, ciclo 358, issue #179)
hace que `merge_documents()` respete la prioridad de `main.mexf` en las
secciones de mapa. Antes, un submódulo con `shortcuts` o `environments` pisaba
las claves de `main.mexf` mediante `dict.update()`, así que el `.asksome` se
generaba con el acceso directo desactivado o con un `APP_HOME` distinto al que
declaraba el documento principal, sin ningún diagnóstico. Ahora el submódulo
sólo rellena las claves nuevas (`setdefault`). Observación: compilar un
proyecto `.mexf` con dos módulos que declaren la misma variable de entorno y
comprobar en el `main.mexf` empaquetado que se aplica el valor de `main.mexf`.
Pruebas:
`tests/test_mexf_asksome.py::test_merge_documents_keeps_main_values_over_submodules`
y `::test_compile_mexf_project_keeps_main_values_over_submodule`.

**R-3f9c7a52** (auditoría interna de las dependencias del build, ciclo 357,
issue #178) hace que `requirement_name()` deduzca el nombre de una referencia
directa del fragmento `#egg=` o del archivo, en vez de devolver `https`/`git`.
Antes, un `requirements.txt` que declaraba PyQt6 por URL de wheel hacía que
`BuildSandbox._venv_has_pyqt6()` no lo reconociera y `_nuitka_arguments()`
retirara `--enable-plugin=pyqt6`: el binario se compilaba sin los plugins de Qt
y fallaba al arrancar con `could not find or load the Qt platform plugin
"xcb"`. Observación: compilar un proyecto real que fije PyQt6 por URL y
comprobar que el binario arranca con su interfaz. Pruebas:
`tests/test_requirement_lines.py::test_requirement_name_reads_direct_references`
y `tests/test_build_sandbox.py::test_pyqt6_declared_by_wheel_url_keeps_the_qt_plugin`.

**R-4e7b9a13** (auditoría de la integración de shell, ciclo 356, issue #177)
hace que el `.reg` de Windows y el XML de `shared-mime-info` del shell declarado
en `.mexf` aplanen los valores de varias líneas y escapen las comillas. Antes,
`_reg_escape()` sólo escapaba `\` y `"` y `_reg_section()` no aplanaba: un
`.mexf` con `description: |` generaba un `.reg` con el valor partido en dos
líneas que `regedit` no podía importar (y con un valor manipulado, claves
adicionales). `render_mime_xml()` usaba `xml.sax.saxutils.escape()`, que no
escapa comillas dentro de atributos, así que `type="application/x-demo"><foo"`
producía un XML mal formado. Observación: comprobar en Windows que
`--install-mexf-shell` con una descripción multilínea genera un `.reg` que
`regedit` importa y que el XML pasa `update-mime-database`. Pruebas:
`tests/test_mexf_shell.py::test_registry_flattens_multiline_values`,
`::test_registry_strips_section_break_from_path`,
`::test_registry_flattens_value_names`,
`::test_mime_xml_flattens_and_quotes_attributes`.

**R-5c7e2b94** (auditoría interna de las dependencias del build, ciclo 355,
issue #176) hace
que un `requirements.txt` con opciones por requisito (`--hash`, el formato de
`pip-compile --generate-hashes` y de `pip download --require-hashes`) llegue a
`pip` como archivo (`-r`) en vez de como una línea aplanada. Antes,
`project_requirements()` devolvía `pkg==1.0     --hash=sha256:…` como un solo
argumento y `pip install` respondía `Invalid requirement`, así que el entorno
aislado se descartaba y el build seguía sin las dependencias del proyecto.
Observación: comprobar en un proyecto real con hashes que el entorno aislado se
crea, instala las dependencias verificando las huellas y que el marcador
`build/pm-sandbox/<backend>/installed.json` guarda la huella del archivo (un
cambio en el archivo vuelve a instalar). Pruebas:
`tests/test_requirement_lines.py::test_requirement_lines_drops_options_that_only_exist_in_a_file`,
`::test_pip_rejects_the_flattened_hash_line_and_accepts_the_file`,
`tests/test_build_sandbox.py::test_prepare_hands_a_hash_pinned_file_to_pip_with_r`,
`::test_hash_pinned_file_changes_invalidate_the_environment_marker`.

**R-4f8c2e91** (auditoría de las dependencias del build, ciclo 354) hace que
el `requirements.txt` del proyecto se decodifique por su contenido
(`decode_requirements_bytes()`: BOM de UTF-32/UTF-8/UTF-16, UTF-16/UTF-32 sin BOM
por el patrón de NUL y, de respaldo, la codificación del sistema). Antes se leía
siempre como UTF-8: un archivo del Bloc de notas en «Unicode» devolvía `()` con
un `UnicodeDecodeError` silencioso y el build se quedaba sin las dependencias
del proyecto; con BOM UTF-8 `pip` abortaba con `Invalid requirement`; y el
editor reescribía el archivo UTF-16 como mojibake al añadir un import detectado.
Observación: comprobar en Windows que un proyecto cuyo `requirements.txt` esté
guardado como «Unicode»/UTF-16 crea el venv aislado, instala las dependencias y
que, al abrir el guion en el editor, el archivo conserva sus líneas (contenido
normalizado a UTF-8). Pruebas:
`tests/test_requirement_lines.py::test_project_requirements_reads_utf16_and_bom_files`,
`::test_decode_reads_what_notepad_saves_as_unicode`,
`::test_decode_guesses_utf16_without_bom_by_the_nul_pattern` y
`tests/test_requirements_merge.py::test_write_requirements_preserves_a_utf16_file`;
los dos primeros fallan con el código anterior.

**R-7c1e5b42** (auditoría de los iconos del proyecto, ciclo 353) hace que
`apply_project_icon()` regenere `app/app-icon.png` en Linux cuando el icono
aplicado es un `.ico`, aunque el PNG que hubiera fuese válido. Antes sólo se
regeneraba si el PNG no era un PNG de verdad, así que un proyecto con un
`app-icon.png` válido del icono anterior (MoonFix aplicado antes con un PNG o un
logo, proyecto creado en Windows y retomado en Linux) conservaba el PNG viejo:
en Linux ese archivo gana sobre el `.ico` y la ventana, el menú de aplicaciones
y el lanzador seguían mostrando el icono anterior aunque la operación devolviera
`True`. Observación: comprobar en un equipo Linux que, al aplicar un `.ico`
sobre un proyecto que ya tenía icono, la ventana y el menú de aplicaciones
muestran el icono nuevo
(`tests/test_linux_icon_png_conversion.py::test_apply_project_icon_refreshes_a_valid_but_stale_png`;
falla con el código anterior).

**R-2a7f5c93** (auditoría de las dependencias del build, ciclo 352) hace que el
entorno aislado entienda las dos reglas de `pip` que faltaban en
`lib/requirement_lines.py`: una línea que acaba en `\` continúa en la siguiente
(`join_continuations()`) y varias opciones pueden compartir línea, cada una con
su valor (`_split_options()`). Antes, la barra invertida viajaba dentro del
requisito (`Invalid requirement`) y `-r base.txt -c constraints.txt` dejaba la
ruta como `base.txt -c constraints.txt` (`Could not open requirements file`), así
que el build avisaba `Entorno aislado no disponible` y compilaba sin las
dependencias del proyecto. Observación: comprobar con un proyecto real cuyo
`requirements.txt` use líneas continuadas o agrupe opciones que el build crea el
venv, instala las dependencias y no imprime el aviso del entorno aislado
(`tests/test_requirement_lines.py::test_several_options_on_one_line_are_split_like_pip`,
`::test_continued_option_line_is_joined_like_pip`,
`::test_continued_requirement_line_is_joined_like_pip`,
`::test_quoted_option_value_with_spaces_is_kept_whole`;
`tests/test_build_sandbox.py::test_project_requirements_splits_several_options_on_one_line`,
`::test_project_requirements_joins_continued_lines`; los seis fallan con el
código anterior).

**R-9a4c7b28** (auditoría de las dependencias del build, ciclo 351) hace que el
entorno aislado reciba las líneas del `requirements.txt` ya limpias. Antes, un
comentario al final de la línea (`PyQt6==6.7.0  # ventana`) llegaba literal a
`pip install`, que abortaba con `Invalid requirement`: el build avisaba
`Entorno aislado no disponible` y seguía con el backend embebido y sin las
dependencias del proyecto. Las rutas de `-r`/`-e` se resolvían desde la carpeta
de PackageMaker en vez de la del proyecto, y `PyQt6~=…`, `PyQt6[Qt6]` o
`PyQt6; python_version …` no se reconocían como PyQt6, así que se perdía el
plugin de Qt de Nuitka. `lib/requirement_lines.py` centraliza la limpieza.
Observación: comprobar con un proyecto real cuyo `requirements.txt` lleve
comentarios en línea, `-r` y `-e` que el build crea el venv, instala las
dependencias y no imprime el aviso del entorno aislado
(`tests/test_requirement_lines.py`; `tests/test_build_sandbox.py::test_project_requirements_cleans_inline_comments`,
`::test_project_requirements_resolves_option_paths_against_the_project`,
`::test_prepare_installs_requirements_with_inline_comments`;
`tests/test_engine_isolation.py::test_project_requirements_with_inline_comments_reach_pip_clean`;
los cuatro últimos fallan con el código anterior).

**R-4b7e2a93** (auditoría del CLI, ciclo 350) hace que `--inspect-json` y
`--verify-json` acepten la ruta del paquete, la forma que muestran el README y
tres skills (`--verify-json dist/<archivo>.iflapp`). El flag era `store_true`,
así que la ruta caía en el subcomando posicional y argparse abortaba con
`invalid choice` y código 2; la única forma válida (`--verify <archivo>
--verify-json`) no estaba documentada. Con `nargs="?"` y `const=True` funcionan
las dos formas, y el flag suelto sigue avisando de que necesita su acción
(`PATH_MODIFIERS`). Observación: probar los guiones de shell y los menús
contextuales que llaman al CLI por si dependían del orden anterior
(`tests/test_cli_verify.py::VerifyDispatchTests::test_verify_json_accepts_the_package_path_as_documented`,
`::test_inspect_json_accepts_the_package_path_as_documented`; ambos fallan con
el código anterior).

**R-3a9f6d21** (auditoría del saneado de reportes, ciclo 350) añade a
`_BARE_TOKEN_RE` cinco credenciales que se publicaban intactas en el issue, en
la telemetría y en el contexto de AIDE: el token de un bot de Telegram
(`<id>:<35 caracteres>`), una URL de webhook de Discord
(`/api/webhooks/<id>/<token>`), una clave de SendGrid (`SG.…`), un token de
DigitalOcean (`dop_v1_…`) y un token OAuth de Google (`ya29.…`). Observación:
comprobar que un reporte real con un `config/settings.json` que contenga uno de
esos valores sale con `<redacted>` y que no se redactan de más los
identificadores que se parecen (`12:34:56`, `SKU-1234`,
`discord.com/channels/…`) (`tests/test_error_reporter.py::test_sanitize_redacts_tokens_whose_format_has_no_key_name`,
`::test_sanitize_preserves_identifiers_that_only_look_like_tokens`).

**R-6b8f1c93** (auditoría del descubrimiento de guiones, ciclo 349) deja fuera
de la compilación las copias `<guion>_pmboot.py` que escribe la inyección del
bootloader. Son temporales que `cleanup_injected_copy()` borra al terminar, pero
un build interrumpido las deja en el proyecto; hasta ahora se compilaban como
aplicaciones y el `.iflapp` llevaba un `updater_pmboot.pyz` inútil (el reporte
del issue #133 menciona ese archivo). `is_generated_script()` reconoce el
sufijo reservado e `is_infra_script()` lo incluye, así que la GUI
(`FlangCompiler.find_scripts`), el IDE/CLI y la lista explícita de `--scripts`
comparten el criterio. Observación: comprobar con un proyecto que conserve un
`updater_pmboot.py` que el build produce sólo el binario de la aplicación y que
el `.iflapp` no contiene rutas `pmboot`
(`tests/test_build_infra_scripts.py::test_leftover_bootloader_copy_is_not_compiled`,
`::test_ide_scan_skips_leftover_bootloader_copy`,
`::test_bootloader_copies_count_as_infra_scripts`; los tres fallan con el
código anterior).

**R-7f2a9c41** (auditoría de la ruta de envío de AIDE, ciclo 348) acota la
conversación que viaja en cada consulta con `aide_backend.trim_history()`
(`MAX_HISTORY_TURNS = 20`, `MAX_HISTORY_CHARS = 24 000`). Antes el prompt
incluía todos los turnos de la sesión: 300 turnos daban 913 715 caracteres
(~228 000 tokens) y hasta el historial guardado al máximo llegaba a 800 000
caracteres. Se conserva siempre el turno más nuevo. Pruebas:
`tests/test_aide_backend.py::HistoryBudgetTest` (5 casos). Publicado en `main`
en el ciclo 348 (issue #169); queda en observación por si aparece una
conversación que necesitara más contexto del que ahora se envía. El issue #88
(congelación de AIDE) sigue abierto: esto elimina una causa de peticiones
desmedidas, no la congelación completa.

**R-5b9c3e74** (auditoría de `lib/project_diagnostics.py`, ciclo 347) hace que
el diagnóstico previo de MoonFix acepte el icono `app/app-icon.png`. Antes sólo
miraba `app/app-icon.ico`, así que un proyecto Linux sano —el PNG es el icono
que usa el paquete en esa plataforma— recibía la incidencia `missing_icon`, que
obliga a abrir el asistente, y el aviso «el proyecto ya está optimizado» nunca
aparecía. Los nombres válidos viven ahora en
`lib.project_icon.PROJECT_ICON_NAMES` con el buscador `find_project_icon()`; una
carpeta llamada `app-icon.ico` ya no cuenta como icono. Observación: comprobar
que un proyecto con sólo `app/app-icon.png` sale como sano en MoonFix y que uno
sin ningún icono sigue ofreciendo repararlo
(`tests/test_project_diagnostics.py::test_png_icon_only_is_a_healthy_project`,
`::test_icon_directory_does_not_count_as_icon`,
`::test_missing_icon_triggers_wizard`,
`tests/test_project_icon.py::FindProjectIconTests`; el primero falla con el
código anterior).

**R-2f5b8d71** (auditoría de `lib/mexf_compiler.py`, ciclo 346) hace que los
envoltorios de `--mexf-wrappers` (`*.check-syntax.py` y `*.check-env.py`) se
puedan ejecutar junto al `.asksome`, en cualquier carpeta. Antes importaban
`lib.blindcubeEngine.asksome_format` y fallaban con `ModuleNotFoundError: No
module named 'lib'` fuera del árbol de PackageMaker; ahora llevan su propia
verificación con la biblioteca estándar (magic, tamaño de cabecera, JSON,
SHA-256 del payload y HMAC-SHA256 de la firma) y rechazan un artefacto
manipulado con código 1. Observación: comprobar que un build con
`--mexf-wrappers` produce envoltorios que arrancan en una carpeta limpia y que
un `.asksome` alterado se rechaza
(`tests/test_mexf_asksome.py::test_syntax_wrapper_runs_against_valid_artifact`,
`::test_env_wrapper_runs_next_to_the_artifact_without_package_maker`,
`::test_wrappers_are_self_contained`,
`::test_wrappers_reject_a_tampered_artifact`; los cuatro fallan con el código
anterior).

**R-2b4c8e61** (auditoría de `lib/github_issue_reporter.py`, ciclo 344) evita
que el cuerpo del issue que publica la aplicación se rompa o supere el límite de
GitHub. Un adjunto o una traza con su propio bloque ` ``` ` cerraban la cerca
antes de tiempo (el resto se pintaba como Markdown) y cinco adjuntos largos
pasaban de los 65 536 caracteres que admite GitHub, que respondía 422 «Body is
too long»: el reporte no se creaba y se reintentaba desde la cola. Ahora la
cerca es más larga que cualquier tramo de acentos graves del contenido y los
adjuntos se recortan dentro del presupuesto del cuerpo. Observación: vigilar que
un reporte normal se publique con su adjunto completo y que uno muy largo avise
del recorte en vez de fallar (`tests/test_report_body_fences.py`, 8 casos; 5
fallan con el código anterior).

**R-3f7c1a92** (auditoría de `lib/blindcubeEngine/compilers.py`, ciclo 336)
hace que el backend `zipapp` pueda empaquetar un guion llamado `__main__.py`.
El lanzador que añadía `zipapp` reemplazaba al guion y el módulo se importaba a
sí mismo (`RecursionError`), o `zipapp` rechazaba el punto de entrada
(«Cannot specify entry point if the source has __main__.py»); además, un guion
con `main()` sin el guard `if __name__ == '__main__'` no lo ejecutaba porque el
lanzador usaba sólo `runpy.run_module(...)`. Ahora el guion se aparta a un
módulo seguro (`_pm_entry`) y el lanzador llama a `main()` cuando existe. Es el
backend de reserva, siempre disponible, así que conviene vigilar que un build
`zipapp` normal siga arrancando y que un proyecto con su propio `__main__.py`
auxiliar no pierda ese archivo del `.pyz`
(`tests/test_zipapp_packaging.py::ZipappEntryNameTests`, 4 casos; los cuatro
fallan con el código anterior).

**R-4c1f9e27** (auditoría del envío de AIDE, ciclo 335) acota la espera del
envío a lo que promete su `timeout`. El `timeout` se aplicaba a cada tramo por
separado (arranque del SDK, catálogo de modelos, creación de sesión y envío) y
el bucle de reintento repite sesión y envío por cada modelo candidato, así que
la espera visible era la suma: con un SDK que tarda 0,18 s en cada paso y
`timeout=0,2` el envío tardaba 0,72 s (3,6 veces) y con los tres modelos de
respaldo podía pasar de los veinte minutos. Ahora `_ask_copilot()` calcula un
único `deadline` y cada paso espera sólo lo que queda (`_budget()`); el
catálogo tiene un tope propio de 5 s y nunca más de la mitad del presupuesto.
Observación por ser el síntoma «congelación al enviar» del issue #88: vigilar
que un envío normal (respuesta en decenas de segundos) siga llegando completo y
que un servicio que no responde corte dentro del tiempo configurado
(`tests/test_aide_backend.py::SendPathTimeoutTest`, 6 casos; el del presupuesto
compartido falla con el código anterior).

**R-8c4e2f17** (auditoría de `lib/single_instance.py`, ciclo 334) impide que la
guarda de instancia única se parta en dos al liberar el cerrojo. `release()`
cerraba el descriptor y borraba el archivo; otra instancia que ya lo hubiera
abierto podía bloquear el inodo borrado y una tercera creaba un archivo nuevo
con el mismo nombre y también se consideraba dueña (reproducido con el código
real: dos `acquired=True`). Ahora el archivo se conserva y sólo cambia el
bloqueo, así que el kernel sigue siendo la única autoridad. Observación por
afectar a los datos del usuario (dos ventanas comparten `data/pm.data` y la
carpeta de build): vigilar que un segundo arranque siga trayendo al frente la
ventana viva y que no queden cerrojos que impidan abrir la app
(`tests/test_single_instance.py`, 12 casos incluido el nuevo; el caso del
archivo abierto antes del cierre falla con el código anterior).

**R-4b7e1d92** (auditoría de `lib/coreUpdater/`, ciclo 333) hace que el
updater aplique la actualización sobre la instalación y no sobre el directorio
de trabajo. `InstallerWorker` aplicaba con
`update_supervisor.apply_tree(ext_dir, os.getcwd())`, descargaba en
`pending_update.zip`/`update_temp_extracted` dentro de esa carpeta y
`update_app()` leía `details.xml` relativo; el respaldo `.iflapp` instalaba en
`os.getcwd()`. Lanzado desde otra carpeta, el paquete se aplicaba encima de los
archivos del usuario (en la reproducción desaparecieron `notas.txt` y el
`details.xml` ajeno, la app siguió con la versión vieja y el updater informó
`+2 ~0 -3`) y sin un `details.xml` ajeno la actualización no se aplicaba nunca.
Ahora `install_root()` fija la raíz (carpeta del ejecutable en PyInstaller y
Nuitka, raíz del repositorio desde el código, `PM_INSTALL_ROOT` para
instalaciones portátiles), `XML_PATH`/`LOG_PATH` son absolutos, el worker
recibe `target` y usa un temporal único que borra en un `finally`, y el reinicio
relanza la instalación. Observación por ser una pérdida de datos del usuario:
vigilar que una actualización lanzada desde otro directorio de trabajo siga
aplicándose sobre la instalación y que `data/` se conserve
(`tests/test_updater_install_root.py`, 8 casos; el del worker deja la carpeta
del usuario vacía de sus archivos con el código anterior).

**R-6f8a3d15** (auditoría de `lib/coreUpdater/workers.py`, ciclo 332) impide que
instalar un archivo que no es una app vacíe la instalación existente. El worker
extraía el paquete y lo aplicaba con `update_supervisor.apply_tree`, que elimina
los archivos del destino ausentes en el paquete, sin comprobar que lo extraído
fuera una aplicación: un ZIP legible renombrado a `.iflapp` borraba el lanzador,
`details.xml` y los archivos del usuario en la raíz de la app, y aun así
informaba «Instalación completada»; en un destino nuevo dejaba una carpeta con
un archivo suelto. Ahora `looks_like_package()` exige al menos un archivo propio
de una app (`details.xml`, `version.res`, `autorun`, `autorun.bat`,
`.storedetail`, `updater.py` o `config/settings.json`), la validación ocurre
antes de crear el destino y, si no es un paquete, no se toca nada. Observación
por ser una pérdida de datos del usuario: vigilar que instalar y actualizar un
`.iflapp` canónico siga sustituyendo la versión anterior y conservando `data/`
(`tests/test_install_package_validation.py`, 5 casos; los dos del archivo ajeno
dejan la app sin archivos con el código anterior).

**R-4c9d2e71** (auditoría de `lib/coreUpdater/installer.py`, ciclo 331) impide
que instalar un paquete aplique su contenido fuera de Fluthin Apps. El destino
salía del nombre del archivo sin comprobarlo: `Path("...iflapp").stem` es `".."`
y `Path("..iflapp").stem` es `"."`, así que el paquete se aplicaba sobre la
carpeta padre de Fluthin Apps (`Documents`) o sobre la propia carpeta de apps, y
`apply_tree()` —que elimina los archivos ausentes en el paquete— borraba los
documentos del usuario o los archivos de otras apps mientras informaba
«Instalación completada». Ahora `_destination_name()` sólo acepta un componente
de ruta seguro y `install_iflapp_to_apps()` rechaza el paquete con un motivo
claro sin tocar nada; `install_folder_to_apps()` usa el nombre resuelto de la
carpeta. Observación por ser una pérdida de datos del usuario: vigilar que
instalar un `.iflapp` canónico y una carpeta de proyecto sigan creando su carpeta
en Fluthin Apps (`tests/test_install_destination_name.py`, 5 casos; los dos del
nombre del paquete dejan al usuario sin datos con el código anterior).

**R-4b8e2f61** (auditoría de `lib/file_ops.py::replace_tree`, issue #155,
ciclo 330) hace que un intercambio fallido al instalar una app no borre la
instalación anterior. `replace_tree()` copiaba a un directorio hermano, borraba
el destino y sólo después renombraba la copia: si el intercambio fallaba
(destino bloqueado, permisos del padre, corte del proceso), la app instalada ya
no existía y `install_folder_to_apps()` devolvía `False` sin ninguna versión
disponible. Ahora la instalación anterior se aparta con un renombrado
(`.<nombre>.pm-old-<token>`), se intercambia la copia y sólo entonces se borra el
respaldo; si el intercambio falla, el respaldo vuelve a su sitio y, si tampoco se
puede devolver, se conserva en el respaldo en vez de perderse. Observación por
ser una pérdida de datos del usuario: vigilar que instalar una carpeta de app y
actualizar sigan sustituyendo la versión anterior sin dejar respaldos
(`tests/test_file_ops_replace_tree.py`, 6 casos; los dos de fallo dejan el
destino borrado con el código anterior).

**R-6a9c2e54** (auditoría de `lib/blindcubeEngine/asksome_installer.py`, issue
#154, ciclo 329) impide que una copia del removedor `removeme.py` borre la
carpeta desde la que se ejecuta. `_install_dir()` devolvía el directorio del
script y `_remove()` borraba ese árbol sin comprobar que fuera la instalación de
esta app, así que copiar el removedor a `documentos/` y ejecutarlo eliminaba
`documentos/` con todo su contenido y salía con código 0. Ahora
`_is_install_dir()` exige `install.json` en la carpeta, `app_id` coincidente e
`install_dir` resolviendo a esa misma carpeta; si no se cumple no borra, explica
el motivo y sale con 2, y `--force` cubre una instalación movida o con el
registro perdido. Observación por ser una pérdida de datos del usuario: vigilar
que la desinstalación normal y el removedor nativo sigan funcionando
(`tests/test_mexf_asksome.py`, cuatro casos nuevos que fallan con el código
anterior; `tests/test_config_and_removeme_robustness.py` cubre el registro
corrupto).

**R-9c4f1a76** (auditoría de `lib/python_portable_manager.py`, issue #153, ciclo
328) impide que una ruta de `data/pmCodeEditor/config.json` dirija un borrado
recursivo fuera de `python/`. `uninstall_version()` borraba `install.path` sin
comprobar su origen, así que una entrada apuntada a una carpeta del usuario la
eliminaba con todo su contenido y anunciaba «Python X desinstalado». Ahora
`_is_managed_path()` exige que la ruta resuelta esté dentro de `python_dir` y no
sea la raíz gestionada; `_load_config()` descarta esas entradas y
`uninstall_version()` vuelve a comprobarlo antes de borrar. Observación por ser
una pérdida de datos del usuario: vigilar que ninguna instalación legítima deje
de listarse (`tests/test_python_portable_uninstall.py::UnmanagedRecordTests`,
5 casos; los 4 de la fuga fallan con el código anterior).

**R-5f1c8a42** (auditoría de `lib/blindcubeEngine/iflapp_format.py`, ciclo 326)
hace que `sniff_format()` reconozca un `.iflapp` con la cabecera delantera
dañada. Buscaba la cola redundante en una ventana fija de los últimos 256 bytes,
pero el marcador `IFLAPPTR` queda `header_len + 68` bytes antes del final y la
cabecera está alineada a 4 KiB, así que nunca entraba: el build, el actualizador,
el dropper y la ficha del proyecto daban el paquete por desconocido mientras
`read_iflapp_header()` y `verify_iflapp()` lo leían y aprobaban. Además, un
archivo cualquiera con esos bytes cerca del final se anunciaba como contenedor
v2. Ahora usa `_read_trailer()`, la búsqueda validada del lector. No requiere
observación: los dos casos nuevos fallan con el código anterior
(`tests/test_iflapp_format.py`).

**R-3c7b9e42** (auditoría del blindaje, ciclo 323) hace que los manifiestos de
`checksum` e `integrity` no se describan a sí mismos. `integrity` escribía
`.iflapp.integrity` dentro de la carpeta del paquete y lo incluía en la
enumeración, así que al volver a aplicarlo su entrada llevaba el digest que el
archivo tenía antes de reescribirse y la raíz Merkle cambiaba sin que cambiara
ningún archivo; `checksum` hacía lo mismo con una salida dentro del árbol.
Además `apply_all()` ejecuta ahora `integrity` antes que `checksum`, de modo que
el manifiesto de digests cubre también el de integridad y dos builds idénticos
sobre la misma carpeta dejan los mismos manifiestos. `integrity` hashea por
bloques de 1 MiB en vez de cargar cada archivo entero en memoria. No requiere
observación: los casos nuevos fallan con el código anterior
(`tests/test_hardening.py`).

**R-9f4a2c71** (auditoría del blindaje, issue #148, ciclo 317) hace que el
guardián `anti-debug` se inserte después del docstring, de los imports de
`from __future__` y del bloque de comentarios inicial. Antes se anteponía al
archivo entero, así que un guion con `from __future__ import annotations` dejaba
de compilar y una fuente cp1252 perdía su cookie de codificación en las dos
primeras líneas. Ahora la cookie, el docstring y los futuros conservan su
posición; el guardián es ASCII y el guion se codifica antes de escribirlo, así
que una fuente `ascii` tampoco se corrompe; una fuente no analizable se informa
sin escribir el archivo. No requiere observación: los casos nuevos fallan con
el código anterior (`tests/test_hardening.py`).

**R-6f2b8d94** (auditoría de `lib/file_ops.py`, issue #146, ciclo 316) hace que
`copy_tree()` vuelva a reintentar los bloqueos transitorios. `shutil.copytree()`
guarda cada fallo como texto dentro de `shutil.Error`, así que
`is_file_lock_error(why)` nunca reconocía el bloqueo y `_retry` se rendía en el
primer intento; en Windows, `BuildThread` sólo registraba un `[WARN]` y el
paquete salía sin la carpeta. Ahora la copia usa una `copy_function` propia que
conserva el `OSError` original. No requiere observación: el caso nuevo falla con
el código anterior (`tests/test_engine_isolation.py`).

**R-8e4a1c73** (auditoría del contenedor `.iflapp`, issue #147, ciclo 316) hace
que la cabecera redundante del final se encuentre de verdad. `_read_trailer()`
sólo miraba los últimos 256 bytes, pero con `HEADER_ALIGN = 4096` el magic queda
a más de 4 KiB del final, así que un paquete con la cabecera delantera dañada
no se podía recuperar. Ahora busca hacia atrás por bloques y valida que la
longitud encaje con el final del archivo. No requiere observación: los dos casos
nuevos fallan con el código anterior (`tests/test_iflapp_format.py`).

**R-5a8d3f72** (auditoría de la cola de reportes, issue #144, ciclo 315) hace que
`report_queue.drain()` no vacíe la cola antes de enviar. Vaciaba
`data/report_queue.json` con `take_all()` y sólo reescribía los fallos al
final, así que un cierre de la ventana a mitad del reintento del arranque
(hilo daemon) perdía los reportes pendientes sin publicarlos. Ahora cada entrada
se retira tras su envío, las que fallan se quedan donde estaban y las que
llegan durante el envío se conservan; un `_DRAIN_LOCK` no bloqueante evita que
dos hilos publiquen el mismo issue y una huella ya marcada no se reenvía. No
requiere observación: el resultado es determinista y los tres casos nuevos
fallan con el código anterior (`tests/test_report_flush.py`).

**R-8c1d4f63** (auditoría del diagnóstico de proyectos, issue #145, ciclo 315) hace que
MoonFix detecte el sufijo `-AlphaCube` en la versión. La lista de marcadores
prohibidos omitía esa plataforma, así que un proyecto con
`<version>1.0.0-AlphaCube</version>` pasaba el diagnóstico como sano y no se
normalizaba. La lista sale ahora de `ProjectNameFormatter.ALLOWED_PLATFORMS`.
No requiere observación: el caso nuevo falla con el código anterior
(`tests/test_project_diagnostics.py`).

**R-3e5a7c81** (auditoría de AIDE, ciclo 314) hace que una espera de AIDE nunca
se quede sin respuesta cuando el sistema no puede crear el hilo. En un equipo
con poca memoria `Thread.start()` puede fallar con `RuntimeError: can't start
new thread`; la excepción salía del slot de la GUI, `AidePage._busy` seguía en
`True` y el botón mostraba «Cancelar» sin consulta en vuelo. Ahora `ask_async()`
entrega un `Answer` de error por `on_done`, `models_async()` se queda sin
catálogo sin romper la página, y `_ask_copilot()` cierra el cliente del SDK
aunque `client.start()` agote su tiempo límite. No requiere observación: el
resultado es determinista y los tres casos nuevos fallan con el código anterior
(`tests/test_aide_backend.py`).

**R-5d9b2f64** (auditoría del IDE, ciclo 314) hace que una carpeta de proyecto
ilegible sea un error y no un proyecto vacío. `scan_project()` comprobaba
`is_dir()` pero nunca abría la raíz; una carpeta con `chmod 000` o una unidad de
red caída se describía con código 0 y «Faltan details.xml,
config/settings.json», y el IDE cargaba ese proyecto fantasma. Ahora abre la
raíz con `os.scandir()` y convierte el `OSError` en `FileNotFoundError` con el
motivo; los subdirectorios ilegibles siguen siendo tolerantes. No requiere
observación: el resultado es determinista y el caso nuevo falla con el código
anterior (`tests/test_iflapp_ide.py`).

**R-4b8c1e72** (auditoría de AIDE, ciclo 312) hace que el historial de AIDE
siga a la cuenta activa. La página se construye una sola vez y cargaba el
historial en el constructor; tras cerrar sesión o entrar con otra cuenta seguía
mostrando la conversación anterior y el siguiente turno la guardaba bajo la
clave del usuario nuevo (`load_history("bob")` devolvía los turnos de `alice`).
Ahora `AidePage` recuerda la cuenta con la que cargó el historial y
`sync_identity()` recarga la conversación al mostrar la página, antes de enviar
y desde `_refresh_github_card()`; con una consulta en vuelo no toca nada, un
turno que termina después de cambiar de sesión no se persiste, y «Nueva
conversación» borra la cuenta que está en pantalla. No requiere observación: el
resultado es determinista y los seis casos nuevos fallan con el código anterior
(`tests/test_aide_history_identity.py`).

**R-2f8c6d14** (auditoría de MoonFix, ciclo 311) hace que la reparación use el
nombre canónico de la carpeta cuando `details.xml` no se puede leer. El CLI sólo
consultaba `parse_project_folder()` si el archivo **no existía**: con un
`details.xml` truncado avisaba del `ParseError` y abortaba con «falta
details.xml y la carpeta no sigue la ley de nombres», aunque la carpeta fuese
canónica y el archivo fuese el que la reparación reconstruye. El asistente de la
GUI reparaba con los valores por defecto (`publisher="influent"`, `app` = nombre
completo de la carpeta, plataforma `Knosthalij`), y un proyecto Linux sin
`<platform>` también acababa marcado como Windows porque
`normalize_platform("")` devuelve `Knosthalij`. Ahora la identidad de la carpeta
se usa cuando el archivo falta o no se puede leer, un `details.xml` legible
manda, y sin plataforma declarada decide el sistema. No requiere observación: el
resultado es determinista y los tres casos de identidad nuevos fallan con el
código anterior (`tests/test_moonfix_corrupt_details.py`,
`tests/test_gui_moonfix_corrupt_details.py`).

**R-7c4a1e93** (auditoría interna del saneado, a partir de los issues #88 y
#136, ciclo 305) hace que los tokens de otros proveedores y los JWT se oculten
en los reportes y en el contexto de AIDE. `redact_secrets()` sólo reconocía
tokens sueltos de GitHub, así que `xoxb-…` (Slack), `AIza…` (Google),
`glpat-…` (GitLab), `npm_…`, `hf_…` (Hugging Face), `sk-…`/`sk-ant-…`
(OpenAI/Anthropic), `sk_live_…`/`rk_live_…` (Stripe) y los JWT se publicaban
intactos; un JSON con `"private_key": "MIIE…"` tampoco se ocultaba porque la
clave no estaba en la lista. Ahora `_BARE_TOKEN_RE` cubre los ocho prefijos con
los límites de longitud de cada formato, `_JWT_RE` reconoce las tres partes en
base64url y `private_key` entra en `_SECRET_RE`. Las palabras que sólo se
parecen a un token (`scikit-learn`, `sk-learn`, `npm install`, `AIza` suelto)
se conservan. No requiere observación: el resultado es determinista y los
cuatro casos nuevos de detección fallan con el código anterior.

**R-9d4c7a18** (auditoría interna del saneado, a partir de los issues #88 y
#136, ciclo 304) hace que las credenciales con clave compuesta se oculten en
los reportes y en el contexto de AIDE. El patrón de secretos exigía la palabra
exacta (`token`, `password`, `passwd`, `secret`, `api_key`), así que
`client_secret: "oauth-value"`, `AWS_SECRET_ACCESS_KEY=…`, `access_token=…`,
`secret_key = "…"` y `{"refresh_token": "…"}` se publicaban intactos; tampoco
había patrón para `Authorization: Basic …`, la contraseña de una URL con
credenciales (`https://usuario:contraseña@host`) ni los bloques PEM de clave
privada. Ahora la clave se compone por segmentos, de modo que `tokenizer: 42`
se conserva, y se añaden los tres patrones que faltaban. El lookbehind
`(?<![\w.-])` mantiene el saneado lineal: 20 000 caracteres de un token con
separadores pasan de 2,9 s a 4 ms. No requiere observación: el resultado es
determinista y los seis casos nuevos de `tests/test_report_extension.py` y
`tests/test_error_reporter.py` fallan con el código anterior.

**R-3b7d1c84** (auditoría interna a partir del issue #136, ciclo 303) hace que
un aviso con un token largo no se recorte sin poder ampliarlo. La tarjeta medía
el mensaje con `QLabel.heightForWidth()`, que no es lo que la etiqueta pinta:
ignora los cortes invisibles (U+200B) que inserta `_wrappable_text()` y, con un
alto fijo ya aplicado, devuelve ese alto. Medido con la tarjeta real:
`"sha256:" + "f" * 200` ocupa 84 px (seis líneas) en el documento que la
etiqueta pinta y la tarjeta fijaba 28 px (dos), sin botón de ampliar; además,
`set_message()` con un texto corto conservaba las líneas viejas (42 px para
14). Ahora `_document_message_height()` mide con el `QTextDocument` que la
etiqueta usa para pintar (sin margen, con su fuente y `TEXT_WIDTH_HOVERED`) y
`heightForWidth`/`boundingRect` quedan como respaldo sin interfaz. No requiere
observación: el resultado es determinista y cuatro de los cinco casos nuevos de
`tests/test_notification_message_height.py` fallan con el código anterior.

**R-4f8c2a15** (auditoría interna del saneado, a partir de los issues #88 y
#136, ciclo 302) hace que las credenciales entrecomilladas de un JSON se
oculten en los reportes y en el contexto de AIDE. El patrón de secretos exigía
`clave=valor` o `clave: valor` sin comillas, así que `{"api_key":
"sk-live-1234567890"}` se publicaba intacto, igual que `Authorization: Bearer
ghp_…`. Ahora `report_telemetry.redact_secrets()` acepta la clave suelta o
entrecomillada, oculta el valor entero aunque lleve espacios, `Bearer <token>`
y los tokens de GitHub sin nombre de clave; `errorReporter.sanitize()` usa la
misma función. El texto normal (URL, rutas relativas, «the token expired») no
cambia. No requiere observación: el resultado es determinista y los seis casos
nuevos de `tests/test_report_extension.py` y `tests/test_error_reporter.py`
fallan con el código anterior.

**R-2c8f4a96** (auditoría interna del compilador `.mexf`, ciclo 301) hace que un
asset con ruta absoluta se rechace en vez de copiarse sobre sí mismo. Un
`assets: [{path: "/ruta/al/proyecto/assets/a.txt"}]` pasaba la validación (la
ruta resuelta quedaba dentro de la raíz) y `_stage_assets()` hacía
`staging / "assets" / relative`; con una ruta absoluta, `Path.join` descarta la
base, el destino era el propio archivo fuente y el `.asksome` salía sin el
asset. Ahora `is_absolute_asset_path()` reconoce rutas POSIX, UNC y con unidad,
`validate_mexf()` las rechaza con un motivo que dice qué corregir y
`_stage_assets()` las rechaza también como defensa. No requiere observación: el
resultado es determinista y los 17 casos de `tests/test_mexf_assets.py` cubren
la detección, el rechazo, el fuente intacto y el asset relativo.

**R-7d4a1e92** (auditoría interna a partir del issue #88, ciclo 300) hace que
AIDE entregue siempre una respuesta. Si la carpeta del proyecto no se podía
leer, `collect_project_context()` lanzaba `PermissionError` desde
`Path.is_dir()` (Python 3.13) dentro del hilo `pm-aide`; como el cuerpo de
`ask_async()` no tenía `try/except`, el hilo moría en silencio y la página
seguía en «Pensando…» con el botón en «Cancelar», sin respuesta ni error.
Ahora la comprobación usa `path_is_dir` (un `OSError` equivale a «no es una
carpeta») y el hilo envuelve todo el trabajo y siempre llama a `on_done`; un
fallo inesperado llega como `Answer(ok=False)`. No requiere observación: el
resultado es determinista y los tres casos de
`tests/test_aide_backend.py::AskAsyncNeverLeavesTheWaitUnansweredTest` fallan
con el código anterior.

**R-8a3d6f21** (auditoría interna a partir del issue #136, ciclo 299) hace que
un aviso ampliado aproveche el hueco que deja un cierre. El límite de alto que
impone la bandeja sólo se guardaba para el siguiente ajuste, así que tras cerrar
otro aviso la tarjeta seguía recortada al tamaño antiguo y el espacio liberado
quedaba en blanco: con cuatro avisos en 1366x768 y un mensaje de 560 px, el
ampliado mostraba 56 px aunque su límite subía de 181 a 358 px. Ahora, cuando el
límite crece, la tarjeta vuelve a medirse en el acto (al encoger no se
recalcula). No requiere observación: el resultado es determinista y
`tests/test_notification_stack_fit.py::TestExpandedCardUsesTheFreedSpace` falla
con el código anterior.

**R-9c3a7f21** (auditoría interna a partir del issue #136, ciclo 298) hace que
los botones de acción de un aviso conserven su etiqueta completa. Todas las
acciones vivían en un único `QHBoxLayout` y Qt las encogía por debajo de su
tamaño mínimo, así que con dos o tres etiquetas largas el texto se cortaba a
media palabra («pi error co», «peta de», «tar com») sin puntos suspensivos ni
tooltip (medido con la tarjeta real en offscreen: «Abrir carpeta de registros»
necesita 167 px y recibía 69). Ahora cada botón conserva el ancho que pide su
texto y las acciones que no caben pasan a otra fila, con el alto de la tarjeta
ajustado a las filas añadidas; una etiqueta más ancha que la columna se abrevia
con «…» y tooltip completo. No requiere observación: el resultado es
determinista y seis de los siete casos de
`tests/test_notification_action_rows.py` fallan con el código anterior.

**R-1c9f4a72** (auditoría interna a partir del issue #136, ciclo 296) hace que
el alto del mensaje de un aviso salga de la etiqueta que lo pinta. La medición
usaba `QFontMetrics.boundingRect`, que en algunos textos se queda una línea
corto: `"sha256:9f2b…a7b build \t — <br>"` necesitaba 56 px en la etiqueta y la
tarjeta fijaba 42, así que la última línea se perdía sin puntos suspensivos ni
botón de ampliar. Ahora se pregunta `heightForWidth()` a la etiqueta. No requiere
observación: el resultado es determinista y
`tests/test_notification_message_height.py::test_measured_height_covers_what_the_label_paints`
falla con el código anterior. (R-3b7d1c84, ciclo 303, sustituyó ese oráculo por
el `QTextDocument` que la etiqueta pinta: `heightForWidth()` tampoco era
fiable.)

**R-4a7c9e12** (auditoría interna de i18n, ciclo 295) traduce la confirmación
de «error copiado» de la tarjeta de avisos. `error_handler()` llamaba a
`success("Copiado", "Error copiado al portapapeles")` con el texto escrito a
mano, así que en inglés, francés o cualquier otro idioma la tarjeta confirmaba
en español; además las claves no existían en los catálogos. Ahora usa
`tr("notifications.copy_done")` y `tr("notifications.copy_done_message")`, con
las catorce traducciones curadas y regeneradas. No requiere observación: el
resultado es determinista y
`tests/test_notification_error_handler.py::test_copy_confirmation_follows_the_active_language`
falla con el código anterior (`Copiado` en vez de `Copied`).

**R-8c1d4a72** (auditoría interna a partir del issue #136, ciclo 295) hace que
la tarjeta de avisos muestre su texto tal cual, sin interpretarlo como HTML.
`QLabel` usa `Qt.TextFormat.AutoText` por defecto, así que un mensaje con
`<br>`, `<b>` o `<p>` se pintaba con esas etiquetas aplicadas mientras la
medición leía el texto literal: `"linea1<br>…<br>linea5"` necesitaba 70 px
(cinco líneas) y la tarjeta fijaba 28 px sin botón de ampliar, y `<p>` añadía
40 px frente a 28. Ahora el título y el mensaje se declaran
`Qt.TextFormat.PlainText`. No requiere observación: el resultado es
determinista y tres casos de `tests/test_notification_plain_text.py` fallan con
el código anterior.

**R-2f8a5c31** (auditoría interna a partir del issue #136, ciclo 294) hace que
ampliar un aviso con la bandeja llena enseñe más texto en vez de menos. El
límite de alto de cada tarjeta se calculaba con el alto de *ventana* de las
demás (que incluye 67 px de márgenes transparentes de sombra por tarjeta) y
volvía a restar los suyos, así que con cuatro avisos en 1366x768 daba 77 px,
por debajo del mínimo de una tarjeta; al ampliar, el mensaje pasaba de 42 px
(tres líneas) a 14 px (una). Ahora `_card_height_limit()` despeja el alto de
tarjeta de la fórmula real y `_resize_to_content()` lo convierte a la misma
unidad, sin recortar nunca por debajo de las líneas plegadas. No requiere
observación: el resultado es determinista y el caso de
`tests/test_notification_stack_fit.py::TestExpandingWithAFullTray` falla con el
código anterior (`14 > 42`).

**R-4b7c1e92** (auditoría interna a partir del issue #136, ciclo 293) hace que
la tarjeta de avisos mida el texto con la columna del hover. El puntero contrae
el contenedor 2 px por lado y la columna de texto pasa de 224 a 220 px, pero el
alto del mensaje y la elisión del título se calculaban con 224: un mensaje que
necesitaba cuatro líneas en 220 px y tres en 224 px perdía la última sin puntos
suspensivos ni botón de ampliar (medido con la tarjeta real en offscreen: 42 px
fijados frente a 56 px necesarios; `expand_btn.isVisible()` era `False`). Ahora
todo lo que se mide o se abrevia usa `TEXT_WIDTH_HOVERED`. No requiere
observación: el resultado es determinista y los cinco casos de
`tests/test_notification_hover_width.py` fallan con el código anterior.

**R-5c2a7f14** (auditoría interna a partir del issue #136, ciclo 293) ancla el
distintivo del tipo a la esquina del icono pintado, no a la de su etiqueta. Con
un icono no cuadrado (`QLabel` lo escala con `KeepAspectRatio` y lo centra), el
distintivo de 16 px quedaba fuera del icono: un icono de 40x120 se pinta como
10x32 en `x = 11` y el distintivo se colocaba en `(16, 16)`, 11 px a la derecha
del borde del icono. Ahora `_icon_pixmap_rect()` da el rectángulo real y el
distintivo se recorta a la cabecera si el icono es más estrecho que él. No
requiere observación: el resultado es determinista y el caso del icono vertical
de `tests/test_notification_badge_anchor.py` falla con el código anterior.

**R-8d4a1f63** (auditoría interna a partir del issue #136, ciclo 292) hace que
la tarjeta de avisos parta las rutas, hashes y URLs que no caben en su columna.
`QLabel` con `setWordWrap` sólo parte por espacios, así que un token más ancho
que los 224 px de la columna se dibujaba en una línea que salía de la tarjeta y
se perdía: sin puntos suspensivos y sin botón de ampliar, porque la medición
contaba esa misma línea (medido con la tarjeta real en offscreen:
`Descarga: https://ejemplo.com/` + 180 «a» necesitaba 112 px y recibía 28; una
ruta de Windows de 143 caracteres necesitaba 84 px y recibía 28). Ahora
`_wrappable_text()` inserta un corte invisible en los tokens que no caben, la
medición usa la misma copia que se pinta y `data.message` conserva el texto
original. No requiere observación: el resultado es determinista y diez de los
doce casos de `tests/test_notification_long_tokens.py` fallan con el código
anterior.

**R-3c7e5a92** (auditoría interna a partir del issue #136, ciclo 291) hace que
la cola de avisos se reanude cuando una tarjeta se pliega y libera sitio.
Ampliar un aviso puede negarle el hueco al siguiente, que se queda esperando;
al contraerlo nadie programaba el drenaje, así que el aviso no aparecía hasta
que se cerrara otro o llegara uno nuevo (medido con el manager real en
1366x768: dos tarjetas visibles, `Aviso B` ampliado a 422 px y `Aviso C` en la
cola; al plegar B sobraban 322 px y `C` seguía esperando). Ahora la tarjeta
reintenta el turno al cambiar de alto, el drenaje aprovecha un hueco que dé
cabida a más de un aviso y el rechazo por bandeja llena conserva el orden. No
requiere observación: el resultado es determinista y los cuatro casos de
`tests/test_notification_queue_drain.py` fallan con el código anterior.

**R-4a9c2e71** (auditoría interna a partir del issue #136, ciclo 289) hace que
la tarjeta de avisos mida el texto con el ancho real de su columna. El
contenedor lleva un borde de 1 px por lado, así que el layout vive en un
`contentsRect` 2 px más estrecho que `CARD_WIDTH`; al medir el mensaje y al
abreviar el título se usaba un ancho de 226 px frente a los 224 px reales. Una
última línea que necesitaba entre 225 y 226 px se partía en la etiqueta pero no
en la medición, la tarjeta fijaba un alto de una línea menos y la línea sobrante
desaparecía sin puntos suspensivos ni botón de ampliar (medido: `14 px` frente a
los `28 px` que necesitaba `"un un … un"` doce veces). No requiere observación:
el resultado es determinista y tres de los cuatro casos de
`tests/test_notification_text_width.py` fallan con el código anterior.

**R-4f9a2d63** (auditoría interna a partir del issue #136, ciclo 288) hace que
el recorte del hover sobreviva a los cambios de contenido de la tarjeta.
Ampliar el mensaje o actualizar el texto de un aviso de progreso con el puntero
encima devolvía el contenedor a su tamaño completo (`340x254` en lugar de
`336x250`), así que la tarjeta daba un salto bajo el puntero y no volvía a
contraerse hasta salir y entrar. Además el hover creaba dos
`QPropertyAnimation` nuevas por cada paso del ratón; ahora hay una sola por
tarjeta. No requiere observación: el resultado es determinista y tres de los
cinco casos de `tests/test_notification_hover_state.py` fallan con el código
anterior.

**R-7b4c1e92** (auditoría interna a partir del issue #136, ciclo 287) impide que
un aviso se quede en la bandeja para siempre cuando dos se cierran a la vez. El
reacomodo de la pila arrancaba su animación de `pos` sobre la tarjeta que aún
estaba saliendo; Qt sólo admite una animación por objeto y propiedad, así que la
de salida se detenía sin emitir `finished` y la tarjeta quedaba en la lista con
`_closing` a True, invisible y sin responder a la «x», gastando uno de los cinco
huecos. El reacomodo ahora se salta las tarjetas que están saliendo. No requiere
observación: el resultado es determinista y los cuatro casos de
`tests/test_notification_close_race.py` fallan con el código anterior.

**R-6a4e2d81** (auditoría interna a partir del issue #136, ciclo 286) impide
que ampliar un aviso empuje los demás fuera de la pantalla. Con tres avisos en
un equipo de 1366x768, ampliar el inferior dejaba los otros dos en `y = -156` y
`y = -333`, sin poder leerse ni cerrarse. La bandeja limita ahora el alto de
cada tarjeta al hueco libre de la pila y sólo deja un aviso ampliado a la vez.
No requiere observación: el resultado es determinista y tres de los cinco casos
de `tests/test_notification_stack_fit.py::TestExpandedCardKeepsTheStackInside`
fallan con el código anterior.

**R-2f8c6a71** (auditoría interna, ciclo 285) hace que el landing reutilice el
efecto y la animación del avatar al iniciar sesión. Cada inicio de sesión creaba
un `QGraphicsOpacityEffect` y un `QPropertyAnimation` nuevos con el landing como
padre; medido en offscreen, cinco inicios de sesión dejaban cinco animaciones
vivas en un widget que dura toda la sesión. Ahora se crean una vez y se
reutilizan. No requiere observación: el resultado es determinista y tres de los
cuatro casos de `tests/test_landing_avatar_animation.py` fallan con el código
anterior.

**R-4b9e2d71** (auditoría interna, ciclo 284) hace que la titlebar inmersiva
reutilice la animación que la revela y la esconde. Cada vez que el puntero
tocaba el borde superior en pantalla completa se creaba un
`QPropertyAnimation` nuevo con la barra como padre; medido en offscreen, diez
ciclos dejaban veinte objetos vivos (21 con el de `enter()`) en una barra que
dura toda la ventana. Ahora se crea una vez y se reapunta con
`setTargetObject()`. No requiere observación: el resultado es determinista y
dos de los cinco casos de `tests/test_immersive_titlebar_animation.py` fallan
con el código anterior.

**R-8a1c5f36** (auditoría interna, ciclo 284) hace que el landing de GitHub
reutilice las animaciones de revelado, de expansión de la tarjeta y de salida.
Cada inicio y cierre de sesión creaba tres objetos nuevos con el landing como
padre. Ahora cada papel tiene su animación creada una vez y el perfil de salida
se guarda en `_exit_profile` para emitirse desde un único slot. No requiere
observación: el resultado es determinista y cinco de los nueve casos de
`tests/test_landing_entry_exit_animations.py` fallan con el código anterior.

**R-6f2b9d14** (auditoría interna, ciclo 283) hace que la navegación de
Configuración reutilice sus dos animaciones de deslizamiento. Cada apertura o
cierre de un detalle creaba dos `QPropertyAnimation` con el navegador como
padre; medido en offscreen, cinco idas y vueltas dejaban veinte objetos vivos en
un widget que dura toda la sesión. Ahora se crean una vez y se reapuntan con
`setTargetObject()`. No requiere observación: el resultado es determinista y
tres de los cinco casos de `tests/test_settings_navigator_animation.py` fallan
con el código anterior.

**R-7a3c8e51** (auditoría interna, ciclo 283) hace que el landing de GitHub
reutilice la animación que despliega el asistente lateral. Seis gestos dejaban
seis animaciones vivas con el landing como padre. Ahora la animación se crea una
vez y el callback de cierre se guarda aparte. No requiere observación: el
resultado es determinista y dos de los cuatro casos de
`tests/test_landing_animation_reuse.py` fallan con el código anterior.

**R-3c8e1a74** (auditoría interna, ciclo 282) hace que el cierre automático de
un aviso se pause mientras el puntero está encima. `enterEvent()` marcaba
`is_hovered` pero no detenía el temporizador ya armado: el plazo vencía bajo el
cursor, `close_notification()` lo reprogramaba cada 500 ms y al apartar el ratón
el aviso desaparecía en medio segundo en vez de cumplir la duración configurada.
Ahora el hover detiene `_close_timer` y `leaveEvent()` lo rearma completo. No
requiere observación: el resultado es determinista y los dos casos de
`tests/test_notification_card_timers.py::TestHoverPausesAutoClose` fallan con el
código anterior.

**R-5d7a1c94** (auditoría interna, ciclo 281) hace que el reacomodo de la
bandeja reutilice una sola animación por aviso. Cada cierre, expansión o
aparición del contador creaba un `QPropertyAnimation` nuevo con la tarjeta como
padre y el objeto quedaba vivo hasta cerrarla; medido en offscreen, diez
reacomodos añadían diez objetos por tarjeta. Ahora se crea una vez y se reajusta.
No requiere observación: el resultado es determinista y los tres casos de
`tests/test_notification_reposition_animation.py` fallan con el código anterior.

**R-2c6f8d31** (auditoría interna, ciclo 280) hace que el sidebar se despliegue
de verdad con `--shell-mode`. El arranque en modo shell fijaba
`sidebar_target_width = 60` tras plegar la barra, así que el ancho «desplegado»
era el mismo que el plegado: el botón cambiaba de estado y de icono pero la
barra seguía en 60 px con los rótulos recortados. Ahora el modo shell conserva el
ancho guardado del usuario, igual que `--compact`. No requiere observación: el
resultado es determinista y los dos casos nuevos de
`tests/test_sidebar_shell_mode_expand.py` fallan con el código anterior.

**R-7d4c1e92** (auditoría interna, ciclo 278) hace que `compile` y `moonfix` localicen el proyecto con la identidad que el usuario escribió, sin inventar `Unknown` como publisher ni exigir `--name`. No requiere observación: el resultado es determinista y las dos pruebas de extremo a extremo fallan con el código anterior.

**R-5b3e8d21** (auditoría interna, ciclo 277) hace que `moonfix --project`
repare sin repetir la identidad. El subparser exigía `--name` y `--shortname`,
así que la vía documentada en R-6e2f1a83 —señalar la carpeta y dejar que la
identidad salga del nombre canónico— moría en argparse con código 2; ahora la
identidad sale de la carpeta (o de `details.xml`) y, sin ruta ni identidad, el
aviso lo explica. No requiere observación: el resultado es determinista y la
prueba del parser falla con el código anterior.

**R-4a7d2c19** (auditoría interna, ciclo 276) hace que un proyecto creado con
`create` desde el CLI copie también `app/updater-icon.ico`, de modo que MoonFix
deja de marcar como dañado un proyecto recién creado. Verificado en Linux con el
CLI real; no requiere observación.

**R-8f2c4d61** (auditoría interna, ciclo 275) hace que el removedor autónomo de
un `.asksome` y la reinstalación reintenten un bloqueo pasajero del árbol
instalado. El removedor generado llamaba `shutil.rmtree()` una sola vez y salía
con código 1 al primer `WinError 32/5`, dejando la carpeta a medias y los accesos
directos ya borrados; `install_asksome()` también borraba el destino con
`shutil.rmtree()` directo en vez de `remove_tree()`. Ahora el removedor lleva su
propio reintento autocontenido (ocho intentos con espera creciente y retirada del
bit de sólo lectura) y la reinstalación usa `remove_tree()`. Verificado en Linux
inyectando un `PermissionError` transitorio; falta confirmarlo en Windows con la
aplicación abierta durante la desinstalación y con una reinstalación sobre una
carpeta en uso. No bloquea el release.

**R-8e3c1f52** (issue #136, ciclo 274) completa R-3d8a1f62: el icono y el título
de la tarjeta se apoyan ahora en el borde inferior de la línea de cabecera, así
que la descripción empieza exactamente donde termina el icono dibujado. Antes el
icono quedaba centrado en una línea que crecía con la tipografía del equipo y la
descripción se separaba de su borde inferior; medido en offscreen, el hueco
pasaba de 4 px con una métrica de 30 px a 20 px con 46 px. Con la fuente por
defecto la geometría no cambia. Se publica en `main` con tres casos de regresión
(26, 34 y 40 px). Necesita observación en el equipo del reporte hasta el
**2026-12-18**: si allí el icono y el texto siguen en líneas distintas, hace
falta una captura para descartar la escala de pantalla o una versión anterior.

**R-6e2f1a83** y **R-4a8c1e07** (auditoría interna, ciclo 271) hacen que
MoonFix repare de verdad un proyecto dañado. El CLI exigía `details.xml` antes
de reparar —justo el archivo que la reparación reconstruye—, así que
`repair --project` y la TUI se negaban a actuar cuando faltaba; ahora basta el
nombre canónico de la carpeta o cualquiera de los archivos obligatorios, y la
identidad se toma del nombre canónico para conservar la marca temporal. Además,
la reparación reconstruye un `config/settings.json` ilegible en vez de dejarlo
truncado (el build abortaba con «No se pudo leer config/settings.json»), y
respeta uno válido con claves propias. Se publican en `main` con sus pruebas de
regresión, verificadas de extremo a extremo (reparar un proyecto dañado y
compilarlo con `zipapp`). No requieren observación en el equipo de desarrollo;
queda por confirmar en un equipo Windows que el diálogo gráfico de MoonFix
muestre los dos archivos reparados.

**R-5c3e9a17** (auditoría interna, ciclo 270) hace que el actualizador
sincronice las plantillas en la carpeta que lee el motor. El destino se calculaba
subiendo dos niveles desde `lib/coreUpdater/installer.py`, así que quedaba en
`lib/src/templates` —una copia que nadie lee— mientras `src/templates` no se
tocaba; ahora se delega en `get_templates_root()`. Además la copia se decidía por
`st_mtime` y una plantilla cambiada con fecha anterior a la instalada se
descartaba en silencio: ahora se compara el contenido. Se publica en `main` con
su prueba de regresión y no requiere observación en el equipo de desarrollo;
queda por confirmar en un equipo Windows que la sincronización toca
`src/templates` junto al ejecutable.

**R-8d2f6c41** (auditoría interna, ciclo 269) hace que la instalación gráfica
de un `.iflapp` ejecute su bucle de eventos y espere el resultado real de la
ventana: `updater.py --install paquete.iflapp` ya instala el paquete en vez de
salir con código 0 sin tocar el destino. Además el splash del actualizador usa
la firma real de `InmersiveSplash` (`title`/`subtitle` + `launch()`), así que
vuelve a verse en lugar de registrar un `TypeError`. Se publica en `main` con su
prueba de regresión y no requiere observación: el arranque del bucle y el
reparto del resultado son deterministas y el modo `--silent` no cambia. Queda
por confirmar en un equipo Windows que la ventana se cierre sola tras instalar
(2 s después del éxito, por `QTimer`).

**R-6c9e2a84** (auditoría interna, ciclo 268) hace que los metadatos del
proyecto se escapen según su formato: `details.xml` (XML), `config/settings.json`
(JSON) y `version.res` (cadenas `.rc`). Antes un nombre o un autor con `&`, `<`,
`>` o comillas dejaba el proyecto **sin `details.xml`** (el XML era inválido y el
error sólo se imprimía), con JSON inválido y con la cadena de recurso
desbalanceada. Se publica en `main` con su prueba de regresión y no requiere
observación: el escape por formato es determinista y con los caracteres
habituales el resultado es idéntico al anterior.

**R-3d8a1f62** (issue #136, ciclo 267) hace que la línea de cabecera de la
tarjeta de aviso salga de la métrica real de la fuente del título en lugar de
una constante de 26 px, de modo que el icono y el título compartan siempre la
línea y la descripción empiece en el borde inferior del icono. Antes, con una
fuente de interfaz más alta que el icono, el título ocupaba una línea mayor y
la descripción se despegaba. Se publica en `main` con su prueba de regresión.
Necesita observación en el equipo del reporte: si allí el icono y el texto
siguen en líneas distintas, hace falta una captura para descartar otra causa
(escala de pantalla o una versión anterior a `e0afd3e`).

**R-4f8b2d71** (auditoría interna, ciclo 266) hace que «Instalar paquete
.iflapp» extraiga de verdad el contenedor en Fluthin Apps mediante
`install_iflapp()`, que la instalación de una carpeta no toque el proyecto de
origen y no destruya la instalación anterior si la copia falla, y que
desinstalar/eliminar use `remove_tree()` en lugar de `shutil.rmtree`. Antes la
pantalla del `.iflapp` anunciaba éxito sin copiar nada y un archivo bloqueado o
de sólo lectura abortaba el borrado con acceso denegado. Se publica en `main`
con sus pruebas de regresión. Requiere observación corta en un equipo real para
confirmar que la extracción deja el paquete en Fluthin Apps y que desinstalar
un paquete con binarios de sólo lectura ya no falla.

**R-2b7e5c93** (auditoría interna, ciclo 265) hace que `--platform` acepte los
nombres canónicos (`Danenone`, `Knosthalij`, `AlphaCube`) y todos sus alias en
cualquier grafía, tanto en `create` como en `compile`. Antes `create` sólo
admitía `win`/`linux`/`all` y `compile` sólo `Linux`/`Windows`, así que la misma
etiqueta no valía en los dos subcomandos. Se publica en `main` con su prueba de
regresión y no requiere observación: la traducción de alias es determinista y
un valor desconocido se sigue rechazando.

**R-a7e4c2f9** (auditoría interna, ciclo 264) hace que un `*.ipm-assetpck`
escriba su `storelogo` en el campo del logo del producto y no en el del icono;
si el proyecto no declara logo, el logo se usa como icono de respaldo. Antes el
PNG del logo acababa en `app/app-icon.ico` y el logo no se restauraba. Se
publica en `main` con su prueba de regresión y no requiere observación: el
reparto depende sólo del `metadata.json` del pack.

**R-b3d9e1c5** (auditoría interna, ciclo 264) hace que MoonFix guarde el icono
elegido con `apply_project_icon()`, el mismo criterio que la página Crear: un
PNG o JPG se convierte en un ICO real y ya no queda `app/app-icon.ico` con bytes
PNG. Se publica en `main` con su prueba de regresión y no requiere observación:
el resultado depende sólo del archivo de entrada.

**R-6b1f8d24** (auditoría interna, ciclo 261) hace que «MoonFix → Introducir
ruta manual» resuelva `~/proyecto` antes de validar la carpeta, igual que
Construir paquete. Sin la expansión la TUI respondía «Ruta inválida» aunque la
carpeta existiera. Se publica en `main` con su prueba de regresión y no
requiere observación: la resolución es determinista y una ruta absoluta sigue
igual.

**R-9c3a7e15** (auditoría interna, ciclo 261) hace que el asistente de nuevo
proyecto del dashboard expanda `~` en la carpeta de destino mediante
`expand_user_path()`. Antes, `~/Proyectos` creaba un directorio llamado `~`
dentro del directorio de trabajo. Se publica en `main` con su prueba de
regresión y no requiere observación: sin `~` el comportamiento es idéntico.

**R-7f3a9c25** (auditoría interna, ciclo 260) hace que la selección del
paquete respete las clases POSIX del `.gitignore` (`[[:alpha:]]`,
`[[:digit:]]`, `[[:space:]]`…). `fnmatch` no las implementa, así que esos
patrones no excluían nada y el paquete se llevaba archivos que git ignora. Se
publica en `main` con una matriz diferencial contra `git check-ignore` y una
copia real del paquete; no requiere observación: la traducción es determinista
y el resto de patrones sigue por el mismo camino de `fnmatch`.

**R-9a4f2c71** (auditoría interna, ciclo 259) hace que MoonFix repare la carpeta
que el usuario escribe en «Introducir ruta manual», aunque esté fuera de la
carpeta base: el subcomando `moonfix`/`repair` acepta `--project DIR` y la TUI lo
pasa con la ruta elegida. Se publica en `main` con sus pruebas de regresión y no
requiere observación: sin `--project` la búsqueda por metadatos en la carpeta
base sigue igual y la ruta explícita es determinista. Queda por confirmar en el
equipo del propietario que el flujo interactivo de la TUI repara una carpeta
externa.

**R-3f7b2c84** (auditoría interna, ciclo 258) hace que la entrada «Introducir
ruta manual» de Construir paquete y de MoonFix pida la ruta en vez de compilar o
reparar `projects[10]` cuando hay más de diez proyectos. Se publica en `main`
con sus pruebas de regresión y no requiere observación: la selección es
determinista y la lista de proyectos sigue ordenada por fecha.

**R-8e5c2a91** (auditoría interna, ciclo 257) hace que `--ide-scan-json` y los
flags del build (`--output`, `--platform`, `--compiler`, `--engine`,
`--password`, `--no-sandbox`, `--dropper`, `--harden`) avisen con
`[ERROR] … requiere …` y salgan con código 1 cuando se pasan sin su acción, en
vez de abrir la GUI/TUI. Se publica en `main` con sus pruebas de regresión y no
requiere observación: el enrutado es determinista y las combinaciones válidas
siguen resolviendo su acción.

**R-5c1a9e42** (auditoría interna, ciclo 256) normaliza el icono elegido al
crear un proyecto: un PNG o JPG ya no se copia como `app/app-icon.ico`, se
convierte en un ICO real y el `.iflapp` embebe un icono que el shell puede
pintar. Se publica en `main` con sus pruebas de regresión y no requiere
observación: el resultado depende sólo del archivo de entrada. Queda por
confirmar en el equipo del propietario que Windows muestra el icono del paquete
creado con un PNG.

**R-4d8f1a63** (auditoría interna, ciclo 256) hace que un modificador del CLI
sin su acción (`--shell-preview`, `--shell-plan-json`, `--mexf-output`…) avise
con `[ERROR] … requiere …` y salga con código 1 en vez de abrir la GUI/TUI. Se
publica en `main` con sus pruebas de regresión y no requiere observación: el
enrutado es determinista y los modos `--compact`/`--shell-mode` siguen abriendo
la ventana.

**R-6d3f8a12** (auditoría interna, ciclo 255) hace que una entrada no numérica
en un menú de la TUI (Enter vacío, `abc`, `1 2`, `-`) repinte el menú en vez de
confundirse con «volver/salir»; `q`/`b`/`quit`/`back`, Ctrl+C y EOF conservan su
significado. Se publica en `main` con sus pruebas de regresión y no requiere
observación: el resultado es determinista.

**R-8c3d5f21** (auditoría interna, ciclo 254) hace que la TUI cargue el idioma
guardado en `data/pm.data` al arrancar y al guardar o restablecer Configuración,
y añade las siete etiquetas `tui.menu_*` que faltaban en los 14 catálogos. Se
publica en `main` con sus pruebas de regresión y no requiere observación: el
resultado es determinista.

**R-5f2c8a41** (auditoría interna, ciclo 253) hace que una carpeta de proyectos
escrita como `~/proyectos` se guarde expandida, en lugar de crear un directorio
literal `~` y que el CLI y la TUI usen rutas distintas. Se publica en `main` con
sus pruebas de regresión y no requiere observación: el resultado es
determinista.

**R-3b6e8c24** (auditoría interna, ciclo 252) hace que el modo manual de
«Construir paquete» de la TUI use lo que el usuario escribe: muestra los
metadatos de `details.xml` en vez de pedirlos y descartarlos, y expande `~` en
la ruta del proyecto. Se publica en `main` con sus pruebas de regresión y no
requiere observación: el resultado es determinista.

**R-7d2c5a91** (auditoría interna, ciclo 252) sustituye el enlace 404
`https://github.com/Influent-PackageMaker` de «Acerca de» y del cuerpo de la
ayuda por el repositorio real. Se publica en `main` con su prueba de regresión y
no requiere observación: el resultado es determinista.

**R-4c7e9b21** (auditoría interna, ciclo 251) hace que el asistente de creación
de la TUI trate como inexistente una ruta de icono o una carpeta base sin
permiso de lectura, en lugar de cerrar con `PermissionError` en Python 3.13. Se
publica en `main` con sus pruebas de regresión y no requiere observación: el
resultado es determinista.

**R-8e4c1f72** (auditoría interna, ciclo 250) ajusta la prueba del cierre
automático de avisos para comprobar el intervalo armado en vez de
`remainingTime()`, que con el temporizador grueso de Qt puede superar la
duración. Se publica en `main` con la suite completa y no requiere observación:
es una prueba determinista.

**R-2a7f9c35** (auditoría interna, ciclo 249) hace que el cierre automático de
un aviso se pause al expandir el mensaje y vuelva a contar al contraerlo, y
retira el sondeo de 100 ms que cada tarjeta mantenía encendido sin hacer nada.
Se publica en `main` con sus pruebas de regresión y no requiere observación: el
resultado es determinista.

**R-9d3b7a52** (auditoría interna, ciclo 248) hace que `_base_dir()` del TUI use
la carpeta de proyectos configurada en `data/pm.data` en lugar de la carpeta por
defecto del sistema, que es la que el CLI `create` ya usaba. Se publica en `main`
con su prueba de regresión y no requiere observación: el resultado es
determinista.

**R-6f2b9a14** (auditoría interna, ciclo 247) hace que el selector de idioma de
la configuración del TUI use el idioma actual como valor por defecto, de modo
que cambiar sólo la carpeta de proyectos no devuelve la interfaz al español. Se
publica en `main` con su prueba de regresión y no requiere observación: el
resultado es determinista.

**R-8f1c4a72** (auditoría interna, ciclo 245) evita que la ventana del
actualizador ejecute la comprobación remota al construirse: `update()` sombreaba
`QWidget.update()` y `WipeWindow.apply()` lo invoca para repintar. Se publica en
`main` con sus pruebas de regresión y no requiere observación: el resultado es
determinista.

**R-3e7b9c14** (auditoría interna, ciclo 244) hace que el asistente de creación
del TUI aplique el icono elegido y muestre la carpeta que la CLI creó de
verdad, en lugar de un nombre reconstruido con el minuto actual. Se publica en
`main` con sus pruebas de regresión y no requiere observación: el resultado es
determinista.

**R-5a1c9e73** (auditoría interna, ciclo 243) resuelve `assets/login.jpg` y los
iconos del asistente de creación contra las raíces de la instalación y no
contra el directorio de trabajo. Se publica en `main` con su prueba de
regresión y no requiere observación: el resultado es determinista.

**P-0141** (issue #138) es una mejora de traducción de la ficha del proyecto:
se publica en `main` con su prueba de regresión y no requiere observación.

**R-8a3f6c21** (auditoría interna, ciclo 221) corrige el recorte del título en
la tarjeta de notificaciones: un título más largo que `TEXT_WIDTH` se cortaba a
media palabra sin puntos suspensivos. Ahora se abrevia con «…» y el tooltip
conserva el texto completo. Se publica en `main` con su prueba de regresión y
no requiere observación: el resultado es determinista.

**R-3a7c5e92** (auditoría interna, ciclo 240) restaura la transición de 220 ms
al plegar y desplegar la barra lateral. Se publica en `main` con su prueba de
regresión y no requiere observación: el resultado es determinista.

**R-7c4e2a91** (auditoría interna, ciclo 241) repara en `parse_details_xml` una
versión de `details.xml` que no cumple `X.x` (`1`, `v2`), de modo que el
proyecto se puede compilar con el nombre canónico y sin perder el timestamp de
una versión ya canónica. Se publica en `main` con su prueba de regresión y no
requiere observación: el resultado es determinista.

**R-7d4a9e12** (auditoría interna, ciclo 220) corrige el color del log en vivo
de la TUI: las subcadenas de un carácter (`X`) y las palabras sin distinguir
mayúsculas (`OK`) pintaban `XML` en rojo y `BROKEN` en verde, y dejaban
`build failed` sin resaltar. Ahora se clasifica por etiqueta `[TIPO]` y palabra
completa con prioridad error > aviso > información. Se publica en `main` con su
prueba de regresión y no requiere observación: el resultado es determinista.

**R-7f2c4a91** (issue #129) es una corrección de prioridad media sin reporte
externo: se publica en `main` con su prueba de regresión y no requiere
observación. El punto abierto de **R-9e4b1d72** (issue #88, confirmar si la
congelación de AIDE persiste con el envío fuera del hilo de la GUI) sigue como
bug parcial en `bugs.md` hasta que llegue la evidencia del equipo del reporte.

## Observación cumplida

Cerradas el 2026-12-15 (ciclo 268) tras cumplir su periodo sin reaparición en la
suite ni reportes nuevos. El detalle se conserva en `CHANGELOG.md` y en el
issue correspondiente.

- **R-9f2b7c41** (auditoría interna, alta). Aplicar un parche mientras se
  empaquetaba lanzaba el supervisor de reinicio y cerraba la aplicación en
  400 ms, tirando el build en curso. Ahora el reinicio se aplaza mientras
  compila y el aviso pide reiniciar al terminar; si el reinicio automático está
  desactivado o el supervisor no arranca, el texto pide reiniciar a mano. Las
  pruebas de `update_supervisor` y del aviso siguen verdes y no hubo reportes de
  reaparición en el periodo. La confirmación en un equipo Windows con una
  actualización durante un build sigue sin evidencia, así que no se da por
  verificada en ese escenario.

Cerradas el 2026-12-14 (ciclo 252) tras cumplir su periodo sin reaparición en la
suite ni reportes nuevos. El detalle se conserva en `CHANGELOG.md` y en el
issue correspondiente.

- **R-4e8b1d27** (commit `a235f7b`). Un aviso de progreso que termina justo al
  liberarse un hueco ya no aparece terminado y sin cierre;
  `tests/test_pushbox_notifications.py::TestQueuedProgress` sigue verde. Sin
  reaparición.
- **R-2f9d4b17** (commit `1704fd0`). Los reportes automáticos de excepción llegan
  al repositorio sin etiquetas inválidas y el 422 se reintenta sin etiquetas;
  `tests/test_report_labels.py` sigue verde. Sin reaparición.

Cerradas el 2026-12-13 (ciclo 240) tras cumplir su periodo sin reaparición en la
suite ni reportes nuevos. El detalle se conserva en `CHANGELOG.md` y en el
issue correspondiente.

- **R-4c9e1d72** (auditoría interna). La vista previa del shell lee 16 bytes y
  la miniatura se escribe en la ruta del escritorio sin copia intermedia. Las
  pruebas de shell y rutas ilegibles pasan. Sin reaparición.
- **R-7c2a4e93** (auditoría interna). La acción de un aviso fuerza el cierre con
  el puntero encima. `TestActionButtons` pasa. Sin reaparición.
- **R-4b8d2f61** (auditoría interna). Reparar con MoonFix conserva la
  descripción y el año del proyecto. Las pruebas de metadatos de plantilla
  pasan. Sin reaparición.
- **R-7b2e4c95** (issue #133). El IDE y el CLI ya no compilan los auxiliares
  como aplicaciones. Las pruebas de scripts de infraestructura pasan. Sin
  reaparición.
- **R-8a4f2c61** (auditoría interna). El aviso de parche no reaparece tras
  actualizar desde el portal. Las pruebas de `patch_watch` pasan. Sin
  reaparición.

Cerradas el 2026-12-12 (ciclo 228) tras cumplir su periodo sin reaparición en la
suite ni reportes nuevos. El detalle se conserva en `CHANGELOG.md` y en el
issue correspondiente.

- **R-6c1f9a52** (issue #136). La tarjeta ampliada se recorta al área útil y sus
  botones siguen visibles. Sin reaparición.
- **R-3b7c1d94** (auditoría interna). `PushBoxProgress.finish()` retira el aviso
  de progreso encolado. Sin reaparición.
- **R-9a3c5e71** (auditoría interna). La consulta directa y el paquete coinciden
  con `git check-ignore` en los cinco casos. Sin reaparición.
- **R-4e8b1d63** (auditoría interna). Un patrón sin barra que casa con una
  carpeta se refleja en la consulta directa. Sin reaparición.
- **R-2f7d4a16** (auditoría interna). Los patrones de carpeta casan con sus
  antecesores en la consulta directa. Sin reaparición.
- **R-5a1c7e93** (auditoría interna). Los patrones escapados del `.gitignore`
  conservan o excluyen como git. Sin reaparición.
- **R-8d5b2e47** (issue #133). `logs/` ya no excluye el archivo homónimo
  `sub/logs`. Sin reaparición.
- **R-6f4a9c12** (issue #133). `*` y `**` siguen la semántica por segmentos de
  git. Sin reaparición.
- **R-3c9d7f20** (issue #133). Los `.gitignore` anidados se aplican con ámbito
  por carpeta. Sin reaparición.
- **R-8c2f5a17** (issue #132). Un fallo de red deja la preferencia en «uso
  medido» y el build siguiente no espera. Sin reaparición.

Cerradas el 2026-12-11 (ciclo 217) tras cumplir su periodo sin reaparición en la
suite ni reportes nuevos. El detalle se conserva en `CHANGELOG.md` y en el
issue correspondiente.

- **Q-041 vía web** (issue #104). Actualización de copias sin `.git` por portal
  web: descarga del archivo del commit, verificación de SHA, `safe_zip`,
  respaldo reversible y digest en el reporte. Sin reaparición; la suite cubre la
  ruta y no hay reportes de bloqueo de archivos o permisos.
- **R-7a4c9e21** (issue #136). La bandeja usa `availableGeometry()` y respeta el
  origen del área útil. Sin reaparición.
- **R-3f8a6c21** (issue #136). El aviso que no cabe en la pantalla espera en la
  cola. Sin reaparición.
- **R-6b2d4f81** (issue #133). Las negaciones `!patrón` y el ancla `/` del
  `.gitignore` siguen la última coincidencia como git. Sin reaparición.
- **R-5c8e2a91** (issue #133). El backend PyInstaller ya no escribe
  `app/app-icon.png` en la fuente; verificado además en el build de este ciclo,
  que deja el árbol del proyecto intacto. Sin reaparición.

Cerradas el 2026-12-10 (ciclo 213) tras cumplir su periodo sin reaparición en la
suite ni reportes nuevos. El detalle se conserva en `CHANGELOG.md` y en el
issue correspondiente.

- **R-4d9e2a71** (issue #133). Partes reproducibles del empaquetado (limpieza
  segura, `.gitignore` anidado, negaciones, comodines, icono y auxiliares).
  Sin reaparición; el `WIN32: ACCESO DENEGADO` sigue en `bugs.md` hasta tener
  evidencia del equipo del reporte.
- **R-8f3c2a64** (issue #133). El build ya no escribe `app/app-icon.png` en el
  proyecto. Sin reaparición.

Cerradas el 2026-12-09 (ciclo 201) tras cumplir su periodo sin reaparición en la
suite ni reportes nuevos. El detalle se conserva en `CHANGELOG.md` y en el
issue correspondiente.

- **R-4c8d2f61** (issue #136, commit `e0afd3e`). Notificación ilegible:
  distintivo desplazado y título sin reservar la línea del icono. Sin
  reaparición.
- **R-7a1e5c93** (issue #135, ciclo 178). La ficha del proyecto permitía
  compilar, instalar o borrar durante el build. Sin reaparición.
- **R-2f9b6d47** (issue #132, ciclo 178). Cabecera de Construir comprimida,
  marquee global y fallo de red tratado como aviso. Sin reaparición.
