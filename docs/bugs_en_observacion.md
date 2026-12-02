# Bugs en observación — Influent Package Maker

Correcciones ya aplicadas y probadas, pendientes de confirmación visual o de
que pase el periodo de observación. **Este archivo no se lee en los ciclos de
mantenimiento**: el seguimiento vive en el issue y el detalle en
`CHANGELOG.md`. `bugs.md` solo contiene pendientes.

Las correcciones aplicadas y probadas se archivan en `CHANGELOG.md` (detalle) y
en `docs/bugs_resueltos.md` (índice); su conversación queda en el issue. Cuando
reaparezca un caso archivado, se vuelve a abrir aquí con su ID y la referencia
al ciclo anterior.

| ID | Título | Prioridad | Corregido | Prueba de regresión |
|---|---|---|---|---|
| R-8a3c5e17 | El arranque no se veía deslizarse desde abajo: la animación se agotaba antes del primer fotograma y fundía una ventana translúcida (issue #38) | Media | ciclo 125, 2026-12-02 | `tests/test_startup_entrance_animation.py` (4 casos). Falta la confirmación visual en el equipo Windows del reporte. |
| R-2b9e4c17 | La notificación no cabía en su ventana translúcida y Windows rechazaba cada fundido (`UpdateLayeredWindowIndirect failed`, `bugs.txt`) | Media | ciclo 121, 2026-12-01 | `tests/test_notification_window_geometry.py` (5 casos). Falta la confirmación visual en Windows y la traza del aviso `must be a top level window` del mismo registro. |
| R-6d1e4a83 | Arranque con tirones: la fase «ventana» consumía casi todo (issues #19, #29, #30 y #33) | Alta | ciclos 102, 105, 106 y 115, 2026-12-01, commit `e8c4e19` | `tests/test_lazy_pages_startup.py` (6 casos), `tests/test_startup_theme_before_pages.py`, `tests/test_startup_i18n_performance.py`, `tests/test_session_cache.py`, `tests/test_landing_ghost_overlay.py` |
| R-2c7d9f41 | El landing de login tapaba la cortina del splash y el desvanecido no se veía (issue #17) | Media | ciclo 116, 2026-12-01 | `tests/test_splash_curtain_order.py` (4 casos) |
| R-4f9c2b71 | Arranque: la fase «fuente» enumeraba las familias seis veces y hasheaba 4 MB por resolución (issues #19, #29 y #30) | Media | ciclo 110, 2026-11-30 | `tests/test_font_startup_caching.py` (4 casos) |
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

> R-6d1e4a83 se corrigió en cuatro tramos medibles: el tema del armazón se
> instala antes de crear las páginas (ciclo 102), la fase «idioma de la
> interfaz» no retraduce el árbol ni compila las 2.129 plantillas (ciclo 105) y
> el arranque construye sólo la primera página (ciclo 106: `ventana: páginas`
> 0,131 s → 0,021 s en offscreen). El ciclo 110 añade R-4f9c2b71: la fase
> «fuente» ya no enumera las familias seis veces ni hashea los ~4 MB de fuentes
> en cada resolución (6 → 1 enumeraciones, 15 → 5 verificaciones por arranque).
> El issue #33 confirma la mejora en el equipo del reporte: «interfaz lista» en
> 3,46 s (antes 14,76 s), con `ventana` 1,45 s, `compuerta` 0,78 s, `fuente`
> 0,54 s y `mostrar` 0,41 s. El ciclo 115 ataca dos trabajos repetidos de ese
> desglose: `restore_cached_session()` ya no descifra la caché (PBKDF2 de
> 120.000 iteraciones) ni reescribe `pm.data` cuando la sesión ya está en
> `pm.data`, la caché se descifra una sola vez por proceso y el landing de
> login ya no se construye si hay sesión cacheada (`ventana: landing` 0,19 s).
> Medido en offscreen: ventana 0,077 s → 0,028 s y compuerta 0,0205 s →
> 0,0001 s. Falta la confirmación del próximo `StartupLag` en el equipo del
> reporte. Si vuelve a aparecer, se reabre con su ID.
