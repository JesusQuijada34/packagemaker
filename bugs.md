# Cola de trabajo — PackageMaker

Última revisión: 2026-12-26 (ciclo 372).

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

El ciclo 349 corrigió R-6b8f1c93 (las copias `*_pmboot.py` que deja un build
interrumpido se compilaban como aplicaciones y acababan en el paquete; issue
#133). El ciclo 350 corrigió R-3a9f6d21 (el saneador de reportes publicaba
intactas las credenciales de Telegram, Discord, SendGrid, DigitalOcean y Google
OAuth; issue #170) y R-4b7e2a93 (el CLI rechazaba la forma documentada
`--inspect-json` / `--verify-json <paquete>`; issue #171). El ciclo 351 corrigió
R-9a4c7b28 (el entorno aislado pasaba a `pip` los comentarios en línea del
`requirements.txt` del proyecto y las rutas de `-r`/`-e` se resolvían desde la
carpeta equivocada; issue #172). El ciclo 352 corrigió R-2a7f5c93 (el entorno
aislado no entendía las líneas continuadas con `\` ni varias opciones en la
misma línea, y el build se quedaba sin dependencias; issue #173). El ciclo 353
corrigió R-7c1e5b42 (en Linux, elegir un icono `.ico` no cambiaba el icono del
proyecto si ya existía un `app/app-icon.png` válido; issue #174). El ciclo 354
corrigió R-4f8c2e91 (un `requirements.txt` en UTF-16 o con BOM dejaba el build
sin las dependencias del proyecto y el editor reescribía el archivo como
mojibake; issue #175). El ciclo 355 corrigió R-5c7e2b94 (un `requirements.txt`
con opciones por requisito, como el `--hash` de `pip-compile
--generate-hashes`, llegaba a `pip install` como una línea entera y el build
perdía el entorno aislado; hallazgo de la auditoría interna de dependencias,
issue #176, sin reporte externo). El ciclo 356 corrigió R-4e7b9a13 (el `.reg`
partía en dos líneas un valor con salto de línea y el XML de `shared-mime-info`
quedaba mal formado con una comilla en un atributo; issue #177, hallazgo de la
auditoría de la integración de shell). El ciclo 357 corrigió R-3f9c7a52 (el
nombre de una dependencia declarada por URL de wheel o por VCS se leía como
`https`/`git`, así que PyQt6 fijado por URL no activaba el plugin de Qt de
Nuitka y el binario se compilaba sin los plugins de Qt; issue #178, hallazgo
de la auditoría interna de dependencias). El ciclo 358 corrigió R-8c1d4f72 (un
submódulo `.mexf` sobrescribía los `shortcuts` y `environments` de `main.mexf`
al fusionar los documentos y el `.asksome` se generaba con los valores del
submódulo; issue #179, hallazgo de la auditoría interna del compilador
`.mexf`). El ciclo 359 corrigió R-5d9b3e71 (el generador de miniaturas recibía
URIs `file://` del escritorio, las trataba como rutas y no generaba ninguna
vista previa; issue #180) y R-1f7c4a28 (un ejecutable entrecomillado en el
`.mexf` conservaba el `.exe` y dejaba el código de campo `%f` dentro de un
argumento entrecomillado; issue #181), los dos hallazgos de la auditoría interna
de la integración con el shell. El ciclo 360 corrigió R-4d7b1a96 (un `.env`
guardado con BOM o en UTF-16 dejaba el paquete sin las variables del proyecto;
issue #182, hallazgo de la auditoría interna de la inyección de entorno del
build). El ciclo 361 corrigió R-6e4c1a92 (un `data/pm.data` guardado con BOM o en
UTF-16 se descartaba en silencio y el siguiente guardado lo sobrescribía con los
valores por defecto, perdiendo idioma, carpetas y sesión de GitHub; issue #183,
hallazgo de la auditoría interna de la configuración persistente). El ciclo
362 corrigió R-2e9a7c41 (la vista previa del instalador de extensiones `.mexf`
leía el documento como JSON plano, así que un `.mexf` YAML v1 —el formato que
escribe la aplicación— no mostraba nombre, versión ni descripción; issue #184,
hallazgo de la auditoría interna de la vista previa de extensiones). El ciclo
363 corrigió R-3b8e5d14 (la cola de reportes pendientes y el historial de AIDE
se leían siempre como UTF-8, así que un archivo guardado con BOM o en UTF-16 se
descartaba en silencio y el siguiente guardado lo sobrescribía: se perdían los
reportes sin enviar y las conversaciones de los demás usuarios; issue #185,
hallazgo de la auditoría interna de los almacenes locales de usuario). Todos
corregidos, probados y publicados. No
queda ninguna entrada resuelta en este índice; el detalle vive en `CHANGELOG.md`
y en el issue.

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
