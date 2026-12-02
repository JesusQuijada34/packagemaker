# Historial completo de confirmaciones — Influent Package Maker

Archivo histórico. El resumen vive en `CONFIRM.MD`; este archivo conserva el
detalle completo de cada pregunta resuelta. No se lee en los ciclos.

## Historial

### Q-012 — Tareas en segundo plano, barra marquee y PushBox
- **Tipo:** mejora
- **Fecha:** 2026-11-23
- **Qué se propone:** que las acciones largas no cuelguen la interfaz; mientras
  haya trabajo, animar una barra marquee fina bajo todas las barras de acción y
  sustituir el diálogo iOS por notificaciones nativas («PushBox») elegibles en
  «Aspecto → PushBox».
- **Respuesta del propietario (JesusQuijada34):** `[x] SÍ`  `[ ] NO`
- **Decisión:** aprobada el 2026-11-25 (commit `bba72d6`) y confirmada en
  **F-005** el 2026-11-26 (commit `73dcdcd`). El congelado original
  (R-7c4a1e95) se corrigió en el ciclo 69 sin hilo de escritura. La barra
  marquee global se aplicó en el ciclo 129 (R-2d8e6f14) y **PushBox** en el
  ciclo 130: `lib/pushbox.py` expone `show_progress()` con la misma interfaz que
  `IOSProgressDialog`, la preferencia `notification_style` (`ios`/`pushbox`)
  vive en `data/pm.data` y se elige en «Aspecto», y
  `lib/notificationSystem.py` permite actualizar título, mensaje y progreso en
  vivo (`set_title`/`set_message`/`set_indeterminate`/`set_progress`).
  Verificado con `tests/test_pushbox_notifications.py` (12 casos). Al probarlo
  se corrigió además R-6f2b9d41 (filtro de eventos huérfano al cerrar el
  diálogo iOS con el desenfoque de `leviathan_ui`).

### Q-039 — Cómo avisa del segundo arranque la instancia única (issue #25)
- **Tipo:** mejora
- **Fecha:** 2026-11-28
- **Qué se propone:** el ciclo 86 ya limita el programa a una instancia
  (`lib/single_instance.py`). Faltaba decidir cómo avisar del segundo arranque:
  **A)** diálogo modal, **B)** traer al frente la ventana abierta por un canal
  entre procesos o **C)** dejarlo en el aviso por `stderr`.
- **Respuesta del propietario (JesusQuijada34):** `[X, B] SÍ`  `[ ] NO` (indica A, B o C en una nota)
- **Decisión:** aprobada con la **opción B** el 2026-11-29 (commit `501e5e0`,
  autoría verificada con la API de GitHub) e **implementada** el 2026-11-30 en
  el ciclo 107 (commit `2648c23`). `lib/single_instance.py` añade
  `activation_name()`, `start_activation_server()` y
  `notify_running_instance()`; `claim_or_exit()` avisa por el canal antes de
  salir y `PackageTodoGUI.install_activation_server()` escucha y llama a
  `bring_to_front()`. El nombre del canal se deriva de la ruta del cerrojo, así
  que dos usuarios o instalaciones no se mezclan; sin Qt se conserva el aviso
  por `stderr`. Verificado con `tests/test_single_instance_activation.py`
  (6 casos: nombre del canal, callback, proceso aparte, ventana real y
  `claim_or_exit`). Queda pendiente la prueba en un ejecutable de Windows.

### Q-036 — Q-026: ¿se invierte también la superficie y el texto de las pestañas?
- **Tipo:** aclaración de una aprobación existente (Q-026)
- **Fecha:** 2026-11-27
- **Qué se propone:** Q-026 está marcada `[x] SÍ`. En el ciclo 75 se aplicó la
  mitad segura —sidebar blanco translúcido en claro y oscuro en oscuro— y se
  comprobó que invertir también la superficie de las pestañas **deja el texto
  invisible**: las páginas usan ~40 estilos con `color:white` en
  `lib/fluent_theme.py` (título, etiquetas, descripción y grupos). Elige:
  - **A (completo):** invertir la superficie de las pestañas y refactorizar
    esos ~40 estilos a tokens de texto por tema (gris oscuro en claro, gris
    claro en oscuro). Cambio visual amplio; requiere verificación en Windows.
  - **B (sólo sidebar):** dejar las pestañas oscuras en ambos temas y conservar
    únicamente el sidebar translúcido (estado actual del ciclo 75).
  - **C (superficie sin texto):** invertir sólo el fondo de las pestañas y
    mantener el texto actual; **no recomendado**, oculta el texto en claro.
- **Archivos/componentes afectados:** `lib/fluent_theme.py` (estilos
  `packagemaker_0xx`), `lib/design_tokens.py` (`CONTENT_BG`,
  `CONTENT_BG_LIGHT`), `source/qss/qwidget.qss`, `packagemaker.py`
  (`apply_theme`), `tests/test_theme_surfaces.py`.
- **Riesgo y efectos secundarios:** A es un cambio visual amplio con riesgo
  medio de contraste en algunas páginas y no se puede verificar el blur de
  Windows en Linux; B no cambia nada más; C rompe la legibilidad.
