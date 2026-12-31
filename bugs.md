# Cola de trabajo — PackageMaker

Última revisión: 2026-12-31 (ciclo 414).

Este archivo contiene sólo lo pendiente. El historial de los ciclos cerrados
vive en `CHANGELOG.md`, `docs/bugs_en_observacion.md` y el issue
correspondiente; el de los ciclos 349–386 está en
`docs/archive/ciclos_mantenimiento.md`.

El ciclo 414 corrigió un hallazgo de auditoría interna de la desinstalación de
`.asksome` (issue #235, sin reporte externo): la clave `shortcuts` de
`install.json` —un archivo del usuario— se usaba tal cual para borrar archivos,
así que `--uninstall-asksome` y el `removeme.py` autónomo eliminaban cualquier
ruta anotada ahí y no sólo el acceso directo que publicó la instalación
(R-9c4b1e72). Ahora `_is_installed_shortcut()` acepta sólo `<app_id>.desktop` y
`<app_id>.cmd`, y la plantilla del removedor filtra igual con `_owned()`.
Publicado y registrado en `CHANGELOG.md`, con la observación en
`docs/bugs_en_observacion.md`. Siguen bloqueados #86, #87, #88 y el `WIN32:
ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo del reporte
y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del propietario.

El ciclo 413 corrigió un hallazgo de auditoría interna del paso `.mexf` del
build (issue #234, sin reporte externo): `FlangCompiler.run()` llamaba al paso
`.mexf` antes de compilar los `.iflapp`, pero las dos ramas headless de
`lib/cliHandler.py` (`compile_project` y `buildthis`) reproducen los pasos a
mano y se saltaban justo ese, así que el mismo proyecto con `.mexf` dejaba
`.iflapp` y `.asksome` desde la ventana y sólo el `.iflapp` desde el CLI o la TUI
(R-7d5a2c18). Ahora `FlangCompiler.compile_mexf_artifacts()` es la entrada
pública del paso y la llaman las tres vías, y `MexfCompiler.run()` nombra el
artefacto con `_safe_app_segment()`. Publicado y registrado en `CHANGELOG.md`,
con la observación en `docs/bugs_en_observacion.md`. Siguen bloqueados #86, #87,
#88 y el `WIN32: ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el
equipo del reporte y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del
propietario.

El ciclo 412 corrigió dos hallazgos de auditoría interna del compilador `.mexf`
(issue #233, sin reporte externo): `compile_mexf_project()` usaba el `<app>` de
`details.xml` tal cual para el nombre por defecto del artefacto y para el
prefijo del icono, así que un `<app>` con `..` guardaba el `.asksome` fuera del
proyecto y leía el icono de allí (R-4a6c2e71), y un asset con un carácter de
control reventaba `--shell-plan` con `ValueError` en vez de dar un diagnóstico
(R-9b3f5c82). Publicado y registrado en `CHANGELOG.md`, con la observación en
`docs/bugs_en_observacion.md`. Siguen bloqueados #86, #87, #88 y el `WIN32:
ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo del reporte
y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del propietario.

El ciclo 411 corrigió R-6a1c9d38 (auditoría interna del instalador de
`.asksome`, issue #232, sin reporte externo): `install_asksome()` nunca leía el
icono que el artefacto lleva en claro en su cabecera, así que el `.desktop` se
escribía sin `Icon=`, no se publicaba nada en `icons/hicolor` y el menú de
aplicaciones mostraba el icono genérico. Ahora `publish_icon()` lo normaliza a
PNG de 64 px y lo publica, el lanzador declara `Icon=<app_id>` y la
desinstalación (y el `removeme.py` autónomo) retira el PNG. Publicado y
registrado en `CHANGELOG.md`, con la observación en
`docs/bugs_en_observacion.md`. Siguen bloqueados #86, #87, #88 y el `WIN32:
ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo del reporte
y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del propietario.

El ciclo 410 corrigió R-4d8b2e73 (auditoría interna del camino de actualización
por diferencias, issue #231, sin reporte externo): `update_supervisor.apply_tree()` lanzaba
`PermissionError` cuando la carpeta padre del origen no era legible —desde
Python 3.13 `Path.is_dir()` propaga ese error—, así que `updater.py
--apply-update <origen> --target <destino>` con un destino que aún no era
paquete terminaba con el traceback en vez de un `ERROR:` legible, y lo mismo
podía ocurrir en `self_update.apply_from_web()`. Ahora devuelve
`ApplyResult(False, "source_unavailable: …")` y el destino queda intacto.
Publicado y registrado en `CHANGELOG.md`, con la observación en
`docs/bugs_en_observacion.md`. Siguen bloqueados #86, #87, #88 y el `WIN32:
ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo del reporte
y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del propietario.

El ciclo 409 corrigió R-7a3e5c92 (issue #230): un `.mexf` (o cualquier archivo
del usuario que pasa por `read_text_tolerant()`) cuya ruta existía pero no era
un archivo regular —un FIFO, un socket, un dispositivo— dejaba la apertura
bloqueada y `--shell-plan`, `--shell-plan-json`, `--debug-mexf` y
`--install-mexf-shell` se quedaban esperando para siempre. Ahora
`require_regular_file()` mira el tipo con `os.stat` antes de abrir, los lectores
tolerantes fallan rápido con «No es un archivo regular» y los comandos del CLI
terminan con código 1. Publicado y registrado en `CHANGELOG.md`, con la
observación en `docs/bugs_en_observacion.md`. Siguen bloqueados #86, #87, #88 y
el `WIN32: ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo
del reporte y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del
propietario.

El ciclo 408 corrigió R-5e8b3d41 (issue #229): `requirement_name()` no nombraba
un archivo local sin prefijo de ruta (un wheel o sdist suelto en el proyecto,
`PyQt6-6.7.0-…whl` o `wheels/…whl`), así que `_venv_has_pyqt6()` no veía PyQt6 y
Nuitka compilaba sin `--enable-plugin=pyqt6` (misma familia que R-3f9c7a52), y
`merge_requirements()` añadía un requisito duplicado. Ahora cualquier línea cuyo
último segmento termine en un sufijo de archivo conocido se nombra por el
paquete. Publicado y registrado en `CHANGELOG.md`, con la observación en
`docs/bugs_en_observacion.md`. Siguen bloqueados #86, #87, #88 y el `WIN32:
ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo del reporte y
Q-046, Q-047 y Q-048 siguen pendientes de la decisión del propietario.

El ciclo 407 corrigió R-8e5a3d17 (issue #228): la integración de shell resolvía
el `icon` del `.mexf` contra la carpeta del documento, así que en el documento
canónico de un proyecto (`<proyecto>/.mexf/main.mexf`) el icono de
`<proyecto>/app/` no se encontraba, `--install-mexf-shell` no publicaba nada en
`icons/hicolor` y los `.desktop`/el XML de MIME se quedaban con el icono
genérico (o con un `<icon name="app-icon"/>` que ningún tema resuelve). Ahora el
icono se resuelve contra la raíz del proyecto —como las demás rutas del
documento— con la carpeta del `.mexf` como respaldo. Publicado y registrado en
`CHANGELOG.md`, con la observación en `docs/bugs_en_observacion.md`. Siguen
bloqueados #86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133, #131/#134
esperan perfilado en el equipo del reporte y Q-046, Q-047 y Q-048 siguen
pendientes de la decisión del propietario.

El ciclo 406 corrigió R-2f6e4b91 (issue #227): con una ruta que existe pero no
es un archivo normal (un FIFO, un socket, un dispositivo), `--inspect` y
`--verify` se quedaban esperando para siempre, y la ventana (vista previa de
cabecera, miniaturas, «Abrir paquete» y el worker de instalación) se bloqueaba
en `open()`. Ahora los lectores miran el tipo con `os.stat`/`stat.S_ISREG` antes
de abrir, `sniff_format()` devuelve `unknown` y los lectores lanzan
`IflappError`/`AsksomeError` («No es un archivo regular»). Publicado y
registrado en `CHANGELOG.md`, con la observación en
`docs/bugs_en_observacion.md`. Siguen bloqueados #86, #87, #88 y el
`WIN32: ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo del
reporte y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del propietario.

El ciclo 405 corrigió R-6d4a8f31 (issue #226): en un equipo sin PyYAML, el
editor `.mexf` no podía verificar ni compilar el `main.mexf` canónico —el JSON
que escribe el empaquetador—. `lint_source()` devolvía «PyYAML no está
instalado» antes de mirar el texto, y «Compilar» se detenía en la verificación
previa; el CLI y el compilador sí leían ese documento desde el ciclo 403. Ahora
el editor analiza primero con `json.loads` y sólo el YAML real exige PyYAML.
Publicado y registrado en `CHANGELOG.md`, con la observación en
`docs/bugs_en_observacion.md`. Siguen bloqueados #86, #87, #88 y el
`WIN32: ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo del
reporte y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del propietario.

El ciclo 404 corrigió R-6f3d1a84 (issue #225): `updater.py::_require_gui()` sólo
comprobaba que PyQt6 estuviera instalado, así que en una máquina sin pantalla
(SSH, CI, un servidor, WSL sin X) `updater.py --install paquete.iflapp` y
`updater.py` sin argumentos morían con `Aborted` y código 134 —Qt no podía cargar
el complemento de plataforma— sin decir que la operación se puede hacer con
`--silent`, y la instalación no llegaba a ejecutarse. Ahora `_display_available()`
decide y, sin pantalla, el updater sale con código 1 explicando `--silent` (o
`--check`); la plantilla que copia el updater a cada proyecto
(`src/templates/project/updater.py.template`) lleva la misma comprobación.
Publicado y registrado en `CHANGELOG.md`, con la observación en
`docs/bugs_en_observacion.md`. Siguen bloqueados #86, #87, #88 y el
`WIN32: ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo del
reporte y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del propietario.

El ciclo 403 corrigió R-5c9a1f74 (issue #224): en un entorno sin PyYAML, el
`main.mexf` canónico —el JSON que escribe el empaquetador y que viaja dentro de
cada `.asksome`— reventaba con `AttributeError: 'NoneType' object has no
attribute 'safe_load'` en `--shell-plan`, `--install-mexf-shell`,
`--compile-mexf` y `--debug-mexf`. Ahora el documento v1 se analiza con
`json.loads` cuando es JSON y sólo el YAML real exige PyYAML, con el mensaje que
lo explica. Publicado y registrado en `CHANGELOG.md`, con la observación en
`docs/bugs_en_observacion.md`. Siguen bloqueados #86, #87, #88 y el
`WIN32: ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo del
reporte y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del propietario.
El ciclo 402 corrigió R-3e7c9a21 (issue #223): el `updater.py` que viaja con
cada proyecto llamaba a `os.makedirs(target)` fuera de cualquier `try/except` y
calculaba la huella de los archivos cambiados sin capturar `OSError`, así que un
`--target` que era un archivo (o un archivo del origen ilegible) imprimía el
traceback en vez de `ERROR:` y el código 1. Ahora informa del motivo, el destino
queda intacto y un archivo ilegible se trata como cambiado. Publicado y
registrado en `CHANGELOG.md`, con la observación en
`docs/bugs_en_observacion.md`. Siguen bloqueados #86, #87, #88 y el
`WIN32: ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo del
reporte y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del propietario.
El ciclo 401 corrigió R-7b4e1c93 (issue #222): `update_supervisor.apply_tree()`
dejaba escapar `OSError` al crear el respaldo (`data/update-backup`), así que
`updater.py --apply-update` sobre una instalación de sólo lectura o con `data/`
ocupado por un archivo imprimía el traceback en vez de informar, y «Actualizar
ahora» propagaba la excepción a la ventana. Ahora devuelve
`ApplyResult(False, "backup_failed: …")` y el destino queda intacto. Publicado y
registrado en `CHANGELOG.md`, con la observación en
`docs/bugs_en_observacion.md`. Siguen bloqueados #86, #87, #88 y el
`WIN32: ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo del
reporte y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del propietario.
El ciclo 400 corrigió R-4b7f2c68 y R-8c1d3e75 (issue #221): `updater.py
--apply-update` con una carpeta de origen que no era un paquete vaciaba la
aplicación instalada (se llevaba `details.xml`, `autorun` y el resto e
informaba `OK` con código 0), y el `manifest.json` del respaldo no se podía
revertir si estaba guardado como «UTF-8 con BOM» o «Unicode» (UTF-16), ni con
un `changes` que no fuera lista. Ahora el comando rechaza el origen ajeno con
`looks_like_package()` y el manifiesto se lee con la codificación real en la
aplicación y en el updater de cada proyecto. Publicado y registrado en
`CHANGELOG.md`, con la observación en `docs/bugs_en_observacion.md`. Siguen
bloqueados #86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133, #131/#134
esperan perfilado en el equipo del reporte y Q-046, Q-047 y Q-048 siguen
pendientes de la decisión del propietario.
El ciclo 399 corrigió R-6b9e2d47 y R-3d8c5a11 (issue #220): consultar la
cabecera de un `.asksome` cargaba el paquete entero en memoria —67,1 MB de pico
con un artefacto de 64 MB— y el resumen del paquete perdía el autor. Ahora la
cabecera se lee en streaming (5,2 KB de pico) y la identidad incluye `author`.
Publicado y registrado en `CHANGELOG.md`, con la observación en
`docs/bugs_en_observacion.md`. Siguen bloqueados #86, #87, #88 y el
`WIN32: ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo del
reporte y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del propietario.
El ciclo 398 corrigió R-4f7b2e93 (issue #219): los lanzadores que instala un
`.mexf` ejecutaban `packagemaker`, un programa que no existe, así que la
asociación, los `servicemenus` y el acceso directo terminaban con el código 127;
ahora usan la orden real de la aplicación y el lanzador del menú arranca la
aplicación sin `%f`. Publicado y registrado en `CHANGELOG.md`, con la
observación en `docs/bugs_en_observacion.md`.
El ciclo 397 corrigió R-2a7c9d54 (issue #218): el `.desktop` de la integración
de shell entregaba el paquete suelto (`Exec=<app> %f`) y `argparse` lo tomaba
por un subcomando, así que el doble clic en un `.iflapp`/`.asksome` terminaba
con el uso y el código 2; ahora pasa `--open-package %f`, el CLI acepta el
paquete suelto como esa acción y el diálogo «Paquete Abierto» lee los dos
formatos. Publicado y registrado en `CHANGELOG.md`, con la observación en
`docs/bugs_en_observacion.md`. Siguen bloqueados #86, #87, #88 y el
`WIN32: ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo del
reporte y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del propietario.
El ciclo 396 corrigió R-4a9c7e35 (issue #217): la integración de shell escribía
`Exec=packagemaker %f` y `python -m lib.native_shell --thumbnail`, órdenes que
no arrancan la aplicación compilada, y `--thumbnail` no estaba atendido.
El ciclo 395 cerró dos
hallazgos de auditoría interna —la integración de shell declaraba el icono con la
ruta relativa del `.mexf` y ningún archivo llegaba al tema de iconos
(R-5f8a2c36, issue #215), y un fallo de lectura del catálogo de idioma dejaba
la interfaz con la clave cruda hasta reiniciar (R-5c7e9a14, issue #216)—,
publicados y registrados en `CHANGELOG.md`; su observación se sigue en
`docs/bugs_en_observacion.md`.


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
| R-4d9e2a71 | #133 | JesusQuijada34 | 2026-12-06 | Alta | Build: un `.gitignore` anidado vaciaba carpetas del paquete, `updater.py`/`iflapp_format.py` se compilaban como apps (dejando `updater_pmboot.py`), el paquete no llevaba el lector que importa el updater, la limpieza borraba `build/`/`dist/` completos aunque tuvieran archivos del usuario, el build inyectaba `app/app-icon.png` en el proyecto, el backend PyInstaller volvía a inyectarlo al compilar desde el IDE y la ayuda prometía un `.blindkpkg` que el build no genera. | Parcial: las partes reproducibles corregidas y probadas en `main` (limpieza segura, ciclo 181; icono del build, ciclo 185; negaciones `!patrón` y anclaje `/patrón` del `.gitignore`, ciclo 187; icono del backend PyInstaller, ciclo 189; ayuda y `--list-engines` alineados con el `.iflapp` real, ciclo 190; `.gitignore` anidados respetados con ámbito por carpeta, R-3c9d7f20, ciclo 198; comodines `*`/`**` con semántica por segmentos como git, R-6f4a9c12, ciclo 199; patrones de carpeta `logs/` que ya no excluyen archivos homónimos, R-8d5b2e47, ciclo 200; el build ya no deja `lib/splash_bootloader.py` ni `lib/__init__.py` en la fuente y no sobrescribe un módulo propio, R-5e9c2a84, ciclo 212; el IDE/CLI ya no compila `iflapp_format.py` ni los demás auxiliares como apps, R-7b2e4c95, ciclo 213, las pruebas previas del build ya no los ejecutan, R-8f3a6d21, ciclo 306, y la carpeta de salida del build ya no puede ser la del proyecto, que era la vía por la que el empaquetado vaciaba y borraba las carpetas del proyecto, R-1c7e4a92, ciclo 307); queda el `WIN32: ACCESO DENEGADO` de Windows pendiente de evidencia (árbol antes/después, log y origen del build); las clases POSIX del `.gitignore` (`[[:alpha:]]`, `[[:digit:]]`…) ya se respetan en la selección del paquete (R-7f3a9c25, ciclo 260) y la carpeta de salida del build se conserva y no se copia dentro del paquete cuando vive dentro del proyecto (R-2d7e4c19, ciclo 308); las copias `*_pmboot.py` que deja un build interrumpido ya no se compilan como apps (R-6b8f1c93, ciclo 349); `build.scripts`/`--scripts` comparten un único intérprete que acepta `demo` y `demo.py`, rechaza rutas de fuera del proyecto y no compila los auxiliares declarados (R-8d4a1c62, ciclo 391). |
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
| Q-048 | — | Requiere aprobación explícita: los lanzadores deben aplicar las variables del `.env` (ver `CONFIRM.MD`). |
