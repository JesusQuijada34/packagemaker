# Bugs en observación

Última revisión: 2026-12-11 (ciclo 226).

Aquí se sigue lo que ya está corregido y probado pero necesita un periodo de
observación antes de darse por cerrado. Los pendientes activos viven en
`bugs.md`; la fuente de verdad y el detalle están en GitHub Issues.

## Entradas

- **R-4e8b1d27** (auditoría interna, 2026-12-11, media). Un aviso de progreso
  encolado que la tarea terminaba justo después de liberarse un hueco aparecía
  terminado y sin botón de cierre: `_on_notification_closed()` sacaba la
  entrada de la cola al programar el temporizador de 100 ms y `dismiss_tag()`
  ya no podía retirarla. Ahora `_drain_queue()` toma la entrada al vencer el
  temporizador. Corregido y probado en `main` (`a235f7b`); en observación hasta
  el 2026-12-14 para confirmar en un equipo real que no queda una tarjeta
  huérfana.

- **R-2f9d4b17** (auditoría interna, 2026-12-11, alta). Los reportes automáticos
  de excepción no llegaban al repositorio: `_labels_for()` enviaba el nombre de
  la excepción como etiqueta (`ZeroDivisionError`) y GitHub rechaza el issue
  entero con 422 si una etiqueta no existe, así que el reporte volvía a la cola
  y se reintentaba en cada arranque. Ahora sólo viajan etiquetas existentes (el
  tipo desconocido cae a `bug`) y un 422 se reintenta una vez sin etiquetas.
  Corregido y probado en `main`; en observación hasta el 2026-12-14 para
  confirmar en un equipo real que un fallo capturado abre su issue con
  `app-report`, `bug` y `auto-report`, sin etiqueta de excepción.

- **R-4c9e1d72** (auditoría interna, 2026-12-10, media). La vista previa del
  shell cargaba el paquete entero para mirar la firma y dejaba un PNG extra en
  la caché de miniaturas: `detect_kind()` usaba `Path.read_bytes()[:16]` (400 MB
  de RSS y 0,32 s con un `.iflapp` de 400 MB) y `_thumbnail_main()` copiaba el
  archivo derivado al destino sin borrarlo. Ahora sólo se leen 16 bytes y la
  miniatura se escribe directamente en la ruta que pide el escritorio.
  Corregido y probado en `main`; en observación hasta el 2026-12-13 para
  confirmar en un escritorio real que el *hover* de un paquete grande no dispara
  la memoria y que la caché de miniaturas no acumula copias.

- **R-7c2a4e93** (auditoría interna, 2026-12-10, media). Pulsar el botón de
  acción de un aviso («Ver logs», «Copiar error», «Abrir») ejecutaba la acción
  pero dejaba la tarjeta en pantalla hasta apartar el ratón, porque
  `_handle_action()` cerraba con el camino del cierre automático, que espera a
  que el puntero salga y reintenta cada 500 ms. Ahora la acción fuerza el
  cierre, igual que la «x». Corregido y probado en `main`; en observación hasta
  el 2026-12-13 para confirmar en un equipo real que un aviso de error se cierra
  al pulsar su acción sin mover el ratón.

- **R-4b8d2f61** (auditoría interna, 2026-12-10, media). Reparar un proyecto
  con MoonFix sustituía su `<description>` por un texto fijo en español y
  reescribía `<year>` con el año en curso: `repair_project_from_templates()`
  regenera `details.xml` y el CLI, la TUI y el asistente le pasaban ese literal.
  Ahora la reparación conserva la descripción y el año del proyecto y sólo los
  cambia si el llamador lo pide. Corregido y probado en `main`; en observación
  hasta el 2026-12-13 para confirmar en un equipo real que reparar un proyecto
  antiguo mantiene su descripción y que el asistente no la pisa.