- **Nota del ciclo 82 (evidencia nueva, issues #18, #20 y #21):** el propietario
  reporta que «todo se ve oscuro estando en modo claro» (#18), que las pestañas
  deben invertirse con el tema (#20) y que el borde del sidebar debe ser gris en
  claro y blanco en oscuro (#21). Medido en offscreen con tema claro:
  `system_theme_mode()` devuelve `light`, el sidebar resuelve
  `rgba(255,255,255,0.45)` (alfa 177) y la hoja del `central` lleva `#F5F7FB`,
  pero el `QStackedWidget` del contenido conserva `#1c1c1e` porque
  `packagemaker_008` usa `CONTENT_BG` literal; al forzar el fondo claro, los
  títulos de página (`color:white`) desaparecen. Es exactamente el escenario de
  la opción C ya descartada. Para arreglar el #18 hay que hacer A (o dejar B y
  cerrar el #18 como «no aplicable»); confirma cuál.
- **Respuesta del propietario (JesusQuijada34):** `[X, A] SÍ`  `[ ] NO` (indica A, B o C en una nota)
- **Estado:** aprobada con la **opción A** el 2026-11-29 (commit `501e5e0`, autoría verificada con la API de GitHub) e **implementada** el 2026-11-30 en el ciclo 101 (commit `b73bb30`, R-2f9b7c14, R-4c8a2f61 y R-5a7d2f16): `CONTENT_BG_LIGHT` y `content_surface_stylesheet()` invierten la superficie del stack, `applyget()` resuelve `SURFACE`/`BORDER` por tema y el texto de página hereda el color. Verificado con `tests/test_theme_surfaces.py`; queda pendiente la comprobación visual del blur en Windows.


### Q-026 — Sidebar translúcido y colores de pestañas por tema
- **Tipo:** mejora
- **Fecha:** 2026-11-25
- **Qué se propone:** el issue #11 concreta el fondo translúcido de R-5a7d2f16:
  sidebar con fondo blanco translúcido para combinar con el blur y mantener la
  legibilidad, y pestañas en gris claro con texto gris en modo claro,
  invertido en modo oscuro.
- **Archivos/componentes afectados:** `lib/design_tokens.py`,
  `source/qss/qwidget.qss`, `source/qss/qframe.qss`, `lib/SidebarItem.py`,
  `packagemaker.py`, `tests/`.
- **Riesgo y efectos secundarios:** medio; cambios visuales amplios y
  dependencia del blur del sistema operativo, que no se puede verificar en
  Linux.
- **Respuesta del propietario (JesusQuijada34):** `[x] SÍ`  `[ ] NO`
- **Aplicación:** ciclo 75 — sidebar translúcido blanco/oscuro y corrección del
  fondo QSS (commit `804c50c`); ciclo 101 — superficie y texto de las pestañas
  (commit `b73bb30`, Q-036 A).
- **Estado:** aprobada el 2026-11-26 (commit `73dcdcd`, autoría verificada) y
  **aplicada por completo** el 2026-11-30 en el ciclo 101 (sidebar `804c50c`,
  pestañas `b73bb30`). Verificada con `tests/test_theme_surfaces.py`.


### Q-038 — El doble clic de la titlebar maximiza antes del tercer gesto
- **Tipo:** cambio de engine
- **Fecha:** 2026-11-28
- **Qué se propone:** en el issue #17 dices que «antes de tocar 3 veces, ya se
  maximiza sin esperar por el transponedor». Hoy el doble clic en la titlebar
  maximiza o restaura (comportamiento nativo de Windows) y el tercer gesto
  seguido entra en modo inmersivo, así que se ve un maximizado intermedio.
  Hay dos caminos:
  - **A)** Mantener el doble clic nativo: el tercer gesto suma el modo
    inmersivo sobre la ventana ya maximizada (comportamiento actual).
  - **B)** Retrasar el maximizado del doble clic ~300 ms para confirmar que no
    llega un tercer gesto: con tres clics se entra directo en inmersivo, pero
    el doble clic deja de responder al instante (se percibe como lentitud).
  Indica la opción (`A` o `B`) junto a la marca.
- **Comportamiento actual:** el doble clic maximiza/restaura al instante; el
  tercer clic entra en modo inmersivo a continuación.
- **Archivos/componentes afectados:** `lib/immersive_titlebar.py` (racha de
  clics y temporizador de confirmación) y `lib/window_manager_bridge.py`
  (doble clic de la titlebar); prueba `tests/test_startup_sequence.py`
  (`TestTitleBarGestureLimit`).
- **Riesgo y efectos secundarios:** **B** cambia la respuesta del doble clic en
  toda la aplicación (maximizar deja de ser inmediato) y puede sentirse como un
  tirón; **A** no corrige la percepción del reporte. Ninguna de las dos toca
  compilación, empaquetado ni blindaje.
- **Respuesta del propietario (JesusQuijada34):** `[X, B] SÍ`  `[ ] NO`
- **Estado:** aprobada con la **opción B** (retrasar ~300 ms el maximizado del doble clic) el 2026-11-29 (commit `501e5e0`, autoría verificada con la API de GitHub) e **implementada** el 2026-11-29 en el ciclo 100 (commit `4a9ad0e`, R-6c2e4d91): el `QTimer` del puente de ventanas difiere el maximizado y `ImmersiveTitleBar.enter()` lo cancela cuando llega el tercer gesto. Verificado con `tests/test_window_manager_bridge.py`; queda pendiente la comprobación visual en Windows.

### Q-018 — El build del CLI no valida `details.xml` y adivina la versión
- **Tipo:** cambio de engine (comportamiento del build headless)
- **Fecha:** 2026-11-25
- **Qué se propone:** la interfaz bloquea la creación y la compilación con
  `validate_build_fields`, pero `packagemaker.py --buildthis` no valida
  `details.xml`. Auditado en el cuadragésimo noveno ciclo: con
  `<version></version>` el build **termina con éxito**, empaqueta
  `Influent.demo.v1.0-…` (el motor cae a `v1.0` en silencio) y deja dentro del
  paquete un `details.xml` con la versión vacía, con lo que el `updater.py` del
  paquete compara contra una versión vacía. Se propone aplicar la misma puerta
  estricta en el build headless: `[ERROR]` + código 1, o —si se prefiere no
  romper scripts— un aviso `[WARN]` y seguir compilando con la versión
  normalizada. Indica en la respuesta cuál de las dos opciones quieres.
- **Archivos/componentes afectados:** `lib/cliHandler.py` (rama de build),
  `packagemaker.py` (`--buildthis`), `lib/blindcubeEngine/BuildThread.py`,
  `lib/blindcubeEngine/build_validation.py`, `tests/test_build_validation.py`.
- **Riesgo y efectos secundarios:** cambia el resultado de un comando existente;
  los scripts que compilan proyectos con metadatos incompletos dejarían de
  funcionar (opción dura) o seguirían funcionando con un aviso (opción blanda).
  No toca el nombre canónico ni las plantillas. Riesgo medio.
- **Respuesta del propietario (JesusQuijada34):** `[x] SÍ`  `[ ] NO`
- **Decisión:** aprobada el 2026-11-26 (commit `73dcdcd`, autoría verificada);
  la opción se fijó en **Q-035 A** (bloqueo duro) el 2026-11-29 (commit
  `501e5e0`, autoría verificada con la API de GitHub).
- **Aplicada:** nonagésimo noveno ciclo (2026-11-29) — `lib/cliHandler.py`
  (`_validate_compiler_metadata`) y `tests/test_build_validation.py`.
- **Resultado:** las dos rutas headless (`--buildthis` y `compile`) llaman a
  `validate_build_fields` antes de crear el compilador. Un campo vacío, una
  versión sin números o un formato inválido imprimen
  `[ERROR] Metadatos de proyecto no válidos:` con el detalle y salen con
  código 1 sin compilar nada.
- **Sin cambios de motor:** no toca compilación, empaquetado ni blindaje; sólo
  la puerta de validación del CLI.

### Q-033 — Alcance restante de Q-012 sin hilo de guardado (R-7c4a1e95)
- **Tipo:** mejora (ajuste de alcance de Q-012)
- **Fecha:** 2026-11-27
- **Qué se propone:** Q-012 incluía mover el guardado de ajustes a un hilo
  aparte. La medición del ciclo 69 muestra que `PMDataStore.save()` tarda
  **0,5 ms** y guardar una ruta **1,7 ms**: el bloqueo de ~120 ms era
  `set_qss()` reinstalando hojas idénticas, ya corregido en R-7c4a1e95
  (`tests/test_settings_save_repolish.py`). Se propone dar por cubierta la parte
  de rendimiento de Q-012 **sin** añadir un hilo de escritura (evita las carreras
  sobre `pm.data` que la propia ficha advertía) y dejar pendientes sólo la barra
  marquee permanente y las notificaciones nativas (PushBox).
- **Archivos/componentes afectados:** ninguno nuevo; se retiraría del alcance de
  Q-012 el guardado en `packagemaker.py` y `lib/pm_data.py`.
- **Riesgo y efectos secundarios:** ninguno funcional. Mantener el hilo no
  aporta latencia perceptible y conserva el riesgo de escritura concurrente.
- **Respuesta del propietario (JesusQuijada34):** `[x] SÍ`  `[ ] NO`
- **Decisión:** aprobada el 2026-11-29 (commit `501e5e0`, autoría verificada con
  la API de GitHub).
- **Aplicada:** nonagésimo noveno ciclo (2026-11-29) — sólo documentación
  (`CONFIRM.MD`, `bugs.md`, `CHANGELOG.md`).
- **Resultado:** la parte de rendimiento de Q-012 queda cubierta por
  R-7c4a1e95 **sin** hilo de escritura; del alcance de Q-012 sólo siguen
  pendientes la barra marquee permanente y las notificaciones nativas
  (PushBox). No se añade ningún hilo sobre `pm.data`.

### Q-034 — Cómo instalar un `.iflapp` desde el updater de los proyectos
- **Tipo:** cambio de engine (plantillas y empaquetado)
- **Fecha:** 2026-11-27
- **Qué se propone:** el `updater.py` de la plantilla sólo extrae `.zip`; las
  releases de PackageMaker son contenedores `.iflapp` v2, así que el updater
  nunca ha podido aplicar una actualización (R-7f2b9c41). Elige una opción:
  - **A)** copiar a cada proyecto un lector del contenedor, de biblioteca
    estándar, generado desde `lib/blindcubeEngine/iflapp_format.py` (como ya se
    hace con `lib/splash_bootloader.py`) y con una prueba que compare ambos.
  - **B)** dejar `.zip` como único formato y documentar que las actualizaciones
    se aplican con el updater de PackageMaker.
  - **C)** que la plantilla invoque el instalador de PackageMaker si está
    disponible y, si no, avise con un mensaje claro.
