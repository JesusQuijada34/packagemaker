# Cola de bugs y reportes — Influent Package Maker

Última actualización: 2026-12-02 (ciclo 125: entraron cuatro reportes nuevos del
push `ef3d70d`. Se corrigió **R-5b7d9e24** (issue #35: la tarjeta
Configuración → AIDE ya refleja lo que se cambia en la página AIDE) y la
primera parte de **R-4c9e2f73** (issue #34: la barra de acciones ya tiene
superficie gris y título oscuro en el tema claro); el resto de #34 sigue
pendiente. **R-6a2d8b41** (issue #36, hilo Qt destruido) queda a la espera de
una traza del reporte y **R-2f7c4a95** (issue #38, animación de entrada) en la
cola de mejoras. El propietario aprobó **Q-041** en `CONFIRM.MD` (commit
`ef3d70d`, «hazlo inteligente»); queda pendiente de implementación. Sigue
pendiente **R-9f3c1d58** sólo por las descripciones de `--help`, y
**R-7e3a1b95** sigue bloqueado a la espera de la captura del arranque en
Windows. El seguimiento de **R-6d1e4a83**, **R-4f9c2b71** y **R-2c7d9f41** vive
en `docs/bugs_en_observacion.md`.)
Fuente: [issue #4 — Backlog de Reportes Técnicos](https://github.com/JesusQuijada34/packagemaker/issues/4),
[issue #11](https://github.com/JesusQuijada34/packagemaker/issues/11),
[issue #13](https://github.com/JesusQuijada34/packagemaker/issues/13),
[issue #14](https://github.com/JesusQuijada34/packagemaker/issues/14),
[issue #15](https://github.com/JesusQuijada34/packagemaker/issues/15) y
[issues #17 a #33](https://github.com/JesusQuijada34/packagemaker/issues?q=is%3Aissue+is%3Aopen)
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
| R-4c9e2f73 | Bug — tema claro: controles, tarjetas y textos oscuros o invisibles (issue #34) | Alta | Parcial: barra de acciones corregida (ciclo 125); restan campos, tarjetas y controles |
| R-6a2d8b41 | Bug — `QThread: Destroyed while thread '' is still running` (issue #36) | Media | Pendiente: falta la traza del reporte para fijar el hilo |
| R-7c4b9e36 | Cambio de engine — método de compilación y rastreo de la 3.2.6 (issue #26) | Alta | Rastreo por fields **aplicado** (ciclo 109); el método de compilación sigue bloqueado sin la 3.2.6 |
| R-9a4e2c83 | Cambio de engine — GitHub y CloudCube (issue #11) | Media | Aprobado Q-023; pendiente de implementación |
| R-5f1b8d24 | Cambio de engine — updater como extensión (issue #11) | Media | Aprobado Q-024; pendiente de implementación |
| R-8e6a3c15 | Cambio de engine — Leviathan y action bar como control (issue #11) | Media | Aprobado Q-025; pendiente de implementación |
| R-9c3f5a28 | Cambio de engine — librería de paneles y pestañas (issue #14) | Media | Aprobado Q-028; pendiente de implementación |
| R-3b7e2d94 | Cambio de engine — addons en `lib/addons/` y DLL (issue #14) | Media | Aprobado Q-031; pendiente de implementación |
| Q-041 | Cambio de engine — plugin de autoactualización por portal web o git (issue #32) | Media | Aprobado por el propietario (2026-12-02, commit `ef3d70d`, «hazlo inteligente»); pendiente de implementación |
| R-2f7c4a95 | Mejora — animar la entrada de la ventana desde abajo (issue #38) | Baja | Pendiente |
| R-9f3c1d58 | Mejora — mensajes del CLI headless en español (issue #14, Q-020) | Baja | Parcial: órdenes documentadas, familia del shell, familia del IDE y familia .mexf/.asksome más textos de bibliotecas traducidas; sólo quedan las descripciones de `--help` |

**12 entradas en la cola**: 3 bugs (R-7e3a1b95 bloqueado por la coreografía de
Q-032, R-4c9e2f73 con la barra de acciones ya corregida y el resto pendiente, y
R-6a2d8b41 a la espera de traza), 7 cambios de engine (6 aprobados y
pendientes, más R-7c4b9e36 con el rastreo por fields ya en `main`) y 2 mejoras
(R-2f7c4a95 y R-9f3c1d58, esta última parcial: la ventana del editor, el CLI de
las órdenes documentadas, la familia del shell, la del IDE y la de
`.mexf`/`.asksome` ya siguen el idioma, ciclos 118-124; sólo quedan las
descripciones de `--help`).
Q-013 sigue «aplicada en parte»: la consulta y el aviso de parches ya están en
`main`; la descarga y la aplicación siguen pendientes.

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

### R-4c9e2f73 — El tema claro deja controles y tarjetas oscuros (issue #34)

- **Usuario:** JesusQuijada34 (issue #34, reporte desde la aplicación).
- **Fecha del reporte:** 2026-12-02.
- **Prioridad:** Alta (todo el tema claro).
- **Descripción:** en modo claro, los campos y botones de varias páginas siguen
  con superficie oscura; la barra de acciones era transparente y su título
  blanco sólo se leía por la sombra; las tarjetas de Configuración y sus textos
  también quedan oscuros; MoonFix → «Modo por lotes» y AIDE → «Adjuntar contexto
  del proyecto abierto (saneado)» no siguen los QSS comunes; los botones
  pequeños de «Construir Paquete → Generar Dropper (.run)» y «Blindaje
  adicional» no coinciden con los de `source/qss/qpushbutton.qss`; en Perfil el
  botón «Salir» debería vivir en la barra de acciones como «Cerrar sesión»; y al
  volver de una tarjeta de Configuración el título conserva una sombra recta a
  los lados hasta cambiar de página.
- **Pasos para reproducirlo:** Configuración → Aspecto → tema claro; recorrer
  Crear, Construir, Configuración (cada tarjeta), MoonFix, AIDE, Acerca de y
  Perfil.
- **Estado:** parcial. El ciclo 125 corrigió la barra de acciones
  (**R-4c9e2f73**): superficie gris, título oscuro y botones secundarios claros,
  con repintado en `apply_theme()` y para las páginas creadas bajo demanda
  (`tests/test_action_bar_theme.py`). Faltan los campos (`conf_field_stylesheet`
  resuelve `SURFACE`/`BORDER`/`TEXT` oscuros), las tarjetas de Configuración, los
  controles propios de AIDE y MoonFix, la sombra del título al volver de una
  tarjeta y el botón «Cerrar sesión» de Perfil.
- **Solución aplicada:** `ACTION_BAR_BG_LIGHT`/`ACTION_BAR_BORDER_LIGHT`,
  `action_bar_qss()`/`action_bar_title_qss()`/`action_bar_subtitle_qss()`,
  `secondary_button_qss(..., dark=False)` y `apply_action_bar_theme(dark)`
  (`lib/design_tokens.py`, `lib/page_action_bar.py`, `packagemaker.py`).
- **Commit / fecha de resolución:** ciclo 125 (parcial); el issue sigue abierto.

### R-6a2d8b41 — `QThread: Destroyed while thread '' is still running` (issue #36)

- **Usuario:** JesusQuijada34 (issue #36, reporte automático del capturador de
  avisos de Qt).
- **Fecha del reporte:** 2026-12-02.
- **Prioridad:** Media (aviso crítico, sin reproducción todavía).
- **Descripción:** al cerrar o cambiar de página, Qt avisa de que un `QThread`
  se destruyó mientras seguía ejecutándose. El nombre del hilo llega vacío.
- **Pasos para reproducirlo:** no hay pasos fiables. Los candidatos del
  repositorio son `_RepositoryWorker` (`lib/profile_page.py`, hijo de la página
  y sin espera al cerrar), `DependencyChecker`
  (`lib/dependency_manager.py`, sin padre), `DownloadWorker`
  (`lib/python_portable_manager.py`) y el `BuildThread` del motor; ninguno fija
  `setObjectName()`, lo que explica el nombre vacío.
- **Estado:** pendiente. Falta la traza o el contexto del reporte (página
  abierta, build en curso, cierre de la aplicación) para no tocar el hilo
  equivocado; un `wait()` genérico al cerrar puede colgar el cierre si la
  descarga de red no termina.
- **Solución aplicada:** ninguna.
- **Commit / fecha de resolución:** —

## Mejoras pendientes

### R-9f3c1d58 — Los mensajes del CLI headless siguen en español (issue #14)

- **Usuario:** JesusQuijada34 (`bugs.txt`: «las traducciones están incompletas y
  la mayoría de la interfaz está en español al cambiar de idioma»; issue #14).
- **Fecha del reporte:** 2026-11-22 (reporte original de `bugs.txt`).
- **Prioridad:** Baja.
- **Descripción:** la ventana del editor ya está traducida entera —menús,
  consola, búsqueda (**R-5d2e8a41**, ciclo 118) y diálogos Diff, Métricas y
  Acerca de, atajos, avisos y barra de estado (**R-6b9f2d41**, ciclo 119)— y,
  desde el ciclo 120 (**R-9f3c1d58**), el CLI de las órdenes documentadas
  responde en el idioma elegido: `--list-compilers`, `--list-engines`,
  `--list-hardening`, `--list-addons`, `--list-fonts`, `--inspect`, `create`,
  `compile`/`--buildthis` y `moonfix`; y desde el ciclo 122, la familia del
  shell: `--shell-plan`, `--install-mexf-shell`, `--uninstall-mexf-shell`,
  `--shell-info` y `--install-shell-integration`; y desde el ciclo 123, la
  familia del IDE: `--ide-scan`, `--ide-compile`, `--ide-run` y `--ide-debug`;
  y desde el ciclo 124, la familia `.mexf`/`.asksome`: `--compile-mexf`,
  `--debug-mexf`, `--install-asksome`, `--uninstall-asksome`, `--list-asksome`
  y `--build-removeme`, además del estado «no instalado» de `--list-compilers`
  y las notas y descripciones de `--list-engines`. **Siguen en español** sólo
  las descripciones de `--help` (y los textos internos que emiten las propias
  bibliotecas al compilar o instalar, fuera del alcance de la CLI).
- **Pasos para reproducirlo:** Configuración → Idioma → English; ejecutar
  `python packagemaker.py --list-compilers`, `--list-engines` o
  `--compile-mexf <carpeta>`.
- **Estado:** parcial. Lo aplicado en los ciclos 120, 122, 123 y 124 no toca
  lógica, motor ni formato de paquete. `i18n.initialize_headless()` carga el
  catálogo sin `QApplication` y `_init_cli_language()` lee la preferencia de
  `data/pm.data`.
- **Solución aplicada:** 79 claves `cli.*` en el ciclo 120, 18 más en el 122
  (familia del shell), 21 más en el 123 (familia del IDE) y 40 más en el 124
  (familia `.mexf`/`.asksome`, estado y nombres de compiladores y textos de
  motores), en `tools/translations_cli.py` (español, inglés y doce idiomas),
  inyectadas por `tools/generate_lang_files.py` en los 14 catálogos, y
  `lib/cliHandler.py` usando `tr()`. Verificado con `tests/test_cli_i18n.py`
  (17 casos) y de extremo a extremo con la preferencia en inglés.
- **Commit / fecha de resolución:** ciclos 120, 122, 123 y 124 (parcial); queda
  abierto sólo por las descripciones de `--help`.

### R-2f7c4a95 — Animar la entrada de la ventana desde abajo (issue #38)

- **Usuario:** JesusQuijada34 (issue #38, «haz que al iniciar se anime
  suavemente desde abajo»).
- **Fecha del reporte:** 2026-12-02.
- **Prioridad:** Baja.
- **Descripción:** al abrir la aplicación, la ventana aparece de golpe; el
  propietario pide una entrada suave desde abajo.
- **Pasos para reproducirlo:** arrancar la aplicación y observar la primera
  aparición de la ventana.
- **Estado:** pendiente. Es una animación de UI sobre el ciclo de vida de la
  ventana (Q-032/Q-008), así que se coordina con la coreografía del splash para
  no reintroducir el «salto» que reporta R-7e3a1b95 ni el maximizado intermedio
  de R-6c2e4d91.
- **Solución aplicada:** ninguna.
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
| 8 | Q-012 / F-005 | Tareas en segundo plano y barra marquee | Aprobado en parte: Q-033 retira el hilo de guardado; quedan marquee y PushBox | alto |
| 9 | Q-013 / F-006 | Actualizaciones silenciosas de parches | **Aplicada en parte** (etapa 1: vigilancia y aviso, ciclo 79); falta descargar y aplicar el parche | alto |
| 10 | Q-014 | Eventos del sidebar y temas de temporada | Aprobado, pero **aplazado por el propietario** hasta tener un release estable sin reportes | medio |
| 13 | Q-018 / Q-035 | El build del CLI no valida `details.xml` | **Aplicado** (opción A, ciclo 99); archivado | medio |
| 14 | Q-019 (R-4d9e2b61) | Entorno aislado de compilación | **Aplicado** (ciclo 72); seguimiento de R-4d9e2b61 en `docs/bugs_en_observacion.md` | alto |
| 15 | Q-020 | Traducción completa al cambiar de idioma | Aprobado; aplicado en parte (ciclo 114: páginas de detalle de Configuración y sus rótulos de sección) | medio-alto |
| 16 | Q-023 (R-9a4e2c83) | Conectar proyectos a GitHub y extensión CloudCube | Aprobado; pendiente | alto |
| 17 | Q-024 (R-5f1b8d24) | El updater como extensión con notificaciones | Aprobado; pendiente | alto |
| 18 | Q-025 (R-8e6a3c15) | Completar Leviathan y el action bar como control | Aprobado; pendiente | alto |
| 19 | Q-027 (R-7b2c9e51) | Duración mínima del splash y reporte de tirones | **Aplicado** (ciclo 73); seguimiento de R-7b2c9e51 en `docs/bugs_en_observacion.md` | medio |
| 20 | Q-028 (R-9c3f5a28) | Librería de paneles y pestañas verticales | Aprobado; pendiente | alto |
| 23 | Q-031 (R-3b7e2d94) | Addons empaquetados en `lib/addons/` y addons DLL | Aprobado; pendiente | alto |
| 24 | Q-037 (R-7c4b9e36) | Portar el método de compilación y rastreo de la 3.2.6 | Rastreo por fields **aplicado** (ciclo 109, commits `52c97d1` y `ce18b7a`); el método de compilación sigue bloqueado sin la 3.2.6 | alto |
| 25 | Q-041 | Plugin de autoactualización por portal web o git | **Aprobado** (2026-12-02, commit `ef3d70d`, «hazlo inteligente»); pendiente de implementación | alto |

Ya implementados y verificados: la activación de la instancia viva (Q-039 B,
ciclo 107: el segundo arranque trae al frente la ventana abierta por un canal
local), splash dentro de la ventana principal, estilo
UWP (Q-032, ciclo 80), perfil de GitHub como extensión y panel de
cuenta (Q-030, ciclo 78), aislamiento BlindCube/FlatCube y `.blindkpkg`
(Q-005), pruebas previas y diálogo `.env` (Q-006), rediseño de UI (Q-009),
sidebar con hover y modo contraído (Q-010), la ventana con arrastre, snap y
límite de tres gestos (Q-011/F-004, R-6a1f8c23 y R-2f8b6a31), el CLI del
`updater.py` de las plantillas (Q-017, ciclo 70), el entorno de compilación
aislado por proyecto con la tarjeta Red (Q-019, ciclo 72), la duración mínima
del splash con el reporte de tirones (Q-027, ciclo 73) y la página de ayuda
global con buscador (Q-021, ciclo 74). Q-029 (AIDE como chatbot) ya estaba
cubierta por el asistente del ciclo 56 —dos proveedores, clave propia y
contexto saneado—; sólo queda trasladar sus campos a Configuración.

## Periodo de observación y release

- **Seguimiento (fuera de esta cola):** R-6d1e4a83 (issues #19, #29 y #30) sigue el seguimiento en
  `docs/bugs_en_observacion.md` hasta que el próximo reporte `StartupLag` del
  equipo de 2 núcleos confirme la mejora de los ciclos 102, 105, 106 y 110 (este
  último elimina la enumeración y el hash repetidos de fuentes en la fase
  «fuente», R-4f9c2b71).
  R-4d9e2b61 (Q-019), R-7b2c9e51 (Q-027) y R-8c4f1a72 (issue #10) siguen en el
  mismo documento, pendientes de verificación en Windows.
- **Release:** no se prepara todavía: quedan cambios de engine de prioridad alta
  aprobados y pendientes, y falta el periodo sin reportes nuevos. El empaquetado
  `.iflapp` del propio repositorio (`scripts/ci_build.py`) funciona desde la
  corrección de R-8a3d6e15.
