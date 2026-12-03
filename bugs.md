# Cola de bugs y reportes — Influent Package Maker

Última actualización: 2026-12-03 (ciclo 147: sin cambios en la cola; se atendió
el **issue #60** —el aviso de parches decía «cada 6 h» aunque el modo en vivo
consulta cada 2 min y los controles de actualizaciones vivían dentro de
«Notificaciones y avisos»—, se movieron a una tarjeta **Actualizaciones**
independiente con intervalo dinámico, se añadió la tarjeta **Carpetas y datos**,
se agruparon las tarjetas, se estrenó el icono SVG de fuentes y se documentaron
las extensiones del sidebar en `docs/sidebar_extensions.md`; probado y
publicado, se archiva en `docs/bugs_resueltos.md` y no entra en la cola.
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
caso sigue bajo **R-6d1e4a83** a la espera del próximo `StartupLag`, porque el
tramo «ventana» también pesa. Ciclo 138: se corrigieron los issues #48
—AIDE no toleraba las dos firmas de `CopilotClient`—, #49 —el estilo
PushBox/iOS no se aplicaba, vivía en Apariencia, el aviso de parches decía
«cada 6 h» y la fuente elegida no llegaba a los QSS— y #50/#52 —el reporte
`StartupLag` cobraba la espera del splash a «notificaciones»—; los tres quedan
resueltos, probados y archivados, así que no entran en la cola. El #51
(«fuente» 13,79 s) sigue bajo **R-6d1e4a83**. Ciclo 137: se completó **Q-020** con el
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
acciones. **R-6d1e4a83** sigue a la espera del próximo `StartupLag`. Del ciclo
127: **R-6a2d8b41** quedó corregido y pasa a `docs/bugs_en_observacion.md` —el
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
| R-6d1e4a83 | Bug — arranque con tirones: «fuente» 13,79 s y «ventana» 10,98 s (issue #51) | Media | Corregida la regresión del «fuente» (R-4b7c9e12) y «armazón» ya se separa en titlebar/sidebar (ciclo 140); pendiente el próximo `StartupLag` |
| R-7c4b9e36 | Cambio de engine — método de compilación y rastreo de la 3.2.6 (issue #26) | Alta | Rastreo por fields **aplicado** (ciclo 109); el método de compilación sigue bloqueado sin la 3.2.6 |
| R-9a4e2c83 | Cambio de engine — GitHub y CloudCube (issue #11) | Media | Aprobado Q-023; pendiente de implementación |
| R-5f1b8d24 | Cambio de engine — updater como extensión (issue #11) | Media | Aprobado Q-024; pendiente de implementación |
| R-8e6a3c15 | Cambio de engine — Leviathan y action bar como control (issue #11) | Media | Aprobado Q-025; pendiente de implementación |
| R-9c3f5a28 | Cambio de engine — librería de paneles y pestañas (issue #14) | Media | Aprobado Q-028; pendiente de implementación |
| R-3b7e2d94 | Cambio de engine — addons en `lib/addons/` y DLL (issue #14) | Media | Aprobado Q-031; pendiente de implementación |
| Q-041 | Cambio de engine — plugin de autoactualización por portal web o git (issue #32) | Media | Vía **git implementada** (ciclo 126, `lib/self_update.py`); falta la vía «portal web» |

**9 entradas en la cola**: 2 bugs (R-7e3a1b95 bloqueado por la coreografía de
Q-032 y R-6d1e4a83, con la regresión del «fuente» corregida como R-4b7c9e12 y
a la espera del próximo `StartupLag` para el tramo «ventana») y 7 cambios de
engine (6 aprobados y pendientes, más R-7c4b9e36
con el rastreo por fields ya en `main`). No quedan mejoras normales pendientes:
R-9f3c1d58 se cerró en el ciclo 125 con la ayuda de `--help` traducida, y
R-4c9e2f73 (issue #34) quedó completa con R-7c4b1e92. R-6a2d8b41 (issue #36)
quedó corregido y pasa a `docs/bugs_en_observacion.md`.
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

### R-6d1e4a83 — Arranque con tirones: «fuente» 13,79 s y «ventana» 10,98 s (issues #37 y #51)

- **Usuario:** JesusQuijada34 (issues #37 y #51, reportes automáticos `StartupLag`).
- **Fecha del reporte:** 2026-12-02 (#37) y 2026-12-02 (#51).
- **Prioridad:** Media.
- **Descripción:** el reporte #37 (Windows 10, 2 núcleos) deja «interfaz
  lista» en 4,55 s. Fases: «ventana» 3,03 s (con «ventana: páginas» 1,50 s,
  «landing» 0,28 s y «tema» 0,18 s), «fuente» 0,63 s, «mostrar» 0,58 s,
  «estilos» 0,22 s e «idioma» 0,04 s. La espera mínima del splash era 5,00 s.
  Es una reaparición de R-6d1e4a83, que estaba en observación desde el ciclo
  115; los issues #19, #29, #30 y #33 ya bajaron el arranque desde 14,76 s.
  El reporte #51, del mismo equipo (2 núcleos, 1,9 GB de RAM), deja «interfaz
  lista» en 33,13 s: «fuente» 13,79 s, «ventana» 10,98 s («armazón» 4,65 s y
  «página inicial» 3,51 s), «mostrar» 2,94 s, «compuerta» 2,28 s y «estilos»
  1,69 s. El salto de «fuente» es la regresión del ciclo 136 (R-4b7c9e12).
- **Reporte #53 (mismo equipo).** «Interfaz lista en: 2,23 s» con espera
  mínima de 5,00 s: el `fuente` 13,79 s y la `ventana` 10,98 s del #51 ya no
  aparecen. El tramo «notificaciones» marca 12,41 s, pero el reporte se envió
  desde el commit `7eab471` (ciclo 137), anterior a R-2f8d6c14: allí ese tramo
  incluía la espera del splash y el primer fotograma de la ventana, que bloquea
  el bucle de eventos. En offscreen `splash.finish()` y
  `start_notification_service()` miden menos de 1 ms. El bloqueo real era la
  validación de la sesión cacheada (`fetch_profile`/`fetch_avatar`) en el hilo
  de la interfaz, corregida en el ciclo 146 como **R-7b4e2a19** (issue #57).
  Además, **R-7b3e2d18**: el `reset()` del ciclo 138 descartaba también el
  retraso real de la compuerta; ahora `SplashWaiter.overshoot()` lo publica como
  `espera_extra` y el cierre de la cortina es su propio tramo `splash_fade`, así
  que el próximo reporte dirá si pesa el pintado o el servicio.
- **Pasos para reproducirlo:** arrancar la aplicación en el equipo del reporte
  y leer el issue automático `StartupLag`.
- **Evidencia:** en offscreen no se reproduce la lentitud de Windows; la
  construcción de la ventana mide 0,03–0,07 s. El desglose de #37 muestra que
  la mitad de «ventana» está en «páginas», pero no separa la primera página de
  los huecos. Ciclo 138: los reportes #50 y #52 mostraban «notificaciones»
  4,22 s y 25,07 s con una espera mínima de 5 s; era la espera del splash
  cobrada a la fase siguiente, corregida como **R-2f8d6c14** con
  `StartupTimeline.reset()`. Ciclo 139: el «fuente» 13,79 s del #51 era una
  **regresión del ciclo 136**. El #37, en el mismo equipo de dos núcleos, medía
  «fuente» 0,63 s con `QFontDatabase.families()` enumerada seis veces; el ciclo
  136 cambió la comprobación por un sondeo `QFontInfo` por familia y el
  arranque pasó a hacer 22 sondeos (11 familias × 2 resoluciones, con `Roboto`
  e `Inter` repetidos). En Windows `QFontInfo` resuelve la fuente completa en
  cada consulta, de ahí el salto de 0,63 s a 13,79 s.
- **Estado:** **pendiente de confirmación**. Ciclo 139 (R-4b7c9e12):
  `family_available()` vuelve a resolver contra la lista de familias enumerada
  **una sola vez por proceso**, con memo por familia invalidado al registrar
  una fuente. El arranque simulado hace 32 consultas pero **una única
  enumeración**. Queda por confirmar con el próximo `StartupLag` cuánto baja
  «fuente» y si el tramo dominante pasa a «ventana» (10,98 s, con «armazón»
  4,65 s y «página inicial» 3,51 s). Ciclo 140: como «armazón» no decía qué
  parte del marco pesaba, el tramo se separa en `ventana_titlebar` (ventana,
  titlebar, puentes del gestor y modo inmersivo), `ventana_sidebar` (sidebar,
  iconos y tirador) y `ventana_armazon` (stack y primera pasada del tema); los
  iconos del sidebar se cachean en `QPixmapCache`. No se toca la coreografía
  del splash (Q-032).
- **Solución aplicada:** ciclo 127 (2026-12-02): `lib/fluent_theme.py`
  (comparación de hoja) y `packagemaker.py` (tramo `ventana_pagina_inicial`).
  Prueba: `tests/test_startup_theme_before_pages.py`. Ciclo 128: el desglose de
  «ventana» se separa en `ventana_armazon`, `ventana_pagina_inicial`,
  `ventana_paginas`, `ventana_estado`, `ventana_tema`,
  `ventana_personalizacion`, `ventana_landing` y `ventana_cierre`, y la segunda
  pasada del tema ya no re-pule las barras de acciones ni el título/sidebar
  (`apply_action_bar_theme`, `apply_widget_style`, `set_qss`). El siguiente
  `StartupLag` dirá qué tramo pesa. Pruebas:
  `tests/test_startup_phase_labels.py` y `tests/test_action_bar_theme.py`.
  Ciclo 136: la resolución de la fuente preferida dejó de enumerar todas las
  familias con `QFontDatabase.families()`, pero el sondeo `QFontInfo` resultó
  más caro en Windows y provocó la regresión del ciclo 139. Ciclo 139
  (**R-4b7c9e12**): `lib/font_manager.py` enumera una sola vez y memoriza por
  familia; `tests/test_font_startup_caching.py` fija el contrato (una
  enumeración por proceso, memo por familia e invalidación al registrar).
  Ciclo 140: `packagemaker.py` añade los tramos `ventana_titlebar` y
  `ventana_sidebar`, y `lib/app_icons.py` cachea el `QPixmap` del icono en
  `QPixmapCache` por icono, tamaño y tema (el sidebar y las barras piden los
  mismos, y cada cambio de tema los vuelve a pedir). Pruebas:
  `tests/test_startup_phase_labels.py` (orden de tramos y etiqueta en los 14
  catálogos) y `tests/test_startup_hot_paths.py`
  (`test_sidebar_icons_render_once_per_key_size_and_theme`). Ciclo 146: el
  #53 deja la interfaz lista en 2,23 s y mueve el peso a la espera de la
  compuerta; el exceso ya se mide (`espera_extra`). Sigue pendiente el próximo
  `StartupLag` para confirmar el tramo restante.
- **Commit / fecha de resolución:** — (pendiente de confirmación).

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


## Estado del release

- **Seguimiento:** los casos en observación viven en `docs/bugs_en_observacion.md`; no se repiten en esta cola.
- **Release:** no se prepara todavía: quedan cambios de engine de prioridad alta
  aprobados y pendientes, y falta el periodo sin reportes nuevos. El empaquetado
  `.iflapp` del propio repositorio (`scripts/ci_build.py`) funciona desde la
  corrección de R-8a3d6e15.
