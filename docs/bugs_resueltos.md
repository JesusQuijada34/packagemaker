# Índice de bugs resueltos — Influent Package Maker

Índice compacto de las entradas ya resueltas. El detalle completo de cada
corrección vive en `CHANGELOG.md` y en el issue correspondiente. Este archivo
es histórico: no se lee en los ciclos de mantenimiento.

**266 entradas resueltas.**

| ID | Título | Usuario | Fecha | Prioridad | Commit |
|---|---|---|---|---|---|
| R-9a3c7e21 | AIDE no permitía cancelar la espera: el botón de envío quedaba deshabilitado; ahora pasa a «Cancelar», retira la burbuja, devuelve el texto al campo y descarta la respuesta tardía (issue #85) | JesusQuijada34 (push `61e5694`, prueba de regresión) | 2026-12-05 | Media. | ciclo 159. |
| R-4a8e2c73 | El Acerca de no tenía desplazamiento: en ventanas bajas el layout comprimía las etiquetas a 4 px y la descripción del motor desaparecía; ahora el cuerpo vive en un `QScrollArea` y la barra de acciones queda fija (issue #84, parte reproducible) | JesusQuijada34 (issue #84, reporte desde la aplicación) | 2026-12-05 | Media. | ciclo 158. |
| R-7f3b9d15 | «Adjuntar los reportes automáticos pendientes» sólo añadía títulos y tipos; ahora adjunta el contenido completo (descripción, traceback y entorno) de hasta 20 reportes en `reportes_pendientes.txt` (issue #83, punto 1) | JesusQuijada34 (issue #83, reporte desde la aplicación) | 2026-12-05 | Media. | ciclo 158. |
| R-2e7b9a43 | AIDE pierde la conversación al cerrar la app y no muestra el estado de cada mensaje; ahora el historial se guarda por usuario en `data/aide_history.json`, se restaura al abrir la página, «Nueva conversación» lo borra y cada mensaje muestra «enviando»/«enviado» sin simular lectura (issues #79 y #80) | JesusQuijada34 (issues #79 y #80, reportes desde la aplicación) | 2026-12-05 | Media. | ciclo 157. |
| R-3d9f1a62 | AIDE fallaba con `Model "gpt-4.1" is not available` y el traceback JSON-RPC: el SDK valida el modelo al enviar, no al crear la sesión; ahora se reintenta con otro modelo en el envío y los errores se muestran en una línea (issue #81) | JesusQuijada34 (issue #81, reporte desde la aplicación) | 2026-12-05 | Alta. | ciclo 156. |
| R-7a9c3e51 | AIDE pedía el modelo «auto» y fallaba con «Auto couldn't pick a model: the routing service is unavailable»; ahora normaliza los enrutadores, elige siempre un modelo concreto y explica el fallo de routing (issues #79 y #80) | JesusQuijada34 (issues #79 y #80, reportes desde la aplicación) | 2026-12-05 | Alta. | ciclo 155. |
| R-4b2d8f60 | La interfaz se congelaba al abrir AIDE y al enviar: `copilot_available()` importaba el SDK en el hilo de la GUI y el contexto del proyecto se recorría antes de lanzar el hilo; ahora usa `find_spec` y recolecta el contexto dentro del hilo `pm-aide` | JesusQuijada34 (issues #79 y #80, reportes desde la aplicación) | 2026-12-05 | Alta. | ciclo 155. |
| R-6f2a9d17 | AIDE enviaba el modelo `gpt-5.4`, que Copilot no conoce (`JSON-RPC Error -32603`); ahora elige un modelo real del SDK, descarta el marcador antiguo y, si ninguno sirve, explica cuáles hay y dónde cambiarlo (issues #71 y #77) | JesusQuijada34 (issues #71 y #77, reportes desde la aplicación) | 2026-12-04 | Alta. | ciclo 154. |
| R-8a2e5b41 | El envío de reportes no mostraba progreso y usaba texto temporal: ahora corre en un hilo, enciende la barra de actividad, deshabilita los controles que podrían interrumpirlo y anuncia el resultado con una notificación (issue #68) | JesusQuijada34 (issue #68, reporte desde la aplicación) | 2026-12-03 | Media. | ciclo 151. |
| R-7c1d4e28 | La notificación mostraba un recuadro borroso enorme con la capa blanca en el centro: el desenfoque de Windows se aplicaba a toda la ventana, márgenes de la sombra incluidos (issue #67) | JesusQuijada34 (issue #67, reporte desde la aplicación) | 2026-12-03 | Media. | ciclo 151. |
| R-3f7a2c95 | AIDE no respondía con «mode must be 'coding-agent' or 'empty'»: el reintento usaba `mode="copilot-cli"`, un valor que el SDK rechaza (issue #69) | JesusQuijada34 (issue #69, reporte desde la aplicación) | 2026-12-03 | Media. | ciclo 151. |
| R-6a2d8b41 | El `QThread` de la página de perfil se destruía mientras descargaba repositorios (issue #36); verificado y cerrado en el ciclo 150 | JesusQuijada34 (issue #36, reporte automático `QtMessage`) | 2026-12-03 | Media. | ciclo 127 (`9a8d9ea`), cerrado en el ciclo 150. |
| R-9b5e2a41 | La fuente elegida en Configuración no llegaba a los estilos locales: `FONT_STACK` se importaba por valor en cuatro módulos y las hojas de cada widget llevan su propia `font-family`; ahora `ui_font_stack()` y `rewrite_ui_font_family()` propagan el cambio al instante | JesusQuijada34 (issue #55, reporte desde la aplicación) | 2026-12-03 | Media. | ciclo 149. |
| R-6c8d4f23 | La tarjeta PushBox recortaba el mensaje de tres líneas y los botones; además el aviso de actualización no servía fuera de un clon de git; nueva tarjeta con altura dinámica, expansión y canal de releases | JesusQuijada34 (issue #59, reporte desde la aplicación) | 2026-12-03 | Media. | ciclo 149. |
| R-5a9c3e72 | Configuración: el aviso de parches anunciaba «cada 6 h» aunque el modo en vivo consulta cada 2 min y los controles de actualizaciones vivían en «Notificaciones y avisos»; se añaden tarjeta propia, intervalo dinámico, tarjeta «Carpetas y datos», grupos de tarjetas, icono de fuentes e índice de extensiones del sidebar | JesusQuijada34 (issue #60, reporte desde la aplicación) | 2026-12-03 | Media. | ciclo 147. |
| R-7b4e2a19 | «notificaciones» 17,29 s: la validación del token de la sesión cacheada corría `fetch_profile`/`fetch_avatar` en el hilo de la interfaz y bloqueaba el arranque | JesusQuijada34 (issue #57, reporte automático `StartupLag`) | 2026-12-03 | Media. | ciclo 146. |
| R-7d3a8e42 | La segunda pasada del tema re-pulía los 26 controles de la página inicial (12 `QLabel` y 12 `QLineEdit`) aunque su hoja no hubiera cambiado | JesusQuijada34 (issue #54, reporte automático `StartupLag`) | 2026-12-03 | Baja. | ciclo 147. |
| R-6d1e4a83 | Arranque con tirones: «fuente» 13,79 s y «ventana» 10,98 s; el `StartupLag` del issue #54 confirma «fuente» 0,85 s y «ventana» 2,76 s, con la interfaz lista (4,73 s) antes de retirar el splash (5,00 s) | JesusQuijada34 (issues #37, #51 y #54, reportes automáticos `StartupLag`) | 2026-12-03 | Media. | ciclos 127–146. |
| R-7b3e2d18 | El reporte `StartupLag` descartaba el retraso real de la compuerta del splash («notificaciones» 12,41 s con la interfaz lista en 2,23 s) y el cierre de la cortina se cobraba al servicio de notificaciones | JesusQuijada34 (issue #53, reporte automático desde la aplicación) | 2026-12-03 | Media. | ciclo 146. |
| R-3c9d1a75 | Las etiquetas de hardware del entorno del reporte (`env.*`) seguían en inglés en los doce catálogos no españoles; las traducciones curadas vivían como claves sueltas en la raíz del JSON | auditoría interna de mantenimiento (ciclo 145), al revisar la traducción del reporte automático | 2026-12-03 | Media. | ciclo 145. |
| R-1a6f9c42 | Configuración → Notificaciones y avisos: «Modo táctil» no activaba ni desactivaba el gesto de deslizar hasta reiniciar, sin aviso de reinicio | auditoría interna de mantenimiento (ciclo 144), al comprobar que cada preferencia de Configuración llegue a su control | 2026-12-03 | Baja. | ciclo 144. |
| R-4d8b1e73 | Configuración → Apariencia: «Opacidad tarjetas UI» (0–40 %) no aplicaba el alfa a ninguna tarjeta y mover el control no pedía repintado | auditoría interna de mantenimiento (ciclo 143), al comprobar que las preferencias de Apariencia lleguen a sus controles | 2026-12-03 | Baja. | ciclo 143. |
| R-8d4f1c62 | Configuración → Apariencia: el grosor del indicador del sidebar (0–8 px) no se aplicaba; 0 se convertía en 3 | auditoría interna de mantenimiento (ciclo 142), al revisar que las preferencias de Apariencia lleguen a sus controles | 2026-12-03 | Baja. | ciclo 142. |
| R-5c8a2f14 | La barra fina de actividad conservaba el acento anterior al cambiarlo en Configuración → Apariencia | auditoría interna de mantenimiento (ciclo 141), al revisar la propagación del acento en las barras de acción | 2026-12-03 | Baja. | ciclo 141. |
| R-6b8d4a21 | AIDE no respondía con `CopilotClient.__init__() missing ... 'mode'`: el SDK exige `mode` en unas versiones y no lo acepta en otras | JesusQuijada34 (issue #48, reporte desde la aplicación) | 2026-12-03 | Media. | ciclo 138. |
| R-4a7c2e91 | Configuración → Notificaciones y avisos: el estilo PushBox/iOS vivía en Apariencia y no se aplicaba, el aviso de parches decía «cada 6 h» y la fuente elegida no llegaba a los QSS | JesusQuijada34 (issue #49, reporte desde la aplicación) | 2026-12-03 | Media. | ciclo 138. |
| R-2f8d6c14 | El reporte `StartupLag` cobraba la espera mínima del splash a la fase «notificaciones» (25,1 s y 4,2 s) | JesusQuijada34 (issues #50 y #52, reportes automáticos desde la aplicación) | 2026-12-03 | Media. | ciclo 138. |
| R-4c8a9e21 | Registrar dos veces la misma fuente devolvía `None` porque la caché se consultaba por el nombre del archivo y no por la clave del registro | auditoría interna de mantenimiento (ciclo 136), al revisar la resolución de fuentes del arranque | 2026-12-02 | Baja. | ciclo 136. |
| R-9d3e5a17 | `--inspect` mostraba «Autor :» vacío: la identidad parcial de la cabecera no se completaba desde el `details.xml` en claro | auditoría interna de mantenimiento (ciclo 135), al comprobar el paquete del repositorio | 2026-12-02 | Media. | ciclo 135. |
| R-2a7c9f31 | `--compiler` se descartaba en silencio junto a `--engine`; ahora el CLI avisa del backend que se usará y del que se ignora | auditoría interna de mantenimiento (ciclo 135), al compilar un proyecto de prueba | 2026-12-02 | Media. | ciclo 135. |
| R-5e8c2d47 | La GPU de Reportes seguía desconocida en Windows lento: PowerShell con 4 s y vacío memorizado (residual del issue #47) | JesusQuijada34 (issue #47, auditoría del ciclo 134) | 2026-12-02 | Media. | ciclo 134. |
| R-4f8b2d61 | Equipo y CPU desconocidos, desplegable de AIDE oscuro, iconos del Acerca de ilegibles y «FLARM» en la descripción (issue #47) | JesusQuijada34 (issue #47, reporte desde la aplicación) | 2026-12-02 | Media. | ciclo 133. |
| R-4e7a1c93 | El aviso de commit nuevo no se veía con las notificaciones genéricas apagadas y el arranque respetaba el intervalo de 6 h (issue #46) | JesusQuijada34 (issue #46, reporte desde la aplicación) | 2026-12-02 | Media. | ciclo 132. |
| R-8b2f4d16 | En tema claro, el hover del botón de retroceso de Configuración se teñía de gris oscuro (issue #41) | JesusQuijada34 (issue #41, reporte desde la aplicación) | 2026-12-02 | Media. | ciclo 131. |
| R-3e9a7c52 | Los desplegables mostraban la flecha nativa de Win32 en vez del chevron del sistema (issue #41) | JesusQuijada34 (issue #41, reporte desde la aplicación) | 2026-12-02 | Media. | ciclo 131. |
| R-6f2b9d41 | Cerrar el diálogo de progreso iOS con el desenfoque de `leviathan_ui` dejaba un filtro de eventos huérfano y Qt abortaba el proceso | auditoría interna de mantenimiento (ciclo 130), al probar PushBox (Q-012) | 2026-12-02 | Media. | ciclo 130. |
| R-7f4a2c63 | El tramo `ventana_pagina_inicial` del reporte `StartupLag` no tenía etiqueta en ningún catálogo (issue #37) | auditoría interna de mantenimiento (ciclo 128), al revisar el desglose del arranque | 2026-12-02 | Baja. | ciclo 128. |
| R-3c8e1a57 | El desglose de «ventana» no separaba armazón, primera página, barra de estado, personalización ni cierre; el tema re-pulía barras idénticas (issue #37) | auditoría interna de mantenimiento (ciclo 128), al revisar el desglose del arranque | 2026-12-02 | Media. | ciclo 128. |
| R-6b4c2e19 | El actualizador no aplicaba los commits nuevos: avisaba del parche pero no existía ninguna vía que lo instalara (issue #39, Q-041 vía git) | JesusQuijada34 (issue #39, reporte desde la aplicación) | 2026-12-02 | Alta. | ciclo 126. |
| R-6f4a2c91 | `Ctrl+C` abría un issue de reporte automático «KeyboardInterrupt» (issue #40) | JesusQuijada34 (issue #40, reporte automático desde la aplicación) | 2026-12-02 | Baja. | ciclo 126. |
| R-7c4b1e92 | El tema claro pintaba campos negros, la barra de acciones transparente y textos ilegibles; completa R-4c9e2f73 (issue #34) | JesusQuijada34 (issue #34, reporte desde la aplicación) | 2026-12-02 | Media. | ciclo 125. |
| R-8a3c5e17 | El arranque no se veía deslizarse desde abajo: la animación se agotaba antes del primer fotograma y fundía una ventana translúcida (issue #38) | JesusQuijada34 (issue #38, sugerencia desde la aplicación) | 2026-12-02 | Baja. | ciclo 125. |
| R-5b7d9e24 | La tarjeta Configuración → AIDE no reflejaba los cambios hechos en la página AIDE (issue #35) | JesusQuijada34 (issue #35, reporte desde la aplicación) | 2026-12-02 | Media. | ciclo 125. |
| R-9f3c1d58 | La ayuda de `--help` del CLI seguía en español (issue #14, Q-020) | JesusQuijada34 (`bugs.txt`: traducciones incompletas; issue #14) | 2026-12-02 | Baja. | ciclo 125. |
| R-2b9e4c17 | La notificación no cabía en su ventana translúcida (`UpdateLayeredWindowIndirect failed`, `bugs.txt`) | JesusQuijada34 (`bugs.txt`, salida de la terminal al crear un proyecto) | 2026-12-01 | Media. | ciclo 121. |
| R-6b9f2d41 | Los diálogos y la barra de estado del editor seguían en español (issue #14, Q-020) | JesusQuijada34 (`bugs.txt`: traducciones incompletas; issue #14) | 2026-12-01 | Baja. | ciclo 119. |
| R-5d2e8a41 | El editor de código seguía en español (issue #14, Q-020) | JesusQuijada34 (`bugs.txt`: traducciones incompletas; issue #14) | 2026-12-01 | Baja. | ciclo 118. |
| R-4d2a7e18 | `--version` lanzaba el updater en vez de mostrar la versión | auditoría interna de mantenimiento (ciclo 117), al probar los comandos headless | 2026-12-01 | Media. | ciclo 117. |
| R-2c7d9f41 | El landing de login tapaba la cortina del splash y el desvanecido no se veía (issue #17) | JesusQuijada34 (issue #17) | 2026-12-01 | Media. | ciclo 116. |
| R-7d2b5e94 | Reportes desbordaba los márgenes laterales en ventana normal (issue #31) | JesusQuijada34 (issue #31, reporte desde la aplicación) | 2026-12-01 | Media. | ciclo 115. |
| R-8b1d4e62 | Los flags del CLI se ignoraban o se rechazaban según su posición respecto al subcomando | auditoría interna de mantenimiento (ciclo 112), al probar el CLI de extremo a extremo | 2026-11-30 | Media. | ciclo 112. |
| R-6b2f4d18 | El subcomando `compile` ignoraba el backend, la salida, la plataforma y el motor pedidos | auditoría interna de mantenimiento (ciclo 111), al probar el build headless de extremo a extremo | 2026-11-30 | Media. | ciclo 111. |
| R-4f9c2b71 | Arranque: la fase «fuente» repetía la enumeración de familias y el hash de las fuentes (mejora) | auditoría interna de mantenimiento (ciclo 110), sobre los reportes `StartupLag` de los issues #19, #29 y #30 | 2026-11-30 | Media. | ciclo 110. |
| Q-037 (rastreo) | Rastreo de proyectos por los campos de `details.xml` (issue #26) | JesusQuijada34 (issue #26; aprobación en `CONFIRM.MD`) | 2026-11-30 | Alta. | `52c97d1`, `ce18b7a` (ciclo 109). |
| R-3c8e4b72 | Configuración sin color de acento ni modo de ventana (mejora) | JesusQuijada34 (`bugs.txt`, commit `bba72d6`) | 2026-11-30 | Baja. | `7e7b0c1` (ciclo 108). |
| Q-039 B | El segundo arranque no avisaba en el ejecutable de Windows (issue #25) | JesusQuijada34 (issue #25; aprobación en `CONFIRM.MD`) | 2026-11-28 | Baja. | `2648c23` (ciclo 107). |
| R-0b8d2c47 | README sin capturas ni pasos de instalación (issue #27) | JoseSuppini34 (issue #27) | 2026-11-28 | Baja. | `160dce3` (ciclo 104). |
| R-4f1c8d27 | Nuitka abortaba con el destino de datos `.` (issue #28) | MaribelAguilera34 (issue #28) | 2026-11-30 | Alta. | `3cf60a6` (ciclo 103). |
| R-8a3d6e15 | `pack_iflapp()` no ampliaba la cabecera (issue #28) | MaribelAguilera34 (issue #28) | 2026-11-30 | Alta. | `3cf60a6` (ciclo 103). |
| R-2f9b7c14 | El tema claro no se aplicaba al contenido (issue #18, Q-036 A) | JesusQuijada34 (issue #18) | 2026-11-30 | Alta. | `b73bb30` (ciclo 101). |
| R-4c8a2f61 | Las pestañas no invertían su superficie ni su texto con el tema (issue #20, Q-036 A) | JesusQuijada34 (issue #20) | 2026-11-30 | Media. | `b73bb30` (ciclo 101). |
| R-5a7d2f16 | Fondo translúcido y colores de pestañas por tema (`bugs.txt`, issue #11, Q-026/Q-036 A) | JesusQuijada34 (`bugs.txt`, issue #11) | 2026-11-30 | Media. | sidebar `804c50c` (ciclo 75); pestañas `b73bb30` (ciclo 101). |
| R-6c2e4d91 | La titlebar se maximizaba en el segundo gesto del triple clic (issue #17, Q-038 B) | JesusQuijada34 (issue #17) | 2026-11-29 | Media. | `4a9ad0e` (ciclo 100). |
| R-7f2b9c41 | El updater de los proyectos no podía instalar un `.iflapp` (Q-034 A) | auditoría interna de mantenimiento (ciclo 70), al implementar Q-017; no hay reporte externo | 2026-11-29 | Alta. | ciclo 99. |
| R-4c9e1a72 | Los avisos del asistente de creación seguían en español | auditoría interna de mantenimiento (ciclo 98), en la línea del reporte del propietario sobre las traducciones incompletas (`bugs.txt`) y de la mejora Q-020 | 2026-11-29 | Baja. | `27227ca` (ciclo 98). |
| R-3f7a9c21 | La cabecera del explorador del editor decía «Sin proyecto» en todos los idiomas | auditoría interna de mantenimiento (ciclo 97), en la línea del reporte del propietario sobre las traducciones incompletas (`bugs.txt`) y de la mejora Q-020 | 2026-11-29 | Baja. | `f64c65f` (ciclo 97). |
| R-1d4a7f36 | «Project» del editor sin traducir en los doce idiomas | JesusQuijada34 (`bugs.txt`: traducciones incompletas; Q-020) | 2026-11-29 | Baja. | `f64c65f` (ciclo 97). |
| R-6a1f3d82 | El diálogo «Abrir con…» sólo se traducía con la traducción automática activada | auditoría interna de mantenimiento (ciclo 96), en la línea del reporte del propietario sobre las traducciones incompletas (`bugs.txt`) y de la mejora Q-020 | 2026-11-29 | Media. | `d703aaa` (ciclo 96). |
| R-4b7c2e19 | El título del reporte de tirones nombraba la primera fase medida, no la más lenta (issue #19) | auditoría interna de mantenimiento (ciclo 95), a partir del reporte automático del propietario (issue #19) | 2026-11-29 | Media. | `ea4eb9e` (ciclo 95). |
| R-9e7a4c25 | Los reportes automáticos se redactaban en español con otra interfaz | auditoría interna de mantenimiento (ciclo 94), en la línea del reporte del propietario sobre las traducciones incompletas (`bugs.txt`) | 2026-11-29 | Media. | `75af230` (ciclo 94). |
| R-5b8d1c74 | El texto del issue de reporte seguía en español con otra interfaz | auditoría interna de mantenimiento (ciclo 93), en la línea del reporte del propietario sobre las traducciones incompletas (`bugs.txt`) | 2026-11-29 | Media. | `f11fb99` (ciclo 93). |
| R-4d7a2b93 | La tabla del entorno del reporte mostraba el tipo de distribución en español | auditoría interna de mantenimiento (ciclo 92), en la línea del reporte del propietario sobre las traducciones incompletas (`bugs.txt`) | 2026-11-29 | Media. | `cf49312` (ciclo 92). |
| R-2c8e1f74 | Retraducir borraba los valores interpolados («Versión {version}») | auditoría interna de mantenimiento (ciclo 91), en la línea del reporte del propietario sobre las traducciones incompletas (`bugs.txt`) | 2026-11-29 | Media. | `d1f8798` (ciclo 91). |
| R-4e9b7c21 | El estado del updater perdía el mensaje de error en 12 idiomas | auditoría interna de mantenimiento (ciclo 90) | 2026-11-29 | Media. | `26d058e` (ciclo 90). |
| R-6f1a8d42 | Etiquetas de campo ilegibles en los avisos de validación | auditoría interna de mantenimiento (ciclo 90) | 2026-11-29 | Baja. | `26d058e` (ciclo 90). |
| R-7a5d3e18 | El asistente de MoonFix mostraba la versión vacía en las incidencias | auditoría interna de mantenimiento (ciclo 89) | 2026-11-28 | Baja. | ciclo 89. |
| R-9d2c4f61 | El asistente de MoonFix no seguía el idioma de la interfaz | auditoría interna de mantenimiento (ciclo 89), en la línea del reporte del propietario sobre las traducciones incompletas (`bugs.txt`) | 2026-11-28 | Baja. | ciclo 89. |
| R-8f2e5b13 | AIDE como chatbot de la base del código (issue #23) | JesusQuijada34 (issue #23) | 2026-11-28 | Media. | ciclo 88. |
| R-1a7c6d94 | Faltan temas de ayuda y explicar cada artefacto (issue #22) | JesusQuijada34 (issue #22) | 2026-11-28 | Media. | ciclo 87. |
| R-3d6a8f25 | Instancia única: el segundo arranque se rechaza (issue #25) | JesusQuijada34 (issue #25) | 2026-11-28 | Media. | ciclo 86. |
| R-9b5d3e72 | El borde del sidebar no se ve como en Reportes (issue #21) | JesusQuijada34 (issue #21) | 2026-11-28 | Baja. | ciclo 85. |
| R-4b8e2c76 | Modo inmersivo: la titlebar no se revelaba, el icono de salir era inalcanzable y la ventana no cubría la barra de tareas (issue #17) | JesusQuijada34 (issue #17) | 2026-11-28 | Alta. | ciclo 83. |
| R-5e9c1d87 | Perfil duplicado y recuento de repositorios perdido (issue #24) | JesusQuijada34 (issue #24) | 2026-11-28 | Alta. | ciclo 82. |
| R-8b5c1d47 | El subtítulo de la barra mostraba el Markdown de los catálogos | auditoría interna de mantenimiento (ciclo 81) | 2026-11-28 | Baja. | ciclo 81. |
| R-2a8d4b73 | AIDE como chatbot con backend, API y credenciales en Configuración (Q-029) | JesusQuijada34 (issue #14) | 2026-11-26 | Media. | ciclo 81. |
| R-5c9a3e17 | El splash pasa a vivir dentro de la ventana principal, estilo UWP (Q-032) | JesusQuijada34 (issue #15) | 2026-11-28 | Media. | ciclo 80. |
| R-4a9d1c63 | La vigilancia de parches sólo consultaba al arrancar | auditoría interna de mantenimiento (ciclo 80) | 2026-11-28 | Media. | ciclo 80. |
| R-6f1c8e35 | Perfil de GitHub como extensión y orden del sidebar (Q-030) | JesusQuijada34 (issue #14) | 2026-11-26 | Media. | ciclo 78. |
| R-2c8d4f71 | Addons en `lib/addons/` e instalación desde Configuración (Q-022) | JesusQuijada34 (issue #11) | 2026-11-25 | Baja. | ciclo 77. |
| R-8f4b2d61 | El sidebar nunca pintaba su fondo QSS (parte de Q-026) | auditoría interna de mantenimiento (ciclo 75) | 2026-11-27 | Media. | `804c50c` (ciclo 75). |
| R-7b3e9a52 | Sección de ayuda global de la aplicación (Q-021) | JesusQuijada34 (issue #11) | 2026-11-25 | Media. | `d97237a` (ciclo 74). |
| R-7b2c9e51 | El splash se retiraba antes de que la interfaz estuviera dibujada y los tirones del arranque no se reportaban (Q-027) | JesusQuijada34 (issue #13) | 2026-11-26 | Alta. | ciclo 73. |
| R-4d9e2b61 | El build no usaba un entorno aislado por proyecto | JesusQuijada34 (`bugs.txt`) | 2026-11-25 | Alta. | ciclo 72. |
| R-6b4d2f81 | Las cuatro ventanas del updater morían al construirse | auditoría interna de mantenimiento (ciclo 71) | 2026-11-27 | Alta. | ciclo 71. |
| R-3a9c6e28 | El updater de plantilla creaba la `QApplication` en el hilo de vigilancia | auditoría interna de mantenimiento (ciclo 70) | 2026-11-27 | Media. | ciclo 71. |
| R-7c4a1e95 | La interfaz se congelaba al guardar ajustes | JesusQuijada34 (`bugs.txt`) | 2026-11-25 | Alta. | ciclo 69. |
| R-3e7d1c58 | `compile-only` no retiraba el fuente del paquete | JesusQuijada34 (auditoría interna de mantenimiento) | 2026-11-21 | Media. | ciclo 68. |
| R-7d4b2c95 | Maximizar o restaurar congelaba la interfaz (~270 ms por gesto) | JesusQuijada34 (`bugs.txt`) | 2026-11-25 | Alta. | ciclo 67. |
| R-8d3f6a21 | El backend Nuitka no podía compilar (opciones inválidas y API embebida sin proteger) | JesusQuijada34 (issue #15 / `bugs.txt`) | 2026-11-25 | Alta. | ciclo 66. |
| R-2f8b6a31 | La titlebar no limita los gestos a tres (máx./restaurar/fullscreen) | JesusQuijada34 (`bugs.txt`) | 2026-11-23 | Media. | ciclo 65. |
| R-6a1f8c23 | Arrastrar la titlebar maximizada movía la ventana | JesusQuijada34 (`bugs.txt`) | 2026-11-23 | Alta. | `c346946`. |
| R-dd68f3f4 | Ruta de exportación en Termux/Android | JesusQuijada34 (issue #4) | 2026-07-05 | Alta. | `b305945`. |
| R-730ee37a | `QTextCursor.End` en PyQt6 | JesusQuijada34 (issue #4) | 2026-07-05 | Crítica. | verificado en `b305945` (códig… |
| R-f478fbef | Empaquetado `.iflapp` con proyecto abierto | JesusQuijada34 (issue #4) | 2026-07-05 | Alta. | `b305945`. |
| R-062ec1b5 | `WinError 193` al abrir el IDE | JesusQuijada34 (issue #4) | 2026-07-05 | Alta. | verificado en `b305945` (códig… |
| R-e2d317ce | Gestor de apps lista artefactos compilados | JesusQuijada34 (issue #4) | 2026-07-05 | Media. | `b305945`. |
| R-739d5fec | `UnicodeEncodeError` en consola Windows | JesusQuijada34 (issue #4) | 2026-07-05 | Media. | verificado en `b305945` (códig… |
| R-e1a87de9 | Persistencia y aplicación de ajustes | JesusQuijada34 (issue #4) | 2026-07-05 | Alta. | `b305945`. |
| R-8f2c41d9 | El backend zipapp no podía empaquetarse | JesusQuijada34 (auditoría interna de man… | 2026-11-21 | Alta (deja s… | `5aa823b`. |
| R-c47a9e12 | `--harden` ignorado en compilaciones headless | JesusQuijada34 (auditoría interna de man… | 2026-11-21 | Media (opció… | `5aa823b`. |
| R-2e83a7bd | El subcomando `compile` ignoraba la salida de Termux | JesusQuijada34 (auditoría interna de man… | 2026-11-21 | Alta (el art… | `d2670a1`. |
| R-4b7e91a2 | El banner de plataforma contaminaba la salida JSON | JesusQuijada34 (auditoría interna de man… | 2026-11-21 | Media (rompe… | `d2670a1`. |
| R-9c1d5f60 | `create` no copiaba el icono fuera de la raíz del repo | JesusQuijada34 (auditoría interna de man… | 2026-11-21 | Media (artef… | `d2670a1`. |
| R-a5f06c38 | Un método de `--harden` mal escrito desactivaba el blindaje | JesusQuijada34 (auditoría interna de man… | 2026-11-21 | Media (fallo… | `d2670a1`. |
| R-d74e0b19 | `--ide-compile` imprimía cada línea dos veces | JesusQuijada34 (auditoría interna de man… | 2026-11-21 | Baja (cosmét… | `d2670a1`. |
| R-b3f71a6c | Metadatos no canónicos rompían el CLI con un traceback | JesusQuijada34 (auditoría interna de man… | 2026-11-21 | Alta (pierde… | `e84e367`. |
| R-7c1e4a90 | `compile`/`moonfix` compilaban el proyecto equivocado | JesusQuijada34 (auditoría interna de man… | 2026-11-21 | Alta (puede… | `ab79f4a`. |
| R-91b6d2f4 | La verificación en sandbox no descifraba los paquetes con `--password` | JesusQuijada34 (auditoría interna de man… | 2026-11-21 | Media (el bu… | `ab79f4a`. |
| R-3a7c5e18 | Los avisos de importación contaminaban las acciones JSON | JesusQuijada34 (auditoría interna de man… | 2026-11-21 | Alta (rompe… | `7f708bb`. |
| R-9f2b64d1 | Los avisos auxiliares rompían el JSON de `--inspect`/`--shell-info` | JesusQuijada34 (auditoría interna de man… | 2026-11-21 | Media (fallo… | `7f708bb`. |
| R-6e04c8ab | El aviso de MoonFix con `details.xml` corrupto abortaba en cp1252 | JesusQuijada34 (auditoría interna de man… | 2026-11-21 | Media (abort… | `7f708bb`. |
| R-7d5b91c4 | MoonFix regeneraba la marca temporal y rompía la ley canónica | JesusQuijada34 (auditoría interna de man… | 2026-11-21 | Media (no im… | `c36df67`. |
| R-3f9a2c71 | El dropper lanzaba `updater.py` en los builds zipapp | JesusQuijada34 (auditoría interna de man… | 2026-11-21 | Media (el `.… | `325c0e9`. |
| R-7b1d4e92 | `--inspect` aceptaba cabeceras truncadas como paquete válido | JesusQuijada34 (auditoría interna de man… | 2026-11-21 | Baja (no cor… | `850de5c`. |
| R-8a4f1c6d | Cabeceras con tipos inesperados rompían `--inspect` | JesusQuijada34 (auditoría interna de man… | 2026-11-21 | Baja (no cor… | `f60f9ac`. |
| R-1c93e4b7 | El editor trataba módulos de la biblioteca estándar como dependencias de PyPI | JesusQuijada34 (auditoría interna de man… | 2026-11-21 | Media (falso… | `64c083a`. |
| R-4d7b2e91 | `updater.py` abortaba sin `leviathan_ui` | JesusQuijada34 (auditoría interna de man… | 2026-11-21 | Alta (el act… | `64c083a`. |
| R-6b1f8d20 | `--force-fonts` se ignoraba y abría la TUI | JesusQuijada34 (auditoría interna de man… | 2026-11-21 | Media (opció… | `64c083a`. |
| R-9e2a5c73 | `--app-version` reportaba una versión fija | JesusQuijada34 (auditoría interna de man… | 2026-11-21 | Media (infor… | `64c083a`. |
| R-2a7f6b41 | La plataforma de la cabecera no coincidía con el `details.xml` empaquetado | JesusQuijada34 (auditoría interna de man… | 2026-11-21 | Baja (metada… | `64c083a`. |
| R-6f2b9d31 | `--harden obfuscate` generaba Python inválido | JesusQuijada34 (auditoría interna de man… | 2026-11-21 | Alta (el art… | `f8fe305`. |
| R-8c4e1a72 | Los contenedores de motor lanzaban excepciones crudas con cabeceras corruptas | JesusQuijada34 (auditoría interna de man… | 2026-11-21 | Media (solo… | `f8fe305`. |
| R-1f4a7c92 | Un `pm.data` o `settings.json` con forma no-objeto impedía arrancar | JesusQuijada34 (auditoría interna de man… | 2026-11-21 | Alta (bloque… | `543e173`. |
| R-2b6d8e13 | Las cabeceras `.asksome` malformadas rompían `--shell-info` y la verificación | JesusQuijada34 (auditoría interna de man… | 2026-11-21 | Media (solo… | `543e173`. |
| R-3c9e1a57 | La extracción `.asksome` aceptaba rutas de unidad y exponía errores crudos | JesusQuijada34 (auditoría interna de man… | 2026-11-21 | Media (segur… | `543e173`. |
| R-5f8c2d91 | Los errores de `--inspect`/`--shell-info` contaminaban la salida JSON | JesusQuijada34 (auditoría interna de man… | 2026-11-21 | Media (rompe… | `78f9c28`. |
| R-7e3a9c14 | Los accesos directos `.desktop` no citaban rutas con espacios | JesusQuijada34 (auditoría interna de man… | 2026-11-22 | Alta (el acc… | `6fa3c51`. |
| R-4b8d2f61 | Un `install.json` corrupto rompía `--build-removeme` | JesusQuijada34 (auditoría interna de man… | 2026-11-22 | Media (robus… | `6fa3c51`. |
| R-9c5f1e28 | Un `.mexf` legacy con tipos inesperados rompía `--shell-plan` | JesusQuijada34 (auditoría interna de man… | 2026-11-22 | Media (robus… | `6fa3c51`. |
| R-4a1e7b93 | La limpieza del build se rendía ante el primer `WinError 32` | JesusQuijada34 (auditoría de la Fase 1.2… | 2026-11-22 | Alta (deja a… | — |
| R-8d2c5f60 | `blindcubeEngine` importaba `ProjectNameFormatter` de otro motor | JesusQuijada34 (auditoría de la Fase 2.1… | 2026-11-22 | Media (deuda… | — |
| R-5b1e9d47 | El asistente de proyecto avisaba con `QMessageBox` secos | JesusQuijada34 (auditoría de la Fase 3.3… | 2026-11-22 | Baja (cosmét… | — |
| R-9b4e7a52 | `.mexf` v1 con secciones mal tipadas rompía `--compile-mexf` y `--debug-mexf` | JesusQuijada34 (auditoría interna de man… | 2026-11-22 | Alta (el CLI… | `935da3c`. |
| R-2f7c8d31 | El identificador `.mexf` permitía escribir y borrar fuera del directorio de integración | JesusQuijada34 (auditoría interna de man… | 2026-11-22 | Alta (escrit… | `935da3c`. |
| R-6a1d3c94 | Un `.mexf` no UTF-8 provocaba traceback en el CLI | JesusQuijada34 (auditoría interna de man… | 2026-11-22 | Media (entra… | `935da3c`. |
| R-8e5b2f17 | `lib.native_shell --info` sin archivo lanzaba traceback | JesusQuijada34 (auditoría interna de man… | 2026-11-22 | Baja (herram… | `935da3c`. |
| R-4e7c2b91 | Una caché de sesión o un fichero de idioma corruptos impedían arrancar | JesusQuijada34 (auditoría interna de man… | 2026-11-22 | Alta (impide… | `7ce7a84`. |
| R-9a3d6f20 | Una configuración local con forma no-objeto rompía el editor y «Abrir con» | JesusQuijada34 (auditoría interna de man… | 2026-11-22 | Media (afect… | `7ce7a84`. |
| R-7f3a9c21 | Un `settings.json` con `build` no-objeto rompía `--ide-scan` | JesusQuijada34 (auditoría interna de man… | 2026-11-22 | Alta (rompe… | `38f0791`. |
| R-2c8e5d14 | `--ide-compile` lanzaba traceback con una carpeta inexistente | JesusQuijada34 (auditoría interna de man… | 2026-11-22 | Media (acció… | `38f0791`. |
| R-5a1f8e63 | `--ide-debug` dejaba escapar las excepciones del guion depurado | JesusQuijada34 (auditoría interna de man… | 2026-11-22 | Alta (puede… | `38f0791`. |
| R-3b8e5c71 | `install.json` con campos mal tipados rompía `--uninstall-asksome` | JesusQuijada34 (auditoría interna de man… | 2026-11-22 | Media. | `e9437cb`. |
| R-7c4d2a96 | Parámetros criptográficos mal tipados en `.blindkpkg` | JesusQuijada34 (auditoría interna de man… | 2026-11-22 | Media. | `e9437cb`. |
| R-1d9f6b34 | Parámetros criptográficos mal tipados en `.iflapp` | JesusQuijada34 (auditoría interna de man… | 2026-11-22 | Media. | `e9437cb`. |
| R-4f9b2c81 | Un `.asksome` con id `.`/`..` borraba fuera de la raíz de instalación | JesusQuijada34 (auditoría interna de man… | 2026-11-22 | Crítica. | `3f89823`. |
| R-7a3d5e62 | `--uninstall-asksome`/`--build-removeme` aceptaban `app_id` con traversal | JesusQuijada34 (auditoría interna de man… | 2026-11-22 | Alta. | `3f89823`. |
| R-2b9e4f73 | `--compile-mexf` lanzaba traceback si no podía escribir el `.asksome` | JesusQuijada34 (auditoría interna de man… | 2026-11-22 | Media. | `f9f635a`. |
| R-9d4c2f18 | La versión canónica bloqueaba la compilación | JesusQuijada34 (reporte manual en `bugs.… | 2026-11-22 | Alta (bloque… | `2011588`. |
| R-6c2a8f14 | Un `config/settings.json` no-objeto tumbaba la compilación | JesusQuijada34 (auditoría interna de man… | 2026-11-22 | Alta (bloque… | `b656928`. |
| R-8b3d1e57 | Una raíz de instalación `.asksome` inválida lanzaba traceback | JesusQuijada34 (auditoría interna de man… | 2026-11-22 | Media (error… | `b656928`. |
| R-2c7e9b41 | Metadatos no canónicos matan la QThread del build sin aviso | JesusQuijada34 (auditoría interna de man… | 2026-11-22 | Alta (build… | `3920254` y `81e1aec`. |
| R-5b3d8f27 | Carpeta de salida inaccesible lanza traceback al compilar | JesusQuijada34 (auditoría interna de man… | 2026-11-22 | Media (error… | `3920254` y `81e1aec`. |
| R-7f2b9c63 | Un `.run` con el `.iflapp` corrupto lanza traceback | JesusQuijada34 (auditoría interna de man… | 2026-11-22 | Media (el pa… | `caeef80`. |
| R-7c9e2a45 | Un `editor_config.json` con forma no válida rompía el arranque | JesusQuijada34 (auditoría interna de man… | 2026-11-22 | Media (impid… | `6f45dd0`. |
| R-4e8b2d17 | `--shell-info` lanzaba traceback con un paquete ilegible o una vista previa bloqueada | JesusQuijada34 (auditoría interna de man… | 2026-11-22 | Media (el co… | `edb049f`. |
| R-6d2f8a41 | `--compile-mexf` lanzaba traceback con entradas ilegibles | JesusQuijada34 (auditoría interna de man… | 2026-11-22 | Media (el co… | `f8ea814`. |
| R-4c7a9e13 | `--inspect-extract` lanzaba traceback con un destino bloqueado | JesusQuijada34 (auditoría interna de man… | 2026-11-23 | Media. | `743c914`. |
| R-8e2b5c43 | `--list-asksome` lanzaba traceback con una raíz ilegible | JesusQuijada34 (auditoría interna de man… | 2026-11-23 | Media. | `743c914`. |
| R-3d9f1a76 | `compile`/TUI lanzaban traceback con la carpeta base ilegible | JesusQuijada34 (auditoría interna de man… | 2026-11-23 | Alta (rompe… | `743c914`. |
| R-6c1e8b52 | `--buildthis`/`--ide-run`/`--shell-info` lanzaban traceback con rutas ilegibles | JesusQuijada34 (auditoría interna de man… | 2026-11-23 | Alta (`--bui… | `743c914`. |
| R-7b3e9c28 | `--install-asksome` lanzaba traceback con un artefacto ilegible | JesusQuijada34 (auditoría interna de man… | 2026-11-23 | Media. | `743c914`. |
| R-5a9d2f74 | Abrir una carpeta genérica o lanzar MoonFix por lotes tumbaba la GUI | JesusQuijada34 (auditoría interna de man… | 2026-11-23 | Media (crash… | `743c914`. |
| R-2f8a4d61 | `remove_tree` lanzaba `PermissionError` pese a prometer que no lanza | JesusQuijada34 (auditoría interna de man… | 2026-11-23 | Baja. | `743c914`. |
| R-9c1e5b74 | Valores numéricos corruptos en `pm.data` impedían arrancar la GUI | JesusQuijada34 (auditoría interna de man… | 2026-11-23 | Alta (impide… | `4e78f2e`. |
| R-2b7d4a90 | `find_flarm_project` revienta con una carpeta de proyectos ilegible o un `package_config.j… | JesusQuijada34 (auditoría interna de man… | 2026-11-23 | Alta (traceb… | `4e78f2e`. |
| R-5d8f1c36 | La depuración del editor `.mexf` lanzaba `yaml.YAMLError` en un slot de Qt | JesusQuijada34 (auditoría interna de man… | 2026-11-23 | Media (crash… | `4e78f2e`. |
| R-8a2f6d51 | `uninstall_plan` (rama Windows) dejaba escapar `OSError` | JesusQuijada34 (auditoría interna de man… | 2026-11-23 | Baja (incons… | `4e78f2e`. |
| R-5b1d9e47 | El hover del sidebar parpadeaba y los iconos quedaban apretados | JesusQuijada34 (respuesta a Q-010 en `CO… | 2026-11-23 | Media | vigésimo quinto ciclo. |
| R-7a3e1d92 | `CONFIRM.MD` quedó commiteado con marcadores de conflicto | JesusQuijada34 (commit `0ac5457`) | 2026-11-23 | Alta (rompe… | — |
| R-3c7a1e90 | El guardado de Configuración abortaba la aplicación con una ruta imposible | JesusQuijada34 (reporte de congelamiento… | 2026-11-23 | Alta | vigésimo sexto ciclo. |
| R-9e2b4d17 | Configuración repintaba el tema dos veces y reiniciaba el motor elegido | JesusQuijada34 (`bugs.txt`: «al maximiza… | 2026-11-23 | Media | vigésimo sexto ciclo. |
| R-4d8f2b61 | Botón Guardar en Configuración con opciones automáticas | JesusQuijada34 (`bugs.txt`: «en configur… | 2026-11-23 | Baja | vigésimo sexto ciclo. |
| R-2e7c4a91 | La preferencia de editor se guardaba dentro de `lib/` y un JSON no-objeto rompía «Abrir co… | auditoría interna del ciclo de mantenimi… | 2026-11-23 | Media | vigésimo séptimo ciclo (2026-1… |
| R-8b4d1f62 | El removedor generado revienta si `install.json` no es un objeto | auditoría interna del ciclo de mantenimi… | 2026-11-23 | Media | vigésimo séptimo ciclo (2026-1… |
| R-5c9a3e27 | Metadatos `.mexf` ilegibles abortaban el diálogo de instalación | auditoría interna del ciclo de mantenimi… | 2026-11-23 | Baja | vigésimo séptimo ciclo (2026-1… |
| R-3b6f9d24 | Una caché de fuentes de solo lectura tumbaba el CLI y la interfaz | auditoría interna del ciclo de mantenimi… | 2026-11-23 | Media | vigésimo octavo ciclo (2026-11… |
| R-9f4c2a71 | Caché de avatares no escribible y respuestas de GitHub no-JSON | auditoría interna del ciclo de mantenimi… | 2026-11-23 | Baja | vigésimo octavo ciclo (2026-11… |
| R-4a7c2e91 | `PythonPortableManager` reventaba con `data/pmCodeEditor` no escribible | auditoría interna del ciclo de mantenimi… | 2026-11-23 | Alta (impide… | vigésimo noveno ciclo (2026-11… |
| R-8f1d3b62 | Guardar `editor_config.json` abortaba con `data` de solo lectura | auditoría interna del ciclo de mantenimi… | 2026-11-23 | Media | vigésimo noveno ciclo (2026-11… |
| R-9a4c1e27 | La TUI cae con rutas sin permisos | auditoría interna del ciclo de mantenimi… | 2026-11-23 | Media | trigésimo ciclo (2026-11-23). |
| R-4d8a6c12 | El arranque cae si `data/` no se puede crear o leer | auditoría interna del ciclo de mantenimi… | 2026-11-23 | Alta | trigésimo primer ciclo (2026-1… |
| R-9e3b7a51 | Las acciones de GUI caen con rutas sin permisos | auditoría interna del ciclo de mantenimi… | 2026-11-23 | Media | trigésimo primer ciclo (2026-1… |
| R-6a2d8f43 | Termux sin almacenamiento compartido se queda sin salida | auditoría interna del ciclo de mantenimi… | 2026-11-23 | Media | trigésimo primer ciclo (2026-1… |
| R-7e4c1a92 | El arranque cae si `data/` impide leer la caché de sesión | JesusQuijada34 (auditoría interna de man… | 2026-11-23 | Alta (rompe… | trigésimo segundo ciclo (2026-… |
| R-2d8b6f31 | El build lanza traceback con `config/` del proyecto ilegible | JesusQuijada34 (auditoría interna de man… | 2026-11-23 | Alta (rompe… | trigésimo segundo ciclo (2026-… |
| R-9a5c3e74 | «Abrir con» cae con `config/` de la aplicación ilegible | JesusQuijada34 (auditoría interna de man… | 2026-11-23 | Media. | trigésimo segundo ciclo (2026-… |
| R-4e9c1a73 | el IDE `.iflapp` cae al compilar un proyecto ilegible | JesusQuijada34 (auditoría interna de man… | 2026-11-23 | Alta. | trigésimo tercer ciclo (2026-1… |
| R-7d2f8b14 | MoonFix cae con un proyecto de solo lectura | JesusQuijada34 (auditoría interna de man… | 2026-11-23 | Alta. | trigésimo tercer ciclo (2026-1… |
| R-6b3e9c52 | el splash del paquete no arranca con un proyecto sin permisos | JesusQuijada34 (auditoría interna de man… | 2026-11-23 | Media. | trigésimo tercer ciclo (2026-1… |
| R-4b9e2c71 | El compilador `.mexf` filtra `PermissionError` crudo con una raíz o una carpeta `app/` ile… | JesusQuijada34 (auditoría interna de man… | 2026-11-23 | Media (mensa… | se registra en el cierre del t… |
| R-3f7c1a94 | Una carpeta de accesos directos no escribible aborta `--install-asksome` | JesusQuijada34 (auditoría interna de man… | 2026-11-24 | Media (insta… | se registra en el cierre del t… |
| R-6b2e9d47 | `uninstall_asksome` filtra `PermissionError` y `OSError` crudos | JesusQuijada34 (auditoría interna de man… | 2026-11-24 | Media (mensa… | se registra en el cierre del t… |
| R-8c4a1f62 | `remove_tree` informa de un borrado que no ocurrió | JesusQuijada34 (auditoría interna de man… | 2026-11-24 | Alta (contra… | se registra en el cierre del t… |
| R-4a7e2c91 | `create` lanza traceback con una carpeta base sin permisos | JesusQuijada34 (auditoría interna de man… | 2026-11-24 | Media (robus… | se registra en el cierre del t… |
| R-6c9d3f52 | `moonfix`/`repair` lanzan traceback con un proyecto de solo lectura | JesusQuijada34 (auditoría interna de man… | 2026-11-24 | Media (robus… | se registra en el cierre del t… |
| R-8e2b7d64 | `compile`/`--buildthis` lanzan traceback con `dist/` bloqueado | JesusQuijada34 (auditoría interna de man… | 2026-11-24 | Alta (la com… | se registra en el cierre del t… |
| R-6f4b8a92 | Empaquetar un proyecto inaccesible aborta la GUI | JesusQuijada34 (auditoría interna de man… | 2026-11-24 | Alta (la acc… | se registra en el cierre del t… |
| R-1e7c3d58 | «Ejecutar» del gestor cae con una carpeta ilegible | JesusQuijada34 (auditoría interna de man… | 2026-11-24 | Media (acció… | se registra en el cierre del t… |
| R-9b5f2a74 | La TUI cae al abrir una carpeta sin `xdg-open` | JesusQuijada34 (auditoría interna de man… | 2026-11-24 | Media (TUI u… | se registra en el cierre del t… |
| R-3f8a7c21 | El IDE `.iflapp` aborta al abrir un proyecto con fuentes no UTF-8 | JesusQuijada34 (auditoría interna de man… | 2026-11-24 | Alta (pérdid… | se registra en el cierre del t… |
| R-9d2b6e45 | `--ide-compile` y el análisis del IDE ignoran la declaración PEP 263 | JesusQuijada34 (auditoría interna de man… | 2026-11-24 | Alta (compil… | se registra en el cierre del t… |
| R-6c4a1f83 | Blindaje y build fallan con fuentes y `settings.json` no UTF-8 | JesusQuijada34 (auditoría interna de man… | 2026-11-24 | Media (el bu… | se registra en el cierre del t… |
| R-2a9f4d17 | El depurador rechaza fuentes con declaración PEP 263 | JesusQuijada34 (auditoría interna de man… | 2026-11-24 | Media (el re… | se registra en el cierre del t… |
| R-5e8c1b42 | `pm.data` con números no finitos impide arrancar | JesusQuijada34 (auditoría interna de man… | 2026-11-24 | Alta (un arc… | se registra en el cierre del t… |
| R-7b3a9e58 | Cabecera `.iflapp` con números no finitos escapa como `OverflowError` | JesusQuijada34 (auditoría interna de man… | 2026-11-24 | Media (conte… | se registra en el cierre del t… |
| R-9c4d2f61 | El detector de dependencias del editor ignora PEP 263 | JesusQuijada34 (auditoría interna de man… | 2026-11-24 | Media (funci… | se registra en el cierre del t… |
| R-9e1a4c72 | `--build-removeme` lanza traceback con una raíz de instalación ilegible | JesusQuijada34 (auditoría interna de man… | 2026-11-24 | Media (acció… | se registra en el cierre del c… |
| R-4c8b2e91 | Un comando `.mexf` no ejecutable lanza traceback en `--debug-mexf --debug-run` | JesusQuijada34 (auditoría interna de man… | 2026-11-24 | Media (depur… | se registra en el cierre del c… |
| R-5d1c7a83 | Un `.mexf` YAML con claves legacy lanza `JSONDecodeError` con traceback | JesusQuijada34 (auditoría interna de man… | 2026-11-24 | Alta (los tr… | se registra en el cierre del c… |
| R-8c2f4b17 | Una respuesta inesperada del traductor automático aborta la interfaz | JesusQuijada34 (auditoría interna de man… | 2026-11-24 | Media (requi… | se registra en el cierre del c… |
| R-3a7f2d84 | Un comando `.mexf` con byte NUL lanza traceback en el depurador | JesusQuijada34 (auditoría interna de man… | 2026-11-24 | Media (requi… | se registra en el cierre del c… |
| R-8d4c1e67 | Un `.mexf` con escalares YAML no JSON lanza `TypeError` al compilar | JesusQuijada34 (auditoría interna de man… | 2026-11-24 | Alta (una fe… | se registra en el cierre del c… |
| R-4c9e2b71 | Un `.mexf` con `.nan`/`.inf` emite JSON no válido (`NaN`/`Infinity`) | JesusQuijada34 (auditoría interna de man… | 2026-11-24 | Media (requi… | se registra en el cierre del c… |
| R-4a7f2c93 | Una ruta no textual en `pm.data` tumba el arranque | JesusQuijada34 (auditoría interna de man… | 2026-11-24 | Alta (impide… | se registra en el cierre del c… |
| R-8d3e6b15 | Un `language` no textual en `pm.data` aborta el arranque | JesusQuijada34 (auditoría interna de man… | 2026-11-24 | Alta (impide… | se registra en el cierre del c… |
| R-2f5c9a71 | Un acento no hexadecimal aborta las notificaciones | JesusQuijada34 (auditoría interna de man… | 2026-11-24 | Media (requi… | se registra en el cierre del c… |
| R-7a2c9e14 | El asistente MoonFix cae con un `details.xml` ilegible | JesusQuijada34 (auditoría interna de man… | 2026-11-24 | Media (requi… | se registra en el cierre del c… |
| R-8f3d1b62 | «Abrir proyecto» del dashboard cae con un `details.xml` ilegible | JesusQuijada34 (auditoría interna de man… | 2026-11-24 | Media (requi… | se registra en el cierre del c… |
| R-7b4e2c19 | `--ide-scan`/IDE se niega a escanear un proyecto con rutas ilegibles | JesusQuijada34 (auditoría interna de man… | 2026-11-24 | Media (proye… | se registra en el cierre del c… |
| R-3c9d5e21 | El sandbox deja escapar `PermissionError` con un workspace inaccesible | JesusQuijada34 (auditoría interna de man… | 2026-11-24 | Alta (rompe… | se registra en el cierre del c… |
| R-8e1f6a24 | El removedor generado aborta con un acceso directo o árbol bloqueado | JesusQuijada34 (auditoría interna de man… | 2026-11-24 | Media (la de… | se registra en el cierre del c… |
| R-7b2e9c41 | Una respuesta no UTF-8 del traductor automático aborta `tr()` | JesusQuijada34 (auditoría interna de man… | 2026-11-25 | Alta (impide… | se registra en el cierre del c… |
| R-4e8a1d63 | El traductor automático repite el timeout en cada cadena | JesusQuijada34 (auditoría interna de man… | 2026-11-25 | Media (conge… | se registra en el cierre del c… |
| R-9c3f6a25 | Un guion con codificación declarada pierde el `main` en zipapp | JesusQuijada34 (auditoría interna de man… | 2026-11-25 | Media (el pa… | se registra en el cierre del c… |
| R-2d5b8f41 | `updater.py --install --silent` daba por instalado un paquete corrupto | JesusQuijada34 (auditoría interna de man… | 2026-11-25 | Alta (una in… | se registra en el cierre del c… |
| R-9f3c1a72 | Desinstalar un Python portable informaba de un borrado que no ocurrió | JesusQuijada34 (auditoría interna de man… | 2026-11-25 | Media (no co… | se registra en el cierre del c… |
| R-6b8e4d25 | El TUI moría al crear un proyecto con versión de un solo componente | JesusQuijada34 (auditoría interna de man… | 2026-11-25 | Alta (rompe… | se registra en el cierre del c… |
| R-4f7a2c91 | El asistente de creación sobrescribía un proyecto existente sin avisar | JesusQuijada34 (auditoría interna de man… | 2026-11-25 | Alta (pérdid… | se registra en el cierre del c… |
| R-8b2d4e17 | Los iconos SVG nunca se dibujaban y una carpeta de solo lectura abortaba el gestor | JesusQuijada34 (auditoría interna de man… | 2026-11-25 | Media (inter… | se registra en el cierre del c… |
| R-5a9c3e72 | La suite escribía en el `data/pm.data` real y desviaba `BASE_DIR` a `/tmp` | JesusQuijada34 (auditoría interna de man… | 2026-11-25 | Media (corro… | se registra en el cierre del c… |
| R-6f3a9d21 | Los acentos bloqueaban «Crear proyecto» y «Compilar» | JesusQuijada34 (auditoría interna; regre… | 2026-11-25 | Alta (bloque… | se registra en el cierre del c… |
| R-9b4c7e52 | El updater lanzaba `ValueError` con metadatos remotos no canónicos | JesusQuijada34 (auditoría interna) | 2026-11-25 | Media (trace… | se registra en el cierre del c… |
| R-2e8f4a17 | `_check_url_exists` dejaba escapar URL imposibles sin `requests` | JesusQuijada34 (auditoría interna) | 2026-11-25 | Baja (sólo a… | se registra en el cierre del c… |
| R-7e2d9c14 | El CLI no arranca si falta `requests` | JesusQuijada34 (auditoría interna) | 2026-11-25 | Alta. | se registra en el cierre del q… |
| R-3a8f6b25 | La consola del editor abortaba el proceso con comillas sin cerrar | JesusQuijada34 (auditoría interna) | 2026-11-25 | Media (pérdi… | se registra en el cierre del q… |
| R-9d5c1e73 | El updater headless no arranca sin PyQt6 | JesusQuijada34 (auditoría interna) | 2026-11-25 | Media. | se registra en el cierre del q… |
| R-2c7e5a91 | `version.res` declaraba `5,15,3,0` en todos los proyectos | JesusQuijada34 (auditoría interna del qu… | 2026-11-25 | Media. | se registra en el cierre del q… |
| R-8d4b1f63 | `create` descartaba el nombre visible del proyecto | JesusQuijada34 (auditoría interna del qu… | 2026-11-25 | Alta. | se registra en el cierre del q… |
| R-5a3e9d72 | Los `autorun` generados no lanzaban la aplicación | JesusQuijada34 (auditoría interna del qu… | 2026-11-25 | Alta. | se registra en el cierre del q… |
| R-7a5d2c94 | El programa no arranca sin PyQt6 | JesusQuijada34 (auditoría interna del qu… | 2026-11-25 | Alta. | se registra en el cierre del q… |
| R-2f6c8a13 | `print("font: none")` de depuración en cada arranque sin Qt | JesusQuijada34 (auditoría interna del qu… | 2026-11-25 | Baja. | se registra en el cierre del q… |
| R-9c7e4a21 | La clave `build_log.folder_locked` faltaba en español e inglés | JesusQuijada34 (auditoría interna del qu… | 2026-11-25 | Baja. | se registra en el cierre del q… |
| R-4b8f2d63 | El framework vendorizado no carga si falta Pillow | JesusQuijada34 (auditoría interna del qu… | 2026-11-25 | Media. | se registra en el cierre del q… |
| R-2e6d9b14 | La notificación de error revienta si falta `pyperclip` | JesusQuijada34 (auditoría interna del qu… | 2026-11-25 | Media. | se registra en el cierre del q… |
| R-8a3f1c72 | Al cambiar de idioma la mayor parte de la interfaz sigue en español | JesusQuijada34 (reporte en `bugs.txt`, c… | 2026-11-25 | Alta. | (este round) |
| R-6b2f8d43 | El build falla con «archivo en uso por otro proceso» | JesusQuijada34 (reporte en `bugs.txt`, c… | 2026-11-25 | Alta. | `main` (quincuagésimo cuarto c… |
| R-9e5c3d84 | Los radios no siguen los estados QSS normal/hover/pressed | JesusQuijada34 (reporte en `bugs.txt`, c… | 2026-11-25 | Baja. | `main` (quincuagésimo cuarto c… |
| R-9b3e7a41 | La tabla del entorno se rotulaba siempre en español | JesusQuijada34 (issue #12, «problema de… | 2026-11-25 | Media | `1655007` (quincuagésimo sexto… |
| R-1f6c9d38 | Descripción de página fuera del sidebar | JesusQuijada34 (issue #11, «Orden»; repo… | 2026-11-25 | Media | `1655007` (quincuagésimo sexto… |
| R-7d2a5b84 | Barra de actividad marquee bajo el action bar | JesusQuijada34 (reporte en `bugs.txt`, c… | 2026-11-25 | Media | `1655007` (quincuagésimo sexto… |
| R-4b8f1e27 | Sin PyYAML la ventana no abría | JesusQuijada34 (auditoría interna de man… | 2026-11-25 | Alta | `1655007` (quincuagésimo sexto… |
| R-4c1a9e72 | Claves sobrantes en `lang/` impedían retraducir el envío automático | auditoría interna del ciclo 58 (sin repo… | 2026-11-26 | Media | el del ciclo 58 en `main` (ver… |
| R-4e7a1d92 | Configuración con dos barras de acciones y retroceso sin nombre | JesusQuijada34 ([issue #14](https://gith… | 2026-11-26 | Media | el del ciclo 59 en `main` (ver… |
| R-d23039c0 | Telemetría centralizada de errores | JesusQuijada34 (issue #4) | 2026-07-05 | Media | `0ac5457` (ciclo 25, Q-001) |
| R-5d8e2a41 | Acentos en publisher e identificador de aplicación | JesusQuijada34 (auditoría interna) | 2026-11-21 | Media | `0ac5457` (ciclo 25, Q-002) |
| R-4c8e1f27 | El publisher perdía su capitalización al crear proyectos | JesusQuijada34 (auditoría interna) | 2026-11-21 | Media | `0ac5457` (ciclo 25, Q-003) |
| R-6c4d1f87 | Nueve ventanas vacías antes del splash (issues #15/#16) | JesusQuijada34 (issues #15 y #16) | 2026-11-26 | Alta | ciclo 62 (`main`) |
| R-7e3a9c25 | `updater.py --silent` con `.iflapp` abría una ventana y no instalaba | JesusQuijada34 (auditoría interna; Q-015) | 2026-11-25 | Media | `02a6786` (ciclo 63) |
