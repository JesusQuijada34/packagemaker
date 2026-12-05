# Confirmaciones del propietario — Influent Package Maker

- **Última revisión:** 2026-12-05 — centésimo quincuagésimo noveno ciclo; se publicó la mejora normal **R-9a3c7e21** (cancelación de la espera de AIDE), probada y sin cambio de engine, así que no añade preguntas. Ciclo 158; se corrigieron y publicaron **R-4a8e2c73** (el Acerca de no tenía desplazamiento y recortaba la descripción del motor) y **R-7f3b9d15** (la casilla de reportes pendientes sólo adjuntaba títulos). Son bugs normales, probados y publicados en `main`; no cambian el engine. Del issue #83 se separan las mejoras normales **R-8f3a1c64**, **R-5b7c2e19** y **R-7d4a2b86** y el cambio de engine **Q-045** (addons como carpetas, YAML ampliado y notificaciones como extensión), que queda pendiente de respuesta. Del issue #84 queda **R-6d2a8f31** a la espera de una grabación en Windows y del #85 queda **R-9e4b1d72**. Ciclo 157; se completó la mejora normal **R-2e7b9a43** (historial de AIDE persistente por usuario y estados reales «enviando»/«enviado», sin simular lectura), probada y publicada en `main`; no cambia el engine, así que no añade preguntas. Ciclo 156: se corrigió y publicó el issue #81 (AIDE mostraba `Model "gpt-4.1" is not available` con el traceback del SDK porque la disponibilidad del modelo se valida al enviar, no al crear la sesión; ahora se reintenta con otro modelo y los errores se muestran en una línea) y se trió el `StartupLag` #82 como variación de carga del seguimiento #65. Es un bug normal, probado y publicado en `main`; no cambia el engine, así que no añade preguntas. Ciclo 155: se corrigieron y publicaron los issues #79 y #80 (AIDE pedía el modelo «auto», que depende de un servicio de routing que puede no responder, y la interfaz se congelaba al abrir la página y al enviar), y se añadieron Markdown, burbujas de 680 px y auto-scroll. Son bugs y una mejora normal, probados y publicados en `main`; no cambian el engine. La petición de control de la interfaz por JSON/ids y redirección a páginas queda como **Q-044**, pendiente de respuesta; el historial persistente y los acuses honestos quedan como **R-2e7b9a43**. Ciclo 154: se corrigieron y publicaron los issues #71 y #77 (AIDE enviaba el modelo `gpt-5.4`, que Copilot no conoce; ahora elige un modelo real del SDK y explica los disponibles si ninguno sirve). Es un bug normal, probado y publicado en `main`, así que no añade preguntas. Ciclo 151; se corrigieron y publicaron los issues #69 (AIDE reintentaba con un `mode` que el SDK rechaza), #67 (el desenfoque de Windows pintaba un recuadro borroso mayor que la tarjeta de notificación) y #68 (el envío de reportes muestra progreso, bloquea los controles y anuncia el resultado con notificaciones), y se trió el `StartupLag` #66. Son bugs y una mejora normal, probados y publicados en `main`; no cambian el engine, así que no añaden preguntas. Ciclo 150; se verificaron y cerraron los issues #55, #59 y #36 con sus pruebas, y se triaron los reportes automáticos #62/#64/#65 (`StartupLag`: carga del equipo sobre el commit `149512a`, la misma compilación varía 6×) y el #63. Son verificaciones y triaje sin cambio de engine, así que no añaden preguntas. El #63 se separa en la mejora de documentación **R-9c2e4a71** y el cambio de engine **Q-043**. Ciclo 149: se atendieron los issues #55 (la fuente elegida no llegaba a los estilos locales) y #59 (la tarjeta PushBox recortaba el mensaje y el aviso de actualización no servía fuera de un clon de git). Son bugs y mejoras normales, probados y publicados en `main`; no cambian el engine, así que no añaden preguntas. Ciclo 147: se
  atendió el reporte automático del issue #54: se cerró **R-6d1e4a83** (el
  arranque bajó de 33,13 s a 4,73 s y la interfaz quedó lista antes de retirar
  el splash) y se corrigió **R-7d3a8e42** —la segunda pasada del tema re-pulía
  los 26 controles de la página inicial aunque la hoja no cambiara—. Son un
  cierre de seguimiento y un defecto normal de rendimiento, probados y
  publicados en `main`; no cambian el engine, así que no añaden preguntas.
  Ciclo 145: auditoría interna: se corrigió **R-3c9d1a75**, las etiquetas de hardware del
  entorno del reporte (`env.machine`, `env.cpu`, `env.gpu`, `env.ram_gb`,
  `env.screen` y `env.machine_id`) seguían en inglés en los doce catálogos no
  españoles porque las traducciones curadas se guardaban como claves sueltas en
  la raíz del JSON. Es un bug normal de i18n, probado y publicado en `main`, así
  que no añade preguntas. Ciclo 144: se corrigió **R-1a6f9c42**, «Modo táctil» guardaba
  `touch_mode` pero el gesto de deslizar sólo se grababa al construir la
  ventana, así que activarlo o desactivarlo no hacía nada hasta reiniciar y no
  había aviso de reinicio. Es un bug normal, probado y publicado en `main`, así
  que no añade preguntas. Ciclo 143: se corrigió **R-4d8b1e73**, el control «Opacidad tarjetas
  UI» guardaba `card_opacity` pero ninguna tarjeta leía el valor y moverlo no
  pedía repintado. Es un bug normal, probado y publicado en `main`, así que no
  añade preguntas. Ciclo 142: se corrigió **R-8d4f1c62**, el grosor del indicador del
  sidebar no aplicaba la preferencia de Configuración → Apariencia (0–8 px) y
  el 0 se convertía en 3. Es un bug normal, probado y publicado en `main`, así
  que no añade preguntas. Ciclo 141: se corrigió **R-5c8a2f14**, el acento de
  la barra fina de actividad no seguía al cambio de acento de la aplicación.
  Es un bug normal, probado y publicado en `main`, así que no añade preguntas. Ciclo 140: se
  separó
  «ventana: armazón» en `ventana_titlebar`/`ventana_sidebar` y se cachearon los
  iconos del sidebar —mejora normal de rendimiento y diagnóstico del issue
  #51—; no cambia el engine, así que no añade preguntas. Ciclo 139: se
  corrigió la regresión **R-4b7c9e12** del arranque —«fuente» 13,79 s del
  issue #51— y se actualizó `bugs.md`/`CHANGELOG.md`; es un bug normal, no un
  cambio de engine, así que no añade preguntas. Ciclo 138: se
  atendieron los issues #48–#52. Se corrigieron #48 (AIDE), #49 (Configuración →
  Notificaciones y avisos y tipografía inmediata), #50 y #52 (desglose del
  arranque); el #51 quedó diagnosticado bajo **R-6d1e4a83**. Todos son bugs o
  mejoras normales sin cambios de engine. **Q-020** quedó completa en el ciclo
  137 con el tramo del editor —diálogo de Python, selectores de archivo, lista
  de intérpretes y posición del cursor— y pasó al Historial. No hay commits
  nuevos del propietario que toquen este archivo. Sigue vigente `ef3d70d`, que
  responde **Q-041** con `[X, hazlo inteligente] SÍ`. Queda registrada **Q-042**
  (issue #45: migrar los controles y sus QSS a Leviathan), pendiente de
  respuesta. **Q-012 quedó completa** en el ciclo 130 y pasa al Historial. Q-040
  sigue anulada por instrucción del propietario: los bugs reproducibles se
  publican sin confirmación
- **Último commit de `CONFIRM.MD` procesado:** `f0d3c85`
  (2026-12-01, autor `JesusQuijada34 <jesusquijada34.gh@gmail.com>`;
  `author.login = JesusQuijada34` verificado con la API de GitHub). El commit
  sólo toca `.gitignore` y este archivo y **aprueba Q-041** con la nota «hazlo
  inteligente»; la aprobación queda registrada aquí y en `bugs.md`, pendiente de
  implementación por etapas.
- **Commits anteriores procesados:** `7dacc6b` (ciclo 122), `00e6faa` (ciclo
  110), `f9117a9` y `629beaf` (ciclos 104 y 99), `f64c65f` (ciclo 97) y
  `0addecb` (2026-11-26, `JesusQuijada34`), que marcó Q-032 y ya está aplicada.
- **Aprobadores:** JesusQuijada34 (GitHub `JesusQuijada34`) y el bot `owner-proxy` con **autoaprobación total delegada** (`[x] AUTO (owner-proxy)` + `[auto-owner-proxy]`).
- **Estado:** **3 preguntas pendientes de respuesta** (Q-042, issue #45: migrar
  los controles y sus QSS a Leviathan; Q-043, issue #63: ayuda por
  `docs/topics/*__LANG.md` y addons como carpetas con gestor de extensiones
  externas; y Q-045, issue #83: addons con scripts propios y cargador común,
  YAML ampliado y notificaciones como extensión reutilizable). Ambas son cambios de engine: Q-042 se implementará por fases tras
  la cola de issues abiertas, como pidió el propietario, y Q-043 no se
  autoaprueba porque la carga de librerías nativas externas es una restricción
  de seguridad (sección 21). Q-041 quedó aprobada el
  2026-12-02 (commit `ef3d70d`, «hazlo inteligente») y pasa al backlog de
  cambios de engine pendientes de implementación. Queda 1
  aprobación a medias por implementar (Q-037 —el rastreo de proyectos basado en
  los fields ya está en `main` desde el ciclo 109; falta el método de
  compilación, bloqueado sin la 3.2.6) más el backlog ya aprobado en ciclos
  anteriores: Q-007/F-002, Q-008/F-003 (en parte), Q-011/F-004,
  Q-013/F-006 (en parte), Q-023, Q-024, Q-025, Q-028, Q-031 y Q-041;
  Q-014 sigue aplazada por el propietario. Q-012/F-005 quedó **completa** en el
  ciclo 130 (marquee en el 129 y PushBox ahora) y pasa al Historial. Q-020
  quedó **completa** en el ciclo 137 (el editor ya traduce todos sus textos) y
  también pasa al Historial.
  Archivadas en el Historial: Q-001…Q-006, Q-009, Q-010, Q-012, Q-015, Q-016,
  Q-017, Q-018, Q-019, Q-020, Q-021, Q-022, Q-026, Q-027, Q-029, Q-030, Q-032,
  Q-033, Q-034, Q-035, Q-036, Q-038 y Q-039; 0 rechazadas.

Cómo responder: marca exactamente una casilla por bloque (`[x] SÍ` o `[ ] NO`)
con un commit normal (sin force push). Solo se aplican las respuestas cuyo
último commit que toca este archivo tenga como autor a `JesusQuijada34`; el
silencio, una casilla ambigua o una aprobación de otro usuario se tratan como
no respondidas. El detalle técnico de cada punto vive en `bugs.md`
(secciones «Mejoras: estado de aprobación» y «Cambios de engine pendientes»).

El propietario delegó la aprobación total al bot `owner-proxy` el 2026-12-02. El bot puede marcar `[x] AUTO (owner-proxy)` **para cualquier cambio que cumpla la sección 21 del prompt, incluidos los de engine**; no pide confirmación para lo que cumpla. El commit debe ser del autor `openhands` y llevar el marcador `[auto-owner-proxy]`. Las autoaprobaciones válidas se aplican igual que las del propietario.

---

## Pendientes

> Aprobación total delegada: el bot `owner-proxy` puede marcar
> `[x] AUTO (owner-proxy)` en cualquier bloque de esta sección que cumpla la
> sección 21 del prompt, incluidos los cambios de engine. Solo escala lo que
> viole las restricciones duras o no pueda probar.

### Q-007 — Reorganización de `lib/` y renombrado a GlassCube
- **Tipo:** cambio de engine
- **Fecha:** 2026-11-22
- **Qué se propone:** mover módulos a `blindcubesEngine/`, `flatcubeEngine/` y
  `makeselfEngine/`, integrar la librería de UI en `lib/` y renombrar
  `leviathan-ui` a **GlassCube**.
- **Archivos/componentes afectados:** todo `lib/`, `packagemaker.py`,
  `requirements.txt`, imports y tests.
- **Riesgo y efectos secundarios:** rotura masiva de imports y del empaquetado.
  Riesgo alto.
- **Respuesta del propietario (JesusQuijada34):** `[x] SÍ`  `[ ] NO`
- **Nota del propietario (commit `bba72d6`):** «Si, pero hazlo cuidadosamente, dejando lib/ sin engines revueltos por todo eso, por lo menos encierras a cada oveja en su corral, asi que procede»
- **Estado:** aprobada el 2026-11-25 (commit `bba72d6`) y confirmada en **F-002** el 2026-11-26 (commit `73dcdcd`); pendiente de implementación, empezando por clasificar los módulos de motor.

### Q-008 — Coreografía de splash y ciclo de vida de ventanas (repetida)
- **Tipo:** cambio de engine
- **Fecha:** 2026-11-23 (repetida: la respuesta anterior quedó partida por el conflicto de merge del commit `0ac5457`, con una casilla vacía en un lado y una marcada en el otro)
- **Qué se propone:** completar la secuencia splash → login → verificación
  interna → ventana principal, con desvanecido tipo cortina, splash convertido
  en ventana de error, `destroy()` tras los códigos de salida y triple clic en
  la titlebar para pantalla completa con ocultación animada.
- **Evidencia del propietario (2026-11-22, `bugs.txt` commit `bed2e83`):** el
  splash integrado se ejecuta a la vez que la ventana principal en lugar de
  primero, y en Windows aparecen los avisos `QWidgetWindow(...) must be a top
  level window` y `UpdateLayeredWindowIndirect failed for ptDst=...`.
- **Diagnóstico de este ciclo (R-4f8a2c60):** `IntegratedSplash` se crea con
  `parent=main_window` y `WA_TranslucentBackground`, y `WipeWindow` (ventana por
  capas) se aplica sobre un widget hijo; `UpdateLayeredWindowIndirect` exige una
  ventana de nivel superior. El arreglo propuesto es un splash de nivel
  superior mostrado antes de `main_window.show()`, aplicar `WipeWindow` solo a
  ventanas top-level y cerrar con `destroy()`.
- **Archivos/componentes afectados:** `lib/splash_bootloader.py`,
  `lib/splash_window.py`, `lib/window_chrome.py`,
  `lib/window_manager_bridge.py`, `packagemaker.py`.
- **Riesgo y efectos secundarios:** cambia el ciclo de vida de ventanas y el
  manejo de errores de arranque. No se puede verificar visualmente en Windows
  desde este entorno. Riesgo medio-alto.
- **Respuesta del propietario (JesusQuijada34):** `[x] SÍ`  `[ ] NO`
- **Nota del propietario (commit `bba72d6`):** «Si, y quita el arranque de multiples ventanas python antes de correr la interfaz, ya que al abrir el programa lo primero que se ejecuta varias veces es como 5 ventanas python vacias, pequeñas y sin titulo»
- **Estado:** aprobada el 2026-11-25 (commit `bba72d6`) y confirmada en **F-003** el 2026-11-26 (commit `73dcdcd`); **aplicada en parte** el 2026-11-26 (ciclo 60): splash de nivel superior pintado antes de la ventana principal, `destroy()` al cerrarlo y fin de las ventanas vacías de Windows. El triple clic de la titlebar queda con **F-004**.

### Q-011 — Ventana: arrastre con la ventana maximizada y ajuste a media pantalla
- **Tipo:** cambio de engine
- **Fecha:** 2026-11-23
- **Qué se propone:** con la ventana maximizada, arrastrar la titlebar no debe
  moverla: se restaura a tamaño normal y sigue el cursor. Subirla al borde
  superior maximiza y llevarla a un borde lateral la ajusta a media pantalla,
  con transiciones suaves.
- **Archivos/componentes afectados:** `lib/window_manager_bridge.py`,
  `lib/TitleBar.py`, `lib/immersive_titlebar.py`, `packagemaker.py`.
- **Riesgo y efectos secundarios:** hoy el puente llama a `startSystemMove()`
  aunque la ventana esté maximizada (el manejador original de `TitleBar` sí lo
  comprobaba). Cambia el ciclo de vida de la ventana y depende de los gestos
  nativos de Windows, que no se pueden verificar desde este entorno. Riesgo
  medio-alto. Detalle en `bugs.md` (R-6a1f8c23).
- **Respuesta del propietario (JesusQuijada34):** `[x] SÍ`  `[ ] NO`
- **Estado:** aprobada el 2026-11-25 (commit `bba72d6`) y confirmada en **F-004** el 2026-11-26 (commit `73dcdcd`). **Aplicada** en el ciclo 64 (commit `c346946`): arrastrar la titlebar maximizada restaura la ventana a su tamaño normal bajo el cursor y luego la mueve; un clic suelto no la desmaximiza. **Ciclo 65:** aplicado el límite de tres gestos (R-2f8b6a31): dos gestos maximizan o restauran y el tercero entra en pantalla completa, que ahora maximiza la ventana al entrar. Queda pendiente de verificación visual en Windows el ajuste a media pantalla (lo cubre el snap nativo del gestor de ventanas).

### Q-013 — Actualizaciones silenciosas de parches de seguridad
- **Tipo:** cambio de engine
- **Fecha:** 2026-11-23
- **Qué se propone:** si no hay release nueva, descargar en silencio el último
  commit, ejecutar las pruebas de BlindCube, compilar, abrir el programa con la
  salida oculta y, si no hay errores, ofrecer «Reiniciar para aplicar el
  parche»; al reiniciar se reemplazan los archivos y se notifica
  `{versión}-{commit}`. Sin estar compilado, descargar el ZIP del último commit
  y reemplazar archivos.
- **Archivos/componentes afectados:** `updater.py`, `lib/coreUpdater/`,
  `lib/blindcubeEngine/`, `version.res`, `details.xml`.
- **Riesgo y efectos secundarios:** el programa se reemplaza a sí mismo;
  requiere red, permisos de escritura y verificación de integridad, y un fallo
  puede dejar la instalación a medias. Riesgo alto.
- **Respuesta del propietario (JesusQuijada34):** `[x] SÍ`  `[ ] NO`
- **Nota del propietario (commit `bba72d6`):** «si y con registros y diff de archivos que no fueron actualizados, para lo mejor, dejar el actualizador de ultimo, eso si, se debe de comprobar si esta compilado o no, si no esta compilado, ofrecer el ultimo commit y un metodo para saber en que commit se encuentra usando regresiones y adelantamientos y al mismo tiempo un diff para ver, si todos los diff pasan a 1, saber que hay que actualizar la app y dejar una marca del commit para saber el estado, pero si esta compilado guiarse del release o del commit del release y compararlo con el ultimo commit en el repo para saber como actualizar, pero se usara blindcube en si mismo para instalar el paquete y reemplazar los archivos»
- **Estado:** aprobada el 2026-11-25 (commit `bba72d6`) y confirmada en **F-006** el 2026-11-26 (commit `73dcdcd`). **Aplicada en parte** en el ciclo 79: `lib/patch_watch.py` consulta el último commit de `main` (sólo `GET`, sin token), lo compara con el commit local y avisa en la barra de estado y en Configuración → Notificaciones; respeta el modo red «uso medido» y se apaga con `PM_PATCH_CHECK=0`. **Pendiente:** descargar y aplicar el parche con verificación de integridad y reinicio controlado, y marcar el commit en los paquetes compilados para que también ellos puedan comparar. No requiere una aprobación nueva: forma parte de F-006, ya confirmada.

### Q-014 — Eventos en el sidebar y temas de temporada
- **Tipo:** mejora
- **Fecha:** 2026-11-23
- **Qué se propone:** mostrar banners de eventos/anuncios en el sidebar y
  cambiar adhesivos, fuentes y detalles de la interfaz y la titlebar según la
  temporada (p. ej. Halloween).
- **Archivos/componentes afectados:** `lib/notificationSystem.py`,
  `lib/app_icons.py`, `lib/design_tokens.py`, `source/qss/*`,
  `packagemaker.py`.
- **Riesgo y efectos secundarios:** introduce contenido remoto (descarga y
  caché de imágenes) y cambios visuales estacionales. Tú mismo lo aparcaste
  hasta tener un release estable sin reportes. Riesgo medio.
- **Respuesta del propietario (JesusQuijada34):** `[x] SÍ`  `[ ] NO`
- **Nota del propietario (commit `bba72d6`):** «si, reemplazando por completo el recuadro del sidebar"Contexto"»
- **Estado:** aprobada el 2026-11-25 (commit `bba72d6`), pero **aplazada por el propietario** en `bugs.txt`: «lo de los eventos y ads no va todavia, queda como feature pendiente despues de que este libre, sin reportes, un release estable funcionando». No se implementa hasta que lo reactive; no requiere confirmación final nueva.

### Q-023 — Conectar proyectos a repositorios de GitHub y extensión CloudCube
- **Tipo:** cambio de engine
- **Fecha:** 2026-11-25
- **Qué se propone:** vincular un proyecto a un repositorio de GitHub eligiendo
  si es público o privado, y añadir una extensión de sidebar llamada
  **CloudCube** que reserve los datos en la cuenta del usuario y garantice que
  la aplicación no se pierde con datos privados en el túnel.
- **Archivos/componentes afectados:** `lib/github_identity.py`,
  `lib/github_issue_reporter.py`, `addons/*.yaml`, `packagemaker.py`,
  `docs/privacy.md`, `tests/`.
- **Riesgo y efectos secundarios:** alto; crea repositorios y sube contenido
  del usuario, requiere permisos de escritura del token y una política de
  privacidad clara. Un fallo podría publicar datos privados.
- **Respuesta del propietario (JesusQuijada34):** `[x] SÍ`  `[ ] NO`
- **Nota del propietario (commit `73dcdcd`):** «pero hay que manifestar el backend de la rama render para que se inicie sesion con github y enviar un codigo a la app para hacer un inicio de sesion mucho mas mejor y directo»
- **Estado:** aprobada el 2026-11-26 (commit `73dcdcd`) con la instrucción de manifestar el backend de la rama `render` para iniciar sesión con GitHub y enviar un código a la aplicación; pendiente de implementación.

### Q-024 — El updater como extensión con notificaciones de Leviathan
- **Tipo:** cambio de engine
- **Fecha:** 2026-11-25
- **Qué se propone:** incrustar el actualizador como extensión del sidebar y
  usar el permiso de notificaciones del motor Leviathan.
- **Archivos/componentes afectados:** `updater.py`, `lib/coreUpdater/`,
  `lib/leviathan_ui/`, `addons/*.yaml`, `packagemaker.py`, `tests/`.
- **Riesgo y efectos secundarios:** alto; se solapa con Q-013/F-006 (el
  programa se reemplaza a sí mismo) y cambia el punto de entrada del updater.
- **Respuesta del propietario (JesusQuijada34):** `[x] SÍ`  `[ ] NO`
- **Estado:** aprobada el 2026-11-26 (commit `73dcdcd`, autoría verificada); pendiente de implementación.

### Q-025 — Completar el motor Leviathan y el action bar como control
- **Tipo:** cambio de engine
- **Fecha:** 2026-11-25
- **Qué se propone:** terminar Leviathan para reducir las líneas de creación de
  controles y layouts, de modo que Leviathan envíe los QSS a cada control y
  layout, con el action bar como control personalizado.
- **Archivos/componentes afectados:** `lib/leviathan_ui/`,
  `lib/page_action_bar.py`, `lib/design_tokens.py`, `lib/fluent_theme.py`,
  `packagemaker.py`, `tests/`.
- **Riesgo y efectos secundarios:** alto; reescribe la construcción de toda la
  interfaz y su sistema de estilos, con riesgo de regresiones visuales y de
  compatibilidad con el respaldo sin `leviathan_ui`.
- **Respuesta del propietario (JesusQuijada34):** `[x] SÍ`  `[ ] NO`
- **Estado:** aprobada el 2026-11-26 (commit `73dcdcd`, autoría verificada); pendiente de implementación.

### Q-028 — Librería de paneles y pestañas verticales con action bar propia
- **Tipo:** cambio de engine
- **Fecha:** 2026-11-26 (issue #14)
- **Qué se propone:** extraer una librería de paneles y pestañas verticales como
  las de Configuración, de modo que cada panel traiga su propio action bar y
  lleve por defecto el nombre de la extensión. Las cinco páginas y los addons
  se reconstruirían sobre esa librería.
- **Archivos/componentes afectados:** `lib/page_action_bar.py`,
  `lib/settings_cards.py`, `lib/settings_panel.py`, `packagemaker.py`,
  `addons/*.yaml`, `tests/`.
- **Riesgo y efectos secundarios:** alto; reescribe la estructura de todas las
  páginas y se solapa con Q-025 (action bar como control de Leviathan). No
  cambia la ley de nombres, el formato `.iflapp` ni el contenido de los
  paquetes.
- **Respuesta del propietario (JesusQuijada34):** `[x] SÍ`  `[ ] NO`
- **Nota del propietario (commit `73dcdcd`):** «hazlo con compatibilidad»
- **Estado:** aprobada el 2026-11-26 (commit `73dcdcd`, con la nota «hazlo con compatibilidad»); pendiente de implementación.

### Q-031 — Addons empaquetados en `lib/addons/` y addons DLL externos
- **Tipo:** cambio de engine
- **Fecha:** 2026-11-26 (issue #14)
- **Qué se propone:** las extensiones de sistema se empaquetan en carpetas
  dentro de `lib/addons/` (con su YAML ejecutor: funciones, clases e
  importaciones definidas en YAML) y se añade un apartado para instalar
  extensiones basadas en DLL: ZIP con starter, SVG para el sidebar y el YAML que
  añade su configuración a Configuración; los addons que fallan reportan el
  error en vez de romper la ventana.
- **Archivos/componentes afectados:** `lib/addons_engine.py`, `addons/`,
  `lib/settings_panel.py`, `lib/hardening.py` (firma), `packagemaker.py`,
  `tests/`.
- **Riesgo y efectos secundarios:** alto; cargar DLL de terceros es una
  superficie de riesgo (código nativo sin firma) y un intérprete YAML
  sustituiría a Python para las extensiones. Se implementaría con lista de
  confianza y verificación de firma. Recomiendo partir de Q-028 (librería de
  paneles) antes que de esta.
- **Respuesta del propietario (JesusQuijada34):** `[x] SÍ`  `[ ] NO`
- **Nota del propietario (commit `73dcdcd`):** «eso si, tienes razon, porque pueden meter virus de extraccion de datos y fuga, se puede comprometer el programa, tienes que sandboxear las dlls que tienen codigo sospechoso y restringir llamadas a exposiciones de llaves y credenciales del sistema, por ejemplo saber la api de una persona y enviarla a un servidor, debes de ser cuidadoso hasta con los disfraces, de igual se haran parches a la base de datos impulsada por usuarios, para mantener la base limpia y fuerte frente a codigos maliciosos, o tambien ayudarse de un antivirus, aunque antivirus no sabe la base exacta de una fuga de datos»
- **Estado:** aprobada el 2026-11-26 (commit `73dcdcd`) con la instrucción de sandboxear las DLL sospechosas y restringir el acceso a claves y credenciales del sistema; pendiente de implementación.

### Q-037 — Portar el método de compilación y rastreo de proyectos de la 3.2.6 (issue #26)
- **Tipo:** cambio de engine
- **Fecha:** 2026-11-28
- **Qué se propone:** el propietario pide extraer de la versión 3.2.6 el método
  con el que se compilaban y rastreaban los proyectos, porque «la 3.2.6 tiene el
  mejor código para rastrear proyectos y saber cuál hay que compilar», y
  reemplazarlo en **los dos motores de compilación** sin eliminar el blindaje ni
  la extensión (doble factor de compilación). La 3.2.6 compila con PyInstaller
  y no tiene el motor BlindCube.
- **Comportamiento actual:** `lib/project_locator.locate_project()` compara la
  identidad canónica de la carpeta y cae a `details.xml`; el build usa
  `lib/compilers.py` (Nuitka por defecto, PyInstaller, zipapp) con el sandbox de
  Q-019. El reporte no aporta el código de la 3.2.6 ni el error concreto de
  compilación.
- **Comportamiento solicitado:** sustituir el rastreo y la invocación de
  compilación por los de la 3.2.6 en FlatCube y BlindCube, conservando el
  blindaje y la extensión.
- **Archivos/componentes afectados:** `lib/project_locator.py`,
  `lib/compilers.py`, `lib/blindcubeEngine/*`, `lib/flatcubeEngine/*` (si
  existe), `lib/BuildThread.py` y sus pruebas.
- **Riesgo y efectos secundarios:** riesgo alto de romper el empaquetado y las
  garantías del entorno aislado; sin el código de la 3.2.6 ni una traza del
  fallo no se puede reproducir ni comparar. Requiere que el propietario adjunte
  la versión 3.2.6 (o los módulos exactos) y el error observado.
- **Respuesta del propietario (JesusQuijada34):** `[X, Solo el rastreo de proyectos basado en los fields] SÍ`  `[ ] NO`
- **Estado:** aprobada **sólo** para el rastreo de proyectos basado en los fields el 2026-11-29 (commit `501e5e0`, autoría verificada con la API de GitHub). **Aplicada esa parte** en el ciclo 109 (2026-11-30, commits `52c97d1` y `ce18b7a`): `locate_project()` compara primero los campos de `details.xml` (publisher, app, plataforma y versión, con alias y `1.0` == `1.0.0`) y deja el nombre de la carpeta como respaldo; `BuildThread` y el CLI pasan la versión. Verificado con `tests/test_project_locator_fields.py` (9 casos) y la suite completa (1.652 pasan). Sigue bloqueada la otra mitad: hace falta la versión 3.2.6 o sus módulos de rastreo y una traza del fallo; el método de compilación no se sustituye.

### Q-041 — Plugin de autoactualización por portal web o por git (issue #32)
- **Tipo:** cambio de engine
- **Fecha:** 2026-12-01
- **Qué se propone:** añadir un plugin/página de actualización con **dos métodos
  independientes** para llevar PackageMaker a su último commit o release:
  (A) **portal web**, descargando el release o el archivo del commit desde
  GitHub, y (B) **git**, con `fetch`/`pull` sobre el clon local. Debe funcionar
  en cualquier sistema operativo y avisar en cuanto haya que actualizar, con
  una respuesta clara al usuario. Es una petición de funcionalidad nueva
  (issue #32, etiqueta `suggestion`).
- **Comportamiento actual:** `lib/patch_watch.py` (etapa 1 de Q-013/F-006) sólo
  hace un `GET` anónimo a `api.github.com/.../commits/main`, compara con el
  commit local y avisa por la barra de estado y una notificación cada 6 h; **no
  descarga, no aplica y no toca la instalación**. `updater.py` y
  `lib/coreUpdater/` instalan paquetes `.iflapp` de los proyectos, no
  actualizan PackageMaker. No existe autoactualización ni método git.
- **Comportamiento solicitado:** notificación instantánea de commit/release
  nuevo y, a elección del usuario, actualización por portal web o por git, con
  métodos independientes y multiplataforma.
- **Archivos/componentes afectados:** `lib/patch_watch.py`, un nuevo módulo de
  autoactualización (p. ej. `lib/self_update.py`), un addon
  `addons/updates.yaml` si va como página, `packagemaker.py`,
  `lib/settings_panel.py`, `lib/coreUpdater/*`, `lang/*.json` y pruebas.
- **Riesgo y efectos secundarios:** alto. Descargar y reemplazar archivos, o
  ejecutar `git pull`, es ejecución de código remoto sobre la instalación del
  usuario; exige verificación de integridad/firma, reinicio controlado,
  reversión si falla, respeto del modo red «uso medido» y manejo de bloqueos de
  archivo en Windows y permisos en POSIX. Un fallo puede dejar la aplicación
  sin arrancar. Se relaciona con Q-013/F-006 (etapa 2) y Q-024, ya aprobados.
- **Respuesta del propietario (JesusQuijada34):** `[X, hazlo inteligente] SÍ`  `[ ] NO`
- **Nota del propietario (commit `ef3d70d`, 2026-12-02):** «hazlo inteligente»:
  el propietario delega la elección de método e integridad. Se implementará por
  etapas: primero el aviso (ya existe con `lib/patch_watch.py`), después la
  actualización por portal web con descarga verificada por firma/checksum y
  reversión, y por último la vía git (`fetch`/`pull` sobre el clon local), cada
  una apagable y respetando el modo red «uso medido».
- **Estado:** **aprobada el 2026-12-02** (commit `ef3d70d`). Vía **git
  implementada** en el ciclo 126 (`lib/self_update.py` + botón «Actualizar
  ahora», con `fetch` y `merge --ff-only`, reversión y modo medido
  respetado). Falta la vía «portal web», que exige verificación de
  integridad y reversión propias.

### Q-042 — Migrar todos los controles y sus QSS al motor Leviathan (issue #45)
- **Tipo:** cambio de engine
- **Fecha:** 2026-12-02
- **Qué se propone:** que el motor **Leviathan** dibuje los controles y objetos,
  con sus QSS, y añadir nuevos controles reutilizables —`actionbar`,
  `flexsidebar`, `btable` («button table»), etc.— para reducir las líneas de
  construcción de interfaz en `packagemaker.py`. Es una **ampliación de Q-025**
  (completar Leviathan y el action bar como control) y **Q-028** (librería de
  paneles y pestañas verticales), que ya están aprobadas.
- **Comportamiento actual:** `lib/leviathan_ui/` sólo cubre splash, titlebar,
  wipe/lights, diálogos, barra de progreso, scripting, depuración y táctil. Los
  controles generales (`QLineEdit`, `QComboBox`, `QPushButton`, tablas, sidebar y
  barras de acción) se crean y estilan a mano en `packagemaker.py`,
  `lib/page_action_bar.py`, `lib/SidebarItem.py`, `lib/design_tokens.py` y
  `source/qss/*.qss`. En Leviathan **no existen** `actionbar`, `flexsidebar` ni
  `btable`.
- **Comportamiento solicitado:** Leviathan expone controles con su QSS resuelto
  desde los tokens y las plantillas, y PackageMaker los instancia en lugar de
  construir cada widget a mano; se añaden `actionbar`, `flexsidebar` y `btable`
  como controles del motor.
- **Archivos/componentes afectados:** `lib/leviathan_ui/`,
  `lib/leviathan_bridge.py`, `lib/design_tokens.py`, `lib/qss_loader.py`,
  `source/qss/*.qss`, `lib/page_action_bar.py`, `lib/SidebarItem.py`,
  `packagemaker.py`, `lib/fluent_theme.py` y `tests/`.
- **Riesgo y efectos secundarios:** alto. Reescribe la construcción de toda la
  interfaz y su sistema de estilos, con riesgo de regresiones visuales y de
  comportamiento y de romper el respaldo sin `leviathan_ui` (CI/Linux). Debe
  hacerse **con compatibilidad**, con respaldo no-op, en fases, y sin cambiar la
  ley de nombres, el formato `.iflapp` ni el contenido de los paquetes.
- **Plan por fases propuesto:** (1) `actionbar` como control de Leviathan con el
  respaldo actual; (2) `flexsidebar`; (3) `btable`; (4) migración de los
  controles base y sus QSS. Cada fase con pruebas propias y sin romper el
  respaldo.
- **Respuesta del propietario (JesusQuijada34):** `[ ] SÍ`  `[ ] NO`
- **Estado:** registrada el 2026-12-02 desde el issue #45 (`suggestion`). El
  propietario pidió hacerla **después de terminar todas las issues**, así que
  queda en cola y **no se implementa en este ciclo**; al ser un cambio de engine
  que no se puede probar entero de una vez, no se autoaprueba (sección 21).

### Q-043 — Ayuda por tópicos y gestor de addons externos (issue #63)
- **Tipo:** cambio de engine
- **Fecha:** 2026-12-03
- **Qué se propone:** ampliar la ayuda con tópicos en `docs/topics/*__LANG.md`
  (glosario, índice, ramas, SVG), reorganizar cada addon a una carpeta con
  `addon.yaml`, `addon.xml`, `settings.json`, `addon.py` y librería (`dll`/`so`),
  instalar paquetes `.addonkpkg`/ZIP con su id y añadir una página **Addons**
  con mosaicos y un interruptor de activación inmediata (con aviso y
  desactivación forzada si la extensión está en uso).
- **Comportamiento actual:** los manifiestos viven en `lib/addons/*.yaml`
  (un fichero por página) y el motor solo construye páginas internas; no hay
  librería de addon ni instalación de extensiones externas. La ayuda tiene 9
  temas fijos en `lib/help_page.py` con textos en `lang/*.json`.
- **Comportamiento solicitado:** addons como carpetas con manifiesto, ajustes y
  punto de entrada; extensión externa empaquetada y página de gestión. La parte
  de empaquetado y DLL solapa con **Q-031** (ya aprobada, pendiente).
- **Archivos/componentes afectados:** `lib/addons_engine.py`, `lib/addons/`,
  `lib/help_page.py`, `docs/topics/`, `packagemaker.py`,
  `tools/generate_lang_files.py` y `tests/`.
- **Riesgo y efectos secundarios:** alto. Cargar una librería nativa externa
  (`dll`/`so`) y ejecutar manifiestos es una superficie de seguridad; exige
  firma, aislamiento y un respaldo seguro. La ayuda por tópicos es de bajo
  riesgo y puede entregarse aparte (R-9c2e4a71).
- **Respuesta del propietario (JesusQuijada34):** `[ ] SÍ`  `[ ] NO`
- **Estado:** registrada el 2026-12-03 desde el issue #63. No se implementa en
  este ciclo ni se autoaprueba: la carga de librerías nativas externas entra en
  las restricciones duras de seguridad de la sección 21. La ampliación de la
  ayuda queda en `bugs.md` como mejora normal **R-9c2e4a71**.

### Q-044 — Control de la interfaz por JSON/ids y redirección a páginas (issues #79 y #80)
- **Tipo:** cambio de engine
- **Fecha:** 2026-12-05
- **Qué se propone:** que AIDE pueda invocar acciones de la interfaz mediante
  una API de comandos con id (al estilo de los comandos de VS Code), por
  ejemplo `app.makeself(main="...", ...)`, y que al pedir «créame un proyecto»
  o «compílalo» redirija a la página correspondiente y rellene el formulario.
- **Comportamiento actual:** AIDE responde con texto y la conversación queda en
  la página. No ejecuta acciones ni cambia de página; la creación y la
  compilación se hacen a mano en sus páginas.
- **Comportamiento solicitado:** un registro de comandos con id y validación de
  argumentos, invocación desde el asistente y navegación entre páginas con
  precarga de campos, incluida la posibilidad de disparar la creación con los
  archivos adjuntos.
- **Archivos/componentes afectados:** `lib/aide_backend.py`, `lib/aide_page.py`,
  `packagemaker.py`, `lib/page_action_bar.py`, el motor de addons y `tests/`.
- **Riesgo y efectos secundarios:** alto. Ejecutar acciones desde texto libre
  (crear, compilar, escribir ajustes) abre una superficie de abuso y de errores
  destructivos; exige una lista blanca de comandos, confirmación del usuario
  para acciones que escriben y pruebas de extremo a extremo. No se puede
  verificar en este entorno sin el SDK de Copilot instalado.
- **Respuesta del propietario (JesusQuijada34):** `[ ] SÍ`  `[ ] NO`
- **Estado:** registrada el 2026-12-05 desde los issues #79 y #80. No se
  implementa ni se autoaprueba: no se puede probar de extremo a extremo aquí y
  la ejecución de acciones desde texto libre requiere lista blanca y
  confirmación. El historial persistente y los acuses honestos quedan como
  mejora normal **R-2e7b9a43**.

### Q-045 — Addons como carpetas con scripts propios, YAML ampliado y notificaciones como extensión (issue #83)
- **Tipo:** cambio de engine
- **Fecha:** 2026-12-05
- **Qué se propone:** organizar cada función en `addons/` como una carpeta con
  sus propios scripts de Python (`addon.py`, `addon.yaml`/`addon.xml`,
  `settings.json`), con un addon principal que actúe de cargador e importe las
  extensiones mediante una interfaz común. Los componentes de creación y
  compilación (makeself, BlindCube, FlatCube) pasarían a ser addons
  independientes y el paquete final no llevaría scripts sueltos. El YAML de
  addons se ampliaría para describir estructura, diseño y comportamiento. La
  notificación se convertiría en un widget reutilizable/extensión que una
  aplicación pueda invocar aunque el servicio estuviera apagado.
- **Comportamiento actual:** las páginas son addons declarativos
  (`lib/addons/*.yaml`) cuyos builders viven en `packagemaker.py`; el YAML sólo
  declara id, sección, orden, textos e icono. Las notificaciones son un módulo
  interno (`lib/notificationSystem.py`), no una extensión invocable.
- **Comportamiento solicitado:** addons autocontenidos con código propio,
  cargador común, YAML ampliado y servicio de notificaciones reutilizable.
- **Archivos/componentes afectados:** `lib/addons_engine.py`, `addons/`,
  `packagemaker.py`, `lib/notificationSystem.py`, `lib/notification_card.py`,
  los builders de compilación y el empaquetado de `scripts/ci_build.py`.
- **Riesgo y efectos secundarios:** alto. Cargar código de addons externos
  amplía la superficie de ejecución y solapa con Q-031 (addons empaquetados y
  DLL) y Q-043 (addons como carpetas y gestor de extensiones). La carga de
  librerías nativas o código no confiable entra en las restricciones duras de
  seguridad de la sección 21. Exige una interfaz estable, lista blanca y
  pruebas de compatibilidad con los addons actuales.
- **Respuesta del propietario (JesusQuijada34):** `[ ] SÍ`  `[ ] NO`
- **Estado:** registrada el 2026-12-05 desde el issue #83. No se implementa ni
  se autoaprueba: la carga de código externo es una restricción de seguridad y
  el cambio no se puede probar de extremo a extremo en este entorno. Las partes
  de interfaz (notificaciones, contador, iconos SVG, QMessageBox iOS) quedan
  como mejora normal **R-8f3a1c64**.

---

## Confirmación final de cambios de engine aprobados

La regla de mantenimiento exige una confirmación final, indicando exactamente
qué comportamiento cambiará, antes de tocar el engine. Estos cinco puntos ya
tienen tu `SÍ` del commit `bba72d6`; marca `SÍ` sólo si quieres que se
implementen tal como se describen. Sin esta marca no se modifica el engine.

### F-002 — Q-007: reorganizar `lib/` por motores y renombrar a GlassCube

- **Qué cambiará:** los módulos se agruparán en `lib/blindcubeEngine/`,
  `lib/flatcubeEngine/` y `lib/makeselfEngine/`, cada motor en su carpeta, y la
  copia vendorizada de `leviathan_ui` pasará a llamarse **GlassCube**. Se
  actualizarán imports, `requirements.txt` y pruebas.
- **Archivos/componentes:** todo `lib/`, `packagemaker.py`, `updater.py`,
  `tests/`.
- **Riesgo:** alto; rotura masiva de imports y del empaquetado.
- **Respuesta del propietario (JesusQuijada34):** `[x] SÍ`  `[ ] NO`
- **Nota del propietario (commit `73dcdcd`):** «con cuidado, primero clasificar archivos de engine, ordenar y hacer funcionar»
- **Estado:** confirmación final aprobada el 2026-11-26 (commit `73dcdcd`) con la nota «con cuidado, primero clasificar archivos de engine, ordenar y hacer funcionar»; pendiente de implementación.

### F-004 — Q-011: arrastre y ajuste de la ventana maximizada

- **Qué cambiará:** arrastrar la titlebar con la ventana maximizada la
  restaurará a tamaño normal y la moverá con el cursor; subirla al borde
  superior la maximizará y llevarla a un borde lateral la ajustará a media
  pantalla, con transiciones suaves. Se añade el gesto de triple clic para
  pantalla completa. Como máximo se atenderán tres gestos: dos
  maximizar/restaurar y el máximo para pantalla completa.
- **Archivos/componentes:** `lib/window_manager_bridge.py`, `lib/TitleBar.py`,
  `lib/immersive_titlebar.py`, `packagemaker.py`.
- **Riesgo:** medio-alto; depende de gestos nativos que no se pueden verificar
  en Linux.
- **Respuesta del propietario (JesusQuijada34):** `[x] SÍ`  `[ ] NO`
- **Estado:** confirmación final aprobada el 2026-11-26 (commit `73dcdcd`); pendiente de implementación.

### F-005 — Q-012: tareas en segundo plano y barra marquee

- **Qué cambiará:** el guardado y las acciones largas dejarán de bloquear la
  interfaz; mientras haya trabajo se oscurecerá la ventana y se animará una
  barra marquee fina bajo todas las barras de acción. Las notificaciones
  nativas sustituirán al diálogo iOS, elegible en «Aspecto → PushBox».
- **Archivos/componentes:** `lib/page_action_bar.py`, `lib/settings_panel.py`,
  `lib/ios_progress_dialog.py`, `lib/notificationSystem.py`, `lib/report.py`,
  `packagemaker.py`.
- **Riesgo:** alto; escritura concurrente de `pm.data` y cambio del modelo de
  avisos.
- **Respuesta del propietario (JesusQuijada34):** `[x] SÍ`  `[ ] NO`
- **Estado:** confirmación final aprobada el 2026-11-26 (commit `73dcdcd`). Barra marquee aplicada en el ciclo 129 (R-2d8e6f14) y PushBox en el ciclo 130 (Q-012 completa).

### F-006 — Q-013: actualizaciones silenciosas de parches de seguridad

- **Qué cambiará:** si no hay release nueva, el updater descargará el último
  commit, ejecutará las pruebas de BlindCube, compilará, abrirá el programa con
  salida oculta y, si no hay errores, ofrecerá «Reiniciar para aplicar el
  parche»; al reiniciar se reemplazan los archivos y se notifica
  `{versión}-{commit}`. Sin estar compilado, descargará el ZIP del último
  commit y reemplazará archivos, con registro y diff de lo no actualizado y una
  marca del commit aplicado. Se comprobará si el programa está compilado antes
  de elegir la ruta.
- **Archivos/componentes:** `updater.py`, `lib/coreUpdater/`,
  `lib/blindcubeEngine/`, `version.res`, `details.xml`.
- **Riesgo:** alto; el programa se reemplaza a sí mismo y un fallo puede dejar
  la instalación a medias.
- **Respuesta del propietario (JesusQuijada34):** `[x] SÍ`  `[ ] NO`
- **Nota del propietario (commit `73dcdcd`):** «un fallo reporta algo usando la cuenta logueada, mejor contraste»
- **Estado:** confirmación final aprobada el 2026-11-26 (commit `73dcdcd`) con la nota «un fallo reporta algo usando la cuenta logueada, mejor contraste»; pendiente de implementación.

---

## Historial

El detalle completo de las preguntas resueltas está en
`docs/archive/confirm_history.md`. Resumen:

| ID | Título | Decisión |
|---|---|---|
| Q-020 | Traducir toda la interfaz al cambiar de idioma | aprobada el 2026-11-26 (commit `73dcdcd`) y aplicada sin reconstruir páginas (ciclos 58-59, 113-114); **completada** el 2026-12-02 en el ciclo 137: el editor traduce el diálogo de Python, los selectores de archivo, la lista de intérpretes y la posición del cursor. |
| Q-012 | Tareas en segundo plano, barra marquee y PushBox | aprobada el 2026-11-25 (commit `bba72d6`) y confirmada en **F-005** (commit `73dcdcd`); **completada** el 2026-12-02 en los ciclos 129-130: marquee global (R-2d8e6f14) y PushBox (preferencia `notification_style`, aviso flotante no modal y actualización en vivo). |
| Q-039 | Cómo avisa del segundo arranque la instancia única (issue #25) | aprobada con la **opción B** el 2026-11-29 (commit `501e5e0`, |
| Q-036 | Q-026: ¿se invierte también la superficie y el texto de las pestañas? | aprobada con la **opción A** el 2026-11-29 (commit `501e5e0`, autoría verificada con la API de GitHub) e **implementada** el 2026-11-30 en el ciclo 101 (commit `b73bb3... |
| Q-026 | Sidebar translúcido y colores de pestañas por tema | aprobada el 2026-11-26 (commit `73dcdcd`, autoría verificada) y |
| Q-038 | El doble clic de la titlebar maximiza antes del tercer gesto | aprobada con la **opción B** (retrasar ~300 ms el maximizado del doble clic) el 2026-11-29 (commit `501e5e0`, autoría verificada con la API de GitHub) e **implementada... |
| Q-018 | El build del CLI no valida `details.xml` y adivina la versión | aprobada el 2026-11-26 (commit `73dcdcd`, autoría verificada); |
| Q-033 | Alcance restante de Q-012 sin hilo de guardado (R-7c4a1e95) | aprobada el 2026-11-29 (commit `501e5e0`, autoría verificada con |
| Q-034 | Cómo instalar un `.iflapp` desde el updater de los proyectos | aprobada con la **opción A** (`[X, A] SÍ`) el 2026-11-29 |
| Q-035 | Q-018: ¿bloqueo duro o aviso en el build headless? | aprobada con la **opción A** (`[X, A] SÍ`) el 2026-11-29 |
| Q-032 | Splash dentro de la ventana principal, estilo UWP (issue #15) | aprobada el 2026-11-26 (commit `0addecb`, autoría verificada con |
| Q-029 | AIDE como chatbot con backend, API, servidor y puerto | aprobada el 2026-11-26 (commit `73dcdcd`, autoría verificada con |
| Q-030 | Perfil de GitHub como extensión y orden del sidebar | aprobada el 2026-11-26 (commit `73dcdcd`, autoría verificada con |
| Q-022 | Addons en `lib/addons/` e instalación desde la aplicación | aprobada el 2026-11-26 (commit `73dcdcd`, autoría verificada con |
| Q-021 | Sección de ayuda global de la aplicación | aprobada el 2026-11-26 (commit `73dcdcd`, autoría verificada con |
| Q-027 | Duración mínima del splash y reporte de tirones del arranque | aprobada el 2026-11-26 (commit `73dcdcd`, autoría verificada con |
| Q-019 | Entorno aislado de compilación (reporte del propietario) | aprobada el 2026-11-26 (commit `73dcdcd`, autoría verificada con |
| Q-017 | CLI en el `updater.py` de las plantillas | aprobada el 2026-11-26 (commit `73dcdcd`, autoría verificada |
| Q-016 | `create` del CLI sobrescribe un proyecto existente sin avisar | aprobada con la **opción B** (`--force` para sobrescribir y |
| Q-015 | `updater.py --update --silent` con `.iflapp` sigue abriendo una ventana | aprobada con `[x] SÍ` en el commit `73dcdcd` (2026-11-26; |
| Q-001 | Telemetría centralizada de errores (R-d23039c0) | aprobada. `[x] SÍ` marcado por JesusQuijada34 en el commit |
| Q-002 | Acentos en publisher y appname (R-5d8e2a41) | aprobada. `[x] SÍ` en el commit `0ac5457` (2026-11-23). |
| Q-003 | Conservar la capitalización del publisher (R-4c8e1f27) | aprobada. `[x] SÍ` en el commit `0ac5457` (2026-11-23). |
| Q-005 | Aislamiento estricto BlindCube/FlatCube y `.blindkpkg` | aprobada. `[x] SÍ` en el commit `0ac5457` (2026-11-23). |
| Q-006 | Pruebas previas y diálogo `.env` en BlindCube | aprobada. `[x] SÍ` en el commit `0ac5457` (2026-11-23). |
| Q-009 | Rediseño de UI (acento naranja, tarjetas iOS, configuración) | aprobada con la nota «ya se propuso anteriormente, pero revisa |
| Q-010 | Sidebar: hover y modo contraído (R-5b1d9e47) | aprobada con la nota «se hizo pero el parpadeo sigue, los iconos |
| Q-040 | (ANULADA) Publicar las dos correcciones de empaquetado del issue #28 | **anulada el 2026-11-30** por instrucción del propietario: los bugs reproducibles se publican sin confirmación. No requiere respuesta; las correcciones se publican en ... |