- **Archivos/componentes afectados:** `src/templates/project/updater.py.template`,
  `lib/blindcubeEngine/iflapp_format.py`, `lib/makeselfEngine/templates.py`,
  `lib/blindcubeEngine/BuildThread.py`, `tests/`.
- **Riesgo y efectos secundarios:** la opción A duplica dentro de cada proyecto
  código sensible (verificación HMAC y descifrado), con el riesgo de que
  divergan; la C depende de que PackageMaker esté instalado en la máquina; la B
  no arregla nada, sólo documenta la limitación. Riesgo medio.
- **Respuesta del propietario (JesusQuijada34):** `[X, A] SÍ`  `[ ] NO` (indica A, B o C en una nota)
- **Decisión:** aprobada con la **opción A** (`[X, A] SÍ`) el 2026-11-29
  (commit `501e5e0`, autoría verificada con la API de GitHub).
- **Aplicada:** nonagésimo noveno ciclo (2026-11-29) — `lib/makeselfEngine/templates.py`,
  `src/templates/project/updater.py.template` y
  `tests/test_template_updater_iflapp.py`.
- **Resultado:** cada proyecto nuevo (y cada reparación que lo eche en falta)
  recibe `iflapp_format.py`, el mismo lector de biblioteca estándar con el que
  PackageMaker empaqueta y verifica los contenedores, así que cabecera, firma y
  cifrado no pueden divergir. `updater.py --install` acepta `.iflapp` v2 (con
  `--password` si está cifrado) y conserva el ZIP histórico; un contenedor
  corrupto se rechaza con `ERROR` y código 1. Cuatro pruebas nuevas ejecutan el
  updater real de un proyecto creado con las plantillas.
