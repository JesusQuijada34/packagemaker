# Cola de bugs y reportes — Influent Package Maker

Última actualización: 2026-11-30 (ciclo 105: se publica en `main` una nueva
mitigación de **R-6d1e4a83** para los issues **#19**, **#29** y **#30** —el
arranque ya no retraduce el árbol cuando el idioma no cambió y las plantillas
de i18n se compilan bajo demanda—; el bug sigue abierto por el tramo
`ventana: páginas`. Siguen abiertos **R-7e3a1b95** (bloqueado por Q-032) y
**R-7c4b9e36** (bloqueado por la 3.2.6).
Fuente: [issue #4 — Backlog de Reportes Técnicos](https://github.com/JesusQuijada34/packagemaker/issues/4),
[issue #11](https://github.com/JesusQuijada34/packagemaker/issues/11),
[issue #13](https://github.com/JesusQuijada34/packagemaker/issues/13),
[issue #14](https://github.com/JesusQuijada34/packagemaker/issues/14),
[issue #15](https://github.com/JesusQuijada34/packagemaker/issues/15) y
[issues #17 a #30](https://github.com/JesusQuijada34/packagemaker/issues?q=is%3Aissue+is%3Aopen)
Rama de trabajo: `main`

Este archivo es la **cola activa**: sólo contiene lo pendiente. Los bugs ya
resueltos se retiran en el mismo ciclo y se archivan en
`docs/bugs_resueltos.md` (índice) y en `CHANGELOG.md`; el detalle y la
conversación quedan en el issue. Las fichas de las aprobaciones del propietario
viven en `CONFIRM.MD`, que es la única autoridad para responderlas.

## Resumen

| ID | Tipo | Prioridad | Estado |
|---|---|---|---|
| R-7e3a1b95 | Bug — el splash no aparece primero: la ventana se pinta antes (issue #17) | Alta | Bloqueado: orden de Q-032; falta captura de Windows |
| R-6d1e4a83 | Bug — arranque con tirones: la fase «ventana» consume la mayor parte (issues #19, #29 y #30) | Alta | Mitigado en parte (ciclo 105: i18n sin retraducción redundante ni compilación masiva); falta `ventana: páginas` |
| R-3c8e4b72 | Mejora — faltan ajustes en Configuración | Baja | Pendiente (mejora sin pregunta) |
| R-7c4b9e36 | Cambio de engine — método de compilación y rastreo de la 3.2.6 (issue #26) | Alta | Q-037 aprueba sólo el rastreo por fields; bloqueado sin la 3.2.6 |
| R-9a4e2c83 | Cambio de engine — GitHub y CloudCube (issue #11) | Media | Aprobado Q-023; pendiente de implementación |
| R-5f1b8d24 | Cambio de engine — updater como extensión (issue #11) | Media | Aprobado Q-024; pendiente de implementación |
| R-8e6a3c15 | Cambio de engine — Leviathan y action bar como control (issue #11) | Media | Aprobado Q-025; pendiente de implementación |
| R-9c3f5a28 | Cambio de engine — librería de paneles y pestañas (issue #14) | Media | Aprobado Q-028; pendiente de implementación |
| R-3b7e2d94 | Cambio de engine — addons en `lib/addons/` y DLL (issue #14) | Media | Aprobado Q-031; pendiente de implementación |

**9 entradas en la cola**: 2 bugs (R-6d1e4a83 mitigado en parte y R-7e3a1b95
bloqueado por la coreografía de Q-032), 1 mejora y 6 cambios de engine (5
aprobados y pendientes, más R-7c4b9e36, que sólo tiene aprobado el rastreo por
fields). En el ciclo 105 se publica una nueva mitigación de R-6d1e4a83 (commit
`3b5b213`): la fase `idioma de la interfaz` deja de recorrer el árbol y de
compilar las 2.129 plantillas de golpe. En el ciclo 104 se archivó R-0b8d2c47
(issue #27) tras publicar el README con capturas e instalación; en el ciclo 103
se archivaron R-4f1c8d27 y R-8a3d6e15 (issue #28) tras publicarlas en `main`.
R-2f9b7c14 sigue en observación por ser de prioridad alta y R-6d1e4a83 sigue
abierto.
Q-013 sigue «aplicada en parte»: la consulta y el aviso de parches ya están en
`main`; la descarga y la aplicación siguen pendientes.
Siguen archivados Q-029 (AIDE en Configuración), Q-030 (perfil como extensión),
Q-022 (addons), Q-021 (ayuda), Q-027 (splash mínimo), Q-019 (entorno aislado),
Q-032 (splash dentro de la ventana), Q-033 (alcance de Q-012), Q-034 A (updater
con `.iflapp`), Q-035 A (build headless con metadatos válidos), Q-038 B (doble
clic diferido de la titlebar) y Q-036 A (superficie y texto de las pestañas).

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
- **Estado:** **bloqueado**. No se puede reproducir el fotograma intermedio en
  Linux/offscreen y cualquier cambio de orden contradice la coreografía de
  Q-032 aprobada por el propietario. Hace falta una captura o grabación del
  arranque en el equipo del reporte (¿se ve la ventana completa, sólo la
  titlebar o el landing?) y el desglose de `StartupTimeline` que ya emite el
  ciclo 84.
- **Solución aplicada:** ninguna todavía (no se toca sin evidencia).
- **Commit / fecha de resolución:** —

### R-6d1e4a83 — Arranque con tirones: la fase «ventana» consume la mayor parte (issues #19, #29 y #30)

- **Usuario:** JesusQuijada34 (issues #19, #29 y #30, reportes automáticos
  `StartupLag`).
- **Fecha del reporte:** 2026-11-28 (#19) y 2026-11-30 (#29 y #30).
- **Prioridad:** Alta.
- **Descripción:** el arranque tarda en dejar lista la interfaz en un equipo de
  2 núcleos con Windows 10. El issue #29 llega con el desglose interno que
  faltaba desde el ciclo 84: interfaz lista en **14,76 s** (commit `9868121`),
  con `ventana: páginas` **4,69 s**, `ventana: tema` **4,16 s**, `idioma de la
  interfaz` 2,20 s, `fuente` 1,23 s, `mostrar` 0,81 s, `compuerta` 0,66 s y
  `ventana: landing` 0,21 s. El issue #30 (commit `34b5b35`, anterior al
  desglose) reporta 13,58 s con `ventana` 8,21 s e `idioma_ui` 2,87 s.
- **Reproducción:** los tiempos de Linux/offscreen no son comparables (aquí la
  ventana tarda ~0,5 s). Se perfila la construcción por fases y con `cProfile`.
- **Evidencia y causa parcial (ciclo 84, medido en offscreen con cProfile e
  instrumentación):**
  1. **i18n cuadrático.** `_lookup_key()` aplanaba el catálogo completo en cada
     `tr()` (y otra vez el de `es` de respaldo): **24.816 aplanados** durante
     construcción + `apply_ui_language` en este equipo (566 consultas). Cada
     `tr()` pagaba O(n) sobre ~1.000 claves.
  2. **QSS releídos del disco.** `qss_loader.read_qss_file()` abría el fichero
     en cada llamada, sin caché: 97 lecturas por ventana. En Windows con
     antivirus cada apertura cuesta más.
  3. **`git rev-parse` en bucle.** El panel Reportes llama a
     `collect_environment()` al construirse y en cada refresco; cada llamada
     lanzaba un subproceso `git` (timeout de 3 s). En Windows el arranque de un
     proceso se nota.
  4. Desglose interno añadido: `ventana_paginas`, `ventana_tema` y
     `ventana_landing`. En offscreen el tramo dominante es `ventana_tema`
     (0,234 s de 0,475 s), que es el pulido de Qt y depende del equipo.
- **Evidencia del ciclo 102 (issue #29, Windows, commit `9868121`):** el tramo
  `ventana: tema` (4,16 s) era el tema aplicado **después** de crear las ocho
  páginas: cada hoja del armazón (`packagemaker_010`, la superficie del stack y
  `applyget` sobre el contenido) obligaba a Qt a re-pulir todo el árbol, y
  `_apply_display_mode_by_name()` añadía otra pasada completa.
- **Resultado medido (offscreen, mismo equipo):** `ventana_tema` 0,228–0,253 s →
  0,091–0,119 s (−58 %); `ventana_paginas` (0,162 s) y `ventana_landing` (0,054 s)
  no cambian; total de construcción 0,73 s → 0,55 s.
- **Evidencia y corrección del ciclo 105 (issue #29, tramo `idioma de la
  interfaz`, 2,20 s):** la ventana se construye ya con `tr()` en el idioma
  activo, pero `main()` llama a `apply_ui_language()` y esa primera llamada
  recorría y retraducía los ~700 widgets para dejarlos igual. Además,
  `lib/live_i18n.py` compilaba de golpe las **2.129 plantillas** de los catorce
  catálogos aunque el texto no fuese una plantilla. Ahora `PackageTodoGUI`
  recuerda el idioma de construcción (`_tree_language`) y sólo recorre el árbol
  cuando el idioma cambió; `template_index()` guarda texto y `_template_match()`
  compila bajo demanda tras descartar con prefijo, sufijo y literal más largo.
- **Resultado medido (offscreen, mismo equipo):** `apply_ui_language()` 0,162 s
  → **0,004 s**; un texto cualquiera compila **0** plantillas en vez de 2.129.
  Prueba `tests/test_startup_i18n_performance.py` (4 casos; dos fallan antes).
- **Estado:** **mitigado en parte**, sigue pendiente. Queda por atacar
  `ventana: páginas` (4,69 s en el equipo del reporte), que es construcción de
  widgets bajo la hoja global. El próximo reporte `StartupLag` dirá cuánto bajan
  `ventana: tema` (ciclo 102) e `idioma de la interfaz` (ciclo 105).
- **Solución aplicada (ciclo 102):** `packagemaker.py` instala el tema del
  armazón antes de construir las páginas y `_apply_display_mode_by_name()`
  refresca sólo el chrome. Mitigación del ciclo 84: `lib/i18n.py`
  (`_flat_catalog` con invalidación por identidad del catálogo),
  `lib/qss_loader.py` (`_TEXT_CACHE` por mtime y tamaño),
  `lib/report_telemetry.py` (`_git_commit_cache`) y
  `lib/startup_timing.py` + `packagemaker.py` (desglose de la fase «ventana»).
- **Solución aplicada (ciclo 105):** `lib/live_i18n.py` (plantillas como texto,
  compilación bajo demanda y guardas baratas) y `packagemaker.py`
  (`_tree_language` y recorrido sólo al cambiar de idioma).
- **Commit / fecha de resolución:** — (mitigaciones de los ciclos 102 y 105,
  commit `3b5b213`; sin cerrar).


## Mejoras pendientes

### R-3c8e4b72 — Faltan ajustes en Configuración

- **Usuario:** JesusQuijada34 (`bugs.txt`, commit `bba72d6`)
- **Fecha del reporte:** 2026-11-25
- **Prioridad:** Baja.
- **Descripción:** agregar más ajustes para que Configuración no quede vacía,
  pero sólo cuando hayan bajado los bugs.
- **Estado:** Pendiente. El propio propietario la condiciona a que bajen los
  bugs; no entra en un ciclo con bugs de prioridad alta abiertos.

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
| 14 | Q-019 (R-4d9e2b61) | Entorno aislado de compilación | **Aplicado** (ciclo 72); R-4d9e2b61 en observación | alto |
| 15 | Q-020 | Traducción completa al cambiar de idioma | Aprobado; aplicado en parte | medio-alto |
| 16 | Q-023 (R-9a4e2c83) | Conectar proyectos a GitHub y extensión CloudCube | Aprobado; pendiente | alto |
| 17 | Q-024 (R-5f1b8d24) | El updater como extensión con notificaciones | Aprobado; pendiente | alto |
| 18 | Q-025 (R-8e6a3c15) | Completar Leviathan y el action bar como control | Aprobado; pendiente | alto |
| 19 | Q-027 (R-7b2c9e51) | Duración mínima del splash y reporte de tirones | **Aplicado** (ciclo 73); R-7b2c9e51 en observación | medio |
| 20 | Q-028 (R-9c3f5a28) | Librería de paneles y pestañas verticales | Aprobado; pendiente | alto |
| 23 | Q-031 (R-3b7e2d94) | Addons empaquetados en `lib/addons/` y addons DLL | Aprobado; pendiente | alto |
| 24 | Q-037 (R-7c4b9e36) | Portar el método de compilación y rastreo de la 3.2.6 | Aprobado **sólo el rastreo por fields**; bloqueado sin la 3.2.6 | alto |

Ya implementados y verificados: splash dentro de la ventana principal, estilo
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

- **Cola:** 9 entradas (ver Resumen). R-6d1e4a83 queda **mitigado en parte**
  en los ciclos 102 y 105: el tema ya no se aplica después de las páginas
  (`ventana: tema` −58 % en offscreen) y el arranque ya no retraduce el árbol ni
  compila las 2.129 plantillas (`apply_ui_language()` 0,162 s → 0,004 s). El
  tramo `ventana: páginas` (4,69 s en el equipo del reporte) sigue siendo el
  mayor y no se cierra sin atacar la construcción de widgets. R-7e3a1b95 queda
  **bloqueado** por el orden aprobado en Q-032. R-7c4b9e36 (issue #26) sólo
  tiene aprobado el rastreo por fields y sigue bloqueado sin la 3.2.6.
  R-4d9e2b61 (Q-019) y R-7b2c9e51 (Q-027) siguen en observación tras
  verificarse con arranques y compilaciones reales. Su seguimiento está en
  `docs/bugs_en_observacion.md`.
- **Release:** no se prepara todavía. El empaquetado `.iflapp` del propio
  repositorio (`scripts/ci_build.py`) ya funciona con la corrección de
  R-8a3d6e15, pero siguen pendientes cambios de engine de prioridad alta y el
  periodo sin reportes nuevos.
- **Nuevo en el ciclo 105:** se publica en `main` (commit `3b5b213`) una nueva
  mitigación de **R-6d1e4a83** (issues #19, #29 y #30). `PackageTodoGUI` guarda
  el idioma con el que construyó el árbol y `apply_ui_language()` sólo lo
  recorre cuando el idioma cambió de verdad; `lib/live_i18n.py` guarda las
  plantillas como texto y compila cada una bajo demanda tras descartarla con
  prefijo, sufijo y literal más largo. Medido en offscreen: `apply_ui_language()`
  0,162 s → 0,004 s y 0 plantillas compiladas para un texto cualquiera (antes
  2.129). Prueba `tests/test_startup_i18n_performance.py` (4 casos; dos fallan
  antes). La suite completa pasa (1.620 casos, 1 omitido) y `pyflakes` queda
  limpio. El issue #29 mantiene abierto el tramo `ventana: páginas`.
- **Nuevo en el ciclo 104:** se publica en `main` la mejora **R-0b8d2c47**
  (issue #27): el `README` gana una sección de **Capturas** con las cinco
  imágenes de `assets/screenshots/` y una sección de **Instalación** para
  macOS, Windows y Linux desde el código fuente, además del modo sin interfaz
  (`--tui`, `--list-compilers`, `--inspect`). Se aclara que el artefacto del
  release es un ZIP del código fuente, no un instalador, y que macOS se
  normaliza a la plataforma `Danenone`. La verificación comprueba que todas
  las rutas de imagen del README existen; no cambia código.
- **Nuevo en el ciclo 103:** se publican en `main` (commit `3cf60a6`) las dos
  correcciones del issue #28 que quedaron preparadas en el ciclo 102:
  R-4f1c8d27 (Nuitka ya no recibe un destino de datos `.`) y R-8a3d6e15
  (`pack_iflapp()` amplía la cabecera para proyectos reales). Se archivan en
  `docs/bugs_resueltos.md`; la suite completa pasa (1616 casos) y `pyflakes`
  queda limpio. Q-040 queda anulada: la política vigente no exige confirmación
  para bugs reproducibles aunque el reporte venga de una cuenta externa.
- **Nuevo en el ciclo 102:** el issue #29 trae el desglose de Windows que
  faltaba desde el ciclo 84 (`ventana: páginas` 4,69 s, `ventana: tema` 4,16 s,
  `idioma de la interfaz` 2,20 s). Se corrige la segunda mitad instalando el
  tema del armazón antes de crear las páginas (`packagemaker.py`) y evitando
  que `_apply_display_mode_by_name()` reaplique el tema; prueba
  `tests/test_startup_theme_before_pages.py` (2 casos, fallan con el código
  anterior). El issue #28 (cuenta externa) destapa dos bugs de empaquetado
  reproducidos: Nuitka recibía un destino de datos `.` (R-4f1c8d27) y
  `pack_iflapp()` no ampliaba la cabecera (R-8a3d6e15).
- **Nuevo en el ciclo 101:** **R-2f9b7c14**, **R-4c8a2f61** y
  **R-5a7d2f16** quedan corregidos, probados y archivados con la **opción A**
  de Q-036. `CONTENT_BG_LIGHT` y `content_surface_stylesheet()` invierten la
  superficie del `QStackedWidget`; `applyget()` resuelve `SURFACE`/`BORDER` con
  los tokens del tema y se retira `color:white` de los estilos de página, así
  que el texto hereda el color del tema (los botones con fondo de color
  conservan el blanco). Pruebas: `tests/test_theme_surfaces.py` (token,
  estilos, `applyget` y píxel del stack en ambos temas). Queda pendiente la
  verificación visual en Windows. Commit `b73bb30`. Los issues #18 y #20 se
  cierran con esa verificación.
- **Nuevo en el ciclo 100:** **R-6c2e4d91** queda corregido, probado y
  archivado con la **opción B** de Q-038. El maximizado del doble clic de la
  titlebar se difiere 300 ms (`DOUBLE_CLICK_MAXIMIZE_DELAY_MS`); si llega el
  tercer gesto, `ImmersiveTitleBar.enter()` cancela el temporizador y se entra
  directo en modo inmersivo, sin maximizado intermedio. Pruebas:
  `tests/test_window_manager_bridge.py::ImmersiveDoubleClickTests::test_double_click_defers_the_maximize`
  y `::test_third_gesture_cancels_the_deferred_maximize` (ambas fallan con el
  código anterior). Queda pendiente la verificación visual en Windows.
- **Nuevo en el ciclo 99:** **R-7f2b9c41** queda corregido, probado y
  archivado con la **opción A** de Q-034. Cada proyecto nuevo (y cada
  reparación que lo eche en falta) recibe `iflapp_format.py`, el mismo lector
  de biblioteca estándar con el que PackageMaker empaqueta y verifica los
  contenedores; `updater.py --install` acepta `.iflapp` v2 (con `--password` si
  está cifrado) y conserva el ZIP histórico. También se aplica **Q-035 A**
  (Q-018): las dos rutas headless (`--buildthis` y `compile`) abortan con
  `[ERROR]` y código 1 si `details.xml` no pasa `validate_build_fields`. **Q-033**
  se archiva como ajuste de alcance de Q-012, sin hilo de guardado. Pruebas:
  `tests/test_template_updater_iflapp.py` (4 casos que ejecutan el updater real)
  y `tests/test_build_validation.py::test_headless_build_aborts_on_invalid_metadata`.
- **Nuevo en el ciclo 98:** **R-4c9e1a72** queda corregido, probado y
  archivado sin tocar el motor. `_ejecutarCreacionProyecto()` y
  `_ejecutarCreacionMexf()` abrían los avisos de sobrescritura y de éxito con
  texto español en duro («Proyecto Existente», «✅ Proyecto Creado», «Archivo
  Existente», «✅ Archivo Creado» y sus mensajes), así que con la interfaz en
  otro idioma el asistente de creación no se traducía. Ocho claves `create.*`
  en los catorce catálogos, con la capa curada de
  `tools/translations_curated.py`; los datos que se escriben en `details.xml`
  y en el `.mexf` no cambian. Pruebas:
  `tests/test_create_project_overwrite_guard.py::test_overwrite_warning_follows_the_language`,
  `::test_success_dialog_follows_the_language` y
  `::test_mexf_dialogs_follow_the_language` (las tres fallan con el código
  anterior).
- **Nuevo en el ciclo 97:** **R-3f7a9c21** y la mejora **R-1d4a7f36** quedan
  corregidos, probados y archivados sin tocar el motor.
  `pmCodeEditor.FileExplorer.set_project_path()` escribía «Sin proyecto» en
  duro, así que la cabecera del explorador se veía en español en los catorce
  idiomas; además `editor.project` y `editor.no_project` seguían en inglés en
  los doce catálogos no ingleses (`editor.project_header` ya estaba traducido;
  «Project» en neerlandés es cognado). El panel usa ahora
  `tr("editor.no_project")` y `_EDITOR_LABELS` en
  `tools/translations_curated.py` aporta las dos claves a los doce idiomas, con
  la regeneración de `lang/*.json`. Prueba:
  `tests/test_editor_file_explorer_i18n.py` (2 casos; ambos fallan con el
  código anterior).
- **Nuevo en el ciclo 96:** **R-6a1f3d82** queda corregido, probado,
  archivado y en observación sin tocar el motor. El diálogo «Abrir con…»
  (`lib/.walkcube/openWithDialog.py`) pasaba a `tr()` el texto español en vez de
  una clave; como esas seis cadenas no existen en `lang/es.json`, el diálogo se
  quedaba en español en todos los idiomas y sólo parecía traducido cuando la
  traducción automática por red estaba activa y disponible. Ahora usa el grupo
  `openwith.*` (siete claves en los catorce catálogos, con las doce capas
  curadas) y reutiliza `common.cancel` y `common.error`. Prueba:
  `tests/test_openwith_dialog_i18n.py`, que construye el diálogo en inglés sin
  caché ni red y falla con el código anterior.
- **Nuevo en el ciclo 95:** **R-4b7c2e19** queda corregido, probado,
  archivado y en observación sin tocar el motor. El título del reporte
  automático de tirones nombraba una fase distinta de la más lenta: el issue #19
  llegó como «[auto] Arranque con tirones (10.3 s en fuente)» cuando el cuerpo
  del mismo issue decía «- ventana: 10.32 s». `startup_lag_report()` calculaba
  los segundos con `max(...)` sobre las fases lentas pero tomaba el nombre de
  `lags[0]` (la primera fase medida, porque `StartupTimeline` guarda el orden
  cronológico). Ahora `max(lags, key=...)` elige la fase y de ella salen nombre
  y segundos; el cuerpo, la huella y el entorno no cambian. Prueba:
  `tests/test_startup_timing.py::TestStartupLagReport::test_title_names_the_slowest_phase_not_the_first`,
  que falla con el código anterior.
- **Nuevo en el ciclo 94:** **R-9e7a4c25** queda corregido, probado,
  archivado y en observación sin tocar el motor. El bug: los tres reportes que
  redacta la aplicación se escribían en español con la interfaz en otro idioma.
  `lib/startup_timing.startup_lag_report()` componía el título («[auto] Arranque
  con tirones (10.3 s en fuente)») y el cuerpo («El arranque de Package Maker
  sufrió tirones.», «Espera mínima del splash: …», «Interfaz lista en: …»,
  «Fases más lentas:», «Errores restantes del arranque:»), y los nombres de fase
  salían con su clave interna (`ventana`, `idioma_ui`, `fuente`);
  `lib/crash_capture` encolaba «Excepción no controlada durante …» y «Aviso
  crítico de Qt:», con el contexto «hilo N»; y
  `lib/github_issue_reporter.report_exception()` describía el issue en vivo en
  español. Nuevas claves `startup.lag_*`, `startup.phase.*`, `crash.uncaught`,
  `crash.qt_warning`, `crash.where.*`, `issue.uncaught` e
  `issue.uncaught_context` en los 14 catálogos, con respaldo en español si el
  catálogo no está cargado; el mapa de contextos vive una sola vez en
  `report_telemetry.context_label()`/`thread_context()`. La huella no cambia con
  el idioma, así que la deduplicación de fallos repetidos sigue intacta. Capa
  curada `REPORT_CURATED` en `tools/translations_issue.py`. Pruebas:
  `tests/test_startup_timing.py::TestStartupLagReportLanguage` (3 casos) y
  `tests/test_report_extension.py::AutomaticReportLanguageTest` (3 casos);
  cinco de las seis fallan con el código anterior.
- **Nuevo en el ciclo 87:** **R-1a7c6d94** (temas de ayuda, issue #22) queda
  implementada, probada y archivada. `lib/help_page.py` pasa de cuatro temas a
  nueve: añade **interfaz** (sidebar, barra de acciones, barra de estado y
  gestos de la titlebar), **artefactos** (cada archivo de la estructura y las
  salidas `.iflapp`/`.blindkpkg`/`.run`), **nombres** (ley canónica y las tres
  plataformas), **entorno aislado** (`build/pm-sandbox` y los modos de red) y
  **comandos** (CLI headless y `--tui`). Los textos viven en `help.topics.*` de
  los 14 catálogos, con `tools/translations_help.py` como capa curada que el
  generador reaplica, y el buscador filtra por título y cuerpo. Pruebas:
  `tests/test_help_page.py::test_reference_topics_explain_artifacts_and_commands`
  y `::test_help_texts_are_translated_in_every_catalog`. No toca compilación,
  empaquetado, blindaje ni el motor: sólo contenido y su catálogo.
- **Nuevo en el ciclo 86:** **R-3d6a8f25** (instancia única, issue #25) queda
  implementada, probada y archivada: `lib/single_instance.py` toma un bloqueo del
  sistema operativo (`flock`/`msvcrt.locking`) sobre un archivo con el PID del
  dueño, y `main()` lo exige en los dos caminos que abren la aplicación (GUI y
  `--tui`), nunca en los comandos del CLI. El kernel libera el bloqueo al morir
  el proceso, así que un cierre forzado no deja la aplicación bloqueada y un
  PID reciclado no finge una instancia viva. Prueba:
  `tests/test_single_instance.py` (11 casos con procesos reales, incluido
  `main()` rechazando el segundo arranque); comprobado además con dos arranques
  manuales offscreen y matando a la primera instancia. No toca compilación,
  empaquetado, blindaje ni el motor: módulo de biblioteca estándar y una
  llamada en `main()`, reversible con `PM_SINGLE_INSTANCE=0`.
- **Nuevo en el ciclo 86:** se abre **Q-039** en `CONFIRM.MD` porque un
  ejecutable de Windows sin consola no muestra el aviso por `stderr`: hay que
  decidir si el segundo arranque enseña un diálogo informativo, enfoca la
  ventana existente o se queda como está. El cerrojo ya funciona; sólo cambia
  cómo se avisa.
- **Nuevo en el ciclo 85:** **R-9b5d3e72** (issue #21) queda corregido y
  archivado. Sólo cambian los tokens y el QSS del marco del sidebar: el borde
  oscuro pasa de `#333333` a blanco y el claro conserva `#D1D1D6`; no toca
  compilación, empaquetado, blindaje ni el motor. Prueba:
  `tests/test_theme_surfaces.py::test_sidebar_edge_is_white_on_dark_and_gray_on_light`
  (muestrea el píxel del borde con la ventana real offscreen; falla con el
  código anterior).
- **Nuevo en el ciclo 85:** el issue #27, abierto por una cuenta externa
  (`JoseSuppini34`), pregunta si el README incluye capturas y pasos de
  instalación. Corresponde a **R-0b8d2c47**, publicada en el ciclo 104 con las
  secciones de capturas e instalación (ver «Nuevo en el ciclo 104»).
- **Nuevo en el ciclo 84:** **R-6d1e4a83** queda mitigado en parte. Tres
  repeticiones medidas desaparecen: el catálogo i18n se aplana una vez por
  idioma, cada QSS se lee una vez mientras no cambie y `git rev-parse` se
  consulta una vez por sesión. Además `main` inyecta en `StartupTimeline` los
  tramos `ventana_paginas`, `ventana_tema` y `ventana_landing`, así que el
  próximo reporte `StartupLag` señalará el tramo culpable. Medido en offscreen:
  ventana −21 %, `idioma_ui` −34 %. No toca compilación, empaquetado ni
  blindaje; es seguro y reversible.
- **Nuevo en el ciclo 84:** **R-7e3a1b95** queda bloqueado sin cambio de
  código. El orden ventana→splash está impuesto por Q-032 (el splash es hijo del
  área de contenido) y la traza offscreen no reproduce el fotograma intermedio.
  Se pide al propietario una captura del arranque y el desglose de
  `StartupTimeline`.
- **Nuevo en el ciclo 83:** **R-4b8e2c76** (issue #17) queda en observación. Sólo
  cambia la coreografía del modo inmersivo de `lib/immersive_titlebar.py`: un
  sondeo del puntero de 80 ms mientras el modo está activo, la ocultación al
  abandonar la barra y la geometría de pantalla completa con vuelta al área
  disponible. No toca compilación, empaquetado ni blindaje, y el estado de la
  ventana sigue siendo coherente con `_pm_maximized`.
- **Nuevo en el ciclo 82:** **R-5e9c1d87** (issue #24) queda en observación. El
  perfil pintaba la tarjeta compacta del sidebar y su propia identidad a la vez
  (dos avatares y dos botones «Salir»), y `save_profile()` no guardaba `extras`,
  así que tras reiniciar el perfil mostraba 0 repositorios y sin biografía. Sólo
  cambia la página Perfil y el almacén de identidad; no toca compilación,
  empaquetado ni blindaje.
- **Nuevo en el ciclo 79:** la vigilancia de parches (Q-013, etapa 1) no cambia
  compilación, empaquetado ni blindaje: sólo hace un `GET` de lectura y avisa.
  No entra en observación porque no sustituye nada; su verificación es la
  consulta real (`up_to_date` con el commit `52e9c89`) y las 30 pruebas nuevas.
- **Nuevo en el ciclo 80:** el splash UWP (Q-032) cambia sólo la coreografía de
  arranque: una ventana, el splash dentro de ella y sin ventanas adicionales.
  No toca compilación, empaquetado ni blindaje; su verificación es la captura
  offscreen (acento exacto en el contenido, titlebar intacta) y las 13 pruebas
  de `tests/test_splash_top_level.py`, incluido un arranque real por
  subproceso.
- **Nuevo en el ciclo 80:** **R-4a9d1c63** (la vigilancia de parches sólo
  consultaba al arrancar) queda en observación con su prueba de regresión. Es
  un método corto en `packagemaker.py` más la constante `CHECK_TICK_SECONDS`;
  no sustituye nada del empaquetado.
- **Nuevo en el ciclo 81:** **R-8b5c1d47** (el subtítulo de la barra mostraba el
  Markdown de los catálogos) queda en observación con su prueba de regresión.
  Sólo cambia cómo se dibuja un texto existente: no toca compilación,
  empaquetado ni blindaje.
- **Nuevo en el ciclo 81:** **Q-029** añade la tarjeta Configuración → AIDE.
  Escribe en `data/pm.data` con el mismo backend que la página AIDE y no envía
  nada a la red por sí misma; no entra en observación como cambio de motor
  porque no altera compilación, empaquetado ni blindaje.
- La bitácora completa de ciclos vive en `docs/ciclos_mantenimiento.md`.

- Octogésimo cuarto ciclo (2026-11-28): sin respuestas nuevas en `CONFIRM.MD`,
  se ataca la fase «ventana» de **R-6d1e4a83** (issue #19) con perfilado. Tres
  repeticiones: `_lookup_key()` aplanaba el catálogo i18n en cada `tr()`
  (24.816 aplanados por arranque), `qss_loader.read_qss_file()` releía el
  fichero en cada widget (97 lecturas) y `collect_environment()` lanzaba
  `git rev-parse` en cada refresco del panel Reportes. Ahora hay caché de
  catálogo aplanado (invalidada por identidad), de texto QSS (por mtime y
  tamaño) y de commit (por sesión), y la ventana mide e inyecta sus tramos
  `ventana_paginas`/`ventana_tema`/`ventana_landing` en el reporte de tirones.
  Medido offscreen: ventana 0,603→0,475 s e `idioma_ui` 0,210→0,139 s. Queda
  mitigado en parte hasta ver el desglose de Windows. **R-7e3a1b95** (splash
  primero) queda bloqueado: el orden está fijado por Q-032 y no se reproduce en
  offscreen. No se prepara release.

- Octogésimo tercer ciclo (2026-11-28): sin reportes nuevos ni respuestas en
  `CONFIRM.MD`, se corrige **R-4b8e2c76**, extraído del issue #17: el modo
  inmersivo ocultaba la titlebar y no la revelaba (el filtro de la ventana no
  veía los `MouseMove` que llegan al contenido), `conceal_titlebar()` no se
  llamaba desde ningún sitio y la ventana se maximizaba al área disponible, así
  que la barra de tareas seguía activa en la franja inferior. Ahora el puntero
  se consulta con un `QTimer` de 80 ms sólo en modo inmersivo, la barra se
  oculta al abandonarla y la ventana cubre la pantalla completa; al salir
  vuelve al área disponible. Queda en observación. El resto del issue #17 se
  reparte entre R-7e3a1b95 (splash), R-6c2e4d91 (gesto de maximizar, con
  Q-038) y R-8f2e5b13 (AIDE). No se prepara release: siguen pendientes los
  cambios de engine aprobados y los bugs de prioridad alta del ciclo 82.

- Octogésimo segundo ciclo (2026-11-28): once reportes nuevos (issues #17–#27)
  registrados; se corrige **R-5e9c1d87** (issue #24: perfil duplicado y recuento
  de repositorios perdido) y pasa a observación. El detalle vive en
