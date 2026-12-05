# Cola de bugs y reportes — Influent Package Maker

Última actualización: 2026-12-05 (ciclo 158: se corrigieron y publicaron **R-4a8e2c73** —el Acerca de no tenía desplazamiento y el layout comprimía las etiquetas a 4 px, así que la descripción del motor no se veía— y **R-7f3b9d15** —la casilla «Adjuntar los reportes automáticos pendientes» solo añadía títulos y tipos; ahora adjunta descripción, traceback y entorno de hasta 20 reportes—; ambos se archivan en `docs/bugs_resueltos.md`. Del issue #83 se separan las peticiones restantes en las mejoras **R-8f3a1c64** (notificaciones, contador, iconos SVG y QMessageBox iOS), **R-5b7c2e19** (supervisor de reinicio tras un parche o release) y **R-7d4a2b86** (telemetría ante fallos internos), y el cambio de engine **Q-045** (addons como carpetas, YAML ampliado y notificaciones como extensión). Del issue #84 queda **R-6d2a8f31** (arrastre de la ventana maximizada y pausa al maximizar), pendiente de una grabación en Windows porque `restore_for_drag` ya está implementado y probado. El issue #85 queda como **R-9e4b1d72**: el envío ya corre fuera del hilo de la interfaz desde el ciclo 155 (incluido en el commit reportado `5ff3367`), pero faltan el catálogo de modelos, la caché de rechazos y una cancelación visible. Ciclo 157: se completó la mejora normal **R-2e7b9a43** —el historial de AIDE se guarda por usuario en `data/aide_history.json`, se restaura al abrir la página, «Nueva conversación» lo borra y cada mensaje muestra su estado real (enviando/enviado), sin simular una lectura—; probado y publicado, se archiva en `docs/bugs_resueltos.md`. Ciclo 156: se corrigió el issue #81 —AIDE mostraba `Model "gpt-4.1" is not available` con el traceback del SDK porque la disponibilidad del modelo se rechaza al enviar, no al crear la sesión; ahora prueba los modelos candidatos también en el envío, muestra una sola línea de error y el aviso ya no sugiere un modelo concreto; resuelto, probado y publicado, se archiva en `docs/bugs_resueltos.md` y no entra en la cola—; el reporte automático `StartupLag` #82 (ventana 3,04 s en el mismo equipo del #65) se trió como variación de carga y se cerró. Ciclo 157: se completó la mejora normal **R-2e7b9a43** —el historial de AIDE se guarda por usuario en `data/aide_history.json`, se restaura al abrir la página, «Nueva conversación» lo borra y cada mensaje muestra su estado real (enviando/enviado), sin simular una lectura—; probado y publicado, se archiva en `docs/bugs_resueltos.md`. Ciclo 156: se corrigió el issue #81 —AIDE mostraba `Model "gpt-4.1" is not available` con el traceback del SDK porque la disponibilidad del modelo se rechaza al enviar, no al crear la sesión; ahora prueba los modelos candidatos también en el envío, muestra una sola línea de error y el aviso ya no sugiere un modelo concreto; resuelto, probado y publicado, se archiva en `docs/bugs_resueltos.md` y no entra en la cola—; el reporte automático `StartupLag` #82 (ventana 3,04 s en el mismo equipo del #65) se trió como variación de carga y se cerró. Ciclo 155: se corrigieron los issues #79 y #80 —duplicados—; AIDE pedía el modelo «auto», que depende de un servicio de routing que puede no responder, y la interfaz se congelaba al abrir la página y al enviar porque `copilot_available()` importaba el SDK en el hilo de la GUI y el contexto se recorría antes de lanzar el hilo. Resueltos, probados y publicados, se archivan en `docs/bugs_resueltos.md` y no entran en la cola; además las burbujas de AIDE aceptan Markdown, son más anchas (680 px) y la transcripción baja sola al último mensaje. La petición de historial persistente, acuses de lectura y control de la interfaz por JSON se separa: la mejora normal queda como **R-2e7b9a43** y el control por JSON/ids y la redirección a páginas como el cambio de engine **Q-044**. Ciclo 154: se corrigieron los issues #71 y #77 —AIDE enviaba el modelo `gpt-5.4`, que Copilot no conoce; ahora elige un modelo real del SDK, descarta el marcador antiguo y, si ninguno sirve, explica cuáles hay y dónde cambiarlo—; resuelto, probado y publicado, se archiva en `docs/bugs_resueltos.md` y no entra en la cola. Ciclo 151: se corrigieron y publicaron los issues #69 —AIDE reintentaba con un `mode` que el SDK rechaza—, #67 —el desenfoque de Windows pintaba un recuadro borroso mayor que la tarjeta de notificación— y #68 —el envío de reportes no mostraba progreso, no bloqueaba los controles y usaba texto temporal en vez de notificaciones—; los tres se archivan en `docs/bugs_resueltos.md` y no entran en la cola. El reporte `StartupLag` #66 se trió como variación de carga del mismo equipo (ventana 1.74 s frente a 4.06 s del #65) y se cerró; el seguimiento sigue en #65. Ciclo 150: se verificaron con sus pruebas y se cerraron los issues #55, #59 y #36; los reportes automáticos `StartupLag` #62/#64/#65 se diagnosticaron como carga del equipo sobre el commit `149512a` —la misma compilación varía 6× entre ejecuciones— y el #65 queda como seguimiento; el #63 se separó en una mejora de documentación y el cambio de engine **Q-043**. Ciclo 149: se atendieron los issues #55 —la fuente elegida en Configuración no llegaba a los estilos locales porque `FONT_STACK` se importaba por valor y las hojas de cada widget llevan su propia `font-family`— y #59 —la tarjeta PushBox recortaba el mensaje y el aviso de actualización no servía fuera de un clon de git—; ambos quedaron resueltos, probados y publicados en `main`, se archivan en `docs/bugs_resueltos.md` y no entran en la cola. Ciclo 148: sin cambios en la cola; se atendió
el **issue #60** —el aviso de parches decía «cada 6 h» aunque el modo en vivo
consulta cada 2 min y los controles de actualizaciones vivían dentro de
«Notificaciones y avisos»—, se movieron a una tarjeta **Actualizaciones**
independiente con intervalo dinámico, se añadió la tarjeta **Carpetas y datos**,
se agruparon las tarjetas, se estrenó el icono SVG de fuentes y se documentaron
las extensiones del sidebar en `docs/sidebar_extensions.md`; probado y
publicado, se archiva en `docs/bugs_resueltos.md` y no entra en la cola.
Ciclo 147: se cerró **R-6d1e4a83** —el
`StartupLag` del issue #54 confirma que «fuente» bajó de 13,79 s a 0,85 s y
«ventana» de 10,98 s a 2,76 s, y la interfaz estuvo lista (4,73 s) antes de que
el splash pudiera retirarse (5,00 s)— y se corrigió **R-7d3a8e42** —la segunda
pasada del tema re-pulía los 26 controles de la página inicial aunque su hoja
no cambiara—, un defecto normal de rendimiento, probado y publicado, que se
archiva en `docs/bugs_resueltos.md` y no entra en la cola.
Ciclo 146: sin cambios en la cola; se corrigió
**R-7b3e2d18** —el reporte `StartupLag` descartaba el retraso real de la
compuerta del splash y cobraba el cierre de la cortina a «notificaciones»
(issue #53)—, un bug normal de diagnóstico del arranque, probado y publicado,
que se archiva en `docs/bugs_resueltos.md` y no entra en la cola.
Ciclo 145: sin cambios en la cola; se corrigió
**R-3c9d1a75** —las etiquetas de hardware del entorno del reporte
(`env.machine`, `env.cpu`, `env.gpu`, `env.ram_gb`, `env.screen` y
`env.machine_id`) seguían en inglés en los doce catálogos distintos del español
porque las traducciones curadas se guardaban como claves sueltas en la raíz del
JSON—, un bug normal de i18n, probado y publicado, que se archiva en
`docs/bugs_resueltos.md` y no entra en la cola. Ciclo 144: sin cambios en la
cola; se corrigió
**R-1a6f9c42** —«Modo táctil» guardaba la preferencia pero el gesto de deslizar
sólo se grababa al construir la ventana, así que activarlo o desactivarlo no
hacía nada hasta reiniciar y no había aviso de reinicio—, un bug normal de
interfaz, probado y publicado, que se archiva en `docs/bugs_resueltos.md` y no
entra en la cola. Ciclo 143: sin cambios en la cola; se corrigió
**R-4d8b1e73** —el control «Opacidad tarjetas UI» guardaba `card_opacity` pero
ninguna tarjeta leía el valor y moverlo no pedía repintado—, un bug normal de
interfaz, probado y publicado, que se archiva en `docs/bugs_resueltos.md` y no
entra en la cola. Ciclo 142: sin cambios en la cola; se corrigió
**R-8d4f1c62** —el grosor del indicador del sidebar no aplicaba la preferencia
de 0–8 px y el 0 se convertía en 3—, un bug normal de interfaz, probado y
publicado, que se archiva en `docs/bugs_resueltos.md` y no entra en la cola.
Ciclo 141: sin cambios en la cola; la
auditoría interna de interfaz se registró en `CHANGELOG.md` y en la bitácora.
Ciclo 140: se separó
«ventana: armazón» en
**ventana: titlebar** y **ventana: sidebar** para que el próximo `StartupLag`
del issue #51 diga qué parte del marco pesa, y los iconos del sidebar se
renderizan una sola vez con `QPixmapCache`; es una mejora normal de rendimiento
y diagnóstico, no un cambio de engine. Ciclo 139: se corrigió la regresión
**R-4b7c9e12** que disparó el «fuente» 13,79 s del issue #51 —la comprobación
de familias con `QFontInfo` resultó más cara que la enumeración cacheada—; el
caso quedó bajo **R-6d1e4a83** a la espera del próximo `StartupLag`, porque el
tramo «ventana» también pesaba; el #54 del ciclo 147 lo confirmó y la entrada
se cerró. Ciclo 138: se corrigieron los issues #48
—AIDE no toleraba las dos firmas de `CopilotClient`—, #49 —el estilo
PushBox/iOS no se aplicaba, vivía en Apariencia, el aviso de parches decía
«cada 6 h» y la fuente elegida no llegaba a los QSS— y #50/#52 —el reporte
`StartupLag` cobraba la espera del splash a «notificaciones»—; los tres quedan
resueltos, probados y archivados, así que no entran en la cola. El #51
(«fuente» 13,79 s) quedó bajo **R-6d1e4a83** y se cerró en el ciclo 147. Ciclo 137: se completó **Q-020** con el
tramo del editor —diálogo de configuración de Python, selectores de archivo y
carpeta, lista de intérpretes y posición del cursor—, probado y publicado; la
pregunta pasa al Historial de `CONFIRM.MD` y no entra en la cola. Ciclo 135:
auditoría interna, sin reportes
externos nuevos; se corrigieron **R-9d3e5a17** —la identidad parcial de la
cabecera `.iflapp` perdía el autor que sí viajaba en el `details.xml`, y
`--inspect` lo mostraba vacío en el paquete del repositorio— y **R-2a7c9f31**
—`--compiler` se descartaba en silencio junto a `--engine`; ahora el CLI avisa
del backend que se usará—. Ambos quedaron resueltos, probados y publicados en el
mismo ciclo, así que no entran en la cola. Del ciclo 136: el arranque ya no
enumera todas las familias instaladas para resolver la tipografía —la fase
«fuente» del issue #37— y registrar dos veces la misma fuente devuelve su
familia (**R-4c8a9e21**, auditoría interna); ambos quedan resueltos y probados,
así que no entran en la cola. Del ciclo 134: se corrigió
**R-5e8c2d47**
—la GPU de Reportes se lee del registro antes que de PowerShell, residual del
issue #47— y se cerraron los reportes `StartupLag` #19, #29, #30 y #33, ya
resueltos y verificados; el seguimiento de los tirones sigue en #37. Del
ciclo 133: se corrigió el **issue #47**
—**R-4f8b2d61**—: Reportes muestra el equipo y el procesador reales en Windows
(registro primero, PowerShell de respaldo), el desplegable de AIDE sigue el
tema claro, los iconos del Acerca de se ven en tema claro y la descripción
nombra BlindCube en vez de «FLARM». Del ciclo 132: se corrigió el **issue #46**
—**R-4e7a1c93**—: el aviso de commit nuevo ya no depende del interruptor
genérico de notificaciones y el arranque comprueba sin esperar el intervalo de
6 h. También se registró el **issue #45** como
**Q-042**, un cambio de engine para migrar los controles y sus QSS a Leviathan y
añadir `actionbar`, `flexsidebar` y `btable`; queda en cola tras las issues
abiertas, como pidió el propietario, y no se implementa en este ciclo. Del ciclo 131: el issue #41 quedó corregido y
archivado —**R-8b2f4d16** y **R-3e9a7c52**—; en tema claro el hover del botón de
retroceso ya no se oscurece y todos los desplegables usan el chevron propio del
sistema de diseño. El issue #42 añadió tres categorías de reporte (`ui`,
`performance`, `installation`) y datos de hardware al entorno —equipo, CPU, GPU,
RAM, pantalla e ID anónimo—. El issue #44 deja las notificaciones como primer
servicio tras el splash y pule la tarjeta (radio 12 px y sombra más suave). El
issue #43 añadió el **modo en vivo**: el updater consulta GitHub cada dos
minutos y la creación y la compilación publican su avance en la barra de la
action bar, con relleno determinado archivo por archivo al crear. Del ciclo 130: **Q-012/F-005 queda completa** —PushBox ya es una preferencia de «Aspecto» y sustituye al diálogo iOS en la creación de proyectos, sin bloquear la ventana—; al probarla se reprodujo y corrigió **R-6f2b9d41**, el cierre del diálogo iOS con el desenfoque de `leviathan_ui` abortaba Qt por un filtro de eventos huérfano. En el ciclo 129, la barra marquee de las
acciones ya acompaña al empaquetado y a la autoactualización por git
—Q-012/F-005, **R-2d8e6f14**—; en el ciclo 128, **R-7f4a2c63** quedó corregido y
archivado —el tramo `ventana_pagina_inicial` del ciclo 127 no tenía etiqueta en
ningún catálogo y el reporte `StartupLag` mostraba la clave cruda o su
traducción automática—; **R-3c8e1a57** separa el desglose de «ventana» en
armazón, primera página, páginas, barra de estado, tema, personalización,
landing y cierre, y evita que la segunda pasada del tema re-pula las barras de
acciones. **R-6d1e4a83** quedó a la espera del próximo `StartupLag` (cerrado en el
ciclo 147 con el #54). Del ciclo
127: **R-6a2d8b41** quedó corregido y, verificado en el ciclo 150, pasa a
`docs/bugs_resueltos.md` —el
`QThread` de la página de perfil ya no muere con la página y todos los hilos
tienen nombre—. Del ciclo 126: **R-6b4c2e19** (issue #39) y **R-6f4a2c91**
(issue #40) quedaron cerrados. Del ciclo 125: **R-5b7d9e24** (issue #35) y
**R-4c9e2f73** (issue #34, completado por **R-7c4b1e92**) quedaron cerrados,
igual que el arranque animado **R-8a3c5e17** (issue #38) y **R-9f3c1d58**
(`--help` traducido); los issues #35 y #38 se verificaron y cerraron en este
ciclo. Sigue abierto **R-7e3a1b95**, bloqueado por la captura del arranque en
Windows. El seguimiento de **R-4f9c2b71**, **R-2c7d9f41**, **R-8a3c5e17** y
**R-6a2d8b41** vive en `docs/bugs_en_observacion.md`.)
Fuente: [issue #4 — Backlog de Reportes Técnicos](https://github.com/JesusQuijada34/packagemaker/issues/4),
[issue #11](https://github.com/JesusQuijada34/packagemaker/issues/11),
[issue #13](https://github.com/JesusQuijada34/packagemaker/issues/13),
[issue #14](https://github.com/JesusQuijada34/packagemaker/issues/14),
[issue #15](https://github.com/JesusQuijada34/packagemaker/issues/15) y
[issues #17 a #38](https://github.com/JesusQuijada34/packagemaker/issues?q=is%3Aissue+is%3Aopen)
Rama de trabajo: `main`

Este archivo es la **cola activa**: sólo contiene lo pendiente. Los bugs ya
resueltos se retiran en el mismo ciclo y se archivan en
`docs/bugs_resueltos.md` (índice) y en `CHANGELOG.md`; el detalle y la
conversación quedan en el issue. Las fichas de las aprobaciones del propietario
viven en `CONFIRM.MD`, que es la única autoridad para responderlas.

## Resumen

| ID | Tipo | Prioridad | Estado |
|---|---|---|---|
| R-7e3a1b95 | Bug — el splash no aparece primero: la ventana se pinta antes (issue #17) | Alta | Bloqueado en parte: R-2c7d9f41 corrigió la cortina tapada por el landing; falta captura de Windows |
| R-7c4b9e36 | Cambio de engine — método de compilación y rastreo de la 3.2.6 (issue #26) | Alta | Rastreo por fields **aplicado** (ciclo 109); el método de compilación sigue bloqueado sin la 3.2.6 |
| R-9a4e2c83 | Cambio de engine — GitHub y CloudCube (issue #11) | Media | Aprobado Q-023; pendiente de implementación |
| R-5f1b8d24 | Cambio de engine — updater como extensión (issue #11) | Media | Aprobado Q-024; pendiente de implementación |
| R-8e6a3c15 | Cambio de engine — Leviathan y action bar como control (issue #11) | Media | Aprobado Q-025; pendiente de implementación |
| R-9c3f5a28 | Cambio de engine — librería de paneles y pestañas (issue #14) | Media | Aprobado Q-028; pendiente de implementación |
| R-3b7e2d94 | Cambio de engine — addons en `lib/addons/` y DLL (issue #14) | Media | Aprobado Q-031; pendiente de implementación |
| Q-041 | Cambio de engine — plugin de autoactualización por portal web o git (issue #32) | Media | Vía **git implementada** (ciclo 126, `lib/self_update.py`); falta la vía «portal web» |
| R-6d2a8f31 | Bug — arrastre de la ventana maximizada y pausa al maximizar/restaurar (issue #84) | Media | Pendiente de una grabación en Windows: `restore_for_drag` ya está implementado y probado |
| R-9e4b1d72 | Bug — AIDE: catálogo de modelos, rechazos repetidos, errores genéricos y congelación al enviar (issue #85) | Alta | Parcial: envío fuera del hilo (ciclo 155), catálogo y caché de rechazos (ciclo 158); faltan diagnóstico, cancelación y confirmar la congelación |
| R-8f3a1c64 | Mejora — notificaciones: solapamiento, contador 9+, iconos SVG, animaciones y QMessageBox estilo iOS (issue #83) | Media | Pendiente |
| R-5b7c2e19 | Mejora — supervisor de reinicio y aplicación por diferencias tras un parche o release (issue #83) | Media | Pendiente |
| R-7d4a2b86 | Mejora — reportes y telemetría automáticos ante fallos internos, con cola sin conexión (issue #83) | Media | Pendiente |
| R-9c2e4a71 | Mejora — ampliar la ayuda con glosario, índice y tópicos multilingües (issue #63) | Media | Pendiente |
| Q-043 | Cambio de engine — ayuda por `docs/topics/*__LANG.md`, addons como carpetas y gestor de extensiones (issue #63) | Media | Registrado el 2026-12-03; pendiente de respuesta |
| Q-044 | Cambio de engine — control de la interfaz por JSON/ids (tipo `app.makeself(...)`) y redirección a páginas/extensiones (issues #79 y #80) | Media | Registrado el 2026-12-05; pendiente de respuesta |

**17 entradas en la cola**: 3 bugs (R-7e3a1b95, bloqueado por la coreografía
de Q-032 a la espera de una captura de Windows; R-6d2a8f31, a la espera de una
grabación del arrastre maximizado; y R-9e4b1d72, AIDE con el envío ya fuera del
hilo de la GUI), 4 mejoras normales (R-9c2e4a71 y las tres del issue #83) y 10
cambios de engine (6 aprobados y pendientes, R-7c4b9e36 con el rastreo por
fields ya en `main`, y Q-043/Q-044/Q-045 pendientes de respuesta).
R-6d1e4a83 («fuente» 13,79 s y «ventana» 10,98 s, issues #37 y #51) se cierra
en el ciclo 147: el `StartupLag` del issue #54 confirma «fuente» 0,85 s y
«ventana» 2,76 s, con la interfaz lista en 4,73 s **antes** de que el splash
pudiera retirarse (5,00 s), y la segunda pasada del tema ya no re-pule los
controles. Queda como mejora pendiente R-9c2e4a71 (la ampliación de la ayuda
del issue #63); R-9f3c1d58 se cerró en el ciclo 125 con la ayuda de `--help`
traducida, y R-4c9e2f73 (issue #34) quedó completa con R-7c4b1e92. R-6a2d8b41
(issue #36) quedó verificado y cerrado en el ciclo 150 y se archiva en
`docs/bugs_resueltos.md`.
Q-013 sigue «aplicada en parte»: la consulta y el aviso de parches ya están en
`main`, y la aplicación por git llegó en el ciclo 126; la descarga por portal
web sigue pendiente.

## Bugs pendientes

### R-7e3a1b95 — El splash no aparece primero (issue #17)

- **Usuario:** JesusQuijada34 (issue #17, reporte desde la aplicación).
- **Fecha del reporte:** 2026-11-28
- **Prioridad:** Alta.
- **Descripción:** al arrancar, la ventana se oculta primero y luego «salta» el
  splash, en vez de que el splash sea lo primero que se ve. El resto de
  síntomas del issue (titlebar y pantalla completa) se corrigió como
  **R-4b8e2c76** (ciclo 83); AIDE como chatbot quedó resuelto en
  **R-8f2e5b13** (ciclo 88, issue #23); el gesto de maximizar antes del tercer
  clic se corrigió como **R-6c2e4d91** (ciclo 100, Q-038 B).
- **Pasos para reproducirlo:** arrancar la aplicación en Windows y observar la
  secuencia de ventana y splash (reporte de `v3.2.7-26.05-20.13`, commit
  `a1e52d2`, que ya incluye el splash dentro de la ventana de Q-032).
- **Evidencia recogida (ciclo 84):**
  - `main()` crea el splash → muestra la ventana (`main_window.show()`) →
    muestra el splash (`splash.show_splash()`). El orden está fijado por
    `tests/test_splash_top_level.py::test_main_attaches_the_splash_to_the_main_window`,
    que exige `window_at < splash_at < show_at < splash_show_at`, y por la
    coreografía aprobada de Q-032: la cortina es un hijo del área de contenido y
    no puede mostrarse antes que su ventana.
  - Traza de eventos en offscreen: al mostrar la ventana, el splash ya recibe
    `Show` (es hijo) y en el mismo ciclo de pintura se pinta al final, encima de
    la pila de páginas. Aquí no hay fotograma con la ventana descubierta ni
    salto de geometría (el filtro de `Resize` la sincroniza antes de pintar).
  - Si no hay sesión cacheada, `show_github_landing()` sube el landing sobre el
    splash (`landing.raise_()`): esa sí es una ruta donde la cortina queda
    debajo. No es el caso del reporte (usuario con sesión), pero explica un
    splash que «no se ve».
- **Estado:** **bloqueado en parte**. El tramo reproducible —sin sesión
  cacheada, el landing se subía por encima del splash y tapaba la cortina, y
  volvía a taparla al redimensionar con el landing activo— se corrigió como
  **R-2c7d9f41** (ciclo 116, `tests/test_splash_curtain_order.py`). Lo que
  queda del reporte (con sesión, la ventana se pinta antes que el splash) no se
  puede reproducir en Linux/offscreen y cualquier cambio de orden contradice la
  coreografía de Q-032 aprobada por el propietario. Hace falta una captura o
  grabación del arranque en el equipo del reporte (¿se ve la ventana completa,
  sólo la titlebar o el landing?) y el desglose de `StartupTimeline` que ya
  emite el ciclo 84.
- **Solución aplicada:** R-2c7d9f41 (ciclo 116): la cortina vuelve a la primera
  capa mientras se funde. El resto, ninguna todavía (no se toca sin evidencia).
- **Commit / fecha de resolución:** —

### R-6d2a8f31 — Arrastre de la ventana maximizada y pausa al maximizar (issue #84)

- **Usuario:** JesusQuijada34 (issue #84, reporte desde la aplicación).
- **Fecha del reporte:** 2026-12-05
- **Prioridad:** Media.
- **Descripción:** con la ventana maximizada, arrastrar la titlebar no debe
  moverla como si estuviera en tamaño normal; si el gesto empieza, la ventana
  debe restaurarse bajo el cursor. Además, maximizar o restaurar no debe dejar
  la interfaz congelada ni con pausas perceptibles. La parte reproducible del
  issue (el Acerca de sin desplazamiento y con textos recortados) se corrigió
  como **R-4a8e2c73** en el ciclo 158.
- **Evidencia:** `WindowManagerBridge.restore_for_drag()` ya restaura la
  ventana y recoloca el cursor con la misma proporción antes de
  `startSystemMove()`; `tests/test_window_manager_bridge.py::MaximizedDragTests`
  cubre pulsación sin arrastre, jitter, restauración antes de mover, posición
  relativa, límites de pantalla y respaldo manual. En Linux/offscreen no se
  reproduce el fallo. `toggle_frameless_maximize()` sólo reaplica las esquinas
  (`_refresh_window_corners`), no el tema completo, desde el ciclo 147.
- **Estado:** pendiente de una grabación del arranque/gesto en Windows que
  muestre si la ventana se mueve sin restaurar, si no se mueve o si la pausa es
  de repintado de la ventana translúcida. Sin esa evidencia no se cambia el
  orden aprobado en Q-011/F-004.
- **Commit / fecha de resolución:** —

### R-9e4b1d72 — AIDE: catálogo de modelos, rechazos repetidos y congelación al enviar (issue #85)

- **Usuario:** JesusQuijada34 (issue #85, reporte desde la aplicación sobre el
  commit `5ff3367`).
- **Fecha del reporte:** 2026-12-05
- **Prioridad:** Alta.
- **Descripción:** Copilot rechaza `gpt-4.1`, `gpt-5` y `claude-sonnet-4.5`
  con `-32603`/«not available». Se pide consultar el catálogo al iniciar sesión
  y al cambiar la configuración, mostrar sólo los modelos disponibles, no
  repetir indefinidamente un modelo rechazado, ofrecer un modelo de respaldo
  configurable y distinguir disponibilidad, autenticación, plan y conexión.
  También se reporta que la interfaz se congela con el cursor en espera
  mientras AIDE procesa incluso un «hola».
- **Evidencia:** el envío ya corre en el hilo daemon `pm-aide`
  (`ask_async`, ciclo 155, `ce7c9f5`, incluido en el commit reportado
  `5ff3367`), el contexto del proyecto se recolecta dentro de ese hilo y
  `copilot_available()` no importa el SDK en la GUI. El backend ya prueba los
  modelos candidatos en la creación y en el envío (ciclo 156). No se ha podido
  reproducir la congelación en Linux/offscreen; el catálogo sólo se consulta al
  enviar, no al abrir la página ni al guardar la configuración, y un modelo
  rechazado se vuelve a probar en el siguiente envío.
- **Estado:** parcial. El catálogo ya se consulta al abrir AIDE y al cambiar
  de proveedor (desplegable editable con los modelos disponibles), y un modelo
  rechazado se salta en los envíos siguientes y desaparece del catálogo hasta
  que el usuario cambie de modelo. Faltan el diagnóstico por categoría
  (autenticación, plan, conexión), una cancelación visible y confirmar si la
  congelación persiste con el envío ya fuera del hilo de la GUI; para esto
  último hace falta una captura o el desglose de tiempos del equipo del
  reporte.
- **Commit / fecha de resolución:** —

## Mejoras pendientes

### R-9c2e4a71 — Ampliar la ayuda con glosario, índice y tópicos multilingües (issue #63)

- **Usuario:** JesusQuijada34 (issue #63, reporte desde la aplicación).
- **Fecha del reporte:** 2026-12-03
- **Prioridad:** Media.
- **Descripción:** la ayuda tiene 9 temas fijos en `lib/help_page.py`. Se pide
  documentar todo el comportamiento con glosario, definiciones, índices, ramas
  y contenido enriquecido, con tópicos multilingües según el idioma de la
  aplicación.
- **Alcance (mejora normal):** ampliar `TOPIC_IDS` y los textos `help.*` de los
  catorce catálogos. La lectura de `docs/topics/*__LANG.md`, la arquitectura de
  addons por carpetas y el gestor de extensiones externas son cambio de engine
  (**Q-043**).
- **Estado:** pendiente.
- **Commit / fecha de resolución:** —

### R-8f3a1c64 — Notificaciones: solapamiento, contador, iconos SVG y QMessageBox iOS (issue #83)

- **Usuario:** JesusQuijada34 (issue #83, reporte desde la aplicación).
- **Fecha del reporte:** 2026-12-05
- **Prioridad:** Media.
- **Descripción:** cuando llega una notificación mientras la anterior se
  cierra, la nueva queda parcialmente oculta por la izquierda. Se pide un
  contador independiente debajo de la bandeja (oculto con 0 o 1 notificación,
  limitado a «9+»), una transición suave sin solaparse y ocultar la bandeja
  cuando no queden avisos. Además: iconos SVG en lugar de emojis, icono de la
  aplicación que generó el aviso y un SVG secundario del tipo de mensaje
  (información, pregunta, advertencia, error) con parpadeo controlado y
  transiciones al expandir/contraer; y un `QMessageBox` con estilo iOS.
- **Alcance:** mejora normal de interfaz; la notificación como extensión
  reutilizable y el cargador de addons son **Q-045**.
- **Estado:** pendiente.
- **Commit / fecha de resolución:** —

### R-5b7c2e19 — Supervisor de reinicio y aplicación por diferencias tras un parche o release (issue #83)

- **Usuario:** JesusQuijada34 (issue #83, reporte desde la aplicación).
- **Fecha del reporte:** 2026-12-05
- **Prioridad:** Media.
- **Descripción:** al terminar la descarga de un parche o de una release debe
  arrancar un supervisor que reinicie la aplicación, comparar los archivos
  (nuevos, cambiados y eliminados), respetar la estructura de la nueva versión
  y conservar los datos del usuario cuando sea posible.
- **Alcance:** mejora normal sobre `lib/self_update.py` y el updater; no cambia
  el formato `.iflapp` ni el método de compilación. Cualquier reemplazo debe ser
  reversible y conservar `data/`.
- **Estado:** pendiente.
- **Commit / fecha de resolución:** —

### R-7d4a2b86 — Reportes y telemetría automáticos ante fallos internos (issue #83)

- **Usuario:** JesusQuijada34 (issue #83, reporte desde la aplicación).
- **Fecha del reporte:** 2026-12-05
- **Prioridad:** Media.
- **Descripción:** si un fallo interno impide abrir la interfaz o usar una
  función esencial, debe iniciarse el sistema de reportes; sin conexión, el
  reporte se guarda en cola y se envía cuando vuelva la red. Debe poder
  ejecutarse desde consola o desde el ejecutable cuando la GUI no carga,
  reintentar los pendientes al arrancar y no duplicar entradas.
- **Alcance:** mejora normal sobre `lib/crash_capture.py`,
  `lib/report_queue.py` y el CLI headless; la cola ya existe y el anti-duplicado
  por huella también.
- **Estado:** pendiente.
- **Commit / fecha de resolución:** —

## Cambios de engine pendientes

Cambian comportamiento fundamental, UI o empaquetado y **sólo se implementan
con la marca `[x] SÍ` del propietario en `CONFIRM.MD`**. La ficha de cada uno
(comportamiento actual, solicitado, efectos secundarios y archivos) vive en su
bloque `Q-xxx` de `CONFIRM.MD`; aquí queda el índice.

| Punto | ID / ficha | Tema | Estado | Riesgo |
|---|---|---|---|---|
| 3 | Q-007 / F-002 | Reorganización de `lib/` y renombrado a GlassCube | Aprobado; pendiente | alto |
| 4 | Q-008 / F-003 (R-4f8a2c60) | Coreografía de splash y ventanas | Aprobado en parte; pendiente | medio-alto |
| 9 | Q-013 / F-006 | Actualizaciones silenciosas de parches | **Aplicada en parte** (etapa 1: vigilancia y aviso, ciclo 79); falta descargar y aplicar el parche | alto |
| 10 | Q-014 | Eventos del sidebar y temas de temporada | Aprobado, pero **aplazado por el propietario** hasta tener un release estable sin reportes | medio |
| 15 | Q-020 | Traducción completa al cambiar de idioma | **Completa** (ciclo 137: el editor ya traduce todos sus textos) | medio-alto |
| 16 | Q-023 (R-9a4e2c83) | Conectar proyectos a GitHub y extensión CloudCube | Aprobado; pendiente | alto |
| 17 | Q-024 (R-5f1b8d24) | El updater como extensión con notificaciones | Aprobado; pendiente | alto |
| 18 | Q-025 (R-8e6a3c15) | Completar Leviathan y el action bar como control | Aprobado; pendiente | alto |
| 20 | Q-028 (R-9c3f5a28) | Librería de paneles y pestañas verticales | Aprobado; pendiente | alto |
| 23 | Q-031 (R-3b7e2d94) | Addons empaquetados en `lib/addons/` y addons DLL | Aprobado; pendiente | alto |
| 24 | Q-037 (R-7c4b9e36) | Portar el método de compilación y rastreo de la 3.2.6 | Rastreo por fields **aplicado** (ciclo 109, commits `52c97d1` y `ce18b7a`); el método de compilación sigue bloqueado sin la 3.2.6 | alto |
| 25 | Q-042 (issue #45) | Migrar todos los controles y sus QSS a Leviathan y añadir `actionbar`, `flexsidebar`, `btable` | Registrado el 2026-12-02; **pendiente de respuesta**, en cola tras las issues abiertas | alto |
| 26 | Q-043 (issue #63) | Ayuda por `docs/topics/*__LANG.md`, addons como carpetas (`addon.yaml`/`addon.xml`/`settings.json`/`addon.py`) y gestor de extensiones `.addonkpkg` | Registrado el 2026-12-03; **pendiente de respuesta**; la parte de empaquetado solapa con Q-031 | alto |
| 27 | Q-044 (issues #79 y #80) | Control de la interfaz por JSON/ids (tipo `app.makeself(main="...")`) y redirección automática a páginas/extensiones | Registrado el 2026-12-05; **pendiente de respuesta** | alto |
| 28 | Q-045 (issue #83) | Addons como carpetas con scripts propios y cargador común, YAML ampliado y notificaciones como extensión reutilizable | Registrado el 2026-12-05; **pendiente de respuesta** | alto |


## Estado del release

- **Seguimiento:** los casos en observación viven en `docs/bugs_en_observacion.md`; no se repiten en esta cola.
- **Release:** no se prepara todavía: quedan cambios de engine de prioridad alta
  aprobados y pendientes, y falta el periodo sin reportes nuevos. El empaquetado
  `.iflapp` del propio repositorio (`scripts/ci_build.py`) funciona desde la
  corrección de R-8a3d6e15.