- **Sin cambios de motor:** no toca la compilación ni el blindaje; sólo el
  updater que se copia a los proyectos.

### Q-035 — Q-018: ¿bloqueo duro o aviso en el build headless?
- **Tipo:** aclaración de una aprobación existente (Q-018)
- **Fecha:** 2026-11-27
- **Qué se propone:** Q-018 quedó marcada `[x] SÍ`, pero su ficha ofrecía dos
  opciones y no se indicó cuál; no se aplica una aprobación ambigua. Elige:
  - **A (duro):** `--buildthis` aborta con `[ERROR]` y código 1 si
    `details.xml` no pasa `validate_build_fields`.
  - **B (blando):** avisa en stderr con `[WARN]`, normaliza la versión y sigue
    compilando (no rompe scripts existentes).
- **Archivos/componentes afectados:** `lib/cliHandler.py`,
  `packagemaker.py` (`--buildthis`),
  `lib/blindcubeEngine/build_validation.py`, `tests/test_build_validation.py`.
- **Riesgo y efectos secundarios:** la opción A rompe los scripts que compilan
  proyectos con metadatos incompletos; la B deja pasar paquetes con metadatos
  corregidos en silencio. Riesgo medio.
- **Respuesta del propietario (JesusQuijada34):** `[X, A] SÍ`  `[ ] NO` (indica A o B en una nota)
- **Decisión:** aprobada con la **opción A** (`[X, A] SÍ`) el 2026-11-29
  (commit `501e5e0`, autoría verificada con la API de GitHub).
- **Aplicada:** nonagésimo noveno ciclo (2026-11-29) — ver **Q-018** en este
  mismo Historial.

### Q-032 — Splash dentro de la ventana principal, estilo UWP (issue #15)
- **Decisión:** aprobada el 2026-11-26 (commit `0addecb`, autoría verificada con
  la API de GitHub: el commit sólo toca este archivo y añade la marca `[X] SÍ`
  en este bloque).
- **Aplicada:** octogésimo ciclo (2026-11-28). `IntegratedSplash` gana el modo
  **overlay**: con padre no es ventana (sin banderas de ventana ni fondo
  translúcido, que en Windows creaban ventanas nativas auxiliares), cubre el
  rectángulo del área de contenido y sigue sus redimensionados por filtro de
  eventos. El fundido de un hijo no puede usar `windowOpacity` (no tiene
  efecto): va por `QGraphicsOpacityEffect` sobre la propiedad `opacity`, y el
  cierre ya no llama a `destroy()` sobre un widget hijo (borraba el objeto C++
  y el siguiente acceso lanzaba `RuntimeError: wrapped C/C++ object ... has
  been deleted`). `main()` verifica los errores internos **antes** de crear la
  ventana, construye `PackageTodoGUI`, crea el splash como hijo de
  `content_container` y muestra ventana y splash juntos: el primer fotograma
  ya trae el marco y el tamaño finales, la interfaz queda detrás y la cortina
  se retira sin abrir ni cerrar otra ventana. El modo de nivel superior se
  conserva para el splash suelto (el del `updater.py`).
- **Resultado:** verificado con la ventana real en offscreen: el centro del
  área de contenido sale con el acento exacto `(0, 120, 212)` y la titlebar
  conserva su píxel propio, es decir, el splash no tapa el marco. Pruebas
  reescritas en `tests/test_splash_top_level.py` (13 casos, incluido un
  arranque real por subproceso que comprueba una sola ventana y el splash
  dentro). Suite completa en verde y `pyflakes` limpio.
- **Riesgo residual:** el riesgo declarado en la ficha (la ventana se muestra
  antes de validar la sesión) queda cubierto porque la comprobación de errores
  internos se hace antes de crear la ventana; no se puede verificar
  visualmente en Windows desde este entorno.

