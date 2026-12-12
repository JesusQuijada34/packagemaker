# Bugs en observación

Última revisión: 2026-12-12 (ciclo 239).

Aquí se sigue lo que ya está corregido y probado pero necesita un periodo de
observación antes de darse por cerrado. Los pendientes activos viven en
`bugs.md`; la fuente de verdad y el detalle están en GitHub Issues.

## Entradas

- **R-9f2b7c41** (auditoría interna, 2026-12-12, alta). Aplicar un parche
  mientras se empaquetaba lanzaba el supervisor de reinicio y cerraba la
  aplicación en 400 ms, tirando el build en curso. `_restart_after_update()` no
  miraba el estado del `BuildThread` y `_on_self_update_finished()` ignoraba su
  resultado. Ahora el reinicio se aplaza mientras compila y el aviso pide
  reiniciar al terminar; si el reinicio automático está desactivado o el
  supervisor no arranca, el texto ya pide reiniciar a mano. Corregido y probado
  en `main`; en observación hasta el 2026-12-15 para confirmar en Windows que
  una actualización durante un build no cierra la ventana.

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

Cerradas el 2026-12-12 (ciclo 228) tras cumplir su periodo sin reaparición en la
suite ni reportes nuevos. El detalle se conserva en `CHANGELOG.md` y en el
issue correspondiente.

- **R-6c1f9a52** (issue #136). La tarjeta ampliada se recorta al área útil y sus
  botones siguen visibles. Sin reaparición.
- **R-3b7c1d94** (auditoría interna). `PushBoxProgress.finish()` retira el aviso
  de progreso encolado. Sin reaparición.
- **R-9a3c5e71** (auditoría interna). La consulta directa y el paquete coinciden
  con `git check-ignore` en los cinco casos. Sin reaparición.
- **R-4e8b1d63** (auditoría interna). Un patrón sin barra que casa con una
  carpeta se refleja en la consulta directa. Sin reaparición.
- **R-2f7d4a16** (auditoría interna). Los patrones de carpeta casan con sus
  antecesores en la consulta directa. Sin reaparición.
- **R-5a1c7e93** (auditoría interna). Los patrones escapados del `.gitignore`
  conservan o excluyen como git. Sin reaparición.
- **R-8d5b2e47** (issue #133). `logs/` ya no excluye el archivo homónimo
  `sub/logs`. Sin reaparición.
- **R-6f4a9c12** (issue #133). `*` y `**` siguen la semántica por segmentos de
  git. Sin reaparición.
- **R-3c9d7f20** (issue #133). Los `.gitignore` anidados se aplican con ámbito
  por carpeta. Sin reaparición.
- **R-8c2f5a17** (issue #132). Un fallo de red deja la preferencia en «uso
  medido» y el build siguiente no espera. Sin reaparición.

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
