# Confirmaciones pendientes — PackageMaker

Última revisión: 2026-12-31 (ciclo 413).
Último commit procesado: `465caff` (no hay respuestas nuevas: Q-046, Q-047 y
Q-048 siguen pendientes; el ciclo 411 sólo corrigió un bug reproducible del
instalador de `.asksome` que no cambia el formato, la API pública ni el método
de compilación —R-6a1c9d38, el `.desktop` no declaraba el icono del
artefacto—, y el ciclo 410 sólo corrigió un bug reproducible del
camino de actualización por diferencias que no cambia el formato, la API
pública ni el método de compilación —R-4d8b2e73, `apply_tree()` lanzaba
`PermissionError` con un origen bajo una carpeta ilegible—, y el ciclo 409 sólo
corrigió un bug reproducible de los
lectores de texto que no cambia el formato, la API pública ni el método de
compilación —R-7a3e5c92, un FIFO congelaba los comandos que leen el `.mexf`—,
y el ciclo 408 sólo corrigió un bug reproducible de la
lectura de `requirements.txt` que no cambia el formato, la API pública ni el
método de compilación —R-5e8b3d41, `requirement_name()` no nombraba un wheel o
sdist local sin prefijo de ruta—, y el ciclo 407 sólo corrigió un bug
reproducible de la
integración de shell que no cambia el formato, la API pública ni el método de
compilación —R-8e5a3d17, el icono del `.mexf` canónico no se resolvía contra la
raíz del proyecto y los lanzadores quedaban con el icono genérico—, y el ciclo
406 sólo corrigió un bug reproducible de los
lectores de paquetes que no cambia el formato, la API pública ni el método de
compilación —R-2f6e4b91, un FIFO o socket en la ruta congelaba
`--inspect`/`--verify`—, y el ciclo 405 sólo corrigió un bug reproducible del
editor `.mexf` que no cambia el formato, la API pública ni el método de
compilación —R-6d4a8f31, el editor exigía PyYAML para verificar y compilar el
documento JSON canónico—, y el ciclo 404 sólo corrigió un bug reproducible del
arranque del updater que no cambia el formato, la API pública ni el método de
compilación —R-6f3d1a84, sin pantalla el updater abortaba con Qt en vez de pedir
`--silent`—, y el ciclo 403 sólo corrigió un bug reproducible del
lector de `.mexf` que no cambia el formato, la API pública ni el método de
compilación —R-5c9a1f74, un `main.mexf` canónico (JSON) reventaba con
`AttributeError` si faltaba PyYAML—, y el ciclo 402 sólo corrigió un bug reproducible del
updater que viaja en cada proyecto que no cambia el formato, la API pública ni
el método de compilación —R-3e7c9a21, `--target` no válido imprimía el
traceback—, y el ciclo 401 sólo corrigió un bug reproducible del
camino de actualización por diferencias que no cambia el formato, la API
pública ni el método de compilación —R-7b4e1c93, `apply_tree()` dejaba
escapar `OSError` al crear el respaldo—, y el ciclo 400 sólo corrigió dos bugs reproducibles del
camino de actualización por diferencias que no cambian el formato, la API
pública ni el método de compilación —R-4b7f2c68, `--apply-update` vaciaba la
app instalada, y R-8c1d3e75, el respaldo no se revertía en UTF-16—, y el ciclo 399 sólo corrigió dos bugs reproducibles de
la lectura de cabecera del `.asksome` que no cambian el formato, la API pública
ni el método de compilación —R-6b9e2d47, la cabecera cargaba el paquete entero,
y R-3d8c5a11, la identidad perdía el autor—, y el ciclo 398 sólo corrigió un bug reproducible de la
integración de shell que no cambia el formato, el motor ni el método de
compilación —R-4f7b2e93, los lanzadores del `.mexf` ejecutaban `packagemaker`,
que no existe—, y el ciclo 397 sólo corrigió un bug reproducible de la
integración de shell que no cambia el formato, el motor ni el método de
compilación —R-2a7c9d54, el `.desktop` entregaba el paquete suelto y `argparse`
lo tomaba por un subcomando, así que el doble clic no abría nada—, y el
ciclo 396 sólo corrigió un bug reproducible de la
integración de shell que no cambia el formato, el motor ni el método de
compilación —R-4a9c7e35, el `.desktop` y el lanzador de miniaturas no
arrancaban la aplicación compilada y `--thumbnail` no estaba atendido—, y el
ciclo 395 sólo corrigió dos hallazgos de auditoría
interna que no cambian el formato, el motor ni el método de compilación
—R-5f8a2c36, la integración de shell no publicaba el icono del `.mexf`, y
R-5c7e9a14, un fallo de lectura del catálogo de idioma dejaba la interfaz con
la clave cruda—, el ciclo 394 un bug reproducible del
contexto de AIDE que no cambia el formato, el motor ni el método de
compilación —R-9f2b6a31, un FIFO con sufijo de texto congelaba el envío— y
el ciclo 393 un bug reproducible del instalador `.asksome` que no cambia el
formato, el motor ni el método de compilación —R-7d4b3e91, extraer antes de
sustituir la instalación anterior—, y
el ciclo 392 dos hallazgos de auditoría
interna que no cambian el formato ni el método de compilación —R-2b7f4c19,
verificación de la cola del `.iflapp`, y R-5d3a8e62, diagnóstico de `metadata`
del `.mexf`—, y el ciclo 391 el bug reproducible R-8d4a1c62, issue #133).
El ciclo 412 sólo corrigió dos bugs reproducibles del compilador `.mexf`
que no cambian el formato, la API pública ni el método de compilación
—R-4a6c2e71, el artefacto por defecto se escribía fuera del proyecto, y
R-9b3f5c82, un asset con caracteres de control reventaba `--shell-plan`—,
así que tampoco hay nada nuevo que aprobar.

El ciclo 413 sólo corrigió un bug reproducible del paso `.mexf` del build que
no cambia el formato, la API pública ni el método de compilación
—R-7d5a2c18, las ramas headless del CLI no generaban el `.asksome`—, así que
tampoco hay nada nuevo que aprobar.
Los ciclos 378 (R-2f8d5a34,
issue #201), 379 (R-3a4d9f61, issue #202), 380 (R-7f4d2a68, issue #203), 381
(R-4d2b9e71, issue #204), 382 (R-9b7e2c14, issue #205), 383 (R-2f8d4a63,
issue #206), 384 (R-4c8b9e72, issue #207), 385 (R-5b8e3a72, issue #208), 386
(R-2c6f1a84, issue #209), 387 (R-4e7c1a95, issue #210), 388 (R-7a3f9c26,
issue #211) y 389 (R-6e4a1c87, issue #212) sólo corrigieron bugs reproducibles
que no pasan por aquí. Los
ciclos 347 (R-5b9c3e74,
issue #168), 348 (R-7f2a9c41, issue #169), 349 (R-6b8f1c93, issue #133), 350
(R-3a9f6d21, issue #170; R-4b7e2a93, issue #171), 351 (R-9a4c7b28, issue
#172), 352 (R-2a7f5c93, issue #173), 353 (R-7c1e5b42, issue #174), 354
(R-4f8c2e91, issue #175), 355 (R-5c7e2b94, auditoría interna), 356
(R-4e7b9a13, issue #177), 357 (R-3f9c7a52, issue #178), 358 (R-8c1d4f72,
issue #179), 359 (R-5d9b3e71, issue #180; R-1f7c4a28, issue #181), 360
(R-4d7b1a96, issue #182), 361 (R-6e4c1a92, issue #183), 362 (R-2e9a7c41,
issue #184), 363 (R-3b8e5d14, issue #185), 364 (R-7a2c9f53, issue #186) y 365
(R-8f4d2a71, issue #187) y 366 (R-4b8e1d37, issue #188) sólo corrigieron bugs
reproducibles que no pasan por aquí; también los ciclos 367 (R-5f2a7b91,
issue #189), 368 (R-9a7d3e61, issue #190) y 369 (R-8c3a7f12, issue #191), 370
(R-4a8d2e93, issue #192), 371 (R-2b7e4c18, issue #193), 372
(R-3c7f9a24, issue #194; R-7d4c1a85, issue #195), 373 (R-5a8d3e72,
issue #196), 374 (R-4d9f7a23, issue #197), 375 (R-5e9d1c42, issue #198), 376
(R-7b3e9d14, issue #199) y 377 (R-3e9a7c15, auditoría interna del editor,
issue #200).

Este archivo sólo acumula **cambios de comportamiento del engine** y acciones
irreversibles fuera de `main` que necesitan la respuesta del propietario. Los
bugs reproducibles y las mejoras normales se corrigen, prueban y publican sin
pasar por aquí.

La cola de trabajo vive en GitHub Issues (migración de la issue #109). Los
cambios de engine aprobados o pendientes siguen su curso en los issues
#93–#108, con las etiquetas `engine-change`, `approved` y `needs-approval`.

## Pendientes

### Q-046 — Actualizaciones automáticas con reinicio solicitado
- **Tipo:** cambio de engine
- **Fecha:** 2026-12-06
- **Qué se propone:** el issue #136 pide, además del arreglo visual ya
  publicado, que la aplicación se actualice sola y que pida reiniciar y se
  reinicie. Hoy `patch_watch` sólo detecta el parche y «Actualizar ahora» exige
  pulsar el botón y confirmar; `self_update.apply()` + `spawn_restart()` ya
  existen (R-5b7c2e19).
- **Archivos/componentes afectados:** `lib/patch_watch.py`,
  `lib/self_update.py`, `lib/update_supervisor.py`, `packagemaker.py`.
- **Riesgo y efectos secundarios:** aplicar commits de `main` sin confirmación
  ejecuta código remoto de forma automática; un reinicio inesperado puede
  interrumpir una compilación o perder trabajo sin guardar. Requiere decidir
  si la descarga y el reinicio son silenciosos o con aviso, y cómo se comporta
  en modo de red «uso medido».
- **Mitigación parcial publicada:** R-9f2b7c41 (ciclo 239) evita que el
  reinicio posterior a un parche interrumpa una compilación y pide reiniciar al
  terminar. No decide esta pregunta: la aplicación automática de commits sigue
  exigiendo aprobación.
- **Respuesta:** `[ ] SÍ`  `[ ] NO`  `[ ] AUTO (owner-proxy)`
- **Justificación de la autoaprobación:** no aplica: toca ejecución de código
  remoto y reinicio del proceso, así que no cumple las restricciones duras de
  la sección 21 y queda para el propietario.

### Q-047 — Reescritura de los motores FlatCube/BlindCube y nuevos formatos
- **Tipo:** cambio de engine
- **Fecha:** 2026-12-06
- **Qué se propone:** el issue #133 pide reemplazar el método de compilación
  por el del source de la release 3.2.7, eliminar el borrado de carpetas y
  respetar `.gitignore`, no dejar `dist/` ni `.pyc` dentro del paquete, y
  cambiar los formatos a `.flatkpkg` (ZIP) y `.blindkpkg` (LZMA + blindaje +
  magic bytes + dropper + manifiesto), eliminando los checkboxes selectivos.
- **Archivos/componentes afectados:** `lib/blindcubeEngine/*`,
  `lib/iflapp_format.py`, `lib/iflapp_reader.py`, `lib/dropper.py`,
  `lib/hardening.py`, `lib/compilers.py`, `packagemaker.py` y las pruebas de
  formato.
- **Riesgo y efectos secundarios:** rompe compatibilidad con `.iflapp`, con la
  API de `pack_iflapp()`/`verify_iflapp()` y con los proyectos existentes;
  requiere migración, lectura de ambos formatos y una suite nueva. El borrado
  de carpetas y el respeto de `.gitignore` son bugs destructivos que deben
  corregirse con pruebas antes de tocar el formato.
- **Respuesta:** `[ ] SÍ`  `[ ] NO`  `[ ] AUTO (owner-proxy)`
- **Justificación de la autoaprobación:** no aplica: cambia el formato de
  paquete, la API pública y el método de compilación; no puede autoaprobarse
  sin migración y pruebas de compatibilidad.

### Q-048 — La inyección del `.env` no llega a la aplicación compilada
- **Tipo:** cambio de engine
- **Fecha:** 2026-12-25
- **Qué se propone:** el diálogo del `.env` deja elegir «entorno global» o
  variables por programa, y `BuildThread._persist_env_payload()` las guarda en
  `config/settings.json` con el mensaje «Variables de entorno inyectadas», pero
  nada las aplica al arrancar: `src/templates/project/autorun.template`,
  `autorun.bat.template` y el stub del dropper lanzan la aplicación sin leer
  `environment`. El usuario cree que sus variables viajan con el paquete y la
  app arranca sin ellas. Se propone que el lanzador lea `config/settings.json`
  y exporte las variables antes de ejecutar la aplicación.
- **Archivos/componentes afectados:** `src/templates/project/autorun.template`,
  `src/templates/project/autorun.bat.template`,
  `lib/blindcubeEngine/dropper.py`, `lib/makeselfEngine/templates.py`,
  `lib/blindcubeEngine/BuildThread.py`.
- **Riesgo y efectos secundarios:** cambia el contenido de los lanzadores de
  todo paquete generado (formato del paquete). En modo «global» las variables
  del `.env` pasan al entorno del proceso hijo, incluidas credenciales que
  antes no salían del JSON; los valores con comillas, `%`, `!` o saltos de
  línea se comportan distinto en `sh` y en `cmd.exe`, y el `.bat` no se puede
  verificar en este entorno (Linux). Requiere pruebas por plataforma y una
  decisión sobre si el modo global debe avisar al usuario.
- **Respuesta:** `[ ] SÍ`  `[ ] NO`  `[ ] AUTO (owner-proxy)`
- **Justificación de la autoaprobación:** no aplica: cambia el contenido de
  todos los lanzadores generados y no puede probarse en Windows desde aquí, así
  que no cumple las restricciones duras de la sección 21.

## Historial

- **Ciclo 413 (2026-12-31).** Sin respuestas nuevas ni preguntas nuevas.
  R-7d5a2c18 (issue #234) corrigió el paso `.mexf` del build: las dos ramas
  headless de `lib/cliHandler.py` (`compile_project` y `buildthis`) reproducen
  los pasos a mano y se saltaban la compilación del `.asksome`, así que un build
  de CI nunca generaba el artefacto que instala `--install-asksome`. Ahora
  `FlangCompiler.compile_mexf_artifacts()` es la entrada pública del paso y la
  llaman las tres vías. Es un bug reproducible del build: no cambia el motor, el
  formato de paquete, la API pública, la ley de nombres ni el método de
  compilación, así que no pasa por aquí. Q-046, Q-047 y Q-048 siguen pendientes.

- **Ciclo 411 (2026-12-30).** Sin respuestas nuevas ni preguntas nuevas.
  R-6a1c9d38 (issue #232) corrigió el instalador de `.asksome`: no leía el
  icono que el artefacto lleva en claro en su cabecera, así que el `.desktop`
  se escribía sin `Icon=`, no se publicaba nada en `icons/hicolor` y el menú de
  aplicaciones mostraba el icono genérico. Ahora `publish_icon()` lo publica
  como PNG de 64 px y la desinstalación lo retira. Es un bug reproducible del
  instalador: no cambia el motor, el formato de paquete, la API pública, la ley
  de nombres ni el método de compilación, así que no pasa por aquí. Q-046,
  Q-047 y Q-048 siguen pendientes.

- **Ciclo 409 (2026-12-30).** Sin respuestas nuevas ni preguntas nuevas.
  R-7a3e5c92 (issue #230) corrigió los lectores de texto: `read_text_tolerant()`
  abría la ruta sin mirar su tipo, así que un FIFO sin escritor dejaba
  `--shell-plan`, `--debug-mexf` y `--install-mexf-shell` esperando para
  siempre. Ahora `require_regular_file()` lo rechaza con «No es un archivo
  regular» antes de abrir. Es un bug reproducible de un lector: no cambia el
  motor, el formato de paquete, la API pública, la ley de nombres ni el método
  de compilación, así que no pasa por aquí. Q-046, Q-047 y Q-048 siguen
  pendientes.

- **Ciclo 399 (2026-12-29).** Sin respuestas nuevas ni preguntas nuevas.
  R-6b9e2d47 y R-3d8c5a11 (issue #220) corrigieron la lectura de cabecera del
  `.asksome`: `read_asksome_header()` cargaba el archivo completo (67,1 MB de
  pico con un paquete de 64 MB) y `package_info()` no copiaba el autor. Es un
  bug reproducible de un lector: no cambia el motor, el formato de paquete, la
  API pública, la ley de nombres ni el método de compilación, así que no pasa
  por aquí. Q-046, Q-047 y Q-048 siguen pendientes.

- **Ciclo 388 (2026-12-27).** Sin respuestas nuevas ni preguntas nuevas.
  R-7a3f9c26 (issue #211) corrigió la cola de reportes: `_read()` daba por
  válida cualquier lista, así que un elemento que no era un objeto hacía que
  `drain()`, `enqueue()` y `has_pending()` lanzaran `AttributeError` y que el
  envío con los pendientes adjuntos fallara. Es un bug reproducible de un
  almacén del usuario: no cambia el motor, el formato de paquete, la API
  pública, la ley de nombres ni el método de compilación, así que no pasa por
  aquí. Q-046, Q-047 y Q-048 siguen pendientes.

- **Ciclo 386 (2026-12-27).** Sin respuestas nuevas ni preguntas nuevas.
  R-2c6f1a84 (issue #209) corrigió el arranque de los backends: cuando `pip`
  no puede escribir en el `site-packages` del intérprete e instala en la carpeta
  del usuario, esa carpeta no existía al arrancar y el intérprete no la ponía en
  `sys.path`, así que el primer build abortaba con «instalado pero no
  importable» y el segundo funcionaba. Ahora `lib/import_paths.py` la añade
  antes de revalidar la disponibilidad. Es un bug reproducible del arranque del
  backend: no cambia el motor FlatCube/BlindCube, el formato
  `.iflapp`/`.mexf`/`.asksome`, la API pública, la ley de nombres ni el método de
  compilación, así que no pasa por aquí. Q-046, Q-047 y Q-048 siguen pendientes.

- **Ciclo 384 (2026-12-27).** Sin respuestas nuevas ni preguntas nuevas.
  R-4c8b9e72 (issue #207) corrigió el actualizador que viaja dentro de cada
  paquete: aceptaba cualquier archivo legible y lo aplicaba por diferencias
  —que elimina los archivos del destino ausentes en el paquete—, así que un ZIP
  cualquiera renombrado vaciaba la aplicación instalada y aun así informaba de
  `OK:`. Ahora exige un marcador propio de una app antes de tocar el destino,
  igual que la instalación de PackageMaker desde R-6f8a3d15. Es un bug
  reproducible de la plantilla de proyectos: no cambia el motor
  FlatCube/BlindCube, el formato `.iflapp`/`.mexf`/`.asksome`, la API pública, la
  ley de nombres ni el método de compilación, así que no pasa por aquí. Q-046,
  Q-047 y Q-048 siguen pendientes.

- **Ciclo 383 (2026-12-27).** Sin respuestas nuevas ni preguntas nuevas.
  R-2f8d4a63 (issue #206) corrigió el guardado del editor de código: leía los
  `.py` con el decodificador tolerante —ignorando la cookie PEP 263— y escribía
  siempre en UTF-8, así que un guion en ANSI abría el `€` como `U+0080` y, tras
  guardarlo sin cambios, Python lo releía como cp1252 («Â€»). Ahora lee con
  `read_python_source()` y escribe con la codificación declarada, reescribiendo
  la cookie cuando el texto no cabe en ella. Es un bug reproducible de lectura y
  escritura de archivos del usuario: no cambia el motor FlatCube/BlindCube, el
  formato, la API pública, la ley de nombres ni el método de compilación, así
  que no pasa por aquí. Q-046, Q-047 y Q-048 siguen pendientes.

- **Ciclo 381 (2026-12-27).** Sin respuestas nuevas ni preguntas nuevas.
  R-4d2b9e71 (issue #204) corrigió la lectura del adjunto de la página Reportes
  (`ReportPage._on_attach_clicked`) y del contexto de AIDE
  (`collect_project_context`): usaban `Path.read_text(encoding="utf-8",
  errors="replace")`, así que un archivo guardado como «Unicode» (UTF-16),
  «UTF-8 con BOM» o en cp1252 llegaba al issue de GitHub y al modelo con NUL y
  signos de reemplazo. Ahora usan `read_text_tolerant()`. Es un bug reproducible
  de lectura de archivos: no cambia el motor FlatCube/BlindCube, el formato, la
  API pública, la ley de nombres ni el método de compilación, así que no pasa
  por aquí. Q-046, Q-047 y Q-048 siguen pendientes.

- **Ciclo 378 (2026-12-26).** Sin respuestas nuevas ni preguntas nuevas.
  R-2f8d5a34 (issue #201) corrigió `pmCodeEditor.find_flarm_project()`: los dos
  lectores de `package_config.json` usaban `open(..., encoding="utf-8")` +
  `json.load`, así que un archivo guardado como «Unicode» (UTF-16) o como «UTF-8
  con BOM» se descartaba en silencio y el editor no encontraba el proyecto por su
  título/empresa/id. Ahora usan `read_json_tolerant()`. Es un bug reproducible de
  lectura de archivos: no cambia el motor FlatCube/BlindCube, el formato, la API
  pública, la ley de nombres ni el método de compilación, así que no pasa por
  aquí. Q-046, Q-047 y Q-048 siguen pendientes.

- **Ciclo 375 (2026-12-26).** Sin respuestas nuevas ni preguntas nuevas.
  R-5e9d1c42 (issue #198) corrigió la lectura del `details.xml` de la propia
  instalación: `lib/cliHandler.py` lo leía en el nivel de módulo para
  `__version__` con `open(..., encoding="utf-8")` + `ET.parse`,
  `lib/app_version.py` con `ET.parse` y `lib/pm_data.py::_detect_app_version`
  igual, así que guardado como «Unicode» (UTF-16) el `UnicodeDecodeError` al
  importar `lib.cliHandler` impedía arrancar la aplicación y la versión salía
  como `Not available` / `0.0.0`. Ahora los tres usan `read_xml_tolerant()`. Es
  un bug reproducible de lectura de archivos: no cambia el motor
  FlatCube/BlindCube, el formato, la API pública, la ley de nombres ni el método
  de compilación, así que no pasa por aquí. Q-046, Q-047 y Q-048 siguen
  pendientes.

- **Ciclo 374 (2026-12-26).** Sin respuestas nuevas ni preguntas nuevas.
  R-4d9f7a23 (issue #197) corrigió la lectura del documento `.mexf`:
  `parse_mexf()`, `detect_mexf_format()`, la vista previa del instalador y el
  cargador del editor lo abrían con `read_text(encoding="utf-8-sig")`, que
  acepta el BOM de UTF-8 pero no «Unicode» (UTF-16), así que un `.mexf` válido
  guardado así no se instalaba, no compilaba, no se previsualizaba y el editor
  ni abría el archivo. Ahora usan `read_text_tolerant()`. Es un bug
  reproducible de lectura de archivos: no cambia el motor FlatCube/BlindCube, el
  formato `.mexf`/`.asksome`, la API pública, la ley de nombres ni el método de
  compilación, así que no pasa por aquí. Q-046, Q-047 y Q-048 siguen
  pendientes.

- **Ciclo 370 (2026-12-25).** Sin respuestas nuevas ni preguntas nuevas.
  R-4a8d2e93 (issue #192) corrigió la lectura de `config/settings.json`: los
  cuatro consumidores lo abrían con `read_text(encoding="utf-8-sig")`, que
  acepta el BOM pero no «Unicode» (UTF-16), así que el build se detenía con un
  error de códec, el IDE compilaba todos los `.py` de la raíz, MoonFix lo
  reconstruía y guardar la inyección del `.env` lo sustituía por
  `{"environment": …}`, perdiendo el resto de claves. Ahora usan
  `read_json_tolerant()` y el archivo ilegible no se sobrescribe. Es un bug
  reproducible de lectura de archivos: no cambia el motor FlatCube/BlindCube, el
  formato `.iflapp`/`.mexf`/`.asksome`, la API pública, la ley de nombres ni el
  método de compilación, así que no pasa por aquí. Q-046, Q-047 y Q-048 siguen
  pendientes.

- **Ciclo 367 (2026-12-25).** Sin respuestas nuevas ni preguntas nuevas.
  R-5f2a7b91 (issue #189) corrigió la lectura de los ajustes locales del IDE
  (`data/pmCodeEditor/editor_config.json`) y del registro de Pythons portables
  (`data/pmCodeEditor/config.json`): se leían siempre como UTF-8, así que un
  archivo guardado con BOM o en UTF-16 hacía que el dashboard abortara con
  `UnicodeDecodeError` —que no es `OSError`—, que guardar los ajustes del
  editor fallara y que el gestor de Python portable perdiera sus
  instalaciones. Ahora los cuatro lectores usan `read_json_tolerant()`. Es un
  bug reproducible de lectura de archivos: no cambia el motor
  FlatCube/BlindCube, el formato `.iflapp`/`.mexf`/`.asksome`, la API pública,
  la ley de nombres ni el método de compilación, así que no pasa por aquí.
  Q-046, Q-047 y Q-048 siguen pendientes.

- **Ciclo 365 (2026-12-25).** Sin respuestas nuevas ni preguntas nuevas.
  R-8f4d2a71 (issue #187) corrigió el diálogo de instalación de extensiones
  `.mexf`: leía el documento con `json.load`, así que el formato canónico
  (YAML v1) abortaba con `JSONDecodeError` y un documento JSON anunciaba
  «instaladas» sin escribir nada. Ahora instala la integración de shell real
  con el mismo instalador que `--install-mexf-shell`. Es un bug reproducible
  de una acción de la interfaz: no cambia el motor FlatCube/BlindCube, el
  formato `.mexf`/`.iflapp`, la API pública, la ley de nombres ni el método de
  compilación, así que no pasa por aquí. Q-046, Q-047 y Q-048 siguen
  pendientes.

- **Ciclo 363 (2026-12-25).** Sin respuestas nuevas ni preguntas nuevas.
  R-3b8e5d14 (issue #185) corrigió la lectura de la cola de reportes
  (`data/report_queue.json`), del almacén de huellas ya reportadas
  (`report_sent.json`) y del historial de AIDE (`data/aide_history.json`): se
  leían siempre como UTF-8, así que un archivo guardado con BOM o en UTF-16 se
  descartaba en silencio y el siguiente guardado lo sobrescribía, con lo que se
  perdían los reportes pendientes y las conversaciones de los demás usuarios.
  Es un bug reproducible de lectura de archivos: no cambia el motor
  FlatCube/BlindCube, el formato `.iflapp`, la API pública, la ley de nombres ni
  el método de compilación, así que no pasa por aquí. Q-046, Q-047 y Q-048
  siguen pendientes.
- **Ciclo 362 (2026-12-25).** Sin respuestas nuevas ni preguntas nuevas.
  R-2e9a7c41 (issue #184) corrigió la vista previa del instalador de extensiones:
  `_mexf_preview_metadata()` leía el `.mexf` como JSON plano, así que un
  documento YAML v1 (el formato que escribe la aplicación) no mostraba nombre,
  versión ni descripción. Es un bug reproducible de lectura de archivos: no
  cambia el motor, el formato `.mexf`/`.iflapp`, la API pública, la ley de
  nombres ni el método de compilación, así que no pasa por aquí. Q-046, Q-047 y
  Q-048 siguen pendientes.
- **Ciclo 361 (2026-12-25).** Sin respuestas nuevas ni preguntas nuevas.
  R-6e4c1a92 (issue #183) corrigió la lectura de `data/pm.data` y del
  `config/settings.json` legado: un archivo guardado con BOM o en UTF-16 se
  descartaba en silencio y el siguiente guardado lo sobrescribía con los valores
  por defecto. Es un bug reproducible de lectura de archivos: no cambia el
  motor, el formato `.iflapp`, la API pública, la ley de nombres ni el método de
  compilación, así que no pasa por aquí. Q-046, Q-047 y Q-048 siguen pendientes.
- **Ciclo 360 (2026-12-25).** Sin respuestas nuevas. Se abre **Q-048**: la
  inyección del `.env` se guarda en `config/settings.json` pero ningún lanzador
  la aplica, así que el paquete arranca sin las variables. Queda pendiente
  porque cambia el contenido de los lanzadores de todos los paquetes y el
  `.bat` no se puede verificar aquí. R-4d7b1a96 (issue #182) sólo corrigió la
  lectura del `.env` (BOM/UTF-16), que es un bug reproducible y no cambia el
  motor, el formato `.iflapp`, la API pública, la ley de nombres ni el método de
  compilación. Q-046 y Q-047 siguen pendientes.
- **Ciclo 359 (2026-12-24).** Sin preguntas nuevas ni autoaprobaciones.
  R-5d9b3e71 (issue #180) hace que el generador de miniaturas traduzca las URIs
  `file://` que entrega el escritorio antes de leer el paquete, y R-1f7c4a28
  (issue #181) hace que la línea `Exec=` de los `.desktop` quite el `.exe` del
  ejecutable entrecomillado, emita `%f` como argumento propio y entrecomille y
  escape los argumentos con caracteres reservados. Son dos bugs reproducibles de
  la integración con el shell: no cambian el motor FlatCube/BlindCube, el
  formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres
  ni el método de compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 358 (2026-12-24).** Sin preguntas nuevas ni autoaprobaciones.
  R-8c1d4f72 hace que `merge_documents()` respete la prioridad de `main.mexf`
  en las secciones de mapa (`shortcuts` y `environments`): antes un submódulo
  `.mexf` pisaba sus claves y el `.asksome` se generaba con el valor del
  submódulo (issue #179, auditoría interna del compilador `.mexf`). No cambia
  el motor FlatCube/BlindCube, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación: es la fusión de documentos del compilador `.mexf`. Q-046 y
  Q-047 siguen pendientes.

- **Ciclo 347 (2026-12-23).** Sin preguntas nuevas ni autoaprobaciones.
  R-5b9c3e74 acepta el icono `app/app-icon.png` en el diagnóstico de MoonFix
  (`check_project_issues`), que sólo miraba `app/app-icon.ico` y abría el
  asistente en un proyecto Linux sano. No cambia el motor, el formato
  `.iflapp`, la API pública, la ley de nombres ni el método de compilación: es
  el diagnóstico previo del asistente. Q-046 y Q-047 siguen pendientes.

- **Ciclo 344 (2026-12-23).** Sin preguntas nuevas ni autoaprobaciones.
  R-2b4c8e61 elige la cerca de los bloques del issue (adjuntos y traza) más
  larga que cualquier tramo de acentos graves del contenido y reparte el cuerpo
  en el máximo de 65 536 caracteres de GitHub, así que un reporte con un log
  cercado o con varios adjuntos largos vuelve a publicarse. No cambia el motor,
  el formato `.iflapp`, la API pública, la ley de nombres ni el método de
  compilación: es el Markdown del cuerpo del issue. Q-046 y Q-047 siguen
  pendientes.

- **Ciclo 343 (2026-12-23).** Sin preguntas nuevas ni autoaprobaciones.
  R-5d8b3f17 distingue el rechazo del token (`401`) de un fallo temporal de
  GitHub (`403`/`429`, `5xx`, portal cautivo): antes cualquier
  `GitHubIdentityError` borraba la sesión guardada y mostraba la muralla de
  login. No cambia el motor, el formato `.iflapp`, la API pública, la ley de
  nombres ni el método de compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 336 (2026-12-22).** Sin preguntas nuevas ni autoaprobaciones.
  R-3f7c1a92 hace que el backend `zipapp` pueda empaquetar un guion llamado
  `__main__.py`: el lanzador reemplazaba al guion y el módulo se importaba a sí
  mismo (`RecursionError`), o `zipapp` rechazaba el punto de entrada; además un
  guion con `main()` sin guard no lo ejecutaba. No cambia el motor, el formato
  `.iflapp`, la API pública, la ley de nombres ni el método de compilación: es
  el nombre del módulo de arranque dentro del `.pyz`. Q-046 y Q-047 siguen
  pendientes.

- **Ciclo 335 (2026-12-22).** Sin preguntas nuevas ni autoaprobaciones.
  R-4c1f9e27 acota el envío de AIDE a un único presupuesto de tiempo: los
  tramos (arranque del SDK, catálogo, sesión y envío por modelo) sumaban el
  `timeout` completo cada uno y con reintentos podían superar los veinte
  minutos de espera (issue #88). No cambia el motor, el formato `.iflapp`, la
  API pública, la ley de nombres ni el método de compilación. Q-046 y Q-047
  siguen pendientes.

- **Ciclo 334 (2026-12-22).** Sin preguntas nuevas ni autoaprobaciones.
  R-8c4e2f17 deja de borrar el archivo del cerrojo de instancia única: al
  desaparecer el nombre, otra instancia podía bloquear el inodo borrado y una
  tercera crear uno nuevo con el mismo nombre, con dos ventanas dueñas a la vez
  (issue #25). No cambia el motor, el formato `.iflapp`, la API pública, la ley
  de nombres ni el método de compilación: es la corrección interna del bloqueo
  del sistema operativo. Q-046 y Q-047 siguen pendientes.

- **Ciclo 332 (2026-12-22).** Sin preguntas nuevas ni autoaprobaciones.
  R-6f8a3d15 exige que un `.iflapp` contenga al menos un archivo propio de una
  app (`details.xml`, `version.res`, `autorun`, `autorun.bat`, `.storedetail`,
  `updater.py` o `config/settings.json`) antes de aplicarlo por diferencias, y
  crea el destino sólo después de validarlo: un ZIP legible renombrado ya no
  vacía la instalación existente ni deja una carpeta con un archivo suelto
  (issue #157). No cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación: es una comprobación de contenido en el instalador. Q-046 y Q-047
  siguen pendientes.

- **Ciclo 331 (2026-12-21).** Sin preguntas nuevas ni autoaprobaciones.
  R-4c9d2e71 hace que el destino de una instalación salga de un nombre validado:
  `_destination_name()` rechaza `""`, `.`, `..` y los separadores, así que un
  paquete llamado `...iflapp`/`..iflapp` ya no aplica su contenido sobre
  `Documents` ni sobre la carpeta de apps (issue #156). No cambia el motor, el
  formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres
  ni el método de compilación: es un bug del nombre de la carpeta destino de una
  instalación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 330 (2026-12-21).** Sin preguntas nuevas ni autoaprobaciones.
  R-4b8e2f61 hace que `replace_tree()` aparte la instalación anterior con un
  renombrado antes de intercambiar la copia, así que un fallo del intercambio ya
  no deja al usuario sin ninguna versión instalada (issue #155). No cambia el
  motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley
  de nombres ni el método de compilación: es un bug del helper de copia que usa
  el instalador de carpetas de app. Q-046 y Q-047 siguen pendientes.

- **Ciclo 329 (2026-12-21).** Sin preguntas nuevas ni autoaprobaciones.
  R-6a9c2e54 hace que una copia del removedor de un `.asksome` no borre la
  carpeta desde la que se ejecuta: `_is_install_dir()` exige `install.json` en
  la carpeta, `app_id` coincidente e `install_dir` resolviendo a esa misma
  carpeta, y `--force` cubre una instalación movida o con el registro perdido
  (issue #154). No cambia el motor, el formato `.iflapp` ni `.asksome`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación: es un bug de un borrado recursivo decidido por la ruta desde la
  que se lanza el removedor. Q-046 y Q-047 siguen pendientes.

- **Ciclo 328 (2026-12-21).** Sin preguntas nuevas ni autoaprobaciones.
  R-9c4f1a76 hace que el gestor de Python portables sólo acepte y borre rutas
  dentro de `python/`, así que una entrada de `data/pmCodeEditor/config.json`
  apuntada a otra carpeta ya no dirige un borrado recursivo (issue #153). No
  cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación: es un bug de una ruta de datos que decidía un borrado
  destructivo. Q-046 y Q-047 siguen pendientes.

- **Ciclo 327 (2026-12-21).** Sin preguntas nuevas ni autoaprobaciones.
  R-7b3e2d58 hace que `uninstall_plan()` retire también
  `packagemaker.thumbnailer` y su lanzador `packagemaker-thumbnailer`, y que
  los dos instaladores informen de ambas rutas; R-2c9f4a17 evita que dos
  asociaciones con el mismo `prog_id` o dos menús con la misma etiqueta se
  pisen al generar los `.desktop`. No cambian el motor, el formato `.iflapp`,
  la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación: son bugs de la integración de shell declarada en un `.mexf`.
  Q-046 y Q-047 siguen pendientes.

- **Ciclo 326 (2026-12-21).** Sin preguntas nuevas ni autoaprobaciones.
  R-5f1c8a42 hace que `sniff_format()` reconozca un `.iflapp` con la cabecera
  delantera dañada usando `_read_trailer()`, la misma búsqueda validada que
  emplea `read_iflapp_header()`; antes miraba una ventana fija de 256 bytes que
  el marcador de cola nunca alcanza (queda `header_len + 68` bytes antes del
  final con la cabecera alineada a 4 KiB) y, en el otro sentido, aceptaba
  cualquier archivo con esos bytes cerca del final. No cambia el motor, el
  formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres
  ni el método de compilación: es un bug del detector de formato que comparten
  el build, el actualizador, el dropper y la ficha del proyecto. Q-046 y Q-047
  siguen pendientes.

- **Ciclo 324 (2026-12-21).** Sin preguntas nuevas ni autoaprobaciones.
  R-8d4e2a15 alinea `safe_extract_zip()` con la extracción del contenedor v2:
  el archivo extraído conserva el modo POSIX que declara el ZIP (recortado a
  `0o777`) en vez de quedarse siempre en el modo por defecto. No cambia el
  motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley
  de nombres ni el método de compilación: es un bug del helper de extracción
  que usan el actualizador, `self_update` y MoonFix. Q-046 y Q-047 siguen
  pendientes.

- **Ciclo 320 (2026-12-20).** Sin preguntas nuevas ni autoaprobaciones.
  R-3d9f2a64 corrige el control de CPU del sandbox: `HardwareSandbox.run()` ya
  no fija el proceso de PackageMaker al núcleo 0 y el `taskset` por defecto usa
  un núcleo de `os.sched_getaffinity(0)`. No cambia el motor, el formato
  `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()` ni el método de
  compilación: es un bug de un helper de recursos. Q-046 y Q-047 siguen
  pendientes.

- **Ciclo 319 (2026-12-20).** Sin preguntas nuevas ni autoaprobaciones.
  R-2a9d5e71 corrige el objetivo del blindaje: `apply_hardening()` ya no elige
  «el primer `.py`» ni «el primer archivo sin sufijo» del paquete (que eran
  `iflapp_format.py` y `autorun`), sino el artefacto del guion principal
  (`<app>.exe`/`<app>.pyz`/`<app>` y `<app>.py`). R-6c4b8d92 alinea la ayuda de
  `--harden` con su valor por defecto real (`None`) y hace que
  `tools/generate_lang_files.py` propague los cambios de `HELP_ENGLISH`. No
  cambian el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación: son bugs del blindaje y de la ayuda del CLI. Q-046 y Q-047
  siguen pendientes.

- **Ciclo 318 (2026-12-20).** Sin preguntas nuevas ni autoaprobaciones.
  R-4b7e2d91 corrige el ofuscador de cadenas: ya no sustituye las claves de un
  patrón mapping de `match` (la gramática sólo admite literales ahí y el módulo
  quedaba con `SyntaxError`) ni los valores de `Literal[...]`/`Annotated[...]`
  con varios argumentos. No cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación: es un bug del blindaje. Q-046 y Q-047 siguen pendientes.

- **Ciclo 317 (2026-12-20).** Sin preguntas nuevas ni autoaprobaciones.
  R-9f4a2c71 corrige la inyección del guardián `anti-debug`: ahora va después
  del bloque de comentarios inicial, del docstring y de los imports de
  `from __future__`, así que no rompe los futuros ni la cookie de codificación
  de una fuente cp1252. No cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación: es un bug del blindaje. Q-046 y Q-047 siguen pendientes.

- **Ciclo 315 (2026-12-20).** Sin preguntas nuevas ni autoaprobaciones.
  R-5a8d3f72 hace que la cola de reportes no se vacíe antes de enviar (un cierre
  a mitad del reintento del arranque perdía los pendientes) y R-8c1d4f63 hace
  que MoonFix detecte el sufijo `-AlphaCube` en la versión. Ninguno cambia el
  motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley
  de nombres ni el método de compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 313 (2026-12-20).** Sin preguntas nuevas ni autoaprobaciones.
  R-7a4d2c96 corrige la sustitución de marcadores en las plantillas de proyecto:
  un nombre, una descripción o un autor con `__AUTHOR__`/`__VERSION__` se
  guardaba con el valor de esa variable. No cambia el motor, el formato
  `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el
  método de compilación: es un bug de la creación de proyectos. Q-046 y Q-047
  siguen pendientes.

- **Ciclo 312 (2026-12-20).** Sin preguntas nuevas ni autoaprobaciones.
  R-4b8c1e72 hace que el historial de AIDE siga a la cuenta activa: la página se
  construye una sola vez y, tras cerrar sesión o entrar con otra cuenta, seguía
  mostrando la conversación anterior y la guardaba bajo la clave del usuario
  nuevo. No cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación: es un bug del historial de la página AIDE. Q-046 y Q-047 siguen
  pendientes.

- **Ciclo 311 (2026-12-20).** Sin preguntas nuevas ni autoaprobaciones.
  R-2f8c6d14 hace que MoonFix (CLI y GUI) use el nombre canónico de la carpeta
  cuando `details.xml` no se puede leer y que, sin `<platform>`, decida el
  sistema en lugar de asumir Windows. No cambia el motor, el formato `.iflapp`,
  la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación: es un bug de la reparación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 310 (2026-12-19).** Sin preguntas nuevas ni autoaprobaciones.
  R-3f9a1c72 acota con `timeout` la descarga del actualizador
  (`InstallerWorker`), que esperaba indefinidamente a un servidor que no
  responde, y traduce el fallo de red en los 14 idiomas. No cambia el motor, el
  formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres
  ni el método de compilación: es un bug del actualizador, no un cambio de
  engine. Q-046 y Q-047 siguen pendientes.

- **Ciclo 309 (2026-12-19).** Sin preguntas nuevas ni autoaprobaciones.
  R-6b4d2f18 acota con el `timeout` del envío el catálogo, la creación de
  sesión y el arranque del SDK de Copilot, que quedaban sin límite: un
  `list_models()` colgado dejaba AIDE «pensando» indefinidamente aunque el
  envío tuviera 120 s. Un `TimeoutError` se clasifica como fallo de conexión.
  No cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 308 (2026-12-19).** Sin preguntas nuevas ni autoaprobaciones.
  R-2d7e4c19 corrige el empaquetado cuando la carpeta de salida vive dentro
  del proyecto: la limpieza ya no borra el `.iflapp` recién creado y la salida
  no se copia dentro de sí misma (el paquete pasaba de 18 a 825 archivos). No
  cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 305 (2026-12-19).** Sin preguntas nuevas ni autoaprobaciones.
  R-7c4a1e93 amplía el saneado de reportes: `redact_secrets()` sólo reconocía
  tokens sueltos de GitHub, así que `xoxb-…` (Slack), `AIza…` (Google),
  `glpat-…` (GitLab), `npm_…`, `hf_…`, `sk-…`/`sk-ant-…`
  (OpenAI/Anthropic), `sk_live_…`/`rk_live_…` (Stripe), los JWT y el valor de
  un `"private_key"` de JSON se publicaban intactos en el issue, en la
  telemetría y en el contexto de AIDE. No cambia el motor, el formato
  `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el
  método de compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 304 (2026-12-19).** Sin preguntas nuevas ni autoaprobaciones.
  R-9d4c7a18 es una corrección del saneado: el patrón de secretos exigía la
  palabra exacta de la clave, así que `client_secret`, `AWS_SECRET_ACCESS_KEY`,
  `access_token` o `secret_key` se publicaban intactos en el issue de GitHub,
  en el endpoint de telemetría y en el contexto de AIDE; tampoco se ocultaban
  `Authorization: Basic …`, la contraseña de una URL con credenciales ni los
  bloques PEM de clave privada. Ahora la clave se compone por segmentos (y
  `tokenizer: 42` se conserva) y hay patrón para las tres formas que faltaban.
  No cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 303 (2026-12-19).** Sin preguntas nuevas ni autoaprobaciones.
  R-3b7d1c84 es una corrección de la tarjeta de avisos: el alto del mensaje se
  medía con `QLabel.heightForWidth()`, que ignora los cortes invisibles de los
  tokens largos y, con un alto fijo ya aplicado, devuelve ese alto. Un
  `sha256:` con 200 caracteres se pintaba en seis líneas dentro de una etiqueta
  de dos y sin botón de ampliar. Ahora se mide con el `QTextDocument` que la
  etiqueta usa para pintar. No cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 302 (2026-12-19).** Sin preguntas nuevas ni autoaprobaciones.
  R-4f8c2a15 es una corrección del saneado: `report_telemetry` y
  `errorReporter` dejaban pasar las credenciales entrecomilladas de un JSON
  (`{"api_key": "sk-…"}`) y `Authorization: Bearer …`; ahora comparten
  `redact_secrets()`, que también oculta los tokens de GitHub sueltos. No
  cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 300 (2026-12-18).** Sin preguntas nuevas ni autoaprobaciones.
  R-7d4a1e92 es una corrección del envío de AIDE: si la carpeta del proyecto no
  se podía leer, `Path.is_dir()` lanzaba `PermissionError` dentro del hilo
  `pm-aide` y el hilo moría en silencio, así que la página se quedaba en
  «Pensando…» sin respuesta. Ahora el contexto se comprueba con `path_is_dir` y
  el hilo siempre entrega un `Answer` (un fallo inesperado llega como error).
  No cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 297 (2026-12-18).** Sin preguntas nuevas ni autoaprobaciones.
  R-5f2a9b13 es una corrección del prompt de AIDE: `_on_send()` enviaba
  `_t("app.version")`, una clave que no existe en los catálogos, así que el
  modelo recibía `(versión app.version)` en vez de la versión real. Ahora usa
  `read_app_version()`, la misma fuente que la GUI y la TUI. No cambia el
  motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley
  de nombres ni el método de compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 296 (2026-12-18).** Sin preguntas nuevas ni autoaprobaciones.
  R-1c9f4a72 es una corrección de la tarjeta de avisos: el alto del mensaje se
  medía con `QFontMetrics.boundingRect`, que en algunos textos (un tabulador y
  una raya pegados a un salto) se queda una línea corto, así que la tarjeta
  fijaba 42 px para un mensaje que la etiqueta necesitaba en 56 y perdía la
  última línea sin puntos suspensivos ni botón de ampliar. Ahora el alto sale de
  `heightForWidth()` de la propia etiqueta, que es la que pinta. No cambia el
  motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley
  de nombres ni el método de compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 295 (2026-12-18).** Sin preguntas nuevas ni autoaprobaciones.
  R-8c1d4a72 es una corrección de la tarjeta de avisos: `QLabel` interpretaba
  el título y el mensaje como HTML (`<br>`, `<b>`, `<p>`), así que pintaba
  líneas que la medición no contaba y la tarjeta recortaba el texto sin botón
  de ampliar. Ahora ambos usan `Qt.TextFormat.PlainText`. No cambia el motor,
  el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
  nombres ni el método de compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 294 (2026-12-18).** Sin preguntas nuevas ni autoaprobaciones.
  R-2f8a5c31 es una corrección de la tarjeta de avisos: con la bandeja llena,
  ampliar un aviso recortaba el mensaje por debajo de las líneas plegadas
  (42 px → 14 px) porque el límite de alto mezclaba el alto de ventana con el de
  tarjeta. No cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 293 (2026-12-17).** Sin preguntas nuevas ni autoaprobaciones.
  R-4b7c1e92 y R-5c2a7f14 son dos correcciones de la tarjeta de avisos: la
  medición del texto usa el ancho del hover (la última línea se perdía al pasar
  el ratón) y el distintivo del tipo se ancla a la esquina del icono pintado
  (con un icono no cuadrado quedaba fuera). No cambian el motor, el formato
  `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el
  método de compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 292 (2026-12-17).** Sin preguntas nuevas ni autoaprobaciones.
  R-8d4a1f63 es una corrección de la tarjeta de avisos: un token más ancho que
  la columna de texto (ruta de Windows, SHA-256, URL) se dibujaba en una línea
  que salía de la tarjeta y se perdía sin puntos suspensivos ni botón de
  ampliar; ahora se parte con un corte invisible y la medición usa la misma
  copia que se pinta. No cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 291 (2026-12-17).** Sin preguntas nuevas ni autoaprobaciones.
  R-3c7e5a92 es una corrección de la cola de la bandeja de avisos: ampliar un
  aviso negaba el hueco al siguiente y, al plegarlo, nadie reintentaba la cola,
  así que el aviso esperaba aunque volviera a haber sitio. Ahora la tarjeta
  reintenta el turno al cambiar de alto, el drenaje aprovecha un hueco que dé
  cabida a más de un aviso y el rechazo por bandeja llena conserva el orden. No
  cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 290 (2026-12-17).** Sin preguntas nuevas ni autoaprobaciones.
  R-7d2b5f91 es una corrección de la cola de la bandeja de avisos: un aviso
  nuevo se mostraba antes que los encolados y el que no cabía al drenar volvía
  al final de la cola, así que el más antiguo podía posponerse indefinidamente.
  Ahora la bandeja es FIFO. No cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 289 (2026-12-17).** Sin preguntas nuevas ni autoaprobaciones.
  R-4a9c2e71 es una corrección de la tarjeta de avisos: medía el mensaje y
  abreviaba el título con 226 px mientras la columna de texto mide 224 px
  porque el contenedor tiene un borde de 1 px por lado, así que una última
  línea que necesitaba 225-226 px se partía en la etiqueta y no en la medición
  y desaparecía sin puntos suspensivos ni botón de ampliar. No cambia el motor,
  el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
  nombres ni el método de compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 286 (2026-12-17).** Sin preguntas nuevas ni autoaprobaciones.
  R-6a4e2d81 es una corrección de la bandeja de notificaciones: la tarjeta
  ampliada crecía sin descontar el alto del resto de la pila y empujaba los
  demás avisos fuera de la pantalla; ahora la bandeja le impone el hueco libre
  y sólo deja un aviso ampliado a la vez. No cambia el motor, el formato
  `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el
  método de compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 285 (2026-12-17).** Sin preguntas nuevas ni autoaprobaciones.
  R-2f8c6a71 es una mejora de rendimiento de la interfaz: el landing creaba un
  `QGraphicsOpacityEffect` y un `QPropertyAnimation` nuevos con el propio
  landing como padre en cada inicio de sesión, así que los objetos se acumulaban
  hasta cerrar la aplicación; ahora se crean una vez y se reutilizan. No cambia
  el motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la
  ley de nombres ni el método de compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 284 (2026-12-16).** Sin preguntas nuevas ni autoaprobaciones.
  R-4b9e2d71 (titlebar inmersiva) y R-8a1c5f36 (landing de GitHub) son mejoras
  de rendimiento de la interfaz: el deslizamiento de la barra en pantalla
  completa y los fundidos de entrada, tarjeta y salida del landing creaban una
  `QPropertyAnimation` nueva con un widget de larga vida como padre en cada
  gesto, así que los objetos se acumulaban hasta cerrar la aplicación; ahora se
  crean una vez y se reutilizan. No cambian el motor, el formato `.iflapp`, la
  API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 283 (2026-12-16).** Sin preguntas nuevas ni autoaprobaciones.
  R-6f2b9d14 y R-7a3c8e51 son mejoras de rendimiento de la interfaz: la
  navegación de Configuración y el landing de GitHub creaban una
  `QPropertyAnimation` nueva por gesto con un widget de larga vida como padre,
  así que los objetos se acumulaban hasta cerrar la aplicación; ahora se crean
  una vez y se reutilizan. No cambian el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 281 (2026-12-16).** Sin preguntas nuevas ni autoaprobaciones.
  R-5d7a1c94 es una mejora de rendimiento de la bandeja de notificaciones: el
  reacomodo creaba un `QPropertyAnimation` por tarjeta y pasada con la tarjeta
  como padre, así que los objetos se acumulaban hasta cerrarla. Ahora se crea
  uno por tarjeta y se reutiliza. No cambia el motor, el formato `.iflapp`, la
  API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 280 (2026-12-16).** Sin preguntas nuevas ni autoaprobaciones.
  R-2c6f8d31 es un bug normal de la interfaz de arranque: `--shell-mode` plegaba
  el sidebar y después fijaba `sidebar_target_width = 60`, que es justo el ancho
  de expansión, así que el botón de plegar cambiaba de estado y de icono pero la
  barra seguía en 60 px con los rótulos recortados. No cambia el motor, el
  formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres
  ni el método de compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 277 (2026-12-16).** Sin preguntas nuevas ni autoaprobaciones.
  R-5b3e8d21 es un bug normal de la interfaz del CLI de MoonFix: el subparser
  exigía `--name` y `--shortname` aunque el handler ya derivaba la identidad del
  nombre canónico de la carpeta, así que `moonfix --project <carpeta>` moría en
  argparse. No cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 276 (2026-12-16).** Sin preguntas nuevas ni autoaprobaciones.
  R-4a7d2c19 es un bug normal de la creación de proyectos desde consola: el CLI
  no copiaba `app/updater-icon.ico` (la página Crear sí), así que MoonFix
  marcaba como dañado todo proyecto recién creado y abría el asistente de
  reparación. No cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 271 (2026-12-15).** Sin preguntas nuevas ni autoaprobaciones.
  R-6e2f1a83 (el CLI de MoonFix se negaba a reparar un proyecto sin
  `details.xml`) y R-4a8c1e07 (la reparación dejaba intacto un
  `config/settings.json` corrupto y el build lo rechazaba) son bugs normales de
  la ruta de reparación: no cambian el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Además se añadió `PM_STARTUP_PROFILE=1` (mejora de diagnóstico,
  no cambia el arranque) para poder perfilar los issues #131/#134 en la máquina
  del reporte. Q-046 y Q-047 siguen pendientes.

- **Ciclo 269 (2026-12-15).** Sin preguntas nuevas ni autoaprobaciones.
  R-8d2f6c41 es un bug normal de la ruta gráfica del actualizador:
  `install_iflapp()` dejaba el `app.exec()` detrás de una condición imposible,
  así que `updater.py --install paquete.iflapp` salía sin instalar nada, y los
  tres splashes del updater usaban argumentos y métodos que `InmersiveSplash`
  no tiene. No cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 268 (2026-12-15).** Sin preguntas nuevas ni autoaprobaciones.
  R-6c9e2a84 es un bug normal de la generación de metadatos: un nombre o un autor
  con `&`, `<`, `>` o comillas dejaba el proyecto sin `details.xml`, con
  `config/settings.json` inválido y con `version.res` desbalanceado. La
  corrección escapa cada valor según el formato de su plantilla y hace que la
  creación y la reparación fallen con `OSError` si `details.xml` no se escribe.
  No cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 266 (2026-12-15).** Sin preguntas nuevas ni autoaprobaciones.
  R-4f8b2d71 es un bug normal de la interfaz de instalación: «Instalar paquete
  .iflapp» anunciaba éxito sin extraer nada, la instalación de carpetas escribía
  metadatos en el proyecto de origen y desinstalar usaba `shutil.rmtree` sin
  reintento. No cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 264 (2026-12-15).** Sin preguntas nuevas ni autoaprobaciones.
  R-a7e4c2f9 y R-b3d9e1c5 son bugs normales del asistente MoonFix: el pack de
  recursos llenaba el campo del icono con el logo y la reparación copiaba un
  PNG como `app-icon.ico` sin normalizar. No cambian el motor, el formato
  `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el
  método de compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 261 (2026-12-14).** Sin preguntas nuevas ni autoaprobaciones.
  R-6b1f8d24 (MoonFix resuelve `~` en la ruta manual de la TUI) y R-9c3a7e15
  (el asistente del dashboard expande `~` en la carpeta de destino) son bugs
  normales de interfaz: no cambian el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 260 (2026-12-14).** Sin preguntas nuevas ni autoaprobaciones.
  R-7f3a9c25 hace que la selección del paquete respete las clases POSIX del
  `.gitignore` (`[[:alpha:]]`, `[[:digit:]]`, `[[:space:]]`…), que `fnmatch`
  no entiende y por las que el paquete se llevaba archivos ignorados por git.
  Es un bug normal de la selección de archivos: no cambia el motor, el formato
  `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el
  método de compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 258 (2026-12-14).** Sin preguntas nuevas ni autoaprobaciones.
  R-3f7b2c84 corrige la selección de proyecto de la TUI: con más de diez
  proyectos, la entrada «Introducir ruta manual» de Construir paquete y de
  MoonFix compilaba o reparaba `projects[10]` en vez de pedir la ruta. Es un bug
  normal de la interfaz de consola: no cambia el motor, el formato `.iflapp`, la
  API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 257 (2026-12-14).** Sin preguntas nuevas ni autoaprobaciones.
  R-8e5c2a91 añade a la guarda de modificadores del CLI los flags del build
  (`--output`, `--platform`, `--compiler`, `--engine`, `--password`,
  `--no-sandbox`, `--dropper`, `--harden`) y `--ide-scan-json`, que sin su
  acción se ignoraban y abrían la GUI/TUI. Es un bug normal del enrutado de
  argumentos: no cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 252 (2026-12-14).** Sin preguntas nuevas ni autoaprobaciones. R-3b6e8c24
  alinea el modo manual de «Construir paquete» de la TUI con el CLI: deja de
  pedir fabricante, nombre y versión (que `--buildthis` ignora) y expande `~` en
  la ruta del proyecto. R-7d2c5a91 sustituye el enlace 404 de «Acerca de» y la
  ayuda por el repositorio real. Son bugs normales de la interfaz de consola: no
  cambian el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 251 (2026-12-13).** Sin preguntas nuevas ni autoaprobaciones. R-4c7e9b21
  hace que el asistente de creación de la TUI trate una ruta ilegible como
  inexistente (`_safe_is_file`/`_safe_is_dir`) en vez de cerrar con
  `PermissionError` en Python 3.13. Es un bug normal de la interfaz de consola:
  no cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 248 (2026-12-13).** Sin preguntas nuevas ni autoaprobaciones. R-9d3b7a52
  hace que la TUI use la carpeta de proyectos configurada (`base_dir` de
  `data/pm.data`) en lugar de la carpeta por defecto del sistema, que es la que
  usa el CLI `create`. Es un bug normal de configuración de la interfaz de
  consola: no cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 247 (2026-12-13).** Sin preguntas nuevas ni autoaprobaciones. R-6f2b9a14
  hace que el selector de idioma de la configuración del TUI use el idioma
  actual como valor por defecto: aceptar los valores sugeridos para cambiar
  sólo la carpeta de proyectos ya no guarda «es» a un usuario con otra lengua.
  Es un bug normal de la interfaz de consola: no cambia el motor, el formato
  `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el
  método de compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 246 (2026-12-13).** Sin preguntas nuevas ni autoaprobaciones. R-4a9c2e73
  hace que la TUI compile en la carpeta de salida que el usuario elige en el
  modo manual: `_build_project_command()` añade `--output` y la pantalla de
  build le pasa la ruta recogida. Es un bug normal de la interfaz de consola:
  no cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 244 (2026-12-13).** Sin preguntas nuevas ni autoaprobaciones. R-3e7b9c14
  corrige el asistente de creación del TUI: aplica el icono elegido y muestra la
  carpeta que la CLI creó de verdad, en vez de reconstruir el nombre con el
  minuto actual. Es un bug normal de la interfaz de consola: no cambia el motor,
  el formato `.iflapp`, la ley de nombres ni el método de compilación. Q-046 y
  Q-047 siguen pendientes.
- **Ciclo 243 (2026-12-13).** Sin preguntas nuevas ni autoaprobaciones. R-5a1c9e73
  resuelve recursos de la instalación contra las raíces de la instalación y no
  contra el CWD (fondo del landing, iconos del asistente de creación). Es un bug
  normal de rutas: no cambia el motor, el formato `.iflapp`, la ley de nombres ni
  el método de compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 241 (2026-12-13).** Sin respuestas nuevas en `CONFIRM.MD`; Q-046 y
  Q-047 siguen pendientes y no se autoaprueban (código remoto y cambio de
  formato/API). Se publica **R-7c4e2a91**: un `details.xml` con
  `<version>1</version>` (o `v2`) vuelve a compilarse porque la versión se
  repara en `parse_details_xml`; no toca el motor ni el formato. Sin cambios en
  `bugs.md`: no hay reportes nuevos y los abiertos siguen bloqueados por
  evidencia del equipo del reporte.

- **Ciclo 240 (2026-12-13).** Sin respuestas nuevas en `CONFIRM.MD`; Q-046 y
  Q-047 siguen pendientes y no se autoaprueban (código remoto y cambio de
  formato/API). Se publica **R-3a7c5e92**: el sidebar vuelve a plegarse y
  desplegarse con su transición de 220 ms; no toca el motor ni el formato. Se
  archivan además las observaciones que vencían hoy tras pasar la suite sin
  reaparición.

- **Ciclo 239 (2026-12-12).** Sin respuestas nuevas en `CONFIRM.MD`; Q-046 y
  Q-047 siguen pendientes y no se autoaprueban (código remoto y cambio de
  formato/API). Se publica **R-9f2b7c41**: el reinicio posterior a un parche
  espera a que termine el build y el aviso pide reiniciar cuando corresponde;
  no aplica commits sin confirmación ni cambia el motor. Verificado además en
  `main` que la tarjeta de notificación ya coloca icono y título en la misma
  línea (issue #136) y que el build headless deja el árbol intacto y un paquete
  sin `dist/`, `.pyc` ni `_pmboot.py` (issue #133).

- **Ciclo 238 (2026-12-12).** Sin preguntas nuevas pendientes ni
  autoaprobaciones. Se corrige **R-8c4e2a17**, hallado en una auditoría interna
  del asistente MoonFix (sin reporte externo): `create_project_page()` buscaba
  sólo `app/app-icon.ico` en el proyecto y, si faltaba, el icono en
  `os.getcwd()`, así que un proyecto Linux con `app/app-icon.png` y cualquier
  MoonFix abierto desde otra carpeta mostraban la cabecera sin icono. Ahora
  `project_icon_path()` prueba ICO y PNG del proyecto y recurre al icono
  absoluto de la instalación. Se añaden 4 casos a
  `tests/test_moonfix_wizard.py`; los dos de cabecera fallan con el código
  anterior (pixmap nulo). No cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 (aplicación y reinicio automáticos, código remoto) y Q-047
  (motores y formatos) siguen pendientes de la decisión del propietario y no se
  autoaprueban.

- **Ciclo 237 (2026-12-12).** Sin preguntas nuevas pendientes ni
  autoaprobaciones. Se corrige **R-4f2a8c73**, hallado en una auditoría interna
  del TUI (sin reporte externo): `_screen_create`, `_build_project_command` y
  `_moonfix_project_direct` relanzaban el CLI con
  `Path(os.getcwd()) / "packagemaker.py"`, así que abrir el TUI desde otra
  carpeta (`python /ruta/packagemaker.py --tui`) hacía fallar crear, compilar y
  MoonFix con una ruta inexistente. Ahora `_packagemaker_entry()` resuelve el
  script real desde la carpeta del módulo (con `sys.argv[0]` como respaldo) y
  `_cli_prefix()` arma el comando con el intérprete o con el binario congelado.
  Se añaden `tests/test_tui_entry_path.py` (6 casos); la entrada y los comandos
  de compilar, crear y MoonFix fallan con el código anterior. No cambia el
  motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley
  de nombres ni el método de compilación. Q-046 (aplicación y reinicio
  automáticos, código remoto) y Q-047 (motores y formatos) siguen pendientes de
  la decisión del propietario y no se autoaprueban.

- **Ciclo 234 (2026-12-12).** Sin preguntas nuevas pendientes ni
  autoaprobaciones. Se corrige **R-5d7c3a82**, hallado en una auditoría interna
  del arranque (sin reporte externo): `load_merged_app_config()` volvía a
  importar el `config/settings.json` antiguo en cada inicio, así que el idioma,
  las carpetas, el modo de pantalla y los colores volvían a los valores del
  archivo legado y pisaban lo elegido después; además la ruta se resolvía desde
  `os.getcwd()`, de modo que arrancar desde otra carpeta leía el archivo
  equivocado. Ahora la migración se marca en `pm.data`
  (`legacy_config_migrated`), un archivo ilegible se reintenta tras repararlo y
  `legacy_settings_path()` resuelve la ruta junto a la instalación. Se añaden
  `tests/test_legacy_config_migration.py` (6 casos); el de la preferencia
  posterior y el de la ruta fallan con el código anterior. No cambia el motor,
  el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
  nombres ni el método de compilación. Q-046 (aplicación y reinicio
  automáticos, código remoto) y Q-047 (motores y formatos) siguen pendientes de
  la decisión del propietario y no se autoaprueban.

- **Ciclo 232 (2026-12-12).** Sin preguntas nuevas pendientes ni
  autoaprobaciones. Se corrigen dos defectos hallados en auditorías internas
  (sin reporte externo). **R-3e8b5c72**: `report_queue.drain()` publicaba los
  reportes encolados pero no registraba su huella en `report_sent.json`, así
  que el siguiente arranque volvía a encolar el mismo tirón o la misma
  excepción y el issue recibía un comentario nuevo cada vez; ahora cada envío
  correcto con huella llama a `record_sent()`. **R-7a5d2c91**: abrir un `.py`
  con la comprobación automática de dependencias reescribía `requirements.txt`
  con la lista generada y borraba pines, comentarios y dependencias manuales;
  `merge_requirements()` conserva el archivo y añade sólo lo que falta, con
  escritura atómica. Se añaden `tests/test_requirements_merge.py` (11 casos) y
  tres casos en `tests/test_report_flush.py`; el caso de la huella y los de
  conservación fallan con el código anterior. No cambia el motor, el formato
  `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el
  método de compilación. Q-046 (aplicación y reinicio automáticos, código
  remoto) y Q-047 (motores y formatos) siguen pendientes de la decisión del
  propietario y no se autoaprueban.

- **Ciclo 231 (2026-12-12).** Sin preguntas nuevas pendientes ni
  autoaprobaciones. Se corrige **R-3a7d9c52**, hallado en una auditoría interna
  de la persistencia local (sin reporte externo): el guardado atómico de
  R-5c8d1e74 sustituía el destino por un temporal de `mkstemp` con modo
  `0600`, así que guardar un script ejecutable desde el editor le quitaba el
  permiso de ejecución y cualquier archivo existente cambiaba de permisos.
  Ahora el temporal conserva el modo del destino y los archivos nuevos aceptan
  un `mode` explícito (`0o666` en el editor, `0o600` por defecto para secretos
  y configuración). Se añaden seis casos en
  `tests/test_editor_atomic_save.py`. No cambia el motor, el formato `.iflapp`,
  la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 (aplicación y reinicio automáticos, código remoto) y Q-047
  (motores y formatos) siguen pendientes de la decisión del propietario y no se
  autoaprueban.

- **Ciclo 229 (2026-12-12).** Sin preguntas nuevas pendientes ni
  autoaprobaciones. Se corrige **R-9d3f5a18**, hallado en una auditoría interna
  de la persistencia local (sin reporte externo): guardar el intérprete desde
  el editor escribía sólo las cuatro claves del diálogo sobre
  `data/pmCodeEditor/editor_config.json`, el archivo que comparte con el panel,
  así que `recent_projects` se perdía; la escritura tampoco era atómica.
  `save_editor_settings()` fusiona los ajustes con el documento existente y usa
  `file_ops.write_json_atomic()`. Se añaden siete casos en
  `tests/test_editor_settings_merge.py`. No cambia el motor, el formato
  `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el
  método de compilación. Q-046 (aplicación y reinicio automáticos, código
  remoto) y Q-047 (motores y formatos) siguen pendientes de la decisión del
  propietario y no se autoaprueban.

- **Ciclo 228 (2026-12-12).** Sin preguntas nuevas pendientes ni
  autoaprobaciones. Se corrige **R-4c8e2a75**, hallado en una auditoría interna
  de la persistencia local (sin reporte externo): `ProjectConfig.save_config()`
  truncaba `config/project_config.json` si el proceso moría a mitad o si un
  valor no era serializable, y la carga siguiente devolvía `{}`, perdiendo el
  editor elegido para todos los proyectos; `PythonPortableManager._save_config()`
  tenía el mismo defecto con su `config.json` y el gestor arrancaba sin
  instalaciones registradas. Ambos pasan a usar
  `file_ops.write_json_atomic()` (serialización previa, temporal en la misma
  carpeta, `fsync` y `replace_file()`). Se añaden cinco casos en
  `tests/test_atomic_local_state.py` (`TestProjectConfig` y
  `TestPortableManagerConfig`); tres fallan con el código anterior. No cambia el
  motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley
  de nombres ni el método de compilación. Q-046 (aplicación y reinicio
  automáticos, código remoto) y Q-047 (motores y formatos) siguen pendientes de
  la decisión del propietario y no se autoaprueban.

- **Ciclo 226 (2026-12-11).** Sin preguntas nuevas pendientes ni
  autoaprobaciones. Se corrigen dos defectos de persistencia hallados en una
  auditoría interna (sin reporte externo): **R-6c3b1e48**, `PMDataStore.save()`
  truncaba `data/pm.data` si el proceso moría a mitad o si un valor no era
  serializable, y la sesión siguiente arrancaba sin preferencias ni sesión de
  GitHub; y **R-7d4e2a61**, `report_queue._write()` truncaba
  `report_queue.json` en las mismas condiciones y los reportes pendientes se
  perdían en silencio. Ambos pasan a escribir en un temporal único de la misma
  carpeta (`tempfile.mkstemp`) con `flush()` + `fsync()` y a sustituir el
  destino con `file_ops.replace_file()`. Se añaden
  `tests/test_pm_data_atomic_save.py` (4 casos) y tres casos en
  `tests/test_report_flush.py`. No cambia el motor, el formato `.iflapp`, la
  API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 (aplicación y reinicio automáticos, código remoto) y Q-047
  (motores y formatos) siguen pendientes de la decisión del propietario y no se
  autoaprueban.

- **Ciclo 225 (2026-12-11).** Sin preguntas nuevas pendientes ni
  autoaprobaciones. Se corrige **R-3a9f6c25**, hallado en una auditoría interna
  del localizador de proyectos (sin reporte externo): el proyecto «más
  reciente» se elegía por el mtime de la carpeta, que cambia al crear o borrar
  archivos dentro (incluidos `build/` y `dist/`), no al guardar el proyecto, así
  que el build y el CLI podían quedarse con la versión equivocada de un
  publisher/app con varios proyectos hermanos. Ahora `project_recency()` usa el
  mtime de `details.xml` con la carpeta como respaldo, y la TUI ordena con el
  mismo criterio. Se añaden tres pruebas en
  `tests/test_project_locator_fields.py::RecencyTests` que fallan con el código
  anterior. No cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 (aplicación y reinicio automáticos, código remoto) y Q-047
  (motores y formatos) siguen pendientes de la decisión del propietario y no se
  autoaprueban.

- **Ciclo 224 (2026-12-11).** Sin preguntas nuevas pendientes ni
  autoaprobaciones. Se corrigen dos defectos hallados en una auditoría interna
  de las pruebas previas del build (sin reporte externo): **R-3b8e5c72**,
  `parse_env_file()` inyectaba los comentarios en línea y una comilla suelta en
  los valores del `.env` (`B="dos" # nota` llegaba como `dos" # nota`); y
  **R-5f2a7c94**, un proyecto guardado bajo una carpeta `build/`, `dist/` o
  `venv/` se quedaba sin pruebas previas porque los nombres prohibidos se
  buscaban también en las carpetas antecesoras. Ambos son correcciones de
  funciones puras con pruebas de regresión y no cambian el motor, el formato
  `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el
  método de compilación. Q-046 (aplicación y reinicio automáticos, código
  remoto) y Q-047 (motores y formatos) siguen pendientes de la decisión del
  propietario y no se autoaprueban.

- **Ciclo 223 (2026-12-11).** Sin preguntas nuevas pendientes ni
  autoaprobaciones. Se corrige **R-2e7c9a41**, hallado en una auditoría
  diferencial del empaquetado contra `git check-ignore` (sin reporte externo;
  relacionado con el issue #133): una negación del `.gitignore` que casaba con
  una carpeta no ignorada (`!deep/`) re-incluía sus archivos aunque otro patrón
  (`*.log`, `*.tmp`) los excluyera, así que el paquete llevaba ruido que git
  ignora. Ahora `_matches_gitignore()` juzga sólo la entrada y
  `_excluded_in_scopes()` recorre los antecesores por separado. Se añaden tres
  pruebas en `tests/test_package_gitignore_paths.py`, incluida una matriz
  diferencial contra `git check-ignore`, y se contrastó el empaquetado real con
  `git ls-files` en 180 árboles aleatorios. No cambia el motor, el formato
  `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el
  método de compilación. Q-046 (aplicación y reinicio automáticos, código
  remoto) y Q-047 (motores y formatos) siguen pendientes de la decisión del
  propietario y no se autoaprueban.

- **Ciclo 222 (2026-12-11).** Sin preguntas nuevas pendientes ni
  autoaprobaciones. Se corrige **R-5a7c2e94**, hallado en una auditoría del
  localizador de proyectos (sin reporte externo): una carpeta canónica cuyo
  `details.xml` antiguo no declara `<platform>` no se encontraba al pedir la
  plataforma, así que el build y el CLI no localizaban el proyecto. Ahora
  `_folder_platform()` toma la plataforma del nombre canónico (con los metadatos
  como respaldo) y `_matches_folder()` la usa; se añade
  `tests/test_project_locator_fields.py::FieldTrackingTests::
  test_folder_platform_repairs_missing_field`. No cambia el motor, el formato
  `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el
  método de compilación. Q-046 (aplicación y reinicio automáticos, código
  remoto) y Q-047 (motores y formatos) siguen pendientes de la decisión del
  propietario y no se autoaprueban.

- **Ciclo 221 (2026-12-11).** Sin preguntas nuevas pendientes ni
  autoaprobaciones. Se corrige **R-8a3f6c21**, hallado en una auditoría de la
  tarjeta de notificaciones (sin reporte externo; relacionado con el issue
  #136): un título más largo que `TEXT_WIDTH` se cortaba a media palabra contra
  el borde derecho, sin puntos suspensivos ni forma de leer el resto. Ahora
  `_elide_title()` abrevia con «…» mediante `QFontMetrics.elidedText()` y
  guarda el texto completo en el tooltip; se aplica al construir la tarjeta y
  en `set_title()` (commit `e1100c7`). No cambia el motor, el formato
  `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el
  método de compilación. Q-046 (aplicación y reinicio automáticos, código
  remoto) y Q-047 (motores y formatos) siguen pendientes de la decisión del
  propietario y no se autoaprueban.

- **Ciclo 220 (2026-12-11).** Sin preguntas nuevas pendientes ni
  autoaprobaciones. Se corrige **R-7d4a9e12**, hallado en una auditoría del
  runner de log de la TUI (sin reporte externo): el color de cada línea salía
  de subcadenas de un carácter (`X`) y de palabras sensibles a mayúsculas
  (`OK`), así que `XML` se pintaba en rojo, `BROKEN` en verde y `build failed`
  quedaba sin resaltar. Ahora `_classify_log_line()` clasifica por etiqueta
  `[TIPO]` y palabra completa con prioridad error > aviso > información (commit
  `8193f10`). No cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 (aplicación y reinicio automáticos, código remoto) y
  Q-047 (motores y formatos) siguen pendientes de la decisión del propietario y
  no se autoaprueban.

- **Ciclo 219 (2026-12-11).** Sin preguntas nuevas pendientes ni
  autoaprobaciones. Se corrige **R-4e8b1d27**, hallado en una auditoría de la
  bandeja de notificaciones (sin reporte externo): al cerrar una tarjeta el
  manager sacaba la entrada de la cola y la capturaba en el temporizador de
  100 ms, así que si la tarea terminaba en ese intervalo `dismiss_tag()` ya no
  podía retirarla y el aviso de progreso aparecía terminado, sin duración ni
  botón de cierre, para siempre. Ahora `_drain_queue()` toma la entrada al
  vencer el temporizador y respeta la retirada (commit `a235f7b`). No cambia el
  motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley
  de nombres ni el método de compilación. Q-046 (aplicación y reinicio
  automáticos, código remoto) y Q-047 (motores y formatos) siguen pendientes de
  la decisión del propietario y no se autoaprueban.

- **Ciclo 218 (2026-12-11).** Sin preguntas nuevas pendientes ni
  autoaprobaciones. Se corrige **R-2f9d4b17**, hallado en una auditoría del
  canal de reportes (sin reporte externo): el issue de una excepción no
  controlada llevaba el nombre de la excepción como etiqueta
  (`ZeroDivisionError`), GitHub responde 422 cuando una etiqueta no existe y
  descarta el issue completo, así que el reporte volvía a la cola y se
  reintentaba en cada arranque sin llegar nunca al repositorio. Ahora sólo
  viajan etiquetas del conjunto `REPO_LABELS` (un tipo desconocido cae a `bug`)
  y, como segunda barrera, un 422 con etiquetas se reintenta una vez sin ellas
  (commit `1704fd0`). No cambia el motor, el formato
  `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el
  método de compilación. Q-046 (aplicación y reinicio automáticos, código
  remoto) y Q-047 (motores y formatos) siguen pendientes de la decisión del
  propietario y no se autoaprueban.

- **Ciclo 217 (2026-12-11).** Sin preguntas nuevas pendientes ni
  autoaprobaciones. Se corrige **R-6f2a9c41**, hallado en una auditoría del
  motor de extensiones (sin reporte externo): un manifiesto con
  `requires: [modulo_que_falta]` se cargaba igualmente y su página fallaba al
  construirse, e `install_addon()` lo copiaba y decía «instalado»; ahora el
  cargador omite el addon y anota el motivo (o lanza `AddonError` en modo
  estricto) y la instalación rechaza el manifiesto antes de escribir (commit
  `d51fce8`). No cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Se cierra la observación de Q-041 (vía web), R-7a4c9e21,
  R-3f8a6c21, R-6b2d4f81 y R-5c8e2a91. Q-046 (aplicación y reinicio
  automáticos, código remoto) y Q-047 (motores y formatos) siguen pendientes de
  la decisión del propietario y no se autoaprueban.

- **Ciclo 216 (2026-12-10).** Sin preguntas nuevas pendientes ni
  autoaprobaciones. Se corrige **R-4c9e1d72**, hallado en una auditoría de la
  integración con el shell (sin reporte externo): `native_shell.detect_kind()`
  leía el paquete entero con `Path.read_bytes()[:16]` sólo para mirar la firma
  (400 MB de RSS y 0,32 s con un `.iflapp` de 400 MB) y el generador de
  miniaturas dejaba un `<paquete>-<tamaño>.png` extra en la caché porque
  `_thumbnail_main()` copiaba el archivo derivado al destino sin retirarlo.
  Ahora se leen 16 bytes y la miniatura se escribe directamente en la ruta que
  pide el protocolo. Es un bug reproducible de la vista previa: no cambia el
  motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley
  de nombres ni el método de compilación (commit `080bbee`).
  Q-046 (aplicación y reinicio automáticos, código remoto) y Q-047 (motores y
  formatos) siguen pendientes de la decisión del propietario y no se
  autoaprueban.

- **Ciclo 215 (2026-12-10).** Sin preguntas nuevas pendientes ni
  autoaprobaciones. Se corrige **R-7c2a4e93**, hallado en una auditoría de la
  tarjeta de notificaciones (sin reporte externo; contexto del issue #136):
  pulsar el botón de acción de un aviso ejecutaba la acción pero dejaba la
  tarjeta en pantalla hasta apartar el ratón, porque `_handle_action()` cerraba
  con el camino del cierre automático, que espera a que el puntero salga y
  reintenta cada 500 ms. Ahora la acción fuerza el cierre, igual que la «x». Es
  un bug reproducible de la UI de notificaciones: no cambia el motor, el
  formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres
  ni el método de compilación (commit `28c025b`).
  Q-046 (aplicación y reinicio automáticos, código remoto) y Q-047 (motores y
  formatos) siguen pendientes de la decisión del propietario y no se
  autoaprueban.

- **Ciclo 213 (2026-12-10).** Sin preguntas nuevas pendientes ni
  autoaprobaciones. Se corrige **R-7b2e4c95**, parte reproducible del issue
  #133 (JesusQuijada34): el IDE y el CLI compilaban `iflapp_format.py` y los
  demás auxiliares del proyecto como aplicaciones, dejando
  `dist/iflapp_format.pyz`. Ahora las dos rutas comparten el conjunto canónico
  `lib/package_scripts.INFRA_SCRIPTS` y los auxiliares sólo viajan como fuente.
  Es un bug del empaquetado sin cambio de motor, formato `.iflapp`, API
  `pack_iflapp()`/`verify_iflapp()`, ley de nombres ni método de compilación
  (commit `c0c51e8`).
  Q-046 (aplicación y reinicio automáticos, código remoto) y Q-047 (motores y
  formatos) siguen pendientes de la decisión del propietario y no se
  autoaprueban.

- **Ciclo 212 (2026-12-10).** Sin preguntas nuevas pendientes ni
  autoaprobaciones. Se corrige **R-5e9c2a84**, parte reproducible del issue
  #133 (JesusQuijada34): compilar dejaba `lib/splash_bootloader.py` y
  `lib/__init__.py` en la fuente del proyecto y podía sobrescribir un módulo
  homónimo del usuario. Ahora la limpieza retira sólo la copia propia y
  conserva la del usuario; el artefacto compilado sigue llevando el módulo
  dentro. Es un bug del empaquetado sin cambio de motor, formato `.iflapp`,
  API `pack_iflapp()`/`verify_iflapp()`, ley de nombres ni método de
  compilación. Q-046 (aplicación y reinicio automáticos, código remoto) y Q-047
  (motores y formatos) siguen pendientes de la decisión del propietario y no se
  autoaprueban.

- **Ciclo 211 (2026-12-10).** Sin preguntas nuevas pendientes ni
  autoaprobaciones. Se corrige **R-2d7c4b91**, hallado en una auditoría de
  textos fijos del diálogo de alerta (sin reporte externo): los botones por
  defecto se escribían como `["Cancelar", "OK"]`, así que toda confirmación sin
  botones explícitos seguía en español aunque la interfaz estuviera en otro
  idioma. Ahora salen de `tr("common.cancel")`/`tr("common.ok")` y la
  aceptación se decide por índice de botón, no por texto, para que
  `pm_confirm()` siga funcionando en los catorce idiomas. Es un bug
  reproducible de i18n: no cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 (aplicación y reinicio automáticos, código remoto) y Q-047
  (motores y formatos) siguen pendientes de la decisión del propietario y no se
  autoaprueban.

- **Ciclo 210 (2026-12-10).** Sin preguntas nuevas pendientes ni
  autoaprobaciones. Se corrige **R-8a4f2c61**, hallado en una auditoría del
  aviso de parches (sin reporte externo): después de aplicar un parche con
  «Actualizar desde el portal» en un clon, la consulta siguiente volvía a
  anunciar el mismo parche porque `patch_watch._check_commit()` comparaba sólo
  `HEAD` y la vía web no lo mueve. Ahora también mira el marcador
  `applied_commit`. Es un bug reproducible del aviso de actualizaciones: no
  cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 (aplicación y reinicio automáticos, código remoto) y Q-047
  (motores y formatos) siguen pendientes de la decisión del propietario y no se
  autoaprueban.

- **Ciclo 208 (2026-12-09).** Sin preguntas nuevas pendientes ni
  autoaprobaciones. Se corrige **R-2f4b8c61**, hallado en una auditoría de
  textos fijos (sin reporte externo): el título del selector de carpeta del
  asistente de proyecto y el mensaje de «entorno lento» del diálogo de progreso
  se escribían en español aunque la interfaz estuviera en otro idioma. Es un bug
  reproducible de i18n: no cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 (aplicación y reinicio automáticos, código remoto) y Q-047
  (motores y formatos) siguen pendientes de la decisión del propietario y no se
  autoaprueban.

- **Ciclo 207 (2026-12-09).** Sin preguntas nuevas pendientes ni
  autoaprobaciones. Se corrige **R-6c1f9a52**, hallado en una auditoría de la
  tarjeta de notificaciones (sin reporte externo; contexto del issue #136):
  expandir un aviso con un mensaje muy largo estiraba la tarjeta sin límite y la
  sacaba por arriba de la pantalla, con el texto y los botones inalcanzables;
  además, la animación de entrada devolvía la tarjeta a la altura corta si se
  expandía recién aparecida. Es un bug reproducible de la UI de notificaciones:
  no cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 (aplicación y reinicio automáticos, código remoto) y Q-047
  (motores y formatos) siguen pendientes de la decisión del propietario y no se
  autoaprueban.

- **Ciclo 206 (2026-12-09).** Sin preguntas nuevas pendientes ni
  autoaprobaciones. Se corrige **R-3b7c1d94**, hallado en una auditoría de la
  bandeja de notificaciones (sin reporte externo): un aviso de progreso de
  PushBox que quedaba encolado por falta de hueco reaparecía ya terminado, con
  marquesina y sin botón de cierre, y se quedaba en pantalla para siempre. Es
  un bug reproducible de la UI de notificaciones: no cambia el motor, el
  formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres
  ni el método de compilación. Q-046 (aplicación y reinicio automáticos, código
  remoto) y Q-047 (motores y formatos) siguen pendientes de la decisión del
  propietario y no se autoaprueban.

- **Ciclo 205 (2026-12-09).** Sin preguntas nuevas pendientes ni
  autoaprobaciones. Se corrige **R-1e6b4c92**, hallado en una auditoría del
  arranque diferido (sin reporte externo): `scripts/capture_screenshots.py`
  generaba las capturas 2–5 en blanco porque cambiaba el índice del stack sin
  construir la página, y `switch_page()` no movía la selección del sidebar en
  los cambios hechos por código (CLI/IPC). Es un bug reproducible de la
  herramienta de documentación y de la sincronización del sidebar: no cambia el
  motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley
  de nombres ni el método de compilación. Q-046 (aplicación y reinicio
  automáticos, código remoto) y Q-047 (motores y formatos) siguen pendientes de
  la decisión del propietario y no se autoaprueban.

- **Ciclo 204 (2026-12-09).** Sin preguntas nuevas pendientes ni
  autoaprobaciones. Se corrige **R-9a3c5e71**, hallado en la auditoría
  diferencial del empaquetado contra `git check-ignore` (sin reporte externo):
  la consulta directa y el paquete se separaban de git en las negaciones dentro
  de una carpeta ignorada, los espacios iniciales y finales del `.gitignore`,
  los segmentos `***`, las clases `[^…]` y los componentes `.` o vacíos. Es un
  bug reproducible del empaquetador: no cambia el motor, el formato `.iflapp`,
  la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 (aplicación y reinicio automáticos, código remoto) y Q-047
  (motores y formatos) siguen pendientes de la decisión del propietario y no se
  autoaprueban.

- **Ciclo 203 (2026-12-09).** Sin preguntas nuevas pendientes ni
  autoaprobaciones. Se corrige **R-4e8b1d63**, hallado en la auditoría
  diferencial del empaquetado contra `git check-ignore` (sin reporte externo):
  un patrón sin barra que casa con una carpeta (`build`, `docs`, `tmpcache*`)
  excluía la carpeta al empaquetar, pero la consulta directa de exclusiones
  decía que su contenido no estaba excluido. Ahora el patrón casa también con
  las carpetas antecesoras y la consulta coincide con git y con el paquete. Es
  un bug reproducible del empaquetador: no cambia el motor, el formato
  `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el
  método de compilación. Q-046 (aplicación y reinicio automáticos, código
  remoto) y Q-047 (motores y formatos) siguen pendientes de la decisión del
  propietario y no se autoaprueban.

- **Ciclo 202 (2026-12-09).** Sin preguntas nuevas pendientes ni
  autoaprobaciones. Se corrige **R-2f7d4a16**, hallado en una auditoría
  diferencial del empaquetado contra `git check-ignore` (sin reporte externo):
  la consulta directa de exclusiones descartaba los patrones con `/` final
  cuando juzgaba un archivo (`is_dir=False`), así que decía que
  `logs/trace.txt` no estaba excluido aunque git lo ignora y el empaquetado sí
  lo excluye. Ahora el patrón casa con las carpetas antecesoras y la consulta
  coincide con git y con el paquete. Es un bug reproducible del empaquetador: no
  cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 (aplicación y reinicio automáticos, código remoto) y Q-047
  (motores y formatos) siguen pendientes de la decisión del propietario y no se
  autoaprueban.

- **Ciclo 201 (2026-12-09).** Sin preguntas nuevas pendientes ni
  autoaprobaciones. Se corrige **R-5a1c7e93**, hallado en una auditoría
  diferencial del empaquetado contra `git check-ignore` (sin reporte externo):
  los patrones del `.gitignore` con un carácter escapado (`a\ b.txt`,
  `foo\[1\].txt`) no excluían el archivo correspondiente porque la barra
  invertida se reescribía como `/` y `fnmatch` no entiende los escapes de git.
  Es un bug reproducible del empaquetador: no cambia el motor, el formato
  `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el
  método de compilación. Q-046 (aplicación y reinicio automáticos, código
  remoto) y Q-047 (motores y formatos) siguen pendientes de la decisión del
  propietario y no se autoaprueban.

- **Ciclo 200 (2026-12-09).** Sin preguntas nuevas pendientes ni
  autoaprobaciones. Se corrige **R-8d5b2e47** (issue #133): un patrón de
  carpeta del `.gitignore` (`logs/`) excluía también un archivo homónimo
  (`sub/logs`), porque el `/` final se descartaba antes de comparar. Ahora el
  `/` final se conserva y el patrón sólo se aplica a directorios. Es un bug
  reproducible del empaquetador: no cambia el motor, el formato `.iflapp`, la
  API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 (aplicación y reinicio automáticos, código remoto) y Q-047
  (motores y formatos) siguen pendientes de la decisión del propietario y no se
  autoaprueban.

- **Ciclo 199 (2026-12-09).** Sin preguntas nuevas pendientes ni
  autoaprobaciones. Se corrige **R-6f4a9c12** (issue #133): los comodines del
  `.gitignore` se comparan por segmentos como en git (`*` no cruza `/` y `**`
  casa cero o más carpetas), así que el paquete conserva
  `assets/img/icons/b.png` con `assets/img/*.png` y excluye `foo/b.txt` con
  `foo/**/b.txt`. Es un bug reproducible del empaquetador: no cambia el motor,
  el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
  nombres ni el método de compilación. Q-046 (aplicación y reinicio
  automáticos, código remoto) y Q-047 (motores y formatos) siguen pendientes de
  la decisión del propietario y no se autoaprueban.

- **Ciclo 198 (2026-12-09).** Sin preguntas nuevas pendientes ni
  autoaprobaciones. Se corrige **R-3c9d7f20** (issue #133): el empaquetado
  respeta los `.gitignore` anidados con ámbito por carpeta, como git, así que
  un archivo excluido en una subcarpeta ya no viaja dentro del `.iflapp`. Es un
  bug reproducible del empaquetador: no cambia el motor, el formato `.iflapp`,
  la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 (aplicación y reinicio automáticos, código remoto) y Q-047
  (motores y formatos) siguen pendientes de la decisión del propietario y no se
  autoaprueban.

- **Ciclo 197 (2026-12-09).** Sin preguntas nuevas pendientes. Se implementa la
  parte que faltaba de **R-8c2f5a17** (issue #132, `[auto-owner-proxy]`): cuando
  el build detecta que no hay conexión (`getaddrinfo`, `errno 11001`/`101`, red
  inalcanzable…), guarda `network_mode = metered` para que las compilaciones
  siguientes usen las dependencias locales sin reintentar `pip`, y lo explica en
  el registro del build. El propietario lo pidió literalmente en el reporte
  («que en cambio, cambie al modo de red de uso medido para usar las
  dependencias locales»). Se autoaprueba porque no toca credenciales, CI,
  permisos, datos de usuarios ni secretos; no es destructivo; es reversible en
  Configuración → Red; y pasa la suite y `pyflakes` (commit `4284237`). No toca
  el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
  nombres ni el método de compilación. Q-046 (aplicación y reinicio automáticos,
  código remoto) y Q-047 (motores y formatos) siguen pendientes de la decisión
  del propietario y no se autoaprueban.

- **Ciclo 196 (2026-12-08).** Sin preguntas nuevas ni autoaprobaciones. Se
  implementa la mejora **P-0141** (issue #138): la ficha del proyecto traduce
  su título, la cabecera de scripts, la insignia de app instalada y los valores
  de reserva de publisher/categoría con cinco claves nuevas
  (`manager.title_app`, `manager.title_project`, `manager.scripts`,
  `manager.installed`, `common.unknown`) curadas en los doce idiomas no
  ingleses. No es un cambio de engine: no toca el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 (aplicación y reinicio automáticos, código remoto) y Q-047
  (motores y formatos) siguen pendientes de la decisión del propietario y no se
  autoaprueban.

- **Ciclo 195 (2026-12-08).** Sin preguntas nuevas ni autoaprobaciones. Se
  implementa la vía que faltaba de **Q-041** (issue #104, ya aprobado con
  etiqueta `approved` y la nota «hazlo inteligente»): la actualización por
  **portal web** para copias sin git. `lib/self_update.py` gana
  `download_commit_archive()`, `web_plan()` y `apply_from_web()`: descarga el
  archivo del commit con un `GET` anónimo a la URL fija del repositorio,
  valida el SHA, rechaza archivos de otro commit, extrae con
  `lib/safe_zip.safe_extract_zip`, aplica por diferencias con el respaldo
  reversible de `update_supervisor` y registra el SHA-256 del archivo en
  `data/update_report.json`. Se apaga con `PM_SELF_UPDATE=0`, se salta en modo
  red «uso medido», no toca una instalación congelada y nunca reinicia sola.
  La tarjeta Actualizaciones gana el botón «Actualizar desde el portal» con sus
  tres claves en los catorce catálogos. Es una parte ya aprobada del motor de
  actualización, no un cambio nuevo: no toca el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 (aplicación y reinicio automáticos, código remoto) y Q-047
  (motores y formatos) siguen pendientes de la decisión del propietario y no se
  autoaprueban.

- **Ciclo 193 (2026-12-08).** Sin preguntas nuevas. Se implementa una parte de
  **Q-011** (issue #95, ya aprobado con etiqueta `approved`): el arrastre manual
  de la titlebar aplica por fin `snap_geometry()` —maximizar al soltar arriba y
  media pantalla en los laterales—, que estaba calculado y probado pero no
  cableado (R-4e9a1c73). Es comportamiento de ventana ya aprobado, no un cambio
  nuevo de motor: no toca el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 (aplicación y reinicio automáticos, código remoto) y Q-047
  (motores y formatos) siguen pendientes de la decisión del propietario y no se
  autoaprueban.

- **Ciclo 192 (2026-12-08).** Sin preguntas nuevas ni autoaprobaciones. La
  corrección R-7a4c9e21 (issue #136) hace que la bandeja de notificaciones se
  coloque con `availableGeometry()` y respete el origen del área útil, así que
  el contador y el pie de la tarjeta dejan de quedar bajo la barra de tareas de
  Windows. Es un bug de la interfaz de notificaciones: no cambia el motor, el
  formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres
  ni el método de compilación. Q-046 (aplicación y reinicio automáticos, código
  remoto) y Q-047 (motores y formatos) siguen pendientes de la decisión del
  propietario y no se autoaprueban.

- **Ciclo 191 (2026-12-08).** Sin preguntas nuevas ni autoaprobaciones. La
  corrección R-9e4b1d72 (issue #88) acota el recorrido del contexto de AIDE:
  `collect_project_context()` deja de materializar `sorted(root.rglob("*"))` y
  pasa a un recorrido en anchura que se detiene al reunir los doce ficheros,
  poda los directorios generados y no sigue enlaces simbólicos. Antes el
  asistente recibía `__pycache__` en vez del código y un árbol grande retrasaba
  el envío. Es un bug de la extensión AIDE: no cambia el motor, el formato
  `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el
  método de compilación. Q-046 (aplicación y reinicio automáticos, código
  remoto) y Q-047 (motores y formatos) siguen pendientes de la decisión del
  propietario y no se autoaprueban.

- **Ciclo 190 (2026-12-08).** Sin preguntas nuevas ni autoaprobaciones. La
  corrección R-3b7e1c58 (contexto del issue #133) alinea la ayuda de los 14
  catálogos y la nota de `--list-engines` con el artefacto real del build:
  `.iflapp` con el binario blindado dentro y `.run` opcional. Es un bug de
  documentación e i18n; los contenedores
  `.blindkpkg`/`.flatkpkg` siguen siendo el formato declarado de los motores y
  no se tocan. Q-046 (aplicación y reinicio automáticos, código remoto) y Q-047
  (motores y formatos) siguen pendientes de la decisión del propietario y no se
  autoaprueban.

- **Ciclo 189 (2026-12-08).** Sin preguntas nuevas ni autoaprobaciones. La
  corrección R-5c8e2a91 (issue #133) hace que el backend PyInstaller convierta
  el icono dentro del directorio de compilación en vez de escribir
  `app/app-icon.png` en el proyecto. Es un bug de empaquetado reproducible, no
  cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 (aplicación y reinicio automáticos) y Q-047 (motores y
  formatos) siguen pendientes de la decisión del propietario.

- **Ciclo 187 (2026-12-08).** Sin preguntas nuevas ni autoaprobaciones. La
  corrección R-6b2d4f81 (issue #133) hace que el empaquetado respete las
  negaciones `!patrón` y el ancla `/patrón` del `.gitignore`. Es un bug de
  selección de archivos del paquete, no cambia el motor, el formato `.iflapp`,
  la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. El ciclo 186 (R-3f8a6c21, apilado de notificaciones) tampoco
  introdujo preguntas. Q-046 (aplicación y reinicio automáticos: descarga y
  ejecución de código remoto) y Q-047 (motores y formatos) siguen pendientes de
  la decisión del propietario.

- **Ciclo 185 (2026-12-07).** Sin preguntas nuevas ni autoaprobaciones. La
  corrección R-8f3c2a64 (issue #133) deja de escribir `app/app-icon.png` en el
  proyecto durante el build: la conversión para el compilador va a un
  directorio temporal y el PNG del paquete Linux se genera sobre la copia
  empaquetada. Es un bug de empaquetado reproducible, no cambia el motor, el
  formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres
  ni el método de compilación. Q-046 (aplicación y reinicio automáticos) y
  Q-047 (motores y formatos) siguen pendientes de la decisión del propietario.

- **Ciclo 184 (2026-12-07).** Sin preguntas nuevas ni autoaprobaciones. La
  corrección R-9c4e7b21 (versión de la aplicación) es un bug normal:
  `get_app_version()` deja de leer `details.xml` desde el directorio de trabajo
  y lo busca junto al módulo/ejecutable, con el CWD como último respaldo. No
  cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 (aplicación y reinicio automáticos) y Q-047 (motores y
  formatos) siguen pendientes de la decisión del propietario.

- **Ciclo 183 (2026-12-07).** Sin preguntas nuevas ni autoaprobaciones. La
  mejora P-0137 (issue #136) evita consultar el estado del clon dos veces por
  aviso y en cada tick repetido del modo en vivo. Es rendimiento de interfaz:
  no cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 (aplicación y reinicio automáticos) y Q-047 (motores y
  formatos) siguen pendientes de la decisión del propietario.

- **Ciclo 182 (2026-12-07).** Sin preguntas nuevas ni autoaprobaciones. El aviso
  automático de un parche por git (issue #136) gana la acción «Actualizar
  ahora», que reutiliza el flujo ya aprobado de confirmación y aplicación
  (Q-041). No cambia el motor, el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación, y no aplica ni reinicia nada sin la confirmación del usuario.
  Q-046 (aplicación y reinicio automáticos) y Q-047 (motores y formatos)
  siguen pendientes de la decisión del propietario.

- **Ciclo 181 (2026-12-07).** Sin preguntas nuevas ni autoaprobaciones. La
  corrección de R-4d9e2a71 (issue #133) hace que la limpieza del build sólo
  borre los artefactos creados por la compilación y conserve los archivos que ya
  existían en `build/`/`dist/`. Es un bug destructivo reproducible, no cambia
  el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de
  nombres ni el método de compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 180 (2026-12-07).** Sin preguntas nuevas ni autoaprobaciones. La
  mejora de arranque de los issues #130/#131/#134 recuerda la familia
  tipográfica entre arranques para no enumerar `QFontDatabase.families()` cada
  vez. Es rendimiento de interfaz: no cambia el motor, el formato `.iflapp`, la
  ley de nombres ni el método de compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 179 (2026-12-07).** Sin preguntas nuevas ni autoaprobaciones. R-4d9e2a71
  (issue #133) corrige tres bugs de empaquetado —coincidencia de `.gitignore`
  por ruta relativa, scripts auxiliares que no deben compilarse y
  `iflapp_format.py` en el paquete— sin cambiar el formato `.iflapp`, la API
  `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
  compilación. Q-046 y Q-047 siguen pendientes.

- **Ciclo 178 (2026-12-06).** Sin autoaprobaciones. R-4c8d2f61 (issue #136),
  R-7a1e5c93 (issue #135) y R-2f9b6d47 (issue #132) son bugs normales de UI y
  de diagnóstico: no cambian el motor, el formato `.iflapp`, la ley de nombres
  ni el método de compilación. La petición de actualización automática del
  issue #136 queda como Q-046 y la reescritura de motores y formatos del issue
  #133 como Q-047.

- **Ciclo 177 (2026-12-06).** Sin preguntas nuevas. La corrección R-7f2c4a91
  (payload del CLI en el diálogo de creación, issue #129) es un bug normal:
  normaliza la entrada del diálogo y deja de forzar `Knosthalij`, pero no cambia
  el formato `.iflapp`, la ley de nombres ni el método de compilación. No
  requiere confirmación.

- **Ciclo 176 (2026-12-06).** Sin preguntas nuevas. La corrección R-3b7d1f9a
  (alias históricos de plataforma en el build, issue #128) es un bug normal:
  normaliza `Windows`/`Linux`/`Multi` a la forma canónica que ya aplicaba el
  resto de la aplicación. No cambia el formato `.iflapp`, la ley de nombres ni
  el método de compilación. No requiere confirmación.
- **Ciclo 175 (2026-12-06).** Sin preguntas nuevas. La corrección R-c10d7dbd
  (publisher con capitalización en la página Crear, issue #127) es un bug
  normal: no toca el motor, el formato `.iflapp`, la ley de nombres ni el
  método de compilación. No requiere confirmación.
- **Ciclo 174 (2026-12-06).** Sin preguntas nuevas. La corrección R-5d8b3a26
  (publisher con capitalización en `version.res` y en la ficha, issue #126) es
  un bug normal: no toca el motor, el formato `.iflapp`, la ley de nombres ni
  el método de compilación. No requiere confirmación.
- **Migración a issues (ciclo 160, issue #109).** El historial de aprobaciones
  anterior se conserva en el issue #109 y en `CHANGELOG.md`. Desde entonces la
  aprobación de los cambios de engine se anota en el issue correspondiente con
  `[x] SÍ` o `[x] AUTO (owner-proxy)` + `[auto-owner-proxy]`.
