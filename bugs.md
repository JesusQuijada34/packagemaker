# Cola de bugs y reportes — Influent Package Maker

Última actualización: 2026-11-30 (ciclo 102: llegan tres reportes nuevos. Los
issues **#29** y **#30** son reportes automáticos del propietario con el
desglose de Windows que faltaba: `ventana: páginas` 4,69 s y `ventana: tema`
4,16 s. Se corrige la segunda mitad (el tema se instala antes de crear las
páginas) y **R-6d1e4a83** sigue abierto por la primera. El issue **#28** (cuenta
externa) destapa dos bugs reales de empaquetado, ambos reproducidos: Nuitka
recibe un destino de datos `.` y `pack_iflapp()` no amplía la cabecera. Las
correcciones están probadas pero **no publicadas**: esperan revisión del
propietario (Q-040). **R-7c4b9e36** sigue bloqueado por la 3.2.6 y el issue #27
sigue preparado, sin push.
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
| R-6d1e4a83 | Bug — arranque con tirones: la fase «ventana» consume la mayor parte (issues #19, #29 y #30) | Alta | Mitigado en parte (ciclo 102: tema antes de las páginas); falta el nuevo desglose de Windows |
| R-4f1c8d27 | Bug — Nuitka aborta con el destino de datos `.` (issue #28, cuenta externa) | Alta | Corregido y probado; **sin publicar**: espera revisión del propietario (Q-040) |
| R-8a3d6e15 | Bug — `pack_iflapp()` no amplía la cabecera y falla con proyectos reales (issue #28, cuenta externa) | Alta | Corregido y probado; **sin publicar**: espera revisión del propietario (Q-040) |
| R-3c8e4b72 | Mejora — faltan ajustes en Configuración | Baja | Pendiente (mejora sin pregunta) |
| R-0b8d2c47 | Documentación — README con capturas e instalación (issue #27) | Baja | Reporte externo; espera revisión del propietario |
| R-7c4b9e36 | Cambio de engine — método de compilación y rastreo de la 3.2.6 (issue #26) | Alta | Q-037 aprueba sólo el rastreo por fields; bloqueado sin la 3.2.6 |
| R-9a4e2c83 | Cambio de engine — GitHub y CloudCube (issue #11) | Media | Aprobado Q-023; pendiente de implementación |
| R-5f1b8d24 | Cambio de engine — updater como extensión (issue #11) | Media | Aprobado Q-024; pendiente de implementación |
| R-8e6a3c15 | Cambio de engine — Leviathan y action bar como control (issue #11) | Media | Aprobado Q-025; pendiente de implementación |
| R-9c3f5a28 | Cambio de engine — librería de paneles y pestañas (issue #14) | Media | Aprobado Q-028; pendiente de implementación |
| R-3b7e2d94 | Cambio de engine — addons en `lib/addons/` y DLL (issue #14) | Media | Aprobado Q-031; pendiente de implementación |

**12 entradas en la cola**: 4 bugs (R-6d1e4a83 mitigado en parte, R-7e3a1b95
bloqueado por la coreografía de Q-032 y dos de empaquetado corregidos y
probados, a la espera de la revisión del propietario), 1 mejora, 1 tarea de
documentación externa y 6 cambios de engine (5 aprobados y pendientes, más
R-7c4b9e36, que sólo tiene aprobado el rastreo por fields). En el ciclo 102 no
se archiva ninguna corrección: R-2f9b7c14 sigue en observación por ser de
prioridad alta y R-6d1e4a83 sigue abierto. Q-013 sigue «aplicada en parte»: la
consulta y el aviso de parches ya están en `main`; la descarga y la aplicación
siguen pendientes.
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
- **Estado:** **mitigado en parte**, sigue pendiente. Queda por atacar
  `ventana: páginas` (4,69 s en el equipo del reporte), que es construcción de
  widgets bajo la hoja global, y `idioma de la interfaz` (2,20 s). El próximo
  reporte `StartupLag` dirá cuánto baja `ventana: tema`.
- **Solución aplicada (ciclo 102):** `packagemaker.py` instala el tema del
  armazón antes de construir las páginas y `_apply_display_mode_by_name()`
  refresca sólo el chrome. Mitigación del ciclo 84: `lib/i18n.py`
  (`_flat_catalog` con invalidación por identidad del catálogo),
  `lib/qss_loader.py` (`_TEXT_CACHE` por mtime y tamaño),
  `lib/report_telemetry.py` (`_git_commit_cache`) y
  `lib/startup_timing.py` + `packagemaker.py` (desglose de la fase «ventana»).
- **Commit / fecha de resolución:** — (mitigación del ciclo 102, sin cerrar).

### R-4f1c8d27 — Nuitka aborta si `details.xml` viaja con destino `.` (issue #28)

- **Usuario:** MaribelAguilera34 (issue #28), cuenta externa.
- **Fecha del reporte:** 2026-11-30
- **Prioridad:** Alta (rompe la compilación con el backend por defecto).
- **Descripción:** al compilar con Nuitka, la compilación termina con código 1:
  `FATAL: Error, cannot add data file with '.' path, as it contains illegal
  suffix '.'` («API embebida: Assertion Error»).
- **Pasos para reproducirlo:** cualquier proyecto con `details.xml` compilado
  con el backend `nuitka`; sin GUI:
  `EmbeddedNuitka().build_arguments(script_path=..., output_name=...,
  output_dir=..., add_data=[("<ruta>/details.xml", ".")])`.
- **Causa raíz:** `lib/blindcubeEngine/BuildThread.py` añade
  `(details.xml, ".")` porque PyInstaller acepta `.` como raíz del bundle, y
  `nuitka_embedded.build_arguments()` traducía el par tal cual a
  `--include-data-files=<ruta>=.`. Nuitka exige un nombre de destino y rechaza
  el sufijo `.`.
- **Solución aplicada:** `build_arguments()` traduce los destinos vacíos o `.`
  al nombre del fichero (raíz del bundle). Cubre la GUI, `iflapp_ide` y el
  sandbox, que reutiliza esa función.
- **Prueba:** `tests/test_nuitka_backend_arguments.py::NuitkaArgumentTests::test_data_files_never_use_a_bare_dot_destination`
  (falla con el código anterior).
- **Estado:** corregido y probado en el árbol de trabajo; **no publicado** hasta
  que lo revise el propietario (Q-040).
- **Commit / fecha de resolución:** — (pendiente de publicación).

### R-8a3d6e15 — `pack_iflapp()` no amplía la cabecera y falla con proyectos reales (issue #28)

- **Usuario:** MaribelAguilera34 (issue #28), cuenta externa.
- **Fecha del reporte:** 2026-11-30
- **Prioridad:** Alta (bloquea el empaquetado `.iflapp` y la release).
- **Descripción:** al empaquetar, `IflappError: La cabecera excede el tamaño
  reservado.`
- **Pasos para reproducirlo:** empaquetar una carpeta con más de ~27 ficheros,
  p. ej. `python scripts/ci_build.py` sobre el propio repositorio, que falla en
  `pack_iflapp(Path("."), ...)`.
- **Causa raíz:** el bucle de ajuste de `pack_iflapp()` llamaba a
  `_build_header_blob()` —que **lanza** la excepción si el JSON no cabe— antes
  de ampliar `header_len`, así que la rama de crecimiento nunca se ejecutaba:
  cualquier manifiesto mayor de 4 KiB abortaba en la primera vuelta. Además el
  ajuste no reservaba los 64 hex de la firma, que se escriben después del bucle.
- **Solución aplicada:** el bucle mide el JSON con `_header_json_length()` y
  reserva `_SIGNATURE_HEX_LEN` (64) antes de decidir; si no cabe, amplía
  `header_len` a `HEADER_ALIGN` y vuelve a intentarlo.
- **Pruebas:** `tests/test_iflapp_format.py::LargeManifestHeaderTests`
  (paquetes de 1, 27, 60 y 120 ficheros que se empaquetan y verifican, y la
  cabecera reserva la firma). Con el código anterior, 93 de 119 tamaños fallan.
  También se comprobó que el repositorio completo se empaqueta y verifica
  (`verify_iflapp()["valid"] is True`).
- **Estado:** corregido y probado en el árbol de trabajo; **no publicado** hasta
  que lo revise el propietario (Q-040).
- **Commit / fecha de resolución:** — (pendiente de publicación).

## Mejoras pendientes

### R-3c8e4b72 — Faltan ajustes en Configuración

- **Usuario:** JesusQuijada34 (`bugs.txt`, commit `bba72d6`)
- **Fecha del reporte:** 2026-11-25
- **Prioridad:** Baja.
- **Descripción:** agregar más ajustes para que Configuración no quede vacía,
  pero sólo cuando hayan bajado los bugs.
- **Estado:** Pendiente. El propio propietario la condiciona a que bajen los
  bugs; no entra en un ciclo con bugs de prioridad alta abiertos.

### R-0b8d2c47 — README con capturas e instalación (issue #27)

- **Usuario:** JoseSuppini34 (issue #27), cuenta externa.
- **Fecha del reporte:** 2026-11-28
- **Prioridad:** Baja.
- **Descripción:** pregunta si el README está completo para leer con capturas
  de la aplicación y pide pasos de instalación.
- **Estado:** pendiente de revisión del propietario (el reporte no es suyo). Se
  responde al issue con la información disponible; no se modifica el README sin
  su visto bueno.
- **Solución aplicada:** ninguna todavía.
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

## En observación

Las correcciones aplicadas y probadas se archivan en `CHANGELOG.md` (detalle) y
en `docs/bugs_resueltos.md` (índice); su conversación queda en el issue. Cuando
reaparezca un caso archivado, se vuelve a abrir aquí con su ID y la referencia
al ciclo anterior.

| ID | Título | Prioridad | Corregido | Prueba de regresión |
|---|---|---|---|---|
| R-2f9b7c14 | El tema claro no se aplicaba al contenido (issue #18, Q-036 A) | Alta | ciclo 101, 2026-11-30, commit `b73bb30` | `tests/test_theme_surfaces.py::test_content_surface_paints_light_and_dark`, `::test_page_text_styles_do_not_force_white_text` |
| R-7f2b9c41 | El updater de los proyectos no podía instalar un `.iflapp` (Q-034 A) | Alta | ciclo 99, 2026-11-29 | `tests/test_template_updater_iflapp.py` (4 casos) |
| R-4c9e1a72 | Los avisos del asistente de creación seguían en español | Baja | ciclo 98, 2026-11-29, commit `27227ca` | `tests/test_create_project_overwrite_guard.py::test_overwrite_warning_follows_the_language`, `::test_success_dialog_follows_the_language`, `::test_mexf_dialogs_follow_the_language` |
| R-3f7a9c21 | La cabecera del explorador del editor decía «Sin proyecto» en todos los idiomas | Baja | ciclo 97, 2026-11-29, commit `f64c65f` | `tests/test_editor_file_explorer_i18n.py` |
| R-6a1f3d82 | El diálogo «Abrir con…» sólo se traducía con la traducción automática activada | Media | ciclo 96, 2026-11-29, commit `d703aaa` | `tests/test_openwith_dialog_i18n.py` |
| R-4b7c2e19 | El título del reporte de tirones nombraba la primera fase medida, no la más lenta (issue #19) | Media | ciclo 95, 2026-11-29, commit `ea4eb9e` | `tests/test_startup_timing.py::TestStartupLagReport::test_title_names_the_slowest_phase_not_the_first` |
| R-9e7a4c25 | Los reportes automáticos se redactaban en español con otra interfaz | Media | ciclo 94, 2026-11-29, commit `75af230` | `tests/test_startup_timing.py::TestStartupLagReportLanguage`, `tests/test_report_extension.py::AutomaticReportLanguageTest` |
| R-5b8d1c74 | El texto del issue de reporte seguía en español con otra interfaz | Media | ciclo 93, 2026-11-29 | `tests/test_report_extension.py::test_body_headings_follow_the_interface_language`, `::test_unknown_environment_value_follows_the_interface_language` |
| R-4b8e2c76 | Modo inmersivo: la titlebar no se revelaba, el icono de salir era inalcanzable y la ventana no cubría la barra de tareas (issue #17) | Alta | ciclo 83, 2026-11-28 | `tests/test_immersive_fullscreen.py` |
| R-5e9c1d87 | Perfil duplicado (avatar y «Salir» dos veces) y recuento de repositorios perdido (issue #24) | Alta | ciclo 82, 2026-11-28 | `tests/test_profile_page.py::test_profile_page_draws_a_single_identity_and_logout`, `::test_profile_extras_survive_the_store_round_trip` |
| R-8b5c1d47 | El subtítulo de la barra mostraba el Markdown de los catálogos | Baja | ciclo 81, 2026-11-28 | `tests/test_activity_bar_and_subtitle.py::test_subtitle_renders_the_catalog_markdown` |
| R-4a9d1c63 | La vigilancia de parches sólo consultaba al arrancar (Q-013, etapa 1) | Media | ciclo 80, 2026-11-28 | `tests/test_patch_watch_ui.py::test_watch_rechecks_on_a_timer_without_user_action` |
| R-8d3f6a21 | El backend Nuitka no podía compilar (opciones inválidas y API embebida sin proteger) | Alta | ciclo 66, 2026-11-26 | `tests/test_nuitka_backend_arguments.py` |
| R-7d4b2c95 | Maximizar o restaurar congelaba la interfaz (~270 ms por gesto) | Alta | ciclo 67, 2026-11-26 | `tests/test_maximize_without_theme_reapply.py` |
| R-3e7d1c58 | `compile-only` no retiraba el fuente del paquete | Media | ciclo 68, 2026-11-27 | `tests/test_hardening.py::CompileOnlySourceRemovalTests` |
| R-7c4a1e95 | La interfaz se congelaba al guardar ajustes (~120 ms por re-pulido redundante) | Alta | ciclo 69, 2026-11-27 | `tests/test_settings_save_repolish.py` |
| R-6b4d2f81 | Las cuatro ventanas del updater morían al construirse (`Qt.WindowFlags`, `is_main`, `set_color`, `setValue`) | Alta | ciclo 71, 2026-11-27 | `tests/test_updater_windows_construct.py` |
| R-3a9c6e28 | El updater de plantilla creaba la `QApplication` en el hilo de vigilancia | Media | ciclo 71, 2026-11-27 | `tests/test_template_updater_gui_thread.py` |
| R-4d9e2b61 | El build no usaba un entorno aislado por proyecto (Q-019) | Alta | ciclo 72, 2026-11-27 | `tests/test_build_sandbox.py`, `tests/test_settings_navigation_bar.py` |
| R-7b2c9e51 | El splash se retiraba antes de que la interfaz estuviera dibujada y los tirones del arranque no se reportaban (Q-027) | Alta | ciclo 73, 2026-11-27 | `tests/test_startup_timing.py` |
| R-5c9a3e17 | El splash era una ventana propia a pantalla completa en vez de vivir dentro de la ventana (Q-032) | Media | ciclo 80, 2026-11-28 | `tests/test_splash_top_level.py` |
| R-8c4f1a72 | La pestaña Reportes rompía el fondo, el scrollbar no se leía y la tabla del entorno no se enriquecía (issue #10) | Media | ciclo 55, 2026-11-25 | `tests/test_report_page_ui.py` |

> R-8c4f1a72 se recupera en esta tabla del ciclo 85: la corrección está en `main`
> desde el ciclo 55 (`b5378ad`) y sigue **pendiente de la comprobación visual en
> Windows** del propietario, así que el issue #10 continúa abierto y el caso no
> debe perderse de la trazabilidad.

## Periodo de observación y release

- **Cola:** 12 entradas (ver Resumen). R-6d1e4a83 queda **mitigado en parte**
  en el ciclo 102: el tema ya no se aplica después de las páginas, así que
  `ventana: tema` baja un 58 % en offscreen, pero `ventana: páginas` (4,69 s en
  el equipo del reporte) sigue siendo el tramo mayor y no se cierra sin el
  nuevo desglose. R-7e3a1b95 queda **bloqueado** por el orden aprobado en
  Q-032. R-7c4b9e36 (issue #26) sólo tiene aprobado el rastreo por fields y
  sigue bloqueado sin la 3.2.6. R-4f1c8d27 y R-8a3d6e15 (issue #28) están
  corregidos y probados, pero no se publican sin la revisión del propietario
  (Q-040). R-4d9e2b61 (Q-019) y R-7b2c9e51 (Q-027) siguen en observación tras
  verificarse con arranques y compilaciones reales.
- **Release:** no se prepara. R-8a3d6e15 demuestra que el empaquetado `.iflapp`
  del propio repositorio (`scripts/ci_build.py`) falla hoy; hasta publicar su
  corrección no hay release posible, y siguen pendientes cambios de engine de
  prioridad alta y el periodo sin reportes nuevos.
- **Nuevo en el ciclo 102:** el issue #29 trae el desglose de Windows que
  faltaba desde el ciclo 84 (`ventana: páginas` 4,69 s, `ventana: tema` 4,16 s,
  `idioma de la interfaz` 2,20 s). Se corrige la segunda mitad instalando el
  tema del armazón antes de crear las páginas (`packagemaker.py`) y evitando
  que `_apply_display_mode_by_name()` reaplique el tema; prueba
  `tests/test_startup_theme_before_pages.py` (2 casos, fallan con el código
  anterior). El issue #28 (cuenta externa) destapa dos bugs de empaquetado
  reproducidos: Nuitka recibía un destino de datos `.` (R-4f1c8d27) y
  `pack_iflapp()` no ampliaba la cabecera (R-8a3d6e15). Ambas correcciones están
  en el árbol de trabajo con pruebas que fallan antes del arreglo, pero **no se
  publican** hasta que el propietario las revise en Q-040.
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
  instalación. Corresponde a **R-0b8d2c47**, que ya espera la revisión del
  propietario: se responde con el estado real y no se hace push de la mejora de
  documentación sin su visto bueno.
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
