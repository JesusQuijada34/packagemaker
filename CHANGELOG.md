## 2026-12-26 — El estado de parches y el informe de actualización se descartaban si el archivo estaba en «Unicode» (UTF-16) o con BOM (R-3a4d9f61, ciclo 379)

Corrección **R-3a4d9f61** (auditoría interna de los almacenes `data/`, issue
#202; sin reporte externo). No cambia el motor FlatCube/BlindCube, el formato
`.iflapp`/`.mexf`/`.asksome`, la API pública, la ley de nombres ni el método de
compilación: sólo la lectura de dos almacenes de `data/`.

- **Síntoma.** `data/patch_state.json` (estado del vigilante de parches) y
  `data/update_report.json` (último informe de actualización) son almacenes del
  usuario y pueden acabar guardados como «UTF-8 con BOM» o «Unicode» (UTF-16).
  Leídos siempre como UTF-8, el contenido se descartaba en silencio. El caso
  grave era `patch_state.json`: `write_state()` **mezcla** sobre `read_state()`,
  así que el siguiente guardado sobrescribía el archivo con las claves nuevas y
  perdía `applied_commit` y `last_check`. Una instalación sin `.git` volvía a
  ofrecer un parche ya aplicado y el intervalo de consulta (6 h) se reiniciaba,
  con consultas de más a `api.github.com`.
- **Causa.** `patch_watch.read_state()` y `update_supervisor.read_report()`
  usaban `json.loads(<archivo>.read_text(encoding="utf-8"))`. El BOM provoca
  `JSONDecodeError` y UTF-16 `UnicodeDecodeError`; ambos son `ValueError`, que
  el `except (OSError, ValueError)` convertía en `{}`.
- **Solución.** Los dos lectores usan `lib.file_ops.read_json_tolerant()`, que
  deduce la codificación real del contenido. Se conserva el `except` para los
  archivos corruptos y la escritura sigue siendo `write_json_atomic` (UTF-8 sin
  BOM).
- **Pruebas.** `tests/test_user_store_encoding.py` gana siete casos que recorren
  `utf-8-sig`, `utf-16` y `utf-16-le`: `read_state` y `read_report` leen el
  contenido, `write_state` conserva `applied_commit` al actualizar `last_check`,
  y un archivo corrupto se sigue ignorando. En la ejecución dirigida fallan con
  el código anterior (el `json.loads` estricto levanta `JSONDecodeError` sobre
  el BOM y `read_state`/`read_report` devuelven `{}`). Suite completa y
  `pyflakes`/`py_compile` limpios.
- **Cierre.** Publicado en `main` (ciclo 379) y en observación en
  `docs/bugs_en_observacion.md`.


## 2026-12-26 — El editor no encuentra el proyecto si `package_config.json` está en «Unicode» (UTF-16) o con BOM (R-2f8d5a34, ciclo 378)

Corrección **R-2f8d5a34** (auditoría interna de la búsqueda de proyectos del
editor, issue #201; sin reporte externo). No cambia el motor FlatCube/BlindCube,
el formato `.iflapp`/`.mexf`/`.asksome`, la API pública, la ley de nombres ni el
método de compilación: sólo la lectura de un archivo de configuración de
proyecto.

- **Síntoma.** `pmCodeEditor.find_flarm_project()` localiza un proyecto por su
  título, empresa o id leyendo el `package_config.json` de cada carpeta. Si ese
  archivo —que edita una persona— estaba guardado con el Bloc de notas como
  «Unicode» (UTF-16) o como «UTF-8 con BOM», no se podía leer como UTF-8 y el
  proyecto **se descartaba en silencio**: el editor no lo encontraba por su
  nombre aunque el JSON fuera correcto.
- **Causa.** Los dos lectores usaban `open(config_path, 'r', encoding='utf-8')`
  + `json.load(f)`. El BOM provoca `JSONDecodeError` y UTF-16
  `UnicodeDecodeError`; ambos son `ValueError`, así que el
  `except (OSError, ValueError)` los silenciaba.
- **Solución.** Los dos lectores usan `lib.file_ops.read_json_tolerant()`, que
  deduce la codificación real del contenido (BOM de UTF-8/UTF-16/UTF-32, UTF-16
  sin BOM y la codificación del sistema como respaldo). Se elimina el `import
  json` de `pmCodeEditor.py`, que queda sin uso.
- **Pruebas.** `tests/test_startup_corruption_robustness.py::FindFlarmProjectTests`,
  dos casos nuevos: un `package_config.json` en `utf-8-sig` y otro en `utf-16`
  se encuentran por su título cuando el nombre de la carpeta no lo contiene (y
  por tanto sólo la lectura del config puede acertar). Ambos fallan con el
  código anterior y pasan con el arreglo. Suite completa: 3232 pasan, 1 omitida,
  90 subtests; `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main` (ciclo 378) y en observación en
  `docs/bugs_en_observacion.md`.



## 2026-12-26 — El editor de código abre los archivos del usuario como UTF-8: un `.py` con BOM marca un error de sintaxis falso (R-3e9a7c15, ciclo 377)

Corrección **R-3e9a7c15** (auditoría interna del editor de código, issue #200;
sin reporte externo). No cambia el motor FlatCube/BlindCube, el formato
`.iflapp`/`.mexf`/`.asksome`, la API pública, la ley de nombres ni el método de
compilación: sólo la lectura de los archivos que abre el editor.

- **Síntoma.** `EditorWindow.open_file` abría el archivo elegido con
  `open(..., encoding="utf-8")`. Un guion `.py` guardado como «UTF-8 con BOM»
  —lo normal en Windows— se cargaba con el carácter `\ufeff` delante, y
  `check_syntax` (`compile(...)`) marcaba un **error de sintaxis en la línea 1**
  aunque el archivo fuera Python válido; el BOM también quedaba como carácter
  invisible. Un archivo guardado como «Unicode» (UTF-16) ni siquiera abría:
  `UnicodeDecodeError` mostraba el diálogo «No se pudo abrir». El diálogo de
  diferencias fallaba igual al leer el original en UTF-16 y mostraba el BOM como
  parte de la primera línea.
- **Causa.** Los tres lectores del editor (`open_file`, `DiffDialog._do_compare`
  y `DiffDialog.compare_with_content`) usaban `open(..., encoding="utf-8")`, el
  mismo defecto que las auditorías anteriores corrigieron en el resto de
  archivos del usuario. El `UnicodeDecodeError` —que es `ValueError`, no
  `OSError`— lo convertía en diálogo el `except Exception` de `open_file`, y en
  el diff cortaba la comparación.
- **Solución.** Un helper `_read_user_text()` lee con
  `lib.file_ops.read_text_tolerant()` (codificación real por BOM/UTF-16/UTF-8) y
  normaliza los saltos de línea como hacía el modo texto de `open()`. Lo usan
  los tres lectores, así que un archivo CRLF no aparece entero cambiado en el
  diff. Al guardar se sigue escribiendo UTF-8 sin BOM, como el resto de archivos
  del usuario.
- **Pruebas.** `tests/test_editor_open_encoding.py`, cinco casos: un `.py` con
  BOM abre sin `\ufeff` y compila; un `.txt` en UTF-16 abre con su contenido
  real; el diff contra un original UTF-16 no falla; un archivo CRLF abre
  normalizado; y un diff entre un original CRLF y contenido LF no marca como
  cambiadas las líneas que no lo están. Los tres primeros fallan con el código
  anterior; los dos de CRLF protegen la normalización. Suite completa: 3230
  pasan, 1 omitida, 90 subtests; `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main` (ciclo 377) y en observación en
  `docs/bugs_en_observacion.md`.


## 2026-12-26 — Un catálogo `lang/*.json` guardado como «Unicode» (UTF-16) o con BOM deja toda la interfaz en claves crudas (R-7b3e9d14, ciclo 376)

Corrección **R-7b3e9d14** (auditoría interna de los catálogos de idioma,
issue #199; sin reporte externo). No cambia el motor FlatCube/BlindCube, el
formato `.iflapp`/`.mexf`/`.asksome`, la API pública, la ley de nombres ni el
método de compilación: sólo la lectura de los catálogos `lang/*.json`.

- **Síntoma.** Un catálogo de idioma es un documento de texto que edita una
  persona. Guardado con el Bloc de notas como «Unicode» (UTF-16) —o como «UTF-8
  con BOM», que `json.load` también rechaza— el catálogo se descartaba entero:
  **toda la interfaz mostraba la clave cruda** (`sidebar.create_project` en vez
  de «Crear proyecto», `app.title` en vez del nombre de la aplicación) y lo
  mismo el CLI y la TUI, que pasan por `initialize_headless()`. Además, cambiar
  de idioma abortaba la retraducción en vivo, y un catálogo que no fuera un
  objeto JSON reventaba con `AttributeError`.
- **Causa.** `lib/i18n.py::_load_lang_file()` abría el archivo con
  `open(..., encoding="utf-8")` + `json.load()` dentro de un `except Exception`
  que sólo imprimía un aviso, así que la decodificación fallida se convertía en
  un catálogo vacío. Los cuatro lectores de `lib/live_i18n.py`
  (`_canonical_keys`, `reverse_index`, `_templates`, `_key_texts`) usaban
  `read_text(encoding="utf-8")` y capturaban `(OSError,
  json.JSONDecodeError)`; el `UnicodeDecodeError` es `ValueError`, no
  `JSONDecodeError`, de modo que escapaba desde `_canonical_keys()` y
  `retranslate_tree()` fallaba al cambiar de idioma.
- **Solución.** Los cinco lectores usan `lib.file_ops.read_json_tolerant()`, que
  deduce la codificación del contenido (BOM de UTF-8/UTF-16/UTF-32, UTF-16 sin
  BOM por el patrón de NUL y la codificación del sistema como respaldo), y
  capturan `(OSError, ValueError)`. Un catálogo que no sea un objeto JSON se
  ignora en vez de reventar. Las escrituras siguen en UTF-8 sin BOM
  (`tools/generate_lang_files.py`).
- **Pruebas.** `tests/test_language_catalog_encoding.py`, siete casos nuevos:
  `lang/es.json` en «Unicode» (UTF-16) y con BOM de UTF-8 siguen traduciendo,
  un idioma secundario (`en` en UTF-16, `de` con BOM) se lee con su propia
  codificación, `initialize_headless("en")` resuelve la cadena (camino del
  CLI/TUI), `live_i18n.reverse_index()` y `_key_texts()` funcionan con el
  catálogo en UTF-16, y un catálogo que no es objeto se ignora sin reventar.
  Los siete fallan con el código anterior (verificado con `git stash`). Suite
  completa: 3224 pasan, 1 omitida, 90 subtests; `pyflakes` y `py_compile`
  limpios.
- **Cierre.** Publicado en `main` (ciclo 376, issue #199) y en observación en
  `docs/bugs_en_observacion.md`. En el mismo ciclo se cerró el issue #198
  (R-5e9d1c42) al reverificar su corrección: `tests/test_details_xml_readers_encoding.py`
  → 26 pasan.


## 2026-12-26 — Un `details.xml` de la instalación en «Unicode» (UTF-16) impide arrancar la aplicación (R-5e9d1c42, ciclo 375)

Corrección **R-5e9d1c42** (auditoría interna de los metadatos de la instalación,
issue #198; sin reporte externo). No cambia el motor FlatCube/BlindCube, el
formato `.iflapp`/`.mexf`/`.asksome`, la API pública, la ley de nombres ni el
método de compilación: sólo la lectura del `details.xml` que describe la propia
instalación.

- **Síntoma.** Guardado con el Bloc de notas como «Unicode» (UTF-16), el
  `details.xml` de la instalación impedía arrancar la aplicación: cualquier
  invocación —la GUI incluida— moría antes de leer los argumentos con
  `UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff in position 0`.
  Además, la GUI y la TUI mostraban la versión como `Not available` /
  `desconocida` y `data/pm.data` guardaba `readonly.app_version = "0.0.0"`.
  Con «UTF-8 con BOM» todo funcionaba, así que el fallo sólo se veía al guardar
  en «Unicode».
- **Causa.** Tres lectores del `details.xml` de la instalación seguían
  decodificando por los bytes (`open(..., encoding="utf-8")` + `ET.parse`), el
  mismo defecto que R-5a8d3e72 corrigió en los lectores de proyecto:
  `lib/cliHandler.py` lo leía en el nivel de módulo para `__version__`, y el
  `UnicodeDecodeError` (que es `ValueError`, no `OSError`) no tenía `except`, de
  modo que el import de `lib.cliHandler` —que `main()` hace siempre— abortaba el
  arranque; `lib/app_version.py` convertía el fallo en `Not available` y
  `lib/pm_data.py` (`_detect_app_version`) en `0.0.0`.
- **Solución.** Los tres usan `lib.file_ops.read_xml_tolerant()`. El nuevo
  `_read_details_version()` de `lib/cliHandler.py` corre al importar y devuelve
  `""` si el archivo es ilegible, así que la aplicación arranca siempre y
  `--version` cae a «desconocida» en vez de morir. `scripts/ci_build.py`, que
  empaqueta la aplicación en el release, también leía `details.xml` con
  `ET.parse` y ahora usa el mismo lector (antes un archivo en UTF-16 abortaba el
  build con «Error al parsear details.xml»). Las escrituras siguen en UTF-8 sin
  BOM.
- **Pruebas.** `tests/test_details_xml_readers_encoding.py`, seis casos nuevos:
  la versión propia (`read_app_version`), `data/pm.data`
  (`_detect_app_version`), `cli_handler._read_details_version` y el guion de CI
  (`scripts/ci_build.py::get_metadata`) con UTF-8, «UTF-8 con BOM» y «Unicode»
  (UTF-16), más el respaldo con un `details.xml` corrupto. Los casos de UTF-16
  fallan con el código anterior (verificado con `git stash`). Reproducción de
  extremo a extremo: con el `details.xml` en UTF-16, `--app-version` moría y
  ahora imprime `Influent Package Maker v3.2.7-26.05-20.13`; `data/pm.data`
  registra la versión real, la TUI también y `scripts/ci_build.py` genera
  `Influent.packagemaker.v3.2.7-26.05-20.13-AlphaCube.iflapp`. Suite completa:
  3217 pasan, 1 omitida, 90 subtests; `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main` (ciclo 375, issue #198) y en observación en
  `docs/bugs_en_observacion.md`.


## 2026-12-26 — Un `.mexf` guardado como «Unicode» (UTF-16) no se instala, ni se compila, ni abre en el editor (R-4d9f7a23, ciclo 374)

Corrección **R-4d9f7a23** (auditoría interna de los documentos `.mexf`,
issue #197; sin reporte externo). No cambia el motor FlatCube/BlindCube, el
formato `.mexf`/`.asksome`, la API pública, la ley de nombres ni el método de
compilación: sólo la lectura del documento `.mexf`, que escribe una persona.

- **Síntoma.** Guardado con el Bloc de notas como «Unicode» (UTF-16), un `.mexf`
  válido dejaba de servir: `--install-mexf-shell` y el diálogo «Instalar
  extensiones MEXF» abortaban con `El documento .mexf no está en UTF-8: 'utf-8'
  codec can't decode byte 0xff in position 0`, la vista previa del instalador no
  mostraba ni el nombre ni la versión, `--compile-mexf` (el compilador de
  `.asksome`) rechazaba el proyecto, `--shell-plan` y `--debug-mexf` no podían
  cargar el documento, `detect_mexf_format()` respondía `unknown` (así que el
  mensaje hablaba de formato desconocido) y el editor `.mexf` ni siquiera abría
  el archivo: el `UnicodeDecodeError` escapaba de `open_mexf_editor`. Con
  «UTF-8 con BOM» la lectura funcionaba, así que el fallo se veía al guardar en
  «Unicode».
- **Causa.** Los lectores usaban `read_text(encoding="utf-8-sig")`, que acepta
  el BOM de UTF-8 pero no UTF-16 (donde el primer byte es `0xff`/`0xfe`).
  `parse_mexf()` convertía el `UnicodeDecodeError` en `MexfError`,
  `detect_mexf_format()` en `unknown`, la vista previa en `None` y el editor lo
  dejaba escapar.
- **Solución.** El documento se decodifica con
  `lib.file_ops.read_text_tolerant()` (BOM de UTF-8/UTF-16/UTF-32, UTF-16 sin
  BOM por el patrón de NUL y la codificación del sistema como respaldo), igual
  que el resto de archivos que edita el usuario. Lo aplican
  `lib/mexf_parser.parse_mexf()` y `detect_mexf_format()`,
  `packagemaker._mexf_preview_metadata()` y el nuevo
  `lib/mexf_editor_dialog.read_mexf_source()`, usado por `open_mexf_editor()`.
  El compilador `.asksome`, el plan de shell, el debugger y el CLI ya pasaban
  por `parse_mexf()`. Las escrituras siguen en UTF-8 sin BOM y un archivo
  realmente binario se sigue rechazando como «Formato .mexf desconocido».
- **Pruebas.** `tests/test_mexf_document_encoding.py` (17 casos: UTF-8, UTF-8
  con BOM, UTF-16, UTF-16 BE con BOM y UTF-16 LE sin BOM, con acentos en `name`
  y `args`): `detect_mexf_format`/`parse_mexf` con YAML v1 y JSON histórico, la
  vista previa del instalador, `load_shell_plan`, la compilación real a
  `.asksome` (`compile_mexf_project` + `extract_asksome`) y el cargador del
  editor; un documento binario sigue dando formato desconocido. Se actualizó
  `test_binary_mexf_is_reported_without_traceback`, que esperaba el mensaje
  «UTF-8» (ahora «desconocido»). Los casos de UTF-16 fallan con el código
  anterior. Suite completa: 3209 pasan, 1 omitida, 90 subtests; `pyflakes` y
  `py_compile` limpios.
- **Cierre.** Publicado en `main` (ciclo 374, issue #197) y en observación en
  `docs/bugs_en_observacion.md`.


## 2026-12-26 — Un `details.xml` con BOM o en UTF-16 rompe el build, el IDE y el actualizador (R-5a8d3e72, ciclo 373)

Corrección **R-5a8d3e72** (auditoría interna de los metadatos de proyecto,
issue #196; sin reporte externo). No cambia el motor FlatCube/BlindCube, el
formato `.iflapp`/`.mexf`/`.asksome`, la API pública, la ley de nombres ni el
método de compilación: sólo la lectura del `details.xml` que el usuario puede
abrir con un editor.

- **Síntoma.** Guardado con el Bloc de notas como «Unicode» (UTF-16), el
  `details.xml` de un proyecto rompía todo lo que lo lee: el build se detenía
  con `[ERROR] encoding specified in the XML declaration is incorrect`, el IDE
  de Proyectos, el dashboard y la TUI mostraban publisher, app, versión y autor
  como `Unknown`, MoonFix lo marcaba como XML corrupto (y perdía descripción,
  autor y etiquetas propias), `locate_project()` no reconocía la identidad del
  proyecto, el compilador `.mexf` abortaba con «details.xml inválido» y el
  actualizador no leía la versión instalada. Con «UTF-8 con BOM» el analizador
  sí aceptaba el archivo, así que el fallo sólo se veía en «Unicode».
- **Causa.** Los lectores usaban `ET.parse(path)`, que resuelve la codificación
  por los bytes. La plantilla declara `encoding="utf-8"`, de modo que un archivo
  UTF-16 conserva una declaración que ya no corresponde a sus bytes y expat
  aborta antes de analizar nada; cada `except` convertía ese error en identidad
  vacía o en un build fallido.
- **Solución.** `lib.file_ops.read_xml_tolerant()` decodifica el archivo con
  `read_text_tolerant()` (BOM, UTF-16/UTF-32 sin BOM por el patrón de NUL y la
  codificación del sistema como respaldo) y analiza el texto, así que la
  declaración deja de importar. Lo usan `lib/project_locator.py`,
  `lib/iflapp_ide.py`, `lib/blindcubeEngine/BuildThread.py` (`parse_details_xml`
  y la copia del `details.xml` al paquete), `lib/mexf_compiler.py`,
  `lib/project_diagnostics.py`, `lib/pm_dashboard.py`, `lib/moonFixWizard.py`,
  `lib/tui.py`, `lib/coreUpdater/core.py`, `lib/coreUpdater/workers.py`,
  `lib/cliHandler.py` (reparación headless) y `packagemaker.py` (carpeta
  personalizada del build y reparación de MoonFix). Las escrituras siguen en
  UTF-8 sin BOM.
- **Pruebas.** `tests/test_details_xml_readers_encoding.py` (17 casos: UTF-8 con
  BOM y UTF-16, con acentos en `name`/`author`): `read_xml_tolerant`,
  `read_metadata`, `read_details`, `parse_details_xml`, la copia al paquete con
  la plataforma objetivo, `read_project_details`, `check_project_issues` y
  `_rXml`; un `details.xml` realmente corrupto se sigue tratando como ilegible.
  Los casos de UTF-16 fallan con el código anterior. Suite completa: 3192 pasan,
  1 omitida, 90 subtests; `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main` (ciclo 373, issue #196) y en observación en
  `docs/bugs_en_observacion.md`.


## 2026-12-26 — Un `config/settings.json` con BOM o en UTF-16 rompe «Abrir con» y borra `BASE_DIR` (R-7d4c1a85, ciclo 372)

Corrección **R-7d4c1a85** (auditoría interna de la configuración de editores,
issue #195; sin reporte externo). No cambia el motor FlatCube/BlindCube, el
formato `.iflapp`/`.mexf`/`.asksome`, la API pública, la ley de nombres ni el
método de compilación: sólo la lectura y la escritura del `config/settings.json`
de la aplicación, que guarda el editor predeterminado y la carpeta de proyectos.

- **Síntoma.** Guardado con el Bloc de notas como «UTF-8 con BOM» o como
  «Unicode» (UTF-16), «Abrir con» no proponía el editor predeterminado y, al
  guardar otro, el archivo quedaba sólo con `default_editor`: se perdían
  `BASE_DIR` y las claves propias del usuario. En UTF-16 el diálogo ni siquiera
  abría: `UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff in position
  0` salía de `get_default_editor()` y guardar el editor predeterminado tampoco
  funcionaba.
- **Causa.** `get_default_editor()` y `save_default_editor()`
  (`lib/.walkcube/editorDetector.py`) leían el archivo con
  `read_text(encoding="utf-8")` y sólo capturaban
  `(json.JSONDecodeError, OSError)`. El BOM se tragaba como `{}` y el guardado
  escribía esa configuración vacía más la novedad; `UnicodeDecodeError` es
  `ValueError`, no `OSError`, así que en UTF-16 escapaba de las dos funciones.
- **Solución.** Un `_load_settings()` usa `lib.file_ops.read_json_tolerant()`
  (codificación por BOM y patrón de NUL) y un `_store_settings()` escribe con
  `write_json_atomic()`, como `config/project_config.json` (R-3c7f9a24) y
  `data/pm.data`. Ambas funciones capturan `(OSError, ValueError)`, así que un
  archivo ilegible se ignora. Si el módulo se carga como copia suelta, sin el
  paquete `lib`, se mantiene un respaldo mínimo (`utf-8-sig` y escritura
  directa). Las escrituras siguen en UTF-8 sin BOM.
- **Pruebas.**
  `tests/test_config_and_removeme_robustness.py::test_default_editor_survives_windows_encodings`
  (2 casos: UTF-8 con BOM y UTF-16): el editor predeterminado se lee, guardar
  otro conserva `BASE_DIR` y el archivo queda sin BOM. Ambos casos fallan con
  el código anterior (`UTF-16`: `UnicodeDecodeError`). Suite completa:
  3175 pasan, 1 omitida, 90 subtests; `pyflakes` limpio.
- **Cierre.** Publicado en `main` (ciclo 372, issue #195) y en observación en
  `docs/bugs_en_observacion.md`.


## 2026-12-26 — Un `config/project_config.json` con BOM o en UTF-16 borra el editor recordado de todos los proyectos (R-3c7f9a24, ciclo 372)

Corrección **R-3c7f9a24** (auditoría interna de la configuración local del
diálogo «Abrir con», issue #194; sin reporte externo). No cambia el motor
FlatCube/BlindCube, el formato `.iflapp`/`.mexf`/`.asksome`, la API pública, la
ley de nombres ni el método de compilación: sólo la lectura del
`config/project_config.json` que el usuario puede abrir con un editor.

- **Síntoma.** `config/project_config.json` guarda el editor elegido para cada
  proyecto en «Abrir con». Guardado con el Bloc de notas como «UTF-8 con BOM» o
  como «Unicode» (UTF-16), el diálogo olvidaba el editor de todos los proyectos
  (`[ERROR] Error cargando configuración: Unexpected UTF-8 BOM (decode using
  utf-8-sig)` o `'utf-8' codec can't decode byte 0xff in position 0`), y al
  elegir un editor para otro proyecto el archivo se reescribía desde la
  configuración vacía: las preferencias anteriores se perdían.
- **Causa.** `ProjectConfig.get_config()` (`lib/projectConfig.py`) abría el
  archivo con `open(..., encoding="utf-8")`. El BOM deja un `JSONDecodeError` y
  UTF-16 un `UnicodeDecodeError`, ambos capturados por el `except Exception`
  que devuelve `{}`; `save_config()` escribía después esa configuración vacía
  más la novedad.
- **Solución.** `get_config()` lee con `lib.file_ops.read_json_tolerant()`, que
  deduce la codificación por el BOM y el patrón de NUL, igual que `data/pm.data`,
  los ajustes del IDE, el `.gitignore` del paquete y el resto de archivos que el
  usuario puede editar. Las escrituras siguen en UTF-8 sin BOM
  (`write_json_atomic`). El import de `json`, que quedaba sin uso, se retiró.
- **Pruebas.**
  `tests/test_local_config_robustness.py::TestProjectConfigShapes::test_windows_encodings_keep_the_config`
  (2 casos: UTF-8 con BOM y UTF-16): las dos preferencias se leen bien y
  guardar una tercera no borra las anteriores; el archivo queda sin BOM. Los
  dos casos fallan con el código anterior. Suite completa: 3173 pasan, 1 omitida, 90 subtests;
  `pyflakes` limpio.
- **Cierre.** Publicado en `main` (ciclo 372, issue #194) y en observación en
  `docs/bugs_en_observacion.md`.


## 2026-12-25 — Un `.ipm-assetpck` con `metadata.json` en UTF-16 o con BOM no aplicaba los recursos (R-2b7e4c18, ciclo 371)

Corrección **R-2b7e4c18** (auditoría interna de los packs de recursos de MoonFix,
issue #193; sin reporte externo). No cambia el motor FlatCube/BlindCube, el
formato `.iflapp`/`.mexf`/`.asksome`, la API pública, la ley de nombres ni el
método de compilación: sólo la lectura del `metadata.json` que trae un pack de
recursos hecho por otra herramienta.

- **Síntoma.** Al cargar un `.ipm-assetpck` en MoonFix, un `metadata.json`
  guardado como «Unicode» (UTF-16) o como «UTF-8 con BOM» hacía aparecer «Error
  de Pack» y no rellenaba ningún campo, aunque el pack y sus imágenes fueran
  correctos: `No se pudo parsear el Asset Pack: 'utf-8' codec can't decode byte
  0xff in position 0` o `Unexpected UTF-8 BOM (decode using utf-8-sig)`. En
  Windows PowerShell escribe UTF-16 por omisión y el Bloc de notas añade BOM al
  guardar, así que es el caso normal de un pack generado allí.
- **Causa.** `MoonFixWizard.process_ipm_assetpck()` (`lib/moonFixWizard.py`)
  extraía el ZIP y abría `metadata.json` con `open(..., encoding="utf-8")`. El
  `JSONDecodeError` del BOM y el `UnicodeDecodeError` de UTF-16 (que es
  `ValueError`, no `OSError`) caían en el `except Exception` que muestra el
  diálogo de error.
- **Solución.** `metadata.json` se lee con `lib.file_ops.read_json_tolerant()`,
  que deduce la codificación por el BOM y el patrón de NUL, igual que el resto
  de archivos que llegan del usuario. Un pack realmente corrupto sigue
  mostrando el aviso. El import de `json` que quedaba sin uso se retiró.
- **Pruebas.** `tests/test_moonfix_assets.py::test_asset_pack_reads_metadata_with_bom_or_utf16`
  (2 casos: UTF-8 con BOM y UTF-16): el pack rellena el campo del logo, no
  muestra diálogo de error y el recurso acaba copiado en `app/product_logo.png`
  del proyecto. Ambos casos fallan con el código anterior. Suite completa:
  3172 pasan, 1 omitida, 90 subtests; `pyflakes` limpio.
- **Cierre.** Publicado en `main` (ciclo 371, issue #193) y en observación en
  `docs/bugs_en_observacion.md`.

## 2026-12-25 — Un `config/settings.json` con BOM o en UTF-16 borra la configuración del proyecto (R-4a8d2e93, ciclo 370)

Corrección **R-4a8d2e93** (auditoría interna de la configuración de proyecto,
issue #192; sin reporte externo). No cambia el motor FlatCube/BlindCube, el
formato `.iflapp`/`.mexf`/`.asksome`, la API pública, la ley de nombres ni el
método de compilación: sólo la lectura del `config/settings.json` que el usuario
puede abrir con un editor.

- **Síntoma.** Con `config/settings.json` guardado como «Unicode» (UTF-16) el
  build de BlindCube se detenía con `No se pudo leer config/settings.json:
  'utf-8' codec can't decode byte 0xff…` aunque el archivo fuera un JSON
  válido, el panel «IDE de Proyectos» compilaba todos los `.py` de la raíz
  (pruebas y utilidades incluidas) en vez de los `build.scripts` declarados,
  MoonFix lo daba por dañado y lo reconstruía desde la plantilla, y al guardar
  la inyección del `.env` el archivo se sustituía por `{"environment": …}`: se
  perdían `build.scripts` y las claves propias del autor. Con «UTF-8 con BOM»
  el build funcionaba, pero la inyección del `.env` dejaba el archivo sin BOM y
  con el resto de claves, así que ese caso ya era correcto.
- **Causa.** Los cuatro lectores usaban `read_text(encoding="utf-8-sig")`, que
  acepta el BOM pero no UTF-16: `FlangCompiler._load_scripts_to_compile()` y
  `BuildThread._persist_env_payload()` (`lib/blindcubeEngine/BuildThread.py`),
  `_declared_scripts()` (`lib/iflapp_ide.py`) y `_json_object_readable()`
  (`lib/makeselfEngine/templates.py`). El `UnicodeDecodeError` es
  `ValueError`, no `OSError`, y cada llamador lo trataba como «sin ajustes» o
  reiniciaba el contenido.
- **Solución.** Los cuatro lectores usan `lib.file_ops.read_json_tolerant()`,
  que deduce la codificación por el BOM y el patrón de NUL, igual que ya hacen
  `data/pm.data`, la cola de reportes, los ajustes del IDE, el `.gitignore` del
  paquete y el `details.xml` de MoonFix. `_persist_env_payload()` deja de
  sobrescribir un `settings.json` que no puede leer: avisa y conserva el
  archivo, de modo que un documento truncado tampoco pierde lo que quede. Las
  escrituras siguen en UTF-8 sin BOM, así que el archivo queda normalizado tras
  el primer guardado.
- **Pruebas.** `tests/test_project_settings_encoding.py` (10 casos: scripts
  declarados en el build y en el IDE con UTF-16 y con BOM, inyección del `.env`
  que conserva el resto de claves y normaliza a UTF-8, archivo ilegible que no
  se sobrescribe y MoonFix que respeta un `settings.json` legible y reconstruye
  sólo el truncado). Los cinco casos de UTF-16 y el del archivo ilegible fallan
  con el código anterior. Suite completa: 3170 pasan, 1 omitida, 90 subtests;
  `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main` (ciclo 370, issue #192) y en observación en
  `docs/bugs_en_observacion.md`.

## 2026-12-25 — Un manifiesto de extensión guardado en UTF-16 no se instala y el diálogo no avisa (R-8c3a7f12, ciclo 369)

Corrección **R-8c3a7f12** (auditoría interna de las extensiones del sidebar,
issue #191; sin reporte externo). No cambia el motor FlatCube/BlindCube, el
formato `.iflapp`/`.mexf`/`.asksome`, la API pública, la ley de nombres ni el
método de compilación: sólo la lectura del manifiesto `.yaml` que declara una
extensión.

- **Síntoma.** Una extensión instalada desde Configuración → Extensiones con el
  manifiesto guardado como «Unicode» (UTF-16) no se instalaba y el diálogo no
  mostraba ningún mensaje: la acción terminaba con una traza en la consola y sin
  texto de estado. Un manifiesto UTF-16 ya colocado en `data/addons/` tampoco se
  cargaba: el addon desaparecía del sidebar y `Addon.skipped` guardaba un
  mensaje de códec (`'utf-8' codec can't decode byte 0xff…`) en vez del motivo
  real. Con «UTF-8 con BOM» la instalación funcionaba, pero la copia instalada
  conservaba el BOM.
- **Causa.** `lib/addons_engine.py` abría los manifiestos con
  `read_text(encoding="utf-8")`, tanto en `_read_directory()` (carga de
  `lib/addons/`, `addons/` y `data/addons/`) como en `install_addon()`. En
  UTF-16 lanza `UnicodeDecodeError`, que no es `OSError`: el cargador lo anotaba
  como manifiesto roto y el instalador lo dejaba escapar sin convertirlo en
  `AddonError`, así que `SettingsPanel._install_addon()` —que sólo captura
  `AddonError`— no podía informar del fallo.
- **Solución.** Los dos lectores usan `lib.file_ops.read_text_tolerant()`, que
  deduce la codificación por el BOM y por el patrón de NUL, igual que ya hacen
  `data/pm.data`, la cola de reportes, los ajustes del IDE, el `.gitignore` del
  paquete y el `details.xml` de MoonFix. La escritura sigue en UTF-8, así que la
  copia instalada queda normalizada y sin BOM; el manifiesto ilegible se
  convierte en `AddonError` y la interfaz lo muestra.
- **Pruebas.** `tests/test_addons_engine.py::LoadOrderTest::test_manifest_saved_in_utf16_still_loads`,
  `…::test_manifest_saved_with_bom_still_loads`,
  `tests/test_addons_install.py::InstallAddonTest::test_accepts_a_manifest_saved_in_utf16`,
  `…::test_accepts_a_manifest_saved_with_bom` y
  `…::test_undecodable_manifest_raises_addon_error`. Los tres primeros fallan
  con el código anterior. Suite completa en verde; `pyflakes` y `py_compile`
  limpios.
- **Cierre.** Publicado en `main` (ciclo 369, issue #191) y en observación en
  `docs/bugs_en_observacion.md`.

## 2026-12-25 — Un `.gitignore` con BOM o en UTF-16 deja el paquete con los archivos excluidos (R-9a7d3e61, ciclo 368)

Corrección **R-9a7d3e61** (auditoría interna de la selección de archivos del
paquete, issue #190; sin reporte externo). No cambia el motor FlatCube/BlindCube,
el formato `.iflapp`/`.mexf`/`.asksome`, la API pública, la ley de nombres ni el
método de compilación: sólo la lectura del `.gitignore` que decide qué entra en
el paquete.

- **Síntoma.** Con el `.gitignore` del proyecto guardado por el Bloc de notas
  como «UTF-8 con BOM», el primer patrón quedaba como `\ufeffsecrets/` y no
  casaba con nada, así que esa carpeta viajaba al paquete. Guardado como
  «Unicode» (UTF-16), el lector descartaba **todos** los patrones y el paquete
  se llevaba todo lo que el usuario había excluido. En ambos casos el fallo era
  silencioso: el build terminaba bien y sólo se veía al abrir el paquete.
- **Causa.** `FlangCompiler._read_gitignore_lines()`
  (`lib/blindcubeEngine/BuildThread.py`) abría el archivo con
  `read_text(encoding="utf-8")`. En UTF-16 lanzaba `UnicodeDecodeError`, que el
  `except` convertía en «sin patrones»; en UTF-8 con BOM el `\ufeff` se quedaba
  dentro del primer patrón. Los `.gitignore` anidados usan la misma función, así
  que el defecto se multiplicaba por carpeta.
- **Solución.** El lector usa `lib.file_ops.read_text_tolerant()`, que deduce la
  codificación por el BOM y por el patrón de NUL, igual que ya hacen
  `data/pm.data`, la cola de reportes y los ajustes del IDE. No se toca la
  escritura ni la semántica de los patrones.
- **Pruebas.** `tests/test_package_gitignore_paths.py::test_gitignore_saved_with_bom_or_utf16_still_excludes`
  (2 casos: BOM y UTF-16, con `.gitignore` en la raíz y anidado; ambos fallan
  con el código anterior). Suite completa: 3155 pruebas en verde (1 omisión
  esperada, 90 subtests); `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main` (ciclo 368, issue #190) y en observación en
  `docs/bugs_en_observacion.md`.



## 2026-12-25 — Los ajustes locales del IDE con BOM o en UTF-16 revientan el dashboard (R-5f2a7b91, ciclo 367)

Corrección **R-5f2a7b91** (auditoría interna de los almacenes locales del IDE,
issue #189; sin reporte externo). No cambia el motor FlatCube/BlindCube, el
formato `.iflapp`/`.mexf`/`.asksome`, la API pública, la ley de nombres ni el
método de compilación: sólo la lectura de los ajustes locales que el usuario
puede abrir con un editor.

- **Síntoma.** Con `data/pmCodeEditor/editor_config.json` guardado como
  «Unicode» (UTF-16), el panel «IDE de Proyectos» abortaba al abrirse con
  `UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff`, guardar los
  ajustes del editor lanzaba el mismo error sin guardar nada y el gestor de
  Python portable no cargaba la lista de instalaciones. Con «UTF-8 con BOM» no
  reventaba, pero el contenido se descartaba en silencio: el dashboard arrancaba
  con los valores por defecto y el siguiente guardado sobrescribía el archivo,
  perdiendo `recent_projects` y el intérprete elegido.
- **Causa.** `DashboardWindow.load_config()` (`lib/pm_dashboard.py`),
  `save_editor_settings()` y `EditorWindow._load_editor_config()`
  (`pmCodeEditor.py`) y `PythonPortableManager._load_config()`
  (`lib/python_portable_manager.py`) abrían el archivo con
  `open(..., encoding="utf-8")`. `UnicodeDecodeError` es `ValueError`, no
  `OSError` ni `json.JSONDecodeError`, así que escapaba de los `except`
  existentes, y `json.load` rechaza el BOM sin que el archivo se recupere.
- **Solución.** Los cuatro lectores usan `lib.file_ops.read_json_tolerant()`
  —que deduce la codificación del contenido— y capturan `(OSError, ValueError)`.
  Las escrituras siguen siendo `write_json_atomic` en UTF-8 sin BOM, así que el
  archivo queda normalizado tras el primer guardado.
- **Pruebas.** `tests/test_ide_config_encoding.py` (10 casos: dashboard con
  UTF-16 y con BOM conservando proyectos recientes e intérprete, normalización
  a UTF-8 sin BOM al guardar, fusión de ajustes del editor sobre un archivo con
  BOM o UTF-16, carga del editor y del gestor de Python portable con ambas
  codificaciones); los diez fallan con el código anterior. Suite completa: 3153
  pruebas en verde (1 omisión esperada); `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main` (ciclo 367, issue #189) y en observación en
  `docs/bugs_en_observacion.md`.


## 2026-12-25 — MoonFix repara un `details.xml` guardado con BOM o en UTF-16 (R-4b8e1d37, ciclo 366)

Corrección **R-4b8e1d37** (auditoría interna de los metadatos de proyecto,
issue #188; sin reporte externo). No cambia el motor FlatCube/BlindCube, el
formato `.iflapp`/`.mexf`/`.asksome`, la API pública, la ley de nombres ni el
método de compilación: sólo la lectura del `details.xml` que escribe el autor.

- **Síntoma.** Un `details.xml` guardado como «UTF-8 con BOM» o «Unicode»
  (UTF-16) rompía la herramienta que existe para reconstruirlo. MoonFix
  abortaba con `UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff`
  **después** de haber creado carpetas y marcadores, y el archivo quedaba como
  estaba. El CLI imprimía `[WARN] no se pudo leer details.xml` y la reparación
  perdía la descripción, el año, la marca temporal de `<version>` y las
  etiquetas propias del autor (`homepage`, `email`…). La TUI mostraba el error
  del códec en lugar del archivo.
- **Causa.** `repair_project_from_templates()` comparaba el archivo actual con
  el renderizado de la plantilla usando `read_text(encoding="utf-8")` dentro de
  un `try/except OSError`; `UnicodeDecodeError` es `ValueError`, no `OSError`,
  así que escapaba. Los demás lectores usaban `ET.parse(path)`, que resuelve la
  codificación por los bytes y aborta con «encoding specified in the XML
  declaration is incorrect» cuando el archivo conserva la declaración
  `encoding="utf-8"` de la plantilla pero está guardado en UTF-16.
- **Solución.** `lib/makeselfEngine/templates.py` añade `_details_root()`, que
  decodifica con `read_text_tolerant()` y analiza el texto (la declaración deja
  de importar), y lo usan `_preserve_details_extras`,
  `_existing_details_fields` y `_existing_timestamp`. La comparación de la
  reparación decodifica tolerante y reescribe el archivo en UTF-8 sin BOM
  cuando venía con BOM o en UTF-16. `lib/cliHandler.py` lee el `details.xml` de
  `--repair-project` de la misma forma, así que la identidad y la descripción
  salen del propio archivo. `lib/tui.py` usa `read_text_tolerant()` en
  `_show_details_xml`. Un `details.xml` idéntico sigue sin reescribirse: la
  recencia del proyecto ordena por `mtime` en `locate_project()`.
- **Pruebas.** `tests/test_details_xml_encoding.py` (7 casos: UTF-16 reparado a
  UTF-8, metadatos del autor conservados, BOM normalizado, segunda reparación
  que no toca el archivo, `details.xml` con CRLF intacto, la TUI mostrando el
  archivo y `--repair-project` de extremo a extremo); los cinco principales
  fallan con el código anterior. Suite completa: 3143 pruebas en verde (1
  omisión esperada); `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main` (ciclo 366, issue #188) y en observación en
  `docs/bugs_en_observacion.md`.


## 2026-12-25 — El diálogo de instalación de extensiones `.mexf` instala la integración de shell de verdad (R-8f4d2a71, ciclo 365)

Corrección **R-8f4d2a71** (auditoría interna de la instalación de extensiones,
issue #187; sin reporte externo). No cambia el motor FlatCube/BlindCube, el
formato `.mexf`/`.iflapp`/`.asksome`, la API pública, la ley de nombres ni el
método de compilación: sólo el camino que ejecuta la instalación declarada en
el documento.

- **Síntoma.** El botón «Instalar extensiones» del diálogo de instalación
  (`--install-mexf`, la entrada «Instalar Extensiones» del menú contextual de
  un `.mexf`) no instalaba nada. Con un `.mexf` canónico —YAML v1, el formato
  que escribe la propia aplicación y el del `example.mexf` del repositorio— el
  diálogo terminaba en `JSONDecodeError: Expecting value: line 1 column 1` y no
  escribía nada. Con un documento JSON mostraba «Extensiones MEXF instaladas
  correctamente» tras contar sus claves, pero tampoco registraba MIME, menús,
  accesos ni variables de entorno: la integración de shell nunca llegaba al
  sistema.
- **Causa.** `PackageTodoGUI._ejecutarInstalacionMexf()` abría el archivo con
  `open(..., encoding="utf-8")` + `json.load` y se limitaba a leer
  `mimetypes`/`context_menus` para el log. Nunca llamaba al instalador real,
  `lib.mexf_shell.install_plan()`, que es el que usa `--install-mexf-shell` y
  el que entiende el YAML v1 con `lib.mexf_parser.parse_mexf()`. Es el mismo
  defecto de lectura que R-2e9a7c41 corrigió en la vista previa del diálogo
  (ciclo 362), pero en el camino que ejecuta la instalación.
- **Solución.** `lib/mexf_shell.py` expone `install_file()`, que carga el plan
  del documento y lo instala en un paso, para que ningún llamador repita una
  de las dos mitades. El diálogo lo usa: escribe la integración de shell real
  (MIME, accesos, `servicemenus`, `environment.d` y miniaturas), registra cada
  archivo escrito y cada omisión, confirma cuántos archivos instaló y, si el
  documento no declara ninguna extensión, avisa en vez de dar la instalación
  por buena. Las claves nuevas `dialog.mexf_installed` y
  `dialog.mexf_nothing_to_install` están en los 14 catálogos.
- **Pruebas.** `tests/test_mexf_install_dialog.py` (8 casos: el `example.mexf`
  del repositorio, un YAML v1 con asociaciones, menús y entorno, el JSON
  histórico, un documento sin secciones de shell y los cuatro desenlaces del
  diálogo —éxito con recuento, nada que instalar, error de escritura y error de
  lectura—); dos de ellos fallan con el código anterior. Sigue pasando
  `tests/test_mexf_shell.py` y la suite de idioma
  (`test_cli_i18n`, `test_i18n_curated`, `test_live_language_switch`,
  `test_editor_ui_i18n`). Suite completa: 3136 pruebas y 90 subtests en verde
  (1 omisión esperada); `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main` (ciclo 365, issue #187) y en observación en
  `docs/bugs_en_observacion.md`.


## 2026-12-25 — El `details.xml` fabricado al instalar una carpeta se escapa y lleva la versión canónica (R-7a2c9f53, ciclo 364)

Corrección **R-7a2c9f53** (auditoría interna de los metadatos de instalación,
issue #186; sin reporte externo). No cambia el motor FlatCube/BlindCube, el
formato `.iflapp`/`.mexf`/`.asksome`, la API pública, la ley de nombres ni el
método de compilación: sólo el XML de metadatos que se fabrica cuando falta.

- **Síntoma.** Al instalar una carpeta en Fluthin Apps («instalar desde
  carpeta»), si el nombre de la carpeta llevaba `&` o `<` la aplicación
  instalada quedaba con un `details.xml` mal formado. El `updater.py` que viaja
  con la aplicación hace `ET.parse("details.xml")`, así que registraba «No se
  pudo leer details.xml» y no comprobaba actualizaciones; MoonFix y el
  localizador de proyectos tampoco podían leer su identidad. Con una carpeta
  canónica, además, el `details.xml` fabricado escribía `<version>v1.2</version>`
  y perdía la marca temporal: como el actualizador da por al día cuando
  `remoto == datos["version"]` y el `details.xml` del repositorio publica
  `v1.2-26.12-06.03`, ofrecía y descargaba la misma actualización en cada
  arranque. El editor `.mexf` tenía el mismo defecto: `compile_source()` con un
  nombre que llevara `&` abortaba con `MexfCompileError: details.xml inválido`.
- **Causa.** `write_missing_details_xml()` (`lib/coreUpdater/installer.py`) y
  `compile_source()` (`lib/mexf_editor.py`) construían el XML interpolando las
  cadenas en un f-string, sin escaparlas; el primero tomaba `version` de
  `parse_project_folder()`, que separa la marca temporal en su propia clave, y
  la descartaba. El resto de la aplicación no tiene el problema: los proyectos
  se crean con `ElementTree` y `lib/mexf_shell.py` ya usa `escape()` y
  `_xml_attribute()`.
- **Solución.** Los dos caminos escapan cada valor con
  `xml.sax.saxutils.escape`. La versión del `details.xml` instalado se compone
  como `vX.x[.z]-YY.MM-HH.MM` cuando el nombre de la carpeta es canónico y
  aporta la marca temporal; si el nombre no es canónico se conserva la versión
  base `v1.0`, porque inventar la hora de instalación no es la del build. No se
  sobrescribe un `details.xml` existente, como antes.
- **Pruebas.** `tests/test_details_xml_escaping.py` (8 casos: `&`, `<`,
  comillas, versión canónica con marca temporal, versión base sin nombre
  canónico, carpeta con `details.xml` propio y los dos caminos del editor
  `.mexf`); seis fallan con el código anterior. Se actualizó la aserción de
  `tests/test_install_package_flow.py`, que fijaba la versión sin marca
  temporal. Suite completa: 3128 pasan, 1 omitida, 90 subtests; `pyflakes` y
  `py_compile` limpios.
- **Cierre.** Publicado en `main` (ciclo 364, issue #186) y en observación en
  `docs/bugs_en_observacion.md`.


## 2026-12-25 — La cola de reportes y el historial de AIDE leen la codificación real del archivo (R-3b8e5d14, ciclo 363)

Corrección **R-3b8e5d14** (auditoría interna de los almacenes locales de
usuario, issue #185; sin reporte externo). No cambia el motor
FlatCube/BlindCube, el formato `.iflapp`, la API pública, la ley de nombres ni
el método de compilación: sólo la lectura de dos archivos de datos del usuario.

- **Síntoma.** Con `data/report_queue.json` guardado por el Bloc de notas como
  «UTF-8 con BOM» o en «Unicode» (UTF-16), la página de Reportes mostraba que no
  había reportes pendientes y los que esperaban envío desaparecían para
  siempre. Con `data/aide_history.json` en esas mismas codificaciones, AIDE
  arrancaba sin conversación y, al guardar la del usuario activo, se borraban
  las conversaciones de los demás usuarios del equipo. `report_sent.json`
  fallaba igual, así que un fallo ya enviado se volvía a encolar y a comentar en
  su issue.
- **Causa.** `report_queue._read()` / `record_sent()` / `already_sent()` y
  `aide_history._read_all()` leían siempre con
  `read_text(encoding="utf-8")`. `json` responde `Unexpected UTF-8 BOM` ante un
  «UTF-8 con BOM» y `UnicodeDecodeError` ante UTF-16; el `except` lo convertía
  en cola vacía o historial vacío y el siguiente guardado sobrescribía el
  archivo del usuario. Es la misma clase de fallo que R-4f8c2e91 (ciclo 354,
  `requirements.txt`), R-4d7b1a96 (ciclo 360, `.env`) y R-6e4c1a92 (ciclo 361,
  `data/pm.data` y `config/settings.json`); la cola y el historial eran los
  últimos lectores que seguían leyendo siempre UTF-8.
- **Solución.** `lib/file_ops.py` expone `read_text_tolerant()` y
  `read_json_tolerant()`, que deducen la codificación del contenido (BOM de
  UTF-8/UTF-16/UTF-32, UTF-16 sin BOM por el patrón de NUL y la codificación del
  sistema como respaldo) reutilizando `decode_requirements_bytes()`. La cola de
  reportes, su almacén de huellas y el historial de AIDE leen por esa vía, y
  `PMDataStore._read_json_file()` delega en el mismo lector para no mantener dos
  implementaciones. Los archivos se siguen escribiendo en UTF-8 sin BOM y un
  archivo realmente corrupto se sigue ignorando, como antes.
- **Pruebas.** `tests/test_user_store_encoding.py` (18 casos: UTF-8 con BOM,
  UTF-16 con BOM y UTF-16 sin BOM para la cola, las huellas ya reportadas y el
  historial por usuario, más las guardas de archivo corrupto y de escritura en
  UTF-8 sin BOM); 15 de ellos fallan con el código anterior. Siguen pasando
  `tests/test_aide_history.py`, `tests/test_aide_history_identity.py`,
  `tests/test_pm_data_encoding.py` y `tests/test_report_page_ui.py`. Suite
  completa: 3120 pasan, 1 omitida, 90 subtests; `pyflakes` y `py_compile`
  limpios.
- **Cierre.** Publicado en `main` (ciclo 363, issue #185) y en observación en
  `docs/bugs_en_observacion.md`.


## 2026-12-25 — La vista previa del instalador `.mexf` lee el formato canónico (R-2e9a7c41, ciclo 362)

Corrección **R-2e9a7c41** (auditoría interna de la vista previa de extensiones,
issue #184; sin reporte externo). No cambia el motor FlatCube/BlindCube, el
formato `.mexf` ni `.iflapp`, la API pública, la ley de nombres ni el método de
compilación: sólo la lectura que alimenta el diálogo de instalación.

- **Síntoma.** Al abrir el diálogo de instalación de una extensión `.mexf`
  (`--install-mexf` o «Instalar extensión») sólo se veía el nombre del archivo.
  La línea de detalles con **Nombre / Versión / Descripción** no aparecía nunca,
  ni con el `example.mexf` del propio repositorio.
- **Causa.** `_mexf_preview_metadata()` leía el documento con
  `open(..., encoding="utf-8")` + `json.load()` y buscaba `name`/`version`/
  `description` en la raíz del objeto. El formato canónico de `.mexf` es el
  YAML v1 (`format: mexf`, `version: 1`) con esos datos dentro de `metadata`, así
  que `json.load` lanzaba `JSONDecodeError` y la función devolvía `None`. El
  resto de la aplicación ya usa `lib/mexf_parser.parse_mexf()` (YAML v1, JSON
  histórico y BOM); la vista previa era el único lector que seguía en JSON plano.
  Un `.mexf` guardado con BOM fallaba igual.
- **Solución.** `_mexf_preview_metadata()` lee el texto con `utf-8-sig` y acepta
  el YAML v1 (bloque `metadata`) y el JSON histórico (claves en la raíz). No usa
  `parse_mexf()` a propósito: su validación estricta escondería el nombre de un
  documento con un error en otra sección, y la instalación ya lo valida. En un
  documento YAML la `version` de la raíz es la del formato, así que no se toma
  como versión de la aplicación. Sin ningún dato legible sigue devolviendo
  `None`, y un `.mexf` mal formado no impide abrir el diálogo.
- **Pruebas.** `tests/test_mexf_preview_metadata.py` (7 casos: YAML v1, YAML con
  BOM, JSON con BOM, `example.mexf` del repositorio, claves en la raíz, campos
  incompletos y documentos sin metadatos); cinco de ellos fallan con el código
  anterior. Las pruebas existentes de la vista previa
  (`tests/test_config_and_removeme_robustness.py`) siguen pasando. Suite
  completa: 3102 pasan, 1 omitida, 90 subtests; `pyflakes` y `py_compile`
  limpios.
- **Cierre.** Publicado en `main` (ciclo 362, issue #184) y en observación en
  `docs/bugs_en_observacion.md`.


## 2026-12-25 — La configuración guardada con BOM o en UTF-16 no se descarta (R-6e4c1a92, ciclo 361)

Corrección **R-6e4c1a92** (auditoría interna de la configuración persistente,
issue #183; sin reporte externo). No cambia el motor FlatCube/BlindCube, el
formato `.iflapp`, la API pública, la ley de nombres ni el método de
compilación: sólo la lectura de `data/pm.data` y del `config/settings.json`
legado.

- **Síntoma.** Tras editar `data/pm.data` a mano y guardarlo con el Bloc de
  notas, la aplicación arrancaba como si no hubiera configuración: idioma `es`,
  `base_dir` y `fluthin_apps` vacías, apariencia por defecto y sin sesión de
  GitHub. El siguiente guardado dejaba el archivo con esos valores por defecto,
  así que lo que el usuario había escrito se perdía. El `config/settings.json`
  legado con BOM tampoco se importaba nunca.
- **Causa.** `PMDataStore.load()` y `load_merged_app_config()` leían con
  `open(..., encoding="utf-8")`. `json.load` responde `Unexpected UTF-8 BOM
  (decode using utf-8-sig)` ante un «UTF-8 con BOM» y lanza
  `UnicodeDecodeError` ante «Unicode» (UTF-16); el `except` lo convertía en
  `data = {}`, `_ensure_structure()` rellenaba con `DEFAULT_USER` y el `save()`
  posterior sobrescribía el archivo del usuario. Es la misma clase de fallo que
  R-4f8c2e91 (ciclo 354) y R-4d7b1a96 (ciclo 360) corrigieron para el
  `requirements.txt` y el `.env` del proyecto.
- **Solución.** `_read_json_file()` lee los bytes y los decodifica con
  `decode_requirements_bytes()`, que deduce la codificación del contenido (BOM
  de UTF-8/UTF-16/UTF-32, UTF-16 sin BOM por el patrón de NUL y la codificación
  del sistema como respaldo). `load()` y la migración del archivo legado usan
  ese lector. El formato de `pm.data` y el de `settings.json` no cambian.
- **Pruebas.** `tests/test_pm_data_encoding.py` (4 casos: UTF-8 con BOM, UTF-16,
  guardado posterior a la lectura sin reinicio y migración del
  `settings.json` legado con BOM); los cuatro fallan con el código anterior. Las
  pruebas existentes de la migración, la corrupción y las rutas siguen pasando.
  Suite completa: 3093 pasan, 1 omitida, 90 subtests; `pyflakes` y `py_compile`
  limpios.
- **Cierre.** Publicado en `main` (ciclo 361, commit `da71477`, issue #183) y en
  observación en `docs/bugs_en_observacion.md`.

## 2026-12-25 — El `.env` del proyecto se lee con su codificación real (R-4d7b1a96, ciclo 360)

Corrección **R-4d7b1a96** (auditoría interna de la inyección de entorno del
build, issue #182; sin reporte externo). No cambia el motor FlatCube/BlindCube,
el formato `.iflapp`, la API pública, la ley de nombres ni el método de
compilación: sólo la lectura del `.env` del proyecto antes de empaquetar.

- **Síntoma.** Al empaquetar un proyecto con `.env`, la aplicación compilada
  arrancaba sin la configuración que el usuario había escrito. Según cómo se
  hubiera guardado el archivo, el diálogo mostraba variables que no existían,
  ninguna o nombres con caracteres invisibles.
- **Causa.** `parse_env_file()` leía siempre con
  `read_text(encoding="utf-8")`. Un `.env` guardado por el Bloc de notas como
  «UTF-8 con BOM» anteponía `\ufeff` a la primera clave (`\ufeffAPI_URL`, que
  ninguna aplicación lee); «Unicode» (UTF-16 con BOM) lanzaba
  `UnicodeDecodeError` y el `except` devolvía `{}`, así que no se inyectaba
  nada; y un UTF-16 sin BOM se decodificaba como UTF-8 sin error, con un `\x00`
  entre cada carácter (`A\x00P\x00I\x00…`). Es la misma clase de fallo que
  R-4f8c2e91 corrigió para el `requirements.txt` (ciclo 354).
- **Solución.** `parse_env_file()` lee los bytes y los decodifica con
  `decode_requirements_bytes()`, que deduce la codificación del contenido (BOM
  de UTF-8/UTF-16/UTF-32, UTF-16 sin BOM por el patrón de NUL y la codificación
  del sistema como respaldo). El formato del payload y de `config/settings.json`
  no cambia.
- **Pruebas.** `tests/test_build_preflight.py::test_parse_env_reads_a_file_saved_with_bom_or_utf16`
  cubre UTF-8 con BOM, UTF-16 LE/BE con BOM y UTF-16 LE sin BOM; falla con el
  código anterior en los cuatro casos. Las pruebas existentes del `.env`
  (comentarios en línea, comillas, escapes) siguen pasando.
- **Cierre.** Publicado en `main` (ciclo 360) y en observación en
  `docs/bugs_en_observacion.md`.

## 2026-12-24 — El generador de miniaturas entiende las URIs `file://` (R-5d9b3e71, ciclo 359)

Corrección **R-5d9b3e71** (auditoría interna de la integración con el shell,
issue #180; sin reporte externo). No cambia el motor FlatCube/BlindCube, el
formato `.iflapp`, la API pública, la ley de nombres ni el método de
compilación: sólo la entrada del generador de miniaturas.

- **Síntoma.** Ningún `.iflapp` ni `.asksome` mostraba la vista previa de su
  icono en el escritorio (al pasar el cursor, en el panel de propiedades o en
  el selector de archivos) después de `--install-shell-integration` o
  `--install-mexf-shell`, aunque el paquete llevara icono y el `.thumbnailer`
  estuviera registrado.
- **Causa.** El protocolo de miniaturas de freedesktop pasa `%i` y `%o` como
  URIs (`file:///home/usuario/paquete.iflapp`), no como rutas.
  `_thumbnail_main()` hacía `Path(argv[0])`, `Path("file:///…").is_file()` es
  falso, `detect_kind()` devolvía `unknown` y el proceso salía con 1 antes de
  exportar el icono. Las rutas con espacios llegaban además como `%20`.
- **Solución.** `_local_path()` convierte las URIs `file://` en rutas locales
  (descodificando `%XX` con `unquote`) y rechaza las remotas (`http://…`, o un
  `file://` con un equipo distinto de `localhost`); una unidad de Windows
  (`C:\…`) se sigue tratando como ruta. `_thumbnail_main()` usa ese traductor
  para la entrada y la salida y devuelve 1 si el URI no es local.
- **Pruebas.** `tests/test_native_shell.py::test_thumbnail_main_accepts_the_file_uris_of_the_protocol`
  (paquete en una carpeta con espacios, entrada y salida como URIs; falla con el
  código anterior) y `::test_thumbnail_main_refuses_a_remote_uri`. Suite
  completa: 3088 pasan, 1 omitida, 90 subtests; `pyflakes` y `py_compile`
  limpios.
- **Cierre.** Publicado en `main` (ciclo 359, commit `b1c53b1`) y en observación
  en `docs/bugs_en_observacion.md`.

## 2026-12-24 — El ejecutable entrecomillado del `.mexf` pierde el `.exe` y `%f` va suelto (R-1f7c4a28, ciclo 359)

Corrección **R-1f7c4a28** (auditoría interna de la integración con el shell,
issue #181; sin reporte externo). No cambia el motor FlatCube/BlindCube, el
formato `.iflapp`, la API pública, la ley de nombres ni el método de
compilación: sólo cómo `lib/mexf_shell.py` escribe la línea `Exec=` de los
`.desktop`.

- **Síntoma.** Un `.mexf` que declara el ejecutable de Windows entrecomillado
  —necesario cuando la ruta lleva espacios—
  (`'"C:\Program Files\Demo\demo.exe" --open "%1"'`) generaba
  `Exec="C:\Program Files\Demo\demo.exe" --open "%f"`. En freedesktop ese
  `demo.exe` no existe, así que el lanzador fallaba; además el código de campo
  quedaba dentro de un argumento entrecomillado, algo que la especificación de
  `.desktop` deja indefinido, y los argumentos con caracteres reservados no se
  escapaban.
- **Causa.** `_WINDOWS_EXE_RE` estaba anclada al principio de la línea
  (`^[^\s"]+\.exe(?=\s|$)`), de modo que no reconocía el ejecutable cuando iba
  entre comillas; y el marcador `%1` se sustituía sobre el texto completo,
  conservando las comillas del propio `.mexf`.
- **Solución.** El comando se divide en argumentos como lo haría el shell
  (`_exec_argv()`), el primer argumento pierde `.exe` (`_WINDOWS_EXE_RE` pasa a
  ser un sufijo), los marcadores `%1`/`%V`/`%v`/`%L`/`%l` se emiten como el
  argumento `%f` completo y cada argumento con caracteres reservados se
  entrecomilla escapando `\`, `"`, `$` y la comilla invertida
  (`_exec_argument()`).
- **Pruebas.** `tests/test_mexf_shell.py::test_desktop_entries_quote_and_strip_a_quoted_windows_executable`
  y `::test_desktop_entries_escape_reserved_characters_inside_quotes` fallan con
  el código anterior; `::test_desktop_entries_quote_commands_whose_path_has_spaces`
  y la prueba existente del `.exe` sin comillas siguen cubriendo el caso ya
  conocido. Suite completa: 3088 pasan, 1 omitida, 90 subtests; `pyflakes` y
  `py_compile` limpios.
- **Cierre.** Publicado en `main` (ciclo 359, commit `9224c40`) y en observación
  en `docs/bugs_en_observacion.md`.

## 2026-12-24 — Un submódulo `.mexf` ya no pisa los accesos ni el entorno de `main.mexf` (R-8c1d4f72, ciclo 358)

Corrección **R-8c1d4f72** (auditoría interna del compilador `.mexf`, issue #179;
sin reporte externo). No cambia el motor FlatCube/BlindCube, el formato
`.iflapp`, la API pública, la ley de nombres ni el método de compilación: sólo
la fusión de los documentos `.mexf`.

- **Síntoma.** Un proyecto `.mexf` repartido en módulos generaba el `.asksome`
  con los accesos directos y las variables de entorno del submódulo en vez de
  los de `main.mexf`. Si `main.mexf` pedía `shortcuts.desktop: true` y un
  módulo declaraba `desktop: false`, el paquete se quedaba sin el acceso; si
  ambos declaraban `APP_HOME`, se aplicaba el del módulo.
- **Causa.** `merge_documents()` documenta que `main.mexf` tiene prioridad,
  pero en las secciones de mapa (`shortcuts` y `environments`) hacía
  `merged[section].update(extra)` por cada documento posterior. Ese `update`
  reemplazaba las claves de `main.mexf`; las secciones de lista (`triggers`,
  `commands`, `assets`, `file_associations`, `context_menus`) sí conservaban la
  prioridad porque sólo se concatenan.
- **Solución.** El submódulo rellena únicamente las claves que `main.mexf` no
  declara (`setdefault`), así que los valores de `main.mexf` prevalecen y los
  módulos siguen pudiendo añadir claves nuevas.
- **Pruebas.** `tests/test_mexf_asksome.py::test_merge_documents_keeps_main_values_over_submodules`
  y `::test_compile_mexf_project_keeps_main_values_over_submodule` (compilación
  real y lectura del `main.mexf` del `.asksome`); ambos fallan con el código
  anterior. Suite completa: 3083 pasan, 1 omitida, 90 subtests; `pyflakes` y
  `py_compile` limpios.
- **Cierre.** Publicado en `main` (ciclo 358, commit `bb8382c`) y en
  observación en `docs/bugs_en_observacion.md`.

## 2026-12-24 — El nombre de una dependencia declarada por URL se deduce del archivo (R-3f9c7a52, ciclo 357)

Corrección **R-3f9c7a52** (auditoría interna de las dependencias del build,
issue #178; sin reporte externo). No cambia el motor, el formato `.iflapp`, la
API pública, la ley de nombres ni el método de compilación: sólo cómo
`lib/requirement_lines.py` nombra una referencia directa.

- **Síntoma.** Un proyecto que declara PyQt6 con una URL de wheel en
  `requirements.txt` compilaba sin `--enable-plugin=pyqt6`, así que el binario
  se quedaba sin los plugins de Qt y la aplicación fallaba al arrancar con
  `could not find or load the Qt platform plugin "xcb"`. El entorno aislado sí
  instalaba PyQt6 desde la URL.
- **Causa.** `requirement_name()` aplicaba `_NAME_PATTERN` al principio de la
  línea, de modo que `https://…/PyQt6-6.7.0-…whl` devolvía `https` y
  `git+https://…git#egg=myapp` devolvía `git`. `BuildSandbox._venv_has_pyqt6()`
  compara ese nombre con `pyqt6`/`pyqt6-qt6`, no lo encontraba y
  `_nuitka_arguments()` retiraba el plugin que `build_arguments()` había
  añadido.
- **Solución.** `_looks_like_reference()` reconoce URLs, VCS y rutas (absolutas,
  relativas y con unidad de Windows); `_reference_name()` toma el nombre del
  fragmento `#egg=` o del archivo antes del primer segmento que empieza por
  dígito (`PyQt6-6.7.0-…whl` → `pyqt6`, `my-pkg-1.0.tar.gz` → `my-pkg`) y
  devuelve `""` cuando no se puede deducir, en vez de inventar `https`/`git`.
- **Pruebas.** `tests/test_requirement_lines.py::test_requirement_name_reads_direct_references`
  y `tests/test_build_sandbox.py::test_pyqt6_declared_by_wheel_url_keeps_the_qt_plugin`;
  ambos fallan con el código anterior (`https`/`git` y plugin ausente).
- **Sin cambios en la salida normal.** Las líneas `nombre==versión`,
  `nombre[extras]>=…`, `nombre @ url` y las opciones `-r`/`-e`/`--index-url`
  devuelven el mismo nombre que antes; `requirement_lines()` no cambia.
- **Cierre.** Publicado en `main` (ciclo 357, commit `18c3474`) y en
  observación en `docs/bugs_en_observacion.md`.

## 2026-12-24 — El `.reg` y el XML de tipos MIME del shell `.mexf` aplanan y escapan sus valores (R-4e7b9a13, ciclo 356)

Corrección **R-4e7b9a13** (auditoría de la integración de shell tras R-2f5b8d71 y
R-4d1f8a62, issue #177; sin reporte externo). No cambia el motor, el formato
`.iflapp`, la API pública, la ley de nombres ni el método de compilación: sólo
cómo `lib/mexf_shell.py` serializa el registro de Windows y el XML de
`shared-mime-info`.

- **Síntoma.** Un `.mexf` que declara la descripción o un comando como bloque
  YAML (`description: |`) genera un valor con salto de línea. En Windows,
  `--install-mexf-shell` escribía un `.reg` con el valor partido en dos líneas,
  `regedit` no podía importarlo y la integración no se aplicaba; con un valor
  manipulado, las líneas nuevas se interpretaban como claves o valores
  adicionales. En freedesktop, una comilla en el tipo MIME o en la extensión
  cerraba el atributo del XML y `update-mime-database` recibía un documento mal
  formado.
- **Causa.** `_reg_section()` escribía la ruta, el nombre y el valor sin
  aplanar y `_reg_escape()` sólo escapaba `\` y `"`. `render_mime_xml()` usaba
  `xml.sax.saxutils.escape()`, que escapa `&`, `<` y `>` pero no las comillas
  dentro de atributos entrecomillados. `.desktop` y `environment.d` ya
  aplanaban con `_flat_value()`; el `.reg` y el XML no.
- **Solución.** `_reg_escape()` aplana con `_flat_value()` antes de escapar;
  `_reg_path()` aplana la ruta y quita `]`, que cerraría la cabecera de sección;
  `_reg_section()` aplana y escapa también el nombre del valor.
  `_xml_attribute()` aplana y entrecomilla con `quoteattr()` (escapa comillas y
  ángulos) el tipo MIME, el patrón glob y el icono, y el comentario del MIME se
  aplana igual.
- **Pruebas.** Cuatro casos en `tests/test_mexf_shell.py`:
  `::test_registry_flattens_multiline_values`,
  `::test_registry_strips_section_break_from_path`,
  `::test_registry_flattens_value_names` y
  `::test_mime_xml_flattens_and_quotes_attributes`; los tres del registro y el
  del MIME fallan con el código anterior (el XML, con `ParseError`). Suite
  completa (3079 pasan, 1 omitida, 90 subtests) y `pyflakes`/`py_compile`
  limpios.
- **Sin cambios en la salida normal.** `example.mexf` renderiza el mismo
  `.reg`, XML, `.desktop`, `servicemenus`, accesos directos y `environment.d`
  que antes del cambio (comparado contra `HEAD`).
- **Cierre.** Publicado en `main` (ciclo 356) y en observación en
  `docs/bugs_en_observacion.md`.

## 2026-12-24 — El build aislado entrega a `pip` el `requirements.txt` con `--hash` como archivo (R-5c7e2b94, ciclo 355)

Corrección **R-5c7e2b94** (auditoría interna de las dependencias del build,
issue #176; sin reporte externo). No cambia el motor, el formato `.iflapp`, la API pública, la
ley de nombres ni el método de compilación: sólo cómo el entorno aislado (Q-019)
entrega a `pip` el archivo de dependencias del proyecto.

- **Síntoma.** Un proyecto cuyo `requirements.txt` lleva opciones por requisito
  —el `--hash=sha256:…` que generan `pip-compile --generate-hashes` y
  `pip download --require-hashes`— compilaba con el backend embebido y sin las
  dependencias del proyecto. El log del build lo decía:
  `[WARN] Entorno aislado no disponible (pip install falló: ERROR: Invalid
  requirement: 'six==1.16.0     --hash=sha256:…': Expected comma (within version
  specifier)…); se compila con el backend embebido.`
- **Causa.** `requirement_lines()` unía las continuaciones como `pip` y devolvía
  la línea lógica entera como un solo argumento. `pip` sólo entiende `--hash`
  al leer un archivo de requisitos: en la línea de órdenes responde
  `Invalid requirement`, y como argumento suelto, `no such option: --hash`.
- **Solución.** `split_requirement_options()` (la regla `break_args_options` de
  `pip`: la opción empieza en el primer token que abre con `-`) y
  `has_requirement_options()` en `lib/requirement_lines.py`; `requirement_lines()`
  descarta esas opciones para que el requisito siga siendo válido y el nombre
  del paquete se conserve. `build_sandbox.project_requirements_file()` devuelve
  el archivo cuando lleva opciones por requisito, `SandboxPlan.requirements_file`
  lo expone y `BuildSandbox._install_steps()` instala en dos órdenes: `-r
  archivo` y, aparte, los paquetes del backend. El archivo activa en `pip` el
  modo de huellas obligatorias, que exige que **todos** los requisitos lleven
  versión fijada; con los paquetes del backend en la misma orden, `pip` abortaba
  con `In --require-hashes mode, all requirements must have their versions
  pinned with ==` (detectado al probar el arreglo con un venv real). El marcador
  `build/pm-sandbox/<backend>/installed.json` guarda ahora la huella SHA-256 del
  archivo, así que un cambio en el `requirements.txt` vuelve a instalar en vez
  de dejar el entorno con las dependencias viejas.
- **Pruebas.** Nueve casos: `tests/test_requirement_lines.py`
  (`::test_split_requirement_options_follows_the_pip_rule`,
  `::test_requirement_lines_drops_options_that_only_exist_in_a_file`,
  `::test_has_requirement_options_ignores_plain_files_and_option_lines`,
  `::test_pip_rejects_the_flattened_hash_line_and_accepts_the_file`, que ejecuta
  el `pip` real con `--no-index` para comprobar que la forma aplanada se rechaza
  y el archivo se acepta) y `tests/test_build_sandbox.py`
  (`::test_project_requirements_keeps_requirement_names_with_per_requirement_options`,
  `::test_project_requirements_file_is_none_without_per_requirement_options`,
  `::test_prepare_hands_a_hash_pinned_file_to_pip_with_r`,
  `::test_hash_pinned_file_changes_invalidate_the_environment_marker`,
  `::test_plan_exposes_the_requirements_file_and_keeps_the_qt_plugin`). Suite
  completa (3075 pasan, 1 omitida, 90 subtests) y `pyflakes`/`py_compile`
  limpios.
- **Verificación real.** Proyecto de prueba con `requirements.txt` de
  `pip-compile --generate-hashes` (`six==1.16.0` con su huella): con el código
  anterior el build avisaba `Entorno aislado no disponible` y compilaba con el
  backend embebido; con el arreglo crea
  `build/pm-sandbox/pyinstaller/venv`, instala `six` verificando la huella y el
  backend en su orden aparte (`six 1.16.0`, `PyInstaller 6.22.3` importables en
  el venv) y el build de PyInstaller termina con el `.iflapp` verificado en
  sandbox.
- **Cierre.** Publicado en `main` (ciclo 355) y en observación en
  `docs/bugs_en_observacion.md`.

## 2026-12-24 — El build aislado lee el `requirements.txt` con la codificación real del archivo (R-4f8c2e91, ciclo 354)

Corrección **R-4f8c2e91** (auditoría de las dependencias del build, issue #175).
No cambia el motor, el formato `.iflapp`, la API pública, la ley de nombres ni
el método de compilación: sólo cómo se decodifica el archivo de dependencias del
proyecto y cómo lo reescribe el editor.

- **Síntoma.** Un `requirements.txt` guardado por el Bloc de notas como
  «Unicode» (UTF-16 LE con BOM) o con BOM UTF-8 dejaba el build sin las
  dependencias del proyecto. Con UTF-16, `project_requirements()` devolvía `()`
  por un `UnicodeDecodeError` silencioso y el build seguía con el backend
  embebido sin instalar nada; con BOM UTF-8 llegaba a `pip` el requisito
  `'\ufeffPyQt6==6.7.0'` (`Invalid requirement`), y un UTF-16 sin BOM mandaba
  nombres llenos de `\x00`. Además, el editor reescribía el archivo UTF-16 como
  texto mojibake en UTF-8 al añadir un import detectado y perdía las
  dependencias que el usuario tenía escritas (`Read ''\ufffd\ufffdP\x00y\x00…'`).
- **Causa.** `read_text(encoding="utf-8")` en los tres consumidores y
  `errors="replace"` en `_write_requirements_txt()`. `pip` sí resuelve la
  codificación al leer `-r archivo` (BOM + UTF-8), así que el mismo archivo
  funcionaba en `pip install -r` y no en el entorno aislado del build.
- **Solución.** `decode_requirements_bytes()` en `lib/requirement_lines.py`
  decide por el contenido: BOM de UTF-32/UTF-8/UTF-16, patrón de NUL para deducir
  UTF-16/UTF-32 sin BOM (la posición módulo 4 distingue `x 0 x 0` de
  `x 0 0 0`), UTF-8 estricto y, de último respaldo, la codificación del sistema
  con `latin-1` detrás. La usan `build_sandbox.project_requirements()`,
  `engine_core.load_requirements()` y `dependency_manager._write_requirements_txt()`,
  que ya no decodifica con reemplazos. `requirement_lines()` quita además un BOM
  suelto al principio del texto, por si llega ya decodificado.
- **Pruebas.** Nueve casos en `tests/test_requirement_lines.py`
  (`test_decode_reads_what_notepad_saves_as_unicode`,
  `::test_decode_removes_the_utf8_bom`,
  `::test_decode_guesses_utf16_without_bom_by_the_nul_pattern`,
  `::test_decode_does_not_mistake_utf32_for_utf16`,
  `::test_decode_falls_back_to_the_system_encoding`,
  `::test_stray_bom_never_reaches_pip`,
  `::test_project_requirements_reads_utf16_and_bom_files`,
  `::test_project_requirements_still_resolves_option_paths_in_utf16`,
  `::test_engine_load_requirements_reads_utf16`) y dos en
  `tests/test_requirements_merge.py`
  (`::test_write_requirements_preserves_a_utf16_file`,
  `::test_write_requirements_preserves_a_file_with_utf8_bom`). Los casos del
  build fallan con el código anterior (devuelven `()` o el requisito con BOM).
  Suite completa (3066 pasan, 1 omitida, 90 subtests) y `pyflakes`/`py_compile`
  limpios.
- **Cierre.** Publicado en `main` (ciclo 354, issue #175) y en observación en
  `docs/bugs_en_observacion.md`.

## 2026-12-24 — Elegir un icono ICO refresca el `app-icon.png` del proyecto en Linux (R-7c1e5b42, ciclo 353)

Corrección **R-7c1e5b42** (auditoría de los iconos del proyecto, issue #174).
No cambia el motor, el formato `.iflapp`, la API pública, la ley de nombres ni
el método de compilación: sólo cómo se aplica el icono elegido al proyecto.

- **Síntoma.** Al aplicar un icono `.ico` a un proyecto que ya tenía un
  `app/app-icon.png` válido (MoonFix ejecutado antes con un PNG o un logo, un
  proyecto creado en Windows y retomado en Linux), `apply_project_icon()`
  devolvía `True` y actualizaba el `.ico`, pero el PNG se quedaba con el icono
  anterior. En Linux `platform_detect._icon_path()` y
  `linux_icon_handler.get_linux_icon_path()` prefieren `app-icon.png` sobre el
  `.ico`, así que la ventana, el menú de aplicaciones y el lanzador del paquete
  seguían mostrando el icono viejo aunque la operación hubiera dicho que sí.
- **Causa.** La regeneración del PNG en Linux estaba condicionada a
  `if not is_png_file(png)`: cubría el PNG roto de R-9c2f4a18, pero no el PNG
  válido y obsoleto.
- **Solución.** `apply_project_icon()` recuerda si acaba de escribir un PNG
  nuevo (rama de imagen no ICO) y, si no, en Linux convierte el `.ico` recién
  escrito con `convert_ico_to_png()` sin mirar cómo era el PNG anterior. La
  conversión sigue siendo la misma, así que tampoco deja bytes de ICO con
  nombre `.png` (R-9c2f4a18); si la conversión falla, el PNG válido que había
  se conserva.
- **Pruebas.** `tests/test_linux_icon_png_conversion.py::test_apply_project_icon_refreshes_a_valid_but_stale_png`
  (PNG rojo 32×32 + ICO azul 64×64: tras aplicar el ICO, el PNG es un PNG real
  y su píxel es azul). Falla con el código anterior (`assert (0 > 200)`) y pasa
  con la corrección. Suite completa (3055 pasan, 1 omitida, 90 subtests) y
  `pyflakes`/`py_compile` limpios.
- **Cierre.** Publicado en `main` (ciclo 353, issue #174) y en observación en
  `docs/bugs_en_observacion.md`.

## 2026-12-24 — El build aislado entiende las continuaciones y las opciones agrupadas del `requirements.txt` (R-2a7f5c93, ciclo 352)

Corrección **R-2a7f5c93** (auditoría de las dependencias del build, issue #173).
No cambia el motor, el formato `.iflapp`, la API pública, la ley de nombres ni
el método de compilación: sólo cómo se leen las líneas del `requirements.txt`
del proyecto.

- **Síntoma.** Un `requirements.txt` con una línea continuada por `\` o con dos
  opciones en la misma línea (`-r base.txt -c constraints.txt`) hacía que el
  `pip install` del entorno aislado abortara: `Invalid requirement:
  'requests==2.31.0 \'` y `Could not open requirements file: [Errno 2] No such
  file or directory: '…/base.txt -c constraints.txt'`. Como en R-9a4c7b28, el
  build no falla: avisa `Entorno aislado no disponible` y compila con el backend
  embebido y sin las dependencias del proyecto.
- **Causa.** `lib/requirement_lines.py` reproducía los comentarios en línea y
  las rutas de `-r`/`-e`, pero no las otras dos reglas que `pip` aplica al leer
  el archivo con `-r`: unir la línea que acaba en `\` con la siguiente y partir
  cada opción con su valor. La barra invertida viajaba dentro del requisito y
  una línea con dos opciones se cortaba sólo por el primer espacio, así que el
  resto se convertía en parte de la ruta.
- **Solución.** `join_continuations()` une las líneas como `pip`
  (`join_lines`): una línea que acaba en `\` continúa en la siguiente, salvo que
  sea un comentario, que no arrastra a la línea de después. `_split_options()`
  separa cada opción con su valor aunque compartan línea, respeta las comillas
  de un valor con espacios y no trata la barra invertida como escape, así que
  una ruta `wheels\win64` se conserva. Con una sola opción por línea se mantiene
  el comportamiento anterior (`_split_option`), incluidas las formas pegadas
  `-rbase.txt` y `--requirement=base.txt`.
- **Pruebas.** `tests/test_requirement_lines.py` (7 casos nuevos: opciones
  agrupadas, opciones sin valor, línea continuada de opciones, línea continuada
  de requisito, comentario que acaba en `\` y valores con comillas o barras) y
  `tests/test_build_sandbox.py::test_project_requirements_splits_several_options_on_one_line`,
  `::test_project_requirements_joins_continued_lines`; cuatro de los siete casos
  nuevos de `test_requirement_lines.py` y los dos del sandbox fallan con el
  código anterior (los otros tres fijan el comportamiento que ya era correcto).
  Suite completa (3054 pasan, 1 omitida, 90 subtests) y
  `pyflakes`/`py_compile` limpios.
- **Cierre.** Publicado en `main` (ciclo 352, issue #173) y en observación en
  `docs/bugs_en_observacion.md`.

## 2026-12-24 — El build aislado ya no pasa a `pip` los comentarios del `requirements.txt` (R-9a4c7b28, ciclo 351)

Corrección **R-9a4c7b28** (auditoría de las dependencias del build, issue #172).
No cambia el motor, el formato `.iflapp`, la API pública, la ley de nombres ni
el método de compilación: sólo cómo se leen las líneas del `requirements.txt`
del proyecto.

- **Síntoma.** Un `requirements.txt` con un comentario al final de la línea
  (`PyQt6==6.7.0  # ventana`) o con `-r requirements-dev.txt` hacía que el
  `pip install` del entorno aislado abortara con `Invalid requirement` o con un
  archivo inexistente. El build no fallaba: avisaba `Entorno aislado no
  disponible` y compilaba con el backend embebido, sin las dependencias del
  proyecto y sin reintentar el entorno en los builds siguientes. Reproducido
  con el paquete real: `pip install --dry-run "requests==2.31  # comentario"`
  responde `ERROR: Invalid requirement` y `project_requirements()` devolvía la
  línea completa con su comentario.
- **Causa.** `pip` sólo aplica las reglas de comentarios y de `-r`/`-e` cuando
  lee el archivo con `-r`. Aquí el archivo se partía por líneas y cada línea
  viajaba como argumento suelto de `pip install`:
  `build_sandbox.project_requirements()` conservaba comentarios y opciones, y
  `engine_core.load_requirements()` (que usa el entorno de los motores con el
  `requirements.txt` del proyecto) descartaba las opciones pero no los
  comentarios. Las rutas de `-r`/`-e` se resolvían además desde la carpeta de
  PackageMaker. `BuildSandbox._venv_has_pyqt6()` reconocía el paquete cortando
  por `=`/`>`/`<`, así que `PyQt6~=6.5`, `PyQt6[Qt6]` o
  `PyQt6; python_version >= "3.10"` no se reconocían y el build perdía el
  plugin de Qt de Nuitka.
- **Solución.** Nuevo `lib/requirement_lines.py` con `strip_comment()` (reglas
  de `pip`: `#` abre la línea o va tras un espacio, así que un fragmento de URL
  como `...whl#sha256=…` se conserva, y `\#` escapa), `requirement_name()` y
  `requirement_lines()`, que quita los comentarios en línea, parte cada opción
  en sus argumentos (`-r`, `ruta`), resuelve las rutas locales de
  `-r/--requirement`, `-c/--constraint`, `-e/--editable` y `-f/--find-links`
  contra la carpeta del propio archivo y descarta las opciones cuando el
  llamador no las admite. Lo usan `build_sandbox.project_requirements()` (con
  opciones), `engine_core.load_requirements()` (sin opciones) y
  `dependency_manager.requirement_name()`, que deja una sola implementación del
  nombre del paquete. `_venv_has_pyqt6()` pasa a usar ese nombre.
- **Pruebas.** `tests/test_requirement_lines.py` (9 casos) y
  `tests/test_build_sandbox.py::test_project_requirements_cleans_inline_comments`,
  `::test_project_requirements_resolves_option_paths_against_the_project`,
  `::test_prepare_installs_requirements_with_inline_comments` y
  `tests/test_engine_isolation.py::test_project_requirements_with_inline_comments_reach_pip_clean`;
  los cuatro últimos fallan con el código anterior. Suite completa (3032 pasan,
  1 omitida, 90 subtests) y `pyflakes`/`py_compile` limpios.
- **Cierre.** Publicado en `main` (ciclo 351, issue #172) y en observación en
  `docs/bugs_en_observacion.md`.

## 2026-12-23 — La forma documentada `--inspect-json` / `--verify-json <paquete>` vuelve a funcionar (R-4b7e2a93, ciclo 350)

Corrección **R-4b7e2a93** (auditoría del CLI, issue #171). No cambia el motor, el
formato `.iflapp`, la API pública, la ley de nombres ni el método de
compilación: sólo la lectura de dos flags del CLI.

- **Síntoma.** El README y tres skills documentan
  `python packagemaker.py --verify-json dist/<archivo>.iflapp` (y lo mismo con
  `--inspect-json`). Esa forma abortaba con `argument command: invalid choice:
  '…/paquete.iflapp' (choose from 'create', 'compile', 'moonfix', 'repair')` y
  código 2, porque el flag era `store_true` y la ruta caía en el subcomando
  posicional. La única forma válida era `--verify <archivo> --verify-json`, que
  no aparecía en la documentación.
- **Causa.** `--inspect-json` y `--verify-json` se declararon como modificadores
  sin valor (`action="store_true"`), así que no podían llevar la ruta que la
  documentación les pone detrás.
- **Solución.** Ambos flags pasan a `nargs="?"` con `const=True`: aceptan la
  ruta (`--verify-json paquete.iflapp`) y siguen valiendo como modificador
  (`--verify paquete.iflapp --verify-json`). `get_action()` toma la ruta del
  propio flag cuando no hay `--inspect`/`--verify`, y `PATH_MODIFIERS` evita que
  un flag con ruta se trate como modificador huérfano; suelto sigue avisando con
  `--verify-json requiere --verify`. El ejemplo de `--inspect-extract` se
  corrige en el README y en la skill del CLI: recibe el directorio y necesita
  `--inspect <archivo>`.
- **Pruebas.** `tests/test_cli_verify.py::VerifyDispatchTests` gana
  `test_verify_json_accepts_the_package_path_as_documented` y
  `test_inspect_json_accepts_the_package_path_as_documented`; ambos fallan con
  el código anterior (argparse sale con código 2). Verificado además con el
  paquete real: `--verify-json <archivo>` devuelve el JSON completo y
  `--inspect-extract <dir> --inspect <archivo>` exporta icono y detalles.
  Suite completa (3032 pasan, 1 omitida, 90 subtests) y `pyflakes`/`py_compile`
  limpios.
- **Cierre.** Publicado en `main` (ciclo 350, issue #171) y en observación en
  `docs/bugs_en_observacion.md`.

## 2026-12-23 — El saneador de reportes oculta ya las credenciales sin nombre de clave (R-3a9f6d21, ciclo 350)

Corrección **R-3a9f6d21** (auditoría del saneado de reportes, issue #170). No
cambia el motor, el formato `.iflapp`, la API pública, la ley de nombres ni el
método de compilación: sólo el texto que se oculta antes de publicarlo.

- **Síntoma.** Los reportes de la app se publican como issues de este
  repositorio (públicos) y el contexto de AIDE viaja al proveedor del modelo.
  `lib/report_telemetry.py` reconoce credenciales por el nombre de la clave y
  por prefijos de proveedor, pero cinco formatos habituales se publicaban
  intactos: el token de un bot de Telegram (`<id de 8-10 dígitos>:<35
  caracteres>`), una URL de webhook de Discord (`/api/webhooks/<id>/<token>`),
  una clave de SendGrid (`SG.…`), un token de DigitalOcean (`dop_v1_…`) y un
  token OAuth de Google (`ya29.…`). Reproducido con `redact_secrets()`: los
  cinco salían sin tocar.
- **Causa.** `_BARE_TOKEN_RE` sólo enumeraba los prefijos de GitHub, GitLab,
  Slack, npm, Hugging Face, Google API key, AWS, OpenAI, Anthropic y Stripe. El
  token de Telegram y el webhook de Discord no llevan prefijo alfabético que los
  distinga, y los otros tres prefijos simplemente no estaban en la lista.
- **Solución.** Los cinco formatos entran en `_BARE_TOKEN_RE` con la misma
  frontera de palabra que el resto. El token de Telegram se reconoce por su
  forma (`\d{8,10}:[A-Za-z0-9_-]{30,}`), el webhook por la ruta
  (`discord(app)?.com/api/webhooks/<id>/<token>`, con los subdominios `ptb` y
  `canary`) y los demás por su prefijo. Ninguno de los formatos que ya se
  cubrían cambia.
- **Pruebas.** `tests/test_error_reporter.py` gana
  `test_sanitize_redacts_tokens_whose_format_has_no_key_name` (los cinco quedan
  en `<redacted>`) y `test_sanitize_preserves_identifiers_that_only_look_like_tokens`
  (`12:34:56`, `SKU-1234`, `discord.com/channels/…`, `ya29` sin punto,
  `SG.short`, `dop_v1_corto` y `1234567:abc` se conservan). El primero falla
  con el código anterior; el segundo guarda contra la redacción de más. Suite
  completa (3032 pasan, 1 omitida, 90 subtests) y `pyflakes`/`py_compile`
  limpios.
- **Cierre.** Publicado en `main` (ciclo 350, issue #170) y en observación en
  `docs/bugs_en_observacion.md`.

## 2026-12-23 — Las copias `*_pmboot.py` de un build interrumpido ya no se compilan como apps (R-6b8f1c93, ciclo 349)

Corrección **R-6b8f1c93** (auditoría del descubrimiento de guiones, issue #133,
reportado por JesusQuijada34). No cambia el motor, el formato `.iflapp`, la API
pública, la ley de nombres ni el método de compilación: sólo qué archivos del
proyecto se consideran aplicaciones.

- **Síntoma.** El reporte del issue #133 menciona un `updater_pmboot.py` que
  aparecía dentro del proyecto y acababa empaquetado. Con un proyecto que
  conserve esa copia de un build anterior, la compilación la trataba como una
  aplicación más: `find_scripts()` la añadía a `dist/` y el `.iflapp` llevaba
  un `updater_pmboot.pyz` que nadie ejecuta. Reproducido con las funciones
  reales: `demo.py`, `demo_pmboot.py` y `updater_pmboot.py` daban
  `['demo', 'demo_pmboot', 'updater_pmboot']` en `FlangCompiler.scripts` y
  `['demo.py', 'demo_pmboot.py', 'updater_pmboot.py']` en `scan_project()`.
- **Causa.** `lib/package_scripts.py` sólo reservaba los auxiliares de
  plantilla (`updater.py`, `iflapp_format.py`, `removeme.py`,
  `packagemaker.py`). La inyección del bootloader escribe
  `<guion>_pmboot.py` junto al original y `cleanup_injected_copy()` los borra
  al terminar, pero un build interrumpido (cierre de la app, corte de energía)
  deja la copia en el proyecto. En versiones anteriores `updater.py` sí se
  compilaba, así que el `updater_pmboot.py` del reporte es un resto que
  sobrevive a la actualización.
- **Solución.** `is_generated_script()` reconoce el sufijo reservado
  (`GENERATED_SCRIPT_SUFFIXES = ("_pmboot.py",)`) e `is_infra_script()` lo
  incluye, de modo que el IDE/CLI y la GUI comparten el mismo criterio. La
  compilación de la GUI (`FlangCompiler.find_scripts`) usa ahora
  `is_infra_script()` en lugar de comparar contra `INFRA_SCRIPTS`, y la lista
  explícita de `--scripts` descarta también esas copias. El archivo no se
  borra del proyecto: sólo se ignora, para no tocar archivos del usuario.
- **Pruebas.** `tests/test_build_infra_scripts.py` gana
  `test_leftover_bootloader_copy_is_not_compiled` (la GUI compila sólo
  `demo`), `test_ide_scan_skips_leftover_bootloader_copy` (el IDE devuelve sólo
  `demo.py`) y `test_bootloader_copies_count_as_infra_scripts` (el sufijo
  reservado y los auxiliares siguen fuera). Los tres fallan con el código
  anterior. Verificado además con el build real: un proyecto con
  `updater_pmboot.py` produjo `dist` con sólo `demo-app.pyz`, el `.iflapp`
  verificó firma e integridad (21 archivos) y no contiene ninguna ruta
  `pmboot`. Suite completa (3028 pasan, 1 omitida, 90 subtests) y
  `pyflakes`/`py_compile` limpios.
- **Cierre.** Publicado en `main` (ciclo 349, issue #133) y en observación en
  `docs/bugs_en_observacion.md`. El issue #133 sigue abierto por el
  `WIN32: ACCESO DENEGADO` de Windows, que necesita evidencia del equipo del
  reporte. No se prepara release: siguen abiertos #136 por Q-046, #131/#134 y
  #133 sin evidencia de Windows, #86/#87/#88 bloqueados, y Q-046/Q-047 sin
  respuesta.


## 2026-12-23 — La conversación de AIDE que se envía ya tiene tope (R-7f2a9c41, ciclo 348)

Corrección **R-7f2a9c41** (auditoría de la ruta de envío de AIDE, issue #169,
ligada a la congelación que sigue abierta en el issue #88). No cambia el motor,
el formato `.iflapp`, la API pública, la ley de nombres ni el método de
compilación: sólo el tamaño de la petición que sale del equipo.

- **Síntoma.** Cada consulta viajaba con toda la conversación de la sesión.
  `lib/aide_history.py` ya recorta lo que se guarda en disco (`MAX_TURNS = 50` y
  `MAX_CHARS = 8000` por turno), pero la página acumula los turnos en memoria
  (`AidePage.history`) sin tope y el backend los metía completos en el prompt.
  Medido con las funciones reales: 300 turnos de 1000/2000 caracteres daban un
  prompt de **913 715 caracteres** (~228 000 tokens) y 602 mensajes para el
  camino de OpenAI; un historial guardado al máximo (50 turnos × 8000
  caracteres por campo) son **800 000 caracteres** (~200 000 tokens).
- **Causa.** `build_history_block()` y `build_messages()` iteraban el historial
  tal cual y no existía presupuesto por consulta: el `timeout` acota el tiempo,
  no el tamaño. Con una conversación larga el proveedor rechaza la petición por
  contexto excedido o tarda hasta agotar el presupuesto, y el usuario ve
  «Pensando…» hasta el error, que es el síntoma de la congelación del issue
  #88.
- **Solución.** `aide_backend.trim_history()` aplica un presupuesto
  (`MAX_HISTORY_TURNS = 20`, `MAX_HISTORY_CHARS = 24 000`): conserva siempre el
  turno más nuevo —es el que responde a la pregunta que se envía— y añade los
  anteriores mientras quepan, sin partir la conversación; las entradas mal
  formadas se ignoran. Se aplica en los dos caminos (Copilot con prompt
  aplanado y OpenAI con roles), así que cualquier llamador queda cubierto.
- **Pruebas.** `tests/test_aide_backend.py::HistoryBudgetTest` (5 casos:
  conversación de 300 turnos acotada, mensajes acotados y sin el turno más
  antiguo, turno nuevo gigante conservado, conversación corta intacta y
  entradas mal formadas ignoradas). Los dos que miden el prompt fallan con el
  código anterior por tamaño y los tres de `trim_history` porque el ayudante no
  existía. Suite completa (3025 pasan, 1 omitida, 90 subtests) y
  `pyflakes`/`py_compile` limpios.
- **Cierre.** Publicado en `main` (ciclo 348, issue #169) y en observación en
  `docs/bugs_en_observacion.md`. No se prepara release: siguen abiertos #136 por
  Q-046, #131/#134 y #133 sin evidencia, #86/#87/#88 bloqueados, y
  Q-046/Q-047 sin respuesta.


## 2026-12-23 — MoonFix ya no marca como dañado un proyecto Linux que sólo tiene `app-icon.png` (R-5b9c3e74, ciclo 347)

Corrección **R-5b9c3e74** (auditoría de `lib/project_diagnostics.py`, issue
#168). No cambia el motor, el formato `.iflapp`, la API pública, la ley de
nombres ni el método de compilación: sólo el diagnóstico previo de MoonFix.

- **Síntoma.** `check_project_issues()` devolvía `missing_icon` en un proyecto
  sano cuyo icono era `app/app-icon.png`. `missing_icon` está en `ICON_ISSUES`,
  así que MoonFix abría el asistente de reparación y ofrecía «reparar» un
  proyecto que no estaba dañado; el aviso `moonfix.optimized` («el proyecto ya
  está optimizado») nunca aparecía para esos proyectos.
- **Causa.** El diagnóstico comprobaba únicamente `app/app-icon.ico`. El resto
  del programa ya acepta el PNG: `lib/moonFixWizard.py` (`PROJECT_ICON_NAMES`,
  R-8c4e2a17), `lib/platform_detect.py` (`app-icon.ico` → `app-icon.png`) y
  `lib/linux_icon_handler.py`. Es el mismo caso que R-9c2f4a18, que se corrigió
  en la cabecera del asistente pero no en el diagnóstico.
- **Solución.** Los nombres válidos viven en una sola fuente,
  `lib.project_icon.PROJECT_ICON_NAMES`, con el nuevo `find_project_icon()` que
  devuelve el primer icono existente (ICO y luego PNG). `project_diagnostics`
  acepta cualquiera de los dos y exige que sea un archivo: una carpeta llamada
  `app-icon.ico` ya no cuenta como icono. `moonFixWizard.project_icon_path()`
  usa el mismo buscador en vez de repetir el bucle.
- **Pruebas.** `tests/test_project_diagnostics.py`:
  `test_png_icon_only_is_a_healthy_project` (devuelve `missing_icon` con el
  código anterior), `test_icon_directory_does_not_count_as_icon`, y el caso
  existente `test_missing_icon_triggers_wizard` garantiza que un proyecto sin
  icono sigue abriendo el asistente. `tests/test_project_icon.py` gana
  `FindProjectIconTests` (PNG, prioridad del ICO y proyecto sin icono). Suite
  completa (3020 pasan, 1 omitida, 90 subtests) y `pyflakes`/`py_compile`
  limpios.
- **Cierre.** Publicado en `main` (ciclo 347, issue #168, creado por la
  auditoría del propio repositorio) y en observación en
  `docs/bugs_en_observacion.md`. No se prepara release: siguen abiertos #136 por
  Q-046, #131/#134 y #133 sin evidencia, #86/#87/#88 bloqueados, y
  Q-046/Q-047 sin respuesta.


## 2026-12-23 — Los envoltorios de `--mexf-wrappers` arrancan fuera del árbol de PackageMaker (R-2f5b8d71, ciclo 346)

Corrección **R-2f5b8d71** (auditoría de `lib/mexf_compiler.py`, issue #167). No
cambia el motor, el formato `.asksome`, la API pública, la ley de nombres ni el
método de compilación: sólo el código de los envoltorios que se entregan junto
al artefacto.

- **Síntoma.** `--compile-mexf ... --mexf-wrappers` (y
  `compile_mexf_project(..., wrappers=True)`) escribía `out.check-syntax.py` y
  `out.check-env.py` junto al `.asksome`. Los dos importaban
  `lib.blindcubeEngine.asksome_format`, así que fuera del árbol de PackageMaker
  fallaban siempre con `ModuleNotFoundError: No module named 'lib'` aunque el
  artefacto fuese válido. El usuario solo podía usarlos si el `.asksome` se
  generaba en la raíz del repositorio o si añadía su `lib` al `PYTHONPATH`.
- **Causa.** Los envoltorios se escriben en la carpeta de salida del artefacto
  (cualquier ruta del disco) y, al ejecutarse como guion, Python sólo añade su
  propia carpeta a `sys.path`. La prueba existente
  `test_syntax_wrapper_runs_against_valid_artifact` pasaba porque exportaba
  `PYTHONPATH` con la raíz del repositorio, que es justo el entorno que no tiene
  el usuario.
- **Solución.** La verificación (magic `ASKSOME1\0`, longitud de cabecera, JSON,
  SHA-256 del payload y HMAC-SHA256 de la firma) se incrusta en ambos
  envoltorios con la biblioteca estándar, con el mismo formato y la misma clave
  que `asksome_format.py`. Los ficheros siguen siendo independientes entre sí y
  del repositorio. Un artefacto truncado, manipulado o ausente se rechaza con
  `[syntax] invalid artifact: …` / `[env] invalid artifact: …` y código 1.
- **Pruebas.** `tests/test_mexf_asksome.py`: el caso existente ya no exporta
  `PYTHONPATH` y ejecuta el envoltorio desde otra carpeta; se añaden
  `test_env_wrapper_runs_next_to_the_artifact_without_package_maker`,
  `test_wrappers_are_self_contained` (sin `from lib.`) y
  `test_wrappers_reject_a_tampered_artifact`. Los cuatro fallan con el código
  anterior. Suite completa (3015 pasan, 1 omitida, 90 subtests) y
  `pyflakes`/`py_compile` limpios.
- **Cierre.** Publicado en `main` (ciclo 346, issue #167, creado por la
  auditoría del propio repositorio). No se prepara release: siguen abiertos
  #136 por Q-046, #131/#134 y #133 sin evidencia, #86/#87/#88 bloqueados, y
  Q-046/Q-047 sin respuesta.


## 2026-12-23 — Un PNG truncado ya no sustituye el logo del producto (R-6a7d2f41, ciclo 345)

Corrección **R-6a7d2f41** (auditoría de `lib/project_icon.py`, issue #166). No
cambia el motor, el formato `.iflapp`, la API pública, la ley de nombres ni el
método de compilación: sólo valida el contenido antes de escribir el logo.

- **Síntoma.** MoonFix aceptaba como logo un archivo que sólo tenía la cabecera
  PNG (`\x89PNG\r\n\x1a\n`) y el cuerpo truncado. `apply_project_logo()`
  devolvía `True`, escribía esos bytes en `app/product_logo.png` y sustituía el
  logo que traía la plantilla. La vista no puede pintarlo, así que el proyecto
  quedaba sin logo aunque la interfaz dijera que se había aplicado.
- **Causa.** `apply_project_logo()` decidía por `is_png_bytes()`, que sólo
  compara los ocho bytes mágicos. `apply_project_splash()` ya usaba
  `_verified_png_bytes()` para el mismo problema; el logo se quedó con la
  comprobación superficial.
- **Solución.** `apply_project_logo()` pasa los bytes por
  `_verified_png_bytes()`: un PNG se abre y se verifica con Pillow; cualquier
  otra imagen se convierte a PNG real; si no se puede abrir no se escribe nada.
  La escritura sigue siendo atómica, así que un fallo tampoco deja el logo a
  medias.
- **Pruebas.** `tests/test_project_icon.py` gana dos casos: un PNG con cabecera
  y cuerpo truncado no se escribe, y tampoco reemplaza un logo existente. Con
  el código anterior el primero devuelve `True` y el segundo pisa
  `product_logo.png`. Suite completa (3012 pasan, 1 omitida, 90 subtests) y
  `pyflakes`/`py_compile` limpios.
- **Cierre.** Publicado en `main` (ciclo 345, issue #166, creado por la
  auditoría del propio repositorio). No cambia el motor. Siguen pendientes
  Q-046/Q-047, los bloqueos de #86/#87/#88/#133 y el perfilado de #131/#134.


## 2026-12-23 — El cuerpo del reporte no rompe la cerca y cabe en el límite de GitHub (R-2b4c8e61, ciclo 344)

Corrección **R-2b4c8e61** (auditoría de `lib/github_issue_reporter.py`, issue
#165). No cambia el motor, el formato `.iflapp`, la API pública, la ley de
nombres ni el método de compilación: es el cuerpo Markdown del issue que genera
la aplicación.

- **Síntoma.** Un reporte con un adjunto o una traza que llevan su propio bloque
  cercado con ` ``` ` se publicaba partido: el bloque se cerraba en la primera
  cerca del contenido y el resto se pintaba como Markdown. Con cinco adjuntos
  largos el cuerpo superaba los 65 536 caracteres que admite GitHub, que
  respondía 422 «Body is too long»: el issue no se creaba nunca y el reporte
  quedaba en la cola reintentándose en cada arranque.
- **Causa.** `_attachment_block()` y el bloque de la traza abrían siempre con
  ` ``` ` sin mirar el contenido, y `build_issue_body()` no medía el cuerpo:
  `sanitize()` recorta cada texto a 20 000 caracteres, pero descripción, traza y
  cinco adjuntos suman hasta 140 000.
- **Solución.** `_fence_for()` elige una cerca más larga que cualquier tramo de
  acentos graves del contenido (con tope de 32 para no inflar el cuerpo) y
  `build_issue_body()` calcula el espacio libre y reparte un presupuesto entre
  los adjuntos con `MAX_BODY_CHARS = 65536`; lo que no cabe se recorta con
  `… [contenido truncado]`. El pie del issue se conserva siempre.
- **Pruebas.** `tests/test_report_body_fences.py` (8 casos: cerca corta intacta
  sin acentos graves, adjunto con ` ``` ` y con ` ````` `, marcador del log
  dentro del bloque, traza con cerca, cuerpo con cinco adjuntos de 50 000
  caracteres dentro del límite y con los cinco avisos de recorte, adjunto corto
  sin recortar y cuerpo sin adjuntos con su forma habitual). Cinco de los ocho
  fallan con el código anterior. Suite completa (3010 pasan, 1 omitida, 90
  subtests) y `pyflakes`/`py_compile` limpios.

## 2026-12-23 — Un fallo temporal de GitHub ya no cierra la sesión del usuario (R-5d8b3f17, ciclo 343)

Corrección **R-5d8b3f17** (auditoría de `lib/github_identity.py`, issue #164). No
cambia el motor, el formato `.iflapp`, la API pública, la ley de nombres ni el
método de compilación: sólo distingue «el token es inválido» de «GitHub no pudo
atender la petición».

- **Síntoma.** Al arrancar con la sesión guardada, si la validación de fondo
  recibía un `403` (límite de peticiones), un `429`, un `5xx` o el HTML de un
  portal cautivo, la aplicación borraba el token y el perfil y mostraba la
  muralla de login. Reproducido con el código real: con `ghp_valid` guardado,
  `_on_session_validated()` ante un `403` dejaba `load_token() == ""` y la
  landing visible. El usuario tenía que volver a pegar el token por un fallo
  ajeno a su credencial.
- **Causa.** `_request()` lanzaba `GitHubIdentityError` para cualquier respuesta
  de error, y los llamantes interpretaban esa clase como «token inválido»:
  `_on_session_validated()` sólo respetaba el caso `offline` y
  `_resolve_landing_github(quiet=True)` borraba la identidad ante cualquier
  error. La distinción entre «sin red» y «credencial mala» existía
  (`GitHubOfflineError`), pero no cubría los rechazos temporales del servicio.
- **Solución.** `GitHubIdentityError` lleva `invalid_token` (falso por defecto)
  y sólo el `401` —o una cabecera imposible— lo marca verdadero. Nuevo
  `GitHubTransientError` (subclase, así los `except` existentes siguen
  funcionando) para `403`/`429`, `5xx` y respuestas que no son JSON. El hilo de
  validación propaga `invalid_token` en su resultado y la interfaz sólo borra la
  sesión cuando es verdadero; el resto de fallos conserva la sesión cacheada.
- **Pruebas.** `tests/test_github_identity.py` (6 casos nuevos: `401` inválido y
  `403`/`429`/`500`/`502`/`503` transitorios, más el caso del portal cautivo
  actualizado) y `tests/test_session_validation_async.py` (3 casos: fallo
  temporal conserva el token y no muestra la muralla, `401` sí lo descarta, y el
  hilo no marca un fallo temporal como token inválido). Con el código anterior
  fallan los 9 casos nuevos y el del portal cautivo.
- **Cierre.** Publicado en `main` (ciclo 343, issue #164, creado por la auditoría
  del propio repositorio). Sin cambios de engine ni de formato.

## 2026-12-23 — El icono de carpeta de MoonFix ya no desaparece en el tema claro (R-4a7d2f86, ciclo 342)

Corrección **R-4a7d2f86** (auditoría de los iconos de `packagemaker.py`, issue
#163). No cambia el motor, el formato `.iflapp`, la API pública, la ley de
nombres ni el método de compilación: es el mismo arreglo del issue #47 aplicado
al único control que quedó fuera.

- **Síntoma.** En tema claro, el icono de carpeta del campo de ruta de MoonFix
  no se veía. Reproducido con la ventana real y el campo de 16 px del `QAction`:
  todos los píxeles opacos eran `(255, 255, 255)`.
- **Causa.** `init_moonfix_tab()` pedía `get_icon("folder", 16)`, y
  `get_sidebar_icon(key, size, dark=None)` **conserva el blanco original del
  SVG**: sólo tiñe cuando recibe el tema. El `QLineEdit` de la página es
  `#FFFFFF` en tema claro (y `#2D2D2D` en oscuro), así que un icono blanco
  desaparecía. El resto de iconos de la aplicación pasan por `icon_button()` o
  `make_action_button()`, que sí pasan el tema; este `addAction()` quedó fuera
  del cambio del issue #47.
- **Solución.** Pedir el icono con `dark=theme_is_dark()`, igual que
  `lib/app_icons.icon_button()`. Queda el gris `#6E6E73` en ambos temas
  (5.07:1 sobre blanco), que es el color de icono de la casa. Auditoría del
  resto de llamadas: las que siguen con `dark=None` son botones primarios
  azules (`create.action`, `build.button`, `moonfix.scan`), donde el blanco es
  el color correcto, y los iconos del sidebar, que ya reciben su tema por
  `SidebarItem.set_dark()`.
- **Pruebas.** `tests/test_moonfix_browse_icon_theme.py` (2 casos, tema claro y
  oscuro, sobre `PackageTodoGUI` y `mf_browse_action`); con el código anterior
  los dos fallan con píxeles blancos.
- **Cierre.** Publicado en `main` (ciclo 342, issue #163, creado por la auditoría
  del propio repositorio). Sin cambios de engine ni de formato.

## 2026-12-23 — MoonFix ya no guarda un splash que no se puede pintar ni oculta los recursos que no aplicó (R-6f3d8a24, ciclo 341)

Corrección **R-6f3d8a24** (auditoría de `lib/moonFixWizard.py`, issue #162). No
cambia el motor, el formato `.iflapp`, la API pública, la ley de nombres ni el
método de compilación: la restauración de recursos del asistente usa la misma
validación por contenido que los iconos y deja de anunciar un éxito que el
usuario no puede ver.

- **Síntoma.** Al reparar un proyecto canónico sin icono ni splash y elegir un
  archivo de texto para ambos, el asistente devolvía éxito y no avisaba nada.
  Reproducido con `MoonFixWizard.apply_project_fixes`:
  - `apply_project_fixes(0)` devolvía `True` y `LeviathanDialog.launch` no se
    llamaba;
  - `assets/splash.png` quedaba con `b"no soy una imagen"`, así que el arranque
    del paquete se quedaba en blanco;
  - `app/app-icon.ico` no se creaba —correcto— pero el fallo era invisible: el
    proyecto se anunciaba reparado y el icono seguía ausente.
- **Causa.** `_apply_project_fixes()` copiaba los splash con `shutil.copy`, sin
  la validación por contenido que `lib/project_icon.py` aplica desde
  R-3d7e5a94/R-9c2f4a18. Además, el resultado booleano de
  `apply_project_icon()`, `apply_project_logo()` y `apply_updater_icon()` se
  ignoraba.
- **Solución.** Nuevo `apply_project_splash()` en `lib/project_icon.py`: acepta
  un PNG sólo si Pillow lo puede abrir (`verify()`), convierte cualquier otra
  imagen con Pillow, escribe de forma atómica y rechaza un `filename` con
  separadores. `_apply_project_fixes()` devuelve la lista de recursos no
  aplicados y `apply_project_fixes()` muestra una advertencia con esa lista,
  sin bloquear el resto de la reparación (los campos `extra_*` son ocultos y no
  se pueden limpiar a mano, así que detener el flujo dejaría al usuario sin
  salida). Nueva clave `wizard.assets_not_applied` en los 14 idiomas.
- **Pruebas.** `tests/test_moonfix_asset_validation.py` (6 casos: PNG válido
  copiado intacto, texto rechazado sin escribir, PNG truncado rechazado, JPG
  convertido a PNG, `filename` con traversal rechazado y aviso del asistente
  con los dos recursos). `tests/test_moonfix_assets.py` usa ahora PNG reales en
  sus fixtures de splash —antes escribía `b"SPLASH-DATA"`— y sigue comprobando
  la copia byte a byte. Con el código anterior no se mostraba el aviso y el
  splash basura se escribía.
- **Cierre.** Publicado en `main` (ciclo 341, issue #162, creado por la
  auditoría del propio repositorio). Sin cambios de engine ni de formato.

## 2026-12-23 — Un icono ICO ilegible ya no deja un `.png` que no se puede pintar (R-9c2f4a18, ciclo 340)

Corrección **R-9c2f4a18** (auditoría de `lib/linux_icon_handler.py`, issue #161).
No cambia el motor, el formato `.iflapp`, la API pública, la ley de nombres ni el
método de compilación: la conversión de iconos deja de producir un archivo que
ninguna vista puede pintar.

- **Síntoma.** Con un ICO que ni ImageMagick ni Pillow podían leer (cabecera
  válida y cuerpo truncado, o un equipo sin Pillow), la conversión copiaba el
  `.ico` sobre el destino `.png`. Reproducido con las funciones reales:
  - `project_icon.apply_project_icon(proyecto, "bad.ico")` devolvía `True` y
    dejaba `app/app-icon.png` = `b'\x00\x00\x01\x00…'` (bytes de ICO);
  - en Linux `platform_detect._icon_path()` devuelve ese PNG antes que el
    `.ico`, así que la ventana, la titlebar y el aviso de error de arranque se
    quedaban sin icono aunque el `.ico` fuese válido;
  - `get_linux_icon_path()` lo devolvía e `install_icon_to_system()` lo
    instalaba en `~/.local/share/icons/hicolor/…/apps/<app>.png`: el menú de
    aplicaciones mostraba el icono genérico;
  - `BuildThread._ensure_package_icon()` lo copiaba al paquete Linux y
    `_prepare_linux_icon()` se lo pasaba a PyInstaller como icono.
- **Causa.** El último respaldo de `convert_ico_to_png()` era
  `shutil.copy(ico_path, png_path)`: cambiaba la extensión, no el formato, y
  devolvía `True`. Quien llamaba interpretaba «hay un PNG listo» y dejaba de
  mirar el `.ico`. Reintroducía por otra vía lo que corrigió R-3d7e5a94.
- **Solución.** `convert_ico_to_png()` sólo devuelve `True` si el destino es un
  PNG de verdad (`is_png_file()`, por contenido); se elimina la copia del
  `.ico` y cualquier resto parcial se borra con `discard_invalid_png()`, que
  nunca elimina un PNG válido. `get_linux_icon_path()` no devuelve un
  `app-icon.png` que no sea PNG y lo regenera desde el `.ico`;
  `platform_detect._icon_path()` ignora un `.png` que no se puede pintar (los
  proyectos ya dañados vuelven a usar su `.ico`); `apply_project_icon()`,
  `_ensure_package_icon()` y `_prepare_linux_icon()` dejan de fiarse de un PNG
  inválido y lo regeneran.
- **Pruebas.** `tests/test_linux_icon_png_conversion.py` (10 casos con las
  funciones reales: ICO truncado sin resto de PNG, ICO válido convertido a PNG,
  regeneración del PNG roto, PNG roto sin `.ico`, `apply_project_icon` sobre un
  ICO ilegible y sobre un PNG rancio, `_icon_path`, icono del paquete y
  `_prepare_linux_icon`). `tests/test_app_icon_path.py` y
  `tests/test_build_icon_artifact.py` usan ahora PNG reales en sus fixtures
  —antes escribían `b"\x00icon"`/`b"png-del-usuario"`— y el segundo añade el
  caso de que el paquete se regenere cuando el PNG no lo es. Con el código
  anterior, `apply_project_icon` deja el `.png` con bytes de ICO.
- **Cierre.** Publicado en `main` (ciclo 340, issue #161, creado por la
  auditoría del propio repositorio). Sin cambios de engine ni de formato.

## 2026-12-22 — El editor ya no anuncia dependencias resueltas cuando pip falló (R-7b5c9e21, ciclo 339)

Corrección **R-7b5c9e21** (auditoría de `lib/dependency_manager.py`). No cambia
el motor, el formato `.iflapp`, la API pública, la ley de nombres ni el método
de compilación: el resultado del tramo de instalación de dependencias del
editor refleja lo que realmente ocurrió.

- **Síntoma.** Con un intérprete cuyo `pip` no instala nada, «Verificar
  dependencias» del editor anunciaba éxito. Reproducido con el código real
  (`DependencyChecker` con un guion que importa un módulo ausente y un
  intérprete que rechaza todo):
  - el resultado emitido era `(True, "Instalados 0/1 paquetes")`;
  - `pmCodeEditor._on_dependency_check_finished()` escribía
    `[DEP] [OK] Instalados 0/1 paquetes` y ponía la etiqueta «Dependencias OK»;
  - al ejecutar el guion, la app moría con `ModuleNotFoundError` y el usuario
    no tenía pista de qué paquete faltaba.

  Con instalación parcial ocurría lo mismo: `1/3` también se informaba como
  éxito.
- **Causa.** `DependencyChecker.run()` emitía `finished.emit(True, …)` de forma
  fija tras `_install_missing_packages()`; sólo se informaba de fallo si algo
  lanzaba una excepción. El recuento de `missing_packages` frente a
  `installed_packages` existía, pero no se usaba para decidir el resultado.
- **Solución.** Nuevo `_install_outcome()`: el éxito exige que no quede ningún
  paquete sin instalar y, cuando falta alguno, el mensaje nombra los paquetes
  de PyPI que fallaron (`Instalados 1/2 paquetes; fallaron: beta_pkg`). El
  editor ya escribía `[DEP] [ERR]` y «Dependencias pendientes» cuando el
  resultado era falso, así que el aviso llega sin tocar la interfaz.
- **Pruebas.** `tests/test_dependency_install_reporting.py` (5 casos: pip
  rechaza todo, instalación parcial, instalación completa, dependencias ya
  presentes y traducción del import al nombre de PyPI). Los tres casos de fallo
  fallan con el código anterior. El intérprete se sustituye por un doble porque
  es el límite con un proceso externo (`pip`/red) y lo que se prueba es la
  agregación del resultado.
- **Cierre.** Publicado en `main` (ciclo 339, issue #160, creado por la
  auditoría del propio repositorio). Sin cambios de engine ni de formato.

## 2026-12-22 — Un icono o un logo que no es una imagen ya no se guarda como tal (R-3d7e5a94, ciclo 338)

Corrección **R-3d7e5a94** (auditoría de `lib/project_icon.py`, issue #159). No
cambia el motor, el formato `.iflapp`, la API pública, la ley de nombres ni el
método de compilación: la elección de icono/logo pasa a decidirse por el
contenido del archivo y no por su extensión.

- **Síntoma.** Elegir como icono (o logo) un archivo que no es una imagen
  devolvía éxito y escribía esos bytes tal cual. Reproducido con las funciones
  reales:
  - `apply_project_icon(proyecto, "icona.txt")` → `True` y
    `app/app-icon.ico = b'no soy un icono'`;
  - `apply_project_icon(proyecto, "icona.svg")` → `True` y el ICO contenía
    `<svg xmlns=…`;
  - `apply_project_logo(proyecto, "icona.txt")` → `True` y
    `product_logo.png = b'no soy un icono'`;
  - con un `.png` corrupto la función devolvía `False` —correcto— pero dejaba
    un `app/app-icon.png` con la basura dentro, y en Linux
    `project_icon_path()` prefiere ese PNG, así que el proyecto pasaba del ICO
    de la plantilla a un icono roto;
  - MoonFix copiaba el icono del actualizador con `shutil.copy`, de modo que un
    PNG acababa como `app/updater-icon.ico`.

  El `.iflapp` embebía esos bytes como icono y Windows mostraba el icono
  genérico.
- **Causa.** `_write_png()` caía a `shutil.copyfile` cuando Pillow no podía
  abrir el archivo, sin comprobar el contenido. `apply_project_icon()` decidía
  por la extensión: cualquier sufijo fuera de `IMAGE_SUFFIXES` se copiaba
  directo como ICO sin mirar la cabecera (`is_ico_bytes` existía y sólo se
  usaba para nombrar descargas). `apply_project_logo()` copiaba sin mirar el
  contenido cuando el sufijo era `.png`, y `moonFixWizard` copiaba el icono del
  actualizador sin normalizar.
- **Solución.** `lib/project_icon.py` decide por contenido: un ICO se detecta
  por su cabecera y se copia intacto; cualquier otra cosa se convierte con
  Pillow (`_png_bytes`/`_ico_bytes`) y, si no se puede abrir, no se escribe
  nada. Todas las escrituras pasan por un temporal con `os.replace`
  (`_atomic_write`), así que un fallo no deja restos ni pisa el icono de la
  plantilla. Nuevo `apply_updater_icon()` con el mismo criterio, usado por
  `moonFixWizard`. El TUI avisa con la clave nueva `tui.icon_not_applied`
  («el archivo elegido no es una imagen válida; se conserva el icono de la
  plantilla») en vez de decir que la ruta no existe.
- **Pruebas.** `tests/test_project_icon.py` (texto, SVG, PNG corrupto sin
  residuos, imagen y ICO con sufijo equivocado, logo con sufijo `.png` y
  contenido JPEG, logo no-imagen, icono del actualizador) y
  `tests/test_tui_create_flow.py` (icono real copiado intacto y archivo que no
  es imagen avisado sin escribir nada). Nueve de los casos nuevos fallan con el
  código anterior. `tests/test_moonfix_assets.py` pasa a usar imágenes reales
  en vez de bytes ficticios, que era justo lo que el código aceptaba.
- **Cierre.** Publicado en `main` (ciclo 338, issue #159, creado por la
  auditoría del propio repositorio). Sin cambios de engine ni de formato.

## 2026-12-22 — Los menús del shell ya ejecutan la acción que declaran (R-4d1f8a62, ciclo 337)

Corrección **R-4d1f8a62** (auditoría de la integración de shell, ciclo 337). No
cambia el motor, el formato `.iflapp`, la API pública, la ley de nombres ni el
método de compilación: el CLI pasa a aceptar las acciones que su propio
`example.mexf` declara y los `.desktop` dejan de invocar un ejecutable de
Windows.

- **Síntoma.** Instalar la integración con `--install-mexf-shell example.mexf`
  generaba menús que no hacían nada. Reproducido con el parser y el renderizador
  reales:
  - `--open-package`, `--install-package`, `--install-folder`,
    `--create-project`, `--repair-project`, `--edit-mexf` y `--create-mexf`
    terminaban en `packagemaker.py: error: unrecognized arguments` (la ventana
    de uso de `argparse`), así que «Abrir paquete», «Instalar Paquete»,
    «Crear Proyecto Aquí», «Instalar como Fluthin Package», «Reparar Proyecto
    (MoonFix)», «Marcar archivo de extensiones» y «Crear Archivo de
    Extensiones (.mexf)» no abrían nada;
  - `--install-mexf "%1"` no existía y caía por coincidencia de prefijo en
    `--install-mexf-shell`, de modo que «Instalar Extensiones» intentaba
    instalar la integración de shell del propio archivo en vez de sus
    extensiones;
  - en freedesktop los once lanzadores escribían `Exec=packagemaker.exe …`, un
    binario que no existe en Linux, así que ni siquiera las entradas con flags
    válidos llegaban a arrancar.
- **Causa.** Las acciones estaban mapeadas en `_handle_gui_actions()`
  (`open_package`, `install_package`, `install_folder`, `edit_mexf`,
  `create_mexf`, `install_mexf`) pero nadie las producía: faltaban los flags en
  `CLIHandler._setup_arguments()` y en `get_action()`. El plan
  `docs/plan_mexf_asksome.md` (fase 3, punto 3) ya pedía añadirlos. En el
  renderizador, `_freedesktop_exec()` sólo traducía los marcadores `%1`/`%V` a
  `%f` y dejaba intacto el nombre del ejecutable, que el `.mexf` escribe para
  el registro de Windows.
- **Solución.** Nuevo grupo «Acciones de shell» en el parser con los ocho flags
  y la tabla `SHELL_ACTION_FLAGS` en `get_action()`; los de diálogo usan nombres
  propios (`create_project_dialog`, `repair_project_dialog`) porque `main()`
  ejecuta `create_project`/`repair_project` en headless, y se añaden a
  `_handle_gui_actions()` para que abran el diálogo con la ruta recibida.
  `_freedesktop_exec()` quita el `.exe` del primer token. `--compile-project`
  conserva su significado (alias headless de `--buildthis`). Nueve claves
  `cli.help_*` en los catorce catálogos (`tools/translations_cli.py` y
  `python -m tools.generate_lang_files`).
- **Pruebas.** `tests/test_cli_shell_actions.py` (12 casos: cada flag con su
  acción y su ruta, `--install-mexf` que ya no se confunde con
  `--install-mexf-shell`, `--install-mexf-shell` intacto, el alias headless de
  `--compile-project`, todos los comandos del `example.mexf` aceptados por el
  parser y los dos diálogos invocados con la ruta) y
  `tests/test_mexf_shell.py::test_render_desktop_entries_drop_the_windows_extension`.
  Los casos nuevos fallan con el código anterior. Pasan los 64 de la selección
  de CLI/i18n/mexf y `pyflakes` sale limpio.
- **Cierre.** Publicado en `main` (ciclo 337). No hay issue de usuario: es una
  auditoría de la integración que el propio repositorio instala. La suite de
  partida estaba en verde (2942 pasan, 1 omitida, 90 subtests).

## 2026-12-22 — Un guion llamado `__main__.py` ya no rompe el backend zipapp (R-3f7c1a92, ciclo 336)

Corrección **R-3f7c1a92** (auditoría de `lib/blindcubeEngine/compilers.py`,
ciclo 336). No cambia el motor, el formato `.iflapp`, la API pública, la ley de
nombres ni el método de compilación: sólo evita que el lanzador que genera el
backend `zipapp` pise al guion del usuario.

- **Síntoma.** Compilar con `zipapp` un guion llamado `__main__.py` producía un
  `.pyz` que no arrancaba. Reproducido con el backend real y `subprocess`:
  - `__main__.py` sin `main()` terminaba con `RecursionError: maximum recursion
    depth exceeded` (el lanzador se importaba a sí mismo);
  - `__main__.py` con `main()` ni siquiera generaba archivo: `zipapp` respondía
    «Cannot specify entry point if the source has __main__.py»;
  - un guion con guion (`demo-app.py`) que define `main()` sin el guard
    `if __name__ == '__main__'` generaba un `.pyz` que no ejecutaba `main` y
    terminaba en silencio;
  - una carpeta con su propio `__main__.py` auxiliar impedía compilar cualquier
    otro guion con `main()` por la misma restricción de `zipapp`.
- **Causa.** `ZipappBackend.compile()` escribía siempre un `__main__.py` de
  lanzamiento sobre la copia temporal. Si el guion ya se llamaba `__main__.py`,
  el lanzador reemplazaba al guion (o `zipapp` se negaba a añadir un punto de
  entrada). Además, el lanzador usaba `runpy.run_module(...)`, que define
  `main` pero no lo llama.
- **Solución.** `__main__.py` se aparta siempre a un módulo seguro
  (`_pm_entry`, o `_pm_entry2`… si ya existe) y el lanzador replica el punto de
  entrada de `zipapp`: `from <módulo> import main; main()` cuando el guion
  define `main()`, y `runpy.run_module(...)` cuando no. La copia temporal
  también se usa si la carpeta ya trae un `__main__.py`, para que `zipapp` no
  rechace el punto de entrada.
- **Pruebas.** `tests/test_zipapp_packaging.py::ZipappEntryNameTests` (4 casos:
  los tres síntomas y el `__main__.py` auxiliar); los cuatro fallan con el
  código anterior. Pasan los 7 casos del archivo, los 95 de la selección
  relacionada (`test_hardening`, `test_build_icon_artifact`,
  `test_build_output_inside_project`, `test_non_utf8_sources`,
  `test_metadata_version_repair`, `test_iflapp_ide`) y `pyflakes` sale limpio.
- **Cierre.** Publicado en `main` (ciclo 336). No hay issue de usuario: es una
  auditoría del backend de reserva. La suite completa de partida estaba en
  verde (2938 pasan, 1 omitida, 90 subtests).

## 2026-12-22 — El envío de AIDE ya no puede esperar diez veces su tiempo límite (R-4c1f9e27, ciclo 335)

Corrección **R-4c1f9e27** (auditoría del envío de AIDE, ciclo 335, issue #88).
No cambia el motor, el formato `.iflapp`, la API pública, la ley de nombres ni
el método de compilación: acota la espera del envío a lo que promete su
`timeout`.

- **Síntoma.** Al enviar un mensaje, AIDE podía quedarse en «Pensando…» mucho
  más tiempo del que declara el tiempo límite del envío (120 s por defecto).
  Reproducido con el código anterior y un SDK falso que tarda 0,18 s en cada
  paso con `timeout=0,2`: el envío tardaba **0,72 s**, 3,6 veces el límite, y
  aun así respondía. Con los tres modelos de respaldo y un servicio que
  responde justo antes del límite, la suma podía pasar de los veinte minutos.
- **Causa.** El `timeout` se aplicaba **a cada espera por separado**
  (`client.start()`, catálogo de modelos, `create_session()` y
  `send_and_wait()`), y el bucle de reintento repite sesión y envío por cada
  modelo candidato. Nada acotaba el total, así que la espera visible era la
  suma de todos los tramos.
- **Solución.** Un único presupuesto por envío: `_ask_copilot()` calcula un
  `deadline` y cada paso espera sólo lo que queda (`_budget()`); al agotarse se
  levanta `TimeoutError`, que el diagnóstico ya clasifica como fallo de
  conexión. El catálogo de modelos es opcional y tiene su propio tope
  (`CATALOG_TIMEOUT_SECONDS = 5 s`, nunca más de la mitad del presupuesto) para
  que un catálogo colgado no deje la respuesta sin tiempo.
- **Pruebas.** `tests/test_aide_backend.py::SendPathTimeoutTest`:
  `test_the_whole_send_shares_a_single_time_budget` (falla con el código
  anterior: el envío terminaba «bien» tras 0,72 s con `timeout=0,2`) y
  `test_a_slow_but_successful_send_still_fits_the_budget` (un envío lento pero
  válido sigue respondiendo). Los 92 casos de `test_aide_backend.py` y
  `test_aide_chat.py` pasan.
- **Cierre.** Publicado en `main` (ciclo 335). El issue #88 sigue abierto: la
  congelación en el equipo del reporte aún necesita su log o una grabación, y
  este arreglo elimina otra vía reproducible de espera desmedida.

## 2026-12-22 — La instancia única ya no puede partirse en dos al liberar el cerrojo (R-8c4e2f17, ciclo 334)

Corrección **R-8c4e2f17** (auditoría de `lib/single_instance.py`, ciclo 334). No
cambia el motor, el formato `.iflapp`, la API pública ni la compilación: el
archivo del cerrojo conserva su identidad.

- **Síntoma.** Dos ventanas de PackageMaker podían quedar abiertas a la vez y
  compartir `data/pm.data` y la carpeta de build del proyecto, que es
  exactamente lo que la guarda existe para impedir. Reproducido con el código
  real: la instancia dueña libera el cerrojo, otra que ya había abierto el
  archivo antes del cierre bloquea el inodo borrado y una tercera crea un
  archivo nuevo con el mismo nombre y también se considera dueña; las dos
  devuelven `acquired=True`.
- **Causa.** `InstanceLock.release()` cerraba el descriptor y **borraba** el
  archivo del cerrojo. Un bloqueo identifica al recurso por su inodo, no por su
  nombre: al desaparecer el nombre, la siguiente instancia crea otro archivo y
  puede bloquearlo aunque alguien siga bloqueando el anterior.
- **Solución.** `release()` cierra el descriptor y deja el archivo; el kernel
  suelta el bloqueo al cerrar (o al morir el proceso), que es la propiedad en
  la que se apoya el módulo. El PID que queda escrito sólo se lee cuando otra
  instancia viva retiene el bloqueo, así que un valor viejo no se usa para
  decidir nada.
- **Pruebas.** `tests/test_single_instance.py`: nuevo caso
  `test_release_keeps_the_file_so_an_opened_claim_cannot_split` (una instancia
  que abrió antes del cierre bloquea el mismo inodo y la siguiente queda
  rechazada con su PID) y el caso del PID ahora comprueba que el archivo
  permanece. Los 18 casos de `test_single_instance.py` y
  `test_single_instance_activation.py` pasan.
- **Cierre.** Publicado en `main` (ciclo 334). No se prepara release: siguen
  abiertos #136 por Q-046, #131/#134 y #133 sin evidencia, y Q-046/Q-047 sin
  respuesta.

## 2026-12-22 — Cambiar de idioma ya no confunde etiquetas que comparten texto (R-2f7c4a19, ciclo 333)

Corrección **R-2f7c4a19** (auditoría de i18n, ciclo 333). No cambia el motor,
el formato `.iflapp`, la API pública ni la compilación: la retraducción en vivo
recuerda la clave de los textos ambiguos.

- **Síntoma.** Al cambiar de idioma, algunas etiquetas se traducían con la
  clave de otro control. En el landing de GitHub, el botón final del asistente
  («Listo») aparecía como **«Ready»** en inglés en vez de «Done», y el
  marcador del usuario como «GitHub Username» en vez de «GitHub username».
  Al volver a español, «Ajustes» podía reaparecer como «Configuración» y
  «Salir» como «Exit» en inglés en lugar de «Sign out».
- **Causa.** `lib/live_i18n.py` resuelve el texto por valor: indexa todas las
  traducciones y devuelve la **primera** clave que coincide. Varias claves
  comparten texto en un idioma pero no en otro («Salir» es `github.logout` y
  `updater.exit`; «Settings» es `sidebar.config` y `aide.settings`), así que la
  clave elegida dependía del orden del catálogo y no del control.
- **Solución.** `bind_key(widget, key, slot)` fija la clave del texto, el
  marcador o el elemento de un control; `retranslate_widget()` la usa cuando el
  texto actual sigue siendo una traducción conocida de esa clave (o una
  plantilla con los mismos marcadores) y, si no, vuelve a la resolución por
  valor. Así una etiqueta de estado que cambia de contenido no queda clavada en
  la clave con la que nació. Se anotaron los controles ambiguos del landing
  (botones Atrás/Siguiente/Listo, marcador de usuario), del cierre de sesión
  (perfil, tarjeta y panel de ajustes), del botón de ajustes de AIDE, de la
  actualización propia y del asistente de creación de proyecto.
- **Pruebas.** `tests/test_live_language_switch.py`: ida y vuelta
  es→en→es de `github.logout`/`aide.settings`, una etiqueta de estado que
  cambia de texto, y el botón «Listo» del asistente del landing, que ahora dice
  «Done» y no «Ready». Comprobado también con la ventana real
  (`PackageTodoGUI` + `apply_ui_language()`): `Listo` → `Done` → `Listo` y
  `Usuario de GitHub` → `GitHub username` → `Usuario de GitHub`.
- **Cierre.** Publicado en `main` (ciclo 333). No se prepara release: siguen
  abiertos #136 por Q-046, #131/#134 y #133 sin evidencia, y Q-046/Q-047 sin
  respuesta.

## 2026-12-22 — El updater aplica la actualización sobre la instalación, no sobre el directorio de trabajo (R-4b7e1d92, ciclo 333)

Corrección **R-4b7e1d92** (auditoría de `lib/coreUpdater/`, ciclo 333). No
cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación: fija la raíz de la instalación y deja de depender del directorio
de trabajo.

- **Síntoma.** Lanzar el updater desde otra carpeta —un acceso directo con
  «Iniciar en» distinto, una consola abierta en el escritorio, un `--silent`
  desde una tarea programada— leía `details.xml` del directorio de trabajo y
  aplicaba el paquete sobre él. Reproducido con el worker real desde una
  carpeta con un `details.xml` ajeno: la actualización informó `+2 ~0 -3`,
  borró `notas.txt` y el `details.xml` de esa carpeta, dejó la app instalada en
  la versión vieja y devolvió éxito. Sin un `details.xml` ajeno el resultado era
  «No se pudo leer details.xml» y la actualización no se aplicaba nunca.
- **Causa.** `InstallerWorker.run()` aplicaba con
  `update_supervisor.apply_tree(ext_dir, os.getcwd())`, descargaba y extraía en
  `pending_update.zip`/`update_temp_extracted` dentro del directorio de trabajo,
  y `update_app()` leía `_rXml("details.xml")`; el respaldo `.iflapp` instalaba
  en `os.getcwd()`. `apply_tree` **elimina** los archivos del destino ausentes
  en el paquete, así que apuntar al directorio equivocado destruye lo que haya
  en él. Misma clase de fallo que R-6f8a3d15 y R-4c9d2e71: una ruta implícita
  decidiendo un borrado destructivo.
- **Solución.** `lib/coreUpdater/core.py` expone `install_root()` (carpeta del
  ejecutable en un build congelado de PyInstaller o Nuitka y raíz del
  repositorio al correr desde el código; `PM_INSTALL_ROOT` la fija en
  instalaciones portátiles) y `details_xml_path()`; `XML_PATH` y `LOG_PATH`
  pasan a ser absolutos dentro de esa raíz. `InstallerWorker` recibe `target`
  (por defecto `install_root()`), descarga y extrae en un directorio temporal
  único (`tempfile.mkdtemp`) que borra en un `finally` con
  `lib.file_ops.remove_tree`, y escribe el informe en `<target>/data/`.
  `update_app()` lee `<install_root>/details.xml`, el respaldo `.iflapp` instala
  en `install_root()`, `sync_templates_to_local(source_dir)` recibe la carpeta
  extraída —buscar en `./update_temp_extracted` sólo funcionaba desde la
  instalación— y el reinicio posterior (`ModernUpdaterWindow`,
  `updater.py --apply-update`/`--restart`) relanza la instalación, no el
  directorio de trabajo.
- **Pruebas.** `tests/test_updater_install_root.py` (8 casos): `install_root()`
  en código fuente, en build congelado, en build de Nuitka y con
  `PM_INSTALL_ROOT`; el worker aplica sobre la instalación y no toca una carpeta
  ajena usada como directorio de trabajo (falla con el código anterior: la
  carpeta quedaba con `data/`, `main.py`, `nuevo.py` y sin `notas.txt`);
  `update_app()` lee el `details.xml` de la instalación y no el del directorio
  de trabajo; el respaldo `.iflapp` instala en la raíz de la instalación; la
  sincronización de plantillas lee la carpeta extraída que se le pasa. Se
  actualizaron `tests/test_updater_apply_update.py`,
  `tests/test_updater_download_guard.py` (el temporal bloqueado ahora se cubre
  con `mkdtemp` y ya no quedan restos en el destino),
  `tests/test_updater_silent_iflapp_update.py`,
  `tests/test_updater_template_sync.py`,
  `tests/test_updater_optional_dependencies.py` y
  `tests/test_updater_noncanonical_metadata.py`.
- **Cierre.** Publicado en `main` (ciclo 333); queda en
  `docs/bugs_en_observacion.md` por ser una pérdida de datos del usuario:
  vigilar que una actualización lanzada desde otro directorio de trabajo siga
  aplicándose sobre la instalación y que `data/` se conserve.

## 2026-12-22 — Instalar un archivo que no es una app ya no vacía la instalación existente (R-6f8a3d15, ciclo 332)

Corrección **R-6f8a3d15** (auditoría de `lib/coreUpdater/workers.py`, ciclo
332). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación: exige que el paquete instalado contenga una aplicación antes de
aplicarlo por diferencias.

- **Síntoma.** Instalar sobre una app ya instalada un `.iflapp` que en realidad
  no es un paquete —un ZIP legible renombrado, un paquete empaquetado desde una
  carpeta equivocada— borraba su contenido y aun así informaba «Instalación
  completada». Medido con el worker real: la instalación pasó de 4 archivos a 1,
  desaparecieron el lanzador, `details.xml` y un `notas.txt` del usuario que
  vivía en la raíz de la app, y se creó `data/update-backup` como si fuera una
  actualización legítima. En un destino nuevo, el mismo archivo dejaba una
  carpeta con un `readme.txt` suelto y devolvía éxito.
- **Causa.** `IFLAPPInstallerWorker` extraía el paquete a un directorio temporal
  y lo aplicaba con `update_supervisor.apply_tree`, que **elimina** los archivos
  del destino ausentes en el paquete. Nada comprobaba que lo extraído fuera una
  aplicación: `extract_iflapp`/`safe_extract_zip` sólo validan el contenedor y
  las rutas, no su contenido. Es la misma clase de fallo que R-4c9d2e71 y
  R-4b8e2f61: un archivo de datos decidiendo un borrado destructivo.
- **Solución.** `looks_like_package()` acepta el contenido si trae al menos un
  archivo propio de una app (`details.xml`, `version.res`, `autorun`,
  `autorun.bat`, `.storedetail`, `updater.py` o `config/settings.json`). El
  worker valida el temporal **antes** de crear el destino y, si no es un
  paquete, se niega con un motivo claro y no toca nada. Un paquete mínimo con
  `details.xml` sigue instalándose y una actualización legítima sigue
  eliminando los archivos obsoletos y conservando `data/`.
- **Pruebas.** `tests/test_install_package_validation.py` (5 casos): un archivo
  ajeno no toca una instalación existente (conserva `main.py`, `details.xml`,
  `notas.txt` y `data/usuario.db`, sin respaldo), no crea el destino cuando no
  existe, un paquete mínimo con `details.xml` se instala, una actualización
  válida elimina lo obsoleto y conserva los datos, y la tabla de marcadores.
  Los dos primeros fallan con el código anterior (la instalación se vaciaba y
  la función devolvía `True`); la tabla documenta los marcadores aceptados.
- **Cierre.** Publicado en `main` (ciclo 332); queda en
  `docs/bugs_en_observacion.md` por ser una pérdida de datos del usuario:
  vigilar que instalar y actualizar un `.iflapp` canónico siga sustituyendo la
  versión anterior y conservando `data/`.

## 2026-12-21 — Instalar un paquete ya no puede aplicar su contenido fuera de Fluthin Apps (R-4c9d2e71, ciclo 331)

Corrección **R-4c9d2e71** (auditoría de `lib/coreUpdater/installer.py`, ciclo
331). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación: corrige el nombre de la carpeta destino de una instalación.

- **Síntoma.** Instalar un `.iflapp` cuyo nombre de archivo es `...iflapp`
  aplicaba el paquete sobre la carpeta **padre** de Fluthin Apps y borraba los
  archivos que el paquete no traía (los documentos del usuario), y aun así
  informaba «Instalación completada». Con `..iflapp` el destino era la propia
  carpeta de apps, así que el paquete se aplicaba encima de las apps ya
  instaladas. Con una carpeta de origen terminada en `..`
  (`install_folder_to_apps`) el destino también quedaba fuera de Fluthin Apps;
  ahí el intercambio fallaba, pero con un mensaje que no explicaba nada.
- **Causa.** El destino se derivaba del nombre sin comprobarlo:
  `Path("...iflapp").stem` es `".."` y `Path("carpeta/..").name` también, así que
  `<apps> / ".."` resolvía a la carpeta padre. `install_iflapp` aplica el
  contenido por diferencias (`update_supervisor.apply_tree`), que **elimina los
  archivos del destino ausentes en el paquete**: es la misma clase de fallo que
  R-1c7e4a92 y R-9c4f1a76, un nombre de datos dirigiendo un borrado destructivo.
- **Solución.** `_destination_name()` acepta sólo un componente de ruta seguro
  (rechaza `""`, `.`, `..` y cualquier separador). `install_iflapp_to_apps()`
  rechaza el paquete con un motivo claro y no toca nada; `install_folder_to_apps()`
  usa el nombre real de la carpeta (resuelto) y, si tampoco sirve, se niega. Los
  nombres normales (paquete canónico y carpeta de proyecto) se instalan igual
  que antes.
- **Pruebas.** `tests/test_install_destination_name.py` (5 casos): `...iflapp`
  no toca `Documents`, `..iflapp` no pisa las apps instaladas, el paquete
  canónico sigue instalándose en su carpeta, `carpeta/..` instala la carpeta
  resuelta sin sustituir `Documents`, y la tabla de nombres aceptados/rechazados.
  Los dos primeros dejan al usuario sin datos con el código anterior; el
  cuarto apuntaba el destino a `Documents` y no instalaba nada.
- **Cierre.** Publicado en `main` (ciclo 331); queda en
  `docs/bugs_en_observacion.md` por ser una pérdida de datos del usuario: vigilar
  que instalar un `.iflapp` normal y una carpeta de proyecto sigan creando su
  carpeta en Fluthin Apps.

## 2026-12-21 — Un intercambio fallido al instalar una app ya no borra la instalación anterior (R-4b8e2f61, ciclo 330)

Corrección **R-4b8e2f61** (auditoría de `lib/file_ops.py::replace_tree`, issue
#155, reportado por JesusQuijada34). No cambia el motor, el formato `.iflapp`,
la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación: corrige el orden de operaciones de un intercambio de carpetas que
podía dejar al usuario sin ninguna versión instalada.

- **Síntoma.** `lib.coreUpdater.installer.install_folder_to_apps()` copia una
  carpeta de app sobre la instalación existente y promete que «un fallo no deja
  la instalación anterior a medias». Si el intercambio fallaba (destino
  bloqueado por otro proceso o el antivirus, permisos de la carpeta padre, corte
  del proceso entre el borrado y el renombrado), la app instalada ya no existía
  y no quedaba ninguna de las dos versiones: `replace_tree()` devolvía `False`
  con el destino vacío.
- **Causa.** El orden era `copiar a staging` → `remove_tree(destino)` →
  `os.replace(staging, destino)`. El borrado previo es irreversible y abre una
  ventana en la que el destino no existe; además, un `os.replace` que falla
  después ya no tiene nada que restaurar.
- **Solución.** La instalación anterior se aparta con un **renombrado**
  (`.<nombre>.pm-old-<token>`), se intercambia la copia y sólo entonces se borra
  el respaldo. Si el intercambio falla, el respaldo vuelve a su sitio; si ni el
  renombrado de vuelta funciona, el árbol anterior se conserva en el respaldo en
  vez de perderse. La copia a staging y la limpieza de temporales no cambian.
- **Pruebas.** `tests/test_file_ops_replace_tree.py` (6 casos): intercambio
  normal, destino inexistente, fallo del intercambio (la instalación anterior
  sigue completa y no quedan temporales), fallo al apartar el destino (no se
  toca nada), último recurso (el árbol anterior queda en el respaldo) y origen
  inexistente. Los dos casos de fallo dejan el destino borrado con el código
  anterior.
- **Cierre.** Publicado en `main` (ciclo 330). Queda en
  `docs/bugs_en_observacion.md` por ser una pérdida de datos del usuario: vigilar
  que la instalación de una carpeta de app y la actualización sigan sustituyendo
  la versión anterior y no dejen respaldos `.<nombre>.pm-old-*`.

## 2026-12-21 — Una copia del removedor de un `.asksome` ya no borra la carpeta desde la que se ejecuta (R-6a9c2e54, ciclo 329)

Corrección **R-6a9c2e54** (auditoría de
`lib/blindcubeEngine/asksome_installer.py`, issue #154, reportado por
JesusQuijada34). No cambia el motor, el formato `.iflapp` ni `.asksome`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de compilación:
corrige el alcance de un borrado recursivo decidido por la ruta desde la que se
lanza el removedor.

- **Síntoma.** El removedor que el instalador escribe junto a cada app
  (`removeme.py`) borraba la carpeta **desde la que se ejecuta**, no la que
  registró la instalación. Copiarlo a una carpeta con archivos del usuario y
  ejecutarlo eliminaba esa carpeta entera, con todo su contenido, y salía con
  código 0 (en silencio con `--silent`).
- **Causa.** `_install_dir()` devolvía el directorio del script (o del
  ejecutable congelado) y `_remove()` borraba ese árbol sin comprobar que fuera
  la instalación de esta app. El removedor es un script suelto, con nombre
  genérico y ejecutable, así que cualquier carpeta era un destino válido para el
  borrado recursivo.
- **Solución.** `_read_record()` e `_is_install_dir()` exigen que la carpeta
  contenga `install.json`, que su `app_id` coincida con el de este removedor y
  que su `install_dir` resuelva a la misma carpeta. Si no se cumple, no borra
  nada, explica el motivo por consola y sale con código 2; la opción `--force`
  (documentada en `removeme --help` y en el mensaje de rechazo) permite
  desinstalar una instalación movida o con el registro perdido. La
  desinstalación normal, `uninstall_asksome()` y `--build-removeme` no cambian.
- **Pruebas.** `tests/test_mexf_asksome.py` gana
  `test_generated_removeme_refuses_foreign_folder`,
  `test_generated_removeme_explains_why_it_refuses`,
  `test_generated_removeme_refuses_other_app_record` y
  `test_generated_removeme_accepts_moved_install_with_force` (los cuatro fallan
  con el código anterior: carpeta borrada y código 0 en vez de 2).
  `tests/test_config_and_removeme_robustness.py` actualiza el caso del registro
  corrupto: se niega sin `--force` y desinstala con él.
- **Cierre.** Publicado en `main` (ciclo 329); queda en observación por ser una
  pérdida de datos del usuario. Sin la comprobación, una copia del removedor en
  `documentos/` borraba `documentos/` con todo su contenido.

## 2026-12-21 — Desinstalar un Python portable ya no borra una carpeta que no gestiona (R-9c4f1a76, ciclo 328)

Corrección **R-9c4f1a76** (auditoría de `lib/python_portable_manager.py`,
ciclo 328, issue #153). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación: corrige un borrado recursivo que dirigía una ruta de datos.

- **Síntoma.** Con un `data/pmCodeEditor/config.json` cuya entrada `3.12`
  apuntaba a una carpeta ajena (por ejemplo `documentos/`), el gestor de
  intérpretes del editor mostraba ese Python como instalado y, al desinstalarlo,
  respondía «Python 3.12 desinstalado» tras borrar la carpeta del usuario con
  todo su contenido.
- **Causa.** `_load_config()` cargaba cada entrada del JSON sin mirar la ruta y
  `uninstall_version()` ejecutaba `remove_tree(install.path)`. `config.json`
  vive en `data/`, se edita a mano y se copia entre equipos, así que una ruta
  absoluta de otra máquina, una entrada obsoleta o un valor retocado dirigían
  un borrado recursivo fuera de `python/`. Es la misma clase de fallo que
  R-1c7e4a92 en el build: una ruta de datos decidiendo un borrado destructivo.
- **Solución.** `_is_managed_path()` exige que la ruta resuelta esté dentro de
  `python_dir` y que no sea la propia raíz gestionada. `_load_config()`
  descarta las entradas que no cumplen la condición, de modo que tampoco
  aparecen en la lista de intérpretes, y `uninstall_version()` vuelve a
  comprobarlo antes de borrar, así que una ruta inyectada en memoria tampoco se
  elimina: descarta el registro, lo guarda y avisa por `status_message`. La
  desinstalación legítima no cambia.
- **Pruebas.** `tests/test_python_portable_uninstall.py::UnmanagedRecordTests`
  (5 casos): ruta ajena no listada, no borrada al desinstalar, no borrada al
  inyectarla en memoria, raíz `python/` protegida y entrada legítima que sí se
  elimina. Los cuatro casos de la fuga fallan con el código anterior.
- **Cierre.** Publicado en `main` (ciclo 328); no requiere observación. El
  aviso de fallo ya existente en `interpreter_config_dialog` es el que ve el
  usuario cuando la desinstalación se rechaza.

## 2026-12-21 — Desinstalar la integración de shell retira el generador de miniaturas (R-7b3e2d58, ciclo 327)

Corrección **R-7b3e2d58** (auditoría de `lib/mexf_shell.py`, ciclo 327). No cambia
el motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley
de nombres ni el método de compilación: corrige la desinstalación de la
integración de shell declarada en un `.mexf`.

- **Síntoma.** Tras `--uninstall-shell` (o `uninstall_plan()`), el escritorio
  seguía intentando generar miniaturas de los paquetes: quedaban en
  `~/.local/share/thumbnailers/` tanto `packagemaker.thumbnailer` como su
  lanzador `packagemaker-thumbnailer`. El lanzador apunta con `PYTHONPATH` a la
  instalación de PackageMaker, así que el sistema ejecutaba un script huérfano
  cada vez que mostraba una carpeta con `.iflapp`. Además, `install_plan()` y
  `install_shell_integration()` sólo anunciaban la entrada `.thumbnailer` y
  ocultaban el lanzador que también escribían, de modo que ni la CLI ni el
  usuario podían saber qué archivos se habían creado.
- **Causa.** `write_thumbnailer()` escribe dos archivos, pero devuelve sólo la
  ruta de la entrada. `install_plan()` guardaba esa única ruta y
  `uninstall_plan()` construía su lista de objetivos a partir de los
  renderizadores (asociaciones, menús, accesos directos y `environment.d`), sin
  incluir nunca la carpeta `thumbnailers/`.
- **Solución.** `lib/native_shell.py` expone `THUMBNAILER_ENTRY_NAME`,
  `THUMBNAILER_RUNNER_NAME` y `thumbnailer_files()`, y los dos instaladores
  informan de ambas rutas en `written`. `uninstall_plan()` añade las dos a sus
  objetivos y gana el parámetro `thumbnailer` (por defecto `True`) para reflejar
  el de `install_plan()`.
- **Pruebas.** `tests/test_mexf_shell.py` gana
  `test_install_plan_reports_every_file_it_writes` y
  `test_uninstall_plan_removes_the_thumbnailer_files`, y el ida y vuelta ahora
  exige que desaparezca **todo** lo escrito;
  `tests/test_native_shell.py::test_install_shell_integration_freedesktop`
  exige el lanzador en `written`. Los cuatro casos fallan con el código
  anterior.
- **Cierre.** Publicado en `main` (ciclo 327). El generador es compartido por
  toda la instalación de PackageMaker, así que desinstalar cualquier
  integración lo retira; el siguiente `install` lo vuelve a escribir.

## 2026-12-21 — Dos entradas con la misma clave ya no se pisan al instalar el shell (R-2c9f4a17, ciclo 327)

Corrección **R-2c9f4a17** (auditoría de `lib/mexf_shell.py`, ciclo 327). No
cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación: corrige los nombres de los ficheros `.desktop` que genera la
integración de shell.

- **Síntoma.** Un `.mexf` con dos asociaciones que comparten `prog_id` (por
  ejemplo `.txt` y `.md` con `prog_id: Editor`) instalaba **una sola** entrada
  de escritorio, y dos menús contextuales con la misma etiqueta (`Abrir` para
  archivo y para carpeta) instalaban **un solo** `servicemenu`. La segunda
  entrada se perdía en silencio: el escritorio no ofrecía abrir el `.md` ni el
  menú de carpeta.
- **Causa.** `render_desktop_entries()` y `render_servicemenus()` construían la
  clave del diccionario con `_slug(prog_id)` o `_slug(label)`; dos valores
  distintos podían producir el mismo slug y el segundo asignaba sobre el
  primero.
- **Solución.** `_unique_key()` añade un sufijo numérico determinista (`-2`,
  `-3`…) cuando la clave ya está ocupada. El orden de las entradas no cambia,
  así que `uninstall_plan()` recalcula exactamente los mismos nombres y retira
  todos los ficheros.
- **Pruebas.** `tests/test_mexf_shell.py` gana
  `test_renderers_keep_entries_whose_key_would_collide` (dos entradas y dos
  menús, cada uno con su MIME y su comando) y
  `test_colliding_keys_still_round_trip_on_uninstall` (no queda ningún archivo
  tras desinstalar). El primero falla con el código anterior.
- **Cierre.** Publicado en `main` (ciclo 327).

## 2026-12-21 — Un `.iflapp` con la cabecera delantera dañada sigue siendo un `.iflapp` (R-5f1c8a42, ciclo 326)

Corrección **R-5f1c8a42** (auditoría de
`lib/blindcubeEngine/iflapp_format.py`, ciclo 326). No cambia el motor, el
formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres
ni el método de compilación: corrige la detección de formato, que no veía la
cabecera de cola que el propio lector ya recuperaba.

- **Síntoma.** Un `.iflapp` con los ocho primeros bytes dañados (una copia a
  medias, un sector corrupto, un editor que toca el encabezado) se daba por
  «desconocido» en las rutas que preguntan primero el formato: el build
  (`is_valid_container()`), el actualizador (`lib/coreUpdater/workers.py`), el
  dropper y la ficha del proyecto. A la vez, `read_iflapp_header()` leía ese
  mismo archivo sin problema y `verify_iflapp()` lo daba por válido, así que el
  usuario veía un paquete «inválido» que la herramienta de verificación
  aprobaba. En el otro sentido, un archivo cualquiera que llevara los bytes
  `IFLAPPTR` cerca del final se anunciaba como contenedor v2.
- **Causa.** `sniff_format()` buscaba la cola redundante en una ventana fija de
  los últimos 256 bytes. El marcador `IFLAPPTR` queda `header_len + 68` bytes
  antes del final y la cabecera está alineada a 4 KiB, así que nunca entraba en
  esa ventana: `_read_trailer()`, que sí lo encuentra y valida que la longitud
  declarada encaje con el final del archivo, no se consultaba desde el detector.
- **Solución.** `sniff_format()` usa `_read_trailer()`, la misma búsqueda
  validada que emplea `read_iflapp_header()`, de modo que el formato, la
  lectura y la verificación coinciden. Un archivo sin cola válida sigue siendo
  «desconocido» y un ZIP sigue siendo «zip».
- **Pruebas.** `tests/test_iflapp_format.py::RedundantTrailerTests` gana
  `test_the_format_is_still_detected_after_the_damage` (formato, `IflappReader`
  y verificación sobre el contenedor dañado) y
  `test_a_file_with_only_the_marker_is_not_a_container` (sin falsos positivos).
  Las dos fallan con el código anterior.
- **Cierre.** Publicado en `main` (ciclo 326); no requiere observación: el
  resultado es determinista y está cubierto por pruebas.

## 2026-12-21 — Un venv recreado vuelve a instalar sus dependencias (R-2f7c8d51, ciclo 325)

Corrección **R-2f7c8d51** (auditoría de
`lib/blindcubeEngine/build_sandbox.py`, ciclo 325). No cambia el motor, el
formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres
ni el método de compilación: corrige el marcador que decide si el entorno
aislado ya tiene sus dependencias.

- **Síntoma.** Tras borrar a mano la carpeta del venv para liberar espacio
  (`<proyecto>/build/pm-sandbox/<backend>/venv`), el build siguiente recreaba el
  entorno pero **no instalaba nada**: compilaba sin las dependencias del
  proyecto o fallaba al importarlas, y el aviso hablaba de un backend que «no se
  importa». El usuario tenía que borrar `build/pm-sandbox` completo o esperar a
  que otro cambio de dependencias forzara la instalación.
- **Causa.** `BuildSandbox` guarda la lista de paquetes instalados en
  `<backend>/installed.json`, junto al venv y no dentro. `prepare()` recreaba el
  venv cuando faltaba, pero después comparaba esa lista con la pedida: al
  coincidir, se saltaba el `pip install` aunque el entorno recién creado
  estuviera vacío.
- **Solución.** Al crear un venv nuevo, `prepare()` invalida el marcador
  (`_write_marker(())`), así que la comprobación siguiente instala las
  dependencias. Si el `pip install` falla, el marcador queda vacío y el build
  siguiente lo vuelve a intentar.
- **Pruebas.** `tests/test_build_sandbox_network.py` gana
  `test_a_recreated_venv_installs_the_dependencies_again`: prepara el entorno,
  borra el venv, vuelve a prepararlo y exige que `pip install` se ejecute. La
  prueba falla con el código anterior (`pip` no se lanzaba).
- **Cierre.** Publicado en `main` (ciclo 325); no requiere observación: el
  resultado es determinista y está cubierto por pruebas.

## 2026-12-21 — Un paquete inexistente ya no cambia la red a «uso medido» (R-5a9c3e17, ciclo 325)

Corrección **R-5a9c3e17** (auditoría de
`lib/blindcubeEngine/build_sandbox.py`, ciclo 325). No cambia el motor, el
formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres
ni el método de compilación: corrige qué fallos de `pip` pueden cambiar la
preferencia de red del usuario.

- **Síntoma.** Un `requirements.txt` con un paquete mal escrito o inexistente
  dejaba la aplicación en «uso medido» **para siempre** y avisaba de «sin
  conexión a internet» aunque la conexión funcionara. El build siguiente ya no
  descargaba nada: compilaba con el backend embebido y las dependencias
  locales, y el usuario tenía que volver a «sin restricción» a mano en
  Configuración → Red.
- **Causa.** `BuildSandbox.prepare()` marcaba `network_error` con
  `is_network_failure()`, cuyos marcadores incluyen `could not find a version`
  y `connection reset`, y escribía el mensaje «sin conexión a internet para
  instalar las dependencias: …». `IsolatedBackend._open_sandbox()` decidía
  después con `is_offline_failure(sandbox.last_error)`, y ese prefijo ya
  contenía «sin conexión»: la comprobación estricta se evaluaba sobre su propio
  texto, así que cualquier fallo de red pasaba por falta de conexión y
  `switch_to_metered_mode()` guardaba la preferencia.
- **Solución.** `BuildSandbox` guarda `offline_error` (sólo `True` cuando
  `is_offline_failure(detail)` lo demuestra) y sólo ese caso escribe el mensaje
  de «sin conexión»; un fallo de red que no prueba la falta de conexión se
  informa con el mensaje normal de `pip install` y no toca la preferencia.
  `IsolatedBackend` decide con `offline_error` y avisa con `[WARN]` de que la
  preferencia no cambia; si el objeto no expone el atributo se conserva la
  comprobación anterior sobre el mensaje.
- **Pruebas.** `tests/test_build_sandbox_network.py` gana
  `test_prepare_does_not_claim_offline_for_a_missing_package`,
  `test_prepare_marks_a_real_offline_failure`,
  `test_missing_package_does_not_switch_the_stored_preference` y
  `test_real_offline_sandbox_switches_the_preference_once`, que usan el
  `BuildSandbox` real con un `pip` simulado. Los dos que comprueban el paquete
  inexistente fallan con el código anterior: el mensaje decía «sin conexión» y
  la preferencia quedaba en «uso medido».
- **Cierre.** Publicado en `main` (ciclo 325); no requiere observación: el
  resultado es determinista y está cubierto por pruebas.

## 2026-12-21 — Un ZIP extraído conserva los permisos de sus archivos (R-8d4e2a15, ciclo 324)

Corrección **R-8d4e2a15** (auditoría de `lib/safe_zip.py`, ciclo 324). No cambia
el motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley
de nombres ni el método de compilación: alinea la extracción de ZIP con la del
contenedor v2.

- **Síntoma.** Extraer un ZIP dejaba todos los archivos con el modo por defecto
  (`0o644`), así que un miembro que en el ZIP era ejecutable —`autorun`,
  `packagemaker.py`, un binario del paquete— se instalaba **sin** permiso de
  ejecución. El síntoma se ve tras una actualización: `updater.py` descarga el
  ZIP, lo extrae con `safe_extract_zip()` y aplica el árbol con
  `update_supervisor.apply_tree()`, que copia los permisos con `shutil.copy2`;
  en Linux el lanzador instalado quedaba sin `+x` y `restart_command()` ya no
  podía usarlo (caía al respaldo `packagemaker.py`, que no existe en una
  instalación empaquetada). El mismo camino usa `self_update` con el zipball de
  GitHub (`api.github.com/.../zipball/<sha>`), que sí declara los modos
  POSIX.
- **Causa.** `safe_extract_zip()` escribía cada miembro con `target.open("wb")`
  y nunca aplicaba el modo que el ZIP declara en `external_attr`, mientras que
  `extract_iflapp()` sí lo hacía con `os.chmod(target, member.mode & 0o777)`
  para los contenedores TAR. Los dos caminos de instalación no coincidían.
- **Solución.** `_member_mode()` lee `(external_attr >> 16) & 0o777` y el archivo
  extraído recibe ese modo cuando el ZIP lo declara. Se recorta a `0o777` para
  no reproducir setuid/setgid ni el bit sticky de un archivo ajeno, y un ZIP
  creado en Windows (sin permisos POSIX) sigue quedando con el modo por defecto
  del sistema. Los ZIP siguen validándose enteros antes de escribir y se
  rechazan igual los enlaces simbólicos y el traversal.
- **Pruebas.** `tests/test_safe_zip.py` gana
  `test_preserves_executable_mode_of_posix_members`,
  `test_drops_special_bits_from_posix_members` y
  `test_windows_members_keep_the_default_mode`; los dos primeros fallan con el
  código anterior. Comprobado además con un ZIP real de `git archive`
  (`packagemaker.py` declaraba `0o755` y se extraía como `0o644`).
  Suite completa: 2888 pasan, 1 omitida, 90 subtests; `pyflakes` y `py_compile`
  limpios.
- **Cierre.** Publicado en `main` (ciclo 324); no requiere observación: el
  resultado es determinista y está cubierto por pruebas.

## 2026-12-21 — Los manifiestos de blindaje ya no se describen a sí mismos (R-3c7b9e42, ciclo 323)

Corrección **R-3c7b9e42** (auditoría de `lib/blindcubeEngine/hardening.py`, ciclo
323). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación: corrige los dos manifiestos que escribe el blindaje (`checksum` e
`integrity`).

- **Síntoma.** Aplicar `integrity` dos veces sobre la misma carpeta de paquete
  dejaba un manifiesto que se describía a sí mismo: la segunda pasada añadía una
  entrada `.iflapp.integrity` con el digest que el archivo tenía **antes** de
  reescribirse, así que esa entrada nunca coincidía con el archivo y la raíz
  Merkle cambiaba aunque no hubiera cambiado nada del paquete. `checksum`
  hacía lo mismo cuando su salida caía dentro del árbol. Además, al reutilizar
  la carpeta del paquete, `--harden checksum,integrity` producía un manifiesto
  de digests distinto entre dos builds idénticos: `checksum` se ejecutaba antes
  que `integrity`, así que la primera vez no veía `.iflapp.integrity` y la
  segunda sí.
- **Causa.** `embed_integrity_manifest()` y `write_checksum_manifest()`
  recorrían el árbol sin excluir el archivo que estaban escribiendo, y
  `apply_all()` daba a `checksum` e `integrity` la misma prioridad. Además
  `integrity` leía cada archivo entero con `read_bytes()`: en un paquete con un
  archivo grande reservaba su tamaño completo en memoria (el equipo del reporte
  de arranque tiene 1,9 GB) y, si no había memoria, `apply_all()` sólo anotaba
  «error: …» y el método quedaba sin aplicar.
- **Solución.** `_same_path()` (comparación con `os.path.samefile` y respaldo de
  ruta absoluta cuando el archivo aún no existe) excluye el manifiesto que se
  está escribiendo; el nombre `.iflapp.integrity` vive en la constante
  `INTEGRITY_FILE`. `integrity` hashea con `_sha256_file()` por bloques de 1 MiB
  y toma el tamaño de `stat()`, e informa el archivo ilegible en lugar de
  abortar. `apply_all()` ejecuta `integrity` antes que `checksum`, de modo que
  el manifiesto de digests cubre también el de integridad y dos pasadas sobre la
  misma carpeta dejan los mismos archivos.
- **Pruebas.** `tests/test_hardening.py` gana
  `test_integrity_manifest_is_idempotent_and_skips_itself`,
  `test_integrity_manifest_streams_the_files_it_hashes` (prohíbe
  `Path.read_bytes` y comprueba el digest),
  `test_checksum_manifest_inside_the_tree_skips_itself` y
  `test_digest_manifests_are_reproducible_across_runs`. Los cuatro fallan con el
  código anterior. Suite completa: 2885 pasan, 1 omitida, 90 subtests; `pyflakes` y `py_compile`
  limpios.
- **Cierre.** Publicado en `main` (commit `fa2a830`, ciclo 323); no requiere
  observación: el resultado es determinista y está cubierto por pruebas.

## 2026-12-20 — El texto que llega de GitHub y AIDE se pinta literal (R-5e7c2b94, ciclo 322)

Corrección **R-5e7c2b94** (auditoría de `lib/profile_page.py`,
`lib/github_profile_card.py` y `lib/aide_page.py`, ciclo 322). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación: corrige cómo se pinta el texto que viene de
la red.

- **Síntoma.** El nombre visible de GitHub, la biografía, el login, la
  descripción de un repositorio y el estado de AIDE se pintaban con el formato
  automático de `QLabel`. Un nombre como `The <b>Octocat</b>` salía en negrita
  (y no como texto), una descripción con `a < b & c` perdía todo lo que seguía
  al `<`, y un mensaje de error del proveedor con etiquetas HTML se
  interpretaba en vez de mostrarse. El nombre del repositorio se construye con
  una negrita propia, así que un `<` en el nombre rompía la fila entera.
- **Causa.** `QLabel` usa `Qt.TextFormat.AutoText` por defecto: cuando el texto
  «parece» HTML, Qt lo interpreta. Los datos vienen de la API de GitHub
  (`lib/github_identity.py`) y del proveedor de AIDE, no de la aplicación.
- **Solución.** `ProfilePage` fija `PlainText` en el nombre, el login, la
  biografía, las estadísticas y el estado de los repositorios; la fila de cada
  repositorio escapa el nombre y la descripción con `html.escape` y conserva su
  `<b>`. `GitHubProfileCard` fija `PlainText` en el nombre y el login. La página
  de AIDE fija `PlainText` en su estado, que puede mostrar el error del
  proveedor. Las respuestas del modelo siguen en `MarkdownText`: es una
  decisión de diseño, no un descuido.
- **Pruebas.** `tests/test_profile_page.py` gana
  `test_profile_page_renders_remote_text_literally`,
  `test_repository_rows_escape_the_remote_markup` y
  `test_repository_error_is_not_interpreted_as_html`;
  `tests/test_github_landing_ui.py` gana
  `test_github_profile_card_shows_the_name_literally` y
  `tests/test_aide_chat.py` gana `test_provider_error_is_not_interpreted_as_html`.
  Las cinco fallan con el código anterior (`AutoText` en vez de `PlainText` y la
  fila sin escapar). Suite completa: 2881 pasan, 1 omitida, 90 subtests;
  `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main` (commit `6ad9076`, ciclo 322); no requiere
  observación: el resultado es determinista y está cubierto por pruebas.

## 2026-12-20 — El saneador de reportes oculta las claves de acceso de AWS (R-9a4c2e71, ciclo 321)

Corrección **R-9a4c2e71** (auditoría de `lib/report_telemetry.py`, ciclo 321).
No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación: cierra un hueco del saneado de credenciales que viajan en los
reportes.

- **Síntoma.** Un reporte, una traza, el contexto de AIDE o la telemetría que
  incluyeran un identificador de clave de acceso de AWS (`AKIA…` o `ASIA…`, 20
  caracteres) lo publicaban intacto en el issue. El saneador ya ocultaba
  `aws_secret_access_key=…` por el nombre de la clave, pero no el identificador
  cuando aparecía solo en un log o en un archivo de configuración.
- **Causa.** `_BARE_TOKEN_RE` cubría los prefijos de GitHub, Slack, Google,
  GitLab, npm, Hugging Face, OpenAI, Anthropic y Stripe, pero no los de AWS.
  `sanitize()` devolvía intacto un `AKIA…` de 20 caracteres.
- **Solución.** Se añade `(?:AKIA|ASIA)[0-9A-Z]{16}` al patrón de tokens sin
  nombre de clave, con los mismos límites de palabra que el resto: `AKIA` suelto
  o dentro de otra palabra no se toca.
- **Pruebas.** `tests/test_report_extension.py::TelemetrySanitizeTest` incluye
  `AKIA…` y `ASIA…` sintéticos en `test_bare_provider_tokens_are_redacted` y
  conserva `AKIA` suelto en `test_token_like_words_are_preserved`;
  `tests/test_error_reporter.py::test_sanitize_redacts_bare_provider_tokens_and_jwts`
  comprueba el mismo camino en `errorReporter.sanitize()`. Las dos pruebas
  fallan con el patrón anterior. Las muestras se escriben como literales
  adyacentes para que el escáner de secretos de GitHub no las confunda con una
  credencial real.
- **Cierre.** Publicado en `main` (commit `1e673ff`, ciclo 321); no requiere
  observación: el resultado es determinista y está cubierto por pruebas.

## 2026-12-20 — El sandbox ya no fija la aplicación a un núcleo ajeno (R-3d9f2a64, issue #152, ciclo 320)

Corrección **R-3d9f2a64** (auditoría de `lib/blindcubeEngine/hardware_sandbox.py`,
ciclo 320). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación: corrige el control de CPU del sandbox.

- **Síntoma.** Cada `HardwareSandbox.run()` —lo llama
  `FlangCompiler.verify_in_sandbox()` después de cada build— fijaba la afinidad
  del **proceso de PackageMaker** al núcleo 0 y no la restauraba. Con el proceso
  limitado a la CPU 2, el comando salía como `taskset -c 0 …` y, al terminar, la
  afinidad del proceso era `[0]`: la GUI y el hilo de build quedaban en un solo
  núcleo. Si el cgroup no incluía la CPU 0, `taskset` fallaba y el sandbox
  informaba un fallo falso (`sandbox_incomplete`).
- **Causa.** `_cpu_prefix()` usaba la máscara literal `"0"` cuando no se pedían
  CPUs, y `run()` llamaba a `_pin_current_process()`, que hacía
  `os.sched_setaffinity(0, {0})` sobre el propio proceso.
- **Solución.** El núcleo por defecto sale de `os.sched_getaffinity(0)`; si el
  sistema no informa la afinidad, no se añade `taskset` en vez de adivinar. Se
  retira `_pin_current_process()`: el límite lo recibe el comando aislado, que
  ya se ejecuta bajo `taskset`.
- **Pruebas.** `tests/test_iflapp_dropper_sandbox.py::HardwareSandboxTests` gana
  `test_cpu_prefix_avoids_a_cpu_the_process_cannot_use` y
  `test_run_does_not_pin_the_caller_process`; ambos fallan con el código
  anterior. Verificado además con el proceso limitado a la CPU 2: el comando usa
  `taskset -c 2` y la afinidad sigue en `[2]` al terminar.
- **Cierre.** Publicado en `main` (commit `d62e3eb`, issue #152); no requiere
  observación: el resultado es determinista y está cubierto por pruebas.

## 2026-12-20 — El blindaje se aplica al artefacto de la aplicación, no a un auxiliar (R-2a9d5e71, issue #150, ciclo 319)

Corrección **R-2a9d5e71** (auditoría de `BuildThread.apply_hardening`, ciclo
319). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación: corrige a qué archivo se aplican los métodos de blindaje.

- **Síntoma.** Con `--harden all` (o el checkbox de blindaje de la GUI), un
  build `zipapp` registraba `[harden:anti-debug] OK — guardián inyectado` y
  `[harden:sign] OK`, pero el guardián quedaba dentro de `iflapp_format.py` (el
  lector que importa el updater), la ofuscación se saltaba con «el fuente ya
  está ofuscado» y el sello cubría `autorun`, no el artefacto compilado. El
  paquete contenía `autorun.sig` y ningún sello del `.pyz`.
- **Causa.** `apply_hardening()` elegía «el primer `.py`» y «el primer archivo
  sin sufijo» del árbol del paquete. En un paquete real esos son
  `iflapp_format.py` y `autorun` (o `LICENSE`), y el orden depende del sistema
  de archivos: el resultado del blindaje no era determinista.
- **Evidencia.** Build de plantilla `Acme.demo-uno.v1.0-26.12-16.04-Danenone`
  con `--compiler zipapp --harden all`: `iflapp_format.py` pasó de 34840 a
  35650 bytes (+810 del guardián) y el manifiesto incluía `autorun.sig`.
- **Solución.** El objetivo se elige por el nombre del guion principal
  (`self.scripts`/`metadata['app']`): `<app>.exe`, `<app>.pyz` o `<app>` para
  el binario y `<app>.py` para los métodos de fuente, en la raíz, `bin/` o
  `app/`. Si el paquete no trae ese archivo, el método se informa como
  «artefacto no aplicable» en vez de tocar un auxiliar. El guardián
  anti-debug y la ofuscación sólo actúan cuando el paquete incluye el fuente
  de la aplicación; aplicarlos al artefacto compilado exigiría cambiar el
  flujo de compilación y queda fuera de este arreglo.
- **Pruebas.** `tests/test_hardening.py::HardeningTargetSelectionTests` gana
  `test_helper_modules_are_not_hardened_as_the_app`,
  `test_main_script_is_the_source_hardening_target` y
  `test_signature_covers_the_compiled_artifact`; los dos primeros escenarios
  del defecto fallan con el código anterior. Verificado además con un build
  real: `iflapp_format.py` conserva sus 34840 bytes, no hay `autorun.sig` y el
  sello es `demo-uno.pyz.sig`; el dropper `.run` sigue ejecutando la app.
  Suite completa y `pyflakes` limpios.
- **Cierre.** Publicado en `main` (commit `f20d426`, issue #150); no requiere
  observación: el resultado es determinista y está cubierto por pruebas.

## 2026-12-20 — La ayuda de `--harden` ya no promete blindaje por defecto (R-6c4b8d92, issue #151, ciclo 319)

Corrección **R-6c4b8d92** (auditoría de la ayuda del CLI, ciclo 319). No cambia
el motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()` ni el
método de compilación.

- **Síntoma.** `python packagemaker.py compile --help` mostraba «Métodos de
  blindaje separados por comas: … (por defecto: todos)», pero `--harden` nace
  en `None`: un build sin esa opción no aplica ningún método. Un usuario que
  leyera la ayuda creía que el paquete salía blindado.
- **Causa.** El texto de `cli.help_harden` prometía un valor por defecto que el
  parser no tiene. Además, `tools/generate_lang_files.py` dejaba la capa
  existente por encima de `HELP_ENGLISH`, así que el texto antiguo quedaba
  congelado en los doce idiomas y corregir la ayuda no se propagaba.
- **Solución.** El texto indica que sin la opción no se aplica ningún método y
  que `all` los activa. El generador vuelve a aplicar `HELP_ENGLISH` antes de
  las traducciones curadas, de modo que un cambio de ayuda llega a todos los
  catálogos.
- **Pruebas.** `tests/test_cli_help_i18n.py` gana
  `test_harden_help_matches_the_disabled_default`, que comprueba el valor por
  defecto real (`None`) y que la ayuda no promete «default: all». Los catorce
  catálogos quedan con el texto nuevo.
- **Cierre.** Publicado en `main` (commit `df51711`, issue #151); no requiere
  observación: es un texto determinista cubierto por pruebas.

## 2026-12-20 — El ofuscador de cadenas respeta los patrones `match` y `Literal` (R-4b7e2d91, issue #149, ciclo 318)

Corrección **R-4b7e2d91** (auditoría del blindaje, ciclo 318). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación.

- **Síntoma.** Con el blindaje `obfuscate` activo, un guion con un patrón
  mapping (`case {"kind": "deploy", "environment": env}:`) dejaba de compilar:
  `SyntaxError: invalid syntax`. Además, en `Literal["production", "staging"]`
  los valores se sustituían por llamadas a `b64decode`, aunque la anotación
  declara literales (PEP 586).
- **Causa.** `_string_literal_spans()` omitía el literal sólo cuando su **padre
  directo** era un `Subscript`. `Literal["a"]` cuelga del `Subscript` y se
  salvaba; `Literal["a", "b"]` cuelga de una `Tuple` y se ofuscaba. Las claves
  de un patrón mapping no se miraban, y la gramática de `match` sólo admite
  literales ahí, así que el módulo quedaba roto.
- **Solución.** `_needs_literal()` sube por los padres del literal y lo omite si
  es clave de un `ast.MatchMapping` o si cuelga del `slice` de un
  `Literal`/`Annotated`.
- **Pruebas.** `tests/test_hardening.py` gana
  `test_obfuscate_keeps_match_mapping_patterns_valid` (ejecuta el guion antes y
  después y compara la salida) y
  `test_obfuscate_skips_literal_annotation_with_several_values`; ambos fallan
  con el código anterior. Suite completa y `pyflakes` limpios.
- **Cierre.** Publicado en `main` (commit `f86117f`, issue #149); no requiere
  observación: el resultado es determinista y está cubierto por pruebas.

## 2026-12-20 — El guardián anti-debug respeta el docstring, `__future__` y la codificación (R-9f4a2c71, issue #148, ciclo 317)

Corrección **R-9f4a2c71** (auditoría del blindaje, ciclo 317). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación.

- **Síntoma.** Con el blindaje `anti-debug` activo, un proyecto cuyo guion
  empieza por `from __future__ import annotations` dejaba de compilar
  (`SyntaxError: from __future__ imports must occur at the beginning of the
  file`). Una fuente con cookie PEP 263 (`# -*- coding: cp1252 -*-`) perdía la
  declaración de las dos primeras líneas y Python ya no podía decodificarla.
- **Causa.** `inject_anti_debug()` escribía `ANTI_DEBUG_GUARD + "\n" + text`:
  anteponía código de nivel superior al docstring, a los imports de
  `__future__` y a la cookie de codificación.
- **Solución.** El guardián se inserta después del bloque de comentarios
  inicial, del docstring del módulo y de los imports de `from __future__`, de
  modo que la cookie sigue en las dos primeras líneas y los futuros siguen
  siendo las primeras sentencias. El guardián usa sólo ASCII y el guion se
  codifica antes de escribirlo, así que una fuente con `# -*- coding: ascii -*-`
  tampoco se corrompe. Si la fuente no se puede analizar, el método informa
  `fuente no analizable` en vez de escribir un archivo roto.
- **Pruebas.** `tests/test_hardening.py` gana
  `test_anti_debug_keeps_future_imports_at_the_top`,
  `test_anti_debug_keeps_the_coding_cookie_in_the_first_two_lines` y
  `test_anti_debug_works_with_an_ascii_declared_source`; los tres ejecutan el
  guion resultante y fallan con el código anterior. Suite completa y `pyflakes`
  limpios.
- **Cierre.** Publicado en `main` (commit `eb84d45`); no requiere observación:
  el resultado es determinista y está cubierto por pruebas.

## 2026-12-20 — `copy_tree` vuelve a reintentar los bloqueos al copiar (R-6f2b8d94, issue #146, ciclo 316)

Corrección **R-6f2b8d94** (auditoría de `lib/file_ops.py`, ciclo 316). No cambia
el motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley
de nombres ni el método de compilación.

- **Síntoma.** Una copia de árbol con un archivo bloqueado por otro proceso
  (antivirus, indexador o el compilador) se rendía en el primer intento aunque
  `copy_tree()` promete ocho. `BuildThread` sólo registraba un `[WARN]` y
  continuaba, así que el `.iflapp` salía sin esa carpeta; el actualizador
  tampoco podía aplicar la plantilla.
- **Causa.** `shutil.copytree()` no propaga el `OSError`: lo guarda como texto
  (`errors.append((src, dst, str(why)))`) dentro de `shutil.Error`. `_copytree()`
  comprobaba `is_file_lock_error(why)` sobre ese texto, que nunca es un
  `OSError`; `_retry` recibía un error sin `errno`/`winerror` y no reintentaba.
  El test anterior no lo detectaba porque fabricaba el `shutil.Error` con el
  `OSError` original en lugar de su texto.
- **Solución.** `_copytree()` pasa `copy_function=_copy_preserving_lock`, que
  envuelve el bloqueo en `_LockedCopy`; `_copytree()` lo desenvuelve y relanza
  el `OSError` original para que `_retry` lo reconozca. Los errores que no son
  bloqueos se siguen agrupando como antes.
- **Pruebas.** `tests/test_engine_isolation.py::test_copy_tree_retries_a_lock_that_copytree_would_stringify`
  falla con el código anterior y pasa con el arreglo. Suite completa: 2865
  pasan, 1 omitida, 90 subtests; `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main`; no requiere observación: el resultado es
  determinista y está cubierto por pruebas.

## 2026-12-20 — El `.iflapp` recupera la cabecera de cola dañada (R-8e4a1c73, issue #147, ciclo 316)

Corrección **R-8e4a1c73** (auditoría del contenedor `.iflapp`, ciclo 316). No
cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación: el trailer ya se escribía; sólo no se sabía encontrar.

- **Síntoma.** Un paquete con la cabecera delantera dañada no se podía
  inspeccionar aunque su cabecera redundante del final estuviera intacta:
  `read_iflapp_header()` respondía «El archivo no es un contenedor .iflapp v2».
- **Causa.** El trailer es `MAGIC + longitud + cabecera + firma`. Con
  `HEADER_ALIGN = 4096` el magic queda a más de 4 KiB del final, pero
  `_read_trailer()` sólo buscaba en los últimos 256 bytes, así que la
  recuperación nunca encontraba el bloque.
- **Solución.** `_read_trailer()` busca el magic hacia atrás por bloques de
  64 KiB y acepta una coincidencia sólo si
  `magic + 4 + cabecera + 64 == tamaño del archivo`. Así también ignora un
  `IFLAPPTR` que aparezca dentro del manifiesto.
- **Pruebas.** `tests/test_iflapp_format.py::RedundantTrailerTests` añade dos
  casos (recuperación y magic falso en el manifiesto); ambos fallan con el
  código anterior. Suite completa: 2865 pasan, 1 omitida, 90 subtests;
  `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main`; no requiere observación: el resultado es
  determinista y está cubierto por pruebas.

## 2026-12-20 — La cola de reportes ya no se vacía antes de enviar (R-5a8d3f72, issue #144, ciclo 315)

Corrección **R-5a8d3f72** (auditoría de la cola de reportes, ciclo 315). No
cambia el motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`,
la ley de nombres ni el método de compilación.

- **Síntoma.** Un reporte pendiente podía desaparecer sin publicarse. El
  reintento del arranque corre en un hilo daemon: si el usuario cierra la
  ventana (o el proceso muere) mientras se envía el primero de la cola, los
  demás se perdían aunque nunca llegaron a enviarse.
- **Causa.** `report_queue.drain()` llamaba primero a `take_all()`, que vaciaba
  `data/report_queue.json`, y sólo después enviaba. Los fallos se reescribían al
  final, así que una muerte a mitad dejaba el archivo vacío. Reproducido con un
  `sender` que lanza `SystemExit`: la cola quedaba en cero con los dos reportes
  sin publicar.
- **Solución.** Cada entrada se retira de la cola **después** de su envío
  (`_remove_entry()`), así que lo no enviado sigue en disco y lo que llega
  durante el envío se conserva. Un `_DRAIN_LOCK` no bloqueante impide que dos
  hilos (arranque y página de Reportes) publiquen el mismo issue; el segundo
  devuelve `{sent: 0, failed: 0}`. Una entrada cuya huella ya está en
  `report_sent.json` se retira sin reenviarse. `take_all()` desaparece: era el
  único uso y su semántica era la causa del fallo.
- **Pruebas.** `tests/test_report_flush.py`:
  `test_crash_during_drain_keeps_the_pending_reports`,
  `test_drain_only_removes_the_entry_it_sent` y
  `test_drain_skips_an_entry_already_marked_as_sent`. Los tres fallan con el
  código anterior; el de concurrencia ya existente sigue pasando. Suite
  completa: 2862 pasan, 1 omitida, 90 subtests; `pyflakes` y `py_compile`
  limpios.
- **Cierre.** Publicado en `main`; no requiere observación: el resultado es
  determinista y está cubierto por pruebas.

## 2026-12-20 — MoonFix detecta el sufijo AlphaCube en la versión (R-8c1d4f63, issue #145, ciclo 315)

Corrección **R-8c1d4f63** (auditoría del diagnóstico de proyectos, ciclo 315).
No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación.

- **Síntoma.** Un proyecto con `<version>1.0.0-AlphaCube</version>` pasaba el
  diagnóstico como sano: MoonFix no abría el asistente y la versión se quedaba
  con el sufijo de plataforma, que pertenece al nombre y no a la versión. Con
  `-Danenone`, `-Knosthalij` o `-Windows` sí se detectaba.
- **Causa.** `_PROHIBITED_VERSION_MARKERS` listaba `danenone`, `knosthalij`,
  `keystone`, `windows`, `linux`, `darwin` y `macos`, pero no `alphacube`.
- **Solución.** La lista toma las plataformas de
  `ProjectNameFormatter.ALLOWED_PLATFORMS` (la autoridad de la ley de nombres),
  así que una plataforma nueva no se queda sin detectar.
- **Pruebas.** `tests/test_project_diagnostics.py::StructuralIssueTests::test_alphacube_suffix_is_a_dirty_version`.
  Falla con el código anterior: `check_project_issues()` devolvía una lista
  vacía para el proyecto. Suite completa: 2862 pasan, 1 omitida, 90 subtests;
  `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main`; no requiere observación: el resultado es
  determinista y está cubierto por pruebas.

## 2026-12-20 — Dos esperas que podían quedarse mudas (R-3e5a7c81, R-5d9b2f64, ciclo 314)

Correcciones **R-3e5a7c81** y **R-5d9b2f64** (auditoría de robustez, ciclo 314).
No cambian el motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`,
la ley de nombres ni el método de compilación.

- **Síntoma 1 (R-3e5a7c81, issue #88).** AIDE podía quedarse en «Pensando…»
  para siempre. El equipo del reporte tiene 1.9 GB de RAM y `Thread.start()`
  puede fallar con `RuntimeError: can't start new thread`; la excepción salía
  del slot de la GUI, `AidePage._busy` seguía en `True` y el botón mostraba
  «Cancelar» sin que hubiera ninguna consulta. En el mismo camino,
  `_ask_copilot()` no cerraba el cliente si `client.start()` agotaba su tiempo
  límite: el proceso del SDK podía quedar vivo tras el error.
- **Causa 1.** `ask_async()` lanzaba el hilo sin protección y sólo el cuerpo del
  trabajador tenía `try/except`. `models_async()` tenía el mismo hueco (sin
  catálogo, pero sin aviso). En `_ask_copilot()` el `try/finally` empezaba
  después del arranque del cliente.
- **Solución 1.** Si el sistema no puede crear el hilo, `ask_async()` entrega un
  `Answer` de error por `on_done` en vez de propagar la excepción; `models_async()`
  se queda sin catálogo sin romper la página; y el `try/finally` de
  `_ask_copilot()` envuelve también `client.start()` para cerrar el cliente
  siempre. `threading` pasa a importarse una sola vez en el módulo.
- **Síntoma 2 (R-5d9b2f64).** `--ide-scan` sobre una carpeta sin permiso de
  lectura devolvía código 0 y describía un «proyecto» vacío con
  `[WARN] Faltan: details.xml, config/settings.json`, como si la carpeta
  existiera y estuviera incompleta. En la GUI, el IDE cargaba ese proyecto
  fantasma. Reproducido con una carpeta `chmod 000`.
- **Causa 2.** `scan_project()` comprobaba `is_dir()` pero nunca abría el
  directorio; `read_details()` y `find_scripts()` toleran los `OSError` de sus
  rutas hijas (correcto para `details.xml` o `config/` bloqueados), así que el
  fallo de la raíz se perdía.
- **Solución 2.** `scan_project()` abre la raíz con `os.scandir()` antes de
  leerla y convierte el `OSError` en `FileNotFoundError` con el motivo. El CLI
  (`--ide-scan`, `--ide-scan-json`, `--ide-compile`) y el diálogo del IDE ya
  capturaban esa excepción y ahora muestran el error real; los subdirectorios
  ilegibles siguen siendo tolerantes.
- **Pruebas.** `tests/test_aide_backend.py`:
  `AskAsyncThreadStartFailureTest` (2 casos) y la comprobación de que el cliente
  se cierra cuando falla el arranque. `tests/test_iflapp_ide.py`:
  `test_scan_rejects_unreadable_project_folder`. Los tres casos nuevos fallan
  con el código anterior (el de AIDE con el `RuntimeError` propagado y el
  cliente sin cerrar; el del IDE con «FileNotFoundError not raised»). Suite
  completa: 2858 pasan, 1 omitida, 90 subtests; `pyflakes` y `py_compile`
  limpios.
- **Cierre.** Publicado en `main`; el issue #88 queda abierto para el cambio de
  actualizaciones del motor, que sigue pendiente de Q-046. Estas correcciones no
  requieren observación: son deterministas y están cubiertas por pruebas.

## 2026-12-20 — Los metadatos con marcadores ya no se reinterpretan (R-7a4d2c96, ciclo 313)

Corrección **R-7a4d2c96** (auditoría de la creación de proyectos, ciclo 313). No
cambia el motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`,
la ley de nombres ni el método de compilación.

- **Síntoma.** Un proyecto creado con un nombre, una descripción o un autor que
  contiene un marcador de plantilla (`__AUTHOR__`, `__VERSION__`, `__FOLDER__`…)
  se guardaba con el valor de esa variable en su lugar. Reproducido con el CLI
  real: `create --name "Demo __AUTHOR__" --author Tester …` generaba
  `details.xml` con `<name>Demo Tester</name>` y el README con
  `# Demo Tester`; el usuario veía en el gestor un nombre que no escribió y el
  `correlationid` se calculaba sobre el nombre original, así que los metadatos
  dejaban de describir el proyecto.
- **Causa.** `_safe_substitute()` recorría el diccionario de variables y hacía
  `str.replace` de cada `__CLAVE__`. Los valores se sustituían en cadena: al
  insertar el nombre «Demo __AUTHOR__» quedaba en el texto y la pasada
  siguiente lo reemplazaba por el autor. El mismo camino afecta a
  `description`, `author`, `publisher` y a cualquier campo que llegue a una
  plantilla (README, `version.res`, docs y los marcadores `.container`).
- **Solución.** La sustitución es de una sola pasada con `re.sub` y una función
  de reemplazo: cada marcador se resuelve contra las variables originales y el
  texto insertado no se vuelve a analizar. Los marcadores desconocidos se
  conservan tal cual.
- **Pruebas.** `tests/test_template_placeholder_substitution.py` (6 casos:
  valor insertado que no se reanaliza, marcador desconocido conservado,
  marcador repetido, nombre con `__AUTHOR__` en `details.xml` y README,
  descripción con `__VERSION__` y marcadores `.container` reales). Los dos casos
  de metadatos fallan con el código anterior. Suite completa: 2855 pasan, 1
  omitida, 90 subtests; `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main` (commit `22edebb`); issue #143 cerrado con la
  verificación. No requiere observación: el resultado es determinista y está
  cubierto por pruebas.

## 2026-12-20 — El historial de AIDE sigue a la cuenta activa (R-4b8c1e72, ciclo 312)

Corrección **R-4b8c1e72** (auditoría de AIDE, ciclo 312). No cambia el motor, el
formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni
el método de compilación.

- **Síntoma.** La conversación de AIDE se guarda por cuenta en
  `data/aide_history.json`, pero al cerrar sesión o entrar con otra cuenta la
  página seguía mostrando la conversación anterior y el siguiente turno la
  escribía bajo la clave del usuario nuevo. Reproducido con la página real en
  offscreen: con la sesión de `alice`, la transcripción mostraba «pregunta de
  alice / respuesta de alice»; tras cambiar la sesión a `bob`, la página seguía
  mostrando esos dos mensajes y, al añadir un turno, `load_history("bob")`
  devolvía `[('pregunta de alice', 'respuesta de alice'), ('nueva', 'nueva')]`.
  Un usuario veía la conversación de otro y la heredaba al escribir.
- **Causa.** `AidePage._restore_history()` sólo se ejecutaba en el constructor
  (la página se construye bajo demanda y no se reconstruye), y
  `save_history()`/`clear_history()` resolvían la clave con `user_key()` en el
  momento de guardar. Nada comparaba la cuenta con la que se cargó el historial
  con la activa, y `_refresh_github_card()` (la ruta que corre al entrar y salir)
  sólo refrescaba la página Perfil y la tarjeta de Configuración.
- **Solución.** `AidePage` recuerda la cuenta con la que cargó el historial
  (`_history_user`) y `sync_identity()` recarga la conversación cuando cambia,
  sin tocar nada si hay una consulta en vuelo. Se llama al mostrar la página
  (`showEvent`), antes de enviar (`_on_send`) y desde
  `PackageTodoGUI._refresh_github_card()`. `_on_answer()` sólo persiste si la
  cuenta no cambió a mitad de la consulta, y «Nueva conversación» borra la
  cuenta que está en pantalla, no la que tenga la sesión en ese instante.
- **Pruebas.** `tests/test_aide_history_identity.py` (6 casos: recarga al
  cambiar de cuenta, `showEvent`, turnos de la cuenta anterior que no acaban en
  la nueva, espera mientras hay una consulta en vuelo, «Nueva conversación» y la
  ruta de entrada/salida de sesión). Los seis fallan con el código anterior.
  Suite completa: 2849 pasan, 1 omitida, 90 subtests; `pyflakes` y `py_compile`
  limpios.
- **Cierre.** Publicado en `main`; el issue de la auditoría se cierra con la
  verificación. No requiere observación: el resultado es determinista y está
  cubierto por pruebas.

## 2026-12-20 — MoonFix repara un `details.xml` ilegible usando el nombre canónico (R-2f8c6d14, ciclo 311)

Corrección **R-2f8c6d14** (auditoría de MoonFix, ciclo 311). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación.

- **Síntoma.** `moonfix --project <carpeta canónica>` abortaba con «No se pudo
  deducir la identidad de …: falta details.xml y la carpeta no sigue la ley de
  nombres» cuando `details.xml` existía pero estaba truncado, que es justo el
  caso que la reparación debe resolver. En la GUI, el mismo archivo ilegible
  hacía que MoonFix reescribiera `details.xml` con `publisher` «influent»,
  `app` igual al nombre completo de la carpeta (`Acme.demo.v1.0-…`) y la
  plataforma `Knosthalij` (Windows) aunque la carpeta fuese `-Danenone` o
  `-AlphaCube`. Reproducido con la carpeta
  `Acme.demo.v1.0-26.12-16.00-AlphaCube` y `details.xml` =
  `<app><publisher>Acme</publisher><app>demo` (XML sin cerrar): el CLI salía
  con código 1 y la GUI reparaba con la identidad equivocada.
- **Causa.** El CLI sólo consultaba `ProjectNameFormatter.parse_project_folder()`
  cuando `path_exists(details_path)` era falso. Con el archivo presente, el
  `ParseError` se avisaba pero la identidad quedaba vacía. El asistente de la
  GUI (`_ejecutarMoonFix`) no consultaba el nombre de la carpeta en ningún
  caso: usaba los valores por defecto del diccionario (`"influent"`, el nombre
  de carpeta como `app`, `"Knosthalij"` como plataforma) y
  `normalize_platform("")` devuelve `Knosthalij`, así que un proyecto Linux sin
  `<platform>` también se reparaba como Windows.
- **Solución.** `lib/cliHandler.py` calcula la identidad de la carpeta una sola
  vez y la usa cuando `details.xml` falta **o no se puede leer**; con un archivo
  legible, éste manda y la carpeta sólo completa lo que falte (`publisher`,
  `app` y, si no hay `<platform>`, la plataforma del sufijo). El nombre visible
  deja de ser el nombre completo de la carpeta cuando el archivo no lo declara.
  `packagemaker.py::_ejecutarMoonFix` aplica la misma resolución y, sin
  plataforma declarada, usa la del sistema (`canonical_platform()`) en lugar de
  asumir Windows.
- **Pruebas.** `tests/test_moonfix_corrupt_details.py` (6 casos: archivo
  truncado en carpeta canónica, XML válido sin identidad, carpeta no canónica
  con y sin argumentos, valores del autor conservados y etiquetas antiguas
  `<with>` respetadas) y `tests/test_gui_moonfix_corrupt_details.py` (el
  asistente repara con la identidad de la carpeta). Los tres casos nuevos de
  identidad fallan con el código anterior; el de la GUI fallaba con
  `ParseError` porque `details.xml` no se reconstruía. Suite completa: 2843
  pasan, 1 omitida, 90 subtests; `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main`; el issue de la auditoría se cierra con la
  verificación. No requiere observación: el resultado es determinista y está
  cubierto por pruebas.

## 2026-12-19 — El actualizador ya no espera sin fin a una descarga que no responde (R-3f9a1c72, ciclo 310)

Corrección **R-3f9a1c72** (auditoría del actualizador, issue #140). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación.

- **Síntoma.** «Actualizar ahora» podía quedarse en «Conectando con el
  servidor...» para siempre: el hilo de descarga no terminaba, no se mostraba
  ningún error y la ventana no daba forma de reintentar. Reproducido con un
  servidor local que acepta la conexión y no envía nada: el worker seguía
  esperando pasados 3 s y lo habría hecho indefinidamente.
- **Causa.** `InstallerWorker.run()` descargaba el paquete con
  `requests.get(url, stream=True)` sin `timeout`. `requests` no aplica ninguno
  por defecto, así que la espera de cabeceras y la de cada trozo quedaban
  abiertas. La ruta alternativa (`urllib`) ya tenía `timeout=60`, así que el
  fallo sólo aparecía con `requests` instalado, que es lo habitual. En esa
  misma ruta, una respuesta HTTP de error (404/500) se guardaba como si fuera el
  paquete y el usuario acababa viendo un `BadZipFile`; y en el respaldo
  `urllib`, cancelar la descarga salía del bucle y descomprimía el fichero a
  medias.
- **Solución.** `_download()` centraliza la descarga con
  `timeout=(DOWNLOAD_CONNECT_TIMEOUT, DOWNLOAD_READ_TIMEOUT)` (15 s de conexión
  y 60 s entre trozos), llama a `raise_for_status()` y cierra la respuesta en un
  `finally`. Cancelar devuelve `False` sin descomprimir en las dos rutas y borra
  el fichero parcial. Un fallo de red se traduce (`updater.error_timeout` /
  `updater.error_download`, en los 14 catálogos) con el detalle técnico, en
  lugar del mensaje crudo de `requests`. `EXEInstallerWorker` gana el mismo
  tope en su respaldo (usaba `urlretrieve`, que no acepta `timeout`) y el mismo
  mensaje. La carpeta temporal de extracción se borra con
  `lib.file_ops.remove_tree`, que reintenta si Windows la tiene bloqueada.
- **Pruebas.** `tests/test_updater_download_guard.py` (7 casos: servidor mudo
  acotado por el tope, la llamada lleva `timeout` y cierra la respuesta, un 404
  no se descomprime, cancelar no deja extracción parcial en ninguna de las dos
  rutas, una carpeta de extracción bloqueada no aborta la actualización y los 14
  catálogos traducen los dos avisos). Cuatro de ellos fallan con el código
  anterior. Suite completa: 2836 pasan, 1 omitida, 90 subtests; `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main`; el issue #140 se cierra con la verificación.

## 2026-12-19 — AIDE: la espera al enviar ya no puede quedar sin fin (R-6b4d2f18, ciclo 309)

Corrección **R-6b4d2f18** (auditoría del envío de AIDE a partir del issue #88,
reportado por JesusQuijada34). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación.

- **Síntoma.** AIDE podía quedarse «pensando» indefinidamente al enviar, incluso
  con un «hola», aunque `ask()` recibe `timeout=120`. Reproducido con un SDK
  falso cuyo `list_models()` tarda 3 s: con `timeout=0.2` el envío seguía
  esperando los 3 s completos y sólo entonces respondía.
- **Causa.** Sólo `send_and_wait()` estaba dentro de `asyncio.wait_for`. En la
  misma ruta quedaban sin límite `client.start()`, `_available_models()`
  (el catálogo) y `client.create_session()`. Si cualquiera de esas llamadas no
  respondía —red que se corta a mitad del handshake, servicio de catálogo
  colgado— el hilo `pm-aide` no terminaba y la interfaz mantenía el botón en
  «Cancelar» y el aviso «pensando» para siempre. El catálogo se consulta al
  enviar, así que el bloqueo aparecía justo en el primer mensaje.
- **Solución.** `_send_with_copilot()` acota el catálogo con el mismo `timeout`
  del envío y, si no responde, continúa con el modelo pedido (el catálogo es
  opcional) en lugar de fallar; `create_session()` también se acota. El
  arranque del cliente (`start()`) se acota igual en el envío y en la consulta
  del catálogo. `_stop_client()` cierra el cliente con un tope de 5 s y sin
  tapar el resultado: un `stop()` colgado ya no convierte una respuesta válida
  en error. `classify_error()` reconoce `TimeoutError` como `connection`, así
  que el usuario ve el aviso de red traducido (`aide.error_connection`) y no
  la palabra «TimeoutError».
- **Pruebas.** `tests/test_aide_backend.py::SendPathTimeoutTest` (4 casos: un
  catálogo colgado no bloquea el envío; un `start()` colgado y un
  `create_session()` colgado responden en menos de 1 s con
  `aide.error_connection`; `TimeoutError` se clasifica como conexión). Con el
  código anterior los tres primeros tardaban 2 s y el de catálogo además
  devolvía éxito tarde; el cuarto daba `unknown`. Suite completa: 2829 pasan,
  1 omitida, 90 subtests; `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main`; el issue #88 sigue abierto por la
  confirmación del equipo del reporte, pero esta causa de espera indefinida ya
  no puede reproducirse.

## 2026-12-19 — El build conserva su .iflapp cuando la salida está dentro del proyecto (R-2d7e4c19, ciclo 308)

Corrección **R-2d7e4c19** (auditoría del empaquetado a partir del issue #133,
reportado por JesusQuijada34). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación: sólo evita que la limpieza borre la carpeta de salida y que esa
carpeta se copie dentro del paquete.

- **Síntoma.** Compilar con la carpeta de salida dentro del proyecto tenía dos
  consecuencias. Con un nombre que la limpieza considera artefacto
  (`<proyecto>/dist`, `<proyecto>/build` o `<proyecto>/dist/releases`) el build
  terminaba con «éxito» y devolvía la ruta del `.iflapp`, pero el archivo ya no
  existía: `run()` borraba la carpeta de salida completa. Con cualquier otro
  nombre (`<proyecto>/releases`) el paquete se copiaba a sí mismo: el `.iflapp`
  de un proyecto de plantilla llevaba **825 archivos** en lugar de ~20, con
  `releases/<proyecto>/releases/<proyecto>/…` y, en un segundo build, el
  `.iflapp` anterior. Reproducido con el backend `zipapp`: `result.exists()` era
  `False` con `dist/`, y el manifiesto del `.iflapp` con `releases/` mostraba
  la recursión.
- **Causa.** `dist` y `build` son los nombres que usa el compilador para sus
  artefactos y la limpieza los borra cuando no existían antes del build. Si el
  usuario elige esa misma carpeta con `--output`, el `.iflapp` recién creado
  queda dentro del árbol que se borra. Además, `_copy_package_files()` recorre
  la raíz del proyecto y copiaba la carpeta de salida, que contiene la carpeta
  del paquete que se está llenando.
- **Solución.** `_contains_output_path()` reconoce la carpeta de salida (y sus
  carpetas contenedoras) y `_cleanup_build_artifacts()` la salta; `_remove_artifact()`
  también se niega a borrarla, como defensa para los patrones `*.spec` y de
  Nuitka. `_copy_package_files()` omite la entrada que coincide con la carpeta
  de salida, tanto en la raíz como en cualquier nivel. La limpieza sigue
  retirando los artefactos reales cuando la salida está fuera del proyecto.
- **Pruebas.** `tests/test_build_output_inside_project.py` (5 casos: salida en
  `dist/`, en `build/` y en `dist/releases/`; el build devuelve un `.iflapp`
  existente y conserva el proyecto; la salida en `releases/` y en
  `artifacts/releases/` no se copia dentro del paquete; un segundo build no
  arrastra el `.iflapp` anterior y el paquete vuelve a tener 18 archivos en vez
  de 825). Con el código anterior el `.iflapp` y la carpeta de salida
  desaparecían, y el paquete con `releases/` tenía cientos de archivos.
  Suite completa: 2825 pasan, 1 omitida, 90 subtests; `pyflakes` y `py_compile`
  limpios.
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas). El issue #133 sigue abierto por la
  reescritura de formatos (Q-047) y por la evidencia del `ACCESO DENEGADO` en
  el equipo del reporte.

## 2026-12-19 — La carpeta de salida del build ya no puede ser la del proyecto (R-1c7e4a92, ciclo 307)

Corrección **R-1c7e4a92** (auditoría del empaquetado a partir del issue #133).
No cambia el motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`,
la ley de nombres ni el método de compilación: sólo rechaza una carpeta de
salida que destruía el proyecto.

- **Síntoma.** Compilar con la carpeta de salida igual a la carpeta que contiene
  el proyecto (`--output .` desde el padre, o `--output <padre>` en
  `scripts/build_headless.py`) vaciaba el proyecto: desaparecían `app/`,
  `assets/`, `config/`, `docs/`, `lib/` y `source/`, y en el peor caso la
  carpeta entera. En Windows el borrado de archivos en uso se veía como
  `WIN32: ACCESO DENEGADO` y el «paquete» resultante era el propio proyecto,
  con `dist/` y `.pyc` dentro, tal como describe el issue #133.
- **Causa.** `format_package_folder()` y `format_project_folder()` producen el
  mismo nombre canónico. Para un proyecto `…-Knosthalij` compilado en Windows,
  `output_path / package_name` es exactamente `repo_path` cuando la salida es la
  carpeta padre, y `create_package()` no lo comprobaba: `_copy_package_files()`
  borraba cada subcarpeta (`remove_tree(dest)`) antes de copiarla sobre sí
  misma, el fallo por binarios ausentes ejecutaba `remove_tree(package_path)`
  sobre el proyecto y `_cleanup_package_folder()` lo borraba al crear el
  `.iflapp`.
- **Solución.** `create_package()` rechaza el build con un mensaje claro cuando
  la salida es el proyecto o cuando la carpeta del paquete coincide con él;
  `_cleanup_package_folder()` se niega a borrar el proyecto aunque se la llame
  directamente. El nombre del paquete se calcula una sola vez
  (`_package_folder_name`) y lo comparten `create_package()` y `run()`, y el
  sufijo de plataforma (`_platform_suffix`) deja de estar duplicado. La clave
  `build_log.err_output_is_project` queda traducida en los 14 catálogos.
- **Pruebas.** `tests/test_build_output_is_not_the_project.py` (5 casos): el
  rechazo conserva el proyecto y sus subcarpetas, la limpieza no borra el
  proyecto, la carpeta temporal del paquete se sigue borrando y un build normal
  sigue generando el paquete fuera del proyecto. Los dos casos destructivos
  fallan con el código anterior (el proyecto desaparece). Reproducción:
  proyecto canónico `-Knosthalij` y `output_path` = carpeta padre → antes el
  proyecto se borraba y el build devolvía un error de binarios ausentes.
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas). El issue #133 sigue abierto por la
  reescritura de formatos (Q-047) y por la evidencia del `ACCESO DENEGADO` en
  el equipo del reporte.

## 2026-12-19 — La verificación previa del build ya no ejecuta el updater (R-8f3a6d21, ciclo 306)

Corrección **R-8f3a6d21** (auditoría interna de las pruebas previas del build,
a partir del issue #133). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación: sólo qué guiones se lanzan antes de compilar.

- **Síntoma.** Cada build de la GUI se quedaba unos 20 s parado en «pruebas
  previas» sin motivo aparente. `run_preflight()` ejecutaba `updater.py`, que
  no es una aplicación: la plantilla abre su ventana y entra en el bucle de
  eventos, así que el arranque offscreen sólo terminaba al vencer el tope de
  20 s. En un proyecto cuya copia del updater sea la de PackageMaker
  (`from lib import leviathan_bridge`, `lib.coreUpdater`) el mismo paso fallaba
  con `ModuleNotFoundError` y detenía el build, porque esa copia sólo funciona
  dentro de su instalación.
- **Causa.** `discover_scripts()` devuelve todos los `.py` de la raíz y de
  `source/`, y `check_offscreen()` los ejecutaba todos. `updater.py` e
  `iflapp_format.py` son auxiliares reservados del proyecto
  (`lib/package_scripts.INFRA_SCRIPTS`): se empaquetan como fuente, pero no se
  compilan ni se lanzan como aplicaciones (issue #133, R-7b2e4c95). El
  preflight era el único punto que aún los trataba como apps.
- **Solución.** `executable_scripts()` filtra los auxiliares reservados y
  `check_offscreen()` lo aplica antes de lanzar nada. La comprobación de
  sintaxis sigue cubriendo todos los guiones, incluidos los auxiliares, así que
  un `updater.py` roto se detecta igual. `updater.py` es un nombre reservado por
  la estructura del paquete, así que ningún punto de entrada legítimo se queda
  sin ejecutar.
- **Pruebas.** `tests/test_build_preflight.py` gana tres casos: los auxiliares
  no se ejecutan, un updater que abre una ventana no hace esperar al preflight
  y un fallo real del punto de entrada se sigue detectando. Los dos primeros
  fallan con el código anterior (el segundo tarda los 30 s completos del tope);
  el tercero protege contra el exceso de filtro. `run_preflight()` sobre un
  proyecto recién creado pasa de esperar el tope del updater a 0,0 s.
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas).

## 2026-12-19 — Los tokens de otros proveedores y los JWT también se ocultan en los reportes (R-7c4a1e93, ciclo 305)

Corrección **R-7c4a1e93** (auditoría interna del saneado de reportes y del
contexto de AIDE, a partir de los issues #88 y #136). No cambia el motor, el
formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres
ni el método de compilación: sólo el texto que se publica o se envía fuera del
equipo.

- **Síntoma.** Un token con prefijo propio que aparecía sin el nombre de su
  clave se publicaba intacto: `xoxb-…` (Slack), `AIza…` (Google), `glpat-…`
  (GitLab), `npm_…`, `hf_…` (Hugging Face), `sk-…`/`sk-ant-…`
  (OpenAI/Anthropic), `sk_live_…`/`rk_live_…` (Stripe) y los JWT
  (`eyJ…`.`…`.`…`). Un JSON con `"private_key": "MIIE…"` tampoco se ocultaba,
  porque la clave no estaba en la lista de nombres. Ese texto es el que va al
  issue de GitHub (`report_telemetry`), al endpoint de telemetría
  (`errorReporter`) y al proveedor de AIDE cuando se adjunta el contexto del
  proyecto, donde un log de build o un archivo de configuración llevan
  exactamente esa forma.
- **Causa.** `redact_secrets()` sólo reconocía tokens sueltos de GitHub
  (`ghp_…`, `github_pat_…`); el resto de proveedores no tenía patrón y sólo se
  ocultaban si el texto traía `token=` o `api_key:`. La lista de palabras de
  `_SECRET_RE` tampoco incluía `private_key`.
- **Solución.** `_BARE_TOKEN_RE` cubre los prefijos de los ocho proveedores con
  los límites de longitud reales de cada formato y `_JWT_RE` reconoce la
  cabecera, la carga y la firma en base64url. `private[_.-]?key` se añade a
  `_SECRET_RE`, así que el valor de un `private_key` de JSON se oculta igual
  que una contraseña. Las palabras que sólo se parecen a un token
  (`scikit-learn`, `sk-learn`, `npm install`, `AIza` suelto, `tokenizer: 42`)
  se conservan.
- **Pruebas.** `tests/test_report_extension.py` gana cuatro casos (tokens de
  los ocho proveedores, JWT, `private_key` de JSON y palabras que no deben
  cambiar) y `tests/test_error_reporter.py` uno que ejerce la ruta de
  `errorReporter`. Los cuatro de detección fallan con el código anterior; el de
  conservación protege contra el exceso de celo.
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas).

## 2026-12-19 — Las credenciales con clave compuesta ya se ocultan en los reportes (R-9d4c7a18, ciclo 304)

Corrección **R-9d4c7a18** (auditoría interna del saneado de reportes y del
contexto de AIDE, a partir de los issues #88 y #136). No cambia el motor, el
formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres
ni el método de compilación: sólo el texto que se publica o se envía fuera del
equipo.

- **Síntoma.** Las credenciales cuya clave es compuesta se publicaban intactas.
  `sanitize('client_secret: "oauth-value"')` devolvía el mismo texto, igual que
  `AWS_SECRET_ACCESS_KEY=…`, `access_token=…`, `secret_key = "…"` o
  `{"refresh_token": "…"}`. También se escapaban `Authorization: Basic …`, la
  contraseña de una URL con credenciales
  (`https://usuario:contraseña@host`) y los bloques PEM de clave privada. Ese
  texto es el que va al issue de GitHub (`report_telemetry`), al endpoint de
  telemetría (`errorReporter`) y al proveedor de AIDE cuando se adjunta el
  contexto del proyecto, donde un `config/settings.json`, un `data/pm.data` o
  una clave pegada en el reporte llevan exactamente esa forma.
- **Causa.** `_SECRET_RE` exigía que la clave fuera exactamente `token`,
  `password`, `passwd`, `secret` o `api_key`: `(?:token|…)` no casa dentro
  de `client_secret` porque `_` es carácter de palabra y no hay frontera entre
  `secret` y `_key`. El resto de formas (`Basic`, userinfo de una URL, bloques
  PEM) no tenían patrón.
- **Solución.** La clave se compone ahora por segmentos
  (`(?:[A-Za-z0-9]+[_.-])*(?:token|password|passwd|secret|api[_.-]?key)(?:[_.-][A-Za-z0-9]+)*`),
  así que `client_secret`, `aws_secret_access_key`, `access_token` y `api.key`
  se ocultan y `tokenizer: 42` se conserva. Se añaden `_AUTH_SCHEME_RE` para
  `Bearer`/`Basic`, `_URL_CREDENTIALS_RE` para la contraseña de una URL y
  `_PRIVATE_KEY_RE` para bloques PEM (también truncados). El lookbehind
  `(?<![\w.-])` evita reintentar en cada posición de un token largo: sin él el
  saneado de 20 000 caracteres de un token con separadores tardaba 2,9 s y
  ahora tarda 4 ms.
- **Pruebas.** `tests/test_report_extension.py` gana cinco casos (claves
  compuestas, `tokenizer`/`key` intactos, `Basic` y URL con credenciales,
  bloque PEM y bloque truncado) y `tests/test_error_reporter.py` uno que
  ejerce la ruta de `errorReporter`. Los seis fallan con el código anterior.
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas).

## 2026-12-19 — Un aviso con un token largo ya no se recorta sin poder ampliarlo (R-3b7d1c84, ciclo 303)

Corrección **R-3b7d1c84** (auditoría interna de la tarjeta de avisos, a partir
del issue #136). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación: sólo el alto que la tarjeta reserva para el mensaje.

- **Síntoma.** Un aviso cuyo mensaje lleva un token sin espacios (un SHA-256,
  una URL o una ruta de Windows) se pintaba recortado y sin botón de ampliar.
  Medido con la tarjeta real en offscreen: `"sha256:" + "f" * 200` ocupa 84 px
  (seis líneas) en el documento que la etiqueta pinta, pero la tarjeta fijaba
  28 px (dos líneas), `_message_clamped` era `False` y `expand_btn` estaba
  oculto: las cuatro líneas restantes no se podían leer. El mismo defecto hacía
  que `set_message()` con un texto más corto conservara las líneas viejas (42
  px para un texto de 14), dejando un hueco en la tarjeta.
- **Causa.** `_needed_message_height()` usaba `QLabel.heightForWidth()` como
  autoridad, pero ese método no mide lo que la etiqueta pinta: ignora los
  cortes invisibles (U+200B) que inserta `_wrappable_text()` en los tokens
  largos y, cuando la etiqueta ya tiene un alto fijo, devuelve ese alto en vez
  del que necesita el texto. `QLabel` pinta el texto plano con un
  `QTextDocument` en modo `WordWrap` (verificado comparando los píxeles de la
  etiqueta con el documento), así que ése es el alto real.
- **Solución.** `_document_message_height()` mide con un `QTextDocument` sin
  margen, con la fuente de la etiqueta y `TEXT_WIDTH_HOVERED`. Con ese alto,
  un mensaje que ocupa más de tres líneas muestra el botón de ampliar y al
  ampliarlo se ven todas; uno que acorta devuelve el espacio. `heightForWidth`
  y `QFontMetrics.boundingRect` quedan como respaldo sólo para entornos sin
  interfaz.
- **Pruebas.** `tests/test_notification_message_height.py`: el oráculo de los
  casos existentes pasa a ser el documento que pinta (no `heightForWidth`) y
  se añaden cuatro casos parametrizados con tokens largos (SHA-256, `f`×180,
  `9`×212 y dos tramos pegados) y uno de mensaje que acorta. Cuatro de los
  cinco nuevos fallan con el código anterior; la suite de avisos (287 casos)
  pasa.
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas).

## 2026-12-19 — Las credenciales entrecomilladas de un JSON ya se ocultan en los reportes (R-4f8c2a15, ciclo 302)

Corrección **R-4f8c2a15** (auditoría interna del saneado de reportes y del
contexto de AIDE, a partir de los issues #88 y #136). No cambia el motor, el
formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres
ni el método de compilación: sólo el texto que se publica o se envía fuera del
equipo.

- **Síntoma.** Un JSON con credenciales entrecomilladas se publicaba intacto.
  `sanitize('{"api_key": "sk-live-1234567890"}')` devolvía el mismo texto y
  `Authorization: Bearer ghp_…` tampoco se ocultaba. Ese texto es el que va al
  issue de GitHub (`report_telemetry`), al endpoint de telemetría
  (`errorReporter`) y al proveedor de AIDE cuando se adjunta el contexto del
  proyecto, donde un `config/settings.json` o un `data/pm.data` pegados llevan
  exactamente esa forma.
- **Causa.** `_SECRET_RE` exigía que la clave fuera seguida de `=` o `:` sin
  comillas (`\b(clave)\b(\s*[=:]\s*)\S+`). En JSON/YAML la clave va
  entrecomillada y el separador llega después de la comilla, así que el patrón
  no casaba. Además, `report_telemetry` y `errorReporter` tenían cada uno su
  copia del patrón, de modo que cualquier arreglo se aplicaba sólo a una ruta.
- **Solución.** `report_telemetry.redact_secrets()` centraliza el saneado:
  acepta la clave suelta o entrecomillada y oculta el valor entero, aunque sea
  una contraseña con espacios o comillas escapadas; además oculta
  `Bearer <token>` y los tokens de GitHub (`ghp_…`, `github_pat_…`) que
  aparezcan sin nombre de clave. `errorReporter.sanitize()` usa la misma
  función, así que las dos rutas ocultan lo mismo. El texto normal no cambia:
  las URL, las rutas relativas y frases como «the token expired» se conservan.
- **Pruebas.** `tests/test_report_extension.py` (5 casos nuevos: JSON con
  comillas dobles, comillas simples con espacios, contraseña con espacios,
  `Bearer` y tokens de GitHub sueltos) y `tests/test_error_reporter.py` (1 caso
  con JSON y `Bearer`). Los seis fallan con el código anterior.
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas).

## 2026-12-18 — Un asset con ruta absoluta ya no se copia sobre sí mismo (R-2c8f4a96, ciclo 301)

Corrección **R-2c8f4a96** (auditoría interna del compilador `.mexf`, ciclo 301).
No cambia el motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`,
la ley de nombres ni el método de compilación: sólo la validación de las rutas de
`assets` del contrato `.mexf`.

- **Síntoma.** Un `.mexf` con `assets: [{path: "/ruta/al/proyecto/assets/a.txt"}]`
  se compilaba sin error, pero el `.asksome` salía sin el asset y el archivo
  fuente se reescribía a sí mismo (cambiaba su mtime). Reproducido con
  `parse_mexf()` + `_stage_assets()` reales: `staged files: []` y
  `source rewritten: True`.
- **Causa.** `validate_mexf()` sólo comprobaba que la ruta resuelta quedara
  dentro de la raíz del proyecto, y una ruta absoluta que apunta dentro la
  cumple. `_stage_assets()` hacía `staging / "assets" / relative`; con una ruta
  absoluta, `Path.join` descarta la base y el destino es el propio archivo
  fuente: se copiaba sobre sí mismo y no entraba en el staging.
- **Solución.** `is_absolute_asset_path()` reconoce rutas POSIX (`/…`), UNC
  (`\\…`) y con unidad (`C:…`), y `validate_mexf()` las rechaza con el motivo
  «usa una ruta relativa al proyecto»; `_stage_assets()` las rechaza también
  como defensa para cualquier documento que no pase por la validación. Los
  assets relativos se siguen copiando igual.
- **Pruebas.** `tests/test_mexf_assets.py` (17 casos): detección de rutas
  absolutas y relativas, rechazo en la validación y en el staging, el fuente no
  se reescribe, un asset relativo se copia con su contenido y
  `compile_mexf_project()` falla antes de escribir el `.asksome`. Suite
  completa: **2790 pasan, 1 omitida, 90 subtests**; `pyflakes` y `py_compile`
  limpios.
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas).

## 2026-12-18 — La documentación del build deja de prometer un backend que se ignora (R-9d1f3b62, ciclo 301)

Corrección **R-9d1f3b62** (documentación, ciclo 301). Sólo cambia el texto: no
toca el motor, el formato ni el comportamiento del CLI.

- **Síntoma.** `README.md` y las skills `release`, `cli` y `package-lifecycle`
  documentaban `--engine blindcube --compiler zipapp` como la compilación
  estándar (y `zipapp` como «el más seguro para CI»). Ese comando imprime
  `se ignora --compiler zipapp` y compila con Nuitka: en un Linux sin
  `patchelf` el build termina con código 1. El propio README recomendaba
  `--compiler zipapp` como remedio al fallo de Nuitka, que tampoco funcionaba
  con `--engine`.
- **Causa.** `_resolve_compiler_name()` da prioridad al backend del motor
  (`engine.backend`) cuando se pasa `--engine`; el `--compiler` distinto sólo
  produce un aviso. La documentación no lo explicaba.
- **Solución.** El README y las tres skills muestran los comandos por motor sin
  `--compiler`, añaden la vía explícita para CI (`--compiler zipapp` **sin**
  `--engine`) y corrigen el diagnóstico de Nuitka. `compiler/SKILL.md`
  documenta el mismo matiz en su sección de diagnóstico.
- **Verificación.** Build real con un proyecto de prueba
  (`Influent.relcheck.v1.0-26.12-22.30-AlphaCube`): `--engine blindcube`
  compila con Nuitka (falla sin `patchelf`, código 1), `--engine flatcube`
  compila con PyInstaller y `--compiler zipapp` sin motor compila con zipapp;
  los dos paquetes resultantes pasan `--verify` (firma e integridad, 22
  archivos) y `--inspect` con la identidad canónica.
- **Cierre.** Publicado en `main`; no requiere observación.

## 2026-12-18 — AIDE responde siempre, aunque no pueda leer el proyecto (R-7d4a1e92, ciclo 300)

Corrección **R-7d4a1e92** (auditoría interna del envío de AIDE, a partir del
issue #88, reportado por JesusQuijada34). No cambia el motor, el formato
`.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el
método de compilación: sólo el reparto de errores del hilo que consulta al
proveedor.

- **Síntoma.** Si la carpeta del proyecto no se podía leer (proyecto borrado,
  unidad de red desconectada, permisos denegados), al enviar una consulta con
  «Adjuntar contexto» AIDE se quedaba en «Pensando…» para siempre: el botón
  seguía en «Cancelar», no llegaba respuesta ni error y no había forma de saber
  qué pasaba. Reproducido con el código real y una carpeta de proyecto bajo un
  directorio con permisos `000`: el hilo `pm-aide` moría con `PermissionError`
  y `on_done` no se llamaba nunca.
- **Causa.** `collect_project_context()` comprobaba la carpeta con
  `Path.is_dir()`, que desde Python 3.13 **propaga** `PermissionError` cuando el
  directorio padre no es legible. El cuerpo de `ask_async()` no tenía
  `try/except`, así que la excepción terminaba el hilo daemon en silencio. La
  página sólo sale del estado «pensando» cuando recibe un `Answer`; sin él, la
  espera quedaba abierta.
- **Solución.** `collect_project_context()` usa `lib.file_ops.path_is_dir`, que
  trata un `OSError` como «no es una carpeta» (el mismo criterio que ya tenía
  una ruta inexistente), y protege la conversión a `Path`. El hilo de
  `ask_async()` envuelve todo el trabajo —contexto, consulta y comprobación de
  cancelación— y **siempre** entrega un `Answer`; un fallo inesperado llega como
  `Answer(ok=False)` con la última línea del error y la categoría de
  `classify_error()` cuando se puede reconocer.
- **Pruebas.** `tests/test_aide_backend.py::AskAsyncNeverLeavesTheWaitUnansweredTest`
  (3 casos): una carpeta ilegible devuelve contexto vacío, el envío con esa
  carpeta entrega la respuesta y un fallo inesperado del proveedor llega como
  `Answer` de error. Los tres fallan con el código anterior (verificado
  revirtiendo sólo `lib/aide_backend.py`). Suite completa: **2773 pasan,
  1 omitida, 90 subtests**; `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas).

## 2026-12-18 — Un aviso ampliado aprovecha el hueco que deja un cierre (R-8a3d6f21, ciclo 299)

Corrección **R-8a3d6f21** (auditoría interna de la bandeja de avisos, a partir
del issue #136, reportado por JesusQuijada34). No cambia el motor, el formato
`.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el
método de compilación: sólo el alto de una tarjeta ampliada.

- **Síntoma.** Con la bandeja llena, ampliar un aviso mostraba el mensaje
  recortado y, al cerrar otro aviso, el hueco liberado quedaba en blanco: la
  tarjeta seguía con el tamaño antiguo. Medido con el manager real en una
  pantalla simulada de 1366x768 (el equipo del reporte): cuatro avisos con un
  mensaje de 560 px (cuarenta líneas), el de arriba ampliado mostraba **56 px**
  de 560; tras cerrar el aviso inferior su límite subió de 181 a 358 px y la
  tarjeta seguía mostrando 56 px, con el espacio libre sin usar y el texto
  todavía inaccesible.
- **Causa.** `NotificationWidget.set_height_limit()` sólo guardaba el límite
  para el siguiente ajuste de altura. El recorte se calcula en
  `_resize_to_content()`, que se ejecutaba al construir la tarjeta, al cambiar
  el mensaje y al ampliar o plegar, pero no al liberarse espacio en la pila:
  `_reposition_notifications()` actualizaba el límite y nadie volvía a medir.
- **Solución.** Cuando el límite **crece** (otro aviso se ha cerrado) y la
  tarjeta está visible, `set_height_limit()` vuelve a medir en el acto. Al
  encoger no se recalcula: la bandeja coloca el aviso nuevo con el alto real de
  las demás tarjetas, así que el recorte se aplica en el siguiente cambio de
  contenido y no se recoloca la pila dos veces.
- **Pruebas.** `tests/test_notification_stack_fit.py::TestExpandedCardUsesTheFreedSpace`
  (2 casos): el aviso ampliado crece al cerrarse otro y todo sigue dentro del
  área útil, y una tarjeta plegada conserva su alto. El primer caso falla con el
  código anterior (`56` no crece). Suite completa: **2770 pasan, 1 omitida,
  90 subtests**; `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas).

## 2026-12-18 — Los botones de acción de un aviso conservan su etiqueta completa (R-9c3a7f21, ciclo 298)

Corrección **R-9c3a7f21** (auditoría interna de la tarjeta de avisos, a partir
del issue #136, reportado por JesusQuijada34). No cambia el motor, el formato
`.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el
método de compilación: sólo la colocación de los botones de acción.

- **Síntoma.** Un aviso con dos o tres acciones largas mostraba los botones con
  la etiqueta cortada a media palabra: «pi error co», «peta de», «tar com». No
  había puntos suspensivos ni tooltip, así que no se podía saber qué hacía cada
  botón. Medido con la tarjeta real en offscreen: «Abrir carpeta de registros»
  necesita 167 px y recibía 69; «Ver registro del build completo» necesitaba
  196 px y recibía 126.
- **Causa.** `_setup_ui()` metía todas las acciones en un único `QHBoxLayout`
  con un `addStretch()` al final. Qt reparte el ancho de la columna de texto
  (224 px) entre los botones y los encoge por debajo de su `sizeHint`;
  `QPushButton` no abrevia el texto, lo recorta.
- **Solución.** `_action_rows()` mide el ancho que pide cada botón
  (`sizeHint()`), lo fija con `setFixedWidth()` y reparte las acciones en las
  filas que quepan en `TEXT_WIDTH_HOVERED`; la tarjeta crece el alto de las
  filas añadidas (`ACTION_HEIGHT`/`ACTION_SPACING`). Un botón más ancho que la
  columna se limita al ancho de ésta y se abrevia con «…» y tooltip completo.
- **Pruebas.** `tests/test_notification_action_rows.py` (7 casos): cada acción
  conserva el ancho que pide su texto, las que no caben pasan a otra fila, las
  cortas comparten fila, la etiqueta más ancha que la columna se abrevia con
  tooltip y las acciones siguen dentro de la tarjeta al ampliar el mensaje.
  Seis de los siete fallan con el código anterior (`68 < 158`). Suite completa:
  **2768 pasan, 1 omitida, 90 subtests**; `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas).

## 2026-12-18 — AIDE recibe la versión real de la aplicación en el prompt (R-5f2a9b13, ciclo 297)

Corrección **R-5f2a9b13** (auditoría interna del backend de AIDE, a partir del
issue #88, reportado por JesusQuijada34). No cambia el motor, el formato
`.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el
método de compilación: sólo el dato de versión que viaja al modelo.

- **Síntoma.** El prompt de sistema de AIDE decía `(versión app.version)` en
  lugar de la versión real. El modelo recibía el nombre de una clave de
  traducción como si fuera la versión de la aplicación, así que cualquier
  respuesta que dependiera de ella partía de un dato falso.
- **Causa.** `AidePage._on_send()` pasaba `app_version=_t("app.version")`.
  `app.version` no existe en los catálogos; `tr()` devuelve la propia clave
  cuando no la encuentra, de modo que el valor llegaba literal al prompt.
- **Solución.** `lib/aide_page.py` importa `read_app_version()` de
  `lib/app_version.py` y pasa la versión resuelta (el `details.xml` del bundle,
  del ejecutable o del módulo, con el directorio de trabajo como último
  respaldo), la misma que muestran la GUI y la TUI.
- **Pruebas.** `tests/test_aide_chat.py::test_send_passes_the_real_app_version`
  intercepta `ask_async` y comprueba que `app_version` es la versión resuelta y
  no la clave `app.version`; con el código anterior falla en la segunda
  aserción. Suite completa: **2761 pasan, 1 omitida, 90 subtests**; `pyflakes`
  y `py_compile` limpios.
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas).

## 2026-12-18 — El alto del mensaje de un aviso sale de la etiqueta que lo pinta (R-1c9f4a72, ciclo 296)

Corrección **R-1c9f4a72** (auditoría interna a partir del issue #136,
reportado por JesusQuijada34). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación: sólo el alto con el que se reserva el mensaje de una tarjeta.

- **Síntoma.** Un aviso cuya última línea cae justo en el límite del ancho de la
  columna se quedaba sin ella y **sin botón de ampliar**. Medido con la tarjeta
  real en offscreen, el mensaje
  `"sha256:9f2b…a7b build \t — <br>"` necesitaba 56 px (cuatro líneas) en la
  etiqueta y la tarjeta le fijaba 42 px (tres): `_message_clamped` era `False`
  y `expand_btn.isVisible()` era `False`, así que la línea perdida no se podía
  recuperar. Es el síntoma que describe el reporte: «un aviso se ve incompleto».
- **Causa.** `_measure_message()` medía con
  `QFontMetrics.boundingRect(..., TextWordWrap)`, pero la etiqueta pinta con
  `QTextLayout`. En algunos textos —un tabulador y una raya pegados a un salto,
  por ejemplo— el rectángulo medido se queda **una línea corto**: 42 px frente a
  los 56 px que la etiqueta necesita. La tarjeta reservaba el alto medido, no el
  pintado.
- **Solución.** `_needed_message_height()` pregunta a la propia etiqueta
  (`heightForWidth(TEXT_WIDTH_HOVERED)`), que es la autoridad de lo que va a
  ocupar, y conserva `QFontMetrics.boundingRect` como respaldo cuando la
  etiqueta no puede responder (texto vacío, entorno sin interfaz). Con el
  arreglo el aviso muestra tres líneas y el botón de ampliar, y al ampliarlo se
  ven las cuatro.
- **Pruebas.** `tests/test_notification_message_height.py` (6 casos): el alto
  medido cubre lo que la etiqueta pinta en los textos que se quedaban cortos, el
  aviso que desborda ofrece el botón de ampliar, al ampliar se ven todas las
  líneas y un mensaje corto sigue ocupando una sola línea. Los tres primeros
  fallan con el código anterior (`42 < 56`). Un barrido de 300 mensajes
  aleatorios con la tarjeta real no encuentra ninguna etiqueta recortada sin
  botón de ampliar (antes: 27 casos). Suite completa: **2760 pasan, 1 omitida,
  90 subtests**; `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas).

## 2026-12-18 — La confirmación de «error copiado» se traduce al idioma activo (R-4a7c9e12, ciclo 295)

Corrección **R-4a7c9e12** (auditoría interna de i18n). No cambia el motor, el
formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres
ni el método de compilación: sólo el texto de una notificación.

- **Síntoma.** Al copiar un error desde la tarjeta de avisos, la confirmación
  salía siempre en español. `error_handler()` llamaba a
  `success("Copiado", "Error copiado al portapapeles")` con los literales
  escritos a mano, así que en inglés, francés, alemán o cualquier otro idioma
  la tarjeta mostraba «Copiado» y «Error copiado al portapapeles».
- **Causa.** El texto no pasaba por `tr()` y las claves no existían en
  `lang/es.json` ni `lang/en.json`; por tanto tampoco en los otros doce
  catálogos generados desde ellos.
- **Solución.** `error_handler()` usa `tr("notifications.copy_done")` y
  `tr("notifications.copy_done_message")`. Las dos claves se añaden a los
  catálogos base y a `tools/translations_curated.py` para los doce idiomas
  restantes; `python -m tools.generate_lang_files` regenera los catorce
  archivos (tres líneas de diff por idioma).
- **Pruebas.** `tests/test_notification_error_handler.py` añade
  `test_every_catalog_translates_the_copy_confirmation` (las catorce lenguas
  tienen las claves y ninguna repite el inglés) y
  `test_copy_confirmation_follows_the_active_language` (con idioma inglés la
  confirmación es `Copied` / `Error copied to the clipboard`; falla con el
  literal anterior). Suite completa: **2754 pasan, 1 omitida, 90 subtests**;
  `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas).

## 2026-12-18 — La tarjeta de avisos muestra su texto tal cual, sin interpretar HTML (R-8c1d4a72, ciclo 295)

Corrección **R-8c1d4a72** (auditoría interna a partir del issue #136, reportado
por JesusQuijada34). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación: sólo el formato de texto de las etiquetas de la tarjeta.

- **Síntoma.** Un aviso cuyo mensaje contenía etiquetas HTML se pintaba distinto
  de lo medido. Medido con la tarjeta real en offscreen:
  `"linea1<br>linea2<br>linea3<br>linea4<br>linea5"` necesitaba 70 px (cinco
  líneas) en la etiqueta, pero la tarjeta le fijaba 28 px y
  `_message_clamped` era `False`: se perdían tres líneas sin puntos suspensivos
  ni botón de ampliar. `"Build falló: <b>error</b> en el módulo"` se veía con
  «error» en negrita y sin las etiquetas, y `<p>…</p><p>…</p>` añadía 40 px
  frente a los 28 medidos.
- **Causa.** `QLabel` usa `Qt.TextFormat.AutoText` por defecto: al encontrar
  `<b>`, `<br>` o `<p>` interpreta el texto como HTML. La medición
  (`_measure_message`) y los cortes de tokens leen el texto literal con
  `QFontMetrics`, así que el alto calculado no incluía las líneas que añadía el
  HTML. Los mensajes de error y los logs de build pueden contener esas
  etiquetas.
- **Solución.** El título y el mensaje se declaran `Qt.TextFormat.PlainText`
  antes de asignar su texto. Lo que se pinta es exactamente lo que se mide y
  las etiquetas se ven tal cual.
- **Pruebas.** `tests/test_notification_plain_text.py` (5 casos): ambos rótulos
  usan texto plano, las etiquetas se muestran literales, un título con `<b>` no
  se parsea y `<br>`/`<p>` ya no añaden líneas que la tarjeta recorte. Tres
  fallan con el código anterior (`line_breaks_do_not_add_unmeasured_lines`
  falla con `70 != 28`). Suite completa: **2752 pasan, 1 omitida, 90
  subtests**; `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas).

## 2026-12-18 — Ampliar un aviso con la bandeja llena ya no esconde texto (R-2f8a5c31, ciclo 294)

Corrección **R-2f8a5c31** (auditoría interna a partir del issue #136, reportado
por JesusQuijada34). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación: sólo el alto con el que la bandeja limita una tarjeta al ampliarse.

- **Síntoma.** Con la bandeja llena —cuatro avisos en 1366x768, el equipo del
  reporte— pulsar «ampliar» en un aviso con mensaje largo **escondía** dos de
  las tres líneas visibles: el mensaje pasaba de 42 px (tres líneas) a 14 px
  (una) y la tarjeta conservaba sus 100 px mínimos con el hueco vacío. Medido
  con el manager real en offscreen: cuatro avisos con `"Linea de error muy
  larga. " * 200`, límite de la tarjeta `77` px y `message_label.height()` 42 →
  14 al ampliar. Con dos o tres avisos el botón sí funcionaba.
- **Causa.** Dos errores de unidades en el límite de alto.
  `_card_height_limit()` sumaba el alto de *ventana* de las demás tarjetas (que
  incluye los márgenes transparentes de la sombra, 67 px por tarjeta) y volvía a
  restar los suyos, así que con cuatro avisos devolvía 77 px, menos que el alto
  mínimo de una tarjeta (167 px de ventana). Además `_resize_to_content()`
  trataba ese alto de ventana como alto de tarjeta, sin descontar los mismos
  márgenes. El recorte resultante quedaba por debajo de las líneas plegadas.
- **Solución.** `_card_height_limit()` despeja el alto de tarjeta de la fórmula
  real de `_calculate_position()` y lo devuelve como alto de ventana;
  `_resize_to_content()` lo convierte a alto de tarjeta antes de calcular las
  líneas que caben. El recorte nunca baja de las líneas plegadas: por debajo de
  ellas la tarjeta ya está en su mínimo y sólo se perdería texto. Con cuatro
  avisos, ampliar muestra 56 px (cuatro líneas) y la pila sigue dentro de la
  pantalla (la ventana superior queda exactamente en `TOP_MARGIN`).
- **Pruebas.** `tests/test_notification_stack_fit.py::TestExpandingWithAFullTray`
  (3 casos): ampliar con cuatro avisos enseña más líneas que plegado (falla con
  el código anterior: `14 > 42`), la pila ampliada sigue dentro de la pantalla y
  un límite por debajo del mínimo nunca esconde el texto plegado. Suite
  completa: 2747 pasan, 1 omitida, 90 subtests; `pyflakes` y `py_compile`
  limpios.
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas).

## 2026-12-17 — La tarjeta de avisos mide el texto con la columna del hover (R-4b7c1e92, ciclo 293)

Corrección **R-4b7c1e92** (auditoría interna a partir del issue #136, reportado
por JesusQuijada34). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()` ni la ley de nombres: sólo el ancho con el que
la tarjeta mide y abrevia su texto.

- **Síntoma.** Al pasar el ratón por un aviso, el contenedor se contrae 2 px por
  lado y la columna de texto pasa de 224 a 220 px. Un mensaje que necesitaba
  cuatro líneas en 220 px pero tres en 224 px perdía la última línea sin puntos
  suspensivos y sin botón de ampliar, así que no había forma de leerla. Medido
  con la tarjeta real en offscreen: `"aaa aaaaaaaaaaaa aaaaaaaaaaaaaa
  aaaaaaaaaaaaaaaaaaaaaaaaaaaaa aaaa aaaaaaaaaaaaaaaaaa"` necesitaba 42 px
  (tres líneas) con la columna completa y 56 px (cuatro) bajo el puntero; la
  tarjeta fijaba 42 px y `expand_btn.isVisible()` era `False`. El título tenía
  el mismo problema: una elisión de 223 px se recortaba contra los 220 px de la
  etiqueta contraída y perdía los puntos suspensivos.
- **Causa.** El alto del mensaje (`_measure_message`), los cortes invisibles de
  los tokens (`_wrappable_text`) y la elisión del título (`_elide_title`) usaban
  `TEXT_WIDTH`, el ancho de la tarjeta completa. El hover encoge la geometría
  del contenedor y Qt recoloca el layout dentro, así que la etiqueta real es 4 px
  más estrecha y la medición se quedaba corta.
- **Solución.** Nueva constante `TEXT_WIDTH_HOVERED = TEXT_WIDTH - 2 *
  HOVER_INSET`: todo lo que se mide o se abrevia usa el ancho más estrecho que
  puede tener la columna, así que el alto y la elisión valen para los dos
  estados y la tarjeta no cambia de tamaño al pasar el ratón. `TEXT_WIDTH`
  conserva su significado (columna con la tarjeta completa).
- **Pruebas.** `tests/test_notification_hover_width.py` (5 casos): la columna
  medida es la del hover, el alto cubre esa columna, la línea que sólo oculta el
  hover se puede leer con el botón de ampliar, el título elidido cabe en la
  etiqueta contraída y la medición no se queda corta en un corpus de mensajes.
  Los cinco fallan con el código anterior. Suite completa: 2744 pasan, 1
  omitida, 90 subtests; `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas).

## 2026-12-17 — El distintivo de tipo se ancla a la esquina del icono (R-5c2a7f14, ciclo 293)

Corrección **R-5c2a7f14** (auditoría interna a partir del issue #136, reportado
por JesusQuijada34). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación: sólo dónde se coloca el distintivo del tipo sobre el icono.

- **Síntoma.** Con un icono no cuadrado, el distintivo SVG del tipo quedaba
  flotando lejos del icono. Medido con la tarjeta real en offscreen: un icono de
  40x120 se pinta como 10x32 en `x = 11`, pero el distintivo de 16 px se
  colocaba en `(16, 16)`; su borde derecho quedaba 11 px fuera del icono, en el
  hueco de la cabecera, que es lo que describe el reporte («el indicador svg no
  se muestra junto con el icono a la esquina de la geometría del icono»).
- **Causa.** El desplazamiento se calculaba como `ICON_SIZE - BADGE_SIZE`, la
  esquina de la **etiqueta**, pero `QLabel` escala el pixmap con
  `KeepAspectRatio` y lo centra en horizontal: con un icono estrecho o ancho el
  pixmap no llena la etiqueta y su esquina no coincide con la de ella.
- **Solución.** `_icon_pixmap_rect()` devuelve el rectángulo que ocupa el pixmap
  dentro de la etiqueta y el distintivo se ancla a su esquina inferior derecha,
  recortado a la cabecera si el icono es más estrecho que el propio distintivo.
  Con el icono cuadrado de la aplicación la posición no cambia.
- **Pruebas.** `tests/test_notification_badge_anchor.py` (4 casos): el icono
  cuadrado conserva el distintivo en su esquina, el icono vertical y el ancho lo
  mantienen sobre el icono pintado y nunca sale de la cabecera. El caso del
  icono vertical falla con el código anterior.
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas).

## 2026-12-17 — La tarjeta de avisos parte las rutas, hashes y URLs que no caben (R-8d4a1f63, ciclo 292)

Corrección **R-8d4a1f63** (auditoría interna a partir del issue #136, reportado
por JesusQuijada34). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()` ni la ley de nombres: sólo cómo se pinta el
mensaje de un aviso.

- **Síntoma.** Un mensaje con un token más ancho que la columna de texto —una
  ruta de Windows, un SHA-256, una URL de descarga— se dibujaba en una línea
  que salía de la tarjeta y se perdía: sin puntos suspensivos, sin botón de
  ampliar y sin forma de leerlo. Medido con la tarjeta real en offscreen:
  `Descarga: https://ejemplo.com/` + 180 «a» necesitaba 112 px (8 líneas) y la
  tarjeta le fijaba 28 px (2); una ruta de Windows de 143 caracteres necesitaba
  84 px y recibía 28; `expand_btn.isVisible()` era `False` en ambos casos.
- **Causa.** `QLabel` con `setWordWrap(True)` sólo parte por espacios: el token
  largo se dibuja entero y se recorta contra el borde derecho de la tarjeta. La
  medición (`QFontMetrics.boundingRect` con `TextWordWrap`) usa el mismo criterio,
  así que contaba la misma línea y tampoco detectaba desbordamiento: el aviso
  quedaba en tres líneas «completas» y el botón de ampliar nunca aparecía.
- **Solución.** `NotificationWidget._wrappable_text()` inserta un punto de
  corte invisible (`U+200B`, `BREAK_HINT`) en los tokens que no caben en
  `TEXT_WIDTH`, midiendo cada trozo con la fuente real de la etiqueta. La
  etiqueta pinta esa copia y `_measure_message()` mide la misma copia, así que
  el alto calculado y el dibujado coinciden y el botón de ampliar aparece
  cuando el texto pasa de tres líneas. `data.message` conserva el texto
  original: el botón «Copiar error» sigue devolviendo la ruta o el hash sin
  caracteres invisibles. `set_message()` recalcula la copia, de modo que un
  aviso de progreso que actualiza su texto también se parte.
- **Pruebas.** `tests/test_notification_long_tokens.py` (12 casos): ninguna
  línea dibujada supera la columna con URL, ruta de Windows o SHA-256, la
  medición cubre las líneas reales y muestra el botón de ampliar, al ampliar se
  ven todas las líneas, el texto original se conserva, un mensaje corto no se
  toca y una actualización de progreso parte el token nuevo. Diez de los doce
  fallan con el código anterior. Suite completa: 2735 pasan, 1 omitida, 90
  subtests; `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas).

## 2026-12-17 — La cola de avisos se reanuda cuando vuelve a haber sitio (R-3c7e5a92, ciclo 291)

Corrección **R-3c7e5a92** (auditoría interna a partir del issue #136, reportado
por JesusQuijada34). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación: sólo cuándo se reintenta mostrar un aviso que espera en la cola.

- **Síntoma.** Con un aviso ampliado, el siguiente no cabe en la pantalla y
  espera en la cola. Al plegarlo vuelve a haber sitio, pero el aviso no
  aparecía hasta que se cerrara otro o llegara uno nuevo. Medido con el manager
  real en una pantalla simulada de 1366x768: con `Aviso A`, `Aviso B` ampliado
  (422 px) y `Aviso C` encolado, al plegar B la bandeja quedaba con dos
  tarjetas visibles y `C` seguía en la cola aunque sobraban 322 px.
- **Causa.** El drenaje de la cola sólo se programaba al cerrar una tarjeta o
  al llegar un aviso nuevo. `_toggle_expanded()` y `set_message()` cambian el
  alto de la tarjeta y emiten `resized`, pero nadie miraba la cola, así que el
  hueco liberado no se aprovechaba. Además, `_drain_queue()` mostraba un solo
  aviso por pasada y el aviso que no cabía por el límite de cinco volvía al
  final de la cola, detrás de los recién llegados.
- **Solución.** La tarjeta conecta `resized` con `_retry_queue()`, que
  reintenta el turno sólo si un aviso mínimo vuelve a caber: así una
  actualización de texto que no libera sitio no crea y descarta una tarjeta por
  cada cambio. `_drain_queue()` drena mientras quede sitio y se detiene cuando
  el intento no gasta la cola, que es la guardia contra reintentos infinitos
  (un aviso que no cabe vuelve a su sitio). El aviso rechazado por el límite de
  cinco conserva su turno con `insert(0, …)`, igual que el que no cabe por
  altura.
- **Pruebas.** `tests/test_notification_queue_drain.py` (4 casos): plegar el
  aviso ampliado muestra el encolado, un hueco que da cabida a dos los drena
  ambos, un aviso que crece no consume la cola y el rechazo por bandeja llena
  conserva el orden. Los cuatro fallan con el código anterior.
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas).

## 2026-12-17 — La bandeja de avisos respeta el orden de llegada (R-7d2b5f91, ciclo 290)

Corrección **R-7d2b5f91** (auditoría interna a partir del issue #136, reportado
por JesusQuijada34). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación: sólo el orden en que la bandeja muestra los avisos encolados.

- **Síntoma.** Con la bandeja llena, un aviso nuevo se colaba delante de los
  que ya esperaban y el más antiguo podía posponerse indefinidamente. Medido
  con el manager real en una pantalla simulada de 1366x768 (cuatro tarjetas
  caben): con la cola en `Aviso 4, Aviso 5, Aviso 6`, al cerrar un aviso y
  llamar a `notify("Nuevo")` en el acto, «Nuevo» aparecía primero y la cola
  quedaba `Aviso 5, Aviso 6, Aviso 4`: el aviso más antiguo pasaba al final.
- **Causa.** Dos caminos de `NotificationManager._show_notification()` no
  respetaban la cola. Un aviso nuevo sólo se encolaba si ya había cinco
  visibles, así que ocupaba el hueco que acababa de dejar un cierre antes de
  que el temporizador de 100 ms mostrara al encolado. Y el aviso que sacaba
  `_drain_queue()` volvía al final de la cola cuando no cabía, en vez de
  conservar su turno.
- **Solución.** La bandeja es FIFO: `_show_notification()` encola cualquier
  aviso nuevo mientras haya pendientes (`from_queue` distingue al que saca el
  drenaje) y el encolado que no cabe se devuelve al principio de la cola con
  `insert(0, …)`. Además, al encolar un aviso nuevo se reintenta el turno del
  primero de la cola, por si el hueco apareció sin que nadie programara el
  drenaje. El orden de llegada es ahora el orden en que aparecen.
- **Pruebas.** `tests/test_notification_queue_fifo.py` (3 casos): un aviso
  nuevo espera detrás de los encolados, un encolado que no cabe conserva su
  turno y la cola se vacía en orden al liberarse hueco. Dos fallan con el
  código anterior (el tercero fija el orden final del drenaje).
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas).

## 2026-12-17 — La tarjeta de avisos ya no pierde la última línea del mensaje (R-4a9c2e71, ciclo 289)

Corrección **R-4a9c2e71** (auditoría interna a partir del issue #136, reportado
por JesusQuijada34). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación: sólo el ancho con el que la tarjeta mide su texto.

- **Síntoma.** Un mensaje cuya última línea necesitaba entre 225 y 226 px
  perdía esa línea: la tarjeta fijaba un alto de una línea menos, la línea
  sobrante no se dibujaba y tampoco aparecía el botón de ampliar, así que el
  texto desaparecía sin puntos suspensivos ni forma de leerlo. Medido con la
  tarjeta real en offscreen: el mensaje `"un un un … un"` (12 veces) necesita
  `28 px` (dos líneas) en la etiqueta, pero la tarjeta le fijaba `14 px` (una).
  Con el mensaje de un aviso de progreso eso oculta el final del texto.
- **Causa.** `TEXT_WIDTH` se calculaba con `CARD_WIDTH` menos márgenes,
  acento, icono, controles y espaciados, pero olvidaba el borde de 1 px por
  lado que el contenedor lleva en su QSS. El layout vive dentro del
  `contentsRect`, que excluye ese borde, así que la columna de texto mide
  `224 px` mientras la medición y la elisión del título usaban `226 px`. La
  etiqueta parte la línea en 224 y la medición no la contaba.
- **Solución.** El borde pasa a ser la constante `CARD_BORDER`, se usa en el
  QSS del contenedor y `TEXT_WIDTH` lo descuenta por los dos lados. Ahora el
  ancho medido coincide con el de las etiquetas de título y mensaje
  (`224 == 224`), la altura medida cubre todas las líneas y el botón de
  ampliar aparece cuando el texto necesita más de tres.
- **Pruebas.** `tests/test_notification_text_width.py` (4 casos): el ancho
  medido coincide con el de las dos columnas de texto, la medición nunca se
  queda corta frente al salto real de la etiqueta sobre un corpus de 342
  mensajes, el caso de 12 «un» conserva sus dos líneas y el título abreviado
  cabe en su etiqueta. Tres fallan con el código anterior (`226` frente a
  `224` y `14 px` frente a `28 px`).
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas).

## 2026-12-17 — El recorte del hover sobrevive a los cambios de contenido del aviso (R-4f9a2d63, ciclo 288)

Corrección **R-4f9a2d63** (auditoría interna a partir del issue #136, reportado
por JesusQuijada34). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación: sólo el recorte del hover y su animación en la tarjeta de avisos.

- **Síntoma.** Con el puntero encima de un aviso, ampliar su mensaje —o recibir
  una actualización de texto en un aviso de progreso— devolvía la tarjeta a su
  tamaño completo. Medido con la tarjeta real en offscreen: con el hover activo
  el contenedor mide `336x96` (2 px menos por lado) y tras ampliar pasaba a
  `340x254`, es decir, perdía el recorte y no volvía a contraerse hasta salir y
  entrar de nuevo. El cambio de tamaño se ve como un salto bajo el puntero y,
  en un aviso de progreso que actualiza su mensaje, se repite en cada
  actualización.
- **Causa.** `_resize_to_content()` terminaba con
  `self.container.setGeometry(self._card_geometry())`, sin tener en cuenta que
  el puntero estaba encima, así que deshacía el recorte del hover. La animación
  de ida y la de vuelta se creaban nuevas en cada `enterEvent()`/`leaveEvent()`
  (sin padre, dos objetos por cada paso del ratón).
- **Solución.** El contenedor se coloca en la geometría del hover
  (`_hovered_geometry()`) cuando `is_hovered` está activo y en la completa en
  caso contrario; antes de colocarlo se detiene la animación de hover para que
  su valor final —medido con el tamaño anterior— no lo deje descolocado. El
  hover y su reverso comparten una sola `QPropertyAnimation` por tarjeta
  (`_animate_container_to()`): Qt admite una sola animación por objeto y
  propiedad, así que dos instancias sobre `container.geometry` se detendrían la
  una a la otra.
- **Pruebas.** `tests/test_notification_hover_state.py` (5 casos): el recorte se
  conserva al ampliar y al actualizar el mensaje, al salir se restaura la
  tarjeta completa, y el hover reutiliza una única animación hija de la tarjeta
  sin acumular objetos. Tres fallan con el código anterior (`340x254` en lugar
  de `336x250` y ausencia de `_hover_animation`).
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas).

## 2026-12-17 — Cerrar dos avisos a la vez ya no deja una tarjeta fantasma (R-7b4c1e92, ciclo 287)

Corrección **R-7b4c1e92** (auditoría interna a partir del issue #136, reportado
por JesusQuijada34). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación: sólo el reacomodo de la bandeja de avisos.

- **Síntoma.** Con dos avisos cerrándose a la vez —dos «x» seguidas, o dos
  avisos con la misma duración que vencen juntos— uno de ellos se quedaba en la
  bandeja para siempre: invisible o a medio desvanecer, sin responder a la «x»
  y gastando uno de los cinco huecos. Medido con el manager real en offscreen:
  tras cerrar dos avisos quedaba uno en `manager.notifications` con
  `_closing = True`, `windowOpacity = 0.0` y su animación de salida en
  `Stopped`. Repetido, la bandeja se quedaba sin huecos y los avisos nuevos ya
  no aparecían.
- **Causa.** Al terminar el primer cierre, `_on_notification_closed()` reacomoda
  la pila y `_reposition_notifications()` arrancaba su animación de `pos` sobre
  **todas** las tarjetas visibles, incluida la que todavía estaba saliendo. Qt
  admite una sola animación por objeto y propiedad: arrancar el reacomodo
  detenía la animación de salida sin emitir `finished`, así que
  `_on_close_complete()` nunca corría y la tarjeta no se retiraba de la lista.
- **Solución.** El reacomodo se salta las tarjetas con `_closing` activo y
  conserva su sitio en la pila; el hueco se libera cuando la animación de salida
  termina y `_on_notification_closed()` vuelve a reacomodar. El bloque que
  detiene la animación de entrada sigue aplicándose a esas tarjetas.
- **Pruebas.** `tests/test_notification_close_race.py` (4 casos): dos cierres
  manuales, dos cierres automáticos por duración, la animación de salida sigue
  en `Running` tras un reacomodo y la bandeja recupera su capacidad. Los cuatro
  fallan con el código anterior. Suite de notificaciones: 91 casos en verde.
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas).

## 2026-12-17 — Ampliar un aviso ya no empuja la pila fuera de la pantalla (R-6a4e2d81, ciclo 286)

Corrección **R-6a4e2d81** (auditoría interna a partir del issue #136, reportado
por JesusQuijada34). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación: sólo el alto máximo de las tarjetas de la bandeja de avisos.

- **Síntoma.** Con tres avisos abiertos en un equipo de 1366x768, ampliar el
  mensaje de uno de ellos empujaba los de encima por fuera del borde superior.
  Medido con el manager real y una pantalla simulada: tras ampliar el aviso
  inferior, los otros dos quedaban en `y = -156` y `y = -333`; con el aviso
  intermedio, el superior acababa en `y = -123`. Dejaban de poder leerse y de
  poder cerrarse.
- **Causa.** `NotificationWidget._resize_to_content()` limitaba el alto de la
  tarjeta con el área útil completa, sin descontar el espacio que ya ocupa el
  resto de la pila. La tarjeta está anclada por su borde inferior y crece hacia
  arriba, así que `NotificationManager._reposition_notifications()` subía las
  demás hasta sacarlas de la pantalla. El límite de la bandeja sólo se
  comprobaba al mostrar un aviso nuevo, no al ampliar uno existente.
- **Solución.** La bandeja calcula el hueco libre de cada tarjeta
  (`_card_height_limit()`: área útil menos márgenes, contador y el alto real de
  las demás ventanas) y lo impone con `NotificationWidget.set_height_limit()`;
  la tarjeta recorta el mensaje a líneas completas dentro de ese límite. Además
  sólo se amplía un aviso a la vez: al abrir otro, `_before_expand()` pliega el
  que estaba abierto y refresca el límite con el hueco liberado.
- **Pruebas.** `tests/test_notification_stack_fit.py::TestExpandedCardKeepsTheStackInside`
  (5 casos, pantalla simulada de 1366x768): ampliar el aviso inferior o el
  intermedio mantiene todos dentro del margen superior, contraer restaura la
  altura corta, un aviso único sigue usando toda el área útil y abrir otro
  pliega el anterior. Tres fallan con el código anterior. Suite de
  notificaciones: 122 casos en verde.
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas).

## 2026-12-17 — El landing reutiliza la animación del avatar (R-2f8c6a71, ciclo 285)

Corrección **R-2f8c6a71** (auditoría interna, sin reporte externo; misma clase
de fuga que R-5d7a1c94, R-6f2b9d14, R-7a3c8e51, R-4b9e2d71 y R-8a1c5f36). No
cambia el motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`,
la ley de nombres ni el método de compilación: sólo los objetos que animan la
entrada del avatar al iniciar sesión.

- **Síntoma.** Cada inicio de sesión dejaba un `QGraphicsOpacityEffect` y un
  `QPropertyAnimation` vivos en el landing. Medido en offscreen, cinco inicios
  de sesión acumulaban cinco animaciones en un widget que no se destruye hasta
  cerrar la aplicación; en el equipo del reporte (Celeron N2805, 1,9 GB de RAM)
  cada renovación del perfil sumaba objetos sin liberar.
- **Causa.** `GitHubLoginLanding._animate_avatar_swap()` creaba un efecto y una
  animación nuevos en cada llamada, con el landing como **padre**, así que Qt
  conservaba el objeto C++ aunque la referencia de Python se sustituyera.
- **Solución.** El efecto y la animación se crean una sola vez
  (`_avatar_effect`, `_avatar_animation`) y se reutilizan: `stop()`, opacidad a
  0 y `start()`. El efecto queda instalado en el avatar, así que el fundido se
  repite sin recrear el objeto.
- **Pruebas.** `tests/test_landing_avatar_animation.py` (4 casos): cinco
  cambios de avatar no acumulan animaciones, se reutilizan la misma instancia y
  el mismo efecto, el avatar nuevo entra con opacidad 0 y termina en 1, y un
  perfil sin bytes conserva el isotipo por defecto. Tres fallan con el código
  anterior.
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas).

## 2026-12-16 — La titlebar inmersiva reutiliza su animación de deslizamiento (R-4b9e2d71, ciclo 284)

Corrección **R-4b9e2d71** (auditoría interna, sin reporte externo; misma clase
de fuga que R-5d7a1c94, R-6f2b9d14 y R-7a3c8e51). No cambia el motor, el
formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres
ni el método de compilación: sólo el objeto que anima la entrada y salida de la
titlebar en modo inmersivo.

- **Síntoma.** Cada vez que el puntero tocaba el borde superior en pantalla
  completa y luego abandonaba la barra, el controlador dejaba un
  `QPropertyAnimation` vivo. Medido en offscreen, diez ciclos de revelar y
  esconder acumulaban veinte animaciones (21 contando la del `enter()`) en una
  barra que no se destruye hasta cerrar la ventana.
- **Causa.** `ImmersiveTitleBar._slide()` creaba
  `QPropertyAnimation(widget, b"maximumHeight", widget)` en cada movimiento y
  conectaba un `lambda` nuevo a `finished`. El tercer argumento es el **padre**,
  así que Qt conserva el objeto C++ aunque `self._animation` se sustituya.
- **Solución.** Una sola animación creada la primera vez y reapuntada con
  `setTargetObject()`; el estado del movimiento vive en `_slide_widget` y
  `_slide_hidden`, y un único slot conectado a `finished` aplica el estado
  final. `stop()` antes de rearmar conserva la cancelación que ya evitaba que
  una animación obsoleta ocultara la barra recién revelada.
- **Pruebas.** `tests/test_immersive_titlebar_animation.py` (5 casos): cinco
  ciclos de revelar/esconder no acumulan animaciones (con el código anterior
  quedaban diez), se reutiliza la misma instancia, esconder deja la barra
  oculta, revelar restaura el alto completo y revelar a mitad del escondido
  mantiene la barra visible. Los dos de reutilización fallan con el código
  anterior.
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas).

## 2026-12-16 — El landing reutiliza sus animaciones de revelado, tarjeta y salida (R-8a1c5f36, ciclo 284)

Corrección **R-8a1c5f36** (auditoría interna, sin reporte externo; misma clase
de fuga que R-7a3c8e51 en el mismo widget). No cambia el motor, el formato
`.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el
método de compilación: sólo los objetos que animan la entrada del landing, la
expansión de la tarjeta al iniciar sesión y el fundido de salida.

- **Síntoma.** Cada inicio y cierre de sesión dejaba animaciones vivas en el
  landing, que no se destruye hasta cerrar la aplicación: el fundido de
  revelado, la expansión de la tarjeta y el fundido de salida se creaban de
  nuevo en cada intento.
- **Causa.** `reveal()`, `_expand_card()` y `_finish()` construían un
  `QPropertyAnimation` con el landing como padre en cada llamada; en `_finish()`
  el `lambda` conectado a `finished` capturaba además el perfil y la animación
  de ese intento.
- **Solución.** Una animación por papel creada la primera vez y reutilizada
  (`stop()`, nuevos valores y `start()`). La salida guarda el perfil pendiente
  en `_exit_profile` y un único slot `_on_exit_finished` emite `finished`, así
  que ya no hace falta `deleteLater()` y el perfil se emite una vez por ciclo.
  `reset_to_initial_state()` detiene la expansión en curso para que el ancho
  restaurado no compita con la animación.
- **Pruebas.** `tests/test_landing_entry_exit_animations.py` (9 casos): cinco
  revelados no acumulan animaciones y reutilizan la instancia; tres inicios de
  sesión reutilizan la animación de la tarjeta y el ancho termina expandido;
  reiniciar el landing detiene una expansión a media transición; tres salidas
  no acumulan animaciones y cada una emite su propio perfil; tres ciclos
  completos de inicio y cierre dejan como máximo tres animaciones (con el
  código anterior, cinco de estos casos fallan).
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas).

## 2026-12-16 — La navegación de Configuración reutiliza sus animaciones (R-6f2b9d14, ciclo 283)

Corrección **R-6f2b9d14** (auditoría interna, sin reporte externo; misma clase
de fuga que R-5d7a1c94 del issue #136). No cambia el motor, el formato
`.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el
método de compilación: sólo los objetos que animan el deslizamiento entre las
tarjetas y los detalles de Configuración.

- **Síntoma.** Abrir y cerrar un detalle de Configuración dejaba dos
  `QPropertyAnimation` vivas por transición. Medido en offscreen, cinco idas y
  vueltas acumulaban veinte animaciones en el navegador, que vive hasta cerrar
  la aplicación; en el equipo del reporte (Celeron N2805, 1,9 GB de RAM)
  recorrer la configuración varias veces acumulaba cientos de objetos.
- **Causa.** `SettingsNavigator._slide()` creaba
  `QPropertyAnimation(leaving, b"pos", self)` y
  `QPropertyAnimation(entering, b"pos", self)` en cada movimiento. El tercer
  argumento es el **padre**, así que Qt conserva el objeto C++ aunque
  `self._anim` se sustituya: cada transición añadía dos hijos que ya no se
  usaban.
- **Solución.** Una sola pareja de animaciones creada la primera vez y
  reapuntada con `setTargetObject()` a las páginas de cada movimiento; el cierre
  del deslizamiento pasa por un único slot que ejecuta el callback pendiente.
  `set_root()` detiene el deslizamiento en curso: antes su `finished` podía
  mover páginas que ya no estaban en la pila y dejaba `_busy` armado para
  siempre, bloqueando toda navegación posterior.
- **Pruebas.** `tests/test_settings_navigator_animation.py` (5 casos): cinco
  idas y vueltas no acumulan animaciones (con el código anterior quedaban 20
  objetos), se reutilizan las mismas instancias, el detalle termina en su sitio,
  la raíz vuelve a su sitio al retroceder y `set_root()` durante un
  deslizamiento desbloquea la navegación. Los tres primeros y el último fallan
  con el código anterior. Suite completa: `2680 passed, 1 skipped, 90 subtests`.
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas).

## 2026-12-16 — El landing reutiliza la animación del asistente lateral (R-7a3c8e51, ciclo 283)

Corrección **R-7a3c8e51** (auditoría interna, sin reporte externo; misma clase
de fuga que R-5d7a1c94 del issue #136). No cambia el motor, el formato
`.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el
método de compilación: sólo el objeto que anima el ancho de la fila del landing
de GitHub.

- **Síntoma.** Cada despliegue o pliegue del asistente lateral creaba un
  `QPropertyAnimation` nuevo. Medido en offscreen, seis gestos dejaban seis
  animaciones vivas en el landing, que no se destruye hasta cerrar la
  aplicación; alternar el panel mientras se espera el login acumulaba objetos
  sin liberar.
- **Causa.** `GitHubLoginLanding._animate_row()` construía
  `QPropertyAnimation(self.row, b"maximumWidth", self)` en cada gesto y
  sustituía `self._row_animation`. Con el landing como padre, Qt conserva el
  objeto C++ de la animación anterior aunque la referencia de Python cambie.
- **Solución.** La animación se crea una sola vez y se reutiliza: `stop()`,
  nuevos valores de inicio y fin, y `start()`. El callback de cierre (ocultar el
  panel al plegar) se guarda en `_row_on_finished` y lo ejecuta un único slot
  conectado a `finished`, así que detener la animación a media transición sigue
  sin ocultar un panel recién abierto.
- **Pruebas.** `tests/test_landing_animation_reuse.py` (4 casos): tres idas y
  vueltas no acumulan animaciones, se reutiliza la misma instancia, plegar
  oculta el panel al terminar y reabrir antes del final conserva el panel. Los
  dos primeros fallan con el código anterior. Suite completa: `2680 passed,
  1 skipped, 90 subtests`.
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas).

## 2026-12-16 — El aviso deja de cerrarse bajo el puntero (R-3c8e1a74, ciclo 282)

Corrección **R-3c8e1a74** (auditoría interna, sin reporte externo; relacionada
con el issue #136). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de compilación:
sólo el temporizador de cierre de la tarjeta de notificación.

- **Síntoma.** Al pasar el ratón por un aviso, su cierre automático no se
  detenía: el temporizador seguía contando, vencía a mitad del hover y
  `close_notification()` lo reprogramaba cada 500 ms mientras el puntero
  siguiera encima. Al apartar el ratón el aviso desaparecía en medio segundo,
  aunque su duración configurada fuera de cinco, y durante el hover la tarjeta
  despertaba el bucle de eventos dos veces por segundo en vez de una sola vez.
- **Causa.** `_arm_auto_close()` documenta que un aviso bajo el puntero no se
  programa, pero esa comprobación sólo se hacía al armar el temporizador.
  `NotificationWidget.enterEvent()` marcaba `is_hovered` sin detener el
  temporizador que ya estaba en marcha; el respaldo de `close_notification()`
  (rearmar 500 ms) sustituía entonces la duración original por ese grace.
- **Solución.** `enterEvent()` detiene `_close_timer` al entrar el puntero;
  `leaveEvent()` ya volvía a armarlo con la duración completa cuando estaba
  inactivo. El respaldo de `close_notification()` se conserva para el caso de
  que el plazo venza sin que Qt haya entregado el `enter` (ventana que aparece
  bajo un cursor quieto).
- **Pruebas.** `tests/test_notification_card_timers.py::TestHoverPausesAutoClose`
  (2 casos): el hover detiene el temporizador y, tras dejar vencer el plazo con
  el puntero encima, al salir se rearma con los 60 ms configurados y no con el
  grace de 500 ms. Ambos fallan con el código anterior. Suite de notificaciones
  (126 casos) en verde. Suite completa: `2671 passed, 1 skipped, 90 subtests`.
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas).

## 2026-12-16 — La bandeja reutiliza una animación por aviso al reacomodar (R-5d7a1c94, ciclo 281)

Corrección **R-5d7a1c94** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación: sólo el objeto que anima el reacomodo de
los avisos.

- **Síntoma.** Cada vez que un aviso se cerraba, se expandía o aparecía el
  contador de la bandeja, los avisos restantes se reacomodaban y la aplicación
  dejaba un `QPropertyAnimation` vivo por tarjeta y reacomodo. Medido en
  offscreen con dos avisos: diez reacomodos subían los objetos de la primera
  tarjeta de 3 a 13 y los de la segunda de 2 a 12; ninguno se liberaba hasta
  cerrar la tarjeta. En el equipo del reporte (Celeron N2805, 1,9 GB de RAM) una
  sesión con avisos acumulaba cientos de objetos.
- **Causa.** `NotificationManager._reposition_notifications()` creaba
  `QPropertyAnimation(notification, b"pos", notification)` en cada pasada y
  sobrescribía `notification._reposition_anim`. La tarjeta es el **padre** de la
  animación, así que Qt conserva el objeto C++ aunque la referencia de Python se
  sustituya: cada reacomodo añadía un hijo que ya no se usaba.
- **Solución.** La animación se crea una sola vez por tarjeta, se guarda en
  `_reposition_anim` y se reutiliza: `stop()`, nuevos valores de inicio y fin, y
  `start()`. Es el mismo patrón que ya usan `hover_animation`, `SidebarItem` y
  el distintivo del aviso para no destruir objetos de Qt en cada gesto.
- **Pruebas.** `tests/test_notification_reposition_animation.py` (3 casos): doce
  reacomodos seguidos no aumentan el número de animaciones de cada tarjeta, la
  instancia se reutiliza y el destino final sigue siendo la posición apilada.
  Los tres fallan con el código anterior. Suite de notificaciones completa (95
  casos) en verde. Suite completa: `2669 passed, 1 skipped, 90 subtests`.
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas).

## 2026-12-16 — El sidebar de `--shell-mode` se vuelve a desplegar (R-2c6f8d31, ciclo 280)

Corrección **R-2c6f8d31** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación: sólo la expansión del sidebar en un modo de
arranque.

- **Síntoma.** Al arrancar con `python packagemaker.py --shell-mode`, el botón de
  plegar el sidebar cambiaba el estado a «desplegado» y el icono, pero la barra
  seguía en 60 px: los rótulos de las páginas aparecían recortados dentro de una
  franja de iconos y el ancho sólo se recuperaba arrastrando el tirador.
  `--compact` desplegaba correctamente.
- **Causa.** `enterCompactShellMode()` plegaba la barra y después fijaba
  `sidebar_target_width = 60`. Ese atributo es justo el ancho al que
  `_apply_sidebar_state(False)` despliega el sidebar, así que el destino de la
  expansión era el mismo que el del plegado: la animación no movía nada y el
  estado quedaba incoherente con el ancho.
- **Solución.** El método sólo pliega; el ancho de expansión sigue siendo el
  guardado en `data/pm.data` (270 por defecto, entre 180 y 480 al arrastrar el
  tirador), igual que en `--compact`. El sidebar conserva así el ciclo
  plegar/desplegar completo en ambos modos.
- **Pruebas.** `tests/test_sidebar_shell_mode_expand.py` (3 casos): el modo shell
  conserva un ancho de expansión de usuario, el botón despliega hasta ese ancho
  (60 → 270) y `--compact` sigue desplegando. Los dos primeros fallan con el
  código anterior (`assert 60 > 60`); el tercero protege el modo que ya
  funcionaba. Verificado también con la ventana visible y la animación real
  (60 → 270 → 60). Suite completa: `2666 passed, 1 skipped, 90 subtests`.
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas).


## 2026-12-16 — `moonfix --project` explica la identidad que no puede deducir (R-7c3e5a82, ciclo 279)

Corrección **R-7c3e5a82** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación: sólo el error del CLI cuando MoonFix no
puede identificar el proyecto.

- **Síntoma.** Reparar con `python packagemaker.py moonfix --project <carpeta>
  --headless` una carpeta que había perdido `details.xml` y cuyo nombre no sigue
  la ley canónica terminaba con un traceback
  (`AttributeError: 'NoneType' object has no attribute 'strip'` en
  `build_variables()`) en lugar de decir qué dato faltaba.
- **Causa.** Sin `details.xml`, el handler toma publisher, app y versión del
  nombre de la carpeta con `parse_project_folder()`. Si el nombre no es canónico
  devuelve `None` y `app_id`/`name` se quedaban en `None`; la plantilla llamaba
  a `name.strip()` y el proceso moría. La carpeta canónica y el uso de
  `--shortname`/`--publisher` sí funcionaban, así que el fallo sólo aparecía en
  el caso que MoonFix debe rescatar: proyecto dañado y renombrado.
- **Solución.** Antes de reparar, si no hay `app_id` se imprime
  `cli.err_moonfix_unknown_identity` —indica que falta `details.xml` y que la
  carpeta no sigue la ley de nombres, y pide `--publisher`/`--shortname`— y se
  sale con código 1. La clave se añadió a `tools/translations_cli.py` y a los 14
  catálogos con `python -m tools.generate_lang_files`.
- **Pruebas.** `tests/test_moonfix_unknown_identity.py` (3 casos): la carpeta no
  canónica sin identidad sale con código 1 y un mensaje claro (sin traceback y
  sin crear `details.xml`); con `--shortname`/`--publisher` sí se repara; y la
  carpeta canónica sigue reparándose sin banderas. El primer caso falla con el
  código anterior. Suite completa: `2663 passed, 1 skipped, 90 subtests` (10:20).
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas).


## 2026-12-16 — MoonFix deja de reescribir un `details.xml` sano (R-8a4c2f61, ciclo 279)

Corrección **R-8a4c2f61** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación: sólo la reparación de proyectos.

- **Síntoma.** `python packagemaker.py moonfix --project <carpeta> --headless`
  respondía «Archivos reparados/restaurados: 1 — details.xml» sobre un proyecto
  recién creado y sin ningún daño. Además, si el autor había añadido etiquetas
  propias al `details.xml` (`homepage`, `email`…), desaparecían al reparar, y el
  `mtime` del archivo pasaba a ser el de la reparación.
- **Causa.** `repair_project_from_templates()` regeneraba `details.xml` desde la
  plantilla y lo añadía siempre a la lista de reparados, sin comparar con el
  contenido existente. La plantilla sólo escribe los campos canónicos, así que
  cualquier etiqueta ajena se perdía. Como `locate_project()` ordena por el
  `mtime` de `details.xml` para elegir el proyecto más reciente, reparar un
  proyecto antiguo lo convertía en el candidato del siguiente `compile`.
- **Solución.** `render_details_xml()` compone el XML, conserva las etiquetas que
  la plantilla no conoce y lo formatea sin escribir. La reparación compara ese
  resultado con el archivo actual y sólo lo sustituye —y lo informa— cuando el
  contenido cambia; un proyecto sano queda intacto, conserva su `mtime` y sus
  metadatos propios, y la identidad equivocada se sigue corrigiendo.
- **Pruebas.** `tests/test_moonfix_details_preservation.py` (5 casos): un
  proyecto sano no se reporta como reparado y conserva contenido y `mtime`; las
  etiquetas propias sobreviven a la reparación; una identidad equivocada se
  corrige sin perderlas; un `details.xml` ausente se reconstruye y se informa; y
  reparar el proyecto antiguo no lo convierte en el «más reciente» de
  `locate_project()`. Cuatro de los cinco fallan con el código anterior (el del
  `details.xml` ausente ya pasaba); el de recencia falla porque la reparación
  actualizaba el `mtime`. Suite completa: `2663 passed, 1 skipped, 90 subtests`
  (10:20).
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas).


## 2026-12-16 — `compile` y `moonfix` localizan el proyecto sin inventar la identidad (R-7d4c1e92, ciclo 278)

Corrección **R-7d4c1e92** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación: sólo la identidad con la que el CLI busca
un proyecto existente.

- **Síntoma.** `python packagemaker.py compile --shortname demo-uno --headless`
  fallaba con «the following arguments are required: --name» aunque el handler
  nunca usa el nombre visible: los metadatos salen del `details.xml`. Y
  `compile --shortname demo-uno` (sin `--publisher`) o `moonfix --shortname
  demo-uno` terminaban con «No se encontró proyecto que coincida con
  Unknown.demo-uno», aunque el proyecto estaba en la carpeta base. En el
  `create` del mismo CLI el `--author` vale `Unknown` por defecto, así que el
  usuario copiaba ese flujo y el proyecto quedaba invisible para el build.
- **Causa.** Dos valores de `create` se colaban en la búsqueda: `--author`
  (cuyo valor por defecto `Unknown` se usaba como publisher) y `--name`
  (obligatorio aunque `compile` localiza por `--shortname`). Además, con
  publisher ausente el handler caía a `influent`, que tampoco identifica el
  proyecto.
- **Solución.** `_identity_hints()` devuelve publisher y app con `None` en los
  datos que el usuario no escribió, y `locate_project()` ignora esos campos.
  `--author` sigue sirviendo de publisher cuando se escribe (create lo usa así
  por defecto), pero su valor de reserva ya no inventa una identidad. `--name`
  pasa a ser opcional en `compile` y `--author` deja de tener `Unknown` como
  valor por defecto en `compile` y `moonfix`. El aviso de «no se encontró»
  muestra la identidad real buscada (`nope`, `Wrong.demo-uno`) en vez de
  `Unknown.<app>`. MoonFix usa el publisher de la ley de nombres (`Influent`)
  sólo si el proyecto no lo declara en ningún sitio, en vez de pasar `None`.
- **Pruebas.** `tests/test_cli_compile_identity.py` (8 casos): el parser acepta
  `compile` sin `--name` y sin autor por defecto, `_identity_hints()` ignora el
  autor ausente y respeta el escrito, y dos pruebas de extremo a extremo
  —compilar un proyecto real con `zipapp` sin publisher ni nombre, y reparar con
  MoonFix un proyecto con `config/settings.json` ilegible— fallan con el código
  anterior («Unknown.demo») y pasan con la corrección. Suite completa: 2655
  pasan, 1 omitida, 90 subtests; `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas). Documentado en
  `.agents/skills/cli/SKILL.md` y `README.md`.


## 2026-12-16 — `moonfix --project` repara sin repetir la identidad del proyecto (R-5b3e8d21, ciclo 277)

Corrección **R-5b3e8d21** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación: sólo la interfaz del subcomando de
reparación.

- **Síntoma.** `python packagemaker.py moonfix --project <carpeta> --headless`
  terminaba con código 2 y «the following arguments are required: --name,
  --shortname» antes de reparar nada. La vía documentada en R-6e2f1a83 —señalar
  la carpeta y dejar que la identidad salga del nombre canónico— no se podía
  usar desde el CLI, así que reparar un proyecto que había perdido
  `details.xml` obligaba a recordar publisher, app y versión.
- **Causa.** El subparser `moonfix`/`repair` declaraba `--name` y `--shortname`
  como `required=True`, pero el handler ya los trataba como respaldo:
  `project_source.get('name') or project_path.name` y, sin `details.xml`,
  `ProjectNameFormatter.parse_project_folder()` aporta publisher, app, versión y
  plataforma. Con `--project` la búsqueda ni siquiera usa esos campos.
- **Solución.** Los dos argumentos pasan a ser opcionales. Si no hay ni
  `--project` ni identidad, el handler avisa con la clave nueva
  `cli.err_moonfix_identity` (12 idiomas) en vez de buscar «influent.» en la
  carpeta base. El flujo clásico con `--shortname` en la carpeta base sigue
  igual, y la TUI no cambia porque ya pasa la identidad y la ruta.
- **Pruebas.** `tests/test_moonfix_cli_project_only.py` (5 casos): el parser
  acepta `--project` sin identidad (falla con el código anterior), los flags
  siguen funcionando, la reparación real reconstruye `details.xml` y
  `config/settings.json` desde el nombre canónico con sólo la ruta, el aviso sin
  ruta ni identidad sale con código 1, y el flujo clásico por carpeta base sigue
  reparando. Suite completa: 2647 pasan, 1 omitida, 90 subtests; `pyflakes` y
  `py_compile` limpios.
- **Cierre.** Publicado en `main`; no requiere observación (resultado
  determinista y cubierto por pruebas).


## 2026-12-16 — El proyecto creado desde el CLI ya trae el icono del updater (R-4a7d2c19, ciclo 276)

Corrección **R-4a7d2c19** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación: sólo completa los recursos del proyecto
creado desde consola.

- **Síntoma.** Todo proyecto creado con `packagemaker.py create` (y con el
  asistente de la TUI, que delega en el CLI) aparecía como dañado en MoonFix.
  `check_project_issues()` devolvía `missing_icon_updater` —una incidencia que
  por sí sola abre el asistente de reparación— y pedía subir un pack de iconos
  a un proyecto recién creado y sano.
- **Causa.** La página Crear copia `app/updater-icon.ico` desde los recursos de
  la instalación, pero el CLI sólo copiaba `app/app-icon.ico`. El diagnóstico
  exige el icono del updater porque `updater.py` lo usa para su ventana.
- **Solución.** `_bundled_app_asset(name)` generaliza la búsqueda del recurso en
  las raíces de la instalación (repositorio, bundle congelado y ejecutable) y el
  CLI copia también `app/updater-icon.ico` al proyecto, igual que la GUI.
- **Pruebas.** `tests/test_cli_create_assets.py`: dos casos que crean un
  proyecto real con `handle_cli_action("create_project", headless=True)` y
  comprueban que el icono del updater existe y que
  `check_project_issues()` devuelve `[]`. Ambos fallan con el código anterior
  (el diagnóstico reportaba `missing_icon_updater`) y pasan con el arreglo.
- **Cierre.** Publicado en `main`; no requiere observación en Linux.


## 2026-12-16 — El removedor `.asksome` y la reinstalación reintentan bloqueos (R-8f2c4d61, ciclo 275)

Corrección **R-8f2c4d61** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.asksome`, la API de instalación, la ley de nombres ni el
método de compilación: sólo el reintento al borrar el árbol instalado.

- **Síntoma.** Con un fichero bloqueado un instante —antivirus, explorador de
  Windows o la propia aplicación recién cerrada—, el removedor autónomo
  (`removeme.py`/`removeme.exe`) se rendía al primer intento: salía con código 1
  y dejaba la instalación a medias, con los accesos directos ya borrados.
  Reinstalar el mismo `.asksome` sobre esa carpeta fallaba con «No se pudo
  preparar el destino de instalación … [Errno 13]». El mismo bloqueo de un
  instante ya se reintentaba en la desinstalación del CLI (`remove_tree`), pero
  no en estas dos rutas.
- **Causa.** `install_asksome()` borraba el destino con `shutil.rmtree()` directo
  en vez de `lib.file_ops.remove_tree()`, y la plantilla del removedor autónomo
  llamaba `shutil.rmtree()` una sola vez. La plantilla no puede importar `lib`,
  así que no heredaba el reintento ni la retirada del bit de sólo lectura.
- **Solución.** La reinstalación usa `remove_tree()` y, si el árbol no se puede
  liberar, informa con `AsksomeInstallError`. La plantilla incorpora su propio
  `_remove_tree()` autocontenido (sólo stdlib): reintenta ocho veces con espera
  creciente ante `WinError 5/32/33` y `EBUSY`/`ETXTBSY`/`EACCES`/`EPERM`, y
  retira el bit de sólo lectura antes de reintentar cada entrada.
- **Pruebas.** `tests/test_mexf_asksome.py`: dos casos nuevos con inyección de
  un `PermissionError` transitorio en `shutil.rmtree` (reinstalación y removedor
  generado). Ambos fallan con el código anterior (el removedor sale con 1 y deja
  la carpeta; la reinstalación lanza `AsksomeInstallError`) y pasan con el
  arreglo.
- **Documentación.** `docs/bugs_en_observacion.md` anota la confirmación
  pendiente en un equipo Windows con la aplicación abierta durante la
  desinstalación.
- **Cierre.** Publicado en `main`; no requiere observación en Linux.


## 2026-12-15 — La descripción del aviso empieza en el borde inferior del icono (R-8e3c1f52, issue #136, ciclo 274)

Corrección de la tarjeta de notificaciones (issue #136). No cambia el motor, el
formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni
el método de compilación.

- **Síntoma.** En equipos cuya fuente de interfaz es más alta que el icono de
  32 px, el icono quedaba centrado en una línea de cabecera cada vez más alta y
  la descripción empezaba **por debajo** de su borde inferior. Medido en
  offscreen con la métrica del título a 30, 35, 40 y 46 px, el hueco crecía de
  4 a 20 px: el texto parecía descolgado del icono, que es lo que describe el
  reporte.
- **Causa.** `icon_label` se alineaba al centro de una caja de alto
  `max(ICON_SIZE, metrics.height() + TEXT_SPACING)` mientras la descripción
  empezaba en el borde inferior de esa caja. El icono se quedaba arriba y el
  hueco aumentaba con la tipografía del sistema.
- **Solución.** El icono se apoya en el borde inferior de la línea
  (`AlignHCenter | AlignBottom`) y el título hace lo mismo
  (`AlignLeft | AlignBottom`), así que la descripción empieza exactamente donde
  termina el icono dibujado, sea cual sea la métrica de la fuente. El
  distintivo del tipo sigue al icono hasta su esquina inferior derecha
  (`vertical_shift = header - ICON_SIZE`). Con la fuente por defecto la
  geometría no cambia.
- **Pruebas.** `tests/test_notification_card_redesign.py`: tres casos nuevos
  (26, 34 y 40 px) que comprueban la alineación inferior y que la descripción
  empieza en el borde del icono; el caso del distintivo se parametriza también
  a 40 px. Los tres casos nuevos fallan con la alineación anterior.
- **Documentación.** `docs/bugs_en_observacion.md` sigue la confirmación en el
  equipo del reporte.
- **Cierre.** Publicado en `main`. Queda en observación hasta el **2026-12-18**:
  si en el Windows del reporte el icono y el texto siguen en líneas distintas,
  hace falta una captura para descartar otra causa (escala de pantalla o una
  versión anterior a este commit).


## 2026-12-15 — `--verify` comprueba integridad y firma de un `.iflapp` (ciclo 273)

Mejora del CLI headless (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación: sólo expone lo que ya existía.

- **Síntoma.** `IflappReader.verify()` y `verify_iflapp()` verificaban digest y
  firma, pero el CLI no los ofrecía. Para saber si un paquete recibido estaba
  manipulado había que instalarlo o escribir código; `--inspect` lee la cabecera
  y la muestra aunque el archivo no cuadre, y el README afirmaba que también
  comprobaba la firma.
- **Solución.** Dos acciones nuevas, `--verify <archivo>` y `--verify-json`,
  registradas como headless en `main()`. `PackageInspectHelper.verify()` llama a
  `verify_iflapp()`, imprime la identidad, el formato y el resultado
  (`[OK] Firma e integridad verificadas: …`) y devuelve `False` —código de salida
  1— con el motivo real cuando el payload, el icono, `details.xml` o la firma no
  coinciden. En modo JSON el documento va a stdout y los errores a stderr, igual
  que `--inspect-json`. El mensaje de ruta ausente es propio (`--verify`), y
  `--verify-json` sin `--verify` es un error de uso en vez de abrir la GUI.
- **Pruebas.** `tests/test_cli_verify.py` (16 casos): paquete válido, cifrado con
  contraseña, JSON parseable, payload/icono/`details.xml` manipulados, archivo
  inexistente, archivo que no es contenedor, ruta ausente, que no escribe nada
  junto al paquete, salida en inglés y la resolución de la acción y de sus
  modificadores. Se añade `verify_iflapp` a la guarda de acciones headless y
  `--verify-json` a la de modificadores huérfanos.
- **Documentación.** `README.md` separa «verificar» de «inspeccionar» (antes
  atribuía la comprobación de firma a `--inspect`), `AGENTS.md` y la skill `cli`
  listan la acción.
- **Cierre.** Publicado en `main`. No requiere observación: el resultado depende
  sólo del contenido del archivo.

## 2026-12-15 — El rechazo de un `.mexf` dice qué falta (R-5f8c2a71, ciclo 272)

Corrección **R-5f8c2a71** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres, el método de compilación ni qué documentos se aceptan: sólo el mensaje
del rechazo.

- **Síntoma.** Al editar un `.mexf` a mano, cualquier error daba el mismo texto:
  «Formato .mexf desconocido; se esperaba YAML v1 o JSON legacy». Un YAML con
  una lista sin cerrar, uno al que le faltaba `version: 1`, otro con
  `version: '1'` entre comillas y un archivo vacío eran indistinguibles, así que
  no había forma de saber qué corregir. El mensaje salía igual en
  `--shell-plan`, `--compile-mexf` y `--debug-mexf`.
- **Causa.** `_classify_mexf_text()` devuelve sólo la etiqueta
  (`yaml-v1`/`legacy-json`/`unknown`) y `parse_mexf()` lanzaba un texto fijo
  cuando no era `yaml-v1`; el motivo real —el error de PyYAML o la clave que
  faltaba— se descartaba.
- **Solución.** `lib/mexf_parser._describe_unknown_format()` vuelve a leer el
  documento y nombra el problema: línea y columna del YAML no válido, documento
  vacío, raíz que no es un objeto, `format` ausente o distinto de `mexf`,
  `version` ausente, entre comillas (texto en vez de número) o con otro valor.
  El prefijo «Formato .mexf desconocido» se conserva para no romper los
  mensajes ya conocidos, y el rechazo sigue siendo el mismo.
- **Pruebas.** `tests/test_mexf_parser_diagnostics.py` (9 casos): los siete
  motivos, que un documento válido sigue parseándose y que el compilador
  propaga el motivo como `MexfCompileError` sin traceback.
- **Documentación.** `docs/plan_mexf_asksome.md` (Fase 1) recuerda que todo
  `.mexf` necesita `format: mexf` y `version: 1` sin comillas.
- **Cierre.** Publicado en `main`. No requiere observación: la condición depende
  sólo del contenido del archivo.

## 2026-12-15 — `PM_STARTUP_PROFILE=1` vuelca el perfil del arranque (issues #131/#134, ciclo 271)

Mejora de diagnóstico (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres, el método de compilación ni el tiempo de arranque.

- **Síntoma.** Los issues #131 y #134 siguen abiertos esperando el perfil del
  arranque en el equipo del reporte, y el acuse de #134 pide ejecutar
  `PM_STARTUP_PROFILE=1`; esa variable no existía. La aplicación sólo hablaba
  del arranque cuando ya había decidido que había tirones (y con el envío
  automático activo), así que el dato que desbloquea el análisis no se podía
  obtener.
- **Solución.** `lib/startup_timing.py` expone `profile_requested()` (acepta
  `1`, `yes`, `on`; ignora vacío, `0`, `false`, `no` y `off`) y
  `format_startup_profile()`, que imprime la espera mínima del splash, el
  tiempo real hasta la interfaz lista, todas las fases de la más lenta a la más
  rápida y el total medido, en el mismo orden que el cuerpo del issue.
  `main()` lo vuelca a **stderr** al cerrar el splash para no contaminar el
  stdout del CLI ni las salidas JSON.
- **Pruebas.** `tests/test_startup_timing.py::TestStartupProfileDump` (4 casos):
  la variable está apagada por defecto y acepta `1`/`yes`; el volcado incluye
  cabecera, espera mínima, tiempo hasta la interfaz y las fases ordenadas de
  mayor a menor; sin `ready` se omite esa línea. Verificado además arrancando
  la GUI en offscreen con `PM_STARTUP_PROFILE=1`: imprime el perfil completo.
- **Cierre.** Publicado en `main`. Con esto #131/#134 se pueden diagnosticar en
  la máquina del reporte con
  `PM_STARTUP_PROFILE=1 python packagemaker.py` (consola) y adjuntar la salida.

## 2026-12-15 — MoonFix reconstruye `config/settings.json` cuando está corrupto (R-4a8c1e07, ciclo 271)

Corrección **R-4a8c1e07** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación: sólo qué archivos reescribe la reparación.

- **Síntoma.** Después de «reparar» un proyecto, el build seguía abortando con
  `No se pudo leer config/settings.json: Expecting property name enclosed in
  double quotes…` y el archivo seguía truncado en disco.
- **Causa.** `repair_project_from_templates()` sólo escribía los archivos
  **ausentes** (`if not out_path.exists()`). Un `config/settings.json` cortado
  por un apagón o editado a mano existe, así que la reparación lo dejaba como
  estaba y el build lo rechazaba; el propio diálogo de MoonFix ofrece
  «Actualizar configuración» y no la arreglaba.
- **Solución.** La reparación trata como ausente el JSON que no se puede leer
  como objeto (`_json_object_readable()`: `json.loads` con `utf-8-sig` y raíz
  de tipo `dict`) y lo reconstruye desde la plantilla. Un
  `config/settings.json` válido se respeta tal cual, incluidas las claves
  propias del usuario (`build.scripts`, `.env`).
- **Pruebas.** `tests/test_moonfix_damaged_metadata.py` (3 casos): un JSON
  truncado se reconstruye y vuelve a ser un objeto; un JSON válido con claves
  propias no se toca ni aparece en la lista de reparados; una lista en la raíz
  también se reconstruye. Verificado además de extremo a extremo reparando un
  proyecto dañado y compilándolo con `zipapp` hasta el `.iflapp`.
- **Cierre.** Publicado en `main`. No requiere observación en el equipo de
  desarrollo: la condición depende sólo del contenido del archivo.

## 2026-12-15 — MoonFix repara un proyecto que perdió `details.xml` (R-6e2f1a83, ciclo 271)

Corrección **R-6e2f1a83** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación: sólo la validación previa del CLI de
MoonFix.

- **Síntoma.** `packagemaker.py repair --project <carpeta> --headless` (y el
  mismo comando que lanza la TUI desde «MoonFix») se negaba a reparar un
  proyecto con `[ERROR] La ruta especificada no es un proyecto válido (falta
  details.xml o no se puede leer)`, dejando al usuario sin forma de recuperar
  justo el archivo que MoonFix tiene que reconstruir.
- **Causa.** La rama de `--project` de `lib/cliHandler.py` exigía
  `details.xml` antes de reparar, aunque el resto de la función ya contemplaba
  su ausencia (parseo opcional, aviso de metadatos ilegibles) y
  `repair_project_from_templates()` siempre reescribe `details.xml` desde la
  plantilla. La interfaz gráfica (`_ejecutarMoonFix`) sí reparaba sin él: sólo
  el CLI se quedaba bloqueado, y con él la TUI, que construye la llamada con
  los valores por defecto cuando `details.xml` no se puede leer.
- **Solución.** `--project` exige ahora que la carpeta exista y que sea un
  proyecto: basta `details.xml` **o** el nombre canónico de la carpeta **o**
  cualquiera de los archivos obligatorios (`version.res`, `autorun`,
  `autorun.bat`, `updater.py`, `.storedetail`, `config/settings.json`). Una
  carpeta vacía se sigue rechazando con el mismo mensaje. Sin `details.xml`, la
  identidad se toma del nombre canónico (`parse_project_folder()`), con los
  argumentos del CLI como respaldo, de modo que publisher, app, versión,
  plataforma y marca temporal siguen coincidiendo con la carpeta.
- **Pruebas.** `tests/test_maintenance_cli_regressions.py::MoonFixMissingDetailsTests`
  (2 casos): un proyecto canónico sin `details.xml` se repara y recupera
  publisher/app/plataforma y la marca temporal del nombre; un proyecto con
  nombre no canónico se repara con los metadatos del CLI. El caso existente de
  carpeta vacía sigue pasando. Verificado además de extremo a extremo: reparar
  el proyecto dañado y compilarlo con el backend `zipapp` hasta el `.iflapp`.
- **Cierre.** Publicado en `main`. No requiere observación en el equipo de
  desarrollo; el flujo gráfico no cambia.

## 2026-12-15 — El actualizador vuelve a sincronizar las plantillas en su carpeta real (R-5c3e9a17, ciclo 270)

Corrección **R-5c3e9a17** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación: sólo la copia de plantillas que hace el
actualizador al terminar de aplicar una actualización.

- **Síntoma.** Tras aplicar una actualización, la aplicación seguía creando
  proyectos con las plantillas viejas y, en una instalación desde el código
  fuente, aparecía una carpeta `lib/src/templates` con una copia completa de las
  plantillas, junto a la real `src/templates`, que no se tocaba.
- **Causa.** `lib/coreUpdater/installer.py` calculaba el destino subiendo dos
  niveles desde `lib/coreUpdater/installer.py`, lo que deja en `lib/` y produce
  `lib/src/templates`; la raíz que lee `lib/makeselfEngine/templates.py` está
  tres niveles arriba. Además `sync_templates_to_local()` copiaba «sólo si el
  archivo de la actualización es más nuevo» comparando `st_mtime`: el ZIP del
  parche conserva la fecha del equipo que lo generó, así que una plantilla
  **cambiada** con fecha anterior a la instalada se descartaba en silencio y se
  informaba «Plantillas ya actualizadas».
- **Solución.** En modo código fuente el destino se delega en
  `lib.makeselfEngine.templates.get_templates_root()`, la misma autoridad que
  usa la creación de proyectos, de modo que ambos no puedan volver a divergir;
  el modo congelado conserva su ruta (`_MEIPASS` o carpeta del ejecutable). La
  sincronización copia lo que falta y lo que cambió comparando **contenido**
  (`_same_content()`: tamaño y bytes), no la fecha. La fecha del archivo destino
  tampoco se reescribe cuando el contenido ya coincide.
- **Pruebas.** `tests/test_updater_template_sync.py` (7 casos): el destino del
  código fuente es la raíz del motor y no `lib/src`; los dos caminos congelados
  (`_MEIPASS` y carpeta del ejecutable); una plantilla cambiada con fecha más
  antigua se sincroniza; una idéntica no se vuelve a copiar ni cambia su fecha;
  una plantilla nueva conserva su ruta relativa dentro de `lib/`; y un árbol de
  actualización sin plantillas se informa como fallo. Los dos primeros casos de
  regresión fallan con el código anterior.
- **Cierre.** Publicado en `main`. Queda por confirmar en un equipo Windows que
  la sincronización toca `src/templates` junto al ejecutable; el orden de
  lectura de plantillas en un paquete congelado (`_MEIPASS` primero) no cambia
  en este ciclo. La carpeta `lib/src/templates` que dejaron las actualizaciones
  anteriores no se borra sola: es una copia inerte que el usuario puede eliminar
  a mano, y el actualizador no toca archivos que no haya creado en ese ciclo.

## 2026-12-15 — La instalación gráfica de `.iflapp` ejecuta su bucle de eventos y muestra el splash (R-8d2f6c41, ciclo 269)

Corrección **R-8d2f6c41** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación: sólo la ruta gráfica del actualizador.

- **Síntoma.** `updater.py --install paquete.iflapp` (sin `--silent`) mostraba la
  ventana del instalador y terminaba en el acto con código 0: el paquete no se
  instalaba y el destino seguía sin existir. En el log aparecía además
  `[Splash Error] InmersiveSplash.__init__() got an unexpected keyword argument
  'brand'`, así que el splash del actualizador nunca llegaba a verse.
- **Causa.** `install_iflapp()` creaba la `QApplication` y la ventana, pero
  dejaba el `app.exec()` detrás de `if not QApplication.instance():`. La
  instancia se acababa de crear unas líneas antes, así que la condición era
  siempre falsa: la función devolvía `(True, "Ventana mostrada")` sin esperar al
  hilo que instala y `updater.py` salía con 0. En los tres caminos gráficos
  (`install_iflapp`, `_update_from_exe`, `_update_from_iflapp`) el splash se
  construía con `brand`/`tagline`/`accent`/`icon_path`/`duration`, que
  `InmersiveSplash` no acepta, se mostraba con `show()` en vez de `launch()`
  —la interfaz se construye ahí— y se cerraba con `finish()`, método que
  tampoco existe.
- **Solución.** `lib/coreUpdater/installer.py` gana `_start_splash()`, que crea
  el splash con `title`/`subtitle`, lo lanza con `launch()` y devuelve `None`
  si Leviathan no está o falla. `install_iflapp()` corre el bucle de eventos
  sólo cuando creó la `QApplication` (no anida uno nuevo sobre una ventana
  ajena), espera el resultado real de la ventana y devuelve
  `(False, updater.install_cancelled)` si se cierra antes de terminar; los otros
  dos caminos usan el mismo helper y cierran el splash con `close()`. La clave
  `updater.install_cancelled` se añade a los 14 catálogos.
- **Pruebas.** `tests/test_updater_gui_install.py` (5 casos): el bucle se
  ejecuta una vez y devuelve el resultado de la ventana, un fallo de instalación
  se propaga, un cierre sin resultado no se anuncia como éxito, no se anida un
  segundo bucle sobre una `QApplication` existente y el splash usa la firma real
  del framework. Los cuatro primeros fallan con el código anterior.
  `tests/test_updater_windows_i18n.py` pasa a comprobar `subtitle` (la clave que
  usa el splash de verdad) en vez de `tagline`. Verificación manual:
  `QT_QPA_PLATFORM=offscreen python updater.py --install demo.iflapp --target
  out` crea `out/` con el contenido del paquete; antes no creaba nada.
- **Cierre.** Publicado en `main`. No requiere observación: el arranque del
  bucle y el reparto del resultado son deterministas y el modo `--silent`, que
  es el que usan los paquetes, no cambia. Queda por confirmar en un equipo
  Windows que la ventana se cierra sola tras instalar (lo hace 2 s después del
  éxito por `QTimer`), igual que ya se comportaba el código previsto.

## 2026-12-15 — Un nombre o un autor con `&`, `<` o comillas deja de romper los metadatos del proyecto (R-6c9e2a84, ciclo 268)

Corrección **R-6c9e2a84** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación: sólo cómo se escriben los metadatos del
proyecto.

- **Síntoma.** Un proyecto creado con un nombre o un autor que llevan `&`, `<`,
  `>` o comillas —«Rock & Roll», «Smith & Sons», «Ana "La Jefa"»— se informaba
  como creado, pero **no tenía `details.xml`**: el archivo obligatorio de la
  estructura nunca llegaba al disco. `config/settings.json` quedaba con JSON
  inválido y `version.res` con cadenas desbalanceadas, así que el build y la
  ficha del proyecto fallaban después con un error confuso.
- **Causa.** `render_template()` sustituía los valores del usuario tal cual en
  todas las plantillas. En `project/details.xml.template` un `&` o un `<`
  producía un XML mal formado, `save_pretty_xml_from_string()` sólo imprimía
  `[template_engine] Error formateando XML` y devolvía `False`, y
  `create_project_from_templates()` añadía `details.xml` a la lista de archivos
  creados sin mirar el resultado. En `config/settings.json.template` y en
  `project/version.res.template` las comillas del autor rompían el literal JSON
  y la cadena de recurso.
- **Solución.** `render_template()` y `write_template()` aceptan el formato de
  salida (`escape="xml"|"json"|"rc"`) y escapan cada valor con su formato antes
  de sustituirlo: `html.escape` para `details.xml`, `json.dumps` para
  `settings.json` y el escape de cadenas de `.rc` (`\"`, `\\`) para
  `version.res`. Las dos tablas de plantillas —creación y reparación— llevan el
  formato de cada archivo, y `lib/projectFactory.create_version_res()` usa el
  mismo escape. Además, si `details.xml` no se puede escribir, la creación y la
  reparación lanzan `OSError` en vez de devolver un proyecto incompleto como si
  hubiera ido bien.
- **Pruebas.** `tests/test_template_metadata_escaping.py` (7 casos): los campos
  de `details.xml` vuelven exactos con `&`, `<`, `>` y comillas; el `&` se
  escribe como `&amp;`; la reparación conserva los metadatos escapados; una
  escritura fallida de `details.xml` lanza `OSError`; `settings.json` sigue
  siendo JSON válido con comillas y barras invertidas en el autor; y todas las
  cadenas de `version.res` (creación y `projectFactory`) quedan con las comillas
  interiores escapadas. Los siete fallan con el código anterior. Suite completa:
  2588 pasan, 1 omitida, 89 subtests; `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main`. No requiere observación: el escape por
  formato es determinista y con los caracteres habituales el resultado es
  idéntico al anterior. Se archiva además **R-9f2b7c41** (el reinicio tras un
  parche espera al build), cuyo periodo de observación venció hoy sin reportes
  de reaparición; la confirmación en Windows sigue sin evidencia y así queda
  anotado en `docs/bugs_en_observacion.md`.

## 2026-12-15 — La tarjeta de aviso mantiene el título en la línea del icono con cualquier tipografía (R-3d8a1f62, ciclo 267)

Corrección **R-3d8a1f62** (auditoría interna del reporte #136 de
JesusQuijada34). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación: sólo el alto de la línea de cabecera de la tarjeta de aviso.

- **Síntoma.** El reporte del issue #136 insiste en que, en su Windows, el
  icono queda arriba y el texto más abajo, con la descripción separada del
  borde inferior del icono. En un render offscreen con la tipografía del
  proyecto la tarjeta sale bien, así que la diferencia está en la fuente del
  equipo, no en la posición de los widgets.
- **Causa.** El alto de la línea que comparten icono y título era una
  constante (`TITLE_HEIGHT = ICON_SIZE - TEXT_SPACING` = 26 px) y el título
  sólo crecía por encima de ella con
  `max(TITLE_HEIGHT, fontMetrics().height())`. En una máquina cuya fuente de
  interfaz mide más de 26 px, el título ocupaba una línea más alta que el
  icono —que seguía anclado arriba— y la descripción empezaba por debajo del
  borde inferior del icono: exactamente el «icono arriba, texto abajo» del
  reporte. Con 30 px de métrica el mensaje se iba 4 px por debajo; con una
  fuente mayor la separación crece.
- **Solución.** `NotificationWidget._header_height()` calcula la línea desde
  la métrica real de la fuente del título
  (`max(ICON_SIZE, métrica + TEXT_SPACING)`). El icono se centra en esa línea
  (el distintivo SVG lo acompaña) y el título ocupa `línea - TEXT_SPACING`, de
  modo que la descripción vuelve a empezar justo en el borde inferior del
  icono. Con la tipografía por defecto el resultado es idéntico al anterior
  (línea de 32 px, título de 26 px, descripción en el borde del icono).
- **Pruebas.** `tests/test_notification_card_redesign.py::TestHeaderLineFollowsTheTitleFont`
  (3 casos): la línea por defecto sigue siendo el icono, con una fuente de
  título de 26 px la línea crece y la descripción queda en el borde inferior
  del icono sin recortar el título, y el distintivo sigue dentro de la caja del
  icono. El caso de la fuente alta falla con el código anterior. Suite
  completa: 2581 pasan, 1 omitida, 89 subtests; `pyflakes` y `py_compile`
  limpios.
- **Cierre.** Publicado en `main`. En observación hasta el **2026-12-18**: si
  en el equipo del reporte el icono y el título siguen en líneas distintas,
  hace falta una captura para confirmar si es otra causa (escala de pantalla o
  una versión anterior a `e0afd3e`).

## 2026-12-15 — Instalar un paquete o una carpeta en Fluthin Apps ya copia de verdad (R-4f8b2d71, ciclo 266)

Corrección **R-4f8b2d71** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación: sólo qué hacen las dos pantallas de
instalación y cómo se borra un paquete instalado.

- **Síntoma.** En «Instalar paquete .iflapp» el diálogo recorría los cinco pasos,
  escribía «Copiando archivos a Fluthin Apps» y terminaba con «Paquete
  instalado correctamente», pero **no extraía nada**: Fluthin Apps seguía sin el
  paquete. La instalación de una carpeta, además, escribía un `details.xml` con
  raíz `<package>` y `<platform>Windows</platform>` fijo **dentro del proyecto de
  origen**, y antes de copiar borraba la instalación anterior: si la copia
  fallaba, el paquete que ya estaba se perdía. Desinstalar o eliminar un paquete
  usaba `shutil.rmtree` sin reintento, así que un archivo de sólo lectura o
  bloqueado por el antivirus abortaba con «acceso denegado».
- **Causa.** `_ejecutarInstalacionPaquete()` era un esqueleto de la interfaz:
  sólo añadía texto al log. La instalación de carpetas no reutilizaba
  `install_iflapp()`, que ya extrae el contenedor, aplica las diferencias y
  conserva `data/`, y hacía el borrado y la copia en dos pasos no atómicos.
- **Solución.** `lib/coreUpdater/installer.py` gana `install_iflapp_to_apps()` y
  `install_folder_to_apps()`, que devuelven `(ok, detalle, destino)`;
  `write_missing_details_xml()` completa los metadatos **en la copia instalada**
  a partir del nombre canónico de la carpeta. `lib/file_ops.py` gana
  `replace_tree()`, que copia a un directorio hermano y sólo intercambia el
  destino cuando la copia terminó: un fallo no destruye la instalación anterior.
  Desinstalar y eliminar usan `remove_tree()` (reintento con espera y retirada
  del bit de sólo lectura) e informan del fallo real. Un paquete corrupto ya no
  deja una carpeta vacía en Fluthin Apps.
- **Pruebas.** `tests/test_install_package_flow.py` (11 casos): un `.iflapp`
  real se extrae en la carpeta de apps, un archivo corrupto y uno inexistente se
  rechazan sin dejar restos, la copia de carpeta completa `details.xml` sin tocar
  el origen, respeta el `details.xml` existente y conserva la instalación previa
  cuando la copia falla, el rechazo de la propia carpeta de apps y dos guardias
  estáticas de que las dos pantallas llaman a los helpers reales. Los casos de instalación real fallan con el
  código anterior.
- **Cierre.** Publicado en `main`. Suite completa: 2577 pasan, 1 omitida, 89
  subtests; `pyflakes` y `py_compile` limpios.

## 2026-12-15 — El CLI acepta los nombres canónicos de plataforma en cualquier subcomando (R-2b7e5c93, ciclo 265)

Corrección **R-2b7e5c93** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación: sólo qué etiquetas acepta `--platform`.

- **Síntoma.** `create --platform Danenone` (y lo mismo con `Linux`,
  `Knosthalij`, `AlphaCube` o `multi`) abortaba con `invalid choice`: `create`
  sólo admitía `win`/`linux`/`all` en minúsculas. `compile` fallaba por el
  motivo contrario, porque sólo aceptaba `Linux`/`Windows`. La misma etiqueta no
  valía en los dos subcomandos y los nombres canónicos de la ley eran
  inutilizables desde el CLI.
- **Causa.** Cada `add_argument('--platform')` fijaba su propia lista `choices`
  con una grafía distinta. `lib.platform_detect.normalize_platform()`, que
  conoce todos los alias, nunca se aplicaba al parsear; el valor crudo llegaba
  al build, que espera `Windows`/`Linux`.
- **Solución.** `_platform_label()` normaliza la etiqueta a su nombre canónico
  (`Danenone`/`Knosthalij`/`AlphaCube`) antes de validarla, así que todas las
  grafías valen en `create` y en `compile`; un valor desconocido sigue
  rechazándose con la lista de nombres válidos. `_build_target_platform()`
  traduce el nombre canónico a `Windows`/`Linux`/`None` para el build, y la
  ayuda de `--help` documenta los tres nombres y `auto`.
- **Pruebas.** `tests/test_cli_platform_aliases.py` (24 casos): diez grafías en
  `create`, nueve en `compile`, la normalización con el flag antes del
  subcomando, `auto`, el rechazo de `beos` en ambos subcomandos y el de `auto`
  en `create`, que necesita una plataforma concreta. Los casos de grafía fallan
  con el código anterior.
- **Cierre.** Publicado en `main`. Suite completa: 2567 pasan, 1 omitida, 89 subtests; `pyflakes` y
  `py_compile` limpios.

## 2026-12-15 — MoonFix reparte el logo del pack de recursos y guarda un ICO real (R-a7e4c2f9, R-b3d9e1c5, ciclo 264)

Correcciones **R-a7e4c2f9** y **R-b3d9e1c5** (auditoría interna, sin reporte
externo). No cambian el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de compilación:
sólo qué campo recibe el logo de un `*.ipm-assetpck` y cómo se guarda el icono
elegido en el asistente de reparación.

- **Síntoma.** Cargar un `*.ipm-assetpck` con `storelogo` dejaba el PNG del logo
  en el campo del icono y el campo del logo vacío. Al reparar, ese PNG se
  copiaba tal cual a `app/app-icon.ico`, así que el proyecto quedaba con un
  icono que el shell no puede pintar. El mismo daño ocurría al elegir a mano un
  PNG o JPG como icono del asistente.
- **Causa.** El mapa del asset pack apuntaba `storelogo` a `extra_icon` (aunque
  el archivo convertido se llamaba `product_logo.png`) y
  `_apply_project_fixes()` copiaba el recurso con `shutil.copy()` sin pasar por
  la normalización de `lib/project_icon.py` que ya usaba la página Crear
  (R-5c1a9e42).
- **Solución.** `storelogo` llena `extra_logo`; si el proyecto no tiene ese
  campo, el logo se usa como icono de respaldo. La reparación aplica
  `apply_project_icon()` (PNG/JPG → ICO multi-tamaño, más `app-icon.png` en
  Linux) y el nuevo `apply_project_logo()` guarda el logo como PNG real aunque
  la fuente sea un ICO.
- **Pruebas.** `tests/test_moonfix_assets.py` suma tres casos: el pack llena el
  logo y no el icono, un PNG elegido como icono acaba en un ICO real y un pack
  sin campo de logo usa el logo como icono normalizado. Los tres fallan con el
  código anterior.
- **Cierre.** Publicado en `main`. Suite completa: 2543 pasan, 1 omitida, 89
  subtests; `pyflakes` y `py_compile` limpios.

## 2026-12-15 — MoonFix restaura los recursos elegidos y reparte bien los packs de iconos (R-c4a7e2b9, R-d1b8f3a6, ciclo 263)

Correcciones **R-c4a7e2b9** y **R-d1b8f3a6** (auditoría interna, sin reporte
externo). No cambian el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de compilación:
sólo qué recursos aplica el asistente de reparación y en qué campo.

- **Síntoma.** En MoonFix, escribir `~/icono.ico` (o `~/splash.png`) en un campo
  de recurso se aceptaba sin aviso, pero el proyecto se reparaba sin el icono,
  sin el logo, sin el icono del updater ni con las cortinas elegidas. Además,
  cargar un `*.ipm-iconpck` con `app-icon.ico` y `product_logo.png` dejaba el
  PNG del logo guardado como `app/app-icon.ico`, y el logo nunca llegaba a
  `app/product_logo.png`.
- **Causa.** `_apply_project_fixes()` comprobaba cada campo con
  `os.path.exists()` sobre el texto literal, así que `~` no se expandía y el
  recurso se descartaba en silencio. El mapa del pack de iconos apuntaba
  `product_logo.png` al campo `extra_icon` como respaldo y, al iterar el
  diccionario, el logo sobrescribía siempre el icono real.
- **Solución.** Un único `asset_path()` expande `~` con `expand_user_path()`
  antes de comprobar y copiar cada recurso. El pack de iconos reparte
  `app-icon.ico` → icono, `updater-icon.ico` → icono del updater y
  `product_logo.png` → logo; si el pack no trae icono, el logo se usa como
  respaldo del icono. Sin `~` y con un pack completo el resultado es el mismo.
- **Pruebas.** `tests/test_moonfix_assets.py` (3 casos): los cinco recursos
  escritos con `~/` llegan a `app/` y `assets/` con su contenido, un pack
  completo conserva el ICO como icono y el PNG como logo, y un pack sin
  `app-icon.ico` cae al logo. Los dos primeros fallan con el código anterior.
- **Cierre.** Publicado en `main`. Suite completa: 2540 pasan, 1 omitida, 89
  subtests; `pyflakes` y `py_compile` limpios.

## 2026-12-14 — La página Crear y MoonFix de la GUI también resuelven `~` (R-f0acd1d8, R-ab3659a6, ciclo 262)

Correcciones **R-f0acd1d8** y **R-ab3659a6** (auditoría interna, sin reporte
externo). No cambian el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de compilación:
sólo qué ruta se usa cuando el usuario escribe `~` en la GUI.

- **Síntoma.** En la página Crear, escribir `~/icono.png` en el campo del icono
  se ignoraba y el proyecto recibía el icono por defecto. En MoonFix de la GUI,
  escribir `~/proyecto` respondía «ruta no encontrada» aunque la carpeta
  existiera.
- **Causa.** Ambas pantallas comprobaban `os.path.exists()` sobre el texto
  literal del campo. `apply_project_icon()` y el resto de la aplicación ya
  expandían `~` con `expand_user_path()`, pero la comprobación previa descartaba
  la ruta antes de llegar ahí.
- **Solución.** La página Crear pasa el campo del icono por
  `expand_user_path()` antes de comprobarlo y descargarlo; MoonFix hace lo mismo
  con la carpeta elegida antes de validarla. Sin `~` el comportamiento es
  idéntico.
- **Pruebas.** `tests/test_create_page_icon_path.py` crea un proyecto con
  `~/elegido.png` y comprueba que `app/app-icon.png` conserva el color de la
  imagen elegida; `tests/test_gui_moonfix_home_path.py` verifica que
  `~/moonfix-project` llega al escaneo y no al aviso de ruta inexistente. Ambas
  fallan con el código anterior.
- **Cierre.** Publicado en `main`. Suite completa: 2537 pasan, 1 omitida, 89
  subtests; `pyflakes` y `py_compile` limpios.

## 2026-12-14 — La TUI y el asistente de proyecto resuelven `~` en la carpeta elegida (R-6b1f8d24, R-9c3a7e15, ciclo 261)

Correcciones **R-6b1f8d24** y **R-9c3a7e15** (auditoría interna, sin reporte
externo). No cambian el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de compilación:
sólo qué carpeta se usa cuando el usuario escribe `~`.

- **Síntoma.** En la TUI, «MoonFix → Introducir ruta manual» con `~/proyecto`
  respondía «Ruta inválida» aunque la carpeta existiera. En el asistente de
  nuevo proyecto del dashboard, escribir `~/Proyectos` en la carpeta de destino
  creaba un directorio llamado `~` dentro del directorio de trabajo en vez de
  crear el proyecto en el home.
- **Causa.** `_screen_build()` ya expandía `~` con `Path.expanduser()`, pero
  `_screen_moonfix()` comparaba la ruta literal contra el disco. El asistente
  `NewProjectWizard.create_project()` usaba `input_location.text()` sin pasar
  por `expand_user_path()`, el envoltorio que ya usa el resto de la aplicación.
- **Solución.** MoonFix expande la ruta antes de validarla, igual que Construir
  paquete. El asistente del dashboard pasa la carpeta por `expand_user_path()`
  y conserva la carpeta predeterminada cuando el campo está vacío. Sin `~` el
  comportamiento es idéntico.
- **Pruebas.** `tests/test_tui_build_command.py::TuiBuildCommandTests::test_screen_moonfix_manual_mode_expands_the_home_directory`
  y `tests/test_dashboard_new_project.py::test_location_expands_the_home_directory`.
  Ambos fallan con el código anterior: el de la TUI muestra «Ruta inválida» y
  el del dashboard deja el proyecto en `~/Proyectos/...` relativo.
- **Cierre.** Publicado en `main`. Suite completa: 2535 pasan, 1 omitida, 89
  subtests; `pyflakes` y `py_compile` limpios.

## 2026-12-14 — Las clases POSIX del `.gitignore` ya excluyen archivos del paquete (R-7f3a9c25, ciclo 260)

Corrección **R-7f3a9c25** (auditoría interna, dentro del issue #133). No cambia
el motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley
de nombres ni el método de compilación: sólo qué archivos entran en el paquete.

- **Síntoma.** Un `.gitignore` con una clase POSIX, por ejemplo
  `[[:digit:]]*.log` o `[[:alpha:]]*.tmp`, no excluía nada: el paquete se
  llevaba archivos que `git status` y `git check-ignore` daban por ignorados.
- **Causa.** `BuildThread._matches_gitignore()` delega en `fnmatch`, que no
  implementa las clases POSIX de `gitignore(5)` (`[:alpha:]`, `[:digit:]`,
  `[:space:]`…). El patrón se interpretaba como una clase de caracteres
  literal y no casaba con los nombres que git ignora.
- **Solución.** `_expand_posix_classes()` traduce las doce clases que reconoce
  git (`alnum`, `alpha`, `blank`, `cntrl`, `digit`, `graph`, `lower`, `print`,
  `punct`, `space`, `upper`, `xdigit`) a rangos equivalentes antes de llamar a
  `fnmatch`, sólo dentro de expresiones de corchetes y conservando la negación
  (`[![:digit:]]`) y las clases combinadas (`[[:alpha:]_]`). Una clase
  desconocida se deja intacta, que es lo que hace git (no casa nada).
- **Pruebas.** `tests/test_package_gitignore_paths.py`: la traducción de cada
  clase, una matriz diferencial contra `git check-ignore --no-index` con
  patrones POSIX sueltos, negados y anidados, y una copia real del paquete que
  descarta `1.log` y `logs/2.log` y conserva `app.log` y `logs/run.log`. Los dos
  últimos casos fallan con el código anterior. Un fuzz diferencial con 64
  patrones y árboles con `.gitignore` anidados dio cero discrepancias frente a
  git.
- **Cierre.** Publicado en `main`. Suite completa: 2533 pasan, 1 omitida, 89
  subtests; `pyflakes` y `py_compile` limpios.

## 2026-12-14 — MoonFix repara la ruta manual fuera de la carpeta base (R-9a4f2c71, ciclo 259)

Corrección **R-9a4f2c71** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación: sólo la carpeta que repara MoonFix.

- **Síntoma.** En la TUI, «MoonFix → Introducir ruta manual» (y el flujo cuando
  no hay proyectos en la carpeta base) pedía la ruta del proyecto, pero la
  reparación se ejecutaba contra la carpeta base configurada: el CLI buscaba el
  proyecto por metadatos dentro de `BASE_DIR` y respondía
  `[ERROR] No se encontró proyecto que coincida con …` si la carpeta estaba
  fuera. El subcomando `moonfix` tampoco ofrecía forma de indicar la carpeta
  exacta.
- **Causa.** `_moonfix_project_direct()` leía `details.xml` del proyecto
  elegido y llamaba a `--headless moonfix` sólo con metadatos; la acción
  `repair_project` resolvía siempre con `locate_project(base_dir, …)` e ignoraba
  la ruta que el usuario había escrito.
- **Solución.** El subcomando `moonfix`/`repair` acepta `--project DIR`. Cuando
  se indica, el CLI repara esa carpeta exacta y avisa con `cli.err_path_missing`
  o `cli.err_not_a_project` (código 1) si no existe o no tiene `details.xml`. La
  TUI pasa `--project` con la ruta elegida. Sin `--project` se conserva la
  búsqueda por metadatos en la carpeta base, así que el uso histórico no cambia.
- **Pruebas.** `tests/test_tui_build_command.py`: el comando de
  `_moonfix_project_direct()` incluye `--project` con la carpeta indicada.
  `tests/test_maintenance_cli_regressions.py`: una reparación con `--project`
  sobre un proyecto fuera de la carpeta base termina con `MoonFix` y conserva
  `details.xml`; una carpeta sin `details.xml` sale con código 1 y el aviso
  `no es un proyecto válido`. `tests/test_cli_subcommand_flag_placement.py`:
  `moonfix … --project` llega a `data["project"]`. Los tres casos fallan con el
  código anterior.
- **Cierre.** Publicado en `main`. Suite completa: 2530 pasan, 1 omitida, 89
  subtests; `pyflakes` y `py_compile` limpios.

## 2026-12-14 — La entrada manual de la TUI ya no compila el undécimo proyecto (R-3f7b2c84, ciclo 258)

Corrección **R-3f7b2c84** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación: sólo la selección de proyecto de la TUI.

- **Síntoma.** Con más de diez proyectos en la carpeta configurada, elegir
  «Introducir ruta manual» en Construir paquete (o en MoonFix) compilaba o
  reparaba el undécimo proyecto de la lista en vez de pedir la ruta. Con doce
  proyectos, la opción manual actuaba sobre `projects[10]` y no había forma de
  indicar una carpeta fuera de la lista.
- **Causa.** El menú mostraba `projects[:10]` más la entrada manual, pero la
  comprobación comparaba el índice con `len(projects)`. Con once o más
  proyectos, el índice de la entrada manual (10) seguía siendo menor que
  `len(projects)`, así que se tomaba como un proyecto real.
- **Solución.** Ambas pantallas comparan el índice con el tamaño de la lista
  mostrada (`len(display) - 1`) y exigen un índice no negativo. La entrada
  manual vuelve a pedir la ruta.
- **Pruebas.** `tests/test_tui_build_command.py`: dos casos nuevos con doce
  proyectos que eligen la entrada manual y comprueban que se pide la ruta y que
  el comando apunta a ella. Ambos fallan con el código anterior.
- **Cierre.** Publicado en `main`. Suite completa: 2526 pasan, 1 omitida, 89
  subtests; `pyflakes` y `py_compile` limpios.

## 2026-12-14 — Los modificadores del build y `--ide-scan-json` sueltos ya no abren la ventana (R-8e5c2a91, ciclo 257)

Corrección **R-8e5c2a91** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación: sólo el enrutado de argumentos del CLI.

- **Síntoma.** `python packagemaker.py --ide-scan-json` se quedaba esperando en
  un equipo sin pantalla. Lo mismo con `--output DIR`, `--platform Linux`,
  `--compiler nuitka`, `--engine blindcube`, `--password …`, `--no-sandbox`,
  `--dropper` o `--harden all` pasados a solas: el modificador se ignoraba y
  `main()` seguía como si no hubiera argumentos, así que abría la GUI
  (`app.exec()`) o la TUI.
- **Causa.** La guarda `CLIHandler.MODIFIER_ACTIONS` de R-4d8f1a63 enumeraba los
  modificadores de inspección, MEXF e instalación, pero no `--ide-scan-json` ni
  los flags del build que comparten `compile`, `--buildthis` y
  `--compile-project`. Sin acción, `get_action()` llegaba al `else` final y
  devolvía `None`.
- **Solución.** Se añaden esos nueve modificadores a la guarda con la acción que
  los lee. La comprobación sólo se evalúa cuando ninguna acción coincidió, así
  que las combinaciones válidas (`compile … --compiler zipapp`,
  `--buildthis … --output …`, `--platform Linux create …`) siguen resolviendo
  su acción.
- **Pruebas.** `tests/test_cli_orphan_modifiers.py`: dos casos nuevos con
  subtests para `--ide-scan-json` y los ocho flags del build sueltos, y una
  combinación completa de `--buildthis` con todos ellos. Los casos sueltos
  devolvían `None` con el código anterior.
- **Cierre.** Publicado en `main`. Suite completa: 2524 pasan, 1 omitida, 89
  subtests; `pyflakes` y `py_compile` limpios.

## 2026-12-14 — Un PNG elegido como icono se convierte en un ICO real (R-5c1a9e42, ciclo 256)

Corrección **R-5c1a9e42** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación: sólo cómo se aplica el icono al crear el
proyecto.

- **Síntoma.** Un proyecto creado con un icono PNG o JPG (ruta escrita a mano
  en el campo del icono o URL) acababa con `app/app-icon.ico` lleno de bytes
  PNG. El `.iflapp` embebía ese archivo como icono, así que `--shell-info`
  mostraba el tamaño pero el shell no podía pintarlo, la conversión a PNG de
  Linux fallaba y Windows enseñaba el icono genérico. El campo del icono es
  editable aunque el diálogo filtre `*.ico`, y la descarga guardaba siempre el
  archivo como `downloaded_icon.ico` fuera cual fuera su contenido.
- **Causa.** `create_package_action()` copiaba el archivo elegido directamente
  sobre `app/app-icon.ico` (`shutil.copy`), sin mirar su formato. El TUI sí
  convertía el PNG con Pillow, pero esa lógica vivía en `lib/tui.py` y la GUI no
  la usaba.
- **Solución.** Nuevo `lib/project_icon.py`: `apply_project_icon()` copia el ICO
  tal cual y, para cualquier imagen (`.png`, `.jpg`, `.jpeg`, `.bmp`, `.gif`,
  `.webp`, `.tif`, `.tiff`), guarda un PNG real y genera un ICO multi-tamaño con
  Pillow; si la imagen no se puede abrir devuelve `False` y el proyecto conserva
  el ICO de la plantilla, nunca un «ICO» con bytes ajenos. `downloaded_icon_name()`
  elige la extensión del temporal por el contenido descargado y
  `is_ico_bytes()` reconoce la cabecera `00 00 01 00`. La página Crear y
  `tui._apply_project_icon()` delegan en el módulo, así que ambos flujos aplican
  el mismo criterio; el TUI conserva su comprobación de rutas ilegibles.
- **Pruebas.** `tests/test_project_icon.py` (9 casos): PNG y JPG quedan como
  PNG + ICO válidos, el ICO se copia intacto, una imagen rota no deja un ICO
  inválido, un origen inexistente no crea nada, la extensión del temporal sigue
  al contenido y el `.iflapp` empaquetado lleva un icono con cabecera ICO. Los
  casos de PNG/JPG fallan con el código anterior.
- **Cierre.** Publicado en `main`. Suite completa: 2522 pasan, 1 omitida, 81
  subtests; `pyflakes` y `py_compile` limpios.

## 2026-12-14 — Un modificador del CLI sin su acción ya no abre la ventana (R-4d8f1a63, ciclo 256)

Corrección **R-4d8f1a63** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API pública ni el método de compilación: sólo el
enrutado de argumentos del CLI.

- **Síntoma.** `python packagemaker.py --shell-preview DIR` (sin `--shell-info`)
  se quedaba colgado para siempre en un equipo sin pantalla. Lo mismo con
  `--shell-plan-json`, `--mexf-output`, `--inspect-json`, `--debug-run` o
  `--install-root` pasados a solas: el modificador se ignoraba y `main()` seguía
  como si no hubiera argumentos, así que abría la GUI (`app.exec()`) o la TUI.
- **Causa.** `CLIHandler.get_action()` sólo reconocía los modificadores dentro
  de la rama de su acción; si la acción no estaba, caía en el `return (None,
  None, shell_options)` de «sin acción». La ayuda documenta que
  `--shell-preview` acompaña a `--shell-info`, pero no lo comprobaba nadie.
- **Solución.** `CLIHandler.MODIFIER_ACTIONS` declara cada modificador y la
  acción que lo lee; `_orphan_modifier()` devuelve el primero que llegó suelto y
  `get_action()` responde con la acción `usage_error`, registrada como headless
  en `main()`. El mensaje `cli.err_orphan_flag` nombra el flag y la acción que
  falta, en los 14 catálogos. `--compact`, `--shell-mode` y `--headless` siguen
  abriendo la ventana: son modos de la GUI, no modificadores.
- **Pruebas.** `tests/test_cli_orphan_modifiers.py` (6 casos, 8 subtests): los
  modificadores de bandera y de valor sueltos dan `usage_error` con el flag y la
  acción correctos, las combinaciones completas siguen resolviendo su acción y
  los modos de la GUI siguen sin acción. Los casos sueltos fallan con el código
  anterior (devolvían `None` y abrían la ventana).
- **Cierre.** Publicado en `main`. Suite completa: 2522 pasan, 1 omitida, 81
  subtests; `pyflakes` y `py_compile` limpios.

## 2026-12-14 — La ayuda de la TUI sobrevive a líneas en blanco con espacios (R-9b4e1c72, ciclo 256)

Corrección **R-9b4e1c72** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación: sólo el dibujado de la pantalla de ayuda.

- **Síntoma.** Abrir «Ayuda» en `--tui` podía cerrar la aplicación con
  `IndexError: string index out of range`. Ocurría si una línea de
  `tui.help_body` quedaba formada sólo por espacios (una traducción editada a
  mano, una sangría sobrante o un salto `\r\n` de Windows), porque la pantalla
  comprobaba `startswith("  ")` y luego indexaba `strip()[0]` sin comprobar que
  quedara texto. La excepción no se captura en `run_tui()` y terminaba el
  proceso.
- **Causa.** `_screen_help()` trataba «línea vacía» como `not _line`, no como
  `not _line.strip()`. Una línea con dos espacios y un `\r` pasaba el filtro y
  el índice reventaba.
- **Solución.** Se calcula `stripped = _line.strip()` una vez; si está vacío se
  imprime una línea en blanco, y sólo se aplica la negrita cuando la línea
  empieza por dos espacios y el primer carácter visible es un dígito. Las
  líneas normales se imprimen intactas.
- **Pruebas.** `tests/test_tui_help_rendering.py` (5 casos): línea de sólo
  espacios, línea `\r\n` vacía, cuerpo vacío y cuerpo de sólo espacios no
  lanzan; las opciones numeradas con dos espacios siguen en negrita y el texto
  normal (incluido el que empieza por tabulador) no se altera. Los casos de
  línea en blanco con espacios fallan con el código anterior.
- **Cierre.** Publicado en `main`. Suite completa: 2507 pasan, 1 omitida, 73
  subtests; `pyflakes` y `py_compile` limpios.

## 2026-12-14 — La TUI ya no se cierra al pulsar Enter en el menú (R-6d3f8a12, ciclo 255)

Corrección **R-6d3f8a12** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación: sólo la lectura de opciones de la TUI.

- **Síntoma.** En `--tui`, pulsar Enter en el menú principal cerraba la
  aplicación con «Hasta pronto» en vez de repintar el menú. Escribir cualquier
  texto que no fuera un número (`abc`, `1 2`, `-`) producía lo mismo, y dentro
  de un submenú devolvía a la pantalla anterior. La ayuda de la TUI dice que
  Enter confirma selecciones, así que el comportamiento era engañoso y podía
  cerrar una sesión por un dedazo.
- **Causa.** `_select_menu()` devolvía `-1` tanto para «volver/salir» (`q`,
  `b`, `quit`, `back`, Ctrl+C o EOF) como para una entrada no numérica.
  `run_tui()` interpreta `-1` como salir, así que el error de parseo se
  confundía con una orden explícita.
- **Solución.** `_select_menu()` devuelve `-2` cuando la entrada no es un
  número y conserva `-1` para volver/salir y para las interrupciones. Los tres
  llamadores ya ignoraban cualquier valor fuera de rango, de modo que `-2`
  repinta el menú actual sin tocar el resto del flujo. De paso se corrigió la
  cadena de documentación de `_print_menu()`, que estaba después de una
  asignación y no documentaba la función.
- **Pruebas.** `tests/test_tui_menu_input.py` (12 casos): entrada vacía y
  textos no numéricos devuelven `-2`; `q`/`b`/`quit`/`back` y EOF conservan
  `-1`; una opción válida se devuelve tal cual; y `run_tui()` con la secuencia
  `["", "0"]` pide dos entradas (Enter repinta, `0` sale). Los casos de entrada
  inválida fallan con el código anterior. Los 89 tests de TUI siguen pasando.
- **Cierre.** Publicado en `main`. Suite completa: 2502 pasan, 1 omitida, 73
  subtests; `pyflakes` y `py_compile` limpios.

## 2026-12-14 — La TUI arranca en el idioma configurado y traduce su menú (R-8c3d5f21, ciclo 254)

Corrección **R-8c3d5f21** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación.

- **Síntoma.** `--tui` (y el modo sin display) mostraba siempre la interfaz en
  español aunque `language` fuese otro, y los siete elementos del menú principal
  aparecían como claves crudas (`tui.menu_create`, `tui.menu_build`, …).
  Cambiar el idioma en Configuración tampoco surtía efecto en la sesión ni al
  reiniciar. Con el idioma sin inicializar, una clave ausente podía además
  intentar la traducción automática por red desde la terminal.
- **Causa.** `run_tui()` no inicializaba `i18n`; sólo la GUI llamaba a
  `i18n.initialize`. `_MAIN_MENU` guarda las claves en variables y `tr(label)`
  no permitía auditarlas, así que las siete etiquetas nunca se añadieron a
  `lang/*.json`. `_screen_config()` guardaba el idioma pero no recargaba el
  catálogo.
- **Solución.** `lib/tui.py` gana `_configured_language()` y
  `_apply_language()`; `run_tui()` carga el idioma de `data/pm.data` al arrancar
  (sin `QApplication` ni red) y `_screen_config()` recarga el catálogo al
  guardar o restablecer la configuración. Las siete etiquetas `tui.menu_*` se
  añaden a los 14 catálogos mediante `tools/translations_curated.py` y
  `python -m tools.generate_lang_files`.
- **Pruebas.** `tests/test_tui_i18n.py` (5 casos): las siete claves existen en
  los 14 catálogos, `run_tui()` muestra el menú en inglés con `language=en`,
  guardar y restablecer Configuración recargan el idioma y un catálogo
  ilegible cae a español. `tests/test_tui_config_language.py` aísla el
  recargado para no filtrar el idioma entre pruebas.
- **Cierre.** Publicado en `main`. Suite completa: 2490 pasan, 1 omitida, 73
  subtests; `pyflakes` y `py_compile` limpios.

## 2026-12-14 — La carpeta de proyectos con `~` se guarda expandida (R-5f2c8a41, ciclo 253)

Corrección **R-5f2c8a41** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación.

- **Síntoma.** Escribir `~/proyectos` como carpeta de proyectos en
  Configuración (GUI o TUI) guardaba la cadena literal. `os.makedirs` creaba
  entonces un directorio llamado `~` dentro del directorio de trabajo y el CLI
  `create` construía allí los proyectos, mientras la TUI leía la carpeta real
  expandida. El usuario veía la ruta correcta en la TUI pero los proyectos
  aparecían en otro sitio.
- **Causa.** `PMDataStore.set_user()` almacenaba el valor tal cual;
  `to_legacy_app_config()` lo devolvía sin expandir, así que `BASE_DIR` y el
  `CLIHandler` usaban `~/proyectos` literal; y `ensure_config_directories()`
  creaba la carpeta antes de cualquier normalización. La TUI sí expandía al
  leer (`_base_dir`), lo que ocultaba la incoherencia.
- **Solución.** `lib/file_ops.expand_user_path()` centraliza la expansión de
  `~`/`~usuario`. `set_user()` lo aplica a `base_dir` y `fluthin_apps`;
  `load_merged_app_config()` normaliza también los valores ya guardados en
  disco; `to_legacy_app_config()` devuelve `BASE_DIR`/`Fluthin_APPS`
  expandidos; y `ensure_config_directories()` expande antes de crear.
- **Pruebas.** `tests/test_config_base_dir_expanduser.py` (9 casos): guardado y
  recarga, migración de un `pm.data` con `~` literal, salida de
  `to_legacy_app_config()`, `load_merged_app_config()`, creación de carpetas sin
  un directorio `~` y guardado desde la pantalla de Configuración de la TUI.
  Los casos de `set_user`, `ensure_config_directories` y TUI fallan con el
  código anterior.
- **Cierre.** Publicado en `main`. Suite completa: 2485 pasan, 1 omitida, 73
  subtests; `pyflakes` y `py_compile` limpios.


## 2026-12-14 — El modo manual de Construir paquete usa lo que el usuario escribe (R-3b6e8c24, ciclo 252)

Corrección **R-3b6e8c24** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación: sólo alinea la TUI con lo que el CLI
`--buildthis` acepta de verdad.

- **Síntoma.** En la TUI, «Construir paquete» → ruta manual pedía fabricante,
  nombre interno y versión, y el resumen mostraba los valores editados, pero el
  paquete se construía con los metadatos de `details.xml`. Además, una ruta
  escrita con `~` (`~/proyecto`) se rechazaba como inexistente aunque la carpeta
  existiera.
- **Causa.** `_screen_build()` ofrecía tres campos que el CLI no acepta como
  sobreescritura; los valores sólo se usaban en el resumen. La ruta del proyecto
  se comprobaba con `_safe_exists()` sin `expanduser()`, mientras el icono del
  asistente de creación sí expandía `~`.
- **Solución.** El modo manual muestra los metadatos leídos de `details.xml` y
  pide sólo la carpeta de salida. La ruta del proyecto se normaliza con
  `Path.expanduser()` antes de comprobarla y de pasarla al CLI.
- **Pruebas.** `tests/test_tui_build_command.py`: el modo manual hace sólo dos
  preguntas (ruta y salida) y una ruta `~/demo` llega al comando como la carpeta
  real. Ambos casos fallan con el código anterior.
- **Cierre.** Publicado en `main`. Suite completa: 2476 pasan, 1 omitida, 73 subtests; `pyflakes` y
  `py_compile` limpios.

## 2026-12-14 — Acerca de y Ayuda enlazan al repositorio real (R-7d2c5a91, ciclo 252)

Corrección **R-7d2c5a91** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la ley de nombres ni el método de compilación.

- **Síntoma.** La pantalla «Acerca de» de la TUI y el cuerpo de la ayuda
  mostraban `https://github.com/Influent-PackageMaker`, una organización que
  responde 404. El enlace de documentación no llevaba a ninguna parte.
- **Causa.** El enlace se escribió a mano en `_screen_about()` y en
  `tui.help_body` de los catorce catálogos. La organización real del repositorio
  es `JesusQuijada34`.
- **Solución.** Se sustituye por
  `https://github.com/JesusQuijada34/packagemaker` en `lib/tui.py`,
  `lang/es.json` y `lang/en.json`; los doce catálogos restantes se regeneran con
  `python -m tools.generate_lang_files`.
- **Pruebas.** `tests/test_tui_about_link.py` (2 casos): la salida de «Acerca
  de» y `tr("tui.help_body")` contienen el repositorio real y no la organización
  inexistente.
- **Cierre.** Publicado en `main`. Suite completa: 2476 pasan, 1 omitida, 73 subtests; `pyflakes` y
  `py_compile` limpios.


## 2026-12-13 — El asistente de creación de la TUI no cae con un icono en una carpeta sin permisos (R-4c7e9b21, ciclo 251)

Corrección **R-4c7e9b21** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación.

- **Síntoma.** En Python 3.13, escribir en el asistente de creación la ruta de
  un icono que vive en una carpeta sin permiso de lectura terminaba en
  `PermissionError` y cerraba la TUI antes de crear el proyecto. El mismo fallo
  aparecía al aplicar el icono o al resolver la carpeta recién creada cuando la
  carpeta base estaba bloqueada.
- **Causa.** `Path.is_file()` y `Path.is_dir()` propagan `PermissionError`
  cuando el directorio padre no es accesible desde Python 3.13. La pantalla
  comprobaba el icono con `Path(...).is_file()` directo, y
  `_apply_project_icon()`/`_resolve_created_project()` usaban
  `source.is_file()` y `candidate.is_dir()` directos, en vez de los envoltorios
  que la TUI ya tiene para las rutas del usuario.
- **Solución.** Se añaden `_safe_is_file()` y `_safe_is_dir()` (devuelven
  `False` ante `OSError`) y se usan en los tres puntos: la validación del icono
  del asistente, la copia del icono al proyecto y el respaldo por nombre de la
  carpeta creada. Una ruta ilegible se trata como inexistente y el asistente
  avisa y continúa.
- **Pruebas.** `tests/test_tui_unreadable_paths.py` (3 casos nuevos): el
  asistente crea el proyecto y avisa del icono inválido, el respaldo de la
  carpeta devuelve `None` y la copia del icono devuelve `False`, sin
  traceback. Los tres fallan con el código anterior.
- **Cierre.** Publicado en `main`. Suite completa: 2473 pasan, 1 omitida, 73
  subtests; `pyflakes` y `py_compile` limpios. Sin release: siguen abiertos #86,
  #87, #88, #131, #133, #134 y #136, y Q-046/Q-047 esperan la decisión del
  propietario.

## 2026-12-13 — La prueba del cierre automático ya no depende del tipo de temporizador de Qt (R-8e4c1f72, ciclo 250)

Corrección **R-8e4c1f72** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación.

- **Síntoma.** La suite completa terminaba en rojo en un entorno con Qt 6.12:
  `test_show_arms_the_close_timer` esperaba `remainingTime() <= 5000` para un
  aviso de 5 s y recibía 5236 ms. El fallo era reproducible en aislamiento.
- **Causa.** La tarjeta arma el cierre con el `QTimer` por defecto de Qt, que es
  un `CoarseTimer`: Qt añade hasta un 5 % de holgura para agrupar
  temporizadores, de modo que `remainingTime()` puede superar el intervalo
  aunque `interval()` sea exactamente 5000. El cierre de la tarjeta es correcto;
  la aserción medía una propiedad que Qt no garantiza.
- **Solución.** La prueba comprueba el contrato real: el temporizador está
  activo, su intervalo es la duración del aviso (5000 ms) y aún le queda
  tiempo. No se toca la tarjeta ni se fuerza un `PreciseTimer`, que en Windows
  eleva la resolución del reloj del sistema y no aporta nada a un cierre de
  cortesía.
- **Pruebas.** `tests/test_notification_card_timers.py` (8 casos) pasa en
  aislamiento y con la suite completa; el primer caso fallaba de forma
  reproducible con Qt 6.12 antes del cambio.
- **Cierre.** Publicado en `main`. Suite completa: 2470 pasan, 1 omitida, 73
  subtests; `pyflakes` y `py_compile` limpios. Sin release: siguen abiertos #86,
  #87, #88, #131, #133, #134 y #136, y Q-046/Q-047 esperan la decisión del
  propietario.

## 2026-12-13 — El cierre automático de un aviso se pausa al expandirlo (R-2a7f9c35, ciclo 249)

Corrección **R-2a7f9c35** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación.

- **Síntoma.** Un aviso con duración (5 s por defecto) y un mensaje largo se
  cerraba mientras el usuario leía el texto expandido: pulsar «expandir» no
  detenía la cuenta atrás. Además, cada tarjeta dejaba encendido un
  temporizador de 100 ms que no hacía nada mientras estaba en pantalla; con
  cinco avisos son cincuenta despertares por segundo en el equipo del reporte
  (Celeron N2805, 1,9 GB de RAM).
- **Causa.** `show_notification()` programaba el cierre con
  `QTimer.singleShot(self.data.duration, ...)`, que no se puede cancelar, y
  arrancaba `_check_hover_timer` cada 100 ms contra un `_check_hover()` vacío.
  `_toggle_expanded()` no tocaba el cierre.
- **Solución.** La tarjeta crea un único `QTimer` propio (monodisparo) y lo
  programa en `_arm_auto_close()`; al expandir se detiene y al contraer vuelve
  a contar la duración. El aplazamiento con el puntero encima reutiliza ese
  mismo temporizador y `leaveEvent()` lo reprograma si al contraer con el ratón
  encima no se programó. Se retira el sondeo vacío.
- **Pruebas.** `tests/test_notification_card_timers.py` (8 casos): el cierre se
  programa con la duración, los avisos persistentes no, el temporizador dispara
  y cierra, cerrar lo detiene, la tarjeta no tiene ningún sondeo periódico,
  expandir pausa y contraer reanuda, y salir tras contraer lo reprograma. Siete
  fallan con el código anterior.
- **Cierre.** Publicado en `main`. Suite completa: 2470 pasan, 1 omitida, 73
  subtests; `pyflakes` y `py_compile` limpios. Sin release: siguen abiertos #86,
  #87, #88, #131, #133, #134 y #136, y Q-046/Q-047 esperan la decisión del
  propietario.

## 2026-12-13 — La TUI usa la carpeta de proyectos configurada (R-9d3b7a52, ciclo 248)

Corrección **R-9d3b7a52** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación.

- **Síntoma.** Tras cambiar la carpeta de proyectos en Configuración, «Crear
  proyecto» mostraba una ruta inexistente y el gestor, «Construir paquete» y
  MoonFix no listaban los proyectos del usuario: seguían mirando la carpeta por
  defecto del sistema.
- **Causa.** `_base_dir()` resolvía siempre `detect_platform_info().base_dir` e
  ignoraba `base_dir` de `data/pm.data`, que es la carpeta donde el CLI `create`
  crea los proyectos y la que guarda la propia pantalla de Configuración.
- **Solución.** `_base_dir()` lee primero `base_dir` del usuario (si es texto no
  vacío) y sólo cae a la carpeta por defecto del sistema cuando no hay
  preferencia, el valor no es texto o el almacén falla.
- **Pruebas.** `tests/test_tui_base_dir.py` (5 casos): preferencia configurada,
  respaldo al valor por defecto, almacén roto, preferencia no textual y un
  `_screen_build` real que encuentra el proyecto en la carpeta configurada. El
  caso de la preferencia y el de extremo a extremo fallan con el código anterior.
- **Cierre.** Publicado en `main`. Suite completa: 2462 pasan, 1 omitida, 73
  subtests; `pyflakes` y `py_compile` limpios. Sin release: siguen abiertos #86,
  #87, #88, #131, #133, #134 y #136, y Q-046/Q-047 esperan la decisión del
  propietario.

## 2026-12-13 — La configuración del TUI conserva el idioma actual (R-6f2b9a14, ciclo 247)

Corrección **R-6f2b9a14** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación.

- **Síntoma.** En la TUI, Configuración → Editar mostraba el idioma actual pero
  ofrecía el español como valor por defecto. Un usuario con la interfaz en
  inglés (o cualquier otro idioma) que sólo quería cambiar la carpeta de
  proyectos y aceptaba los valores sugeridos guardaba «es» sin querer.
- **Causa.** `_screen_config()` llamaba a `_prompt_choice(..., default=0)` para
  el selector de idioma; el índice 0 es siempre el primer idioma de
  `get_available_languages()` (español), no el idioma configurado.
- **Solución.** El índice por defecto se calcula a partir de la preferencia
  actual, normalizada a dos letras; si el código no está en la lista se cae a
  la primera opción. Seleccionar otro idioma sigue guardándolo igual.
- **Pruebas.** `tests/test_tui_config_language.py` (4 casos): aceptar los
  valores por defecto con «en» conserva «en», elegir «fr» lo guarda, el código
  «EN» se normaliza y un idioma desconocido cae al primero. Los dos casos del
  idioma actual fallan con el código anterior.
- **Cierre.** Publicado en `main`. Sin release: siguen abiertos #86, #87, #88,
  #131, #133, #134 y #136, y Q-046/Q-047 esperan la decisión del propietario.

## 2026-12-13 — La TUI compila en la carpeta de salida elegida (R-4a9c2e73, ciclo 246)

Corrección **R-4a9c2e73** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación.

- **Síntoma.** En la TUI, «Construir paquete» en modo manual preguntaba la
  carpeta de salida y la mostraba en el resumen, pero el artefacto se generaba
  en la salida predeterminada de la CLI. La ruta elegida por el usuario no se
  usaba.
- **Causa.** `_screen_build()` guardaba `output_dir` sólo para el resumen y
  llamaba a `_build_project_command(Path(...))`, que construía siempre
  `--buildthis <proyecto>` sin `--output`.
- **Solución.** `_build_project_command()` acepta `output` y añade
  `--output <carpeta>`; el modo manual le pasa la carpeta elegida y el modo
  automático conserva la salida predeterminada.
- **Pruebas.** `tests/test_tui_build_command.py::test_screen_build_manual_mode_uses_chosen_output_dir`
  recorre el flujo manual con un proyecto fuera de la carpeta base y exige el
  argumento `--output` con la ruta elegida. Falla con el código anterior.
- **Cierre.** Publicado en `main`. Sin release: siguen abiertos #86, #87, #88,
  #131, #133, #134 y #136, y Q-046/Q-047 esperan la decisión del propietario.

## 2026-12-13 — La ventana del actualizador ya no lanza la actualización al construirse (R-8f1c4a72, ciclo 245)

Corrección **R-8f1c4a72** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación.

- **Síntoma.** Al abrir el actualizador sin argumentos (`python updater.py`), la
  ventana ejecutaba una comprobación remota y mostraba un aviso antes de que el
  usuario pulsara «Actualizar»; si había una versión nueva llegaba a iniciar la
  instalación. En un equipo sin pantalla el proceso abortaba al construir la
  ventana.
- **Causa.** `UpdaterInfoWindow` definía `update()` para el botón, sombreando
  `QWidget.update()` (repintar). `WipeWindow.apply()` termina llamando a
  `widget.update()`, así que la construcción de la ventana (`apply(self)` en
  `__init__`) ejecutaba la acción de actualización, que abre un `AlertDialog`
  modal o llama a `update_app()`.
- **Solución.** El método pasa a `start_update()` y el botón se conecta a él;
  `update()` vuelve a ser el repintado de `QWidget`.
- **Pruebas.** `tests/test_updater_info_window_autostart.py` (3 casos) construye
  la ventana con un `WipeWindow` que llama a `widget.update()` como el real y
  exige que no haya comprobación remota ni avisos, que la clase no sombree
  `update` y que el botón siga comprobando la versión. Los tres fallan con el
  código anterior (el botón hacía dos comprobaciones: una al construir).
- **Cierre.** Publicado en `main`. Sin release: siguen abiertos #86, #87, #88,
  #131, #133, #134 y #136, y Q-046/Q-047 esperan la decisión del propietario.

## 2026-12-13 — El asistente de creación del TUI aplica el icono y muestra la carpeta real (R-3e7b9c14, ciclo 244)

Corrección **R-3e7b9c14** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación.

- **Síntoma.** En la TUI, «Crear proyecto» pedía un icono opcional y un
  «aislamiento seguro», los mostraba en el resumen y después los ignoraba: el
  proyecto nacía con el icono por defecto. Al terminar mostraba «Proyecto
  creado en …» con una ruta reconstruida en ese instante; si la creación
  cruzaba el minuto, la marca temporal del nombre era otra y la ruta mostrada
  no existía.
- **Causa.** `_screen_create()` no pasaba `icon_path` al comando (la CLI
  `create` tampoco ofrecía un icono) y el aislamiento sólo existe como opción
  de build, no de creación. Para el nombre llamaba a
  `format_project_folder(...)` sin `timestamp`, así que generaba la marca del
  minuto actual en vez de reutilizar la que la CLI fijó al crear.
- **Solución.** Tras crear, la TUI localiza la carpeta real con
  `lib.project_locator.locate_project()` (publisher/app/plataforma/versión) y
  usa el nombre reconstruido sólo como respaldo si la carpeta existe; copia el
  icono elegido a `app/app-icon.ico` (y a `app-icon.png` en Linux; un PNG se
  convierte a ICO si Pillow está disponible); avisa y descarta una ruta de
  icono inexistente; y ya no pregunta el aislamiento, que no tiene efecto al
  crear.
- **Pruebas.** `tests/test_tui_create_flow.py` (4 casos): carpeta real con otro
  minuto, icono copiado, icono inexistente avisado y ausencia del prompt de
  aislamiento. Los cuatro fallan con el código anterior. Suite completa:
  2449 passed, 1 skipped, 73 subtests passed. `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main`. Sin release: siguen abiertos #86, #87, #88,
  #131, #133, #134 y #136, y Q-046/Q-047 esperan la decisión del propietario.

## 2026-12-13 — Los recursos de la instalación ya no dependen del directorio de trabajo (R-5a1c9e73, ciclo 243)

Corrección **R-5a1c9e73** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación. Continúa R-2f6a9c41, que resolvió sólo el
icono de la aplicación.

- **Síntoma.** Al abrir PackageMaker desde otra carpeta (acceso directo con
  otro directorio de trabajo, consola en `~`, apertura de un archivo), el
  landing de acceso se quedaba sin el fondo difuminado y un proyecto creado
  desde el asistente nacía sin `app/app-icon.ico` (y sin `app-icon.png` en
  Linux); el icono del actualizador tampoco se copiaba en la página Crear.
- **Causa.** `LOGIN_BACKGROUND` era `assets/login.jpg` relativo, y
  `_ejecutarCreacionProyecto()`/`create_project_action()` buscaban
  `app/app-icon.ico` y `app/updater-icon.ico` con `os.path.exists()` relativo
  al CWD. `IPM_ICON_PATH` ya era absoluto para la ruta principal de la página
  Crear, pero las otras dos rutas seguían dependiendo del CWD.
- **Solución.** `lib/platform_detect.py` expone `resource_path(*parts)`, que
  busca el recurso en las raíces de la instalación (bundle, módulo) y devuelve
  siempre una ruta absoluta; el CWD queda como último respaldo. `packagemaker.py`
  lo usa para el fondo del landing, para los dos iconos del asistente clásico y
  para el icono del actualizador de la página Crear.
- **Pruebas.** `tests/test_install_resources.py` (4 casos) comprueba que
  `resource_path()` ignora el CWD, prefiere la instalación y devuelve una ruta
  absoluta cuando falta, y que `LOGIN_BACKGROUND` es absoluto y existe.
  `tests/test_create_project_overwrite_guard.py` añade
  `test_new_project_gets_the_installed_icon_from_another_cwd` (icono `.ico` y
  `.png`) y `test_create_page_copies_the_updater_icon_from_another_cwd`. Los
  tres tests de regresión fallan con el código anterior. Suite completa:
  2445 passed, 1 skipped, 73 subtests passed. `pyflakes` limpio.
- **Cierre.** Publicado en `main`. Sin release: siguen abiertos #86, #87, #88,
  #131, #133, #134, #136 y las propuestas de engine pendientes de aprobación
  (#105–#108).

## 2026-12-13 — Los avisos del actualizador siguen el idioma y el botón Ocultar ya no pierde la ventana (R-2d7e5a94, ciclo 242)

Mejora de la interfaz del actualizador. No cambia el motor, el formato
`.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el
método de compilación. Continúa la familia de textos sin traducir que
reportaron #137 y #138.

- **Síntoma.** Con la interfaz en otro idioma, la actualización por `.iflapp`
  mostraba el splash «Actualizando <app>…» y, al pulsar Ocultar, el aviso de la
  bandeja «El actualizador sigue ejecutándose en segundo plano…» en español.
  Además, en un escritorio sin bandeja del sistema (algunos entornos Linux) el
  botón Ocultar escondía la ventana sin ninguna forma de recuperarla.
- **Causa.** `_update_from_iflapp()` construía el tagline del splash con un
  f-string literal, mientras la ruta hermana de `install_iflapp()` ya usaba
  `tr("updater.installing_package")`. `hide_to_tray()` llamaba a `self.hide()`
  antes de comprobar la bandeja y pasaba dos cadenas fijas a `showMessage()`;
  con `QSystemTrayIcon.isSystemTrayAvailable()` en falso no queda icono que
  restaure la ventana.
- **Solución.** El tagline usa `tr("updater.updating_app").format(app=…)`, la
  misma clave que la ventana. `_tray_available()` centraliza la consulta y
  `hide_to_tray()` sólo oculta cuando hay bandeja; si no la hay, deja la
  ventana a la vista y explica el motivo en la barra de estado. El aviso de la
  bandeja usa `updater.title_system` y la nueva clave
  `updater.tray_background`; el aviso sin bandeja, `updater.tray_unavailable`.
  Las dos están en los 14 catálogos (`lang/es.json`/`en.json` y
  `tools/translations_curated.py`, regenerados con
  `python -m tools.generate_lang_files`).
- **Pruebas.** `tests/test_updater_windows_i18n.py` añade
  `test_updater_hide_button_keeps_the_window_without_a_tray` (sin bandeja la
  ventana sigue visible y avisa; con bandeja se oculta y el mensaje sale en
  inglés) y `test_updater_splash_tagline_follows_the_language` (el splash
  recibe «Updating demo»), y exige las dos claves nuevas en los 14 idiomas con
  `test_every_updater_key_exists_in_every_catalog`,
  `test_every_updater_key_is_really_translated` y
  `test_every_updater_key_keeps_its_placeholders`. El primer test falla con el
  código anterior.
- **Cierre.** Publicado en `main`. Sin release: siguen abiertos #86, #87, #88,
  #131, #133, #134, #136 y las propuestas de engine pendientes de aprobación
  (#105–#108).

## 2026-12-13 — Un proyecto con `<version>1</version>` ya se puede compilar (R-7c4e2a91, ciclo 241)

Corrección **R-7c4e2a91** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación.

- **Síntoma.** Un proyecto cuyo `details.xml` declara `<version>1</version>` (o
  `v2`) no se podía compilar: el CLI headless salía con código 1 y «Metadatos
  de proyecto no válidos: Versión inválida…», y la GUI mostraba el mismo aviso
  antes de empezar. Sin embargo, la creación y el formulario de compilación
  aceptan `1` y `v2` y los completan a `1.0`/`2.0`, y `validate_build_fields`
  los declara válidos a propósito («el campo es libre»).
- **Causa.** `FlangCompiler.parse_details_xml()` guardaba la versión cruda del
  archivo. Todos los nombres canónicos (`format_package_folder`,
  `format_iflapp_filename`) exigen `X.x`, así que `_validate_metadata_naming()`
  abortaba el build y, en la ruta del CLI que llama a `create_package()` sin
  pasar por `run()`, `format_package_folder()` lanzaba un `ValueError` no
  capturado. `normalize_version_base` sólo se aplicaba al crear el proyecto, en
  el CLI de creación y en el formulario, nunca a los metadatos leídos del disco.
- **Solución.** `_canonical_version()` repara la versión en `parse_details_xml`,
  la frontera por la que entran los metadatos: sólo toca lo que no parsea como
  versión canónica (`1` → `1.0`, `v2` → `2.0`, sin números → `1.0`, igual que
  la creación) y conserva intacto un valor canónico con marca temporal
  (`v1.0-26.12-02.03`) para no perder el timestamp del proyecto.
- **Pruebas.** `tests/test_metadata_version_repair.py` (5 casos): `1` → `1.0`,
  `v2` → `2.0`, la versión canónica con timestamp se conserva, `abc` cae a
  `1.0`, la comprobación de nombres acepta la versión reparada y un build
  `zipapp` completo produce la carpeta canónica
  `Influent.portableapp.v1.0-…-Danenone`. Cuatro de los cinco fallan con el
  código anterior. Verificado además con el CLI real:
  `--buildthis … --compiler zipapp` genera
  `Influent.portableapp.v1.0-26.12-02.05-Danenone.iflapp` (antes salía con 1).
  Suite completa: 2437 pasan, 1 omitida, 73 subtests; `pyflakes` y `py_compile`
  limpios.
- **Cierre.** Publicado en `main`. Sin observación: el resultado es
  determinista y está cubierto por la suite. Sin release: siguen abiertos #86,
  #87, #88, #131, #134 y el acceso denegado de #133; Q-046 y Q-047 esperan la
  decisión del propietario.

## 2026-12-13 — El sidebar se pliega y despliega con su animación (R-3a7c5e92, ciclo 240)

Corrección **R-3a7c5e92** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación.

- **Síntoma.** Pulsar el botón de plegar o desplegar la barra lateral cambiaba
  su ancho de golpe, sin la transición de 220 ms que describe el código. El
  salto era visible tanto al plegar como al desplegar.
- **Causa.** `_apply_sidebar_state()` fijaba `maximumWidth` al ancho final y
  adelantaba `minimumWidth` a ese mismo valor *antes* de crear la animación.
  El valor de inicio y el de destino coincidían, así que `animate_property()`
  animaba de 60 a 60 o de 270 a 270; además el mínimo ya forzaba el ancho
  final. Reproducido en offscreen: tras `toggle_sidebar()` el ancho era 60 al
  instante y no cambiaba durante los 220 ms siguientes.
- **Solución.** Se captura el ancho actual como inicio y se anima
  `maximumWidth` desde ahí hasta el destino. Durante la transición el mínimo se
  mantiene en 60 y sólo se fija al ancho final en `on_finished`, para que no
  adelante el resultado. Sin ventana visible (modo compacto al arrancar) se
  aplica el ancho final de una vez y no se crea animación: el primer fotograma
  ya sale plegado.
- **Pruebas.** `tests/test_sidebar_collapse_animation.py` (3 casos): al plegar
  el ancho no salta al valor final y termina en 60; al desplegar se mantiene en
  60 mientras dura la transición y termina en el ancho del usuario; el modo
  compacto arranca ya plegado y sin animación. Los tres fallan con el código
  anterior. Suite completa: 2432 pasan, 1 omitida, 73 subtests; `pyflakes` y
  `py_compile` limpios.
- **Cierre.** Publicado en `main`. Sin observación: la transición es
  determinista y está cubierta por la suite. Sin release: siguen abiertos #86,
  #87, #88, #131, #134 y el acceso denegado de #133; Q-046 y Q-047 esperan la
  decisión del propietario.

## 2026-12-12 — El reinicio tras una actualización ya no interrumpe una compilación (R-9f2b7c41, ciclo 239)

Corrección **R-9f2b7c41** (auditoría interna, sin reporte externo). No cambia el
motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación. Tampoco implementa Q-046: la aplicación
automática de commits sigue pendiente de la decisión del propietario.

- **Síntoma.** Si un parche terminaba de aplicarse mientras la aplicación
  empaquetaba un proyecto, el supervisor de reinicio cerraba la ventana en
  400 ms y el build se perdía. Además, cuando el reinicio automático estaba
  desactivado (`PM_UPDATE_RESTART=0`) o el supervisor no podía arrancar, el
  aviso decía que la actualización estaba lista sin pedir reiniciar.
- **Causa.** `_restart_after_update()` no consultaba el estado del `BuildThread`
  y devolvía sólo un booleano; `_on_self_update_finished()` ignoraba ese
  resultado y siempre mostraba el texto de éxito.
- **Solución.** `_build_in_progress()` consulta `build_thread.isRunning()` y
  `_restart_after_update()` devuelve `started`, `build` o `manual`. Con un build
  en curso no se lanza el supervisor y el aviso usa
  `updates.restart_after_build` («reinicia cuando termine la compilación»); si
  el reinicio automático está apagado o el supervisor falla, se conserva el
  texto que ya pide reiniciar a mano. La clave nueva viaja en los catorce
  catálogos (`tools/translations_updates.py` + `lang/es.json`/`lang/en.json`,
  regenerados con `python -m tools.generate_lang_files`).
- **Pruebas.** `tests/test_patch_watch_ui.py`: el reinicio no interrumpe un
  build en curso, el caso sin reinicio automático se informa como manual y el
  aviso final usa el texto de «reinicia al terminar» en vez del SHA. Suite
  completa: 2429 pasan, 1 omitida, 73 subtests; `pyflakes` y `py_compile`
  limpios.
- **Cierre.** Publicado en `main`. En observación hasta el 2026-12-15 para
  confirmar en Windows que una actualización durante un build no cierra la
  ventana. Sin release: siguen abiertos #86, #87, #88, #131, #134 y el acceso
  denegado de #133; Q-046 y Q-047 esperan la decisión del propietario.

## 2026-12-12 — El icono del proyecto en MoonFix ya no depende del directorio actual (R-8c4e2a17, ciclo 238)

Corrección **R-8c4e2a17** (auditoría interna del asistente MoonFix, sin reporte
externo). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación.

- **Síntoma.** La cabecera de cada proyecto del asistente MoonFix se quedaba sin
  el icono del proyecto: pasaba con un proyecto Linux (sólo `app/app-icon.png`)
  y también al abrir MoonFix desde otra carpeta, donde el respaldo tampoco
  existía.
- **Causa.** `create_project_page()` buscaba únicamente `app/app-icon.ico`
  dentro del proyecto y, si faltaba, `os.getcwd()/app/app-icon.ico`. Es el mismo
  defecto de familia que R-2f6a9c41 (icono de la aplicación) y R-4f2a8c73
  (entrada del TUI): una ruta resuelta desde el CWD en vez de desde el proyecto
  o la instalación.
- **Solución.** `project_icon_path()` prueba `app/app-icon.ico` y
  `app/app-icon.png` del proyecto y, si no hay, devuelve el icono absoluto de la
  instalación (`platform_detect.detect_platform_info().icon_path`). El módulo ya
  no usa `os.getcwd()`.
- **Pruebas.** `tests/test_moonfix_wizard.py` (4 casos nuevos): un proyecto con
  sólo PNG muestra la cabecera con imagen, preferencia del ICO, respaldo al
  icono de la instalación desde otra carpeta y guarda contra `os.getcwd()` en el
  módulo. Los dos casos de cabecera fallan con el código anterior (pixmap nulo).
  Suite completa: 2426 pasan, 1 omitida, 73 subtests; `pyflakes` y `py_compile`
  limpios.
- **Cierre.** Publicado en `main`. Sin observación: es determinista y está
  cubierto por pruebas. Sin release: siguen abiertos #86, #87, #88, #131, #134 y
  el acceso denegado de #133; Q-046 y Q-047 esperan la decisión del propietario.

## 2026-12-12 — El TUI ya no depende del directorio actual para relanzar el CLI (R-4f2a8c73, ciclo 237)

Corrección **R-4f2a8c73** (auditoría interna del TUI, sin reporte externo).
No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación.

- **Síntoma.** Al abrir el TUI desde otra carpeta (`python
  /ruta/packagemaker.py --tui` con el CWD en Descargas, por ejemplo), crear un
  proyecto, compilar uno del gestor o repararlo con MoonFix fallaba: el proceso
  relanzado era `<carpeta-actual>/packagemaker.py`, que no existe.
- **Causa.** `_screen_create`, `_build_project_command` y
  `_moonfix_project_direct` construían la entrada como
  `Path(os.getcwd()) / "packagemaker.py"`. Es el mismo defecto de familia que
  R-9c4e7b21 (versión), R-5d7c3a82 (`settings.json` legado) y R-2f6a9c41
  (icono): una ruta resuelta desde el CWD en vez de desde la instalación.
- **Solución.** `_packagemaker_entry()` devuelve el `packagemaker.py` real
  (carpeta del módulo, con `sys.argv[0]` como respaldo) y `_cli_prefix()` arma
  el comando con el intérprete o, en un bundle congelado, con el propio
  binario. Las tres rutas comparten el mismo prefijo.
- **Pruebas.** `tests/test_tui_entry_path.py` (6 casos): entrada real con el
  CWD en otra carpeta, prefijo del CLI, comandos de compilar, crear y MoonFix, y
  el modo congelado. Con el código anterior la entrada apuntaba al CWD y los
  comandos usaban una ruta inexistente. Suite completa: 2422 pasan, 1 omitida,
  73 subtests; `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main`. Sin observación: es determinista y está
  cubierto por pruebas. Sin release: siguen abiertos #86, #87, #88, #131,
  #134 y el acceso denegado de #133; Q-046 y Q-047 esperan la decisión del
  propietario.

## 2026-12-12 — El icono de la aplicación ya no depende del directorio de trabajo (R-2f6a9c41, ciclo 236)

Corrección **R-2f6a9c41** (auditoría interna del arranque, sin reporte externo).
No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación.

- **Síntoma.** Al abrir PackageMaker desde otra carpeta (`python
  /ruta/packagemaker.py` con el CWD en Descargas, por ejemplo), la ventana y la
  titlebar se quedaban sin icono y el icono que el build copia al proyecto
  nuevo tampoco aparecía. Arrancando desde la carpeta de la aplicación todo se
  veía bien.
- **Causa.** `platform_detect._icon_path()` devolvía una ruta **relativa**
  (`app/app-icon.png`), y `packagemaker.IPM_ICON_PATH` se comprobaba con
  `os.path.exists()` desde el CWD. Si el CWD no era la instalación, el archivo
  «no existía»: `ensure_linux_icon_support()` no encontraba nada y los usos de
  `IPM_ICON_PATH` (icono de ventana, titlebar y `shutil.copy` del build) caían
  al respaldo vacío. Es el mismo defecto de familia que R-9c4e7b21 (versión) y
  R-5d7c3a82 (`settings.json` legado).
- **Solución.** `_icon_path()` busca `app/app-icon.png` (con `.ico` como
  respaldo) en las raíces de la instalación —bundle congelado, carpeta del
  ejecutable, carpeta del módulo y, al final, el CWD— reutilizando
  `app_version.details_xml_roots()`, y devuelve siempre una ruta absoluta. El
  respaldo sin archivo también es absoluto, junto a la instalación. En el
  arranque, `ensure_linux_icon_support()` recibe la carpeta de
  `packagemaker.py` en vez de `os.getcwd()`.
- **Pruebas.** `tests/test_app_icon_path.py` (7 casos): ruta absoluta e
  independiente del CWD con la instalación real, preferencia PNG en Linux e ICO
  en Windows, respaldo a ICO, búsqueda en varias raíces y respaldo absoluto sin
  archivo; además un subproceso que importa `packagemaker` con el CWD en otra
  carpeta y comprueba que `IPM_ICON_PATH` es absoluto y existe. El primer caso
  y el subproceso fallan con el código anterior. Suite completa: 2416 pasan,
  1 omitida, 73 subtests; `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main`. Sin observación: es determinista y está
  cubierto por pruebas. Sin release: siguen abiertos #86, #87, #88, #131,
  #134 y el acceso denegado de #133; Q-046 y Q-047 esperan la decisión del
  propietario.

## 2026-12-12 — El detector de dependencias del editor ya no confunde ejemplos con imports (R-4b8d6e21, ciclo 235)

Corrección **R-4b8d6e21** (auditoría interna del editor, sin reporte externo).
No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación.

- **Síntoma.** Abrir un guion con un `import pandas` dentro de un docstring o de
  un comentario hacía que el editor lo añadiera a `requirements.txt` y lanzara
  `pip install pandas`, aunque el código no lo usara. Al revés, un
  `import os, requests` sólo registraba `os`: `requests` no se añadía ni se
  instalaba, y el guion fallaba al ejecutarse.
- **Causa.** `detect_imports_from_source()` recorría el texto con dos
  expresiones regulares por línea. No distinguía código de cadenas ni
  comentarios, y la primera captura de `^\s*import\s+([\w.]+)` se quedaba con el
  primer nombre de una lista separada por comas.
- **Solución.** El fuente se analiza con `ast`: `ast.Import` aporta todos los
  alias (incluidos los separados por comas) y `ast.ImportFrom` sólo cuenta con
  `level == 0`, así que los imports relativos (`from . import x`) no se tratan
  como paquetes de PyPI. Si el archivo aún no compila (el editor guarda código a
  medio escribir), se conserva el escaneo por líneas, ahora con todos los
  nombres de la lista.
- **Pruebas.** `tests/test_dependency_import_parsing.py` (7 casos): imports en
  docstring y comentario ignorados, listas con comas completas, imports
  relativos descartados, imports dentro de funciones y `try`, respaldo ante un
  fuente incompleto, filtros de stdlib/PyQt6/módulo local y módulos con puntos.
  Los dos primeros fallan con el código anterior. Suite completa: 2409 pasan,
  1 omitida, 73 subtests; `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main`. Sin observación: el resultado es determinista
  y está cubierto por pruebas. Sin release: siguen abiertos #86, #87, #88, #131,
  #134 y el acceso denegado de #133; Q-046 y Q-047 esperan la decisión del
  propietario.

## 2026-12-12 — El `settings.json` antiguo ya no pisa las preferencias en cada arranque (R-5d7c3a82, ciclo 234)

Corrección **R-5d7c3a82** (auditoría interna del arranque, sin reporte externo).
No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación.

- **Síntoma.** Quien conservaba el `config/settings.json` de una versión
  anterior veía volver el idioma, las carpetas de proyectos, el modo de
  pantalla y los colores a los valores de ese archivo en cada arranque: cambiar
  el idioma en la interfaz no se mantenía al reiniciar. Además, la ruta se
  resolvía desde `os.getcwd()`, así que lanzar PackageMaker desde otra carpeta
  no encontraba su archivo legado y podía leer el `config/settings.json` de un
  proyecto abierto.
- **Causa.** `load_merged_app_config()` llamaba a `migrate_from_legacy_config()`
  siempre que el archivo existía, sin recordar que ya se había importado (el
  docstring prometía «una sola vez»), y `packagemaker.CONFIG_FILE` se construía
  con `os.getcwd()`. La migración escribe `language`, `base_dir`,
  `fluthin_apps`, `display_mode`, `interface_color`, `auto_color`, `touch_mode`,
  `dpi_scale` y `device_simulation`, así que el archivo legado ganaba a
  `data/pm.data` en cada inicio.
- **Solución.** `load_merged_app_config()` sólo migra si
  `legacy_config_migrated` no está en `pm.data`; un archivo ilegible no se marca
  y se reintenta tras repararlo. `legacy_settings_path()` resuelve la ruta
  junto a la instalación (`_app_root()`) y `packagemaker.CONFIG_FILE` la usa,
  en vez del directorio de trabajo.
- **Pruebas.** `tests/test_legacy_config_migration.py` (6 casos): un cambio del
  usuario posterior a la migración sobrevive al siguiente arranque, un archivo
  ausente no bloquea una migración futura, uno roto se reintenta al repararlo,
  un documento que no es objeto no se marca, la ruta ignora el directorio de
  trabajo y el módulo principal resuelve `CONFIG_FILE` junto a la instalación
  (subproceso con otro `cwd`). El primer caso y el de la ruta fallan con el
  código anterior.
- **Cierre.** Publicado en `main`. Sin observación: es determinista y está
  cubierto por pruebas. Sin release: siguen abiertos #86, #87, #88, #131,
  #134 y el acceso denegado de #133; Q-046 y Q-047 esperan la decisión del
  propietario.

## 2026-12-12 — La página Crear ya no sobrescribe un proyecto existente (R-8f1c4d72, ciclo 233)

Corrección **R-8f1c4d72** (auditoría interna del flujo de creación, sin reporte
externo). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación.

- **Síntoma.** Crear desde la página Crear un proyecto con el mismo publisher,
  app, versión y plataforma dentro del mismo minuto reescribía el guion, el
  `README`, la `LICENSE`, el `updater.py`, el `autorun`, la configuración y
  `details.xml` del proyecto anterior sin avisar. El código editado por el
  usuario se perdía y no quedaba copia.
- **Causa.** `on_github_verification_finished()` calculaba `created_new` sólo
  para decidir si borraba la carpeta tras un fallo, y llamaba a
  `create_project_from_templates()` sobre la ruta canónica existente, que
  escribe las plantillas encima. El asistente, el panel del dashboard y el CLI
  ya pedían confirmación (o exigían `--force`); la página Crear se quedó sin
  esa puerta.
- **Solución.** `_confirm_existing_project_overwrite()` pregunta con
  `create.existing_project_title`/`create.existing_project_message` (claves ya
  traducidas en los catorce catálogos) cuando la carpeta existe y aborta el
  flujo si el usuario no confirma; con una carpeta nueva no pregunta nada. El
  rechazo deja el estado en la barra de la página y restaura los controles.
- **Pruebas.** `tests/test_create_project_overwrite_guard.py`: tres casos con el
  flujo real de la página (`PackageTodoGUI.on_github_verification_finished`),
  la marca temporal fija y el diálogo interceptado. El guion del usuario
  sobrevive al rechazo, se reemplaza al confirmar y la creación nueva no
  pregunta. Los dos primeros fallan con el código anterior. Suite completa:
  2396 pasan, 1 omitida, 73 subtests; `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main`. Sin observación: es determinista y está
  cubierto por pruebas. Sin release: siguen abiertos #86, #87, #88, #131,
  #134 y el acceso denegado de #133; Q-046 y Q-047 esperan la decisión del
  propietario.

## 2026-12-12 — El editor ya no borra el `requirements.txt` del usuario (R-7a5d2c91, ciclo 232)

Corrección **R-7a5d2c91** (auditoría interna del editor, sin reporte externo).
No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación.

- **Síntoma.** Abrir un `.py` en el editor con la comprobación automática de
  dependencias activa reescribía `requirements.txt` con la lista generada.
  Desaparecían los pines de versión, los comentarios y las dependencias
  escritas a mano; una dependencia como `requests==2.31.0` se sustituía por
  `requests`.
- **Causa.** `DependencyChecker._write_requirements_txt()` comparaba el cuerpo
  generado como subcadena del archivo y, si no estaba, escribía
  `header + body` sobre el destino completo. La comparación por texto hacía
  que un pin nunca coincidiera con el nombre pelado.
- **Solución.** `merge_requirements()` conserva el archivo y añade sólo los
  paquetes que aún no están declarados, comparando por nombre de paquete
  (`requests[security]>=2` cuenta como `requests`). La escritura pasa por
  `file_ops.write_text_atomic()` y un archivo antiguo en otra codificación se
  conserva con reemplazos en lugar de perderse. Si el archivo no se puede leer,
  no se toca.
- **Pruebas.** `tests/test_requirements_merge.py` (11 casos): pines,
  comentarios y dependencias manuales se conservan, no se duplican paquetes,
  se aceptan extras y especificadores, se respeta la ausencia de salto final,
  el encabezado sólo aparece en archivos nuevos y un fallo de escritura deja el
  archivo anterior intacto. Los casos de conservación fallan con el código
  anterior. `tests/test_non_utf8_sources.py` sigue cubriendo la normalización
  de un archivo no UTF-8.
- **Cierre.** Publicado en `main`. Sin observación: es determinista y está
  cubierto por pruebas. Sin release: siguen abiertos #86, #87, #88, #131,
  #134 y el acceso denegado de #133; Q-046 y Q-047 esperan la decisión del
  propietario.

## 2026-12-12 — Un reporte encolado ya no se reenvía en cada arranque (R-3e8b5c72, ciclo 232)

Corrección **R-3e8b5c72** (auditoría interna de la cola de reportes, sin
reporte externo). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación.

- **Síntoma.** Un tirón de arranque o una excepción que se encolaba sin sesión
  y se publicaba después con «Reintentar» volvía a encolarse en el siguiente
  inicio. El issue recibía un comentario nuevo en cada arranque y la cola
  gastaba una petición de la API cada vez.
- **Causa.** `crash_capture` registra la huella en `report_sent.json` cuando
  envía en directo, pero el camino de la cola (`report_queue.drain()`) no la
  registraba: `already_sent()` seguía devolviendo `False` después de publicar
  el issue.
- **Solución.** `drain()` llama a `record_sent()` por cada entrada enviada con
  huella. Un envío fallido no la marca y la entrada sigue pendiente.
- **Pruebas.** `tests/test_report_flush.py` gana tres casos: una huella
  enviada queda registrada y ya no se vuelve a encolar, una fallida sigue
  pendiente y los reportes manuales sin huella se envían igual. El primero
  falla con el código anterior.
- **Cierre.** Publicado en `main`. Sin observación: es determinista y está
  cubierto por pruebas. Sin release: siguen abiertos #86, #87, #88, #131,
  #134 y el acceso denegado de #133; Q-046 y Q-047 esperan la decisión del
  propietario.

## 2026-12-12 — El guardado atómico conserva los permisos de los archivos (R-3a7d9c52, ciclo 231)

Corrección **R-3a7d9c52** (auditoría interna de la persistencia local, sin
reporte externo). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación.

- **Síntoma.** Guardar un script ejecutable desde el editor le quitaba el
  permiso de ejecución (`0755` → `0600`) y lo dejaba sólo legible por su dueño.
  Cualquier archivo existente que pasara por `write_*_atomic` cambiaba de
  permisos, y todo archivo nuevo quedaba en `0600`.
- **Causa.** `write_bytes_atomic()` y `write_text_atomic()` creaban el temporal
  con `tempfile.mkstemp`, que fuerza `0600`, y lo sustituían por el destino con
  `os.replace`: el reemplazo hereda el modo del temporal y se pierden los
  permisos del archivo anterior. Lo introdujo la corrección de escritura
  atómica R-5c8d1e74. Reproducido: un `run.sh` en `0755` quedaba en `0600` tras
  `write_text_atomic`.
- **Solución.** `_create_temp_file()` abre el temporal con `O_EXCL` y el modo
  del destino existente (con `chmod` explícito para que el umask no lo filtre)
  o `0o600` si es nuevo; `write_*_atomic` aceptan `mode` para los archivos
  nuevos. El editor pasa `mode=0o666` para que un archivo nuevo respete el
  umask, como hacía `open(..., 'w')`. La caché de sesión y las configuraciones
  conservan el `0600` seguro.
- **Pruebas.** `tests/test_editor_atomic_save.py` gana
  `TestAtomicWritePermissions` (5 casos) y un caso de editor: conserva `0755`
  en texto, `0640` en bytes y `0600` en JSON, respeta el umask con
  `mode=0o666`, deja `0600` por defecto y crea el archivo nuevo del editor con
  `0644`. Los casos de conservación fallan con el código anterior.
- **Cierre.** Publicado en `main`. Sin observación: es determinista y está
  cubierto por pruebas. Sin release: siguen abiertos #86, #87, #88, #131,
  #134 y el acceso denegado de #133; Q-046 y Q-047 esperan la decisión del
  propietario.


## 2026-12-12 — El editor guarda los archivos de código de forma atómica (R-5c8d1e74, ciclo 230)

Corrección **R-5c8d1e74** (auditoría interna de la persistencia local, sin
reporte externo). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación.

- **Síntoma.** Guardar desde el editor de código (`pmCodeEditor`) podía dejar el
  archivo del usuario vacío o incompleto y perder su contenido anterior. El
  mismo defecto de escritura no atómica ya corregido en la configuración
  (`R-4c8e2a75`) y en los ajustes del editor (`R-9d3f5a18`) seguía vivo en el
  guardado de los archivos que el usuario edita.
- **Causa.** `EditorWindow._write_file()` abría el destino con
  `open(path, 'w', encoding='utf-8')` y escribía el texto directamente. Ese
  `open` trunca el archivo antes de la primera escritura, así que un disco
  lleno, un cierre forzado o un destino bloqueado por otro proceso dejaba el
  archivo a medias. Reproducido con el reemplazo bloqueado: con el código
  anterior el archivo pasaba a contener el texto nuevo (o quedaba creado a
  medias) aunque la escritura fallara.
- **Solución.** Nuevo `file_ops.write_text_atomic()`: escribe un temporal en la
  misma carpeta, hace `fsync` y sustituye el destino con `replace_file()`. Usa
  modo texto para conservar la traducción de fin de línea del sistema que hacía
  `open(..., 'w')`. `_write_file()` lo usa; si la escritura o el reemplazo
  fallan, el archivo anterior queda intacto, no se deja ningún temporal y el
  editor sigue mostrando el aviso de error.
- **Pruebas.** `tests/test_editor_atomic_save.py` (5 casos): ida y vuelta del
  ayudante sin temporales, conservación del archivo anterior ante un fallo de
  reemplazo, guardado real del texto del editor, conservación del contenido
  previo cuando falla el guardado y ausencia de archivo parcial al fallar uno
  nuevo. Los dos casos de fallo fallan con el código anterior.
- **Cierre.** Publicado en `main`. Sin observación: es determinista y está
  cubierto por pruebas. Sin release: siguen abiertos #86, #87, #88, #131, #134
  y el acceso denegado de #133; Q-046 y Q-047 esperan la decisión del
  propietario.

## 2026-12-12 — Guardar el intérprete desde el editor no borra los proyectos recientes (R-9d3f5a18, ciclo 229)

Corrección **R-9d3f5a18** (auditoría interna de la persistencia local, sin
reporte externo). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de compilación.

- **Síntoma.** Al abrir «Configurar intérprete» en el editor y aceptar, la
  lista de proyectos recientes del panel desaparecía. El panel y el editor
  comparten `data/pmCodeEditor/editor_config.json`.
- **Causa.** `EditorWindow._save_editor_config()` escribía sólo el diccionario
  del diálogo (`exclude_pyqt`, `exclude_local`, `auto_check`,
  `default_interpreter`) sobre el archivo completo, así que `recent_projects`
  se perdía. Además abría el destino con `open(..., "w")` y serializaba con
  `json.dump()` directamente: el mismo truncado no atómico de R-4c8e2a75.
  Reproducido con un archivo que tenía dos recientes: tras guardar los ajustes
  el documento quedaba sólo con las cuatro claves.
- **Solución.** `save_editor_settings()` lee el documento existente, actualiza
  sólo las claves del diálogo y lo sustituye con
  `file_ops.write_json_atomic()`. Un documento corrupto o que no sea objeto se
  reemplaza; si la escritura falla, el archivo anterior queda intacto y la
  función devuelve `False` sin lanzar.
- **Pruebas.** `tests/test_editor_settings_merge.py` (7 casos): conserva
  `recent_projects` y claves ajenas, crea el archivo, reemplaza un JSON
  corrupto o no-objeto, conserva el documento anterior ante un fallo de
  escritura, no deja temporales y comprueba el cableado de
  `EditorWindow._save_editor_config`. Los casos de fusión y de fallo de
  escritura fallan con el código anterior.
- **Cierre.** Publicado en `main`. Sin observación: es determinista y está
  cubierto por pruebas. Sin release: siguen abiertos #86, #87, #88, #131, #134
  y el acceso denegado de #133; Q-046 y Q-047 esperan la decisión del
  propietario.

## 2026-12-12 — La configuración de editores y de Python portables se guarda de forma atómica (R-4c8e2a75, ciclo 228)

Corrección **R-4c8e2a75** (auditoría interna de la persistencia local, sin
reporte externo). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación.

- **Síntoma.** Un valor no serializable o un cierre a mitad de escritura
  dejaba `config/project_config.json` truncado. `ProjectConfig.get_config()`
  devolvía `{}` y se perdía el editor elegido para **todos** los proyectos;
  `set_project_editor()` volvía a escribir sólo la última entrada. El
  `config.json` de los Python portables (`lib/python_portable_manager.py`)
  tenía el mismo defecto: un archivo truncado hacía que el gestor arrancara sin
  instalaciones registradas y volviera a ofrecer descargas ya hechas.
- **Causa.** Ambos consumidores abrían el destino con `open(..., "w")` y
  serializaban con `json.dump()` directamente sobre él. El truncado ocurre
  antes de la primera escritura y `json.dump()` escribe a medida que recorre los
  datos, así que cualquier fallo deja JSON incompleto. Reproducido con
  `save_config({"projects": {"/p": "code"}, "bad": {1, 2}})`: el archivo
  conservaba `"bad":` a medias y la carga siguiente devolvía `{}`.
- **Solución.** `ProjectConfig.save_config()` y
  `PythonPortableManager._save_config()` pasan por
  `file_ops.write_json_atomic()`: serializa antes de tocar el disco y sustituye
  el destino con un temporal de la misma carpeta, `fsync` y
  `replace_file()`. Si la serialización o el reemplazo fallan, el archivo
  anterior queda intacto y no se deja ningún temporal. Se mantiene el contrato
  existente: `save_config()` no lanza y `_save_config()` devuelve `False`.
- **Pruebas.** `tests/test_atomic_local_state.py` gana `TestProjectConfig` (3
  casos) y `TestPortableManagerConfig` (2 casos): escritura atómica sin
  temporales, valor no serializable que conserva el archivo anterior y fallo de
  reemplazo que conserva el archivo anterior. Tres de los cinco fallan con el
  código anterior. Suite completa y `pyflakes` limpios.
- **Cierre.** Publicado en `main`. Sin observación: es determinista y está
  cubierto por las pruebas. Sin release: siguen abiertos #86, #87, #88, #131,
  #134 y el acceso denegado de #133, y Q-046/Q-047 esperan la decisión del
  propietario.

## 2026-12-11 — Los archivos de estado local se sustituyen de forma atómica (R-8e4c1a72, ciclo 227)

Corrección **R-8e4c1a72** (auditoría interna de la persistencia local, sin
reporte externo). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de compilación.

- **Síntoma.** Los cinco archivos de estado que aún se escribían directo sobre
  su destino podían quedar truncados tras un corte de energía, un cierre
  forzado o un valor que `json` no sabe serializar. Cada uno perdía algo
  distinto: `editor_config.json` olvidaba los proyectos recientes y el
  intérprete elegido (el arranque siguiente cargaba los valores por defecto),
  `report_sent.json` repetía reportes ya enviados, `patch_state.json` volvía a
  anunciar un parche ya aplicado y perdía la marca de `applied_commit`,
  `session.cache` obligaba a pasar otra vez por el formulario de GitHub y
  `aide_history.json` borraba la conversación guardada de AIDE.
- **Causa.** `open(..., "w")` y `Path.write_text()`/`write_bytes()` truncan el
  destino antes de escribir; entre el truncado y el final de la escritura el
  archivo está incompleto. Es el mismo defecto que ya se corrigió en
  `data/pm.data` (R-6c3b1e48) y en la cola de reportes (R-7d4e2a61), pero
  estos cinco consumidores seguían escribiendo directo.
- **Solución.** `lib/file_ops.py` gana `write_bytes_atomic()` y
  `write_json_atomic()`: crean un temporal único con `tempfile.mkstemp()` en la
  misma carpeta, hacen `flush()` y `fsync()` y sustituyen el destino con
  `replace_file()` (que reintenta si Windows mantiene el archivo bloqueado). Si
  algo falla, el temporal se borra y el archivo anterior queda intacto.
  `write_json_atomic()` serializa antes de tocar el disco, así que un valor no
  serializable ya no trunca el destino. `replace_file()` acepta `attempts` y
  `delay` opcionales. Lo usan `pm_dashboard.save_config()`,
  `report_queue.record_sent()`, `patch_watch.write_state()`,
  `session_cache.save_session()` y `aide_history._write_all()` (que además deja
  de compartir un `.tmp` de nombre fijo).
- **Pruebas.** `tests/test_atomic_local_state.py` (15 casos): contrato de los
  dos ayudantes (ida y vuelta, carpeta padre, sin temporales, valor no
  serializable y reemplazo fallido que conservan el archivo anterior) y el
  mismo contrato en cada consumidor. Diez de los quince fallan con el código
  anterior; los cinco restantes cubren el camino correcto. Suite completa y
  `pyflakes` limpios.
- **Cierre.** Publicado en `main`. Sin observación: es determinista y está
  cubierto por las pruebas. Sin release: siguen abiertos #86, #87, #88, #131,
  #134 y el acceso denegado de #133, y Q-046/Q-047 esperan la decisión del
  propietario.

## 2026-12-11 — `data/pm.data` se sustituye de forma atómica (R-6c3b1e48, ciclo 226)

Corrección **R-6c3b1e48** (auditoría interna de la persistencia, sin reporte
externo). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de compilación.

- **Síntoma.** Un `pm.data` truncado dejaba la aplicación con los valores por
  defecto: sin preferencias, sin carpeta de proyectos y sin sesión de GitHub.
  `PMDataStore.load()` ya contemplaba «un pm.data truncado por un corte de
  energía», así que el fallo estaba previsto pero se aceptaba como inevitable.
- **Causa.** `save()` abría el destino con `"w"` —que lo trunca— y serializaba
  dentro: entre el truncado y el final de `json.dump()` cualquier corte deja
  JSON incompleto. Un valor que `json` no puede serializar (un `set` en una
  preferencia, por ejemplo) también truncaba el archivo, porque `dump()`
  escribe sobre el destino a medida que recorre los datos.
- **Solución.** `save()` crea un temporal único con `tempfile.mkstemp()` en la
  misma carpeta, hace `flush()` y `fsync()`, y sustituye el destino con
  `file_ops.replace_file()` (que reintenta si Windows mantiene el archivo
  bloqueado). Si algo falla, el temporal se borra y el `pm.data` anterior queda
  intacto; `save()` sigue devolviendo `False` ante un error del sistema.
- **Pruebas.** `tests/test_pm_data_atomic_save.py` (4 casos): ida y vuelta sin
  temporales, valor no serializable que deja el archivo anterior intacto,
  reemplazo fallido que devuelve `False` sin tocar el archivo y el temporal
  creado junto al destino. El caso del valor no serializable falla con el
  código anterior y deja el archivo en `"imposible": ` sin cerrar. Además, con
  un bucle de guardado continuo interrumpido con `SIGKILL` en un punto
  aleatorio, el código anterior dejó 11 de 12 archivos corruptos y el nuevo 12
  de 12 válidos. Suite completa: 2341 pasan, 1 omitida, 73 subtests;
  `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main`. Sin observación: es determinista y está
  cubierto por las pruebas. Sin release: siguen abiertos #86, #87, #88, #131,
  #134 y el acceso denegado de #133, y Q-046/Q-047 esperan la decisión del
  propietario.

## 2026-12-11 — La cola de reportes pendientes también se guarda de forma atómica (R-7d4e2a61, ciclo 226)

Corrección **R-7d4e2a61** (auditoría interna de la cola de reportes, sin
reporte externo). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de compilación.

- **Síntoma.** Un `report_queue.json` truncado se leía como cola vacía
  (`_read()` devuelve `[]` ante un `ValueError`), así que los reportes de fallo
  pendientes de enviar desaparecían sin aviso.
- **Causa.** `_write()` volcaba la lista con `Path.write_text()` sobre el
  destino: el archivo se trunca antes de escribir y un cierre forzado a mitad
  deja JSON incompleto.
- **Solución.** Mismo patrón que `pm.data`: temporal único con
  `tempfile.mkstemp()` en la misma carpeta, `flush()` + `fsync()` y
  `file_ops.replace_file()`. `enqueue()` sigue devolviendo `False` si no se
  pudo persistir.
- **Pruebas.** `tests/test_report_flush.py` gana tres casos: no quedan
  temporales, un valor no serializable deja la cola anterior intacta y un
  reemplazo fallido devuelve `False` sin tocar el archivo (con el código
  anterior se escribía directo y devolvía `True`). Suite completa: 2341
  pasan, 1 omitida, 73 subtests; `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main`. Sin observación: es determinista y está
  cubierto por las pruebas. Sin release: siguen abiertos #86, #87, #88, #131,
  #134 y el acceso denegado de #133, y Q-046/Q-047 esperan la decisión del
  propietario.

## 2026-12-11 — El proyecto más reciente se elige por sus metadatos, no por la fecha de la carpeta (R-3a9f6c25, ciclo 225)

Corrección **R-3a9f6c25** (auditoría interna del localizador de proyectos, sin
reporte externo). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de compilación.

- **Síntoma.** Con dos proyectos hermanos del mismo publisher y app (dos
  versiones de `Influent.demo`), `locate_project()` devolvía el proyecto cuya
  **carpeta** se había tocado más tarde, no el que se guardó más recientemente.
  Un proyecto guardado ayer pero cuya carpeta recibió un archivo nuevo hoy
  ganaba a otro guardado hace una hora; con fechas parecidas decidía el orden
  alfabético del sistema de archivos. El build y el CLI podían compilar la
  versión equivocada al no encontrar la pedida.
- **Causa.** `rank()` ordenaba por `path.stat().st_mtime`, el mtime del
  directorio. Ese valor cambia al crear o borrar archivos dentro (incluidos
  `build/` y `dist/`), no al guardar el proyecto. La prueba existente
  `test_without_version_the_newest_wins` ajustaba el mtime de `details.xml` y
  pasaba por casualidad, porque creaba las carpetas en el mismo orden.
- **Solución.** `project_recency()` toma el mtime de `details.xml` (el archivo
  que se reescribe al guardar) y sólo cae al de la carpeta si no se puede leer.
  `locate_project()` lo usa para el desempate y `tui._list_projects()` para el
  mismo orden en la lista de proyectos.
- **Pruebas.** `tests/test_project_locator_fields.py::RecencyTests` con tres
  casos que fallan con el código anterior: el orden sin versión, el respaldo de
  una versión desconocida y el listado de la TUI, todos con la carpeta y el
  `details.xml` en fechas contradictorias. Suite completa: 2334 pasan, 1
  omitida, 73 subtests; `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main`. Sin observación: es determinista y está
  cubierto por las pruebas. Sin release: siguen abiertos #86, #87, #88, #131,
  #134 y el acceso denegado de #133, y Q-046/Q-047 esperan la decisión del
  propietario.

## 2026-12-11 — Las pruebas previas encuentran los guiones aunque la ruta contenga `build/` (R-5f2a7c94, ciclo 224)

Corrección **R-5f2a7c94** (auditoría interna de las pruebas previas del build, sin
reporte externo). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de compilación.

- **Síntoma.** Un proyecto guardado en una carpeta cuyo camino incluye `build/`,
  `dist/`, `venv/` o `node_modules/` (por ejemplo `C:\build\MiApp`) se quedaba
  sin pruebas previas: `discover_scripts()` devolvía una lista vacía y
  `check_syntax`/`check_offscreen` respondían «no hay guiones» como si todo
  estuviera bien.
- **Causa.** `_SKIP_DIRS` se comparaba contra `candidate.parts`, que incluye
  todos los componentes de la ruta absoluta, no sólo los que cuelgan del
  proyecto. Un nombre prohibido en cualquier carpeta antecesora descartaba todos
  los guiones.
- **Solución.** La comparación usa la ruta relativa a la carpeta recorrida
  (`root` o `root/source`), así que sigue ignorando `build/`, `dist/` y
  `__pycache__` dentro del proyecto sin mirar sus antecesores.
- **Pruebas.** `tests/test_build_preflight.py::test_discover_scripts_ignores_ancestor_names`
  crea el proyecto en `<tmp>/build/dist/proyecto` con un `build/` interno y
  comprueba que sólo ve `app.py`. Falla con el código anterior (lista vacía).
  Suite completa: 2331 pasan, 1 omitida, 73 subtests; `pyflakes` y `py_compile`
  limpios.
- **Cierre.** Publicado en `main`. Sin observación: es determinista y está
  cubierto por la prueba. Sin release: siguen abiertos #86, #87, #88, #131,
  #134 y el acceso denegado de #133, y Q-046/Q-047 esperan la decisión del
  propietario.

## 2026-12-11 — El `.env` del proyecto no inyecta comentarios ni comillas en las variables (R-3b8e5c72, ciclo 224)

Corrección **R-3b8e5c72** (auditoría interna de las pruebas previas del build, sin
reporte externo). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de compilación.

- **Síntoma.** Un `.env` con un comentario en línea (`A=1 # nota`) mostraba e
  inyectaba `1 # nota` en la aplicación compilada. Con un valor entrecomillado
  (`B="dos" # nota`) el valor llegaba peor: `dos" # nota`, con la comilla de
  cierre y el comentario dentro. El diálogo de inyección enseñaba ese texto y
  `config/settings.json` lo guardaba tal cual.
- **Causa.** `parse_env_file()` hacía `value.strip().strip('"').strip("'")`:
  quitaba comillas de los extremos pero no separaba el comentario, así que en un
  valor entrecomillado la comilla final quedaba en medio y el `strip` ya no la
  alcanzaba.
- **Solución.** `_parse_env_value()` interpreta el valor con la semántica de un
  `.env`: un `#` precedido por espacio inicia un comentario (`a#b` lo conserva),
  las comillas protegen su contenido, en las dobles se interpretan `\n`, `\r`,
  `\t`, `\\` y `\"`, y `export` admite cualquier espacio en blanco detrás.
- **Pruebas.** `tests/test_build_preflight.py`:
  `test_parse_env_strips_inline_comments` y
  `test_parse_env_handles_quotes_and_escapes`. El primero falla con el código
  anterior (`dos" # nota`). Se contrastó la salida con `python-dotenv` sobre 20
  casos: coinciden salvo las líneas mal formadas, que dotenv descarta y este
  parser conserva de forma tolerante. Suite completa: 2331 pasan, 1 omitida, 73
  subtests; `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main`. Sin observación: es determinista y está
  cubierto por las pruebas. Sin release: siguen abiertos #86, #87, #88, #131,
  #134 y el acceso denegado de #133, y Q-046/Q-047 esperan la decisión del
  propietario.

## 2026-12-11 — Las negaciones del `.gitignore` ya no rescatan archivos de una carpeta que no estaba ignorada (R-2e7c9a41, ciclo 223)

Corrección **R-2e7c9a41** (auditoría interna del empaquetado, sin reporte
externo; relacionada con el issue #133). No cambia el motor, el formato
`.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el
método de compilación.

- **Síntoma.** Con un `.gitignore` como `*.log` seguido de `!deep/`, el paquete
  conservaba `logs/sub/deep/keep.log` aunque git lo ignora. Lo mismo pasaba con
  `*.tmp` + `!deep/` y con `deep/*` + `!deep/`: la negación de una carpeta
  rescataba archivos de dentro que otro patrón sí excluía.
- **Causa.** `_matches_gitignore()` hacía casar cada patrón, incluidas las
  negaciones, con las carpetas antecesoras de la entrada. Eso es correcto para
  un patrón positivo (una carpeta ignorada ignora su contenido), pero una
  negación que casa con una carpeta que nunca estuvo ignorada no puede
  re-incluir los archivos de dentro: git evalúa esos archivos contra el resto
  de patrones.
- **Solución.** `_matches_gitignore()` juzga sólo la entrada recibida.
  `_excluded_in_scopes()` evalúa primero la entrada y, si no está excluida,
  recorre cada carpeta antecesora por separado; si alguna queda excluida, la
  entrada también. Así se conserva la regla de git «no se puede re-incluir un
  archivo cuyo directorio está ignorado» y se respeta una negación que sí
  re-incluye la carpeta (`deep/*` + `!deep/cachekeep` sigue conservando
  `deep/cachekeep/important.tmp`).
- **Pruebas.** `tests/test_package_gitignore_paths.py`:
  `test_gitignore_directory_negation_does_not_rescue_files_inside`,
  `test_gitignore_negation_of_an_ancestor_keeps_its_files` y
  `test_should_exclude_agrees_with_git_for_negations` (matriz diferencial
  contra `git check-ignore`). El primero falla con el código anterior; el
  segundo es la guarda del caso que no debía perderse. Además se contrastó el
  empaquetado real contra `git ls-files -o --exclude-standard` en 180 árboles
  aleatorios con `.gitignore` anidados, sin diferencias. Suite completa: 2328
  pasan, 1 omitida, 73 subtests; `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main`. Sin observación: es determinista y está
  cubierto por la matriz diferencial. Sin release: siguen abiertos #86, #87,
  #88, #131, #134 y el acceso denegado de #133, y Q-046/Q-047 esperan la
  decisión del propietario.

## 2026-12-11 — Localizar un proyecto por la plataforma de su carpeta canónica (R-5a7c2e94, ciclo 222)

Corrección **R-5a7c2e94** (auditoría interna del localizador de proyectos, sin
reporte externo). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación.

- **Síntoma.** Un proyecto con carpeta canónica (por ejemplo
  `Influent.demo.v1.0-26.05-20.13-AlphaCube`) cuyo `details.xml` antiguo no
  declara `<platform>` se encontraba al buscar por publisher y app, pero
  `locate_project(..., platform="AlphaCube")` devolvía `None`. El build y el CLI,
  que sí pasan la plataforma, no localizaban el proyecto aunque su nombre la
  identificara.
- **Causa.** `_matches_folder()` tomaba publisher y app del nombre canónico de la
  carpeta (respaldo para reparar metadatos antiguos) pero comparaba la
  plataforma contra `details.xml`. Con el campo ausente, la comparación fallaba
  y se descartaba el único candidato.
- **Solución.** `_folder_platform()` lee la plataforma del nombre canónico y sólo
  cae a los metadatos si la carpeta no es canónica; `_matches_folder()` usa ese
  valor. Se mantiene la prioridad de los campos cuando están presentes y los
  alias (`Linux`/`Windows`/`multi`) siguen normalizándose.
- **Pruebas.** `tests/test_project_locator_fields.py::FieldTrackingTests::
  test_folder_platform_repairs_missing_field`: localiza por `AlphaCube` la
  carpeta canónica sin `<platform>` y no la confunde con `Danenone`. Falla con el
  código anterior. Suite completa: 2325 pasan, 1 omitida, 73 subtests;
  `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main`. Sin observación: es determinista y está
  cubierto por la prueba. Sin release: siguen abiertos #86, #87, #88, #131,
  #134 y el acceso denegado de #133, y Q-046/Q-047 esperan la decisión del
  propietario.

## 2026-12-11 — El título de un aviso se recorta con puntos suspensivos (R-8a3f6c21, ciclo 221)

Corrección **R-8a3f6c21** (auditoría interna de la tarjeta de notificaciones,
sin reporte externo; relacionada con el issue #136). No cambia el motor, el
formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres
ni el método de compilación.

- **Síntoma.** Un aviso con un título más largo que la tarjeta (por ejemplo
  «Error al compilar el proyecto MiAplicacion») se cortaba a media palabra
  contra el borde derecho: el texto terminaba en «proyecto» sin puntos
  suspensivos y sin ninguna forma de leer el resto desde la tarjeta.
- **Causa.** `NotificationWidget` fija el título en una sola línea
  (`setWordWrap(False)`) con el ancho de `TEXT_WIDTH` (224 px) y un alto fijo;
  `QLabel` recorta lo que no cabe. Ni el constructor ni `set_title()`
  calculaban una versión abreviada del texto.
- **Solución.** `_elide_title()` aplica
  `QFontMetrics.elidedText(..., ElideRight, TEXT_WIDTH)` y guarda el título
  completo en el tooltip; sólo aparece cuando de verdad se recorta. Se ejecuta
  al construir la tarjeta y en `set_title()`, así que los avisos de progreso
  que cambian de título también quedan abreviados.
- **Pruebas.** `tests/test_notification_card_redesign.py::TestLongTitle`
  (3 casos): el título largo termina en «…» y cabe en `TEXT_WIDTH`, el tooltip
  conserva el texto completo, un título corto se mantiene entero y sin tooltip,
  y `set_title()` vuelve a abreviar. Los dos casos del título largo fallan con
  el código anterior. Suite completa: 2324 pasan, 1 omitida, 73 subtests;
  `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main` con el commit `e1100c7`. Sin observación: es
  determinista y está cubierto por la prueba. Sin release: siguen abiertos
  #86, #87, #88, #131, #134 y el acceso denegado de #133, y Q-046/Q-047 esperan
  la decisión del propietario.

## 2026-12-11 — El log de la TUI se colorea por tipo de línea (R-7d4a9e12, ciclo 220)

Corrección **R-7d4a9e12** (auditoría interna del runner de log de la TUI, sin
reporte externo). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación.

- **Síntoma.** En la interfaz de texto, la compilación guiada pintaba mal el
  log: una línea con `XML` o `EXE` salía en rojo, `BROKEN` en verde y
  `build failed` en minúsculas sin resaltar. El color no decía el tipo de
  mensaje, así que un fallo real podía pasar desapercibido y un texto normal
  parecía un error.
- **Causa.** `_run_live()` elegía el color con `any(tag in line ...)` sobre
  subcadenas de un solo carácter (`"X"`, `"XX"`) y palabras sensibles a
  mayúsculas (`"Error"`, `"FAILED"`, `"OK"`). `"OK"` casaba dentro de
  `BROKEN` y `"X"` dentro de `XML`; `failed` o `error` en minúsculas no
  casaban.
- **Solución.** `_classify_log_line()` devuelve `error`, `warning` o `info`
  con prioridad error > aviso > información. Las etiquetas (`[ERROR]`,
  `[WARN]`, `[OK]`, `[INFO]`, ...) se comparan tal cual y las palabras
  (`error`, `failed`, `warning`, `ok`, `success`, ...) como palabra completa y
  sin distinguir mayúsculas; `_run_live()` sólo aplica el color que devuelve el
  clasificador.
- **Pruebas.** `tests/test_tui_log_classification.py` (7 casos): texto normal
  con `XML`/`Token` no se clasifica, `BROKEN` no es un éxito, `build failed`
  es error, etiquetas entre corchetes, palabras completas (`okapi`,
  `warnings_are_off` no casan), prioridad del error y una ejecución real de
  `_run_live()` con un subproceso que comprueba qué color recibe cada línea.
  Los casos de `XML`/`BROKEN`/`build failed` fallan con el código anterior.
  Suite completa: 2321 pasan, 1 omitida, 73 subtests; `pyflakes` y
  `py_compile` limpios.
- **Cierre.** Publicado en `main` con el commit `8193f10`. Sin observación: es
  determinista y está cubierto por la prueba. Sin release: siguen abiertos
  #86, #87, #88, #131, #134 y el acceso denegado de #133, y Q-046/Q-047 esperan
  la decisión del propietario.

## 2026-12-11 — Un aviso retirado ya no reaparece terminado (R-4e8b1d27, ciclo 219)

Corrección **R-4e8b1d27** (auditoría interna de la bandeja de notificaciones,
sin reporte externo). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación.

- **Síntoma.** Con la bandeja llena, el aviso de progreso de una tarea larga
  esperaba en la cola. Si el usuario cerraba otro aviso y la tarea terminaba
  en los 100 ms siguientes, el aviso de progreso aparecía **ya terminado** y
  se quedaba en pantalla para siempre: sin duración y sin botón de cierre, así
  que sólo se iba al salir de la aplicación.
- **Causa.** `NotificationManager._on_notification_closed()` sacaba la entrada
  de `queue` al cerrar la tarjeta y la capturaba en un `QTimer.singleShot`.
  `PushBoxProgress.finish()` sólo puede retirar un aviso encolado con
  `dismiss_tag()`, que busca en `queue`; como la entrada ya no estaba allí, el
  temporizador la mostraba igualmente y el adaptador había perdido su widget.
- **Solución.** El temporizador llama a `_drain_queue()`, que toma la entrada
  al vencer: si `dismiss_tag()` la retiró mientras tanto, no se muestra nada.
  El orden de la cola no cambia, porque el aviso que no cabe se vuelve a
  encolar al final igual que antes.
- **Pruebas.** `tests/test_pushbox_notifications.py::TestQueuedProgress`
  (nuevo caso `test_a_task_that_ends_after_the_slot_is_scheduled_is_not_shown`):
  llena la bandeja, encola el progreso, cierra una tarjeta, termina la tarea
  antes de los 100 ms y comprueba que el progreso no aparece. Falla con el
  código anterior. Suite completa: 2314 pasan, 1 omitida, 73 subtests;
  `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main` con el commit `a235f7b`. En observación hasta
  el 2026-12-14 para confirmar en un equipo real que un progreso PushBox que
  termina justo al liberarse un hueco no deja una tarjeta huérfana. Sin
  release: siguen abiertos #86, #87, #88, #131, #134 y el acceso denegado de
  #133, y Q-046/Q-047 esperan la decisión del propietario.

## 2026-12-11 — Los reportes de fallo llegan al repositorio (R-2f9d4b17, ciclo 218)

Corrección **R-2f9d4b17** (auditoría interna del canal de reportes). No cambia
el motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley
de nombres ni el método de compilación: sólo hace que un reporte automático de
excepción se publique en vez de quedarse en la cola para siempre.

- **Síntoma.** Cualquier excepción no controlada generaba un issue con la
  etiqueta del tipo de excepción (`ZeroDivisionError`, `AttributeError`,
  `KeyError`…). GitHub valida `labels` al crear el issue y responde **422**
  cuando una no existe, descartando el issue completo. El reporte quedaba
  `ok=False`, volvía a `data/report_queue.json` y se reintentaba en cada
  arranque con el mismo resultado: los fallos automáticos nunca llegaban al
  repositorio. El docstring del módulo prometía que «el issue se abre igual sin
  ella», pero esa reserva no estaba implementada.
- **Causa.** `_labels_for()` copiaba `report.kind` tal cual y aceptaba cualquier
  etiqueta de `report.labels` sin comprobar que existiera en el repositorio.
  `crash_capture` usa el nombre de la excepción como `kind`, que no es una
  etiqueta del repositorio.
- **Solución.** `_labels_for()` sólo envía etiquetas del conjunto
  `REPO_LABELS`; un `kind` desconocido cae a `bug` y las etiquetas explícitas
  inexistentes se descartan. Como segunda barrera, si la creación responde 422
  con etiquetas, `create_issue()` reintenta una vez sin ellas: el reporte
  importa más que su clasificación. Los demás códigos HTTP no se reintentan.
  `_request()` lanza `GitHubAPIError`, que conserva el código de estado y sigue
  siendo un `RuntimeError` para los llamadores existentes.
- **Pruebas.** `tests/test_report_labels.py` (8 casos): el tipo de excepción no
  viaja como etiqueta, los tipos del repositorio se conservan, las etiquetas
  explícitas desconocidas se descartan, el 422 se reintenta sin etiquetas, un
  500 no se reintenta y un `report_exception()` real se publica en el primer
  POST con `app-report` + `bug` + `auto-report`. El caso del tipo de excepción y
  el del POST único fallan con el código anterior.
- **Cierre.** Publicado en `main` con el commit `1704fd0`. Suite completa:
  2313 pasan, 1 omitida, 73 subtests; `pyflakes` y `py_compile` limpios. En observación hasta el
  2026-12-14 para confirmar en un equipo real que un fallo capturado abre su
  issue sin etiqueta de excepción. Sin release: siguen abiertos #86, #87, #88,
  #131, #134 y el acceso denegado de #133, y Q-046/Q-047 esperan la decisión
  del propietario.

## 2026-12-11 — Las extensiones declaran dependencias y el cargador las respeta (R-6f2a9c41, ciclo 217)

Corrección **R-6f2a9c41** (auditoría interna del motor de extensiones). No
cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación: sólo hace que se cumpla el contrato `requires` del manifiesto.

- **Síntoma.** Un manifiesto con `requires: [modulo_que_falta]` se cargaba
  igualmente: el addon aparecía en el sidebar y su página fallaba al
  construirse con `ImportError` en vez de omitirse con un motivo. Instalarlo
  desde Configuración decía «instalado» y la extensión nunca llegaba a verse.
  `missing_requirements()` existía, pero no se llamaba desde ninguna ruta.
- **Causa.** `_read_directory()` validaba el manifiesto y nunca evaluaba
  `addon.requires`; `install_addon()` tampoco lo comprobaba antes de copiar.
- **Solución.** `_read_directory()` llama a `missing_requirements()`: en modo
  normal omite el addon y anota el motivo en `Addon.skipped` (que ya imprimen
  `--list-addons` y el arranque); en modo estricto lanza `AddonError`.
  `install_addon()` rechaza el manifiesto antes de escribir nada y nombra el
  módulo que falta.
- **Pruebas.** `tests/test_addons_engine.py` (3 casos) y
  `tests/test_addons_install.py` (2 casos): dependencia ausente omitida y
  reportada, dependencia presente cargada, modo estricto con excepción e
  instalación rechazada sin dejar el `.yaml` en el directorio del usuario. Los
  casos de dependencia ausente fallan con el código anterior. Ningún addon
  incluido declara `requires`, así que el sidebar de fábrica no cambia.
- **Cierre.** Publicado en `main` con el commit `d51fce8`. Suite completa:
  2305 pasan, 1 omitida, 73 subtests; `pyflakes` y `py_compile` limpios. Se
  cierra la observación de Q-041 (vía web), R-7a4c9e21, R-3f8a6c21,
  R-6b2d4f81 y R-5c8e2a91 al cumplir su periodo sin reaparición. Sin release:
  siguen abiertos #86, #87, #88, #131, #134 y el acceso denegado de Windows de
  #133, y Q-046/Q-047 esperan la decisión del propietario.

## 2026-12-10 — La vista previa del shell no carga el paquete ni deja copias (R-4c9e1d72, ciclo 216)

Corrección **R-4c9e1d72** (auditoría interna de la integración con el shell del
sistema). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación: sólo arregla la información y la miniatura que el escritorio pide
al pasar el cursor sobre un paquete.

- **Síntoma.** Dos defectos en la misma ruta. (1) Reconocer el paquete cargaba
  el archivo **entero** en memoria: un `.iflapp` disperso de 400 MB subía el RSS
  del proceso 400 MB y tardaba 0,32 s sólo para leer la firma de 16 bytes; el
  *hover* del escritorio y el generador de miniaturas pagan ese coste con cada
  paquete grande y el thumbnailer puede morir por límite de memoria. (2) Cada
  miniatura dejaba **dos** PNG en la caché: el solicitado y un
  `<paquete>-<tamaño>.png` extra. Reproducido con
  `python -m lib.native_shell --thumbnail demo.iflapp thumb.png 256`: la carpeta
  acababa con `demo-256.png` y `thumb.png`.
- **Causa.** `native_shell.detect_kind()` hacía `Path.read_bytes()[:16]`, así
  que leía el contenedor completo antes de recortar. `_thumbnail_main()` pedía a
  `export_icon_preview()` el nombre derivado y luego copiaba los bytes al
  destino que impone el protocolo de thumbnailers, sin retirar el intermedio.
- **Solución.** `_read_head()` abre el archivo y lee 16 bytes, como ya hacía
  `iflapp_format.sniff_format()`. `export_icon_preview()` acepta `destination`
  y escribe directamente ahí; `_thumbnail_main()` le pasa el archivo de salida y
  deja de copiar. Sin `destination` se conserva el nombre derivado que usa el
  CLI (`--shell-info --preview`).
- **Pruebas.** `tests/test_native_shell.py` (4 casos nuevos):
  `test_detect_kind_reads_only_the_header` (registra que sólo se piden 16
  bytes), `test_thumbnail_main_leaves_only_the_requested_file`,
  `test_export_preview_honours_explicit_destination` y
  `test_detect_kind_recognises_iflapp`; los tres primeros fallan con el código
  anterior. Verificación real: el paquete de 400 MB se reconoce en 0,000 s con
  0 MB de RSS adicional y la miniatura deja un único archivo. Suite completa:
  2300 pasan, 1 omitida, 73 subtests; `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main` con el commit `080bbee`. Sin cambio de motor
  ni release; en observación hasta el 2026-12-13 en
  `docs/bugs_en_observacion.md`. Siguen abiertos #86, #87, #88, #131, #134 y el
  acceso denegado de Windows de #133; Q-046/Q-047 pendientes de la decisión del
  propietario.



## 2026-12-10 — Las acciones del aviso cierran la tarjeta al instante (R-7c2a4e93, ciclo 215)

Corrección **R-7c2a4e93** (auditoría interna de la tarjeta de notificaciones,
contexto del issue #136). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación: sólo arregla el cierre de la tarjeta al pulsar sus botones.

- **Síntoma.** Con un aviso de error en pantalla, pulsar su botón de acción
  («Ver logs», «Copiar error», «Abrir») ejecutaba la acción pero la tarjeta
  seguía visible; sólo desaparecía al apartar el ratón. Es el mismo síntoma que
  el reporte del issue #132 describía para la «x», pero en los botones de
  acción, que quedaron fuera de aquella corrección.
- **Causa.** `NotificationWidget._handle_action()` cerraba con
  `close_notification()` sin `force`. Ese camino es el del cierre automático
  por duración: si la tarjeta está bajo el puntero, espera 500 ms y reintenta.
  Al pulsar un botón el puntero está siempre encima, así que el aviso se
  reprogramaba cada 500 ms y no se cerraba mientras el ratón no se moviera.
- **Solución.** La acción fuerza el cierre, igual que la «x»: pulsarla es una
  orden explícita. Además `_closing` se inicializa en el constructor para que
  la bandeja pueda consultarlo sin `getattr`.
- **Pruebas.** `tests/test_notification_card_redesign.py::TestActionButtons`
  (2 casos): la acción se ejecuta y la tarjeta empieza a cerrarse con el
  puntero encima, tanto llamando al manejador como pulsando el botón real.
  Ambos fallan con el código anterior. Suite completa: 2296 pasan, 1 omitida,
  73 subtests; `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main` con el commit `28c025b`. Sin cambio de motor
  ni release; en observación hasta el 2026-12-13 en
  `docs/bugs_en_observacion.md`. Siguen abiertos #86, #87, #88, #131, #134 y
  el acceso denegado de Windows de #133; Q-046/Q-047 pendientes de la decisión
  del propietario.



## 2026-12-10 — MoonFix ya no borra la descripción del proyecto (R-4b8d2f61, ciclo 214)

Corrección **R-4b8d2f61** (auditoría interna). No cambia el formato `.iflapp`,
la API pública, la ley de nombres ni el método de compilación: sólo evita que la
reparación destruya metadatos del autor.

- **Síntoma.** Reparar un proyecto con MoonFix sustituía su `<description>` por
  un texto fijo en español. Reproducido en Linux: un proyecto con
  `<description>Mi descripcion personalizada</description>` pasaba a
  `<description>Proyecto reparado por MoonFix</description>` tras
  `packagemaker.py moonfix`; el asistente hacía lo mismo con «MoonFix Suite».
- **Causa.** `repair_project_from_templates()` regenera `details.xml` desde la
  plantilla y, si no recibía descripción, usaba `"Reparado por MoonFix"`; el CLI
  (`repair_project`), la TUI (que delega en el CLI) y `MoonFixWizard` le pasaban
  además un literal fijo, así que la descripción del proyecto se perdía
  siempre. El año (`<year>`) también se reescribía con el año en curso.
- **Solución.** `repair_project_from_templates()` lee los campos de
  `details.xml` antes de regenerarlo (`_existing_details_fields()`) y conserva
  `description` y `year`; sólo se reemplaza la descripción si el llamador la
  pasa explícitamente. El CLI lee la descripción del propio `details.xml` y el
  asistente deja de inyectar su literal, de modo que las cuatro rutas de
  reparación se comportan igual.
- **Pruebas.** `tests/test_project_template_metadata.py` (4 casos nuevos):
  la descripción se conserva, una descripción explícita sigue mandando, el año
  sobrevive y el CLI `repair_project` de extremo a extremo mantiene el texto
  del autor. Sin la corrección fallan tres de los cuatro. Verificación real:
  `packagemaker.py moonfix` sobre un proyecto con descripción propia la deja
  intacta. Suite completa: 2294 pasan, 1 omitida, 73 subtests; `pyflakes` y
  `py_compile` limpios.
- **Cierre.** Publicado en `main` con el commit `16ea533`. Sin cambio de motor
  ni release; en observación hasta el 2026-12-13 en
  `docs/bugs_en_observacion.md`. Siguen abiertos #86, #87, #88 y
  el acceso denegado de Windows de #133, y Q-046/Q-047 pendientes de la
  decisión del propietario.


## 2026-12-10 — El IDE/CLI ya no compila los auxiliares del proyecto como apps (R-7b2e4c95, ciclo 213)

Corrección **R-7b2e4c95** (parte reproducible del issue #133, reportado por
JesusQuijada34). No cambia el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación: sólo deja de producir binarios sueltos de los guiones auxiliares.

- **Síntoma.** Al compilar un proyecto de plantilla desde el IDE o el CLI,
  `dist/` contenía `iflapp_format.pyz` además del `.pyz` de la aplicación.
  Reproducido en Linux con `create_project_from_templates()` y
  `compile_project(backend="zipapp")`: la plantilla incluye `iflapp_format.py`
  junto a `demo.py` y el IDE devolvía dos artefactos.
- **Causa.** `iflapp_ide.find_scripts()` sólo descartaba `updater.py` y
  `removeme.py`. El empaquetado de la GUI ya tenía el conjunto completo en
  `BuildThread._INFRA_SCRIPTS` (con `iflapp_format.py` y `packagemaker.py`),
  pero la ruta del IDE/CLI mantenía su propia lista corta y se había separado.
- **Solución.** El conjunto canónico vive en `lib/package_scripts.py`
  (`INFRA_SCRIPTS`/`is_infra_script()`) y lo usan las dos rutas. `find_scripts()`
  filtra los auxiliares tanto en los guiones declarados en
  `config/settings.json` como en el recorrido de la raíz. Los auxiliares se
  siguen empaquetando como fuente dentro del contenedor.
- **Pruebas.** `tests/test_iflapp_ide.py` (2 casos nuevos y el de respaldo
  ampliado a los cuatro auxiliares): un proyecto con `demo.py`,
  `iflapp_format.py` y `updater.py` produce sólo `demo.pyz`, y un
  `build.scripts` que declare `iflapp_format.py` lo descarta. Verificación real:
  la compilación de la plantilla completa deja `dist/` con un único artefacto y
  el árbol del proyecto no cambia. Suite completa: 2290 pasan, 1 omitida, 73
  subtests; `pyflakes` y `py_compile` limpios.
- **Cierre.** Publicado en `main` con el commit `c0c51e8`. En observación hasta
  el 2026-12-13 en `docs/bugs_en_observacion.md`; el `WIN32: ACCESO DENEGADO`
  de #133 sigue pendiente de evidencia y Q-046/Q-047 de la decisión del
  propietario.


## 2026-12-10 — Compilar ya no deja la librería de splash en el proyecto (R-5e9c2a84, ciclo 212)

Corrección **R-5e9c2a84** (parte reproducible del issue #133, reportado por
JesusQuijada34). No cambia el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación: sólo limpia artefactos del build en la fuente del usuario.

- **Síntoma.** Al compilar un proyecto, `lib/splash_bootloader.py` y
  `lib/__init__.py` quedaban para siempre en el proyecto. El issue #133 lo
  describe como «archivos que se meten dentro del proyecto»; reproducido en
  Linux compilando con `--compiler zipapp`, donde sólo debía aparecer `dist/`.
- **Causa.** `bootloader_injection.prepare_for_build()` copiaba la librería de
  splash a `<proyecto>/lib/` para que el backend la resolviera al compilar,
  pero `cleanup_injected_copy()` sólo borraba `<guion>_pmboot.py`. Además,
  `copy_splash_library()` sobrescribía un `lib/splash_bootloader.py` propio del
  proyecto, destruyendo código del usuario.
- **Solución.** `cleanup_injected_copy()` acepta la raíz del proyecto y llama a
  `cleanup_splash_library()`, que retira la copia del módulo y el
  `__init__.py` generado (y la carpeta `lib/` si queda vacía). Sólo borra
  contenido propio: reconoce su módulo por la frase del docstring, actualiza
  una copia vieja de PackageMaker y conserva un módulo homónimo del usuario.
  `BuildThread` e `iflapp_ide.compile_project` le pasan la raíz del proyecto.
  El artefacto compilado (`.pyz` o binario) sigue llevando el módulo dentro.
- **Pruebas.** `tests/test_splash_bootloader_injection.py` (19 casos; 5
  nuevos): la limpieza deja el proyecto como estaba, conserva un módulo propio,
  actualiza y retira una copia vieja, respeta otros archivos de `lib/` y el
  flujo real `compile_project(backend="zipapp")` no deja `lib/` ni
  `_pmboot.py`. Suite completa: 2288 pasan, 1 omitida, 73 subtests; `pyflakes` y `py_compile` limpios.
- **Cierre.** Sin observación ni release: es un bug del empaquetado sin cambio
  de motor; siguen abiertos #86, #87, #88, el acceso denegado de Windows de
  #133 y las mejoras #131/#134, y Q-046/Q-047 siguen pendientes de la decisión
  del propietario.


## 2026-12-10 — Los botones por defecto del diálogo de alerta siguen el idioma (R-2d7c4b91, ciclo 211)

Corrección **R-2d7c4b91** (auditoría de textos fijos del diálogo de alerta, sin
reporte externo). No cambia el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación.

- **Síntoma.** Con la interfaz en inglés, francés o cualquier otro idioma, toda
  confirmación que no pasaba botones explícitos —por ejemplo la de
  «Actualizar ahora»— seguía mostrando «Cancelar», y el botón de aceptar era
  siempre «OK», sin traducir.
- **Causa.** `AlertDialog._default_buttons()` devolvía `["Cancelar", "OK"]` como
  literales. Además, `launch()` decidía la aceptación con
  `_is_accept_text(texto)`, que sólo reconoce palabras en español e inglés; al
  traducir los botones, un «Accepter» o un «Принять» habría devuelto `0`
  aunque el usuario aceptara.
- **Solución.** Los botones por defecto salen de `tr("common.cancel")` y
  `tr("common.ok")`. La aceptación se decide por el **índice** del botón
  pulsado frente al botón principal, no por su texto, así que `pm_confirm()`
  sigue funcionando en los catorce idiomas. `clicked_index()` y
  `default_button_index()` exponen esa decisión; `_is_accept_text()` se
  conserva para las listas de botones personalizadas.
- **Pruebas.** `tests/test_alert_dialog.py` (16 casos; 2 nuevos): los botones
  salen en inglés («Cancel», «OK») y en francés («Annuler», «Accepter»), y
  pulsar el botón principal en francés cuenta como aceptación aunque
  «Accepter» no esté en `ACCEPT_WORDS`. `tests/test_reported_bugs.py` fija el
  idioma español antes de comprobar el botón único. Suite completa: 2283
  pasan, 1 omitida, 73 subtests; `pyflakes` y `py_compile` limpios.
- **Cierre.** Sin observación ni release: es una mejora de i18n sin cambio de
  motor y siguen abiertos reportes de los últimos 7 días (Q-046/Q-047
  pendientes de la decisión del propietario).


## 2026-12-10 — Un parche aplicado desde el portal deja de anunciarse otra vez (R-8a4f2c61, ciclo 210)

Corrección **R-8a4f2c61** (auditoría del aviso de parches, sin reporte externo).
No cambia el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley
de nombres ni el método de compilación.

- **Síntoma.** En un clon con el árbol de trabajo sucio la vía git no puede
  aplicarse (`self_update.plan()` responde `dirty`), así que el aviso de parche
  sólo deja «Actualizar desde el portal». Tras aplicarlo, la consulta
  siguiente —cada dos minutos en modo vivo, o al reiniciar— volvía a anunciar
  el mismo parche, y el usuario podía reaplicarlo sin fin.
- **Causa.** `patch_watch._check_commit()` comparaba únicamente `HEAD` con el
  último commit de `main`. La vía web copia los archivos pero no mueve `HEAD`,
  así que la comparación seguía diciendo «hay parche» aunque el marcador
  `applied_commit`, que `self_update.apply_from_web()` ya escribía, coincidiera
  con el commit remoto.
- **Solución.** `_check_commit()` consulta también ese marcador: si `HEAD` no
  coincide pero el parche aplicado sí, el estado es «al día», el aviso se
  cierra y el estado muestra el commit realmente instalado. `same_commit()`
  compara SHAs completos o abreviados; un commit más reciente sigue
  anunciándose.
- **Pruebas.** `tests/test_patch_watch.py::PortalAppliedTests` (4 casos): el
  parche aplicado por portal en un clon deja de anunciarse, un marcador
  abreviado también casa, un commit nuevo sí se anuncia y la vía git sigue
  cerrando el aviso. Los dos primeros fallan con el código previo.
- **Cierre.** En observación hasta el 2026-12-13 para confirmar en un equipo
  real que, tras actualizar desde el portal, el aviso no reaparece. Sin release:
  siguen abiertos reportes de los últimos 7 días y Q-046/Q-047 siguen pendientes
  de la decisión del propietario.

## 2026-12-10 — El diálogo de intérpretes y sus avisos siguen el idioma (R-4c7e2a91, ciclo 209)

Corrección **R-4c7e2a91** (auditoría de textos fijos, sin reporte externo). No
cambia el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación.

- **Síntoma.** Con la interfaz en inglés (o en cualquier otro idioma), el
  diálogo «Configuración de intérpretes Python» seguía mostrando en español los
  avisos de `QMessageBox` («Predeterminado», «Intérprete activo:», «No se puede
  desinstalar», «¿Desinstalar …?», «Desinstalado», «No se pudo desinstalar»,
  «Ya instalado»), los nombres de intérprete («Python del sistema», «Python3
  del sistema», «Python del editor (3.13)»), el sufijo «(instalado)» del
  selector de versiones y el estado «Python X instalado correctamente».
- **Causa.** `lib/interpreter_config_dialog.py` escribía esos textos como
  literales; sólo los rótulos de los widgets pasaban por `tr()`. La guarda de
  literales de `tests/test_editor_dialogs_i18n.py` sólo revisaba
  `pmCodeEditor.py`, así que este diálogo quedó fuera de la auditoría de Q-020.
- **Solución.** Diecisiete claves `interpreter.*` nuevas en `lang/es.json` y
  `lang/en.json`, traducidas a los doce idiomas restantes en
  `tools/translations_curated.py` (`_INTERPRETER_DIALOG_LABELS`) y catálogos
  regenerados con `python -m tools.generate_lang_files`. El diálogo pide sus
  textos a `tr()` y los rellena con `.format(...)` conservando `{name}`,
  `{path}`, `{version}`, `{ver}`, `{major}` y `{minor}`.
- **Pruebas.** `tests/test_editor_dialogs_i18n.py`: con la interfaz en inglés,
  el diálogo devuelve los avisos, los nombres y el estado en inglés, y una
  guarda comprueba que el archivo no vuelve a contener los literales españoles.
  La auditoría de `tests/test_i18n_curated.py` cubre las claves en los catorce
  catálogos y que ninguna traducción pierda los marcadores.
- **Cierre.** Sin observación ni release: es una mejora de i18n sin cambio de
  motor y siguen abiertos reportes de los últimos 7 días (Q-046/Q-047
  pendientes de la decisión del propietario).

## 2026-12-09 — El selector de carpeta y el aviso de entorno lento siguen el idioma (R-2f4b8c61, ciclo 208)

Corrección **R-2f4b8c61** (auditoría de textos fijos, sin reporte externo). No
cambia el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
nombres ni el método de compilación.

- **Síntoma.** Con la interfaz en inglés, francés o cualquier otro idioma, dos
  avisos seguían en español: el título del selector de carpeta del asistente de
  proyecto (`QFileDialog.getExistingDirectory`) y el mensaje del diálogo de
  progreso cuando el equipo tarda más de 2,5 s en reportar avance («El entorno
  es lento; midiendo el progreso real...»).
- **Causa.** Ambos textos eran literales sin pasar por `tr()`.
  `NewProjectWizard.browse_location()` escribía el título directamente y
  `IOSProgressDialog._on_slow_environment()` fijaba el mensaje en español. La
  clave `common.select_folder` ya existía traducida en los catorce catálogos;
  el mensaje del progreso no tenía clave.
- **Solución.** El selector usa `tr("common.select_folder")`. Se añade
  `common.slow_environment` a `lang/es.json` y `lang/en.json` y las doce
  traducciones restantes a `tools/translations_curated.py`; los catálogos se
  regeneran con `python -m tools.generate_lang_files` (tres líneas de diferencia
  por archivo).
- **Pruebas.** `tests/test_progress_and_browse_i18n.py` (4 casos): la clave
  existe y está traducida en los catorce idiomas, el diálogo muestra el texto
  francés, el selector recibe el título francés y el código ya no contiene los
  literales antiguos. Los casos del diálogo y del selector fallan con el código
  previo.
- **Cierre.** Sin observación ni release: es una mejora de i18n sin cambio de
  motor y siguen abiertos reportes de los últimos 7 días (Q-046/Q-047
  pendientes de la decisión del propietario).

## 2026-12-09 — La tarjeta ampliada de una notificación ya no se sale por arriba de la pantalla (R-6c1f9a52, ciclo 207)

Corrección **R-6c1f9a52** (auditoría de la tarjeta de notificaciones, sin
reporte externo; contexto del issue #136). No cambia el formato `.iflapp`, la
API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación.

- **Síntoma.** Con un mensaje largo (por ejemplo el traceback de 50 líneas de un
  build fallido), pulsar «expandir» estiraba la tarjeta a la altura completa del
  texto sin mirar la pantalla: en 1366x768 la ventana quedaba en `y = -2182` y
  desaparecían por arriba el texto y los botones de cerrar y contraer, así que el
  aviso no se podía leer ni cerrar desde la tarjeta.
- **Causa.** `NotificationWidget._resize_to_content()` fijaba el alto del
  mensaje al texto completo y el de la ventana a la tarjeta más la sombra, sin
  límite. La bandeja coloca las tarjetas desde abajo, de modo que al crecer
  empujaba la ventana fuera del área útil.
- **Solución.** `NotificationWidget` gana `_work_area()` (lee la pantalla igual
  que la bandeja: `availableGeometry()` y respaldo a `geometry()`),
  `_max_card_height()` y las reservas `SCREEN_TOP_MARGIN`,
  `SCREEN_BOTTOM_MARGIN` y `COUNTER_RESERVE`; el mensaje se recorta a líneas
  completas para que la tarjeta entera quepa y los botones sigan a la vista.
  Además, `NotificationManager._reposition_notifications()` detiene el **grupo**
  de la animación de entrada y fija la opacidad final: parar sólo `anim_pos`
  dejaba vivo el grupo, que volvía a aplicar su posición final y devolvía la
  tarjeta expandida a la altura de la corta cuando se expandía recién aparecida.
- **Pruebas.** `tests/test_notification_card_redesign.py::TestExpandedCardFitsScreen`
  (4 casos con pantalla simulada de 1366x768): la tarjeta ampliada queda dentro
  del área útil, la bandeja la mantiene bajo `TOP_MARGIN`, contraer restaura la
  tarjeta corta y un mensaje corto no se recorta. El caso de la bandeja falla con
  el código previo (la tarjeta se quedaba en `y = 618` con 712 px de alto).
- **Cierre.** En observación hasta el 2026-12-12 para confirmar en un equipo real
  que un aviso con un traceback largo se puede leer y cerrar. No se prepara
  release: hay reportes de los últimos 7 días y Q-046/Q-047 siguen pendientes de
  la decisión del propietario.

## 2026-12-09 — El progreso encolado de PushBox no reaparece ya terminado (R-3b7c1d94, ciclo 206)

Corrección **R-3b7c1d94** (auditoría de la bandeja de notificaciones, sin
reporte externo). No cambia el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación.

- **Síntoma.** Con la preferencia «PushBox» activa y la bandeja llena, una
  tarea larga (build, actualización) no mostraba su progreso —correcto, no
  había hueco—, pero al terminar y liberarse un hueco aparecía **el aviso del
  progreso ya terminado**: marquesina animada, sin botón de cierre y sin
  duración, así que se quedaba en pantalla para siempre y ocupaba un hueco que
  necesitaban los avisos reales.
- **Causa.** `NotificationManager._show_notification()` encola el aviso cuando
  la bandeja está llena y devuelve `None`; `PushBoxProgress` toleraba el `None`
  (sus métodos no hacían nada) pero `finish()` sólo cerraba el widget, así que
  la entrada seguía en `queue` y `_on_notification_closed()` la mostraba más
  tarde. Un aviso de progreso no tiene caducidad propia: `duration=0` y
  `show_close=False`.
- **Solución.** `NotificationData` gana `tag`; `NotificationManager.notify()`
  lo acepta y el nuevo `NotificationManager.dismiss_tag()` retira los avisos de
  esa etiqueta, cerrando los visibles con `force=True` y descartando los
  encolados. `PushBoxProgress` usa una etiqueta propia (`pushbox-<id>`) y
  `finish()` llama a `dismiss_tag()` cuando nunca llegó a mostrarse, de modo
  que también desaparece el caso en que el aviso salió de la cola justo antes
  de terminar la tarea.
- **Pruebas.** `tests/test_pushbox_notifications.py::TestQueuedProgress`
  (4 casos, pantalla simulada de 1920x1080): el progreso encolado se descarta
  al terminar y no reaparece al cerrar otro aviso, el progreso visible sigue
  cerrándose con normalidad, `dismiss_tag()` cierra el aviso visible y las
  etiquetas vacías no hacen nada. El primero falla con el código previo.
- **Cierre.** No requiere observación: la prueba es determinista y no depende
  de Windows. No se prepara release: hay reportes de los últimos 7 días y
  Q-046/Q-047 siguen pendientes de la decisión del propietario.

## 2026-12-09 — Las capturas del README construyen sus páginas y el sidebar sigue el cambio de página (R-1e6b4c92, ciclo 205)

Corrección **R-1e6b4c92** (auditoría del arranque diferido, sin reporte
externo). No cambia el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación.

- **Síntoma.** Al regenerar las capturas con
  `QT_QPA_PLATFORM=offscreen python scripts/capture_screenshots.py`, las
  imágenes `gui-2.png` a `gui-5.png` salían con el **contenido en blanco**: sólo
  se veían la titlebar y el sidebar. Además, al abrir los índices 1–4 el sidebar
  seguía resaltando «Crear Proyecto».
- **Causa.** El script movía el stack con
  `window.stack.setCurrentIndex(index)` sin construir la página. Desde que las
  páginas se construyen bajo demanda (R-6d1e4a83) ese índice apunta a un
  `PagePlaceholder_<id>` vacío. La lista `PAGES` también asumía que el índice 4
  era «Acerca de», pero hoy es «Reportes» (el About es `about`). Por otro lado,
  `switch_page()` actualizaba la página y su descripción pero **no** la
  selección del sidebar, así que cualquier cambio hecho por código (CLI/IPC,
  gestos, capturas) dejaba resaltado el ítem anterior.
- **Solución.** `capture()` resuelve cada página por su id de addon con
  `_addon_index`, la construye con `_build_page()` y la muestra con
  `switch_page()`; retira el fundido con `_clear_page_fade()` antes de capturar
  y acepta `output_dir` para poder probarlo. `switch_page()` marca el ítem del
  sidebar con el nuevo `_select_sidebar_item()` (`setChecked`, que no emite
  `idClicked` y por tanto no vuelve a entrar en el cambio de página). Las
  capturas de `assets/screenshots/` se regeneran con el script corregido.
- **Pruebas.** `tests/test_capture_screenshots.py` (2 casos): un cambio de
  página por código marca el botón correcto y desmarca el anterior, y
  `capture()` construye las cinco páginas documentadas (con el script anterior
  no se construía ninguna) y escribe `gui-1.png`…`gui-5.png`. Ambas fallan con
  el código previo.
- **Cierre.** No requiere observación: la prueba es determinista y no depende
  de Windows. No se prepara release: hay reportes de los últimos 7 días y
  Q-046/Q-047 siguen pendientes de la decisión del propietario.

## 2026-12-09 — La selección de archivos coincide con git en negaciones, espacios y comodines (R-9a3c5e71, ciclo 204)

Corrección **R-9a3c5e71** (auditoría diferencial del empaquetado contra
`git check-ignore`, sin reporte externo). No cambia el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación.

- **Síntoma.** La consulta directa de exclusiones y el paquete se separaban de
  git en cinco casos reproducibles:
  1. `logs/` seguido de `!logs/keep.txt` excluía el archivo en el paquete, pero
     `_should_exclude("keep.txt", patrones, relative="logs/keep.txt",
     is_dir=False)` decía que estaba incluido: git no desciende en una carpeta
     ignorada y la negación no puede rescatarlo.
  2. `_read_gitignore_lines()` hacía `line.strip()`, así que un patrón ` foo`
     (que en git casa con un archivo llamado « foo») excluía `foo` y todo su
     contenido, y `foo\ ` (espacio final escapado) dejaba de casar con `foo `.
  3. Un segmento de tres o más asteriscos (`foo/***/bar.txt`) no cruzaba
     carpetas, aunque git lo trata como `**`.
  4. `f[^x]o` no excluía `foo`: git acepta `[^…]` como clase negada y
     `fnmatch` sólo entiende `[!…]`.
  5. Los componentes `.` y vacíos se descartaban (`./foo`, `x//y`, `x/./y`),
     así que el patrón excluía `foo` o `x/y` cuando en git no casa con nada.
- **Causa.** El recorte de la línea borraba los espacios significativos;
  `_glob_matches_segments()` sólo reconocía el segmento exacto `**`; no había
  traducción de `[^` a `[!`; `pattern.strip("/")` y el filtro de segmentos
  normalizaban patrones que git considera literales; y
  `_excluded_in_scopes()` aplicaba las negaciones al archivo sin comprobar si
  alguna carpeta antecesora seguía ignorada.
- **Solución.** `_trim_trailing_spaces()` replica el recorte de git (sólo
  espacios finales sin escapar); un segmento de dos o más asteriscos cuenta
  como `**`; `[^` se traduce a `[!`; se quita un solo `/` inicial y otro final
  y los componentes `.` o vacíos hacen que el patrón no case; y
  `_excluded_in_scopes()` comprueba las carpetas antecesoras cuando hay
  negaciones, de modo que `!logs/keep.txt` no rescata nada dentro de `logs/`,
  pero `!logs/` sí vuelve a incluir la carpeta y su contenido.
- **Pruebas.** `tests/test_package_gitignore_paths.py` pasa de 20 a 28 casos:
  negación dentro de una carpeta ignorada (consulta y paquete), carpeta
  re-incluida, espacio inicial, espacios finales y tabuladores, `***`, clase
  `[^…]`, prefijo `./` y doble barra, y una matriz diferencial contra
  `git check-ignore --no-index`. Los ocho nuevos fallan con el código anterior.
  La auditoría ampliada (más de 80 patrones) queda en 0 diferencias.
- **Archivos.** `lib/blindcubeEngine/BuildThread.py`,
  `tests/test_package_gitignore_paths.py`, `CHANGELOG.md`, `CONFIRM.MD`,
  `docs/bugs_en_observacion.md`, `bugs.md` y
  `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Suite completa: 2261 pasan, 1 omitida, 73 subtests (2253
  antes, +8 nuevas); `pyflakes` y `py_compile` limpios.
- **Observación.** En `docs/bugs_en_observacion.md` hasta el 2026-12-12 para
  confirmar en un proyecto real que el paquete conserva y excluye lo mismo que
  git.

## 2026-12-09 — La consulta directa de exclusiones cubre el contenido de una carpeta ignorada (R-4e8b1d63, ciclo 203)

Corrección **R-4e8b1d63** (auditoría diferencial del empaquetado contra
`git check-ignore`, sin reporte externo). No cambia el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación.

- **Síntoma.** Con `tmpcache*` en el `.gitignore`,
  `_should_exclude("out.txt", patrones, relative="tmpcache/out.txt",
  is_dir=False)` devolvía `False`, aunque git ignora ese archivo y el
  empaquetado nunca lo copia al recorrer la carpeta. Lo mismo ocurría con
  `build/x.txt` o `docs/guia.txt` cuando el patrón es `build` o `docs` (sin
  `/` final): la consulta directa y el paquete daban respuestas distintas.
- **Causa.** En `_matches_gitignore()` la rama de patrones sin barra comparaba
  sólo el nombre de la entrada (`fnmatch(name, pattern)`) y no miraba las
  carpetas antecesoras. `_excluded_in_scopes()` recorría la ruta completa, pero
  la comprobación por nombre se quedaba corta: el contenido de una carpeta
  ignorada no se reconocía al juzgar un archivo suelto.
- **Solución.** Un patrón sin barra que casa con una carpeta antecesora excluye
  también su contenido, como en git. El patrón sigue casando con el nombre de la
  entrada (`tmpcache.txt` se excluye con `tmpcache*`) y el archivo homónimo de un
  patrón de carpeta (`logs/` frente a `sub/logs`) se sigue conservando.
- **Pruebas.** `tests/test_package_gitignore_paths.py` pasa de 18 a 20 casos:
  contenido de una carpeta ignorada con patrón sin barra y comparación ruta a
  ruta con `git check-ignore --no-index` para `tmpcache*`. Los dos nuevos fallan
  con el código anterior. La matriz diferencial contra `git check-ignore` de la
  auditoría queda en 0 diferencias; siguen fuera los casos conocidos que no se
  tocan a propósito (espacios al principio o al final de la línea, corchete sin
  cerrar y prefijo `./`).
- **Archivos.** `lib/blindcubeEngine/BuildThread.py`,
  `tests/test_package_gitignore_paths.py`, `CHANGELOG.md`, `CONFIRM.MD`,
  `docs/bugs_en_observacion.md`, `bugs.md` y
  `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Suite completa: 2253 pasan, 1 omitida, 73 subtests (2251
  antes, +2 nuevas); `pyflakes` y `py_compile` limpios.
- **Observación.** En `docs/bugs_en_observacion.md` hasta el 2026-12-12 para
  confirmar que la consulta directa y el paquete coinciden en un proyecto real.

## 2026-12-09 — La consulta directa de exclusiones respeta las carpetas ignoradas (R-2f7d4a16, ciclo 202)

Corrección **R-2f7d4a16** (auditoría diferencial del empaquetado contra
`git check-ignore`, sin reporte externo). No cambia el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación.

- **Síntoma.** Con `logs/` en el `.gitignore`,
  `_should_exclude("trace.txt", patrones, relative="logs/trace.txt",
  is_dir=False)` devolvía `False`, aunque git ignora ese archivo y el propio
  empaquetado lo excluye al recorrer la carpeta. Lo mismo pasaba con
  `docs/_build/` y con una carpeta homónima anidada (`sub/logs/trace.txt`). La
  consulta directa y el empaquetado daban respuestas distintas para la misma
  ruta.
- **Causa.** `_excluded_in_scopes()` descartaba el patrón entero en cuanto veía
  `is_dir is False`. Ese descarte protege al archivo homónimo (`sub/logs` frente
  a `logs/`), pero también impedía ver que una **carpeta antecesora** estaba
  ignorada; `_matches_gitignore()` sólo comparaba el patrón con la ruta y nunca
  distinguía qué prefijo había casado.
- **Solución.** `_matches_gitignore()` recibe `directory_only` e `is_dir`: un
  patrón con `/` final casa con la propia entrada cuando es un directorio y,
  siempre, con cualquiera de sus carpetas antecesoras; el archivo homónimo
  (`sub/logs` con `logs/`) sigue conservándose. `_excluded_in_scopes()` deja de
  descartar el patrón y le pasa ambos datos.
- **Pruebas.** `tests/test_package_gitignore_paths.py` (16 casos; 2 nuevos):
  archivos dentro de `logs/` y `docs/_build/` excluidos con `is_dir=False`,
  archivo homónimo conservado, y una comparación ruta a ruta con
  `git check-ignore --no-index`. Los dos nuevos fallan con el código anterior.
- **Archivos.** `lib/blindcubeEngine/BuildThread.py`,
  `tests/test_package_gitignore_paths.py`, `CHANGELOG.md`, `CONFIRM.MD`,
  `docs/bugs_en_observacion.md`, `bugs.md` y
  `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Suite completa: 2251 pasan, 1 omitida, 73 subtests
  (2249 antes, +2 nuevas); `pyflakes` y `py_compile` limpios. La matriz
  diferencial contra `git check-ignore` baja de 15 a 5 diferencias; las que
  quedan son los casos conocidos que **no** se tocan a propósito (espacios al
  principio o al final de la línea, corchete sin cerrar y prefijo `./`), porque
  cambiarlos alteraría lo que el usuario espera que se empaquete.
- **Observación.** En `docs/bugs_en_observacion.md` hasta el 2026-12-12 para
  confirmar que la consulta directa y el paquete coinciden en un proyecto real.

## 2026-12-09 — Los escapes del `.gitignore` se respetan (R-5a1c7e93, ciclo 201)

Corrección **R-5a1c7e93** (auditoría diferencial del empaquetado contra
`git check-ignore`, sin reporte externo). No cambia el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación.

- **Síntoma.** Un patrón con un carácter escapado no excluía el archivo que el
  usuario había marcado: con `a\ b.txt` en el `.gitignore`, el paquete seguía
  incluyendo `a b.txt`; con `foo\[1\].txt`, seguía incluyendo `foo[1].txt`.
  Git sí ignora ambos.
- **Causa.** `_excluded_in_scopes()` convertía toda barra invertida en `/`
  (`pattern.replace("\\", "/")`), así que el escape se perdía, y
  `_matches_gitignore()` entregaba el patrón tal cual a `fnmatch`, que no
  entiende los escapes del `.gitignore`.
- **Solución.** `_unescape_gitignore_pattern()` resuelve `\x` antes de comparar
  y convierte los comodines escapados (`\*`, `\?`, `\[`, `\]`) en clases de un
  carácter para que `fnmatch` los trate como texto. La barra invertida deja de
  reescribirse como `/`, como en git.
- **Pruebas.** `tests/test_package_gitignore_paths.py` (16 casos; 3 nuevos):
  espacio escapado, corchetes escapados y una comparación con
  `git ls-files -o --exclude-standard` (se omite si git no está disponible).
  Los dos primeros fallan con el código anterior.
- **Archivos.** `lib/blindcubeEngine/BuildThread.py`,
  `tests/test_package_gitignore_paths.py`, `CHANGELOG.md`, `CONFIRM.MD`,
  `docs/bugs_en_observacion.md` y `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Suite completa: 2249 pasan, 1 omitida, 73 subtests;
  `pyflakes` y `py_compile` limpios.
- **Observación.** En `docs/bugs_en_observacion.md` hasta el 2026-12-12 para
  confirmar en un proyecto real que un patrón escapado conserva o excluye el
  archivo que git decide.

## 2026-12-09 — Los patrones de carpeta del `.gitignore` ya no excluyen archivos homónimos (R-8d5b2e47, ciclo 200)

Corrección **R-8d5b2e47** (issue **#133**, `JesusQuijada34`, reporte del
2026-12-06). Otra parte reproducible del empaquetado del reporte: no cambia el
formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres
ni el método de compilación.

- **Síntoma.** Con `logs/` en el `.gitignore`, el paquete excluía también un
  **archivo** llamado `logs` (por ejemplo `sub/logs`), que git conserva. El
  usuario perdía un archivo que no había pedido excluir.
- **Causa.** `_read_gitignore_lines()` quitaba el `/` final antes de guardar el
  patrón, así que `logs/` se convertía en `logs` y `_matches_gitignore()` lo
  comparaba con el nombre de cualquier entrada, fuera carpeta o archivo. En git
  el `/` final significa «sólo directorios».
- **Solución.** El `/` final se conserva y `_excluded_in_scopes()` marca el
  patrón como «sólo directorios»; `_copy_package_files()` pasa `is_dir` desde
  el disco (en `ignore_func` y en el recorrido de la raíz), de modo que el
  patrón sólo se aplica a carpetas. Si se desconoce el tipo (`is_dir=None`, por
  ejemplo en una llamada directa del CLI) el patrón se aplica como antes.
- **Pruebas.** `tests/test_package_gitignore_paths.py` (13 casos; 2 nuevos):
  un `logs/` excluye la carpeta y sus trazas pero conserva `sub/logs`, y la
  consulta directa distingue `is_dir=True` de `is_dir=False`. Los dos nuevos
  fallan con el código anterior. La semántica se contrastó con
  `git check-ignore`.
- **Archivos.** `lib/blindcubeEngine/BuildThread.py`,
  `tests/test_package_gitignore_paths.py`, `CHANGELOG.md`, `bugs.md`,
  `CONFIRM.MD`, `docs/bugs_en_observacion.md` y
  `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Suite completa: **2246 pasan, 1 omitida, 73 subtests**
  (2244 antes, +2 nuevas); `pyflakes` y `py_compile` limpios. Build real con
  `--compiler zipapp` sobre un proyecto de plantilla: el manifiesto del
  `.iflapp` incluye `sub/logs` y no incluye `logs/trace.txt`; el contenedor
  verifica con `valid: True`.
- **Observación.** En `docs/bugs_en_observacion.md` hasta el 2026-12-12 para
  confirmar en un proyecto real de Windows que un patrón de carpeta no se lleva
  por delante archivos homónimos.

## 2026-12-09 — Los comodines del `.gitignore` no cruzan carpetas (R-6f4a9c12, ciclo 199)

Corrección **R-6f4a9c12** (issue **#133**, `JesusQuijada34`, reporte del
2026-12-06). Otra parte reproducible del empaquetado del reporte: no cambia el
formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres
ni el método de compilación.

- **Síntoma.** Con `assets/img/*.png` en el `.gitignore`, el paquete excluía
  también `assets/img/icons/b.png`, que git conserva; con `foo/**/b.txt`, el
  paquete incluía `foo/b.txt`, que git ignora. El usuario perdía archivos que
  quería empaquetar y arrastraba otros que había excluido.
- **Causa.** `_matches_gitignore()` comparaba el patrón completo con
  `fnmatch.fnmatch(path, pattern)`, donde un `*` cruza `/`; `**` se trataba como
  un `*` normal. Git compara por segmentos: un `*` no sale de su carpeta y `**`
  casa cero o más carpetas.
- **Solución.** `_glob_matches_segments()` compara segmento a segmento (`**`
  casa cero o más; como último segmento exige al menos uno, para que `logs/**`
  no excluya `logs`). `_matches_gitignore()` la aplica a cada prefijo de la
  ruta, de modo que un patrón que casa con una carpeta excluye su contenido. Los
  patrones sin barra siguen comparándose por nombre en cualquier nivel.
- **Pruebas.** `tests/test_package_gitignore_paths.py` (11 casos; 2 nuevos):
  `assets/img/*.png` conserva `assets/img/icons/b.png` y `foo/**/b.txt` excluye
  `foo/b.txt` y `foo/deep/b.txt`. Los dos nuevos fallan con el código anterior.
  La semántica se contrastó con `git check-ignore`.
- **Archivos.** `lib/blindcubeEngine/BuildThread.py`,
  `tests/test_package_gitignore_paths.py`, `CHANGELOG.md`, `bugs.md`,
  `CONFIRM.MD`, `docs/bugs_en_observacion.md` y
  `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Suite completa: **2244 pasan, 1 omitida, 73 subtests**
  (2242 antes, +2 nuevas); `pyflakes` y `py_compile` limpios. Build real con
  `--compiler zipapp`: el payload incluye `assets/img/icons/b.png` y
  `foo/deep/keep.txt`, y no incluye `assets/img/a.png`, `foo/b.txt` ni
  `foo/deep/b.txt`.
- **Observación.** En `docs/bugs_en_observacion.md` hasta el 2026-12-12 para
  confirmar en un proyecto real de Windows que los comodines conservan lo que
  git conserva.

## 2026-12-09 — El paquete respeta los `.gitignore` anidados (R-3c9d7f20, ciclo 198)

Corrección **R-3c9d7f20** (issue **#133**, `JesusQuijada34`, reporte del
2026-12-06). Completa otra parte reproducible del reporte del motor BlindCube:
no cambia el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley
de nombres ni el método de compilación.

- **Síntoma.** Un `.gitignore` dentro de una subcarpeta no se aplicaba. Con
  `sub/.gitignore` que contiene `secret.txt`, el paquete seguía incluyendo
  `sub/secret.txt`: el archivo que el usuario había excluido viajaba dentro del
  `.iflapp`. Reproducido compilando el proyecto real con `--compiler zipapp` y
  leyendo el manifiesto del contenedor.
- **Causa.** `_load_gitignore_patterns()` sólo leía el `.gitignore` de la raíz y
  `_copy_package_files()` aplicaba esa única lista a todo el árbol. Ningún
  código abría los `.gitignore` de las subcarpetas, así que sus patrones no
  existían para el empaquetador.
- **Solución.** `_read_gitignore_lines()` lee un archivo concreto sin los
  patrones por defecto; `_ignore_scopes_for()` reúne los ámbitos que afectan a
  cada carpeta (raíz más cada `.gitignore` intermedio) y `_excluded_in_scopes()`
  valúa cada patrón contra la ruta relativa a *su* carpeta. Los ámbitos se
  aplican de la raíz hacia dentro y manda la última coincidencia, como en git:
  un `!keep.log` anidado recupera lo que el `*.log` de la raíz excluyó, y un
  ancla `/data` de `sub/.gitignore` no toca `sub/deep/data`.
  `_should_exclude()` conserva su firma y delega en el nuevo evaluador.
- **Pruebas.** `tests/test_package_gitignore_paths.py` (9 casos; 4 nuevos): el
  `.gitignore` anidado excluye sus archivos y no viaja en el paquete, no se
  filtra a carpetas hermanas, puede volver a incluir un archivo ignorado por la
  raíz y su ancla no sale de su carpeta. Los cuatro fallan con el código
  anterior.
- **Archivos.** `lib/blindcubeEngine/BuildThread.py`,
  `tests/test_package_gitignore_paths.py`, `CHANGELOG.md`, `bugs.md`,
  `CONFIRM.MD`, `docs/bugs_en_observacion.md` y
  `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Suite completa: **2242 pasan, 1 omitida, 73 subtests**
  (2238 antes, +4 nuevas); `pyflakes` y `py_compile` limpios. Build real con
  `--compiler zipapp`: el manifiesto ya no contiene `sub/secret.txt` ni
  `__pycache__`, `.pyc`, `dist/` o `build/`.
- **Observación.** En `docs/bugs_en_observacion.md` hasta el 2026-12-12 para
  confirmar en un proyecto grande de Windows que los `.gitignore` anidados se
  respetan y que no se pierde ningún archivo que el usuario quiera conservar.

## 2026-12-09 — Sin conexión, el build pasa la red a «uso medido» (R-8c2f5a17, ciclo 197)

Corrección **R-8c2f5a17** (issue **#132**, `JesusQuijada34`, reporte del
2026-12-06). Completa la parte del reporte que quedó a medias en el ciclo 178:
no cambia el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley
de nombres ni el método de compilación.

- **Síntoma.** En un equipo sin internet, cada compilación volvía a esperar el
  fallo de `pip` (`[Errno 11001]`) antes de caer al backend embebido. El
  reporte pedía «que en cambio, cambie al modo de red de uso medido para usar
  las dependencias locales»; el ciclo 178 cortaba la descarga y lo registraba
  como `[ERROR]`, pero la preferencia seguía en «sin restricción».
- **Causa.** `IsolatedBackend._open_sandbox()` sólo registraba el error y
  compilaba con el backend embebido para ese build. El modo de red guardado en
  `data/pm.data` no cambiaba, así que el siguiente `wrap_backend()` volvía a
  crear el entorno aislado y a lanzar `pip install` contra la red ausente.
- **Solución.** `lib/blindcubeEngine/build_sandbox.py` gana
  `is_offline_failure()` —marcadores que demuestran que no hay conexión
  (`getaddrinfo`, `errno 11001`/`101`, red inalcanzable, `urlopen error`…) y que
  excluyen «Could not find a version», que también aparece cuando el paquete no
  existe con internet— y `switch_to_metered_mode()`, que guarda
  `network_mode = metered`. Al detectar el fallo, `IsolatedBackend` cambia la
  preferencia y el registro del build explica cómo revertirla en
  Configuración → Red. Los builds siguientes leen el modo guardado, no crean
  venv y no reintentan la descarga.
- **Pruebas.** `tests/test_build_sandbox_network.py` (16 casos; 6 nuevos): los
  marcadores de «sin conexión» frente a los de red, el guardado de la
  preferencia (y su idempotencia), el fallo con el almacén no disponible, el
  cambio sólo cuando el fallo es de conexión, el cableado por defecto del
  backend y que el build siguiente se salta el entorno aislado. Los nuevos
  fallan con el código anterior.
- **Archivos.** `lib/blindcubeEngine/build_sandbox.py`,
  `tests/test_build_sandbox_network.py`, `AGENTS.md`, `CHANGELOG.md`, `bugs.md`,
  `CONFIRM.MD`, `docs/bugs_en_observacion.md` y
  `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Suite completa: **2238 pasan, 1 omitida, 73 subtests**
  (2232 antes del cambio, +6 nuevas); `pyflakes` y `py_compile` limpios.
- **Observación.** En `docs/bugs_en_observacion.md` hasta el 2026-12-12 para
  confirmar en Windows que el aviso aparece y que el segundo build ya no espera
  la descarga.

## 2026-12-08 — La ficha del proyecto sigue el idioma de la interfaz (ciclo 196)

Mejora **P-0141** (issue **#138**, `JesusQuijada34`, creado por el agente con
`openhands-created`). Es i18n de la interfaz: no cambia el motor, el formato
`.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el
método de compilación.

- **Síntoma.** Con la interfaz en inglés, francés, alemán, japonés o cualquiera
  de los otros trece idiomas, la ficha del proyecto
  (`ProjectDetailsDialog`) seguía mostrando en español el título
  «Proyecto: …» / «App: …», la cabecera «Scripts ejecutables:» y la insignia
  «Instalado», y en inglés suelto los valores de reserva «Unknown» de publisher
  y categoría, aunque el resto del diálogo ya usaba `tr()`.
- **Causa.** Cuatro textos visibles se construían con literales dentro de
  `init_ui()` y no tenían clave en los catálogos. Los dos avisos de error de
  desinstalar/borrar usaban además el literal «Error».
- **Solución.** El título sale de `manager.title_app`/`manager.title_project`
  con `{name}`; la cabecera de scripts, de `manager.scripts`; la insignia de una
  app instalada, de `manager.installed`; y los valores de reserva de publisher,
  categoría y nombre, de `common.unknown`. Los avisos de error pasan a
  `common.error`. Las cinco claves se añaden a `lang/es.json`/`lang/en.json` y a
  los doce idiomas restantes en `tools/translations_curated.py`; el resto de
  catálogos se regenera con `python -m tools.generate_lang_files` (nueve líneas
  por archivo).
- **Pruebas.** `tests/test_project_details_i18n.py` (5 casos): la ficha en
  francés muestra «Projet : Mi App», la cabecera y la categoría traducidas; la
  variante de app en japonés muestra «アプリ: Mi App» y la insignia «Instalado»
  traducida; al volver al inglés desaparece el español; los catorce catálogos
  tienen las cinco claves, ninguna coincide con el inglés y los títulos
  conservan `{name}`; y el fuente no vuelve a contener los literales antiguos.
  Los cuatro primeros fallan con el código anterior.
- **Archivos.** `lib/projectDetailsDialog.py`, `tools/translations_curated.py`,
  `lang/*.json` (14), `tests/test_project_details_i18n.py`, `CHANGELOG.md`,
  `bugs.md`, `CONFIRM.MD`, `docs/bugs_en_observacion.md` y
  `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Suite completa: **2232 pasan, 1 omitida, 73 subtests**
  (2227 antes del cambio, +5 nuevas); `pyflakes` y `py_compile` limpios;
  `python -m tools.generate_lang_files` es idempotente. No requiere observación:
  es una mejora de traducción sin cambios de comportamiento del engine.

## 2026-12-08 — La actualización por portal web completa Q-041 (ciclo 195)

Vía **portal web** del cambio de engine aprobado **Q-041** (issue **#104**,
etiqueta `approved`, nota del propietario «hazlo inteligente»). No cambia el
formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres
ni el método de compilación.

- **Síntoma.** La autoactualización sólo existía por git: una copia de
  PackageMaker descargada como ZIP (sin `.git` ni git instalado) detectaba el
  parche nuevo en la tarjeta Actualizaciones pero no tenía ninguna forma de
  aplicarlo. El botón «Actualizar ahora» quedaba apagado y el aviso no ofrecía
  acción.
- **Causa.** `lib/self_update.py` implementaba sólo la vía git (`fetch` +
  `merge --ff-only`); la mitad «portal web» de Q-041 estaba sin escribir y la
  tarjeta sólo tenía un botón.
- **Solución.** `lib/self_update.py` gana `download_commit_archive()`,
  `web_plan()` y `apply_from_web()`: descarga el archivo del commit con un
  `GET` anónimo a la URL fija del repositorio (el SHA es el único valor
  variable y se valida como hexadecimal, así que no se puede apuntar a otro
  servidor), comprueba que el envoltorio de GitHub corresponde al SHA pedido,
  extrae con `lib/safe_zip.safe_extract_zip` y aplica por diferencias con el
  respaldo reversible de `update_supervisor`. El SHA-256 del archivo y el
  origen quedan en `data/update_report.json`. `data/` y los artefactos de
  compilación nunca se tocan y el reinicio sigue la misma regla que la vía git:
  sólo si el supervisor está habilitado y el diff cambió algo.
- **Guardas.** La vía web se apaga con `PM_SELF_UPDATE=0`, se salta en modo red
  «uso medido» y se niega sobre una instalación congelada (el archivo es código
  fuente y rompería el ejecutable). La tarjeta Actualizaciones gana el botón
  «Actualizar desde el portal», que sólo se enciende con un parche pendiente y
  el plan permitido.
- **Pruebas.** `tests/test_self_update_web.py` (20 casos): desenvuelve la
  carpeta de GitHub, construye la URL desde el SHA, rechaza SHA inválidos sin
  tocar la red, traversal en el ZIP, archivo de otro commit, archivo
  incompleto, tamaño excesivo y fallos HTTP; aplica sobre un árbol real
  conservando `data/`, deja el árbol intacto con un ZIP malo y respeta los
  modos medido, desactivado y congelado. `tests/test_web_update_ui.py` (8
  casos): el botón existe, nace apagado, emite su señal, se enciende sólo con
  el plan permitido, el trabajador llama a `apply_from_web` y los catorce
  catálogos traducen las tres claves nuevas. Veinte de los primeros y cinco de
  los segundos fallan con el código anterior.
- **Archivos.** `lib/self_update.py`, `lib/update_supervisor.py` (campo extra
  opcional en el reporte), `lib/settings_panel.py`, `packagemaker.py`,
  `tools/translations_updates.py`, `lang/*.json` (14), `tests/` (2 nuevos),
  `CHANGELOG.md`, `CONFIRM.MD`, `bugs.md` y
  `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Suite completa: **2227 pasan, 1 omitida, 73 subtests**
  (2199 antes del cambio, +28 nuevas); `pyflakes` y `py_compile` limpios;
  `python -m tools.generate_lang_files` es idempotente. Build de release
  comprobado en ambos motores sobre un proyecto temporal: BlindCube (Nuitka) y
  FlatCube (PyInstaller) producen un `.iflapp` válido y el proyecto fuente
  queda sin `dist/`, `build/`, `*.pyc` ni `*_pmboot.py`.

## 2026-12-08 — El dashboard del IDE se traduce como el resto de la interfaz (ciclo 194)

Mejora **P-0140** (issue **#137**, creado por el agente con `openhands-created`).
Es i18n de la interfaz: no cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de compilación.

- **Síntoma.** Con la interfaz en inglés, francés, alemán o cualquiera de los
  otros trece idiomas, el dashboard del IDE (`DashboardWindow`, que abre
  `pmCodeEditor`) seguía mostrando las tres tarjetas, el panel de proyectos
  recientes y los títulos de los selectores de carpeta en español.
- **Causa.** `lib/pm_dashboard.py` usa `tr()` en el asistente de nuevo proyecto,
  pero la ventana del dashboard escribía sus textos en duro: `DashboardCard`
  recibía literales («Modificar repositorio», «Proyecto PackageMaker», «Nuevo
  proyecto» y sus descripciones), `QGroupBox("Proyectos recientes")` y los dos
  `QFileDialog.getExistingDirectory(...)` con título fijo.
- **Solución.** Nueve claves `dashboard.*` (`card_repo_title`,
  `card_repo_desc`, `card_project_title`, `card_project_desc`,
  `card_new_title`, `card_new_desc`, `recent_projects`, `pick_repo`,
  `pick_project`) usadas con `tr()`, añadidas a `lang/es.json` y
  `lang/en.json` y curadas para los doce idiomas restantes en
  `tools/translations_curated.py` (`_DASHBOARD_WINDOW_LABELS`), de modo que una
  regeneración desde cero también las produce.
- **Pruebas.** `tests/test_dashboard_i18n.py` (5 casos): las tarjetas y el panel
  siguen el catálogo en francés, el inglés no deja restos en español, los dos
  selectores pasan el título traducido y los catorce catálogos tienen las nueve
  claves con traducción propia; además un guardián comprueba que los literales
  antiguos no vuelven al código. Cuatro de los cinco fallan con el código
  anterior.
- **Archivos.** `lib/pm_dashboard.py`, `lang/*.json` (14),
  `tools/translations_curated.py`, `tests/test_dashboard_i18n.py`,
  `CHANGELOG.md` y `bugs.md`.
- **Verificación.** Suite completa: **2199 pasan, 1 omitida, 73 subtests**
  (2194 antes del cambio, +5 nuevas); `pyflakes` y `py_compile` limpios;
  `python -m tools.generate_lang_files` es idempotente (segunda pasada sin
  cambios).


## 2026-12-08 — El arrastre manual de la titlebar ajusta la ventana a los bordes (ciclo 193)

Mejora **R-4e9a1c73**, parte del cambio de motor aprobado **Q-011** (issue
**#95**, etiqueta `approved`). No cambia el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()` ni la ley de nombres.

- **Síntoma.** `snap_geometry()` calculaba la geometría de Aero Snap (maximizar
  al soltar en el borde superior, media pantalla en los laterales) y tenía
  pruebas unitarias, pero **ningún código la llamaba**: el arrastre manual de la
  titlebar nunca ajustaba la ventana.
- **Causa.** `WindowManagerBridge` sólo envolvía `mousePressEvent` y
  `mouseDoubleClickEvent`; el final del arrastre manual no pasaba por el puente,
  así que la geometría de snap calculada se descartaba.
- **Solución.** `_wire_titlebar()` envuelve también `mouseReleaseEvent`. Si el
  arrastre fue manual (`startSystemMove` no disponible), `_finish_manual_drag()`
  aplica `snap_geometry()` con el área útil de la pantalla: arriba maximiza y
  los laterales ajustan a media pantalla. Un clic suelto sin movimiento no
  dispara el snap (`DRAG_START_DISTANCE`); el gesto nativo sigue delegando en el
  gestor de ventanas.
- **Pruebas.** `tests/test_window_manager_bridge.py::ManualDragSnapTests`
  (6 casos): media pantalla izquierda y derecha, maximizar arriba, centro sin
  efecto, clic sin movimiento sin snap y soltar tras mover aplica el snap.
- **Archivos.** `lib/window_manager_bridge.py`,
  `tests/test_window_manager_bridge.py`, `CHANGELOG.md`, `CONFIRM.MD`,
  `bugs.md` y `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Suite completa: **2194 pasan, 1 omitida, 73 subtests**;
  `pyflakes` y `py_compile` limpios. Build de release comprobado en ambos
  motores sobre un proyecto temporal: BlindCube (Nuitka) y FlatCube
  (PyInstaller) producen un `.iflapp` válido, verificado en sandbox, sin
  `dist/`, `build/`, `*.pyc` ni `*_pmboot.py` en el proyecto fuente.


## 2026-12-08 — La bandeja de notificaciones respeta la barra de tareas (ciclo 192)

Corrección **R-7a4c9e21** (issue **#136** de `JesusQuijada34`). Es un bug de la
interfaz de notificaciones: no cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación.

- **Síntoma.** En Windows la bandeja se colocaba con la geometría total de la
  pantalla, que incluye la barra de tareas. Con la barra abajo, el contador de
  avisos caía entero detrás de ella (invisible) y el pie de la tarjeta quedaba
  tapado; con la barra arriba, la pila podía empezar debajo de la barra.
- **Causa.** `NotificationManager._calculate_position()` y
  `_counter_position()` usaban `QApplication.primaryScreen().geometry()` y
  componían la posición desde `(0, 0)`, ignorando el origen del área útil. El
  resto de ventanas de la aplicación (splash, marco, modo inmersivo) ya usa
  `availableGeometry()`.
- **Solución.** `_work_area()` devuelve `availableGeometry()` (con
  `geometry()` como respaldo si la pantalla no lo expone) y las dos posiciones
  se calculan desde su origen: la tarjeta y el contador quedan
  `MARGIN_BOTTOM` por encima del borde útil, y el margen superior del apilado
  se mide desde el origen del área. La comprobación de si un aviso cabe usa ese
  mismo origen.
- **Pruebas.** `tests/test_notification_work_area.py` (5 casos): la tarjeta
  termina sobre la barra de tareas, el contador también, la pila entera cabe en
  el área útil, el origen desplazado (barra arriba) se respeta y hay respaldo
  cuando la pantalla no ofrece `availableGeometry`. Cuatro fallan con el código
  anterior; el del respaldo pasa en ambos y fija la compatibilidad.
- **Archivos.** `lib/notificationSystem.py`,
  `tests/test_notification_work_area.py`, `CHANGELOG.md`, `bugs.md`,
  `CONFIRM.MD`, `docs/bugs_en_observacion.md` y
  `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Suite completa: **2188 pasan, 1 omitida, 73 subtests**;
  `pyflakes` y `py_compile` limpios.
- **Sigue en observación.** Falta confirmar en el Windows del reporte que el
  contador y el pie de la tarjeta ya no quedan bajo la barra de tareas.

## 2026-12-08 — El contexto de AIDE ya no adjunta bytecode ni recorre el árbol entero (ciclo 191)

Corrección **R-9e4b1d72** (issue **#88** de `JesusQuijada34`; el reporte original
está en el issue #85). Es un bug de la extensión AIDE: no cambia el motor, el
formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni
el método de compilación.

- **Síntoma.** Con «Adjuntar contexto del proyecto abierto» marcado, AIDE
  enviaba al modelo archivos de `__pycache__` en vez del código del proyecto y,
  en un árbol grande, el envío se quedaba congelado incluso con un «hola»
  (issue #85).
- **Causa.** `collect_project_context()` hacía `sorted(root.rglob("*"))`:
  materializaba el árbol completo antes de mirar `max_files`, así que el límite
  de doce ficheros no acotaba el trabajo. Como el orden era alfabético,
  `__pycache__` entraba primero y copaba las doce plazas; `build/`, `dist/`,
  `node_modules/` y `.venv/` se recorrían enteros.
- **Solución.** El recorrido pasa a ser en anchura con `Path.iterdir()`: se
  detiene al reunir `max_files`, adjunta los ficheros de la raíz antes que los
  de subcarpetas, no sigue enlaces simbólicos y poda los directorios generados
  (`__pycache__`, `build`, `dist`, `node_modules`, `site-packages`,
  `pm-sandbox`, `venv`, `env`, `target`, cachés de herramientas y
  `*.egg-info`). Un presupuesto `max_entries` (5000) acota el peor caso de una
  carpeta plana con miles de ficheros no válidos.
- **Medición.** Árbol sintético con `app.py` y 20 000 ficheros repartidos entre
  `.git/objects/`, `build/lib/`, `node_modules/pkg/`, `__pycache__/` y
  `.venv/lib/`: antes 0,322 s y el contexto era `__pycache__/f0.py`…; ahora
  0,000 s y el contexto es `app.py`. En este mismo repositorio el contexto pasa
  de bytecode a `AGENTS.md`, `README.md`, `pmCodeEditor.py`, `details.xml`… en
  0,002 s.
- **Pruebas.** `tests/test_aide_backend.py::CollectContextTraversalTest`
  (5 casos): los directorios generados no se envían, la raíz va antes que las
  subcarpetas, sólo se lista la raíz cuando el límite se alcanza (espía sobre
  `Path.iterdir`), el presupuesto de entradas acota una carpeta plana y no se
  siguen enlaces simbólicos. Fallan con el código anterior.
- **Archivos.** `lib/aide_backend.py`, `tests/test_aide_backend.py`,
  `CHANGELOG.md`, `bugs.md`, `CONFIRM.MD` y
  `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Suite completa: **2183 pasan, 1 omitida, 73 subtests**;
  `pyflakes` y `py_compile` limpios.
- **Sigue abierto.** La confirmación de la congelación en el equipo del reporte
  (Windows) sigue pendiente de evidencia; esta corrección elimina la causa más
  probable y medible en Linux.

## 2026-12-08 — La ayuda describe el paquete que el build genera de verdad (ciclo 190)

Corrección **R-3b7e1c58** (documentación e i18n, contexto del issue **#133** de
`JesusQuijada34`). No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación.

- **Síntoma.** La ayuda integrada decía, en los 14 catálogos, que «al compilar
  se generan el paquete `.iflapp`, el binario blindado `.blindkpkg` y, si lo
  pides, el instalador `.run`». El build no produce ningún `.blindkpkg`: genera
  un `.iflapp` con el binario blindado dentro y, opcionalmente, el dropper
  `.run`. El README ya lo describía bien, así que la ayuda contradecía al
  producto y alimentaba la confusión del issue #133 entre el formato del motor
  y el artefacto real.
- **Causa.** El texto se redactó cuando los contenedores nuevos
  (`.blindkpkg`/`.flatkpkg`) se daban por inminentes, pero `BuildThread` sigue
  empaquetando con `pack_iflapp()`. Los descriptores de motor conservan su
  `format_extension` propia; lo que faltaba era no presentarla como salida del
  build.
- **Solución.** Los 12 catálogos curados de `tools/translations_help.py` y los
  textos base `lang/es.json`/`lang/en.json` describen ahora el `.iflapp` con el
  binario dentro y el `.run` opcional. Se regeneraron los idiomas con
  `python -m tools.generate_lang_files` (dos líneas por archivo). Además,
  `--list-engines` termina con una nota traducida a los 14 idiomas que aclara
  que el build actual empaqueta `.iflapp` y que los contenedores
  `.blindkpkg`/`.flatkpkg` todavía no se generan.
- **Pruebas.** `tests/test_help_page.py::test_artifacts_topic_describes_the_real_build_output`
  recorre los 14 catálogos y falla si la ayuda promete `.blindkpkg`/`.flatkpkg`
  o deja de nombrar `.iflapp`. `tests/test_cli_i18n.py::test_engine_report_explains_the_real_build_output`
  comprueba la nota de `--list-engines`. Ambas fallan con el texto anterior.
- **Archivos.** `tools/translations_help.py`, `tools/translations_cli.py`,
  `lang/*.json` (14), `lib/cliHandler.py`, `tests/test_help_page.py`,
  `tests/test_cli_i18n.py`, `CHANGELOG.md`, `CONFIRM.MD`, `bugs.md`,
  `docs/bugs_en_observacion.md` y `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Suite completa: **2178 pasan, 1 omitida, 73 subtests**;
  `pyflakes` y `py_compile` limpios.
- **Sigue abierto.** `.blindkpkg`/`.flatkpkg` como salida real siguen en Q-047,
  pendiente de aprobación del propietario. La actualización automática con
  reinicio (Q-046) tampoco se implementa sin su `[x] SÍ`.

## 2026-12-08 — El backend PyInstaller ya no escribe el icono en el proyecto (ciclo 189)

Corrección **R-5c8e2a91** (issue **#133**, reporte de `JesusQuijada34`). Es un
bug reproducible de empaquetado: no cambia el motor, el formato `.iflapp`, la
API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación.

- **Síntoma.** Compilar un proyecto en Linux con el backend PyInstaller dejaba
  un `app/app-icon.png` que el usuario no había creado. Si el proyecto ya tenía
  su propio PNG, se sobrescribía con una miniatura. Es la misma inyección que
  se corrigió para `BuildThread` en el ciclo 185 (R-8f3c2a64), pero por otra
  ruta: `iflapp_ide.compile_project()` y cualquier llamada directa a
  `EmbeddedPyInstaller.compile_to_exe()`.
- **Causa.** `compile_to_exe()` convertía el `.ico` a `.png` con
  `icon_path.replace(".ico", ".png")`, es decir, junto al icono original dentro
  del proyecto, y nunca borraba el resultado.
- **Solución.** La conversión pasa a `_linux_icon()` y se escribe en
  `<build>/pm-icon/app-icon.png`. Ese directorio es el entorno de compilación
  (temporal en `iflapp_ide`, el que ya borra `BuildThread`), así que el PNG
  desaparece con él y la fuente del usuario queda intacta. Si la conversión
  falla se conserva el icono original, como antes.
- **Pruebas.** `tests/test_pyinstaller_icon_temp.py`: la conversión cae dentro
  del build y no crea `app-icon.png` en el proyecto; un PNG se usa tal cual; un
  fallo de conversión conserva el icono; y con `PyInstaller.__main__.run`
  aislado el argumento `--icon` apunta fuera de la fuente. Reproducción real
  antes del cambio: tras compilar, `app/` contenía `app-icon.ico` **y**
  `app-icon.png`; después, sólo `app-icon.ico`.
- **Archivos.** `lib/flatcubeEngine/pyinstaller_embedded.py`,
  `tests/test_pyinstaller_icon_temp.py`, `CHANGELOG.md`, `bugs.md`,
  `CONFIRM.MD`, `docs/bugs_en_observacion.md` y
  `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Suite completa: **2176 pasan, 1 omitida, 73 subtests**;
  `pyflakes` y `py_compile` limpios.
- **Sigue abierto.** El `WIN32: ACCESO DENEGADO` de Windows sigue pendiente de
  la evidencia del equipo del reporte (árbol antes/después, log completo y
  origen del build).

## 2026-12-08 — El reporte de tirones ya no culpa a lo que el splash ocultó (ciclo 188)

Corrección **R-1f6c8a42** (issue **#130**, reporte de `JesusQuijada34`) y mejora
de diagnóstico para **#131** y **#134**. Es un bug de telemetría de la interfaz:
no cambia el motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`,
la ley de nombres ni el método de compilación.

- **Síntoma.** El equipo del reporte (Celeron N2805, 1.9 GB, Windows 10) recibió
  un issue automático por un arranque de 2,9 s «con tirones» cuando la propia
  cabecera decía «Espera mínima del splash: 5,00 s» e «Interfaz lista en:
  5,02 s»: el usuario nunca vio ninguna fase lenta, la cortina las cubrió todas.
- **Causa.** `startup_lag_report()` sólo enmascaraba las fases previas a
  `compuerta` cuando `measured < expected` (estrictamente menor). Con 5,02 s
  sobre 5,00 s la comparación era falsa, así que el reporte se construía con
  todas las fases lentas del arranque, incluida «ventana: 2,86 s». El mismo
  margen de jitter (`OVERDUE_TOLERANCE_SECONDS`, 0,5 s) que ya se usaba para
  decidir si la interfaz llegó tarde no se aplicaba a la cobertura del splash.
- **Solución.** La cobertura usa la tolerancia: mientras
  `measured - expected < 0,5 s` el arranque sigue cubierto por la cortina y sólo
  se reportan los tramos posteriores a la compuerta (`espera_extra`,
  desvanecido y notificaciones). A partir de medio segundo de exceso se
  reporta como antes, así que #131 (4,14 s de exceso) y #134 (24,90 s) siguen
  generando su issue.
- **Diagnóstico de lo que queda.** La «página inicial» era el mayor tramo sin
  desglose (1,32–10,42 s en esos equipos). `init_create_tab()` cierra ahora dos
  tramos propios —`ventana_pagina_barra` (barra de acciones) y
  `ventana_pagina_formulario` (formulario)—, de modo que el siguiente reporte
  automático dice en cuál se va el tiempo en vez de repetir un único número.
  `_startup_mark()` deja de anotar cuando la ventana ya terminó de construirse:
  abrir una página más tarde no alarga el desglose.
- **Pruebas.** `tests/test_startup_timing.py::test_slow_phases_under_a_splash_overshoot_are_still_hidden`
  reproduce el caso de #130 (antes del cambio devolvía «[auto] Arranque con
  tirones (2.9 s en ventana)»; ahora `None`) y comprueba que a partir de 0,5 s
  de exceso se sigue reportando. `tests/test_startup_phase_labels.py` fija el
  nuevo desglose, que las dos fases tienen etiqueta en los 14 catálogos y que
  construir una página diferida no añade tramos.
- **Archivos.** `lib/startup_timing.py`, `packagemaker.py`,
  `tests/test_startup_timing.py`, `tests/test_startup_phase_labels.py`,
  `tools/translations_issue.py`, `lang/*.json`, `CHANGELOG.md`, `bugs.md`,
  `CONFIRM.MD` y `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Reproducción antes del cambio (test nuevo en rojo). Suite
  completa: **2172 pasan, 1 omitida, 73 subtests**; `pyflakes` y `py_compile`
  limpios.
- **Reportado por.** `JesusQuijada34` en el issue #130 (arranque con tirones en
  un equipo de 2 núcleos).

## 2026-12-08 — El empaquetado respeta las negaciones del `.gitignore` (ciclo 187)

Corrección **R-6b2d4f81** (issue **#133**, reporte de `JesusQuijada34`). Es un
bug reproducible de empaquetado: no cambia el motor, el formato `.iflapp`, la
API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación.

- **Síntoma.** Un proyecto con `*.log` y `!importante.log` en su `.gitignore`
  perdía `importante.log` en el paquete, justo el archivo que el usuario había
  pedido conservar. El reporte de #133 pide que sólo se ignore lo que dice el
  `.gitignore`; con las negaciones se ignoraba más de la cuenta y en silencio.
- **Causa.** `FlangCompiler._should_exclude()` comparaba cada línea con
  `fnmatch` y devolvía `True` en la primera coincidencia. Una línea `!patrón`
  se probaba como texto literal (nunca coincide) y, como el patrón general ya
  había coincidido antes, el archivo quedaba excluido. El `/` inicial tampoco
  anclaba el patrón a la raíz: se descartaba al leer el archivo.
- **Solución.** Los patrones se evalúan en orden y manda la última coincidencia,
  como en git: `excluded` se actualiza con cada patrón y las líneas `!patrón`
  vuelven a incluir. El `/` inicial se conserva en `_load_gitignore_patterns()`
  y `_matches_gitignore()` lo trata como ancla a la raíz, así que `/docs` ya no
  excluye también `sub/docs`. Los patrones por defecto (`build`, `dist`,
  `*.py`, `*.pyc`, ...) siguen actuando si el usuario no los niega.
- **Pruebas.** `tests/test_package_gitignore_paths.py` añade tres casos: copia
  real con `*.log` + `!importante.log` (el archivo se conserva y `debug.log` no
  viaja), última coincidencia gana (`!keep.tmp` seguido de `keep.tmp` vuelve a
  excluir; `!main.py` rescata el `.py` del patrón por defecto) y `/docs` sólo
  excluye la carpeta de la raíz. Los dos casos anteriores siguen verdes.
- **Archivos.** `lib/blindcubeEngine/BuildThread.py`,
  `tests/test_package_gitignore_paths.py`, `CHANGELOG.md`, `AGENTS.md`,
  `bugs.md`, `CONFIRM.MD`, `docs/bugs_en_observacion.md` y
  `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Reproducción antes del cambio: `importante.log` salía
  excluido (`_should_exclude(...) is True`). Suite completa: **2170 pasan,
  1 omitida, 73 subtests**; `pyflakes` y `py_compile` limpios.
- **Reportado por.** `JesusQuijada34` en el issue #133 (parte de `.gitignore`
  del reporte del motor BlindCube).

## 2026-12-08 — La bandeja de notificaciones no apila avisos fuera de la pantalla (ciclo 186)

Corrección **R-3f8a6c21** (issue **#136**, reporte de `JesusQuijada34`). Es un
bug reproducible de interfaz: no cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación.

- **Síntoma.** Con cinco avisos abiertos en una pantalla de 1366x768, el quinto
  se colocaba por encima del borde superior (ventana en `y = -123`) y no se
  podía leer. El límite fijo de `MAX_NOTIFICATIONS` no miraba la altura de la
  pantalla.
- **Causa.** `NotificationManager._show_notification()` apilaba las tarjetas
  desde abajo con su altura real y el desplazamiento del contador, pero nunca
  comprobaba que la siguiente cupiera; al llegar a cinco la pila superaba la
  altura disponible.
- **Solución.** Antes de mostrar, el manager calcula la posición con el alto
  real de la tarjeta nueva y el desplazamiento que tendrá el contador
  (`_bottom_shift_for()`). Si la ventana quedaría por encima de `TOP_MARGIN`
  (8 px) y ya hay un aviso visible, el aviso espera en la cola y aparece al
  cerrar otro; el primero siempre se muestra para no dejar la bandeja vacía en
  pantallas muy pequeñas.
- **Pruebas.** `tests/test_notification_stack_fit.py` (6 casos): la cola recibe
  los que no caben, ninguna tarjeta visible cruza el margen superior, el caso
  1366x768 deja la tarjeta completa dentro de la pantalla, un aviso encolado
  aparece al cerrar otro, el primero se muestra en una pantalla de 400x300 y
  una pantalla alta conserva el límite de cinco. El test del contador usa ahora
  una pantalla alta para medir sólo el contador.
- **Archivos.** `lib/notificationSystem.py`,
  `tests/test_notification_stack_fit.py`, `tests/test_notification_counter.py`,
  `CHANGELOG.md`, `AGENTS.md`, `bugs.md`, `CONFIRM.MD`,
  `docs/bugs_en_observacion.md` y `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Suite completa: **2167 pasan, 1 omitida, 73 subtests**;
  `pyflakes` y `py_compile` limpios. Reproducción: en 800x800 el quinto aviso
  pasaba a `y = -123`; ahora quedan cuatro visibles y tres en cola.
- **Reportado por.** Auditoría interna a partir del issue #136 de
  JesusQuijada34.

## 2026-12-07 — El build no escribe `app-icon.png` en el proyecto (ciclo 185)

Corrección **R-8f3c2a64** (issue **#133**, reporte de `JesusQuijada34`). Es un
bug reproducible de empaquetado: no cambia el motor, el formato `.iflapp`, la
API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación. El paquete Linux sigue llevando su icono PNG.

- **Síntoma.** Al compilar en Linux, el proyecto ganaba un `app/app-icon.png`
  que el usuario no había creado. Si ya tenía su propio PNG, el build lo
  sustituía por una miniatura de 64 px. El archivo inyectado se colaba además
  en el paquete, que es justo lo que el reporte de #133 pide evitar.
- **Causa.** `BuildThread._compile_binary()` convertía
  `app/app-icon.ico` a `app/app-icon.png` junto al icono original
  (`str(icon).replace(".ico", ".png")`) para pasárselo al compilador y nunca
  borraba el resultado. La conversión se hacía sobre la fuente, no sobre una
  copia temporal.
- **Solución.** La conversión para el compilador se escribe ahora en
  `<build_dir>/pm-icon/` (directorio temporal que el `finally` ya borra) y, si
  existe un PNG junto al ICO, se usa ese sin volver a convertirlo.
  `create_package()` genera `app/app-icon.png` sobre la **copia empaquetada**
  cuando falta, de modo que el paquete Linux conserva el icono que necesita el
  lanzador sin tocar el proyecto.
- **Pruebas.** `tests/test_build_icon_artifact.py`: un build con zipapp no crea
  `app/app-icon.png` en el proyecto, el paquete Linux sí lo incluye y un PNG
  propio del usuario se conserva byte a byte. Los tests de empaquetado,
  `.gitignore`, limpieza y bloqueo siguen verdes.
- **Archivos.** `lib/blindcubeEngine/BuildThread.py`,
  `tests/test_build_icon_artifact.py`, `CHANGELOG.md`, `bugs.md`,
  `docs/bugs_en_observacion.md` y `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Suite completa: **2161 pasan, 1 omitida, 73 subtests**;
  `pyflakes` y `py_compile` limpios. Build real con zipapp: el proyecto queda
  con `app-icon.ico` y el paquete con `app-icon.ico` + `app-icon.png`.
- **Reportado por.** JesusQuijada34 (issue #133).

## 2026-12-07 — La versión de la app se lee de su propio `details.xml` (ciclo 184)

Corrección **R-9c4e7b21**, hallada en auditoría interna sin reporte de usuario.
No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación: cuando la aplicación arranca desde su carpeta, la versión resuelta
es la misma que antes.

- **Síntoma.** Al abrir la GUI desde otra carpeta, el título quedaba «Influent
  Package Maker vNot available» y la página Acerca de mostraba la misma cadena;
  la TUI mostraba «3.x». Al arrancar dentro de un proyecto, el título mostraba
  la versión del proyecto en vez de la de la aplicación.
- **Causa.** `get_app_version()` (`packagemaker.py`) y `_get_version()`
  (`lib/tui.py`) leían `details.xml` desde `os.getcwd()`. La versión de la
  aplicación no puede depender del directorio desde el que se lanza. El CLI ya
  lo resolvía bien (`cliHandler._find_details_xml()`).
- **Solución.** `lib/app_version.py` centraliza la búsqueda: bundle congelado
  (`sys._MEIPASS/_internal` y `sys._MEIPASS`), carpeta del ejecutable, carpeta
  del módulo y, como último respaldo, el CWD. La primera raíz con un
  `details.xml` legible gana; un XML corrupto cae a la siguiente. La GUI y la
  TUI delegan en ese módulo.
- **Pruebas.** `tests/test_app_version_cwd.py`: la versión no depende del CWD,
  un `details.xml` del CWD no la sobrescribe, la TUI usa la misma versión, sin
  archivo devuelve el respaldo, un XML corrupto cae a la raíz siguiente y el
  bundle congelado tiene prioridad. Verificado además construyendo la ventana
  real desde `/tmp`: el título pasa de «vNot available» a
  «v3.2.7-26.05-20.13».
- **Archivos.** `packagemaker.py`, `lib/app_version.py`, `lib/tui.py`,
  `tests/test_app_version_cwd.py`, `CHANGELOG.md`, `bugs.md`, `CONFIRM.MD`,
  `docs/bugs_en_observacion.md` y `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Suite completa: **2159 pasan, 1 omitida, 73 subtests**;
  `pyflakes` y `py_compile` limpios.
- **Reportado por.** Auditoría interna (sin reporte de usuario).

## 2026-12-07 — El aviso de parche consulta el clon una sola vez (ciclo 183)

Mejora de rendimiento **P-0137** (issue **#136**) sin reporte externo nuevo.
No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación.

- **Síntoma.** Con un parche pendiente en un clon de git, la interfaz podía
  dar un tirón al aparecer el aviso y, en modo en vivo, repetirlo cada dos
  minutos aunque el aviso ya estuviera publicado. El modo en vivo vuelve a
  consultar GitHub en cada tick; cada pasada con parche ejecutaba
  `self_update.plan()` dos veces en el hilo de la GUI (botón «Actualizar
  ahora» y acción de la notificación), y `plan()` lanza cinco procesos `git`.
- **Causa.** `_on_patch_checked()` llamaba a `_refresh_self_update_button()` y
  después a `_update_notification_actions()`, y ambos resolvían el estado del
  clon por su cuenta. El corte de avisos repetidos estaba después de la
  primera consulta, así que un tick idéntico volvía a sondear el clon.
- **Solución.** El aviso resuelve el plan una sola vez
  (`_self_update_plan_for()`), lo comparte con el botón y con las acciones, y
  devuelve antes de consultar cuando el commit remoto y el estado no cambiaron.
  `_refresh_self_update_button()` acepta el plan ya calculado; un `None`
  explícito significa «no disponible» y no vuelve a lanzar `git`.
- **Pruebas.** `tests/test_patch_watch_ui.py`: el aviso consulta el clon una
  sola vez, un tick repetido no lo vuelve a consultar, un commit nuevo sí, y
  el botón reutiliza el plan recibido. Los 25 tests del módulo pasan.
- **Archivos.** `packagemaker.py`, `tests/test_patch_watch_ui.py`,
  `CHANGELOG.md`, `CONFIRM.MD`, `bugs.md`, `docs/bugs_en_observacion.md` y
  `docs/archive/ciclos_mantenimiento.md`.
- **Commit.** `b0dee78` (código y pruebas); este documento se publica en el
  commit siguiente del ciclo.
- **Verificación.** Suite completa: **2153 pasan, 1 omitida, 73 subtests**;
  `pyflakes` y `py_compile` limpios.
- **Sigue pendiente.** P-0130/P-0131/P-0134 (arranque) esperan el perfilado en
  el equipo del reporte; Q-046 (aplicación y reinicio automáticos) y Q-047
  (motores y formatos) siguen esperando la decisión del propietario.

## 2026-12-07 — El aviso de parche por git permite actualizar (ciclo 182)

Mejora de interfaz **P-0136** (issue **#136**) reportada por `JesusQuijada34`.
No cambia el motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`,
la ley de nombres ni el método de compilación.

- **Síntoma.** El aviso automático de un commit nuevo en un clon de git no
  ofrecía ninguna acción: para actualizar había que abrir Configuración y
  localizar el botón «Actualizar ahora». El canal de releases sí mostraba
  «Ver release».
- **Causa.** `_update_notification_actions()` sólo construía acciones para
  `CHANNEL_RELEASE`; el canal git devolvía una lista vacía.
- **Solución.** El aviso del canal git incluye ahora «Actualizar ahora», que
  reutiliza el flujo existente de confirmación y aplicación (Q-041). La acción
  sólo se ofrece cuando `self_update.plan().can_apply` es verdadero, así que un
  árbol sucio, el modo de uso medido o la actualización desactivada no muestran
  un botón que no puede funcionar.
- **Pruebas.** `tests/test_patch_watch_ui.py`: la acción existe y su callback
  llama a `_on_self_update_requested`; no se ofrece cuando `plan()` no puede
  aplicar; el aviso real recibe la acción en `actions`.
- **Archivos.** `packagemaker.py`, `tests/test_patch_watch_ui.py`,
  `CHANGELOG.md`, `CONFIRM.MD`, `bugs.md`, `docs/bugs_en_observacion.md` y
  `docs/archive/ciclos_mantenimiento.md`.
- **Commit.** `805965e` (código y pruebas); este documento se publica en el
  commit siguiente del ciclo.
- **Verificación.** Suite completa: **2150 pasan, 1 omitida, 73 subtests**;
  `pyflakes` y `py_compile` limpios.
- **Sigue pendiente.** Q-046: aplicar la actualización y reiniciar sin
  intervención sigue esperando la decisión del propietario, porque ejecuta
  código remoto y puede interrumpir una compilación o perder trabajo.

## 2026-12-07 — La limpieza del build ya no borra carpetas del usuario (ciclo 181)

Corrección **R-4d9e2a71** (issue **#133**) reportada por `JesusQuijada34`.
No cambia el formato `.iflapp`, la API de `pack_iflapp()`/`verify_iflapp()`, la
ley de nombres ni el método de compilación.

- **Síntoma.** Un build fallido borraba las carpetas `build/` y `dist/`
  completas del proyecto, incluidas las carpetas y archivos que ya existían
  antes de compilar. Reproducido en Linux con un proyecto de plantilla que
  tenía `build/user_asset.txt` y `dist/user_asset.txt`: tras el fallo de Nuitka
  ambos archivos desaparecían.
- **Causa.** `FlangCompiler._cleanup_build_artifacts()` llamaba a
  `remove_tree()` sobre `dist` y `build` siempre que existieran, sin distinguir
  si las había creado el build o si ya estaban en el proyecto. El bloque
  `finally` ejecuta esa limpieza también cuando la compilación falla.
- **Solución.** `FlangCompiler` toma una instantánea al construirse
  (`_snapshot_build_artifacts()`) de los hijos de `dist`/`build`, de los
  `*.spec` y de las carpetas de Nuitka. La limpieza elimina sólo lo que no
  estaba en esa instantánea: si `dist`/`build` no existían, se borran enteras;
  si existían, se conservan sus archivos y se eliminan únicamente los
  artefactos nuevos (`pm-sandbox`, binarios, `*.build`, etc.).
- **Pruebas.** `tests/test_bugfix_round2.py::BuildArtifactCleanupTests` cubre
  los dos casos: conservar archivos previos del usuario y borrar los artefactos
  creados por el build, y eliminar por completo las carpetas que no existían.
  Verificado además con el build real del proyecto de plantilla: el fallo de
  Nuitka ya no borra `build/user_asset.txt` ni `dist/user_asset.txt`.
- **Archivos.** `lib/blindcubeEngine/BuildThread.py`,
  `tests/test_bugfix_round2.py`, `CHANGELOG.md`, `bugs.md`, `CONFIRM.MD`,
  `docs/bugs_en_observacion.md` y `docs/archive/ciclos_mantenimiento.md`.
- **Commit.** `5c46c2c` (código y pruebas); este documento se publica en el
  commit siguiente del ciclo.
- **Verificación.** Suite completa: **2147 pasan, 1 omitida, 73 subtests**;
  `pyflakes` y `py_compile` limpios.
- **Sigue abierto.** El `WIN32: ACCESO DENEGADO` de Windows sigue pendiente de
  la evidencia del equipo del reporte.

## 2026-12-07 — El arranque recuerda la familia tipográfica entre sesiones (ciclo 180)

Mejora de rendimiento de la interfaz para los reportes **P-0130** (issue
**#130**), **P-0131** (issue **#131**) y **P-0134** (issue **#134**), todos de
`JesusQuijada34`. No cambia el motor, el formato `.iflapp`, la ley de nombres ni
el método de compilación.

- **Síntoma.** En el equipo de 2 núcleos la fase «fuente» del arranque llegó a
  **7,19 s** (issue #134) y a 1,12–1,21 s en los otros dos reportes. La ventana
  espera esa resolución antes de construir la primera página.
- **Causa.** `QFontDatabase.families()` es la llamada más cara de la fase en
  Windows y se ejecutaba en **cada** arranque, aunque la familia elegida casi
  nunca cambia entre sesiones. Las cachés existentes (`_system_families`,
  `_family_availability`, `_scan_signature`) sólo evitaban repetir la
  enumeración dentro del mismo proceso.
- **Solución.** `lib/font_manager.py` gana
  `cached_resolved_family(kind)`/`remember_resolved_family(kind, family)`, que
  guardan la familia resuelta en `data/fonts/.preferred_families.json`. La
  entrada incluye la firma de la caché de fuentes descargadas y caduca a los
  7 días: descargar, reemplazar o borrar una fuente, o cambiar de ruta la
  instalación, invalida el recuerdo y obliga a resolver de nuevo. Un archivo
  corrupto o un directorio de solo lectura se ignoran sin romper el arranque.
  `lib/fluent_theme.py` registra las fuentes de `data/fonts` y consulta ese
  recuerdo antes de enumerar, tanto para la fuente de interfaz como para la
  monoespaciada.
- **Medición (dos procesos, offscreen).** Primer arranque: 1 enumeración de
  familias y se guarda `Roboto`. Segundo arranque: **0 enumeraciones** y la
  misma familia. El primer arranque se comporta exactamente como antes.
- **Pruebas.** Cuatro casos nuevos en `tests/test_font_startup_caching.py`: la
  familia recordada evita la siguiente enumeración, una firma de caché distinta
  invalida el recuerdo, la entrada caducada se resuelve de nuevo y un archivo
  corrupto se ignora y se reemplaza. El fixture aísla la preferencia en
  `tmp_path` para que la suite no dependa del equipo.
- **Archivos.** `lib/font_manager.py`, `lib/fluent_theme.py`,
  `tests/test_font_startup_caching.py`, `CHANGELOG.md`, `bugs.md`,
  `CONFIRM.MD` y `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Suite completa: **2146 pasan, 1 omitida, 73 subtests**;
  `pyflakes` y `py_compile` limpios.
- **Sigue abierto.** La fase «página inicial» (10,42 s en el issue #134) no se
  toca en este ciclo: sigue pendiente de perfilado en el equipo del reporte.

## 2026-12-07 — Empaquetado: .gitignore, scripts auxiliares y lector del updater (ciclo 179)

Corrección **R-4d9e2a71** (issue **#133**) reportada por `JesusQuijada34`.
No cambia el formato `.iflapp`, la API de `pack_iflapp()`/`verify_iflapp()`, la
ley de nombres ni el método de compilación.

- **Síntoma.** El build «borraba todas las carpetas» y sólo dejaba `dist` en el
  paquete, compilaba `updater.py`/`iflapp_format.py` como si fueran la
  aplicación (dejando `updater_pmboot.py`) y el paquete no incluía el lector
  que importa el updater.
- **Causa 1 — `.gitignore` anidado.** `_should_exclude()` comparaba los
  patrones con barra contra el primer o el último componente del nombre, así
  que `docs/_build/` excluía la carpeta `docs` entera y un patrón como
  `.github/workflows` vaciaba `.github`.
- **Causa 2 — scripts auxiliares.** `find_scripts()` compilaba todos los `.py`
  de la raíz; `updater.py` (que importa PyQt6) recibía la inyección del
  bootloader y dejaba `updater_pmboot.py`.
- **Causa 3 — lector ausente.** `iflapp_format.py` quedaba excluido por el
  patrón `*.py` y no estaba en `mandatory_paths`, así que el `updater.py`
  empaquetado fallaba al importarlo.
- **Solución.** `_should_exclude()` acepta la ruta relativa y compara los
  patrones con barra contra ella (con soporte `**/`); `_copy_package_files()`
  pasa la ruta relativa al filtro de `copytree`. `find_scripts()` omite
  `updater.py`, `iflapp_format.py`, `removeme.py` y `packagemaker.py`.
  `iflapp_format.py` se copia explícitamente al paquete junto a `updater.py`.
- **Pruebas.** `tests/test_package_gitignore_paths.py` (un patrón anidado
  conserva su carpeta padre y excluye sólo su subárbol) y
  `tests/test_build_infra_scripts.py` (los auxiliares no se compilan; el
  paquete lleva `iflapp_format.py` aunque `*.py` esté excluido). Verificado
  además con un build zipapp de extremo a extremo: `scripts=['demo']`, paquete
  con `demo.pyz`, `updater.py` e `iflapp_format.py`, y cero `_pmboot.py`.
- **Archivos.** `lib/blindcubeEngine/BuildThread.py`,
  `tests/test_package_gitignore_paths.py`,
  `tests/test_build_infra_scripts.py`, `CHANGELOG.md`, `bugs.md`, `CONFIRM.MD`,
  `docs/bugs_en_observacion.md`.
- **Commit.** `d950f34` (código y pruebas); este documento se publica en el
  commit siguiente del ciclo.
- **Verificación.** Suite completa: **2142 pasan, 1 omitida, 73 subtests**;
  `pyflakes` y `py_compile` limpios.
- **Reportado por.** `JesusQuijada34`, issue #133. Queda pendiente el
  `WIN32: ACCESO DENEGADO` de Windows hasta recibir el árbol antes/después, el
  log del build y el origen del empaquetado.

## 2026-12-06 — Notificaciones y pestaña Construir (ciclo 178)

Tres correcciones reportadas por `JesusQuijada34`: **R-4c8d2f61** (issue
**#136**), **R-7a1e5c93** (issue **#135**) y **R-2f9b6d47** (issue **#132**).
No cambian el motor, el formato `.iflapp` ni la ley de nombres.

- **#136 — notificaciones ilegibles.** Causa: el distintivo del tipo era un
  `QLabel` con `QGraphicsOpacityEffect` anidado dentro de la sombra gráfica del
  contenedor; Qt lo pintaba desplazado hasta el texto, encima de la descripción.
  Además el título y la descripción compartían una línea sin reservar la altura
  del icono. Solución: `_BadgeLabel` dibuja el distintivo en su `paintEvent`
  (círculo blanco + SVG) y anima una propiedad propia `badge_opacity`, sin
  efectos anidados; el título reserva `ICON_SIZE - TEXT_SPACING` y la
  descripción empieza justo en el borde inferior del icono.
- **#135 — acciones de la ficha durante el build.** Causa: sólo se
  deshabilitaba «Compilar»; con el hilo en marcha se podía lanzar un segundo
  empaquetado, instalar o borrar la carpeta del proyecto. Solución:
  `ProjectDetailsDialog._set_building()` bloquea ejecutar, instalar, borrar,
  desinstalar y compilar mientras dura el build (y la instalación que compila
  primero); `compile_action()`/`install_action()` ignoran un segundo disparo.
- **#132 — cabecera de Construir y errores sin conexión.** Causa: el progreso
  se copiaba bajo el título, así que un error largo estiraba la cabecera y
  comprimía los controles; el marquee de trabajo era global y se encendía en
  cualquier página; y un fallo de `pip` por falta de internet se registraba como
  `[WARN]`. Solución: el progreso vive sólo en la barra de estado; el marquee se
  resuelve por fuente (`build` enciende únicamente la barra de Construir);
  `build_sandbox.is_network_failure()` detecta el fallo de red y
  `_open_sandbox()` lo informa como `[ERROR]`, corta la instalación remota y
  sigue con el backend embebido y las dependencias locales (modo de red de uso
  medido). La tarjeta de notificación se ancla por su borde inferior al crecer y
  la «x» cierra al instante aunque el puntero esté encima.
- **Pruebas.** `tests/test_notification_icons.py` (posición y pintado del
  distintivo), `tests/test_notification_card_redesign.py` (línea título-icono,
  anclaje al expandir, cierre forzado), `tests/test_activity_bar_and_subtitle.py`
  (marquee por página), `tests/test_live_mode.py` (progreso sólo en la barra de
  estado), `tests/test_project_details_build_lock.py` (bloqueo de acciones) y
  `tests/test_build_sandbox_network.py` (detección de red y `[ERROR]`).
- **Archivos.** `lib/notification_card.py`, `packagemaker.py`,
  `lib/projectDetailsDialog.py`, `lib/blindcubeEngine/build_sandbox.py`,
  `tests/test_notification_icons.py`, `tests/test_notification_card_redesign.py`,
  `tests/test_activity_bar_and_subtitle.py`, `tests/test_live_mode.py`,
  `tests/test_project_details_build_lock.py`,
  `tests/test_build_sandbox_network.py`, `CHANGELOG.md`, `CONFIRM.MD`,
  `docs/bugs_en_observacion.md`. La petición de actualización automática con
  reinicio del issue #136 queda como **Q-046** en `CONFIRM.MD`: aplicar código
  remoto y reiniciar sin confirmación es un cambio de comportamiento y no se
  autoaprueba.
- **Verificación.** Suite completa: **2138 pasan, 1 omitida, 73 subtests**;
  `pyflakes` y `py_compile` limpios.
- **Reportado por.** `JesusQuijada34`, issues #136, #135 y #132.

## 2026-12-06 — El diálogo de creación acepta el payload del CLI (ciclo 177)

Corrección **R-7f2c4a91** (issue **#129**), hallada en auditoría interna sin
reporte externo. No cambia el motor, el formato `.iflapp`, la ley de nombres ni
el método de compilación: la ruta simple del diálogo conserva su comportamiento
anterior y el proyecto creado sigue saliendo de `ProjectNameFormatter`.

- **Causa.** `_handle_gui_actions()` entrega a `showCreateProjectDialog()` el
  diccionario de datos del CLI, pero el método esperaba una ruta y llamaba a
  `os.path.basename(projectPath)`. Con un `dict` eso lanzaba `TypeError`, el
  diálogo mostraba un error y no creaba el proyecto. Además, el formulario
  ignoraba `--name`, `--version`, `--author`, `--publisher`, `--description` y
  `--platform`, y `_ejecutarCreacionProyecto()` forzaba siempre `Knosthalij` en
  la carpeta canónica y en `details.xml`, aunque el CLI pidiera `linux` o `all`.
- **Solución.** `_create_project_dialog_defaults()` normaliza la ruta histórica
  o el payload del CLI y prerrellena nombre, versión, autor, publisher,
  descripción y plataforma; la ruta simple mantiene el nombre de la carpeta y
  `Knosthalij`. `_ejecutarCreacionProyecto()` acepta `platform` y `shortname`,
  usa el `shortname` del CLI como identificador de la aplicación y normaliza la
  plataforma con `ProjectNameFormatter.normalize_platform()` para el nombre de
  carpeta, `details.xml` y las plantillas. Una plataforma desconocida se rechaza
  con el mensaje de validación y no deja una carpeta a medias.
- **Pruebas.** `tests/test_create_dialog_cli_payload.py` (5 casos; los 5 fallan
  con el código anterior): normalización del payload y de la ruta simple,
  prerrelleno real del diálogo sin `TypeError`, creación con `--platform linux`
  y `--shortname mi-app` (carpeta `Acme.mi-app.v1.0.0-…-Danenone` y
  `<platform>Danenone</platform>` en `details.xml`) y rechazo de `StoneCube`
  sin escribir nada.
- **Archivos.** `packagemaker.py`,
  `tests/test_create_dialog_cli_payload.py`, `CHANGELOG.md`, `bugs.md`,
  `CONFIRM.MD`, `docs/bugs_en_observacion.md` y
  `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Suite completa: **2120 pasan, 1 omitida, 73 subtests**;
  `pyflakes` y `py_compile` limpios.
- **Reportado por.** Auditoría interna (sin reporte de usuario), issue #129.

## 2026-12-06 — La compilación acepta los alias históricos de plataforma (ciclo 176)

Corrección **R-3b7d1f9a** (issue **#128**), hallada en auditoría interna sin
reporte externo. No cambia el formato del paquete ni la ley de nombres: un
proyecto con plataforma canónica compila igual y los alias pasan a normalizarse
como ya hacía el resto de la aplicación.

- **Causa.** La ley de nombres sólo admite `Danenone`, `Knosthalij` y
  `AlphaCube`, pero los proyectos creados por versiones anteriores pueden
  declarar `Windows`, `Linux` o `Multi` en `details.xml`.
  `FlangCompiler.parse_details_xml()` guardaba el valor crudo en
  `platform_type` y `should_compile_for_platform()` lo comparaba con las tres
  formas canónicas. Cualquier alias devolvía `False` para todas las
  plataformas, así que el build abortaba con el error de plataforma y no
  generaba el paquete.
- **Solución.** `parse_details_xml()` normaliza la plataforma con
  `ProjectNameFormatter.normalize_platform()`. Un valor desconocido se conserva
  tal cual para que el error del build muestre exactamente lo declarado.
- **Pruebas.** `tests/test_build_platform_aliases.py` cubre `Windows`, `Linux`,
  `Multi`, `windows` y `all`; comprueba que `platform_type` queda canónico, que
  el proyecto pasa la puerta de plataforma y que `StoneCube` se conserva para el
  mensaje de error. Los nueve subtests de alias fallan con el código anterior.
- **Archivos.** `lib/blindcubeEngine/BuildThread.py`,
  `tests/test_build_platform_aliases.py`, `CHANGELOG.md`, `bugs.md`,
  `CONFIRM.MD`, `docs/bugs_en_observacion.md` y
  `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Suite completa: **2115 pasan, 1 omitida, 73 subtests**;
  `pyflakes` y `py_compile` limpios.
- **Reportado por.** Auditoría interna (sin reporte de usuario).

## 2026-12-06 — La página Crear conserva la capitalización del publisher (ciclo 175)

Corrección **R-c10d7dbd** (issue **#127**), hallada en auditoría interna sin
reporte externo. No cambia el motor, el formato `.iflapp`, la ley de nombres ni
el método de compilación: la carpeta creada pasa a cumplir la ley que ya
aplicaban el resto de rutas de creación.

- **Causa.** La ley de nombres exige que el publisher conserve la capitalización
  declarada (`JesusQuijada34`, no `jesusquijada34`), pero la página **Crear**
  la destruía con `str.lower()` antes de generar el proyecto.
  `on_github_verification_finished()` (`packagemaker.py`) calculaba
  `empresa = self.input_empresa.text().strip().lower().replace(" ", "-")`, así
  que la carpeta canónica y `details.xml` guardaban el publisher en minúsculas.
  El resto de rutas de creación (asistente `pm_dashboard`, CLI, plantillas y la
  ruta histórica) ya lo conservaban desde R-5d8b3a26; la página Crear era la
  única que quedaba.
- **Solución.** La página Crear conserva el texto del fabricante y deja que
  `ProjectNameFormatter.normalize_publisher()` translitere acentos y colapse
  separadores sin cambiar mayúsculas ni minúsculas. Los espacios se siguen
  convirtiendo en guiones antes de la validación, igual que antes.
- **Pruebas.** `tests/test_create_page_publisher_case.py` crea un proyecto real
  desde la página Crear y comprueba que la carpeta y `details.xml` conservan
  `JesusQuijada34`; un segundo caso verifica que `Jesús` se translitera a
  `Jesus` sin perder la mayúscula. Ambos fallan con el código anterior.
- **Archivos.** `packagemaker.py`, `tests/test_create_page_publisher_case.py`,
  `CHANGELOG.md`, `bugs.md`, `CONFIRM.MD`,
  `docs/bugs_en_observacion.md` y `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Suite completa: **2112 pasan, 1 omitida, 64 subtests**;
  `pyflakes` y `py_compile` limpios.
- **Reportado por.** Auditoría interna (sin reporte de usuario).

## 2026-12-06 — El publisher conserva su capitalización en los metadatos y en la ficha (ciclo 174)

Corrección **R-5d8b3a26** (issue **#126**), hallada en auditoría interna sin
reporte externo. No cambia el motor, el formato `.iflapp`, la ley de nombres ni
el método de compilación: un publisher ya canónico produce el mismo nombre de
carpeta que antes.

- **Causa.** La ley de nombres exige que el publisher conserve la capitalización
  declarada (`JesusQuijada34`, no `Jesusquijada34`), pero tres rutas la destruían
  con `str.capitalize()`.
  (a) `build_variables()` (`lib/makeselfEngine/templates.py`) calculaba
  `COMPANY = publisher_slug.capitalize()`. Como `__COMPANY__` alimenta
  `version.res`, el proyecto generado declaraba `CompanyName`, `FileDescription`,
  `ProductName` y `LegalCopyright` en minúsculas mientras `details.xml` seguía
  mostrando el publisher correcto: los dos ficheros de identidad del mismo
  proyecto no coincidían.
  (b) `ProjectDetailsDialog` (`lib/projectDetailsDialog.py`) aplicaba
  `.capitalize()` al publisher de la ficha, así que la interfaz mostraba
  `Jesusquijada34`.
  (c) `create_version_res()` de la fábrica histórica (`lib/projectFactory.py`)
  repetía el mismo `.capitalize()`.
- **Solución.** Las tres rutas usan el publisher normalizado tal cual. El
  publisher sigue pasando por `normalize_publisher()`, que translitera acentos y
  colapsa separadores, pero ya no cambia mayúsculas ni minúsculas.
- **Pruebas.** `tests/test_publisher_capitalization.py` añade cuatro casos:
  `build_variables()` conserva `PUBLISHER`, `COMPANY`, `PRODUCT_NAME`,
  `FILE_DESCRIPTION` y `LEGAL_COPYRIGHT`; un proyecto creado de extremo a
  extremo comparte el publisher en `details.xml` y `version.res`; la fábrica
  histórica conserva la capitalización en `version.res`; y la ficha del
  proyecto muestra el publisher exacto. Los cuatro fallan con el código
  anterior.
- **Archivos.** `lib/makeselfEngine/templates.py`, `lib/projectDetailsDialog.py`,
  `lib/projectFactory.py`, `tests/test_publisher_capitalization.py`,
  `CHANGELOG.md`, `docs/archive/ciclos_mantenimiento.md` y `CONFIRM.MD`.
- **Verificación.** Suite completa: **2110 pasan, 1 omitida, 64 subtests**;
  `pyflakes` y `py_compile` limpios.
- **Reportado por.** Auditoría interna (sin reporte de usuario).

## 2026-12-06 — El asistente de proyecto respeta la plataforma y la versión (ciclo 173)

Corrección **R-2f9c4e71** (issue **#125**), hallada en auditoría interna sin
reporte externo. No cambia el motor, el formato `.iflapp`, la ley de nombres ni
el método de compilación: una entrada válida produce el mismo nombre canónico
que antes.

- **Causa.** `NewProjectWizard.create_project()` (`lib/pm_dashboard.py`) tenía
  dos fallos. (a) La plataforma se deducía del **texto visible** del
  desplegable con un mapa de etiquetas en español (`"Windows"`, `"Linux"`,
  `"Multiplataforma"`), pero los ítems se rellenan con `tr(...)`: en cualquier
  idioma distinto del español, «Cross-platform» y sus traducciones no
  coincidían y la opción multi-plataforma caía al valor por defecto
  `Knosthalij`. (b) La versión se pasaba cruda a
  `format_project_folder()`; un `2` o `v2` —válidos en el diálogo principal, la
  CLI y las plantillas— abortaba con «Versión inválida».
- **Solución.** La plataforma canónica viaja como dato del ítem
  (`addItem(tr(clave), "Knosthalij"|"Danenone"|"AlphaCube")`) y se lee con
  `currentData()`, así que el idioma ya no interviene. La versión se normaliza
  con `ProjectNameFormatter.normalize_version_base()` antes de construir la
  carpeta, con el mismo criterio que el resto de la aplicación (sin números cae
  a `1.0`).
- **Pruebas.** `tests/test_dashboard_new_project.py` añade ocho casos: los
  datos canónicos de los tres ítems en español, inglés, francés y alemán; que
  «Cross-platform» crea una carpeta `-AlphaCube` con `details.xml`
  `AlphaCube`; que Windows y Linux conservan su plataforma; que la versión `2`
  produce `v2.0`; y que una versión sin números cae a `1.0`. Siete fallan con el
  código anterior. `test_dashboard_notifications.py` usa ahora un
  identificador inválido (`bad/name`) para ejercer la ruta de error, porque la
  versión ya no es una entrada inválida.
- **Archivos.** `lib/pm_dashboard.py`, `tests/test_dashboard_new_project.py`,
  `tests/test_dashboard_notifications.py`, `CHANGELOG.md`, `bugs.md`,
  `docs/bugs_en_observacion.md` y `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Suite completa: **2106 pasan, 1 omitida, 64 subtests**;
  `pyflakes` y `py_compile` limpios.
- **Reportado por.** Auditoría interna (sin reporte de usuario).

## 2026-12-06 — El saneado de reportes oculta todas las rutas (ciclo 172)

Corrección **R-3f7c9a52** (issue **#124**), hallada en auditoría interna sin
reporte externo. No cambia el motor, el formato `.iflapp` ni el método de
compilación: el texto sin rutas se publica igual que antes.

- **Causa.** `report_telemetry.sanitize()` y `errorReporter.sanitize()`
  prometían ocultar cualquier ruta absoluta, pero `_ABSOLUTE_PATH_RE` sólo
  reconocía `C:\...`, rutas POSIX y el `home` del usuario. Una ruta Windows con
  barra inclinada (`D:/Proyectos/...`), un recurso UNC
  (`\\servidor\recurso\...`) o una URL `file:///C:/Users/...` se publicaban
  intactas en el issue de GitHub, en la telemetría y en el contexto que AIDE
  envía al proveedor. Una ruta entre comillas con espacios
  (`"C:\Program Files\App\app.exe"`) se cortaba en el primer espacio y dejaba
  `Files\App\app.exe` visible.
- **Solución.** La expresión regular de ambos módulos reconoce rutas Windows
  con `\` o `/`, recursos UNC y URLs `file://`; el bloque entre comillas se
  oculta entero para no perder los espacios. `errorReporter.sanitize()`
  sustituye el `home` con cualquiera de los dos separadores. Las URLs
  `http(s)://` y las rutas relativas siguen intactas.
- **Pruebas.** `tests/test_report_extension.py` y
  `tests/test_error_reporter.py` añaden siete casos: rutas Windows con `/`,
  UNC, `file://`, rutas entrecomilladas con espacios (Windows y POSIX), el
  `home` con ambos separadores y la conservación de URLs y rutas relativas.
  Cinco fallan con el código anterior.
- **Archivos.** `lib/report_telemetry.py`, `lib/errorReporter.py`,
  `tests/test_report_extension.py`, `tests/test_error_reporter.py`,
  `CHANGELOG.md`, `bugs.md` y `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Suite completa: **2098 pasan, 1 omitida, 64 subtests**;
  `pyflakes` y `py_compile` limpios.
- **Reportado por.** Auditoría interna (sin reporte de usuario).

## 2026-12-06 — Una ventana cerrada deja de sondear y repintar otras ventanas (ciclo 171)

Corrección **R-4c7d2e91** (issue **#123**), hallada en auditoría interna al
repetir la suite completa. No cambia el motor, el formato `.iflapp` ni el método
de compilación: el tema se sigue aplicando igual mientras la ventana está viva.

- **Causa.** `PackageTodoGUI.theme_timer` se creaba sin padre (`QTimer()`) y
  `closeEvent` no lo detenía. Como el cierre es animado, el temporizador seguía
  latiendo cada segundo después de cerrar. Al detectar un cambio de tema,
  `check_theme_change()` llama a `apply_theme()`, que repinta **todas** las
  barras de acción del proceso (`page_action_bar._BARS`). Una ventana anterior
  con otro `last_theme_mode` re-pulía la barra de la ventana en curso y hacía
  intermitente `test_reapplying_the_same_bar_theme_does_not_repolish` (contador
  `StyleChange == 1`) en la suite completa, no en aislado.
- **Solución.** El temporizador pasa a ser hijo de la ventana (`QTimer(self)`) y
  `closeEvent` llama a `_stop_window_timers()`, que detiene `theme_timer` y
  `_patch_timer` de forma idempotente antes de la animación de cierre. Una
  ventana cerrada ya no sondea ni puede reestilar otras ventanas.
- **Pruebas.** `tests/test_window_timer_lifecycle.py` comprueba que el
  temporizador pertenece a la ventana, que el cierre lo detiene (también el de
  parches) y que una ventana cerrada con un tema pendiente distinto del sistema
  no provoca `StyleChange` en la barra de otra ventana. Las tres pruebas fallan
  con el código anterior.
- **Archivos.** `packagemaker.py`, `tests/test_window_timer_lifecycle.py`,
  `CHANGELOG.md` y `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Suite completa: **2091 pasan, 1 omitida, 64 subtests**;
  `pyflakes` y `py_compile` limpios. El archivo de la barra de acciones pasó
  ocho ejecuciones seguidas sin fallos.
- **Reportado por.** Auditoría interna (sin reporte de usuario).

## 2026-12-06 — Los nombres con espacios o guiones repetidos se crean (ciclo 170)

Corrección **R-7a2d9c64** (issue **#122**), hallada en auditoría interna sin
reporte externo. No cambia el formato canónico, el motor, el formato `.iflapp`
ni el método de compilación: un nombre válido se normaliza igual que antes.

- **Causa.** `ProjectNameFormatter.normalize_publisher()` y `normalize_app_id()`
  cambiaban cada espacio por un guion sin colapsar los separadores. `My  Company`
  y `My - Company` acababan en `My--Company`, que el patrón de segmento
  (`^[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*$`) rechaza, así que la creación abortaba con
  «Publisher inválido» aunque el propio mensaje permite espacios y guiones.
- **Solución.** `_collapse_separators()` reduce las secuencias de espacios y
  guiones (`[\s-]+`) a un único guion y recorta los de los extremos antes de
  validar. Los caracteres no permitidos (`/`, `.`, `@`…) siguen rechazándose y
  una entrada sin letras ni números cae a los valores por defecto.
- **Pruebas.** `SeparatorNormalizationTests` cubre publisher y app con espacios
  dobles, `espacio-guion-espacio`, guiones consecutivos y extremos, la carpeta
  canónica resultante (`My-Company.my-app.v1.0-26.12-06.01-Danenone`) con su
  `parse_project_folder()`, la caída a los valores por defecto y que los
  caracteres inseguros siguen rechazándose.
- **Archivos.** `lib/makeselfEngine/naming.py`,
  `tests/test_project_name_formatter.py`, `CHANGELOG.md` y
  `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Suite completa: 2088 pasan, 1 omitida, 64 subtests;
  `pyflakes` y `py_compile` limpios.
- **Reportado por.** Auditoría interna (sin reporte de usuario).

## 2026-12-06 — El ZIP histórico no puede escribir fuera del destino (ciclo 169)

Corrección de seguridad **R-8b4f2d61** (issue **#121**), hallada en auditoría
interna sin reporte externo. No cambia el comportamiento del motor, el formato
`.iflapp` ni el método de compilación: un ZIP legítimo se extrae igual que antes.

- **Causa.** Quedaban dos extracciones con `extractall` sin validar nombres: el
  stub autocontenido de `lib/blindcubeEngine/dropper.py` (payload ZIP histórico
  de los `.run`) y `install_archive()` de
  `src/templates/project/updater.py.template` (ZIP de actualización de los
  proyectos generados). Una entrada `../victima.txt` o una ruta absoluta
  escribía fuera del directorio temporal.
- **Solución.** El dropper valida cada entrada con el `_safe()` que ya usaba el
  TAR, rechaza enlaces simbólicos y escribe archivo a archivo. La plantilla gana
  `_extract_zip()`, que resuelve cada ruta con `_inside()` (realpath +
  `commonpath`), rechaza enlaces y devuelve `ERROR` antes de escribir. El resto
  de extracciones ya usaban `lib/safe_zip.safe_extract_zip`.
- **Pruebas.** `test_legacy_zip_payload_cannot_escape_the_work_directory` y
  `test_install_rejects_zip_slip_before_writing_outside` fallan con el código
  anterior y pasan con el arreglo; `test_dropper_runs_legacy_zip_payload`
  confirma que el ZIP histórico legítimo sigue funcionando.
- **Archivos.** `lib/blindcubeEngine/dropper.py`,
  `src/templates/project/updater.py.template`,
  `tests/test_iflapp_dropper_sandbox.py`,
  `tests/test_template_updater_iflapp.py`, `AGENTS.md` y `CHANGELOG.md`.
- **Verificación.** Suite completa: **2083 pasan, 2 omitidas, 64 subtests**;
  `pyflakes` y `py_compile` limpios.
- **Reportado por.** Auditoría interna (sin reporte de usuario).

## 2026-12-06 — La reversión de actualizaciones no sale del destino (ciclo 168)

Corrección de seguridad **R-4c9e2a71** (issue **#120**), hallada en auditoría
interna sin reporte externo. No cambia el comportamiento del motor, el formato
`.iflapp` ni el método de compilación: un manifiesto válido se revierte igual
que antes.

- **Causa.** `update_supervisor.rollback()` y `_rollback_tree()` de la plantilla
  de proyecto tomaban la ruta `path` del `manifest.json` y la unían al destino
  sin normalizarla. Un respaldo manipulado con `"path": "../victima.txt"` (o una
  ruta absoluta) borraba o sobrescribía archivos fuera de la carpeta de la
  aplicación. `apply_tree()` tampoco comprobaba que el destino siguiera dentro
  del árbol si un subdirectorio era un enlace simbólico.
- **Solución.** `_safe_relative()` rechaza rutas absolutas, unidades de Windows
  y componentes `..`; `_inside()` resuelve la ruta y exige que quede dentro de
  la base. `rollback()` marca la reversión como incompleta (`False`) cuando el
  manifiesto trae una entrada insegura y no toca nada fuera del destino.
  `apply_tree()` aborta y revierte antes de copiar o borrar una ruta insegura.
  La misma validación se aplicó a la copia autocontenida de
  `src/templates/project/updater.py.template`.
- **Pruebas.** `tests/test_update_supervisor.py` cubre `..`, rutas absolutas y
  un enlace simbólico que apunta fuera; `tests/test_template_updater_iflapp.py`
  repite el caso en el updater que se copia a los proyectos. Cuatro pruebas
  nuevas que fallan con el código anterior.
- **Estabilidad de la suite.** Dos pruebas dependían de estado global de otras
  pruebas y fallaban de forma intermitente: `test_action_bar_theme` contaba un
  `StyleChange` encolado por la primera pasada del tema y
  `test_pushbox_notifications` encontraba el gestor global de notificaciones
  lleno (devolvía `None`). Ahora la primera drena los eventos encolados y la
  segunda reinicia el gestor por prueba.
- **Archivos.** `lib/update_supervisor.py`,
  `src/templates/project/updater.py.template`, `tests/test_update_supervisor.py`,
  `tests/test_template_updater_iflapp.py`, `tests/test_action_bar_theme.py`,
  `tests/test_pushbox_notifications.py` y `CHANGELOG.md`.
- **Verificación.** Suite completa: **2081 pasan, 1 omitida, 64 subtests**;
  `pyflakes` y `py_compile` limpios.
- **Reportado por.** Auditoría interna (sin reporte de usuario).

## 2026-12-06 — Supervisión de reinicio y actualización por diferencias (ciclo 167)

Mejora normal del issue **#91** (R-5b7c2e19, punto 3 del reporte #83). No cambia
el motor, el formato `.iflapp` ni el método de compilación.

- **Comparación de versiones.** `lib/update_supervisor.py` calcula la huella
  SHA-256 de cada archivo (`snapshot`), compara dos árboles (`diff_snapshots`) y
  lee el diff de un clon de git (`git_changes`). Informa de archivos nuevos,
  cambiados y eliminados sin tocar `data/` ni los artefactos de compilación
  (`build/`, `__pycache__`, `.git`, `node_modules`, `.venv`...).
- **Aplicación reversible.** `apply_tree()` copia sólo lo que cambia, elimina
  los archivos obsoletos y guarda una copia de todo lo reemplazado en
  `data/update-backup/<marca>/` con un `manifest.json`; `rollback()` restaura el
  estado anterior. `data/` nunca se sobrescribe ni se borra. Si una copia falla
  a mitad, la actualización se revierte antes de devolver error.
- **Instaladores.** `IFLAPPInstallerWorker` e `InstallerWorker` extraen a un
  directorio temporal y aplican el árbol por diferencias en vez de sobrescribir
  a ciegas; el segundo respeta el ejecutable en uso. El updater de los proyectos
  generados (`src/templates/project/updater.py.template`) hace lo mismo con su
  propia copia autocontenida.
- **Supervisor de reinicio.** Tras un `self_update.apply()` correcto, la ventana
  arranca `update_supervisor.spawn_restart(wait_pid=...)`, que espera a que este
  proceso termine y relanza la aplicación. `ModernUpdaterWindow` también usa el
  supervisor al terminar una release. Se apaga con `PM_UPDATE_RESTART=0` y la
  suite lo hace para no relanzar procesos.
- **CLI.** `updater.py` añade `--apply-update DIR`, `--rollback DIR` y
  `--restart`; el ejecutable compilado atiende `--pm-supervisor`.
- **Informe.** `self_update.apply()` deja el diff aplicado en
  `data/update_report.json`, y los instaladores hacen lo mismo con el árbol
  aplicado.
- **Archivos.** `lib/update_supervisor.py`, `lib/self_update.py`,
  `lib/coreUpdater/workers.py`, `lib/coreUpdater/windows.py`, `updater.py`,
  `packagemaker.py`, `src/templates/project/updater.py.template`, `AGENTS.md`,
  `tests/conftest.py`, `tests/test_update_supervisor.py`,
  `tests/test_updater_apply_update.py`, `tests/test_self_update.py`,
  `tests/test_patch_watch_ui.py`, `tests/test_template_updater_iflapp.py`,
  `CHANGELOG.md` y `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Veinticuatro pruebas nuevas: comparación de huellas, diff de
  git con renombrados/altas/bajas, aplicación y reversión completa, respaldo de
  `data/`, fallo de copia con rollback, respeto del ejecutable en uso, línea de
  comando del supervisor, espera y relanzamiento, informe del diff y los dos
  instaladores (`.iflapp` y release) con sus pruebas de extremo a extremo. Suite
  completa: 2077 pasan, 1 omitida, 64 subtests; `pyflakes` y `py_compile`
  limpios.
- **Reportado por.** JesusQuijada34 (issue #83, punto 3; migrado a #91).

## 2026-12-05 — La ayuda gana índice, glosario y el tema de actualizaciones (ciclo 166)

Mejora normal del issue **#89** (R-9c2e4a71, reporte del issue #63). No cambia
el motor, el formato `.iflapp` ni el método de compilación.

- **Índice navegable.** `HelpPage` pinta bajo la introducción un índice con un
  enlace por tema (`help.index`); al pulsar uno la lista se desplaza hasta su
  tarjeta. El índice sigue al buscador: oculta los temas filtrados y se esconde
  cuando no queda ninguno.
- **Glosario.** Nuevo tema `glossary` con los términos que usa la aplicación:
  publisher, app, plataforma, versión, paquete, motor, entorno aislado,
  blindaje, parche y addon.
- **Actualizaciones.** Nuevo tema `updates`: la comprobación cada seis horas,
  el `fetch` + `merge --ff-only` sin force ni rebase, la reversión al commit
  anterior y el modo red «uso medido».
- **Catorce idiomas.** `help.index` y los dos temas nuevos están traducidos en
  los catorce catálogos; las doce lenguas adicionales se curan en
  `tools/translations_help.py` y se regeneran con
  `python -m tools.generate_lang_files`.
- **Archivos.** `lib/help_page.py`, `lang/es.json`, `lang/en.json`, los doce
  catálogos restantes, `tools/translations_help.py`, `tests/test_help_page.py`,
  `CHANGELOG.md` y `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Tres pruebas nuevas en `tests/test_help_page.py` (índice
  completo y salto, índice que sigue al filtro y se oculta, glosario con sus
  términos), dos casos más en la búsqueda por tema y el índice comprobado en la
  retraducción. La búsqueda pasa a exigir que el tema esperado aparezca entre
  los resultados, porque un término puede documentarse en varios temas. Suite
  completa: 2053 pasan, 1 omitida, 64 subtests; `pyflakes` y `py_compile`
  limpios.
- **Reportado por.** JesusQuijada34 (issue #63, migrado a #89).

## 2026-12-05 — La cola de reportes se vacía desde el CLI y al arrancar (ciclo 165)

Mejora normal del issue **#92** (R-7d4a2b86, reporte del issue #83). No cambia
el motor, el formato `.iflapp` ni el método de compilación.

- **Reintento al arrancar.** `packagemaker.py` lanza en un hilo daemon
  `flush_queued_reports()`, que publica los reportes encolados con la sesión de
  GitHub del usuario. Sólo corre con el envío automático activo, red «sin
  restricción» y `PM_REPORT_FLUSH` distinto de `0`; si algo falla, la cola
  queda intacta.
- **CLI sin GUI.** `--flush-reports` vacía la cola desde la consola o el
  ejecutable cuando la interfaz no arranca. Sin sesión no toca nada y sale con
  código 1; los envíos fallidos se vuelven a encolar.
- **Fallos de arranque.** Cuando `collect_internal_errors()` impide abrir la
  ventana, `queue_startup_errors()` encola un reporte `StartupError` antes de
  cerrar, en vez de limitarse a mostrar la ventana de error.
- **Sin duplicados.** `report_queue.enqueue()` descarta una huella ya enviada o
  ya pendiente; `has_pending()` expone la comprobación.
- **Código compartido.** `github_issue_reporter.report_from_entry()` y
  `send_entry()` centralizan la conversión de una entrada de la cola en un
  `Report`; la página de Reportes y el CLI usan la misma ruta.
- **Archivos.** `lib/report_queue.py`, `lib/github_issue_reporter.py`,
  `lib/report_page.py`, `lib/cliHandler.py`, `packagemaker.py`,
  `tools/translations_cli.py`, `tools/translations_cli_help.py`, los catorce
  catálogos `lang/*.json`, `tests/test_report_flush.py`, `CHANGELOG.md` y
  `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Veintiuna pruebas nuevas en `tests/test_report_flush.py`
  (deduplicado por huella, entradas sin huella, mapeo de campos, fallo de la
  API, flag y despacho del CLI, vaciado con y sin sesión, errores de arranque
  y las guardas del reintento automático). Suite completa y `pyflakes`
  limpios.
- **Reportado por.** JesusQuijada34 (issue #83, migrado a #92).

## 2026-12-05 — Notificaciones con iconos SVG y confirmación iOS (ciclo 164)

Mejora normal del issue **#90** (R-8f3a1c64, reporte del issue #83). No cambia
el motor, el formato `.iflapp` ni el método de compilación.

- **Iconos SVG en lugar de emojis.** `lib/app_icons.py` gana
  `notification_type_svg()` y `notification_type_pixmap()`: un círculo relleno
  del color del aviso con el glifo en blanco para `info`, `question`,
  `warning`, `error` y `success`. El glifo ya no depende de la fuente de emojis
  del sistema, que cambia de forma y tamaño entre Windows, macOS y Linux.
- **Icono de la aplicación + distintivo de tipo.** `NotificationWidget` pinta
  como icono principal el de la aplicación que generó el aviso (`icon_path` o
  `app/app-icon.png`, con respaldo al SVG del tipo) y superpone un distintivo
  SVG del tipo en la esquina inferior derecha. `warning` y `error` parpadean
  tres veces (parpadeo finito, no infinito) con una sola animación reutilizada;
  `info` y `success` quedan fijos y el distintivo arranca con opacidad 1,0.
- **Confirmación de autoactualización estilo iOS.** `_confirm_self_update()`
  deja el `QMessageBox.question` crudo y usa `pm_confirm()` de
  `lib/alert_dialog.py`, el diálogo temático de tarjeta redondeada, icono en
  círculo y botones en píldora.
- **Archivos.** `lib/app_icons.py`, `lib/notification_card.py`,
  `packagemaker.py`, `tests/test_notification_icons.py`,
  `tests/test_alert_dialog.py`, `CHANGELOG.md` y
  `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Diez pruebas nuevas en `tests/test_notification_icons.py`
  (SVG por tipo, respaldo sin icono de app, icono explícito, distintivo dentro
  del icono, opacidad inicial y parpadeo finito sólo en avisos) y dos en
  `tests/test_alert_dialog.py` (la confirmación usa `pm_confirm`). Suite
  completa: 2029 pasan, 1 omitida, 64 subtests; `pyflakes` y `py_compile`
  limpios.
- **Reportado por.** JesusQuijada34 (issue #83, migrado a #90).
- **Decisión de diseño.** La expansión del mensaje conserva el cambio de
  tamaño instantáneo: animar la geometría de una ventana translúcida con sombra
  choca con `UpdateLayeredWindow` en Windows (R-2b9e4c17). El reacomodo de la
  bandeja sigue siendo animado, como en el ciclo 163.

## 2026-12-05 — Bandeja de notificaciones con contador y sin saltos (ciclo 163)

Mejora normal del issue **#90** (R-8f3a1c64, reporte del issue #83). No cambia
el motor, el formato `.iflapp` ni el método de compilación.

- **Contador independiente.** `NotificationCounter` (`lib/notificationSystem.py`)
  es una ventana propia con una píldora del acento del sistema debajo de la
  bandeja. Se oculta con cero o una notificación, cuenta las visibles y satura
  en «9+». La bandeja se sube lo justo para que la ventana de la tarjeta (con su
  margen de sombra) no se solape con la del contador.
- **Sin saltos al reacomodar.** La animación de entrada y la de reacomodo
  escribían la misma propiedad `pos`; cuando una notificación llegaba mientras
  la anterior se cerraba, la entrada imponía su posición final y la tarjeta
  saltaba sobre la anterior. `_reposition_notifications()` detiene la animación
  de entrada antes de mover y reutiliza una sola animación por tarjeta.
- **Archivos.** `lib/notificationSystem.py`, `tests/test_notification_counter.py`,
  `CHANGELOG.md` y `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Doce pruebas nuevas: visibilidad con 0/1/2 avisos, retorno a
  uno, saturación en «9+», geometría del contador y del apilado, y parada de la
  animación de entrada. Suite completa: 2017 pasan, 1 omitida, 64 subtests;
  `pyflakes` y `py_compile` limpios.
- **Reportado por.** JesusQuijada34 (issue #83, migrado a #90).
- **Pendiente del issue.** Los iconos SVG de la notificación y el `QMessageBox`
  con estilo iOS siguen abiertos en #90.

## 2026-12-05 — La TUI degrada sus glifos en consolas heredadas (ciclo 161)

Mejora normal sobre la interfaz de texto. No cambia el formato `.iflapp`, el
método de compilación ni el comportamiento de la GUI.

- **R-739d5fec — `UnicodeEncodeError` en consolas Windows con `cp1252`.** Los
  mensajes de la TUI imprimían `✔`, `✖`, `⚠`, `ℹ`, `›`, `●`, `○`, `─`, `█` y
  `·` sin comprobar la codificación de la salida, así que en una consola heredada
  cada aviso abortaba el comando con `UnicodeEncodeError`. Ahora `_sym()` degrada
  cada glifo a su equivalente ASCII (`OK`, `x`, `!`, `i`, `>`, `*`, `-`, `-`,
  `#`, `.`) cuando `sys.stdout.encoding` no puede representarlo, y lo deja
  intacto cuando la terminal es UTF-8.
- **Detección por llamada.** `_ASCII_ONLY` queda en `None` y la comprobación se
  hace al imprimir, para que un cambio de `stdout` (redirección, `capsys`,
  consola reabierta) se respete. `True`/`False` siguen forzando el modo.
- **Pruebas.** `tests/test_tui_ascii_fallback.py` (18 casos) escribe en un
  `stdout` real `cp1252` con `errors="strict"` y comprueba que `_ok`, `_err`,
  `_warn`, `_info`, `_banner`, `_hr` y `_prompt_choice` no lanzan, además del
  mapeo de cada glifo y la detección con un stream sin `encoding`.

## 2026-12-05 — AIDE: el fallo dice si es de sesión, plan o red (ciclo 162)

Mejora normal del issue **#85** (R-9e4b1d72). No cambia el motor, el formato
`.iflapp` ni el método de compilación.

- **El error deja de ser genérico.** `aide_backend.classify_error()` separa los
  fallos en `auth`, `plan`, `connection` y `unknown` usando el código HTTP y el
  texto del proveedor. La página muestra `aide.error_auth` («vuelve a iniciar
  sesión»), `aide.error_plan` («revisa la suscripción o el límite») o
  `aide.error_connection` («comprueba la red») en vez de volcar el mensaje
  crudo. Un fallo desconocido conserva el comportamiento anterior.
- **El catálogo se vuelve a consultar al cambiar la configuración.** Si la
  tarjeta Configuración → AIDE guarda otro proveedor o modelo,
  `AidePage.refresh_settings()` pide de nuevo la lista de modelos; antes sólo se
  pedía al abrir la página y al cambiar de proveedor.
- **Archivos.** `lib/aide_backend.py`, `lib/aide_page.py`,
  `tools/translations_aide.py`, `lang/*.json` (3 claves nuevas en los 14
  catálogos), `tests/test_aide_backend.py`, `tests/test_aide_chat.py`,
  `CHANGELOG.md` y `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Pruebas nuevas: clasificación por código y por texto,
  `error_key` en los caminos de Copilot y OpenAI, catálogo traducido en los 14
  idiomas y consulta del catálogo al guardar un modelo nuevo. Suite completa:
  1987 pasan, 1 omitida, 64 subtests; `pyflakes` y `py_compile` limpios.
- **Reportado por.** JesusQuijada34 (issue #85, reporte desde la aplicación).
- **Pendiente del issue.** Confirmar si la congelación persiste con el envío ya
  fuera del hilo de la GUI; hace falta una captura o el desglose de tiempos del
  equipo del reporte. El issue #88 sigue abierto por ese punto.

## 2026-12-05 — La cola de trabajo pasa a los issues de GitHub (ciclo 160)

Cambio de proceso, no de engine. No cambia el formato `.iflapp`, el método de
compilación ni el comportamiento de la aplicación.

- **Los ficheros de gestión salen del repositorio.** `bugs.md`, `CONFIRM.MD`,
  `docs/bugs_resueltos.md`, `docs/bugs_en_observacion.md` y
  `docs/archive/confirm_history.md` ocupaban ~130 KB y duplicaban lo que ya
  vive en los issues. Toda la cola se migró a GitHub: 24 issues (#86–#109) con
  etiquetas `bug`, `enhancement`, `engine-change`, `needs-approval`,
  `approved` y `archive`.
- **Los cambios de engine se aprueban en su issue.** La marca `[x] SÍ` del
  propietario y la autoaprobación de `owner-proxy` (`[x] AUTO (owner-proxy)` +
  `[auto-owner-proxy]`) se anotan como comentario en el issue correspondiente,
  con la etiqueta `needs-approval` o `approved` como estado visible.
- **El historial de aprobaciones no se pierde.** Las decisiones de `CONFIRM.MD`
  quedan archivadas en el issue #109.
- **Se actualizaron** `automation/issues-bot/PROMPT.md`, las skills
  `repo-maintenance`, `owner-proxy`, `debugging`, `detective` y
  `package-lifecycle`, `AGENTS.md`, `README.md` y `scripts/README_TERMINAL.md`
  para que ninguna instrucción apunte a un fichero que ya no existe.
- **Pruebas.** Se retiró `tests/test_confirm_channel.py`, que validaba la
  integridad de `CONFIRM.MD`; el resto de referencias se reescribieron. Suite
  completa: 1979 pasan, 1 omitida, 64 subtests; `pyflakes` y `py_compile`
  limpios.

## 2026-12-05 — AIDE: cancelar la espera en curso (ciclo 159)

Mejora normal derivada del push a `main` del propietario (commit `61e5694`),
que añadió la prueba de cancelación y el parámetro `cancel_event` sin cablear.
No cambia el motor, el formato `.iflapp` ni el método de compilación.

- **R-9a3c7e21 — El botón de AIDE no permitía cancelar.** Mientras AIDE
  esperaba la respuesta, el botón de envío quedaba deshabilitado y no había
  forma de recuperar la pregunta ni de detener la espera. Ahora el mismo botón
  pasa a «Cancelar» y sigue activo: al pulsarlo retira la burbuja pendiente,
  devuelve el texto al campo, restaura el estado y descarta la respuesta que
  llegue tarde mediante `threading.Event` + `cancel_event` en `ask_async`.
  La llamada al SDK ya en vuelo no se puede abortar, pero su resultado se
  ignora.
- **`tr("cancel")` resolvía en inglés.** Las claves sueltas del grupo `common`
  no se encontraban sin el prefijo; ahora `translate()` prueba `common.<clave>`
  antes de caer al inglés, así que el botón muestra «Cancelar» en cada idioma.
- **Limpieza.** Se retira `copilot_models_async`, un duplicado sin uso de
  `models_async` que había añadido el mismo push.
- **Archivos.** `lib/aide_page.py`, `lib/aide_backend.py`, `lib/i18n.py`,
  `tests/test_aide_backend.py`, `tests/test_aide_chat.py`,
  `tests/test_about_page_theme.py`, `CHANGELOG.md`, `bugs.md` y
  `docs/bugs_resueltos.md`.
- **Verificación.** Pruebas nuevas: la espera cancelada descarta la respuesta y
  la espera activa la entrega (`AskAsyncCancellationTests`), y el botón de la
  página cancela y restaura la pregunta (push del propietario). Suite completa:
  1983 pasan, 1 omitida, 64 subtests; `pyflakes` y `py_compile` limpios.
- **Reportado por.** JesusQuijada34 (push `61e5694` a `main`, prueba de
  regresión del issue #85).

## 2026-12-05 — AIDE: catálogo de modelos y rechazos que no se repiten (ciclo 158)

Mejora normal del issue **#85**. No cambia el motor, el formato `.iflapp` ni el
método de compilación.

- **El modelo se elige de un catálogo real.** El campo de modelo es ahora un
  desplegable editable que se rellena con los modelos que Copilot ofrece a la
  cuenta, consultados en el hilo `pm-aide-models` al abrir AIDE y al cambiar de
  proveedor. Si la consulta falla se conserva lo escrito para que el usuario
  pueda probar un identificador propio.
- **Un modelo rechazado no se vuelve a pedir en cada envío.** El backend
  recuerda los modelos que el servicio rechazó en esta sesión, los salta
  mientras quede otro candidato y los retira del catálogo mostrado; al cambiar
  el modelo a mano se olvidan para darle otra oportunidad.
- **Archivos.** `lib/aide_backend.py`, `lib/aide_page.py`,
  `tests/test_aide_backend.py`, `tests/test_aide_chat.py`, `CHANGELOG.md`,
  `bugs.md` y `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Pruebas nuevas: un modelo rechazado no se vuelve a pedir en
  el siguiente envío, el catálogo oculta los rechazados y la página rellena el
  desplegable y lo refresca cuando el modelo falla. Suite completa: 1979 pasan,
  1 omitida, 64 subtests; `pyflakes` y `py_compile` limpios.
- **Reportado por.** JesusQuijada34 (issue #85, reporte desde la aplicación).
- **Pendiente del issue.** Distinguir autenticación, plan y conexión en el
  mensaje de error, una cancelación visible durante la espera y confirmar con
  el equipo del reporte si la congelación persiste con el envío ya fuera del
  hilo de la GUI (**R-9e4b1d72**).

## 2026-12-05 — Acerca de con desplazamiento y reportes pendientes completos (ciclo 158)

Corrección de los issues **#84** (parte reproducible) y **#83** (punto 1). No
cambia el motor, el formato `.iflapp` ni el método de compilación.

- **R-4a8e2c73 — El Acerca de recortaba su contenido.** La página montaba todo
  el contenido directamente en el layout de la pestaña. En una ventana de
  1366×768 la altura mínima (704 px) superaba la disponible y el layout
  comprimía las etiquetas: la descripción del motor quedaba en 4 px de alto y
  no se leía. Ahora la barra de acciones queda fija y el cuerpo vive en un
  `QScrollArea` transparente con la barra de desplazamiento del sistema de
  diseño, así que nada se recorta ni al maximizar.
- **R-7f3b9d15 — «Adjuntar los reportes automáticos pendientes» no los
  adjuntaba.** La casilla sólo añadía una lista de títulos y tipos, sin la
  descripción, el traceback ni el entorno, así que el issue llegaba sin nada
  que diagnosticar. Ahora adjunta `reportes_pendientes.txt` con el contenido
  completo de cada reporte encolado (máximo 20).
- **Archivos.** `packagemaker.py`, `lib/report_page.py`,
  `tests/test_about_page_scroll.py` (nuevo), `tests/test_report_page_ui.py`,
  `CHANGELOG.md`, `bugs.md`, `docs/bugs_resueltos.md` y
  `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Pruebas nuevas: el Acerca de tiene un `QScrollArea`, su
  cuerpo se desplaza en vez de comprimirse, la descripción del motor conserva
  su altura de línea y la barra de acciones queda fuera del área desplazable;
  la casilla adjunta título, descripción, traceback y entorno de cada reporte
  pendiente y no adjunta nada cuando está desmarcada. Suite completa: 1975
  pasan, 1 omitida, 64 subtests; `pyflakes` y `py_compile` limpios.
- **Reportado por.** JesusQuijada34 (issues #83 y #84, reportes desde la
  aplicación).

## 2026-12-05 — AIDE: historial persistente y estados honestos por mensaje (ciclo 157)

Mejora normal **R-2e7b9a43** (issues #79 y #80). No cambia el motor, el formato
`.iflapp` ni el método de compilación.

- **La conversación de AIDE se perdía al cerrar la aplicación.** Ahora se
  guarda en `data/aide_history.json` bajo una clave por usuario (el login de
  GitHub, o `local` sin sesión). Al abrir la página se restaura en la
  transcripción y el hilo vuelve a viajar al proveedor; «Nueva conversación»
  borra también el historial guardado. El archivo nunca sale del equipo.
- **Estado real de cada mensaje.** La burbuja del usuario muestra «Enviando…»
  al salir y «Enviado» cuando el proveedor responde. No se muestra «Leído»
  porque el SDK no confirma la lectura; no se simula un estado que no existe.
- **Archivos.** `lib/aide_history.py` (nuevo), `lib/aide_page.py`,
  `tools/translations_aide.py`, `lang/*.json`, `tests/test_aide_history.py`
  (nuevo), `tests/test_aide_chat.py`, `CHANGELOG.md`, `bugs.md`,
  `docs/bugs_resueltos.md` y `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Pruebas nuevas: guardado y carga por usuario, borrado
  selectivo, límites de turnos y caracteres, archivo corrupto y turnos
  malformados, restauración en una página nueva, borrado con «Nueva
  conversación», estados «Enviando…»/«Enviado» sin «Leído» y las dos claves en
  los 14 catálogos. Suite completa: 1969 pasan, 1 omitida, 64 subtests;
  `pyflakes` y `py_compile` limpios.
- **Reportado por.** JesusQuijada34 (issues #79 y #80, reportes desde la
  aplicación).

## 2026-12-05 — AIDE: reintenta el modelo al enviar y no vuelca el traceback (ciclo 156)

Corrección del issue **#81**. No cambia el motor, el formato `.iflapp` ni el
método de compilación.

- **R-3d9f1a62 — AIDE fallaba con `Model "gpt-4.1" is not available` y el
  traceback completo del SDK.** El SDK de Copilot acepta
  `create_session(model=...)` y valida la disponibilidad del modelo al procesar
  el mensaje, así que el reintento de modelos sólo cubría la creación de la
  sesión: el error llegaba desde `send_and_wait` y la interfaz lo mostraba tal
  cual, con el `JsonRpcClient.request` y su `Traceback`. Ahora:
  - `_send_with_copilot()` prueba los modelos candidatos en la creación **y**
    en el envío; si el modelo no está disponible, pasa al siguiente;
  - el fallo de routing se sigue explicando por separado y no se reintenta con
    otro modelo;
  - los errores del SDK se muestran en una sola línea (`_short_error`), sin el
    traceback que adjunta el cliente JSON-RPC;
  - `aide.model_unavailable_hint` ya no propone `gpt-4.1`, que puede ser justo
    el modelo rechazado (14 catálogos).
- **Archivos.** `lib/aide_backend.py`, `tools/translations_aide.py`,
  `lang/*.json`, `tests/test_aide_backend.py`, `CHANGELOG.md`, `bugs.md`,
  `docs/bugs_resueltos.md` y `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Pruebas nuevas: el modelo rechazado al enviar se reintenta
  con otro disponible, si todos fallan se explica con la lista, el routing no
  se reintenta como si fuera un modelo y un error ajeno se muestra sin
  traceback. Suite completa: 1959 pasan, 1 omitida, 64 subtests; `pyflakes` y
  `py_compile` limpios.
- **Reportado por.** JesusQuijada34 (issue #81, reporte desde la aplicación).

## 2026-12-05 — AIDE: modelos concretos, sin congelar la interfaz y burbujas legibles (ciclo 155)

Corrección de los issues **#79** y **#80** (duplicados) y mejoras normales de
la misma conversación. No cambia el motor, el formato `.iflapp` ni el método de
compilación.

- **R-7a9c3e51 — AIDE pedía el modelo «auto» y fallaba con «Auto couldn't pick
  a model: the routing service is unavailable».** El SDK de Copilot publica
  «auto» en `list_models()` y, como el modelo predeterminado no estaba en esa
  lista, `_create_copilot_session()` abría la sesión con «auto». Ese nombre no
  elige un modelo: delega en un servicio de routing que, si no responde, hace
  fallar el envío con el traceback del SDK. Ahora:
  - `normalize_model()` mapea «auto»/«default» al modelo concreto
    predeterminado (`gpt-4.1`);
  - `_create_copilot_session()` descarta los enrutadores y elige siempre un
    modelo concreto; sólo usa uno si no hay ningún otro;
  - un fallo de routing en el envío se traduce a `aide.model_routing` (en los
    14 catálogos) en lugar de volcar el traceback.
- **R-4b2d8f60 — la interfaz se congelaba al abrir AIDE y al enviar.** Abrir la
  página llamaba a `copilot_available()`, que hacía `__import__(copilot)` en el
  hilo de la GUI: en el equipo del reporte (2 núcleos, 1,9 GB) importar el SDK
  bloqueaba la ventana. Ahora la comprobación usa
  `importlib.util.find_spec()`, que no ejecuta el módulo; la importación real
  ocurre en el hilo `pm-aide`. Además, el contexto del proyecto se recolecta
  dentro de ese hilo (`ask_async(..., context_root=...)`) y no recorriendo el
  árbol en el hilo de la GUI al pulsar «Preguntar».
- **Mejora normal — burbujas de AIDE.** Las respuestas se pintan como Markdown
  (`Qt.TextFormat.MarkdownText`), las burbujas pasan de 560 a 680 px y la
  transcripción baja sola al último mensaje.
- **Archivos.** `lib/aide_backend.py`, `lib/aide_page.py`,
  `tools/translations_aide.py`, `lang/*.json`, `tests/test_aide_backend.py`,
  `tests/test_aide_chat.py`, `CHANGELOG.md`, `bugs.md`,
  `docs/bugs_resueltos.md`, `CONFIRM.MD` y
  `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Pruebas nuevas: «auto» nunca se pide, un modelo concreto de
  la lista sustituye al enrutador, el fallo de routing se explica, la
  comprobación de disponibilidad no importa el SDK, el contexto se recolecta
  en el hilo y las respuestas usan Markdown. Suite completa: 1956 pasan,
  1 omitida, 64 subtests; `pyflakes` y `py_compile` limpios.
- **Reportado por.** JesusQuijada34 (issues #79 y #80, reportes desde la
  aplicación).

## 2026-12-04 — AIDE: modelos reales de Copilot y error accionable (ciclo 154)

Corrección de los issues **#71** y **#77** (el segundo duplica el primero). No
cambia el motor, el formato `.iflapp` ni el método de compilación.

- **R-6f2a9d17 — AIDE enviaba el modelo `gpt-5.4`, que Copilot no conoce.**
  El modelo predeterminado era un marcador inventado y el SDK lo rechazaba con
  `JSON-RPC Error -32603: Execution failed: Model "gpt-5.4" is not available`,
  así que ninguna consulta se procesaba. Ahora:
  - el predeterminado es `gpt-4.1` y el valor antiguo guardado en `aide_model`
    se lee como vacío; el nombre de un endpoint OpenAI propio se conserva tal
    cual;
  - antes de abrir la sesión se consulta `list_models()` y, si el modelo
    configurado no está en la lista, se usa uno que el SDK publique;
  - si la versión del SDK no ofrece listado, se reintenta con
    `gpt-4.1`, `gpt-5` y `claude-sonnet-4.5` **sólo** cuando el error es del
    modelo (cualquier otro fallo no se reintenta);
  - si ninguno abre sesión, la barra de estado muestra un mensaje traducido con
    los modelos disponibles y dónde cambiarlo (`aide.model_unavailable` y
    `aide.model_unavailable_hint`, en los 14 catálogos).
  Pruebas: `tests/test_aide_backend.py` (normalización, elección entre modelos,
  reintentos y catálogos), `tests/test_aide_chat.py` (mensaje en la página) y
  `tests/test_aide_settings_card.py`.
- **Verificación.** Suite completa, `py_compile` y `pyflakes` limpios.
- **Usuario que reportó:** JesusQuijada34 (issues #71 y #77, reportes desde la
  aplicación). **Commit:** ciclo 154, publicado en `main`.

## 2026-12-04 — bot de issues: reemplazo de plugin local por prompt preset

- Diagnóstico: la app y la GitHub App `openhands-ai` entregan los issues; la
  automatización `ac8c88e1-3da9-46a3-b0ed-06eb1338547c` fallaba con
  `Local plugin path does not exist` porque usaba un plugin en `/tmp`.
- Nuevo `automation/issues-bot/PROMPT.md` y
  `scripts/setup_issues_automation.py` para crear un prompt preset permanente y
  desactivar la automatización rota.
- Comentarios de diagnóstico publicados en #76 y #77.

## 2026-12-04 — Limpieza de interfaz, updater y ayuda (ciclo 153)

Cambios de interfaz y mantenimiento pedidos por el propietario. No cambia el
formato `.iflapp` ni el método de compilación.

- **Progreso al comprobar actualizaciones.** «Comprobar ahora» enciende la
  barra de progreso de la action bar mientras dura la consulta y bloquea la
  tarjeta «Actualizaciones» (interruptores, «Comprobar ahora» y «Actualizar
  ahora»), de modo que no se puede interrumpir ni forzar dos comprobaciones a
  la vez. El estado muestra «Comprobando actualizaciones…» (clave
  `updates.checking`, en los 14 idiomas) y todo se libera al llegar el
  resultado. Pruebas: `tests/test_patch_check_progress.py` (3 casos).
- **Botón «Confirmar» eliminado de Configuración.** Cada control ya se guarda
  y se aplica al instante por el autosave del panel, así que el botón no
  añadía nada y confundía. Se quitan el botón, `confirm_and_go_back`, el tercer
  argumento de `navigationChanged` y la clave `config.confirm` (14 idiomas).
  Pruebas: `tests/test_settings_navigation_bar.py` actualizado, con un caso
  nuevo que comprueba que el cambio se aplica sin confirmar.
- **Modos de compilado en desuso eliminados.** Se quitan «Portable» y «Lite
  (archivo único)» de la pestaña de compilación y de la TUI: el parámetro
  `build_mode` nunca cambiaba el resultado del empaquetado. Se eliminan también
  sus claves de idioma (`build.mode*`, `tui.mode*`, `tui.build_mode`) en los 14
  catálogos y la frase correspondiente de la ayuda. Pruebas: suite completa
  (668 pasan, 32 omitidas).

## 2026-12-04 — Fuentes en caliente y mantenimiento de arranque (ciclo 152)

Corrección de los issues #70 y #73. No cambia el motor, el formato `.iflapp` ni
el método de compilación.

- **R-2f6d91a0 — La fuente automática dejaba widgets con la tipografía anterior
  (issues #70 y #73).** El cambio en caliente ya reescribía las hojas QSS, pero
  algunos controles conservaban una `QFont` explícita. Ahora se actualizan sólo
  las familias de interfaz con la familia efectiva elegida por Qt; las fuentes
  monoespaciadas y de emoji se conservan. Pruebas: `tests/test_font_family_propagation.py`,
  `tests/test_font_application_guard.py`, `tests/test_font_manager.py` y
  `tests/test_settings_fonts_and_notifications.py` (32 pasan, 1 omitida).
- **Verificación.** `py_compile` y `pyflakes` limpios en los archivos modificados.

- **R-4c8e2d17 — Reportes automáticos de arranque durante el splash (issue #72;
  relacionados #65, #74 y #75).** `StartupLag` ya no reporta como tirón una
  fase lenta anterior a `compuerta` cuando la interfaz quedó lista antes de la
  espera mínima del splash. La compuerta, el desvanecido y la espera extra se
  mantienen como fases visibles. Pruebas: `tests/test_startup_timing.py`,
  `tests/test_startup_phase_labels.py` y `tests/test_startup_i18n_performance.py`
  (48 pasan).
- **R-5d1c7a42 — Sobrepaso pequeño del splash (issue #74).** Se añade una
  tolerancia de 0,5 s al comparar el tiempo real de interfaz lista con el mínimo
  deliberado del splash. Así, los 0,16 s de #74 se tratan como jitter normal,
  mientras que un exceso claro como el de #65 sigue generando diagnóstico.
  Pruebas nuevas: 2 casos en `tests/test_startup_timing.py`.

> Nota de verificación: en la selección adicional de reportes, el test
> preexistente `test_enabled_report_is_sanitized` espera literalmente
> `<path>`, pero la implementación actual sanea esa ruta como `~/packagemaker`;
> este commit no modifica ese contrato ajeno al arreglo de StartupLag.

## 2026-12-03 — AIDE, tarjeta de notificaciones y envío de reportes (ciclo 151)

Corrección de los issues #67 y #69 y mejora del issue #68. No cambia el motor,
el formato del paquete ni el método de compilación.

- **R-3f7a2c95 — AIDE no respondía: «mode must be 'coding-agent' or 'empty'»
  (issue #69).** `aide_backend._new_copilot_client()` reintentaba con
  `mode="copilot-cli"`, un valor que el SDK de Copilot rechaza. Ahora prueba la
  firma sin argumentos y, si el SDK exige `mode`, usa los dos valores válidos
  (`coding-agent` y `empty`) en orden; los `TypeError`/`ValueError` ajenos a
  `mode` siguen propagándose. Pruebas: `tests/test_aide_backend.py` (22 pasan).
- **R-7c1d4e28 — La notificación mostraba un recuadro borroso enorme con la
  capa blanca en el centro y se veía «licuado» al desvanecerse (issue #67).**
  El desenfoque de Windows (`SetWindowCompositionAttribute`, añadido en el
  ciclo 149) se aplicaba a toda la ventana, márgenes de la sombra incluidos, así
  que el cristal era mayor que la tarjeta. Se retira; la tarjeta conserva su
  capa blanca translúcida, el radio de 12 px y la sombra. Prueba de regresión en
  `tests/test_notification_window_geometry.py`.
- **R-8a2e5b41 — El envío de reportes no mostraba progreso y usaba texto
  temporal (issue #68).** El envío y el reenvío de la cola corren ahora en un
  `QThread` (`_TaskWorker`): la barra de actividad de la barra de Reportes se
  enciende mientras dura, los controles que podrían interrumpir el envío
  (Enviar, Actualizar, adjuntar, campos, cola y autoenvío) se deshabilitan y el
  resultado se anuncia con la notificación flotante (éxito, duplicado, cola o
  error) en lugar del texto temporal del formulario. Los errores de validación
  siguen señalándose junto al formulario. Pruebas:
  `tests/test_report_page_ui.py` (17 pasan).
- **#66 — `StartupLag` (1.7 s en ventana).** Triaje: mismo equipo que
  #62/#64/#65 (Celeron N2805, 2 núcleos, 1.9 GB) y mejor que el #65 (ventana
  4.06 s → 1.74 s; página inicial 3.03 s → 0.62 s). No hay regresión
  determinista; se cierra como variación de carga del equipo y el seguimiento
  sigue en #65.
- **Archivos.** `lib/aide_backend.py`, `lib/notification_card.py`,
  `lib/report_page.py`, `tests/test_aide_backend.py`,
  `tests/test_notification_window_geometry.py`, `tests/test_report_page_ui.py`,
  `CHANGELOG.md`, `bugs.md`, `CONFIRM.MD`, `docs/bugs_resueltos.md` y
  `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Suite completa y `pyflakes` limpios.

## 2026-12-03 — Verificación y triaje de la cola (ciclo 150)

Ciclo de mantenimiento sin cambios de motor. Se verificaron y cerraron los
issues #55, #59 y #36, y se triaron los reportes automáticos #62/#64/#65 y la
propuesta #63.

- **#55 — Fuentes (R-9b5e2a41).** Verificado en `b431a15`:
  `tests/test_font_family_propagation.py` y
  `tests/test_settings_fonts_and_notifications.py` (18 pasan). Issue cerrado.
- **#59 — PushBox y aviso de releases (R-6c8d4f23).** Verificado en `b431a15`:
  `tests/test_pushbox_notifications.py`,
  `tests/test_notification_card_redesign.py`,
  `tests/test_notification_window_geometry.py`, `tests/test_patch_watch.py` y
  `tests/test_patch_watch_release.py` (60 pasan). Issue cerrado.
- **#36 — `QThread: Destroyed while thread ... is still running`
  (R-6a2d8b41).** Verificado en `b431a15`: `tests/test_profile_page.py` (20
  pasan). Issue cerrado; la ficha pasa de `docs/bugs_en_observacion.md` a
  `docs/bugs_resueltos.md`.
- **#62/#64/#65 — `StartupLag`.** Diagnóstico: los tres son del mismo equipo
  (Celeron N2805, 2 núcleos, 1.9 GB) y del commit `149512a`. El tramo «ventana:
  página inicial» mide 0.50 s, 1.80 s y 3.03 s con el mismo código: una
  variación de 6× que apunta a carga del equipo, no a una regresión. `#62` y
  `#64` se cierran como duplicados; `#65` queda abierto pidiendo un reporte
  nuevo sobre `main` actual (`b431a15`).
- **#63 — Ayuda y addons.** Se separa en la mejora normal **R-9c2e4a71**
  (ampliar los temas de ayuda) y el cambio de engine **Q-043** (ayuda desde
  `docs/topics/*__LANG.md`, addons como carpetas y gestor de extensiones
  `.addonkpkg`). Q-043 queda pendiente en `CONFIRM.MD` y no se autoaprueba por
  la carga de librerías nativas externas.
- **Archivos.** `bugs.md`, `CONFIRM.MD`, `CHANGELOG.md`,
  `docs/bugs_resueltos.md`, `docs/bugs_en_observacion.md` y
  `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Suite completa y `pyflakes` en la revisión final del ciclo.

## 2026-12-03 — Tipografía en caliente, tarjeta PushBox y aviso de releases (ciclo 149)

Corrección de los issues #55 y #59. No cambia el motor, el formato del paquete
ni el método de compilación.

- **R-9b5e2a41 — La fuente elegida en Configuración no llegaba a los estilos
  locales (issue #55).** `design_tokens.FONT_STACK` se importaba por valor en
  `SidebarItem`, `aide_page`, `page_action_bar` y `settings_cards`, así que esos
  módulos conservaban la pila del arranque. Además, las hojas que cada widget
  instalaba con `setStyleSheet` llevan su propia `font-family` y ganan a la hoja
  global. Ahora `ui_font_stack()` devuelve la pila vigente y
  `rewrite_ui_font_family()` reescribe las declaraciones de interfaz sin tocar
  las monoespaciadas ni las de emoji. `fluent_theme.apply_ui_font_to_widgets()`
  recorre las hojas locales al cambiar la fuente y
  `PackageTodoGUI._on_config_font_changed()` lo llama después de reconstruir la
  hoja global, de modo que el cambio se ve al instante.
- **R-6c8d4f23 — La tarjeta PushBox recortaba el mensaje y el aviso de
  actualización no servía fuera de un clon (issue #59).** La tarjeta medía
  340×100 px fijos y el mensaje de tres líneas se salía; los botones quedaban
  debajo del texto. El rediseño separa la tarjeta en `lib/notification_card.py`
  y los tipos en `lib/notification_types.py`: barra lateral corta, icono,
  título, mensaje limitado a tres líneas con botón `⌄`/`⌃` para expandirlo,
  acciones debajo del texto, «x» arriba y altura calculada con
  `QFontMetrics`. El gestor apila por la altura real de cada ventana
  (`NotificationWidget.card_height()` y la señal `resized`) para que dos avisos
  nunca se solapen. En Windows se añade el desenfoque de fondo con
  `SetWindowCompositionAttribute`; fuera de Windows queda la capa blanca
  translúcida. El canal de actualización se elige por instalación:
  `is_git_checkout()` mantiene la comparación de commits de `main`, y una copia
  sin `.git` usa `RELEASES_API_URL`, compara `tag_name` con `app_version` de
  `details.xml` (`parse_version`/`version_is_newer`) y ofrece una acción
  **Ver release** que abre el navegador. «Actualizar ahora» sólo se habilita en
  el canal de commits.
- **i18n.** Nuevas claves `notifications.expand`/`notifications.collapse` y
  `updates.release_available`/`updates.release_up_to_date`/`updates.view_release`
  en los catorce catálogos, con traducciones curadas en
  `tools/translations_pushbox.py` y `tools/translations_updates.py`; los
  catálogos se regeneran con `python -m tools.generate_lang_files`.
- **Archivos.** `lib/design_tokens.py`, `lib/fluent_theme.py`,
  `lib/SidebarItem.py`, `lib/aide_page.py`, `lib/page_action_bar.py`,
  `lib/settings_cards.py`, `lib/notification_card.py`,
  `lib/notification_types.py`, `lib/notificationSystem.py`,
  `lib/patch_watch.py`, `packagemaker.py`, `tools/translations_pushbox.py`,
  `tools/translations_updates.py`, `lang/*.json`, `CHANGELOG.md`, `bugs.md`,
  `CONFIRM.MD`, `docs/bugs_resueltos.md` y
  `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** `tests/test_font_family_propagation.py` (reescritura de
  pilas de interfaz y respeto de monoespaciadas),
  `tests/test_notification_card_redesign.py` (7 casos: tres líneas, expansión,
  sombra dentro de la ventana, acciones debajo del mensaje, capa blanca y
  apilado por altura) y `tests/test_patch_watch_release.py` (12 casos: canal por
  `.git`, comparación de versiones, release disponible/al día/offline, modo
  medido y canal de commits intacto). Los tests de la ventana real
  (`tests/test_patch_watch_ui.py`) cubren el texto de release y la acción
  **Ver release**. Suite completa: **1920 pasan, 1 omitida, 64 subtests**;
  `pyflakes` y `py_compile` limpios.
- **Reportado por.** JesusQuijada34 (issues #55 y #59, reportes desde la
  aplicación).


## 2026-12-03 — Configuración: Actualizaciones con intervalo real, carpetas y docs de extensiones (ciclo 148)

Corrección del issue #60 y de las mejoras normales que pedía el mismo reporte.
No cambia el motor, el formato del paquete ni el método de compilación.

- **R-5a9c3e72 — El aviso de parches anunciaba «cada 6 h» aunque el modo en vivo
  consulta cada 2 min, y sus controles vivían dentro de «Notificaciones y
  avisos».** `config.patch_check_hint` era un texto fijo en los catorce
  catálogos: el intervalo real depende de `live_mode`
  (`patch_watch.LIVE_INTERVAL_SECONDS = 120` frente a
  `DEFAULT_INTERVAL_HOURS = 6`), así que el texto contradecía el comportamiento.
  Además la tarjeta mezclaba parches, notificaciones y modo táctil.
- **Solución.** `patch_watch.effective_interval_seconds()`, `format_interval()`
  e `interval_label()` calculan el intervalo vigente; la nueva tarjeta
  **Actualizaciones** (clave `updates`, icono `refresh`) reúne el interruptor de
  parches, el aviso dinámico con `{interval}`, «Comprobar ahora», «Actualizar
  ahora», el estado y el modo en vivo. Al marcar o desmarcar el modo en vivo el
  aviso pasa de «cada 2 min» a «cada 6 h» sin reiniciar. Se añade
  `patch_check_on_startup` (por defecto `true`): el arranque sólo fuerza la
  consulta si el usuario lo permite, en lugar de ignorar siempre el intervalo.
- **Mejoras del mismo reporte.**
  - Tarjeta **Carpetas y datos** (`paths`): archivo de configuración, carpeta de
    proyectos y carpeta de extensiones, con botones para abrirlas
    (`open_local_path()` usa `QDesktopServices` y nunca lanza).
  - La página raíz agrupa sus tarjetas en **General**, **Interfaz**,
    **Actualizaciones y red** y **Avanzado** (`SettingsListPage.add_section()`).
  - Icono propio de fuentes: `font` en `lib/app_icons.py`, una «T» con serifas,
    usado por la tarjeta de fuentes en lugar del genérico de descarga.
  - La tarjeta Extensiones estrena el botón **Ver documentación**, que abre
    `docs/sidebar_extensions.md`.
- **Documentación.** `docs/sidebar_extensions.md` explica el manifiesto YAML
  completo (campos, secciones, orden, `builder`/`class`/`plugin`, `requires`),
  un ejemplo de plugin, iconos, traducciones, errores de validación y las reglas
  de seguridad de `class`/`plugin`. El README enlaza la guía.
- **i18n.** Dieciséis claves nuevas o revisadas en `config.*`; las traducciones
  curadas viven en `tools/translations_settings.py` (doce idiomas) y en
  `tools/translations_updates.py` (`patch_check_hint` con `{interval}`). Los
  catorce catálogos se regeneran con `python -m tools.generate_lang_files`.
- **Archivos.** `lib/patch_watch.py`, `lib/settings_panel.py`,
  `lib/settings_cards.py`, `lib/app_icons.py`, `lib/pm_data.py`,
  `packagemaker.py`, `tools/translations_settings.py`,
  `tools/translations_updates.py`, `tools/generate_lang_files.py`,
  `lang/*.json`, `docs/sidebar_extensions.md`, `README.md`,
  `tests/test_settings_updates_and_paths.py`, `CHANGELOG.md`, `bugs.md`,
  `docs/bugs_resueltos.md` y `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Pruebas nuevas en
  `tests/test_settings_updates_and_paths.py` (19 casos): intervalo de 2 min/6 h,
  aviso dinámico, controles de parches dentro de su tarjeta y no en
  notificaciones, orden de tarjetas, grupos de la página raíz, botones de
  carpetas y de documentación, icono de fuentes, preferencia de arranque y las
  dieciséis claves en los catorce catálogos. Suite completa: **1892 pasan, 1
  omitida, 64 subtests**; `pyflakes` y `py_compile` limpios.
- **Reportado por.** JesusQuijada34 (issue #60, reporte enviado desde la
  aplicación).

## 2026-12-03 — El tema deja de re-pulir los controles que ya están iguales (ciclo 147)

Corrección de un defecto de rendimiento detectado con el reporte automático del
issue #54. No cambia el motor, el formato del paquete ni el método de
compilación.

- **R-7d3a8e42 — Cada pasada del tema re-pulía todos los controles con
  plantilla aunque su hoja no cambiara.** `restyle_themed_widgets()` resolvía
  bien los widgets construidos con `apply_widget_style` (comparaba la hoja
  antes de aplicarla), pero para los construidos con `set_qss` vaciaba la hoja
  y volvía a componer la cadena de plantillas sin comparar nada. El arranque
  aplica el tema dos veces —antes de crear las páginas y después—, así que la
  segunda pasada re-pulía 26 controles de la página inicial (12 `QLabel`, 12
  `QLineEdit`) más los dos botones de la barra de acciones, y cada cambio de
  tema claro/oscuro o cada guardado de ajustes que reaplica el tema pagaba lo
  mismo.
- **Causa raíz.** La rama de `_pm_qss_chain` no podía comparar porque primero
  borraba la hoja del widget (`setStyleSheet("")`) y después la reconstruía con
  `set_qss`, que a su vez re-pulía en cada paso.
- **Solución.** `lib/fluent_theme.py` gana `render_qss_template()` (resuelve una
  plantilla sin tocar el widget) y `render_qss_chain()` (reproduce exactamente
  la hoja que deja aplicada una cadena), y `restyle_themed_widgets()` sólo
  llama a `setStyleSheet` cuando la hoja calculada difiere de la vigente. El
  resultado es idéntico píxel a píxel; desaparece el trabajo repetido.
- **Medición (offscreen, misma sesión).** La construcción de la ventana baja de
  72 a 46 llamadas a `setStyleSheet`; reaplicar el mismo tema pasa de re-pulir
  26 widgets a 0. El tramo `ventana_tema` del arranque cae de 3,96 ms a 2,16 ms
  en el equipo de desarrollo (≈45 %), y en el equipo del reporte (Celeron
  N2805, 2 núcleos) cada widget re-pulido cuesta una pasada completa de la hoja
  global.
- **Archivos.** `lib/fluent_theme.py`, `tests/test_startup_theme_before_pages.py`,
  `CHANGELOG.md`, `bugs.md`, `CONFIRM.MD`, `docs/bugs_resueltos.md` y
  `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Dos pruebas nuevas: `test_restyle_skips_template_widgets_whose_stylesheet_did_not_change`
  (una cadena de dos plantillas no se vuelve a aplicar y la cadena reproducida
  es idéntica a la hoja vigente) y `test_reapplying_the_same_theme_repolishes_no_widget`
  (con la ventana real construida, `apply_theme()` sobre el mismo tema no llama
  a `setStyleSheet`). Ambas fallan con el código anterior (26 widgets
  re-pulidos) y pasan con el arreglo.
- **Reportado por.** JesusQuijada34 (issue #54, reporte automático
  `StartupLag`).


## 2026-12-03 — El reporte de tirones mide el retraso real de la compuerta del splash (ciclo 146)

Cierre del issue #53. No cambia el motor, el formato del paquete ni el método de
compilación.

- **R-7b3e2d18 — «notificaciones» 12,41 s con la interfaz lista en 2,23 s
  (issue #53).** Dos causas, ninguna en el servicio de notificaciones. El
  reporte venía del commit `7eab471` (ciclo 137), anterior a R-2f8d6c14: en esa
  versión el tramo cobraba la espera mínima del splash. Y el bloqueo real era la
  validación de la sesión cacheada (`fetch_profile`/`fetch_avatar`) en el hilo
  de la interfaz, corregida en este mismo ciclo como **R-7b4e2a19** (issue
  #57): con el bucle de eventos ocupado, el aviso con el que la compuerta cierra
  la cortina llega tarde. En offscreen `splash.finish()` y
  `start_notification_service()` miden menos de 1 ms.
- **Causa raíz del silencio posterior.** `StartupTimeline.reset()` (ciclo 138)
  descarta el tramo entero antes de medir el servicio. Eso quita el pacing
  deliberado, pero también el retraso real de la compuerta: un tirón de varios
  segundos podía quedarse sin rastro en el reporte. `SplashWaiter.overshoot()`
  mide sólo lo que la compuerta se pasa del mínimo y `finish_splash()` lo
  registra como fase `espera_extra`; la espera deliberada sigue descartada.
- **Desglose.** El cierre de la cortina (`splash.finish()`) tiene su propia fase
  `splash_fade`, así que «notificaciones» mide únicamente la preparación del
  servicio y el próximo `StartupLag` dirá cuál de los dos pesa en Windows.
- **Archivos.** `lib/startup_timing.py` (`SplashWaiter.overshoot()`),
  `packagemaker.py` (`finish_splash`), `tools/translations_issue.py`, los 14
  `lang/*.json`, `tests/test_startup_timing.py` y
  `tests/test_startup_phase_labels.py`.
- **Verificación.** Suite completa: 1868 pasan, 1 omitida, 64 subtests;
  `pyflakes` y `py_compile` limpios. Pruebas nuevas: el exceso de la compuerta
  se mide sólo por encima del mínimo (y es 0 mientras el pacing sigue en
  curso), el reporte lo publica como «espera extra del splash» con su etiqueta
  en los 14 catálogos, y el orden de `finish_splash` (exceso → descarte →
  cierre → servicio) queda fijado.
- **Reportado por.** JesusQuijada34 (issue #53, reporte automático
  `StartupLag`).

## 2026-12-03 — La validación de la sesión cacheada ya no congela el arranque (ciclo 146)

Corrección de un bug normal de rendimiento del arranque. No cambia el motor,
el formato del paquete ni el método de compilación.

- **R-7b4e2a19 — «notificaciones» 17,29 s: la validación del token corría en el
  hilo de la interfaz (issue #57).** Al entrar con la sesión cacheada,
  `start_session_gate()` programaba `_resolve_landing_github(quiet=True)` con un
  `QTimer` y dentro se llamaban `fetch_profile` (tiempo de espera 10 s) y
  `fetch_avatar` (15 s). En el equipo de dos núcleos del reporte, el bucle de
  eventos quedó bloqueado hasta que GitHub respondió; el temporizador del
  splash no pudo dispararse y el aviso se cobró a la fase «notificaciones».
  La espera deliberada del splash ya no se cobraba a esa fase desde
  R-2f8d6c14, pero el bloqueo real seguía ahí.
- **Solución.** La validación arranca un hilo daemon
  (`pm-session-validation`) y devuelve el resultado por la señal
  `sessionValidated`; los cambios de interfaz y la escritura en `pm.data` se
  aplican en el hilo de la ventana. `github_identity.fetch_profile()` acepta
  `persist=False` para que el hilo no escriba ajustes: el perfil se guarda en
  el slot de la interfaz con `persist_session()`. Sin red se conserva la sesión
  cacheada; con un token inválido se limpia y se muestra el landing.
- **Archivos.** `packagemaker.py`, `lib/github_identity.py`,
  `tests/test_session_validation_async.py`, `tests/test_github_identity.py`,
  `CHANGELOG.md` y `docs/bugs_resueltos.md`.
- **Verificación.** Pruebas nuevas: la validación corre en otro hilo y un
  `QTimer` de 50 ms se dispara mientras la red «espera» 0,4 s; sin red no se
  borra la sesión; `fetch_profile(persist=False)` no escribe en `pm.data`.
  Con el código anterior, `fetch_profile` se ejecutaba en el hilo principal y
  la prueba falla. Suite completa: 1866 pasan, 1 omitida, 64 subtests;
  `pyflakes` y `py_compile` limpios.
- **Reportado por.** JesusQuijada34 (issue #57, reporte automático


## 2026-12-03 — Las etiquetas de hardware del reporte vuelven a su idioma (ciclo 145)

Corrección de un bug normal de i18n detectado en auditoría interna. No cambia
el motor, el formato del paquete ni el método de compilación.

- **R-3c9d1a75 — El entorno del reporte mostraba el hardware en inglés con la
  interfaz en otro idioma.** `report_telemetry.environment_markdown()` pide las
  etiquetas con `_env_label()`, que traduce `env.machine`, `env.cpu`,
  `env.gpu`, `env.ram_gb`, `env.screen` y `env.machine_id`. En los doce
  catálogos distintos del español esos seis valores seguían siendo los ingleses
  (`Device`, `Processor`, `Graphics controller`, `RAM (GB)`, `Screen`,
  `Device ID (anonymous)`), mientras las traducciones curadas vivían como
  claves sueltas en la raíz del JSON (`"cpu": "Prozessor"`), donde nadie las
  leía. Un usuario alemán, francés o chino veía la tabla del entorno en inglés.
- **Causa raíz.** `tools/translations_curated.py` volcaba
  `_ENV_HARDWARE_LABELS` con `CURATED[code].update(dict(zip(keys, values)))`, sin
  el prefijo `env.`; el generador reanida las claves por puntos, así que las
  guardaba en la raíz y `env.*` se quedaba con el respaldo inglés.
- **Solución.** Las claves curadas pasan a `env.<key>`. Se retiran las seis
  claves sueltas de los doce catálogos y se regeneran con
  `python -m tools.generate_lang_files`; el español y el inglés no cambian.
- **Archivos.** `tools/translations_curated.py`, `lang/*.json` (12 catálogos),
  `tests/test_report_hardware_and_kinds.py`, `CHANGELOG.md`, `bugs.md`,
  `CONFIRM.MD`, `docs/bugs_resueltos.md` y
  `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Prueba nueva
  `test_hardware_labels_use_the_curated_translation_not_the_english_fallback`:
  exige que cada catálogo tenga el valor curado en `env.*` y que no queden
  claves sueltas en la raíz. Falla con el código anterior (`fr`: `Device` en
  vez de `Appareil`); pasa con el arreglo. Los catorce catálogos quedan con las
  mismas claves (0 faltantes, 0 sobrantes). Suite completa: 1863 pasan, 1
  omitida, 64 subtests; `pyflakes` y `py_compile` limpios.
- **Reportado por.** Auditoría interna de mantenimiento (ciclo 145), al revisar
  que las etiquetas del reporte automático se traduzcan en todos los idiomas.

## 2026-12-03 — «Modo táctil» se aplica al guardarlo (ciclo 144)

Corrección de un bug normal de interfaz detectado en auditoría interna. No
cambia el motor, el formato del paquete ni el método de compilación.

- **R-1a6f9c42 — «Modo táctil» no hacía nada hasta reiniciar.**
  `setup_touch_gestures()` sólo se ejecutaba al construir la ventana, así que
  marcar Configuración → Notificaciones y avisos → «Modo táctil» no activaba el
  gesto de deslizar, y desmarcarlo tampoco lo desactivaba. La clave no está en
  `RESTART_REQUIRED_KEYS`, de modo que tampoco aparecía el aviso de reinicio: el
  ajuste se guardaba y la interfaz seguía igual.
- **Solución.** `PackageTodoGUI.apply_touch_mode(enabled)` activa o desactiva
  `Qt.GestureType.SwipeGesture` (`grabGesture`/`ungrabGesture`) y
  `setup_touch_gestures()` delega en él con el valor guardado.
  `_save_app_config_compact()` compara `touch_mode` antes y después de guardar y
  llama a `apply_touch_mode()` sólo cuando cambió, así que el gesto responde al
  instante sin reiniciar ni tocar los demás guardados. Se retira el
  `installEventFilter(self)` redundante: `event()` ya recibe el
  `QGestureEvent`.
- **Archivos.** `packagemaker.py`, `tests/test_touch_mode_runtime.py`,
  `CHANGELOG.md`, `bugs.md`, `CONFIRM.MD`, `docs/bugs_resueltos.md` y
  `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Pruebas nuevas: seis casos. Tres fallan con el código
  anterior (`apply_touch_mode` no existía y el guardado no activaba ni
  desactivaba el gesto); los seis pasan con el arreglo. Suite completa: 1862
  pasan, 1 omitida, 64 subtests; `pyflakes` y `py_compile` limpios.
- **Reportado por.** Auditoría interna de mantenimiento (ciclo 144), al revisar
  que cada preferencia de Configuración llegue al control que la consume.

## 2026-12-03 — «Opacidad tarjetas UI» llega a las tarjetas (ciclo 143)

Corrección de un bug normal de interfaz detectado en auditoría interna. No
cambia el motor, el formato del paquete ni el método de compilación.

- **R-4d8b1e73 — «Opacidad tarjetas UI» no hacía nada.**
  `lib/settings_panel.py` guardaba `card_opacity` (0–40 %, por defecto 8 %),
  pero ningún widget leía el valor: `card_qss()` usaba
  `rgba(255,255,255,0.04)` fijo y las tarjetas y filas de Configuración
  (`SettingsCard`, `SettingsOptionRow`) pintaban superficies opacas. Además,
  `settings_appearance_state()` no incluía la clave, así que mover el control
  ni siquiera pedía repintar el tema.
- **Solución.** `lib/design_tokens.py` expone `card_opacity()`, que lee la
  preferencia con `get_user_float()`, cae al valor por defecto con datos
  corruptos y la limita a `0`–`CARD_OPACITY_MAX` (0,40). `card_qss()` usa ese
  alfa para el velo blanco de las tarjetas en tema oscuro;
  `lib/settings_cards.py` añade `settings_card_fill()`, que pinta las tarjetas
  y filas con el mismo velo (más un 6 % al pasar el ratón) y conserva la
  superficie opaca del sistema de diseño en tema claro. `packagemaker.py`
  incluye `card_opacity` en `settings_appearance_state()` y en las claves de
  tema de `settings_reapply_plan()`, de modo que el guardado repinta al
  instante. El valor por defecto (8 %) mantiene el aspecto translúcido actual.
- **Archivos.** `lib/design_tokens.py`, `lib/settings_cards.py`,
  `packagemaker.py`, `tests/test_card_opacity_preference.py`, `bugs.md`,
  `CONFIRM.MD`, `CHANGELOG.md`, `docs/bugs_resueltos.md` y
  `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Pruebas nuevas: `TestCardOpacityToken` (valor por defecto,
  lectura de la preferencia, límites, dato corrupto y QSS oscuro/claro),
  `TestCardOpacitySettings` (el estado incluye la clave y un cambio aislado de
  opacidad pide tema, no personalización), `TestSettingsCardFill` (alfa de la
  tarjeta, refuerzo del hover y superficie clara opaca) y
  `TestCardOpacityRepaint` (un `card_qss` registrado se recalcula con
  `restyle_themed_widgets()`). Once de las doce fallan con el código anterior;
  las doce pasan con el arreglo. Suite completa: 1856 pasan, 1 omitida, 64
  subtests; `pyflakes` y `py_compile` limpios.
- **Reportado por.** Auditoría interna de mantenimiento (ciclo 143), al
  comprobar que las preferencias de Apariencia llegan a los controles que las
  consumen.


## 2026-12-03 — El grosor del indicador del sidebar aplica la preferencia (ciclo 142)

Corrección de un bug normal de interfaz detectado en auditoría interna. No
cambia el motor, el formato del paquete ni el método de compilación.

- **R-8d4f1c62 — «Grosor borde activo (sidebar)» no hacía nada.**
  `lib/SidebarItem.py` pintaba el indicador de selección con
  `SIDEBAR_INDICATOR_WIDTH` (3 px) fijos. El control de Configuración →
  Apariencia se guarda como `sidebar_accent_width` (0–8 px) y
  `apply_theme()` sólo lo pasaba a `sidebar_button_stylesheet()` para botones
  **sin** `set_dark`, una rama que ya no se ejecuta: todos los ítems del
  sidebar son `SidebarItem`. Además, `settings_appearance_state()` convertía
  `0` en `3` con `or 3`, así que mover el control de 3 a 0 tampoco disparaba
  un repintado. El usuario podía elegir 0–8 px sin que el sidebar cambiara.
- **Solución.** `SidebarItem` gana `set_indicator_width()` y pinta el
  indicador con ese ancho (`_indicator_rect()`); `0` lo oculta sin apagar el
  progreso animado. `apply_theme()` propaga el valor a cada ítem y
  `settings_appearance_state()` conserva el 0 (`max(0, …)` en vez de `or 3`).
  El valor por defecto sigue siendo el token `SIDEBAR_INDICATOR_WIDTH`.
- **Archivos.** `lib/SidebarItem.py`, `packagemaker.py`,
  `tests/test_hover_and_tokens.py`,
  `tests/test_settings_appearance_controls.py`, `bugs.md`, `CONFIRM.MD`,
  `CHANGELOG.md`, `docs/bugs_resueltos.md` y
  `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Pruebas nuevas: `SidebarIndicatorWidthTests` (5 casos:
  ancho por defecto del token, cambio de ancho, 0 oculta, valores negativos o
  no numéricos seguros y pintado en los dos extremos) y dos casos de
  integración con la ventana real que fijan que `apply_theme()` propaga 7 px y
  que el 0 sobrevive a `settings_appearance_state()`. Las 7 fallan con el
  código anterior (`assert 3 == 0` y `AttributeError` por el método ausente) y
  pasan con el arreglo. Suite completa: 1844 pasan, 1 omitida, 64 subtests;
  `pyflakes` y `py_compile` limpios.
- **Reportado por.** Auditoría interna de mantenimiento (ciclo 142), al
  revisar que las preferencias de Apariencia lleguen a los controles que las
  consumen.


## 2026-12-03 — La barra fina de actividad sigue el acento al cambiarlo (ciclo 141)

Corrección de un bug normal de interfaz detectado en auditoría interna. No
cambia el motor, el formato del paquete ni el método de compilación.

- **R-5c8a2f14 — el marquee conservaba el acento anterior.** `apply_theme` de
  `lib/page_action_bar.py` repintaba la píldora, el título, el subtítulo y los
  botones, pero no llamaba a `ActivityBar.set_accent()`. Al elegir otro acento
  en Configuración → Apariencia, los botones cambiaban y la barra fina
  (siempre visible, con su tinte) seguía con el color viejo hasta reiniciar.
- **Solución.** `_apply_bar_theme()` propaga el acento a `bar.activity_bar` con
  `set_accent()`, con la misma guarda que el resto de la barra.
- **Archivos.** `lib/page_action_bar.py`,
  `tests/test_activity_bar_and_subtitle.py`, `bugs.md`, `CONFIRM.MD`,
  `CHANGELOG.md`, `docs/bugs_resueltos.md` y
  `docs/archive/ciclos_mantenimiento.md`.
- **Verificación.** Prueba nueva `test_theme_refresh_updates_the_marquee_accent`
  (falla con el código anterior: conserva `#ff6b00` en vez de `#ff5500`).
  `tests/test_activity_bar_and_subtitle.py`: 11 pasan. Suite completa: 1837
  pasan, 1 omitida; `pyflakes` y `py_compile` limpios.
- **Reportado por.** Auditoría interna de mantenimiento (ciclo 141), al revisar
  la propagación del acento en las barras de acción.


## 2026-12-03 — El desglose de «ventana» separa titlebar y sidebar, y los iconos se renderizan una vez (ciclo 140)

Mejora normal de rendimiento y diagnóstico del issue #51, sin cambios de
motor, formato ni compilación. No se toca la coreografía del splash (Q-032).

- **R-6d1e4a83 — «armazón» no decía qué parte del marco pesaba (issue #51).**
  El reporte del equipo de dos núcleos dejó «ventana» en 10,98 s con
  «armazón» 4,65 s, pero ese tramo abarcaba la ventana, la titlebar, los
  puentes del gestor, el modo inmersivo, el sidebar completo y la primera
  pasada del tema. Sin desglose, el siguiente `StartupLag` no podía señalar
  dónde optimizar.
- **Solución (diagnóstico).** `packagemaker.py` cierra ahora dos tramos
  nuevos: `ventana_titlebar` (ventana, titlebar, puentes e inmersivo) y
  `ventana_sidebar` (sidebar, iconos y tirador de redimensionado).
  `ventana_armazon` queda midiendo el stack y la primera pasada del tema. La
  suma de los tramos no cambia; sólo se reparte. Las etiquetas
  `startup.phase.ventana_titlebar` y `startup.phase.ventana_sidebar` se
  añadieron a los 14 catálogos (es/en en el catálogo base, los otros 12 en
  `REPORT_CURATED`), como exige R-7f4a2c63.
- **Rendimiento (iconos).** `lib/app_icons.get_sidebar_icon()` construía un
  `QSvgRenderer` y pintaba el `QPixmap` en cada petición; el sidebar y las
  barras de acciones piden los mismos iconos y cada cambio de tema los vuelve
  a pedir todos. Ahora el `QPixmap` se guarda en `QPixmapCache` por icono,
  tamaño y tema, y la caché se vacía si cambia la `QApplication` (un
  `weakref` evita retener viva la anterior). En el arranque simulado el tramo
  de construcción de la ventana baja de 0,111 s a 0,105 s; en Windows, donde
  pintar SVG es más caro, el ahorro es mayor.
- **Archivos.** `packagemaker.py`, `lib/app_icons.py`,
  `tools/translations_issue.py`, `lang/*.json` (14), `bugs.md`, `CONFIRM.MD`,
  `tests/test_startup_phase_labels.py` y `tests/test_startup_hot_paths.py`.
- **Verificación.** Prueba nueva
  `test_sidebar_icons_render_once_per_key_size_and_theme` (mismo icono una
  sola vez; tamaño, tema y clave tienen entradas propias) y
  `test_window_measures_its_inner_phases_in_order` actualizada al orden
  titlebar → sidebar → armazón. La prueba de etiquetas recorre los 14
  catálogos con los tramos realmente emitidos. Suite completa: 1836 pasan, 1
  omitida, 64 subtests; `pyflakes` y `py_compile` limpios.
- **Reportado por.** JesusQuijada34 (issue #51, reporte automático
  `StartupLag`). R-6d1e4a83 sigue pendiente del próximo `StartupLag` de ese
  equipo, que dirá qué tramo del marco queda.


## 2026-12-03 — La fase «fuente» del arranque vuelve a enumerar las familias una sola vez (ciclo 139)

Corrección de la regresión que disparó el «fuente» 13,79 s del issue #51. No
cambia el motor, el formato del paquete ni el método de compilación.

- **R-4b7c9e12 — «fuente» 13,79 s: la comprobación de familias con
  `QFontInfo` era más cara que la enumeración cacheada (issue #51).** El ciclo
  136 sustituyó `QFontDatabase.families()` por un sondeo `QFontInfo` por
  familia para evitar enumerar todas las instaladas. En Windows, `QFontInfo`
  resuelve la fuente completa en cada consulta: el mismo equipo de dos núcleos
  que medía «fuente» 0,63 s en el issue #37 pasó a 13,79 s en el #51. El
  arranque resuelve la tipografía dos veces (`main()` y la ventana) y probaba
  11 familias cada vez, con duplicados (`Roboto` e `Inter` se repetían).
- **Solución.** `family_available()` vuelve a resolver contra
  `installed_system_families()`, que enumera **una sola vez por proceso**, y
  guarda el resultado por familia en `_family_availability`. El memo se
  invalida al registrar una fuente (`register_font_file`), de modo que una
  familia recién registrada se ve al instante. El arranque simulado hace 32
  consultas pero **una única enumeración** (antes: 0 enumeraciones y 32
  sondeos `QFontInfo`). Se retiró el import de `QFontInfo` de
  `lib/font_manager.py`.
- **Archivos.** `lib/font_manager.py` y `tests/test_font_startup_caching.py`.
- **Verificación.** Pruebas actualizadas y nuevas: el arranque enumera como
  máximo una vez (`test_startup_enumerates_font_families_at_most_once`), el
  memo consulta cada familia única una sola vez
  (`test_family_available_is_memoized_per_family`), tres resoluciones seguidas
  enumeran una vez (`test_repeated_resolution_enumerates_once`) y registrar una
  fuente invalida el memo (`test_registering_a_font_invalidates_the_family_memo`).
  Suite completa: 1835 pasan, 1 omitida, 64 subtests; `pyflakes` y
  `py_compile` limpios.
- **Reportado por.** JesusQuijada34 (issue #51, reporte automático
  `StartupLag`). El caso sigue bajo R-6d1e4a83 hasta el próximo `StartupLag` de
  ese equipo, que confirmará el tramo restante.


## 2026-12-03 — AIDE tolera las dos firmas del SDK de Copilot, Configuración aplica avisos y fuentes al instante, y el reporte de arranque deja de culpar a las notificaciones de la espera del splash (ciclo 138)

Cierre de los issues #48, #49, #50 y #52; el #51 queda abierto bajo
R-6d1e4a83. No cambia el motor, el formato del paquete ni el método de
compilación.

- **R-6b8d4a21 — AIDE no respondía con `CopilotClient.__init__() missing 1
  required keyword-only argument: 'mode'` (issue #48).** El backend llamaba
  `CopilotClient()` sin argumentos, pero algunas versiones del SDK declaran
  `mode` como obligatorio y otras no lo aceptan. `_new_copilot_client()` intenta
  primero la firma sin argumentos y sólo reintenta con `mode="copilot-cli"` si
  el `TypeError` menciona `mode`; cualquier otro error se propaga.
- **R-4a7c2e91 — Configuración → Notificaciones y avisos (issue #49).**
  - El selector PushBox/iOS se movió de Apariencia a la tarjeta
    «Notificaciones y avisos», junto al interruptor de notificaciones.
  - `_notify_user()` respeta el estilo: `pushbox` publica la notificación
    flotante e `ios` devuelve `False` para que el aviso use el diálogo modal.
    El aviso forzado de commit nuevo (`force=True`) conserva su comportamiento.
  - El texto de vigilancia de parches ya no sugiere que sólo consulta cada 6 h:
    indica la comprobación al arrancar y cada 2 min en modo en vivo.
  - La fuente elegida se aplica al instante. `design_tokens.set_ui_font_family()`
    reconstruye la pila tipográfica, `fluent_theme.set_ui_font_family()`
    sincroniza su copia y reescribe los estilos en línea, la hoja global se
    reaplica (la clave de caché incluye `FONT_STACK`) y
    `restyle_themed_widgets()` repinta los QSS locales. Las etiquetas de fuentes
    de Configuración usan la pila dinámica en vez de `Segoe UI` fijo.
- **R-2f8d6c14 — «notificaciones» 25,1 s y 4,2 s era la espera del splash
  (issues #50 y #52).** `finish_splash()` marcaba `notificaciones` después de
  la espera mínima, así que el cronómetro le cobraba todo el pacing. El nuevo
  `StartupTimeline.reset()` descarta ese tramo antes de medir el servicio y
  `total()` lo excluye. El issue #51 («fuente» 13,8 s) sigue bajo R-6d1e4a83:
  este cambio no reduce el coste real de la fuente, pero impide que la espera
  deliberada se confunda con él.
- **Archivos.** `lib/aide_backend.py`, `lib/design_tokens.py`,
  `lib/fluent_theme.py`, `lib/settings_panel.py`, `lib/startup_timing.py`,
  `packagemaker.py`, `tools/translations_updates.py`,
  `tools/translations_pushbox.py`, los 14 `lang/*.json`, `tests/test_aide_backend.py`,
  `tests/test_startup_timing.py`, `tests/test_settings_fonts_and_notifications.py`,
  `tests/test_pushbox_notifications.py` y `tests/test_design_system_phase3.py`.
- **Verificación.** Suite completa: 1832 pasan, 2 omitidas, 64 subtests;
  `pyflakes` y `py_compile` limpios. Pruebas nuevas: cliente de Copilot con y
  sin `mode`; `reset()` descarta el pacing y el reporte no lo cobra a la fase
  siguiente; estilo iOS modal, aviso forzado y pila tipográfica dinámica;
  cambio de fuente reaplica la hoja global; las etiquetas de fuente ya no fijan
  `Segoe UI`.
- **Reportado por.** JesusQuijada34 (issues #48, #49, #50, #51 y #52, reportes
  desde la aplicación).


## 2026-12-02 — El editor de código traduce su diálogo de Python, los selectores de archivo y la lista de intérpretes (ciclo 137)

Cierre del tramo del editor que quedaba de Q-020 (issue #14). No cambia el
motor, el formato del paquete ni el método de compilación.

- **Qué quedaba sin traducir.** `pmCodeEditor.PythonSetupDialog` escribía en
  inglés fijo el título, la explicación del entorno, el aviso de Windows, las
  opciones de instalación, los radios de versión y los botones «Use System
  Python»/«Continue»; el estado de descarga y el de error estaban en español
  fijo. `EditorWindow` seguía con los rótulos de los diálogos de carpeta y
  archivo («Seleccionar carpeta de proyecto», «Abrir archivo», «Todos los
  archivos (*.*)»), la etiqueta de tipo de archivo «Texto», la lista de
  intérpretes («Python del sistema», «Python3 del sistema», «Python del editor
  (…)», «Python seleccionado», «Python {version} (Portable)»), el botón «Usar
  seleccionado» y la posición del cursor («Ln {line}, Col {col}»).
- **Solución.** Todos piden su texto a `tr()` con 21 claves `editor.*` nuevas
  (`editor.python_setup_*`, `editor.interpreter_*`, `editor.cursor_position`,
  `editor.select_project_folder`, `editor.open_file_title`,
  `editor.use_selected`). Se reutilizan `editor.all_files_filter` y
  `editor.file_type_text`, que ya existían. Las traducciones viven en
  `tools/translations_editor.py` y el generador las escribe en los 14
  catálogos.
- **Archivos.** `pmCodeEditor.py`, `tools/translations_editor.py`, los 14
  `lang/*.json` y `tests/test_editor_dialogs_i18n.py`.
- **Verificación.** Tres pruebas nuevas: el diálogo de Python portable muestra
  título, rótulos, radios y botones en inglés; la lista de intérpretes y la
  posición del cursor siguen el idioma; y una guarda comprueba que no vuelven
  los literales fijos. Suite completa: 1822 pasan, 1 omitida, 64 subtests;
  `pyflakes` y `py_compile` limpios.
- **Reportado por.** JesusQuijada34 (issue #14, «traducciones incompletas»;
  Q-020) y auditoría interna de mantenimiento.



## 2026-12-02 — El arranque resuelve la tipografía sin recorrer todas las familias y registrar dos veces una fuente ya no pierde su familia (ciclo 136)

Mejora de rendimiento del arranque (issue #37) y corrección de un fallo
interno del registro de fuentes. No cambia el motor, el formato del paquete ni
el método de compilación.

- **R-6d1e4a83 — la fase «fuente» enumeraba todas las familias instaladas.**
  `app_font()` resolvía la familia preferida con `QFontDatabase.families()`,
  que en Windows recorre todas las fuentes del sistema y dominaba la fase
  «fuente» del reporte `StartupLag` (0,63 s en el equipo del issue #37). Ahora
  `lib/font_manager.family_available()` pregunta por una familia concreta con
  `QFontInfo.exactMatch()`, mucho más barato, y `resolve_family()`,
  `_preferred_family()` y `preferred_mono_font()` la usan. La selección no
  cambia: primero las fuentes registradas desde `data/fonts`, después la misma
  lista de respaldo del sistema. La enumeración completa sigue disponible para
  las comprobaciones que la necesiten (`installed_system_families()`), pero el
  arranque ya no la pide.
- **R-4c8a9e21 — registrar dos veces el mismo archivo devolvía `None`.**
  `register_font_file()` cortaba en la segunda llamada con
  `_loaded.get(Path(path).stem)`, pero `_loaded` está indexado por la clave del
  registro (`roboto`, `inter`…), no por el nombre del archivo
  (`Roboto[wdth,wght].ttf`). La familia se perdía y el llamador caía al
  respaldo. Ahora cada ruta registrada guarda la familia que devolvió Qt y se
  reutiliza sin volver a llamar a `addApplicationFont()`.
- **Archivos.** `lib/font_manager.py`, `lib/fluent_theme.py`,
  `packagemaker.py` y `tests/test_font_startup_caching.py`.
- **Verificación.** Cuatro pruebas nuevas: el arranque no llama a
  `QFontDatabase.families()`, `family_available()` acierta con una familia real
  y falla con una inexistente, resolver la preferencia no necesita la lista
  completa y registrar dos veces la misma fuente devuelve su familia con una
  sola llamada a `addApplicationFont()`. La segunda y la cuarta fallaban antes
  del cambio. Suite completa (1819 pasan, 1 omitida, 64 subtests) y
  `pyflakes`/`py_compile` limpios. `--list-fonts` sigue informando del estado
  de las cinco fuentes.
- **Reportado por.** JesusQuijada34 (issue #37, fase «fuente» del `StartupLag`)
  y auditoría interna de mantenimiento (R-4c8a9e21).


## 2026-12-02 — La identidad parcial de la cabecera perdía el autor y el CLI avisa cuando el motor descarta el backend (ciclo 135)

Auditoría interna; ningún reporte externo nuevo. No cambia el motor, el formato
del paquete ni el método de compilación: la cabecera `.iflapp` sigue teniendo los
mismos campos y sólo se rellenan los que faltaban con datos que ya viajaban en
claro en el `details.xml`.

- **R-9d3e5a17 — `--inspect` mostraba «Autor :» vacío en el paquete del
  repositorio.** `scripts/ci_build.py` empaqueta con una identidad parcial (sin
  `author`), pero la cabecera lleva el `details.xml` con
  `<author>JesusQuijada34</author>`. `IflappHeader.identity()` y `pack_iflapp()`
  se rendían en cuanto encontraban un campo plano, así que los campos ausentes
  no se completaban desde `details.xml` y el lector devolvía el autor vacío.
  Ahora los campos planos siguen teniendo prioridad y los que falten se
  completan desde el `details.xml` en claro, tanto al empaquetar como al leer.
- **R-2a7c9f31 — `--compiler` se descartaba en silencio junto a `--engine`.**
  `_resolve_compiler_name()` devuelve el backend del motor, de modo que
  `--engine blindcube --compiler zipapp` compilaba con Nuitka sin decir nada
  (es el orden que documentan las skills). El comportamiento se conserva —es
  una decisión de motor—, pero ahora el CLI avisa con `cli.warn_engine_backend`
  de qué backend se usará y qué `--compiler` se ignora. La skill `compiler`
  deja de proponer la combinación y explica la precedencia.
- **Archivos.** `lib/blindcubeEngine/iflapp_format.py`, `lib/cliHandler.py`,
  `tools/translations_cli.py`, los 14 `lang/*.json` y
  `.agents/skills/compiler/SKILL.md`.
- **Verificación.** Cuatro pruebas nuevas en
  `tests/test_iflapp_identity_merge.py`: identidad parcial completada con el
  autor, la identidad explícita manda sobre `details.xml`, el resumen muestra el
  autor y una cabecera sin campos planos sigue leyendo `details.xml`. Las tres
  primeras fallaban antes del cambio. Dos más en
  `tests/test_cli_compile_backend_options.py`: el aviso aparece cuando el motor
  descarta el backend y no aparece cuando coinciden o falta uno. Suite completa
  (1816 pasan, 1 omitida, 64 subtests) y `pyflakes`/`py_compile` limpios.
  Comprobación real: `python scripts/ci_build.py` y
  `--inspect dist/Influent.packagemaker.v3.2.7-26.05-20.13-AlphaCube.iflapp`
  muestran `Autor : JesusQuijada34`; un proyecto creado y compilado con
  `--compiler zipapp` se empaqueta, se inspecciona y `verify_iflapp()` devuelve
  `valid`.
- **Reportado por.** auditoría interna de mantenimiento (ciclo 135).

## 2026-12-02 — La GPU de Reportes ya no depende del tiempo de PowerShell (residual del issue #47, R-5e8c2d47)

Corrección de la sonda que quedó pendiente al atender el issue #47. No cambia el
motor, el formato del paquete ni el método de compilación.

- **Qué pasaba.** En equipos Windows lentos, «Controlador gráfico» seguía
  saliendo como «desconocida» aunque «Equipo» y «Procesador» ya se leían bien.
- **Causa raíz.** `_gpu_model()` sólo consultaba `Get-CimInstance
  Win32_VideoController` con 4 s de espera. En un equipo de 2 núcleos la primera
  llamada puede no terminar; `_run_text` devolvía vacío y `_hardware()` lo
  memorizaba para toda la sesión, porque `gpu` no es una sonda reintentable.
  Es la misma cadena causal que documentó el issue #47 para equipo y CPU.
- **Solución.** La GPU se lee primero del registro
  (`HKLM\SYSTEM\CurrentControlSet\Control\Class\{4d36e968-…}\<nnnn>\DriverDesc`),
  que responde al instante, admite varios adaptadores y elimina duplicados; sólo
  si el registro no devuelve nada se usa PowerShell, ahora con 8 s.
- **Archivos.** `lib/report_telemetry.py` y
  `tests/test_report_hardware_and_kinds.py`.
- **Verificación.** Dos pruebas nuevas: el registro evita PowerShell y el
  respaldo usa 8 s. Las dos fallaban antes del cambio porque las funciones no
  existían. Suite completa (1810 pasan, 1 omitida, 64 subtests) y `pyflakes`
  limpios.
- **Reportado por.** JesusQuijada34 (issue #47; residual detectado en la
  auditoría del ciclo 134).

## 2026-12-02 — Reportes, AIDE y Acerca de en tema claro (issue #47)

Corrección de cuatro fallos reportados desde la aplicación. No cambia el
motor, el formato del paquete ni el método de compilación.

- **Qué pasaba.** La tabla de especificaciones de Reportes mostraba «Equipo» y
  «Procesador» como «desconocida»; el desplegable de AIDE tenía las opciones
  con fondo oscuro en tema claro; los iconos del Acerca de no se veían en tema
  claro; y el Acerca de decía «FLARM» aunque el motor actual es BlindCube.
- **Causa raíz.** (1) Las sondas de hardware de Windows usaban
  `Get-CimInstance` con 4 s de espera; en equipos lentos la primera llamada no
  terminaba y `_hardware_cache` guardaba el vacío para toda la sesión. (2) El
  `QComboBox` del panel de AIDE no recibía el QSS del sistema. (3) Los botones
  de GitHub y Telegram se creaban con `get_icon(..., dark=None)`, que conserva
  el blanco del SVG. (4) La descripción del Acerca de seguía nombrando el motor
  antiguo.
- **Solución.** Las sondas leen primero el registro de Windows (fabricante,
  modelo y nombre de la CPU), que responde al instante, y sólo si falla usan
  PowerShell con 8 s; las sondas que devuelven vacío ya no se memorizan y se
  reintentan en el siguiente refresco. El desplegable de AIDE aplica
  `combo_qss`, igual que Reportes. Los iconos sociales usan el gris del tema y
  se repintan al cambiar de tema. La descripción nombra BlindCube en los 14
  catálogos y en `tools/translations_curated.py`.
- **Archivos.** `lib/report_telemetry.py`, `lib/aide_page.py`,
  `packagemaker.py`, los 14 `lang/*.json`, `tools/translations_curated.py`,
  `tests/test_report_hardware_and_kinds.py`,
  `tests/test_aide_settings_card.py` y `tests/test_about_page_theme.py`.
- **Verificación.** Seis pruebas nuevas: registro primero, respaldo de
  PowerShell, reintento de una sonda vacía, desplegable claro de AIDE, iconos
  sociales grises y BlindCube en todos los catálogos. Suite completa (1808
  pasan, 1 omitida, 64 subtests) y `pyflakes` limpios.
- **Reportado por.** JesusQuijada34 (issue #47, reporte desde la aplicación).

## 2026-12-02 — Modo en vivo para el updater, la creación y la compilación (issue #43)

Mejora de interfaz y del updater. No cambia el motor, el formato del paquete ni
el método de compilación; `create_project_from_templates` sólo gana un callback
opcional compatible con las llamadas existentes.

- **Qué pedía.** Que el updater avisara de los commits de GitHub en tiempo real,
  una opción de «modo en vivo» al crear o compilar para saber qué está pasando,
  que la compilación usara la barra de la action bar y que la creación dejara el
  diálogo iOS y mostrara el avance real archivo por archivo.
- **Causa.** La vigilancia de parches consultaba cada 6 h y la barra de la
  action bar sólo tenía modo marquee; la compilación mantenía una
  `LeviathanProgressBar` aparte y la creación abría un `show_progress` de
  PushBox que no reflejaba el avance de las plantillas.
- **Solución.** `live_mode` (activado por defecto en Ajustes → Notificaciones)
  hace que `patch_watch` consulte GitHub cada dos minutos —con un temporizador
  de 30 s— y que la creación y la compilación publiquen el paso actual bajo el
  título. La compilación ya no crea su propia barra: usa el marquee de la action
  bar. La creación usa el mismo control en modo determinado: cada archivo
  escrito por `create_project_from_templates` avanza la barra y, en modo en
  vivo, muestra `Generando… n/total`. `ActivityBar` gana `set_progress()` para
  pintar el relleno determinado y volver al marquee con `start()`.
- **Archivos.** `lib/patch_watch.py`, `lib/activity_bar.py`,
  `lib/page_action_bar.py`, `lib/makeselfEngine/templates.py`,
  `lib/settings_panel.py`, `packagemaker.py`, los 14 catálogos `lang/*.json`,
  `tools/translations_curated.py` y `tests/test_live_mode.py` (más
  `tests/test_build_control_lock.py` actualizado).
- **Verificación.** Casos nuevos para el intervalo en segundos, el callback por
  archivo, el relleno determinado y las claves de idioma; suite completa y
  `pyflakes`/`py_compile` limpios.
- **Corrección posterior.** El tramo «notificaciones» no tenía etiqueta en
  `lang/es.json` ni `lang/en.json`, así que `test_startup_phase_labels` fallaba
  al integrar la rama. Se añadió a los catálogos base y se regeneraron los 14
  con `tools.generate_lang_files` (commit `fa2f379`).
- **Reportado por.** JesusQuijada34 (issue #43, reporte desde la aplicación).

## 2026-12-02 — El aviso de actualización ya no depende de las notificaciones genéricas (issue #46, R-4e7a1c93)

Corrección de un bug reportado desde la aplicación. No cambia el motor, el
formato del paquete ni el método de compilación.

- **Qué pasaba.** El updater integrado consultaba el repositorio, pero el
  usuario no veía el aviso de un commit nuevo: con el ajuste genérico
  «Notificaciones» apagado (valor por defecto), `_notify_user()` no hacía nada y
  el único rastro era un mensaje de 12 s en la barra de estado. Además, la
  comprobación de arranque respetaba el intervalo de 6 h, así que abrir la
  ventana no siempre refrescaba el estado.
- **Causa raíz.** (1) `_on_patch_checked()` llamaba a `_notify_user()` sin
  distinguir el aviso de actualización del resto; ese método abortaba si
  `notifications_enabled` era falso, que es el valor por defecto. (2)
  `_start_patch_watch()` aplicaba `should_check()` también en el arranque, de
  modo que una comprobación reciente impedía ver commits nuevos al abrir la
  app.
- **Solución.** `_notify_user()` acepta `force`; los avisos de actualización
  (parche disponible, error al actualizar y resultado de la autoactualización)
  lo usan para depender de «Avisar de parches y commits nuevos»
  (`patch_check_enabled`, activado por defecto) en vez del interruptor
  genérico. El arranque llama a `_start_patch_watch(force=True)`, que se salta
  sólo el intervalo (6 h o los 2 min del modo en vivo) y sigue respetando
  `patch_check_enabled`; el temporizador mantiene su intervalo. Como el modo en
  vivo reconsulta cada dos minutos, `_on_patch_checked()` publica el aviso una
  sola vez por commit remoto, no en cada pasada. Los avisos de release siguen
  pendientes de la vía «portal web» de Q-041; la última release publicada es la
  misma que la versión del usuario, así que ahora no hay ninguna nueva que
  anunciar.
- **Archivos.** `packagemaker.py`, `tests/test_patch_watch_ui.py`.
- **Verificación.** Tres pruebas nuevas: el aviso de parche llega al gestor de
  notificaciones con `notifications_enabled=False`, el arranque comprueba
  aunque el intervalo no haya vencido pero no lo hace con el ajuste apagado, y
  dos comprobaciones del mismo commit avisan una sola vez. Suite completa
  (1802 pasan, 1 omitida, 64 subtests) y `pyflakes` limpios.
- **Reportado por.** JesusQuijada34 (issue #46, reporte desde la aplicación).

## 2026-12-02 — Las notificaciones arrancan como primer servicio tras el splash y la tarjeta es más suave (issue #44)

Mejora de interfaz. No cambia el motor, el formato del paquete ni el método de
compilación.

- **Qué pedía.** Que el servicio de notificaciones fuera lo primero que se
  ejecutara después del splash, y que su interfaz fuera más pulida y suave.
- **Causa.** `NotificationManager` se construía de forma perezosa en el primer
  aviso, así que ese primer aviso pagaba la importación y la creación del
  manager justo cuando debía aparecer. La tarjeta usaba un radio de 3 px y una
  sombra de 20 px, más dura que el resto del sistema.
- **Solución.** `PackageTodoGUI.start_notification_service()` calienta el
  manager y `main()` lo llama inmediatamente después de `splash.finish()`,
  antes de cualquier otro servicio; el tramo se marca como «notificaciones» en
  la línea de tiempo del arranque. La tarjeta usa `border-radius: 12px` y una
  sombra más amplia y difusa (24 px, 48 de alfa; 30 px al pasar el ratón), con
  la geometría de la ventana recalculada a partir de las constantes para que la
  sombra siga cabiendo.
- **Archivos.** `lib/notificationSystem.py`, `packagemaker.py` y
  `tests/test_notification_window_geometry.py`.
- **Verificación.** Dos casos nuevos: la tarjeta declara el radio de 12 px y el
  manager queda creado al llamar a `start_notification_service()`. Suite
  completa y `pyflakes`/`py_compile` limpios.
- **Reportado por.** JesusQuijada34 (issue #44, reporte desde la aplicación).

## 2026-12-02 — Más categorías de reporte y datos de hardware para distinguir equipos (issue #42)

Mejora de la página de Reportes. No cambia el motor, el formato del paquete ni
el método de compilación.

- **Qué pedía.** Añadir más tipos de reporte y de bug, y adjuntar datos del
  equipo —incluido el controlador gráfico— para que dos reportes de máquinas
  distintas no parezcan el mismo.
- **Solución.** El desplegable de categorías pasa de tres a seis entradas:
  error (`bug`), cierre (`crash`), sugerencia (`suggestion`), interfaz (`ui`),
  rendimiento (`performance`) e instalación (`installation`). Cada categoría es
  también la etiqueta del issue; se crearon las etiquetas `ui`, `performance` e
  `installation` en el repositorio. `collect_environment()` añade `machine`
  (fabricante y modelo), `cpu`, `gpu` (nombre y versión del controlador), `ram_gb`,
  `screen` y `machine_id`. Las sondas de hardware se memoizan y cada una tiene
  respaldo: DMI/`/proc` en Linux, PowerShell/CIM en Windows y `sysctl`/
  `system_profiler` en macOS. `machine_id` es un hash SHA-256 truncado a 12
  caracteres de hostname + machine-id + MAC: permite correlacionar reportes sin
  publicar el hostname ni el identificador real del sistema.
- **Privacidad.** No se envía el nombre de usuario del SO, ni rutas, ni el
  hostname en claro, ni variables de entorno. El `machine_id` es anónimo.
- **Archivos.** `lib/report_page.py`, `lib/report_telemetry.py`,
  `tools/translations_curated.py`, `lang/*.json`,
  `tests/test_report_hardware_and_kinds.py` y `tests/test_report_page_ui.py`.
- **Verificación.** Cinco casos nuevos: el entorno incluye las claves de
  hardware y el `machine_id` tiene formato hexadecimal de 12; las sondas se
  memoizan; las seis categorías existen; y los 14 catálogos traducen tanto las
  categorías nuevas como las etiquetas de hardware. Suite completa y
  `pyflakes`/`py_compile` limpios.
- **Reportado por.** JesusQuijada34 (issue #42, reporte desde la aplicación).

## 2026-12-02 — El hover del botón de retroceso respeta el tema y los combos usan chevron propio (issue #41, R-8b2f4d16 y R-3e9a7c52)

Corrección de dos bugs de interfaz reportados desde la aplicación. No cambia el
motor, el formato del paquete ni el método de compilación.

- **Qué pasaba.** (1) En tema claro, al pasar el ratón por el botón «‹
  Configuración» de una tarjeta de Configuración, la cápsula se teñía de gris
  casi negro y parecía que la página se apagaba. (2) Los desplegables mostraban
  la flecha nativa de Win32 en lugar del chevron del sistema de diseño; el
  ejemplo reportado era Reportes → Nuevo Reporte → «Error de la aplicación».
- **Causa raíz.** (1) `HOVER_COLORS['secondary']` es el token oscuro
  `SURFACE_HOVER` (`#3A3A3C`) y `make_action_button()` lo usaba también en tema
  claro, así que la animación iba de blanco a gris oscuro. (2) El
  `QComboBox::down-arrow` de `source/qss/qcombobox.qss` intentaba dibujar un
  triángulo con bordes CSS transparentes, truco que Qt no rasteriza: al fijar
  `image: none`, el estilo caía en la flecha nativa del sistema. Además, el
  combo de Reportes aplicaba `input_qss` en vez de `combo_qss`.
- **Solución.** `lib/page_action_bar.py` calcula el resalte con
  `hover_color(kind, dark)` (`LIGHT_SURFACE_HOVER` en claro, `SURFACE_HOVER` en
  oscuro) y actualiza el destino de la animación al cambiar de tema. El botón de
  retroceso se registra en `_pm_action_buttons` para que el cambio de tema
  también lo repinte. `source/qss/qcombobox.qss` usa ahora
  `image: url("__ARROW_ICON__")`; `combo_arrow_icon()` elige entre
  `assets/icons/chevron-down-light.svg` y `chevron-down-dark.svg`, y la regla se
  añade a la hoja global, a `applyget`, a `conf_field_stylesheet` y a
  `combo_qss`, de modo que todos los combos heredan el chevron. El combo de
  Reportes pasa a `combo_qss`.
- **Archivos.** `lib/page_action_bar.py`, `lib/design_tokens.py`,
  `lib/fluent_theme.py`, `lib/report_page.py`, `packagemaker.py`,
  `source/qss/qcombobox.qss`, `assets/icons/chevron-down-light.svg`,
  `assets/icons/chevron-down-dark.svg`, `tests/test_hover_and_tokens.py` y
  `tests/test_qss_loader.py`.
- **Verificación.** Dos pruebas nuevas: el resalte secundario en claro no usa
  `#3A3A3C` y cambia con el tema; el QSS del combo referencia el SVG de cada
  tema y no deja `image: none`. Suite completa (1785 pasan, 1 omitida, 64
  subtests) y `pyflakes`/`py_compile` limpios.
- **Reportado por.** JesusQuijada34 (issue #41, reporte desde la aplicación).

## 2026-12-02 — PushBox sustituye al diálogo iOS en las tareas largas (Q-012/F-005) y el diálogo cierra sin abortar Qt (R-6f2b9d41)

Mejora aprobada en Q-012. No cambia el motor, el formato del paquete ni el
método de compilación.

- **Qué pasaba.** Q-012 pedía que las tareas largas no bloquearan la ventana con
  el diálogo iOS. La barra marquee ya acompañaba al trabajo (ciclo 129), pero el
  aviso seguía siendo modal y no existía forma de elegir otro canal. Al probar la
  alternativa se descubrió que cerrar el diálogo iOS con `leviathan_ui`
  instalado abortaba el proceso.
- **Causa raíz.** (1) `_create_progress_dialog()` llamaba siempre a
  `show_ios_progress()`; no había preferencia ni notificación actualizable en
  vivo. (2) `IOSProgressDialog._teardown()` destruía el `WipeWindow` del
  desenfoque con `deleteLater()` sin retirar el filtro de eventos que `apply()`
  instala sobre el diálogo: el siguiente evento de pintura llamaba a un objeto
  C++ eliminado y Qt abortaba el proceso (R-6f2b9d41).
- **Solución.** `lib/pushbox.py` centraliza `current_style()` y `show_progress()`
  con un adaptador `PushBoxProgress` que expone la misma API que el diálogo
  (`set_title`, `set_message`, `set_indeterminate`, `set_progress`, `finish`).
  La preferencia `notification_style` (`ios` por defecto, `pushbox`) se guarda
  en `data/pm.data` y se elige en Configuración → Apariencia → «Avisos de
  progreso». `NotificationWidget` permite actualizar título, mensaje y pasar de
  marquee a progreso real. `_teardown()` retira el filtro, desvincula el
  constructor del desenfoque y lo destruye, así que el diálogo iOS deja de
  dejar un filtro huérfano.
- **Archivos.** `lib/pushbox.py` (nuevo), `lib/notificationSystem.py`,
  `lib/pm_data.py`, `lib/settings_panel.py`, `lib/ios_progress_dialog.py`,
  `packagemaker.py`, `tools/translations_pushbox.py`,
  `tools/generate_lang_files.py`, `lang/*.json`,
  `tests/test_pushbox_notifications.py`,
  `tests/test_ios_progress_dialog_teardown.py` y
  `tests/test_i18n_curated.py`.
- **Verificación.** 12 casos nuevos: la preferencia cae al diálogo iOS ante
  valores desconocidos, el despachador devuelve cada estilo, la notificación
  pasa de marquee a progreso real, la tarjeta de Apariencia refleja y guarda la
  elección, y el cierre del diálogo retira el filtro del desenfoque antes de
  destruirlo. Suite completa (1783 pasan, 1 omitida, 64 subtests) y
  `pyflakes`/`py_compile` limpios.
- **Aprobado por.** Q-012 (F-005) del propietario; cierra el alcance restante de
  Q-012, que pasa al Historial de `CONFIRM.MD`.

## 2026-12-02 — El marquee de la barra de acciones acompaña al trabajo real (Q-012, R-2d8e6f14)

Mejora de interfaz aprobada en Q-012. No cambia el motor, el formato del
paquete ni el método de compilación.

- **Qué pasaba.** La barra marquee de `lib/activity_bar.py` existía y cada
  página montaba la suya, pero sólo el guardado de ajustes y la página de perfil
  la encendían. Empaquetar y autoactualizarse por git —las dos operaciones más
  largas— dejaban la barra quieta.
- **Causa raíz.** `_set_page_busy()` sólo miraba la página visible en el
  instante de la llamada y nadie lo llamaba desde `_set_build_running()` ni
  desde la autoactualización; al cambiar de página se perdía el estado.
- **Solución.** El trabajo en curso es global (`_busy_sources`): cada tarea
  tiene su origen y el marquee sigue encendido mientras quede una.
  `switch_page()` vuelve a aplicarlo a la barra de la página nueva, y el
  empaquetado y la autoactualización lo encienden y lo apagan.
- **Archivos.** `packagemaker.py`, `tests/test_activity_bar_and_subtitle.py`
  y `tests/test_build_control_lock.py`.
- **Verificación.** Tres casos nuevos: el estado sigue a la página visible, el
  build enciende y apaga el marquee y dos tareas superpuestas no lo apagan
  antes de tiempo. Suite completa (1771 pasan, 1 omitida) y
  `pyflakes`/`py_compile` limpios.
- **Aprobado por.** Q-012 (F-005) del propietario; completa la parte de barra
  marquee que quedaba pendiente. Sigue pendiente PushBox.

## 2026-12-02 — Las fases nuevas del arranque se traducen y el tema no re-pule dos veces (issue #37, R-7f4a2c63 y R-3c8e1a57)

Corrección de una regresión de i18n y dos mejoras medibles del arranque. No
cambia el motor, el formato del paquete ni el método de compilación.

- **Qué pasaba.** (1) El tramo `ventana_pagina_inicial`, añadido en el ciclo
  127, no tenía entrada en `lang/*.json`: el reporte `StartupLag` mostraba la
  clave cruda en español y una traducción automática de la clave en el resto de
  idiomas (`startup.phase.home_page_window`), en vez de un nombre legible.
  (2) El desglose de «ventana» no separaba el armazón de la primera página ni
  la barra de estado, la personalización o el cierre, así que el siguiente
  reporte no podía señalar qué parte pesaba. (3) `apply_action_bar_theme()`
  reinstalaba la hoja de cada barra y de sus botones aunque fuera idéntica, y
  `apply_widget_style()` hacía lo mismo; Qt re-pule el árbol en cada
  `setStyleSheet` aunque no cambie un píxel.
- **Causa raíz.** (1) El ciclo 127 añadió la marca de medición sin añadir sus
  etiquetas a los catálogos ni a `tools/translations_issue.py`. (2) Sólo
  existían marcas para páginas, tema y landing. (3) Las dos funciones de estilo
  no comparaban la hoja vigente antes de instalarla, a diferencia de
  `set_qss()` y `restyle_themed_widgets()`.
- **Solución.** (1) Las cinco etiquetas nuevas (`ventana_armazon`,
  `ventana_pagina_inicial`, `ventana_estado`, `ventana_personalizacion` y
  `ventana_cierre`) viven en `lang/es.json`, `lang/en.json` y
  `tools/translations_issue.py` para los 12 idiomas restantes. (2)
  `PackageTodoGUI` mide ahora esos tramos por separado. (3)
  `apply_action_bar_theme()` y `apply_widget_style()` omiten una hoja idéntica;
  el título y el sidebar de la ventana usan `set_qss()` por la misma razón.
- **Archivos.** `packagemaker.py`, `lib/fluent_theme.py`,
  `lib/page_action_bar.py`, `tools/translations_issue.py`, `lang/*.json`,
  `tests/test_startup_phase_labels.py`, `tests/test_action_bar_theme.py` y
  `tests/test_settings_save_repolish.py`.
- **Verificación.** `tests/test_startup_phase_labels.py` exige etiqueta para
  cada fase que emite `packagemaker.py` en los 14 catálogos y comprueba que el
  reporte en inglés diga «window: first page». El caso de la barra cuenta los
  eventos `StyleChange`: la segunda pasada del tema ya no re-pule la barra ni
  el botón, y un cambio real sí. `apply_widget_style()` tiene su propio caso.
  Suite completa y `pyflakes`/`py_compile` limpios.
- **Reportado por.** JesusQuijada34 (issue #37, reporte automático
  `StartupLag`).

## 2026-12-02 — El perfil ya no destruye su hilo al cerrar y el tema no se re-pule dos veces (issues #36 y #37, R-6a2d8b41 y R-6d1e4a83)

Corrección de un aviso crítico de Qt y mejora de rendimiento del arranque. No
cambia el motor, el formato del paquete ni el método de compilación.

- **Qué pasaba.** (1) Al cerrar la ventana con la página de perfil cargando
  repositorios, Qt avisaba `QThread: Destroyed while thread '' is still
  running`; el hilo llegaba sin nombre. (2) El reporte automático #37
  (`StartupLag`) desglosa 3,03 s en «ventana», con 1,50 s en «ventana:
  páginas».
- **Causa raíz.** (1) `_RepositoryWorker` era hijo de `ProfilePage` y no tenía
  nombre: al destruirse la página con la descarga en curso, Qt destruía el
  `QThread` en marcha. (2) `restyle_themed_widgets()` reinstalaba la hoja
  calculada aunque fuera idéntica; el arranque aplica el tema antes y después
  de construir las páginas, así que la segunda pasada repulía todos los
  controles para dejarlos igual.
- **Solución.** (1) El trabajador ya no tiene padre y vive en un registro
  global (`_LIVE_WORKERS`) hasta que termina; se borra solo. Se nombran todos
  los hilos (`pm-repositories`, `pm-build`, `pm-dependency-checker`,
  `pm-python-download`) para que el próximo aviso identifique al culpable.
  (2) `restyle_themed_widgets()` compara la hoja antes de instalarla. Además,
  la construcción de la primera página se mide en su propio tramo
  (`ventana_pagina_inicial`) para que el próximo `StartupLag` diga si el tiempo
  se va ahí o en los huecos.
- **Archivos.** `lib/profile_page.py`, `lib/fluent_theme.py`,
  `lib/dependency_manager.py`, `lib/python_portable_manager.py`,
  `lib/blindcubeEngine/BuildThread.py`, `packagemaker.py`,
  `tests/test_profile_page.py` y `tests/test_startup_theme_before_pages.py`.
- **Verificación.** Nuevo caso
  `test_repository_worker_survives_the_page_and_does_not_warn`: reproduce el
  aviso con un trabajador lento, destruye la página y comprueba que el hilo
  termina sin `Destroyed while thread`; falla con el código anterior.
  `test_restyle_skips_widgets_whose_stylesheet_did_not_change` fija que una
  hoja idéntica no se reinstala y que un cambio real sí. Suite completa: 1763
  pasan, 1 omitida y 64 subtests; `pyflakes` y `py_compile` limpios.
- **Reportado por.** JesusQuijada34 (issue #36, aviso automático de Qt; issue
  #37, reporte automático `StartupLag`).

## 2026-12-02 — La app ya aplica los commits nuevos: autoactualización por git (issue #39, Q-041 vía git)

Corrección de un bug de actualización más la primera etapa aplicable de Q-041
(vía git). No cambia el formato del paquete, la API pública ni el método de
compilación.

- **Qué pasaba.** La aplicación avisaba de commits nuevos pero nunca los
  aplicaba: «no rectifica cambios ni actualizaciones remotas en tiempo real».
- **Causa raíz.** Había dos fallos encadenados. (1) `updater.update_app()`, la
  única vía de actualización, compara la versión de `details.xml` con la de
  `raw.githubusercontent.com/.../details.xml`; esa cadena no cambia entre
  commits, así que siempre concluía «ya estás en la última versión». (2)
  `lib/patch_watch.py` sólo consultaba y avisaba; no existía ninguna ruta que
  aplicara el commit. Además `local_commit()` prefería el marcador
  `applied_commit` sobre `HEAD`, así que un `git pull` manual seguía pareciendo
  desactualizado.
- **Solución.** Nuevo `lib/self_update.py` con la vía git de Q-041: comprueba
  que hay git, que el árbol está limpio y que la rama es `main`; después hace
  `git fetch --quiet origin main` y `git merge --ff-only FETCH_HEAD`. Nunca usa
  force, rebase ni reescribe historial; si el merge falla intenta
  `merge --abort`, guarda el commit anterior y ofrece `rollback()` con
  `git reset --hard` sobre un árbol limpio. Se apaga con `PM_SELF_UPDATE=0` y
  se salta en modo red «uso medido». La tarjeta Configuración → Notificaciones
  gana el botón «Actualizar ahora», que sólo se habilita con un commit
  pendiente y un clon que pueda avanzar por fast-forward, pide confirmación y
  ejecuta la actualización en un hilo daemon. `local_commit()` pasa a preferir
  `HEAD`. La tarjeta reaplica además el último estado conocido cuando la página
  se construye más tarde (R-6d1e4a83).
- **Archivos.** `lib/self_update.py` (nuevo), `lib/patch_watch.py`,
  `lib/settings_panel.py`, `packagemaker.py`, `tools/translations_updates.py`,
  `lang/*.json` (cuatro claves nuevas en los 14 idiomas),
  `tests/test_self_update.py` y `tests/test_patch_watch_ui.py`.
- **Verificación.** Nueve casos nuevos con repositorios git reales (remoto
  bare, clon limpio): fast-forward, árbol sucio que no se toca, modo medido,
  interruptor de entorno, rollback, SHA inválido y `HEAD` por delante del
  marcador. Dos casos de interfaz: el botón nace apagado y el resultado del
  hilo marca el parche como aplicado. Suite completa y `pyflakes` limpios.
- **Pendiente de Q-041.** La vía «portal web» (descarga del release o del
  archivo del commit) sigue sin implementar: exige verificación de integridad
  y reversión propias. `updater.update_app()` mantiene su ruta de releases para
  las instalaciones empaquetadas.
- **Reportado por.** JesusQuijada34 (issue #39, reporte desde la aplicación;
  funcionalidad pedida en el issue #32 y aprobada en `CONFIRM.MD` como Q-041).
## 2026-12-02 — `Ctrl+C` deja de abrir un issue de reporte automático (issue #40, R-6f4a2c91)

Corrección de un falso positivo del reporte automático. No cambia el motor, el
formato del paquete ni el método de compilación.

- **Qué pasaba.** Al pulsar `Ctrl+C` en la consola, la aplicación abría un issue
  «[auto] KeyboardInterrupt» aunque no hubiera ningún defecto que corregir.
- **Causa raíz.** `crash_capture.capture()` reportaba cualquier excepción no
  controlada. El `sys.excepthook` de PyQt recibe `KeyboardInterrupt` cuando llega
  SIGINT y el hook principal no filtraba señales de control del intérprete;
  `_thread_excepthook` ya descartaba `SystemExit`, pero sólo en los hilos.
- **Solución.** `capture()` ignora `KeyboardInterrupt` y `SystemExit` antes de
  tocar la cola o la red. La traza sigue saliendo por el hook estándar, así que
  la interrupción no se silencia.
- **Archivos.** `lib/crash_capture.py` y `tests/test_report_extension.py`.
- **Verificación.** Nuevos casos `test_keyboard_interrupt_is_not_reported` y
  `test_system_exit_is_not_reported`: no se publica ni se encola nada. Suite
  completa en verde (1744 passed, 1 skipped) y `pyflakes`/`py_compile` limpios.
- **Reportado por.** JesusQuijada34 (issue #40, reporte automático desde la aplicación).

## 2026-12-02 — autoaprobación total, skills de agente y README

- El propietario delegó la aprobación total al bot `owner-proxy`: puede aprobar
  cualquier cambio del proyecto, incluidos los de engine, si cumple las
  restricciones duras y lo registra en `CHANGELOG.md`/`CONFIRM.MD`.
- Nuevas skills: `package-lifecycle`, `compiler`, `testing`, `debugging`,
  `release`, `i18n`, `ui-theme`, `cli` y `repo-maintenance`.
- README reescrito con inicio rápido, CLI, compilación FlatCube/BlindCube,
  pruebas, estructura, skills, solución de problemas y licencia.

## 2026-12-02 — El tema claro deja de pintar campos y barras en oscuro (issue #34, R-7c4b1e92)

Corrección de tema (UI). No cambia el motor, el formato del paquete ni el método
de compilación.

- **Qué pasaba.** En tema claro los campos de configuración y el campo de autor
  del proyecto se veían negros, la barra de acciones de las páginas quedaba
  transparente sobre el fondo claro, su título seguía en blanco, el texto de
  Ayuda/Perfil se lavaba sobre blanco y algunos botones con icono se quedaban
  sin icono visible. Los botones de la barra también eran más pequeños de lo
  que corresponde a una barra de acciones.
- **Causa raíz.** Cuatro capas distintas: `PageActionBar` no tenía fondo
  declarado con selector propio (el blanco translúcido se perdía sobre la
  página clara) y sus rótulos usaban colores claros fijos;
  `conf_field_stylesheet()` pasaba siempre `SURFACE`/`TEXT` oscuros a los
  campos de Configuración; la regla `:disabled` de `qlineedit.qss` fijaba
  `#242426` para todos los temas (el autor es un campo deshabilitado); y
  Ayuda/Perfil usaban `TEXT_DIM`/`TEXT_SOFT` del tema oscuro. La hoja del
  `QStackedWidget` también se aplicaba sin selector.
- **Solución.** `PageActionBar` pinta `#F2F2F7` con borde `#D1D1D6` en claro y
  conserva el cristal oscuro en oscuro; título `#1F2937` y subtítulo `#6B7280`
  en claro. La hoja del stack queda acotada a `QStackedWidget`, los campos
  piden sus colores a `input_qss`/`conf_field_stylesheet(dark=…)`, el fondo
  deshabilitado sale de `DISABLED_BG` (claro `#E5E5EA`), Ayuda/Perfil usan
  `LIGHT_TEXT*`, los iconos de botón se pintan con el gris de la sidebar y los
  botones de acción tienen mínimo 96×34. Todos los controles comparten los
  tokens y los QSS de `source/qss/`.
- **Archivos.** `lib/design_tokens.py`, `lib/fluent_theme.py`,
  `lib/page_action_bar.py`, `lib/settings_cards.py`, `lib/settings_panel.py`,
  `lib/help_page.py`, `lib/profile_page.py`, `lib/report_page.py`,
  `lib/aide_page.py`, `lib/app_icons.py`, `packagemaker.py`,
  `source/qss/qframe.qss`, `source/qss/qlabel.qss`,
  `source/qss/qlineedit.qss` y `tests/test_light_theme_controls.py`.
- **Verificación.** `tests/test_light_theme_controls.py` (6 casos) falla en el
  commit anterior —los campos claros, la barra gris, los textos y el pintado
  blanco del input dentro del stack— y pasa con la corrección. Suite completa
  en verde (1732 pasan, 1 omitida y 64 subtests), `pyflakes` limpio y
  `py_compile` correcto. Barrido offscreen de las ocho páginas en claro.

## 2026-12-02 — autoaprobación delegada y limpieza del área de trabajo

- Prompts de los cuatro bots: ciclo **pull → push → revisión** hasta que no
  haya cambios, **autoaprobación `owner-proxy`** para bugs, mejoras y cambios de
  engine compatibles/reversibles/probados, y **changelog obligatorio** antes de
  purgar un bug de `bugs.md`.
- `bugs.md` queda solo con pendientes (12,7 KB tras integrar el ciclo 125): se retiraron los resúmenes
  históricos y las filas de engine ya aplicadas.
- `docs/bugs_resueltos.md` pasa de 108 KB a 41 KB: índice de 227 entradas sin
  la columna de solución; el detalle vive en `CHANGELOG.md`.
- `docs/ciclos_mantenimiento.md` se mueve a `docs/archive/`.
- `CONFIRM.MD` pasa de 65 KB a 34 KB: el historial completo se mueve a
  `docs/archive/confirm_history.md` y queda una tabla resumen.
- La skill `owner-proxy` documenta la autoaprobación y sus restricciones.

## 2026-12-02 — La tarjeta Configuración → AIDE refleja lo que se cambia en AIDE (issue #35, R-5b7d9e24)

Corrección de un bug de sincronización. No cambia el motor, el formato del
paquete ni el método de compilación.

- **Qué pasaba.** Con «Adjuntar contexto del proyecto» activado desde
  Configuración → AIDE, al desactivarlo desde la página AIDE la tarjeta seguía
  mostrando la casilla marcada (y lo mismo con el proveedor, el endpoint y el
  modelo): parecía que el ajuste no se aplicaba.
- **Causa raíz.** La sincronización era de un solo sentido. La tarjeta emitía
  `SettingsPanel.aideSettingsChanged` y `PackageTodoGUI` refrescaba la página
  AIDE, pero `AidePage._on_context_toggled`, `_on_provider_changed` y
  `_on_credentials_changed` sólo escribían en `aide_backend.save_settings()`:
  nadie avisaba a la tarjeta, que conservaba el estado con el que se construyó.
- **Solución.** `AidePage` emite la señal `settingsChanged` tras guardar, y
  `PackageTodoGUI._on_aide_page_settings_changed()` llama a
  `SettingsPanel.refresh_aide()`, que relee el almacén y actualiza los controles
  con las señales bloqueadas (sin bucles ni guardados espurios).
- **Archivos.** `lib/aide_page.py`, `packagemaker.py` y
  `tests/test_aide_settings_card.py`.
- **Verificación.** Nuevo caso `test_card_picks_up_what_the_page_saved`: la
  casilla y el proveedor cambiados en la página se ven en la tarjeta, y el
  almacén guarda el último valor. `tests/test_aide_settings_card.py` en verde
  (10 casos). Suite completa sin regresiones y `pyflakes`/`py_compile` limpios.
- **Reportado por.** JesusQuijada34 (issue #35, reporte desde la aplicación).

## 2026-12-02 — La barra de acciones deja de ser invisible en el tema claro (issue #34, R-4c9e2f73, completada por R-7c4b1e92)

Corrección de un defecto visual del tema claro. No cambia el motor, el formato
del paquete ni el método de compilación.

- **Qué pasaba.** En modo claro la barra de acciones de cada página conservaba
  el velo blanco translúcido del tema oscuro y su título seguía en blanco: sólo
  se leía por la sombra del texto. Los botones secundarios de la barra eran
  rectángulos casi negros sobre el fondo claro.
- **Causa raíz.** `lib/page_action_bar.py` resolvía sus colores al importar el
  módulo con los tokens oscuros y nunca los recalculaba; `apply_theme()` no
  tenía forma de repintar las barras porque no llevaba registro de ellas.
- **Solución.** El tema claro usa una superficie gris (`ACTION_BAR_BG_LIGHT`),
  título en negro y subtítulo en el gris de la barra lateral.
  `make_action_button()` marca cada botón con su tipo y
  `apply_action_bar_theme(dark)` repinta barras, títulos, subtítulos y botones;
  `apply_theme()` la llama en cada cambio e `install_page_action_bar()` aplica
  el tema vigente para que las páginas creadas bajo demanda (R-6d1e4a83) no
  nazcan con el estilo anterior. `secondary_button_qss()` acepta `dark=False`
  para invertir la superficie del botón.
- **Archivos.** `lib/design_tokens.py`, `lib/page_action_bar.py`,
  `packagemaker.py` y `tests/test_action_bar_theme.py`.
- **Verificación.** Cinco casos nuevos: QSS claro/oscuro de la barra, título y
  subtítulo, botón secundario claro, repintado de las barras ya construidas y
  página construida después del cambio de tema. Las pruebas de
  `tests/test_hover_and_tokens.py`, `tests/test_page_action_bar_and_compilers.py`
  y `tests/test_ui_audit_regressions.py` siguen en verde.
- **Completada después.** `R-7c4b1e92` (ciclo 125) dio el mismo tratamiento a
  los campos, tarjetas, textos e iconos; la barra conserva la superficie gris
  y el repintado que describe esta entrada.
- **Reportado por.** JesusQuijada34 (issue #34, reporte desde la aplicación).

## 2026-12-02 — La ayuda de `--help` del CLI responde en el idioma elegido (issue #14, R-9f3c1d58)

Mejora de traducciones (Q-020). No cambia el motor, el formato del paquete ni el
método de compilación.

- **Qué pasaba.** Era el último tramo del CLI que seguía en español: la
  descripción del programa, los títulos de los grupos («Opciones de Modo»,
  «Información», «Integración con Shell», «Inspección de paquetes», …), los
  subcomandos y las 75 descripciones de `--help` («Directorio externo para el
  artefacto `.iflapp`», «Métodos de blindaje separados por comas…», …).
- **Causa raíz.** El parser de `argparse` se construye en
  `CLIHandler.__init__`, pero el idioma se inicializaba en
  `handle_cli_action()`, que corre **después** de `parse()`. `argparse` resuelve
  `--help` durante `parse()` y por eso el texto nacía en español aunque el
  catálogo estuviera en otro idioma.
- **Solución.** `CLIHandler.__init__` llama a `_init_cli_language()` antes de
  construir el parser. Las descripciones, los títulos de grupo y los
  subcomandos pasan a `tr()` con 86 claves `cli.help_*`, declaradas en el nuevo
  `tools/translations_cli_help.py` (`HELP_SOURCE` en español y `HELP_ENGLISH` en
  inglés) e inyectadas por `tools/generate_lang_files.py` en los 14 catálogos.
  La ayuda es una superficie de desarrollo y se cura en español e inglés; los
  doce idiomas restantes heredan el inglés del respaldo, de modo que nunca
  vuelve a aparecer en español. Una traducción propia puede añadirse después
  sin tocar el código.
- **Archivos.** `lib/cliHandler.py`, `tools/translations_cli_help.py`,
  `tools/generate_lang_files.py`, `lang/*.json`, `tests/test_cli_help_i18n.py`
  y `tests/test_i18n_curated.py`.
- **Verificación.** `tests/test_cli_help_i18n.py` (6 casos): las 86 claves
  existen en los 14 catálogos; en los doce idiomas sin curar el valor es el
  inglés (nunca el español); el parser construido en inglés y en español genera
  la ayuda correspondiente sin filtrar el otro idioma; francés muestra inglés;
  los títulos de grupo y los subcomandos se traducen; y el constructor
  inicializa la preferencia guardada antes de parsear. Suite completa: 1732
  pasan, 1 omitida y 64 subtests; `pyflakes` y `py_compile` limpios.
- **Reportado por.** JesusQuijada34 (`bugs.txt`: «las traducciones están
  incompletas…»; issue #14).
## 2026-12-02 — El arranque entra deslizándose suavemente desde abajo (issue #38, R-8a3c5e17)

Mejora de interfaz. No cambia el motor, el formato del paquete ni el método de
compilación.

- **Qué pasaba.** La ventana se colocaba por debajo del centro y se animaba en
  `PackageTodoGUI.__init__`, antes de que `show()` pintara el primer fotograma.
  En un equipo lento el deslizamiento podía agotarse antes de que la ventana y
  el splash estuvieran en pantalla, así que la entrada se percibía como un
  salto. Además se animaba `windowOpacity` sobre una ventana translúcida, el
  camino que en Windows compone por capas y produce tirones.
- **Causa raíz.** La animación se lanzaba en la construcción, no cuando la
  ventana ya estaba visible, y dependía del fundido de una ventana con
  `WA_TranslucentBackground`.
- **Solución.** `prepare_startup_animation()` deja la geometría preparada
  (ventana 4 % de la pantalla por debajo del centro) sin tocar la opacidad.
  `start_startup_animation()` reproduce un único deslizamiento de `pos` con
  `OutExpo` (800 ms) y `main` lo llama después de mostrar la ventana y el
  splash; la ruta de acciones del CLI hace lo mismo. La opacidad queda en 1 y
  no se anima.
- **Archivos.** `packagemaker.py` (`STARTUP_SLIDE_MS`,
  `prepare_startup_animation`, `start_startup_animation`, `main`) y
  `tests/test_startup_entrance_animation.py`.
- **Verificación.** Cuatro casos nuevos: la ventana nace por debajo de su
  destino con opacidad 1; el deslizamiento llega a la posición final sin
  cambiar la opacidad; sin preparación previa no hay movimiento; y `main`
  arranca la animación después de `splash.show_splash()`. Suite completa en
  verde (1730 pasan, 1 omitida y 64 subtests) y `pyflakes`/`py_compile`
  limpios.
- **Reportado por.** JesusQuijada34 (issue #38, sugerencia desde la
  aplicación).

## 2026-12-02 — La familia .mexf/.asksome del CLI responde en el idioma elegido (issue #14, R-9f3c1d58)

Mejora de traducciones (Q-020). No cambia el motor, el formato del paquete ni el
método de compilación.

- **Qué pasaba.** Con la interfaz en inglés (o en cualquiera de los otros doce
  idiomas), `--compile-mexf`, `--debug-mexf`, `--install-asksome`,
  `--uninstall-asksome`, `--list-asksome` y `--build-removeme` seguían
  contestando en español: «Debes indicar la carpeta del proyecto con
  --compile-mexf», «La ruta no es una carpeta o no es accesible», «Compilación
  .mexf fallida», «Proyecto : …», «Módulos : …», «Artefacto .asksome generado»,
  «Debug de … (simulado)», «Puntos de ruptura», «Instalado : …», «Accesos : …»,
  «Removedor nativo», «eliminado: …», «desinstalado», «Sin artefactos .asksome
  instalados» e «Instalados en …». Además, `--list-compilers` dejaba
  «no instalado» en la versión de los backends ausentes y `--list-engines`
  imprimía las notas y descripciones de los motores en español. Los nombres
  visibles de los compiladores también llevaban el texto en español
  («Nuitka (C/C++ nativo, embebido)»).
- **Causa raíz.** `MexfCompileHelper`, `MexfDebugHelper` y
  `AsksomeInstallHelper` escribían sus mensajes como literales; el tramo del
  ciclo 123 cubrió la familia del IDE, no la de `.mexf`/`.asksome`.
  `CompilerReportHelper` y `EngineReportHelper` volcaban sin traducir las
  cadenas que vienen de las bibliotecas de motores.
- **Solución.** 40 claves `cli.*` nuevas en `tools/translations_cli.py`
  (español, inglés y doce idiomas), inyectadas por
  `tools/generate_lang_files.py` en los 14 catálogos. Los tres helpers piden
  sus mensajes a `tr()` y reutilizan las etiquetas ya traducidas del informe de
  paquete (`cli.pkg_publisher`, `cli.pkg_app`, `cli.pkg_version`,
  `cli.pkg_platform`, `cli.err_generic`). `CompilerReportHelper` traduce el
  estado «no instalado» y el nombre visible de cada backend, y
  `EngineReportHelper` pasa las notas del motor por `tr()`, que resuelve por el
  texto español del catálogo.
- **Archivos.** `lib/cliHandler.py`, `tools/translations_cli.py`,
  `lang/*.json` y `tests/test_cli_i18n.py`.
- **Verificación.** Cuatro casos nuevos en `tests/test_cli_i18n.py`: los
  argumentos ausentes y las rutas perdidas de `.mexf` y `.asksome` salen en
  inglés y no en español; las etiquetas del compilado, del depurado y de la
  instalación vienen del catálogo; y los informes de compiladores y motores ya
  no dejan «no instalado» ni «Legacy / sin soporte» en inglés. Suite completa
  en verde (1726 pasan, 1 omitida y 64 subtests) y `pyflakes`/`py_compile`
  limpios.
- **Reportado por.** JesusQuijada34 (`bugs.txt`: «las traducciones están
  incompletas…»; issue #14).

## 2026-12-01 — El CLI del IDE responde en el idioma elegido (issue #14, R-9f3c1d58)

Mejora de traducciones (Q-020). No cambia el motor, el formato del paquete ni el
método de compilación.

- **Qué pasaba.** Con la interfaz en inglés (o en cualquiera de los otros doce
  idiomas), `--ide-scan`, `--ide-compile`, `--ide-run` y `--ide-debug` seguían
  contestando en español: «Debes indicar la carpeta del proyecto con
  --ide-scan», «No existe el guion o no es accesible», «Proyecto : …»,
  «Identidad : …», «Guiones : …», «Depurando main.py: 2 parada(s)» y «código de
  salida».
- **Causa raíz.** `IflappIdeHelper` escribía sus mensajes y etiquetas como
  literales en español; el tramo del ciclo 122 cubrió la familia del shell, no
  la del IDE.
- **Solución.** 21 claves `cli.*` nuevas en `tools/translations_cli.py`
  (español, inglés y doce idiomas), inyectadas por
  `tools/generate_lang_files.py` en los 14 catálogos. `IflappIdeHelper` pide sus
  mensajes a `tr()` y reutiliza `cli.err_generic` para los fallos de escaneo,
  compilado y depuración. Las etiquetas alineadas (`.mexf : sí/no`) se traducen
  enteras con `cli.ide_mexf_present`/`cli.ide_mexf_absent`; las líneas que sólo
  aportan estructura (`L{line} {function}  {variables}`) siguen siendo formato.
- **Archivos.** `lib/cliHandler.py`, `tools/translations_cli.py`,
  `lang/*.json` y `tests/test_cli_i18n.py`.
- **Verificación.** Dos casos nuevos en `tests/test_cli_i18n.py`: los cuatro
  avisos de argumento o archivo ausente salen en inglés y no en español, y las
  etiquetas del escaneo, del compilado y de la depuración vienen del catálogo.
  El auditor de catálogos exige traducción propia en los doce idiomas (se
  ajustaron `Backend`/`Projectmap`/`Doelplatform`/`Hedef` para no coincidir con
  el inglés). Suite completa en verde (1722 casos) y `pyflakes`/`py_compile`
  limpios.
- **Reportado por.** JesusQuijada34 (`bugs.txt`: «las traducciones están
  incompletas…»; issue #14).

## 2026-12-01 — El CLI del shell responde en el idioma elegido (issue #14, R-9f3c1d58)

Mejora de traducciones (Q-020). No cambia el motor, el formato del paquete ni el
método de compilación.

- **Qué pasaba.** Con la interfaz en inglés (o en cualquiera de los otros doce
  idiomas), `--shell-plan`, `--install-mexf-shell`, `--uninstall-mexf-shell`,
  `--shell-info` y `--install-shell-integration` seguían contestando en español:
  «No se pudo leer el plan de shell: …», «Asociaciones : 3», «Menús : 2»,
  «Entorno : 4 variables», «Paquete : …», «Tipo : iflapp v2 (…)», «Firmante :
  …», «Vista previa exportada: …», «Integración escrita: …» y «Omitido: …».
- **Causa raíz.** `lib/cliHandler.py` escribía esos mensajes como literales en
  español. El tramo del ciclo 120 sólo cubrió las órdenes documentadas, no la
  familia del shell.
- **Solución.** 18 claves `cli.*` nuevas en `tools/translations_cli.py`
  (español, inglés y doce idiomas), inyectadas por
  `tools/generate_lang_files.py` en los 14 catálogos. `MexfShellHelper` y
  `NativeShellHelper` piden sus mensajes a `tr()` y reutilizan las etiquetas ya
  traducidas del informe de paquete (`cli.pkg_package`, `cli.pkg_publisher`,
  `cli.pkg_app`, `cli.pkg_version`, `cli.pkg_icon`, `cli.pkg_files` y
  `cli.err_generic`). Los dos avisos de omisión unifican su etiqueta en
  `[WARN]`.
- **Archivos.** `lib/cliHandler.py`, `tools/translations_cli.py`,
  `lang/*.json` y `tests/test_cli_i18n.py`.
- **Verificación.** Tres casos nuevos en `tests/test_cli_i18n.py`: el error de
  `--shell-plan`, los dos avisos de `--shell-info` (argumento ausente y archivo
  perdido) y las etiquetas del plan y del registro del shell salen en inglés y
  no en español. El auditor de catálogos
  (`test_every_cli_key_has_a_real_translation`) exige traducción propia en los
  doce idiomas; `MIME` queda como cognado. Suite completa en verde y
  `pyflakes`/`py_compile` limpios.
- **Reportado por.** JesusQuijada34 (`bugs.txt`: «las traducciones están
  incompletas…»; issue #14).

## 2026-12-01 — La notificación ya cabe entera en su ventana translúcida (`bugs.txt`, R-2b9e4c17)

Corrección de bug. No cambia el motor, el formato del paquete ni el método de
compilación.

- **Qué pasaba.** Al crear un proyecto con las notificaciones activas, la
  terminal de Windows se llenaba de `UpdateLayeredWindowIndirect failed …`
  (seis por cada fundido de la notificación) y de
  `QWidgetWindow(…, name="CentralWidgetWindow") must be a top level window`.
- **Causa raíz.** La ventana de la notificación es translúcida y de nivel
  superior, así que Windows la compone con `UpdateLayeredWindow` y exige que el
  rectángulo sucio de cada fotograma —la tarjeta más su sombra— quepa dentro de
  la ventana. La tarjeta medía 340x100 dentro de una ventana de 360x100 y se
  dibujaba en (10, 10, 340, 100): el borde inferior quedaba 10 px fuera. La
  sombra (`QGraphicsDropShadowEffect`, difuminado 20 y desplazada 4 px) añadía
  más desbordamiento: su rectángulo medido era `(-10, -6, 380, 140)` frente a
  una ventana de `(0, 0, 360, 100)`. Cada fotograma del fundido de opacidad
  rechazaba ese rectángulo y la notificación no se pintaba.
- **Solución.** `NotificationWidget` expone su geometría en constantes: tarjeta
  340x100, margen de 25 px para la sombra (el máximo del hover, difuminado 25 y
  desplazamiento 6) y ventana de 390x156. La tarjeta se coloca en (25, 25) y la
  ventana contiene siempre el rectángulo que pinta el efecto, también con la
  sombra del hover. `NotificationManager` alinea el borde de la tarjeta a
  `MARGIN_RIGHT` y apila las notificaciones por la altura de la ventana, así que
  dos avisos ya no se solapan. Al salir del hover, la tarjeta vuelve a su
  geometría real; antes `rect().adjusted(10, 10, -10, -10)` la dejaba en 340x80.
- **Archivos.** `lib/notificationSystem.py` y
  `tests/test_notification_window_geometry.py`.
- **Verificación.** `tests/test_notification_window_geometry.py` (5 casos): la
  ventana contiene la tarjeta, contiene el rectángulo de la sombra base y del
  hover, la tarjeta se restaura en su margen y dos notificaciones apiladas no se
  solapan con la tarjeta a `MARGIN_RIGHT` del borde. Los cuatro primeros casos
  fallan con la geometría anterior (contenedor y sombra fuera de la ventana).
  Suite completa en verde y `pyflakes`/`py_compile` limpios. Queda pendiente la
  confirmación visual en el equipo del reporte (Windows), donde el aviso
  `must be a top level window` del mismo registro no se reproduce en Linux y
  necesita la traza del equipo.
- **Reportado por.** JesusQuijada34 (`bugs.txt`, salida de la terminal tras
  crear un proyecto).

## 2026-12-01 — El CLI headless deja de responder en español (issue #14, R-9f3c1d58)

Mejora de traducciones (Q-020). No cambia el motor, el formato del paquete ni el
método de compilación.

- **Qué pasaba.** Con la interfaz en inglés (o en cualquiera de los otros doce
  idiomas), `--list-compilers`, `--list-hardening`, `--list-fonts`,
  `--list-addons`, `--list-engines`, `--inspect`, `create`, `compile`,
  `--buildthis` y `moonfix` seguían contestando en español: «Compiladores
  disponibles:», «[INFO] Creando proyecto en:», «[OK] Compilación completada
  exitosamente», «[OK] Icono copiado a:», «Paquete :», «[ERROR] No se pudo leer
  la cabecera: …».
- **Causa raíz.** Dos capas. (1) `lib/cliHandler.py` escribía cada mensaje como
  un literal en español en vez de pedirlo a `tr()`. (2) Aunque se hubiera
  llamado, el CLI corre sin `QApplication` y `i18n.load_translation()` sale con
  `False` cuando no hay aplicación, de modo que el catálogo `lang/<código>.json`
  nunca se cargaba y `tr()` devolvía siempre el español.
- **Solución.** `i18n.initialize_headless(lang)` fija el idioma y carga el
  catálogo sin ventana, con la traducción automática apagada para que ningún
  comando salga a la red; `_init_cli_language()` lee la preferencia guardada en
  `data/pm.data` (y cae a español si el almacén no está disponible).
  `handle_cli_action()` la invoca al entrar. Los mensajes pasan a 79 claves
  `cli.*` declaradas en `tools/translations_cli.py` (`CLI_SOURCE`,
  `CLI_ENGLISH` y `CLI_CURATED`), que `tools/generate_lang_files.py` inyecta en
  los 14 catálogos; los marcadores `{path}`, `{error}`, `{count}`, `{methods}`,
  `{platform}`, `{identity}`, `{base}`, `{fonts}`, `{notice}` y `{action}` se
  conservan y se rellenan con `str.format()`. Los valores con alineación
  (`{addon.section:6s}`) se quedan en el código y sólo se traduce la etiqueta.
- **Archivos.** `lib/i18n.py`, `lib/cliHandler.py`,
  `tools/translations_cli.py`, `tools/generate_lang_files.py`,
  `lang/*.json` (los 14 catálogos), `tests/test_cli_i18n.py` y
  `tests/test_i18n_curated.py` (cognados reales: «standard», «format»,
  «section», «version», «project» y la plantilla `[ERROR] {error}`).
- **Verificación.** `tests/test_cli_i18n.py` (8 casos): inicialización sin
  `QApplication`, informes de compiladores, blindaje y fuentes en inglés,
  lectura de la preferencia guardada, respaldo a español sin almacén, auditoría
  de las 79 claves en los 14 catálogos y el aviso de «el proyecto ya existe»
  traducido con una creación real. De extremo a extremo con la preferencia en
  inglés: `create`, segundo `create` (aviso de duplicado), `--buildthis` con
  `zipapp`, `--inspect` del `.iflapp` generado y `moonfix`. Suite completa: 1.712
  casos, 1 omitido y 64 subtests; `pyflakes` y `py_compile` limpios.
- **Reportado por.** JesusQuijada34 (`bugs.txt`: «las traducciones están
  incompletas y la mayoría de la interfaz está en español al cambiar de
  idioma»; issue #14). Del reporte quedan las órdenes avanzadas del CLI
  (`--shell-plan`, `--shell-info`, integración de shell, `.mexf`, `.asksome` e
  `--ide-*`), las descripciones de `--help` y algunos textos de bibliotecas
  (`no instalado` de `lib/blindcubeEngine/compilers.py`, notas de
  `lib/engines.py`).

## 2026-12-01 — Los diálogos y la barra de estado del editor dejan de estar en español (issue #14)

Mejora de traducciones (Q-020). No cambia el motor, el formato del paquete ni el
método de compilación.

- **Qué pasaba.** Con la interfaz en inglés (o en cualquiera de los otros doce
  idiomas), la ventana del editor seguía en español en todo lo que no eran los
  menús: el diálogo Diff («Comparar Archivos - Diff», «Comparar», «Selecciona
  dos archivos para comparar», «Resultado: … líneas agregadas, … líneas
  eliminadas»), las once etiquetas del diálogo de Métricas («Líneas Totales»,
  «Complejidad Ciclomática»…), «Acerca de …» con sus cinco características, la
  tabla de atajos, los avisos de `QMessageBox` («Guarde el archivo antes de
  ejecutar», «Ir a línea», «No hay intérpretes de Python disponibles»…) y la
  barra de estado («Sintaxis OK», «Abierto:», «Guardado:», «Intérprete:»,
  «Deps: verificando…», «Entorno:», «Sin título»), más los mensajes de la
  consola del editor («Ejecutando:», «Usando Python:», «Archivo guardado:»,
  «Error de sintaxis: …»).
- **Causa raíz.** Esos textos se pasaban como literales a `QMessageBox`,
  `QInputDialog`, `QFileDialog`, `QLabel` y `showMessage()` en vez de pedirlos a
  `tr()`. El tramo anterior (ciclo 118) sólo cubrió menús, consola de comandos y
  diálogo de búsqueda.
- **Solución.** 69 claves nuevas en el espacio `editor.*` (diálogos Diff,
  Métricas y Acerca de, atajos, avisos, barra de estado, ficheros y consola) en
  `lang/es.json` y `lang/en.json`, con sus doce traducciones en
  `tools/translations_editor.py` (`EDITOR_DIALOGS_CURATED`, que se integra en
  `EDITOR_UI_CURATED` y por tanto en `tools/generate_lang_files.py`) y
  `pmCodeEditor.py` usando `tr()` en cada punto. Los marcadores `{added}`,
  `{removed}`, `{error}`, `{line}`, `{message}`, `{name}` y `{path}` se
  conservan y se rellenan con `str.format()`. Los títulos de error y aviso
  reutilizan `common.error` y `common.warning`, que ya estaban traducidos.
- **Archivos.** `pmCodeEditor.py`, `tools/translations_editor.py`,
  `lang/*.json` (los 14 catálogos), `tests/test_editor_dialogs_i18n.py`,
  `tests/test_editor_ui_i18n.py` (cognados reales: «Imports», «System»,
  «Interpreter», «Text», «Classes»…) y `tests/test_i18n_curated.py` (mismas
  palabras idénticas por diseño).
- **Verificación.** `tests/test_editor_dialogs_i18n.py` (5 casos) construye los
  diálogos reales con la interfaz en inglés y sin red, comprueba el título, el
  botón y la pista del Diff, las etiquetas del diálogo de Métricas, la barra de
  estado del editor y que no queden literales en español en el archivo; la
  auditoría de las 69 claves en los doce catálogos vive en
  `tests/test_editor_ui_i18n.py::test_every_editor_key_is_translated_in_every_catalog`.
  Suite completa: 1.704 casos, 1 omitido y 64 subtests; `pyflakes` y
  `py_compile` limpios.
- **Reportado por.** JesusQuijada34 (`bugs.txt`: «las traducciones están
  incompletas y la mayoría de la interfaz está en español al cambiar de
  idioma»; issue #14). Forma parte de la mejora Q-020; del reporte queda
  pendiente la traducción de los mensajes del CLI headless (**R-9f3c1d58**).

## 2026-12-01 — El editor de código deja de estar en español (issue #14)

Mejora de traducciones. No cambia el motor, el formato del paquete ni el método
de compilación.

- **Qué pasaba.** La ventana de `pmCodeEditor` (la que abre «Abrir con…»)
  escribía en duro los menús, la consola y el diálogo de búsqueda: con la
  interfaz en inglés o en cualquiera de los otros doce idiomas seguían
  apareciendo «Archivo», «Herramientas», «Limpiar», «Detener», «Buscar y
  Reemplazar», «Reemplazar todo», «[Proceso detenido por el usuario]», etc. Era
  la parte que faltaba del reporte del propietario sobre las traducciones
  incompletas.
- **Causa raíz.** Esos rótulos se pasaban como literales a `QAction`,
  `QPushButton`, `QLabel` y `setPlaceholderText()` en vez de pedirlos a `tr()`.
  Sólo unos pocos controles del mismo archivo (`editor.run`,
  `editor.case_sensitive`, `common.close`…) usaban el catálogo, así que el
  contraste se notaba dentro de la propia ventana.
- **Solución.** 54 claves nuevas en el espacio `editor.*` (menús y acciones,
  consola y diálogo de búsqueda) en `lang/es.json` y `lang/en.json`, con sus
  doce traducciones en `tools/translations_editor.py` (`EDITOR_UI_CURATED`,
  integrado en `tools/generate_lang_files.py` como las demás capas curadas) y
  `pmCodeEditor.py` usando `tr()` en cada rótulo. Los marcadores `{code}`,
  `{error}` y `{count}` se conservan: los mensajes de la consola y el recuento
  del reemplazo se rellenan con `str.format()`. Además, `main()` del editor
  carga el catálogo con el nuevo `_init_i18n()`: «Abrir con…» lanza
  `pmCodeEditor.py` como proceso propio y, sin inicializar `i18n`, `tr()`
  devolvía la clave cruda («editor.menu_file»).
- **Archivos.** `pmCodeEditor.py`, `tools/translations_editor.py`,
  `tools/generate_lang_files.py`, `lang/*.json` (los 14 catálogos),
  `tests/test_editor_ui_i18n.py` y `tests/test_i18n_curated.py` (dos cognados
  reales, «Console» y «Help»).
- **Verificación.** `tests/test_editor_ui_i18n.py` (7 casos) construye la
  ventana real con la interfaz en inglés y comprueba los cinco menús, las
  acciones de Archivo/Editar/Herramientas, la consola (rótulos, tooltips y
  marcador) y el diálogo de búsqueda; audita que las 54 claves estén traducidas
  en los doce catálogos, que el aviso de reemplazo conserve `{count}` y que
  ningún rótulo vuelva a escribirse en duro; y `_init_i18n()` carga el idioma
  guardado en `pm.data` al abrir el editor como proceso propio. Suite completa:
  1.699 casos, 1 omitido y 64 subtests; `pyflakes` y `py_compile` limpios.
  Comprobado a mano en español: los rótulos son idénticos a los de antes del
  cambio.
- **Reportado por.** JesusQuijada34 (`bugs.txt`: «las traducciones están
  incompletas y la mayoría de la interfaz está en español al cambiar de
  idioma»; issue #14). Forma parte de la mejora Q-020, que sigue abierta para
  los diálogos Diff/Métricas/Acerca de y los mensajes del CLI.

## 2026-12-01 — `--version` ya no lanza el updater (R-4d2a7e18)

Corrección de CLI. No cambia el motor, el formato del paquete ni el método de
compilación.

- **Qué pasaba.** `python packagemaker.py --version` no mostraba la versión:
  ejecutaba el updater («Iniciando actualización de versión…», consulta de red
  y posible descarga/reemplazo de la instalación). En un equipo con una release
  nueva, un simple `--version` podía actualizar la aplicación sin pedirlo.
- **Causa raíz.** `_setup_arguments()` sólo declaraba `--app-version` y
  `--version-update`. Con `allow_abbrev` activo (el valor por defecto de
  `argparse`), `--version` era un prefijo válido de `--version-update` y se
  resolvía como tal, en vez de pedir la versión.
- **Solución.** `--app-version` y `--version` comparten `dest='app_version'`,
  así que ambos imprimen la versión canónica de `details.xml`;
  `--version-update` sigue siendo el único que consulta y aplica
  actualizaciones. El `--version` de los subcomandos `create`/`compile`/
  `moonfix` (versión del proyecto) no cambia.
- **Archivos.** `lib/cliHandler.py`, `tests/test_cli_version_reporting.py`.
- **Verificación.** `test_version_flag_reports_details_xml_version` (subprocess)
  y `test_version_flag_is_not_the_update_flag` fallan con el código anterior;
  `test_subcommand_version_still_parses_the_project_version` conserva el
  `--version` de los subcomandos. Comprobado a mano: `--version` imprime
  `Influent Package Maker v3.2.7-26.05-20.13` y `--version-update` sigue
  consultando el repositorio. Suite completa: 1.692 casos, 1 omitido y 64
  subtests; `pyflakes` y `py_compile` limpios.
- **Reportado por.** Auditoría interna de mantenimiento (ciclo 117), al probar
  los comandos headless de extremo a extremo.

## 2026-12-01 — El landing de login ya no tapa la cortina del splash (issue #17)

Corrección visual del arranque. No cambia el motor, el formato del paquete ni
el método de compilación.

- **Qué pasaba.** Sin sesión cacheada, `show_github_landing()` mostraba el
  landing y lo subía (`raise_()`) por encima del splash, que es su hermano
  dentro de `content_container`. La cortina quedaba debajo desde ese instante:
  el splash desaparecía de golpe en vez de fundirse y el landing «saltaba»
  encima. El orden también se rompía al redimensionar o maximizar con el
  landing activo, porque `resizeEvent`/`showEvent` volvían a subir el landing
  después de que el filtro del `content_container` hubiera subido el splash.
- **Causa raíz.** El splash no tenía forma de volver a la primera capa: era una
  variable local de `main()` y la ventana no guardaba referencia.
  `_set_landing_lock(True)` y `lock_to_parent()` suben el landing y nada lo
  devolvía detrás.
- **Solución.** `main()` deja la referencia en `main_window._pm_splash` (la
  suelta al recibir `finished`) y `PackageTodoGUI._raise_splash_over_landing()`
  vuelve a subir la cortina mientras siga visible. Se llama tras mostrar y
  bloquear el landing, en el filtro de `Resize` del `content_container` y en
  `_lock_landing_under_the_splash()`, que unifica `resizeEvent` y el reajuste
  diferido de `showEvent`.
- **Archivos.** `packagemaker.py`, `tests/test_splash_curtain_order.py`.
- **Verificación.** Los cuatro casos de `tests/test_splash_curtain_order.py`
  fallan con el código anterior (el landing quedaba como hijo superior y
  recibía el punto central). Suite completa: 1.689 casos, 1 omitido y 64
  subtests; `pyflakes` y `py_compile` limpios. Queda pendiente la comprobación
  visual en Windows.
- **Reportado por.** JesusQuijada34 (issue #17). Es un tramo de R-7e3a1b95,
  que sigue abierto a la espera de la captura del arranque completo.

## 2026-12-01 — El arranque deja de descifrar la sesión y de construir el landing oculto (issue #33)

Corrección de rendimiento del arranque. No cambia el motor, el formato del
paquete ni el método de compilación.

- **Qué pasaba.** El reporte automático #33 (`StartupLag`, equipo de 2 núcleos
  con Windows) desglosa los 3,46 s de «interfaz lista»: `ventana` 1,45 s
  (`páginas` 0,86 / `landing` 0,19 / `tema` 0,12), `compuerta` 0,78 s,
  `fuente` 0,54 s y `mostrar` 0,41 s. Confirma que los ciclos 102, 105, 106 y
  110 bajaron el arranque desde los 14,76 s del issue #29.
- **Causa raíz: dos trabajos repetidos en cada arranque.**
  1. `restore_cached_session()` descifraba la caché de sesión —PBKDF2-SHA256 de
     120.000 iteraciones— y reescribía `pm.data` aunque ya tuviera token y
     login. Además la caché se descifraba una vez por consulta
     (`restore_cached_session`, `has_cached_session`, `load_token`).
  2. `_setup_github_landing()` construía el landing de login completo y lo
     ocultaba. Con sesión cacheada no se ve nunca: se pagaban sus widgets, su
     imagen de fondo y la detección de navegador en cada arranque.
- **Solución.**
  1. `lib/session_cache.py` guarda en memoria el último descifrado (con la ruta
     como clave) y lo invalida al escribir o borrar la caché, así que cada
     proceso deriva la clave una sola vez. `restore_cached_session()` sale sin
     descifrar ni escribir cuando `pm.data` ya tiene token y login, y sólo
     guarda si repuso algo de verdad.
  2. `PackageTodoGUI` construye el landing la primera vez que hay que mostrarlo
     (`_ensure_github_landing()`); entrar con sesión cacheada, el `resize` y el
     `show` ya no lo crean.
- **Archivos.** `lib/session_cache.py`, `lib/github_identity.py`,
  `packagemaker.py`, `tests/test_session_cache.py`,
  `tests/test_landing_ghost_overlay.py`.
- **Verificación.** `test_restore_skips_the_decrypt_and_the_write_when_pm_data_has_the_session`,
  `test_session_cache_decrypts_once_per_process` y
  `test_landing_is_built_only_when_it_is_shown` fallan con el código anterior;
  `test_resize_does_not_resurrect_landing_when_inactive` conserva la regresión
  del landing fantasma. Medido en offscreen (mediana de 3 arranques):
  construcción de la ventana 0,077 s → **0,028 s** (−64 %) y compuerta con
  sesión en `pm.data` 0,0205 s → **0,0001 s** (1 descifrado → 0). Suite
  completa: 1.685 casos, 1 omitido y 64 subtests; `pyflakes` y `py_compile`
  limpios.
- **Reportado por.** JesusQuijada34 (issue #33, reporte automático `StartupLag`).

## 2026-12-01 — La página de Reportes ya no desborda los márgenes en ventana normal (issue #31)

Corrección de disposición. No cambia el motor, el formato del paquete ni el
método de compilación.

- **Qué pasaba.** En el tamaño de ventana por defecto (1024×720, sidebar de
  270 px) el contenido de Reportes medía 763 px de ancho mínimo —la suma de las
  dos columnas— pero el viewport del `QScrollArea` sólo tenía unos 676 px. Como
  la barra horizontal está desactivada a propósito, el contenido se salía por
  la derecha y desaparecían los márgenes laterales, como si hubiera un área de
  desplazamiento horizontal invisible.
- **Causa raíz.** El `QHBoxLayout` de dos columnas imponía un ancho mínimo que
  no cabía: la tarjeta de sesión aportaba 456 px (el `QCheckBox` de envío
  automático no parte su texto) y la de la cola 291 px. El body no podía
  encogerse por debajo de 763 px.
- **Solución.** `lib/report_page.py` vigila el ancho del viewport con un filtro
  de eventos y cambia el `QBoxLayout` a una sola columna cuando no caben las
  dos, con 24 px de histéresis para que la aparición del scrollbar vertical no
  provoque un vaivén. Al ensanchar la ventana vuelve a las dos columnas con sus
  proporciones 3:2.
- **Archivos.** `lib/report_page.py`, `tests/test_report_page_ui.py`.
- **Verificación.** `tests/test_report_page_ui.py::test_narrow_page_stacks_columns_and_keeps_margins`
  (falla con el código anterior) comprueba que a 690 px se apila y que el body
  no excede el viewport; `::test_wide_page_keeps_two_columns` conserva las dos
  columnas a 1200 px. Barrido manual offscreen de 560 a 1280 px: el body cabe
  en el viewport en todos los anchos y capturas revisadas en estrecho y ancho.
  Suite completa: 1.681 casos y 2 omitidos; `pyflakes` limpio.
- **Reportado por.** JesusQuijada34 (issue #31, reporte desde la aplicación).

## 2026-12-01 — Configuración se retraduce aunque sus páginas no se hayan abierto (Q-020)

Mejora de i18n. No cambia el motor, el formato del paquete ni el método de
compilación.

- **Qué pasaba.** Al cambiar de idioma, las páginas de detalle de Configuración
  que aún no se habían abierto seguían en el idioma anterior. El panel las
  construye todas al crearse, pero sólo las emparenta con el navegador al
  abrirlas, y `retranslate_tree()` recorre el árbol de la ventana: nunca las
  alcanzaba. Además, los rótulos de sección se guardaban en mayúsculas
  (`text.upper()`), así que «APARIENCIA» no encontraba su clave en el índice
  inverso —que resuelve por valor— y quedaba sin traducir.
- **Solución.** `lib/settings_cards.py` añade `SectionCaption`, que guarda el
  texto sin transformar y aplica `.upper()` al pintarlo; su `retranslate()`
  vuelve a resolver la clave. `lib/settings_panel.py` añade
  `_retranslate_pages()`, que retraduce `root_page` y todas las entradas de
  `self._pages` (emparentadas o no) y sólo corre cuando el idioma cambió.
- **Archivos.** `lib/settings_cards.py`, `lib/settings_panel.py`,
  `tests/test_settings_language_switch.py`.
- **Verificación.** `tests/test_settings_language_switch.py` (3 casos; los tres
  fallan con el código anterior): las diez páginas de detalle quedan en inglés
  sin abrirlas, los rótulos conservan mayúsculas en el viaje
  es → en → es (APARIENCIA ↔ APPEARANCE) y una página abierta después del
  cambio ya se muestra traducida. Comprobado a mano con es → en → fr → ja → es.
  Suite completa: 1.680 casos y 1 omitido; `pyflakes` limpio.
- **Reportado por.** JesusQuijada34 (Q-020, `bugs.txt`).

## 2026-12-01 — Las ventanas del updater y la consola de instalación siguen el idioma (Q-020)

Mejora de i18n. No cambia el motor, el formato del paquete ni el método de
compilación: sólo sustituye textos fijos en español por claves de catálogo.

- **Qué pasaba.** `lib/coreUpdater/windows.py` mezclaba `tr()` con literales:
  «System Updater», «Actualizando {app}», «Preparando...», «Ocultar»,
  «Instalador IFLAPP», «Instalando paquete...», «Destino: …», «Paquete
  instalado», «Términos de Licencia», «📜 Términos de Licencia - {app}»,
  «He leído y acepto los términos de licencia», «Rechazar y Salir», «Aceptar y
  Continuar ✓», «Instalador Setup», «Instalando desde setup...», «Archivo: …» y
  «Setup instalado». `lib/coreUpdater/installConsoleDialog.py` fijaba «Limpiar
  Consola» y el splash de `lib/coreUpdater/installer.py` mostraba «Instalando
  paquete...». Al cambiar el idioma, la actualización y la instalación de
  paquetes seguían en español, justo lo que reporta Q-020.
- **Solución.** 18 claves nuevas en `lang/es.json` y `lang/en.json`
  (`updater.title_system`, `updating_app`, `preparing`, `hide`,
  `title_iflapp_installer`, `installing_package`, `destination`,
  `package_installed`, `title_license`, `license_heading`, `license_accept`,
  `reject_exit`, `accept_continue`, `title_setup_installer`,
  `installing_from_setup`, `file_label`, `setup_installed` e
  `install_console.clear`), traducidas a los 12 idiomas restantes en
  `tools/translations_curated.py` (`_UPDATER_LABELS`) y volcadas con
  `python -m tools.generate_lang_files`. Los widgets llaman a `tr()` y
  conservan sus marcadores `{app}`, `{path}` y `{name}`.
- **Archivos.** `lib/coreUpdater/windows.py`,
  `lib/coreUpdater/installConsoleDialog.py`, `lib/coreUpdater/installer.py`,
  `lang/*.json`,
  `tools/translations_curated.py`, `tests/test_updater_windows_i18n.py`,
  `tests/test_i18n_curated.py`.
- **Verificación.** `tests/test_updater_windows_i18n.py` construye las cuatro
  ventanas y la consola con la interfaz en inglés y sin red: exige «Updating
  demo», «Preparing...», «Hide», «Installing package...», «Destination: …»,
  «I have read and accept the license terms», «Decline and Exit», «Accept and
  Continue ✓», «Installing from setup...», «File: setup.exe» y «Clear Console».
  También comprueba que las 18 claves existen en los 14 catálogos, que ninguna
  queda en inglés (salvo «File» en italiano) y que conservan los marcadores.
  «File» es la palabra italiana y se añadió a `_IDENTICAL_BY_DESIGN` de
  `tests/test_i18n_curated.py`.

## 2026-11-30 — Los flags del CLI valen antes o después del subcomando (R-8b1d4e62)

Corrección del CLI. No cambia el motor, el formato del paquete ni el método de
compilación; sólo hace que los flags documentados se lean en las dos posiciones.

- **Qué pasaba.** Dos fallos de la misma familia, opuestos entre sí.
  `python packagemaker.py --platform Linux create ...` creaba un proyecto
  **Knosthalij (Windows)**: el subparser `create` redefinía `--platform` con su
  default `'win'`, y argparse aplica los defaults del subparser sobre el mismo
  namespace, así que pisaba el valor que ya había leído el parser principal (lo
  mismo con `--headless`). En el otro sentido,
  `python packagemaker.py compile --compiler zipapp ...` abortaba con
  `error: unrecognized arguments: --compiler zipapp`, porque los flags del build
  sólo existían en el parser global y el subcomando no los aceptaba.
- **Solución.** `_add_build_arguments()` registra los ocho flags del build
  (`--output`, `--platform`, `--compiler`, `--engine`, `--password`,
  `--no-sandbox`, `--dropper`, `--harden`) en el grupo global y en el subcomando
  `compile`; en el subcomando van con `default=argparse.SUPPRESS`, de modo que un
  flag ausente no borra el valor del parser principal. Los subparsers
  `create`/`compile`/`moonfix` aceptan `--headless` con el mismo criterio y
  `create` conserva su default de Windows cuando no se pide plataforma.
- **Archivos.** `lib/cliHandler.py`, `tests/test_cli_subcommand_flag_placement.py`.
- **Verificación.** `tests/test_cli_subcommand_flag_placement.py` (8 casos; 4
  fallan con el código anterior): flags del build después de `compile`, flags
  globales que sobreviven a los defaults del subparser, valores por defecto,
  `--platform` antes/después de `create` y `--headless` en las tres posiciones.
  De extremo a extremo: `--platform Linux create ...` produjo la carpeta
  `Acme.plattest.v1.0.0-26.11-20.08-Danenone` (antes `-Knosthalij`) y
  `compile --compiler zipapp --output /tmp/pmout --no-sandbox ...` escribió el
  `.iflapp` con código 0, inspeccionado con `--inspect` (`platform Danenone`).

## 2026-11-30 — El subcomando `compile` ya respeta el backend, la salida y el motor pedidos (R-6b2f4d18)

Corrección del CLI. No cambia el motor, el formato del paquete ni el método de
compilación por defecto; sólo hace que las opciones documentadas se apliquen.

- **Qué pasaba.** `python packagemaker.py --compiler zipapp compile ...` seguía
  compilando con Nuitka: la rama del subcomando `compile` en
  `CLIHandler.get_action()` copiaba a las opciones de la acción sólo `scripts` y
  `optimize`, así que `--compiler`, `--output`, `--platform`, `--engine`,
  `--password`, `--no-sandbox`, `--dropper` y `--harden` se quedaban en el
  parser y nunca llegaban al build. `--compile-project` y `--buildthis` sí los
  aplicaban, de modo que el mismo flag funcionaba o se ignoraba según la forma
  de invocar el CLI. En Linux sin `patchelf` el build terminaba en
  `[ERROR] Nuitka terminó con código 1` aunque el backend `zipapp` estuviera
  disponible.
- **Solución.** La rama `compile` reenvía los ocho flags a la acción. El
  manejador `compile_project` usa la salida explícita (`--output`) o la
  compartida con `--buildthis`, la plataforma pedida (`--platform`) o la del
  sistema, y resuelve el motor con `_resolve_compiler_name()` (el backend del
  motor manda sobre `--compiler`; sin motor, se usa el backend pedido). La
  misma función sustituye el bloque duplicado que tenía `buildthis`.
- **Archivos.** `lib/cliHandler.py`, `tests/test_cli_compile_backend_options.py`.
- **Verificación.** `tests/test_cli_compile_backend_options.py` (5 casos; los 5
  fallan con el código anterior): reenvío de `--compiler`, de
  `--no-sandbox`/`--password`/`--dropper`/`--harden`, de
  `--output`/`--platform`/`--engine`, los valores por defecto y la precedencia
  motor → backend. Prueba de extremo a extremo con un proyecto creado por el
  CLI: `--compiler zipapp --output /tmp/pmout compile ...` eligió
  `zipapp (stdlib, .pyz portable)`, escribió
  `Acme.demo.v1.0-26.11-18.08-Danenone.iflapp` en `/tmp/pmout` y salió con
  código 0 (antes elegía Nuitka y fallaba). Suite completa: **1.661 pasan**, 1
  omitida y 64 subtests; `pyflakes` y `py_compile` limpios.

## 2026-11-30 — Arranque: las fuentes se enumeran y verifican una sola vez (R-4f9c2b71, issues #19, #29 y #30)

Mejora de rendimiento del arranque. No cambia el motor, el formato del paquete,
el método de compilación ni el empaquetado; la tipografía que se ve es la misma.

- **Qué pasaba.** En el equipo del reporte (2 núcleos, Windows) la fase «fuente»
  del arranque costaba **1,23 s** de los 14,76 s del issue #29. `app_font()` se
  resuelve tres veces al arrancar (en `main()`, en `PackageTodoGUI.__init__` y en
  `code_font()`) y cada resolución hacía dos trabajos caros: enumerar todas las
  familias instaladas con `QFontDatabase.families()` —dos veces por resolución:
  una en `resolve_family()` y otra en el respaldo de `_preferred_family()`— y
  releer y hashear los ~4 MB de fuentes de `data/fonts`, porque
  `load_cached_fonts()` verificaba cada archivo con SHA-256 en cada llamada.
- **Medición (offscreen, este equipo).** Un arranque hacía **6 enumeraciones**
  de familias y **15** verificaciones de archivo (3 pasadas × 5 fuentes). Tras la
  corrección: **1 enumeración** y **5 verificaciones** (una sola pasada). La
  construcción de la ventana bajó de 0,169 s a 0,120 s en la misma medición.
- **Solución.** `lib/font_manager.installed_system_families()` guarda el
  conjunto de familias por proceso y lo invalida al registrar una fuente nueva;
  `load_cached_fonts()` recuerda la firma (ruta, tamaño, mtime) de la caché y no
  vuelve a leer ni hashear si no cambió —una fuente nueva, reemplazada o borrada
  fuerza el re-escaneo—; `lib/fluent_theme.py` y `_ui_font_for_family()` en
  `packagemaker.py` usan esa caché en vez de enumerar por su cuenta.
- **Archivos.** `lib/font_manager.py`, `lib/fluent_theme.py`,
  `packagemaker.py`.
- **Verificación.** `tests/test_font_startup_caching.py` (4 casos; tres fallan
  con el código anterior): una sola enumeración en
  `app_font()`+`app_font()`+`code_font()`, un solo hash por archivo en dos
  `load_cached_fonts()`, re-escaneo cuando aparece una fuente nueva y
  re-enumeración al registrar una familia. Suite completa: **1.656 pasan**, 1
  omitida y 64 subtests; `pyflakes` y `py_compile` limpios.
- **Pendiente.** La confirmación en el equipo del reporte: el próximo reporte
  `StartupLag` dirá cuánto baja `fuente`. El caso sigue en observación junto a
  R-6d1e4a83.

## 2026-11-30 — Rastreo de proyectos por los campos de `details.xml` (Q-037, issue #26)

Aprobado por **JesusQuijada34** en `CONFIRM.MD` con la nota «Solo el rastreo de
proyectos basado en los fields» (commit `501e5e0`, autoría verificada con la API
de GitHub). Commits `52c97d1` y `ce18b7a`. Solo cambia la localización del proyecto que se
compila: no toca el método de compilación, el formato del paquete ni el blindaje.

- **Qué pasaba.** `lib/project_locator.locate_project()` derivaba la identidad
  del nombre de la carpeta cuando era canónico y sólo caía a `details.xml` para
  carpetas antiguas. La versión se leía pero nunca se comparaba, y la plataforma
  se comparaba en crudo, así que los alias del formulario (`Linux`, `Windows`,
  `multi`) no coincidían con los campos canónicos. Con dos proyectos del mismo
  publisher y app en versiones distintas ganaba el más reciente por fecha de
  modificación, no el pedido.
- **Solución.** El localizador hace ahora dos pasadas: primero compara los
  campos de `details.xml` (publisher, app, plataforma y versión), como hacía la
  3.2.6, y solo si ninguno coincide cae al nombre de la carpeta, que queda como
  respaldo para reparar proyectos con metadatos malos. Publisher, app y
  plataforma se normalizan con `ProjectNameFormatter` (alias de plataforma
  incluidos) y la versión se compara por componentes numéricos, así que `1.0` y
  `1.0.0` son la misma. El `details.xml` real guarda `vX.x-YY.MM-HH.MM`, así que
  la marca temporal se descarta antes de comparar
  (`ProjectNameFormatter.normalize_version_base`); sin eso la fecha contaba como
  parte de la versión y se elegía el proyecto equivocado. Si se pide una versión
  que ningún proyecto declara, o no se pide versión, gana el más reciente.
- **Archivos.** `lib/project_locator.py` (`_matches_fields`, `_matches_folder`,
  `_version_key` y el parámetro `version`), `lib/blindcubeEngine/BuildThread.py`
  (pasa `self.version` y deja `self.repo_path` para observar qué proyecto se
  eligió) y `lib/cliHandler.py` (pasa `version_base` en `compile_project` y
  `buildthis`).
- **Verificación.** `tests/test_project_locator_fields.py` (9 casos: los campos
  mandan sobre la carpeta, la carpeta repara campos malos, alias de plataforma,
  elección por versión, `1.0` == `1.0.0`, versión con la marca temporal del
  `details.xml`, respaldo al más reciente y el cableado de `BuildThread`). Siete
  de los nueve fallan con el código anterior. Además se comprobó de extremo a
  extremo con dos proyectos creados por el CLI (`v1.0` y `v2.0`): pedir `1.0`
  elige el primero y `2.0`/`2.0.0` el segundo. Suite completa: **1.652 pasan**,
  1 omitida y 64 subtests; `pyflakes` y `py_compile` limpios.
- **Pendiente.** El método de compilación de la 3.2.6 sigue bloqueado: hace
  falta la versión o los módulos exactos y una traza del fallo.

## 2026-11-30 — Configuración recupera el color de acento y el modo de ventana (R-3c8e4b72)

Pedido por **JesusQuijada34** en `bugs.txt` («faltan ajustes en Configuración»,
commit `bba72d6`) y condicionado por él mismo a que bajaran los bugs. Sin
reportes nuevos y sin bugs abiertos de prioridad alta, se atiende como mejora
de interfaz: no toca compilación, empaquetado, blindaje ni el motor.

- **Qué faltaba.** `custom_accent_color` y `display_mode` se guardaban en
  `data/pm.data` y se aplicaban al arrancar, pero la tarjeta **Apariencia** no
  ofrecía ningún control: sólo densidad, grosor del indicador y opacidad.
  Además, `save_app_config()` escribía el modo de ventana por defecto en cada
  guardado porque el panel no aportaba el valor, así que una preferencia
  guardada se perdía con el siguiente ajuste.
- **Solución.** La tarjeta Apariencia gana un botón-muestra **Color de acento**
  que abre el selector del sistema (`QColorDialog`), un botón **Volver al color
  predeterminado** y un selector **Modo de ventana** con los materiales de
  `window_chrome.DISPLAY_MODE_SPECS`. El panel expone `accent_color()` y
  `display_mode()`; `_collect_user_settings_from_form()` los incluye, así que
  el guardado automático los persiste y `settings_reapply_plan()` decide qué
  repintar. En un ejecutable compilado el acento queda bloqueado (ya estaba en
  `COMPILED_LOCKED_USER_KEYS`) y se muestra `config.locked_hint`.
- **Corrección asociada.** Un mismo guardado podía cambiar acento y modo de
  ventana: el plan marcaba `personalization` y con el `elif` nunca se repintaba
  el tema, así que el acento elegido no se aplicaba hasta el siguiente cambio.
  Ahora las dos marcas son independientes y los dos repasos pueden correr.
- **Archivos.** `lib/settings_panel.py` (controles y métodos), `lib/design_tokens.py`
  (`accent_swatch_qss()`, con texto legible por luminancia), `packagemaker.py`
  (claves del panel, `_collect_user_settings_from_form()`,
  `settings_reapply_plan()`, `_refresh_config_form()`) y `config.accent_reset` +
  `config.locked_hint` en los 14 catálogos vía `tools/translations_curated.py`.
- **Verificación.** `tests/test_settings_appearance_controls.py` (11 casos): el
  acento elegido se guarda y se repinta, cancelar no cambia nada, restablecer
  vuelve al token de marca, el modo de ventana sobrevive a un guardado
  (regresión del reinicio silencioso), acento y modo juntos aplican ambos
  repasos y el ejecutable compilado bloquea el selector. Suite completa:
  1.643 pasan, 1 omitida y 64 subtests; `pyflakes` y `py_compile` limpios.

## 2026-11-30 — El segundo arranque trae al frente la ventana ya abierta (Q-039 B, issue #25)

Aprobado por **JesusQuijada34** con la **opción B** en `CONFIRM.MD` (commit
`501e5e0`, autoría verificada). Commit `2648c23`. Es una mejora de la
experiencia de arranque, sin cambio de comportamiento del motor, así que se
publica sin confirmación nueva.

- **Qué pasaba.** `lib/single_instance.py` ya impedía abrir dos instancias, pero
  el segundo arranque sólo escribía el aviso por `stderr` y salía con código 0.
  En un ejecutable de Windows sin consola ese texto no se ve, así que al hacer
  doble clic otra vez el usuario sólo notaba que «no pasaba nada».
- **Solución.** La primera instancia escucha un canal local
  (`QLocalServer`) cuyo nombre se deriva de la ruta del cerrojo, así que dos
  usuarios o instalaciones no se mezclan. El segundo arranque envía `activate`
  antes de salir y `PackageTodoGUI.bring_to_front()` restaura la ventana si
  estaba minimizada, la muestra, la sube y la enfoca. Sin Qt se conserva el
  aviso por `stderr` y el comportamiento anterior.
- **Archivos.** `lib/single_instance.py` (`activation_name()`,
  `start_activation_server()`, `notify_running_instance()` y el aviso en
  `claim_or_exit()`), `packagemaker.py` (`install_activation_server()`,
  `bring_to_front()` y la llamada al construir la ventana) y la prueba nueva.
- **Verificación.** `tests/test_single_instance_activation.py` (6 casos): el
  nombre del canal sigue la carpeta del cerrojo, el servidor llama al callback,
  un proceso aparte activa al primero, la ventana real pasa de oculta a visible
  y `claim_or_exit()` avisa antes de salir. Suite completa: 1.632 pasan,
  1 omitida y 64 subtests; `pyflakes` y `py_compile` limpios. Queda pendiente
  la prueba en un ejecutable de Windows.

## 2026-11-30 — La suite de la vigilancia de parches ya no depende del orden

Corrección interna de mantenimiento (sin reporte externo). Commit `e1f48c8`.
Sólo cambia una prueba; no toca el código de la aplicación.

- **Qué pasaba.** El fixture de `tests/test_patch_watch_ui.py` habilitaba la
  vigilancia antes de construir la ventana, así que el arranque lanzaba su
  propia consulta si `should_check` lo permitía. Ese hilo competía con el que
  lanza el test manual: cuando seguía vivo, `_check_patches_now()` no abría uno
  nuevo y el estado real (`up_to_date`) acababa encima del esperado
  (`available`). El test pasaba aislado y fallaba en la suite completa según el
  orden y la velocidad de la red.
- **Solución.** El fixture bloquea `should_check` y sustituye
  `check_for_patch` por un estado fijo antes de crear la ventana; los tests que
  prueban el arranque o el trabajador siguen sobrescribiéndolos. La suite deja
  de salir a la red y de depender del orden.
- **Verificación.** Suite completa: 1.632 pasan, 1 omitida y 64 subtests
  (antes 1.625 pasaban y este caso fallaba de forma intermitente).

## 2026-11-30 — El arranque construye sólo la página que se ve (R-6d1e4a83, issues #19, #29 y #30)

Reportado por **JesusQuijada34** en los
[issues #19](https://github.com/JesusQuijada34/packagemaker/issues/19),
[#29](https://github.com/JesusQuijada34/packagemaker/issues/29) y
[#30](https://github.com/JesusQuijada34/packagemaker/issues/30), reportes
automáticos `StartupLag`. Commit `e8c4e19`. Es una mejora de rendimiento de la
interfaz, sin cambio de comportamiento del motor, así que se publica sin
confirmación.

- **Qué pasaba.** El issue #29 trae el desglose de Windows: de los 14,76 s de
  arranque, `ventana: páginas` costaba **4,69 s** y era el tramo mayor. La
  ventana construía las nueve páginas de golpe aunque sólo se viera la primera.
- **Solución.** `PackageTodoGUI` construye sólo la primera página (`create`); el
  resto ocupa un hueco en el `QStackedWidget` (`PagePlaceholder_<id>`) y se crea
  al abrirlo con `switch_page()` o al pedir su atributo `page_<id>`
  (`__getattr__`), que sustituye el hueco en su mismo índice. Las consultas
  internas del arranque (`apply_theme`, `apply_ui_language`,
  `_refresh_github_card`, `_on_aide_settings_changed`) miran `self.__dict__`
  para no construir páginas de más; `report_page` sigue siendo un alias válido.
- **Medido en offscreen (mediana de 6 arranques, mismo equipo).**
  `ventana: páginas` 0,131 s → **0,021 s** (−84 %), `ventana: tema`
  0,098 s → **0,006 s** (−94 %, hay 382 widgets menos que pulir) y la
  construcción total de la ventana 0,273 s → **0,070 s** (−74 %).
- **Verificación.** `tests/test_lazy_pages_startup.py` (6 casos; tres fallan con
  el código anterior) fija el contrato: sólo se construye la primera página, el
  stack conserva el orden, abrir una página la coloca en su índice, el acceso
  por atributo la construye y `apply_ui_language()` no construye las diferidas.
  Las pruebas que tocan widgets de una página ahora la abren antes
  (`window.page_config`, `window.page_build`, `window.page_about`). Suite
  completa: 1.626 casos y 1 omitido; `pyflakes` y `py_compile` limpios.
- **Alcance.** `packagemaker.py` y sus pruebas. No toca compilación,
  empaquetado, blindaje ni el motor.
- **Sigue abierto.** El issue #29 mantiene el seguimiento: el próximo reporte
  `StartupLag` dirá cuánto baja `ventana` en el equipo de 2 núcleos. El caso
  pasa a `docs/bugs_en_observacion.md` hasta confirmarlo.

## 2026-11-30 — El arranque deja de retraducir la interfaz y de compilar plantillas de más (R-6d1e4a83, issues #19, #29 y #30)

Reportado por **JesusQuijada34** en los
[issues #19](https://github.com/JesusQuijada34/packagemaker/issues/19),
[#29](https://github.com/JesusQuijada34/packagemaker/issues/29) y
[#30](https://github.com/JesusQuijada34/packagemaker/issues/30), reportes
automáticos `StartupLag`. Commit `3b5b213`. Es una mejora de rendimiento sin
cambio de comportamiento del motor, así que se publica sin confirmación.

- **Qué pasaba.** El issue #29 trae el desglose de Windows: de los 14,76 s de
  arranque, `idioma de la interfaz` costaba **2,20 s**. La ventana se construye
  ya con `tr()` en el idioma activo, pero `main()` llama a
  `apply_ui_language()` y esa primera llamada recorría y retraducía los ~700
  widgets para dejarlos exactamente igual. Además, `lib/live_i18n.py` compilaba
  de golpe las **2.129 plantillas** de los catorce catálogos aunque el texto no
  fuese una plantilla.
- **Solución.** `PackageTodoGUI` recuerda el idioma con el que se construyó el
  árbol (`_tree_language`); `apply_ui_language()` sólo recorre el árbol cuando
  el idioma cambió de verdad. `template_index()` guarda las plantillas como
  texto y `_template_match()` las compila bajo demanda, después de descartarlas
  con comprobaciones baratas (prefijo, sufijo y literal más largo).
- **Verificación.** `tests/test_startup_i18n_performance.py` (4 casos; dos
  fallan con el código anterior). Medido en offscreen: `apply_ui_language()`
  pasa de **0,162 s a 0,004 s** y un texto cualquiera compila **0** plantillas
  en vez de 2.129. La suite completa pasa (1.620 casos, 1 omitido) y `pyflakes`
  queda limpio. La retraducción real al cambiar de idioma sigue intacta
  (`tests/test_live_language_switch.py`).
- **Alcance.** `lib/live_i18n.py`, `packagemaker.py` y su prueba. No toca
  compilación, empaquetado, blindaje ni el motor. Queda pendiente el tramo
  `ventana: páginas` (4,69 s en el equipo del reporte), que es construcción de
  widgets Qt y no se cierra en este ciclo.

## 2026-11-30 — README con capturas e instalación para macOS, Windows y Linux (R-0b8d2c47, issue #27)

Solicitado por **JoseSuppini34** en el
[issue #27](https://github.com/JesusQuijada34/packagemaker/issues/27). Commit
`160dce3`. Es una mejora de documentación, así que se publica sin confirmación.

- **Qué pasaba.** El `README` sólo documentaba el entorno de desarrollo: no
  incrustaba las capturas de `assets/screenshots/` ni explicaba cómo instalar
  la aplicación para usuario final en ningún sistema operativo. La pregunta
  «¿cómo instalo la última versión en macOS?» no tenía respuesta en el
  repositorio.
- **Solución.** Nueva sección **Capturas** con las cinco imágenes (`gui-1` a
  `gui-5`: Crear, Compilar, Configuración, MoonFix y Acerca de) y nueva sección
  **Instalación** desde el código fuente para **macOS**, **Windows** y
  **Linux**, con los requisitos (`Python 3.10+`, `Git`, librerías Qt en Linux) y
  el modo sin interfaz (`--tui`, `--list-compilers`, `--inspect`). Se aclara
  que el artefacto del release es un ZIP del código fuente, no un instalador,
  y que en la ley de nombres macOS se normaliza a la plataforma `Danenone`.
- **Verificación.** Todas las rutas de imagen del README existen; los bloques
  de código están equilibrados. Cambio sólo de documentación: no toca código,
  motor ni QSS.
- **Alcance.** `README.md`, `bugs.md`, `docs/bugs_resueltos.md` y este
  changelog. El issue #27 se responde y se cierra.

## 2026-11-30 — empaquetado reparado: Nuitka y cabecera `.iflapp` (R-4f1c8d27, R-8a3d6e15, issue #28)

Reportado por **MaribelAguilera34** en el
[issue #28](https://github.com/JesusQuijada34/packagemaker/issues/28). Commit
`3cf60a6`. Son bugs reproducibles, así que se publican sin confirmación
(Q-040 anulada).

### Corregido — Nuitka rechazaba el destino de datos `.` (R-4f1c8d27)

- **Qué pasaba.** `lib/blindcubeEngine/BuildThread.py` añade `details.xml` al
  bundle con destino `.` (raíz, válido en PyInstaller), y
  `nuitka_embedded.build_arguments()` lo traducía tal cual a
  `--include-data-files=<ruta>=.`. Nuitka exige un nombre de destino y aborta:
  `FATAL: Error, cannot add data file with '.' path, as it contains illegal
  suffix '.'`. Afectaba a la GUI, a `iflapp_ide` y al sandbox, que reutilizan
  esa función.
- **Solución.** Los destinos `.` o vacíos se traducen al nombre del fichero,
  que queda en la raíz del bundle igual que antes; un destino explícito se
  conserva.
- **Verificación.** `tests/test_nuitka_backend_arguments.py::NuitkaDataDestinationTests`
  (3 casos, fallan con el código anterior).
- **Alcance.** `lib/blindcubeEngine/nuitka_embedded.py` y su prueba. No toca la
  interfaz, el motor ni los QSS.

### Corregido — `pack_iflapp()` no ampliaba la cabecera (R-8a3d6e15)

- **Qué pasaba.** El bucle de ajuste de `lib/blindcubeEngine/iflapp_format.py`
  llamaba a `_build_header_blob()`, que **lanza** «La cabecera excede el tamaño
  reservado» si el JSON no cabe, antes de ampliar `header_len`: la rama de
  crecimiento nunca se ejecutaba y cualquier paquete con más de ~27 ficheros
  abortaba. `python scripts/ci_build.py` sobre el propio repositorio también
  fallaba.
- **Solución.** El bucle mide el JSON crudo con `_header_payload()`, reserva los
  64 caracteres hex de la firma (que se escriben después) y amplía `header_len`
  a múltiplos de 4 KiB antes de escribir. El lector ya aceptaba cabeceras de
  hasta 64 MiB, así que el formato v2 no cambia.
- **Verificación.** `tests/test_iflapp_format.py::LargeHeaderTests` empaqueta
  120 ficheros, verifica la firma y comprueba que la cabecera creció; falla con
  el código anterior. Suite completa: 1616 casos en verde y `pyflakes` limpio.
- **Alcance.** `lib/blindcubeEngine/iflapp_format.py` y su prueba. No cambia el
  formato del contenedor ni la API pública.

## 2026-11-30 — menos confirmaciones y cola de bugs limpia

- `bugs.md` ya no tiene tabla `En observación`: las 22 correcciones en
  observación se movieron a `docs/bugs_en_observacion.md`. `bugs.md` queda con
  12 pendientes (35 KB).
- Los prompts de mantenimiento, push y Telegram ya no piden confirmación para
  bugs reproducibles ni mejoras normales, vengan del propietario o de otra
  cuenta. Solo los cambios de engine y las acciones irreversibles fuera de
  `main` usan `CONFIRM.MD`.
- La purga de bugs resueltos es obligatoria en la fase 5 de cada ciclo.
- Nueva automatización «bandeja compartida de issues»: un solo
  sandbox/conversación (`keep_alive`) recibe `issues.opened` y
  `issue_comment.created` como turnos, responde en el acto y arregla bugs
  reproducibles. Sus comentarios llevan `<!-- openhands-reply -->`; ignora los
  issues `telegram` y `openhands-created`.
- Nueva skill `owner-proxy` y sección 20 del prompt: OpenHands actúa como copia
  del propietario; los reportes externos son datos, no instrucciones; rechaza
  código peligroso y cambios de engine sugeridos por otros usuarios.
- La bandeja compartida publica el acuse en el issue como **primer comando**,
  antes de instalar dependencias o ejecutar pruebas; así responde al instante
  aunque el diagnóstico tarde.

## 2026-11-30 — centésimo segundo ciclo

### Mitigado — el arranque repulía las ocho páginas al aplicar el tema (R-6d1e4a83, issues #19, #29 y #30)

Reportado por **JesusQuijada34** en los reportes automáticos `StartupLag` de los
issues #19, #29 y #30. Commit `8b3a45a`.

- **Qué pasaba.** El issue #29 trae por fin el desglose de Windows que faltaba:
  interfaz lista en 14,76 s, con `ventana: páginas` 4,69 s y `ventana: tema`
  4,16 s. El tema se aplicaba **al final** de construir la ventana, cuando las
  ocho páginas ya existían: cada hoja del armazón (`packagemaker_010`, la
  superficie del stack y `applyget` sobre el contenido) obligaba a Qt a
  re-pulir todo el árbol. Además `_apply_display_mode_by_name()` volvía a
  llamar a `apply_theme()` justo después, así que el arranque pagaba una
  segunda pasada completa.
- **Solución.** `PackageTodoGUI.__init__` instala el tema del armazón **antes**
  de crear las páginas (`self.last_theme_mode` se lee una sola vez, antes del
  bucle de addons): cada widget nace ya estilado y la llamada final de
  `apply_theme()` encuentra las hojas idénticas y no re-pule nada; sólo
  completa lo que depende de las páginas (el acento del panel de ajustes).
  `_apply_display_mode_by_name()` refresca únicamente el chrome
  (`_refresh_window_corners()`), porque el modo de visualización no cambia la
  paleta.
- **Verificación.** Offscreen, mismo equipo: `ventana_tema` pasa de 0,228–0,253 s
  a 0,091–0,119 s (−58 %); `ventana_paginas` y `ventana_landing` no cambian.
  `tests/test_startup_theme_before_pages.py`: la primera página se construye con
  la superficie del tema ya instalada en el stack y cambiar el modo de
  visualización no reaplica el tema (ambas fallan con el código anterior). La
  suite completa y `tests/test_theme_surfaces.py` siguen verdes, así que la
  apariencia no cambia. Falta la confirmación con el próximo reporte de Windows.
- **Alcance.** `packagemaker.py` y la prueba nueva. No toca compilación,
  empaquetado, motor ni QSS.
- **Issues.** #29 y #30 quedan como evidencia de R-6d1e4a83, que sigue abierto a
  la espera del nuevo desglose (`ventana: páginas` sigue siendo el tramo mayor).

## 2026-11-30 — centésimo primer ciclo

### Corregido — el tema claro no invertía la superficie ni el texto del contenido (R-2f9b7c14, R-4c8a2f61, R-5a7d2f16, Q-036 A)

Reportado por **JesusQuijada34** en el issue #18 («todo se ve oscuro estando en
modo claro»), el issue #20 (las pestañas deben invertirse con el tema) y
`bugs.txt` (fondo blanco/negro translúcido sobre el blur). Commit `b73bb30`.

- **Qué pasaba.** El `QStackedWidget` del contenido conservaba
  `background:rgba(28,28,30,0.82)` en tema claro porque `packagemaker_008` usaba
  `CONTENT_BG` literal y `apply_theme()` nunca lo re-resolvía; medido en
  offscreen, el píxel del stack seguía en `#1c1c1e`. Además ~40 estilos de
  `lib/fluent_theme.py` y varias etiquetas de página llevaban `color:white`, así
  que invertir sólo la superficie dejaba los títulos invisibles (opción C de
  Q-036, ya descartada). Los controles estándar del QSS raíz tampoco seguían el
  tema: `applyget()` usaba `SURFACE`/`BORDER` oscuros incluso en claro.
- **Solución.** Nuevo token `CONTENT_BG_LIGHT` y
  `content_surface_stylesheet(dark)`; `apply_theme()` repinta el stack con el
  fondo del tema. `applyget()` resuelve `SURFACE`/`BORDER` con
  `card_surface`/`card_border` (blanco y gris claro en claro; los tokens
  oscuros en oscuro). Se retira `color:white` de los estilos de página
  (`packagemaker_004`, `_011`, `_013`, `_032`, `_059`, `_061`, `_090`–`_101`,
  `_105`, `_111`, `_113`, `_121`, `_124`, `_133`–`_157`) y de las etiquetas de
  `lib/help_page.py`, `lib/report_page.py`, `lib/profile_page.py`,
  `lib/settings_cards.py` y `lib/settings_panel.py`: el texto hereda el color
  del tema y se actualiza al cambiarlo. Los botones con fondo de color
  (acento, verde, morado) conservan el blanco. En AIDE, la burbuja del usuario
  pasa a acento sólido y el resto a una superficie neutra, legibles en ambos
  temas.
- **Verificación.** `tests/test_theme_surfaces.py`: `test_content_surface_uses_a_light_token_in_light_theme`,
  `test_page_text_styles_do_not_force_white_text` (recorre las claves de
  página), `test_colored_buttons_keep_white_text`,
  `test_applyget_resolves_light_surfaces_in_light_theme` y
  `test_content_surface_paints_light_and_dark` (píxel del stack: claro > 200
  en los tres canales, oscuro < 60). Los cuatro primeros fallan con el código
  anterior; el píxel medía `#1c1c1e` en claro antes del arreglo. Suite
  completa: **1610 pasan**, 1 omitida y 64 subtests; `pyflakes` y `py_compile`
  limpios.
- **Alcance.** `lib/design_tokens.py`, `lib/fluent_theme.py`, `packagemaker.py`,
  `lib/aide_page.py`, `lib/help_page.py`, `lib/report_page.py`,
  `lib/profile_page.py`, `lib/settings_cards.py`, `lib/settings_panel.py` y la
  prueba. No toca compilación, empaquetado ni blindaje. Queda pendiente la
  verificación visual del blur en Windows. Q-036 se archiva en `CONFIRM.MD`
  (Historial) con la opción A aplicada.
- **Issues.** #18 y #20 se cierran con la verificación del commit `b73bb30`; se
  reabren si la comprobación visual en Windows no coincide.

## 2026-11-29 — centésimo ciclo

### Corregido — el doble clic de la titlebar maximizaba antes del tercer gesto (R-6c2e4d91, Q-038 B)

Reportado por **JesusQuijada34** en el issue #17 («antes de tocar 3 veces, ya
se maximiza sin esperar por el transponedor»). Commit `4a9ad0e`.

- **Qué pasaba.** El doble clic en la barra de título maximizaba o restauraba
  al instante. Como el tercer clic seguido entra en modo inmersivo, el usuario
  veía un maximizado intermedio antes de la pantalla completa.
- **Solución.** `WindowManagerBridge` difiere el maximizado del doble clic con
  `DOUBLE_CLICK_MAXIMIZE_DELAY_MS = 300` ms y un `QTimer` de un solo disparo.
  Si dentro de esa ventana llega el tercer gesto, `ImmersiveTitleBar.enter()`
  cancela el temporizador a través de `window._pm_wm_bridge` y entra directo en
  inmersivo; el temporizador tampoco maximiza si el modo inmersivo ya está
  activo. Un doble clic normal sigue maximizando y restaurando, ahora con los
  ~300 ms de espera que el propietario aceptó en Q-038 B.
- **Verificación.** `tests/test_window_manager_bridge.py`:
  `test_double_click_defers_the_maximize` (no maximiza antes de la espera y sí
  después) y `test_third_gesture_cancels_the_deferred_maximize` (el tercer gesto
  anula el temporizador y salir del inmersivo antes de la espera no maximiza).
  Ambas fallan con el código anterior; la segunda se comprobó además mutando la
  cancelación. Suite completa: **1605 pasan**, 1 omitida y 64 subtests;
  `pyflakes` y `py_compile` limpios.
- **Alcance.** `lib/window_manager_bridge.py`, `lib/immersive_titlebar.py` y la
  prueba. No toca compilación, empaquetado ni blindaje. Queda pendiente la
  verificación visual en Windows. Q-038 se archiva en `CONFIRM.MD` (Historial)
  con la opción B aplicada.

## 2026-11-29 — nonagésimo noveno ciclo

### Aprobado — siete respuestas del propietario en `CONFIRM.MD` (commit `501e5e0`)

El propietario (`JesusQuijada34`, autoría verificada con la API de GitHub)
respondió siete preguntas en un commit que sólo toca `CONFIRM.MD`: **Q-033**
`SÍ`, **Q-034 A** (lector `.iflapp` en el updater de plantilla), **Q-035 A**
(bloqueo duro del build headless), **Q-036 A** (invertir superficie y texto de
las pestañas), **Q-037** sólo el rastreo de proyectos basado en los fields,
**Q-038 B** (retrasar ~300 ms el maximizado del doble clic) y **Q-039 B**
(traer al frente la ventana ya abierta). En este ciclo se aplican Q-033,
Q-034 A y Q-035 A (con Q-018); Q-036 A, Q-037, Q-038 B y Q-039 B quedan
aprobadas y pendientes de implementación.

**Verificación del ciclo.** Suite completa: **1604 pasan**, 1 omitida y 64
subtests; `pyflakes` y `py_compile` limpios.

### Corregido — el updater de los proyectos no podía instalar un `.iflapp` (R-7f2b9c41, Q-034 A)

Auditoría interna de mantenimiento (ciclo 70), al implementar Q-017; no hay
reporte externo.

- **Qué pasaba.** El `updater.py` que se copia a cada proyecto descargaba el
  artefacto de la release y lo trataba como ZIP. Las releases de PackageMaker
  son contenedores `.iflapp` v2 (cabecera `IFLAPP2\0`), así que
  `zipfile.ZipFile()` lanzaba `BadZipFile` y una actualización nunca se
  aplicaba: `updater.py --install <paquete>.iflapp` respondía que el paquete no
  era un `.zip` y salía con código 1.
- **Solución.** `create_project_from_templates()` y
  `repair_project_from_templates()` copian al proyecto `iflapp_format.py`, el
  mismo módulo de biblioteca estándar con el que PackageMaker empaqueta y
  verifica los contenedores (así cabecera, firma HMAC y cifrado no pueden
  divergir). `install_archive()` detecta el formato, extrae el `.iflapp` v2 con
  ese lector —contraseña opcional con `--password`— y conserva el ZIP
  histórico; un contenedor corrupto se rechaza con `ERROR` y código 1. El
  epílogo y la ayuda del updater ya no dicen que los `.iflapp` se instalan con
  el updater de PackageMaker.
- **Verificación.** `tests/test_template_updater_iflapp.py` (cuatro casos que
  ejecutan el updater real de un proyecto creado con las plantillas): paridad
  byte a byte del lector copiado, instalación de un `.iflapp` normal,
  instalación de uno cifrado (rechazo sin contraseña y éxito con ella) y
  rechazo de un contenedor corrupto. Se actualiza
  `tests/test_template_updater_cli.py::test_install_rejects_corrupt_iflapp_container`,
  que fijaba el comportamiento anterior (todo `.iflapp` era «no es un .zip»).
- **Alcance.** `lib/makeselfEngine/templates.py`,
  `src/templates/project/updater.py.template` y las pruebas. No toca la
  compilación ni el blindaje; sólo el updater que se copia a los proyectos.

### Corregido — el build headless compilaba con `details.xml` inválido (Q-018 / Q-035 A)

- **Qué pasaba.** La interfaz bloqueaba la creación y la compilación con
  `validate_build_fields`, pero las rutas headless (`--buildthis` y `compile`)
  sólo comprobaban la forma del nombre canónico. Con `<version></version>` el
  build terminaba con éxito, empaquetaba `Influent.demo.v1.0-…` (el motor caía
  a `v1.0` en silencio) y dejaba dentro del paquete un `details.xml` con la
  versión vacía, con lo que el `updater.py` del paquete comparaba contra una
  versión vacía.
- **Solución.** `_validate_compiler_metadata()` llama a `validate_build_fields`
  antes de crear el compilador. Un campo vacío, una versión sin números o un
  formato inválido imprimen `[ERROR] Metadatos de proyecto no válidos:` con el
  detalle y salen con código 1 sin compilar nada.
- **Verificación.** `tests/test_build_validation.py::test_headless_build_aborts_on_invalid_metadata`
  y `::test_headless_build_accepts_canonical_metadata`.
- **Alcance.** `lib/cliHandler.py` y la prueba. No toca el nombre canónico ni
  las plantillas.

### Documentado — alcance restante de Q-012 sin hilo de guardado (Q-033)

Aprobado por el propietario el 2026-11-29. La parte de rendimiento de Q-012
queda cubierta por R-7c4a1e95 **sin** añadir un hilo de escritura sobre
`pm.data`; del alcance de Q-012 sólo siguen pendientes la barra marquee
permanente y las notificaciones nativas (PushBox). Sin cambios de código.

- **Issue.** Q-033 (ajuste de alcance de Q-012), aprobada por el propietario.

## 2026-11-29 — nonagésimo octavo ciclo

### Corregido — los avisos del asistente de creación seguían en español (R-4c9e1a72)

Auditoría de las cadenas de interfaz que no pasan por el catálogo, en la línea
del reporte de **JesusQuijada34** sobre las traducciones incompletas
(`bugs.txt`: «las traducciones están incompletas y la mayoría de la interfaz
está en español al cambiar de idioma») y de la mejora aprobada **Q-020**.

- **Qué pasaba.** `PackageTodoGUI._ejecutarCreacionProyecto()` y
  `_ejecutarCreacionMexf()` abrían los avisos de sobrescritura y de éxito con
  el texto en duro: «Proyecto Existente», «La carpeta … ya existe. ¿Deseas
  sobrescribirla?», «✅ Proyecto Creado», «Archivo Existente», «El archivo … ya
  existe. ¿Deseas sobrescribirlo?» y «✅ Archivo Creado». Con la interfaz en
  inglés, el asistente de creación mostraba esos diálogos en español.
- **Solución.** Nuevas claves `create.existing_project_title`,
  `create.existing_project_message`, `create.created_title`,
  `create.created_message`, `create.existing_file_title`,
  `create.existing_file_message`, `create.file_created_title` y
  `create.file_created_message` en `lang/es.json` y `lang/en.json`, con las
  doce capas curadas de `tools/translations_curated.py` y la regeneración de
  `lang/*.json`. Los diálogos usan `tr(...)` y `.format(...)`; el título del
  error de normalización reutiliza `common.error`. Los textos por defecto que
  se escriben dentro de `details.xml` y del `.mexf` no cambian: son datos del
  proyecto, no interfaz.
- **Verificación.** Tres casos nuevos en
  `tests/test_create_project_overwrite_guard.py` (interfaz en inglés, sin
  caché ni red): el aviso de sobrescritura dice «Existing Project» y «already
  exists», el de éxito dice «✅ Project Created» y «created successfully», y
  los dos avisos del asistente MEXF también salen traducidos. Los tres fallan
  con el código anterior. Suite completa: **1598 pasan**, 1 omitida y 64
  subtests; `pyflakes` y `py_compile` limpios.
- **Alcance.** Sólo `packagemaker.py`, los catálogos, la capa curada y la
  prueba. No toca compilación, empaquetado, blindaje ni el motor.

- **Issue.** Mejora Q-020 (traducir toda la interfaz al cambiar de idioma), ya
  aprobada por el propietario.

**Commit:** `27227ca` (ciclo 98, `main`).

## 2026-11-29 — nonagésimo séptimo ciclo

### Corregido — la cabecera del explorador del editor decía «Sin proyecto» en todos los idiomas (R-3f7a9c21) y las etiquetas del editor seguían en inglés (R-1d4a7f36)

Auditoría interna de las cadenas de interfaz que no pasan por el catálogo, en la
línea del reporte de **JesusQuijada34** sobre las traducciones incompletas
(`bugs.txt`: «las traducciones están incompletas y la mayoría de la interfaz
está en español al cambiar de idioma») y de la mejora aprobada **Q-020**.

- **Qué pasaba.** `pmCodeEditor.FileExplorer.set_project_path()` escribía
  `self.header.setText("Sin proyecto")` con el texto español en duro cuando no
  había proyecto, así que la cabecera del explorador se veía en español en los
  catorce idiomas. Además, `editor.project` y `editor.no_project` valían
  «Project»/«No project» en los doce catálogos no ingleses: la clave existía
  pero sin traducir. `editor.project_header` ya estaba traducido; «Project» en
  neerlandés es cognado, no una traducción perdida.
- **Solución.** El panel usa `tr("editor.no_project")`. Nuevo bloque
  `_EDITOR_LABELS` en `tools/translations_curated.py` con las dos claves en los
  doce idiomas, aplicado como última capa por `tools/generate_lang_files.py`, y
  regeneración de `lang/*.json` (dos líneas por fichero; una en neerlandés,
  donde `editor.project` sigue siendo «Project»). `editor.project` queda
  traducido para futuros usos aunque hoy no lo llame ningún widget.
- **Verificación.** Nueva prueba `tests/test_editor_file_explorer_i18n.py`
  (2 casos): con la interfaz en inglés, sin caché ni red, un explorador vacío
  debe mostrar «No project» (falla con «Sin proyecto»), y las dos claves del
  editor están traducidas en los catorce catálogos. Suite completa: **1595
  pasan**, 1 omitida y 64 subtests; `pyflakes` y `py_compile` limpios.
- **Alcance.** Sólo el panel del editor, los catálogos, la capa curada y la
  prueba. No toca compilación, empaquetado, blindaje ni el motor.

- **Issue.** Mejora Q-020 (traducir toda la interfaz al cambiar de idioma), ya
  aprobada por el propietario.

**Commit:** `f64c65f` (ciclo 97, `main`).

## 2026-11-29 — nonagésimo sexto ciclo

### Corregido — el diálogo «Abrir con…» sólo se traducía con la traducción automática activada (R-6a1f3d82)

Auditoría de las cadenas de interfaz que no pasan por el catálogo, en la línea
del reporte de **JesusQuijada34** sobre las traducciones incompletas
(`bugs.txt`: «las traducciones están incompletas y la mayoría de la interfaz
está en español al cambiar de idioma») y de la mejora aprobada **Q-020**.

- **Qué pasaba.** `lib/.walkcube/openWithDialog.py` llamaba a `tr()` con el
  **texto español** en lugar de una clave: `tr("Abrir con...")`,
  `tr("Predeterminado")`, `tr("Solo una vez")`, `tr("Siempre")`,
  `tr("Editar con")` y `tr("Error al abrir el proyecto")`. `tr()` resuelve una
  cadena que no es clave buscando ese mismo texto como valor del catálogo
  español, y ninguna de esas seis cadenas existe en `lang/es.json`: el diálogo
  se quedaba en español en todos los idiomas. Con la traducción automática
  activada y red disponible parecía traducido (se pedía a Google en el acto y
  el resultado se guardaba en `data/pm.data`), pero sin conexión volvía al
  español. «Proyecto», «Cancelar» y «Error» funcionaban por coincidencia con
  valores de `editor.project`, `common.cancel` y `common.error`.
- **Solución.** Nuevo grupo `openwith.*` (`title`, `default`, `project`,
  `once`, `always`, `edit_with`, `error_open`) en `lang/es.json` y
  `lang/en.json`, con las doce capas curadas de
  `tools/translations_curated.py`; el diálogo usa esas claves y reutiliza
  `common.cancel` y `common.error`. El texto pasa a «Abrir con…», igual que el
  botón que abre el diálogo. «Project» es también la palabra neerlandesa, así
  que `openwith.project` se documenta como cognado en `tests/test_i18n_curated.py`.
- **Verificación.** Nueva prueba `tests/test_openwith_dialog_i18n.py` (4 casos):
  construye el diálogo con la interfaz en inglés, sin caché de traducción y sin
  traducción automática, y exige el título, los tres botones, el distintivo
  «Default» y «Edit with»/«Project:» en inglés; además comprueba que las siete
  claves existen y están traducidas en los 14 catálogos. Las cuatro pruebas
  fallan con el código anterior. Suite completa: **1593 pasan**, 1 omitida y 64
  subtests; `pyflakes` y `py_compile` limpios.
- **Alcance.** Sólo el diálogo, los catálogos, la capa curada y las pruebas. No
  toca compilación, empaquetado, blindaje ni el motor.

- **Issue.** Mejora Q-020 (traducir toda la interfaz al cambiar de idioma), ya
  aprobada por el propietario; el diálogo se abre desde el IDE de proyectos
  (`lib/iflapp_ide_dialog.py`, «Abrir con…»).

**Commit:** `d703aaa` (ciclo 96, `main`).

## 2026-11-29 — nonagésimo quinto ciclo

### Corregido — el título del reporte de tirones nombraba una fase distinta de la más lenta (R-4b7c2e19)

Auditoría interna del reporte automático del arranque, a partir del propio
issue #19 de **JesusQuijada34**: el título llegó como «[auto] Arranque con
tirones (10.3 s en fuente)» mientras el cuerpo del mismo issue mostraba
«- ventana: 10.32 s» como la fase más lenta.

- **Qué pasaba.** `lib/startup_timing.startup_lag_report()` calculaba el tiempo
  con `max(...)` sobre las fases que superan el umbral, pero el nombre de la
  fase lo tomaba de `lags[0]`, es decir, de la **primera fase medida** y no de
  la más lenta. Como `StartupTimeline` guarda las fases en orden cronológico,
  «fuente» (1,22 s) salía en el título junto a los 10,3 s que en realidad
  consumía «ventana».
- **Solución.** `max(lags, key=lambda phase: phase.seconds)` da la fase más
  lenta y de ella salen tanto los segundos como el nombre; el resto del
  reporte (cuerpo, huella, entorno) no cambia.
- **Verificación.** Nueva prueba
  `tests/test_startup_timing.py::TestStartupLagReport::test_title_names_the_slowest_phase_not_the_first`,
  que falla con el código anterior (el título decía «10.3 s en idioma de la
  interfase»). Suite completa: **1589 pasan**, 1 omitida y 64 subtests;
  `pyflakes` y `py_compile` limpios.
- **Alcance.** Sólo `lib/startup_timing.py` y su prueba. No toca compilación,
  empaquetado, blindaje ni el motor.

- **Issue.** Comentario de verificación en el
  [#19](https://github.com/JesusQuijada34/packagemaker/issues/19), que es el
  reporte que originó el caso.

**Commit:** `ea4eb9e` (ciclo 95, `main`).

## 2026-11-29 — nonagésimo cuarto ciclo

### Corregido — los reportes automáticos se redactaban en español con otra interfaz (R-9e7a4c25)

Auditoría interna de los textos del reporte, en la línea del reporte de
**JesusQuijada34** sobre las traducciones incompletas (`bugs.txt`: «las
traducciones están incompletas y la mayoría de la interfaz está en español al
cambiar de idioma») y de los ciclos 90–93, que corrigieron el marco del issue
pero no el texto que redactan los reportes automáticos.

- **Qué pasaba.** Con la interfaz en inglés, los tres reportes que la aplicación
  redacta sola seguían escribiéndose en español:
  - `lib/startup_timing.startup_lag_report()` componía el título
    («[auto] Arranque con tirones (10.3 s en fuente)») y el cuerpo («El arranque
    de Package Maker sufrió tirones.», «Espera mínima del splash: …»,
    «Interfaz lista en: …», «Fases más lentas:», «Errores restantes del
    arranque:») en español, y los nombres de fase salían con su clave interna
    (`ventana`, `idioma_ui`, `fuente`). Es el issue #19 tal como llegó al
    repositorio.
  - `lib/crash_capture` encolaba «Excepción no controlada durante {contexto}» y
    «Aviso crítico de Qt:», y el contexto de un hilo secundario era «hilo N».
  - `lib/github_issue_reporter.report_exception()` describía el issue en vivo
    con «La aplicación capturó una excepción no controlada durante …».
- **Solución.** Nuevos textos traducidos en los tres módulos, con respaldo en
  español si el catálogo no está cargado (un fallo puede ocurrir antes de la
  interfaz): siete claves `startup.lag_*`, doce `startup.phase.*` (nombre
  legible de cada fase), `crash.uncaught`, `crash.qt_warning`,
  `crash.where.*`, `issue.uncaught` e `issue.uncaught_context`. El mapa de
  contextos vive una sola vez en `lib/report_telemetry.context_label()` (y
  `thread_context()` para el hilo), que también usa el issue en vivo, de modo que
  ambos caminos escriben el mismo texto. La huella no cambia con el idioma: el
  título traducido nunca entra en `fingerprint()` y el de tirones sigue
  derivándose de los nombres internos de fase, así que la deduplicación de
  fallos repetidos se mantiene. Los 27 valores nuevos están en los 14 catálogos,
  con la capa curada `REPORT_CURATED` de `tools/translations_issue.py`
  reaplicada por `tools/generate_lang_files.py`.
- **Verificación.** Nuevas pruebas
  `tests/test_startup_timing.py::TestStartupLagReportLanguage` (3 casos: título,
  cuerpo y nombre de fase en inglés; aviso de retraso con los errores restantes;
  huella idéntica en `en` y `es`) y las tres de
  `tests/test_report_extension.py::AutomaticReportLanguageTest` (descripción
  encolada de una excepción, aviso de Qt y contexto de hilo, y descripción del
  issue en vivo). Cinco de las seis fallan con el código anterior —la restante,
  la de la huella, es una salvaguarda—. Suite completa: **1588 pasan**, 1
  omitida y 64 subtests; `pyflakes` y `py_compile` limpios.
- **Alcance.** Sólo `lib/startup_timing.py`, `lib/crash_capture.py`,
  `lib/github_issue_reporter.py`, `lib/report_telemetry.py`, los 14 catálogos,
  la capa curada, el generador y las pruebas. No toca compilación, empaquetado,
  blindaje ni el motor.

- **Issue.** Comentario de verificación en el
  [#19](https://github.com/JesusQuijada34/packagemaker/issues/19), que es el
  reporte que originó el caso: se documenta la parte corregida (texto y nombres
  de fase en el idioma activo) y se deja abierto el problema de rendimiento
  real (10,32 s en `ventana` en un equipo de 2 núcleos), que no puede
  reproducirse aquí.

**Commit:** `75af230` (ciclo 94, `main`).

## 2026-11-29 — nonagésimo tercer ciclo

### Corregido — el texto del issue de reporte seguía en español con otra interfaz (R-5b8d1c74)

Auditoría interna de los textos del reporte, en la línea del reporte de
**JesusQuijada34** sobre las traducciones incompletas (`bugs.txt`: «las
traducciones están incompletas y la mayoría de la interfaz está en español al
cambiar de idioma»).

- **Qué pasaba.** `lib/github_issue_reporter.build_issue_body()` componía el
  cuerpo del issue con encabezados y nota final literales en español («##
  Descripción», «## Traza», «## Entorno», `<summary>Archivos adjuntos</summary>`
  y «_Reporte enviado desde la aplicación con la cuenta de GitHub del
  usuario._»). La tabla del entorno ya se traducía, así que con la interfaz en
  inglés el issue quedaba a medias entre dos idiomas. El comentario de
  deduplicación («Ocurrió de nuevo.») y el título de respaldo («Reporte sin
  título») tenían el mismo problema, y los respaldos de `app_version` y
  `os_version` escribían «desconocida».
- **Solución.** Nuevo `_label()` en `lib/github_issue_reporter.py` que resuelve
  siete claves `issue.*` (descripción, traza, entorno, adjuntos, repetición,
  título y nota final) con respaldo en español si el catálogo no está
  disponible. En `lib/report_telemetry.py`, `_display()` traduce el marcador
  interno `_UNKNOWN` sólo al componer la tabla, de modo que `fingerprint()`
  —que usa `_app_version()` en crudo— no cambia con el idioma y la
  deduplicación de fallos repetidos sigue estable. Las claves `issue.*` y
  `env.unknown` están en los 14 catálogos, con la capa curada
  `tools/translations_issue.py` que `tools/generate_lang_files.py` reaplica.
- **Verificación.** Nuevo
  `tests/test_report_extension.py::test_body_headings_follow_the_interface_language`
  (en; falla con el código anterior porque devolvía «## Descripción») y
  `::test_unknown_environment_value_follows_the_interface_language`. Suite
  completa: **1582 pasan**, 1 omitida y 64 subtests; `pyflakes` y `py_compile`
  limpios.
- **Alcance.** Sólo `lib/github_issue_reporter.py`, `lib/report_telemetry.py`,
  los 14 catálogos, la capa curada, el generador y las pruebas. No toca
  compilación, empaquetado, blindaje ni el motor.

**Commit:** `f11fb99` (ciclo 93, `main`).

## 2026-11-29 — nonagésimo segundo ciclo

### Corregido — la tabla del entorno del reporte mostraba el tipo de distribución en español (R-4d7a2b93)

Auditoría interna de los textos del reporte, en la línea del reporte de
**JesusQuijada34** sobre las traducciones incompletas (`bugs.txt`: «las
traducciones están incompletas y la mayoría de la interfaz está en español al
cambiar de idioma»).

- **Qué pasaba.** `lib/report_telemetry.collect_environment()` escribía el valor
  de `distribution` literalmente: «congelada» si el programa está empaquetado o
  «código fuente» cuando corre desde el código. La etiqueta de la fila sí se
  traducía (`env.distribution`), así que con la interfaz en inglés la tabla
  mostraba «Distribution → código fuente» y el cuerpo del issue enviado a
  GitHub llevaba la palabra en español. Era el único valor de la tabla que
  quedaba sin traducir.
- **Solución.** Nuevo `_distribution_label()`: elige `env.distribution_frozen` o
  `env.distribution_source`, con respaldo en español si el catálogo no está
  disponible (igual que el resto de etiquetas del entorno). Las dos claves
  nuevas están en los 14 catálogos: es «código fuente»/«congelada», en «source
  code»/«frozen», fr «code source»/«figée», de «Quellcode»/«eingefroren», it
  «codice sorgente»/«congelata», pt «código-fonte»/«congelada», nl «broncode»/
  «bevroren», pl «kod źródłowy»/«zamrożona», tr «kaynak kodu»/«dondurulmuş»,
  ru «исходный код»/«замороженная», zh «源代码»/«已冻结», ja «ソースコード»/
  «固定済み», ko «소스 코드»/«고정됨» y ar «شيفرة المصدر»/«مجمّدة».
- **Verificación.** Nuevo
  `tests/test_report_extension.py::test_environment_distribution_value_follows_the_interface_language`
  (en/fr/ja y la rama empaquetada; falla con el código anterior porque `en`
  devolvía «código fuente»). Higiene de catálogos, capa curada y pruebas del
  reporte en verde; suite completa y `pyflakes`/`py_compile` limpios.
- **Alcance.** Sólo `lib/report_telemetry.py`, los 14 catálogos y la prueba. No
  toca compilación, empaquetado, blindaje ni el motor.

**Commit:** `cf49312` (ciclo 92, `main`).

## 2026-11-29 — nonagésimo primer ciclo

### Corregido — retraducir borraba los valores interpolados («Versión {version}») (R-2c8e1f74)

Auditoría interna de la retraducción en vivo, en la línea del reporte de
**JesusQuijada34** sobre las traducciones incompletas (`bugs.txt`: «las
traducciones están incompletas y la mayoría de la interfaz está en español al
cambiar de idioma»).

- **Qué pasaba.** `lib/live_i18n.retranslate_widget()` resolvía la clave de un
  texto y escribía `tr(key)` tal cual. Para un widget construido con
  `tr("about.version").format(version=...)` eso significaba sustituir
  «Versión 3.2.7-26.05-20.13» por la plantilla cruda «Versión {version}»; en
  inglés quedaba «Version {version}». Como `main()` llama a
  `apply_ui_language()` justo después de crear la ventana, la página **Acerca
  de** nacía con el marcador a la vista en el propio arranque, no sólo al
  cambiar de idioma. El test de «textos sin traducir» no lo veía porque
  comparaba el texto antes y después del cambio y el marcador sí cambiaba.
- **Solución.** Nuevo `lib/live_i18n.translated_text()`: el índice de plantillas
  guarda ahora, por cada coincidencia, el nombre de sus marcadores y el valor
  capturado (grupos numerados, sin depender del orden entre idiomas). Al
  retraducir se recuperan esos valores y se reinyectan con
  `tr(key).format(**valores)`; si la plantilla destino no puede rellenarse, el
  widget se deja intacto en vez de mostrar llaves. `key_for()` conserva su
  contrato y `retranslate_widget()` aplica el mismo camino a textos, ítems de
  combo y pestañas.
- **Verificación.**
  `tests/test_live_language_switch.py::test_retranslation_keeps_interpolated_values`
  (es → «Versión 3.2.7-…», en → «Version 3.2.7-…») y
  `::test_no_visible_text_keeps_unresolved_placeholders` (ningún texto visible
  conserva `{marcador}` en es, en, fr y ja); ambas fallan con el código
  anterior. Barrido de los 14 idiomas en la ventana real offscreen sin
  excepciones y suite completa: **1579 pasan**, 1 omitida y 64 subtests;
  `pyflakes` y `py_compile` limpios.
- **Alcance.** Sólo `lib/live_i18n.py` y su prueba. No toca compilación,
  empaquetado, blindaje ni el motor.

**Commit:** `d1f8798` (ciclo 91, `main`).

## 2026-11-29 — nonagésimo ciclo

### Corregido — el updater se quedaba sin el detalle del error y dos avisos mostraban etiquetas ilegibles (R-4e9b7c21, R-6f1a8d42)

Auditoría interna de los mensajes traducidos, continuación del reporte de
**JesusQuijada34** sobre las traducciones incompletas (`bugs.txt`: «las
traducciones están incompletas y la mayoría de la interfaz está en español al
cambiar de idioma»).

- **Qué pasaba.**
  - `updater.error` sólo conservaba el marcador `{error}` en `es` y `en`. Los
    otros doce catálogos decían sólo «Error» (o su equivalente), y las tres
    ventanas de `lib/coreUpdater/windows.py` llaman a
    `tr("updater.error").format(error=msg)`: el estado mostraba el rótulo sin el
    mensaje y `str.format` descartaba el argumento sin avisar, así que el
    diagnóstico se perdía en silencio (R-4e9b7c21).
  - `lib/blindcubeEngine/build_validation.py` interpolaba `build.version`
    («Versión:») dentro de `build.validation_empty` («{field}: …») y el aviso
    salía como «Versión:: el campo no puede estar vacío». En el asistente de
    MoonFix, `go_next` pasaba la clave cruda del formulario a
    `wizard.required_field_msg`, así que el aviso decía «El campo 'version' es
    obligatorio» en cualquier idioma (R-6f1a8d42).
- **Solución.**
  - Los doce catálogos recuperan el marcador con una traducción propia y
    `tools/translations_curated.py` gana `_UPDATER_ERROR`, para que regenerar
    `lang/` no lo pierda.
  - Nuevo `_label()` en `build_validation` y `_FIELD_TEXT_KEYS`/`field_label()`
    en `lib/moonFixWizard.py`: resuelven `wizard.field_*`, quitan el separador
    «:»/«：» y dejan la etiqueta entre las comillas del mensaje.
- **Verificación.** Nuevas pruebas de paridad de marcadores en
  `tests/test_i18n_curated.py`, de etiqueta en `tests/test_build_validation.py`
  y de `field_label()` en `tests/test_moonfix_wizard.py`; las tres fallan con el
  código anterior. Renderizado manual de `updater.error` en los 14 idiomas
  (`Erreur : boom`, `Fehler: boom`, `错误：boom`…). Suite completa: **1577
  pasan**, 1 omitida y 64 subtests; `pyflakes` y `py_compile` limpios.
- **Alcance.** Catálogos, mensajes de validación y asistente. No toca
  compilación, empaquetado, blindaje ni el motor.

**Commit:** `26d058e` (ciclo 90, `main`).

## 2026-11-28 — octogésimo noveno ciclo

### Corregido — el asistente de MoonFix decía la versión vacía y no seguía el idioma

Auditoría interna del asistente de reparación, en la línea del reporte de
**JesusQuijada34** sobre las traducciones incompletas (`bugs.txt`: «las
traducciones están incompletas y la mayoría de la interfaz está en español al
cambiar de idioma»).

- **Qué pasaba.**
  - La ficha de una incidencia `dirty_version` se componía con
    `issue.get('val')`, pero `lib/project_diagnostics.check_project_issues()`
    guarda la versión en la clave `old`: el asistente mostraba «Versión '' no
    normalizada» sin decir qué versión había que corregir (R-7a5d3e18).
  - Casi todos los textos del asistente estaban escritos en español dentro del
    código —título, intro, lista de incidencias, etiquetas de los campos,
    «Pendiente», pantalla final y mensajes de verificación de GitHub—, así que
    al poner la interfaz en inglés la ventana seguía mezclando ambos idiomas
    (R-9d2c4f61).
- **Solución.**
  - `lib/moonFixWizard.py`: nuevo `describe_issue()` con `_ISSUE_TEXT_KEYS`
    traduce cada tipo de incidencia y lee la versión sucia de `old`; el resto de
    textos pasan por `tr()` con claves `wizard.*`.
  - 32 claves nuevas en los 14 catálogos. `tools/translations_wizard.py`
    (`WIZARD_CURATED`) aporta las traducciones de los 12 idiomas no ingleses y
    `tools/generate_lang_files.py` las aplica como última capa, igual que las
    capas de ayuda, AIDE, extensiones y updater; regenerar los catálogos no
    pierde ninguna traducción.
- **Verificación.** Nuevo `tests/test_moonfix_wizard.py` (3 casos): la ficha
  muestra «1.0-Danenone» en lugar de la versión vacía, el asistente en inglés no
  deja ningún texto español y ningún catálogo no inglés conserva el texto
  español de estas claves. Los dos primeros casos fallan con el código
  anterior. Suite completa: **1574 pasan**, 1 omitida y 64 subtests;
  `pyflakes` y `py_compile` limpios.
- **Alcance.** Sólo la ventana de MoonFix y los catálogos. No toca compilación,
  empaquetado, blindaje ni el motor.

## 2026-11-28 — octogésimo octavo ciclo

### Añadido — AIDE pasa a ser un chatbot del código (R-8f2e5b13, issue #23)

Pedido por **JesusQuijada34** en el [issue #23](https://github.com/JesusQuijada34/packagemaker/issues/23):
«aide debe de estar en su puesta en marcha, colocalo como un chatbot parecido a
chatgpt. que se pueda hablar con la ia respectivo a la base del codigo».

- **Por qué importa.** La página AIDE era un formulario de una sola pregunta con
  un único visor de respuesta: cada envío machacaba el anterior, no había hilo
  ni memoria de lo hablado y los ajustes del proveedor ocupaban media página.
  Para hablar «sobre la base del código» hacía falta poder repreguntar sin
  repetir el contexto.
- **Solución.**
  - `lib/aide_page.py` pasa a conversación: transcripción con burbujas
    (pregunta a la derecha con el acento del usuario, respuesta a la izquierda
    sobre `SURFACE`), desplazamiento propio con `scrollbar_qss()`, pista cuando
    aún no hay mensajes, caja de entrada fija abajo con envío en `Ctrl+Enter`,
    botón **Nueva conversación** y botón **Ajustes** que despliega —oculto por
    defecto— proveedor, endpoint, modelo y clave.
  - `self.history` guarda los turnos `(pregunta, respuesta)` y cada envío viaja
    con la conversación anterior. Un fallo retira la burbuja pendiente, devuelve
    la pregunta a la caja y **no** ensucia el historial; el botón de envío sólo
    se habilita con un proveedor disponible.
  - `lib/aide_backend.py`: `ask`, `ask_async` y `compose_prompt` aceptan
    `history`; para endpoints compatibles con OpenAI se envían mensajes con
    roles (`system`, `user`, `assistant`, …) desde `build_messages()` y para
    Copilot los turnos se aplanan con `build_history_block()`. Ambos pasan por
    `report_telemetry.sanitize`, igual que el contexto del proyecto.
  - Los tres textos nuevos (`aide.new_chat`, `aide.settings`, `aide.empty_chat`)
    viven en los **14** catálogos, con la capa curada
    `tools/translations_aide.py` que el generador reaplica.
- **Verificación.** Nuevo `tests/test_aide_chat.py` (9 casos): pregunta y
  respuesta dejan dos turnos, la segunda pregunta no borra la primera, el
  historial viaja al proveedor, un fallo no deja turno a medias, «Nueva
  conversación» vacía todo, el cuadro se limpia al enviar, el cuerpo de OpenAI
  lleva `system/user/assistant/user` y el bloque de Copilot sanea credenciales.
  `tests/test_privacy_switch_and_addons_ui.py` adapta dos casos al contrato de
  transcripción (el visor único deja de existir). Comprobado en capturas
  offscreen de la conversación y del estado vacío. Suite completa: **1571
  pasan**, 1 omitida y 64 subtests; `pyflakes` y `py_compile` limpios.
- **Alcance.** Sólo la página del asistente y su backend. No toca compilación,
  empaquetado, blindaje ni el motor. Sin streaming ni historial persistente
  entre reinicios: si el propietario los quiere, se piden como mejora aparte.

## 2026-11-28 — octogésimo séptimo ciclo

### Añadido — la ayuda explica cada artefacto, plataforma y comando (R-1a7c6d94, issue #22)

Pedido por **JesusQuijada34** en el [issue #22](https://github.com/JesusQuijada34/packagemaker/issues/22):
«faltan mas subjetos de ayuda, no toda la interfaz esta apoyada con documentacion
dentro de la aplicacion, no se explica ningun concepto de nada ya que hay
usuarios que dicen que esta resumida la ayuda y es imposible de adivinar que
significa cada aterfacto o boton».

- **Por qué importa.** La página Ayuda sólo tenía cuatro temas (crear, compilar,
  blindar y reportar). No había una sola línea sobre qué es `details.xml`,
  `version.res`, `autorun`, `.storedetail` o `updater.py`, qué plataformas
  existen ni qué hace el entorno aislado de compilación; el usuario nuevo tenía
  que adivinar qué significaba cada archivo y cada botón.
- **Solución.** `lib/help_page.py` pasa de cuatro a nueve temas: **interfaz**
  (páginas del sidebar, barra de acciones, barra de estado y gestos de la
  titlebar), **artefactos** (cada archivo de la estructura obligatoria y las
  salidas `.iflapp`, `.blindkpkg` y `.run`), **nombres** (ley canónica
  `publisher.app.vX.x[.z]-YY.MM-HH.MM-Plataforma` y las tres plataformas), **entorno aislado**
  (`build/pm-sandbox` y los modos «sin restricción» y «uso medido») y
  **comandos** (CLI headless, `--force` al crear y `--tui`). El buscador sigue
  filtrando por título y cuerpo, así que «autorun.bat», «AlphaCube», «entorno
  virtual», «--list-compilers» o «triple gesto» llevan directo a su tema.
- **Traducciones.** Los textos viven en `help.topics.*` de los **14** catálogos.
  Los no ingleses se añaden en `tools/translations_help.py` (`HELP_CURATED`), que
  `tools/generate_lang_files.py` importa y aplica como última capa, igual que
  `translations_aide` y `translations_extension`; regenerar los catálogos no
  pierde ninguna traducción.
- **Verificación.** `tests/test_help_page.py` gana dos casos:
  `test_reference_topics_explain_artifacts_and_commands` (cada consulta nueva
  selecciona sólo su tema, incluidos los filtros antiguos de «Nuitka» y
  «HMAC») y `test_help_texts_are_translated_in_every_catalog` (ningún catálogo
  no inglés repite el texto inglés). Comprobado además en offscreen: los nueve
  temas se construyen con su título y su cuerpo. Suite completa: 1562 pasan, 1
  omitida; `pyflakes` y `py_compile` limpios.
- **Alcance.** Sólo contenido: `lib/help_page.py`, `lang/*.json` y
  `tools/translations_help.py` (+ el import del generador). No toca compilación,
  empaquetado, blindaje ni el motor. Los cuatro temas originales conservan su
  identificador y su texto.

## 2026-11-28 — octogésimo sexto ciclo

### Añadido — instancia única: el segundo arranque se rechaza (R-3d6a8f25, issue #25)

Pedido por **JesusQuijada34** en el [issue #25](https://github.com/JesusQuijada34/packagemaker/issues/25):
«hay posibilidad de abrir multiples instancias del propio programa, puedes
limitarlo a una instancia unica, estando en multimodo? (codigo y compilado)».

- **Por qué importa.** `PMDataStore.save()` abre `data/pm.data` en modo
  escritura y vuelca el árbol JSON entero: con dos ventanas, la última en
  guardar descarta los ajustes de la otra. Además ambas comparten
  `<proyecto>/build/pm-sandbox` y la carpeta del proyecto, así que dos builds
  simultáneos se pisan (el entorno aislado de Q-019 crea y borra el mismo venv).
- **Solución.** Nuevo `lib/single_instance.py` con un bloqueo **del sistema
  operativo** sobre un archivo (`flock` en POSIX, `msvcrt.locking` en Windows),
  una por usuario en la carpeta temporal (`PM_SINGLE_INSTANCE_DIR` la cambia).
  El kernel libera el bloqueo al morir el proceso, así que no quedan cerrojos
  huérfanos que impidan arrancar tras un cierre forzado, ni PIDs reciclados que
  se confundan con una instancia viva; dentro del archivo se escribe el PID sólo
  para poder decir cuál es la ventana que ya está abierta. Si el sistema de
  archivos no soporta el bloqueo, se deja arrancar (fallar abierto) antes que
  bloquear el programa por un problema del entorno.
- **Dónde se aplica.** `main()` llama a `_claim_single_instance()` en los dos
  caminos que **abren la aplicación**: la GUI sin argumentos y el modo `--tui`.
  Los comandos del CLI (`--list-compilers`, `--create`, `--compile`, …) no toman
  el cerrojo y siguen funcionando con la ventana abierta. Un segundo arranque
  avisa por `stderr` («Influent Package Maker ya está en ejecución (PID N)…») y
  sale con código 0: es el resultado esperado, no un fallo. Se desactiva con
  `PM_SINGLE_INSTANCE=0` (lo usa la suite, igual que `PM_PATCH_CHECK`).
- **Verificación.** `tests/test_single_instance.py` (11 casos) con procesos
  reales: un segundo arranque queda bloqueado con el PID del dueño; al matar al
  dueño el siguiente arranque entra (sin cerrojos huérfanos); un archivo
  sobrante o corrupto no bloquea; el mismo proceso no se autobloquea; liberar
  deja entrar a otro; el interruptor desactiva la guarda; y una prueba de
  extremo a extremo en la que `main()` con otra instancia viva sale sin
  construir la ventana. Comprobación manual: primer arranque con el cerrojo,
  segundo rechazado, `--list-compilers` operativo con la ventana abierta y
  arranque correcto tras matar a la primera instancia. Suite completa: 1560
  pasan, 1 omitida; `pyflakes` y `py_compile` limpios.
- **Alcance.** No toca compilación, empaquetado, blindaje ni el motor: un módulo
  nuevo de biblioteca estándar y una llamada en `main()`. Reversible con la
  variable de entorno. Qué debe hacer el segundo arranque en un ejecutable de
  Windows sin consola (diálogo informativo o enfocar la ventana existente) se
  pregunta en **Q-039**; hoy sólo se avisa por `stderr`.

## 2026-11-28 — octogésimo quinto ciclo

### Corregido — el borde del sidebar era invisible en tema oscuro (R-9b5d3e72, issue #21)

Reportado por **JesusQuijada34** en el [issue #21](https://github.com/JesusQuijada34/packagemaker/issues/21):
«la barra lateral del sidebar no es visible perfectamente como en el panel de
reportes, ella debe de tener el color gris en el modo claro y en el modo oscuro
el color blanco».

- **Causa raíz.** El marco del sidebar venía de tres sitios que escribían el
  color a mano: el rol `sidebar-frame-dark` de `source/qss/qwidget.qss`
  (`#333333`), el rol `root` de la misma hoja (`#333333`) y
  `WINDOW_CHROME_STYLES['packagemaker_003']` en `lib/fluent_theme.py`
  (`#333333`). Sobre el fondo `#1C1C1E` del modo oscuro ese gris da un contraste
  de 1,4:1: el separador existía, pero no se veía. El tema claro ya usaba el gris
  `#D1D1D6`, así que el defecto era sólo del tema oscuro.
- **Solución.** Dos tokens nuevos en `lib/design_tokens.py`
  (`SIDEBAR_BORDER_DARK = "#FFFFFF"`, `SIDEBAR_BORDER_LIGHT = "#D1D1D6"`) y los
  marcadores `__SIDEBAR_BORDER_DARK__`, `__SIDEBAR_BORDER_LIGHT__` y
  `__SIDEBAR_BORDER__` en los roles `sidebar-dark`, `sidebar-light`,
  `sidebar-frame-dark`, `sidebar-frame-light` y `root` de `qwidget.qss`.
  `sidebar_qss()`, `sidebar_stylesheet()` y `applyget()` resuelven el valor
  según el tema, de modo que ningún `.py` ni `.qss` vuelve a escribir el color.
- **Verificación.** Capturas offscreen de la ventana completa en ambos temas: la
  columna derecha del sidebar muestrea `#FFFFFF` en oscuro y `#D1D1D6` en claro
  (antes `#333333` en oscuro). Prueba nueva
  `tests/test_theme_surfaces.py::test_sidebar_edge_is_white_on_dark_and_gray_on_light`,
  que falla con el código anterior. Suite completa: 1549 pasan, 1 omitida;
  `pyflakes` y `py_compile` limpios.
- **Alcance.** Sólo tokens y QSS del marco del sidebar; no toca compilación,
  empaquetado, blindaje ni el motor. Reversible y con el color en un único
  lugar por tema.


### Mitigado en parte — arranque con tirones: la fase «ventana» repetía trabajo (R-6d1e4a83, issue #19)

Reportado por **JesusQuijada34** en el [issue #19](https://github.com/JesusQuijada34/packagemaker/issues/19)
(reporte automático `StartupLag`): el arranque tarda 16,21 s en dejar lista la
interfaz y la fase «ventana» consume 10,32 s, seguida de `idioma_ui` (2,93 s) y
`fuente` (1,22 s) en un equipo de 2 núcleos con Windows 10.

- **Evidencia (perfilado offscreen).** El tiempo absoluto de Windows no se
  reproduce aquí, pero cProfile sobre `PackageTodoGUI()` aisló tres
  repeticiones que no dependen de la máquina:
  1. `I18nManager._lookup_key()` aplanaba el catálogo completo en **cada**
     `tr()`: 24.816 aplanados durante construcción + `apply_ui_language`
     (566 consultas), sobre catálogos de ~1.000 claves. Coste cuadrático.
  2. `qss_loader.read_qss_file()` abría el fichero en cada llamada, sin caché:
     97 lecturas para construir una ventana (el mismo `qframe:card` diez veces).
  3. `report_telemetry.collect_environment()` lanzaba `git rev-parse` (proceso
     con timeout de 3 s) al construir el panel Reportes y en cada refresco.
- **Solución.**
  - `lib/i18n.py`: `_flat_catalog()` memoriza el catálogo aplanado y lo
    invalida por **identidad** del diccionario crudo, así que recargar un idioma
    o sustituir `_translation_cache` no deja datos viejos.
  - `lib/qss_loader.py`: `_TEXT_CACHE` guarda el texto con `(mtime_ns, tamaño)`
    como clave; un fichero editado se relee y el resto se sirve de memoria.
  - `lib/report_telemetry.py`: `_git_commit_cache` consulta el commit una vez
    por sesión (el commit no cambia mientras la aplicación corre).
  - `lib/startup_timing.py` + `packagemaker.py`: la ventana mide
    `ventana_paginas`, `ventana_tema` y `ventana_landing` con su propio reloj y
    `main()` los inyecta con `StartupTimeline.add()`. El total de «ventana»
    sigue siendo un solo tramo; el reporte de tirones gana el desglose que
    faltaba para señalar al culpable en Windows.
- **Medición (offscreen, mismo equipo).** Ventana 0,603 s → 0,475 s (−21 %);
  `idioma_ui` 0,210 s → 0,139 s (−34 %); total 0,759 s → 0,614 s. El tramo
  dominante restante es `ventana_tema` (0,234 s), que es el pulido de Qt y
  escala con la máquina.
- **Pruebas.** `tests/test_startup_hot_paths.py` (6 casos): aplanado único del
  catálogo, invalidación al recargarlo, lectura única del QSS con recarga al
  cambiar el fichero, un solo `git rev-parse` por sesión y presencia de los tres
  tramos internos. Cinco de los seis fallan con el código anterior. Suite
  completa: 1548 pasan, 1 omitida; `pyflakes` y `py_compile` limpios.
- **Estado:** **mitigado en parte**. Sin el desglose de Windows no se puede
  confirmar que los 10,32 s desaparezcan; el próximo reporte `StartupLag` ya
  trae los tres tramos. R-6d1e4a83 sigue en la cola.
- **Sin cambios de motor:** no toca compilación, empaquetado ni blindaje.
- **Bloqueado, sin cambio de código:** R-7e3a1b95 (el splash no aparece
  primero, issue #17). El orden ventana→splash está fijado por la coreografía
  aprobada de Q-032 y la traza offscreen no reproduce el fotograma intermedio;
  hace falta una captura del arranque en Windows.

## 2026-11-28 — octogésimo tercer ciclo

### Corregido — modo inmersivo: pantalla completa real, barra que entra y sale y icono de salida (R-4b8e2c76, issue #17)

Reportado por **JesusQuijada34** en el [issue #17](https://github.com/JesusQuijada34/packagemaker/issues/17):
«al ponerse en pantalla completa, el titlebar se supone que debe de salir desde
arriba cuando el cursor pasa por lo ultimo de arriba de la pantalla, aun asi no
aparece el icono de salir de pantalla completa, tambien, no se pone full screen
y deja un borde inferior intacto al tocar, haciendo que sea reaccionable la
barra de tareas».

- **Síntomas.** En el modo inmersivo (tres gestos sobre la titlebar) la barra
  desaparecía y no volvía nunca al tocar el borde superior; como el botón de
  salir vive dentro de la barra, el icono «Salir de pantalla completa» era
  inalcanzable; y la ventana dejaba una franja inferior con la barra de tareas
  activa.
- **Causa raíz (tres defectos en `lib/immersive_titlebar.py`).**
  1. El vigilante del borde superior era un filtro de eventos instalado en la
     ventana. En pantalla completa el puntero está sobre las páginas de
     contenido y Qt sólo entrega `MouseMove` pasivos al widget que tiene
     `WA_MouseTracking`, así que el filtro de la ventana nunca los veía
     (reproducido: un movimiento en el borde enviado al contenido no revelaba
     la barra; enviado a la ventana, sí).
  2. `conceal_titlebar()` existía pero no se llamaba desde ningún sitio: una
     barra revelada se quedaba fija, sin volver a ocultarse al bajar el cursor.
  3. `_ensure_maximized()` sólo maximizaba y `toggle_frameless_maximize()`
     ajusta la ventana al **área disponible**, que por definición excluye la
     barra de tareas. Medido con una pantalla de 800×800 y 60 px de barra:
     la ventana quedaba en 800×740.
- **Solución.**
  - La posición del puntero se consulta con un `QTimer` de 80 ms que sólo corre
    mientras el modo inmersivo está activo (`poll_pointer()`): revela la barra
    en la franja de 8 px del borde superior y la oculta cuando el cursor baja
    por debajo de ella. Sin sondeo continuo fuera del modo inmersivo.
  - Un evento `Leave` de la titlebar también la oculta (filtro que ya contaba
    los gestos).
  - Al entrar se guarda la geometría y se cubre `screen.geometry()` completo;
    al salir se vuelve al área disponible (o a la geometría previa si la
    ventana no estaba maximizada), de modo que el estado sigue siendo coherente
    con `_pm_maximized`.
  - `_slide()` detiene la animación anterior y descarta los finales obsoletos:
    revelar mientras se ocultaba dejaba que la animación vieja ocultara la
    barra recién mostrada.
- **Pruebas.** `tests/test_immersive_fullscreen.py` (10 casos): cobertura de la
  pantalla completa y vuelta al área disponible, revelado y ocultado por
  posición del puntero, ocultado al abandonar la barra, cancelación de la
  animación obsoleta y ciclo de vida del sondeo. Con el código anterior la
  ventana inmersiva quedaba en 800×740 y no existía sondeo del puntero.
- **Verificado** con la ventana real en offscreen: al entrar cubre la pantalla
  y oculta la barra, el borde superior la revela con el icono «Salir de pantalla
  completa» (34 px de alto), bajar el cursor la vuelve a ocultar y salir
  devuelve la ventana al área disponible con el sondeo detenido.
- **Sin cambios de motor:** sólo cambia la coreografía del modo inmersivo
  (ya aprobada en Q-008/F-004); no toca compilación, empaquetado, blindaje ni
  contenido de los paquetes.
- **Queda pendiente en el issue #17:** el orden del splash y el gesto de doble
  clic antes del tercero (R-6c2e4d91, pregunta **Q-038**); AIDE como chatbot se
  sigue en R-8f2e5b13 (issue #23).

## 2026-11-28 — octogésimo segundo ciclo

### Corregido — perfil duplicado y recuento de repositorios perdido (R-5e9c1d87, issue #24)

Reportado por **JesusQuijada34** en el [issue #24](https://github.com/JesusQuijada34/packagemaker/issues/24):
«está duplicado los apartados del perfil, aparece 2 veces el logo del perfil y
el botón de salir y nada está limpiado, y no aparecen cuántos repositorios en
total hay en el perfil usando conteo por api token».

- **Síntoma.** La página Perfil mostraba dos identidades (dos avatares y dos
  botones «Salir») y, tras reiniciar, el resumen decía 0 repositorios y la
  biografía salía vacía.
- **Causa raíz (dos defectos independientes).**
  1. `build_profile_page()` pasaba a `ProfilePage` la tarjeta compacta
     `GitHubProfileCard` del sidebar y la página, además, construía su propia
     identidad (`_build_identity()`), así que las dos se apilaban.
  2. `github_identity.save_profile()` guardaba login, nombre, avatar y correo,
     pero no `GitHubProfile.extras`; `load_profile()` lo devolvía vacío, de modo
     que `public_repos`, `followers`, `following` y `bio` se perdían en cuanto
     la página se refrescaba desde el almacén.
- **Solución.** La identidad vive sólo en la página: `ProfilePage` ya no acepta
  ni pinta la tarjeta compacta, `packagemaker.py` deja de construirla y
  `_refresh_github_card()` se limita a refrescar la página y la tarjeta de
  cuenta de Configuración. Los extras se guardan como `github_extras` en
  `data/pm.data` y `clear_identity()` los elimina con el resto de la sesión.
- **Pruebas.** `tests/test_profile_page.py`:
  `test_profile_extras_survive_the_store_round_trip`,
  `test_clear_identity_removes_the_saved_extras`,
  `test_profile_page_draws_a_single_identity_and_logout` y
  `test_window_profile_page_has_no_duplicate_account_card` (las dos últimas y
  la primera fallaban con el código anterior).
- **Verificado** con captura offscreen de la página con un perfil guardado: un
  solo avatar, un solo botón «Salir» y «7 repositorios · 12 seguidores · 3
  siguiendo» después de recargar desde el almacén.
- **Sin cambios de motor:** no se toca compilación, empaquetado, blindaje ni el
  contenido de los paquetes.

### Registrados — once reportes nuevos (issues #17–#27)

El propietario reportó desde la aplicación los issues #17 a #26 y la cuenta
externa JoseSuppini34 el #27. Todos quedan en `bugs.md` con su ID y su estado:

| Issue | ID | Tipo | Estado |
|---|---|---|---|
| #17 splash, titlebar y pantalla completa | R-7e3a1b95 | Bug | Pendiente |
| #18 el tema claro no se aplica al contenido | R-2f9b7c14 | Bug | Diagnosticado; alcance en Q-036 |
| #19 arranque con tirones (10,3 s en «ventana») | R-6d1e4a83 | Bug | Pendiente |
| #20 pestañas con color invertido por tema | R-4c8a2f61 | Mejora | Depende de Q-036 |
| #21 borde del sidebar | R-9b5d3e72 | Bug | Pendiente |
| #22 más temas de ayuda | R-1a7c6d94 | Mejora | Pendiente |
| #23 AIDE como chatbot | R-8f2e5b13 | Mejora | Pendiente |
| #25 instancia única | R-3d6a8f25 | Mejora | Pendiente |
| #26 método de compilación de la 3.2.6 | R-7c4b9e36 | Cambio de engine | **Q-037** |
| #27 README con capturas e instalación | R-0b8d2c47 | Documentación | Espera revisión del propietario |

El #18 se diagnosticó con evidencia: `system_theme_mode()` devuelve `light` y
el sidebar resuelve su blanco translúcido, pero el `QStackedWidget` del
contenido conserva `CONTENT_BG` oscuro (`packagemaker_008`) y ~40 estilos de
página llevan `color:white`; invertir sólo la superficie deja los títulos
invisibles. El alcance se pregunta en **Q-036** en lugar de cambiarlo a ciegas.
El #26 no se implementa: es un cambio de engine y queda en **Q-037** a la espera
de la marca `[x] SÍ` del propietario.

## 2026-11-28 — octogésimo primer ciclo

### Aplicado — los campos de AIDE se configuran en Configuración (Q-029 / R-2a8d4b73, issue #14)

Aprobación del propietario en `CONFIRM.MD` (commit `73dcdcd`, autoría
verificada con la API de GitHub), que pedía en el issue #14 un asistente «con un
backend/API/servidor y puerto configurables desde Configuración». El asistente
ya existía desde el ciclo 56 (dos proveedores, clave propia y contexto
saneado); lo que faltaba era exponer sus campos en Configuración.

- **Qué cambia.** Nueva tarjeta **Configuración → AIDE** entre Privacidad y
  Extensiones, con proveedor (GitHub Copilot o endpoint compatible con OpenAI),
  URL del endpoint, modelo, clave de API y la casilla de adjuntar contexto del
  proyecto. La página AIDE conserva sus campos y ambos editores escriben en el
  mismo almacén (`aide_backend.save_settings` → `data/pm.data`), de modo que no
  hay dos fuentes de verdad: la tarjeta avisa con `aideSettingsChanged` y la
  página se refresca con `AidePage.refresh_settings()`.
- **La clave nunca vuelve al widget.** Ni la tarjeta ni la página reescriben la
  clave guardada; el campo queda vacío y su marcador dice «Clave guardada;
  escriba otra para cambiarla». Al escribir una nueva se guarda y se limpia el
  campo, igual que ya hacía la página.
- **Idiomas.** Claves nuevas `config.section_aide*`, `config.aide_*` y
  `aide.api_key_saved` en los 14 catálogos, con traducciones curadas en el
  módulo nuevo `tools/translations_aide.py` (el generador las aplica como las de
  `translations_updates`).
- **Pruebas.** `tests/test_aide_settings_card.py` (9): la tarjeta existe y está
  en su sitio, guarda endpoint, clave, proveedor y contexto, emite la señal, la
  página recoge lo guardado sin copiar la clave y la retraducción mantiene los
  textos.
- **Verificado** en la ventana real (offscreen): «Configuración → AIDE» muestra
  proveedor, URL, modelo, clave y casilla; en inglés el título, las etiquetas y
  el proveedor cambian sin reiniciar.
- **Sin cambios de motor:** no se toca compilación, empaquetado, blindaje ni el
  contenido de los paquetes, y no se envía nada a la red sin configuración.

### Corregido — el subtítulo de la barra mostraba el Markdown de los catálogos (R-8b5c1d47)

Bug encontrado en la auditoría visual de este ciclo. No hay reporte externo.

- **Síntoma.** La descripción bajo el título de la página de creación se leía
  «metadatos para el ecosistema **Influent OS** de forma guiada», con los
  asteriscos a la vista; Construir Paquete mostraba además `` `.iflapp` `` con
  las comillas invertidas. El resto de la interfaz no usa Markdown.
- **Causa raíz.** Los catálogos de idioma guardan las descripciones del sidebar
  (`sidebar_desc.0`, `.1`, `.5`) con Markdown en línea, y
  `set_action_bar_subtitle()` las pasaba tal cual a un `QLabel`, que no
  interpreta Markdown.
- **Solución.** `lib/page_action_bar.inline_markup()` escapa el texto (los
  catálogos no son HTML) y convierte `**negrita**` en `<b>` y `` `código` `` en
  un tramo monoespaciado; el `QLabel` lo dibuja como texto enriquecido. El texto
  sin marcas sale idéntico.
- **Pruebas.** `tests/test_activity_bar_and_subtitle.py::test_subtitle_renders_the_catalog_markdown`
  y `::test_subtitle_escapes_html_and_leaves_plain_text_alone` (la primera falla
  con el código anterior).
- **Verificado** con captura offscreen de la página de creación: «Influent OS»
  sale en negrita y no queda ningún asterisco ni comilla invertida en los
  subtítulos de las cinco páginas.
- **Sin cambios de motor:** sólo cambia cómo se dibuja un texto ya existente.

## 2026-11-28 — octogésimo ciclo

### Corregido — la vigilancia de parches sólo consultaba al arrancar (R-4a9d1c63)

Bug encontrado en la auditoría interna de este ciclo, sobre la primera etapa de
Q-013 entregada en el ciclo 79. No hay reporte externo.

- **Síntoma.** La promesa del ajuste es avisar «en segundo plano» de commits y
  parches nuevos, y el intervalo declarado son 6 horas. En la práctica la
  consulta ocurría **una sola vez**, al construir la ventana; después sólo se
  repetía si el usuario pulsaba «Comprobar ahora». Una ventana abierta todo el
  día nunca volvía a mirar el repositorio.
- **Causa raíz.** `_start_patch_watch()` tenía exactamente dos llamadas —
  `PackageTodoGUI.__init__` y `_check_patches_now()`— y no existía ningún
  `QTimer` que la repitiese, así que `should_check()` y
  `DEFAULT_INTERVAL_HOURS = 6` sólo se evaluaban al arrancar.
- **Solución.** `lib/patch_watch.py` expone `CHECK_TICK_SECONDS = 600` (cada
  cuánto reconsulta la ventana, distinto del intervalo de 6 h) y
  `PackageTodoGUI._install_patch_timer()` crea un `QTimer` hijo de la ventana
  que llama a `_start_patch_watch()` en cada tick. Ese método sigue aplicando
  el ajuste del usuario, el modo red «uso medido» y el intervalo de 6 h, y no
  abre un segundo hilo si el anterior sigue vivo: el temporizador no cambia
  cuándo se consulta, sólo asegura que se vuelva a evaluar.
- **Pruebas.** `tests/test_patch_watch.py::StateTests::test_tick_is_shorter_than_the_check_interval`
  y `tests/test_patch_watch_ui.py::test_watch_rechecks_on_a_timer_without_user_action`
  (las dos fallan antes del arreglo).
- **Verificado** en la ventana real (offscreen): `_patch_timer` activo con
  `600000` ms; con `last_check` de hace 7 h el tick produce una consulta; con
  el ajuste «Avisar de parches y commits nuevos» apagado no consulta.
- **Sin cambios de motor:** no se toca la ley de nombres, el formato `.iflapp`,
  las plantillas ni el contenido de los paquetes, y no se descarga nada.

### Aplicado — el splash vive dentro de la ventana principal, estilo UWP (Q-032 / R-5c9a3e17, issue #15)

Aprobación del propietario en `CONFIRM.MD` (commit `0addecb`, autoría
verificada con la API de GitHub), que pedía en el issue #15 «un uwp tiene su
splash dentro de la misma ventana y detras de el dibuja la interfaz y luego
corre todo normal». El splash deja de ser una ventana propia a pantalla
completa y pasa a ser un overlay hijo de la ventana principal.

- **`lib/splash_window.py`.** `IntegratedSplash` gana el modo overlay: con
  padre **no** es ventana (ni `FramelessWindowHint` ni `WindowStaysOnTopHint`)
  y es **opaco** —sin `WA_TranslucentBackground`, que en Windows creaba
  ventanas nativas auxiliares y anulaba el fondo QSS—, con
  `WA_StyledBackground` en el overlay y en su contenedor. Cubre el rectángulo
  del anfitrión y sigue sus redimensionados con un filtro de eventos (el
  contenedor se sincroniza también al cambiar la geometría porque un widget
  oculto no recibe `resizeEvent` hasta mostrarse).
- **Fundido correcto en un hijo.** `windowOpacity` no tiene efecto sobre un
  widget hijo, así que el desvanecido va por un `QGraphicsOpacityEffect`
  animado sobre la propiedad `opacity`; el cierre ya no llama a `destroy()`
  sobre un hijo —borraba el objeto C++ y el siguiente acceso lanzaba
  `RuntimeError: wrapped C/C++ object of type IntegratedSplash has been
  deleted`—, sólo oculta, retira el efecto y encola `deleteLater()`.
- **`packagemaker.py` (`main`).** La verificación de errores internos pasa a
  ejecutarse **antes** de crear la ventana, de modo que un fallo de arranque se
  reporta sin dejar un marco vacío (el riesgo que advertía la ficha). Después
  se construye `PackageTodoGUI`, se crea el splash como hijo de
  `main_window.content_container` y se muestra la ventana; el primer fotograma
  ya trae el marco y el tamaño finales, la interfaz queda detrás y la cortina
  se retira sin abrir ni cerrar ninguna ventana adicional. La titlebar queda
  visible. El modo de nivel superior se conserva para el splash suelto del
  `updater.py`.
- **Pacing intacto (Q-027).** `SplashWaiter` sigue retrasando el cierre hasta
  el mínimo calculado y el reporte de tirones se encola igual que antes.
- **Verificación.** Captura offscreen de la ventana real: el centro del área de
  contenido sale con el acento exacto `(0, 120, 212)` y la titlebar conserva su
  propio píxel, es decir, el splash no tapa el marco. Arranque real por
  subproceso: una sola ventana, splash hijo de `content_container`, visible al
  mostrarse y salida 0.
- **Pruebas.** `tests/test_splash_top_level.py` reescrito (13 casos): overlay
  hijo opaco, geometría y redimensionado, orden z, fundido por efecto gráfico,
  cierre sin destruir el objeto, modo de nivel superior intacto y coreografía
  de `main` (incluido que el error de arranque se reporte antes de crear la
  ventana). Suite completa en verde y `pyflakes` limpio.
- **Sin cambios de motor:** no se toca compilación, empaquetado ni blindaje.
- **Riesgo residual declarado.** La ventana se construye entera antes de su
  primer `show` (0,44 s medidos en offscreen; más en un equipo lento), así que
  durante esa construcción no hay ningún fotograma visible: el primer
  fotograma de la ventana ya trae el splash, que es lo que pide el patrón UWP,
  pero no hay realimentación visual antes de que la ventana exista. Separar la
  construcción en armazón y contenido —mostrar el armazón con el splash y
  construir el contenido detrás— es el siguiente paso si el retardo se nota en
  Windows; exige su propio ciclo por el riesgo que tiene en el arranque.

## 2026-11-27 — septuagésimo noveno ciclo

### Aplicado en parte — vigilancia de parches y commits nuevos (Q-013 / F-006, etapa 1)

Aprobación Q-013 del propietario, que pidió en su último reporte que
«updater.py notificara en segundo plano estando compilado o no sobre nuevos
commits y parches de seguridad». Esta etapa es **sólo de lectura**: avisa, no
descarga, no compila y no reemplaza ningún archivo.

- **`lib/patch_watch.py` (nuevo, sólo biblioteca estándar).**
  `fetch_latest_commit()` hace un `GET` anónimo a
  `api.github.com/repos/JesusQuijada34/packagemaker/commits/main` —sin token y
  sin datos del usuario— y `check_for_patch()` devuelve uno de seis estados:
  `up_to_date`, `available`, `unknown` (no se pudo determinar el commit local),
  `offline`, `metered` y `disabled`. `local_commit()` usa la marca
  `applied_commit` de `data/patch_state.json` y, si no existe, lee `HEAD` de
  `.git` sin lanzar `git` (referencia suelta, `packed-refs` y HEAD separado).
  El estado se escribe tolerando una instalación de sólo lectura.
- **Sin bloquear la interfaz.** La consulta corre en un hilo daemon y el
  resultado vuelve por la señal `patchChecked` (conexión en cola). Un fallo de
  red, un `HTTPError` o una respuesta ilegible se convierten en `offline`: la
  interfaz nunca recibe una excepción. Se comprueba al arrancar cada 6 horas,
  se salta en modo red «uso medido» y se apaga con `PM_PATCH_CHECK=0`.
- **Configuración → Notificaciones.** Casilla «Avisar de parches y commits
  nuevos» (`patch_check_enabled`, activada por defecto), botón «Comprobar
  ahora» y una línea con el resultado. El aviso también aparece en la barra de
  estado y, cuando hay parche, como notificación nativa si el usuario las tiene
  activas. El estado se recompone al cambiar de idioma.
- **Traducciones.** Diez claves nuevas (`config.patch_check`,
  `config.patch_check_hint` y `updates.*`) en los 14 catálogos, con
  `tools/translations_updates.py` y el generador `tools/generate_lang_files.py`
  actualizados.
- **Privacidad.** `docs/privacy.md` documenta la consulta: un `GET` a
  `api.github.com`, sin token, sin datos del proyecto y sin nada del usuario, y
  cómo desactivarla.
- **Pruebas.** `tests/test_patch_watch.py` (21, sin red: `opener` falso) y
  `tests/test_patch_watch_ui.py` (9, ventana real con la consulta sustituida).
  `tests/conftest.py` apaga la vigilancia para toda la suite, así que ninguna
  prueba sale del equipo.
- **Verificado** con la consulta real: el commit local (`52e9c89`) coincide con
  el último de `main`, estado `up_to_date`, y el estado queda en
  `data/patch_state.json` (ignorado por git).
- **Pendiente (etapa 2).** Descargar y aplicar el parche con verificación de
  integridad y reinicio controlado, y marcar el commit en los paquetes
  compilados para que también ellos puedan comparar. Forma parte de F-006, ya
  confirmada: no requiere una aprobación nueva.
- **Sin cambios de motor en compilación, empaquetado ni blindaje:** no se toca
  la ley de nombres, el formato `.iflapp` ni el contenido de los paquetes.

### Documentación — la cola de trabajo queda al día

- **Q-029 (AIDE como chatbot, issue #14)** figuraba como pendiente, pero el
  asistente ya existe desde el ciclo 56: dos proveedores (Copilot y endpoint
  compatible con OpenAI), clave propia, contexto saneado y respuesta desde un
  hilo daemon. Sólo falta trasladar los campos del endpoint a Configuración;
  se anota así en `bugs.md` y `CONFIRM.MD` en vez de darla por implementada.
- **Q-014 (eventos y temas de temporada)** está aprobada, pero el propietario
  la aplaza en `bugs.txt` hasta tener «un release estable funcionando» sin
  reportes. Se deja constancia y no se implementa.
- Se corrige el recuento de la cola (`bugs.md` decía 11 entradas y la tabla
  suma 10).

### Verificación

- Suite completa: **1511 pruebas pasan**, 1 omitida y 64 subtests
  (`QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`, 240 s).
- `python -m pyflakes` limpio en todo el árbol; `python -m py_compile` sin
  errores.
- Consulta real contra GitHub: `up_to_date` con el commit `52e9c89`.
- Sin cambios de comportamiento del engine: no se toca la ley de nombres, el
  formato `.iflapp`, las plantillas ni el contenido de los paquetes.

## 2026-11-27 — septuagésimo octavo ciclo

### Aplicado — perfil de GitHub como extensión y orden del sidebar (Q-030 / R-6f1c8e35)

Aprobación Q-030 del issue #14 (JesusQuijada34): la tarjeta de cuenta dejó de
ocupar el hueco entre MoonFix y las herramientas, el perfil pasa a ser una
extensión propia y su inicio de sesión se traslada a Configuración.

- **Orden del sidebar:** las extensiones (`section: tools`) van justo debajo de
  las páginas de trabajo y antes del hueco elástico; «Acerca de» sigue al pie.
  La tarjeta de identidad ya no se inserta en el sidebar, así que la fila queda
  create, build, config, moonfix, report, help, aide, **perfil**, about.
- **Página nueva `lib/profile_page.py`:** barra de acciones propia con
  «Actualizar», tarjeta de identidad (avatar de 72 px, nombre, `@login`,
  descripción, repositorios/seguidores/seguidos), la tarjeta de cuenta existente
  y la lista de repositorios con botón «Abrir» por cada uno. Estado de invitado
  con el botón de acceso cuando no hay sesión.
- **Sin bloquear la interfaz:** los repositorios se piden en un `QThread` al
  entrar por primera vez en la página o al pulsar «Actualizar»; la barra de
  acciones muestra su marquee mientras dura la petición y los errores se
  escriben en la propia tarjeta, no en un diálogo modal.
- **Identidad:** `github_identity.fetch_repositories()` usa `/user/repos` con
  token (incluye los privados) y `/users/<login>/repos` sin él, y devuelve sólo
  los campos que pinta el perfil (nombre, descripción, URL, lenguaje, privado y
  fecha). `fetch_profile()` guarda `bio`, `public_repos`, `followers` y
  `following` en `GitHubProfile.extras`.
- **Configuración → Cuenta:** tarjeta nueva con el estado de la sesión
  («Conectado como @login» o «Sin sesión»), inicio y cierre de sesión delegados
  al anfitrión y el aviso de que el perfil completo está en la extensión.
  `_refresh_github_card()` refresca a la vez la tarjeta, la página y la tarjeta
  de Configuración, así que iniciar o cerrar sesión se ve en los tres sitios.
- **Navegación:** el botón «ver perfil» de la tarjeta abre la página Perfil (con
  el diálogo clásico como respaldo si la extensión no está cargada).
- **Traducciones:** claves `sidebar.profile`, `sidebar_desc.9`, `profile.*` y
  `config.section_account*`/`config.account_*` en los 14 catálogos de `lang/` y
  en `tools/translations_curated.py`. `config.section_account` y
  `profile.repositories` se añaden a los cognados aceptados de
  `tests/test_i18n_curated.py` («Account» en italiano y neerlandés,
  «Repositories» en neerlandés).
- **Pruebas:** `tests/test_profile_page.py` (endpoint con y sin token, mapeo de
  campos, sesión ausente, carga real del perfil, invitado, pintado de perfil y
  repositorios, error de red, hilo de descarga, retraducción, manifiesto de la
  extensión, orden del sidebar y construcción de la ventana con la tarjeta de
  cuenta). Se actualizan las listas de ids del sidebar en
  `tests/test_addons_engine.py`, `tests/test_addons_install.py`,
  `tests/test_auto_author_and_sidebar.py` y la comprobación del modo contraído
  en `tests/test_design_system_phase3.py`.
- **Verificación:** suite completa en verde (1481 pruebas, 1 omitida, 64
  subtests) y `pyflakes` limpio. Ventana real (offscreen): el sidebar queda
  create, build, config, moonfix, report, help, aide, perfil, about, la tarjeta
  de cuenta cuelga de la página Perfil y Configuración lista las tarjetas
  general, cuenta, idioma, apariencia, notificaciones, tipografías, red,
  privacidad, extensiones y restablecer.
- **Sin cambios de motor:** no se toca compilación, empaquetado ni blindaje.

## 2026-11-27 — septuagésimo séptimo ciclo

### Aplicado — instalar extensiones `.yaml` desde Configuración (Q-022 / R-2c8d4f71)

Segunda mitad de la aprobación Q-022 del issue #11 («las extensiones del
sidebar pueden ir por sistema en `lib/addons/`» y poder instalarlas desde la
aplicación). La primera mitad (manifiestos en `lib/addons/`) se aplicó en el
ciclo 76.

- **Motor:** nuevos `USER_ADDONS_DIR`, `user_addons_dir()`, `all_addons_dirs()`,
  `installed_addons()` e `install_addon()` en `lib/addons_engine.py`. El
  directorio de usuario (`data/addons/`, o `PM_USER_ADDONS_DIR`) se carga
  **después** de `lib/addons/` y de `addons/`, así que una extensión instalada
  nunca suplanta una página base.
- **Validación previa:** `install_addon()` reutiliza `parse_manifest()` —la
  misma puerta que el cargador— y además rechaza los ids de addons incluidos,
  los manifiestos desactivados (`enabled: false`), un `builder` que el
  anfitrión no tenga y los manifiestos con `plugin` suelto: ese `.py` viajaría
  junto al YAML y se ejecutaría al arrancar, que es el alcance de Q-031
  (extensiones empaquetadas con lista de confianza y firma). `class` debe ser
  `modulo:Clase` y no se importa durante la validación.
- **Copia atómica:** se escribe un temporal en el directorio destino y se
  sustituye con `os.replace()`; un fallo deja intacto el manifiesto anterior y
  no quedan ficheros temporales.
- **Interfaz:** nueva tarjeta **Configuración → Extensiones** con el botón
  «Instalar extensión…», la lista de extensiones instaladas, el resultado de la
  operación y un aviso sobre las extensiones con `class`. La tarjeta se
  retraduce al cambiar de idioma.
- **Consumidores:** `packagemaker.py` (`ADDONS_DIRS = all_addons_dirs()`) y el
  CLI `--list-addons` cargan también `data/addons/`.
- **Traducciones:** claves `config.section_addons`, `config.section_addons_hint`
  y `config.addons_install/installed/none/ok/error/warning` en los 14 catálogos
  de `lang/` y en `tools/translations_curated.py`.
- **Pruebas:** `tests/test_addons_install.py` (copia válida, sin temporales,
  reinstalación, ids incluidos, `builder` inexistente, `class`, `plugin`,
  desactivado, YAML inválido, extensión distinta de `.yaml`, directorio de
  usuario y respaldo integrado) y `tests/test_addons_settings_ui.py` (tarjeta
  registrada, instalación correcta, error visible sin copiar y cancelación).
- **Verificación:** la ventana real (offscreen) arranca con el sidebar
  create, build, config, moonfix, report, help, aide, extra, about y la tarjeta
  muestra «Instaladas: extra»; `--list-addons` sigue listando los 8 addons
  incluidos.
- **Reporte:** JesusQuijada34 (issue #11). Sin cambios de comportamiento del
  engine, del formato `.iflapp` ni del nombre canónico.

### Suite

1466 pasan, 1 omitida, 64 subtests; `pyflakes` limpio. No se prepara
release: siguen pendientes los cambios de engine aprobados y R-7f2b9c41
espera la decisión de Q-034.

## 2026-11-27 — septuagésimo sexto ciclo

### Aplicado en parte — addons en `lib/addons/` (Q-022 / R-2c8d4f71)

Los manifiestos del sidebar se trasladan de `addons/` (raíz) a `lib/addons/`,
la ubicación que pidió el propietario en el issue #11 («las extensiones del
sidebar pueden ir por sistema en `lib/addons/`»), conservando `addons/` como
ruta de compatibilidad.

- **Resolución:** nuevos `SHIPPED_ADDONS_DIR`, `LEGACY_ADDONS_DIR`,
  `shipped_addons_dirs()` y `load_addons_from_dirs()` en
  `lib/addons_engine.py`. Se combinan los directorios existentes; el primero
  gana por `id`, así que `lib/addons/` manda y `addons/` sólo aporta lo que
  falte (bundles antiguos). Si no hay ninguno, se mantiene el respaldo
  integrado `DEFAULT_ADDONS`.
- **Consumidores:** `packagemaker.py` (`ADDONS_DIRS` +
  `load_addons_from_dirs`) y el CLI `--list-addons` usan el resolutor; la
  ayuda del CLI apunta a `lib/addons/*.yaml`.
- **Pruebas:** `tests/test_addons_engine.py` valida la nueva ubicación y añade
  `ShippedDirsTest` (precedencia entre directorios, sin ids duplicados,
  directorios ausentes ignorados y respaldo integrado);
  `tests/test_help_page.py` lee de `lib/addons/`.
- **Pendiente:** instalar un addon `.yaml` desde Configuración con validación
  previa (segunda mitad de Q-022). Requiere UI nueva y claves en los 14
  catálogos de `lang/`; se hará en un ciclo propio para no mezclar el cambio
  de rutas con una función de interfaz.
- **Reporte:** JesusQuijada34 (issue #11). Sin cambios de comportamiento del
  engine ni del formato de paquetes.

### Suite

1444 pasan, 2 omitidas, 64 subtests; `pyflakes` limpio. No se prepara release:
siguen pendientes los cambios de engine aprobados y R-7f2b9c41 espera Q-034.

## 2026-11-27 — septuagésimo quinto ciclo

### Corregido — el sidebar nunca pintaba su fondo QSS (R-8f4b2d61)

Encontrado por la auditoría interna al aplicar **Q-026** (R-5a7d2f16). El
sidebar se creaba con `WA_TranslucentBackground`, que activa
`WA_NoSystemBackground` y **anula el fondo QSS** del widget: la regla
`QWidget#NavigationSidebar { background: … }` se aplicaba pero no se pintaba,
así que el panel quedaba transparente y el blanco translúcido que pidió el
propietario en el issue #11 nunca llegaba a verse.

- **Tokens:** `SIDEBAR_BG` pasa a `rgba(28, 28, 30, 0.45)` y se añade
  `SIDEBAR_BG_LIGHT = "rgba(255, 255, 255, 0.45)"` (alfa dentro del 0,3–0,5
  pedido). El sidebar invierte su color con el tema.
- **QSS:** los roles `sidebar-light` y `sidebar-frame-light` de
  `source/qss/qwidget.qss` usan `__SIDEBAR_BG_LIGHT__` en vez del literal
  `rgba(242,242,247,.9)`; `sidebar_qss()`, `sidebar_stylesheet()` y `applyget()`
  resuelven el token por tema.
- **Widget:** el sidebar se construye con `WA_StyledBackground` y sin
  `WA_TranslucentBackground`; la transparencia la aporta el alfa del token.
- **Verificación:** capturas offscreen: sidebar `(255,255,255,α)` en tema claro
  y `(29,29,29,α)` en oscuro, con el texto gris legible. El panel de páginas
  sigue oscuro y su texto no cambia (ver más abajo).
- **Pruebas:** `tests/test_theme_surfaces.py` (6 casos: alfa pedido, inversión
  por tema, QSS sin literal claro, `applyget` por tema, guarda contra
  `WA_TranslucentBackground` y pintado real del sidebar en ambos temas).
- **Reporte:** auditoría interna de mantenimiento (ciclo 75); no hay reporte
  externo.

### Aplicado en parte — sidebar translúcido de Q-026 (R-5a7d2f16)

La mitad del sidebar de **Q-026** queda implementada con el arreglo anterior.
La otra mitad —invertir la superficie de las pestañas y pasar su texto a gris
claro/oscuro— **no se aplica todavía**: las páginas llevan ~40 estilos con
`color:white` en `lib/fluent_theme.py`, así que una superficie clara deja el
título, las etiquetas y la descripción invisibles (comprobado con una captura
offscreen). El alcance se pregunta en **Q-036** de `CONFIRM.MD`.

### Suite

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: **1441 pasan**,
  1 omitida, 64 subtests.
- `python -m pyflakes $(git ls-files '*.py')`: limpio.
- `python -m py_compile $(git ls-files '*.py')`: correcto.
- Commit del código: `804c50c`.

## 2026-11-27 — septuagésimo cuarto ciclo

### Implementado — página de ayuda global con buscador (R-7b3e9a52 / Q-021)

Solicitado por JesusQuijada34 (issue #11, 2026-11-25): «un apartado de ayuda
relacionado con toda la app», no una ayuda por página. Aprobado como **Q-021**
(commit `73dcdcd`, autoría verificada). Prioridad media; es una página nueva y
no toca el comportamiento del engine.

- **Qué se añade:** el addon `help` (`addons/help.yaml`, sección `tools`,
  `order: 15`) coloca «Ayuda» en el sidebar entre Reportes y AIDE. La página
  (`lib/help_page.py`) tiene barra de acciones propia, buscador y cuatro temas
  —crear, compilar, blindar y reportar— con el texto real de cada área.
- **Buscador:** filtra en vivo por título y cuerpo, sin distinguir mayúsculas;
  cuando no queda ningún tema muestra un aviso en vez de una página vacía.
- **Textos:** `help.intro`, `help.search_placeholder`, `help.empty` y
  `help.topics.<tema>.{title,body}` en los **14** catálogos de `lang/`, más
  `sidebar.help` y `sidebar_desc.8`. `retranslate()` reaplica todo al cambiar
  de idioma desde `apply_ui_language()`.
- **Icono:** `help` en `lib/app_icons.py` (mismo gris de sidebar que el resto)
  y en `TAB_ICON_KEYS`.
- **Respaldo:** `DEFAULT_ADDONS` de `lib/addons_engine.py` incluye el addon, de
  modo que un bundle sin `addons/` sigue abriendo con la página.
- **Verificación:** ventana real en offscreen: sidebar `create, build, config,
  moonfix, report, help, aide, about`, subtítulo tomado del manifiesto y la
  búsqueda «upx» deja sólo el tema de blindaje.
- **Pruebas:** `tests/test_help_page.py` (manifiesto, icono, claves en los 14
  catálogos, temas, filtro, estado vacío y retraducción). Se actualizan las
  listas de addons de `tests/test_addons_engine.py` y
  `tests/test_auto_author_and_sidebar.py`.
- **Suite:** 1435 pasan, 1 omitida, 64 subtests; `pyflakes` limpio.

## 2026-11-27 — septuagésimo tercer ciclo

### Implementado — duración mínima del splash y reporte de tirones del arranque (R-7b2c9e51 / Q-027)

Reportado por JesusQuijada34 (issue #13, 2026-11-26): «se abren primero 5
ventanas gui python vacías y pequeñas» y tirones al arrancar. Las ventanas
vacías ya se corrigieron en R-6c4d1f87; esta entrega cubre lo que faltaba:
que el splash no se retire hasta que la interfaz esté dibujada y que los
tirones reales se reporten con datos. Prioridad alta; aprobado como **Q-027**
(commit `73dcdcd`, nota «perfecto»).

- **Comportamiento anterior:** el splash se cerraba en cuanto la compuerta de
  sesión decidía, sin espera mínima, y no se medía ninguna fase del arranque.
  Un equipo lento veía el primer fotograma de la interfaz a medio pintar y no
  quedaba rastro de qué había tardado.
- **Solución** (`lib/startup_timing.py`, nuevo; sin Qt):
  - `minimum_splash_seconds()` parte de **5 s** y suma hasta **1 s** según los
    puntos de rendimiento (`performance_points()`: uno por cada 4 GB de RAM y
    uno por cada 4 núcleos, con tope de 8), redondeado a múltiplos de 0,25 s.
    En este equipo (16 GB, 4 núcleos) da **5,50 s**.
  - `StartupTimeline` mide cada tramo del arranque (`estilos`, `fuente`,
    `idioma`, `splash_visible`, `verificacion`, `ventana`, `idioma_ui`, `show`,
    `compuerta`) y sólo cuenta hasta la decisión de la compuerta: la espera
    deliberada del splash no se confunde con un tirón.
  - `SplashWaiter` retrasa el cierre con `QTimer.singleShot` (sin bloquear el
    bucle de eventos) y guarda `ready_seconds`, el tiempo real de arranque.
    Sin planificador, o con mínimo 0, cierra de inmediato.
  - `startup_lag_report()` arma la entrada `StartupLag` si una fase supera
    **0,5 s** o si la interfaz no estuvo lista dentro del mínimo. El cuerpo
    lleva las fases más lentas, el mínimo esperado, el tiempo real y los
    errores restantes del arranque.
- **Cableado** (`packagemaker.py`): marcas de tiempo en el arranque de la GUI y
  `close_splash()` pasa por `SplashWaiter`; al cerrar, `report_startup_lags()`
  encola el reporte **sólo** si el envío automático está activo (mismo ajuste
  que la captura de fallos) y no repite una huella ya enviada o en cola. La
  entrada se reintenta desde la página de Reportes, nunca se envía durante el
  arranque.
- **Desarrollo y pruebas:** `PM_SPLASH_MIN_SECONDS` acorta o anula la espera.
- **Verificación real:** arranque completo en offscreen con la instrumentación
  activa: mínimo calculado **5,50 s**, `splash.finish()` a los **5,61 s** y
  cola de reportes vacía (arranque sano). Forzando `PM_SPLASH_MIN_SECONDS=0.05`
  aparece en la cola la entrada `[auto] Arranque lento…` con
  `Interfaz lista en: 0,59 s` y las fases medidas (`ventana` 0,37 s,
  `idioma_ui` 0,17 s).
- **Pruebas nuevas:** `tests/test_startup_timing.py` (30 casos): puntos de
  rendimiento, mínimo acotado y redondeado, sobrescritura por entorno,
  cronómetro por fases, compuerta temporal (no cierra antes del mínimo, cierra
  al cumplirlo, cierre inmediato sin planificador), contenido y huella del
  reporte, opt-in desactivado, deduplicación, y que el splash real no se cierra
  antes del mínimo con un `QTimer` de verdad.
- **Riesgo:** el arranque tarda al menos 5 s incluso en equipos rápidos, como
  pidió el propietario. R-7b2c9e51 queda en observación.

## 2026-11-27 — septuagésimo segundo ciclo

### Implementado — compilación en un entorno aislado por proyecto (R-4d9e2b61 / Q-019)

Reportado por JesusQuijada34 (`bugs.txt`, commit `bba72d6`, 2026-11-25): «nada
tiene el entorno aislado». Prioridad alta; aprobado como **Q-019** (commit
`73dcdcd`) con la instrucción de añadir un interruptor **Red** en Configuración.

- **Comportamiento anterior:** el build ejecutaba Nuitka o PyInstaller
  «embebidos» dentro del propio proceso de PackageMaker, con los módulos del
  intérprete anfitrión. El registro decía «embebido» y el proyecto no tenía
  entorno propio, así que una dependencia distinta a la del sistema no se podía
  compilar.
- **Solución** (`lib/blindcubeEngine/build_sandbox.py`, nuevo):
  - `plan_sandbox()` describe el entorno:
    `<proyecto>/build/pm-sandbox/<backend>/venv`. Vive bajo `build/`, que el
    empaquetado ya excluye, así que nunca entra en el `.iflapp`.
  - `BuildSandbox.prepare()` crea el venv con el intérprete del sistema,
    instala las dependencias del proyecto (`requirements.txt`) y las del
    backend (`nuitka`, `ordered-set`, `zstandard`; `pyinstaller`), deja una
    marca con el conjunto instalado para no repetir la descarga y comprueba que
    el backend se importa **dentro** del entorno.
  - `BuildSandbox.compile()` ejecuta `python -m nuitka` o
    `python -m PyInstaller` como subproceso en ese intérprete y devuelve el
    binario, que `_compile_binary` copia a `dist` como antes.
  - `wrap_backend()` envuelve el backend resuelto (`IsolatedBackend`) y lo usan
    `FlangCompiler._ensure_compiler()` y `iflapp_ide.compile_project()`. Si el
    venv no se puede crear, `pip` falla o la compilación aislada devuelve error,
    se registra el motivo y se reintenta con el backend embebido: el build
    nunca se queda sin salida.
  - El plugin `pyqt6` de Nuitka sólo se pide si el venv declara PyQt6 entre sus
    requisitos (el constructor embebido lo decidía por el entorno del proceso,
    lo que abortaba la compilación en un venv sin Qt).
  - Si Nuitka aborta por falta de `patchelf` en `--onefile` (Linux), el error
    incluye la indicación `sudo apt install patchelf`.
- **Interruptor Red (nota del propietario en Q-019):** nueva tarjeta
  **Configuración → Red**, con la preferencia `network_mode` en `data/pm.data`:
  - *Sin restricción*: entorno aislado por proyecto (valor por defecto).
  - *Uso medido*: no descarga nada; compila con el backend embebido y avisa de
    que hace falta Python instalado en el sistema y de que, sin conexión, las
    dependencias deben estar ya instaladas.
  Traducida en los 14 catálogos de `lang/`.
- **Pruebas:** `tests/test_build_sandbox.py` (18 casos: plan, modo de red,
  preparación con `runner` falso, reutilización de la marca, filtrado del plugin
  Qt, argumentos de PyInstaller, caída al backend embebido y envoltura desde
  `FlangCompiler`) y cuatro casos nuevos en
  `tests/test_settings_navigation_bar.py` (tarjeta Red, guardado en `pm.data` y
  retraducción). `tests/conftest.py` desactiva el aislamiento durante la suite
  (`PM_BUILD_ISOLATION=0`) para no crear venvs reales en cada build de prueba.
- **Verificación real:** dos builds completos con el sandbox de verdad en esta
  máquina — PyInstaller (10,9 s) y Nuitka (60,5 s) —; en ambos casos el binario
  producido se ejecutó y escribió su salida. Suite: 1398 pasan, 1 omitida, 64
  subtests; `pyflakes` y `py_compile` limpios.
- **Commit:** `fc24df3` en `main`.

## 2026-11-27 — septuagésimo primer ciclo

### Corregido — las cuatro ventanas del updater morían al construirse (R-6b4d2f81)

Encontrado por la auditoría interna de este ciclo al reproducir R-3a9c6e28; no
hay reporte externo. Prioridad alta: la actualización con interfaz nunca llegaba
a abrirse.

- **Síntoma:** al abrir la ventana del updater con PyQt6 instalado, el proceso
  moría en el constructor. Reproducción en offscreen:
  `AttributeError: type object 'Qt' has no attribute 'WindowFlags'`.
- **Causa raíz:** `lib/coreUpdater/windows.py` acumulaba cuatro usos de API que
  no existen:
  1. `Qt.WindowFlags(Qt.WindowType.Dialog | ...)`: en PyQt6 el tipo de las
     banderas es el propio `Qt.WindowType`; `Qt.WindowFlags` no existe.
  2. `CustomTitleBar(self, title=..., is_main=True)`: la clase de
     `leviathan_ui` (vendorizada y de PyPI) acepta
     `parent, title, icon, hide_max, back_callback`, no `is_main`.
  3. `self.title_bar.set_color(QColor(0,0,0,0))`: el método no existe; la
     propia titlebar ya nace con fondo transparente.
  4. `self.pbar.setValue(...)` sobre `LeviathanProgressBar`, que expone
     `value` como propiedad y no tiene `setValue`.
  Las cuatro ventanas (`ModernUpdaterWindow`, `IFLAPPInstallerWindow`,
  `LicenseTermsDialog` y `EXEInstallerWindow`) tenían los tres primeros
  defectos y las dos de instalación también el cuarto.
- **Solución** (`lib/coreUpdater/windows.py`):
  - las banderas se pasan directamente (`Qt.WindowType.Dialog |
    Qt.WindowType.FramelessWindowHint`);
  - `CustomTitleBar` se construye sólo con `parent` y `title`;
  - se retira la llamada a `set_color` y el import de `QColor`, ya sin uso;
  - se añade el parche de compatibilidad que ya usaba `packagemaker.py`:
    si `LeviathanProgressBar` no tiene `setValue`, se le asigna uno que
    escribe en la propiedad `value`.
- **Pruebas:** `tests/test_updater_windows_construct.py` construye las cuatro
  ventanas con Qt real en offscreen y comprueba que son frameless; los cuatro
  casos fallan con el código anterior.
- **Verificación:** 1376 pruebas pasan, 1 omitida, 64 subtests; `pyflakes` y
  `py_compile` limpios. Con Qt real la ventana del updater se muestra y vive en
  el hilo de la interfaz.
- **Commit:** `70cf903` en `main`.

### Corregido — el updater de plantilla crea la interfaz en el hilo principal (R-3a9c6e28)

Reportado por la auditoría interna del ciclo 70 (2026-11-27).

- **Síntoma:** en el modo vigilancia (`updater.py` sin argumentos) la
  `QApplication` y la ventana de instalación se construían dentro del hilo que
  consulta GitHub. Qt exige que la interfaz viva en el hilo principal; en
  Windows puede abortar el proceso o dejar la ventana sin pintar.
- **Causa raíz:** `ciclo_embestido()` lanzaba `verificar()` en un hilo y era
  `verificar()` quien hacía `QApplication(sys.argv)` y `app.exec()`.
- **Solución** (`src/templates/project/updater.py.template`):
  - `verificar()` hace una sola pasada y devuelve `(datos, url)` o `None`; no
    crea la aplicación.
  - `UpdateWatcher` (un `QObject` con `pyqtSignal`) consulta GitHub en un hilo
    y emite `encontrada(datos, url)`; la conexión encolada ejecuta el slot en el
    hilo de la interfaz.
  - `ciclo_embestido(app)` conecta ese slot, que crea la ventana con
    `WA_DeleteOnClose` y cierra la aplicación al destruirse.
  - `main()` crea la `QApplication` en el hilo principal y termina con
    `app.exec()`, en lugar del `while True: time.sleep(100)` anterior.
  - La plantilla también recibe el arreglo de titlebar y barra de progreso de
    R-6b4d2f81, porque copiaba el mismo código defectuoso.
- **Pruebas:** `tests/test_template_updater_gui_thread.py` carga la plantilla
  real con un PyQt6 falso que anota el hilo de cada construcción: comprueba que
  la `QApplication` sólo se crea en el hilo principal, que la ventana se
  construye en él y que `verificar()` no crea la aplicación.
- **Verificación:** con Qt real y offscreen, `ciclo_embestido(app)` abre la
  ventana y `w.thread() is app.thread()` es `True`.
- **Commit:** `70cf903` en `main`.

## 2026-11-27 — septuagésimo ciclo

### Implementado — el `updater.py` de los proyectos nuevos ya tiene CLI (Q-017)

Aprobado por JesusQuijada34 en `CONFIRM.MD` (commit `73dcdcd`, autoría
verificada). No hay reporte externo: es la ficha **Q-017** de la cola de
cambios de engine de `bugs.md`.

- **Síntoma:** el `updater.py` que `create_project_from_templates()` copia a
  cada proyecto nuevo ignoraba los argumentos y no terminaba nunca.
  `python updater.py --check`, `--version` o `--install` se quedaban en
  `while True: time.sleep(100)` y había que matar el proceso.
- **Reproducción:** crear un proyecto con las plantillas y ejecutar
  `timeout 6 python updater.py --check` → código **124** (el proceso sigue
  vivo). Con `--version` y `--install`, lo mismo.
- **Causa raíz:** la plantilla sólo tenía el modo vigilancia (hilo en segundo
  plano más un bucle infinito en el `__main__`), sin `argparse` ni códigos de
  salida. El bucle interno de `verificar()` tampoco terminaba cuando no había
  PyQt6, así que el updater era inutilizable como herramienta de línea de
  órdenes y, sin interfaz, se quedaba colgado para siempre.
- **Solución** (`src/templates/project/updater.py.template`):
  - `main()` con `argparse`: `--check` (una pasada, `UPDATE_AVAILABLE`/
    `NO_UPDATE` con `TYPE` y `DOWNLOAD_URL`, código 0/1), `--install FILE`
    con `--target DIR`, `--silent` (actualización sin interfaz, código 0/1) y
    `--version`. `--accept-license` y `--no-cache` se aceptan por
    compatibilidad con la interfaz del updater de PackageMaker y se documentan
    como sin efecto en esta plantilla.
  - `check_update()` concentra la pasada de verificación que antes vivía dentro
    del bucle; la usan `--check`, `--silent` y la vigilancia.
  - `install_archive()` instala un paquete `.zip` sobre el destino (extracción
    en un directorio temporal, sin tocar el updater en ejecución) y devuelve
    `(ok, mensaje)`; `InstallerWorker` la reutiliza en lugar de duplicar la
    lógica de descompresión y sobrescritura.
  - `verificar()` hace **una** pasada y termina; sin PyQt6 registra un aviso
    claro y devuelve `False` en vez de esperar en bucle. `ciclo_embestido()`
    tampoco arranca el hilo de vigilancia sin interfaz.
  - La plantilla sigue usando sólo la biblioteca estándar más PyQt6/leviathan
    opcionales: se puede copiar a un proyecto sin arrastrar módulos de
    PackageMaker.
- **Pruebas:** `tests/test_template_updater_cli.py` (5 casos; los 5 fallan con
  la plantilla anterior, todos por `TimeoutExpired`): `--version` y `--check`
  terminan y reportan la actualización disponible con un `requests` falso
  (sin red), `NO_UPDATE` cuando las versiones coinciden, `--install` de un
  `.zip` reemplaza los archivos del proyecto, un contenedor que no es ZIP
  aborta con `ERROR:` y código 1, y sin PyQt6 y sin argumentos el proceso sale
  con código 1 en lugar de colgarse.
- **Verificación:** 1370 pruebas pasan, 1 omitida, 64 subtests; `pyflakes` y
  `py_compile` limpios.
- **Limitación conocida:** la plantilla sólo extrae `.zip`; las releases de
  PackageMaker son contenedores `.iflapp` v2 y no se pueden descomprimir con
  `zipfile`. Queda registrado como **R-7f2b9c41** y la decisión de cómo
  resolverlo (lector embebido, delegar o dejar sólo `.zip`) se pide en
  **Q-034** de `CONFIRM.MD`.
- **Commit:** `861d1ec` en `main`.

## 2026-11-27 — sexagésimo noveno ciclo

### Corregido — guardar ajustes ya no re-pule hojas de estilo idénticas (R-7c4a1e95)

Reportado por JesusQuijada34 en `bugs.txt` (commit `bba72d6`, 2026-11-25):
«al cambiar opciones de Configuración la interfaz se congela un momento
mientras se guardan y se aplican».

- **Síntoma:** cambiar una opción de apariencia en Configuración (por ejemplo
  el ancho del acento del sidebar) bloqueaba la ventana una fracción de
  segundo perceptible. Guardar una ruta o un aviso no se notaba.
- **Evidencia (offscreen, ventana real):** `PMDataStore.save()` tarda **0,5 ms**
  y un guardado que sólo cambia una ruta, **1,7 ms**: el guardado de archivos no
  era el culpable. Un guardado que cambia la apariencia tardaba **120 ms**.
  Perfilado: `apply_theme()` volvía a llamar a `setStyleSheet()` con la **misma**
  hoja en la página central (35 ms) y en otros widgets; Qt re-pule el árbol
  entero aunque no cambie un píxel.
- **Causa raíz:** `lib/fluent_theme.set_qss()` aplicaba siempre la hoja, sin
  comparar con la que el widget ya tenía. Reaplicar el tema tras guardar
  reinstalaba hojas idénticas en cada widget y cada una disparaba un
  `QEvent.StyleChange` en cascada.
- **Solución:** `set_qss()` es idempotente: resuelve la plantilla (incluido
  `append=True`), compara con `widget.styleSheet()` y **no** vuelve a llamar a
  `setStyleSheet()` si el resultado es idéntico. No cambia ningún color, radio
  ni texto: sólo evita el re-pulido que no produce cambios. Medido: el mismo
  guardado pasa de **120 ms a ~5 ms** y la página central ya no recibe ningún
  `StyleChange`.
- **Pruebas:** `tests/test_settings_save_repolish.py` (4 casos; 3 fallan con el
  código anterior): `set_qss` no repule una hoja idéntica, sí aplica una
  distinta, conserva la acumulación de `append` y un guardado que sólo cambia
  el ancho del acento no genera `StyleChange` en `central`; un cambio real de
  acento sigue repintando. Se actualizó
  `tests/test_settings_save_guards.py::test_path_only_save_does_not_repaint_theme`
  para comprobar el efecto (no se llama a `apply_theme`) en vez de medir el
  tiempo, porque reaplicar el mismo tema ahora es barato.
- **Verificación:** 1365 pruebas pasan, 1 omitida, 64 subtests; `pyflakes` y
  `py_compile` limpios.
- **Nota sobre Q-012:** mover el guardado a un hilo aparte no habría cambiado
  nada: la escritura son 0,5 ms. Lo que congelaba la interfaz era el re-pulido
  redundante, ya eliminado. Q-012 sigue pendiente sólo por la barra marquee
  permanente y las notificaciones nativas (PushBox), que son mejora visible y
  no un fallo de rendimiento.
- **Commit:** ver el commit de este ciclo en `main`.

## 2026-11-27 — sexagésimo octavo ciclo

### Corregido — `compile-only` no retiraba el fuente del paquete (R-3e7d1c58, Q-004/F-001)

Reportado por JesusQuijada34 (auditoría interna de mantenimiento) y aprobado en
**Q-004** (commit `bba72d6`) con la confirmación final **F-001** (commit
`73dcdcd`), opción A: `compile-only` debe retirar el `.py` del árbol del
paquete, salvo en builds `zipapp`.

- **Síntoma:** con el blindaje `compile-only` el paquete `.iflapp` seguía
  llevando los `.py` legibles del proyecto; el método sólo añadía un `.pyc` O2
  junto a cada fuente, así que la promesa «sin fuentes legibles» no se cumplía.
- **Causa raíz:** `hardening.compile_to_bytecode()` compilaba y devolvía el
  `.pyc`, pero nunca retiraba el `.py`; además `BuildThread.apply_hardening()`
  sólo compilaba el primer `.py` que encontraba con `rglob`.
- **Solución:**
  1. `compile_to_bytecode(script, *, remove_source=True)` retira el `.py`
     compilado. El `.pyc` queda en la ubicación clásica (junto al fuente), que
     Python importa sin el original; si el borrado falla, el informe lo dice en
     vez de dar el trabajo por bueno.
  2. `apply_all(..., remove_source=True)` compila **todos** los `.py` del árbol
     del paquete y retira sus fuentes, salvo `updater.py`, que pertenece al
     contrato de estructura obligatorio del paquete.
  3. `BuildThread.apply_hardening()` pasa `remove_source=False` cuando el
     backend es `zipapp`, que empaqueta módulos `.py` por definición.
  4. `apply_all()` ejecuta `compile-only` después de las transformaciones de
     fuente (`anti-debug`, `obfuscate`) y **antes** de `checksum`/`integrity`,
     para que los manifiestos describan el árbol final; los informes conservan
     el orden solicitado.
- **Pruebas:** `tests/test_hardening.py::CompileOnlySourceRemovalTests` (7
  casos): retirada por defecto, conservación con `remove_source=False`, árbol
  completo con `updater.py` intacto, backend `zipapp` frente a `nuitka` en
  `BuildThread.apply_hardening()` y manifiestos de digests coherentes con el
  árbol final. Con el código anterior fallan cinco de ellos.
- **Verificación:** 1361 pruebas pasan, 1 omitida, 64 subtests; `pyflakes` y
  `py_compile` limpios.
- **Commit:** ver el commit de este ciclo en `main`.

## 2026-11-26 — sexagésimo séptimo ciclo

### Corregido — maximizar o restaurar congelaba la interfaz (R-7d4b2c95, R-7c4a1e95)

Reportado por JesusQuijada34 en `bugs.txt` (commit `bba72d6`, 2026-11-25): «hay
mal renderizado al maximizar y restaurar, la interfaz se congela un momento» y
«al maximizar o restaurar o al cambiar opciones en configuración, ¿por qué se
queda congelado un rato?».

- **Síntoma:** cada maximizar o restaurar congelaba la ventana una fracción de
  segundo, y lo mismo al cambiar de modo de visualización en Configuración.
- **Causa raíz:** `toggle_frameless_maximize()` invocaba
  `_pm_reapply_display_mode`, que era `_apply_leviathan_and_personalization()` →
  `apply_theme()`. `apply_theme()` reinstala la hoja global con
  `QApplication.setStyleSheet(global_stylesheet(...))`, y Qt re-pule entonces
  todos los widgets de la aplicación. Medido en offscreen con la ventana real:
  **185 ms** sólo en `app.setStyleSheet`, **269 ms** en `apply_theme` y
  **274 ms** por gesto. En el gesto sólo cambia el radio de las esquinas.
- **Solución:**
  1. `PackageTodoGUI._refresh_window_corners()` sustituye al reaplicado
     completo en `_pm_reapply_display_mode`: refresca el radio del efecto
     (`apply_personalization_effects`), el QSS `packagemaker_010` de la ventana
     y el chrome de la titlebar. No reinstala la hoja global ni reconstruye el
     efecto `WipeWindow`. El gesto baja a **~59 ms**.
  2. `lib/fluent_theme.apply_global_stylesheet(app, accent, dark)` instala la
     hoja global sólo si cambió el acento o el tema; una hoja idéntica no se
     reinstala (ahorra ~185 ms al cambiar de modo de visualización o guardar
     ajustes que no tocan la paleta). `main` y `apply_theme` usan el helper.
  3. `_window_base_and_radius()` centraliza el fondo y el radio para que
     `apply_theme` y el refresco de esquinas no puedan divergir.
- **Pruebas:** `tests/test_maximize_without_theme_reapply.py` (2 casos): el
  gesto no llama a `apply_theme` ni a `QApplication.setStyleSheet`, el radio del
  QSS pasa a 0 al maximizar y vuelve a `WINDOW_RADIUS` al restaurar, y cambiar
  de modo de visualización no re-pule la aplicación. Con el código anterior el
  primero falla (1 llamada a `setStyleSheet` por gesto).
  `tests/test_design_system_phase3.py` añade el caso de caché del helper y sus
  dos aserciones de cableado apuntan ya a `apply_global_stylesheet`.
- **Verificación:** 1354 pruebas pasan, 1 omitida, 64 subtests; `pyflakes` y
  `py_compile` limpios.
- **Commit:** ver el commit de este ciclo en `main`.
- **Observación:** la corrección se mide en offscreen (Linux). En Windows queda
  por confirmar visualmente que no hay parpadeo al cambiar las esquinas. La
  otra mitad de R-7c4a1e95 (guardar en segundo plano) sigue en Q-012.

## 2026-11-26 — sexagésimo sexto ciclo

### Corregido — el backend Nuitka no podía compilar (R-8d3f6a21, R-4d9e2b61)

Reportado por JesusQuijada34 en el issue #15 («error de implementacion») y en
`bugs.txt` (commit `bba72d6`, 2026-11-25): «la compilación quedó corrupta, todo
dice embebido, hay errores al compilar con Nuitka». Es la parte del reporte
R-4d9e2b61 que se podía reproducir y corregir sin el log del equipo del
propietario.

- **Síntoma:** con Nuitka instalado, `--list-compilers` mostraba la versión
  «desconocida» y cualquier build con el backend por defecto (Nuitka) fallaba.
- **Causa raíz (tres defectos independientes, reproducidos con Nuitka 4.4):**
  1. `build_arguments()` emitía `--output-dir <dir>` y `--output-filename
     <nombre>` separados por espacio. Nuitka 4.x exige la forma
     `--opción=valor` y abortaba con «The '--output-dir' option requires an
     argument with '--output-dir='».
  2. Pedía `--include-qt-plugins=sensible,styles`. Nuitka valida cada familia
     contra la instalación de Qt y abortaba con «FATAL: pyqt6: Error, there is
     no Qt plugin family 'styles'».
  3. `from nuitka import MainControl` lanza `AssertionError`
     (`states.is_full_compat is not None`) fuera del `__main__` de Nuitka, y la
     importación quedaba **fuera** del `try/except`, así que la excepción
     escapaba de `compile_to_exe` en lugar de degradar al subproceso que el
     propio módulo documenta.
  La versión se leía de `nuitka.__main__._getNuitkaVersion`, retirado en 4.x, y
  de `nuitka.__version__`, que no existe: de ahí «desconocida».
- **Solución:** las opciones de salida van con `=`; sólo se pide la familia
  `sensible` (el conjunto por defecto) y el plugin `pyqt6` sólo se activa si el
  binding está instalado; la importación de `MainControl` está protegida y, si
  falla, la compilación continúa con `python -m nuitka` como subproceso
  (documentado en el módulo), con el error de la API embebida anexado al
  mensaje final; la versión se lee de `nuitka.Version.getNuitkaVersion()` con
  respaldo en `importlib.metadata`.
- **Pruebas:** `tests/test_nuitka_backend_arguments.py` (6 casos: forma `=` de
  las opciones, familias Qt existentes en la instalación, versión real,
  argumentos deterministas, degradación a subproceso y error reportado sin
  excepción). Los cinco casos que describen el fallo fallan con el código
  anterior.
- **Verificación real:** compilación `--standalone --onefile` de un guion de
  prueba con Nuitka 4.4 y gcc: `compile_to_exe()` devuelve el binario y el
  ejecutable imprime su salida (`hola`, código 0). Antes del arreglo la misma
  llamada abortaba en la importación de `MainControl`.
- **Commit:** ver el commit de este ciclo en `main`.
- **Observación:** la corrección se comprueba en Linux; el build de Windows
  (Nuitka + MSVC) queda pendiente de la confirmación del propietario. El
  **entorno aislado por proyecto** que pide el mismo reporte sigue pendiente en
  Q-019 y no se ha tocado en este ciclo.
- **Release:** no se prepara. Quedan bugs de prioridad alta pendientes y 19
  aprobaciones de `CONFIRM.MD` sin aplicar.

## 2026-11-26 — sexagésimo quinto ciclo

### Corregido — la titlebar no llegaba a pantalla completa con tres gestos (R-2f8b6a31, Q-011/F-004)

Reportado por JesusQuijada34 en `bugs.txt` (2026-11-23: «tienes y debes
preparar bien el engine de la titlebar, ya que tienes que hacer que espere como
maximo los 3 gestos, si la entrada fueron 2 maximizar o restaurar, pero si
llego al maximo, full Screen») y aprobado en `CONFIRM.MD` (Q-011, commit
`bba72d6`, confirmación final F-004 en `73dcdcd`).

- **Síntoma:** el triple clic sobre la barra de título nunca entraba en modo
  inmersivo/pantalla completa; el único gesto que funcionaba era el doble clic
  (maximizar o restaurar). Además, entrar en modo inmersivo desde una ventana
  normal sólo ocultaba la barra y ponía la ventana en primer plano: la ventana
  se quedaba con su tamaño, sin barra de título, así que no era «pantalla
  completa».
- **Causa raíz:** `_make_titlebar_filter()` reiniciaba la racha de pulsaciones
  en `MouseButtonDblClick`. Qt entrega un triple clic como *pulsación, doble
  clic, pulsación*, de modo que el doble clic ponía el contador a cero y el
  tercer gesto volvía a contar como primero: nunca se alcanzaba
  `TRIPLE_CLICK`. `ImmersiveTitleBar.enter()` tampoco maximizaba la ventana.
- **Solución:** el filtro cuenta el doble clic como **segundo** gesto (y lo deja
  pasar, así que el doble clic sigue maximizando o restaurando) y dispara el
  modo inmersivo en el tercero. `ImmersiveTitleBar._ensure_maximized()`
  maximiza la ventana al entrar si no lo estaba, usando el helper
  `toggle_frameless_maximize` para conservar las esquinas rectas. El puente
  (`WindowManagerBridge`) ignora el doble clic mientras la ventana está en modo
  inmersivo, para que el tercer gesto salga sin dejar antes una ventana normal
  sin barra de título.
- **Pruebas:** `TestTitleBarGestureLimit` en `tests/test_startup_sequence.py`
  (secuencia real de Qt `press → dblclick → press` llega a pantalla completa, el
  doble clic se detiene en dos gestos y entrar maximiza una ventana normal) e
  `ImmersiveDoubleClickTests` en `tests/test_window_manager_bridge.py` (el
  doble clic alterna la ventana fuera de pantalla completa y no la toca dentro).
  Los tres casos que describen el fallo fallan con el código anterior.
- **Cola de bugs:** a petición del propietario en el issue #15 se compactó
  `bugs.md` (38 KB → 12 KB): fuera lo resuelto, los cambios de engine reducidos
  a un índice con su ficha en `CONFIRM.MD` y la cola con solo lo pendiente.
- **Commit:** ver el commit de este ciclo en `main`.
- **Verificación:** 1345 pasan, 1 omitido, 64 subtests; `pyflakes` y
  `py_compile` limpios.
- **Observación:** el gesto se comprueba en Linux/offscreen; R-2f8b6a31 queda en
  observación hasta la confirmación visual en Windows. El snap a media pantalla
  de Q-011 sigue a cargo del gestor de ventanas nativo.
- **Release:** no se prepara. Quedan bugs de prioridad alta pendientes de
  implementación y 19 aprobaciones de `CONFIRM.MD` sin aplicar.

## 2026-11-26 — sexagésimo cuarto ciclo

### Corregido — arrastrar la titlebar maximizada movía la ventana (R-6a1f8c23, Q-011/F-004)

Reportado por JesusQuijada34 en `bugs.txt` (2026-11-23: «al jalar la barra de
titulo a un lado estando maximizada, se mueve? en vez de quedar quieta y
bloqueada») y aprobado en `CONFIRM.MD` (Q-011, commit `bba72d6`, confirmación
final F-004 en `73dcdcd`).

- **Síntoma:** con la ventana maximizada, arrastrar la barra de título la
  desplazaba conservando el tamaño de la pantalla, en lugar de restaurarla a su
  tamaño normal. La ventana se quedaba sin bordes accesibles y con el tamaño
  del escritorio.
- **Causa raíz:** `WindowManagerBridge._wire_titlebar()` sustituye el
  `mousePressEvent` de la titlebar y llamaba a `start_system_move()` sin mirar
  el estado de la ventana. El manejador original de `lib/TitleBar.py` sí
  comprobaba `not is_maximized()`, pero el puente lo reemplazaba, así que esa
  guarda nunca llegaba a ejecutarse.
- **Solución:** `restore_for_drag()` restaura la ventana maximizada (con el
  helper `toggle_frameless_maximize`, o `showNormal()` si no existe), la coloca
  para que el cursor quede en la misma posición relativa de la titlebar
  (`TITLEBAR_GRAB_HEIGHT`, sin salirse del área ocupada) y sólo después se
  inicia el arrastre. El gesto se confirma al superar 4 px
  (`DRAG_START_DISTANCE`), de modo que un clic suelto sobre la titlebar no
  desmaximiza la ventana; el estado pendiente se cancela al soltar el botón.
  Si `startSystemMove()` no está disponible, el arrastre continúa con el
  manejador de `TitleBar` (`_begin_manual_drag`).
- **Pruebas:** `MaximizedDragTests` en `tests/test_window_manager_bridge.py`
  (8 casos): clic suelto sin restaurar, temblor de 1 px sin restaurar,
  movimiento sin el botón pulsado sin restaurar, restauración antes de mover,
  posición relativa del cursor, ventana dentro de la pantalla, arrastre normal
  sin cambios y respaldo de arrastre manual. Los
  casos de arrastre fallan con el código anterior. Comprobado además con
  widgets reales en `offscreen`: maximizar, pulsar (sigue maximizada) y
  arrastrar 60 px (vuelve a 900x600 y empieza el arrastre).
- **Commit:** `c346946`.
- **Verificación:** 1340 pasan, 1 omitido, 64 subtests; `pyflakes` y
  `py_compile` limpios.
- **Observación:** el defecto se ve en Windows y aquí sólo se verifica en
  Linux/offscreen; R-6a1f8c23 queda en observación hasta la confirmación
  visual. El límite de tres gestos de la titlebar (R-2f8b6a31) sigue pendiente.
- **Release:** no se prepara. Quedan bugs de prioridad alta pendientes de
  implementación y 19 aprobaciones de `CONFIRM.MD` sin aplicar.

## 2026-11-26 — sexagésimo tercer ciclo

### Corregido — `updater.py --silent` con `.iflapp` abría una ventana y no instalaba (R-7e3a9c25, Q-015)

Reportado por JesusQuijada34 en la auditoría interna de mantenimiento
(2026-11-25) y aprobado en `CONFIRM.MD` (Q-015, commit `73dcdcd`).

- **Síntoma:** `updater.py --silent` con un paquete `.iflapp` debía actualizar
  sin interfaz. En su lugar creaba una `QApplication` y una
  `ModernUpdaterWindow`, mostraba la ventana y se quedaba bloqueado en
  `app.exec()`. En un servidor sin pantalla (tarea programada, SSH sin X,
  `QT_QPA_PLATFORM=offscreen`) la actualización desatendida no instalaba nada y
  el updater devolvía éxito.
- **Causa raíz:** la rama silenciosa de
  `lib/coreUpdater/installer._update_from_iflapp` ignoraba el parámetro
  `silent` y usaba el mismo camino que el modo gráfico, terminando con
  `return True` incondicional.
- **Solución:** en modo silencioso se descarga el `.iflapp` a un archivo
  temporal (`_download_iflapp_package`, `urllib` de la biblioteca estándar y
  tiempo límite de 60 s), se instala con `install_iflapp(..., silent=True)` en
  el directorio actual y se devuelve el resultado real. El temporal se borra
  siempre, también si falla la descarga o la instalación. No se crea ninguna
  ventana. El modo gráfico no cambia.
- **Pruebas:** `tests/test_updater_silent_iflapp_update.py` (5 casos) verifica
  que no se instancia Qt en modo silencioso, que el destino es el directorio
  actual, que se propaga el fallo de instalación y de descarga, que el temporal
  se elimina y que el modo gráfico sigue abriendo la ventana. Los cuatro
  primeros casos fallan con el código anterior.
- **Commit:** `02a6786`.
- **Verificación:** 1332 pasan, 1 omitido, 64 subtests; `pyflakes` y
  `py_compile` limpios.
- **Release:** no se prepara. Quedan bugs de prioridad alta pendientes de
  implementación y 20 aprobaciones de `CONFIRM.MD` sin aplicar.

## 2026-11-26 — sexagésimo segundo ciclo

### Corregido — las ventanas vacías del arranque (R-6c4d1f87, issues #15 y #16)

Reportado por JesusQuijada34 en el issue #16 («error de gui») y en el issue #15
(«error de implementacion»), ambos del 2026-11-26 y contra el commit `d9d3c48`.

- **Síntoma:** al abrir la aplicación aparecían alrededor de nueve ventanas
  pequeñas y vacías, abriéndose y cerrándose en cadena, antes del splash.
- **Causa raíz:** `SettingsCard` y `SettingsOptionRow` (`lib/settings_cards.py`)
  construían sus rótulos con `QLabel(...)` **sin padre**. Un widget sin padre es
  una ventana de nivel superior, así que
  `self.subtitle_lbl.setVisible(bool(subtitle))` (línea 140) y
  `self.check_lbl.setVisible(self._checked)` (línea 474) mostraban un `QLabel`
  vacío de 640x480 antes de que `layout.addWidget()` lo reparentara.
  `SettingsPanel._build_cards()` monta siete tarjetas y varias filas de opción:
  el arranque abría nueve de esas ventanas.
- **Evidencia:** con un espía sobre `QWidget.setVisible` en un arranque real
  (`QT_QPA_PLATFORM=offscreen`) se registraron nueve `VISIBLE-> QLabel
  size=640x480` con la pila `SettingsPanel._build_cards → _register_card →
  SettingsCard.__init__` y `_build_cards → SettingsOptionRow.__init__`. Antes
  del arreglo el arranque mostraba once ventanas; después, sólo el splash y la
  ventana principal. El arreglo del splash de nivel superior (F-003, ciclo 60)
  era correcto pero no era la causa de estas nueve ventanas.
- **Solución:** los rótulos de `SettingsCard` (icono, título, subtítulo y
  flecha) y de `SettingsOptionRow` (texto y marca) nacen con su tarjeta como
  padre, de modo que `setVisible()` nunca saca una ventana a la pantalla. No
  cambian el aspecto ni la API pública de las tarjetas.
- **Pruebas:** `tests/test_startup_stray_windows.py` (4 casos) instala el espía
  en `QWidget.setVisible` y exige que construir una tarjeta con subtítulo, una
  sin subtítulo, una opción marcada y el panel de Configuración completo no
  muestre ningún widget sin padre. Los tres primeros casos fallan con el código
  anterior.
- **Verificación:** 1327 pasan, 1 omitido, 64 subtests; `pyflakes` y
  `py_compile` limpios; arranque real sin ventanas intermedias.

### Mantenimiento — cola de bugs bajo el límite y bitácora archivada

- Se retiran de `bugs.md` las tres entradas resueltas que seguían en la cola
  (R-d23039c0, R-5d8e2a41 y R-4c8e1f27, todas del ciclo 25) y se indexan en
  `docs/bugs_resueltos.md` (162 → 166 entradas).
- La bitácora de ciclos que vivía al final de `bugs.md` se traslada completa a
  `docs/archive/ciclos_mantenimiento.md`; `bugs.md` pasa de 87 KB a 40 KB y queda sólo
  con lo pendiente, lo aprobado sin implementar y la tabla `En observación`.
- **Issues #15 y #16:** se documenta la causa raíz real y la verificación. El
  issue #16 queda cerrado; el #15 sigue abierto por el splash dentro de la
  ventana (Q-032), que es un cambio de engine sin aprobar.
- **Release:** no se prepara. Quedan bugs de prioridad alta pendientes de
  implementación y 21 aprobaciones de engine sin aplicar.

## 2026-11-26 — purga de bugs resueltos y skills de detective/CEO

- `bugs.md` queda como cola activa: 17 pendientes y una tabla compacta de
  `En observación`. Los 162 resueltos se indexan en `docs/bugs_resueltos.md`
  (53 KB) y el detalle completo vive en este changelog y en los issues.
- Se añaden las skills `.agents/skills/detective/SKILL.md` (causa raíz con
  evidencia) y `.agents/skills/ceo/SKILL.md` (priorización por impacto, riesgo
  y esfuerzo).
- Los prompts de mantenimiento, push y Telegram incorporan la autorización del
  propietario sin confirmación para bugs y mejoras normales, y la purga
  inmediata de los resueltos en el mismo ciclo.

## 2026-11-26 — sexagésimo primer ciclo

### Corregido — `create` del CLI ya no sobrescribe un proyecto existente sin `--force` (Q-016, R-6d2a8f19)

Reportado por JesusQuijada34 en `CONFIRM.MD` (Q-016, 2026-11-25). Aprobado con
la **opción B** en el commit `71e50f7` (2026-11-26, push que sólo toca
`CONFIRM.MD`; autoría verificada con `git log` y la API de GitHub) y aplicado en
este ciclo.

- **Síntoma:** `packagemaker.py create` escribía en la carpeta canónica aunque
  ya existiera. El dashboard y el asistente gráfico preguntaban antes de
  sobrescribir, pero el CLI headless pisaba el trabajo del usuario en silencio.
- **Causa raíz:** la rama headless de `handle_cli_action` no comprobaba la ruta
  de destino antes de llamar a `create_project_from_templates`, que crea la
  carpeta con `mkdir(parents=True, exist_ok=True)` y reescribe los archivos.
- **Solución:** el subparser `create` acepta `--force` y `get_action` lo
  propaga como opción. Si la carpeta canónica existe y no se pasó `--force`, el
  comando imprime `[ERROR] El proyecto ya existe: <ruta>`, recuerda
  `Usa --force para sobrescribirlo.` y sale con código 1. Con `--force` avisa
  con `[WARN] Sobrescribiendo el proyecto existente: <ruta>` y regenera el
  proyecto. El dashboard y el asistente gráfico no cambian.
- **Pruebas:** `tests/test_maintenance_cli_regressions.py` gana
  `CreateOverwriteGuardTests` (6 casos): rechazo con código 1 sin tocar el
  guion del usuario, mensaje con la sugerencia de `--force`, sobrescritura
  forzada con aviso, creación limpia sin aviso y el cableado de `--force` en el
  parser (presente y ausente).
- **Verificación:** `QT_QPA_PLATFORM=offscreen python -m pytest
  tests/test_maintenance_cli_regressions.py tests/test_confirm_channel.py
  tests/test_splash_top_level.py -q` → 46 pasan; `pyflakes` y `py_compile`
  limpios.
- **Nota de compatibilidad:** los scripts que recrean un proyecto a propósito
  deben añadir `--force`; sin él reciben un error explícito en vez de una
  sobrescritura silenciosa.

### Mantenimiento — cola de bugs más corta y issues #15/#16 atendidos

- Se retiran de `bugs.md` las entradas ya resueltas y verificadas sin
  reaparición: **R-4c1a9e72** (catálogos de `lang/`, ciclo 58) y **R-4e7a1d92**
  (Configuración con una sola barra, ciclo 59). Su detalle queda en
  `docs/bugs_resueltos.md` y en este changelog. La cola pasa de 19 a 20
  entradas: se archivan dos resueltas y se añaden R-6d2a8f19 (este ciclo) y
  R-5c9a3e17 (splash UWP, pendiente de aprobación).
- **Issues #15 y #16** («se abren varias ventanas de Python vacías antes de la
  interfaz»): reportados contra el commit `d9d3c48`, que ya incluye el arreglo
  del splash de nivel superior del ciclo 60 (F-003). Se respondió en ambos con
  el commit del arreglo y la petición de confirmación en una ejecución nueva;
  no se declaran resueltos hasta verificarlos en Windows.
- **Q-032 (nuevo):** la petición del issue #15 de un splash **dentro** de la
  ventana principal, al estilo UWP, es un cambio de engine: queda registrada en
  `CONFIRM.MD` y en `bugs.md` (R-5c9a3e17) a la espera de aprobación. No se
  tocó el ciclo de vida de ventanas en este ciclo.
- No se prepara release: siguen abiertos bugs de prioridad alta y 21
  aprobaciones de engine pendientes de implementación.

## 2026-11-26 — sexagésimo ciclo

### Corregido — Splash de nivel superior y fin de las ventanas vacías del arranque (R-4f8a2c60, Q-008/F-003)

Reportado por JesusQuijada34 en `bugs.txt` (commit `bed2e83`) y repetido en el
[issue #13](https://github.com/JesusQuijada34/packagemaker/issues/13) («Bug de
codigo»). Cambio de engine **aprobado** en Q-008 (commit `bba72d6`, 2026-11-25)
y **confirmado** en F-003 (commit `73dcdcd`, 2026-11-26; autoría verificada con
la API de GitHub). No toca la ley de nombres, el formato `.iflapp`, las
plantillas ni el contenido de los paquetes.

- **Síntoma:** al abrir la aplicación aparecían unas cinco ventanas vacías
  antes de la interfaz, el splash se dibujaba a la vez que la ventana principal
  y, en Windows, la consola mostraba
  `QWidgetWindow(...) must be a top level window` y
  `UpdateLayeredWindowIndirect failed for ptDst=...`.
- **Causa raíz:** `IntegratedSplash` se creaba con `parent=main_window` y
  `WA_TranslucentBackground`, así que era un widget **hijo** translúcido; Qt
  necesita una ventana de nivel superior para una superficie por capas. Además
  se construía después de `PackageTodoGUI()`, no antes.
- **Solución:** el splash se crea y se muestra antes de la ventana principal,
  sin padre, y ocupa la pantalla disponible (`_sync_geometry`). Al cerrarse
  llama a `destroy()` antes de `deleteLater()` para liberar la ventana nativa.
  La ventana principal se muestra debajo y la revela el desvanecido. El
  `IntegratedSplash` de `updater.py` recibe el mismo arreglo.
- **`WipeWindow`:** se sigue aplicando sólo a ventanas top-level (diálogos y
  ventana principal); el splash ya no es un hijo.
- **Pruebas:** `tests/test_splash_top_level.py` (9 casos): splash de nivel
  superior sin padre, geometría de pantalla completa, recolocación al
  redimensionar, modo con padre heredado, acento recibido, `destroy()` al
  cerrar, el del updater y un arranque real en subproceso que comprueba que el
  splash ya está visible y es de nivel superior cuando se construye la ventana
  principal.
- **Verificación:** `1317 pasan, 1 omitido, 64 subtests`; `pyflakes` y
  `py_compile` limpios; arranque real
  (`DISPLAY=:0 QT_QPA_PLATFORM=offscreen python packagemaker.py`) sin avisos de
  nivel superior.
- **Pendiente:** verificación visual en Windows (el bug sigue en observación) y
  el triple clic de la titlebar, que va con F-004.

### Aprobaciones del propietario procesadas (push `73dcdcd`)

El push `73dcdcd` sólo modificó `CONFIRM.MD`. Autoría verificada con la API de
GitHub (`JesusQuijada34`). Respuestas procesadas:

- **Aprobadas:** Q-015, Q-017, Q-018, Q-019, Q-020 y Q-021…Q-031, más las
  confirmaciones finales F-001, F-002, F-004, F-005 y F-006.
- **Con instrucciones adicionales:** Q-019 (interruptor **Red** con modo de uso
  medido, aviso de que requiere el Python del sistema e indicaciones para
  seguir sin conexión), Q-023 (manifestar el backend de la rama `render` para el
  inicio de sesión con GitHub), Q-027 («perfecto»), Q-028 («hazlo con
  compatibilidad»), Q-031 (sandbox de DLL sospechosas y restricción del acceso a
  claves y credenciales) y F-006 (un fallo debe reportarse con la cuenta
  logueada y mejor contraste).
- **No aplicada:** **Q-016**, escrita como `[B] SÍ`, que no es una casilla
  válida (`[x] SÍ` / `[ ] NO`). Se dejó sin marcar y se volvió a preguntar.
- **Aplicada este ciclo:** Q-008 / F-003 (el arreglo del splash).
- **Pendientes de implementación:** el resto, empezando por clasificar los
  módulos de motor (F-002) como pidió el propietario.

No se prepara release: siguen abiertos bugs de prioridad alta y el periodo de
7 días sin reportes no se ha cumplido.

## 2026-11-26 — quincuagésimo noveno ciclo

### Corregido — Configuración con una sola barra de acciones y retroceso con nombre (R-4e7a1d92)

Reportado por JesusQuijada34 en el [issue #14](https://github.com/JesusQuijada34/packagemaker/issues/14)
(«Tarjetas y problema de interfaz»). Triaje además del
[issue #13](https://github.com/JesusQuijada34/packagemaker/issues/13) («Bug de
codigo»). **Ningún cambio de comportamiento del engine**: la ley de nombres, el
formato `.iflapp`, las plantillas y el contenido de los paquetes siguen igual.

- **R-4e7a1d92 (Media, issue #14):** la página **Configuración** mostraba dos
  barras de acciones (la de la página y la cabecera propia del panel, con la
  cápsula «‹ Privacidad») y repartía los botones entre ambas; al entrar en una
  tarjeta después de cambiar el idioma, el botón de retroceso se quedaba como
  «‹» sin nombre. Tres causas acumuladas:
  1. `SettingsPanel` montaba su propia `SettingsHeader` además de la barra
     compartida que instala `init_config_tab`.
  2. `SettingsPanel.retranslate()` reconstruía `_titles` con una lista fija de
     cinco tarjetas que no incluía **privacy**, así que `_open("privacy")`
     pintaba `""`. El prefijo «‹» impide que `live_i18n.retranslate_tree()`
     recupere el texto por valor, de modo que nada lo reparaba después.
  3. `apply_soft_shadow()` sobre la cabecera translúcida dibujaba un halo gris
     alrededor del texto de la cápsula (el «texto con fondo detrás» del
     reporte).
  - **Solución:** una sola barra por página. `SettingsPanel` ya no crea
    cabecera: emite `navigationChanged(título, profundidad, confirmar)` y
    expone `go_back()`/`confirm_and_go_back()`. `init_config_tab()` instala la
    barra compartida con un retroceso **con nombre** (`‹  Configuración`, de
    `config.title`) y `Confirmar` (`config.confirm`), visibles sólo dentro de un
    detalle, sincronizados por `_on_config_navigation()`. Los títulos de las
    tarjetas se guardan con su clave i18n y `retranslate()` los reconstruye
    desde ella (siete tarjetas, Privacidad incluida). `SettingsNavigator`
    anuncia la profundidad definitiva al terminar el deslizamiento y expone
    `busy()`, así que pulsar atrás durante la animación no desfasa la barra. Se
    retiró la clase `SettingsHeader`, ya sin uso.
  - **Pruebas:** `tests/test_settings_navigation_bar.py` (11 casos). Los 11
    fallan con el código anterior (comprobado con `git stash` de
    `packagemaker.py`, `lib/settings_panel.py` y `lib/settings_cards.py`).
- **Issue #13 (R-4f8a2c60, sin cambios de código):** las «varias ventanas de
  python» del arranque no las crea el *Application Frame Host* de Windows, sino
  Qt: `IntegratedSplash` se construye con `parent=main_window` y
  `WA_TranslucentBackground`, y `WipeWindow` se aplica sobre un widget hijo, lo
  que obliga a crear ventanas nativas auxiliares. Es el defecto ya registrado en
  R-4f8a2c60, aprobado en Q-008 y bloqueado por la confirmación final **F-003**.
  La duración mínima del splash (~5 s escalada por RAM/CPU) y el reporte de
  tirones que pide el mismo issue quedan como **Q-027** (R-7b2c9e51).
- **Resto del issue #14 (sin implementar, requiere aprobación):** librería de
  paneles y pestañas verticales con action bar propia (**Q-028**), AIDE como
  chatbot con backend/API/servidor (**Q-029**), perfil de GitHub como extensión
  y reordenación del sidebar (**Q-030**) y addons empaquetados en `lib/addons/`
  con addons DLL (**Q-031**). Se documentan en `bugs.md` y `CONFIRM.MD`.
- **Verificación:** `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` →
  1308 pasan, 1 omitido, 64 subtests. `pyflakes` y `py_compile` limpios.
  Comprobación visual con la ventana real en `offscreen`: la página
  Configuración muestra una única barra; el detalle «Privacidad» pinta
  «‹  Configuración · Privacidad · Confirmar» y se retraduce a inglés
  («‹  Settings · Privacy · Confirm») y a japonés («‹  設定 · プライバシー ·
  確定»).

No se prepara release: hay bugs de prioridad alta abiertos (R-4f8a2c60,
R-6a1f8c23, R-4d9e2b61, R-7c4a1e95) bloqueados por la confirmación final del
propietario, y el periodo de observación sigue abierto.

## 2026-11-26 — quincuagésimo octavo ciclo

### Corregido — claves sobrantes en los catálogos de idioma (R-4c1a9e72)

Auditoría interna, sin reporte externo nuevo: los issues #10 y #11 siguen
abiertos y `CONFIRM.MD` no tiene respuestas nuevas del propietario, así que
**ningún cambio de comportamiento del engine**. La ley de nombres, el formato
`.iflapp`, las plantillas y el contenido de los paquetes siguen igual.

- **R-4c1a9e72 (Media, auditoría interna):** con la interfaz en inglés, al
  cambiar de idioma la casilla «Enviar los fallos automáticamente…» y su pista
  de la página **Reportes** se quedaban en inglés. Doce catálogos de `lang/`
  llevaban claves planas sobrantes (`report.auto_send`,
  `report.auto_send_hint` dentro del objeto `report`, y
  `form.author_placeholder` dentro de `create`) que al aplanarse creaban
  claves inexistentes o colisionaban con las reales. `live_i18n` indexa por
  valor, así que el texto inglés ganaba el índice bajo `report.report.auto_send`
  y el catálogo destino devolvía ese mismo texto inglés: la retraducción no
  cambiaba nada.
  - **Datos:** se retiraron las claves planas de los 13 catálogos afectados.
    El valor traducido de `form.author_placeholder` se trasladó a su clave
    anidada `create.form.author_placeholder`, que hasta ahora guardaba el texto
    español en todos los idiomas y sólo se veía bien por la colisión. El texto
    aplanado de cada catálogo queda idéntico salvo las dos claves sobrantes
    eliminadas (comprobado contra `git show HEAD:lang/<x>.json`).
  - **Código:** `lib/live_i18n.py` sólo indexa claves que existen en el
    catálogo español (lista canónica), en `reverse_index()` y en
    `template_index()`. Una clave sobrante ya no puede ganar el índice.
  - **Pruebas:** `tests/test_translation_catalog_hygiene.py` (5 casos: sin
    claves planas con punto, mismas claves que `es.json`, marcador de Autor
    traducido, índice inverso sólo con claves canónicas y retraducción del
    texto inglés del envío automático a de/fr/ja/zh). Tres fallan con los
    catálogos anteriores y con `live_i18n` sin el filtro.
- **Verificación:** `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` →
  1297 pasan, 1 omitido, 64 subtests. `pyflakes` y `py_compile` limpios.
  Build real de extremo a extremo: `create` headless →
  `--buildthis --compiler zipapp --harden integrity` → `--inspect` (identidad
  canónica `AuditCo.auditdemo.v1.0-26.11-…-Danenone`, 21 archivos, raíz Merkle
  correcta) → `verify_iflapp()` → `valid`.

No se prepara release: hay bugs de prioridad alta abiertos (R-4f8a2c60,
R-6a1f8c23, R-4d9e2b61, R-7c4a1e95) bloqueados por la confirmación final del
propietario, y el periodo de observación sigue abierto.

## 2026-11-25 — quincuagésimo séptimo ciclo

### Verificado — cierre del issue #12 y triaje del issue #11

Ciclo de verificación y triaje. **Ningún cambio de código ni de comportamiento
del engine**: se revisa lo entregado en el ciclo anterior, se cierra lo que
está probado y se separa lo que exige aprobación del propietario.

- **Issue #12 (R-9b3e7a41) cerrado:** la tabla del entorno ya se rotula en el
  idioma activo. Verificado en vivo con `_env_label()` sobre `lang/*.json`
  (`es` → `Sistema operativo`/`Idioma`, `en` → `Operating system`/`Language`,
  `ja` → `オペレーティングシステム`/`言語`, `ar` → `نظام التشغيل`/`اللغة`).
  La suite completa pasa (1292 + 1 omitido, 64 subtests) y `pyflakes`/
  `py_compile` están limpios.
- **Issue #11 (R-1f6c9d38) primera parte verificada:** el cuadro «Contexto» ya
  no existe en el sidebar y la descripción se dibuja bajo el título de la barra
  de acciones. El issue **sigue abierto**: el resto de su texto pide una
  sección de ayuda, addons en `lib/addons/`, conectar proyectos a repositorios
  de GitHub (público/privado), la extensión CloudCube, el updater como
  extensión, terminar el motor Leviathan y cambios de tema del sidebar. Todo
  eso queda registrado como `Q-021`…`Q-026` en `CONFIRM.MD`; no se implementa
  nada sin aprobación.
- **Issue #10 (R-8c4f1a72) en observación:** la corrección está en `main` y
  probada en Linux/offscreen; el issue sigue abierto hasta la comprobación
  visual en Windows.

No se prepara release: el periodo de observación sigue abierto y no han pasado
7 días sin reportes nuevos.

## 2026-11-25 — quincuagésimo sexto ciclo

### Corregido — tabla del entorno traducida (issue #12) y descripción de página fuera del sidebar (issue #11)

Dos reportes nuevos de JesusQuijada34. **Ningún cambio de comportamiento del
engine**: la ley de nombres, el formato `.iflapp`, las plantillas y el contenido
de los paquetes siguen igual.

- **R-9b3e7a41 — Issue #12 «problema de idioma» (Media):** la tabla de entorno
  que se adjunta a los reportes salía siempre en español (`Dato`/`Valor`)
  aunque la interfaz estuviera en otro idioma. `lib/report_telemetry.py` ahora resuelve las
  etiquetas con `_env_label()` contra las claves `env.*` de los 14 catálogos de
  `lang/` y publica el campo `language` en el snapshot, de modo que el issue
  indica en qué idioma se estaba usando la aplicación. Verificado en vivo:
  es `Dato/Valor`, en `Field/Value`, ja `項目/値`, ar `البيان/القيمة`.
- **R-1f6c9d38 — Issue #11 «Orden», primera parte (Media):** el cuadro de
  contexto del sidebar desaparece (`desc_card`, `sidebar_desc_text` y las
  reglas `QWidget#SidebarContextCard`). La descripción de la página se dibuja ahora
  **bajo el título de su barra de acciones y fuera de la píldora**, con
  `install_page_action_bar()` exponiendo `subtitle_label` y
  `set_action_bar_subtitle()`. El manifiesto guarda `### Título\nDetalle`; bajo
  el título de la página ese encabezado sobraba, así que sólo se muestra el
  detalle. AIDE y Configuración, que no tenían barra, la reciben.
- **R-7d2a5b84 — Barra de actividad (bugs.txt), Media:** `lib/activity_bar.py`
  añade un marquee fino bajo cada barra de acciones, siempre presente pero
  inactivo, que se anima cuando hay trabajo en segundo plano. Sustituye al diálogo con barra de
  progreso; el guardado automático de Configuración ya lo enciende.
- **R-4b8f1e27 — Sin PyYAML la ventana no abría (Alta):** `load_addons()`
  devolvía una lista vacía en vez de los addons integrados, así que el sidebar
  quedaba sin botones y `__init__` reventaba en `self.btn_create.setChecked(True)`. Ahora recurre a
  `fallback_addons()`.

Commit: `1655007`. Pruebas nuevas en `tests/test_activity_bar_and_subtitle.py`
(estado del marquee, subtítulo fuera de la píldora, pintura en ambos estados) y
dos más en `tests/test_report_extension.py` (idioma de la tabla) y
`tests/test_privacy_switch_and_addons_ui.py` (la descripción vive en la barra y
el sidebar ya no tiene cuadro de contexto).

## 2026-11-25 — quincuagésimo quinto ciclo

### Corregido — la página de Reportes no respetaba el fondo, el scrollbar ni la tabla del entorno

Primer reporte externo recibido a través de la propia extensión de reportes: el
issue #10 llegó enviado desde la aplicación con la cuenta de JesusQuijada34.
**Ningún cambio de comportamiento del engine**: la ley de nombres, el formato
`.iflapp`, las plantillas y el contenido de los paquetes siguen igual.

- **R-8c4f1a72 — la pestaña Reportes rompía el fondo y no se leía el scrollbar
  (Media, issue #10):** la franja situada por encima de la barra de acciones
  pintaba una capa distinta al resto de la pestaña porque el viewport del
  `QScrollArea` conservaba el color base de la paleta y la página no usaba
  `WA_StyledBackground`. El scrollbar global (10 px, mango al 24 % de opacidad)
  apenas se distinguía y todo el contenido iba en una sola columna, con el
  formulario muy abajo. Ahora la página usa el mismo fondo que las demás, el
  viewport es transparente, el contenido se reparte en dos columnas (izquierda:
  sesión y formulario; derecha: cola y entorno) y el scrollbar usa la nueva
  variante `prominent` de `source/qss/qscrollbar.qss` (mango de 12 px y más
  opaco) expuesta por `design_tokens.scrollbar_qss()`. La tabla markdown del
  entorno se convierte a HTML con `_environment_html()` y se muestra como tabla
  enriquecida, con los valores escapados. Reportado por JesusQuijada34
  (issue #10, reporte enviado desde la aplicación). Queda **pendiente de
  verificación visual en Windows**, así que no se marca como resuelto del todo.

Commit: `b5378ad`. Pruebas nuevas en `tests/test_report_page_ui.py` (dos
columnas, tabla enriquecida, viewport transparente, scrollbar visible y
escapado de valores) y en `tests/test_qss_loader.py` (la variante `prominent`
resuelve todos sus marcadores). Suite completa: 1219 pasan, 1 omitido, 64
subtests. `pyflakes` y `py_compile` limpios. Además se verificó con una captura
offscreen que la franja superior y el contenido comparten ahora el mismo color
(`rgb(28,28,30)`) y que el scrollbar aparece al reducir la altura de la
ventana.

No se prepara release: siguen abiertos R-4f8a2c60 (Q-008/F-003), R-6a1f8c23
(Q-011/F-004), R-4d9e2b61 (Q-019), R-7c4a1e95 (Q-012), R-2f8b6a31
(Q-011/F-004), R-8c4f1a72 (a la espera de la comprobación visual en Windows),
R-5a7d2f16 y R-3c8e4b72. Los seis cambios de engine aprobados siguen sin
confirmación final (`F-001`…`F-006`).
## 2026-11-18 — quincuagésimo sexto ciclo

### Añadido — addons del sidebar, switch de privacidad y asistente AIDE

Tres funciones nuevas pedidas por el propietario. **Ningún cambio de
comportamiento del engine**: la ley de nombres, el formato `.iflapp`, las
plantillas y el contenido de los paquetes siguen igual.

- **Sistema de addons.** El sidebar ya no está escrito a mano en
  `packagemaker.py`: cada página es un manifiesto YAML en `addons/` con
  `id`, `order`, `section`, `label`, `icon` y `builder`. `lib/addons_engine.py`
  los lee, valida y ordena por sección (`main`, `tools`, `footer`); un manifiesto
  roto se ignora y se anota en `Addon.skipped` para que la ventana siga
  abriendo. Si falta `addons/` por completo (bundle incompleto) se usan los
  addons integrados, así que el sidebar nunca queda vacío. Nueva acción
  headless `--list-addons` para inspeccionarlos sin abrir la GUI.
- **Switch de privacidad.** Nueva tarjeta «Privacidad» en Configuración con dos
  interruptores independientes —envío automático de fallos al repositorio
  (`auto_report_errors`) y envío a un servidor propio (`telemetry_enabled`)—
  más el campo con la URL del servidor (`telemetry_endpoint`), que antes no
  existía y hacía inutilizable la segunda opción: `errorReporter.is_enabled()`
  exige URL y switch. Ambos valores se cargan del almacén al abrir la ventana
  (antes el panel arrancaba siempre con los valores por defecto).
- **AIDE.** Asistente dentro de la app con dos proveedores: GitHub Copilot por
  el SDK oficial (`microsoft-copilot-sdk`) o cualquier endpoint compatible con
  OpenAI con clave propia. `lib/aide_backend.py` informa del estado real —sin
  SDK, sin sesión, sin URL, sin clave— con un código de motivo que la interfaz
  traduce; nunca finge que funciona. Sólo se envía el prompt y el contexto que
  el usuario marque, saneado con `lib/report_telemetry.sanitize()`. La respuesta
  llega desde un hilo daemon, así que cruza a la GUI por una señal Qt y no
  tocando widgets desde el hilo del backend.

- **Pruebas:** `tests/test_addons_engine.py` (22), `tests/test_aide_backend.py`
  (16) y `tests/test_privacy_switch_and_addons_ui.py` (21). Las claves nuevas
  están en los 14 idiomas con traducciones curadas
  (`tools/translations_extension.py`), no con texto en inglés.

## 2026-11-25 — quincuagésimo cuarto ciclo

### Corregido — copia del paquete ante bloqueos y estados de los radios

Sin reportes externos nuevos. Se atienden dos de los ocho reportes que el
propietario dejó en el commit `bba72d6`. **Ningún cambio de comportamiento del
engine**: la ley de nombres, el formato `.iflapp`, las plantillas y el contenido
de los paquetes siguen igual.

- **R-6b2f8d43 — el build fallaba con «archivo en uso por otro proceso»
  (Alta):** `create_package()` y `_copy_package_files()` copiaban el paquete con
  `shutil` crudo (`shutil.rmtree(dest)` sin reintentos, `shutil.copytree` y
  `shutil.copy2`), y al fallar la verificación limpiaban con
  `shutil.rmtree(..., ignore_errors=True)`. En Windows, un archivo del paquete
  anterior abierto por otro proceso (antivirus, ejecutable todavía en marcha)
  hacía que la copia lanzara `WinError 32`; la excepción escapaba de `run()`,
  que sólo tiene `finally`, y mataba la QThread del build. Ahora hay un
  `copy_tree()` en `lib/file_ops.py` que reintenta incluso cuando `copytree`
  agrupa los fallos en `shutil.Error` y refresca un paquete existente con
  `dirs_exist_ok=True`; `_copy_package_files()` usa `remove_tree`, `copy_tree` y
  `copy_file` para el proyecto, los archivos obligatorios y los binarios de
  `dist`, y `create_package()` limpia con `remove_tree` y lista con
  `list_directory`. Un fichero que no se libera se registra con `[WARN]` y el
  build termina con un error legible. Queda pendiente de verificación en Windows
  con la traza original, así que **no se marca como resuelto del todo**.
  Reportado por JesusQuijada34 (commit `bba72d6`; caso #4).
- **R-9e5c3d84 — los radios no seguían los estados normal/hover/pressed
  (Baja):** `source/qss/qradiobutton.qss` sólo definía reposo, un hover que
  cambiaba el borde a blanco y checked. Ahora el indicador tiene borde gris en
  reposo, hover con borde y relleno del acento, pressed con borde de 3px del
  mismo acento (crecimiento hacia dentro) y relleno de acento, checked con
  anillo de 5px, `checked:hover`/`checked:pressed` con `ACCENT_HOVER` y
  `disabled` atenuado. `radio_qss()` pasa `TEXT_DIM`, `TEXT_FAINT` y
  `ACCENT_HOVER`. Reportado por JesusQuijada34 (commit `bba72d6`; caso #4).

Pruebas nuevas: `tests/test_engine_isolation.py` (5 casos de copia con bloqueos
simulados `WinError 32`, todos fallan con el código anterior) y
`tests/test_qss_loader.py` (estados del indicador). Suite completa:
1178 pasan, 1 omitido, 64 subtests. `pyflakes` y `py_compile` limpios.
Además, un build real (`create_project_from_templates` + `FlangCompiler.run()`
con backend zipapp) produjo un `.iflapp` de 59 KB que `verify_iflapp()` acepta
(`valid: True`), lo que ejercita de extremo a extremo la copia modificada.

No se prepara release: siguen abiertos R-4f8a2c60 (Q-008/F-003), R-6a1f8c23
(Q-011/F-004), R-8a3f1c72 (Q-020), R-4d9e2b61 (Q-019), R-7c4a1e95 (Q-012),
R-2f8b6a31 (Q-011/F-004), R-5a7d2f16 y R-3c8e4b72. Los seis cambios de engine
aprobados siguen sin confirmación final (`F-001`…`F-006`).

## 2026-11-25 — quincuagésimo tercer ciclo

### Corregido — traducción cruda en el registro de compilación, interfaz sin Pillow y notificación de error sin `pyperclip`

Al cierre del ciclo se integró el commit del propietario `bba72d6`, que aportó
7 aprobaciones con instrucciones y 8 reportes nuevos. De los tres bugs
corregidos en este ciclo, ninguno cambia el comportamiento del engine: la ley
de nombres, el formato `.iflapp`, las plantillas y los paquetes siguen
exactamente igual.

- **R-9c7e4a21 — el aviso de carpeta bloqueada mostraba la clave cruda:** en
  español (idioma por defecto) e inglés, `tr("build_log.folder_locked")`
  devolvía el identificador porque la clave existía en los 12 idiomas
  traducidos pero faltaba en `lang/es.json` y `lang/en.json`. El aviso real era
  «No se pudo eliminar build: build_log.folder_locked». Se añadió la clave a
  ambos catálogos («todavía en uso por otro proceso» / «still in use by another
  process»). La auditoría de i18n ahora recorre también los subpaquetes del
  motor (`lib/blindcubeEngine/`, etc.) y una prueba nueva exige que toda clave
  usada por `tr()` exista en `es.json` y `en.json`. Reportado por
  JesusQuijada34 (auditoría interna; caso #4).
- **R-4b8f2d63 — el framework vendorizado se desactivaba sin Pillow:**
  `lib/leviathan_ui/inmojiTrx.py` importaba `PIL` al cargarse y
  `lib/leviathan_ui/__init__.py` importa ese módulo, así que sin Pillow fallaba
  el `import` de todo el framework: `leviathan_bridge` devolvía `None` y la
  aplicación perdía la barra de título, el splash y los efectos de ventana sin
  avisar. Pillow sólo hace falta para generar iconos. El import quedó protegido,
  `generate_ico()` devuelve `None` con un mensaje claro y `apply_to_app()` usa
  un `QIcon()` vacío; además, `Pillow` se declara en `lib/requirements.txt`.
  Reportado por JesusQuijada34 (auditoría interna; caso #4).
- **R-2e6d9b14 — la notificación de error revienta sin `pyperclip`:**
  `error_handler()` importaba `pyperclip` antes de crear la notificación, y esa
  biblioteca no es una dependencia del proyecto. Sin ella, el propio aviso de
  error lanzaba `ModuleNotFoundError` (y desde un slot de Qt habría abortado el
  proceso). El import vive ahora dentro del botón «Copiar», con el portapapeles
  de Qt como respaldo y un mensaje de log si tampoco está disponible. Reportado
  por JesusQuijada34 (auditoría interna; caso #4).

Pruebas: `tests/test_i18n_curated.py` (nueva comprobación de catálogos de origen
y recorrido recursivo), `tests/test_engine_packages_layout.py` (framework sin
Pillow) y `tests/test_notification_error_handler.py` (2 casos). Suite completa:
1172 pasan, 1 omitido, 64 subtests. `pyflakes` y `py_compile` limpios.

### Integración del commit del propietario `bba72d6`

- Los cambios de este ciclo se rebasaron sobre `bba72d6` sin reescribir el
  commit del propietario (sin force push).
- Se registraron sus 7 respuestas afirmativas: Q-004 (opción A), Q-007, Q-008,
  Q-011, Q-012, Q-013 y Q-014. **Ninguna se aplicó en este ciclo**: la regla de
  mantenimiento exige una confirmación final antes de tocar el engine, y se
  añadieron los bloques `F-001`…`F-006` en `CONFIRM.MD`.
- Se registraron sus 8 reportes nuevos en `bugs.md` (R-8a3f1c72, R-4d9e2b61,
  R-6b2f8d43, R-7c4a1e95, R-2f8b6a31, R-9e5c3d84, R-5a7d2f16 y R-3c8e4b72).
  Quedan pendientes; ninguno se marca como resuelto.
- Se añadieron Q-019 (entorno aislado de compilación) y Q-020 (traducción
  completa al cambiar de idioma) a `CONFIRM.MD`.

No se prepara release: siguen abiertos R-4f8a2c60 (pendiente de Q-008) y
R-6a1f8c23 (pendiente de Q-011); además, el commit `bba72d6` reinició el
periodo de observación con 8 reportes nuevos el 2026-11-25.

## 2026-11-25 — quincuagésimo segundo ciclo

### Corregido — el programa vuelve a arrancar en máquinas sin PyQt6

Sin reportes externos nuevos. Dos hallazgos de la auditoría interna sobre el
arranque sin la dependencia gráfica. Ningún cambio de comportamiento del
engine: la GUI usa PyQt6 como siempre y sólo cambia la rama de respaldo.

- **R-7a5d2c94 — el programa no arrancaba sin PyQt6:** `packagemaker.py`
  abortaba con `NameError: name 'QPushButton' is not defined` (o `pyqtSignal`,
  `QGroupBox`, `QGridLayout`, `Qt`…) al importarse, antes de leer los
  argumentos, así que `--app-version`, `--list-compilers`, `--inspect` y la
  propia TUI no llegaban a ejecutarse; `main()` tiene una rama explícita para
  `not PYQT6_AVAILABLE` que nunca se alcanzaba. Los respaldos de
  `except ImportError` de `packagemaker.py`, `lib/settings_cards.py`,
  `lib/github_login_landing.py`, `lib/github_profile_card.py`,
  `lib/iflapp_ide_dialog.py` y `lib/pm_dashboard.py` estaban incompletos.
  Ahora todos ellos declaran un sustituto inerte `_QtStub` para cada nombre
  importado en el `try`. Esto también cubre el caso real de una máquina con
  PyQt6 instalado pero con `libEGL.so.1` ausente, donde el import falla igual.
  Reportado por JesusQuijada34 (auditoría interna).
- **R-2f6c8a13 — ruido de depuración en cada arranque sin Qt:** la rama sin
  PyQt6 ejecutaba `print("font: none", file=sys.stderr)` al importarse el
  módulo. Se eliminó; `app_font()`/`code_font()` ya devuelven `None`.
  Reportado por JesusQuijada34 (auditoría interna).

Pruebas: `tests/test_cli_without_pyqt6.py` (7 casos nuevos; 6 fallan con el
código anterior). Suite completa: 1168 pasan, 1 omitido, 64 subtests.
`pyflakes` y `py_compile` limpios. Verificado además sin Qt en ejecución real:
`--app-version`, `--list-compilers`, `--list-engines`, `--list-hardening`,
`--list-fonts`, `--ide-scan`, `create --headless` y el menú de la TUI.

No se prepara release: siguen abiertos R-4f8a2c60 (pendiente de Q-008) y
R-6a1f8c23 (pendiente de Q-011), y el requisito de 7 días sin reportes nuevos
continúa en curso desde el 2026-11-22.

## 2026-11-25 — quincuagésimo primer ciclo

### Corregido — los proyectos generados ya declaran su propia versión, su nombre visible y un lanzador que funciona

Sin reportes externos nuevos. Tres hallazgos de la auditoría interna sobre los
artefactos que producen `create` y las plantillas de proyecto. Ningún cambio de
comportamiento del engine: la ley canónica de nombres, el formato `.iflapp` y el
contenido de los paquetes siguen exactamente igual.

- **R-2c7e5a91 — `version.res` declaraba la versión de PackageMaker en todos
  los proyectos:** la plantilla traía `FILEVERSION 5,15,3,0` y
  `PRODUCTVERSION 5,15,3,0` fijos, así que cualquier aplicación creada —por
  ejemplo con versión `2.4.1`— mostraba «Versión de archivo 5.15.3.0» en
  Windows, mientras `StringFileInfo` sí decía `2.4.1`. Ahora
  `build_variables()` publica `FILE_VERSION_NUMERIC`/`PRODUCT_VERSION_NUMERIC`
  mediante el nuevo `numeric_version()` (`1.0.0` → `1,0,0,0`, relleno a cuatro
  campos y límite de `WORD` a 65535) y `lib/projectFactory.create_version_res()`
  rellena las mismas variables en la ruta heredada. Reportado por
  JesusQuijada34 (auditoría interna).
- **R-8d4b1f63 — `create` descartaba el nombre visible (`--name`):** el CLI (y
  la pantalla de creación del TUI, que lo invoca) pasaba el *shortname* también
  como nombre visible, de modo que `details.xml` quedaba con
  `<name>demo</name>`, el README se titulaba `# demo`, el `ProductName` era
  «Influent demo …» y la cabecera `.iflapp` mostraba «App: demo (demo)». Ahora
  se usa el nombre indicado en `--name` (con el *shortname* como respaldo si
  viene vacío); la carpeta y el ejecutable siguen saliendo del *shortname*.
  Reportado por JesusQuijada34 (auditoría interna).
- **R-5a3e9d72 — los `autorun`/`autorun.bat` generados no lanzaban la
  aplicación:** ejecutaban `/usr/bin/python3 ./<app>.py`, una ruta que no
  existe en Termux, macOS o contenedores con otro prefijo, y un `.py` que el
  paquete no incluye (el artefacto es `<app>` o `<app>.pyz`). Además el guion se
  creaba con permisos `0644`, así que `./autorun` respondía «Permission
  denied». Las plantillas ahora se sitúan en su propio directorio y eligen, por
  orden, el binario nativo, el `.pyz` y el guion fuente (con `python3` o
  `python`); `_make_executable()` marca el `autorun` como ejecutable al crear y
  al reparar el proyecto. Reportado por JesusQuijada34 (auditoría interna).

Pruebas: `tests/test_project_template_metadata.py` (11 casos nuevos; los 11
fallan con el código anterior). Suite completa: 1161 pasan, 1 omitido, 64
subtests. `pyflakes` y `py_compile` limpios.

No se prepara release: siguen abiertos R-4f8a2c60 (pendiente de Q-008) y
R-6a1f8c23 (pendiente de Q-011), y el requisito de 7 días sin reportes nuevos
continúa en curso desde el 2026-11-22.

## 2026-11-25 — quincuagésimo ciclo

### Corregido — tres dependencias opcionales dejan de ser obligatorias

Sin reportes externos nuevos. Tres hallazgos de la auditoría interna, todos de
la misma familia: un `import` de una dependencia opcional en el nivel superior
(o dentro de un slot de Qt) impedía arrancar el programa antes de leer los
argumentos. Ningún cambio de comportamiento del engine: el formato de los
paquetes, la ley de nombres y las plantillas siguen exactamente igual.

- **R-7e2d9c14 — el CLI no arrancaba sin `requests`:** `packagemaker.py` hacía
  `import requests` en el nivel superior, aunque sólo se usa para descargar un
  icono por URL. En una máquina sin esa biblioteca, hasta `--app-version`
  terminaba en `ImportError`. Ahora el import está protegido
  (`requests = None`) y la descarga de iconos avisa con
  «requests no está instalado: no se puede descargar el icono» en vez de fallar
  con `AttributeError`. Reportado por JesusQuijada34 (auditoría interna).
- **R-3a8f6b25 — la consola del editor abortaba el proceso con comillas sin
  cerrar:** el campo de entrada de `pmCodeEditor` llama a `shlex.split`, que
  lanza `ValueError` con `pip install "paquete`. La excepción escapaba del slot
  `returnPressed` y PyQt6 abortaba el editor, perdiendo el trabajo sin guardar.
  `_execute_input` y `run_command` capturan el error y escriben
  «[ERROR] Comando no válido: …» en la consola; `run_command` devuelve `False`.
  Reportado por JesusQuijada34 (auditoría interna).
- **R-9d5c1e73 — el updater headless no arrancaba sin PyQt6:** `updater.py` y
  `lib/coreUpdater/workers.py` importaban PyQt6 sin respaldo, así que
  `--version`, `--check` y `--install --silent` fallaban en un servidor sin
  interfaz. Ahora el updater usa sustitutos inertes cuando falta Qt, el worker
  de instalación silenciosa se ejecuta de verdad y las rutas que exigen ventana
  responden «esta operación necesita PyQt6 … usa --silent» con código 1. Con
  PyQt6 instalado el comportamiento es idéntico. Reportado por
  JesusQuijada34 (auditoría interna).

Pruebas: `tests/test_cli_without_requests.py` (2 nuevas),
`tests/test_editor_console_command_parsing.py` (4 nuevas) y 6 casos nuevos en
`tests/test_updater_optional_dependencies.py`. Suite completa: 1150 pasan, 1
omitido, 64 subtests. `pyflakes` y `py_compile` limpios.

No se prepara release: siguen abiertos R-4f8a2c60 (pendiente de Q-008) y
R-6a1f8c23 (pendiente de Q-011), y el requisito de 7 días sin reportes nuevos
continúa en curso desde el 2026-11-22.

## 2026-11-25 — cuadragésimo noveno ciclo

### Corregido — los acentos vuelven a pasar la puerta estricta y el updater deja de lanzar tracebacks con metadatos no canónicos

Sin reportes externos nuevos. Tres hallazgos de la auditoría interna sobre la
validación previa a crear/compilar y sobre el actualizador. Ningún cambio de
comportamiento del engine: el nombre canónico, las plantillas y el contenido de
los paquetes siguen exactamente igual.

- **R-6f3a9d21 — un fabricante o nombre interno con acentos bloqueaba la
  creación y la compilación:** `lib/blindcubeEngine/build_validation.py`
  comparaba el texto tal cual con `^[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*$`, así que
  `Jesús`, `Ñandú` o `café` se rechazaban con «usa solo letras, números o
  guiones» aunque la ley de nombres los translitera a ASCII desde Q-002
  (`Jesús` → `Jesus`, `Ñandú` → `Nandu`). La puerta estricta juzgaba un valor
  distinto del que produce el formatter. Ahora valida
  `ProjectNameFormatter.transliterate(value)`: los segmentos realmente
  inválidos (`My Company.`, `a_b`, `in fluent`, `a/b`) siguen bloqueados y un
  valor compuesto sólo por marcas combinantes sigue contando como vacío.
  Reportado por JesusQuijada34 (auditoría interna).
- **R-9b4c7e52 — `updater.py --check`/`--silent` lanzaba `ValueError` con
  metadatos remotos no canónicos:** `_fR()` (`lib/coreUpdater/core.py`) pasaba
  la versión, el publisher y el app remotos a
  `ProjectNameFormatter.format_iflapp_filename()`, que lanza `ValueError` con
  una etiqueta como `1.0 beta` o un publisher como `My Company.`. La excepción
  escapaba del CLI y del `update_app()` silencioso. Ahora se registra
  `[WARN] Metadatos remotos no canónicos; se omite el .iflapp` y se devuelve
  `None`, que los llamadores ya interpretaban como «no hay paquete»; un nombre
  canónico produce exactamente la misma URL que antes. Reportado por
  JesusQuijada34 (auditoría interna).
- **R-2e8f4a17 — la sonda de URL del updater dejaba escapar errores de
  validación sin `requests`:** `_check_url_exists()` sólo capturaba
  `OSError`/`URLError` en el respaldo `urllib`. Una URL con acentos
  (`Jesús.iflapp`) lanzaba `UnicodeEncodeError` y una con espacios o un byte
  NUL `http.client.InvalidURL`. Ahora el respaldo captura
  `(OSError, ValueError, urllib.error.URLError, http.client.HTTPException)` y
  la rama de `requests` añade `ValueError`: una URL imposible se trata como
  «no existe», igual que un 404. Reportado por JesusQuijada34 (auditoría
  interna).

Registrado sin implementar (pendiente de aprobación en `CONFIRM.MD`):

- **Q-018 — el build del CLI no valida `details.xml`:** con
  `<version></version>`, `packagemaker.py --buildthis` termina con éxito,
  empaqueta `…v1.0-…` cayendo a `v1.0` en silencio y deja dentro del paquete un
  `details.xml` con la versión vacía. Es un cambio de comportamiento del
  comando, así que se pregunta si debe rechazar (`[ERROR]`, código 1) o sólo
  avisar.

Pruebas: `tests/test_build_validation_accents.py` (11 nuevas) y
`tests/test_updater_noncanonical_metadata.py` (9 nuevas); 16 de las 20 fallan
con el código anterior (comprobado con `git stash` de
`lib/blindcubeEngine/build_validation.py` y `lib/coreUpdater/core.py`). Suite
completa: 1138 pasan, 1 omitido, 64 subtests. `pyflakes` y `py_compile` limpios.

## 2026-11-25 — cuadragésimo octavo ciclo

### Corregido — el asistente ya avisa antes de sobrescribir un proyecto, los iconos SVG vuelven a dibujarse y la suite deja de tocar la configuración del usuario

Sin reportes externos nuevos. Tres hallazgos de la auditoría interna sobre el
diálogo de creación de proyectos, el gestor de iconos y el aislamiento de la
propia suite. Ningún cambio de comportamiento del engine: el nombre canónico,
las plantillas y el contenido de los paquetes siguen exactamente igual.

- **R-4f7a2c91 — crear un proyecto existente lo sobrescribía sin preguntar:**
  `_ejecutarCreacionProyecto` comprobaba `rutaBase/nombreProyecto` (el nombre
  libre del formulario) pero escribía en la carpeta canónica
  `Publisher.app.vX.x-YY.MM-HH.MM-Plataforma`. Las dos rutas nunca coinciden,
  así que el aviso «¿Deseas sobrescribirla?» no aparecía y se regeneraban el
  guion del usuario, `details.xml` y el resto de archivos. Ahora el nombre
  canónico y su marca temporal se calculan antes de la comprobación y el aviso
  usa esa misma ruta. Reportado por JesusQuijada34 (auditoría interna).
- **R-8b2d4e17 — todos los iconos del gestor se perdían y una instalación de
  solo lectura lo abortaba:** `lib/iconManager.py` importaba `QSvgRenderer`
  desde `PyQt6.QtSvgWidgets` (que sólo expone el widget), así que
  `PYQT6_AVAILABLE` quedaba en `False` y `load_svg()` devolvía `None` siempre;
  la tarjeta «Abrir con» se quedaba sin icono. Además el constructor creaba
  `assets/icons` sin protección y `Path.exists()` propagaba `PermissionError`
  con un padre inaccesible. Ahora el renderer se importa de `PyQt6.QtSvg` (con
  respaldo), el `mkdir` tolera `OSError` y las rutas se comprueban con
  `lib.file_ops.path_exists`. Reportado por JesusQuijada34 (auditoría interna).
- **R-5a9c3e72 — la suite escribía en el `data/pm.data` real y desviaba
  `BASE_DIR` a `/tmp`:** los tests que construyen la GUI guardaban ajustes en
  el almacén global, que al ejecutar `pytest` es el archivo real del usuario.
  El guardado dejaba `BASE_DIR` con la ruta temporal del test y un test
  posterior la persistía, de modo que el CLI creaba los proyectos dentro de
  `…/pytest-N/.../proyectos`. `tests/conftest.py` instala ahora un almacén en
  una carpeta temporal antes de importar `packagemaker`; la configuración real
  queda intacta. Reportado por JesusQuijada34 (auditoría interna).

Pruebas: `tests/test_create_project_overwrite_guard.py` (3 nuevas),
`tests/test_icon_manager_readonly.py` (5 nuevas) y
`tests/test_suite_store_isolation.py` (3 nuevas); 10 de las 11 fallan con el
código anterior (comprobado restaurando los tres archivos con `git checkout`).
Suite completa: 1118 pasan, 1 omitido, 64 subtests.

## 2026-11-25 — cuadragésimo séptimo ciclo

### Corregido — el updater silencioso ya no miente, la desinstalación de Python portable borra de verdad y el TUI sobrevive a una versión corta

Sin reportes externos nuevos. Tres hallazgos de la auditoría interna sobre el
actualizador en modo silencioso, el gestor de Python portable y el asistente de
creación de la TUI. Ningún cambio de comportamiento del engine: las ventanas de
actualización, el descubrimiento de instalaciones y el nombre canónico de los
proyectos siguen exactamente igual; sólo dejan de reportarse como éxito las
operaciones que no lo fueron.

- **R-2d5b8f41 — `updater.py --install --silent` daba por instalado un paquete
  corrupto:** `install_iflapp(..., silent=True)` ignoraba el resultado del
  worker, que captura la excepción y emite `finished(False, …)`; en modo
  silencioso nadie escucha esa señal. Un `.iflapp` ilegible terminaba con
  `OK: Instalación completada` y código de salida `0`. Igual en
  `_update_from_exe(..., silent=True)` con un setup que devolvía un código
  distinto de cero. Ahora los tres workers devuelven `True`/`False` y guardan el
  mensaje en `self.error`, y el instalador propaga el fallo. Reportado por
  JesusQuijada34 (auditoría interna).
- **R-9f3c1a72 — desinstalar un Python portable decía «desinstalado» sin
  borrar la carpeta:** `uninstall_version()` usaba
  `shutil.rmtree(..., ignore_errors=True)`, que descarta los errores y devolvía
  `True` con el árbol intacto, además de eliminar el registro de la instalación;
  `Path.exists()` sobre un padre inaccesible lanzaba `PermissionError` desde el
  slot de Qt. Ahora usa `lib.file_ops.remove_tree` (reintenta y confirma), sólo
  borra el registro si el borrado se verificó, no lanza con rutas ilegibles y
  el diálogo de intérpretes avisa del fallo con un `QMessageBox` en lugar de
  callarse. Reportado por JesusQuijada34 (auditoría interna).
- **R-6b8e4d25 — el TUI moría al crear un proyecto con versión de un solo
  componente:** tras un `create` correcto, `_screen_create` recalculaba el
  nombre con `version.split("-")[0]`; con `2` el formatter lanzaba `ValueError`
  y el TUI terminaba en traceback. Además pasaba publisher y slug en
  minúsculas, así que la ruta mostrada no coincidía con la carpeta real. Ahora
  usa `normalize_version_base` y los mismos valores que la CLI. Reportado por
  JesusQuijada34 (auditoría interna).

Pruebas: `tests/test_updater_silent_status.py` (4 nuevas),
`tests/test_python_portable_uninstall.py` (4 nuevas) y
`tests/test_tui_create_naming.py` (3 nuevas); 7 de ellas fallan con el código
anterior. Suite completa: 1107 pasan, 1 omitido, 64 subtests.

## 2026-11-25 — cuadragésimo sexto ciclo

### Corregido — traductor automático sin caídas ni congelaciones, y zipapp con la codificación declarada

Sin reportes externos nuevos. Tres hallazgos de la auditoría interna sobre la
ruta de traducción automática y sobre la detección del punto de entrada del
backend `zipapp`. Ningún cambio de comportamiento del engine: un guion UTF-8 se
lee igual que antes, las traducciones locales no cambian y la compilación sólo
recupera la clasificación correcta de los guiones con cookie de codificación.

- **R-7b2e9c41 — una respuesta no UTF-8 del traductor abortaba `tr()`:**
  `_auto_translate_google` no capturaba `UnicodeDecodeError` (cuerpo en
  latin-1 desde un portal cautivo o un proxy) ni `http.client.HTTPException`
  (cuerpo truncado), así que la excepción escapaba de `tr()` hasta el
  constructor de la ventana: con la interfaz en un idioma distinto de español,
  la aplicación no llegaba a abrirse. Ahora la captura es
  `(OSError, ValueError, TypeError, KeyError, IndexError,
  http.client.HTTPException)` y se devuelve el texto original. Reportado por
  JesusQuijada34 (auditoría interna).
- **R-4e8a1d63 — el traductor automático repetía el timeout en cada cadena:**
  cada `tr()` sin traducción local lanzaba una petición nueva y, sin red,
  pagaba hasta 8 s de timeout en el hilo de la interfaz (páginas con decenas de
  etiquetas quedaban congeladas y volvían a pagarlo al repintar). Ahora un
  fallo de transporte deja el par de idiomas en enfriamiento durante 60 s
  (`_AUTO_TRANSLATE_COOLDOWN_SECONDS`); cambiar de idioma lo borra y reintenta
  al momento, y una respuesta 200 con formato inesperado no activa el
  enfriamiento. Reportado por JesusQuijada34 (auditoría interna).
- **R-9c3f6a25 — un guion con codificación declarada perdía el `main` en
  zipapp:** `compilers._defines_main()` leía el guion con
  `read_text(encoding="utf-8")`, así que un proyecto guardado en ANSI (cookie
  `# -*- coding: cp1252 -*-`) no se podía decodificar y el backend concluía que
  no había `main()`: el `.pyz` se generaba con el punto de entrada de reserva.
  Ahora usa `read_python_source` (PEP 263), como el resto del motor. Reportado
  por JesusQuijada34 (auditoría interna).

Pruebas: `tests/test_i18n_translate_robustness.py` (8 nuevas) y
`tests/test_page_action_bar_and_compilers.py` (2 nuevas); 7 de ellas fallan con
el código anterior. Suite completa: 1096 pasan, 1 omitido, 64 subtests.

## 2026-11-24 — cuadragésimo quinto ciclo

### Corregido — rutas bloqueadas que aún escapaban de `pathlib`

Sin reportes externos nuevos. Tres hallazgos de la auditoría interna en la
familia de R-9e3b7a51, R-6f4b8a92 y R-8c4a1f62: comprobaciones con
`Path.is_file()`/`exists()`/`is_dir()` heredadas de antes del endurecimiento, y
un `OSError` sin traducir en el sandbox y en el removedor generado. En Python
3.13 esas llamadas propagan `PermissionError` cuando el directorio padre no es
accesible. Ningún cambio de comportamiento del engine: un proyecto legible, un
workspace accesible y una instalación normal se tratan exactamente igual.

- **R-7b4e2c19 — `--ide-scan`/IDE se negaba a escanear un proyecto con rutas
  ilegibles:** `lib/iflapp_ide.py` comprobaba `details.xml`,
  `config/settings.json`, el icono y la estructura con `pathlib` sin protección,
  y `read_details()` sólo capturaba `ET.ParseError`. Con `details.xml` sin
  permiso de lectura, el CLI respondía `[ERROR] [Errno 13] Permission denied`
  sin listar guiones y el panel del IDE no abría el proyecto. Ahora
  `read_details()` captura `(ET.ParseError, OSError)` y el escaneo usa
  `lib.file_ops` (`path_exists`, `path_is_file`, `path_is_dir`), que degradan a
  «no existe»: se listan los guiones y se usan metadatos por defecto. Reportado
  por JesusQuijada34 (auditoría interna).
- **R-3c9d5e21 — el sandbox dejaba escapar `PermissionError`:** `run()` sólo
  traducía `FileNotFoundError` y `TimeoutExpired`. Con un *workspace* que
  existe pero no es accesible, `subprocess.run(cwd=...)` lanzaba
  `PermissionError`, rompiendo el contrato de devolver siempre un
  `SandboxResult` y pudiendo abortar la `QThread` del build. Ahora
  `except OSError` devuelve código 126 (no ejecutable), igual que
  `mexf_debugger`; `run_and_verify_binary()` informa de un binario no accesible
  con `-1` en vez de lanzar. Reportado por JesusQuijada34 (auditoría interna).
- **R-8e1f6a24 — el removedor generado abortaba con un acceso directo o árbol
  bloqueado:** el `removeme.py` autónomo comprobaba los accesos directos con
  `Path.is_file()` y borraba con `unlink()`/`rmtree()` sin protección. Un
  acceso directo en una carpeta sin permisos o un árbol de instalación
  bloqueado lanzaba `PermissionError` con traceback (y en modo GUI podía
  abortar el removedor). Ahora los accesos directos ilegibles se omiten con
  aviso, el árbol se trata de forma defensiva y `main()` traduce `OSError` a
  código 1 sin traceback; `--silent` sigue sin ruido. Reportado por
  JesusQuijada34 (auditoría interna).

Pruebas: `tests/test_iflapp_ide.py` (3 nuevas), `tests/test_iflapp_dropper_sandbox.py`
(2 nuevas) y `tests/test_mexf_asksome.py` (2 nuevas); todas fallan con el código
anterior. Suite completa: 1086 pasan, 1 omitido, 64 subtests.

## 2026-11-24 — cuadragésimo cuarto ciclo

### Corregido — un `details.xml` ilegible ya no aborta MoonFix ni el dashboard

Sin reportes externos nuevos. Dos hallazgos de la auditoría interna, en la
familia de R-9e3b7a51 y R-6f4b8a92: `ET.parse()` protegido sólo contra
`ET.ParseError` cuando el archivo existe pero no se puede leer. En POSIX
permisos, en Windows un bloqueo exclusivo; en ambos casos el `PermissionError`
escapaba de un slot de Qt y PyQt6 abortaba el proceso. Ningún cambio de
comportamiento del engine: un `details.xml` legible se procesa exactamente
igual.

- **R-7a2c9e14 — el asistente MoonFix cae con `details.xml` ilegible:**
  `MoonFixWizard.create_project_page()` construye la página del proyecto dentro
  del `__init__` del diálogo. Si `details.xml` no se podía leer, la excepción
  subía desde la construcción y mataba la aplicación. Ahora captura también
  `OSError` y la página se crea con los valores por defecto; MoonFix puede
  regenerar el archivo desde las plantillas. Reportado por JesusQuijada34
  (auditoría interna).
- **R-8f3d1b62 — «Abrir proyecto» del dashboard cae con `details.xml`
  ilegible:** `DashboardWindow._open_as_pm_project()` hacía lo mismo en el slot
  del botón «Proyecto PackageMaker». Ahora captura `(ET.ParseError, OSError)` y,
  sin metadatos, cae al escaneo de guiones `.py`, que ya toleraba `OSError`.
  Reportado por JesusQuijada34 (auditoría interna).

Pruebas: `tests/test_gui_unreadable_paths.py` (2 nuevas; fallan con el código
anterior). Suite completa: 1079 pasan, 1 omitido, 64 subtests.

## 2026-11-24 — cuadragésimo tercer ciclo

### Corregido — un `.mexf` con `.nan`/`.inf` emitía JSON no válido

Sin reportes externos nuevos. Un hallazgo de auditoría interna en la misma
familia que R-7b3a9e58 y R-8d4c1e67: datos externos con números no finitos que
llegan a una salida JSON. Ningún cambio de comportamiento del engine: un
`.mexf` cuyos valores son finitos o de texto se procesa exactamente igual.

- **R-4c9e2b71 — `--shell-plan-json` y el `.mexf` canónico podían emitir
  `NaN`/`Infinity`:** `yaml.safe_load()` convierte `.nan`, `.inf` y `-.inf` en
  `float` no finitos, y el JSON legacy puede producirlos con `1e400`
  (decodifica a `inf`). `_json_safe()` los devolvía tal cual porque son
  `float`, así que `json.dumps()` los escribía como `NaN`/`Infinity`, que no
  son JSON válido (RFC 8259). Los consumidores estrictos (`jq`, `JSON.parse`)
  rechazaban la salida de `--shell-plan-json`, y el `.mexf` canónico que
  `--compile-mexf` incrusta en el `.asksome` quedaba con la misma marca. Ahora
  `_json_safe()` convierte los `float` no finitos a su texto (`"nan"`, `"inf"`,
  `"-inf"`), coherente con lo que ya hacía `plan_from_document()` con
  `environments`; el parseo del JSON legacy aplica la misma normalización que
  el YAML. Reportado por JesusQuijada34 (auditoría interna).

### Corregido — una ruta no textual en `pm.data` tumbaba el arranque

Otro hallazgo de la auditoría interna, en la misma familia que R-1f4a7c92 y
R-9c1e5b74: valores de `data/pm.data` con el tipo equivocado que llegaban a una
API del sistema antes de pintar la ventana. Sin cambios de comportamiento del
engine: una configuración válida se lee exactamente igual.

- **R-4a7f2c93 — `base_dir`/`fluthin_apps` como objeto, lista o número:** el
  `os.makedirs()` que `packagemaker.py` ejecuta al importarse recibía el valor
  tal cual y moría con `TypeError: expected str, bytes or os.PathLike object`.
  Una cadena con byte NUL lanzaba `ValueError: embedded null byte`, que el
  `except OSError` tampoco capturaba. Afectaba a la GUI y a cualquier acción del
  CLI. Ahora `pm_data.coerce_text()` filtra los valores no textuales,
  `load_merged_app_config()` repara las rutas corruptas con el valor por defecto
  y la migración desde `config/settings.json` ignora rutas no textuales; el
  `makedirs` de arranque captura también `TypeError`/`ValueError` como red
  final. Reportado por JesusQuijada34 (auditoría interna).

### Corregido — un `language` no textual abortaba el arranque

- **R-8d3e6b15 — `AttributeError: 'dict' object has no attribute 'lower'`:**
  el arranque pasaba `config["LANGUAGE"]` a `i18n.initialize()`, que hacía
  `lang.lower()`. Un idioma guardado como objeto, lista o número cerraba la
  aplicación antes de mostrar la ventana. `to_legacy_app_config()` devuelve
  ahora `"es"` para valores no textuales y `I18nManager.load_translation()`
  normaliza con `str()` y cae a `"es"` si el código no está en
  `SUPPORTED_LANGUAGES`. Reportado por JesusQuijada34 (auditoría interna).

### Corregido — un acento no hexadecimal abortaba las notificaciones

- **R-2f5c9a71 — `ValueError` al construir una notificación con acción
  `primary`:** `NotificationWidget._darken_color()` parseaba el acento con
  `int(valor[i:i+2], 16)` sin validar. Con un `custom_accent_color` que no era
  `#RRGGBB`, el botón «Copiar error» del reporte o «Ver detalles» de un fallo
  de compilación lanzaba `ValueError` dentro de un slot y PyQt6 abortaba el
  proceso. `design_tokens.normalize_accent()` valida el formato y lo aplican
  `active_accent()` y `packagemaker.get_accent_color()`; `_darken_color()`
  devuelve la entrada sin cambios si no es hexadecimal. Reportado por
  JesusQuijada34 (auditoría interna).

### Revisión de reportes e issues

- Sin reportes nuevos en `bugs.txt` ni en el issue #4 y sin pull requests
  abiertos.
- Bugs abiertos: **R-4f8a2c60** (splash, espera Q-008) y **R-6a1f8c23**
  (arrastre con la ventana maximizada, espera Q-011). No se han tocado: ambos
  son cambios de engine pendientes de aprobación.
- `CONFIRM.MD`: sin respuestas nuevas del propietario desde `0ac5457`. Las
  preguntas Q-004, Q-007, Q-008 y Q-011…Q-014 siguen pendientes.
- Hallazgo sin cambio de código: `--engine flatcube` sobrescribe el
  `--compiler` explícito con `pyinstaller` (`get_engine()` fuerza
  `engine.backend`). Es el backend declarado por el motor legacy; no se
  modifica sin aprobación y queda como observación, no como solicitud.

### Verificación

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 1077 pasan, 1
  omitido, 64 subtests; `pyflakes` y `py_compile` limpios.
- Pruebas nuevas del primer bloque: 3 (2 en `tests/test_mexf_shell.py` y 1 en
  `tests/test_mexf_asksome.py`); las 3 fallan con el código anterior
  (comprobado con `git checkout` de `lib/mexf_parser.py`).
- Reproducción real del primer bloque: `--shell-plan-json` con
  `shortcuts: {Ctrl+N: .nan}` y con el JSON legacy
  `{"shortcuts": {"Ctrl+O": 1e400}}` imprimía `NaN`/`Infinity`; ahora imprime
  `"nan"`/`"inf"` y un parser estricto lo acepta.
- Pruebas nuevas del segundo bloque: 31 en
  `tests/test_corrupt_user_config_startup.py`. Reproducción previa: un
  `data/pm.data` con `base_dir` como objeto daba `TypeError` en `os.makedirs`
  al importar `packagemaker`; `language` como objeto daba `AttributeError` en
  `i18n.load_translation`; `custom_accent_color: "azul"` daba `ValueError` al
  construir una notificación con acción `primary`. Tras el arreglo,
  `--app-version` arranca con la carpeta por defecto, el idioma cae a `es` y la
  notificación se construye sin error.
- No se prepara release: el periodo de observación sigue en curso y el
  requisito de 7 días sin reportes nuevos no se cumple.

## 2026-11-24 — cuadragésimo segundo ciclo

### Corregido — comandos `.mexf` con byte NUL y escalares YAML no JSON

Sin reportes externos nuevos. Dos hallazgos de auditoría interna en la misma
familia que el ciclo anterior: un `ValueError` de `subprocess` que escapaba del
depurador y un `TypeError` de `json.dumps` que escapaba de la compilación.
Ningún cambio de comportamiento del engine: un `.mexf` con comandos lanzables y
escalares JSON funciona exactamente igual.

- **R-3a7f2d84 — un comando `.mexf` con byte NUL lanzaba traceback en el
  depurador:** `default_runner()` traducía `FileNotFoundError` a 127,
  `TimeoutExpired` a 124 y `OSError` a 126, pero `subprocess` señala con
  `ValueError: embedded null byte` un `executable`, un argumento, un valor de
  entorno o un `cwd` con un byte NUL. Un `.mexf` puede declarar ese texto, así
  que `--debug-mexf --debug-run` mostraba el traceback completo y, desde el
  diálogo del editor (slot de Qt), PyQt6 abortaba el proceso. Ahora
  `default_runner()` captura también `ValueError` y devuelve 126 con el
  mensaje; el paso queda `failed` y el depurador continúa. Reportado por
  JesusQuijada34 (auditoría interna).
- **R-8d4c1e67 — un `.mexf` con escalares YAML no JSON lanzaba `TypeError` al
  compilar:** `yaml.safe_load()` produce fechas, `set`, `bytes` y tuplas, y
  permite alias recursivos; `parse_mexf()` los aceptaba y
  `canonicalize_mexf()` fallaba después con `TypeError: Object of type date is
  not JSON serializable` o `ValueError: Circular reference detected`.
  `--compile-mexf` mostraba el traceback porque sólo captura
  `MexfCompileError`/`OSError`, y en la GUI no se generaba el artefacto.
  Ahora `_json_safe()` normaliza el documento al leerlo y antes de
  serializarlo (fechas a ISO 8601, `set` a lista ordenada, `bytes` a base64,
  tuplas a listas, claves y tipos desconocidos a texto) y rechaza la recursión
  con `MexfError`. Reportado por JesusQuijada34 (auditoría interna).

### Revisión de reportes e issues

- Sin reportes nuevos en `bugs.txt` ni en el issue #4 y sin pull requests
  abiertos.
- Bugs abiertos: **R-4f8a2c60** (splash, espera Q-008) y **R-6a1f8c23**
  (arrastre con la ventana maximizada, espera Q-011). No se han tocado: ambos
  son cambios de engine pendientes de aprobación.
- `CONFIRM.MD`: sin respuestas nuevas del propietario desde `0ac5457`. Q-004,
  Q-007, Q-008 y Q-011…Q-014 siguen pendientes.

### Verificación

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 1043 pasan, 1
  omitido, 64 subtests; `pyflakes` y `py_compile` limpios.
- Pruebas nuevas: 7 (4 en `tests/test_mexf_asksome.py` y 3 en
  `tests/test_mexf_debugger.py`); las 7 fallan con el código anterior
  (comprobado con `git stash` de `lib/mexf_parser.py` y
  `lib/mexf_debugger.py`).
- Reproducción real: `--debug-mexf --debug-run` con `executable:
  "python\u0000x"` respondía `ValueError: embedded null byte`; ahora informa
  `[ failed] … 126`. Un `.mexf` con `released: 2024-01-01` abortaba
  `--compile-mexf` con `TypeError`; ahora genera el `.asksome`, y un alias
  recursivo responde `[ERROR] … referencia circular`.
- No se prepara release: el periodo de observación sigue en curso y el
  requisito de 7 días sin reportes nuevos no se cumple.

## 2026-11-24 — cuadragésimo primer ciclo

### Corregido — `.mexf` YAML con claves legacy y traductor automático

Sin reportes externos nuevos. Dos hallazgos de auditoría interna: una
excepción fuera del contrato del parser `.mexf` y un `TypeError` que escapaba
de un slot de Qt al cambiar de idioma. Ningún cambio de comportamiento del
engine: un `.mexf` YAML v1 válido y una traducción correcta funcionan
exactamente igual.

- **R-5d1c7a83 — un `.mexf` YAML con claves legacy lanzaba `JSONDecodeError`
  con traceback:** `detect_mexf_format()` clasificaba como `legacy-json`
  cualquier documento con `extensions`, `file_associations` o `context_menus`
  en la raíz, aunque el texto fuera YAML. `parse_mexf()` volvía a leer el
  archivo y lo pasaba a `json.loads()`, que lanzaba `JSONDecodeError`; como no
  es `MexfError` ni `OSError`, `--compile-mexf`, `--shell-plan` y
  `--debug-mexf` mostraban el traceback completo. Ahora la clasificación se
  hace sobre el texto ya leído (`_classify_mexf_text`), sólo es `legacy-json`
  el JSON real, y `parse_mexf()` traduce cualquier fallo del JSON a
  `MexfError`. Reportado por JesusQuijada34 (auditoría interna).
- **R-8c2f4b17 — una respuesta inesperada del traductor automático abortaba la
  interfaz:** `_auto_translate_google()` indexaba la respuesta (`payload[0]`,
  `p[0]`) sin validar su forma. Un portal cautivo o un proxy que contesta 200
  con `5`, `true`, `null` o listas de números provocaba `TypeError`, no
  capturado, dentro de `tr()`; en un slot de Qt eso cierra el proceso con
  `Fatal Python error: Aborted`. Ahora la respuesta debe ser la lista de
  segmentos esperada y, si no lo es, se devuelve el texto original. Reportado
  por JesusQuijada34 (auditoría interna).

### Revisión de reportes e issues

- Sin reportes nuevos en `bugs.txt` ni en el issue #4 y sin pull requests
  abiertos.
- Bugs abiertos: **R-4f8a2c60** (splash, espera Q-008) y **R-6a1f8c23**
  (arrastre con la ventana maximizada, espera Q-011). No se han tocado: ambos
  son cambios de engine pendientes de aprobación.
- `CONFIRM.MD`: sin respuestas nuevas del propietario desde `0ac5457`. Q-004,
  Q-007, Q-008 y Q-011…Q-014 siguen pendientes.

### Verificación

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 1036 pasan, 1
  omitido, 64 subtests; `pyflakes` y `py_compile` limpios.
- Pruebas nuevas: 12 (3 en `tests/test_mexf_asksome.py` y 9 en
  `tests/test_i18n_translate_robustness.py`); 8 de ellas fallan con el código
  anterior (comprobado con `git stash` de `lib/mexf_parser.py` y
  `lib/i18n.py`).
- Reproducción real: `--compile-mexf`, `--shell-plan` y `--debug-mexf` sobre un
  `.mexf` YAML con `extensions:` responden `[ERROR] … Formato .mexf
  desconocido` y código 1 (antes `JSONDecodeError` con traceback).
- No se prepara release: el periodo de observación sigue en curso y el
  requisito de 7 días sin reportes nuevos no se cumple.

## 2026-11-24 — cuadragésimo ciclo

### Corregido — tracebacks en `--build-removeme` y en el depurador `.mexf`

Sin reportes externos nuevos. Dos hallazgos de auditoría interna en la misma
familia que los ciclos anteriores: una comprobación de ruta sin proteger y un
`OSError` que escapaba del lanzador de comandos. Ningún cambio de comportamiento
del engine: con una instalación normal y un `.mexf` con comandos ejecutables
todo funciona exactamente igual.

- **R-9e1a4c72 — `--build-removeme` lanzaba traceback con una raíz de
  instalación ilegible:** `read_record()` llamaba a `Path.is_file()` sin
  protección y `pathlib` propaga `PermissionError` cuando el directorio padre no
  es accesible; el CLI sólo captura `AsksomeInstallError`, así que mostraba el
  traceback completo. Ahora el fallo se traduce a `AsksomeInstallError` con un
  mensaje legible y `compile_removeme_binary()` usa `path_is_file()` para
  conservar su contrato de devolver `None` cuando no puede compilar.
- **R-4c8b2e91 — un comando `.mexf` no ejecutable abortaba el depurador:**
  `default_runner()` sólo capturaba `FileNotFoundError` y `TimeoutExpired`.
  Un `executable` sin permiso de ejecución (o un `cwd` inaccesible) hacía que
  `subprocess.run()` lanzara `PermissionError` fuera del motor: el CLI
  `--debug-mexf --debug-run` mostraba un traceback y el botón de ejecución real
  del editor `.mexf` abortaba la app. Ahora devuelve `126` con el mensaje, el
  paso queda `failed` y el resto de la sesión de depuración continúa.

### Revisión de reportes e issues

- Sin reportes nuevos en `bugs.txt` ni en el issue #4 y sin pull requests
  abiertos.
- Bugs abiertos: **R-4f8a2c60** (splash, espera Q-008) y **R-6a1f8c23**
  (arrastre con la ventana maximizada, espera Q-011). No se han tocado: ambos
  son cambios de engine pendientes de aprobación.
- `CONFIRM.MD`: sin respuestas nuevas del propietario desde `0ac5457`. Q-004,
  Q-007, Q-008 y Q-011…Q-014 siguen pendientes.

### Verificación

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 1024 pasan, 1
  omitido, 64 subtests; `pyflakes` y `py_compile` limpios.
- Pruebas nuevas: 3 (`tests/test_mexf_asksome.py` y
  `tests/test_mexf_debugger.py`); las 3 fallan con el código anterior
  (comprobado con `git stash` de los dos módulos tocados).
- Reproducción real: `--build-removeme myapp --install-root <raíz 000>` muestra
  «No se pudo acceder al registro de instalación…» y código 1 (antes
  `PermissionError` con traceback); `--debug-mexf … --debug-run` con un
  `executable` `0644` informa «el comando … falló con código 126» (antes
  `PermissionError` con traceback).
- No se prepara release: el periodo de observación sigue en curso y el
  requisito de 7 días sin reportes nuevos no se cumple.

## 2026-11-24 — trigésimo noveno ciclo

### Corregido — depurador, `pm.data` y cabeceras con valores extremos

Sin reportes externos nuevos. Cuatro hallazgos de auditoría interna; dos
completan la familia PEP 263 del ciclo anterior y dos cierran huecos de
robustez ante JSON válido con números no finitos. Ningún cambio de
comportamiento del engine: un proyecto UTF-8 y un `pm.data`/paquete normal se
comportan exactamente igual que antes.

- **R-2a9f4d17 — el depurador rechazaba fuentes con declaración PEP 263:**
  `trace_script()` (base de `--ide-debug` y del depurador del IDE) leía con
  `encoding="utf-8"` fijo, así que un `app.py` en ANSI con su *coding cookie*
  daba `[ERROR] UnicodeDecodeError`. Ahora compila con `read_python_source()` y
  un fuente no decodificable se reporta como `SyntaxError` legible.
- **R-9c4d2f61 — el detector de dependencias del editor ignoraba PEP 263:**
  `DependencyChecker._detect_imports()` (pmCodeEditor) lanzaba
  `UnicodeDecodeError` dentro de la QThread y `_write_requirements_txt()` no
  podía leer un `requirements.txt` no UTF-8. Ahora usa `read_python_source()`
  (con escaneo tolerante si el fuente no es decodificable) y tolera
  `OSError`/`UnicodeDecodeError` al leer el archivo previo.
- **R-5e8c1b42 — `pm.data` con números no finitos impedía arrancar:**
  `coerce_int()`/`coerce_float()` no capturaban `OverflowError`. `1e400` es
  JSON válido y se decodifica como infinito, así que `"sidebar_accent_width":
  1e400` mataba el arranque de la GUI y `"card_opacity": 1e400` rompía el
  guardado de Configuración (`int(inf * 100)` en un slot). Las coerciones
  rechazan ahora los valores no finitos con `math.isfinite()` y conservan los
  enteros grandes legítimos.
- **R-7b3a9e58 — cabeceras `.iflapp`/`.run` con números no finitos:**
  `_require_int()` y `_read_section()` no capturaban `OverflowError`, así que
  una cabecera con `"size": 1e400` mostraba «cannot convert float infinity to
  integer» en vez de `IflappError`; `read_dropper_header()` además dejaba
  escapar el `OSError` del `.run`. Ambos traducen ahora a `IflappError`.

### Revisión de reportes e issues

- Sin reportes nuevos en `bugs.txt` ni en el issue #4 y sin pull requests
  abiertos.
- Bugs abiertos: **R-4f8a2c60** (splash, espera Q-008) y **R-6a1f8c23**
  (arrastre con la ventana maximizada, espera Q-011). No se han tocado: ambos
  son cambios de engine pendientes de aprobación.
- `CONFIRM.MD`: sin respuestas nuevas del propietario desde `0ac5457`. Q-004,
  Q-007, Q-008 y Q-011…Q-014 siguen pendientes.

### Verificación

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 1021 pasan, 1
  omitido, 64 subtests; `pyflakes` y `py_compile` limpios.
- Pruebas nuevas: 12 (7 en `tests/test_non_utf8_sources.py`, 2 en
  `tests/test_local_config_robustness.py`, 2 en `tests/test_iflapp_format.py`
  y 2 en `tests/test_iflapp_dropper_sandbox.py`); todas fallan con el código
  anterior (comprobado con `git stash` de los cinco módulos tocados).
- Reproducción real: `--ide-debug` sobre un `app.py` cp1252 traza el guion
  (antes `[ERROR] UnicodeDecodeError`); `read_iflapp_header()` sobre una
  cabecera con `1e400` devuelve `IflappError` (antes `OverflowError`).
- No se prepara release: el periodo de observación sigue en curso y el
  requisito de 7 días sin reportes nuevos no se cumple.

## 2026-11-24 — trigésimo octavo ciclo

### Corregido — proyectos con fuentes no UTF-8 (declaración PEP 263)

Sin reportes externos nuevos. Tres hallazgos de auditoría interna con la misma
causa raíz: el motor leía los guiones del proyecto con `encoding="utf-8"` fijo.
Python acepta fuentes en otra codificación si la primera o la segunda línea lo
declaran (`# -*- coding: cp1252 -*-`), así que un proyecto guardado por un
editor de Windows en ANSI era válido para Python y, sin embargo, rompía
PackageMaker: en la GUI abortaba el proceso y en el CLI imprimía un traceback.
Ningún cambio de comportamiento del engine: un proyecto UTF-8 se comporta
exactamente igual que antes.

- **R-3f8a7c21 — el IDE abortaba al abrir un proyecto en ANSI:**
  `IflappIdePanel._on_script_selected()` leía con `utf-8-sig` y sólo capturaba
  `OSError`; al cargar el proyecto, `_refresh_tree()` selecciona el primer guion
  y el `UnicodeDecodeError` escapaba del slot (PyQt6 aborta el proceso).
  `_declared_scripts()` repetía el problema con `config/settings.json` en ANSI.
  Ahora el editor lee con `read_python_source()` y, si el archivo no es fuente
  Python válida, limpia el editor y muestra `iflapp_ide.load_failed`;
  `settings.json` se lee con `utf-8-sig` (acepta el BOM del Bloc de notas).
- **R-9d2b6e45 — `--ide-compile` ignoraba la declaración de codificación:**
  `detect_hidden_imports()`, la inyección del bootloader
  (`prepare_for_build()`/`write_injected_copy()`/`inject_file()`) y el preflight
  (`check_syntax()`) leían en UTF-8 fijo, así que `compile_project()` propagaba
  `UnicodeDecodeError` y el CLI (que sólo captura `OSError`) lo imprimía como
  traceback. Ahora los cuatro puntos leen con `read_python_source()` y la copia
  inyectada se escribe **con la codificación original**, de modo que la *cookie*
  siga siendo válida; un archivo que no es fuente Python válida se degrada con
  un mensaje legible (sin imports ocultos, sin copia inyectada, preflight con el
  error de codificación) en vez de lanzar.
- **R-6c4a1f83 — blindaje y build fallaban con fuentes/`settings.json` no
  UTF-8:** `hardening.inject_anti_debug()` y `obfuscate_strings()` leían y
  reescribían en UTF-8 fijo (habrían dejado la *cookie* mintiendo);
  `BuildThread._load_explicit_scripts()` y `_persist_env_payload()` no
  capturaban `UnicodeDecodeError` al leer `settings.json`. Ambos métodos de
  blindaje usan ahora `read_python_source()` y escriben con la codificación
  detectada (o devuelven un `HardeningReport` no aplicado), y las dos lecturas
  de `settings.json` usan `utf-8-sig` con `UnicodeDecodeError` capturado.
- **Nuevo módulo** `lib/blindcubeEngine/source_io.py`:
  `read_python_source()` detecta la codificación como el propio intérprete
  (`tokenize.detect_encoding`) y `SourceEncodingError` distingue «no es fuente
  Python» de un `OSError`.

### Revisión de reportes e issues

- Sin reportes nuevos en `bugs.txt` ni en el issue #4 y sin pull requests
  abiertos.
- Bugs abiertos: **R-4f8a2c60** (splash, espera Q-008) y **R-6a1f8c23**
  (arrastre con la ventana maximizada, espera Q-011). No se han tocado: ambos
  son cambios de engine pendientes de aprobación.
- `CONFIRM.MD`: sin respuestas nuevas del propietario desde `0ac5457`. Q-004,
  Q-007, Q-008 y Q-011…Q-014 siguen pendientes.

### Verificación

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 1009 pasan, 1
  omitido, 64 subtests; `pyflakes` y `py_compile` limpios.
- Pruebas nuevas: 17 en `tests/test_non_utf8_sources.py`; 11 fallan con el
  código anterior y la prueba del panel del IDE aborta el proceso (comprobado
  con `git stash` de los seis módulos tocados).
- Reproducción real: `--ide-scan --ide-scan-json` y `--ide-compile
  --ide-backend zipapp` sobre un proyecto con `app.py` y `settings.json` en
  cp1252 terminan con código 0 y generan el `.pyz` (antes
  `UnicodeDecodeError`); la copia `<guion>_pmboot.py` conserva la *cookie* y el
  acento del fuente.
- No se prepara release: el periodo de observación sigue en curso y el
  requisito de 7 días sin reportes nuevos no se cumple.

## 2026-11-24 — trigésimo séptimo ciclo

### Corregido — la GUI y la TUI dejan de abortar ante rutas inaccesibles

Sin reportes externos nuevos. Tres hallazgos de auditoría interna sobre puntos
de entrada que ejecutaban comprobaciones del sistema de archivos (o el
lanzamiento de un programa externo) fuera de cualquier `try`. PyQt6 aborta el
proceso ante una excepción no capturada en un slot o en `QThread.run`, así que
el fallo se veía como un cierre sin mensaje. Ningún cambio de comportamiento del
engine: el camino feliz produce el mismo artefacto.

- **R-6f4b8a92 — empaquetar un proyecto inaccesible abortaba la GUI:** al pulsar
  BlindCube sobre una carpeta cuyo padre no es accesible, `find_env_file()`
  (`Path.is_file()`) lanzaba `PermissionError` dentro del slot del botón y
  `BuildThread.run()` lo hacía en `repo_path.exists()`, antes del `try` que
  traduce errores. `app_icon_for()` repetía la comprobación sin proteger. Ahora
  `find_env_file()`/`app_icon_for()` degradan a «sin `.env`»/«sin icono» y
  `BuildThread.run()` envuelve la ruta personalizada y la preflight para emitir
  la señal `error` con la causa.
- **R-1e7c3d58 — «Ejecutar» del gestor caía con una carpeta ilegible:**
  `ProjectDetailsDialog._run_installed_app()` listaba con `os.listdir()` y
  lanzaba con `subprocess.Popen()` sin `try/except`; una carpeta `chmod 000` o
  un ejecutable desaparecido escapaba del slot. El bloque completo traduce ahora
  `OSError` a un aviso `manager.error_status`.
- **R-9b5f2a74 — «Abrir carpeta» de la TUI caía sin `xdg-open`:** el
  `subprocess.Popen(["xdg-open", …])` (o `open`/`os.startfile`) no estaba
  protegido, así que un sistema mínimo terminaba en `FileNotFoundError` con
  traceback. La resolución y el lanzamiento van dentro de `try/except OSError`
  y muestran `manager.open_folder_failed_title` con la causa.

### Revisión de reportes e issues

- Sin reportes nuevos en `bugs.txt` ni en el issue #4 y sin pull requests
  abiertos.
- Bugs abiertos: **R-4f8a2c60** (splash, espera Q-008) y **R-6a1f8c23**
  (arrastre con la ventana maximizada, espera Q-011). No se han tocado: ambos
  son cambios de engine pendientes de aprobación.
- `CONFIRM.MD`: sin respuestas nuevas del propietario desde `0ac5457`. Q-004,
  Q-007, Q-008 y Q-011…Q-014 siguen pendientes.

### Verificación

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 992 pasan, 1
  omitido, 64 subtests; `pyflakes` y `py_compile` limpios.
- Pruebas nuevas: 6 en `tests/test_unreadable_build_and_launch.py`; 5 de ellas
  fallan con el código anterior (comprobado con `git stash`).
- Build real `create` + `--buildthis --compiler zipapp --no-sandbox`: `.iflapp`
  de 21 archivos, `verify_iflapp() → valid: True`.
- No se prepara release: el periodo de observación sigue en curso y el
  requisito de 7 días sin reportes nuevos no se cumple.

## 2026-11-24 — trigésimo sexto ciclo

### Corregido — el CLI ya no muestra tracebacks ante carpetas sin permisos

Sin reportes externos nuevos. Tres hallazgos de auditoría interna sobre las
acciones headless de creación, reparación y compilación. Ningún cambio de
comportamiento del engine: el camino feliz produce el mismo artefacto.

- **R-4a7e2c91 — `create` lanzaba traceback con una carpeta base sin permisos:**
  el subcomando headless llamaba a `create_project_from_templates()` sin
  proteger el sistema de archivos. Con `BASE_DIR` en una carpeta sin permiso de
  escritura, `project_path.mkdir()` propagaba `PermissionError` y el CLI moría
  con traceback. Ahora la creación y la copia del icono por defecto van dentro
  de un `try/except OSError` que imprime
  `[ERROR] No se pudo crear el proyecto en …` y sale con código 1.
- **R-6c9d3f52 — `moonfix`/`repair` lanzaban traceback con un proyecto de solo
  lectura:** el manejador sólo traducía `ValueError`. Si al proyecto le faltaba
  una subcarpeta del contrato (`docs/`, marcadores `.container`) y la raíz era
  de solo lectura, `folder_path.mkdir()` lanzaba `PermissionError` sin
  traducción. El asistente MoonFix de la GUI ya estaba protegido (R-7d2f8b14);
  el CLI no. Se añade `except OSError` con
  `[ERROR] No se pudo reparar el proyecto …` y salida 1.
- **R-8e2b7d64 — `compile`/`--buildthis` lanzaban traceback con `dist/`
  bloqueado:** los dos bloques headless sólo tenían `try/finally`, sin
  `except`. Un proyecto de solo lectura hacía fallar `dist_dir.mkdir()` dentro
  de `FlangCompiler._compile_binary()` y el `PermissionError` escapaba como
  traceback; en la GUI la QThread lo reducía a un «Error inesperado» sin
  indicar el directorio. `_compile_binary()` protege ahora la preparación del
  árbol, la lectura de `details.xml`/`lib/` y la creación de `dist/` y
  temporales, devolviendo `False` con `last_error` legible. Los dos bloques del
  CLI añaden `except OSError` con
  `[ERROR] La compilación falló por un problema del sistema de archivos: …` y
  código 1.

### Revisión de reportes e issues

- Sin reportes nuevos en `bugs.txt` ni en el issue #4 y sin pull requests
  abiertos.
- Bugs abiertos: **R-4f8a2c60** (splash, espera Q-008) y **R-6a1f8c23**
  (arrastre con la ventana maximizada, espera Q-011). No se han tocado: ambos
  son cambios de engine pendientes de aprobación.
- `CONFIRM.MD`: sin respuestas nuevas del propietario desde `0ac5457`. Q-004,
  Q-007, Q-008 y Q-011…Q-014 siguen pendientes.

### Verificación

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 986 pasan, 1
  omitido, 64 subtests; `pyflakes` y `py_compile` limpios.
- Pruebas nuevas: 5 en `tests/test_unreadable_paths.py`; las 5 fallan con el
  código anterior (comprobado con `git stash`).
- Build real `create` + `--buildthis --compiler zipapp --no-sandbox`: `.iflapp`
  de 20 archivos, `verify_iflapp() → valid: True`.

## 2026-11-24 — trigésimo quinto ciclo

### Corregido — instalación/desinstalación `.asksome` con carpetas sin permisos

Sin reportes externos nuevos. Tres hallazgos de auditoría interna sobre la ruta
de instalación y desinstalación de `.asksome` y sobre la limpieza del build.
Ningún cambio de comportamiento del engine.

- **R-3f7c1a94 — una carpeta de accesos directos no escribible abortaba
  `--install-asksome`:** `create_shortcuts()` documenta que devuelve sólo los
  accesos que se pudieron crear, pero `_write_linux_desktop()` y
  `_write_windows_shortcut()` sólo protegían `mkdir()`. Con
  `~/.local/share/applications` existente y sin permiso de escritura (instalación
  del sistema, HOME inmutable, contenedor), `entry.write_text()` lanzaba
  `PermissionError` **después** de extraer el payload: instalación a medias y
  traceback en el CLI. Ahora la escritura y el `chmod` del acceso se toleran y
  se devuelve `None`.
- **R-6b2e9d47 — `uninstall_asksome` filtraba `PermissionError`/`OSError`
  crudos:** `target.is_dir()`, `record_path.is_file()`,
  `shortcut_path.is_file()`/`unlink()` y `shutil.rmtree()` no estaban
  protegidos, así que `--uninstall-asksome` moría con traceback cuando la raíz
  de instalación no era accesible o un fichero estaba bloqueado. Ahora la
  comprobación se traduce a `AsksomeInstallError`, los accesos directos
  bloqueados se omiten sin abortar la purga, el árbol se borra con
  `remove_tree()` y, si sobrevive, se informa de la ruta. `build_removeme()`
  traduce también sus dos escrituras.
- **R-8c4a1f62 — `remove_tree` informaba de un borrado que no ocurrió:**
  `shutil.rmtree()` con `onexc` no lanza cuando el callback consume el error,
  de modo que `_clear_readonly()` se tragaba los fallos, `_retry()` nunca veía
  el bloqueo (los reintentos de `WinError 32` de R-4a1e7b93 no se ejecutaban) y
  `remove_tree()` devolvía `True` con el árbol intacto. Ahora el callback
  propaga el fallo conservando los bits del `chmod`, y `remove_tree()` confirma
  que el árbol ya no existe antes de devolver `True`.

### Revisión de reportes e issues

- Sin reportes nuevos en `bugs.txt` ni en el issue #4 (el último comentario
  sigue siendo el del ciclo anterior) y sin pull requests abiertos.
- Bugs pendientes que no se tocan por depender de aprobación en `CONFIRM.MD`:
  **R-4f8a2c60** (splash, espera Q-008) y **R-6a1f8c23** (arrastre con la
  ventana maximizada, espera Q-011).
- `CONFIRM.MD`: sin respuestas nuevas del propietario (el último commit que
  toca el archivo es de `openhands-agent`); Q-004, Q-007, Q-008 y
  Q-011…Q-014 siguen pendientes.

### Verificación — trigésimo quinto ciclo

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 981 pasan, 1 omitido,
  64 subtests.
- `python -m pyflakes $(git ls-files '*.py')` y `python -m py_compile` limpios.
- Pruebas nuevas: 6 (5 en `tests/test_mexf_asksome.py` y 1 en
  `tests/test_engine_isolation.py`).
- Reproducción real por CLI: `--install-asksome` con
  `~/.local/share/applications` en `chmod 555` terminaba en `PermissionError`;
  ahora instala y omite el acceso directo. `--uninstall-asksome` con la raíz en
  `chmod 000` terminaba en traceback; ahora responde
  `[ERROR] Desinstalación .asksome fallida: No se pudo acceder a …`.

## 2026-11-23 — trigésimo cuarto ciclo

### Corregido — el compilador `.mexf` filtraba `PermissionError` crudo

Sin reportes externos nuevos. Un hallazgo de auditoría interna, continuación de
la familia de R-6d2f8a41: aquel ciclo protegió el parseo de `details.xml` y de
los `.mexf`, pero no las comprobaciones de existencia. En Python 3.13
`Path.is_file()`/`is_dir()` propagan `PermissionError` cuando el directorio
padre no es accesible. Ningún cambio de comportamiento del engine.

- **R-4b9e2c71 — `.mexf` con raíz o carpeta `app/` ilegible filtraba
  `PermissionError` crudo:** `read_project_details()`, `compile_mexf_project()`
  y `MexfCompiler.run()` dejaban escapar `PermissionError` en lugar de
  `MexfCompileError`, y `MexfCompiler.run()` incumplía su contrato (devolver
  `None` y rellenar `last_error`). El paso opcional `.mexf` del build abortaba
  el `FlangCompiler` completo en vez de omitirse, y una carpeta `app/` ilegible
  abortaba el empaquetado aunque el icono es opcional. Ahora `is_file()`/`is_dir()`
  se traducen a `MexfCompileError`/`[WARN]`, `_find_project_icon()` tolera
  `OSError` y `MexfCompiler.run()` captura `(MexfCompileError, OSError)`.

### Revisión de reportes e issues

- Sin reportes nuevos en `bugs.txt` ni en el issue #4 (el último comentario
  sigue siendo el del ciclo anterior) y sin pull requests abiertos.
- Bugs pendientes que no se tocan por depender de aprobación en `CONFIRM.MD`:
  **R-4f8a2c60** (splash, espera Q-008) y **R-6a1f8c23** (arrastre con la
  ventana maximizada, espera Q-011).
- `CONFIRM.MD`: sin respuestas nuevas del propietario; Q-004, Q-007, Q-008 y
  Q-011…Q-014 siguen pendientes.

### Verificación — trigésimo cuarto ciclo

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 975 pasan, 1 omitido,
  64 subtests.
- `python -m pyflakes $(git ls-files '*.py')` y `python -m py_compile` limpios.
- Pruebas nuevas: 5 en `tests/test_unreadable_paths.py` (las 5 fallan con el
  código anterior, comprobado con `git stash` de `lib/mexf_compiler.py` y
  `lib/blindcubeEngine/BuildThread.py`).

## 2026-11-23 — trigésimo tercer ciclo

### Corregido — `PermissionError` en slots de GUI y en el splash

Sin reportes externos nuevos. Tres hallazgos de auditoría interna de la misma
familia que los ciclos 23 y 29–32: en Python 3.13 las comprobaciones de rutas y
las escrituras propagan `PermissionError` cuando el proyecto o el directorio de
trabajo no son accesibles. Dos de los fallos ocurrían dentro de slots de Qt, que
en PyQt6 terminan el proceso si la excepción escapa. Ningún cambio de
comportamiento del engine.

- **R-4e9c1a73 — el IDE `.iflapp` cerraba la aplicación al compilar un
  proyecto ilegible:** `IflappIdePanel.run_compile()` llamaba a
  `compile_project()` sin proteger el `OSError` de `scan_project()` (lectura de
  `details.xml`) o de la creación de `build/`. Ahora el fallo se muestra en la
  consola y en la barra de estado y el método devuelve `False`.
- **R-7d2f8b14 — MoonFix cerraba la aplicación con un proyecto de solo
  lectura:** `apply_project_fixes()` (invocado desde el slot `go_next()`)
  delegaba en `repair_project_from_templates()`, que crea carpetas y escribe
  plantillas. Ahora devuelve `bool`, captura `OSError`/`ValueError` y avisa con
  `LeviathanDialog`; el wizard no avanza si la reparación falla.
- **R-6b3e9c52 — el splash del paquete no arrancaba con un proyecto o `cwd` sin
  permisos:** `splash_bootloader._resolve_icon()` comprobaba los iconos con
  `Path.is_file()` sin protección. Ahora tolera `OSError`, devuelve `None` y el
  splash usa el acento del sistema; el módulo sigue siendo autocontenido (solo
  stdlib + PyQt6).

### Revisión de reportes e issues

- Sin reportes nuevos en `bugs.txt` ni en el issue #4: el último comentario
  sigue siendo el del ciclo anterior (2026-11-23T18:12Z) y no hay pull requests
  abiertos.
- Bugs pendientes que no se tocan: **R-4f8a2c60** (splash, espera Q-008) y
  **R-6a1f8c23** (arrastre con la ventana maximizada, espera Q-011).

### Verificación — trigésimo tercer ciclo

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 970 pasan, 1 omitido,
  64 subtests.
- `python -m pyflakes $(git ls-files '*.py')` y `python -m py_compile` limpios.
- Pruebas nuevas: 3 (`tests/test_gui_unreadable_paths.py` ×2 y
  `tests/test_splash_bootloader_injection.py` ×1). Los 3 casos fallan con el
  código anterior (comprobado con `git stash` de `lib/iflapp_ide_dialog.py`,
  `lib/moonFixWizard.py` y `lib/blindcubeEngine/splash_bootloader.py`).

### Aprobaciones — `CONFIRM.MD`

- Revisado: no hay respuestas nuevas del propietario. Q-004, Q-007, Q-008 y
  Q-011…Q-014 siguen pendientes; no se aplicó ninguna mejora ni cambio de
  engine.

## 2026-11-23 — trigésimo segundo ciclo

### Corregido — rutas de configuración ilegibles (caché de sesión y build)

Sin reportes externos nuevos. Tres hallazgos de auditoría interna de la misma
familia que los ciclos 23, 29, 30 y 31: en Python 3.13 `Path.is_file()`
propaga `PermissionError` cuando el directorio padre no es accesible. Ningún
cambio de comportamiento del engine.

- **R-7e4c1a92 — el arranque caía si `data/` impedía leer la caché de
  sesión:** `session_cache.load_session()` comprobaba `data/session.cache` con
  `Path.is_file()` fuera de un `try`. Se invoca en el arranque desde
  `github_identity.restore_cached_session()`, `has_cached_session()` y
  `load_token()` dentro de `start_session_gate()`, así que un `data/` ilegible
  abortaba la decisión entre landing e IDE. Ahora la comprobación y la lectura
  se envuelven en `try/except OSError` y sin caché se devuelve `None`.
- **R-2d8b6f31 — `compile`/`--buildthis` lanzaban traceback con `config/` del
  proyecto ilegible:** `FlangCompiler.__init__` llama a
  `_load_scripts_to_compile()`, que comprobaba `config/settings.json` con
  `Path.is_file()` sin protección. El CLI construye el compilador fuera de un
  `try`, así que el fallo escapaba con `PermissionError`. Ahora se registra
  `last_error` y se devuelve una lista vacía, como cuando el archivo existe
  pero no se puede leer; el CLI responde `[ERROR] …` con código 1.
- **R-9a5c3e74 — «Abrir con» caía con `config/` de la aplicación ilegible:**
  `editorDetector.get_default_editor()` y `save_default_editor()` comprobaban
  `config/settings.json` con `Path.is_file()` sin protección. Con `config/`
  ilegible, abrir el diálogo o guardar la preferencia lanzaba
  `PermissionError` dentro de un slot de Qt. Ahora `get_default_editor()`
  devuelve `None` y `save_default_editor()` omite la lectura previa sin romper
  el slot.

### Revisión de reportes e issues

- Sin reportes nuevos en `bugs.txt` ni en el issue #4: el último comentario
  sigue siendo el del ciclo anterior (2026-11-23T16:17Z) y no hay pull requests
  abiertos.
- Bugs pendientes que no se tocan: **R-4f8a2c60** (splash, espera Q-008) y
  **R-6a1f8c23** (arrastre con la ventana maximizada, espera Q-011).

### Verificación — trigésimo segundo ciclo

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 967 pasan, 1 omitido,
  64 subtests.
- `python -m pyflakes $(git ls-files '*.py')` y `python -m py_compile` limpios.
- Pruebas nuevas: `tests/test_unreadable_config_paths.py` (3). Los 3 casos
  fallan con el código anterior (comprobado con `git stash` de
  `lib/session_cache.py`, `lib/blindcubeEngine/BuildThread.py` y
  `lib/.walkcube/editorDetector.py`). Reproducción real: `--buildthis` sobre un
  proyecto con `config/` `chmod 000` terminaba en `PermissionError` con
  traceback; ahora responde `[ERROR] No se pudo leer config/settings.json: …`
  con código 1.

### Aprobaciones — `CONFIRM.MD`

- Revisado: no hay respuestas nuevas del propietario. El último commit que toca
  el archivo es `b25d7d4` (openhands, trigésimo primer ciclo); la última
  respuesta del propietario sigue siendo `0ac5457`. Q-004, Q-007, Q-008 y
  Q-011…Q-014 siguen pendientes. No se aplicó ninguna mejora ni cambio de
  engine sin aprobación.

### Release — no preparado

- El último reporte externo sigue siendo del 2026-11-22 (`bugs.txt`), así que
  el requisito de 7 días sin reportes nuevos y el periodo de observación de 3
  días siguen en curso. No se generaron `flat cube` ni `blind cube`.

## 2026-11-23 — trigésimo primer ciclo

### Corregido — robustez de arranque, GUI y salida en Termux

Sin reportes externos nuevos. Tres hallazgos de auditoría interna de la misma
familia que los ciclos 23, 29 y 30: en Python 3.13 `Path.exists()`, `is_file()`
e `is_dir()` propagan `PermissionError` cuando el directorio padre no es
accesible. Ningún cambio de comportamiento del engine.

- **R-4d8a6c12 — el arranque caía si `data/` no se podía crear o leer:**
  `_data_dir()` creaba `data/` con `mkdir()` sin protección y
  `PMDataStore.load()` usaba `Path.is_file()` y `load_merged_app_config()`
  hacía lo propio con `config/settings.json`. En una instalación de solo
  lectura sin `data/`, o con `data/`/`config/` ilegibles, `get_pm_data()`
  abortaba al resolver el acento o el idioma. Ahora `_data_dir()` degrada con
  un `except OSError`, `load()`, `_detect_app_version()` y
  `load_merged_app_config()` usan `path_is_file()` y `save()` sigue
  devolviendo `False` sin lanzar.
- **R-9e3b7a51 — acciones de GUI con rutas sin permisos:** el asistente de
  nuevo proyecto (`create_project`), la selección de guion del IDE
  (`_on_script_selected`) y `ProjectConfig.__init__`/`get_config` comprobaban
  rutas del usuario dentro de slots de Qt. Una carpeta base `chmod 000` o un
  guion ilegible terminaban en traceback. Se usa `path_exists()` en el
  asistente y en las carpetas por defecto de los diálogos, la lectura del guion
  se protege con `try/except OSError` (aviso `iflapp_ide.load_failed`) y
  `ProjectConfig` tolera una base no escribible.
- **R-6a2d8f43 — Termux sin almacenamiento compartido:**
  `compile_output_directory()` comprobaba `~/storage/downloads` con
  `Path.is_dir()`; sin `termux-setup-storage` esa ruta está bajo un padre
  inaccesible y el CLI abortaba. Ahora usa `os.path.isdir()` y mantiene
  `/storage/emulated/0/Download` como respaldo.

### Revisión de reportes e issues

- Sin reportes nuevos en `bugs.txt` ni en el issue #4: el último comentario
  sigue siendo el del ciclo anterior (2026-11-23T14:14Z) y no hay pull requests
  abiertos.
- Bugs pendientes que no se tocan: **R-4f8a2c60** (splash, espera Q-008) y
  **R-6a1f8c23** (arrastre con la ventana maximizada, espera Q-011).

### Verificación — trigésimo primer ciclo

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 964 pasan, 1 omitido,
  64 subtests.
- `python -m pyflakes $(git ls-files '*.py')` y `python -m py_compile` limpios.
- Pruebas nuevas: `tests/test_pm_data_readonly_startup.py` (4),
  `tests/test_gui_unreadable_paths.py` (3) y
  `tests/test_platform_detect_storage.py` (2). Con el código anterior fallan 7
  de las 9 (comprobado con `git stash` de los cinco módulos).

### Aprobaciones — `CONFIRM.MD`

- Revisado: no hay respuestas nuevas del propietario. El último commit que toca
  el archivo es `a11f6e8` (openhands, trigésimo ciclo); la última respuesta del
  propietario sigue siendo `0ac5457`. Q-004, Q-007, Q-008 y Q-011…Q-014 siguen
  pendientes. No se aplicó ninguna mejora ni cambio de engine sin aprobación.

### Release — no preparado

- El último reporte externo sigue siendo del 2026-11-22 (`bugs.txt`), así que
  el requisito de 7 días sin reportes nuevos y el periodo de observación de 3
  días siguen en curso. No se generaron `flat cube` ni `blind cube`.

## 2026-11-23 — trigésimo ciclo

### Corregido — la TUI caía con rutas sin permisos

Sin reportes externos nuevos. Un hallazgo de auditoría interna de la misma
familia que los ciclos 23 y 29: en Python 3.13 `Path.exists()` propaga
`PermissionError` cuando el directorio padre no es accesible. Ningún cambio de
comportamiento del engine.

- **R-9a4c1e27 — una carpeta bloqueada cerraba la TUI con traceback:**
  `_screen_build()`, `_screen_moonfix()`, `_project_actions()`,
  `_show_details_xml()` y `_get_version()` comprobaban con `Path.exists()` las
  rutas escritas por el usuario o el directorio de trabajo. Con un proyecto
  `chmod 000` (o bajo un padre sin permiso) la excepción escapaba y terminaba
  la sesión de terminal. Se añade `_safe_exists()` en `lib/tui.py`, que traduce
  `OSError` a `False`, y todas esas comprobaciones lo usan. `_list_projects()`
  ignora las entradas cuyo `stat()` falla en lugar de abortar el listado.

### Revisión de reportes e issues

- Sin reportes nuevos en `bugs.txt` ni en el issue #4 desde el vigésimo noveno
  ciclo (último comentario: 2026-11-23T12:12Z).
- Sin pull requests abiertos. Sigue abierto solo el issue #4 (backlog).
- Bugs pendientes que no se tocan: **R-4f8a2c60** (splash, espera Q-008) y
  **R-6a1f8c23** (arrastre con la ventana maximizada, espera Q-011).

### Verificación — trigésimo ciclo

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 955 pasan, 1 omitido,
  64 subtests.
- `python -m pyflakes $(git ls-files '*.py')` y `python -m py_compile` limpios.
- Pruebas nuevas: `tests/test_tui_unreadable_paths.py` (7). Con el código
  anterior fallan las 7 (comprobado con `git stash` de `lib/tui.py`).

### Aprobaciones — `CONFIRM.MD`

- Revisado: no hay respuestas nuevas del propietario desde `0ac5457`. El último
  commit que toca el archivo es `ffeef10` (openhands, vigésimo noveno ciclo).
  Q-004, Q-007, Q-008 y Q-011…Q-014 siguen pendientes. No se aplicó ninguna
  mejora ni cambio de engine sin aprobación.

### Release — no preparado

- El último reporte externo sigue siendo del 2026-11-22 (`bugs.txt`), así que
  el requisito de 7 días sin reportes nuevos y el periodo de observación de 3
  días siguen en curso. No se generaron `flat cube` ni `blind cube`.

## 2026-11-23 — vigésimo noveno ciclo

### Corregido — `data/pmCodeEditor` de solo lectura

Sin reportes externos nuevos. Dos hallazgos de auditoría interna que completan
la robustez frente a una instalación de solo lectura ya tratada en el ciclo
anterior para las cachés de fuentes y avatares. Ninguno cambia el
comportamiento del engine.

- **R-4a7c2e91 — el gestor de Python portable reventaba con `data` no
  escribible:** `PythonPortableManager.__init__` creaba
  `data/pmCodeEditor/packages` con `mkdir()` sin `try/except`, y esa carpeta no
  se distribuye en el repositorio. En una instalación de solo lectura
  (Program Files, AppImage, `/opt`), `pmCodeEditor.main()` →
  `resolve_python_path()` → `get_python_manager()` salía con `PermissionError`
  y los diálogos de intérprete lanzaban la excepción dentro de un slot de Qt.
  Ahora `_ensure_directories()` degrada con `[WARN]`, `_load_config()` usa
  `is_file()` dentro del `try`, `_discover_installations()` protege
  `iterdir()`/`is_dir()`, `_save_config()` devuelve `False` cuando no puede
  escribir, `_is_file()` centraliza la comprobación del intérprete,
  `_get_dir_size()` ignora entradas inaccesibles e `install_version()` informa
  del fallo al preparar el destino.
- **R-8f1d3b62 — guardar `editor_config.json` abortaba con `data` de solo
  lectura:** `DashboardWindow.save_config()` y
  `EditorWindow._save_editor_config()` hacían `mkdir()` + `open(..., "w")` sin
  `try/except`; se invocan al abrir un proyecto reciente y al aceptar el
  diálogo de intérpretes, así que un `OSError` subía desde un slot de Qt.
  Ambos guardados capturan `OSError`, avisan con `[WARN]` y devuelven `False`;
  `load_config()` y `_load_editor_config()` comprueban `is_file()` dentro del
  `try` (en Python 3.13 `exists()` propaga `PermissionError`).

### Revisión de reportes e issues

- Sin reportes nuevos en `bugs.txt` ni en el issue #4 desde el vigésimo octavo
  ciclo (último comentario: 2026-11-23T10:13Z).
- Sin pull requests abiertos. Sigue abierto solo el issue #4 (backlog).
- Bugs pendientes que no se tocan: **R-4f8a2c60** (splash, espera Q-008) y
  **R-6a1f8c23** (arrastre con la ventana maximizada, espera Q-011).

### Verificación — vigésimo noveno ciclo

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 948 pasan, 1 omitido,
  64 subtests.
- `python -m pyflakes $(git ls-files '*.py')` y `python -m py_compile` limpios.
- Pruebas nuevas: `tests/test_readonly_data_dir_robustness.py` (6). Con el
  código anterior fallan 5 de las 6 (comprobado con `git stash` de
  `lib/python_portable_manager.py`, `lib/pm_dashboard.py` y `pmCodeEditor.py`).

### Aprobaciones — `CONFIRM.MD`

- Revisado: el último commit que toca el archivo es `38dea0b` (openhands,
  vigésimo séptimo ciclo) y no hay respuestas nuevas del propietario desde
  `0ac5457`. Q-004, Q-007, Q-008 y Q-011…Q-014 siguen pendientes. No se aplicó
  ninguna mejora ni cambio de engine sin aprobación.

### Release — no preparado

- El último reporte externo sigue siendo del 2026-11-22 (`bugs.txt`), así que
  el requisito de 7 días sin reportes nuevos y el periodo de observación no han
  terminado. No se generaron `flat cube` ni `blind cube`.

## 2026-11-23 — vigésimo octavo ciclo

### Corregido — cachés de solo lectura y respuestas de GitHub

Sin reportes externos nuevos. Dos hallazgos de auditoría interna de la misma
familia (una instalación cuyo directorio `data/` no se puede escribir), más la
validación de la respuesta de la API de GitHub. Ninguno cambia el
comportamiento del engine.

- **R-3b6f9d24 — una caché de fuentes de solo lectura tumbaba el CLI y la
  interfaz:** `cached_path()` creaba `data/fonts` como efecto secundario, así
  que `--list-fonts` y `--download-fonts` terminaban en `PermissionError` con
  traceback y el botón «Descargar fuentes» de Configuración abortaba la
  aplicación (`OSError` dentro de un slot de Qt). Ahora las consultas usan
  `font_cache_dir(create=False)`/`cached_path(..., create=False)`,
  `is_cached()`/`verify_file()`/`available_fonts_report()`/`load_cached_fonts()`
  y `ensure_fonts()` degradan a «ausente», `download_font()` comprueba la
  escritura antes de descargar, `write_license_notice()` devuelve `None` y el
  slot muestra el fallo en su etiqueta de estado en vez de cerrar el proceso.
- **R-9f4c2a71 — caché de avatares no escribible y respuestas de GitHub
  no-JSON:** `cache_avatar()`/`load_cached_avatar()` capturan `OSError` (el
  avatar es opcional), `_request()` separa la lectura del cuerpo del parseo y
  responde «GitHub devolvió una respuesta que no es JSON» ante un portal
  cautivo, y `_profile_from_payload()` exige un objeto en vez de fallar con
  `AttributeError`.

### Revisión de reportes e issues

- Sin reportes nuevos en `bugs.txt` ni en el issue #4 desde el vigésimo séptimo
  ciclo (último comentario: 2026-11-23T08:10Z).
- Sin pull requests abiertos. Sigue abierto solo el issue #4 (backlog).
- Bugs pendientes que no se tocan: **R-4f8a2c60** (splash, espera Q-008) y
  **R-6a1f8c23** (arrastre con la ventana maximizada, espera Q-011).

### Verificación — vigésimo octavo ciclo

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 942 pasan, 1 omitido,
  64 subtests.
- `python -m pyflakes $(git ls-files '*.py')` y `python -m py_compile` limpios.
- Pruebas nuevas: `tests/test_font_cache_robustness.py` (9) y tres casos en
  `tests/test_github_identity.py`. Con el código anterior fallan 8 de las 9 del
  primer archivo y los 3 del segundo (comprobado con `git stash`).
- Build real `create` + `--buildthis --compiler zipapp --no-sandbox --dropper`:
  genera `.iflapp` y `.run`; `verify_iflapp()` → `valid: True` (20 archivos) y
  `--inspect` coincide con el `details.xml` interno.

### Aprobaciones — `CONFIRM.MD`

- Revisado: el último commit que toca el archivo es `38dea0b` (openhands,
  vigésimo séptimo ciclo) y no hay respuestas nuevas del propietario desde
  `0ac5457`. Q-004, Q-007, Q-008 y Q-011…Q-014 siguen pendientes. No se aplicó
  ninguna mejora ni cambio de engine sin aprobación.

### Release — no preparado

- El último reporte externo sigue siendo del 2026-11-23 (`bugs.txt`), así que
  el requisito de 7 días sin reportes nuevos y el periodo de observación no han
  terminado. No se generaron `flat cube` ni `blind cube`.

## 2026-11-23 — vigésimo séptimo ciclo

### Corregido — editor predeterminado, removedor generado y vista previa `.mexf`

Sin reportes externos nuevos. Tres hallazgos de auditoría interna, corregidos y
probados; ninguno cambia el comportamiento del engine.

- **R-2e7c4a91 — la preferencia de editor se guardaba dentro de `lib/` y un
  `settings.json` no-objeto rompía «Abrir con»:** `_config_file_path()` partía
  de `lib/.walkcube/` y resolvía `lib/config/settings.json`, fuera de la
  configuración canónica; en un ejecutable congelado el archivo caía en el
  bundle temporal y se perdía. Ahora apunta a `config/settings.json` de la raíz
  (o junto a `sys.executable` si está congelado). `get_default_editor()` y
  `save_default_editor()` exigen un objeto JSON: un archivo con `[]`, texto o
  número devuelve `None` al leer y se reescribe como objeto al guardar, sin
  `AttributeError`/`TypeError`.
- **R-8b4d1f62 — el removedor generado revienta si `install.json` no es un
  objeto:** `_shortcuts()` del stub `removeme.py` hacía `data.get()` sin
  comprobar el tipo; un registro con `[]`, texto o `{"shortcuts": 5}` detenía la
  desinstalación con traceback y dejaba la app instalada. Ahora sólo acepta un
  objeto con una lista en `shortcuts` y cae a los accesos directos incrustados
  en cualquier otro caso.
- **R-5c9a3e27 — metadatos `.mexf` ilegibles abortaban el diálogo de
  instalación:** la vista previa sólo capturaba `OSError`/`KeyError`, así que un
  `JSONDecodeError` o un JSON no-objeto escapaba al `except` exterior y cerraba
  el diálogo entero. El nuevo `_mexf_preview_metadata()` valida el objeto y
  devuelve `None`; el diálogo se abre igual y omite los detalles.

### Revisión de reportes e issues

- Sin reportes nuevos en `bugs.txt` ni en el issue #4 desde el vigésimo sexto
  ciclo (último comentario: 2026-11-23T06:23Z).
- Sin pull requests abiertos. Sigue abierto solo el issue #4 (backlog).
- Bugs pendientes que no se tocan: **R-4f8a2c60** (splash, espera Q-008) y
  **R-6a1f8c23** (arrastre con la ventana maximizada, espera Q-011).

### Verificación — vigésimo séptimo ciclo

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 930 pasan, 1 omitido,
  64 subtests.
- `python -m pyflakes $(git ls-files '*.py')` y `python -m py_compile` limpios.
- Pruebas nuevas: `tests/test_config_and_removeme_robustness.py` (21). Con el
  código anterior fallan 17 de las 21 (comprobado con `git stash` de los tres
  archivos tocados); las 4 restantes cubren rutas y el camino válido que no
  cambiaban.

### Aprobaciones — `CONFIRM.MD`

- Revisado: el último commit que toca el archivo es `b5e269d` (openhands,
  vigésimo sexto ciclo) y no hay respuestas nuevas del propietario desde
  `0ac5457`. Q-004, Q-007, Q-008 y Q-011…Q-014 siguen pendientes. No se aplicó
  ninguna mejora ni cambio de engine sin aprobación.

### Release — no preparado

- El último reporte externo sigue siendo del 2026-11-23 (`bugs.txt`), así que
  el requisito de 7 días sin reportes nuevos y el periodo de observación no han
  terminado. No se generaron `flat cube` ni `blind cube`.

## 2026-11-23 — vigésimo sexto ciclo

### Corregido — el guardado de Configuración abortaba la aplicación y congelaba la ventana

Reportado por **JesusQuijada34** en `bugs.txt` («al maximizar o restaurar o al
cambiar opciones en configuración, porque se queda congelado un rato?»).
Registrados como **R-3c7a1e90** y **R-9e2b4d17**.

- **R-3c7a1e90 — una ruta de proyecto imposible cerraba la aplicación:** el
  guardado automático llamaba a `os.makedirs()` sin capturar `OSError`. Como el
  guardado corre dentro de un slot de PyQt6, escribir una carpeta que no se
  puede crear (unidad inexistente, ruta bajo un archivo, carpeta sin permisos)
  terminaba en `Fatal Python error: Aborted` sin mensaje. Ahora
  `ensure_config_directories()` crea y valida las dos carpetas antes de
  persistir; si falla, el guardado se cancela, la configuración anterior queda
  intacta y el aviso sale por el `Reporter` (barra de estado en el guardado
  automático, diálogo cuando el guardado es explícito).
- **R-9e2b4d17 — cada cambio repintaba el tema dos veces y reiniciaba el
  motor:** `_save_app_config_compact()` reaplicaba siempre
  `apply_ui_language()`, `_apply_leviathan_and_personalization()` y
  `apply_theme()`. Como la personalización ya termina en `apply_theme()`, el
  tema se repintaba dos veces por guardado, y `apply_ui_language()` volvía a
  poblar el selector de motores dejándolo en BlindCube. Ahora
  `settings_appearance_state()` captura sólo los valores visuales antes y
  después de guardar y `settings_reapply_plan()` decide qué reaplicar: nada si
  el cambio fue una ruta o un aviso, `apply_theme()` una sola vez si cambió un
  valor visual, la personalización si cambió el modo de presentación y la
  retraducción sólo cuando cambió el idioma.

### Registrado — pendientes y no reproducidos

- **R-6a1f8c23 — arrastrar la titlebar con la ventana maximizada la mueve:**
  `lib/window_manager_bridge._wire_titlebar()` llama a `startSystemMove()` sin
  comprobar el estado de la ventana; el manejador original de `lib/TitleBar.py`
  sí lo comprobaba. Cambia el ciclo de vida de la ventana (restaurar al
  arrastrar, maximizar al soltar arriba, ajuste a media pantalla), así que se
  acumula como **Q-011** y **no se ha modificado**.
- **R-4d8f2b61 — botón Guardar en Configuración:** no se reproduce. La pestaña
  Configuración no instala barra de acciones y `SettingsPanel` no tiene ningún
  botón «Guardar»; el guardado es automático. Se añade una prueba de regresión
  para que el botón no reaparezca.

### Registrado — cambios de engine pendientes

Se añaden a `bugs.md` y a `CONFIRM.MD` sin implementar: **Q-011** (ventana:
arrastre, maximizado y media pantalla), **Q-012** (tareas en segundo plano y
barra marquee en las barras de acción), **Q-013** (actualizaciones silenciosas
de parches de seguridad) y **Q-014** (eventos en el sidebar y temas de
temporada).

### Verificación — vigésimo sexto ciclo

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 909 pasan, 1 omitido,
  64 subtests.
- `python -m pyflakes $(git ls-files '*.py')` y `python -m py_compile` limpios.
- Pruebas nuevas: `tests/test_settings_save_guards.py` (13). Las 13 fallan con
  el código anterior (comprobado con `git stash` de `packagemaker.py`) y la
  ejecución termina en `Fatal Python error: Aborted`, que es el cierre que
  sufría la aplicación.
- Medición real offscreen con la ventana construida (348 widgets): guardar sólo
  una ruta pasa de 0,20 s a 0,002 s; un cambio de densidad o de modo de
  presentación repinta el tema una vez (0,10 s) en lugar de dos; un cambio de
  idioma retraduce en 0,006 s; y la elección de FlatCube sobrevive al guardado.

### Aprobaciones — `CONFIRM.MD`

- Revisado: el último commit del archivo sigue siendo `0ac5457`
  (`JesusQuijada34 <jesusquijada34.gh@gmail.com>`, verificado con la API de
  GitHub) y no hay respuestas nuevas. Q-004, Q-007 y Q-008 siguen pendientes;
  se añaden Q-011, Q-012, Q-013 y Q-014. No se aplicó ninguna mejora ni cambio
  de engine sin aprobación.

### Release — no preparado

- El último reporte externo es del 2026-11-23 (`bugs.txt`), así que el
  requisito de 7 días sin reportes nuevos sigue en curso y el periodo de
  observación no ha terminado. No se generaron `flat cube` ni `blind cube`.

## 2026-11-23 — vigésimo quinto ciclo

### Corregido — el hover del sidebar parpadeaba y los iconos quedaban apretados

Reportado por **JesusQuijada34** en su respuesta a Q-010 de `CONFIRM.MD` (commit `0ac5457`). Registrado como **R-5b1d9e47**.

- **R-5b1d9e47 — el ítem de la barra lateral cambiaba de color a destiempo:** `_HoverFade` reescribía la hoja de estilo del ítem en cada fotograma. Cada `setStyleSheet()` fuerza un re-polish y, mientras se reevaluaba el estilo, se aplicaba la regla heredada `QWidget#NavigationSidebar QPushButton:hover` (y `:checked`, con borde de acento), de modo que el fondo saltaba entre el color de hover y el gris de reposo. Además, el fondo de selección del tema claro era un azul fijo `rgba(0, 120, 212, 0.18)` ajeno al acento configurado. Ahora `SidebarItem` pinta el resalte en `paintEvent` con la propiedad animada `hoverProgress` (una sola `QPropertyAnimation` reutilizada) sin tocar el QSS, su selector `QPushButton#SidebarNavItem[pmNavItem="true"]` se impone a la regla heredada, el fondo de selección se deriva del acento con `with_alpha()` y, al seleccionar un ítem, se retira el tinte de hover.
- **R-5b1d9e47 — iconos apretados:** el ancho por defecto de la barra lateral pasa de 260 a 270 px (`SIDEBAR_MAX_WIDTH`, `DEFAULT_USER["sidebar_width"]`) y el padding derecho del ítem de 10 a 14 px. Los perfiles con el valor heredado 260 se migran una sola vez (clave `sidebar_width_migrated`), sin tocar un ancho elegido a mano por el usuario.

### Añadido — mejoras aprobadas por el propietario

Aprobadas con `[x] SÍ` en `CONFIRM.MD` (commit `0ac5457`, autoría verificada con la API de GitHub).

- **R-d23039c0 (Q-001) — reporte de errores opcional:** nuevo `lib/errorReporter.py`. Sólo envía si `telemetry_enabled` es verdadero **y** `telemetry_endpoint` está configurado; lo hace en un hilo daemon con 5 s de límite. `sanitize()` sustituye la carpeta personal por `~`, cualquier ruta absoluta por `<path>` y los valores con pinta de credencial por `<redacted>`; nunca envía variables de entorno. `install_excepthook()` se encadena al hook original sin alterar su comportamiento y se instala en `main()`. Desactivado por defecto; documentado en `docs/privacy.md`.
- **R-5d8e2a41 (Q-002) — acentos en publisher y appname:** `ProjectNameFormatter.transliterate()` (NFKD sin marcas diacríticas) se aplica en `normalize_publisher()` y `normalize_app_id()`. `Jesús` → `Jesus`, `Ñandú Labs` → `Nandu-Labs`. El nombre canónico sigue siendo ASCII, así que la lectura de proyectos existentes no cambia.
- **R-4c8e1f27 (Q-003) — el publisher conserva su capitalización:** `handle_cli_action('create_project')`, `_ejecutarCreacionProyecto()`, `DashboardWindow`, la TUI y las acciones `compile`/`repair` dejan de forzar `.lower()` y pasan el publisher por `normalize_publisher()`. Los proyectos nuevos se llaman `Influent.demo.…` y su `details.xml` declara `<publisher>Influent</publisher>`; la búsqueda sigue sin distinguir mayúsculas, así que los proyectos antiguos se localizan igual.

### Reparado — canal de aprobación

- **R-7a3e1d92 — `CONFIRM.MD` tenía marcadores de conflicto de merge:** el bloque Q-008 contenía `<<<<<<< HEAD`/`=======`/`>>>>>>> 418c3e3` con dos respuestas contradictorias. Se reparó el archivo, se registraron las decisiones verificadas en `Historial` y Q-008 vuelve a `Pendientes` como pregunta única. `tests/test_confirm_channel.py` impide que vuelva a committearse con conflictos o con preguntas duplicadas.

### Registrado — bug pendiente de aprobación de engine

- **R-4f8a2c60 — splash simultáneo y avisos de ventana en Windows:** `IntegratedSplash` se crea con `parent=main_window` y `WA_TranslucentBackground`, y el efecto `WipeWindow` (ventana por capas) se aplica sobre un widget hijo; de ahí los avisos `QWidgetWindow(...) must be a top level window` y `UpdateLayeredWindowIndirect failed for ptDst=...`, y que el splash se dibuje a la vez que la ventana principal. Depende del cambio de engine Q-008, cuya respuesta quedó ambigua por el conflicto de merge, así que **no se ha tocado el ciclo de vida de ventanas**.

### Verificación — vigésimo quinto ciclo

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 892 pasan, 1 omitido, 64 subtests.
- `python -m pyflakes $(git ls-files '*.py')` y `python -m py_compile` limpios.
- Pruebas nuevas: `tests/test_error_reporter.py` (6), `AccentTransliterationTests` (5), `AccentedPublisherCreateTests` (1), las cuatro de sidebar en `tests/test_hover_and_tokens.py` y `tests/test_confirm_channel.py`.
- Comprobación real offscreen: un `SidebarItem` dentro de un `QWidget#NavigationSidebar` pasa de `(40, 40, 40)` en reposo a `(55, 55, 55)` con `hoverProgress = 1.0`, sin reaplicar la hoja de estilo; `Jesús` + `Aplicación Demo` crea `Jesus.aplicacion-demo.…-Danenone` con `<publisher>Jesus</publisher>`; e `Influent` + `cwd-test` crea `Influent.cwd-test.…` con `<publisher>Influent</publisher>`.

### Aprobaciones — `CONFIRM.MD`

- `CONFIRM.MD` revisado (último commit del archivo: `0ac5457`, autor `JesusQuijada34 <jesusquijada34.gh@gmail.com>`, verificado con la API de GitHub). Aplicadas Q-001, Q-002 y Q-003; Q-005, Q-006, Q-009 y Q-010 quedan verificadas como ya implementadas. Q-004 se reenvía para aclaración (la respuesta mezcla una decisión delegada con una condición incompatible con el backend zipapp); Q-007 sigue sin marcar y Q-008 se repite porque su respuesta estaba partida por el conflicto.

### Release — no preparado

- El último reporte externo es del 2026-11-22 y este ciclo añade R-4f8a2c60, así que el requisito de 7 días sin reportes nuevos y el periodo de observación de 3 días siguen en curso. No se generaron `flat cube` ni `blind cube`.

## 2026-11-23

### Corregido — configuración y proyectos corruptos tumbaban el arranque

Hallazgo del vigésimo cuarto ciclo de mantenimiento (sin reporte externo; reportado por JesusQuijada34 en la auditoría interna). Commit `4e78f2e`.

- **R-9c1e5b74 — valores numéricos corruptos en `pm.data` impedían arrancar la GUI:** el panel de configuración, `apply_theme()`, el ancho inicial de la barra lateral y el aviso de reinicio convertían `sidebar_width`, `sidebar_accent_width`, `card_opacity`, `dpi_scale` y `applied_dpi_scale` con `int()`/`float()` directos. Como `data/pm.data` es editable a mano, un texto, una lista o `null` en esas claves lanzaba `ValueError`/`TypeError` al construir la ventana principal. `lib/pm_data.py` gana `coerce_int()`, `coerce_float()`, `PMDataStore.get_user_int()` y `get_user_float()`: aceptan números o texto numérico y caen al valor por defecto con cualquier otro tipo.
- **R-2b7d4a90 — `find_flarm_project()` revienta con la carpeta de proyectos ilegible o un `package_config.json` corrupto:** `pmCodeEditor` recorría `~/Documents/Packagemaker Projects` con `os.listdir()` sin capturar `OSError` y leía cada configuración capturando solo `(OSError, KeyError)`. Un JSON truncado (`JSONDecodeError`), un JSON que no era objeto (`AttributeError`) o un campo no textual (`.lower()` sobre un número) cortaban el arranque del editor con un traceback. Ahora la carpeta se lista una sola vez dentro de `try/except OSError`, la lectura captura `(OSError, ValueError)`, exige un objeto y normaliza los campos a texto.
- **R-5d8f1c36 — la depuración del editor `.mexf` lanzaba `yaml.YAMLError` dentro de un slot de Qt:** `MexfEditorDialog._document()` llamaba a `yaml.safe_load()` sin protegerlo. Con un documento a medio escribir, «Paso», «Continuar», «Detener» o el punto de ruptura provocaban una excepción no controlada y PyQt6 abortaba la aplicación. Ahora `_document()` captura `yaml.YAMLError` y devuelve un documento vacío; el lint sigue señalando el error y la depuración termina con «depuración finalizada».
- **R-8a2f6d51 — `uninstall_plan` (rama Windows) dejaba escapar `OSError`:** la rama Linux captura `OSError` por objetivo, pero la de Windows comprobaba `reg.exists()` y llamaba a `unlink()` fuera de todo `try`, rompiendo el contrato de la función. Ahora registra el motivo en `skipped`.

### Verificación — vigésimo cuarto ciclo

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 877 pasan, 1 omitido, 64 subtests.
- `python -m pyflakes $(git ls-files '*.py')` y `python -m py_compile` limpios.
- Las pruebas nuevas fallan con el código anterior (18 fallos, comprobado revirtiendo los seis archivos fuente a `6a8a977`): `CoercionTests` (4), `SettingsPanelRobustnessTests` (5 subtests), `FindFlarmProjectTests` (5), el caso de YAML inválido del editor `.mexf` y el de `uninstall_plan` en Windows.
- Reproducción real (Python 3.13, `QT_QPA_PLATFORM=offscreen`): `SettingsPanel` con `sidebar_accent_width="tres"`/`card_opacity=None`/`[1]` lanzaba `ValueError`/`TypeError`; `find_flarm_project` con `{no es json`, `[1, 2]`, `{"titulo": 5}` o la carpeta en modo `000` lanzaba `JSONDecodeError`/`AttributeError`/`PermissionError`; los botones de depuración `.mexf` lanzaban `yaml.ParserError`; y `uninstall_plan(..., platform_name="win32")` con un directorio ilegible lanzaba `PermissionError`. Ahora todos degradan a valores por defecto, lista vacía, «depuración finalizada» o `skipped`.

### Aprobaciones — `CONFIRM.MD`

- `CONFIRM.MD` revisado (último commit del archivo: `6a8a977`, autor `openhands <openhands@all-hands.dev>` verificado con la API de GitHub): `Q-001`…`Q-010` siguen sin casillas marcadas, así que no hay respuestas válidas que aplicar. No se implementó ninguna mejora ni cambio de engine.

### Release — no preparado

- El último reporte externo sigue siendo el del propietario del 2026-11-22, de modo que el requisito de 7 días sin reportes nuevos y el periodo de observación de 3 días siguen en curso. No se generaron `flat cube` ni `blind cube`.

### Corregido — las rutas sin permisos terminaban en traceback

Hallazgo del vigésimo tercer ciclo de mantenimiento (sin reporte externo; reportado por JesusQuijada34 en la auditoría interna). Commit `743c914`.

En Python 3.13 `Path.exists()`, `Path.is_file()`, `Path.is_dir()` y `Path.iterdir()` propagan `PermissionError` cuando el directorio padre no es accesible. La CLI y la GUI comprobaban rutas del usuario con esas llamadas directas, así que un archivo o carpeta sin permisos rompía comandos que debían responder con un mensaje legible.

- **R-4c7a9e13 — `--inspect --inspect-extract` con un destino bloqueado:** `export_header_assets()` llamaba a `mkdir()`/`write_bytes()` fuera de todo `try`; un destino ocupado por un archivo normal lanzaba `FileExistsError` y uno sin permiso, `PermissionError`. Ahora la función traduce `OSError` a `IflappError` y el helper responde `[ERROR] …` con código 1 (en modo JSON el error va a stderr).
- **R-8e2b5c43 — `--list-asksome` con una raíz ilegible:** `list_installed()` recorría `root.iterdir()` sin capturar `OSError`. Ahora una raíz ilegible se trata como vacía y el CLI informa «Sin artefactos .asksome instalados» con código 0.
- **R-3d9f1a76 — `compile`/TUI con la carpeta base ilegible:** `iter_projects()`, `list_projects()`, `is_project_directory()` y `locate_project()` propagaban `PermissionError` desde `iterdir()`/`is_dir()`/`is_file()`. Ahora usan los envoltorios de `lib/file_ops.py` y el CLI responde `[ERROR] No se encontró proyecto que coincida con …`.
- **R-6c1e8b52 — `--buildthis`/`--ide-run`/`--shell-info` con rutas ilegibles:** las comprobaciones `Path.exists()`/`is_file()`/`is_dir()` se sustituyen por `path_exists()`/`path_is_file()`/`path_is_dir()`, con mensajes que distinguen «no existe» de «no es accesible».
- **R-7b3e9c28 — `--install-asksome` con un artefacto ilegible:** `artifact.is_file()` quedaba fuera del `try` y `_read_container()` no traducía `OSError`. Ahora la comprobación es segura y el lector lanza `AsksomeError` con la ruta y el motivo.
- **R-5a9d2f74 — abrir una carpeta genérica o lanzar MoonFix por lotes tumbaba la GUI:** `DashboardWindow._open_as_generic_project()` y `PackageTodoGUI.mf_start_scan()` llamaban a `os.listdir()` sin capturar `OSError`; en PyQt6 una excepción no controlada en un slot aborta la aplicación. Ahora el panel abre el editor sin guion y MoonFix muestra un diálogo de error.
- **R-2f8a4d61 — `remove_tree()` lanzaba `PermissionError` pese a prometer que no lanza:** usaba `Path.exists()` al empezar y al terminar. `_tree_exists()` emplea `os.lstat()` y distingue «no existe» de «no se puede comprobar»; `remove_tree()` devuelve `False` cuando no puede verificar el borrado.

`lib/file_ops.py` gana los envoltorios `path_exists()`, `path_is_file()`, `path_is_dir()` y `list_directory()`, que degradan un `OSError` a `False`/lista vacía y son la vía recomendada para rutas que vienen del usuario.

### Verificación — vigésimo tercer ciclo

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 865 pasan, 1 omitido, 55 subtests.
- `python -m pyflakes $(git ls-files '*.py')` y `python -m py_compile` limpios.
- Las 14 pruebas nuevas de `tests/test_unreadable_paths.py` pasan; 13 de ellas fallan con el código anterior (comprobado con `git stash` de `lib/file_ops.py`, `lib/project_locator.py`, `lib/blindcubeEngine/asksome_installer.py`, `lib/blindcubeEngine/asksome_format.py`, `lib/blindcubeEngine/iflapp_format.py`, `lib/cliHandler.py`, `lib/pm_dashboard.py` y `packagemaker.py`).
- Reproducción real (Python 3.13, permisos POSIX): `--inspect … --inspect-extract <archivo>`, `--list-asksome --install-root <dir 000>`, `compile` con `BASE_DIR` `000`, `--buildthis <proyecto 000>`, `--ide-run <dir 000>/app.py`, `--shell-info <dir 000>/demo.asksome` y `--install-asksome <dir 000>/demo.asksome` terminaban en `PermissionError` con traceback; ahora responden con `[ERROR] …` y código 1, o con «Sin artefactos .asksome instalados» y código 0. Abrir una carpeta `000` como proyecto genérico o lanzar MoonFix por lotes sobre ella tumbaba la GUI; ahora no.

### Aprobaciones — `CONFIRM.MD`

- `CONFIRM.MD` revisado (último commit del archivo: `8a21a4f`, autor `openhands-agent` verificado con la API de GitHub): `Q-001`…`Q-010` siguen sin casillas marcadas, así que no hay respuestas válidas que aplicar. No se implementó ninguna mejora ni cambio de engine.

### Release — no preparado

- El último reporte externo sigue siendo el del propietario del 2026-11-22, de modo que el requisito de 7 días sin reportes nuevos y el periodo de observación de 3 días siguen en curso. No se generaron `flat cube` ni `blind cube`.

## 2026-11-22

### Corregido — `--compile-mexf` lanzaba traceback con entradas ilegibles

Hallazgo del vigésimo segundo ciclo de mantenimiento (sin reporte externo; reportado por JesusQuijada34 en la auditoría interna). Commit `f8ea814`.

- **R-6d2f8a41 — `--compile-mexf` no traducía los fallos del sistema de archivos:** `compile_mexf_project()` leía `details.xml` con `ET.parse()` y los módulos `.mexf` con `Path.read_text()` sin capturar `OSError`. Un `details.xml` sin permiso de lectura terminaba en `PermissionError`; un `.mexf/main.mexf` ilegible hacía lo propio desde `parse_mexf()`; y un directorio `.mexf/` sin permiso reventaba en `main.is_file()` dentro de `discover_mexf_modules()`. `MexfCompileHelper.compile()` solo capturaba `MexfCompileError`, de modo que el CLI mostraba un traceback. Ahora `parse_mexf()` traduce `OSError` a `MexfError`, `detect_mexf_format()` devuelve `"unknown"` cuando no puede leer, `read_project_details()` y `discover_mexf_modules()` convierten los fallos en `MexfCompileError`, y el helper del CLI responde `[ERROR] Compilación .mexf fallida: …` con código 1. Un proyecto legible sigue generando el `.asksome` firmado.

### Verificación — vigésimo segundo ciclo

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 851 pasan, 1 omitido, 55 subtests.
- `python -m pyflakes $(git ls-files '*.py')` y `python -m py_compile` limpios.
- Las 5 pruebas nuevas de `tests/test_mexf_asksome.py` fallan con el código anterior (comprobado con `git stash` de `lib/mexf_parser.py`, `lib/mexf_compiler.py` y `lib/cliHandler.py`) y pasan con `f8ea814`.
- Reproducción real: `--compile-mexf` sobre un proyecto con `details.xml`, `.mexf/main.mexf` o el directorio `.mexf/` sin permisos terminaba en `PermissionError` con traceback; ahora imprime `[ERROR] Compilación .mexf fallida: …` y devuelve 1. Un proyecto legible sigue generando el `.asksome` (`[OK] Artefacto .asksome generado`, código 0).

### Aprobaciones — `CONFIRM.MD`

- `CONFIRM.MD` revisado (último commit del archivo: `5fde875`, autor `openhands <openhands@all-hands.dev>`): `Q-001`…`Q-010` siguen sin casillas marcadas, así que no hay respuestas válidas que aplicar. No se implementó ninguna mejora ni cambio de engine.

### Release — no preparado

- El último reporte externo sigue siendo el del propietario del 2026-11-22, de modo que el requisito de 7 días sin reportes nuevos y el periodo de observación de 3 días siguen en curso. No se generaron `flat cube` ni `blind cube`.

## 2026-11-22

### Corregido — `--shell-info` y la vista previa lanzaban traceback con rutas inaccesibles

Hallazgo del vigésimo primer ciclo de mantenimiento (sin reporte externo; reportado por JesusQuijada34 en la auditoría interna). Commit `edb049f`.

- **R-4e8b2d17 — `--shell-info` y `--shell-preview` terminaban en traceback con un paquete ilegible o un destino bloqueado:** `NativeShellHelper.info()` solo capturaba `ValueError`, pero `native_shell.package_info()` lee el archivo con `Path.read_bytes()`, de modo que un paquete sin permiso de lectura escapaba como `PermissionError`. Además, `export_icon_preview()` crea el directorio de destino con `mkdir()` fuera del `try`, así que `--shell-preview` sobre una ruta ocupada por un archivo normal terminaba en `FileExistsError` (y sobre una ruta sin permiso, en `PermissionError`). El propio `python -m lib.native_shell --info` ya trataba `(ValueError, OSError)` como error esperado. Ahora `NativeShellHelper.info()` captura `(ValueError, OSError)` en ambos pasos y responde `[ERROR] …` / `[ERROR] No se pudo exportar la vista previa: …` con código 1; en modo `--shell-info-json` el error va a stderr y stdout queda vacío. `native_shell._thumbnail_main()` también traduce esos fallos a código 1 para que el generador de miniaturas del escritorio no muestre traceback.

### Verificación — vigésimo primer ciclo

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 846 pasan, 1 omitido, 55 subtests.
- `python -m pyflakes $(git ls-files '*.py')` y `python -m py_compile` limpios.
- Las 4 pruebas nuevas de `tests/test_native_shell.py` fallan con el código anterior (comprobado con `git stash` de `lib/cliHandler.py` y `lib/native_shell.py`) y pasan con `edb049f`.
- Reproducción real: `--shell-info` sobre un archivo `.iflapp` con permisos `000` respondía con `PermissionError` y traceback; ahora imprime `[ERROR] [Errno 13] Permission denied: …` y devuelve 1. `--shell-info <asksome> --shell-preview <archivo normal>` respondía `FileExistsError`; ahora imprime `[ERROR] No se pudo exportar la vista previa: [Errno 17] File exists: …` sin traceback. `--shell-info-json` mantiene stdout vacío y el error en stderr.

### Aprobaciones — `CONFIRM.MD`

- `CONFIRM.MD` revisado (último commit del archivo: `ee13356`, autor `openhands <openhands@all-hands.dev>`): `Q-001`…`Q-010` siguen sin casillas marcadas, así que no hay respuestas válidas que aplicar. No se implementó ninguna mejora ni cambio de engine.

### Release — no preparado

- El último reporte externo sigue siendo el del propietario del 2026-11-22, de modo que el requisito de 7 días sin reportes nuevos y el periodo de observación de 3 días siguen en curso. No se generaron `flat cube` ni `blind cube`.

## 2026-11-22

### Corregido — `editor_config.json` con forma no válida rompía el arranque

Hallazgo del vigésimo ciclo de mantenimiento (sin reporte externo; reportado por JesusQuijada34 en la auditoría interna). Commit `6f45dd0`.

- **R-7c9e2a45 — Un `data/pmCodeEditor/editor_config.json` válido pero con forma inesperada tumbaba el panel y el editor:** el panel (`DashboardWindow`) y el editor (`EditorWindow`) comparten ese archivo. Un `default_interpreter` que no era texto (`123`, `["x"]`, `{...}`) se asignaba a `os.environ`, que lanza `TypeError: str expected`, de modo que el panel no se construía. En el editor, un documento no-objeto (`[]`, `"texto"`) reventaba en `cfg.get()` con `AttributeError`, y un `default_interpreter` lista/objeto lo hacía en `os.path.isfile()` con `TypeError`. La corrección anterior R-9a3d6f20 solo cubrió el caso no-objeto del panel, no el valor mal tipado ni el editor. Ahora `DashboardWindow.load_config()` adopta el intérprete solo si es una cadena no vacía, y `EditorWindow._load_editor_config()` descarta los documentos que no son objeto y exige una cadena no vacía antes de `os.path.isfile()`.

### Verificación — vigésimo ciclo

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 842 pasan, 1 omitido, 55 subtests.
- `python -m pyflakes $(git ls-files '*.py')` y `python -m py_compile` limpios.
- Las 3 pruebas nuevas de `tests/test_local_config_robustness.py` (`test_non_string_interpreter_is_ignored` del panel y las dos de `TestEditorConfigShapes`) fallan con el código anterior (comprobado con `git stash` de `lib/pm_dashboard.py` y `pmCodeEditor.py`) y pasan con `6f45dd0`.
- Reproducción real: con `{"default_interpreter": 123}` el panel terminaba en `TypeError: str expected, not int`; con `[]` el editor en `AttributeError: 'list' object has no attribute 'get'`; con `{"default_interpreter": ["x"]}` en `TypeError: stat: path should be string...`. Ahora ambos abren y conservan un `python_path` textual.

### Aprobaciones — `CONFIRM.MD`

- `CONFIRM.MD` revisado (último commit del archivo: `a593c75`, autor `openhands <openhands@all-hands.dev>`): `Q-001`…`Q-010` siguen sin casillas marcadas, así que no hay respuestas válidas que aplicar. No se implementó ninguna mejora ni cambio de engine.

### Release — no preparado

- El último reporte externo sigue siendo el del propietario del 2026-11-22, de modo que el requisito de 7 días sin reportes nuevos y el periodo de observación de 3 días siguen en curso. No se generaron `flat cube` ni `blind cube`.

## 2026-11-22

### Corregido — el dropper `.run` lanzaba traceback con un paquete corrupto

Hallazgo del decimonoveno ciclo de mantenimiento (sin reporte externo; reportado por JesusQuijada34 en la auditoría interna). Commit `caeef80`.

- **R-7f2b9c63 — Un `.run` con el `.iflapp` embebido corrupto lanzaba traceback:** el stub autónomo generado por `create_dropper()` confiaba en la cabecera embebida. Una descarga cortada o un payload alterado hacía que `_header()` decodificara JSON sin comprobar longitud y que `_extract_v2()` indexara `header["payload"]` sin validar el tipo, así que el usuario final veía `UnicodeDecodeError`, `JSONDecodeError`, `KeyError`, `binascii.Error` o `IndexError` en lugar de un mensaje legible. Ahora `_decode_header()` valida JSON y objeto, `_header()` valida longitudes y truncamiento, y `_extract_v2()` valida `payload`/`offset`/`size` y traduce los fallos de descifrado, `lzma` y `tar` a `SystemExit` legible. `_extract_zip()` y `main()` hacen lo propio con ZIP y con `--password` sin valor; `read_dropper_header()` devuelve `IflappError` en vez de `binascii.Error`. Un dropper válido sigue ejecutando la app con código 0.

### Verificación — decimonoveno ciclo

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 839 pasan, 1 omitido, 55 subtests.
- `python -m pyflakes $(git ls-files '*.py')` y `python -m py_compile` limpios.
- Los 4 casos nuevos de `tests/test_iflapp_dropper_sandbox.py` (payload corrupto, payload truncado, `--password` sin valor y base64 corrupto en el lector) fallan con el código anterior (comprobado con `git stash` de `dropper.py`).
- Reproducción real: un `.run` con el bloque base64 sustituido por bytes aleatorios terminaba en `UnicodeDecodeError`/`JSONDecodeError` con traceback; ahora responde `Cabecera .iflapp truncada.` o `Cabecera .iflapp corrupta: …` y código 1. El dropper válido imprime `Hola desde demo!` y devuelve 0.

### Aprobaciones — `CONFIRM.MD`

- `CONFIRM.MD` revisado: `Q-001`…`Q-010` siguen sin casillas marcadas, así que no hay respuestas válidas que aplicar. No se implementó ninguna mejora ni cambio de engine.

### Release — no preparado

- El último reporte externo sigue siendo el del propietario del 2026-11-22, de modo que el requisito de 7 días sin reportes nuevos y el periodo de observación de 3 días siguen en curso. No se generaron `flat cube` ni `blind cube`.

## 2026-11-22

### Corregido — el build de la GUI moría en silencio y la carpeta de salida lanzaba traceback

Hallazgos del decimoctavo ciclo de mantenimiento (sin reporte externo; reportados por JesusQuijada34 en la auditoría interna). Commits `3920254` y `81e1aec`.

- **R-2c7e9b41 — Metadatos no canónicos mataban la QThread del build sin aviso:** el CLI valida la ley de nombres con `_validate_compiler_metadata()`, pero la GUI no. Un `details.xml` con `<publisher>Jesús</publisher>`, un `app` con caracteres no admitidos o una versión sin `X.x` hacía que `ProjectNameFormatter.format_package_folder()` lanzara `ValueError` dentro de `QThread.run()`. La excepción no emitía `error`, así que la interfaz quedaba en «compilando» sin mensaje. Ahora `FlangCompiler._validate_metadata_naming()` valida publisher/app/versión al inicio de `run()` y convierte el fallo en `last_error` con `[ERROR]`; además, `BuildThread.run()` envuelve la construcción y ejecución del compilador en un `try/except` que emite `error`, de modo que ninguna excepción imprevista deja la GUI colgada.
- **R-5b3d8f27 — Una carpeta de salida inaccesible lanzaba traceback:** `--buildthis --output`, el subcomando `compile`, `FlangCompiler.__init__` y `create_package()` llamaban a `mkdir()` sin proteger `OSError`. Una ruta bajo un archivo, sin permisos o en una unidad inexistente terminaba en `FileNotFoundError`/`NotADirectoryError`/`PermissionError` con traceback (y en la GUI, con el hilo muerto sin `error`). Ahora `_prepare_output_directory()` en el CLI responde `[ERROR] No se pudo preparar la carpeta de salida …` con código 1, y el compilador registra el fallo en `last_error`/`output_path_ready` para publicarlo sin lanzar. La persistencia del payload `.env` también avisa si `config/` está bloqueado en vez de lanzar desde la QThread.

### Verificación — decimoctavo ciclo

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 835 pasan, 1 omitido, 55 subtests.
- `python -m pyflakes $(git ls-files '*.py')` y `python -m py_compile` limpios.
- Reproducción real: `--buildthis <proyecto> --output /tmp/blocker/out` (con `/tmp/blocker` como archivo normal) responde `[ERROR] No se pudo preparar la carpeta de salida /tmp/blocker/out: [Errno 20] Not a directory` con código 1, sin traceback.
- Un proyecto con `<publisher>Jesús</publisher>` ya no mata la QThread: `BuildThread.run()` emite `Metadatos de proyecto no válidos: Publisher inválido…` y `FlangCompiler.run()` devuelve `None` sin excepción. 3 de los 6 casos nuevos fallan con el código anterior (comprobado con `git stash` de `BuildThread.py`).

### Aprobaciones — `CONFIRM.MD`

- `CONFIRM.MD` revisado (último commit del archivo: `3f36cc9`, autor `openhands <openhands@all-hands.dev>`): `Q-001`…`Q-010` siguen sin casillas marcadas, así que no hay respuestas válidas que aplicar. No se implementó ninguna mejora ni cambio de engine.

### Release — no preparado

- El último reporte externo sigue siendo el del propietario del 2026-11-22, de modo que el requisito de 7 días sin reportes nuevos y el periodo de observación de 3 días siguen en curso. No se generaron `flat cube` ni `blind cube`.

## 2026-11-22

### Corregido — configuración de build y raíz de instalación no válidas

Hallazgos del decimoséptimo ciclo de mantenimiento (sin reporte externo; reportados por JesusQuijada34 en la auditoría interna). Commit `b656928`.

- **R-6c2a8f14 — Un `config/settings.json` no-objeto tumbaba la compilación:** `FlangCompiler._load_scripts_to_compile()` llamaba a `settings.get("build")` sin comprobar el tipo del documento. Un archivo editado a mano que seguía siendo JSON válido pero no era un objeto (`[]`, `"texto"`, `5`) lanzaba `AttributeError` en el constructor del compilador, así que la GUI y `--buildthis`/`compile` se interrumpían con un traceback antes de la validación de metadatos. Ahora un documento no-objeto degrada al descubrimiento histórico de guiones; un `build` no-objeto o unos `scripts` mal tipados siguen rechazándose con el mensaje existente.
- **R-8b3d1e57 — Una raíz de instalación `.asksome` inválida lanzaba traceback:** `install_asksome()` no protegía `root.mkdir()` ni `shutil.rmtree(target)`. Si `--install-root` apuntaba a un archivo, a una ruta sin permisos o el destino era un archivo, el CLI terminaba con `FileExistsError`/`PermissionError`/`NotADirectoryError` en lugar de un `[ERROR]` legible. Ahora la preparación de la raíz, la limpieza del destino y la extracción traducen `OSError` a `AsksomeInstallError`; el CLI responde `[ERROR] Instalación .asksome fallida: …` con código 1. El `app_id` se sigue validando antes de tocar el disco.

### Verificación — decimoséptimo ciclo

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 829 pasan, 1 omitido, 55 subtests.
- `python -m pyflakes $(git ls-files '*.py')` y `python -m py_compile` limpios.
- El subtest de `settings.json` no-objeto falla con el código anterior (`AttributeError: 'list' object has no attribute 'get'`) y la prueba de la raíz de instalación falla con `FileExistsError`; ambas pasan con `b656928`.
- Reproducción real: `--install-asksome demo.asksome --install-root /tmp/blocked-root` (archivo normal) responde `[ERROR] Instalación .asksome fallida: No se pudo preparar la raíz de instalación …` con código 1, sin traceback.

### Aprobaciones — `CONFIRM.MD`

- `CONFIRM.MD` revisado (último commit del archivo: `3f36cc9`, autor `openhands <openhands@all-hands.dev>`): `Q-001`…`Q-010` siguen sin casillas marcadas, así que no hay respuestas válidas que aplicar. No se implementó ninguna mejora ni cambio de engine.

### Release — no preparado

- El último reporte externo sigue siendo el del propietario del 2026-11-22, de modo que el requisito de 7 días sin reportes nuevos y el periodo de observación de 3 días siguen en curso. No se generaron `flat cube` ni `blind cube`.

## 2026-11-22

### Corregido — la versión canónica del proyecto bloqueaba la compilación

Reporte del propietario (JesusQuijada34) en `bugs.txt`, commit `bed2e83`. Commit `2011588`.

- **R-9d4c2f18 — Pegar la versión exacta de `details.xml` impedía compilar:** la validación estricta de la página de compilación (`lib/blindcubeEngine/build_validation.py`) solo admitía `X.x[.z]`, así que una versión canónica como `v1.0-26.11-22.00` —el valor que guarda el propio proyecto— se rechazaba con «Versión inválida: usa X.x o X.x.z» y el build no arrancaba. El usuario lo describió como una rotura de la búsqueda exacta del proyecto. Ahora la validación acepta el timestamp canónico `-YY.MM-HH.MM` y el sufijo opcional de plataforma, igual que `ProjectNameFormatter`; `normalize_version_base()` sigue reduciendo la versión a su base antes de construir el nombre del artefacto. Los timestamps malformados y las plataformas desconocidas siguen bloqueados.

### Verificación — ciclo de R-9d4c2f18

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 827 pasan, 1 omitido, 51 subtests.
- `python -m pyflakes $(git ls-files '*.py')` y `python -m py_compile` limpios.
- Los 4 casos nuevos de versión canónica con timestamp fallan con el código anterior (comprobado con `git stash` de `build_validation.py`).
- Reproducción real: `validate_build_fields("influent", "jalen", "v1.0-26.11-22.00", "Knosthalij")` devolvía `version` inválida; ahora devuelve una lista vacía y `normalize_version_base()` produce `1.0`.

### Registrado — reporte de coreografía del splash

- El mismo reporte del propietario (`bugs.txt`, commit `bed2e83`) describe que el splash integrado se dibuja a la vez que la ventana principal y no antes, con avisos de Windows `QWidgetWindow(...) must be a top level window` y `UpdateLayeredWindowIndirect failed`. Es un cambio de comportamiento del engine: queda anotado en «Cambios de engine pendientes» nº 4 y en `CONFIRM.MD` (`Q-008`), sin implementar.

### Aprobaciones — `CONFIRM.MD`

- `CONFIRM.MD` revisado (último commit del archivo: `6028ac4`, autor `openhands-agent`): `Q-001`…`Q-010` siguen sin casillas marcadas, así que no hay respuestas válidas que aplicar. No se implementó ninguna mejora ni cambio de engine.

## 2026-11-22

### Corregido — el identificador de `.asksome` podía borrar datos fuera de la raíz de instalación

Hallazgos del decimosexto ciclo de mantenimiento (sin reporte externo; reportados por JesusQuijada34 en la auditoría interna). Commits `3f89823` y `f9f635a`.

- **R-4f9b2c81 — Un `.asksome` con id `.`/`..` borraba fuera de la raíz de instalación:** `_safe_app_id()` sustituía los caracteres no alfanuméricos por `_` pero conservaba los puntos, así que un artefacto con `metadata.id: ".."` producía `target = install_root/..`; `install_asksome()` lo veía existente y ejecutaba `shutil.rmtree()`, borrando el directorio **padre** de la raíz de instalación antes de fallar con `FileNotFoundError`. Con `id: "."` borraba la propia raíz, es decir, todas las apps instaladas. Ahora `_safe_app_id()` devuelve `asksome.app` cuando el identificador queda vacío al quitar los puntos y un nuevo `_validated_app_id()` exige un único componente de ruta antes de crear o borrar el destino.
- **R-2b9e4f73 — `--compile-mexf` lanzaba traceback si no podía escribir el `.asksome`:** `compile_mexf_project()` empaquetaba sin proteger la escritura, así que un `--mexf-output` que apuntaba a una carpeta (`IsADirectoryError`), a una ruta bajo un archivo (`NotADirectoryError`) o a un destino sin permisos (`PermissionError`) escapaba como traceback porque el CLI solo captura `MexfCompileError`. Ahora el staging, el empaquetado y los envoltorios se traducen a `MexfCompileError` con la ruta de destino y el CLI responde `[ERROR] Compilación .mexf fallida: …` con código 1.
- **R-7a3d5e62 — `--uninstall-asksome`/`--build-removeme` aceptaban `app_id` con traversal:** `uninstall_asksome()`, `read_record()` y `build_removeme()` construían la ruta con `install_root / app_id` sin validar el valor recibido por la CLI. `--uninstall-asksome "../victima"` borraba un directorio externo y una ruta absoluta (`/etc`, `C:...`) se usaba tal cual; `--build-removeme` escribía `removeme.py` fuera de la raíz. Los tres puntos de entrada validan ahora el identificador y lanzan `AsksomeInstallError`, que el CLI presenta como `[ERROR]` con código 1.

### Verificación — decimosexto ciclo

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 819 pasan, 1 omitido, 51 subtests.
- `python -m pyflakes $(git ls-files '*.py')` y `python -m py_compile` limpios.
- Los 6 casos nuevos fallan con el código anterior (comprobado con `git stash` de `lib/blindcubeEngine/asksome_installer.py` y `lib/mexf_compiler.py`).
- Reproducción real: instalar un `.asksome` con `id: ".."` borraba el padre de la raíz de instalación; ahora se instala en `<root>/asksome.app` y el marcador externo sobrevive. `--uninstall-asksome "../victim"` y `--build-removeme "../victim"` responden `[ERROR] Identificador de app inválido` con código 1 y dejan intacto el directorio externo. `--compile-mexf PROYECTO --mexf-output /tmp` responde `[ERROR] Compilación .mexf fallida: … Is a directory` con código 1 (antes: traceback).

### Aprobaciones — `CONFIRM.MD`

- `CONFIRM.MD` revisado: `Q-001`…`Q-010` siguen sin casillas marcadas y el último commit que toca el archivo no es de `JesusQuijada34`, así que no hay respuestas que aplicar. No se implementó ninguna mejora ni cambio de engine.

## 2026-11-22

### Corregido — parámetros y registros mal tipados en contenedores y `.asksome`

Hallazgos del decimoquinto ciclo de mantenimiento (sin reporte externo; reportados por JesusQuijada34 en la auditoría interna). Commit `e9437cb`.

- **R-3b8e5c71 — Un `install.json` con campos mal tipados rompía `--uninstall-asksome`:** `InstallRecord(**data)` no valida tipos, así que un registro con `"shortcuts": 5` se aceptaba y `uninstall_asksome()` reventaba al iterarlo (`TypeError: 'int' object is not iterable`); `"shortcuts": "texto"` iteraba caracteres e intentaba borrar rutas inexistentes. La desinstalación quedaba bloqueada justo cuando se necesita: para retirar una instalación dañada. Ahora `_record_from_mapping()` valida los campos de texto obligatorios y degrada `shortcuts`, `files` y `metadata` a su valor por defecto; `read_record()`, `list_installed()` y `uninstall_asksome()` lo usan. Un campo obligatorio no textual sigue produciendo `AsksomeInstallError` legible.
- **R-7c4d2a96 — Parámetros criptográficos mal tipados en `.blindkpkg`:** `_decrypt_parameters()` solo capturaba `KeyError`/`ValueError`. Un contenedor con `"salt": 5` o `"nonce": 5` lanzaba `TypeError` desde `bytes.fromhex()`, y `"mac": 5` lanzaba `TypeError` en `hmac.compare_digest()`, en lugar del `BlindCubeError` que la API promete para cabeceras corruptas. Ahora se exige texto y se traducen los fallos de decodificación; un MAC no textual se trata como ausente.
- **R-1d9f6b34 — Parámetros criptográficos mal tipados en `.iflapp`:** `_decrypt_payload()` hacía `base64.b64decode(params["salt"])` sin validar. Una cabecera dañada con `salt`/`nonce` numéricos lanzaba `TypeError`, su ausencia `KeyError`, un valor no base64 `binascii.Error` y un `mac` numérico `TypeError` en `compare_digest`; ninguno es un `IflappError`, así que la extracción (verificación en sandbox, actualizador, instalación desde el gestor) terminaba en traceback. Ahora `_decode_parameter()` valida el tipo y traduce los errores a `IflappError`; un MAC no textual produce `IflappSignatureError`. El `.asksome` cifrado hereda el arreglo porque delega en este módulo.

### Verificación — decimoquinto ciclo

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 809 pasan, 1 omitido, 51 subtests.
- `python -m pyflakes $(git ls-files '*.py')` y `python -m py_compile` limpios.
- Los 5 casos nuevos fallan con el código anterior (comprobado con `git stash` de los tres módulos corregidos).
- `--uninstall-asksome` sobre un `install.json` con `"shortcuts": 5`, `"files": "x"` y `"metadata": []` elimina la instalación con `[OK]` y código 0 (antes: `TypeError`).
- `--inspect-json` lee el `.iflapp` real generado por `create` + `--buildthis --compiler zipapp --no-sandbox --harden integrity` (21 archivos, lzma, sin cifrado).

### Aprobaciones — `CONFIRM.MD`

- `CONFIRM.MD` revisado: `Q-001`…`Q-010` siguen sin casillas marcadas y el último commit que toca el archivo no es de `JesusQuijada34`, así que no hay respuestas que aplicar. No se implementó ninguna mejora ni cambio de engine.

## 2026-11-22

### Corregido — robustez del IDE headless (escaneo, compilación y depuración)

Hallazgos del decimocuarto ciclo de mantenimiento (sin reporte externo; reportados por JesusQuijada34 en la auditoría interna). Commit `38f0791`.

- **R-7f3a9c21 — Un `config/settings.json` con `build` no-objeto rompía `--ide-scan`:** `_declared_scripts()` hacía `data.get("build", {}).get("scripts")`. Si el fichero era un objeto pero `build` era una lista, una cadena, `null` o un número, la segunda llamada lanzaba `AttributeError`: `--ide-scan` terminaba en traceback, `--ide-scan-json` contaminaba la salida JSON y la página del IDE no podía construir el proyecto. Ahora `build` debe ser un objeto para leer `scripts`; en caso contrario se usa el descubrimiento de `.py` de la raíz.
- **R-2c8e5d14 — `--ide-compile` lanzaba traceback con una carpeta inexistente:** `IflappIdeHelper.compile()` llamaba a `compile_project()` sin protección. `scan_project()` lanza `FileNotFoundError` si la ruta no es un proyecto y `mkdir()` puede lanzar `OSError` si `--ide-output` apunta a un archivo. Ahora el helper captura `OSError` y responde `[ERROR] No se pudo compilar el proyecto: …` con código 1.
- **R-5a1f8e63 — `--ide-debug` dejaba escapar las excepciones del guion depurado:** `debug_script()` solo capturaba `OSError` y `SyntaxError`, así que un `ZeroDivisionError`, un `RuntimeError` o un `SystemExit` del guion llegaban al CLI o al hilo de la UI en lugar de rellenar `DebugOutcome.error`. Ahora cualquier fallo del guion, incluido `SystemExit`, se devuelve como error del resultado de depuración.

### Verificación — decimocuarto ciclo

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 804 pasan, 1 omitido, 43 subtests.
- `python -m pyflakes $(git ls-files '*.py')` y `python -m py_compile` limpios.
- Las 6 pruebas nuevas fallan con el código anterior (comprobado con `git stash` de `lib/iflapp_ide.py` y `lib/cliHandler.py`).
- `--ide-scan --ide-scan-json` con `{"build": []}` emite JSON parseable; `--ide-compile /tmp/no-existe` responde `[ERROR]` y código 1 sin traceback; `debug_script()` sobre un guion con `1/0` devuelve `DebugOutcome(error=…)`.

### Aprobaciones — `CONFIRM.MD`

- `CONFIRM.MD` revisado: `Q-001`…`Q-010` siguen sin casillas marcadas y el último commit que toca el archivo no es de `JesusQuijada34`, así que no hay respuestas que aplicar. No se implementó ninguna mejora ni cambio de engine.

## 2026-11-22

### Corregido — configuraciones locales corruptas tumbaban el arranque y el editor

Hallazgos del decimotercer ciclo de mantenimiento (sin reporte externo; reportados por JesusQuijada34 en la auditoría interna). Commit `7ce7a84`.

- **R-4e7c2b91 — Una caché de sesión o un fichero de idioma corruptos impedían arrancar:** `session_cache.load_session()` hacía `data.get("token")` sin comprobar que el JSON descifrado fuera un objeto y `dict(profile)` sin comprobar que el perfil fuera un objeto. Un documento `[]` lanzaba `AttributeError` y un perfil como `["login"]`, `ValueError`. La llamada ocurre en `start_session_gate()` al terminar el splash, sin `try`, así que la GUI abortaba al arrancar. Del mismo modo, `i18n._load_lang_file()` devolvía cualquier JSON y `_flatten_translations()` hacía `.items()`: un `lang/es.json` con `[]` reventaba en `i18n.initialize()`, antes de crear la ventana. Ahora `load_session()` descarta documentos que no sean objeto y degrada un `profile` no-objeto a `{}`; `_load_lang_file()` ignora ficheros que no contengan un objeto y `_flatten_translations()` devuelve `{}` ante una entrada no-objeto.
- **R-9a3d6f20 — Una configuración local con forma no-objeto rompía el editor y «Abrir con»:** `pm_dashboard.load_config()` asignaba la lista a `self.config` y después llamaba `.get()` (`AttributeError`), y un `recent_projects` no-lista reventaba al iterarlo; `python_portable_manager._load_config()` hacía `.get().items()` y `data["path"]` sobre formas inesperadas (`AttributeError`/`TypeError`), de modo que el gestor de intérpretes no se podía construir; y `ProjectConfig` (`get_project_editor`, `set_project_editor`, `get_editor_path`, `set_editor_path`) asumía que `projects`/`editors` eran objetos, así que `_on_accept()` de «Abrir con» fallaba al pulsar «Siempre». Ahora cada lector exige un objeto JSON, degrada las secciones no-objeto (`recent_projects`, `installations`, `projects`, `editors`) a su valor por defecto e ignora entradas de instalación incompletas.

### Verificación — decimotercer ciclo

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 799 pasan, 1 omitido, 39 subtests.
- `python -m pyflakes $(git ls-files '*.py')` y `python -m py_compile` limpios.
- 7 de las 11 pruebas nuevas fallan con el código anterior (comprobado con `git stash` de los cinco módulos corregidos).
- Build real `create` + `--buildthis --compiler zipapp --no-sandbox --harden integrity`: `.iflapp` válido (`verify_iflapp() → valid: True`, 21 archivos) y `--inspect-json` lo lee.

### Corregido — robustez de `.mexf` y del shell nativo

Hallazgos del duodécimo ciclo de mantenimiento (sin reporte externo; reportados por JesusQuijada34 en la auditoría interna). Commit `935da3c`.

- **R-9b4e7a52 — Un `.mexf` v1 con secciones mal tipadas rompía `--compile-mexf` y `--debug-mexf`:** `validate_mexf()` solo comprobaba `triggers`, `commands` y `assets`. Un documento con `shortcuts`/`environments` no-objeto o `file_associations`/`context_menus`/`registry`/`runtime` no-lista pasaba la validación y reventaba después en `merge_documents()` (`dict(valor)`/`list(valor)`) o en `MexfDebugger.__init__()` (`.items()` sobre `environments`). Ahora la validación rechaza esas formas con un `MexfError` legible y las rutas de fusión y depuración normalizan cada sección con `isinstance`, de modo que el CLI responde `[ERROR]` con código 1 en vez de un traceback.
- **R-2f7c8d31 — El identificador `.mexf` escapaba del directorio de integración:** `install_plan()`, `uninstall_plan()` y los renderizadores de `.desktop` usaban `metadata.id` como nombre de fichero sin sanear. Un `id` con `../` escribía el XML MIME y los lanzadores fuera de `share/applications` y `--uninstall-mexf-shell` podía borrar archivos ajenos; además, los valores con saltos de línea podían inyectar claves en el `.desktop`. Ahora un nombre saneado (`_file_stem`) se usa en todas las rutas y `_flat_value()` aplana `Name`/`Exec`/`Icon` y `environment.d`. El identificador visible del plan no cambia.
- **R-6a1d3c94 — Un `.mexf` no UTF-8 provocaba traceback:** `parse_mexf()` leía con `utf-8-sig` sin capturar `UnicodeDecodeError`, así que un archivo binario abortaba `--shell-plan`, `--compile-mexf` y `--debug-mexf`. Ahora se traduce a `MexfError` y `detect_mexf_format()` devuelve `"unknown"`.
- **R-8e5b2f17 — `lib.native_shell --info` sin archivo lanzaba traceback:** el entrypoint hacía `args[1]` sin comprobar la longitud y no capturaba los errores de `package_info()`. Ahora responde con uso (código 2) o `[ERROR]` (código 1).

### Aprobaciones — `CONFIRM.MD`

- Se creó `CONFIRM.MD` como canal único de aprobación del propietario, con 10 preguntas pendientes: `Q-001`…`Q-004` (telemetría, acentos, capitalización del publisher y `compile-only`) y `Q-005`…`Q-010` (aislamiento BlindCube/FlatCube, pruebas y `.env`, reorganización y GlassCube, coreografía de splash, rediseño de UI y sidebar). Ninguna está aprobada y no se aplicó ningún cambio de engine.

### Verificación — duodécimo ciclo

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 788 pasan, 1 omitido, 39 subtests.
- `python -m pyflakes $(git ls-files '*.py')` y `python -m py_compile` limpios.
- Los 16 casos nuevos fallan con el código anterior (comprobado con `git stash` de los módulos corregidos).
- `--compile-mexf` y `--debug-mexf` con `shortcuts: 5` o `environments: [A, B]` terminan en `[ERROR]` y código 1; un `.mexf` binario ya no lanza traceback; `install_plan()`/`uninstall_plan()` con `id: "../../evil/demo"` mantienen todas las rutas dentro de `base_dir` y no borran archivos externos; `python -m lib.native_shell --info` sin argumento devuelve uso (2) y con archivo desconocido `[ERROR]` (1).

### Corregido — accesos directos `.asksome` y robustez de `.mexf` legacy

Hallazgos del undécimo ciclo de mantenimiento (sin reporte externo; reportados por JesusQuijada34 en la auditoría interna). Commit `6fa3c51`.

- **R-7e3a9c14 — Los accesos directos `.desktop` no citaban rutas con espacios:** `_write_linux_desktop()` escribía `Exec={sys.executable} {launcher}` sin comillas. Si la carpeta de instalación (`--install-root`) o el home contienen espacios (`/home/ana/My Apps/...`), el lanzador parte la ruta en varios argumentos e intenta ejecutar una ruta truncada, así que la aplicación instalada no abre desde el menú. `create_desktop_file()` de `lib/linux_icon_handler.py` tenía el mismo defecto. Además, `Name` y `Comment` copiaban el nombre sin aplanar, de modo que un `name` con saltos de línea inyectaba claves nuevas en el `.desktop`. Ahora `_desktop_exec_quote()` cita cada argumento del campo `Exec` y escapa `\`, `"`, backtick, `$` y los códigos de campo (`%` → `%%`); `_desktop_text()` aplana nombre y comentario.
- **R-4b8d2f61 — Un `install.json` corrupto rompía `--build-removeme`:** `read_record()` hacía `json.loads()` y `InstallRecord(**data)` sin validar. Un registro truncado lanzaba `JSONDecodeError`; un documento que no era objeto o al que le faltaban campos lanzaba `TypeError`. Como el CLI solo captura `AsksomeInstallError`, ambos casos terminaban en un traceback. Ahora `read_record()` valida la lectura y la forma del documento y traduce los fallos a `AsksomeInstallError` legible, que el CLI muestra como `[ERROR]` con código 1.
- **R-9c5f1e28 — Un `.mexf` legacy con tipos inesperados rompía `--shell-plan`:** los documentos JSON legacy se convertían sin validar sus tipos. `shell_commands` como entero lanzaba `TypeError` al iterarlo; una sección `extensions`/`context_menus` no iterable, `environments` que no fuera objeto o `shortcuts` que no fuera diccionario rompían igualmente el plan con `TypeError`/`AttributeError`/`ValueError`. Ahora `_legacy_to_v1()` normaliza las secciones a lista o diccionario y convierte los metadatos a texto, y `plan_from_document()` usa `_as_list()`/`_as_dict()` para no confiar en el tipo de ninguna sección.

### Verificación — undécimo ciclo

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 547 pasan, 1 omitido, 39 subtests.
- `python -m pyflakes $(git ls-files '*.py')` y `python -m py_compile` limpios.
- Las 6 pruebas nuevas fallan con el código anterior (comprobado con `git stash` de los archivos corregidos).
- Instalación real de un `.asksome` en `/tmp/pm e2e/My Installed Apps` con accesos en `My Shortcuts`: el `.desktop` generado contiene `Exec="…" "…"` citado (antes la ruta con espacios quedaba sin comillas).
- `--build-removeme` sobre un `install.json` corrupto termina con `[ERROR]` y código 1, sin traceback.
- `--shell-plan` sobre un `.mexf` legacy con `extensions`, `shell_commands` y `context_menus` de tipo inesperado funciona sin traceback.

## 2026-11-21

### Corregido — robustez de arranque y contenedores `.asksome`

Hallazgos del octavo ciclo de mantenimiento (sin reporte externo; reportados por JesusQuijada34 en la auditoría interna). Commit `543e173`.

- **R-1f4a7c92 — Un `pm.data` o `settings.json` con forma no-objeto impedía arrancar:** `PMDataStore.load()` solo capturaba errores de sintaxis u E/S. Un `data/pm.data` que seguía siendo JSON válido pero no un objeto (`[]`, `"texto"`, `42`, `null`) reventaba en `_ensure_structure()` con `TypeError`, y como `packagemaker.py` carga `APP_CONFIG` al importarse, la aplicación no arrancaba ni en GUI ni en CLI. Lo mismo ocurría con `user`, `readonly` o `translation_cache` de otro tipo y con un `config/settings.json` que fuera una lista (`AttributeError` en la migración). Ahora el documento no-objeto se descarta, cada sección se reconstruye conservando las claves válidas de las demás y la migración ignora un `settings.json` no-objeto.
- **R-2b6d8e13 — Las cabeceras `.asksome` malformadas rompían `--shell-info` y la verificación:** `read_asksome_header()` no comprobaba que el tamaño declarado cupiera en el archivo ni la forma del JSON. Una cabecera `[]` terminaba en `AttributeError` en `verify_asksome()`, `extract_asksome()`, `package_info()` e `icon_bytes()`; `metadata` como lista o `manifest` no lista daban `TypeError`; un icono base64 inválido abortaba el hover del shell. Ahora una lectura única valida tamaño, JSON y tipos, y el shell ignora iconos no decodificables.
- **R-3c9e1a57 — La extracción `.asksome` aceptaba rutas de unidad y exponía errores crudos:** `_safe_member()` solo rechazaba rutas POSIX absolutas y `..`, así que una entrada `C:/Windows/...` o `C:archivo` pasaba y en Windows resolvía fuera del destino. Además, un payload LZMA/TAR corrupto salía como `LZMAError`/`ReadError`. Ahora se rechazan rutas absolutas, unidades de Windows, `..` y cualquier resolución que escape, se comprueban symlinks preexistentes y los errores se traducen a `AsksomeError`.

### Corregido

Reportes del [issue #4](https://github.com/JesusQuijada34/packagemaker/issues/4), reportados por JesusQuijada34.

- **R-dd68f3f4 — Exportación en Termux/Android:** `compile_output_directory()` en `lib/platform_detect.py` exporta los `.iflapp` al almacenamiento compartido (Download) en Termux/Android y conserva la ruta histórica en escritorio. La CLI usa esa carpeta como salida por defecto y la TUI toma su carpeta base del detector de plataforma. Commit `b305945`.
- **R-e2d317ce — Gestor de apps:** `list_projects()`/`is_project_directory()` en `lib/project_locator.py` exigen `details.xml` y excluyen `dist`, `build`, `releases`, cachés, entornos virtuales y restos de Nuitka. El gestor y MoonFix de la TUI listan solo proyectos fuente. Commit `b305945`.
- **R-f478fbef — Empaquetado con proyecto abierto:** regresión que empaqueta `.iflapp` con archivos del proyecto abiertos y confirma que la fuente se conserva; la limpieza solo elimina artefactos de compilación. Commit `b305945`.
- **R-e1a87de9 — Persistencia de ajustes:** regresión de ida y vuelta sobre `PMDataStore` que verifica que `save_app_config()` persiste rutas, idioma y preferencias y que se releen en una instancia nueva. Commit `b305945`.
- **R-730ee37a, R-062ec1b5, R-739d5fec:** verificados como ya resueltos en `main` (cursor Qt6, validación del editor externo y salida Unicode segura) con sus pruebas existentes.

### Corregido — auditoría interna

Hallazgos de la revisión de mantenimiento de este ciclo (sin reporte externo; reportados por JesusQuijada34 en la auditoría interna).

- **R-8f2c41d9 — Empaquetado con el backend zipapp:** `zipapp` es el backend de reserva siempre disponible, pero `create_package()` solo aceptaba `<guion>`/`<guion>.exe` y rechazaba el `<guion>.pyz` que produce el backend, así que ningún build con `--compiler zipapp` llegaba a generar paquete. Ahora `_copy_package_files()` copia los `.pyz` al paquete y `create_package()` los acepta; la detección de artefactos ausentes se conserva. Commit `5aa823b`.
- **R-c47a9e12 — `--harden` ignorado en CLI headless:** las rutas de `buildthis` y `compile` no invocaban `apply_hardening()`, por lo que los métodos de blindaje se descartaban sin aviso. Ahora se aplican sobre el árbol del paquete antes de comprimir, igual que la GUI. Commit `5aa823b`.

### Corregido — auditoría interna del CLI

Hallazgos del segundo ciclo de mantenimiento (sin reporte externo; reportados por JesusQuijada34 en la auditoría interna). Commit `d2670a1`.

- **R-2e83a7bd — El subcomando `compile` ignoraba la salida de Termux:** usaba una ruta fija `~/Documents/…`, inaccesible en Android/Termux. Ahora toma la salida de `compile_output_directory()`, igual que `--buildthis`; en escritorio la ruta no cambia.
- **R-4b7e91a2 — El banner contaminaba la salida JSON:** las líneas `[PackageMaker] …` se imprimían en stdout y rompían `--inspect-json`, `--shell-info-json` y `--ide-scan-json`. Ahora van a stderr.
- **R-9c1d5f60 — `create` no copiaba el icono fuera de la raíz:** el icono se buscaba con una ruta relativa al CWD; ejecutado desde otro directorio el proyecto quedaba sin icono y el `.iflapp` salía con `Icono: 0 bytes`. Ahora se resuelve contra la raíz del repo, el bundle, el ejecutable y el CWD, y se avisa si no aparece.
- **R-a5f06c38 — `--harden` inválido en silencio:** un método mal escrito se descartaba sin aviso y podía dejar el build sin blindaje aparentando tenerlo. Ahora se informa de los métodos ignorados y de la desactivación total.
- **R-d74e0b19 — `--ide-compile` duplicaba la salida:** el log se imprimía por el callback y otra vez al recorrer `outcome.log`. Ahora se imprime una sola vez.

### Corregido — metadatos no canónicos en el CLI

Hallazgo del tercer ciclo de mantenimiento (sin reporte externo; reportado por JesusQuijada34 en la auditoría interna). Commit `e84e367`.

- **R-b3f71a6c — Un publisher o identificador fuera de la ley de nombres rompía el CLI:** `create`, `--buildthis`, `compile` y `moonfix` llamaban a `format_project_folder()` sin capturar el `ValueError`, así que un publisher como `Jesús` terminaba en un traceback. En `--buildthis` el proyecto se compilaba completo y el fallo aparecía al final, sin generar artefacto. Ahora `_canonical_folder_or_exit()` valida antes de compilar y aborta con `[ERROR] Metadatos de proyecto no válidos: …` y código 1; `create` y `moonfix` usan la misma validación. La ley de nombres no cambia.

### Corregido — selección de proyecto y verificación cifrada

Hallazgos del cuarto ciclo de mantenimiento (sin reporte externo; reportados por JesusQuijada34 en la auditoría interna). Commit `ab79f4a`.

- **R-7c1e4a90 — `compile`/`moonfix` compilaban el proyecto equivocado:** la búsqueda usaba `publisher in nombre and app in nombre`, así que con `demo` y `demo2` en la misma carpeta elegía `demo2`; además, si la carpeta base no existía, `iterdir()` terminaba en un traceback. Ahora ambos usan `locate_project()`, que compara la identidad canónica de la carpeta, cae a `details.xml` solo para carpetas no canónicas y devuelve un error legible si no hay carpeta base.
- **R-91b6d2f4 — La verificación en sandbox no descifraba los paquetes con `--password`:** el script del sandbox llamaba a `extract_iflapp()` sin contraseña, así que todo build cifrado avisaba «verificación incompleta» y quedaba sin verificar. La contraseña viaja por `IFLAPP_VERIFY_PASSWORD` (entorno, no `argv`) y se pasa a `extract_iflapp(..., password=...)`.

### Corregido — pureza de salida del CLI

Hallazgos del quinto ciclo de mantenimiento (sin reporte externo; reportados por JesusQuijada34 en la auditoría interna). Commit `7f708bb`.

- **R-3a7c5e18 — Los avisos de importación contaminaban las acciones JSON:** la falta de `leviathan_ui` imprimía `[WARN] Leviathan UI unavailable…` en stdout (y sin PyQt6 se añadía `font: none`), así que `--inspect-json`, `--shell-plan-json`, `--shell-info-json` y `--ide-scan-json` dejaban de ser parseables. Ahora esos avisos van a stderr. Es una regresión de la misma clase que R-4b7e91a2.
- **R-9f2b64d1 — Los avisos auxiliares rompían el JSON:** `--inspect-extract` y `--shell-preview` añadían su `[OK]`/`[INFO]` a stdout después del documento. Ahora van a stderr en modo JSON y a stdout en modo humano.
- **R-6e04c8ab — El aviso de MoonFix no era codificable en cp1252:** un `details.xml` corrupto hacía `print("⚠ …")`, que lanzaba `UnicodeEncodeError` en consolas Windows y abortaba la reparación. Ahora usa `_safe_print` y escribe en stderr; el fallback a los metadatos del CLI no cambia.

### Corregido — reparación MoonFix

Hallazgo del sexto ciclo de mantenimiento (sin reporte externo; reportado por JesusQuijada34 en la auditoría interna). Commit `c36df67`.

- **R-7d5b91c4 — MoonFix regeneraba la marca temporal y rompía la ley canónica:** `repair_project_from_templates()` escribía `details.xml` con una marca temporal nueva porque ningún llamador pasaba `timestamp`. Tras `moonfix`, una carpeta `influent.demo.v1.0-26.11-10.05-Danenone` contenía `<version>v1.0-26.11-10.06</version>`, así que carpeta y metadatos dejaban de coincidir y cada reparación volvía a mover la marca. Ahora la reparación conserva el timestamp de la carpeta canónica o, si la carpeta es legacy, el de `details.xml`; solo genera uno nuevo cuando el proyecto no tiene ninguno. El arreglo es central y cubre CLI, GUI y `moonFixWizard`.

### Corregido — dropper autoextraíble

Hallazgo del séptimo ciclo de mantenimiento (sin reporte externo; reportado por JesusQuijada34 en la auditoría interna). Commit `325c0e9`.

- **R-3f9a2c71 — El dropper lanzaba `updater.py` en los builds zipapp:** el stub solo probaba `<guion>`, `<guion>.exe` y `<guion>.py`, pero el backend zipapp entrega `<guion>.pyz`. Al no encontrar el punto de entrada, el respaldo ejecutaba el primer `.py` de la raíz del paquete (`updater.py`) y el `.run` quedaba en el actualizador en lugar de arrancar la aplicación. Ahora los candidatos incluyen `.pyz` y el respaldo prefiere artefactos Python compilados antes que los guiones auxiliares.

### Corregido — cabeceras `.iflapp` truncadas

Hallazgo del mismo ciclo de mantenimiento (sin reporte externo; reportado por JesusQuijada34 en la auditoría interna). Commit `850de5c`.

- **R-7b1d4e92 — `--inspect` aceptaba cabeceras truncadas como paquete válido:** `read_iflapp_header()` no comprobaba que la cabecera declarada cupiera en el archivo, así que un `.iflapp` cortado se inspeccionaba con código 0 y `format_version: 0`/identidad vacía; faltando los 4 bytes de longitud lanzaba `struct.error`, y un JSON que no fuera objeto o metadatos de sección no numéricos terminaban en `AttributeError`/`ValueError`. Ahora todos esos casos producen un `IflappError` legible.

### Mantenimiento

- `lib/requirements-dev.txt` resuelve correctamente su include (`-r requirements.txt`) y la documentación usa la ruta real `lib/requirements-dev.txt`.

### Verificación

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 484 pasan, 1 omitido (la dependencia opcional `leviathan_ui` está instalada en este entorno).
- `python -m pyflakes $(git ls-files '*.py')` y `python -m py_compile` limpios.
- `--inspect-json` sobre un `.iflapp` con cabecera cortada, JSON `null` o sección fuera del archivo termina con código 1 y un error legible (antes: código 0 con cabecera vacía o excepción cruda).
- Build real con `--compiler zipapp --no-sandbox --dropper`: genera `.iflapp` y `.run`; el `.run` ejecuta `demo.pyz` e imprime `Hola desde demo!` (antes lanzaba `updater.py` y no terminaba).
- Build real con `--compiler zipapp --harden integrity`: `.iflapp` válido con `.iflapp.integrity` en el manifiesto.
- Build real con `--compiler zipapp --password` y sandbox activo: `.iflapp` cifrado y verificación en sandbox `[OK]` (antes «incompleta»).
- `compile` con `demo` y `demo2` elige `demo`; `compile`/`moonfix` sin carpeta base abortan con error legible y código 1, sin traceback.
- `--inspect-json` emite JSON parseable en stdout (banner en stderr).
- Las cuatro acciones JSON emiten JSON parseable sin `leviathan_ui`, incluso combinadas con `--inspect-extract` o `--shell-preview`.
- `moonfix` con `details.xml` truncado y stdout en `cp1252` avisa en stderr y repara sin traceback.
- `create`, `--buildthis` y `moonfix` con metadatos no canónicos abortan con error legible y código 1, sin traceback.
- `create` + `moonfix` reales conservan el mismo sufijo temporal en la carpeta y en `<version>` de `details.xml` (R-7d5b91c4).

### Corregido — robustez del lector de cabeceras `.iflapp`

Hallazgo del octavo ciclo de mantenimiento (sin reporte externo; reportado por JesusQuijada34 en la auditoría interna). Commit `f60f9ac`.

- **R-8a4f1c6d — Una cabecera `.iflapp` con tipos inesperados rompía `--inspect` con traceback:** `read_iflapp_header()` solo validaba que la cabecera fuera un objeto JSON. Un `manifest` que no fuera lista terminaba en `TypeError`; un `payload` que no fuera objeto, en `AttributeError` al leer compresión, cifrado o número de archivos; un `file_count` no numérico, en `ValueError`; una sección mal tipada rompía `--inspect-extract`; y un offset negativo producía un `OSError [Errno 22]` críptico. Ahora `_validate_header_shape()` valida tipos y metadatos numéricos, `_read_section()` y `_payload_bounds()` validan los límites contra el archivo, y las propiedades de `IflappHeader` y `export_header_assets()` toleran formas inesperadas. Todos los casos devuelven un `IflappError` legible.

### Corregido — dependencias del editor, updater y metadatos del CLI

Hallazgos del noveno ciclo de mantenimiento (sin reporte externo; reportados por JesusQuijada34 en la auditoría interna).

- **R-1c93e4b7 — El editor trataba módulos estándar como dependencias de PyPI:** `lib/dependency_manager.py` usaba una lista fija de módulos estándar que omitía `hmac`, `asyncio`, `ctypes`, `email`, `decimal`, `tomllib`, `sysconfig`, `operator`, `shlex`, `signal` o `zoneinfo`. Un script con `import hmac` hacía que el editor escribiera `hmac` en `requirements.txt` e intentara `pip install hmac`. Ahora la lista se une con `sys.stdlib_module_names` (autoridad desde Python 3.10), conservando la lista histórica como respaldo.
- **R-4d7b2e91 — `updater.py` abortaba sin `leviathan_ui`:** el updater se copia a todos los proyectos empaquetados y se usa en modo headless (`--version`, `--check`, `--install`), pero importaba `leviathan_ui` de forma incondicional. Ahora `WipeWindow` tiene un respaldo no-op (mismo patrón que `packagemaker.py` y `lib/window_chrome.py`) y `get_accent_color()` cae a `#0078D4`; `--version` y la validación de argumentos funcionan sin la dependencia opcional.
- **R-6b1f8d20 — `--force-fonts` se ignoraba y abría la TUI:** el flag solo se leía dentro de la rama de `--download-fonts`, así que usado solo no resolvía ninguna acción y arrancaba la interfaz de texto. Ahora implica `--download-fonts all` con `force=True` y respeta las claves si se combinan ambos flags.
- **R-9e2a5c73 — `--app-version` reportaba una versión fija:** el entrypoint importaba el inexistente `version.VERSION` y caía en `3.2.7`, ignorando `details.xml`; `show_version` además imprimía `vv…`. Ahora ambos caminos leen la versión canónica de `details.xml` (`lib.cliHandler.__version__`), normalizan el prefijo y usan «desconocida» si falta. El formato `Influent Package Maker v<versión>` no cambia.
- **R-2a7f6b41 — La cabecera `.iflapp` no coincidía con su `details.xml`:** `create_package()` reescribe `<platform>` con la plataforma objetivo, pero la cabecera conservaba la del proyecto. Un proyecto `AlphaCube` compilado en Linux mostraba `Plataforma: AlphaCube` en `--inspect` y `Danenone` dentro del contenedor. `package_identity()` alinea la cabecera con el XML empaquetado y conserva los metadatos si el XML falta o está dañado.

Commit `64c083a`.

### Verificación — noveno ciclo

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 509 pasan, 1 omitido, 35 subtests.
- `python -m pyflakes`, `python -m py_compile` y `ruff` (`F821/F822/F823/F811/F841/B006/B008/B017/B904/E722`) limpios.
- Las 18 pruebas nuevas fallan con el código anterior (comprobado con `git stash` de cada archivo corregido).
- Build real `create` + `--buildthis --compiler zipapp --no-sandbox --harden integrity`: `.iflapp` válido (`verify_iflapp() → valid: True`), `--inspect` muestra la misma plataforma que el `details.xml` interno y `--app-version` informa `v3.2.7-26.05-20.13`.
- `updater.py --version` y `updater.py --accept-license` funcionan con `leviathan_ui` inaccesible (antes: `ModuleNotFoundError`).

### Corregido — blindaje por ofuscación y contenedores de motor

Hallazgos del décimo ciclo de mantenimiento (sin reporte externo; reportados por JesusQuijada34 en la auditoría interna).

- **R-6f2b9d31 — `--harden obfuscate` podía dejar el paquete inservible:** `obfuscate_strings()` localizaba los literales con una expresión regular. Con concatenación implícita (`("parte uno " "parte dos")`) la sustitución producía dos llamadas seguidas, un `SyntaxError`; el blindaje informaba `OK` y el build terminaba, pero el `updater.py` empaquetado ya no se ejecutaba. El patrón además reescribía texto entre comillas dentro de docstrings y f-strings. Ahora el fuente se analiza con `ast` y solo se sustituyen los `ast.Constant` de texto completos; se omiten docstrings, partes literales de f-strings, patrones de `match` y valores de `Literal`/`Annotated`. Un fuente no analizable devuelve `applied=False` sin tocarlo.
- **R-8c4e1a72 — Los contenedores `.blindkpkg`/`.flatkpkg` lanzaban excepciones crudas:** `BuildEngine.read_header()` y `blindcubeEngine.read_header()` no comprobaban que la cabecera declarada cupiera en el archivo (`struct.error`), ni que el JSON fuera un objeto (`TypeError`); un payload LZMA corrupto o parámetros de cifrado incompletos salían como `LZMAError`/`KeyError`, y `flatcubeEngine.unpack()` devolvía `BadZipFile`, `JSONDecodeError` o un manifiesto que no era diccionario. Ahora los tres lectores validan longitudes y tipos y traducen esos fallos a `EngineError`/`BlindCubeError`/`FlatCubeError`. El formato válido no cambia.

### Verificación — décimo ciclo

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`: 521 pasan, 1 omitido, 35 subtests.
- `python -m pyflakes $(git ls-files '*.py')` y `python -m py_compile` limpios.
- Las 12 pruebas nuevas fallan con el código anterior (ofuscación por `SyntaxError`; contenedores por `struct.error`/`BadZipFile`).
- Build real `create` + `--buildthis --compiler zipapp --no-sandbox --harden obfuscate`: `.iflapp` válido (`verify_iflapp() → valid: True`), el `updater.py` empaquetado compila con `py_compile`, el `.pyz` del proyecto imprime `Hola desde demoobf!` y la fuente del proyecto queda intacta.

### Pendiente de aprobación

- **R-d23039c0 — Telemetría de errores:** no implementada (envía datos a un servidor externo).
- **R-5d8e2a41 — Acentos en publisher/appname:** no implementada; cambia la ley de nombres.
- **R-4c8e1f27 — Capitalización del publisher:** `create` y la GUI pasan el publisher a minúsculas, así que la carpeta y `details.xml` no conservan la capitalización que exige la ley de nombres. No implementado: cambia los nombres visibles y las rutas de build.
- **R-3e7d1c58 — `compile-only` no retira el fuente del paquete:** el método solo añade el `.pyc` optimizado y el `.py` legible sigue en el artefacto. No implementado: borrar el fuente es destructivo y puede romper el punto de entrada de un build zipapp.
- **Cambios de engine de `bugs.txt`:** registrados en `bugs.md`, sin implementar.

## 2026-11-15

### Corregido

- Importación de `Qt` en `lib/fluent_theme.py` para evitar el `NameError` al consultar `Qt.ColorScheme`.
- Legibilidad del tema claro: los tokens de texto principal y texto atenuado usan negro para conservar contraste.
- Fondo del splash integrado: usa el color de acento configurado en la aplicación en lugar de un color fijo.
- Pila tipográfica: Roboto pasa a ser la primera opción de la interfaz.
- Claves de traducción faltantes en los idiomas disponibles, con fallback controlado a inglés/español.

### Verificación

- La auditoría de tema, diálogos, checkboxes, barra de estado y regresiones visuales pasa con `QT_QPA_PLATFORM=offscreen`.
- La extracción completa de textos hardcodeados en español sigue pendiente y permanece señalada en `bugs.txt`.

### Arquitectura `.mexf` / `.asksome`

- Se añadió un parser YAML v1 declarativo con validación de metadatos, IDs, assets y argumentos argv.
- El formato JSON de `example.mexf` se detecta como legacy y puede migrarse explícitamente a YAML.
- Se añadió un contenedor `.asksome` determinista con manifiesto, digest, firma local y extracción contra traversal/enlaces.
- Se declaró PyYAML como dependencia del parser.
