# Cola de bugs y reportes — Influent Package Maker

Última actualización: 2026-12-02 (ciclo 125: se atendió la sugerencia del
issue #38 —arranque animado desde abajo, **R-8a3c5e17**—; la cola de pendientes
no cambia. Ciclo 124: sin reportes nuevos ni respuestas
en `CONFIRM.MD`. Se avanzó **R-9f3c1d58**: la familia `.mexf`/`.asksome` del
CLI —`--compile-mexf`, `--debug-mexf`, `--install-asksome`,
`--uninstall-asksome`, `--list-asksome` y `--build-removeme`— ya responde en el
idioma elegido, y los informes de compiladores y motores traducen el estado
«no instalado» y las notas de los motores. Sigue pendiente **R-9f3c1d58** sólo
por las descripciones de `--help`, y **R-7e3a1b95** sigue bloqueado a la espera
de la captura del arranque en Windows. El seguimiento de **R-6d1e4a83**,
**R-4f9c2b71** y **R-2c7d9f41** vive en `docs/bugs_en_observacion.md`.)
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
| R-7c4b9e36 | Cambio de engine — método de compilación y rastreo de la 3.2.6 (issue #26) | Alta | Rastreo por fields **aplicado** (ciclo 109); el método de compilación sigue bloqueado sin la 3.2.6 |
| R-9a4e2c83 | Cambio de engine — GitHub y CloudCube (issue #11) | Media | Aprobado Q-023; pendiente de implementación |
| R-5f1b8d24 | Cambio de engine — updater como extensión (issue #11) | Media | Aprobado Q-024; pendiente de implementación |
| R-8e6a3c15 | Cambio de engine — Leviathan y action bar como control (issue #11) | Media | Aprobado Q-025; pendiente de implementación |
| R-9c3f5a28 | Cambio de engine — librería de paneles y pestañas (issue #14) | Media | Aprobado Q-028; pendiente de implementación |
| R-3b7e2d94 | Cambio de engine — addons en `lib/addons/` y DLL (issue #14) | Media | Aprobado Q-031; pendiente de implementación |
| Q-041 | Cambio de engine — plugin de autoactualización por portal web o git (issue #32) | Media | Pendiente de aprobación en `CONFIRM.MD` |
| R-9f3c1d58 | Mejora — mensajes del CLI headless en español (issue #14, Q-020) | Baja | Parcial: órdenes documentadas, familia del shell, familia del IDE (ciclos 120-123) y familia .mexf/.asksome más textos de bibliotecas (124) traducidas; sólo quedan las descripciones de `--help` |

**9 entradas en la cola**: 1 bug (R-7e3a1b95, bloqueado por la coreografía de
Q-032), 7 cambios de engine (5 aprobados y pendientes, más R-7c4b9e36, cuyo
rastreo por fields ya está en `main` y sólo espera el método de compilación de la
3.2.6, más Q-041, pendiente de aprobación) y 1 mejora de traducciones parcial
(R-9f3c1d58: la ventana del editor, el CLI de las órdenes documentadas, la
familia del shell, la del IDE y la de `.mexf`/`.asksome` ya siguen el idioma,
ciclos 118-124; sólo quedan las descripciones de `--help`).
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
