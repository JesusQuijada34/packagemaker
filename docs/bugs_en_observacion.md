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
| R-7a9c3e51 | AIDE pedía el modelo «auto» y fallaba con «Auto couldn't pick a model: the routing service is unavailable»; ahora normaliza los enrutadores, elige siempre un modelo concreto y explica el fallo de routing (issues #79 y #80) | Alta | ciclo 155, 2026-12-05, commit `ce7c9f5` | `tests/test_aide_backend.py::CopilotModelResolutionTest` (auto nunca se pide, modelo concreto sustituye al enrutador, routing se explica) y `tests/test_aide_chat.py::test_routing_failure_is_explained_without_the_traceback`. Falta la confirmación del usuario en Windows con su cuenta de Copilot. |
| R-4b2d8f60 | La interfaz se congelaba al abrir AIDE y al enviar: el SDK se importaba en el hilo de la GUI y el contexto se recorría antes de lanzar el hilo; ahora usa `find_spec` y recolecta el contexto en el hilo `pm-aide` (issues #79 y #80) | Alta | ciclo 155, 2026-12-05, commit `ce7c9f5` | `tests/test_aide_backend.py::CopilotModelResolutionTest::test_availability_check_does_not_import_the_sdk`, `tests/test_aide_chat.py::test_context_is_collected_in_the_background_thread` y `::test_send_asks_the_backend_to_collect_the_context`. Falta la confirmación del usuario en el equipo Windows del reporte. |
| R-6f2a9d17 | AIDE enviaba el modelo `gpt-5.4`, que Copilot no conoce; ahora elige un modelo real del SDK y, si ninguno sirve, explica cuáles hay y dónde cambiarlo (issues #71 y #77) | Alta | ciclo 154, 2026-12-04 | `tests/test_aide_backend.py::CopilotModelResolutionTest` (9 casos), `::ModelSettingsTest`, `::ModelErrorCatalogTest` y `tests/test_aide_chat.py::test_model_failure_explains_how_to_fix_it`. Falta la confirmación del usuario en Windows con su cuenta de Copilot. |
| R-7b3e2d18 | El reporte `StartupLag` descartaba el retraso real de la compuerta y cobraba el cierre de la cortina a «notificaciones» (issue #53) | Media | ciclo 146, 2026-12-03 | `tests/test_startup_timing.py::TestSplashWaiter::test_overshoot_measures_only_the_excess`, `::TestStartupLagReport::test_extra_splash_wait_is_reported_with_its_label` y `::TestStartupLagWiring::test_main_reports_the_curtain_excess_beyond_the_pacing`. Falta el próximo `StartupLag` del equipo Windows para ver cuánto pesa `espera_extra` y cuánto `splash_fade`. |
| R-4a7c2e91 | Configuración → Notificaciones y avisos: el estilo PushBox/iOS no se aplicaba y la fuente elegida no se veía al instante (issue #49) | Media | ciclo 138, 2026-12-03 | `tests/test_settings_fonts_and_notifications.py` (estilo iOS modal, aviso forzado, pila QSS y repintado) y `tests/test_pushbox_notifications.py`. Falta la confirmación visual en Windows. |
| R-2f8d6c14 | El reporte `StartupLag` cobraba la espera del splash a «notificaciones» (issues #50 y #52) | Media | ciclo 138, 2026-12-03 | `tests/test_startup_timing.py::TestStartupTimeline::test_reset_discards_deliberate_pacing`. Falta el próximo `StartupLag` del equipo Windows para confirmar el desglose. |
| R-8a3c5e17 | El arranque no se veía deslizarse desde abajo: la animación se agotaba antes del primer fotograma y fundía una ventana translúcida (issue #38) | Media | ciclo 125, 2026-12-02 | `tests/test_startup_entrance_animation.py` (4 casos). Falta la confirmación visual en el equipo Windows del reporte. |
| R-2b9e4c17 | La notificación no cabía en su ventana translúcida y Windows rechazaba cada fundido (`UpdateLayeredWindowIndirect failed`, `bugs.txt`) | Media | ciclo 121, 2026-12-01 | `tests/test_notification_window_geometry.py` (5 casos). Falta la confirmación visual en Windows y la traza del aviso `must be a top level window` del mismo registro. |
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

> R-6d1e4a83 salió de esta tabla en el ciclo 127: el reporte #37 volvió a
> mostrar tirones (`ventana` 3,03 s, `ventana: páginas` 1,50 s), así que el caso
> se reabrió en `bugs.md` con su ID. El detalle de los tramos anteriores sigue
> en `CHANGELOG.md` (ciclos 102, 105, 106, 110 y 115).
