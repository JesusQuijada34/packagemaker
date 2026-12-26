# Cola de trabajo — PackageMaker

Última revisión: 2026-12-26 (ciclo 379).

El ciclo 379 corrigió R-3a4d9f61 (`data/patch_state.json` y
`data/update_report.json` se leían con `json.loads(...read_text(encoding="utf-8"))`:
guardados como «Unicode» (UTF-16) o como «UTF-8 con BOM» se trataban como vacíos,
y como `patch_watch.write_state()` mezcla sobre `read_state()`, el siguiente
guardado borraba `applied_commit` y `last_check`, así que una instalación sin
`.git` volvía a ofrecer un parche ya aplicado y reiniciaba el intervalo de
consulta; ahora los dos usan `read_json_tolerant()`; issue #202, hallazgo de la
auditoría interna de los almacenes `data/`). Corregido, probado y publicado; el
detalle vive en `CHANGELOG.md`, en `docs/bugs_en_observacion.md` y en el issue.
No había reportes nuevos: siguen bloqueados #86, #87, #88 y el
`WIN32: ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo del
reporte, y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del propietario.

El ciclo 378 corrigió R-2f8d5a34 (`pmCodeEditor.find_flarm_project()` no
encontraba un proyecto si su `package_config.json` estaba guardado como
«Unicode» (UTF-16) o como «UTF-8 con BOM»: los dos lectores usaban
`open(..., encoding="utf-8")` + `json.load`, y el `JSONDecodeError` del BOM o el
`UnicodeDecodeError` de UTF-16 caían en el `except (OSError, ValueError)`, así
que el proyecto se descartaba en silencio; ahora usan `read_json_tolerant()`;
issue #201, hallazgo de la auditoría interna de la búsqueda de proyectos del
editor). Corregido, probado y publicado; el detalle vive en `CHANGELOG.md`, en
`docs/bugs_en_observacion.md` y en el issue. No había reportes nuevos: siguen
bloqueados #86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133, #131/#134
esperan perfilado en el equipo del reporte, y Q-046, Q-047 y Q-048 siguen
pendientes de la decisión del propietario.

El ciclo 377 corrigió R-3e9a7c15 (el editor de código abría los archivos del
usuario como UTF-8: un `.py` guardado como «UTF-8 con BOM» se cargaba con
`\ufeff` delante y `check_syntax` marcaba un error de sintaxis falso en la línea
1 aunque el archivo fuera válido, y un archivo en «Unicode» (UTF-16) ni abría;
`EditorWindow.open_file` y los dos lectores de `DiffDialog` usan ahora el helper
`_read_user_text()`, que decodifica con la codificación real y normaliza los
saltos de línea como el modo texto de `open()`; issue #200, hallazgo de la
auditoría interna del editor). Corregido, probado y publicado; el detalle vive
en `CHANGELOG.md`, en `docs/bugs_en_observacion.md` y en el issue. No había
reportes nuevos: siguen bloqueados #86, #87, #88 y el `WIN32: ACCESO DENEGADO`
de #133, #131/#134 esperan perfilado en el equipo del reporte, y Q-046, Q-047 y
Q-048 siguen pendientes de la decisión del propietario.

El ciclo 376 corrigió R-7b3e9d14 (los catálogos `lang/*.json` —documentos de
texto que edita una persona— se leían siempre como UTF-8: guardado como
«Unicode» (UTF-16) o como «UTF-8 con BOM», el catálogo se descartaba entero y
toda la interfaz, el CLI y la TUI mostraban la clave cruda
(`sidebar.create_project`), y en `lib/live_i18n.py` el `UnicodeDecodeError`
—que es `ValueError`, no `JSONDecodeError`— escapaba desde `_canonical_keys()`
y abortaba la retraducción en vivo al cambiar de idioma; ahora `_load_lang_file`
y los cuatro lectores de `live_i18n` usan `read_json_tolerant()`; issue #199,
hallazgo de la auditoría interna de los catálogos de idioma). Corregido, probado
y publicado; el detalle vive en `CHANGELOG.md`, en
`docs/bugs_en_observacion.md` y en el issue. En el mismo ciclo se cerró el issue
#198 (R-5e9d1c42) tras verificar su corrección en `main`. No había reportes
nuevos: siguen bloqueados #86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133,
#131/#134 esperan perfilado en el equipo del reporte, y Q-046, Q-047 y Q-048
siguen pendientes de la decisión del propietario.

El ciclo 375 corrigió R-5e9d1c42 (el `details.xml` que describe la **propia
instalación** —no el de un proyecto— se leía por los bytes en tres sitios:
`lib/cliHandler.py` lo leía en el nivel de módulo para `__version__` con
`open(..., encoding="utf-8")` + `ET.parse`, `lib/app_version.py` con
`ET.parse` y `lib/pm_data.py::_detect_app_version` igual; guardado como
«Unicode» (UTF-16) el `UnicodeDecodeError` —que es `ValueError`, no `OSError`—
no tenía `except` al importar `lib.cliHandler`, así que **la aplicación no
arrancaba**: cualquier invocación, la GUI incluida, moría antes de leer los
argumentos; además la GUI/TUI mostraban la versión como `Not available` /
`desconocida` y `data/pm.data` guardaba `readonly.app_version = "0.0.0"`; ahora
los tres usan `read_xml_tolerant()`, `_read_details_version()` devuelve `""` en
vez de reventar y `scripts/ci_build.py` —que empaqueta la aplicación en el
release— lee con el mismo helper; issue #198, hallazgo de la auditoría interna
de los metadatos de la instalación). Corregido, probado y publicado; el detalle
vive en `CHANGELOG.md`, en `docs/bugs_en_observacion.md` y en el issue. En el mismo
ciclo no había reportes nuevos: siguen bloqueados #86, #87, #88 y el
`WIN32: ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo del
reporte (el arranque medido aquí con `PM_STARTUP_PROFILE=1` es de 0.18 s, sin
tirones), y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del
propietario.

El ciclo 374 corrigió R-4d9f7a23 (el documento `.mexf` —YAML v1 e JSON
histórico— se leía con `read_text(encoding="utf-8-sig")`, que acepta el BOM de
UTF-8 pero no «Unicode» (UTF-16): guardado así, un `.mexf` válido no se
instalaba —«El documento .mexf no está en UTF-8»—, la vista previa del
instalador no mostraba nombre ni versión, `--compile-mexf` rechazaba el
proyecto, `--shell-plan` y `--debug-mexf` no lo cargaban y el editor ni abría el
archivo; ahora `parse_mexf()`, `detect_mexf_format()`, la vista previa y el
cargador del editor usan `read_text_tolerant()`; issue #197, hallazgo de la
auditoría interna de los documentos `.mexf`). Corregido, probado y publicado; el
detalle vive en `CHANGELOG.md`, en `docs/bugs_en_observacion.md` y en el issue.
En el mismo ciclo no había reportes nuevos: siguen bloqueados #86, #87, #88 y el
`WIN32: ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo del
reporte, y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del
propietario.

El ciclo 373 corrigió R-5a8d3e72 (el `details.xml` de un proyecto se leía con
`ET.parse` en todos sus consumidores —build, `locate_project`, IDE de Proyectos,
dashboard, TUI, MoonFix, compilador `.mexf` y actualizador—: guardado como
«Unicode» (UTF-16) conserva la declaración `encoding="utf-8"` de la plantilla y
expat abortaba con «encoding specified in the XML declaration is incorrect», así
que el build se detenía, la identidad aparecía como `Unknown`, MoonFix lo
marcaba como corrupto, el proyecto no se reconocía por sus metadatos, el `.mexf`
no compilaba y el actualizador no leía la versión; ahora todos usan
`read_xml_tolerant()`, que decodifica con la codificación real del archivo y
analiza el texto; issue #196, hallazgo de la auditoría interna de los metadatos
de proyecto). Corregido, probado y publicado; el detalle vive en `CHANGELOG.md`,
en `docs/bugs_en_observacion.md` y en el issue. En el mismo ciclo no había
reportes nuevos: siguen bloqueados #86, #87, #88 y el `WIN32: ACCESO DENEGADO`
de #133, #131/#134 esperan perfilado en el equipo del reporte, y Q-046, Q-047 y
Q-048 siguen pendientes de la decisión del propietario.

El ciclo 372 corrigió R-3c7f9a24 (el `config/project_config.json` que guarda el
editor elegido en «Abrir con» se leía siempre como UTF-8: guardado como
«UTF-8 con BOM» el `JSONDecodeError` del BOM y en UTF-16 el
`UnicodeDecodeError` caían en el `except Exception` que devuelve `{}`, así que
el diálogo olvidaba el editor de todos los proyectos y el siguiente guardado
reescribía el archivo sin las preferencias anteriores; ahora se lee con
`read_json_tolerant()`; issue #194, hallazgo de la auditoría interna de la
configuración local del diálogo) y R-7d4c1a85 (el `config/settings.json` de la
aplicación —editor predeterminado y `BASE_DIR`— se leía con
`read_text(encoding="utf-8")` capturando sólo `JSONDecodeError`/`OSError`: con
BOM se tragaba como `{}` y el guardado dejaba el archivo sólo con
`default_editor`, y en UTF-16 el `UnicodeDecodeError` escapaba y «Abrir con» ni
abría; ahora un `_load_settings()` usa `read_json_tolerant()` y la escritura va
por `write_json_atomic()`; issue #195, hallazgo de la auditoría interna de la
configuración de editores). Los dos corregidos, probados y publicados; el
detalle vive en `CHANGELOG.md`, en `docs/bugs_en_observacion.md` y en cada
issue. En el mismo ciclo no había reportes nuevos: siguen bloqueados #86, #87,
#88 y el `WIN32: ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el
equipo del reporte, y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del
propietario.

El ciclo 371 corrigió R-2b7e4c18 (un `.ipm-assetpck` de MoonFix con
`metadata.json` guardado como «Unicode» (UTF-16) o como «UTF-8 con BOM» se
rechazaba con «Error de Pack» y no aplicaba ningún recurso, aunque el pack y sus
imágenes fueran correctos: el `JSONDecodeError` del BOM y el
`UnicodeDecodeError` de UTF-16 caían en el diálogo de error; en Windows
PowerShell escribe UTF-16 por omisión y el Bloc de notas añade BOM, así que es
el caso normal de un pack hecho allí; ahora `metadata.json` se lee con
`read_json_tolerant()`; issue #193, hallazgo de la auditoría interna de los
packs de recursos). Corregido, probado y publicado; el detalle vive en
`CHANGELOG.md`, en `docs/bugs_en_observacion.md` y en el issue. En el mismo
ciclo no había reportes nuevos: siguen bloqueados #86, #87, #88 y el
`WIN32: ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo del
reporte, y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del propietario.

El ciclo 370 corrigió R-4a8d2e93 (el `config/settings.json` del proyecto —el que
declara `build.scripts` y guarda las claves propias del autor— se leía siempre
como «UTF-8 con BOM» en sus cuatro consumidores: guardado como «Unicode»
(UTF-16) el build se detenía con un error de códec aunque el JSON fuera válido,
el panel «IDE de Proyectos» compilaba todos los `.py` de la raíz, MoonFix lo
reconstruía desde la plantilla y guardar la inyección del `.env` dejaba el
archivo en `{"environment": …}`, perdiendo el resto de la configuración; ahora
los cuatro lectores usan `read_json_tolerant()` y la inyección del `.env` ya no
sobrescribe un archivo ilegible; issue #192, hallazgo de la auditoría interna de
la configuración de proyecto). Corregido, probado y publicado; el detalle vive
en `CHANGELOG.md`, en `docs/bugs_en_observacion.md` y en el issue.

El ciclo 369 corrigió R-8c3a7f12 (los manifiestos de extensión del sidebar
—`lib/addons/`, `addons/` y `data/addons/`— se leían siempre como UTF-8:
guardado como «Unicode» (UTF-16) el `UnicodeDecodeError` —que no es `OSError`—
dejaba la instalación sin mensaje porque la interfaz sólo captura `AddonError`,
y un addon ya instalado desaparecía del sidebar con un error de códec en
`Addon.skipped`; la copia instalada de un manifiesto «UTF-8 con BOM» conservaba
el BOM; ahora los dos lectores usan `read_text_tolerant()`; issue #191, hallazgo
de la auditoría interna de las extensiones del sidebar). Corregido, probado y
publicado; el detalle vive en `CHANGELOG.md`, en
`docs/bugs_en_observacion.md` y en el issue. En el mismo ciclo se cerró el issue
#190 (R-9a7d3e61) tras verificar su corrección en `main`.

El ciclo 368 corrigió R-9a7d3e61 (el empaquetado leía el `.gitignore` con
`read_text(encoding="utf-8")`: guardado como «UTF-8 con BOM» el primer patrón
quedaba con `\ufeff` delante y no excluía nada, y en UTF-16 el
`UnicodeDecodeError` descartaba todos los patrones, así que el paquete se
llevaba archivos y carpetas que el usuario había excluido; también los
`.gitignore` anidados; ahora usa `read_text_tolerant()`; issue #190, hallazgo de
la auditoría interna de la selección de archivos del paquete). Corregido,
probado y publicado; el detalle vive en `CHANGELOG.md`, en
`docs/bugs_en_observacion.md` y en el issue.

El ciclo 367 corrigió R-5f2a7b91 (los ajustes locales del IDE
—`data/pmCodeEditor/editor_config.json` y el `config.json` de los Pythons
portables— se leían siempre como UTF-8: un archivo guardado como «UTF-8 con
BOM» o en UTF-16 hacía que el panel «IDE de Proyectos» abortara con
`UnicodeDecodeError` —que no es `OSError`—, que guardar los ajustes del editor
fallara y que el gestor de Python portable perdiera sus instalaciones; con BOM
el contenido se descartaba y el siguiente guardado lo sobrescribía; ahora los
cuatro lectores usan `read_json_tolerant()`; issue #189, hallazgo de la
auditoría interna de los almacenes locales del IDE). Corregido, probado y
publicado; el detalle vive en `CHANGELOG.md`, en
`docs/bugs_en_observacion.md` y en el issue.

El ciclo 366 corrigió R-4b8e1d37 (un `details.xml` guardado como «UTF-8 con
BOM» o en UTF-16 rompía MoonFix: `read_text(encoding="utf-8")` lanzaba
`UnicodeDecodeError` —que no es `OSError`— y la reparación abortaba justo en el
archivo que reconstruye, mientras `ET.parse(path)` lo rechazaba por la
declaración `encoding="utf-8"` y se perdían descripción, año, marca temporal y
etiquetas propias; ahora se lee con `read_text_tolerant()` y se normaliza a
UTF-8 sin BOM; issue #188, hallazgo de la auditoría interna de los metadatos de
proyecto). Corregido, probado y publicado; el detalle vive en `CHANGELOG.md`,
en `docs/bugs_en_observacion.md` y en el issue.

El ciclo 365 corrigió R-8f4d2a71 (el diálogo «Instalar extensiones MEXF» leía el
`.mexf` con `json.load`, así que el formato canónico —YAML v1— abortaba con
`JSONDecodeError` y un documento JSON anunciaba «instaladas» sin escribir nada;
ahora instala la integración de shell real con el mismo instalador que
`--install-mexf-shell`; issue #187, hallazgo de la auditoría interna de la
instalación de extensiones). Corregido, probado y publicado; el detalle vive en
`CHANGELOG.md`, en `docs/bugs_en_observacion.md` y en el issue.

El ciclo 364 corrigió R-7a2c9f53 (el `details.xml` que se fabrica al instalar
una carpeta en Fluthin Apps no escapaba los valores XML —una carpeta `Tom &
Jerry` dejaba el archivo mal formado y el `updater.py` instalado no podía
comprobar actualizaciones— y perdía la marca temporal de la versión, así que el
actualizador ofrecía la misma actualización en cada arranque; el editor `.mexf`
tenía el mismo defecto en `compile_source()`; issue #186, hallazgo de la
auditoría interna de los metadatos de instalación). Corregido, probado y
publicado; el detalle vive en `CHANGELOG.md`, en
`docs/bugs_en_observacion.md` y en el issue.

Los ciclos 349–369 corrigieron R-6b8f1c93, R-3a9f6d21, R-4b7e2a93,
R-9a4c7b28, R-2a7f5c93, R-7c1e5b42, R-4f8c2e91, R-5c7e2b94, R-4e7b9a13,
R-3f9c7a52, R-8c1d4f72, R-5d9b3e71, R-1f7c4a28, R-4d7b1a96, R-6e4c1a92,
R-2e9a7c41, R-3b8e5d14, R-7a2c9f53, R-8f4d2a71, R-4b8e1d37, R-5f2a7b91,
R-9a7d3e61 y R-8c3a7f12 (codificaciones de archivos del usuario, líneas de
`requirements.txt`, plugins de Qt de Nuitka, fusión de `.mexf` y metadatos de
instalación, entre otros). Todos corregidos, probados y publicados; el detalle
vive en `CHANGELOG.md`, en `docs/archive/ciclos_mantenimiento.md` y en el
issue correspondiente.

La fuente de verdad es GitHub Issues; este archivo mantiene sólo el índice de
lo pendiente. El historial de lo cerrado vive en `CHANGELOG.md`, en
`docs/archive/ciclos_mantenimiento.md` y en el issue correspondiente. La
observación posterior se sigue en `docs/bugs_en_observacion.md` y en el issue.

## Bugs abiertos

| ID | Issue | Usuario | Fecha | Prioridad | Descripción | Estado |
|----|-------|---------|-------|-----------|-------------|--------|
| R-7e3a1b95 | #86 | JesusQuijada34 | 2026-11-28 | Alta | Al arrancar, la ventana se oculta primero y luego «salta» el splash. | Bloqueado: falta una captura o grabación del arranque en Windows; la parte reproducible (landing sobre la cortina) se corrigió como R-2c7d9f41. |
| R-6d2a8f31 | #87 | JesusQuijada34 | 2026-12-05 | Media | Con la ventana maximizada, arrastrar la titlebar y la pausa al maximizar o restaurar. | Bloqueado: falta una grabación del gesto en Windows; la parte reproducible (Acerca de sin scroll) se corrigió como R-4a8e2c73. |
| R-9e4b1d72 | #88 | JesusQuijada34 | 2026-12-05 | Alta | AIDE: catálogo de modelos, rechazos repetidos y congelación al enviar. | Parcial: catálogo, omisión de modelos rechazados, cancelación, diagnóstico por categoría y recorrido acotado del contexto del proyecto ya implementados (el contexto adjuntaba `__pycache__` y recorría el árbol entero, ciclo 191; una carpeta de proyecto ilegible ya no deja el envío «pensando» para siempre: el hilo entrega un error en vez de morir en silencio, R-7d4a1e92, ciclo 300; el envío ya no espera sin fin a un catálogo, un arranque del SDK o una sesión que no responden: todos se acotan con el `timeout` y un `TimeoutError` se explica como fallo de conexión, R-6b4d2f18, ciclo 309); si el sistema no puede crear el hilo, la espera recibe un error en vez de quedarse en «Pensando…», y el cliente del SDK se cierra aunque falle su arranque (R-3e5a7c81, ciclo 314); el envío ya no puede esperar diez veces su tiempo límite: los tramos (arranque, catálogo, sesión y envío por modelo) sumaban el `timeout` completo cada uno y con reintentos podían pasar de veinte minutos; ahora comparten un único presupuesto, R-4c1f9e27, ciclo 335); el historial que viaja en cada consulta ya tiene tope, así que una sesión larga no puede mandar 900 KB de conversación y agotar el `timeout` antes de que haya respuesta, R-7f2a9c41, ciclo 348); falta confirmar la congelación en el equipo del reporte. |
| R-4d9e2a71 | #133 | JesusQuijada34 | 2026-12-06 | Alta | Build: un `.gitignore` anidado vaciaba carpetas del paquete, `updater.py`/`iflapp_format.py` se compilaban como apps (dejando `updater_pmboot.py`), el paquete no llevaba el lector que importa el updater, la limpieza borraba `build/`/`dist/` completos aunque tuvieran archivos del usuario, el build inyectaba `app/app-icon.png` en el proyecto, el backend PyInstaller volvía a inyectarlo al compilar desde el IDE y la ayuda prometía un `.blindkpkg` que el build no genera. | Parcial: las partes reproducibles corregidas y probadas en `main` (limpieza segura, ciclo 181; icono del build, ciclo 185; negaciones `!patrón` y anclaje `/patrón` del `.gitignore`, ciclo 187; icono del backend PyInstaller, ciclo 189; ayuda y `--list-engines` alineados con el `.iflapp` real, ciclo 190; `.gitignore` anidados respetados con ámbito por carpeta, R-3c9d7f20, ciclo 198; comodines `*`/`**` con semántica por segmentos como git, R-6f4a9c12, ciclo 199; patrones de carpeta `logs/` que ya no excluyen archivos homónimos, R-8d5b2e47, ciclo 200; el build ya no deja `lib/splash_bootloader.py` ni `lib/__init__.py` en la fuente y no sobrescribe un módulo propio, R-5e9c2a84, ciclo 212; el IDE/CLI ya no compila `iflapp_format.py` ni los demás auxiliares como apps, R-7b2e4c95, ciclo 213, las pruebas previas del build ya no los ejecutan, R-8f3a6d21, ciclo 306, y la carpeta de salida del build ya no puede ser la del proyecto, que era la vía por la que el empaquetado vaciaba y borraba las carpetas del proyecto, R-1c7e4a92, ciclo 307); queda el `WIN32: ACCESO DENEGADO` de Windows pendiente de evidencia (árbol antes/después, log y origen del build); las clases POSIX del `.gitignore` (`[[:alpha:]]`, `[[:digit:]]`…) ya se respetan en la selección del paquete (R-7f3a9c25, ciclo 260) y la carpeta de salida del build se conserva y no se copia dentro del paquete cuando vive dentro del proyecto (R-2d7e4c19, ciclo 308); las copias `*_pmboot.py` que deja un build interrumpido ya no se compilan como apps (R-6b8f1c93, ciclo 349). |
| R-8a3d6f21 | #136 | JesusQuijada34 | 2026-12-06 | Media | Avisos: con la bandeja llena, el mensaje ampliado no aprovechaba el hueco que dejaba un cierre (se quedaba en 56 px de 560 aunque el límite subiera a 358 px). | Parcial: el recorte se vuelve a medir al liberarse espacio (ciclo 299, R-8a3d6f21) y el alto del mensaje se mide con el documento que la etiqueta pinta, así que un token largo ya no se recorta sin botón de ampliar (ciclo 303, R-3b7d1c84). Queda la parte del reporte que es cambio de engine: actualizaciones automáticas con solicitud de reinicio (Q-046, issue #136), pendiente de aprobación. |

## Mejoras pendientes

| ID | Issue | Usuario | Fecha | Prioridad | Descripción | Estado |
|----|-------|---------|-------|-----------|-------------|--------|
| P-0131 | #131 | JesusQuijada34 | 2026-12-06 | Media | Arranque con tirones (4.1 s): «ventana» 4.12 s, «página inicial» 1.32 s, «fuente» 1.21 s, «titlebar» 1.15 s. | Parcial: la familia tipográfica se recuerda entre arranques (ciclo 180) y la página inicial ya se mide por partes, barra y formulario (ciclo 188). Pendiente el perfilado en el equipo del reporte; ya existe la vía para obtenerlo: `PM_STARTUP_PROFILE=1` vuelca todas las fases (ciclo 271). |
| P-0134 | #134 | JesusQuijada34 | 2026-12-06 | Alta | Arranque con tirones (17.5 s): «ventana» 17.51 s, «página inicial» 10.42 s, «fuente» 7.19 s. | Parcial: «fuente» ya no enumera el catálogo (ciclo 180) y la página inicial se mide por partes (ciclo 188); el siguiente reporte dirá si el tiempo está en la barra o en el formulario. Pendiente el perfilado en el equipo del reporte; ya existe la vía para obtenerlo: `PM_STARTUP_PROFILE=1` vuelca todas las fases (ciclo 271). |

## Cambios de engine pendientes

| ID | Issue | Estado |
|----|-------|--------|
| Q-007 | #93 | Aprobado; pendiente de implementación. |
| Q-008 | #94 | Aprobado; pendiente de implementación. |
| Q-011 | #95 | Parcial: el arrastre manual de la titlebar ya aplica el snap (maximizar arriba, media pantalla a los lados) en `main` (ciclo 193, R-4e9a1c73); falta validar el gesto nativo en Windows. |
| Q-013 | #96 | Aprobado; pendiente de implementación. |
| Q-014 | #97 | Aplazado por el propietario en el issue #97: no se implementa hasta que lo reactive. |
| Q-023 | #98 | Aprobado; pendiente de implementación. |
| Q-024 | #99 | Aprobado; pendiente de implementación. |
| Q-025 | #100 | Aprobado; pendiente de implementación. |
| Q-028 | #101 | Aprobado; pendiente de implementación. |
| Q-031 | #102 | Aprobado; pendiente de implementación. |
| Q-037 | #103 | Aprobado; pendiente de implementación. |
| Q-042 | #105 | Requiere aprobación explícita del propietario en el issue. |
| Q-043 | #106 | Requiere aprobación explícita del propietario en el issue. |
| Q-044 | #107 | Requiere aprobación explícita del propietario en el issue. |
| Q-045 | #108 | Requiere aprobación explícita del propietario en el issue. |
| Q-046 | #136 | Requiere aprobación explícita: actualización automática con reinicio (ver `CONFIRM.MD`). |
| Q-047 | #133 | Requiere aprobación explícita: reescritura de motores y formatos `.flatkpkg`/`.blindkpkg` (ver `CONFIRM.MD`). |