### Q-029 — AIDE como chatbot con backend, API, servidor y puerto
- **Decisión:** aprobada el 2026-11-26 (commit `73dcdcd`, autoría verificada con
  la API de GitHub; issue #14).
- **Aplicada:** octogésimo primer ciclo (2026-11-28). Nueva tarjeta
  **Configuración → AIDE** (`lib/settings_panel.py`) entre Privacidad y
  Extensiones: proveedor (GitHub Copilot o endpoint compatible con OpenAI), URL
  del endpoint, modelo, clave de API y casilla de adjuntar contexto del
  proyecto. La tarjeta y la página comparten el almacén
  (`aide_backend.save_settings` → `data/pm.data`); la tarjeta avisa con la señal
  `aideSettingsChanged` y `AidePage.refresh_settings()` refresca los campos, de
  modo que no hay dos fuentes de verdad. La clave guardada nunca se reescribe en
  un widget: el marcador indica «Clave guardada; escriba otra para cambiarla».
  Claves `config.section_aide*`, `config.aide_*` y `aide.api_key_saved` en los
  14 catálogos, con `tools/translations_aide.py`.
- **Resultado:** el asistente ya existía desde el ciclo 56 (dos proveedores,
  clave propia y contexto saneado); lo que faltaba era exponer sus campos en
  Configuración, que es lo que pedía la ficha. Verificado en la ventana real
  (offscreen) en español e inglés y con `tests/test_aide_settings_card.py` (9).
- **Sin cambios de motor:** no toca compilación, empaquetado ni blindaje, y no
  envía nada a la red por sí misma.

### Q-030 — Perfil de GitHub como extensión y orden del sidebar
- **Decisión:** aprobada el 2026-11-26 (commit `73dcdcd`, autoría verificada con
  la API de GitHub; issue #14).
- **Aplicada:** septuagésimo octavo ciclo (2026-11-27). La tarjeta de cuenta sale
  del sidebar y el perfil pasa a ser la extensión `profile`
  (`lib/addons/profile.yaml` + `lib/profile_page.py`): avatar, nombre, `@login`,
  descripción, seguidores y repositorios, con estado de invitado y «Actualizar»
  en su barra de acciones. Las extensiones (`section: tools`) van justo debajo
  de MoonFix y antes del hueco elástico. Configuración gana la tarjeta
  **Cuenta** con el estado de la sesión y los botones de acceso y cierre.
  `github_identity.fetch_repositories()` pide los repositorios en un `QThread`
  (`/user/repos` con token, `/users/<login>/repos` sin él) y
  `GitHubProfile.extras` guarda `bio`, `public_repos`, `followers` y
  `following`. Claves `sidebar.profile`, `sidebar_desc.9`, `profile.*` y
  `config.section_account*`/`config.account_*` en los 14 catálogos y en
  `tools/translations_curated.py`.
- **Resultado:** el sidebar queda create, build, config, moonfix, report, help,
  aide, perfil, about; la tarjeta de identidad cuelga de la página Perfil y el
  panel de Configuración lista general, cuenta, idioma, apariencia,
  notificaciones, tipografías, red, privacidad, extensiones y restablecer.
  Verificado con la ventana real (offscreen) y `tests/test_profile_page.py`
  (15 pruebas); suite completa en verde y `pyflakes` limpio.
- **Sin cambios de motor:** no se toca compilación, empaquetado ni blindaje.

### Q-022 — Addons en `lib/addons/` e instalación desde la aplicación
- **Decisión:** aprobada el 2026-11-26 (commit `73dcdcd`, autoría verificada con
  la API de GitHub).
- **Aplicada:** septuagésimo sexto ciclo (2026-11-27), primera mitad —
  `git mv addons lib/addons` y `shipped_addons_dirs()` /
  `load_addons_from_dirs()`, con `addons/` como ruta de compatibilidad
  (commit `34870b1`). Septuagésimo séptimo ciclo (2026-11-27), segunda mitad —
  `user_addons_dir()`, `all_addons_dirs()`, `installed_addons()` e
  `install_addon()` en `lib/addons_engine.py`; tarjeta **Configuración →
  Extensiones** en `lib/settings_panel.py`; `packagemaker.py` y
  `--list-addons` cargan también `data/addons/`; claves
  `config.section_addons*` y `config.addons_*` en los 14 catálogos y en
  `tools/translations_curated.py`; pruebas `tests/test_addons_install.py` y
  `tests/test_addons_settings_ui.py`.
- **Resultado:** el usuario instala un manifiesto `.yaml` desde Configuración.
  Antes de copiarlo se valida con el mismo `parse_manifest()` del cargador y se
  rechazan: ids de addons incluidos (nunca se suplanta una página base),
  manifiestos desactivados, `builder` que el anfitrión no tiene y `plugin`
  suelto (el `.py` se ejecutaría al arrancar; eso es el alcance de Q-031).
  `class` debe ser `modulo:Clase` y no se importa durante la validación. La
  copia es atómica en `data/addons/`, que se carga **después** de los addons
  incluidos y de la ruta de compatibilidad. Verificado con la ventana real
  (offscreen): el sidebar pasa a create, build, config, moonfix, report, help,
  aide, extra, about y la tarjeta muestra «Instaladas: extra». Sin cambios de
  comportamiento del engine.

### Q-021 — Sección de ayuda global de la aplicación
- **Decisión:** aprobada el 2026-11-26 (commit `73dcdcd`, autoría verificada con
  la API de GitHub).
- **Aplicada:** septuagésimo cuarto ciclo (2026-11-27) — `addons/help.yaml`
  (nuevo), `lib/help_page.py` (nuevo), `lib/app_icons.py` (icono `help`),
  `lib/addons_engine.py` (respaldo), `packagemaker.py` (constructor y
  retraducción), `lang/*.json` (14 catálogos) y `tests/test_help_page.py`.
  Commit del código `d97237a`.
- **Resultado:** el sidebar gana «Ayuda» entre Reportes y AIDE, con una página
  de cuatro temas —crear, compilar, blindar y reportar— y buscador que filtra
  por título y cuerpo. Los textos viven en `help.*` de los catálogos, el
  subtítulo en `sidebar_desc.8` y la página se retraduce al cambiar de idioma.
  Sin cambios de comportamiento del engine.

### Q-027 — Duración mínima del splash y reporte de tirones del arranque
- **Decisión:** aprobada el 2026-11-26 (commit `73dcdcd`, autoría verificada con
  la API de GitHub) con la nota «perfecto».
- **Aplicada:** septuagésimo tercer ciclo (2026-11-27) — `lib/startup_timing.py`
  (nuevo), `packagemaker.py` (arranque), `tests/test_startup_timing.py`.
- **Resultado:** el splash permanece visible un mínimo de 5 s más el redondeo
  por puntos de rendimiento (RAM y núcleos, hasta +1 s, múltiplos de 0,25 s);
  medido en este equipo: mínimo 5,50 s y cierre a los 5,61 s. `SplashWaiter`
  retrasa el cierre sin bloquear el bucle de eventos y guarda el tiempo real de
  arranque antes de la espera. Si una fase supera 0,5 s o la interfaz no está
  lista dentro del mínimo, se encola un reporte `StartupLag` con las fases
  medidas y los errores restantes; respeta el ajuste de envío automático y no
  duplica entradas ya enviadas o en cola. `PM_SPLASH_MIN_SECONDS` permite
  acortar la espera en desarrollo y pruebas.

### Q-019 — Entorno aislado de compilación (reporte del propietario)
- **Decisión:** aprobada el 2026-11-26 (commit `73dcdcd`, autoría verificada con
  la API de GitHub) con la instrucción de añadir un interruptor **Red**.
- **Aplicada:** septuagésimo segundo ciclo (2026-11-27) —
  `lib/blindcubeEngine/build_sandbox.py` (nuevo),
  `lib/blindcubeEngine/BuildThread.py`, `lib/iflapp_ide.py`, `lib/pm_data.py`,
  `lib/settings_panel.py`, `packagemaker.py`, `lang/*.json` y pruebas.
- **Resultado:** el build compila dentro de un venv por proyecto
  (`<proyecto>/build/pm-sandbox/<backend>/venv`): instala las dependencias del
  proyecto y del backend, comprueba que el backend se importa dentro del
  entorno y lanza Nuitka/PyInstaller como subproceso; el binario se copia a
  `dist` y, si el entorno no se puede preparar, se reintenta con el backend
  embebido. La tarjeta **Configuración → Red** ofrece *sin restricción*
  (aislado, por defecto) y *uso medido* (sin descargas, aviso de Python del
  sistema e indicaciones para seguir sin conexión), como pidió el propietario.
  Verificado con builds reales de PyInstaller (10,9 s) y Nuitka (60,5 s).
  R-4d9e2b61 queda en observación.

### Q-017 — CLI en el `updater.py` de las plantillas
- **Decisión:** aprobada el 2026-11-26 (commit `73dcdcd`, autoría verificada
  con la API de GitHub).
- **Aplicada:** septuagésimo ciclo (2026-11-27) —
  `src/templates/project/updater.py.template` y
  `tests/test_template_updater_cli.py`.
- **Resultado:** la plantilla tiene `main()` con `argparse` (`--check`,
  `--install`, `--target`, `--silent`, `--version`, más `--accept-license` y
  `--no-cache` por compatibilidad), códigos de salida 0/1 y `verificar()` de una
  sola pasada que termina sin interfaz. Antes cualquier argumento se ignoraba y
  el proceso se quedaba en `while True: time.sleep(100)`.
- **Pendiente asociado:** R-7f2b9c41 (la plantilla no puede extraer `.iflapp`),
  con la decisión abierta en **Q-034**.

### Q-004 / F-001 — `compile-only` retira el `.py` del paquete salvo en zipapp (R-3e7d1c58)
- **Decisión:** aprobada con la **opción A** (`[x] SÍ` y la nota «opción A (el
  corchete original indicaba la opción elegida)» en el commit `bba72d6`,
  2026-11-25) y confirmada en **F-001** el 2026-11-26 (commit `73dcdcd`,
  autoría verificada con la API de GitHub).
- **Aplicada:** sexagésimo octavo ciclo (2026-11-27) —
  `lib/blindcubeEngine/hardening.py`, `lib/blindcubeEngine/BuildThread.py` y
  `tests/test_hardening.py`.
- **Resultado:** `compile_to_bytecode(..., remove_source=True)` retira el `.py`
  compilado (el `.pyc` queda junto a él, en la ubicación clásica que Python
  importa sin fuente). `apply_all(..., remove_source=True)` compila todos los
  `.py` del árbol del paquete y retira sus fuentes, salvo `updater.py`, que es
  parte del contrato de estructura. `BuildThread.apply_hardening()` conserva el
  fuente cuando el backend es `zipapp`, que empaqueta módulos `.py` por
  definición. `compile-only` se ejecuta antes de `checksum`/`integrity` para que
  los manifiestos describan el árbol final. Siete pruebas nuevas en
  `CompileOnlySourceRemovalTests`; cinco fallan con el código anterior.

### Q-016 — `create` del CLI sobrescribe un proyecto existente sin avisar
- **Decisión:** aprobada con la **opción B** (`--force` para sobrescribir y
  rechazo con código 1 sin él). `[X, la B] SÍ` marcado por JesusQuijada34 en el
  commit `71e50f7` (2026-11-26; autoría verificada con la API de GitHub y con
  `git log`; el commit sólo toca este archivo). Sustituye a la casilla `[B] SÍ`
  del commit `73dcdcd`, que no era válida.
- **Aplicada:** sexagésimo primer ciclo (2026-11-26) — `lib/cliHandler.py`
  (subparser `create`, `get_action` y la rama headless de
  `handle_cli_action`) y `tests/test_maintenance_cli_regressions.py`.
- **Resultado:** `packagemaker.py create` comprueba la carpeta canónica antes
  de escribir. Si ya existe y no se pasó `--force`, imprime
  `[ERROR] El proyecto ya existe: <ruta>` con la sugerencia
  `Usa --force para sobrescribirlo.` y sale con código 1; con `--force`
  avisa con `[WARN] Sobrescribiendo el proyecto existente` y regenera el
  proyecto. Seis pruebas nuevas (`CreateOverwriteGuardTests`) cubren rechazo,
  mensaje, sobrescritura forzada, creación limpia y el cableado de `--force`
  en el parser.

### Q-015 — `updater.py --update --silent` con `.iflapp` sigue abriendo una ventana
- **Decisión:** aprobada con `[x] SÍ` en el commit `73dcdcd` (2026-11-26;
  autoría verificada con la API de GitHub).
- **Aplicada:** sexagésimo tercer ciclo (2026-11-26), commit `02a6786` —
  `lib/coreUpdater/installer.py` y `tests/test_updater_silent_iflapp_update.py`.
- **Resultado:** con `silent=True`, `_update_from_iflapp` descarga el `.iflapp`
  a un temporal, lo instala con `install_iflapp(..., silent=True)` en el
  directorio actual, propaga el resultado real y borra el temporal; no crea
  `QApplication` ni `ModernUpdaterWindow`. El modo gráfico no cambia. Cinco
  pruebas nuevas; cuatro fallan con el código anterior.

### F-003 — Q-008: splash de nivel superior y ciclo de vida de ventanas
- **Decisión:** confirmación final aprobada con `[X] SÍ` en el commit
  `73dcdcd` (2026-11-26; autoría verificada con la API de GitHub).
- **Aplicada:** sexagésimo ciclo (2026-11-26) — `lib/splash_window.py`,
  `updater.py` y `packagemaker.py`.
- **Resultado:** el splash se crea y se muestra **antes** de
  `PackageTodoGUI()`, como ventana de nivel superior (sin padre) que ocupa la
  pantalla disponible; al cerrarse llama a `destroy()` y luego `deleteLater()`.
  El updater hace lo mismo. `WipeWindow` sólo se aplica a ventanas top-level
  (diálogos y ventana principal), que ya era el caso. Las pruebas
  `tests/test_splash_top_level.py` arrancan la aplicación real en un
  subproceso y comprueban que el splash ya está visible y es de nivel superior
  cuando se construye la ventana principal, y que el arranque no emite los
  avisos `must be a top level window`.

### Q-001 — Telemetría centralizada de errores (R-d23039c0)
- **Decisión:** aprobada. `[x] SÍ` marcado por JesusQuijada34 en el commit
  `0ac5457` (2026-11-23; autoría verificada con la API de GitHub).
- **Aplicada:** vigésimo quinto ciclo (2026-11-23) — `lib/errorReporter.py`,
  `docs/privacy.md`, `tests/test_error_reporter.py` y el enganche en `main()`.
- **Resultado:** desactivada por defecto; sólo envía con consentimiento
  explícito y endpoint configurado, sin rutas de usuario ni credenciales.

### Q-002 — Acentos en publisher y appname (R-5d8e2a41)
- **Decisión:** aprobada. `[x] SÍ` en el commit `0ac5457` (2026-11-23).
- **Aplicada:** vigésimo quinto ciclo — `ProjectNameFormatter.transliterate()`
  en `lib/makeselfEngine/naming.py`; pruebas en
  `tests/test_project_name_formatter.py` y
  `tests/test_maintenance_cli_regressions.py`.
- **Resultado:** `Jesús` → `Jesus`, `Ñandú Labs` → `Nandu-Labs`; el nombre
  canónico sigue siendo ASCII y los proyectos existentes se leen igual.

### Q-003 — Conservar la capitalización del publisher (R-4c8e1f27)
- **Decisión:** aprobada. `[x] SÍ` en el commit `0ac5457` (2026-11-23).
- **Aplicada:** vigésimo quinto ciclo — `lib/cliHandler.py`, `packagemaker.py`,
  `lib/pm_dashboard.py`, `lib/tui.py`; pruebas en
  `tests/test_maintenance_cli_regressions.py`.
- **Resultado:** `Influent` produce `Influent.demo.…` y
  `<publisher>Influent</publisher>`; la búsqueda sigue sin distinguir
  mayúsculas.

### Q-005 — Aislamiento estricto BlindCube/FlatCube y `.blindkpkg`
- **Decisión:** aprobada. `[x] SÍ` en el commit `0ac5457` (2026-11-23).
- **Aplicada:** ya presente en `main` antes de este ciclo; verificada por la
  suite (`tests/test_engines_and_platform.py`, `tests/test_engine_isolation.py`,
  `tests/test_engine_packages_layout.py`). No se introdujeron cambios de
  comportamiento nuevos en el vigésimo quinto ciclo.

### Q-006 — Pruebas previas y diálogo `.env` en BlindCube
- **Decisión:** aprobada. `[x] SÍ` en el commit `0ac5457` (2026-11-23).
- **Aplicada:** ya presente en `main` (`lib/blindcubeEngine/build_preflight.py`,
  `lib/env_injection_dialog.py`, cableado en `BuildThread` y
  `packagemaker.py`); verificada por `tests/test_build_preflight.py`.

### Q-009 — Rediseño de UI (acento naranja, tarjetas iOS, configuración)
- **Decisión:** aprobada con la nota «ya se propuso anteriormente, pero revisa
  igual». `[x] SÍ` en el commit `0ac5457` (2026-11-23).
- **Aplicada:** revisada y ya presente en `main` — acento `#FF6B00`,
  `lib/settings_cards.py`, `lib/settings_panel.py`, `lib/notificationSystem.py`
  y `lib/font_manager.py`.

### Q-010 — Sidebar: hover y modo contraído (R-5b1d9e47)
- **Decisión:** aprobada con la nota «se hizo pero el parpadeo sigue, los iconos
  estan muy apretados y falta mas ancho, calculo yo que faltan como 10 pix por
  ahi». `[x] SÍ` en el commit `0ac5457` (2026-11-23).
- **Aplicada:** vigésimo quinto ciclo — el hover se pinta en `paintEvent` (sin
  re-polish, fin del parpadeo), el ancho por defecto pasa a 270 px con migración
  única desde 260 y el padding derecho a 14 px. Pruebas en
  `tests/test_hover_and_tokens.py`.

### Q-040 — (ANULADA) Publicar las dos correcciones de empaquetado del issue #28
- **Tipo:** otro (publicar una corrección de un reporte de cuenta externa)
- **Fecha:** 2026-11-30
- **Qué se propone:** publicar en `main` dos correcciones de bugs reproducidos
  a partir del issue #28 (MaribelAguilera34). Están implementadas y probadas en
  el árbol de trabajo, pero la regla de reportes externos pide tu revisión antes
  de subirlas.
  1. **R-4f1c8d27 — Nuitka recibe un destino de datos `.`.** El backend por
     defecto aborta siempre que el proyecto tiene `details.xml`:
     `BuildThread` añade el par `(details.xml, ".")` (válido en PyInstaller) y
     `nuitka_embedded.build_arguments()` lo traducía a
     `--include-data-files=<ruta>=.`, que Nuitka rechaza («contains illegal
     suffix '.'»). La corrección traduce los destinos `.`/vacíos al nombre del
     fichero.
  2. **R-8a3d6e15 — `pack_iflapp()` no amplía la cabecera.** El bucle de ajuste
     llamaba a `_build_header_blob()`, que lanza la excepción si el JSON no
     cabe, antes de ampliar `header_len`: cualquier paquete con más de ~27
     ficheros fallaba con «La cabecera excede el tamaño reservado». Hoy
     `python scripts/ci_build.py` sobre el propio repositorio falla. La
     corrección mide el JSON, reserva los 64 hex de la firma y amplía la
     cabecera a múltiplos de 4 KiB.
- **Archivos/componentes afectados:** `lib/blindcubeEngine/nuitka_embedded.py`,
  `lib/blindcubeEngine/iflapp_format.py` y dos pruebas
  (`tests/test_nuitka_backend_arguments.py`,
  `tests/test_iflapp_format.py`). No toca la interfaz, el motor ni los QSS.
- **Riesgo y efectos secundarios:** bajo. Los argumentos de Nuitka sólo cambian
  el destino `.` por el nombre del fichero (misma ubicación en la raíz del
  bundle) y el contenedor `.iflapp` mantiene el formato v2 (la cabecera puede
  ser mayor que 4 KiB, que el lector ya acepta hasta 64 MiB). Las pruebas nuevas
  fallan con el código anterior; la suite completa pasa (1612 casos).
- **Respuesta del propietario (JesusQuijada34):** `[ ] SÍ`  `[ ] NO`
- **Estado:** **anulada el 2026-11-30** por instrucción del propietario: los bugs reproducibles se publican sin confirmación. No requiere respuesta; las correcciones se publican en el próximo ciclo y se purgan de `bugs.md`.

---

## Q-020 — completada en el ciclo 137 (2026-12-02)

Aplicada en el ciclo 137 con el tramo del editor: `PythonSetupDialog`, los selectores de archivo/carpeta, la lista de intérpretes y la posición del cursor piden sus textos a `tr()` (21 claves nuevas). Ficha original:

### Q-020 — Traducir toda la interfaz al cambiar de idioma
- **Tipo:** cambio de engine (UI)
- **Fecha:** 2026-11-25
- **Qué se propone:** el reporte del propietario confirma que al cambiar de
  idioma la mayor parte de la interfaz sigue en español. `apply_ui_language()`
  sólo actualiza el sidebar, la descripción, el interruptor de sandbox y el
  selector de motor; las páginas de creación, compilación y configuración, las
  tarjetas, «Acerca de» y el botón de cerrar sesión de GitHub se construyen una
  sola vez con `tr()` o con texto fijo. Opciones: **A)** reconstruir las páginas
  en caliente conservando la página activa y los datos del formulario (mejor
  UX, más riesgo); **B)** reiniciar la aplicación automáticamente tras guardar
  el idioma (simple y fiable, pero cierra la ventana); **C)** mantener la
  actualización instantánea actual y mostrar el banner de reinicio para el
  resto (menor riesgo, no cumple del todo el reporte). Recomendación: A, con B
  como respaldo si la reconstrucción falla.