- **R-7b2e4c95** (issue #133, `JesusQuijada34`, 2026-12-10, media). El IDE y el
  CLI compilaban los auxiliares del proyecto como aplicaciones: un proyecto de
  plantilla dejaba `dist/iflapp_format.pyz` junto al artefacto real, porque
  `iflapp_ide.find_scripts()` sólo descartaba `updater.py` y `removeme.py`.
  Ahora las dos rutas comparten `lib/package_scripts.INFRA_SCRIPTS` y los
  auxiliares sólo viajan como fuente. Corregido y probado en `main`; en
  observación hasta el 2026-12-13 para confirmar en Windows que compilar desde
  el IDE deja un único artefacto y que el paquete sigue llevando
  `iflapp_format.py` dentro.

- **R-8a4f2c61** (auditoría interna, 2026-12-10, media). En un clon con el
  árbol sucio la vía git no puede aplicarse, así que el aviso de parche sólo
  deja «Actualizar desde el portal»; tras aplicarlo, la consulta siguiente
  volvía a anunciar el mismo parche porque `_check_commit()` comparaba sólo
  `HEAD` y la vía web no mueve `HEAD`. Ahora también mira el marcador
  `applied_commit`, compara SHAs abreviados y cierra el aviso. Corregido y
  probado en `main`; en observación hasta el 2026-12-13 para confirmar en un
  equipo real que el aviso no reaparece después de actualizar desde el portal.

- **R-6c1f9a52** (auditoría interna, 2026-12-09, media). Expandir un aviso con
  un mensaje muy largo (un traceback de 50 líneas) estiraba la tarjeta sin
  límite: en 1366x768 la ventana quedaba en `y = -2182` y sus botones
  desaparecían por encima del borde superior. Ahora el mensaje se recorta a la
  altura del área útil (a líneas completas) y la tarjeta entera cabe en pantalla;
  la bandeja detiene también el grupo de la animación de entrada para que la
  tarjeta no vuelva a la altura corta si se expande recién aparecida. Corregido y
  probado en `main`; en observación hasta el 2026-12-12 para confirmar en un
  equipo real que un aviso con un traceback largo se puede leer y cerrar.

- **R-3b7c1d94** (auditoría interna, 2026-12-09, media). Con la preferencia
  «PushBox» y la bandeja de notificaciones llena, el aviso de progreso de una
  tarea larga quedaba en la cola; al terminar la tarea no se retiraba y, en
  cuanto se liberaba un hueco, aparecía ya terminado con marquesina, sin botón
  de cierre y sin duración, así que se quedaba para siempre. Ahora
  `PushBoxProgress.finish()` descarta el aviso encolado mediante
  `NotificationManager.dismiss_tag()`. Corregido y probado en `main`; en
  observación hasta el 2026-12-12 para confirmar con la preferencia PushBox en
  un equipo real que la bandeja no deja avisos de progreso colgados.

- **R-9a3c5e71** (auditoría interna, 2026-12-09, media). La selección de
  archivos se separaba de git en cinco casos: `logs/` + `!logs/keep.txt` (la
  consulta decía que el archivo estaba incluido y el paquete lo excluía),
  espacios iniciales y finales del `.gitignore` (`line.strip()` borraba los
  significativos), segmentos `***` (no cruzaban carpetas), clases `[^…]` y
  componentes `.`/vacíos (`./foo`, `x//y`). Ahora la consulta directa y el
  paquete coinciden con `git check-ignore`. Corregido y probado en `main`; en
  observación hasta el 2026-12-12 para confirmar en un proyecto real que se
  conserva y excluye lo mismo que git.

- **R-4e8b1d63** (auditoría interna, 2026-12-09, media). Un patrón sin barra del
  `.gitignore` que casa con una carpeta (`build`, `docs`, `tmpcache*`) excluía la
  carpeta y su contenido al empaquetar, pero la consulta directa de exclusiones
  decía que un archivo de dentro no estaba excluido
  (`_should_exclude("x.txt", patrones, relative="build/x.txt")` devolvía
  `False`). Ahora el patrón casa también con las carpetas antecesoras, como git,
  y el archivo homónimo de un patrón de carpeta (`logs/` frente a `sub/logs`)
  se sigue conservando. Corregido y probado en `main`; en observación hasta el
  2026-12-12 para confirmar en un proyecto real que la consulta directa y el
  paquete coinciden.

- **R-2f7d4a16** (auditoría interna, 2026-12-09, media). Con un patrón de carpeta
  del `.gitignore` (`logs/`, `docs/_build/`), la consulta directa de exclusiones
  decía que un archivo de dentro no estaba excluido (`is_dir=False`) aunque git
  lo ignora y el empaquetado sí lo excluye. Ahora el patrón casa también con las
  carpetas antecesoras y la consulta coincide con git; el archivo homónimo
  (`sub/logs` frente a `logs/`) se sigue conservando. Corregido y probado en
  `main`; en observación hasta el 2026-12-12 para confirmar en un proyecto real
  que la consulta directa y el paquete coinciden.

- **R-5a1c7e93** (auditoría interna, 2026-12-09, media). Los patrones del
  `.gitignore` con un carácter escapado no excluían el archivo que el usuario
  había marcado: `a\ b.txt` seguía empaquetando `a b.txt` y `foo\[1\].txt`
  seguía empaquetando `foo[1].txt`, mientras git sí los ignora. Ahora
  `_unescape_gitignore_pattern()` resuelve `\x` y los comodines escapados se
  tratan como texto. Corregido y probado en `main`; en observación hasta el
  2026-12-12 para confirmar en un proyecto real que un patrón escapado conserva
  o excluye lo mismo que git.

- **R-8d5b2e47** (issue #133, `JesusQuijada34`, 2026-12-09, media). Un patrón
  de carpeta del `.gitignore` como `logs/` excluía también un **archivo** con
  ese nombre (`sub/logs`), que git conserva, porque el `/` final se descartaba
  antes de comparar. Ahora el `/` final se conserva y el patrón sólo se aplica
  a directorios. Corregido y probado en `main`; en observación hasta el
  2026-12-12 para confirmar en un proyecto real de Windows que no se pierde
  ningún archivo homónimo de una carpeta ignorada.

- **R-6f4a9c12** (issue #133, `JesusQuijada34`, 2026-12-09, media). El
  empaquetador comparaba los comodines del `.gitignore` con la ruta completa,
  así que `assets/img/*.png` excluía también `assets/img/icons/b.png` (git lo
  conserva) y `foo/**/b.txt` no excluía `foo/b.txt` (git lo ignora). Ahora la
  comparación es por segmentos como en git: `*` no cruza `/` y `**` casa cero o
  más carpetas. Corregido y probado en `main`; en observación hasta el
  2026-12-12 para confirmar en un proyecto real de Windows que se conserva lo
  que git conserva.

- **R-3c9d7f20** (issue #133, `JesusQuijada34`, 2026-12-09, media). El
  empaquetador sólo leía el `.gitignore` de la raíz: un `sub/.gitignore` con
  `secret.txt` no impedía que `sub/secret.txt` viajara dentro del `.iflapp`.
  Ahora los `.gitignore` anidados se aplican con ámbito por carpeta y la última
  coincidencia manda, como en git. Corregido y probado en `main`; en observación
  hasta el 2026-12-12 para confirmar en un proyecto grande de Windows que no se
  pierde ningún archivo que el usuario quiera conservar.

- **R-8c2f5a17** (issue #132, `JesusQuijada34`, 2026-12-09, media). Sin
  internet, el build cortaba la descarga pero no cambiaba la preferencia de
  red: cada compilación volvía a esperar el fallo de `pip`. Ahora un fallo que
  demuestra que no hay conexión guarda `network_mode = metered` y el build
  siguiente usa las dependencias locales sin reintentar la descarga. Corregido
  y probado en `main` (commit `4284237`); en observación hasta el 2026-12-12
  para confirmar en Windows el aviso y que el segundo build ya no espera.

**P-0141** (issue #138) es una mejora de traducción de la ficha del proyecto:
se publica en `main` con su prueba de regresión y no requiere observación.

**R-8a3f6c21** (auditoría interna, ciclo 221) corrige el recorte del título en
la tarjeta de notificaciones: un título más largo que `TEXT_WIDTH` se cortaba a
media palabra sin puntos suspensivos. Ahora se abrevia con «…» y el tooltip
conserva el texto completo. Se publica en `main` con su prueba de regresión y
no requiere observación: el resultado es determinista.

**R-7d4a9e12** (auditoría interna, ciclo 220) corrige el color del log en vivo
de la TUI: las subcadenas de un carácter (`X`) y las palabras sin distinguir
mayúsculas (`OK`) pintaban `XML` en rojo y `BROKEN` en verde, y dejaban
`build failed` sin resaltar. Ahora se clasifica por etiqueta `[TIPO]` y palabra
completa con prioridad error > aviso > información. Se publica en `main` con su
prueba de regresión y no requiere observación: el resultado es determinista.

**R-7f2c4a91** (issue #129) es una corrección de prioridad media sin reporte
externo: se publica en `main` con su prueba de regresión y no requiere
observación. El punto abierto de **R-9e4b1d72** (issue #88, confirmar si la
congelación de AIDE persiste con el envío fuera del hilo de la GUI) sigue como
bug parcial en `bugs.md` hasta que llegue la evidencia del equipo del reporte.

## Observación cumplida

Cerradas el 2026-12-11 (ciclo 217) tras cumplir su periodo sin reaparición en la
suite ni reportes nuevos. El detalle se conserva en `CHANGELOG.md` y en el
issue correspondiente.

- **Q-041 vía web** (issue #104). Actualización de copias sin `.git` por portal
  web: descarga del archivo del commit, verificación de SHA, `safe_zip`,
  respaldo reversible y digest en el reporte. Sin reaparición; la suite cubre la
  ruta y no hay reportes de bloqueo de archivos o permisos.
- **R-7a4c9e21** (issue #136). La bandeja usa `availableGeometry()` y respeta el
  origen del área útil. Sin reaparición.
- **R-3f8a6c21** (issue #136). El aviso que no cabe en la pantalla espera en la
  cola. Sin reaparición.
- **R-6b2d4f81** (issue #133). Las negaciones `!patrón` y el ancla `/` del
  `.gitignore` siguen la última coincidencia como git. Sin reaparición.
- **R-5c8e2a91** (issue #133). El backend PyInstaller ya no escribe
  `app/app-icon.png` en la fuente; verificado además en el build de este ciclo,
  que deja el árbol del proyecto intacto. Sin reaparición.

Cerradas el 2026-12-10 (ciclo 213) tras cumplir su periodo sin reaparición en la
suite ni reportes nuevos. El detalle se conserva en `CHANGELOG.md` y en el
issue correspondiente.

- **R-4d9e2a71** (issue #133). Partes reproducibles del empaquetado (limpieza
  segura, `.gitignore` anidado, negaciones, comodines, icono y auxiliares).
  Sin reaparición; el `WIN32: ACCESO DENEGADO` sigue en `bugs.md` hasta tener
  evidencia del equipo del reporte.
- **R-8f3c2a64** (issue #133). El build ya no escribe `app/app-icon.png` en el
  proyecto. Sin reaparición.

Cerradas el 2026-12-09 (ciclo 201) tras cumplir su periodo sin reaparición en la
suite ni reportes nuevos. El detalle se conserva en `CHANGELOG.md` y en el
issue correspondiente.

- **R-4c8d2f61** (issue #136, commit `e0afd3e`). Notificación ilegible:
  distintivo desplazado y título sin reservar la línea del icono. Sin
  reaparición.
- **R-7a1e5c93** (issue #135, ciclo 178). La ficha del proyecto permitía
  compilar, instalar o borrar durante el build. Sin reaparición.
- **R-2f9b6d47** (issue #132, ciclo 178). Cabecera de Construir comprimida,
  marquee global y fallo de red tratado como aviso. Sin reaparición.
