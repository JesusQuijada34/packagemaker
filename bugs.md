# Cola de trabajo — PackageMaker

Última revisión: 2026-12-27 (ciclo 389).

El ciclo 389 corrigió R-6e4a1c87: `record_sent()` de `data/report_sent.json`
ordenaba las entradas por su valor con `sorted(..., key=lambda kv: kv[1])`, así
que un valor que no era un número (una fecha en texto, `null`, una lista o un
objeto) lanzaba `TypeError`, que el `except (OSError, ValueError)` no capturaba.
Como `drain()` marca la huella después de cada envío, el vaciado se detenía tras
el primero: el reintento del arranque no vaciaba la cola, `--flush-reports`
terminaba con la traza, el botón de reintento no enviaba nada y el reporte ya
enviado se reenviaba. Ahora `_timestamp()` normaliza cada valor; issue #212,
hallazgo de la auditoría interna. Ya está en `main` (commit `4f72feb`) y su
detalle y seguimiento viven en `CHANGELOG.md`, `docs/bugs_en_observacion.md` y
el issue.
El ciclo 388 (R-7a3f9c26, issue #211) y el 387 (R-4e7c1a95, issue #210) también
están publicados y en seguimiento.
No había reportes nuevos: siguen bloqueados #86, #87, #88 y el `WIN32: ACCESO DENEGADO`
de #133, #131/#134 esperan perfilado en el equipo del reporte, los ciclos
384–389 siguen su periodo de seguimiento en `docs/bugs_en_observacion.md` y
Q-046, Q-047 y Q-048 siguen pendientes de la decisión del propietario.

El historial de los ciclos 349–385 que vivía en esta cabecera está en
`docs/archive/ciclos_mantenimiento.md` (ampliado en el ciclo 386) para que este
archivo contenga sólo lo pendiente.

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