- **Archivos/componentes afectados:** `packagemaker.py`
  (`apply_ui_language` y construcción de páginas), `lib/pm_dashboard.py`,
  `lib/settings_panel.py`, `lib/settings_cards.py`,
  `lib/github_profile_card.py`, `lib/alert_dialog.py`, `lang/*.json`.
- **Riesgo y efectos secundarios:** pérdida del estado de los formularios,
  widgets duplicados o referencias colgantes si la reconstrucción no es
  completa. Riesgo medio-alto.
- **Respuesta del propietario (JesusQuijada34):** `[x] SÍ`  `[ ] NO`
  (indica A, B o C junto a la casilla)
- **Nota del agente (2026-11-25):** se aplicó la **opción A sin reconstruir
  páginas**, que evita el riesgo que describía este punto (widgets duplicados y
  pérdida del formulario). `lib/live_i18n.py` resuelve el texto visible a su
  clave y lo retraduce en el sitio; `apply_ui_language()` lo invoca al final.
  El bug R-8a3f1c72 queda resuelto con esta implementación.
- **Estado:** aprobada el 2026-11-26 (commit `73dcdcd`); la opción A ya se aplicó sin reconstruir páginas (ciclos 58 y 59) y falta completar los textos que siguen sin traducir. Ciclo 113: las ventanas del updater y la consola de instalación ya usan `tr()` en los 14 idiomas (18 claves nuevas, `_UPDATER_LABELS`); sigue pendiente el editor (`pmCodeEditor.py`).

