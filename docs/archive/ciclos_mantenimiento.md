## Ciclo 218 — Los reportes de fallo llegan al repositorio (R-2f9d4b17)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados
#86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan perfilado
en el equipo del reporte. Q-046 y Q-047 siguen pendientes de la decisión del
propietario porque no cumplen las restricciones duras de la sección 21. La suite
de partida estaba en verde (2305 pasan, 1 omitida, 73 subtests).

**Reproducción.** Un `Report(kind="ZeroDivisionError", fingerprint=...)`
producía las etiquetas `app-report`, `ZeroDivisionError` y `auto-report`. La API
de GitHub valida `labels` al crear el issue y responde 422 si alguna no existe,
descartando el issue completo; el reporte quedaba `ok=False`, volvía a la cola y
se reintentaba en cada arranque con el mismo resultado. Reproducido con un doble
de `_request` que imita ese contrato: el POST con etiquetas fallaba y el
reporte no llegaba.

**Causa.** `_labels_for()` copiaba `report.kind` tal cual y aceptaba cualquier
etiqueta explícita sin comprobar que existiera. `crash_capture` usa el nombre
de la excepción como `kind`, que no es una etiqueta del repositorio, y el
docstring prometía una reserva («el issue se abre igual sin ella») que no estaba
implementada.

**Cambio.** `_labels_for()` limita las etiquetas al conjunto `REPO_LABELS` y
manda un `kind` desconocido a `bug`; las etiquetas explícitas inexistentes se
descartan. `create_issue()` reintenta una vez sin etiquetas si el POST responde
422, y no reintenta otros códigos. `_request()` lanza `GitHubAPIError` (sigue
siendo `RuntimeError`) para conservar el código de estado.

**Pruebas.** `tests/test_report_labels.py` (8 casos), incluido un
`report_exception()` real que se publica en el primer POST con `app-report` +
`bug` + `auto-report`. El caso del tipo de excepción y el del POST único fallan
con el código anterior.

**Cierre.** Publicado en `main` con el commit `1704fd0`. Suite completa:
2313 pasan, 1 omitida, 73 subtests; `pyflakes` y
`py_compile` limpios. R-2f9d4b17 queda en observación hasta el 2026-12-14. No se
prepara release: siguen abiertos #86, #87, #88, #131, #134 y el acceso denegado
de #133, y Q-046/Q-047 esperan la decisión del propietario.

## Ciclo 217 — El cargador de addons respeta requires (R-6f2a9c41)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados
#86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan perfilado
en el equipo del reporte. Q-046 y Q-047 siguen pendientes de la decisión del
propietario porque no cumplen las restricciones duras de la sección 21. La suite
de partida estaba en verde (2300 pasan, 1 omitida, 73 subtests).

**Reproducción.** Un manifiesto `con_dep.yaml` con
`requires: [pm_dependencia_inexistente]` seguía en la lista de `load_addons()`
(no en `Addon.skipped`) e `install_addon()` lo copiaba a la carpeta del usuario
y devolvía la ruta como instalado. `missing_requirements()` no tenía llamadores.

**Causa.** `_read_directory()` sólo validaba el manifiesto y nunca evaluaba
`addon.requires`; `install_addon()` tampoco lo comprobaba antes de copiar.

**Cambio.** `_read_directory()` consulta `missing_requirements()`: en modo
normal omite el addon y anota el motivo en `Addon.skipped`; en modo estricto
lanza `AddonError`. `install_addon()` rechaza el manifiesto antes de escribir y
nombra el módulo que falta. Ningún addon incluido declara `requires`, así que el
sidebar de fábrica no cambia.

**Pruebas.** Tres casos en `tests/test_addons_engine.py` y dos en
`tests/test_addons_install.py`; los de dependencia ausente fallan con el código
anterior.

**Cierre.** Suite completa: 2305 pasan, 1 omitida, 73 subtests; `pyflakes` y
`py_compile` limpios. Se cierra la observación de Q-041, R-7a4c9e21,
R-3f8a6c21, R-6b2d4f81 y R-5c8e2a91. No se prepara release: siguen abiertos
#86, #87, #88, #131, #134 y el acceso denegado de #133.

## Ciclo 216 — La vista previa del shell no carga el paquete ni deja copias (R-4c9e1d72)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados
#86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan perfilado
en el equipo del reporte. Q-046 y Q-047 siguen pendientes de la decisión del
propietario porque no cumplen las restricciones duras de la sección 21. La suite
de partida estaba en verde (2296 pasan, 1 omitida, 73 subtests).

**Reproducción.** Un `.iflapp` disperso de 400 MB elevaba el RSS del proceso
400 MB y tardaba 0,32 s en `detect_kind()`, que sólo necesita 16 bytes. Con
`python -m lib.native_shell --thumbnail demo.iflapp thumb.png 256`, la carpeta
de salida acababa con `demo-256.png` y `thumb.png`.

**Causa.** `native_shell.detect_kind()` usaba `Path.read_bytes()[:16]`, que lee
el contenedor completo antes de recortar. `_thumbnail_main()` pedía a
`export_icon_preview()` el nombre derivado `<paquete>-<tamaño>.png` y después
copiaba los bytes al archivo que impone el protocolo de thumbnailers, dejando el
intermedio en la caché.

**Cambio.** `_read_head()` lee 16 bytes con `path.open("rb")`, como
`iflapp_format.sniff_format()`. `export_icon_preview()` acepta `destination` y
escribe directamente ahí; `_thumbnail_main()` se lo pasa y ya no copia. Sin
`destination` se conserva el nombre derivado que usa el CLI
(`--shell-info --preview`).

**Pruebas.** `tests/test_native_shell.py` (4 casos nuevos;
`test_detect_kind_reads_only_the_header`,
`test_thumbnail_main_leaves_only_the_requested_file` y
`test_export_preview_honours_explicit_destination` fallan con el código
anterior). Suite completa: 2300 pasan, 1 omitida, 73 subtests; `pyflakes` y
`py_compile` limpios. Verificación real: 0,000 s y 0 MB de RSS con el paquete de
400 MB, y la miniatura deja un único archivo.

**Cierre.** Publicado en `main` con el commit `080bbee`. No requiere release:
Q-046/Q-047 siguen pendientes y no han pasado 7 días sin reportes. La
observación de R-4c9e1d72 termina el 2026-12-13.

## Ciclo 212 — Compilar ya no deja la librería de splash en el proyecto (R-5e9c2a84, issue #133)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados
#86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan
perfilado en el equipo del reporte. Q-046 y Q-047 siguen pendientes de la
decisión del propietario porque no cumplen las restricciones duras de la
sección 21. La suite de partida estaba en verde (2283 pasan, 1 omitida, 73
subtests).

**Reproducción.** Proyecto temporal con un solo `main.py` que importa PyQt6,
compilado con `compile_project(backend="zipapp")`. Antes del arreglo, tras el
build el árbol contenía `dist/`, `lib/__init__.py` y
`lib/splash_bootloader.py`; sólo debía aparecer `dist/`. Además, si el
proyecto ya tenía su propio `lib/splash_bootloader.py`, el build lo
sobrescribía con el módulo de PackageMaker.

**Causa.** `bootloader_injection.prepare_for_build()` copia la librería de
splash a `<proyecto>/lib/` para que el backend la resuelva al compilar, pero
`cleanup_injected_copy()` sólo borraba `<guion>_pmboot.py`.
`copy_splash_library()` escribía siempre el destino, sin mirar si ya existía un
módulo del usuario.

**Cambio.** `cleanup_injected_copy()` acepta la raíz del proyecto y llama a
`cleanup_splash_library()`, que retira la copia del módulo y el `__init__.py`
generado, y la carpeta `lib/` si queda vacía. La copia propia se reconoce por
la frase del docstring del módulo, así que una copia vieja se actualiza y se
retira, mientras un módulo homónimo del usuario se conserva. `BuildThread` y
`iflapp_ide.compile_project` pasan la raíz del proyecto a la limpieza. El
artefacto compilado (`.pyz` o binario) sigue llevando `lib/splash_bootloader.py`
dentro, verificado leyendo el ZIP del `.pyz`.

**Pruebas.** `tests/test_splash_bootloader_injection.py` (19 casos; 5 nuevos):
limpieza total de lo generado, módulo propio conservado, copia vieja actualizada
y retirada, otros archivos de `lib/` intactos y el flujo real de
`compile_project(backend="zipapp")` sin residuos. Suite completa: 2288 pasan, 1 omitida, 73 subtests;
`pyflakes` y `py_compile` limpios.

**Cierre.** Sin observación ni release: es un bug del empaquetado sin cambio de
motor, y Q-046/Q-047 siguen pendientes. El issue #133 continúa abierto por el
`WIN32: ACCESO DENEGADO` de Windows, pendiente de evidencia del equipo del
reporte.

## Ciclo 211 — Los botones por defecto del diálogo de alerta siguen el idioma (R-2d7c4b91)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados
#86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan
perfilado en el equipo del reporte. Q-046 y Q-047 siguen pendientes de la
decisión del propietario porque no cumplen las restricciones duras de la
sección 21. La suite de partida estaba en verde (2281 pasan, 1 omitida, 73
subtests).

**Reproducción.** Con la interfaz en inglés o francés, `AlertDialog` en modo
`question` seguía mostrando `["Cancelar", "OK"]`: el texto no cambiaba con el
idioma.

**Causa.** `_default_buttons()` devolvía literales españoles y `launch()`
decidía la aceptación por texto con `_is_accept_text()`, que sólo conoce
palabras en español e inglés. Traducir los botones sin cambiar esa decisión
habría roto `pm_confirm()` en el resto de idiomas.

**Cambio.** Botones por defecto desde `tr("common.cancel")`/`tr("common.ok")`;
aceptación por índice (`clicked_index()` frente a
`default_button_index()`). `_is_accept_text()` se conserva para botones
personalizados.

**Pruebas.** `tests/test_alert_dialog.py` (16 casos; 2 nuevos) y
`tests/test_reported_bugs.py`. Suite completa: 2283 pasan, 1 omitida, 73
subtests; `pyflakes` y `py_compile` limpios.

**Cierre.** Sin observación ni release: es una mejora de i18n sin cambio de
motor y siguen abiertos reportes de los últimos 7 días.


## Ciclo 210 — Un parche aplicado desde el portal deja de anunciarse otra vez (R-8a4f2c61)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados
#86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan
perfilado en el equipo del reporte. Q-046 y Q-047 siguen pendientes de la
decisión del propietario porque no cumplen las restricciones duras de la
sección 21.

**Reproducción.** En un clon con `.git` cuyo `HEAD` es `1…1`, se marca el
parche `2…2` como aplicado (lo que hace `apply_from_web()`), el remoto sigue en
`2…2` y `check_for_patch()` devuelve `available`: el aviso reaparece aunque el
parche ya está instalado.

**Causa.** `patch_watch._check_commit()` comparaba sólo `local_commit()` (que
prefiere `HEAD`) con el último commit de `main`. La vía web copia los archivos
pero no mueve `HEAD`, así que el marcador `applied_commit` que sí escribía
`self_update.apply_from_web()` nunca se consultaba en un clon. El aviso se
repetía en cada tick del modo vivo y tras cada reinicio.

**Cambio.** `_check_commit()` lee también `applied_commit`; si `HEAD` no
coincide pero el parche aplicado sí, el estado es `up_to_date`, el aviso se
cierra y `status.local` muestra el commit realmente instalado. `same_commit()`
compara SHAs completos o abreviados (mínimo siete caracteres) y un commit más
reciente sigue anunciándose.

**Pruebas.** `tests/test_patch_watch.py::PortalAppliedTests` (4 casos). Los dos
que reproducen el fallo fallan con el código previo. `tests/test_patch_watch.py`
y `tests/test_self_update.py`: 36 pasan.

**Cierre.** En observación hasta el 2026-12-13. Sin release: siguen abiertos
reportes de los últimos 7 días y Q-046/Q-047 esperan la decisión del
propietario.

## Ciclo 209 — El diálogo de intérpretes y sus avisos siguen el idioma (R-4c7e2a91)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados
#86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan
perfilado en el equipo del reporte. Q-046 y Q-047 siguen pendientes de la
decisión del propietario porque no cumplen las restricciones duras de la
sección 21. La suite de partida estaba en verde (2275 pasan, 1 omitida, 73
subtests).

**Reproducción.** Con la interfaz en inglés, el diálogo de intérpretes mostraba
«Predeterminado» e «Intérprete activo:» en `QMessageBox`, y su lista de
intérpretes seguía diciendo «Python del sistema», «Python3 del sistema» y
«Python del editor (3.13)».

**Causa.** `lib/interpreter_config_dialog.py` sólo pasaba por `tr()` los
rótulos de los widgets. Los avisos, los nombres de intérprete, el sufijo
«(instalado)» y el estado de la descarga eran literales en español; la guarda
de literales de `tests/test_editor_dialogs_i18n.py` sólo revisaba
`pmCodeEditor.py`.

**Cambio.** Diecisiete claves `interpreter.*` en `lang/es.json` y
`lang/en.json`, traducidas en `tools/translations_curated.py`
(`_INTERPRETER_DIALOG_LABELS`) y catálogos regenerados con
`python -m tools.generate_lang_files`. El diálogo usa `tr()` y conserva los
marcadores `{name}`, `{path}`, `{version}`, `{ver}`, `{major}` y `{minor}`.

**Pruebas.** `tests/test_editor_dialogs_i18n.py`: el diálogo en inglés devuelve
avisos, nombres y estado en inglés, y la guarda de literales cubre el archivo.
`tests/test_i18n_curated.py` audita las claves y los marcadores en los catorce
catálogos. Suite completa: 2277 pasan, 1 omitida, 73 subtests; `pyflakes` y
`py_compile` limpios.

## Ciclo 205 — Las capturas del README construyen sus páginas y el sidebar sigue el cambio de página (R-1e6b4c92)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados
#86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan
perfilado en el equipo del reporte. Q-046 y Q-047 siguen pendientes de la
decisión del propietario porque no cumplen las restricciones duras de la
sección 21.

**Reproducción.** Con la suite en verde (2261 pasan, 1 omitida) se regeneraron
las capturas y las imágenes `gui-2.png` a `gui-5.png` salieron con el contenido
en blanco: el widget del stack era `PagePlaceholder_build`,
`PagePlaceholder_config`, `PagePlaceholder_moonfix` y `PagePlaceholder_report`.

**Causa.** `scripts/capture_screenshots.py` cambiaba de página con
`stack.setCurrentIndex()` y no construía la página, algo que funcionaba antes
del arranque diferido (R-6d1e4a83). Su lista `PAGES` además suponía que el
índice 4 era About, pero hoy es Reportes. `switch_page()` tampoco marcaba el
ítem del sidebar, así que un cambio por código (CLI/IPC, gestos, capturas)
dejaba resaltado el ítem anterior.

**Cambio.** El script resuelve las páginas por id (`_addon_index`), las
construye (`_build_page`), las muestra con `switch_page()` y retira el fundido
con `_clear_page_fade()`; acepta `output_dir` para las pruebas. `switch_page()`
marca el ítem con `_select_sidebar_item()`. Se regeneran las cinco capturas de
`assets/screenshots/`.

**Pruebas.** `tests/test_capture_screenshots.py`: cambio de página por código
marca el botón correcto y desmarca el anterior; `capture()` construye las cinco
páginas documentadas y escribe las cinco imágenes. Ambas fallan con el código
anterior.

**Cierre.** Suite completa: 2263 pasan, 1 omitida, 73 subtests; `pyflakes` y
`py_compile` limpios. No requiere observación ni release: Q-046/Q-047 siguen
pendientes y no han pasado 7 días sin reportes.

## Ciclo 204 — La selección de archivos coincide con git en negaciones, espacios y comodines (R-9a3c5e71)

**Origen.** Sin reportes nuevos ni comentarios humanos desde el ciclo 203. #86,
#87, #88 y el `WIN32: ACCESO DENEGADO` de #133 siguen bloqueados a la espera de
evidencia del equipo del reporte; #131/#134 esperan el perfilado en ese equipo.
Q-046/Q-047 siguen pendientes de la decisión del propietario. Se amplió la
auditoría diferencial de la selección de archivos contra `git check-ignore` con
negaciones, espacios y comodines, y aparecieron cinco desviaciones
reproducibles.

**Reproducción.** Proyecto temporal con `logs/keep.txt` y un `.gitignore` que
contiene `logs/` y `!logs/keep.txt`: `git check-ignore` y
`_copy_package_files()` dejan fuera el archivo, pero
`_should_exclude("keep.txt", patrones, relative="logs/keep.txt",
is_dir=False)` devolvía `False`. Con un patrón ` foo`, el empaquetador excluía
`foo` y su contenido aunque git no ignora nada. Con `foo/***/bar.txt` no se
excluía `foo/bar.txt`; con `f[^x]o` no se excluía `foo`; y `./foo` o `x//y`
excluían `foo` y `x/y` cuando git no casa con nada.

**Causa.** `_read_gitignore_lines()` hacía `line.strip()` y borraba los
espacios iniciales y finales significativos; `_glob_matches_segments()` sólo
reconocía el segmento exacto `**`; no se traducía `[^` a `[!` para `fnmatch`;
`pattern.strip("/")` y el filtro de segmentos normalizaban componentes `.` o
vacíos; y `_excluded_in_scopes()` aplicaba las negaciones al archivo sin mirar
si una carpeta antecesora seguía ignorada.

**Cambio.** `_trim_trailing_spaces()` replica el recorte de git; un segmento de
dos o más asteriscos cuenta como `**`; `[^` se traduce a `[!`; se quita un solo
`/` inicial y otro final y los componentes `.` o vacíos hacen que el patrón no
case; y las negaciones comprueban las carpetas antecesoras, así que
`!logs/keep.txt` no rescata nada dentro de `logs/` pero `!logs/` sí vuelve a
incluir la carpeta y su contenido.

**Pruebas.** `tests/test_package_gitignore_paths.py` pasa de 20 a 28 casos:
negación dentro de una carpeta ignorada (consulta y paquete), carpeta
re-incluida, espacio inicial, espacios finales y tabuladores, `***`, clase
`[^…]`, prefijo `./` y doble barra, y una matriz diferencial contra
`git check-ignore --no-index`. Los ocho nuevos fallan con el código anterior.

**Cierre.** Suite completa: 2261 pasan, 1 omitida, 73 subtests; `pyflakes` y
`py_compile` limpios. La matriz ampliada de la auditoría queda en 0
diferencias. En observación hasta el 2026-12-12. No cambia el motor, el formato
`.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el
método de compilación.

## Ciclo 203 — La consulta directa de exclusiones cubre el contenido de una carpeta ignorada (R-4e8b1d63)

**Origen.** Sin reportes nuevos ni comentarios humanos desde el ciclo 202. #86,
#87, #88 y el `WIN32: ACCESO DENEGADO` de #133 siguen bloqueados a la espera de
evidencia del equipo del reporte; #131/#134 esperan el perfilado en ese equipo.
Q-046/Q-047 siguen pendientes de la decisión del propietario. Se repitió la
auditoría diferencial de la selección de archivos contra `git check-ignore`,
esta vez con patrones sin barra, y apareció una desviación reproducible.

**Reproducción.** Proyecto temporal con `tmpcache/out.txt` y un `.gitignore` que
contiene `tmpcache*`: `git check-ignore tmpcache/out.txt` lo ignora y
`_copy_package_files()` no lo copia, pero
`_should_exclude("out.txt", patrones, relative="tmpcache/out.txt",
is_dir=False)` devolvía `False`. Lo mismo con `build/x.txt` y `docs/guia.txt`
con los patrones `build` y `docs`.

**Causa.** En `_matches_gitignore()` la rama de patrones sin barra comparaba
sólo el nombre de la entrada y no miraba las carpetas antecesoras; el contenido
de una carpeta ignorada no se reconocía al juzgar un archivo suelto.

**Cambio.** Un patrón sin barra que casa con una carpeta antecesora excluye
también su contenido, como en git. El patrón sigue casando con el nombre de la
entrada y el archivo homónimo de un patrón de carpeta se sigue conservando.

**Pruebas.** `tests/test_package_gitignore_paths.py` pasa de 18 a 20 casos:
contenido de una carpeta ignorada con patrón sin barra y comparación ruta a ruta
con `git check-ignore --no-index` para `tmpcache*`. Los dos nuevos fallan con el
código anterior.

**Cierre.** Suite completa: 2253 pasan, 1 omitida, 73 subtests; `pyflakes` y
`py_compile` limpios. La matriz diferencial de la auditoría queda en 0
diferencias; siguen fuera los casos conocidos que no se tocan a propósito
(espacios al principio o al final de la línea, corchete sin cerrar y prefijo
`./`). En observación hasta el 2026-12-12. No cambia el motor, el formato
`.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el
método de compilación.

## Ciclo 202 — La consulta directa de exclusiones respeta las carpetas ignoradas (R-2f7d4a16)

**Origen.** Sin reportes nuevos ni comentarios humanos desde el ciclo 201. #86,
#87, #88 y el `WIN32: ACCESO DENEGADO` de #133 siguen bloqueados a la espera de
evidencia del equipo del reporte; #131/#134 esperan el perfilado en ese equipo.
Q-046/Q-047 siguen pendientes de la decisión del propietario. Se repitió la
auditoría diferencial de la selección de archivos contra `git check-ignore`, esta
vez sobre la consulta directa (`_should_exclude`) además del árbol copiado, y
apareció una desviación reproducible con los patrones de carpeta.

**Reproducción.** Proyecto temporal con `logs/trace.txt` y un `.gitignore` que
contiene `logs/`: `git check-ignore logs/trace.txt` lo ignora y
`_copy_package_files()` lo excluye, pero
`_should_exclude("trace.txt", patrones, relative="logs/trace.txt",
is_dir=False)` devolvía `False`. Lo mismo con `docs/_build/out.html` y con
`sub/logs/trace.txt`.

**Causa.** `_excluded_in_scopes()` descartaba el patrón entero cuando
`is_dir is False`. El descarte protege al archivo homónimo (`sub/logs` frente a
`logs/`), pero también ocultaba que una carpeta antecesora estaba ignorada;
`_matches_gitignore()` no distinguía qué prefijo de la ruta había casado.

**Cambio.** `_matches_gitignore()` recibe `directory_only` e `is_dir`: un patrón
con `/` final casa con la propia entrada cuando es un directorio y, siempre, con
cualquiera de sus carpetas antecesoras. El archivo homónimo se sigue
conservando. `_excluded_in_scopes()` ya no descarta el patrón.

**Pruebas.** `tests/test_package_gitignore_paths.py` pasa de 16 a 18 casos:
archivos dentro de `logs/` y `docs/_build/` excluidos con `is_dir=False`,
archivo homónimo conservado, y comparación ruta a ruta con
`git check-ignore --no-index`. Los dos nuevos fallan con el código anterior.

**Cierre.** Suite completa: 2251 pasan, 1 omitida, 73 subtests; `pyflakes` y
`py_compile` limpios. La matriz diferencial baja de 15 a 5 diferencias; las que
quedan son los casos conocidos que no se tocan a propósito (espacios al
principio o al final de la línea, corchete sin cerrar y prefijo `./`). En
observación hasta el 2026-12-12. No cambia el motor, el formato `.iflapp`, la API
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de compilación.

## Ciclo 201 — Los escapes del `.gitignore` se respetan (R-5a1c7e93)

**Origen.** Sin reportes nuevos ni comentarios humanos desde el ciclo 200. #86,
#87, #88 y el `WIN32: ACCESO DENEGADO` de #133 siguen bloqueados a la espera de
evidencia del equipo del reporte; #131/#134 esperan el perfilado en ese equipo.
Q-046/Q-047 siguen pendientes de la decisión del propietario. Se repitió la
auditoría diferencial de la selección de archivos contra `git check-ignore`
sobre una matriz de patrones y apareció una desviación reproducible con los
escapes.

**Reproducción.** Repositorio temporal con `a b.txt` y un `.gitignore` que
contiene `a\ b.txt`: `git check-ignore "a b.txt"` lo ignora, pero
`_should_exclude()` devolvía `False`. Lo mismo con `foo[1].txt` y el patrón
`foo\[1\].txt`.

**Causa.** `_excluded_in_scopes()` hacía `pattern.replace("\\", "/")`, que
convertía el escape en un separador; `_matches_gitignore()` pasaba el patrón a
`fnmatch`, que no interpreta los escapes del `.gitignore`.

**Cambio.** `_unescape_gitignore_pattern()` resuelve `\x` antes de comparar y
convierte `\*`, `\?`, `\[`, `\]` en clases de un carácter (`[*]`, `[?]`,
`[[]`, `[]]`) para que `fnmatch` los trate como texto. Se elimina la
reescritura de `\` como `/`.

**Pruebas.** `tests/test_package_gitignore_paths.py` pasa de 13 a 16 casos:
espacio escapado, corchetes escapados y comparación del árbol copiado con
`git ls-files -o --exclude-standard` (omitida sin git). Los dos primeros fallan
con el código anterior. La matriz de más de 30 patrones y 26 rutas coincide con
git; la única diferencia son los archivos de `.git/`, que el empaquetador
excluye por sus patrones por defecto.

**Cierre.** Suite completa: 2249 pasan, 1 omitida, 73 subtests; `pyflakes` y
`py_compile` limpios. En observación hasta el 2026-12-12. No cambia el motor, el
formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni
el método de compilación.

## Ciclo 200 — Los patrones de carpeta del `.gitignore` no excluyen archivos homónimos (R-8d5b2e47, issue #133)

**Origen.** Sin reportes nuevos ni comentarios humanos desde el ciclo 199. #86,
#87, #88 y el `WIN32: ACCESO DENEGADO` de #133 siguen bloqueados a la espera de
evidencia del equipo del reporte; #131/#134 esperan el perfilado en ese equipo.
Q-046/Q-047 siguen pendientes de la decisión del propietario. Al comparar la
selección de archivos con `git check-ignore` apareció otra desviación
reproducible: los patrones con `/` final.

**Reproducción.** Repositorio temporal con `.gitignore` que contiene `logs/` y
un archivo `sub/logs`. `git check-ignore sub/logs` no lo ignora (el patrón es
sólo de directorios), pero `_should_exclude()` devolvía `True` y el archivo no
llegaba al paquete.

**Causa.** `_read_gitignore_lines()` quitaba el `/` final antes de guardar el
patrón, así que `logs/` se convertía en `logs` y se comparaba contra el nombre
de cualquier entrada. `_excluded_in_scopes()` no sabía si la entrada era una
carpeta o un archivo.

**Cambio.** El `/` final se conserva; `_excluded_in_scopes()` marca el patrón
como «sólo directorios» y recibe `is_dir`; `_copy_package_files()` lo calcula
con `os.path.isdir` en `ignore_func` y con `item.is_dir()` en la raíz. Si el
tipo se desconoce (`is_dir=None`, llamadas directas del CLI) el patrón se
aplica como antes para no romper la API interna.

**Pruebas.** `tests/test_package_gitignore_paths.py` pasa de 11 a 13 casos:
`logs/` excluye la carpeta y sus trazas pero conserva `sub/logs`, y la consulta
directa distingue `is_dir=True` de `is_dir=False`. Los dos nuevos fallan con el
código anterior. Semántica contrastada con `git check-ignore`.

**Cierre.** Suite completa: 2246 pasan, 1 omitida, 73 subtests; `pyflakes` y
`py_compile` limpios. Build real con zipapp sobre un proyecto de plantilla: el
manifiesto del `.iflapp` incluye `sub/logs` y no incluye `logs/trace.txt`; el
contenedor verifica con `valid: True`. En observación hasta el 2026-12-12. No
cambia el motor, el formato `.iflapp`, la API `pack_iflapp()`/`verify_iflapp()`,
la ley de nombres ni el método de compilación.

## Ciclo 199 — Los comodines del `.gitignore` respetan las carpetas (R-6f4a9c12, issue #133)

**Origen.** Sin reportes nuevos ni comentarios humanos desde el ciclo 198. #86,
#87, #88 y el `WIN32: ACCESO DENEGADO` de #133 siguen bloqueados a la espera de
evidencia del equipo del reporte; #131/#134 esperan el perfilado en ese equipo.
Q-046/Q-047 siguen pendientes de la decisión del propietario. Al revisar la
selección de archivos del empaquetado apareció otra parte reproducible: los
comodines del `.gitignore` no seguían la semántica de git.

**Reproducción.** Comparado con `git check-ignore` en un repositorio temporal:
con `assets/img/*.png`, git ignora `assets/img/a.png` pero no
`assets/img/icons/b.png`; el empaquetador excluía ambos. Con `foo/**/b.txt`, git
ignora `foo/b.txt` y `foo/deep/b.txt`; el empaquetador no excluía el primero.

**Causa.** `_matches_gitignore()` usaba `fnmatch.fnmatch(path, pattern)`, donde
`*` cruza `/`; `**` se trataba como un `*` normal y no casaba cero carpetas.

**Cambio.** `_glob_matches_segments()` compara segmento a segmento: `*` y `?`
quedan dentro de su segmento, `**` casa cero o más carpetas y, como último
segmento, exige al menos una (`logs/**` no excluye `logs`). `_matches_gitignore()`
aplica la comparación a cada prefijo de la ruta, así que un patrón que casa con
una carpeta excluye todo su contenido. Los patrones sin barra siguen
comparándose por nombre en cualquier nivel.

**Pruebas.** `tests/test_package_gitignore_paths.py` pasa de 9 a 11 casos:
`assets/img/*.png` conserva `assets/img/icons/b.png` y `foo/**/b.txt` excluye
`foo/b.txt` y `foo/deep/b.txt`. Los dos nuevos fallan con el código anterior.

**Cierre.** Suite completa: 2244 pasan, 1 omitida, 73 subtests; `pyflakes` y
`py_compile` limpios. Build real con zipapp verificado: el payload incluye
`assets/img/icons/b.png` y `foo/deep/keep.txt`, y no incluye `assets/img/a.png`,
`foo/b.txt` ni `foo/deep/b.txt`. En observación en
`docs/bugs_en_observacion.md` hasta el 2026-12-12. No se prepara release:
Q-046/Q-047 siguen pendientes y no han pasado 7 días sin reportes.

## Ciclo 198 — Los `.gitignore` anidados acotan el paquete (R-3c9d7f20, issue #133)

**Origen.** Sin reportes nuevos ni comentarios humanos desde el ciclo 197. #86,
#87, #88 y el `WIN32: ACCESO DENEGADO` de #133 siguen bloqueados a la espera de
evidencia del equipo del reporte; #131/#134 esperan el perfilado en ese equipo.
Los cambios de engine aprobados (Q-007…Q-045) siguen su curso y Q-046/
Q-047 esperan decisión. Al revisar el empaquetado real del reporte de #133 se
encontró una parte reproducible sin cubrir: los `.gitignore` de subcarpetas.

**Reproducción.** Proyecto temporal con `sub/.gitignore` que contiene
`secret.txt` y `sub/secret.txt`; compilado con `--compiler zipapp` el manifiesto
del `.iflapp` incluía `sub/secret.txt`, el archivo que el usuario había
excluido. En el mismo build se confirmó que sí funcionan el `!patrón` de la
raíz, el ancla `/docs` y que `build/`/`dist/`/`__pycache__`/`.pyc` no viajan.

**Causa.** `_load_gitignore_patterns()` sólo abría el `.gitignore` de la raíz y
`_copy_package_files()` usaba esa lista única para todo el árbol; los archivos
`.gitignore` anidados nunca se leían.

**Cambio.** `_read_gitignore_lines()` lee un archivo concreto;
`_ignore_scopes_for()` construye los ámbitos que afectan a cada carpeta (raíz
más cada `.gitignore` intermedio) y `_excluded_in_scopes()` valúa cada patrón
contra la ruta relativa a su carpeta, con la última coincidencia mandando como
en git. `_should_exclude()` mantiene su firma y delega. Un `!keep.log` anidado
recupera lo que `*.log` excluyó en la raíz y `/data` dentro de `sub/` no toca
`sub/deep/data`.

**Pruebas.** `tests/test_package_gitignore_paths.py` pasa de 5 a 9 casos: el
`.gitignore` anidado excluye sus archivos y no viaja, no se filtra a una carpeta
hermana, puede reincorporar un archivo ignorado por la raíz y su ancla queda en
su carpeta. Los cuatro nuevos fallan con el código anterior.

**Cierre.** Suite completa: 2242 pasan, 1 omitida, 73 subtests; `pyflakes` y
`py_compile` limpios. Build real con zipapp verificado: sin `sub/secret.txt` ni
`__pycache__`, `.pyc`, `dist/` o `build/`. En observación en
`docs/bugs_en_observacion.md` hasta el 2026-12-12. No se prepara release:
Q-046/Q-047 siguen pendientes y no han pasado 7 días sin reportes.

## Ciclo 197 — Sin conexión, el build pasa la red a «uso medido» (R-8c2f5a17, issue #132)

**Origen.** Sin reportes nuevos desde el 2026-12-06. Siguen bloqueados a la
espera de evidencia de quien los reportó #86 (captura del arranque), #87
(grabación del arrastre), #88 (confirmar la congelación de AIDE) y el
`WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan el perfilado en ese equipo.
Q-046 y Q-047 siguen pendientes de la decisión del propietario. Al revisar el
reporte de #132 se encontró una parte sin implementar: la petición de «cambiar
al modo de red de uso medido» cuando no hay internet.

**Reproducción.** Con `BuildSandbox.prepare()` fallando por `[Errno 11001]`,
`IsolatedBackend._open_sandbox()` registraba `[ERROR]` y compilaba con el
backend embebido, pero `network_mode_from_preferences()` seguía devolviendo
`unrestricted`: el siguiente `wrap_backend()` volvía a crear el venv y a lanzar
`pip install` contra la red ausente, con su espera completa en cada build.

**Causa.** El ciclo 178 implementó el corte y el registro como error, pero no
la segunda mitad del pedido: guardar el cambio de modo. El backend no distinguía
un fallo de conexión de un paquete inexistente, y nada escribía la preferencia.

**Cambio.** `build_sandbox.py` gana `is_offline_failure()` —marcadores que
demuestran que no hay conexión y que dejan fuera «Could not find a version»— y
`switch_to_metered_mode()`, que guarda `network_mode = metered` y devuelve si lo
cambió. `IsolatedBackend` lo llama al detectar el fallo y añade al registro la
forma de revertirlo en Configuración → Red. El cambio es inyectable
(`switch_mode`) para las pruebas y `wrap_backend()` lo reenvía.

**Pruebas.** `tests/test_build_sandbox_network.py` pasa de 10 a 16 casos: los
marcadores estrictos, el guardado idempotente, el almacén no disponible, el
cambio sólo si el fallo es de conexión, el cableado por defecto y que el build
siguiente se salta el entorno aislado. Los seis nuevos fallan con el código
anterior.

**Cierre.** Suite completa: 2238 pasan, 1 omitida, 73 subtests; `pyflakes` y
`py_compile` limpios. En observación en `docs/bugs_en_observacion.md` hasta el
2026-12-12 para confirmar en Windows. No se prepara release: Q-046/Q-047 siguen
pendientes y no han pasado 7 días sin reportes.

## Ciclo 195 — La actualización por portal web completa Q-041 (issue #104)

**Origen.** Sin reportes nuevos: los bugs abiertos (#86, #87, #88, #133) siguen
bloqueados a la espera de evidencia de quien los reportó, las mejoras de
arranque (#131, #134) esperan el perfilado en ese equipo y los cambios de
engine abiertos de gran alcance (Q-046, Q-047) siguen pendientes de decisión.
Se revisaron issues, `CONFIRM.MD`, `bugs.md`, `docs/bugs_en_observacion.md` y
el remoto (sin commits nuevos).

**Hallazgo.** Q-041 (issue #104, `approved`) pedía dos vías independientes de
actualización. La vía git estaba desde el ciclo 126, pero la vía «portal web»
—la única que puede usar una copia descargada como ZIP, sin `.git`— no existía:
el aviso de parche aparecía, el botón «Actualizar ahora» quedaba apagado y el
usuario no tenía ninguna acción. La causa era concreta: `lib/self_update.py`
sólo implementaba `fetch` + `merge --ff-only`.

**Cambio.** `lib/self_update.py` gana la vía web con tres funciones puras y
probadas: `download_commit_archive()` (GET anónimo a la URL fija del
repositorio, SHA validado como hexadecimal, límite de tamaño, extracción con
`lib/safe_zip.safe_extract_zip`, comprobación de que el envoltorio
`<owner>-<repo>-<sha>` corresponde al commit pedido y SHA-256 del archivo),
`web_plan()` (apagable con `PM_SELF_UPDATE=0`, se salta en modo «uso medido» y
se niega sobre una instalación congelada) y `apply_from_web()` (aplica por
diferencias con el respaldo reversible de `update_supervisor`, conserva
`data/`, borra el área de trabajo y registra origen y digest en
`data/update_report.json`). `update_supervisor.write_report()` acepta campos
extra opcionales. La tarjeta Actualizaciones estrena el botón «Actualizar desde
el portal» (`webUpdateRequested`), que se enciende sólo cuando el plan lo
permite, y `packagemaker.py` lo atiende en un hilo con confirmación previa y
sin reiniciar la aplicación. Tres claves `updates.web_update*` en los catorce
catálogos vía `tools/translations_updates.py`.

**Pruebas.** `tests/test_self_update_web.py` (20 casos) y
`tests/test_web_update_ui.py` (8 casos), con los caminos reales: ZIP real
construido en memoria, árbol real sobre `tmp_path`, `apply_tree` real y el
botón real de la ventana. Veinticinco de esos casos fallan con el código
anterior. Suite completa: **2227 pasan, 1 omitida, 73 subtests**; `pyflakes` y
`py_compile` limpios; `generate_lang_files` idempotente. Build comprobado en
ambos motores (BlindCube/Nuitka y FlatCube/PyInstaller) sobre un proyecto
temporal: `.iflapp` válido y árbol fuente limpio.

**Decisión.** Es una parte ya aprobada del motor de actualización (Q-041), no
un cambio nuevo de comportamiento del paquete ni del formato: no toca
`pack_iflapp()`/`verify_iflapp()`, la ley de nombres ni el método de
compilación. Q-046 y Q-047 siguen en `CONFIRM.MD` sin autoaprobar.

## Ciclo 194 — El dashboard del IDE se traduce como el resto de la interfaz (P-0140, issue #137)

**Origen.** Sin reportes nuevos: los bugs abiertos (#86, #87, #88, #133) siguen
bloqueados o parciales a la espera de evidencia del equipo del reporte, las
mejoras de arranque (#131, #134) esperan el perfilado en ese equipo y los
cambios de engine aprobados son de gran alcance. Se revisaron issues,
`CONFIRM.MD`, `bugs.md` y el remoto (sin commits nuevos).

**Hallazgo.** El dashboard del IDE (`DashboardWindow` de
`lib/pm_dashboard.py`) mezclaba `tr()` con literales en español: las tres
tarjetas, el panel de proyectos recientes y los títulos de los dos selectores
de carpeta. Con la interfaz en inglés o en cualquiera de los otros doce
idiomas traducidos, esa ventana seguía en español. El asistente de nuevo
proyecto del mismo archivo sí usaba claves `dashboard.*`, así que el hueco
estaba aislado en la ventana del dashboard.

**Cambio.** Nueve claves `dashboard.*` (`card_repo_title`, `card_repo_desc`,
`card_project_title`, `card_project_desc`, `card_new_title`, `card_new_desc`,
`recent_projects`, `pick_repo`, `pick_project`) con `tr()`, añadidas a
`lang/es.json` y `lang/en.json` y curadas para los doce idiomas restantes en
`tools/translations_curated.py` mediante `_DASHBOARD_WINDOW_LABELS`, el mismo
patrón que `_LIVE_MODE_LABELS`. Así una regeneración desde cero también produce
las traducciones, no sólo los JSON ya generados.

**Pruebas.** `tests/test_dashboard_i18n.py` (5 casos): las tarjetas y el panel
siguen el catálogo en francés; con la interfaz en inglés no queda ningún texto
en español; los dos selectores reciben el título traducido (diálogo interceptado);
los catorce catálogos tienen las nueve claves con traducción propia; y un
guardián impide que vuelvan los literales al código. Cuatro de los cinco casos
fallan con el código anterior.

**Cierre.** Suite completa: 2199 pasan, 1 omitida, 73 subtests; `pyflakes` y
`py_compile` limpios; generador de idiomas idempotente. No se prepara release:
Q-046/Q-047 siguen pendientes y no han pasado 7 días sin reportes.


## Ciclo 193 — El arrastre manual ajusta la ventana a los bordes (Q-011, issue #95)

**Origen.** No había reportes nuevos: los bugs abiertos (#86, #87, #88, #133)
siguen bloqueados o parciales a la espera de evidencia del equipo del reporte, y
las mejoras de arranque (#131, #134) esperan el perfilado en ese mismo equipo.
Se revisaron issues, `CONFIRM.MD`, `bugs.md` y el remoto (sin commits nuevos).

**Hallazgo.** `snap_geometry()` calculaba la geometría de Aero Snap y tenía
pruebas unitarias, pero **ningún código la llamaba**: era código muerto. El
arrastre manual de la titlebar (cuando `startSystemMove()` no está disponible)
terminaba sin ajustar la ventana, así que la parte de Q-011 que pide maximizar
al soltar arriba y media pantalla a los lados no se cumplía en ese camino.

**Cambio.** `WindowManagerBridge._wire_titlebar()` envuelve también
`mouseReleaseEvent`; si el gesto fue un arrastre manual, `_finish_manual_drag()`
aplica `snap_geometry()` con el área útil de la pantalla. El snap se descarta
cuando el puntero no se movió (`DRAG_START_DISTANCE`), para que un clic suelto
sobre la titlebar no maximice la ventana. El gesto nativo sigue delegando en el
gestor de ventanas.

**Pruebas.** `tests/test_window_manager_bridge.py::ManualDragSnapTests` (6
casos): media pantalla izquierda y derecha, maximizar arriba, centro sin efecto,
clic sin movimiento sin snap y soltar tras mover aplica el snap. Las pruebas
existentes de arrastre maximizado y de doble clic siguen pasando.

**Release.** Se comprobó la reproducibilidad del build en ambos motores sobre
un proyecto temporal `Influent.demo-check.v1.0-26.12-14.14-Danenone`:
BlindCube (Nuitka, requiere `patchelf` en Linux) y FlatCube (PyInstaller)
generan un `.iflapp` válido, verificado en sandbox `local`, con el icono en la
cabecera y sin `dist/`, `build/`, `*.pyc` ni `*_pmboot.py` en el proyecto
fuente. No se prepara release: Q-046/Q-047 siguen pendientes y no han pasado 7
días sin reportes.

**Cierre.** Suite completa: 2194 pasan, 1 omitida, 73 subtests; `pyflakes` y
`py_compile` limpios. La observación de R-4c8d2f61, R-7a1e5c93 y R-2f9b6d47
termina el 2026-12-09.


## Ciclo 192 — La bandeja de notificaciones respeta la barra de tareas (issue #136)

**Origen.** R-7a4c9e21 (issue #136 de `JesusQuijada34`): el reporte de
notificaciones pedía que el icono y el texto quedaran alineados y que la
descripción empezara en el borde inferior del icono. El renderizado y el
apilado ya estaban corregidos (R-4c8d2f61, R-3f8a6c21); al revisar la
colocación apareció otra causa de que la tarjeta se viera mal en Windows.

**Hallazgo.** `NotificationManager._calculate_position()` y
`_counter_position()` usaban `QApplication.primaryScreen().geometry()`, que
incluye la barra de tareas, y componían la posición desde `(0, 0)`. En un
equipo de 1366x768 con la barra abajo (40 px) el contador de avisos se colocaba
en `y = 728`, justo dentro de la barra: invisible. El pie de la tarjeta también
quedaba tapado 20 px. El resto de ventanas de la aplicación (splash, marco,
modo inmersivo) ya usaba `availableGeometry()`.

**Cambio.** `_work_area()` devuelve `availableGeometry()` —con `geometry()` como
respaldo si la pantalla no lo expone— y las dos posiciones se calculan desde su
origen; el margen superior del apilado también se mide desde ese origen. Sin
cambio de motor ni de formato.

**Pruebas.** `tests/test_notification_work_area.py` (5 casos): tarjeta sobre la
barra, contador sobre la barra, pila completa dentro del área útil, origen
desplazado (barra arriba) y respaldo sin `availableGeometry`. Cuatro fallan con
el código anterior.

**Cierre.** Suite completa: 2188 pasan, 1 omitida, 73 subtests; `pyflakes` y
`py_compile` limpios. No pasa por `CONFIRM.MD`. El issue #136 sigue abierto por
Q-046 (actualización y reinicio automáticos, pendiente del propietario); la
parte visual queda en `docs/bugs_en_observacion.md` hasta el 2026-12-11.

## Ciclo 191 — El contexto de AIDE no adjunta bytecode ni recorre el árbol entero (issue #88)

**Origen.** R-9e4b1d72 (issue #88, reporte original del issue #85 de
`JesusQuijada34`): «la interfaz se congela con el cursor en espera mientras AIDE
procesa incluso un "hola"». El envío ya corre en el hilo daemon `pm-aide`, así
que quedaba por revisar el trabajo que ese hilo hace antes de hablar con el
modelo.

**Hallazgo.** `collect_project_context()` de `lib/aide_backend.py` hacía
`sorted(root.rglob("*"))` y comprobaba `max_files` dentro del bucle: el límite
de doce ficheros no acotaba el recorrido, porque el árbol ya estaba
materializado. Además el orden alfabético metía `__pycache__` primero, de modo
que el contexto que recibía el asistente eran doce `.py` de la caché y nunca el
código del proyecto; `build/`, `dist/`, `node_modules/` y `.venv/` también se
recorrían enteros. Reproducido con un árbol sintético de 20 000 ficheros:
0,322 s y `__pycache__/f0.py` como primer adjunto.

**Cambio.** Recorrido en anchura con `Path.iterdir()`: se detiene al reunir
`max_files`, adjunta la raíz antes que las subcarpetas, no sigue enlaces
simbólicos, poda los directorios generados (`__pycache__`, `build`, `dist`,
`node_modules`, `site-packages`, `pm-sandbox`, `venv`, `env`, `target`, cachés
de herramientas y `*.egg-info`) y acota el peor caso con `max_entries=5000`.
El mismo árbol pasa a 0,000 s con `app.py` como contexto; en el repositorio
real adjunta `AGENTS.md`, `README.md`, `pmCodeEditor.py`, `details.xml`… en
0,002 s.

**Pruebas.** `tests/test_aide_backend.py::CollectContextTraversalTest` (5
casos), todas fallan con el código anterior: directorios generados fuera del
contexto, raíz antes que subcarpetas, sólo se lista la raíz al alcanzar el
límite (espía sobre `Path.iterdir`), presupuesto de entradas y enlaces
simbólicos no seguidos.

**Cierre.** Suite completa: 2183 pasan, 1 omitida, 73 subtests; `pyflakes` y
`py_compile` limpios. No cambia el motor, el formato `.iflapp`, la ley de
nombres ni el método de compilación, así que no pasa por `CONFIRM.MD`. El
issue #88 sigue abierto a la espera de que el equipo del reporte confirme si la
congelación desaparece; R-9e4b1d72 sigue en `bugs.md` como parcial. Q-046 y
Q-047 continúan pendientes de la decisión del propietario.

## Ciclo 147 — El tema no re-pule los controles que ya están iguales (issue #54)

**Origen.** Reporte automático `StartupLag` del issue #54 en el equipo del
propietario (Windows 10, Celeron N2805 de 2 núcleos, 1,9 GB de RAM, Qt 6.11):
espera mínima del splash 5,00 s, interfaz lista en 4,73 s. Fases: «ventana»
2,76 s («página inicial» 1,53 s, «titlebar» 0,28 s, «sidebar» 0,20 s),
«fuente» 0,85 s, «compuerta» 0,43 s, «mostrar» 0,37 s y «estilos» 0,22 s.

**Lectura.** Es el `StartupLag` que R-6d1e4a83 esperaba desde el ciclo 139 y
confirma las dos correcciones anteriores: «fuente» baja de 13,79 s a 0,85 s
(la regresión del ciclo 136, R-4b7c9e12) y «ventana» de 10,98 s a 2,76 s. La
interfaz quedó lista **antes** de que el splash pudiera retirarse, así que el
usuario no vio ningún tirón: el resto del tiempo lo consume Qt construyendo y
estilando la primera página en un equipo de 1,46 GHz con 1,9 GB de RAM.

**Hallazgo.** **R-7d3a8e42.** `restyle_themed_widgets()` comparaba la hoja antes
de aplicarla sólo para los widgets de `apply_widget_style`; para los de
`set_qss` vaciaba la hoja (`setStyleSheet("")`) y rehacía la cadena de
plantillas sin comparar. El arranque aplica el tema dos veces, así que la
segunda pasada re-pulía 26 controles de la página inicial (12 `QLabel`, 12
`QLineEdit`) y los dos botones de la barra, y lo mismo en cada cambio de tema o
guardado de ajustes que reaplica el tema.

**Cambio.** `lib/fluent_theme.py`: `render_qss_template()` y
`render_qss_chain()` reproducen la hoja de una cadena sin tocar el widget, y
`restyle_themed_widgets()` sólo llama a `setStyleSheet` si la hoja calculada
difiere. La construcción de la ventana baja de 72 a 46 llamadas a
`setStyleSheet` y reaplicar el mismo tema pasa de re-pulir 26 widgets a 0.
Pruebas nuevas en `tests/test_startup_theme_before_pages.py`, ambas fallan con
el código anterior.

**Cierre.** Suite completa y `pyflakes` limpios. R-6d1e4a83 se cierra y se
archiva en `docs/bugs_resueltos.md`; R-7d3a8e42 no entra en `bugs.md` porque
nace resuelto. No se prepara release (siguen cambios de engine aprobados y
pendientes). Queda abierto R-7e3a1b95 (captura de Windows) y los reportes de
«notificaciones» (#53 y #57) se atienden en su propio turno.

# Bitácora de ciclos de mantenimiento — Influent Package Maker

Histórico de ciclos (estado de casos, verificaciones y decisiones de
release). Se trasladó aquí desde `bugs.md` para que la cola activa quede
por debajo de ~40 KB, según la regla de mantenimiento. No se lee en los
ciclos: es un registro de auditoría.

---

## Periodo de observación y release

- Casos abiertos (quincuagésimo octavo ciclo): 14 — los bugs R-4f8a2c60
  (Q-008/F-003), R-6a1f8c23 (Q-011/F-004), R-4d9e2b61 (Q-019), R-7c4a1e95
  (Q-012/Q-011), R-2f8b6a31 (Q-011/F-004), R-8c4f1a72 (en observación, issue
  #10) y R-4c1a9e72 (corregido en este ciclo, en observación); las mejoras
  R-5a7d2f16 (Q-026), R-3c8e4b72, R-7b3e9a52 (Q-021) y R-2c8d4f71 (Q-022); y
  los cambios de engine R-9a4e2c83 (Q-023), R-5f1b8d24 (Q-024) y R-8e6a3c15
  (Q-025). R-4d8f2b61 se cerró como no reproducido.
- Vigésimo séptimo ciclo (2026-11-23): R-2e7c4a91, R-8b4d1f62 y R-5c9a3e27
  corregidos y probados; no se prepara release.
- Vigésimo octavo ciclo (2026-11-23): R-3b6f9d24 y R-9f4c2a71 corregidos y
  probados (robustez de cachés con `data` de solo lectura); no se prepara
  release.
- Vigésimo noveno ciclo (2026-11-23): R-4a7c2e91 y R-8f1d3b62 corregidos y
  probados (robustez de `data/pmCodeEditor` de solo lectura); no se prepara
  release.
- Trigésimo ciclo (2026-11-23): R-9a4c1e27 corregido y probado (robustez de la
  TUI con rutas sin permisos); no se prepara release.
- Trigésimo primer ciclo (2026-11-23): R-4d8a6c12, R-9e3b7a51 y R-6a2d8f43
  corregidos y probados (arranque con `data/` inaccesible, GUI con rutas sin
  permisos y salida de Termux); no se prepara release.
- Trigésimo segundo ciclo (2026-11-23): R-7e4c1a92, R-2d8b6f31 y R-9a5c3e74
  corregidos y probados (caché de sesión, `config/` del proyecto y `config/`
  de la aplicación ilegibles); no se prepara release.
- Trigésimo tercer ciclo (2026-11-23): R-4e9c1a73, R-7d2f8b14 y R-6b3e9c52
  corregidos y probados (compilación del IDE, reparación de MoonFix y splash
  con proyectos/directorios sin permisos); no se prepara release.
- Trigésimo cuarto ciclo (2026-11-23): R-4b9e2c71 corregido y probado (el
  compilador `.mexf` traduce `PermissionError` a `MexfCompileError`, el paso
  `.mexf` del build se omite en vez de abortar y el icono opcional tolera una
  carpeta `app/` ilegible); no se prepara release.
- Trigésimo quinto ciclo (2026-11-24): R-3f7c1a94, R-6b2e9d47 y R-8c4a1f62
  corregidos y probados (instalación y desinstalación `.asksome` con carpetas
  sin permisos, y `remove_tree` que ya no informa de un borrado inexistente); no
  se prepara release.
- Trigésimo sexto ciclo (2026-11-24): R-4a7e2c91, R-6c9d3f52 y R-8e2b7d64
  corregidos y probados (el CLI `create`, `moonfix`/`repair` y
  `compile`/`--buildthis` ya no muestran tracebacks ante carpetas sin permisos;
  la QThread del build traduce el `OSError` de `dist/` a un fallo con mensaje);
  no se prepara release.
- Trigésimo séptimo ciclo (2026-11-24): R-6f4b8a92, R-1e7c3d58 y R-9b5f2a74
  corregidos y probados (empaquetado de un proyecto inaccesible, «Ejecutar» del
  gestor y «Abrir carpeta» de la TUI dejan de abortar la app); no se prepara
  release.
- Trigésimo octavo ciclo (2026-11-24): R-3f8a7c21, R-9d2b6e45 y R-6c4a1f83
  corregidos y probados (el IDE, el CLI `--ide-compile`, el preflight y el
  blindaje respetan la declaración de codificación PEP 263; un proyecto en ANSI
  ya no aborta la GUI ni imprime tracebacks); no se prepara release.
- Trigésimo noveno ciclo (2026-11-24): R-2a9f4d17, R-5e8c1b42, R-7b3a9e58 y
  R-9c4d2f61 corregidos y probados (el depurador y el detector de dependencias
  respetan PEP 263; un `pm.data` con números no finitos ya no impide arrancar;
  las cabeceras `.iflapp`/`.run` con números no finitos dan `IflappError`); no
  se prepara release.
- Cuadragésimo ciclo (2026-11-24): R-9e1a4c72 y R-4c8b2e91 corregidos y
  probados (`--build-removeme` responde con `[ERROR]` ante una raíz ilegible y
  el depurador `.mexf` trata un comando no ejecutable como fallo con código
  126 en vez de abortar); no se prepara release.
- Cuadragésimo tercer ciclo (2026-11-24): R-4c9e2b71, R-4a7f2c93, R-8d3e6b15 y
  R-2f5c9a71 corregidos y probados (un `.mexf` con `.nan`/`.inf` ya no emite
  `NaN`/`Infinity`; un `pm.data` con rutas o idioma no textuales ya no impide
  arrancar; un acento no hexadecimal ya no aborta las notificaciones con acción
  primaria); no se prepara release.
- Cuadragésimo cuarto ciclo (2026-11-24): R-7a2c9e14 y R-8f3d1b62 corregidos y
  probados (el asistente MoonFix y «Abrir proyecto» del dashboard dejan de
  abortar la app cuando `details.xml` existe pero no se puede leer); no se
  prepara release.
- Verificación del ciclo de R-7a2c9e14 y R-8f3d1b62 (2026-11-24):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 1079 pasan, 1
  omitido, 64 subtests; `pyflakes` y `py_compile` limpios. Las 2 pruebas nuevas
  fallan con el código anterior (comprobado con `git stash` de
  `lib/pm_dashboard.py` y `lib/moonFixWizard.py`), con
  `PermissionError: [Errno 13] Permission denied: .../details.xml`.
- Verificación del ciclo de R-4c9e2b71 (2026-11-24):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 1046 pasan, 1
  omitido, 64 subtests; `pyflakes` y `py_compile` limpios. Las 3 pruebas nuevas
  fallan con el código anterior (comprobado con `git stash` de
  `lib/mexf_parser.py`). Reproducción real: `--shell-plan-json` con
  `shortcuts: {Ctrl+N: .nan}` y con el JSON legacy `1e400` imprimía `NaN`/
  `Infinity` (rechazado por un parser estricto); ahora imprime `"nan"`/`"inf"`
  y `json.loads(..., parse_constant=...)` lo acepta.
- Verificación del ciclo de R-4a7f2c93…R-2f5c9a71 (2026-11-24):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 1077 pasan, 1
  omitido, 64 subtests; `pyflakes` y `py_compile` limpios. Las 31 pruebas nuevas
  de `tests/test_corrupt_user_config_startup.py` pasan; la reproducción previa a
  la corrección dio `TypeError` en `os.makedirs` al importar `packagemaker`,
  `AttributeError` en `i18n.load_translation` y `ValueError` en
  `NotificationWidget` con acento `azul` y acción `primary`. Tras el arreglo,
  `--app-version` arranca con la carpeta por defecto, el idioma cae a `es` y la
  notificación se construye sin error.
- Verificación del ciclo de R-9e1a4c72 y R-4c8b2e91 (2026-11-24):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 1024 pasan, 1
  omitido, 64 subtests; `pyflakes` y `py_compile` limpios. Las 3 pruebas nuevas
  fallan con el código anterior (comprobado con `git stash` de
  `lib/blindcubeEngine/asksome_installer.py` y `lib/mexf_debugger.py`).
  Reproducción real: `--build-removeme myapp --install-root <raíz 000>` muestra
  «No se pudo acceder al registro de instalación…» (antes `PermissionError` con
  traceback); `--debug-mexf … --debug-run` con un `executable` `0644` informa
  «falló con código 126» (antes `PermissionError` con traceback).
- Verificación del ciclo de R-2a9f4d17…R-9c4d2f61 (2026-11-24):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 1021 pasan, 1
  omitido, 64 subtests; `pyflakes` y `py_compile` limpios. Las 12 pruebas nuevas
  fallan con el código anterior (comprobado con `git stash` de los cinco módulos
  tocados). Reproducción real: `--ide-debug` sobre un `app.py` cp1252 traza el
  guion (antes `[ERROR] UnicodeDecodeError`).
- Verificación del ciclo de R-3f8a7c21…R-6c4a1f83 (2026-11-24):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 1009 pasan, 1
  omitido, 64 subtests; `pyflakes` y `py_compile` limpios. De las 17 pruebas
  nuevas de `tests/test_non_utf8_sources.py`, 11 fallan con el código anterior y
  la prueba del panel del IDE **aborta el proceso** (`Fatal Python error:
  Aborted`), comprobado con `git stash` de los seis módulos tocados.
  Reproducción real: `--ide-compile` y `--ide-scan --ide-scan-json` sobre un
  proyecto con `app.py` y `settings.json` en cp1252 responden código 0 y
  compilan el `.pyz` (antes `UnicodeDecodeError`); la copia inyectada
  `<guion>_pmboot.py` conserva la *cookie* cp1252 y el acento del fuente.
- Verificación del ciclo de R-6f4b8a92…R-9b5f2a74 (2026-11-24):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 992 pasan, 1
  omitido, 64 subtests; `pyflakes` y `py_compile` limpios. Las 6 pruebas nuevas
  de `tests/test_unreadable_build_and_launch.py` pasan y 5 de ellas fallan con
  el código anterior (comprobado con `git stash` de los cinco módulos tocados).
  Build real `create` + `--buildthis --compiler zipapp --no-sandbox`: `.iflapp`
  de 21 archivos, `verify_iflapp() → valid: True` y `--inspect` coincide con el
  `details.xml` interno.
- Verificación del ciclo de R-4a7e2c91…R-8e2b7d64 (2026-11-24):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 986 pasan, 1
  omitido, 64 subtests; `pyflakes` y `py_compile` limpios. Las 5 pruebas nuevas
  de `tests/test_unreadable_paths.py` fallan con el código anterior (comprobado
  con `git stash` de `lib/cliHandler.py` y
  `lib/blindcubeEngine/BuildThread.py`). Reproducción real por CLI: `create` con
  `BASE_DIR` en `chmod 555`, `moonfix` sobre un proyecto `chmod 555` al que le
  falta `docs/` y `--buildthis` sobre un proyecto `chmod -R a-w` terminaban en
  `PermissionError` con traceback; ahora salen con `[ERROR]` y código 1. Build
  real `create` + `--buildthis --compiler zipapp --no-sandbox`: `.iflapp` de 20
  archivos, `verify_iflapp() → valid: True` y `--inspect` coincide con el
  `details.xml` interno.
- Cuadragésimo noveno ciclo (2026-11-25): R-6f3a9d21, R-9b4c7e52 y R-2e8f4a17
  corregidos y probados (los acentos vuelven a pasar la puerta estricta y el
  updater deja de lanzar tracebacks con metadatos remotos no canónicos o URL
  imposibles); se registra además el hallazgo Q-018 (el build del CLI no valida
  `details.xml`) como cambio de comportamiento pendiente de aprobación; no se
  prepara release.
- Verificación del cuadragésimo noveno ciclo (2026-11-25):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 1138 pasan, 1
  omitido, 64 subtests; `pyflakes` y `py_compile` limpios. 16 de las 20 pruebas
  nuevas fallan con el código anterior (comprobado con `git stash` de
  `lib/blindcubeEngine/build_validation.py` y `lib/coreUpdater/core.py`).
  Reproducción real: `validate_build_fields("jesús", "ñandú", "1.0",
  "AlphaCube")` devolvía los errores `empresa` y `nombre` (ahora `[]`);
  `_fR("Influent", "demo", "1.0 beta", "Danenone", "Influent")` lanzaba
  `ValueError: Versión inválida…` (ahora `None` + `[WARN]`); con `requests =
  None`, `_check_url_exists("https://example.invalid/Jesús.iflapp")` lanzaba
  `UnicodeEncodeError` y con un espacio o `\x00` `http.client.InvalidURL` (ahora
  `False`).
- Quincuagésimo ciclo (2026-11-25): R-7e2d9c14, R-3a8f6b25 y R-9d5c1e73
  corregidos y probados (el CLI arranca sin `requests`; la consola del editor
  informa de las comillas sin cerrar en vez de abortar el proceso; y el updater
  headless funciona sin PyQt6, avisando cuando la operación necesita ventana);
  no se prepara release.
- Verificación del quincuagésimo ciclo (2026-11-25):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 1150 pasan, 1
  omitido, 64 subtests; `pyflakes` y `py_compile` limpios. Reproducción real:
  con un `requests` que lanza `ImportError`, `--app-version` terminaba en
  `ImportError` (ahora código 0); `ConsolePanel._normalize_shell_command_list`
  con `python "sin cerrar` lanzaba `ValueError` dentro del slot (ahora
  `[ERROR] Comando no válido`); y con un paquete `PyQt6` que lanza
  `ImportError`, `updater.py --version`/`--check`/`--install --silent`
  terminaban en traceback (ahora código 0/1 con mensaje, y las rutas de GUI
  explican que necesitan PyQt6).
- Quincuagésimo primer ciclo (2026-11-25): R-2c7e5a91, R-8d4b1f63 y R-5a3e9d72
  corregidos y probados (la versión de Windows de los proyectos generados, el
  nombre visible del CLI/TUI y el lanzador `autorun`); no se prepara release.
- Verificación del quincuagésimo primer ciclo (2026-11-25):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 1161 pasan, 1
  omitido, 64 subtests; `pyflakes` y `py_compile` limpios. Las 11 pruebas nuevas
  de `tests/test_project_template_metadata.py` fallan con el código anterior
  (comprobado con `git stash` de los siete archivos tocados). Reproducción real:
  un proyecto `2.4.1` declaraba `FILEVERSION 5,15,3,0` (ahora `2,4,1,0`);
  `create --name "Demo App" --shortname demo` escribía `<name>demo</name>`
  (ahora `Demo App` en `details.xml`, README y `ProductName`); `sh autorun`
  dentro del paquete extraído respondía `/usr/bin/python3: not found` y
  `./autorun` «Permission denied» (ahora ejecuta el artefacto compilado).
- Quincuagésimo segundo ciclo (2026-11-25): R-7a5d2c94 y R-2f6c8a13 corregidos y
  probados (arranque sin PyQt6 y ruido de depuración en stderr); no se prepara
  release.
- Verificación del quincuagésimo segundo ciclo (2026-11-25):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 1168 pasan, 1
  omitido, 64 subtests; `pyflakes` y `py_compile` limpios. 6 de las 7 pruebas
  nuevas de `tests/test_cli_without_pyqt6.py` fallan con el código anterior
  (comprobado con `git stash` de los seis archivos tocados). Reproducción real:
  con un paquete `PyQt6` que lanza `ImportError`, `--app-version` abortaba con
  `NameError: name 'QPushButton' is not defined` (ahora imprime la versión y
  sale con 0); `--list-compilers`, `--list-engines`, `--list-hardening`,
  `--list-fonts`, `--ide-scan` y `create --headless` funcionan sin Qt, y la TUI
  arranca en su menú principal. `lib/application_frame_host.py` sigue
  requiriendo PyQt6, pero no lo importa ningún módulo del programa.
- Release: **no preparado**. No se generaron `flat cube` ni `blind cube` en este
  ciclo. El periodo de observación de 3 días y el requisito de 7 días sin
  reportes nuevos siguen en curso.
- Inicio del periodo de observación (3 días): 2026-11-21.
- Requisito de release sin reportes nuevos: 7 días consecutivos.
- Último reporte externo conocido: 2026-11-22, reporte manual del propietario
  en `bugs.txt` (commit `bed2e83`): versión canónica rechazada (corregido como
  R-9d4c2f18) y coreografía del splash (registrada como cambio de engine
  pendiente nº 4, sin implementar). El contador de 7 días sin reportes se
  reinicia el 2026-11-22.
- Verificación del ciclo de R-2e7c4a91…R-5c9a3e27 (2026-11-23):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 930 pasan, 1
  omitido, 64 subtests; `pyflakes` y `py_compile` limpios. Con el código
  anterior fallan 17 de las 21 pruebas nuevas de
  `tests/test_config_and_removeme_robustness.py` (comprobado con `git stash` de
  los tres archivos tocados). Reproducción real: `_config_file_path()` devolvía
  `lib/config/settings.json`; un `settings.json` con `[]` daba
  `AttributeError` al leer y `TypeError` al guardar; el `removeme.py` generado
  salía con código 1 y dejaba la app instalada ante un `install.json` con `[]`;
  y la vista previa `.mexf` sólo toleraba `OSError`/`KeyError`.
- Verificación del ciclo de R-4c7a9e13…R-2f8a4d61 (2026-11-23):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 865 pasan, 1
  omitido, 55 subtests; `pyflakes` y `py_compile` limpios. 13 de las 14 pruebas
  nuevas de `tests/test_unreadable_paths.py` fallan con el código anterior
  (comprobado con `git stash` de los 8 archivos tocados). Reproducción real en
  Python 3.13: `--inspect-extract <archivo>`, `--list-asksome` con raíz
  `chmod 000`, `compile` con `BASE_DIR` `chmod 000`, `--buildthis`/`--ide-run`/
  `--shell-info`/`--install-asksome` sobre rutas sin permiso y las dos acciones
  de GUI sobre una carpeta ilegible terminaban en `PermissionError` con
  traceback; ahora responden con `[ERROR] …`, diálogo o «sin artefactos», con
  código 1 (o 0 cuando el resultado es una lista vacía).
- Verificación del ciclo de R-6d2f8a41 (2026-11-22):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 851 pasan, 1
  omitido, 55 subtests; `pyflakes` y `py_compile` limpios. Con el código
  anterior, `--compile-mexf` sobre un proyecto con `details.xml`, `.mexf/main.mexf`
  o el directorio `.mexf/` sin permisos terminaba en `PermissionError` con
  traceback; ahora responde `[ERROR] Compilación .mexf fallida: …` y código 1.
  Las 5 pruebas nuevas fallan con el código anterior (comprobado con
  `git stash` de `lib/mexf_parser.py`, `lib/mexf_compiler.py` y
  `lib/cliHandler.py`). Un proyecto legible sigue generando el `.asksome`
  firmado (`--compile-mexf` → `[OK] Artefacto .asksome generado`, código 0).
- Verificación del ciclo de R-7f2b9c63 (2026-11-22):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 839 pasan, 1
  omitido, 55 subtests; `pyflakes` y `py_compile` limpios. Un `.run` con el
  bloque base64 alterado terminaba en `UnicodeDecodeError`/`JSONDecodeError`
  con traceback; ahora responde `Cabecera .iflapp truncada.`/`Cabecera .iflapp
  corrupta: …` y código 1. Los 4 casos nuevos fallan con el código anterior
  (comprobado con `git stash` de `dropper.py`). Un dropper válido sigue
  ejecutando la app (`Hola desde demo!`, código 0).
- Verificación del ciclo de R-2c7e9b41 y R-5b3d8f27 (2026-11-22):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 835 pasan, 1
  omitido, 55 subtests; `pyflakes` y `py_compile` limpios. Con el código
  anterior, `--buildthis <proyecto> --output /tmp/blocker/out` (archivo normal
  en el camino) termina en `FileNotFoundError`/`NotADirectoryError` con
  traceback; ahora responde `[ERROR] No se pudo preparar la carpeta de salida
  …` y código 1. Un proyecto con `<publisher>Jesús</publisher>` hacía que la
  QThread del build muriera sin emitir `error`; ahora
  `BuildThread.run()` emite `Metadatos de proyecto no válidos: Publisher
  inválido…` y `FlangCompiler.run()` devuelve `None` sin excepción (3 de los 6
  casos nuevos fallan con el código anterior, comprobado con `git stash` de
  `BuildThread.py`).
- Verificación del ciclo de R-6c2a8f14 y R-8b3d1e57 (2026-11-22):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 829 pasan, 1
  omitido, 55 subtests; `pyflakes` y `py_compile` limpios. El subtest de
  `settings.json` no-objeto falla con el código anterior (`AttributeError:
  'list' object has no attribute 'get'`) y la prueba de la raíz de instalación
  falla con `FileExistsError`; ambas pasan con `b656928`. Reproducción real:
  `--install-asksome demo.asksome --install-root /tmp/blocked-root` (archivo
  normal) responde `[ERROR] Instalación .asksome fallida: No se pudo preparar
  la raíz de instalación …` con código 1, sin traceback.
- Verificación del ciclo de R-9d4c2f18 (2026-11-22):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 827 pasan, 1
  omitido, 51 subtests; `pyflakes` y `py_compile` limpios; los 4 casos de
  versión canónica con timestamp fallan con el código anterior (comprobado con
  `git stash` de `build_validation.py`). Reproducción: `v1.0-26.11-22.00`
  bloqueaba la compilación con «Versión inválida»; ahora no produce errores y
  se normaliza a `1.0` para el nombre del artefacto.
- Verificación del ciclo de R-9b4e7a52, R-2f7c8d31, R-6a1d3c94 y R-8e5b2f17
  (2026-11-22): `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 788
  pasan, 1 omitido, 39 subtests; `pyflakes` y `py_compile` limpios; los 16 casos
  nuevos fallan con el código anterior (comprobado con `git stash` de los
  módulos corregidos). `--compile-mexf` y `--debug-mexf` con `shortcuts: 5` o
  `environments: [A, B]` terminan en `[ERROR]` legible y código 1; un `.mexf`
  binario ya no lanza traceback; `install_plan()`/`uninstall_plan()` con
  `id: "../../evil/demo"` mantienen todas las rutas dentro de `base_dir` y no
  borran archivos externos; `python -m lib.native_shell --info` sin argumento
  devuelve uso (código 2) y con archivo desconocido `[ERROR]` (código 1).
- Aprobaciones (2026-11-23, vigésimo quinto ciclo): el propietario marcó
  `[x] SÍ` en Q-001, Q-002, Q-003, Q-005, Q-006, Q-009 y Q-010 (commit
  `0ac5457`, autoría verificada con la API de GitHub). Se aplicaron Q-001
  (telemetría opcional), Q-002 (acentos) y Q-003 (capitalización del
  publisher). Q-005/Q-006/Q-009/Q-010 ya estaban implementados y quedan
  verificados. Q-004 se reenvía para aclaración; Q-007 sigue sin aprobar y
  Q-008 se repite porque su respuesta estaba partida por un conflicto de merge.
- Verificación del vigésimo quinto ciclo (2026-11-23):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 892 pasan, 1
  omitido, 64 subtests; `pyflakes` y `py_compile` limpios.
- Verificación del vigésimo sexto ciclo (2026-11-23):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 909 pasan, 1
  omitido, 64 subtests; `pyflakes` y `py_compile` limpios. Las 13 pruebas
  nuevas de `tests/test_settings_save_guards.py` fallan con el código anterior
  (comprobado con `git stash` de `packagemaker.py`) y la ejecución termina en
  `Fatal Python error: Aborted`, que es exactamente el cierre que sufría la
  aplicación. Medición real offscreen con la ventana construida (348 widgets):
  guardar sólo una ruta pasó de 0,20 s a 0,002 s; un cambio de densidad o de
  modo de presentación repinta el tema una vez (0,10 s) en lugar de dos; un
  cambio de idioma retraduce en 0,006 s; y la elección de FlatCube sobrevive al
  guardado.
- Fuera del repositorio: el propietario pidió añadir el ciclo de recolección de
  mejoras (lunes recoger, viernes probar, sábado revisión visual, domingo
  release) a su automatización «Updater/Update». Esa automatización no vive en
  este repositorio, así que no se puede modificar desde aquí; queda anotado
  para que él lo configure en la plataforma de automatizaciones.
- Verificación del ciclo de R-4f9b2c81, R-7a3d5e62 y R-2b9e4f73 (2026-11-22):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 819 pasan, 1
  omitido, 51 subtests; `pyflakes` y `py_compile` limpios; los 6 casos nuevos
  fallan con el código anterior (comprobado con `git stash` de
  `asksome_installer.py` y `mexf_compiler.py`). Reproducción real: un `.asksome`
  con `id: ".."` borró el padre de la raíz de instalación antes del arreglo;
  ahora se instala en `asksome.app` y el marcador externo sobrevive.
  `--uninstall-asksome "../victim"` y `--build-removeme "../victim"` responden
  `[ERROR] Identificador de app inválido` con código 1 y no tocan el directorio
  externo. `--compile-mexf PROYECTO --mexf-output /tmp` responde `[ERROR]
  Compilación .mexf fallida: … Is a directory` con código 1 (antes traceback).
- Verificación del ciclo de R-3b8e5c71, R-7c4d2a96 y R-1d9f6b34 (2026-11-22):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 809 pasan, 1
  omitido, 51 subtests; `pyflakes` y `py_compile` limpios; los 5 casos nuevos
  fallan con el código anterior (comprobado con `git stash` de los tres
  módulos corregidos). `--uninstall-asksome` con `"shortcuts": 5` en
  `install.json` elimina la instalación sin traceback; un `.blindkpkg` y un
  `.iflapp` con `salt`/`nonce`/`mac` mal tipados devuelven
  `BlindCubeError`/`IflappError`; build real `create` +
  `--buildthis --compiler zipapp --no-sandbox --harden integrity` genera un
  `.iflapp` válido (21 archivos) que `--inspect-json` lee.
- Verificación del ciclo de R-7e3a9c14, R-4b8d2f61 y R-9c5f1e28 (2026-11-22):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 547 pasan, 1
  omitido, 39 subtests; `pyflakes` y `py_compile` limpios; los 6 casos nuevos
  fallan con el código anterior. Instalación real de un `.asksome` en
  `/tmp/pm e2e/My Installed Apps` con accesos en `My Shortcuts` genera un
  `.desktop` con `Exec="…" "…"` citado (antes la ruta con espacios quedaba sin
  comillas); `--build-removeme` sobre un `install.json` corrupto termina con
  `[ERROR]` y código 1 sin traceback; `--shell-plan` sobre un `.mexf` legacy
  con `extensions`/`shell_commands`/`context_menus` de tipo inesperado
  funciona sin traceback.
- Verificación del ciclo de R-3a7c5e18, R-9f2b64d1 y R-6e04c8ab (2026-11-21):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 474 pasan, 2
  omitidos; `pyflakes` y `py_compile` limpios; las cuatro acciones JSON
  (`--inspect-json`, `--shell-plan-json`, `--shell-info-json`,
  `--ide-scan-json`) emiten JSON parseable sin `leviathan_ui`, incluso con
  `--inspect-extract` y `--shell-preview`; `moonfix` con `details.xml`
  truncado y stdout en `cp1252` avisa en stderr y repara sin traceback; build
  real con `--compiler zipapp` genera el `.iflapp` y `--inspect` lo lee.
- Verificación del ciclo de R-7d5b91c4 (2026-11-21):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 477 pasan, 2
  omitidos; `pyflakes` y `py_compile` limpios; `create` + `moonfix` reales
  conservan el sufijo `26.11-10.07` tanto en la carpeta como en
  `<version>` de `details.xml`; build real con `--compiler zipapp
  --harden integrity` genera un `.iflapp` válido e `--inspect-json` lo lee.
- Verificación del ciclo de R-3f9a2c71 (2026-11-21):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 479 pasan, 1
  omitido (la dependencia opcional `leviathan_ui` está instalada en este
  entorno); `pyflakes` y `py_compile` limpios; build real
  `--compiler zipapp --no-sandbox --dropper` genera `.iflapp` y `.run`, y el
  `.run` regenerado con el stub corregido ejecuta `demo.pyz` e imprime
  `Hola desde demo!` (antes lanzaba `updater.py` y no terminaba). La prueba
  nueva falla con el código anterior (`wrong-entrypoint`).
- Verificación del ciclo de R-7b1d4e92 (2026-11-21):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 484 pasan, 1
  omitido; `pyflakes` y `py_compile` limpios; `--inspect-json` sobre una
  cabecera cortada, un JSON `null` o una sección fuera del archivo termina con
  código 1 y un `IflappError` legible (antes: código 0 con cabecera vacía o
  `struct.error`/`AttributeError`/`ValueError`).
- Verificación del ciclo de R-8a4f1c6d (2026-11-21):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 491 pasan, 1
  omitido; `pyflakes` y `py_compile` limpios; `--inspect-json` sobre cabeceras
  con `manifest` no lista, `payload`/`sections` no objeto, metadatos no
  numéricos u offset negativo termina con código 1 y un `IflappError` legible
  (antes: traceback `TypeError`/`AttributeError`/`ValueError` u `OSError`
  críptico); `--inspect-extract` ya no rompe con secciones mal tipadas. Build
  real `--compiler zipapp --no-sandbox` genera el `.iflapp`, `--inspect-json`
  lo lee, `--inspect-extract` exporta icono y `details.xml`, y
  `verify_iflapp()` devuelve `valid: True`.
- Verificación del ciclo de R-1c93e4b7, R-4d7b2e91, R-6b1f8d20, R-9e2a5c73 y
  R-2a7f6b41 (2026-11-21): `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`
  → 509 pasan, 1 omitido, 35 subtests; `pyflakes`, `py_compile` y `ruff`
  (`F821/F822/F823/F811/F841/B006/B008/B017/B904/E722`) limpios; build real
  `create` + `--buildthis --compiler zipapp --no-sandbox --harden integrity`
  genera un `.iflapp` válido (`verify_iflapp() → valid: True`), `--inspect`
  coincide ahora con el `details.xml` interno (`Plataforma: Danenone`) y
  `--app-version` informa `v3.2.7-26.05-20.13` desde `details.xml`.
- Verificación del ciclo de R-6f2b9d31 y R-8c4e1a72 (2026-11-21):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 521 pasan, 1
  omitido, 35 subtests; `pyflakes` y `py_compile` limpios; los 12 casos nuevos
  fallan con el código anterior (el de ofuscación por `SyntaxError` y los de
  motor por `struct.error`/`BadZipFile`). Build real
  `create` + `--buildthis --compiler zipapp --no-sandbox --harden obfuscate`
  genera un `.iflapp` válido (`verify_iflapp() → valid: True`), el `updater.py`
  empaquetado compila con `py_compile` y el `.pyz` del proyecto imprime
  `Hola desde demoobf!`; la fuente del proyecto no se modifica. Además,
  `obfuscate_strings()` sobre una copia del `updater.py` del repo (54
  literales) produce un archivo compilable.
- Verificación del ciclo de R-1f4a7c92, R-2b6d8e13 y R-3c9e1a57 (2026-11-21):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 541 pasan, 1
  omitido, 39 subtests; `pyflakes` y `py_compile` limpios; los 20 casos nuevos
  fallan con el código anterior. Con `data/pm.data` = `[]`, `--app-version` y
  `--list-compilers` arrancan (antes `TypeError`); `--compile-mexf` +
  `--shell-info-json` + `--install-asksome`/`--uninstall-asksome` reales
  funcionan sobre un `.asksome` firmado; una cabecera `[]`, una truncada o con
  `metadata` no objeto termina en `AsksomeError` legible (antes
  `AttributeError`/`TypeError`) y una entrada `C:/...`/`C:...` se rechaza.
- Verificación del ciclo de R-4e7c2b91 y R-9a3d6f20 (2026-11-22):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 799 pasan, 1
  omitido, 39 subtests; `pyflakes` y `py_compile` limpios; 7 de las 11 pruebas
  nuevas fallan con el código anterior (comprobado con `git stash` de los cinco
  módulos). Build real `create` + `--buildthis --compiler zipapp --no-sandbox
  --harden integrity` genera un `.iflapp` válido (`verify_iflapp() →
  valid: True`, 21 archivos) e `--inspect-json` lo lee.
- Verificación del ciclo de R-7f3a9c21, R-2c8e5d14 y R-5a1f8e63 (2026-11-22):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 804 pasan, 1
  omitido, 43 subtests; `pyflakes` y `py_compile` limpios; las 6 pruebas nuevas
  fallan con el código anterior (comprobado con `git stash` de
  `lib/iflapp_ide.py` y `lib/cliHandler.py`). `--ide-scan --ide-scan-json` con
  `{"build": []}` emite JSON parseable (antes `AttributeError`);
  `--ide-compile /tmp/no-existe` responde `[ERROR]` y código 1 (antes
  traceback); `debug_script()` sobre un guion con `1/0` devuelve
  `DebugOutcome(error=…)` (antes `ZeroDivisionError`).
- Verificación del ciclo de R-4e8b2d17 (2026-11-22):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 846 pasan, 1
  omitido, 55 subtests; `pyflakes` y `py_compile` limpios; las 4 pruebas nuevas
  fallan con el código anterior (comprobado con `git stash` de
  `lib/cliHandler.py` y `lib/native_shell.py`). `--shell-info` sobre un
  `.iflapp` con permisos `000` responde `[ERROR] … Permission denied` y código
  1 (antes `PermissionError` con traceback); `--shell-info-json` deja stdout
  vacío y el error en stderr; `--shell-preview` sobre un archivo normal responde
  `[ERROR] No se pudo exportar la vista previa: … File exists` sin traceback.
- Verificación del vigésimo noveno ciclo (2026-11-23):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 948 pasan, 1
  omitido, 64 subtests; `pyflakes` y `py_compile` limpios. Con el código
  anterior fallan 5 de las 6 pruebas nuevas de
  `tests/test_readonly_data_dir_robustness.py` (comprobado con `git stash` de
  `lib/python_portable_manager.py`, `lib/pm_dashboard.py` y `pmCodeEditor.py`).
  Reproducción real: `PythonPortableManager(base_dir=<carpeta no escribible>)`
  lanzaba `PermissionError` al crear `packages`; apuntar `EDITOR_CONFIG_PATH`
  bajo un archivo lanzaba `NotADirectoryError` en `save_config()` y en
  `_save_editor_config()`.
- Verificación del trigésimo ciclo (2026-11-23):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 955 pasan, 1
  omitido, 64 subtests; `pyflakes` y `py_compile` limpios. Los 7 casos de
  `tests/test_tui_unreadable_paths.py` fallan con el código anterior
  (comprobado con `git stash` de `lib/tui.py`). Reproducción real: con
  `chmod 000` sobre el proyecto, `_show_details_xml()`, `_screen_build()` y
  `_screen_moonfix()` lanzaban `PermissionError` con traceback; ahora muestran
  «details.xml no encontrado» o «ruta no válida».
- Verificación del trigésimo primer ciclo (2026-11-23):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 964 pasan, 1
  omitido, 64 subtests; `pyflakes` y `py_compile` limpios. Con el código
  anterior fallan 7 de los 9 casos nuevos (comprobado con `git stash` de los
  cinco módulos tocados): arranque con `data/` o `config/` no creable/legible,
  asistente de nuevo proyecto con base `chmod 000`, guion ilegible en el IDE,
  `ProjectConfig` sobre base inaccesible y salida de Termux sin almacenamiento.
- Verificación del trigésimo segundo ciclo (2026-11-23):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 967 pasan, 1
  omitido, 64 subtests; `pyflakes` y `py_compile` limpios. Los 3 casos nuevos
  de `tests/test_unreadable_config_paths.py` fallan con el código anterior
  (comprobado con `git stash` de `lib/session_cache.py`,
  `lib/blindcubeEngine/BuildThread.py` y `lib/.walkcube/editorDetector.py`).
  Reproducción real: `--buildthis` sobre un proyecto con `config/` `chmod 000`
  terminaba en `PermissionError` con traceback; ahora responde `[ERROR] No se
  pudo leer config/settings.json: …` y código 1. Con `data/` ilegible,
  `session_cache.load_session()` devuelve `None`; con `config/` de la
  aplicación ilegible, `get_default_editor()` devuelve `None` y
  `save_default_editor()` no lanza.
- Verificación del cuadragésimo primer ciclo (2026-11-24):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 1036 pasan, 1
  omitido, 64 subtests; `pyflakes` y `py_compile` limpios. Con el código
  anterior fallan 2 de las 3 pruebas nuevas de `tests/test_mexf_asksome.py` y 6
  de las 9 de `tests/test_i18n_translate_robustness.py` (comprobado con
  `git stash` de `lib/mexf_parser.py` y `lib/i18n.py`). Reproducción real:
  `--compile-mexf`, `--shell-plan` y `--debug-mexf` sobre un `.mexf` YAML con
  `extensions:` mostraban `JSONDecodeError` con traceback; ahora responden
  `[ERROR] … Formato .mexf desconocido` y código 1.
- Verificación del cuadragésimo segundo ciclo (2026-11-24):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 1043 pasan, 1
  omitido, 64 subtests; `pyflakes` y `py_compile` limpios. Las 7 pruebas nuevas
  fallan con el código anterior (comprobado con `git stash` de
  `lib/mexf_parser.py` y `lib/mexf_debugger.py`). Reproducción real:
  `--debug-mexf --debug-run` con un `executable` que contiene `\u0000` mostraba
  `ValueError: embedded null byte`; ahora informa `[ failed] … 126`. Un
  `.mexf` con `released: 2024-01-01` abortaba `--compile-mexf` con
  `TypeError: Object of type date is not JSON serializable`; ahora genera el
  `.asksome` y un alias recursivo responde
  `[ERROR] … referencia circular`.
- Verificación del cuadragésimo quinto ciclo (2026-11-24):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 1086 pasan, 1
  omitido, 64 subtests; `pyflakes` y `py_compile` limpios. Las 7 pruebas nuevas
  fallan con el código anterior (comprobado con `git stash` de
  `lib/iflapp_ide.py`, `lib/blindcubeEngine/hardware_sandbox.py` y
  `lib/blindcubeEngine/asksome_installer.py`). Reproducción real: con
  `chmod 000` sobre `details.xml`, `--ide-scan` respondía
  `[ERROR] [Errno 13] Permission denied` sin datos (ahora lista `demo.py`);
  `HardwareSandbox().run()` con un *workspace* `chmod 000` propagaba
  `PermissionError` (ahora devuelve 126); el `removeme.py` generado con un
  acceso directo bloqueado mostraba `Traceback ... PermissionError` (ahora
  imprime `omitido: …` y purga la instalación), y con la carpeta de instalación
  de solo lectura responde `error al desinstalar: …` con código 1.
- Release: **no preparado**. No se generaron `flat cube` ni `blind cube` en este
  ciclo. El periodo de observación de 3 días y el requisito de 7 días sin
  reportes nuevos siguen en curso.
- Cuadragésimo séptimo ciclo (2026-11-25): R-2d5b8f41, R-9f3c1a72 y
  R-6b8e4d25 corregidos y probados (updater silencioso veraz, desinstalación de
  Python portable y nombre canónico en el TUI); no se prepara release.
- Verificación del cuadragésimo sexto ciclo (2026-11-25):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 1096 pasan, 1
  omitido, 64 subtests; `pyflakes` y `py_compile` limpios. Las 7 pruebas nuevas
  fallan con el código anterior (comprobado con `git stash` de `lib/i18n.py` y
  `lib/blindcubeEngine/compilers.py`). Reproducción real: con un cuerpo de
  respuesta en latin-1, `tr()` lanzaba `UnicodeDecodeError` (ahora devuelve el
  texto original); sin red, cuatro cadenas sin traducir hacían cuatro intentos
  de red (ahora uno por minuto y por idioma); un `main.py` en cp1252 no
  detectaba `main` (ahora el `.pyz` ejecuta `main`).
- Cuadragésimo octavo ciclo (2026-11-25): R-4f7a2c91, R-8b2d4e17 y R-5a9c3e72
  corregidos y probados (aviso de sobrescritura del asistente, iconos SVG y
  aislamiento del almacén en la suite); no se prepara release.
- Verificación del cuadragésimo octavo ciclo (2026-11-25):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 1118 pasan, 1
  omitido, 64 subtests; `pyflakes` y `py_compile` limpios. 10 de las 11 pruebas
  nuevas fallan con el código anterior (comprobado restaurando
  `packagemaker.py`, `lib/iconManager.py` y `tests/conftest.py` con
  `git checkout`). Reproducción real: con `IconManager` el icono de 40 px
  devolvía `None` (ahora `QPixmap` 40×40 no nulo); un `data/pm.data` centinela
  se conservaba intacto tras la suite completa; la GUI construye sus 5 páginas
  y el diálogo «Abrir con» sin errores.
- Quincuagésimo tercer ciclo (2026-11-25): R-9c7e4a21, R-4b8f2d63 y
  R-2e6d9b14 corregidos y probados (la clave `build_log.folder_locked` vuelve a
  existir en español e inglés; el framework vendorizado carga sin Pillow y los
  iconos avisan en vez de deshabilitar la interfaz; la notificación de error ya
  no depende de `pyperclip`); no se prepara release.
- Verificación del quincuagésimo tercer ciclo (2026-11-25):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 1172 pasan, 1
  omitido, 64 subtests; `pyflakes` y `py_compile` limpios. Las 4 pruebas nuevas
  (i18n de origen, framework sin Pillow y dos del portapapeles) fallan con el
  código anterior; además, la auditoría de i18n ampliada al recorrer los
  subpaquetes del motor detecta la clave ausente. Reproducción real:
  `tr('build_log.folder_locked')` devolvía el identificador crudo; con un `PIL`
  que lanza `ImportError`, `from lib.leviathan_ui import WipeWindow` terminaba
  en `ModuleNotFoundError`; sin `pyperclip`, `error_handler()` lanzaba
  `ModuleNotFoundError`.

- Quincuagésimo tercer ciclo — reportes nuevos (2026-11-25): el commit del
  propietario `bba72d6` añadió 8 reportes (R-8a3f1c72…R-3c8e4b72) y aprobó
  Q-004 (opción A), Q-007, Q-008, Q-011, Q-012, Q-013 y Q-014. Los 8 reportes
  quedan en la cola (5 bugs y 3 mejoras/UI) y **ninguno se marca como resuelto**.
  El periodo de observación de 7 días sin reportes se reinicia en esta fecha;
  no se prepara release.
- Quincuagésimo cuarto ciclo (2026-11-25): R-6b2f8d43 corregido (la copia y la
  limpieza del paquete reintentan ante bloqueos; pendiente de verificación en
  Windows) y R-9e5c3d84 resuelto (estados de los radios). De los 8 reportes del
  commit `bba72d6` siguen abiertos 5 (R-4d9e2b61, R-7c4a1e95, R-2f8b6a31,
  R-5a7d2f16 y R-3c8e4b72), además de R-4f8a2c60 y R-6a1f8c23. No se prepara
  release.
- Limpieza de cola (2026-11-25): se retiraron de este archivo las **156
  entradas resueltas** (conservadas en `docs/bugs_resueltos.md` y detalladas en
  `CHANGELOG.md`) para dejar solo lo abierto, como pidió el propietario
  («ve eliminando los bugs reportados que ya son resueltos y no se repiten
  mas»). Quedan **7 entradas**. En este mismo round se resolvió R-8a3f1c72
  (traducción en vivo: de 72 textos sin traducir a 16, todos ellos marcas,
  versión, licencia, autor y valores crudos) y se retiró también a
  `docs/bugs_resueltos.md`.
- Verificación del quincuagésimo cuarto ciclo (2026-11-25):
  `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q` → 1178 pasan, 1
  omitido, 64 subtests; `pyflakes` y `py_compile` limpios. Las 5 pruebas nuevas
  de bloqueo de `tests/test_engine_isolation.py` fallan con el código anterior
  (comprobado con `git stash` de `lib/file_ops.py` y
  `lib/blindcubeEngine/BuildThread.py`), y la prueba de los radios falla con el
  `qradiobutton.qss` anterior. Build real `create_project_from_templates` +
  `FlangCompiler.run()` (zipapp): `.iflapp` de 59 KB con `verify_iflapp()` →
  `valid: True`, ejercitando la copia del paquete de extremo a extremo.
- Quincuagésimo sexto ciclo (2026-11-25, commit `1655007`): R-9b3e7a41
  (tabla del entorno traducida, issue #12), R-1f6c9d38 (descripción de página
  bajo el título de la barra de acciones, issue #11), R-7d2a5b84 (barra de
  actividad marquee) y R-4b8f1e27 (sin PyYAML la ventana no abría)
  corregidos y probados; 1292 pasan, 1 omitido, 64 subtests; no se prepara
  release.
- Quincuagésimo séptimo ciclo (2026-11-25): verificación de lo anterior sin
  cambios de código. R-9b3e7a41, R-1f6c9d38, R-7d2a5b84 y R-4b8f1e27 se
  retiran de la cola (probados, en `main`, registrados en `CHANGELOG.md` y en
  `docs/bugs_resueltos.md`, sin reaparición en la suite). Issue #12 cerrado;
  issues #11 y #10 permanecen abiertos (el primero por los cambios de
  engine/mejoras Q-021…Q-026, el segundo por la verificación visual en
  Windows). Suite: 1292 pasan, 1 omitido, 64 subtests; `pyflakes` y
  `py_compile` limpios. No se prepara release: el periodo de observación sigue
  abierto y no han pasado 7 días sin reportes nuevos.
- Quincuagésimo octavo ciclo (2026-11-26): R-4c1a9e72 corregido y probado
  (claves planas sobrantes en `lang/` y filtro de claves canónicas en
  `live_i18n`); 1297 pasan, 1 omitido, 64 subtests; `pyflakes` y `py_compile`
  limpios. Build real de extremo a extremo verificado (`create` → `--buildthis
  --compiler zipapp --harden integrity` → `--inspect` → `verify_iflapp`:
  `valid`). Sin respuestas nuevas del propietario en `CONFIRM.MD`, así que
  sigue bloqueado todo cambio de engine (F-001…F-006 y Q-015…Q-026). No se
  prepara release: hay bugs abiertos de prioridad alta.
- Quincuagésimo noveno ciclo (2026-11-26): aparecen los issues **#13** («Bug de
  codigo») y **#14** («Tarjetas y problema de interfaz»). Se corrige
  **R-4e7a1d92** (Configuración con una sola barra de acciones y retroceso con
  nombre; 11 pruebas nuevas en `tests/test_settings_navigation_bar.py`, todas
  fallan con el código anterior) y se deja en observación. El resto del issue
  #14 y la duración mínima del splash del issue #13 quedan como preguntas
  **Q-027…Q-031** en `CONFIRM.MD`; sin aprobación no se toca el engine.
  Verificación: 1308 pasan, 1 omitido, 64 subtests; `pyflakes` y `py_compile`
  limpios. No se prepara release.
- Sexagésimo ciclo (2026-11-26, push `73dcdcd`): el propietario respondió en
  `CONFIRM.MD` y aprobó **Q-015, Q-017, Q-018, Q-019, Q-020 y Q-021…Q-031**,
  más las confirmaciones finales **F-001, F-002, F-004, F-005 y F-006**, con
  instrucciones adicionales en Q-019 (interruptor **Red**), Q-023 (login por la
  rama `render`), Q-028 (con compatibilidad) y Q-031 (sandbox de DLL y
  restricciones sobre credenciales). **Q-016** quedó escrita como `[B] SÍ`, que
  no es una casilla válida del canal: no se aplica y se vuelve a preguntar. Se
  aplica **R-4f8a2c60** (Q-008/**F-003**): el splash pasa a ser una ventana de
  nivel superior pintada antes de la ventana principal, con `destroy()` al
  cerrar y el mismo arreglo en `updater.py`; queda en observación a la espera
  de la verificación visual en Windows. El resto de aprobaciones (F-001, F-002,
  F-004…F-006 y Q-015, Q-017…Q-031) siguen pendientes de implementación y no se
  mezclan con este arreglo. Verificación: 1317 pasan, 1 omitido, 64 subtests; `pyflakes` y `py_compile`
  limpios; arranque real sin los avisos `must be a top level window`. No se
  prepara release: siguen abiertos bugs de prioridad alta.

- Sexagésimo primer ciclo (2026-11-26, push `71e50f7`): el push sólo toca
  `CONFIRM.MD` y marca **Q-016** como `[X, la B] SÍ` (opción B). Autoría
  verificada (`JesusQuijada34`, `git log -1` y la API de GitHub). Se aplica
  **Q-016**: `create` acepta `--force`, rechaza con `[ERROR] El proyecto ya
  existe` y código 1 cuando la carpeta canónica existe y avisa con `[WARN]` al
  sobrescribir (R-6d2a8f19). Seis pruebas nuevas en
  `tests/test_maintenance_cli_regressions.py` (`CreateOverwriteGuardTests`).
  Limpieza pedida en el issue #15: se retiran de la cola R-4c1a9e72 (ciclo 58) y
  R-4e7a1d92 (ciclo 59), ya resueltas y sin reaparición, archivadas en
  `docs/bugs_resueltos.md`. Los issues **#15** y **#16** (ventanas vacías y
  splash UWP) se atienden con una respuesta en cada uno: el arreglo del splash
  de nivel superior ya está en `main` y la petición de splash dentro de la
  ventana queda como **Q-032**, sin tocar el engine hasta que se apruebe. No se
  prepara release: siguen abiertos bugs de prioridad alta y 21 aprobaciones de
  engine pendientes de implementación.

- Sexagésimo tercer ciclo (2026-11-26): sin respuestas nuevas del propietario
  en `CONFIRM.MD` (sigue sólo **Q-032** pendiente). Se aplica **Q-015**
  (R-7e3a9c25): `_update_from_iflapp(silent=True)` descarga el `.iflapp`, lo
  instala con `install_iflapp(..., silent=True)` en el directorio actual,
  devuelve el resultado real y borra el temporal, sin crear `QApplication` ni
  `ModernUpdaterWindow`. `tests/test_updater_silent_iflapp_update.py` (5 casos;
  los 4 primeros fallan con el código anterior). Se retira de la cola y se
  archiva en `docs/bugs_resueltos.md`. Verificación: 1332 pasan, 1 omitido, 64
  subtests; `pyflakes` y `py_compile` limpios. No se prepara release: quedan
  bugs de prioridad alta y 20 aprobaciones pendientes de implementación.

- Sexagésimo cuarto ciclo (2026-11-26): sin respuestas nuevas en `CONFIRM.MD`
  (sigue sólo **Q-032** pendiente). Se aplica la parte de arrastre de
  **Q-011/F-004** y se corrige **R-6a1f8c23**: el puente ya no llama a
  `start_system_move()` sobre una ventana maximizada. Un clic suelto no la
  toca; al superar 4 px de arrastre se restaura a su tamaño normal bajo el
  cursor y se inicia el movimiento, con respaldo de arrastre manual cuando el
  sistema no ofrece `startSystemMove`. `tests/test_window_manager_bridge.py`
  gana `MaximizedDragTests` (7 casos). La ficha sale de la cola (15
  pendientes) y queda en observación hasta la verificación visual en Windows.
  Verificación: 1340 pasan, 1 omitido, 64 subtests; `pyflakes` y `py_compile`
  limpios. No se prepara release: quedan bugs de prioridad alta y 19
  aprobaciones pendientes de implementación.

- Sexagésimo quinto ciclo (2026-11-26): sin respuestas nuevas en `CONFIRM.MD`
  (sigue sólo **Q-032** pendiente). Se aplica la parte de gestos de
  **Q-011/F-004** y se corrige **R-2f8b6a31**: el filtro de la titlebar contaba
  mal porque Qt entrega el triple clic como pulsación, doble clic y pulsación y
  el doble clic reiniciaba la racha, así que nunca se alcanzaba el tercer
  gesto; ahora el doble clic cuenta como segundo gesto y sigue maximizando o
  restaurando, y el tercero entra en pantalla completa, que además maximiza la
  ventana al entrar (`_ensure_maximized`). El puente ignora el doble clic en
  modo inmersivo para no dejar una ventana sin barra de título.
  `TestTitleBarGestureLimit` (3 casos) e `ImmersiveDoubleClickTests` (2 casos);
  los tres que describen el fallo fallan con el código anterior. A petición del
  propietario en el issue #15 se compactó `bugs.md` (38 KB → 12 KB) y se archivó
  lo resuelto. Verificación: 1345 pasan, 1 omitido, 64 subtests; `pyflakes` y
  `py_compile` limpios. No se prepara release: quedan bugs de prioridad alta y
  19 aprobaciones pendientes de implementación.

- Sexagésimo sexto ciclo (2026-11-26): sin respuestas nuevas en `CONFIRM.MD`
  (sigue sólo **Q-032** pendiente). Se corrige **R-8d3f6a21**, la parte
  reproducible de R-4d9e2b61 («hay errores al compilar con Nuitka»): con
  Nuitka 4.4 se reprodujeron tres defectos del backend — las opciones
  `--output-dir`/`--output-filename` se emitían separadas por espacio y Nuitka
  exige `=`, se pedía la familia de plugins Qt `styles` que la instalación no
  tiene (aborta con FATAL) y la importación de `nuitka.MainControl` lanzaba
  `AssertionError` fuera del `try`, escapando de `compile_to_exe` en lugar de
  degradar al subproceso documentado. Además la versión se leía de símbolos
  retirados en 4.x y salía «desconocida». Ahora las opciones van con `=`, sólo
  se pide `sensible`, el plugin `pyqt6` se activa sólo si el binding existe, la
  importación está protegida con degradación a `python -m nuitka` y la versión
  sale de `nuitka.Version`. `tests/test_nuitka_backend_arguments.py` (6 casos;
  los cinco que describen el fallo fallan con el código anterior) y
  comprobación real: `--standalone --onefile` produce un binario que ejecuta y
  `--list-compilers` muestra 4.4. Verificación: 1351 pasan, 1 omitido, 64
  subtests; `pyflakes` y `py_compile` limpios. R-4d9e2b61 queda abierto sólo por
  el entorno aislado de Q-019. No se prepara release: quedan bugs de prioridad
  alta y 19 aprobaciones pendientes de implementación.

- Sexagésimo séptimo ciclo (2026-11-26): sin respuestas nuevas en
  `CONFIRM.MD` (sigue sólo **Q-032** pendiente). Se corrige **R-7d4b2c95**, la
  mitad reproducible de R-7c4a1e95: maximizar o restaurar llamaba a
  `apply_theme`, que reinstala la hoja global de la aplicación y re-pule todos
  los widgets (185 ms en `app.setStyleSheet`, 269 ms en `apply_theme`, 274 ms
  por gesto, medidos en offscreen). El gesto ahora refresca sólo el radio de las
  esquinas (~59 ms) mediante `_refresh_window_corners()`, y
  `lib/fluent_theme.apply_global_stylesheet()` no reinstala una hoja idéntica
  (ahorra ~185 ms al cambiar de modo de visualización). `tests/
  test_maximize_without_theme_reapply.py` describe el fallo (con el código
  anterior el gesto hacía 1 llamada a `setStyleSheet`) y el caso de caché vive
  en `tests/test_design_system_phase3.py`. Verificación: 1354 pasan, 1 omitido,
  64 subtests; `pyflakes` y `py_compile` limpios. R-7c4a1e95 sigue abierto por
  el guardado en segundo plano (Q-012). No se prepara release: quedan bugs de
  prioridad alta y 19 aprobaciones pendientes de implementación.

- Sexagésimo octavo ciclo (2026-11-27): sin respuestas nuevas en `CONFIRM.MD`
  (sigue sólo **Q-032** pendiente). Se corrige **R-3e7d1c58** (Q-004/F-001,
  opción A): `compile-only` compilaba un único `.py` y dejaba el fuente en el
  paquete. Ahora `compile_to_bytecode(..., remove_source=True)` retira el `.py`
  compilado, `apply_all()` compila todos los `.py` del árbol salvo el
  `updater.py` obligatorio y `BuildThread.apply_hardening()` conserva el fuente
  cuando el backend es `zipapp`; `compile-only` se ejecuta antes de
  `checksum`/`integrity` para que los manifiestos describan el árbol final.
  `tests/test_hardening.py::CompileOnlySourceRemovalTests` (7 casos) describe el
  fallo; cinco fallan con el código anterior. Verificación: 1361 pasan, 1
  omitido, 64 subtests; `pyflakes` y `py_compile` limpios. No se prepara
  release: quedan bugs de prioridad alta y 18 aprobaciones pendientes de
  implementación.

- Sexagésimo noveno ciclo (2026-11-27): sin respuestas nuevas en `CONFIRM.MD`
  (siguen **Q-032** y la nueva **Q-033** pendientes). Se corrige **R-7c4a1e95**
  (la interfaz se congelaba al guardar ajustes): medido en offscreen,
  `PMDataStore.save()` tarda 0,5 ms y un guardado de ruta 1,7 ms, pero un cambio
  de apariencia 120 ms porque `lib/fluent_theme.set_qss()` reinstalaba hojas
  idénticas y Qt re-pulía el árbol (35 ms sólo en `central`). `set_qss()` ahora
  compara con `widget.styleSheet()` y no vuelve a llamar a `setStyleSheet()` si
  el resultado no cambió: el guardado baja a ~5 ms y `central` deja de recibir
  `StyleChange`. `tests/test_settings_save_repolish.py` (4 casos; 3 fallan con el
  código anterior) y se ajustó `test_path_only_save_does_not_repaint_theme` para
  comprobar el efecto en vez del tiempo. Verificación: 1365 pasan, 1 omitido, 64
  subtests; `pyflakes` y `py_compile` limpios. No se prepara release: sigue
  pendiente el entorno aislado de Q-019 y el resto de cambios de engine
  aprobados.

- Septuagésimo ciclo (2026-11-27): sin reportes nuevos en los issues #4, #10,
  #11, #13, #14 y #15 y sin respuestas nuevas en `CONFIRM.MD` (el último commit
  que toca el archivo es del mantenimiento del ciclo 68), así que se aplica una
  aprobación pendiente de riesgo contenido: **Q-017**. El `updater.py` que
  `create_project_from_templates()` copia a cada proyecto nuevo no tenía CLI
  (cualquier argumento se ignoraba) y terminaba en
  `while True: time.sleep(100)`; reproducido con `timeout 6` → código 124.
  Ahora tiene `main()` con `argparse` (`--check`, `--install`/`--target`,
  `--silent`, `--version`), `check_update()` de una pasada, `install_archive()`
  reutilizada por `InstallerWorker` y `verificar()` que termina sin GUI, con
  códigos de salida 0/1. `tests/test_template_updater_cli.py` (5 casos; los 5
  fallan con la plantilla anterior). Verificación: 1370 pasan, 1 omitida, 64
  subtests; `pyflakes` y `py_compile` limpios. La auditoría del ciclo deja dos
  hallazgos nuevos en la cola: **R-7f2b9c41** (la plantilla trata el `.iflapp`
  de la release como ZIP, así que nunca pudo aplicar una actualización; la
  decisión de cómo resolverlo queda en **Q-034**) y **R-3a9c6e28**
  (`verificar()` crea la `QApplication` en un hilo de trabajo). Se añade
  **Q-035** porque Q-018 quedó aprobada sin indicar cuál de sus dos opciones se
  aplica, y una aprobación ambigua no se implementa. No se prepara release.

- Septuagésimo primer ciclo (2026-11-27): sin reportes nuevos en los issues #4,
  #10, #11, #13, #14 y #15, sin pull requests abiertas y sin respuestas nuevas
  en `CONFIRM.MD` (el último commit que toca el archivo es del mantenimiento del
  ciclo 70), así que el ciclo se dedica a bugs. Se corrige **R-3a9c6e28**: el
  `updater.py` de las plantillas creaba la `QApplication` dentro del hilo de
  vigilancia; ahora `main()` crea la aplicación en el hilo principal,
  `UpdateWatcher` consulta GitHub en un hilo y emite `encontrada(datos, url)`
  por señal encolada, y la ventana nace en el hilo de la interfaz
  (`w.thread() is app.thread()` con Qt real en offscreen). Al reproducirlo
  aparece **R-6b4d2f81**, de prioridad alta: las cuatro ventanas de
  `lib/coreUpdater/windows.py` morían al construirse porque usaban
  `Qt.WindowFlags` (no existe en PyQt6), `CustomTitleBar(..., is_main=True)`,
  `title_bar.set_color()` y `LeviathanProgressBar.setValue()`; se pasan las
  banderas directamente, la titlebar se construye sólo con `parent` y `title`,
  se retira `set_color` y se aplica el parche de `setValue` que ya usaba
  `packagemaker.py`. La plantilla recibe los mismos arreglos porque copiaba el
  código. Pruebas nuevas: `tests/test_updater_windows_construct.py` (4 casos) y
  `tests/test_template_updater_gui_thread.py` (2 casos). Verificación: 1376
  pasan, 1 omitida, 64 subtests; `pyflakes` y `py_compile` limpios. Ambas
  quedan en observación. No se prepara release: sigue pendiente el entorno
  aislado de Q-019 y el resto de cambios de engine aprobados, y R-7f2b9c41
  espera la decisión de Q-034.

- Septuagésimo segundo ciclo (2026-11-27): sin reportes nuevos en los issues
  #4, #10, #11, #13, #14 ni #15, sin pull requests abiertas y sin respuestas
  nuevas en `CONFIRM.MD`, así que se aplica la aprobación de prioridad alta
  **Q-019** (R-4d9e2b61: «nada tiene el entorno aislado»). Nuevo
  `lib/blindcubeEngine/build_sandbox.py`: plan del entorno
  (`<proyecto>/build/pm-sandbox/<backend>/venv`), preparación (venv, `pip
  install` de las dependencias del proyecto y del backend, comprobación de que
  el backend se importa dentro), compilación por subproceso y copia del binario
  fuera del entorno. `wrap_backend()` envuelve el backend en
  `FlangCompiler._ensure_compiler()` y en `iflapp_ide.compile_project()`; si el
  entorno falla, se registra el motivo y se compila con el backend embebido.
  Nueva tarjeta Configuración → Red con `network_mode` (sin restricción /
  uso medido, este último con aviso de Python del sistema e indicaciones
  offline), traducida en los 14 catálogos. Verificación real: build aislado con
  PyInstaller (10,9 s) y con Nuitka (60,5 s), con el binario ejecutado en ambos
  casos; la falta de `patchelf` en Linux ahora se explica en el error. Suite:
  1398 pasan, 1 omitida, 64 subtests; `pyflakes` y `py_compile` limpios.
  R-4d9e2b61 queda en observación. No se prepara release: siguen pendientes los
  cambios de engine aprobados y R-7f2b9c41 espera la decisión de Q-034.

- Septuagésimo tercer ciclo (2026-11-27): sin reportes nuevos en los issues #4,
  #10, #11, #13, #14 ni #15, sin pull requests abiertas y sin respuestas nuevas
  en `CONFIRM.MD`, así que se aplica la aprobación de prioridad alta **Q-027**
  (R-7b2c9e51). Nuevo `lib/startup_timing.py`: `minimum_splash_seconds()` parte
  de 5 s y suma hasta 1 s según los puntos de rendimiento (RAM y núcleos,
  redondeo de 0,25 s); `StartupTimeline` mide las fases del arranque hasta la
  decisión de la compuerta; `SplashWaiter` retrasa el cierre del splash con
  `QTimer.singleShot` sin bloquear el bucle de eventos y guarda el tiempo real
  de arranque antes de la espera; `startup_lag_report()` arma la entrada
  `StartupLag` (fases más lentas, mínimo esperado, tiempo real y errores
  restantes) cuando una fase supera 0,5 s o la interfaz no llega dentro del
  mínimo. `packagemaker.py` instrumenta el arranque y encola el reporte sólo
  con el opt-in activo y sin huellas repetidas; `PM_SPLASH_MIN_SECONDS` acorta
  la espera en pruebas. Verificación real: mínimo 5,50 s, `splash.finish()` a
  los 5,61 s y cola vacía en un arranque sano; con el mínimo forzado a 0,05 s
  aparece el reporte con `Interfaz lista en: 0,59 s`. Pruebas:
  `tests/test_startup_timing.py` (30 casos). R-7b2c9e51 queda en observación.
  No se prepara release: siguen pendientes los cambios de engine aprobados y
  R-7f2b9c41 espera la decisión de Q-034.

- Septuagésimo cuarto ciclo (2026-11-27): sin reportes nuevos en los issues #4,
  #10, #11, #13, #14 ni #15, sin pull requests abiertas y sin respuestas nuevas
  en `CONFIRM.MD`, así que se aplica la mejora aprobada **Q-021** (R-7b3e9a52,
  issue #11: «un apartado de ayuda relacionado con toda la app»). Nuevo addon
  `help` (`addons/help.yaml`, sección `tools`, `order: 15`) y página
  `lib/help_page.py`: cuatro temas (crear, compilar, blindar, reportar) con
  buscador que filtra por título y cuerpo, barra de acciones propia y
  retraducción en vivo. Textos en `help.*` de los 14 catálogos de `lang/` más
  `sidebar.help` y `sidebar_desc.8`; icono `help` en `lib/app_icons.py` y en
  `TAB_ICON_KEYS`; respaldo en `DEFAULT_ADDONS`. Sin cambios de comportamiento
  del engine. Verificación en la ventana real (offscreen): sidebar `create,
  build, config, moonfix, report, help, aide, about`, subtítulo desde el
  manifiesto y la búsqueda «upx» deja sólo el tema de blindaje. Pruebas:
  `tests/test_help_page.py`; suite 1435 pasan, 1 omitida, 64 subtests y
  `pyflakes` limpio. Commit del código `d97237a`. R-7b3e9a52 sale de la cola.
  No se prepara release: siguen pendientes los cambios de engine aprobados y
  R-7f2b9c41 espera la decisión de Q-034.
- Septuagésimo quinto ciclo (2026-11-27): sin reportes nuevos en los issues #4,
  #10, #11, #13, #14 ni #15, sin pull requests abiertas y sin respuestas nuevas
  en `CONFIRM.MD`. Se aplica la mitad segura de **Q-026** (R-5a7d2f16):
  R-8f4b2d61 corregido —el sidebar se creaba con `WA_TranslucentBackground`,
  que anula el fondo QSS del widget—; ahora usa `WA_StyledBackground`,
  `SIDEBAR_BG` pasa a `rgba(28,28,30,0.45)` y se añade `SIDEBAR_BG_LIGHT`
  `rgba(255,255,255,0.45)`, con los roles `sidebar-light`/`sidebar-frame-light`
  resueltos por tema. Verificación en capturas offscreen: sidebar blanco en
  claro y oscuro en oscuro, con el texto gris legible. La superficie y el texto
  de las pestañas no se invierten porque los ~40 estilos de
  `lib/fluent_theme.py` llevan `color:white` y quedarían invisibles sobre un
  fondo claro; se pregunta el alcance en Q-036. Pruebas:
  `tests/test_theme_surfaces.py`; suite 1441 pasan, 1 omitida, 64 subtests y
  `pyflakes` limpio. Commit del código `804c50c`. No se prepara release: siguen
  pendientes los cambios de engine aprobados y R-7f2b9c41 espera la decisión de
  Q-034.
- Septuagésimo sexto ciclo (2026-11-27): sin reportes nuevos en los issues #4,
  #10, #11, #13, #14 ni #15, sin pull requests abiertas y sin respuestas nuevas
  en `CONFIRM.MD`. Se aplica en parte **Q-022** (R-2c8d4f71): `git mv addons
  lib/addons` y nuevos `shipped_addons_dirs()` / `load_addons_from_dirs()` en
  `lib/addons_engine.py`, con `addons/` como ruta de compatibilidad y
  precedencia por `id` (gana el primer directorio). `packagemaker.py` y
  `--list-addons` usan el resolutor. Verificación: el CLI lista los 8 addons en
  su orden y las pruebas `ShippedDirsTest` cubren precedencia, compatibilidad y
  respaldo integrado. La instalación de un addon `.yaml` desde Configuración
  (segunda mitad de Q-022) queda pendiente por requerir UI y traducciones en 14
  catálogos. Suite: 1444 pasan, 2 omitidas, 64 subtests; `pyflakes` limpio. No
  se prepara release: siguen pendientes los cambios de engine aprobados y
  R-7f2b9c41 espera la decisión de Q-034.
- Septuagésimo séptimo ciclo (2026-11-27): sin reportes nuevos en los issues #4,
  #10, #11, #13, #14 ni #15, sin pull requests abiertas y sin respuestas nuevas
  en `CONFIRM.MD`. Se completa **Q-022** (R-2c8d4f71, issue #11) con su segunda
  mitad: instalar un addon `.yaml` desde Configuración → Extensiones. El motor
  gana `user_addons_dir()`, `all_addons_dirs()`, `installed_addons()` e
  `install_addon()`: valida con `parse_manifest()`, rechaza ids de addons
  incluidos (nunca se suplanta una página base), manifiestos desactivados,
  `builder` que el anfitrión no tenga y `plugin` suelto (queda para Q-031), y
  copia de forma atómica a `data/addons/`, cargado después de `lib/addons/` y
  `addons/`. La tarjeta nueva trae claves en los 14 catálogos y en
  `tools/translations_curated.py`. Verificación: la ventana real (offscreen)
  arranca con create, build, config, moonfix, report, help, aide, extra, about
  y la tarjeta muestra «Instaladas: extra»; `--list-addons` sigue listando los
  8 addons incluidos. Suite: 1466 pasan, 1 omitida, 64 subtests;
  `pyflakes` limpio. No se prepara
  release: siguen pendientes los cambios de engine aprobados y R-7f2b9c41
  espera la decisión de Q-034.

- Septuagésimo noveno ciclo (2026-11-27): sin reportes nuevos en los issues #4,
  #10, #11, #13, #14 ni #15, sin pull requests abiertas y sin respuestas nuevas
  en `CONFIRM.MD`, así que se aplica la **primera etapa de Q-013** (F-006,
  petición del propietario: avisar en segundo plano de commits y parches de
  seguridad). Nuevo `lib/patch_watch.py`, sólo biblioteca estándar: `GET`
  anónimo a `api.github.com` para leer el último commit de `main`, comparación
  con el commit local (marca `applied_commit` o `HEAD` de `.git` leído sin
  lanzar git) y seis estados; nunca descarga ni reemplaza archivos. La consulta
  corre en un hilo daemon cada 6 h, respeta el modo red «uso medido», se apaga
  con `PM_PATCH_CHECK=0` y devuelve el resultado por la señal `patchChecked`.
  Configuración → Notificaciones gana la casilla, el botón «Comprobar ahora» y
  la línea de estado; diez claves nuevas en los 14 catálogos
  (`tools/translations_updates.py`). Verificado con la consulta real: local
  `52e9c89` = último de `main`, estado `up_to_date`. Pruebas nuevas:
  `tests/test_patch_watch.py` (21) y `tests/test_patch_watch_ui.py` (9); el
  `conftest` apaga la vigilancia durante la suite. Se corrige además la cola:
  **Q-029** ya estaba cubierta por el asistente AIDE del ciclo 56 y **Q-014**
  la aplaza el propietario en `bugs.txt` hasta tener un release estable. No se
  prepara release.

- Octogésimo ciclo (2026-11-28): push a `main` del propietario
  (`0addecb`, «Update CONFIRM.MD», autoría verificada con la API de GitHub)
  que marca **Q-032** como `[X] SÍ`. Se aplica: el splash deja de ser una
  ventana propia a pantalla completa y pasa a ser un overlay **hijo** del área
  de contenido de la ventana principal (patrón UWP, issue #15). El modo overlay
  es opaco —`WA_StyledBackground` en el overlay y en el contenedor, sin
  `WA_TranslucentBackground`, que en Windows creaba ventanas nativas
  auxiliares—, cubre el rectángulo del anfitrión y sigue sus redimensionados
  con un filtro de eventos. El fundido de un hijo no puede usar
  `windowOpacity`; va por `QGraphicsOpacityEffect`, y el cierre ya no llama a
  `destroy()` sobre un hijo, que borraba el objeto C++ (`RuntimeError: wrapped
  C/C++ object ... has been deleted`). `main()` comprueba los errores internos
  antes de crear la ventana —así un fallo de arranque no deja un marco vacío—,
  muestra ventana y splash juntos y retira la cortina sin abrir ni cerrar otra
  ventana; la titlebar queda visible y el modo de nivel superior se conserva
  para el splash suelto del `updater.py`. Verificado offscreen con la ventana
  real (centro del contenido en el acento exacto `(0, 120, 212)`, titlebar con
  su propio píxel) y con un arranque real por subproceso (una sola ventana,
  splash dentro, salida 0). `tests/test_splash_top_level.py` reescrito con 13
  casos. Suite tras el merge: 1517 pasan, 1 omitida, 64 subtests; `pyflakes` y `py_compile`
  limpios. R-5c9a3e17 sale de la cola y queda en observación. No se prepara
  release: siguen pendientes los cambios de engine aprobados y R-7f2b9c41
  espera la decisión de Q-034.

- Octogésimo ciclo (2026-11-28): sin reportes nuevos en los issues #4, #10,
  #11, #13, #14 ni #15, sin pull requests abiertas y sin respuestas nuevas en
  `CONFIRM.MD`. Se audita la entrega del ciclo 79 y se corrige **R-4a9d1c63**:
  `_start_patch_watch()` sólo se llamaba al construir la ventana y desde
  «Comprobar ahora», así que `should_check()` y el intervalo de 6 h no se
  reevaluaban nunca y una ventana abierta no avisaba de commits nuevos. Ahora
  `lib/patch_watch.CHECK_TICK_SECONDS = 600` y
  `PackageTodoGUI._install_patch_timer()` añaden un `QTimer` hijo de la ventana
  que llama a `_start_patch_watch()` cada 10 minutos; el método sigue
  respetando el ajuste del usuario, el modo red «uso medido» y el intervalo de
  6 h, y no abre un hilo si el anterior sigue vivo. Verificado en la ventana
  real (offscreen): temporizador activo con 600000 ms, una consulta con
  `last_check` de hace 7 h y ninguna con el ajuste apagado. Pruebas nuevas:
  `tests/test_patch_watch.py::StateTests::test_tick_is_shorter_than_the_check_interval`
  y `tests/test_patch_watch_ui.py::test_watch_rechecks_on_a_timer_without_user_action`.
  R-4a9d1c63 queda en observación. No se prepara release: siguen pendientes los
  cambios de engine aprobados, la segunda etapa de Q-013 y R-7f2b9c41 espera la
  decisión de Q-034.

- Octogésimo primer ciclo (2026-11-28): sin reportes nuevos en los issues #4,
  #10, #11, #13, #14 ni #15, sin pull requests abiertas y sin respuestas nuevas
  en `CONFIRM.MD` (el último commit que toca el archivo sigue siendo `0addecb`,
  ya procesado). Se aplica **Q-029** (R-2a8d4b73, issue #14), la única pieza que
  faltaba del asistente AIDE: sus campos viven ya en **Configuración → AIDE**
  (proveedor, URL del endpoint, modelo, clave de API y casilla de contexto),
  entre Privacidad y Extensiones. La tarjeta y la página AIDE escriben en el
  mismo almacén (`aide_backend.save_settings`) y la tarjeta avisa con
  `aideSettingsChanged` para que `AidePage.refresh_settings()` refresque sus
  campos; la clave guardada nunca se reescribe en un widget. Claves
  `config.section_aide*`, `config.aide_*` y `aide.api_key_saved` en los 14
  catálogos con el módulo nuevo `tools/translations_aide.py`. Además se corrige
  **R-8b5c1d47**, encontrado en la auditoría visual: el subtítulo de la barra
  mostraba el Markdown de los catálogos («el ecosistema **Influent OS**»,
  «`.iflapp`»), porque `set_action_bar_subtitle()` pasaba el texto tal cual a un
  `QLabel`; `lib/page_action_bar.inline_markup()` escapa el texto y convierte
  negrita y código, y el texto plano sale idéntico. Verificado offscreen con
  capturas de «Configuración → AIDE» (español e inglés) y de la página de
  creación. Pruebas nuevas: `tests/test_aide_settings_card.py` (9) y dos casos
  en `tests/test_activity_bar_and_subtitle.py`. R-2a8d4b73 sale de la cola
  (8 entradas) y R-8b5c1d47 queda en observación. No se prepara release: siguen
  pendientes los cambios de engine aprobados, la segunda etapa de Q-013 y
  R-7f2b9c41 espera la decisión de Q-034.

## Octogésimo segundo ciclo (2026-11-28)

Llegan once reportes nuevos del propietario (issues #17 a #26) y uno de la
cuenta externa JoseSuppini34 (#27). Se registran todos en `bugs.md` con su ID y
se atiende el más contenido: **R-5e9c1d87** (issue #24). La página Perfil
apilaba la tarjeta compacta `GitHubProfileCard` sobre su propia identidad (dos
avatares y dos botones «Salir») y `github_identity.save_profile()` no guardaba
`GitHubProfile.extras`, así que al recargar desde `data/pm.data` se perdían la
biografía y el recuento de repositorios. Ahora la identidad vive sólo en la
página, la tarjeta deja de construirse en `packagemaker.py` y los extras se
guardan como `github_extras` (con limpieza en `clear_identity()`). Verificado
offscreen con un perfil guardado: un avatar, un «Salir» y «7 repositorios · 12
seguidores · 3 siguiendo». Pruebas nuevas en `tests/test_profile_page.py`.

El issue #18 (tema claro) queda diagnosticado, no corregido: `system_theme_mode()`
acierta, el sidebar resuelve su blanco translúcido, pero el stack conserva
`CONTENT_BG` oscuro y ~40 estilos de página llevan `color:white`; el alcance se
fija en **Q-036** con la evidencia medida. El issue #26 (compilar y rastrear
como la 3.2.6) entra como cambio de engine en **Q-037**, sin implementar. No se
prepara release: hay bugs de prioridad alta recién reportados y cambios de
engine pendientes.

## Octogésimo tercer ciclo (2026-11-28)

Sin reportes nuevos y sin respuestas nuevas en `CONFIRM.MD`, se atiende el
issue #17 del propietario. Se extrae **R-4b8e2c76** para la parte reproducible
en este entorno (el resto del issue queda en R-7e3a1b95 para el orden del
splash, R-6c2e4d91 para el gesto de maximizar y R-8f2e5b13 para AIDE).

El modo inmersivo tenía tres defectos encadenados: el vigilante del borde
superior era un filtro de eventos de la ventana, y Qt sólo entrega `MouseMove`
pasivos al widget que tiene `WA_MouseTracking`, así que los movimientos sobre
las páginas de contenido nunca lo alcanzaban (reproducido: el mismo evento
enviado al contenido no revelaba la barra, enviado a la ventana sí);
`conceal_titlebar()` existía pero no se llamaba desde ningún sitio, así que una
barra revelada se quedaba fija; y `_ensure_maximized()` sólo maximizaba, con la
geometría del **área disponible**, que excluye la barra de tareas (medido: 800×740
en una pantalla de 800×800 con 60 px de barra). Como el botón de salir vive
dentro de la barra, el icono «Salir de pantalla completa» era inalcanzable.

Ahora el puntero se consulta con un `QTimer` de 80 ms que sólo corre en modo
inmersivo (`poll_pointer()`): revela la barra en la franja de 8 px del borde
superior y la oculta cuando el cursor baja por debajo de ella; un `Leave` de la
titlebar también la oculta. Al entrar se guarda la geometría y se cubre
`screen.geometry()`; al salir se vuelve al área disponible (o a la geometría
previa si la ventana no estaba maximizada). `_slide()` detiene la animación
anterior y descarta los finales obsoletos, porque revelar mientras se ocultaba
dejaba que la animación vieja ocultara la barra recién mostrada.

Verificado con la ventana real en offscreen: al entrar cubre la pantalla y
oculta la barra; el borde superior la revela con el icono «Salir de pantalla
completa» (34 px); bajar el cursor la vuelve a ocultar; salir devuelve la
ventana al área disponible con el sondeo detenido. Pruebas nuevas:
`tests/test_immersive_fullscreen.py` (10 casos). No se prepara release: siguen
pendientes los cambios de engine aprobados y los bugs de prioridad alta del
ciclo 82.

## Octogésimo cuarto ciclo (2026-11-28)

Sin respuestas nuevas del propietario en `CONFIRM.MD` (último commit procesado
`8690f7d`, de mantenimiento) y sin reportes nuevos. Se ataca la fase «ventana»
de **R-6d1e4a83** (issue #19, 10,32 s de los 16,21 s del arranque) con
perfilado en offscreen, porque los tiempos absolutos de Windows no se pueden
reproducir aquí.

**Evidencia.** cProfile sobre `PackageTodoGUI()` mostró tres repeticiones que no
dependen de la máquina:

1. `I18nManager._lookup_key()` llamaba a `_flatten_translations()` en **cada**
   `tr()`: 24.816 aplanados completos del catálogo durante construcción y
   `apply_ui_language` (566 consultas), con ~1.000 claves por catálogo.
2. `qss_loader.read_qss_file()` leía el fichero de disco sin caché: 97 lecturas
   para construir una ventana (el mismo `qframe:card` diez veces).
3. `report_telemetry.collect_environment()` lanzaba `git rev-parse` (subproceso
   con timeout de 3 s) al construir el panel Reportes y en cada refresco.

**Solución.** `_flat_catalog()` memoriza el catálogo aplanado y se invalida por
identidad del diccionario crudo (recarga de idioma o sustitución de
`_translation_cache`); `_TEXT_CACHE` guarda el QSS con `(mtime_ns, tamaño)` como
clave, así que un fichero editado se relee; `_git_commit_cache` consulta el
commit una vez por sesión. La ventana mide sus tramos con `_startup_mark()` y
`main()` los inyecta con `StartupTimeline.add()`, de modo que el total de
«ventana» no se parte y el reporte gana `ventana_paginas`, `ventana_tema` y
`ventana_landing`.

**Medición (offscreen, mismo equipo).** Ventana 0,603 s → 0,475 s (−21 %);
`idioma_ui` 0,210 s → 0,139 s (−34 %); total 0,759 s → 0,614 s. El tramo
interno dominante sigue siendo `ventana_tema` (0,234 s), que es el pulido de Qt
y escala con la máquina: ahí es donde apuntará el próximo reporte de Windows.

**Pruebas.** `tests/test_startup_hot_paths.py` (6 casos, fallan con el código
anterior): aplanado único, invalidación al recargar el catálogo, lectura única
del QSS con recarga al cambiar el fichero, un solo `git rev-parse` por sesión y
presencia de los tres tramos internos. Suite completa: 1548 pasan, 1 omitida.
`pyflakes` y `py_compile` limpios.

**R-7e3a1b95 (splash primero) queda bloqueado.** La traza de eventos en
offscreen no reproduce el fotograma con la ventana descubierta: el splash es
hijo del área de contenido, recibe `Show` con la ventana y se pinta al final del
mismo ciclo. El orden `ventana.show()` → `splash.show_splash()` está fijado por
Q-032 y por `tests/test_splash_top_level.py`. Sin captura del arranque en
Windows no se toca. Se documenta en `bugs.md` y se pide evidencia.

No se prepara release: siguen los cambios de engine aprobados, R-6d1e4a83 sin
verificar en Windows y el periodo sin reportes nuevos sin cumplir.

## Octogésimo sexto ciclo (2026-11-28) — instancia única (R-3d6a8f25, issue #25)

**Triaje.** Sin reportes nuevos ni respuestas del propietario en `CONFIRM.MD`
(el último commit del archivo es `0416a97`, de mantenimiento). Los cinco bugs
abiertos siguen bloqueados: R-6d1e4a83 espera el desglose de Windows;
R-7e3a1b95, el orden que fija Q-032; R-6c2e4d91, Q-038; R-7f2b9c41, Q-034; y
R-2f9b7c14, Q-036. Se atiende una mejora del propietario que no depende de
ninguna decisión pendiente.

**Decisión (marco del CEO).** Impacto alto y coste bajo: el issue #25 pide una
sola instancia y hoy dos ventanas corrompen los ajustes (`PMDataStore.save()`
vuelca el archivo entero) y comparten el sandbox de build. Opciones: no hacer
nada (el dueño seguirá perdiendo ajustes), bloquear con archivo de PID (deja
cerrojos huérfanos tras un cierre forzado) o bloquear con el sistema operativo
(se libera solo). Se elige la tercera.

**Causa raíz.** Nada en el arranque reclamaba la exclusividad: `main()`
construía la ventana sin comprobar si ya había otra sesión, y `PMDataStore`
escribe el JSON completo sin coordinación entre procesos.

**Solución.** `lib/single_instance.py` abre el archivo de cerrojo con
`O_RDWR|O_CREAT`, bloquea su primer byte (`flock` en POSIX, `msvcrt.locking` en
Windows) y escribe el PID a continuación; si el bloqueo falla, espera hasta
0,5 s a leer el PID del dueño y devuelve `acquired=False`. Si el sistema de
archivos no soporta el bloqueo o no hay permisos, se deja arrancar. El registro
`_HELD` evita que el mismo proceso se autobloquee y `atexit` libera al salir.
`_claim_single_instance()` en `packagemaker.py` se llama en la GUI sin
argumentos y en `--tui`, nunca en las acciones del CLI.

**Pruebas.** `tests/test_single_instance.py` (11 casos) usa procesos reales:
un segundo `claim()` desde otro proceso queda bloqueado con el PID del dueño; al
matar al dueño el siguiente arranca (el kernel suelta el bloqueo); un archivo
sobrante o corrupto no bloquea; el mismo proceso no se autobloquea; liberar deja
entrar a otro; el interruptor desactiva la guarda; y `main()` con otra instancia
viva sale sin construir la ventana. Manual: primer arranque con cerrojo, segundo
rechazado, `--list-compilers` operativo con la ventana abierta y arranque
correcto tras matar a la primera instancia. Suite completa: 1560 pasan, 1
omitida; `pyflakes` y `py_compile` limpios.

**Pendiente.** Q-039 en `CONFIRM.MD`: en un ejecutable de Windows sin consola el
aviso por `stderr` no se ve, así que el propietario debe elegir entre diálogo
informativo (A), enfocar la ventana existente (B) o dejarlo como está (C).

**Release.** No se prepara: siguen los cambios de engine aprobados pendientes,
cuatro bugs de prioridad alta sin resolver y el periodo sin reportes nuevos sin
cumplir.

## Octogésimo séptimo ciclo (2026-11-28) — ayuda completa (R-1a7c6d94, issue #22)

**Triaje.** Sin reportes nuevos desde el issue #27 y sin respuestas del
propietario en `CONFIRM.MD` (el último commit del archivo es `0416a97`, de
mantenimiento; el último del propietario sigue siendo `0addecb`, que marcó
Q-032 y ya está aplicada). Los cinco bugs abiertos siguen bloqueados:
R-6d1e4a83 espera el desglose de Windows; R-7e3a1b95, el orden que fija Q-032;
R-6c2e4d91, Q-038; R-7f2b9c41, Q-034; y R-2f9b7c14, Q-036. Se atiende una
mejora del propietario que no depende de ninguna decisión pendiente.

**Decisión (marco del CEO).** Impacto medio y riesgo casi nulo: el issue #22
dice que la ayuda está resumida y que no se puede adivinar qué es cada artefacto
ni cada botón. Frente a escribir tooltips en cada widget (muchas claves nuevas y
riesgo de tocar la interfaz), se amplía la página de ayuda existente, que es
contenido puro y ya tiene buscador.

**Causa raíz.** `TOPIC_IDS` de `lib/help_page.py` sólo declaraba cuatro temas
(crear, compilar, blindar y reportar): no había ni un tema sobre la estructura
del proyecto, la ley de nombres, el entorno aislado, el CLI o la propia ventana.

**Solución.** Cinco temas nuevos en la misma página: `interface`, `artifacts`,
`naming`, `sandbox` y `cli`, con títulos y cuerpos en `help.topics.*` de los 14
catálogos. Los textos no ingleses viven en `tools/translations_help.py`
(`HELP_CURATED`), que `tools/generate_lang_files.py` importa y aplica como última
capa, igual que las traducciones de AIDE y extensiones; así regenerar los
catálogos no pierde ninguna traducción. El buscador sigue filtrando por título y
cuerpo, de modo que «autorun.bat», «AlphaCube», «entorno virtual»,
«--list-compilers» o «triple gesto» llevan directo a su tema.

**Pruebas.** `tests/test_help_page.py` añade dos casos:
`test_reference_topics_explain_artifacts_and_commands` (cada consulta nueva
selecciona sólo su tema) y `test_help_texts_are_translated_in_every_catalog`
(ningún catálogo no inglés repite el texto inglés). Los cuatro casos antiguos
siguen pasando, incluido el que exige que «Nuitka» sólo aparezca en el tema de
compilación.

**Pendiente.** Siguen bloqueados Q-034, Q-036, Q-037, Q-038 y Q-039. El issue #27
(cuenta externa) espera revisión del propietario; no se modifica el README.

**Release.** No se prepara: siguen los cambios de engine aprobados pendientes,
cuatro bugs de prioridad alta sin resolver y el periodo sin reportes nuevos sin
cumplir.

## Octogésimo noveno ciclo (2026-11-28) — asistente de MoonFix: versión vacía e idioma

**Triaje.** Sin reportes nuevos en los issues #4 y #10–#27 y sin respuestas
nuevas en `CONFIRM.MD`: el último commit que toca el archivo es `9015f6b`
(mantenimiento del ciclo 88) y el último del propietario sigue siendo `0addecb`
(Q-032, ya aplicada). Los cinco bugs abiertos siguen bloqueados por sus
decisiones (Q-034, Q-036, Q-038) o por falta de evidencia de Windows
(R-6d1e4a83, R-7e3a1b95). Se atienden dos defectos internos del asistente de
MoonFix, en la línea del reporte del propietario sobre las traducciones
incompletas de `bugs.txt`.

**Síntoma 1 (R-7a5d3e18).** La ficha de una incidencia `dirty_version` decía
«Versión '' no normalizada»: la versión aparecía vacía.

**Reproducción.** Construir el asistente con
`{"type": "dirty_version", "old": "1.0-Danenone"}` y leer las etiquetas de la
página del proyecto; el texto queda sin la versión.

**Causa raíz.** `lib/moonFixWizard.py` leía `issue.get('val')`, pero
`lib/project_diagnostics.check_project_issues()` guarda la versión en `old`.

**Síntoma 2 (R-9d2c4f61).** Con la interfaz en inglés el asistente mezclaba
ambos idiomas: «INCONSISTENCIAS», «Pendiente», «Ecosistema Sanado»,
«Organización:», «Falta directorio: …» y «Versión … no normalizada» seguían en
español.

**Causa raíz.** Esos textos estaban escritos literalmente en el código (no
pasaban por `tr()`); las claves `wizard.*` existentes sólo cubrían la
navegación.

**Solución.** `describe_issue()` con `_ISSUE_TEXT_KEYS` traduce cada tipo de
incidencia y lee la versión de `old`; el resto de textos pasan por `tr()`. Se
añaden 32 claves `wizard.*` a los 14 catálogos y `tools/translations_wizard.py`
(`WIZARD_CURATED`) aporta los 12 idiomas no ingleses, aplicado por
`tools/generate_lang_files.py` como última capa.

**Pruebas.** Nuevo `tests/test_moonfix_wizard.py`: la versión sucia se muestra,
el asistente en inglés no deja texto español y ningún catálogo no inglés
conserva el texto español de estas claves. Los dos primeros casos fallan con el
código anterior. Suite completa en verde (1574 pasan, 1 omitida) y `pyflakes` y
`py_compile` limpios.

**Pendiente.** Siguen bloqueados Q-034 (updater y `.iflapp`), Q-036 (superficie
y texto de las pestañas), Q-038 (segundo gesto de la titlebar) y la evidencia de
Windows de R-6d1e4a83 y R-7e3a1b95; el issue #27 (cuenta externa) espera la
revisión del propietario. El resto del asistente no se toca: la descripción que
MoonFix escribe en `details.xml` sigue siendo un valor fijo, y cambiarla
alteraría el resultado de una reparación, así que se propone aparte si el
propietario lo quiere.

**Release.** No se prepara: quedan cambios de engine aprobados pendientes,
cinco bugs abiertos y el periodo sin reportes nuevos sin cumplir.

---

## Nonagésimo primer ciclo — 2026-11-29

**Triaje.** Sin respuestas nuevas del propietario en `CONFIRM.MD` (su último
commit sobre el archivo sigue siendo `0addecb`, del 2026-11-27) y sin reportes
externos nuevos. Los cinco bugs abiertos siguen bloqueados: R-6d1e4a83 espera
el desglose de Windows, R-7e3a1b95 el orden de Q-032, R-6c2e4d91 Q-038,
R-7f2b9c41 Q-034 y R-2f9b7c14 Q-036. Se elige un defecto interno de la línea
del reporte del propietario sobre las traducciones incompletas (`bugs.txt`), no
un cambio de motor.

**Reproducción y causa raíz.** En la ventana real offscreen, tras
`apply_ui_language()` la etiqueta de versión de Acerca de mostraba
«Versión {version}» (y «Version {version}» en inglés). `retranslate_widget()`
resolvía la clave y escribía `tr(key)` sin volver a rellenar los marcadores: un
texto construido con `tr(...).format(...)` se degradaba a su plantilla. El test
existente no lo veía porque comparaba el texto antes y después del cambio. Como
`main()` llama a `apply_ui_language()` después de construir la ventana, el
defecto aparecía en el propio arranque.

**Corrección y pruebas.** `live_i18n.template_index()` guarda ahora el nombre de
cada marcador junto a su grupo de captura; `translated_text()` recupera esos
valores y los reinyecta en la plantilla del idioma nuevo (grupos numerados, sin
depender del orden entre idiomas) y deja el widget intacto si el relleno falla.
`retranslate_widget()` usa el mismo camino para textos, combos y pestañas.
Pruebas nuevas en `tests/test_live_language_switch.py`: la plantilla conserva
«3.2.7-26.05-20.13» al pasar de español a inglés y ningún texto visible
conserva llaves en es, en, fr ni ja. Ambas fallan con el código anterior. Suite
completa: 1579 pasan, 1 omitida, 64 subtests; `pyflakes` y `py_compile` limpios.

**Arranque (issue #19).** Se enumeraron las llamadas a subproceso de la fase
«ventana»: `git rev-parse` (2 ms, ya cacheado por el ciclo 84) y `xdg-settings`
(38 ms, detector de navegador del landing). No hay repeticiones de i18n ni de
QSS que quitar sin cambiar la construcción de páginas, así que no se toca nada
más; la confirmación sigue dependiendo del reporte de Windows.

**Issue.** Comentario de verificación en el issue #19 (el reporte que originó
el caso): parte corregida documentada y rendimiento real (10,32 s en `ventana`
en un equipo de 2 núcleos) dejado abierto, sin cerrar el issue, porque aquí no
hay forma de reproducirlo.

**Pendiente.** Q-034, Q-036, Q-037 y Q-038 siguen sin respuesta; el issue #27
(cuenta externa) espera la revisión del propietario. No se prepara release.


---

## Nonagésimo segundo ciclo — 2026-11-29

**Triaje.** Sin respuestas nuevas del propietario en `CONFIRM.MD` (su último
commit sobre el archivo sigue siendo `0addecb`, del 2026-11-26) y sin reportes
externos nuevos. Los cinco bugs abiertos siguen bloqueados: R-6d1e4a83 espera
el desglose de Windows, R-7e3a1b95 el orden de Q-032, R-6c2e4d91 Q-038,
R-7f2b9c41 Q-034 y R-2f9b7c14 Q-036. Se elige un defecto interno de la línea
del reporte del propietario sobre las traducciones incompletas (`bugs.txt`), no
un cambio de motor.

**Decisión (marco del CEO).** Impacto medio —el dato viaja en todo informe
enviado a GitHub—, riesgo casi nulo y sin decisión pendiente: es un texto de la
tabla del entorno. No se toca la superficie ni el texto de las pestañas
(Q-036) ni ningún comportamiento del motor.

**Reproducción y causa raíz.** Con la ventana real offscreen y la interfaz en
inglés, la tabla del entorno mostraba «Distribution → código fuente»:
`report_telemetry.collect_environment()` escribía el valor de `distribution`
literalmente («congelada» si el programa está empaquetado o «código fuente» en
ejecución desde el código) y sólo la etiqueta pasaba por `tr()`. El test que
comprobaba la tabla miraba únicamente las etiquetas, así que el valor quedaba
sin cubrir.

**Corrección y pruebas.** Nuevo `_distribution_label()` en
`lib/report_telemetry.py`, con respaldo en español si el catálogo no está
disponible; dos claves por idioma (`env.distribution_source` y
`env.distribution_frozen`) en los 14 catálogos. Nuevo
`tests/test_report_extension.py::test_environment_distribution_value_follows_the_interface_language`
(en, fr, ja y la rama empaquetada; falla con el código anterior). Suite
completa: **1580 pasan**, 1 omitida y 64 subtests; `pyflakes` y `py_compile`
limpios.

**Pendiente.** Q-034, Q-036, Q-037 y Q-038 siguen sin respuesta; el issue #27
(cuenta externa) espera la revisión del propietario. No se prepara release.

## Nonagésimo tercer ciclo — 2026-11-29

**Triaje.** Sin respuestas nuevas del propietario en `CONFIRM.MD` (su último
commit sobre el archivo sigue siendo `0addecb`, del 2026-11-26) y sin reportes
externos nuevos. Los cinco bugs abiertos siguen bloqueados: R-6d1e4a83 espera
el desglose de Windows, R-7e3a1b95 el orden de Q-032, R-6c2e4d91 Q-038,
R-7f2b9c41 Q-034 y R-2f9b7c14 Q-036. Se elige un defecto interno de la misma
línea del reporte del propietario sobre las traducciones incompletas
(`bugs.txt`), no un cambio de motor.

**Decisión (marco del CEO).** Impacto medio —el texto aparece en cada issue que
abre la aplicación—, riesgo casi nulo y sin decisión pendiente: es el formato
del informe, no la superficie de las pestañas (Q-036) ni el motor.

**Reproducción y causa raíz.** Con la interfaz en inglés,
`github_issue_reporter.build_issue_body()` devolvía «## Descripción», «## Traza»
y «## Entorno», `<summary>Archivos adjuntos</summary>` y la nota final en
español, mientras la tabla del entorno ya salía en inglés: el issue mezclaba
dos idiomas. `create_issue()` tenía el mismo problema en el comentario de
deduplicación («Ocurrió de nuevo.») y en el título de respaldo («Reporte sin
título»). Además, `report_telemetry._app_version()` y `_os_version()` devolvían
«desconocida» como valor visible.

**Corrección y pruebas.** Nuevo `_label()` en `lib/github_issue_reporter.py`
que resuelve siete claves `issue.*` con respaldo en español si no hay catálogo.
`report_telemetry._display()` traduce el marcador `_UNKNOWN` sólo al componer la
tabla, así que `fingerprint()` —que usa `_app_version()` en crudo— no cambia con
el idioma y la deduplicación sigue estable. Claves `issue.*` y `env.unknown` en
los 14 catálogos, con `tools/translations_issue.py` como capa curada que el
generador reaplica. Pruebas:
`tests/test_report_extension.py::test_body_headings_follow_the_interface_language`
y `::test_unknown_environment_value_follows_the_interface_language` (ambas
fallan con el código anterior). Suite completa: **1582 pasan**, 1 omitida y 64
subtests; `pyflakes` y `py_compile` limpios.

**Pendiente.** Q-034, Q-036, Q-037 y Q-038 siguen sin respuesta; el issue #27
(cuenta externa) espera la revisión del propietario. No se prepara release: hay
cambios de engine aprobados y sin implementar, y no ha pasado el periodo sin
reportes nuevos.

## Nonagésimo cuarto ciclo — 2026-11-29

**Triaje.** Sin respuestas nuevas del propietario en `CONFIRM.MD` (su último
commit sobre el archivo sigue siendo `0addecb`) ni reportes externos nuevos; los
cinco bugs abiertos siguen bloqueados por decisiones suyas o por falta de
evidencia de Windows, así que no hay bug accionable en esta máquina.

**Decisión (marco del CEO).** Impacto medio —cada reporte automático que abre la
aplicación llega al repositorio en un idioma distinto del que ve el usuario—,
riesgo casi nulo (sólo texto) y sin decisión pendiente: no toca el motor ni la
superficie de las pestañas (Q-036). Se elige un solo caso por ciclo.

**Reproducción y causa raíz.** Con `_current_lang = "en"`,
`startup_lag_report()` devolvía «[auto] Arranque con tirones (2.5 s en ventana)»
y un cuerpo íntegro en español; `crash_capture` encolaba «Excepción no
controlada durante arranque.» y «Aviso crítico de Qt:»; y
`report_exception()` describía el issue en vivo con «La aplicación capturó una
excepción no controlada…». Es el issue #19 tal como llegó al repositorio.

**Corrección y pruebas.** Textos de los tres módulos resueltos por catálogo con
respaldo en español: `startup.lag_*`, `startup.phase.*` (nombre legible de cada
fase), `crash.uncaught`, `crash.qt_warning`, `crash.where.*`, `issue.uncaught` e
`issue.uncaught_context`. El mapa de contextos vive una sola vez en
`report_telemetry.context_label()` y `thread_context()`; la huella sigue
derivándose de los nombres internos de fase, así que no cambia con el idioma y
la deduplicación se mantiene (probado en `en` y `es`). Capa curada
`REPORT_CURATED` en `tools/translations_issue.py`, reaplicada por
`tools/generate_lang_files.py`; los 14 catálogos ganan 27 claves sin perder
ninguna. Pruebas nuevas: `TestStartupLagReportLanguage` (3 casos) y
`AutomaticReportLanguageTest` (3 casos); cinco de las seis fallan con el código
anterior. Suite completa: **1588 pasan**, 1 omitida y 64 subtests; `pyflakes` y
`py_compile` limpios.

**Pendiente.** Q-034, Q-036, Q-037 y Q-038 siguen sin respuesta; el issue #27
(cuenta externa) espera la revisión del propietario. No se prepara release: hay
cambios de engine aprobados y sin implementar, y no ha pasado el periodo sin
reportes nuevos. `bugs.md` baja a ~36 KB al mover a esta bitácora los resúmenes
de los ciclos 91–93, que ya viven en `CHANGELOG.md`.

## Nonagésimo quinto ciclo — 2026-11-29

**Triaje.** Sin respuestas nuevas del propietario en `CONFIRM.MD` (su último
commit sobre el archivo sigue siendo `0addecb`) ni reportes externos nuevos. Los
cinco bugs abiertos siguen bloqueados (R-6d1e4a83 espera el desglose de Windows;
R-7e3a1b95, la coreografía de Q-032; R-6c2e4d91, Q-038; R-2f9b7c14, Q-036; y
R-7f2b9c41, Q-034), así que no hay bug accionable de la cola en esta máquina.

**Decisión (marco del CEO).** Impacto medio —el título es lo primero que ve el
propietario de cada reporte automático y nombraba una fase que no era la que se
llevaba el tiempo—, riesgo casi nulo (una línea, sin efecto en el cuerpo del
reporte ni en la huella) y sin decisión pendiente. Un solo caso por ciclo.

**Reproducción y causa raíz.** El issue #19 llegó como «[auto] Arranque con
tirones (10.3 s en fuente)» mientras su cuerpo listaba «- ventana: 10.32 s» como
la fase más lenta. `lib/startup_timing.startup_lag_report()` calculaba los
segundos con `max(...)` sobre las fases que superan el umbral, pero el nombre lo
tomaba de `lags[0]`; `StartupTimeline` guarda las fases en orden cronológico, así
que el título nombraba la primera fase lenta medida, no la mayor. Reproducido en
esta máquina con un cronómetro falso: «10.3 s en idioma de la interfaz» frente a
«ventana: 10.32 s» en el cuerpo.

**Corrección y pruebas.** `slowest = max(lags, key=lambda phase: phase.seconds)`
elige la fase y de ella salen nombre y segundos. Nueva prueba
`tests/test_startup_timing.py::TestStartupLagReport::test_title_names_the_slowest_phase_not_the_first`,
que falla con el código anterior. Suite completa: **1589 pasan**, 1 omitida y 64
subtests; `pyflakes` y `py_compile` limpios.

**Pendiente.** Q-033 a Q-039 siguen sin respuesta; el issue #27 (cuenta
externa) espera la revisión del propietario. No se prepara release: hay cambios
de engine aprobados y sin implementar, y no ha pasado el periodo sin reportes
nuevos.

## Nonagésimo sexto ciclo — 2026-11-29

**Triaje.** Sin respuestas nuevas del propietario en `CONFIRM.MD` (su último
commit sobre el archivo sigue siendo `0addecb`) ni reportes externos nuevos. Los
cinco bugs abiertos siguen bloqueados (R-6d1e4a83 espera el desglose de Windows;
R-7e3a1b95, la coreografía de Q-032; R-6c2e4d91, Q-038; R-2f9b7c14, Q-036; y
R-7f2b9c41, Q-034). El issue #27 sigue preparado sin push.

**Decisión (marco del CEO).** Impacto medio —el diálogo «Abrir con…» se abre
desde el IDE de proyectos y quedaba en español en cualquier idioma—, riesgo casi
nulo (claves de catálogo y una sustitución mecánica de literales) y sin decisión
pendiente: cae dentro de Q-020, ya aprobada. Un solo caso por ciclo.

**Reproducción y causa raíz.** `lib/.walkcube/openWithDialog.py` llamaba a
`tr()` con el texto español en lugar de una clave. `tr()` resuelve una cadena
que no es clave buscando ese mismo texto como valor del catálogo español
(`lib/i18n.py`, `translate()`), y «Abrir con...», «Predeterminado», «Solo una
vez», «Siempre», «Editar con» y «Error al abrir el proyecto» no existen en
`lang/es.json`. Reproducido con la interfaz en inglés y sin caché ni red
(`_auto_translate = False`): el título salía «Abrir con...» y los botones «Solo
una vez» y «Siempre». Con red y traducción automática activada el diálogo se veía
en inglés porque cada `tr()` fallido pedía la traducción a Google y la guardaba
en `data/pm.data`; sin conexión volvía al español. Esa dependencia oculta es lo
que hacía pasar la prueba de cambio de idioma.

**Corrección y pruebas.** Nuevo grupo `openwith.*` (siete claves) en
`lang/es.json` y `lang/en.json`, con las doce capas de
`tools/translations_curated.py` y la regeneración de `lang/*.json` con
`python -m tools.generate_lang_files`. El diálogo usa las claves y reutiliza
`common.cancel` y `common.error`. Nueva prueba
`tests/test_openwith_dialog_i18n.py` (cuatro casos) que construye el diálogo en
inglés sin caché ni red y exige título, botones, distintivo y subtítulo; las
cuatro fallan con el código anterior. Suite completa: **1593 pasan**, 1 omitida
y 64 subtests; `pyflakes` y `py_compile` limpios.

**Pendiente.** Q-033 a Q-039 siguen sin respuesta. Nuevo caso de baja prioridad
en la cola, R-1d4a7f36: `editor.project` y `editor.project_header` siguen
valiendo «Project» en los doce idiomas. No se prepara release: hay cambios de
engine aprobados y sin implementar, y no ha pasado el periodo sin reportes
nuevos.

## Nonagésimo séptimo ciclo — 2026-11-29

**Triaje.** Sin respuestas nuevas del propietario en `CONFIRM.MD` (su último
commit sobre el archivo sigue siendo `0addecb`, verificado con la API de GitHub)
ni reportes externos nuevos. Los cinco bugs abiertos siguen bloqueados
(R-6d1e4a83 espera el desglose de Windows; R-7e3a1b95, la coreografía de Q-032;
R-6c2e4d91, Q-038; R-2f9b7c14, Q-036; y R-7f2b9c41, Q-034). El issue #27 sigue
preparado sin push.

**Decisión (marco del CEO).** Impacto bajo pero real —la cabecera del explorador
del editor se veía en español en los catorce idiomas—, riesgo casi nulo (una
clave de catálogo y una sustitución mecánica) y sin decisión pendiente: cae
dentro de Q-020, ya aprobada. Se cierra además la mejora R-1d4a7f36, que pedía
traducir `editor.project`/`editor.project_header`.

**Reproducción y causa raíz.** `pmCodeEditor.FileExplorer.set_project_path()`
escribía `self.header.setText("Sin proyecto")` en duro en la rama sin proyecto.
La clave `editor.no_project` existía en `lang/es.json` y `lang/en.json`, pero no
se usaba y valía «No project» en los doce catálogos no ingleses; `editor.project`
también seguía en inglés (sin uso actual). `editor.project_header` ya estaba
traducido, así que la nota anterior de R-1d4a7f36 era imprecisa en ese punto.
Reproducido con la interfaz en inglés y sin caché ni red: la cabecera decía
«Sin proyecto».

**Corrección y pruebas.** El panel usa `tr("editor.no_project")`. Nuevo bloque
`_EDITOR_LABELS` en `tools/translations_curated.py` con las dos claves en los
doce idiomas y regeneración de `lang/*.json` con
`python -m tools.generate_lang_files` (dos líneas por fichero; una en neerlandés,
donde «Project» es cognado). Nueva prueba
`tests/test_editor_file_explorer_i18n.py` (dos casos): construye el explorador en
inglés sin caché ni red y exige «No project», y comprueba las dos claves en los
catorce catálogos; ambos fallan con el código anterior. Suite completa: **1595
pasan**, 1 omitida y 64 subtests; `pyflakes` y `py_compile` limpios.

**Pendiente.** Q-033 a Q-039 siguen sin respuesta. La cola baja a 15 entradas
(5 bugs, 3 mejoras, 1 tarea externa y 6 cambios de engine). No se prepara
release: hay cambios de engine aprobados y sin implementar, y no ha pasado el
periodo sin reportes nuevos.

## Nonagésimo octavo ciclo — 2026-11-29

**Triaje.** Sin respuestas nuevas del propietario en `CONFIRM.MD` (su último
commit sobre el archivo sigue siendo `0addecb`, verificado con la API de GitHub)
ni reportes externos nuevos. Los cinco bugs abiertos siguen bloqueados
(R-6d1e4a83 espera el desglose de Windows; R-7e3a1b95, la coreografía de Q-032;
R-6c2e4d91, Q-038; R-2f9b7c14, Q-036; y R-7f2b9c41, Q-034). El issue #27 sigue
preparado sin push.

**Decisión (marco del CEO).** Impacto bajo pero real —los avisos del asistente
de creación se veían en español con la interfaz en otro idioma—, riesgo casi
nulo (ocho claves de catálogo y sustituciones mecánicas) y sin decisión
pendiente: cae dentro de Q-020, ya aprobada. Se descarta traducir el editor
completo porque el propietario lo considera «unusable» y pide retirarlo en
`bugs.txt` (Fase 3); no se invierte ahí hasta que decida.

**Reproducción y causa raíz.** `PackageTodoGUI._ejecutarCreacionProyecto()`
abría el aviso de sobrescritura con `"Proyecto Existente"` y
`f"La carpeta '{folder_name}' ya existe.\n¿Deseas sobrescribirla?"`, y el de
éxito con `"✅ Proyecto Creado"` y un mensaje en español; el error de
normalización usaba `"Error"`. `_ejecutarCreacionMexf()` repetía el patrón con
`"Archivo Existente"`, `"✅ Archivo Creado"` y sus mensajes. Ninguna de esas
cadenas pasaba por `tr()`, así que el asistente se quedaba en español en los
catorce idiomas. Los dos métodos son alcanzables desde el CLI en modo GUI
(`create_project` y `create_mexf` de `lib/cliHandler.py`).

**Corrección y pruebas.** Ocho claves nuevas en el grupo `create.*` de
`lang/es.json` y `lang/en.json` (`existing_project_title`,
`existing_project_message`, `created_title`, `created_message`,
`existing_file_title`, `existing_file_message`, `file_created_title` y
`file_created_message`), con las doce capas curadas en
`tools/translations_curated.py` y la regeneración de `lang/*.json` con
`python -m tools.generate_lang_files` (ocho líneas por fichero). Los diálogos
usan `tr(...)` y `.format(...)`; el título del error de normalización reutiliza
`common.error`. Los textos por defecto que se escriben dentro de `details.xml`
y del `.mexf` no cambian porque son datos del proyecto, no interfaz. Tres casos
nuevos en `tests/test_create_project_overwrite_guard.py`, con la interfaz en
inglés sin caché ni red: sobrescritura, éxito y los dos avisos MEXF; los tres
fallan con el código anterior. Suite completa: **1598 pasan**, 1 omitida y 64
subtests; `pyflakes` y `py_compile` limpios.

**Pendiente.** Q-033 a Q-039 siguen sin respuesta. La cola sigue en 15 entradas
(5 bugs, 3 mejoras, 1 tarea externa y 6 cambios de engine). No se prepara
release: hay cambios de engine aprobados y sin implementar, y no ha pasado el
periodo sin reportes nuevos.

## Nonagésimo noveno ciclo — 2026-11-29

**Triaje.** El run lo dispara un push a `main` de `JesusQuijada34`
(`501e5e0`, «Actualizar CONFIRM.MD», autoría verificada con la API de GitHub;
no es un push del bot). El commit sólo toca `CONFIRM.MD` y trae siete
respuestas: Q-033 `SÍ`, Q-034 A, Q-035 A, Q-036 A, Q-037 sólo rastreo por
fields, Q-038 B y Q-039 B. No hay issues ni reportes externos nuevos; la cola
sigue con los casos bloqueados por evidencia de Windows o por decisiones ya
respondidas.

**Decisión (marco del CEO).** Se eligen las tres respuestas de menor riesgo y
mayor valor verificable: Q-034 A (el updater de cada proyecto nunca pudo
aplicar una release, prioridad alta, autocontenido y comprobable con el updater
real), Q-035 A (el build headless compilaba con metadatos inválidos, cambio
pequeño con prueba directa) y Q-033 (ajuste de alcance sin código). Q-036 A es
un cambio visual amplio que exige verificación en Windows; Q-038 B y Q-039 B
tocan gestos y un canal entre procesos que no se pueden validar aquí; Q-037
sigue bloqueada sin la 3.2.6. Las cuatro quedan aprobadas y para ciclos
posteriores.

**Reproducción y causa raíz.**
- **R-7f2b9c41.** `updater.py --install <paquete>.iflapp` respondía «el paquete
  no es un .zip» porque `install_archive()` sólo conocía `zipfile`; las
  releases son contenedores `.iflapp` v2 (`IFLAPP2\0` + cabecera JSON + payload
  TAR/LZMA). El proyecto no llevaba ningún lector del contenedor.
- **Q-018.** Las dos rutas headless (`--buildthis` y `compile`) llamaban a
  `_validate_compiler_metadata()`, que sólo comprobaba el nombre canónico; una
  versión vacía o sin números llegaba al compilador, que caía a `v1.0` en
  silencio.

**Corrección y pruebas.**
- **Q-034 A.** `lib/makeselfEngine/templates.py` copia al proyecto
  `iflapp_format.py` —el mismo módulo de biblioteca estándar con el que
  PackageMaker empaqueta y verifica— en la creación y en la reparación cuando
  falta; `src/templates/project/updater.py.template` lo importa y
  `install_archive()` extrae `.iflapp` v2 (con `--password` opcional),
  conservando el ZIP histórico. Un contenedor corrupto se rechaza con `ERROR`
  y código 1. Cuatro casos nuevos en `tests/test_template_updater_iflapp.py`
  ejecutan el updater real de un proyecto creado con las plantillas (paridad
  byte a byte del lector, instalación normal, cifrada y corrupta); se actualiza
  `test_install_rejects_corrupt_iflapp_container`, que fijaba el contrato
  anterior.
- **Q-035 A.** `_validate_compiler_metadata()` llama a `validate_build_fields`
  antes de crear el compilador y aborta con `[ERROR] Metadatos de proyecto no
  válidos:` y código 1. Dos casos nuevos en `tests/test_build_validation.py`.
- **Q-033.** Sólo documentación: Q-012 queda sin hilo de guardado; del alcance
  original sólo siguen pendientes la barra marquee y PushBox.
- `tests/test_confirm_channel.py` acepta la anotación del propietario dentro de
  la casilla (`[X, A] SÍ`) y cuenta sólo la línea de respuesta, no las
  menciones en línea.
- Suite completa: **1604 pasan**, 1 omitida y 64 subtests; `pyflakes` y
  `py_compile` limpios.

**Pendiente.** Q-036 A, Q-037 (sólo rastreo por fields, bloqueada sin la 3.2.6),
Q-038 B y Q-039 B quedan aprobadas y sin implementar. La cola baja a 14
entradas (4 bugs, 3 mejoras, 1 tarea externa y 6 cambios de engine). No se
prepara release: hay cambios de engine aprobados y sin implementar, y no ha
pasado el periodo sin reportes nuevos.

## Centésimo ciclo — 2026-11-29

**Triaje.** Sin reportes nuevos (los issues #4 y #10–#27 siguen en el estado
del ciclo 99) ni respuestas nuevas del propietario: su último commit sobre
`CONFIRM.MD` sigue siendo `501e5e0`. La cola tenía tres bugs, y dos de ellos ya
tenían opción aprobada. Se elige **R-6c2e4d91** (Q-038 B): es un cambio pequeño,
localizado y verificable en offscreen, mientras Q-036 A (R-2f9b7c14) es un
cambio visual amplio que merece su propio ciclo y Q-037 sigue bloqueada sin la
3.2.6.

**Reproducción y causa raíz.**
- **R-6c2e4d91.** El doble clic de la titlebar llamaba a `toggle_maximize()`
  desde `WindowManagerBridge._wire_titlebar()` en el acto. La secuencia real de
  Qt para un triple clic es pulsación, doble clic y pulsación: el doble clic
  maximizaba y sólo después el filtro de `ImmersiveTitleBar` contaba el tercer
  gesto y entraba en inmersivo, de ahí el maximizado intermedio del reporte.
- La prueba existente `test_double_click_toggles_the_window` fijaba justo ese
  comportamiento (una llamada inmediata), así que se sustituye por las dos
  pruebas del contrato aprobado.

**Corrección y pruebas.**
- `WindowManagerBridge` gana `DOUBLE_CLICK_MAXIMIZE_DELAY_MS = 300`,
  `schedule_maximize()`, `cancel_pending_maximize()` y
  `_apply_pending_maximize()`; `install()` publica el puente en
  `window._pm_wm_bridge` e `ImmersiveTitleBar.enter()` cancela el temporizador
  cuando llega el tercer gesto. El temporizador tampoco maximiza si el modo
  inmersivo ya está activo.
- `tests/test_window_manager_bridge.py::ImmersiveDoubleClickTests`:
  `test_double_click_defers_the_maximize` y
  `test_third_gesture_cancels_the_deferred_maximize`. Ambas fallan con el código
  anterior; la segunda se comprobó además mutando la cancelación (el
  temporizador quedaba vivo y maximizaba al salir del inmersivo).
- Suite completa: **1605 pasan**, 1 omitida y 64 subtests; `pyflakes` y
  `py_compile` limpios. El entorno perdió `pytest`, `PyQt6`, las libs de Qt y
  `PyYAML`; se restauraron con `lib/requirements-dev.txt` y
  `libegl1 libgl1 libxkbcommon-x11-0`. Sin `PyYAML` fallaban 97 pruebas de
  `.mexf` y addons por una carencia del entorno, no del código.

**Pendiente.** Q-036 A (R-2f9b7c14, cambio visual amplio), Q-037 (sólo rastreo
por fields, bloqueada sin la 3.2.6) y Q-039 B (traer al frente la ventana ya
abierta) quedan aprobadas y sin implementar. La cola baja a 13 entradas
(3 bugs, 3 mejoras, 1 tarea externa y 6 cambios de engine). Queda pendiente la
verificación visual en Windows de R-6c2e4d91. No se prepara release: hay
cambios de engine aprobados y sin implementar, y no ha pasado el periodo sin
reportes nuevos.

## Centésimo séptimo ciclo — 2026-11-30

**Triaje.** Sin reportes nuevos: los issues #29 y #30 son los reportes
`StartupLag` del 2026-11-30 a las 02:57, anteriores a las mitigaciones de los
ciclos 105 y 106, y ya tienen respuesta; el issue #10 se cerró y se reabrió 32
segundos después sin comentario nuevo. Sin respuestas nuevas en `CONFIRM.MD`
(el último commit del propietario sigue siendo `501e5e0`). De la cola, el único
bug (R-7e3a1b95) sigue bloqueado por Q-032 y R-7c4b9e36 por la 3.2.6. Se elige
**Q-039 B**, una mejora aprobada, pequeña y verificable en offscreen. Además, la
suite base fallaba de forma intermitente en `test_patch_watch_ui`; se corrige el
aislamiento de su fixture en el mismo ciclo.

**Reproducción y causa raíz.**
- **Q-039 B.** El cerrojo de `lib/single_instance.py` ya rechazaba el segundo
  arranque, pero `claim_or_exit()` sólo escribía por `stderr`; en un ejecutable
  de Windows sin consola el usuario no veía nada. Faltaba el canal entre
  procesos que eligió el propietario (opción B).
- **Test intermitente.** El fixture de `tests/test_patch_watch_ui.py` quitaba el
  interruptor `PM_PATCH_CHECK` antes de construir la ventana, así que el
  arranque lanzaba una consulta real si `should_check` lo permitía. Ese hilo
  competía con el que lanza el test manual: si seguía vivo, `_check_patches_now()`
  no abría otro y el estado real (`up_to_date`) acababa encima del esperado
  (`available`). Aislado pasaba; en la suite completa fallaba según el orden.

**Corrección y pruebas.**
- `lib/single_instance.py`: `activation_name()` deriva el nombre del canal de la
  ruta del cerrojo; `start_activation_server(callback)` escucha con
  `QLocalServer` y llama al callback; `notify_running_instance()` envía
  `activate`; `claim_or_exit()` avisa por el canal antes de salir.
- `packagemaker.py`: `PackageTodoGUI.install_activation_server()` (idempotente y
  sólo con la guarda activa) y `bring_to_front()` restauran, muestran, suben y
  enfocan la ventana; `main()` lo instala al crear la ventana.
- `tests/test_single_instance_activation.py` (6 casos): nombre del canal,
  callback, proceso aparte, ventana real y `claim_or_exit`. Sin Qt se mantiene el
  aviso por `stderr`.
- `tests/test_patch_watch_ui.py`: el fixture bloquea `should_check` y fija
  `check_for_patch` antes de crear la ventana.
- Suite completa: **1.632 pasan**, 1 omitida y 64 subtests; `pyflakes` y
  `py_compile` limpios. La suite base tenía 1.625 pasan y el caso intermitente
  fallaba; ahora pasa de forma determinista.

**Pendiente.** Q-037 (sólo el rastreo por fields) sigue bloqueada sin la 3.2.6;
R-7e3a1b95 espera la captura de Windows y la coreografía de Q-032; R-6d1e4a83
sigue en observación hasta el próximo `StartupLag`. Queda pendiente probar
Q-039 B en un ejecutable de Windows. No se prepara release: hay cambios de
engine aprobados y sin implementar, y no ha pasado el periodo sin reportes
nuevos.

## Centésimo noveno ciclo — 2026-11-30

**Triaje.** Sin reportes nuevos ni respuestas nuevas en `CONFIRM.MD` (el último
commit del propietario sigue siendo `501e5e0`). El único bug de la cola
(R-7e3a1b95) sigue bloqueado por la coreografía de Q-032 y la captura de
Windows. De los cambios de engine pendientes se elige **Q-037**, cuya única
parte aprobada —«solo el rastreo de proyectos basado en los fields»— no toca el
método de compilación, el formato del paquete ni el blindaje, y se puede
verificar en offscreen. Las otras cinco aprobaciones (Q-023, Q-024, Q-025,
Q-028, Q-031) son refactorizaciones de alto riesgo y merecen ciclos propios.

**Reproducción y causa raíz.** `lib/project_locator.locate_project()` tomaba la
identidad del nombre de la carpeta cuando era canónico y sólo leía
`details.xml` como respaldo; el campo `version` se cargaba pero no se comparaba
y la plataforma se comparaba en crudo. Con dos proyectos del mismo
publisher/app en versiones distintas, el build elegía el de fecha de
modificación más reciente, no el pedido, y un alias de plataforma del formulario
(`Linux`, `Windows`, `multi`) no coincidía con el valor canónico del campo. Es
el comportamiento que el propietario describe en el issue #26 y en `bugs.txt`
(«armaba el nombre completo canónico y buscaba entre las carpetas del proyecto a
ver si los datos coincidían exactamente»).

**Corrección y pruebas.**
- `lib/project_locator.py`: `locate_project()` acepta `version` y hace dos
  pasadas —campos de `details.xml` primero, nombre de carpeta como respaldo—.
  `_matches_fields()`/`_matches_folder()` normalizan publisher, app y plataforma
  con `ProjectNameFormatter` (alias incluidos); `_version_key()` compara
  componentes numéricos, así que `1.0` y `1.0.0` son la misma versión. Sin
  coincidencia de versión, o sin versión pedida, gana el proyecto más reciente.
- `lib/blindcubeEngine/BuildThread.py`: pasa `self.version` al localizador y
  deja el proyecto elegido en `self.repo_path`.
- `lib/cliHandler.py`: `compile_project` y `buildthis` pasan `version_base`.
- `tests/test_project_locator_fields.py` (9 casos): los campos mandan sobre la
  carpeta, la carpeta repara campos malos, alias de plataforma, elección por
  versión, `1.0` == `1.0.0`, versión con la marca temporal del `details.xml`,
  respaldo al más reciente y el cableado de `BuildThread`. Siete fallan con el
  código anterior.
- Prueba de extremo a extremo: dos proyectos creados con el CLI (`v1.0` y
  `v2.0`); pedir `1.0` elige el primero, `2.0` y `2.0.0` el segundo y una
  versión inexistente cae al más reciente. Esa comprobación destapó que el
  `details.xml` guarda `vX.x-YY.MM-HH.MM` y que la marca temporal se contaba
  como versión; `_version_key()` la descarta con `normalize_version_base()`.
- Suite completa: **1.652 pasan**, 1 omitida y 64 subtests; `pyflakes` y
  `py_compile` limpios.

**Pendiente.** El método de compilación de la 3.2.6 sigue bloqueado: hace falta
la versión o los módulos exactos y una traza del fallo (Q-037). R-7e3a1b95
espera la captura de Windows; R-6d1e4a83 sigue en observación hasta el próximo
`StartupLag`. No se prepara release: quedan cambios de engine aprobados y sin
implementar y no ha pasado el periodo sin reportes nuevos.

## Centésimo décimo ciclo — 2026-11-30

**Triaje.** Sin reportes nuevos ni respuestas nuevas en `CONFIRM.MD` (0
preguntas pendientes). Los issues #29 y #30 son los reportes `StartupLag` de las
02:57 y ya tienen respuesta de los ciclos 105 y 106; su commit (`9868121` y
`34b5b35`) es **anterior** a las mitigaciones (`3b5b213`, `e8c4e19`), así que no
aportan medición nueva: el próximo reporte dirá cuánto bajó `ventana`. No hay
pull requests abiertos. `bugs.md` no tiene bugs abiertos ni mejoras pendientes;
sólo el bug bloqueado R-7e3a1b95 y los cambios de engine aprobados.

**Mejora elegida (rendimiento del arranque, categoría 1).** La fase «fuente»
costaba 1,23 s en el equipo del reporte. Evidencia: `app_font()` se resuelve
tres veces al arrancar y cada resolución enumeraba todas las familias dos veces
(`resolve_family()` + respaldo de `_preferred_family()`) y releía y hasheaba los
~4 MB de `data/fonts` (`load_cached_fonts()` verificaba cada archivo con
SHA-256 en cada llamada). Medición offscreen: **6** enumeraciones de familias y
**15** verificaciones de archivo por arranque.

**Corrección y pruebas.**
- `lib/font_manager.py`: `installed_system_families()` cachea el conjunto por
  proceso y lo invalida al registrar una fuente; `load_cached_fonts()` recuerda
  la firma (ruta, tamaño, mtime) de la caché y sólo re-escanea si cambia.
- `lib/fluent_theme.py`: `_installed_families()` usa esa caché en lugar de
  volver a enumerar; `packagemaker.py` (`_ui_font_for_family`) también.
- Resultado medido: **1** enumeración y **5** verificaciones por arranque; la
  construcción de la ventana 0,169 s → 0,120 s en la misma medición.
- `tests/test_font_startup_caching.py` (4 casos): una sola enumeración en
  `app_font()`+`app_font()`+`code_font()`, un solo hash por archivo, re-escaneo
  al aparecer una fuente y re-enumeración al registrar una familia. Tres de los
  cuatro fallan con el código anterior.
- Suite completa: **1.656 pasan**, 1 omitida y 64 subtests; `pyflakes` y
  `py_compile` limpios.

**Cierre de issues.** El issue #13 queda cerrado: sus tres peticiones están en
`main` y probadas (ventanas sueltas del arranque, R-6c4d1f87; duración mínima
del splash y reporte de tirones, Q-027; splash dentro de la ventana, Q-032).

**Pendiente.** R-7e3a1b95 espera la captura de Windows; R-6d1e4a83 y R-4f9c2b71
siguen en observación hasta el próximo `StartupLag`; el método de compilación de
la 3.2.6 (Q-037) sigue bloqueado sin la versión o la traza. No se prepara
release: quedan cambios de engine aprobados y sin implementar y no ha pasado el
periodo sin reportes nuevos.

## Centésimo undécimo ciclo — 2026-11-30

**Triaje.** Sin reportes nuevos ni respuestas nuevas en `CONFIRM.MD` (0
preguntas pendientes; el último commit del archivo es la cabecera del ciclo 110,
`00e6faa`, sin respuestas). Los issues #29 y #30 siguen siendo los reportes
`StartupLag` de las 02:57, anteriores a las mitigaciones de los ciclos 105, 106
y 110, y ya tienen respuesta. No hay pull requests abiertos. `bugs.md` no tiene
bugs abiertos ni mejoras pendientes: sólo el bug bloqueado R-7e3a1b95 y los
cambios de engine aprobados.

**Bug elegido (CLI de compilación, categoría 2).** Al probar el build headless
de extremo a extremo con un proyecto creado por el CLI, `python packagemaker.py
--compiler zipapp compile …` eligió Nuitka y falló en Linux sin `patchelf`
(`[ERROR] Nuitka terminó con código 1`) aunque `zipapp` estaba disponible.

**Causa raíz.** La rama del subcomando `compile` en `CLIHandler.get_action()`
copiaba a las opciones de la acción sólo `scripts` y `optimize`. Los flags
globales `--compiler`, `--output`, `--platform`, `--engine`, `--password`,
`--no-sandbox`, `--dropper` y `--harden` se quedaban en el parser y nunca
llegaban a `handle_cli_action`; `--compile-project` y `--buildthis` sí los
reenviaban, así que el mismo flag funcionaba o se ignoraba según la invocación.

**Corrección y pruebas.**
- `lib/cliHandler.py`: la rama `compile` reenvía los ocho flags. El manejador
  `compile_project` usa la salida explícita (`--output`) o la compartida con
  `--buildthis`, la plataforma pedida (`--platform`) o la del sistema, y
  resuelve el motor con `_resolve_compiler_name()` (el backend del motor manda
  sobre `--compiler`; sin motor, se usa el backend pedido). La misma función
  sustituye el bloque duplicado de `buildthis`.
- `tests/test_cli_compile_backend_options.py` (5 casos): reenvío de los flags,
  valores por defecto y precedencia motor → backend. Los 5 fallan con el código
  anterior.
- Prueba de extremo a extremo: `--compiler zipapp --output /tmp/pmout compile
  …` eligió `zipapp`, escribió el `.iflapp` en `/tmp/pmout` y salió con código
  0; el paquete se inspeccionó con `--inspect`.
- Suite completa: **1.661 pasan**, 1 omitida y 64 subtests; `pyflakes` y
  `py_compile` limpios.

**Cierre.** R-6b2f4d18 archivado en `docs/bugs_resueltos.md` (217 entradas) y en
`CHANGELOG.md`. No era una entrada de `bugs.md`, así que la cola no cambia de
tamaño: sigue sólo con lo pendiente.

**Pendiente.** R-7e3a1b95 espera la captura de Windows; R-6d1e4a83 y R-4f9c2b71
siguen en observación hasta el próximo `StartupLag`; el método de compilación de
la 3.2.6 (Q-037) sigue bloqueado sin la versión o la traza. No se prepara
release: quedan cambios de engine aprobados y sin implementar y no ha pasado el
periodo sin reportes nuevos.

## Centésimo duodécimo ciclo — 2026-11-30

**Triaje.** Sin reportes nuevos ni respuestas nuevas en `CONFIRM.MD` (0
preguntas pendientes). Los issues #19, #29 y #30 siguen siendo reportes
`StartupLag` ya respondidos y anteriores a las mitigaciones de los ciclos 105,
106 y 110; los issues #4, #10, #11, #14, #17 y #26 son el backlog de engine
aprobado o bloqueado. No hay pull requests abiertos. `bugs.md` no tiene bugs
abiertos ni mejoras pendientes: sólo R-7e3a1b95 (bloqueado) y los cambios de
engine aprobados. Suite de partida: **1.661 pasan**, 1 omitida y 64 subtests;
`pyflakes` y `py_compile` limpios.

**Bug elegido (CLI, categoría 2).** Siguiendo la línea del ciclo 111, al probar
el CLI de extremo a extremo aparecieron dos fallos de la misma familia en
posiciones opuestas:

- `python packagemaker.py --platform Linux create …` creaba la carpeta
  `…-Knosthalij` en Linux: el `--platform` global se perdía.
- `python packagemaker.py compile --compiler zipapp …` abortaba con
  `error: unrecognized arguments: --compiler zipapp`.

**Causa raíz.** argparse aplica los defaults del subparser sobre el mismo
namespace, así que el `default='win'` y el `default=False` que el subparser
`create` daba a `--platform` y `--headless` pisaban el valor que ya había leído
el parser principal. En sentido contrario, los ocho flags del build sólo se
registraban en el grupo global, de modo que el subcomando `compile` no los
aceptaba.

**Corrección y pruebas.**
- `lib/cliHandler.py`: nuevo `_add_build_arguments()` que registra `--output`,
  `--platform`, `--compiler`, `--engine`, `--password`, `--no-sandbox`,
  `--dropper` y `--harden` en el grupo global y en el subcomando `compile`; en
  el subcomando con `default=argparse.SUPPRESS` para que un flag ausente no
  borre el valor del parser principal. `create`/`compile`/`moonfix` aceptan
  `--headless` con el mismo criterio y `create` conserva su default de Windows
  cuando no se pide plataforma.
- `tests/test_cli_subcommand_flag_placement.py` (8 casos; 4 fallan con el código
  anterior): flags del build después de `compile`, flags globales que sobreviven
  a los defaults del subparser, valores por defecto, `--platform` antes y
  después de `create`, y `--headless` en las tres posiciones.
- Prueba de extremo a extremo: `--platform Linux create …` produjo
  `Acme.plattest.v1.0.0-26.11-20.08-Danenone` (antes `-Knosthalij`) y
  `compile --compiler zipapp --output /tmp/pmout --no-sandbox …` escribió el
  `.iflapp` con código 0; `--inspect` mostró `platform Danenone`.

**Cierre.** R-8b1d4e62 archivado en `docs/bugs_resueltos.md` (218 entradas) y en
`CHANGELOG.md`. No era una entrada de `bugs.md`, así que la cola no cambia de
tamaño: sigue sólo con lo pendiente.

**Pendiente.** R-7e3a1b95 espera la captura de Windows; R-6d1e4a83 y R-4f9c2b71
siguen en observación hasta el próximo `StartupLag`; el método de compilación de
la 3.2.6 (Q-037) sigue bloqueado sin la versión o la traza. No se prepara
release: quedan cambios de engine aprobados y sin implementar y no ha pasado el
periodo sin reportes nuevos.

## Centésimo decimotercer ciclo — 2026-12-01

**Triaje.** Sin reportes nuevos ni respuestas nuevas en `CONFIRM.MD` (0
preguntas pendientes). Los issues #19, #29 y #30 siguen siendo reportes
`StartupLag` ya respondidos y anteriores a las mitigaciones de los ciclos 105,
106 y 110; el resto del backlog es engine aprobado o bloqueado. No hay pull
requests abiertos. La cola de `bugs.md` mantiene sus 7 entradas: el bug
R-7e3a1b95 bloqueado por Q-032 y seis cambios de engine.

**Trabajo elegido (Q-020, mejora normal de i18n).** El propietario reportó que
al cambiar de idioma parte de la interfaz sigue en español. Quedaban textos
fijos en las ventanas del updater y en la consola de instalación, que se
muestran al actualizar o instalar un paquete:

- `lib/coreUpdater/windows.py`: «System Updater», «Actualizando {app}»,
  «Preparando...», «Ocultar», «Instalador IFLAPP», «Instalando paquete...»,
  «Destino: …», «Paquete instalado», «Términos de Licencia», «📜 Términos de
  Licencia - {app}», «He leído y acepto los términos de licencia», «Rechazar y
  Salir», «Aceptar y Continuar ✓», «Instalador Setup», «Instalando desde
  setup...», «Archivo: …» y «Setup instalado».
- `lib/coreUpdater/installConsoleDialog.py`: «Limpiar Consola».

**Corrección.** 18 claves nuevas en `lang/es.json` y `lang/en.json`
(`updater.*` e `install_console.clear`), traducidas a los 12 idiomas restantes
en `tools/translations_curated.py` (`_UPDATER_LABELS`) y volcadas con
`python -m tools.generate_lang_files`. Los widgets pasan a `tr()` y conservan
los marcadores `{app}`, `{path}` y `{name}`.

**Pruebas.** `tests/test_updater_windows_i18n.py` construye las cuatro ventanas
y la consola con la interfaz en inglés y sin red, y exige los textos ingleses
del catálogo; además verifica que las 18 claves existen en los 14 catálogos,
que ninguna queda en inglés (salvo «File» en italiano, cognado real) y que los
marcadores sobreviven. `tests/test_i18n_curated.py` recibió ese cognado en
`_IDENTICAL_BY_DESIGN`. Suite completa, `pyflakes` y `py_compile` limpios.

**Cierre.** Q-020 avanza otro tramo y sigue «aplicado en parte» en `bugs.md` y
`CONFIRM.MD`; no hay entrada de bug que purgar. No se prepara release: quedan
cambios de engine aprobados y sin implementar y no ha pasado el periodo sin
reportes nuevos.

**Pendiente.** R-7e3a1b95 espera la captura de Windows; R-6d1e4a83 y R-4f9c2b71
siguen en observación hasta el próximo `StartupLag`; el método de compilación de
la 3.2.6 (Q-037) sigue bloqueado sin la versión o la traza.

## Centésimo decimocuarto ciclo — 2026-12-01

**Triaje.** Sin reportes nuevos: el último issue (#30) y su último comentario
son del 2026-11-30, anteriores al ciclo 113, y no hay pull requests abiertos.
`CONFIRM.MD` sigue con 0 preguntas pendientes y ninguna respuesta nueva del
propietario. La cola de `bugs.md` mantiene sus 7 entradas (R-7e3a1b95 bloqueado
y seis cambios de engine); no queda ninguna mejora pendiente aparte de Q-020,
que sigue «aplicado en parte».

**Trabajo elegido (Q-020, mejora normal de i18n).** Auditoría en ejecución de
todas las páginas y de las diez páginas de detalle de Configuración, en los dos
sentidos del cambio de idioma. Las páginas principales ya estaban cubiertas por
los ciclos anteriores; el hueco estaba en Configuración.

**Causa raíz (dos defectos encadenados).**

1. `SettingsPanel` construye sus diez páginas de detalle de una vez en
   `__init__`, pero sólo las emparenta con el `SettingsNavigator` al abrirlas.
   `apply_ui_language()` retraduce con `retranslate_tree()`, que recorre el
   árbol de la ventana: una página abierta por primera vez *después* del cambio
   de idioma conservaba el idioma en el que se construyó.
2. `section_caption()` guardaba el rótulo ya pasado a mayúsculas
   (`text.upper()`). El índice inverso de `lib/live_i18n.py` resuelve por valor,
   así que «APARIENCIA» no encontraba su clave y el rótulo nunca se traducía;
   al retraducir el resto de la página, el encabezado quedaba en el idioma
   anterior (o mezclaba mayúsculas y minúsculas si se forzaba).

**Corrección.**

- `lib/settings_cards.py`: `section_caption()` devuelve ahora un
  `SectionCaption` que guarda el texto sin transformar (`_source`) y aplica
  `.upper()` sólo al pintarlo; su `retranslate()` resuelve la clave con
  `translated_text()` y vuelve a fijar el texto con el formato intacto.
- `lib/settings_panel.py`: nuevo `_retranslate_pages()`, llamado desde
  `retranslate()`, que recorre `root_page` y **todas** las entradas de
  `self._pages` (emparentadas o no) con `retranslate_tree()` y retraduce sus
  `SectionCaption`. Sólo trabaja cuando el idioma cambió (`_translated_language`),
  así que el arranque no paga el recorrido.

**Pruebas.** `tests/test_settings_language_switch.py` (3 casos, los tres fallan
con el código anterior): las diez páginas de detalle quedan en inglés sin
abrirlas, los rótulos conservan mayúsculas al ir y volver (APPEARANCE ↔
APARIENCIA) y una página abierta después del cambio ya se muestra traducida.
Verificado además a mano con es → en → fr → ja → es. Suite completa: 1.680
casos y 1 omitido; `pyflakes` limpio.

**Cierre.** Q-020 avanza otro tramo y sigue «aplicado en parte». No hay entrada
de bug que purgar (R-7e3a1b95 sigue bloqueado). No se prepara release: quedan
cambios de engine aprobados y sin implementar y no ha pasado el periodo sin
reportes nuevos.

**Pendiente.** R-7e3a1b95 espera la captura de Windows; R-6d1e4a83 y R-4f9c2b71
siguen en observación hasta el próximo `StartupLag`; el método de compilación de
la 3.2.6 (Q-037) sigue bloqueado sin la versión o la traza.

## Centésimo decimosexto ciclo — 2026-12-01

**Punto de partida.** Sin reportes nuevos desde el issue #33 (ciclo 115), sin
pull requests abiertos y sin respuestas nuevas en `CONFIRM.MD` (último commit
del archivo: `976c3c9`, sólo cabecera). La cola tenía 1 bug bloqueado
(R-7e3a1b95) y 7 cambios de engine pendientes. La verificación de partida
pasó limpia: 1.685 casos, 1 omitido, 64 subtests, `pyflakes` y `py_compile`.

**Trabajo elegido.** El tramo reproducible de R-7e3a1b95 (issue #17): el
landing de login se subía por encima del splash y tapaba la cortina.

**Causa raíz.** El splash y el landing son hermanos de `content_container`.
`show_github_landing()` → `_set_landing_lock(True)` → `lock_to_parent()` subían
el landing, y nada devolvía el splash a la primera capa. El splash era una
variable local de `main()`, así que la ventana no podía volver a subirlo. El
mismo orden se rompía al redimensionar o maximizar con el landing activo:
`resizeEvent` y el reajuste diferido de `showEvent` volvían a subir el landing
después del filtro de `Resize` del `content_container`.

**Corrección.** `main()` deja la referencia en `main_window._pm_splash` y la
suelta al recibir `finished`. Nuevo `PackageTodoGUI._raise_splash_over_landing()`
que sube la cortina mientras siga visible, llamado tras mostrar y bloquear el
landing, en el filtro de `Resize` del `content_container` y en
`_lock_landing_under_the_splash()`, que unifica `resizeEvent` y el reajuste
diferido de `showEvent`.

**Pruebas.** `tests/test_splash_curtain_order.py` (4 casos): los cuatro fallan
con el código anterior porque el landing quedaba como hijo superior y recibía
el punto central del contenedor. Suite completa: 1.689 casos, 1 omitido y 64
subtests; `pyflakes` y `py_compile` limpios. Queda pendiente la comprobación
visual en Windows.

**Cierre.** R-2c7d9f41 se archiva en `docs/bugs_resueltos.md` y
`CHANGELOG.md`; su seguimiento pasa a `docs/bugs_en_observacion.md`.
R-7e3a1b95 sigue en la cola, bloqueado en parte: falta la captura del arranque
completo en el equipo del reporte. No se prepara release: quedan cambios de
engine aprobados y sin implementar y no ha pasado el periodo sin reportes
nuevos.

**Pendiente.** R-7e3a1b95 espera la captura de Windows; R-6d1e4a83,
R-4f9c2b71 y R-2c7d9f41 siguen en observación; el método de compilación de la
3.2.6 (Q-037) sigue bloqueado sin la versión o la traza.

## Centésimo decimoséptimo ciclo — 2026-12-01

**Punto de partida.** Sin reportes nuevos desde el issue #33 (ciclo 115), sin
pull requests abiertos y sin respuestas nuevas en `CONFIRM.MD` (último commit
del archivo: `69cd280`, sólo cabecera). La cola tenía 1 bug bloqueado
(R-7e3a1b95) y 7 cambios de engine pendientes. La verificación de partida pasó
limpia: 1.689 casos, 1 omitido, 64 subtests, `pyflakes` y `py_compile`.

**Trabajo elegido.** Un fallo de CLI detectado al probar los comandos headless:
`python packagemaker.py --version` no mostraba la versión; ejecutaba el updater.
Es el punto 2 del marco del CEO (CLI roto) y no toca el motor.

**Causa raíz.** `CLIHandler._setup_arguments()` sólo declaraba
`--app-version` y `--version-update`. Con `allow_abbrev` activo (el valor por
defecto de `argparse`), `--version` era un prefijo válido de
`--version-update` y se resolvía como tal. En un equipo con release nueva, un
`--version` podía descargar y reemplazar la instalación sin pedirlo.

**Corrección.** `--app-version` y `--version` comparten `dest='app_version'`, así
que ambos imprimen la versión canónica de `details.xml`; `--version-update`
sigue siendo el único que consulta y aplica actualizaciones. El `--version` de
los subcomandos `create`/`compile`/`moonfix` (versión del proyecto) no cambia.

**Pruebas.** `tests/test_cli_version_reporting.py`: `--version` por subprocess y
el parseo directo fallan con el código anterior; el caso del subcomando
conserva la lectura de la versión del proyecto. Suite completa: 1.692 casos, 1
omitido y 64 subtests; `pyflakes` y `py_compile` limpios.

**Cierre.** R-4d2a7e18 se archiva en `docs/bugs_resueltos.md` y `CHANGELOG.md`.
No hay entrada que purgar en `bugs.md` porque no estaba en la cola. No se
prepara release: quedan cambios de engine aprobados y sin implementar y no ha
pasado el periodo sin reportes nuevos.

**Pendiente.** R-7e3a1b95 espera la captura de Windows; R-6d1e4a83,
R-4f9c2b71 y R-2c7d9f41 siguen en observación; el método de compilación de la
3.2.6 (Q-037) sigue bloqueado sin la versión o la traza.

## Centésimo trigésimo séptimo ciclo — 2026-12-02

**Punto de partida.** Sin reportes externos nuevos desde el ciclo 136: el issue
#37 espera el próximo `StartupLag`, el #45 (Q-042) sigue en cola por indicación
del propietario y el resto de issues abiertos son cambios de engine ya
registrados. Sin pull requests abiertos y sin respuestas nuevas en
`CONFIRM.MD`. Verificación de partida: 1.819 casos, 1 omitido, 64 subtests,
`pyflakes` limpio.

**Trabajo elegido.** Cerrar el tramo del editor que quedaba de **Q-020**
(issue #14): el diálogo de configuración de Python portable, los selectores de
archivo y carpeta, la lista de intérpretes y la posición del cursor seguían con
texto fijo. Es una mejora normal de i18n, sin cambios de motor.

**Corrección.** 21 claves `editor.*` nuevas en `tools/translations_editor.py`,
generadas en los 14 catálogos. `pmCodeEditor.PythonSetupDialog` traduce título,
explicación, aviso de Windows, opciones, radios, botones y los estados de
descarga/error; `EditorWindow` traduce los rótulos de los diálogos de archivo,
el tipo de archivo «Texto», las cinco etiquetas de intérprete, «Usar
seleccionado» y «Ln {line}, Col {col}».

**Pruebas.** Tres nuevas en `tests/test_editor_dialogs_i18n.py`: el diálogo de
Python en inglés, la lista de intérpretes y el cursor, y una guarda contra los
literales fijos. Suite completa: 1.822 casos, 1 omitido, 64 subtests;
`pyflakes` y `py_compile` limpios.

**Cierre.** Q-020 pasa al Historial de `CONFIRM.MD` y su ficha completa queda en
`docs/archive/confirm_history.md`; la fila de `bugs.md` se marca como completa.
No hay bug que purgar. No se prepara release: siguen pendientes cambios de
engine aprobados y no ha pasado el periodo sin reportes nuevos.

**Pendiente.** R-7e3a1b95 espera la captura de Windows; R-6d1e4a83 espera el
próximo `StartupLag`; Q-042 espera respuesta del propietario.

## Centésimo trigésimo octavo ciclo — 2026-12-03

**Punto de partida.** Cinco issues nuevos desde el ciclo 137: #48 (AIDE),
#49 (Configuración → Notificaciones y avisos), #50, #51 y #52 (`StartupLag`).
Sin pull requests abiertos y sin respuestas nuevas en `CONFIRM.MD`.

**Trabajo elegido.** Los cinco son bugs o mejoras normales, sin cambios de
motor. Se atienden en un solo ciclo porque comparten el arranque y la
configuración.

**Corrección.**
- **#48 / R-6b8d4a21.** `_new_copilot_client()` tolera las dos firmas del SDK:
  intenta `CopilotClient()` y sólo reintenta con `mode="copilot-cli"` si el
  `TypeError` menciona `mode`.
- **#49 / R-4a7c2e91.** El selector PushBox/iOS se mueve a Notificaciones y
  avisos y `_notify_user()` lo aplica; el aviso de parches describe la consulta
  al arrancar y los 2 min del modo en vivo; la fuente elegida actualiza la pila
  de `design_tokens` y `fluent_theme`, reaplica la hoja global y repinta los QSS
  locales.
- **#50 y #52 / R-2f8d6c14.** `StartupTimeline.reset()` descarta la espera
  mínima del splash antes de medir `notificaciones`, y `total()` la excluye.
  El #51 («fuente» 13,79 s) queda bajo R-6d1e4a83: es coste real, no pacing.

**Pruebas.** Nuevas pruebas en `test_aide_backend.py`,
`test_startup_timing.py`, `test_settings_fonts_and_notifications.py`,
`test_pushbox_notifications.py` y `test_design_system_phase3.py`. Suite
completa: 1.832 casos, 2 omitidos, 64 subtests; `pyflakes` y `py_compile`
limpios.

**Cierre.** #48, #49, #50 y #52 quedan comentados, verificados y cerrados; #51
se comenta con el diagnóstico y sigue abierto. R-6b8d4a21 y R-2f8d6c14 se
archivan en `docs/bugs_resueltos.md`; R-4a7c2e91 y R-2f8d6c14 quedan además en
`docs/bugs_en_observacion.md` hasta la confirmación visual/`StartupLag` en
Windows. Commit `12202c4` publicado en `main`. No se prepara release: no ha
pasado el periodo sin reportes nuevos y quedan cambios de engine aprobados sin
implementar.

**Pendiente.** R-7e3a1b95 espera la captura de Windows; R-6d1e4a83 espera el
próximo `StartupLag` (incluye el #51); Q-042 espera respuesta del propietario.

## Centésimo cuadragésimo ciclo — 2026-12-03

**Objetivo.** Avanzar R-6d1e4a83 (issue #51) sin tocar el motor: el tramo
«ventana» (10,98 s) no decía qué parte del marco pesaba y los iconos se
renderizaban en cada petición.

**Cambios.**
- **Desglose.** `packagemaker.py` cierra `ventana_titlebar` (ventana, titlebar,
  puentes e inmersivo) y `ventana_sidebar` (sidebar, iconos y tirador);
  `ventana_armazon` queda para el stack y la primera pasada del tema. Las
  etiquetas están en los 14 catálogos (es/en en el catálogo base; los otros 12
  en `REPORT_CURATED`).
- **Iconos.** `lib/app_icons.get_sidebar_icon()` cachea el `QPixmap` en
  `QPixmapCache` por icono, tamaño y tema; la caché se vacía si cambia la
  `QApplication` (weakref, sin retenerla).

**Pruebas.** `test_sidebar_icons_render_once_per_key_size_and_theme` y el orden
de tramos en `test_window_measures_its_inner_phases_in_order`; la prueba de
etiquetas recorre los 14 catálogos. Suite completa: 1836 pasan, 1 omitida, 64
subtests; `pyflakes` y `py_compile` limpios.

**Cierre.** Commit `528c0ba` en `main`; #51 y #37 comentados con el nuevo
desglose. R-6d1e4a83 sigue pendiente del próximo `StartupLag`. No se prepara
release: quedan cambios de engine aprobados sin implementar y el periodo sin
reportes nuevos no se ha cumplido.

## Centésimo cuadragésimo primer ciclo — 2026-12-03

**Objetivo.** Auditoría interna de la interfaz: comprobar que el acento elegido
en Configuración → Apariencia llega a todos los controles que lo usan, sin tocar
el motor ni abrir trabajo de engine.

**Hallazgo.** **R-5c8a2f14.** `apply_theme` de `lib/page_action_bar.py`
repintaba la píldora, el título, el subtítulo y los botones de cada barra, pero
no avisaba a la `ActivityBar`. La barra fina, siempre visible con un tinte del
acento, conservaba el color anterior hasta reiniciar. Reproducido con
`#ff6b00` → `#FF5500`: el botón cambiaba y `activity_bar._accent` no.

**Cambio.** `_apply_bar_theme()` llama a `activity.set_accent(accent)` con la
misma guarda que el resto de la barra. Prueba nueva
`test_theme_refresh_updates_the_marquee_accent`; falla con el código anterior y
pasa con el arreglo. `tests/test_activity_bar_and_subtitle.py`: 11 pasan.

**Cierre.** Bug normal, probado y publicado en `main`; se archiva en
`docs/bugs_resueltos.md` y no entra en `bugs.md`. No se prepara release: siguen
cambios de engine aprobados sin implementar y el periodo sin reportes nuevos no
se ha cumplido. R-7e3a1b95 espera captura de Windows; R-6d1e4a83 espera el
próximo `StartupLag`; Q-042 espera respuesta del propietario.

## Centésimo cuadragésimo segundo ciclo — 2026-12-03

**Objetivo.** Auditoría interna de la interfaz: comprobar que las preferencias
de Configuración → Apariencia llegan de verdad a los controles que las
consumen, sin tocar el motor.

**Hallazgo.** **R-8d4f1c62.** El control «Grosor borde activo (sidebar)»
(`sidebar_accent_width`, 0–8 px) no tenía efecto. `lib/SidebarItem.py` pintaba
el indicador con `SIDEBAR_INDICATOR_WIDTH` (3 px) fijos, y `apply_theme()`
sólo pasaba el valor a `sidebar_button_stylesheet()` en la rama de botones
**sin** `set_dark`, que ya no se ejecuta porque todos los ítems del sidebar son
`SidebarItem`. Además, `settings_appearance_state()` convertía `0` en `3` con
`or 3`: mover el control de 3 a 0 ni siquiera pedía repintado.

**Cambio.** `SidebarItem.set_indicator_width()` y `_indicator_rect()` pintan
el indicador con el ancho pedido; `0` lo oculta sin apagar la animación.
`apply_theme()` propaga el valor a cada ítem y
`settings_appearance_state()` conserva el 0 (`max(0, …)`). El valor por
defecto sigue siendo el token. Pruebas nuevas: `SidebarIndicatorWidthTests`
(5 casos) y dos de integración con la ventana real; las 7 fallan con el código
anterior y pasan con el arreglo.

**Cierre.** Suite completa: 1844 pasan, 1 omitida, 64 subtests; `pyflakes` y
`py_compile` limpios. Bug normal, probado y publicado en `main`; se archiva en
`docs/bugs_resueltos.md` y no entra en `bugs.md`. No se prepara release: siguen
cambios de engine aprobados sin implementar y el periodo sin reportes nuevos no
se ha cumplido. R-7e3a1b95 espera captura de Windows; R-6d1e4a83 espera el
próximo `StartupLag`; Q-042 espera respuesta del propietario.

## Centésimo cuadragésimo tercer ciclo — 2026-12-03

**Objetivo.** Continuar la auditoría interna de la interfaz: comprobar que cada
preferencia de Configuración → Apariencia llega al control que la consume.

**Hallazgo.** **R-4d8b1e73.** «Opacidad tarjetas UI» guardaba `card_opacity`
(0–40 %, por defecto 8 %), pero nadie leía el valor: `design_tokens.card_qss()`
pintaba `rgba(255,255,255,0.04)` fijo y `SettingsCard`/`SettingsOptionRow`
usaban superficies opacas. `settings_appearance_state()` tampoco incluía la
clave, así que mover el control no pedía repintar el tema.

**Cambio.** `card_opacity()` lee la preferencia con `get_user_float()`, la
limita a 0–0,40 y cae al valor por defecto con datos corruptos. `card_qss()`
usa ese alfa en tema oscuro y `settings_card_fill()` pinta tarjetas y filas con
el mismo velo (más 6 % al pasar el ratón), conservando la superficie opaca en
tema claro. La clave entra en `settings_appearance_state()` y en las claves de
tema de `settings_reapply_plan()`, de modo que el guardado repinta al instante.
Pruebas nuevas: `tests/test_card_opacity_preference.py` (12 casos; 11 fallan
con el código anterior).

**Cierre.** Suite completa: 1856 pasan, 1 omitida, 64 subtests; `pyflakes` y
`py_compile` limpios. Bug normal, probado y publicado en `main`; se archiva en
`docs/bugs_resueltos.md` y no entra en `bugs.md`. No se prepara release: siguen
cambios de engine aprobados sin implementar y el periodo sin reportes nuevos no
se ha cumplido. R-7e3a1b95 espera captura de Windows; R-6d1e4a83 espera el
próximo `StartupLag`; Q-042 espera respuesta del propietario.

## Centésimo cuadragésimo cuarto ciclo — 2026-12-03

**Objetivo.** Continuar la auditoría interna de la interfaz: comprobar que cada
preferencia de Configuración llega al control que la consume y que el cambio
surte efecto sin reiniciar.

**Hallazgo.** **R-1a6f9c42.** «Modo táctil» (Configuración → Notificaciones y
avisos) guardaba `touch_mode`, pero `setup_touch_gestures()` sólo se ejecutaba
al construir la ventana. Activar el ajuste no grababa `SwipeGesture` y
desactivarlo no lo soltaba; como la clave no está en `RESTART_REQUIRED_KEYS`,
tampoco aparecía el aviso de reinicio: el usuario marcaba la casilla y no
pasaba nada.

**Cambio.** `PackageTodoGUI.apply_touch_mode(enabled)` concentra
`grabGesture`/`ungrabGesture` y `setup_touch_gestures()` delega en él con el
valor guardado. `_save_app_config_compact()` compara `touch_mode` antes y
después de guardar y aplica el cambio sólo cuando varía, de modo que el gesto
responde al instante y los demás guardados no tocan el estado del gesto. Se
retira el `installEventFilter(self)` redundante: `event()` ya recibe el
`QGestureEvent`. Pruebas nuevas: `tests/test_touch_mode_runtime.py` (6 casos;
3 fallan con el código anterior).

**Cierre.** Suite completa: 1862 pasan, 1 omitida, 64 subtests; `pyflakes` y
`py_compile` limpios. Bug normal, probado y publicado en `main`; se archiva en
`docs/bugs_resueltos.md` y no entra en `bugs.md`. No se prepara release: siguen
cambios de engine aprobados sin implementar y el periodo sin reportes nuevos no
se ha cumplido. R-7e3a1b95 espera captura de Windows; R-6d1e4a83 espera el
próximo `StartupLag`; Q-042 espera respuesta del propietario.

## Centésimo cuadragésimo quinto ciclo — 2026-12-03

**Objetivo.** Continuar la auditoría interna de i18n: comprobar que las
etiquetas del reporte automático se traduzcan en los catorce catálogos y que no
haya claves curadas fuera de su sección.

**Hallazgo.** **R-3c9d1a75.** La tabla del entorno de un reporte automático pide
las etiquetas a `env.machine`, `env.cpu`, `env.gpu`, `env.ram_gb`, `env.screen`
y `env.machine_id`. En los doce catálogos distintos del español esos seis
valores seguían en inglés (`Device`, `Processor`, `Graphics controller`, `RAM
(GB)`, `Screen`, `Device ID (anonymous)`), mientras las traducciones curadas
estaban como claves sueltas en la raíz del JSON (`"cpu": "Prozessor"`), donde
nadie las leía. Un usuario alemán, francés o chino veía el hardware en inglés.

**Causa.** `tools/translations_curated.py` volcaba `_ENV_HARDWARE_LABELS` con
`CURATED[code].update(dict(zip(keys, values)))`, sin el prefijo `env.`. El
generador reanida por puntos, así que guardaba las traducciones en la raíz y
`env.*` conservaba el respaldo inglés. La prueba existente sólo comprobaba que
el valor existiera y no fuera la clave, así que el respaldo inglés pasaba.

**Cambio.** Las claves curadas pasan a `env.<key>`. Se retiran las seis claves
sueltas de los doce catálogos y se regeneran con
`python -m tools.generate_lang_files`; español e inglés no cambian. Prueba
nueva: `test_hardware_labels_use_the_curated_translation_not_the_english_fallback`
en `tests/test_report_hardware_and_kinds.py`, que exige el valor curado en
`env.*` y la ausencia de claves sueltas; falla con el código anterior (`fr`:
`Device` en vez de `Appareil`).

**Cierre.** Suite completa: 1863 pasan, 1 omitida, 64 subtests; `pyflakes` y
`py_compile` limpios. Bug normal, probado y publicado en `main`; se archiva en
`docs/bugs_resueltos.md` y no entra en `bugs.md`. No se prepara release: siguen
cambios de engine aprobados sin implementar y el periodo sin reportes nuevos no
se ha cumplido. R-7e3a1b95 espera captura de Windows; R-6d1e4a83 espera el
próximo `StartupLag`; Q-042 espera respuesta del propietario.

## Centésimo cuadragésimo sexto ciclo — 2026-12-03

**Objetivo.** Atender el issue #53, el `StartupLag` automático que llegó desde
el equipo Windows de dos núcleos: «Interfaz lista en: 2,23 s» con una espera
mínima de splash de 5,00 s y «notificaciones» como fase más lenta (12,41 s).

**Hallazgo.** **R-7b3e2d18.** El reporte se envió desde el commit `7eab471`
(ciclo 137), anterior a R-2f8d6c14. En esa versión el cronómetro cobraba a
«notificaciones» la espera mínima del splash y, sobre todo, el primer fotograma
de la ventana: `main()` muestra la ventana y arranca la compuerta antes de
entrar en `app.exec()`, así que el primer pintado bloquea el bucle de eventos y
retrasa el aviso con el que la compuerta cierra la cortina. En offscreen
`splash.finish()` y `start_notification_service()` miden menos de 1 ms.

**Causa del silencio posterior.** `StartupTimeline.reset()` (ciclo 138)
descarta el tramo entero antes de medir el servicio. Eso quita el pacing
deliberado, pero también el retraso real de la compuerta: un tirón de varios
segundos podía quedarse sin rastro en el reporte.

**Cambio.** `SplashWaiter.overshoot()` mide sólo lo que la compuerta se pasa del
mínimo y `finish_splash()` lo registra como fase `espera_extra`; la espera
deliberada sigue descartada. El cierre de la cortina pasa a su propio tramo
`splash_fade`, así que «notificaciones» mide únicamente la preparación del
servicio. Etiquetas nuevas en los catorce catálogos vía
`tools/translations_issue.py` y `python -m tools.generate_lang_files`; la
prueba de etiquetas del arranque también revisa los nombres literales de
`timeline.add(...)`.

**Cierre.** Suite completa: 1868 pasan, 1 omitida, 64 subtests; `pyflakes` y
`py_compile` limpios. Bug normal de diagnóstico, probado y publicado en `main`;
se archiva en `docs/bugs_resueltos.md` y queda en observación hasta el próximo
`StartupLag`, que dirá cuánto pesa `espera_extra` y cuánto `splash_fade`. No se
prepara release: siguen cambios de engine aprobados sin implementar y el
periodo sin reportes nuevos no se ha cumplido. R-6d1e4a83 sigue abierto con el
issue #51; Q-042 espera respuesta del propietario.

## Centésimo cuadragésimo octavo ciclo — 2026-12-03

**Objetivo.** Atender el issue #60 de la bandeja compartida: el apartado de
actualizaciones decía «cada 6 h», sus controles estaban mezclados con
«Notificaciones y avisos» y faltaba documentación de las extensiones del
sidebar.

**Hallazgo.** **R-5a9c3e72.** `config.patch_check_hint` era un texto fijo en los
catorce catálogos, pero el intervalo real depende de `live_mode`
(`LIVE_INTERVAL_SECONDS = 120` frente a `DEFAULT_INTERVAL_HOURS = 6`). El aviso
contradecía al temporizador y la tarjeta de notificaciones concentraba parches,
avisos y modo táctil.

**Cambio.** `patch_watch.effective_interval_seconds()`, `format_interval()` e
`interval_label()` calculan el intervalo vigente; la tarjeta **Actualizaciones**
reúne el interruptor de parches, el aviso dinámico con `{interval}`, los botones
«Comprobar ahora» y «Actualizar ahora», el estado y el modo en vivo. Se añade
`patch_check_on_startup` para que el arranque respete la preferencia. La nueva
tarjeta **Carpetas y datos** abre configuración, proyectos y extensiones; la
página raíz agrupa sus tarjetas en General, Interfaz, Actualizaciones y red y
Avanzado; las fuentes estrenan el icono `font`; y
`docs/sidebar_extensions.md` documenta el manifiesto YAML, los iconos, las
traducciones y las reglas de seguridad de `class`/`plugin`, con enlace desde el
README.

**Cierre.** Pruebas nuevas en `tests/test_settings_updates_and_paths.py` (19
casos). Suite completa: 1892 pasan, 1 omitida, 64 subtests; `pyflakes` y
`py_compile` limpios. Bug y mejoras normales, probados y publicados en `main`;
se archivan en `docs/bugs_resueltos.md` y no entran en `bugs.md`. No se prepara
release: siguen cambios de engine aprobados sin implementar y el periodo sin
reportes nuevos no se ha cumplido. R-7e3a1b95 espera captura de Windows;
R-6d1e4a83 espera el próximo `StartupLag`; Q-042 espera respuesta del
propietario.

## Ciclo 149 — Tipografía en caliente, tarjeta PushBox y releases (2026-12-03)

**Reportes.** Issues #55 y #59 de JesusQuijada34. El primero decía que la fuente
elegida en Configuración no se aplicaba a toda la interfaz; el segundo pedía una
tarjeta PushBox que no recortara el mensaje y que el aviso de actualización
funcionara en la copia instalada, no sólo en un clon de git.

**Hallazgos.** **R-9b5e2a41.** `FONT_STACK` se importaba por valor en
`SidebarItem`, `aide_page`, `page_action_bar` y `settings_cards`, así que esos
módulos conservaban la pila del arranque; además las hojas que cada widget
instala con `setStyleSheet` llevan su propia `font-family` y ganan a la hoja
global. **R-6c8d4f23.** La tarjeta medía 340×100 px fijos, el mensaje de tres
líneas se salía y los botones quedaban debajo del texto. El aviso de parches
comparaba commits de `main`, algo imposible sin `.git` en una copia de release.

**Cambio.** `ui_font_stack()` y `rewrite_ui_font_family()` en
`lib/design_tokens.py`; `apply_ui_font_to_widgets()` recorre las hojas locales
al cambiar la fuente desde `packagemaker.py`. La tarjeta se separa en
`lib/notification_card.py` y los tipos en `lib/notification_types.py`: barra
lateral corta, icono, título, mensaje de tres líneas con `⌄`/`⌃`, acciones
debajo, «x» arriba y altura medida con `QFontMetrics`; el gestor apila por la
altura real de cada ventana. En Windows se añade el desenfoque de fondo con
`SetWindowCompositionAttribute`. `patch_watch.check_for_update()` elige canal:
commits si hay `.git`, o la última release de GitHub comparada con
`details.xml` y una acción **Ver release**. «Actualizar ahora» queda limitado
al canal de commits. Nuevas claves i18n en los catorce catálogos.

**Cierre.** Pruebas nuevas en `tests/test_font_family_propagation.py`,
`tests/test_notification_card_redesign.py` y
`tests/test_patch_watch_release.py`; la ventana real cubre el texto y la acción
de release en `tests/test_patch_watch_ui.py`. Suite completa: 1920 pasan, 1
omitida, 64 subtests; `pyflakes` y `py_compile` limpios. Bugs y mejoras
normales, probados y publicados en `main`; se archivan en
`docs/bugs_resueltos.md` y no entran en `bugs.md`. No se prepara release:
siguen cambios de engine aprobados sin implementar y el periodo sin reportes
nuevos no se ha cumplido.

## Ciclo 150 — Verificación y triaje de la cola (2026-12-03)

**Reportes.** Issues #55 (fuentes), #59 (PushBox), #36 (`QThread` del perfil),
#62/#64/#65 (`StartupLag`) y #63 (ayuda y addons), todos de JesusQuijada34.

**Hallazgos.** #55, #59 y #36 ya estaban corregidos y publicados en `main`
(`b431a15`); faltaba la verificación y el cierre. Los tres `StartupLag` son del
mismo equipo (Celeron N2805, 2 núcleos, 1.9 GB) y del commit `149512a`: el
tramo «ventana: página inicial» mide 0.50 s, 1.80 s y 3.03 s con el mismo
código, una variación de 6× que apunta a carga del equipo y no a una regresión.
El #63 mezcla una mejora de documentación con una arquitectura de addons que
carga librerías nativas.

**Cierre.** `tests/test_font_family_propagation.py` y
`tests/test_settings_fonts_and_notifications.py` (18) para #55;
`tests/test_pushbox_notifications.py`, `tests/test_notification_card_redesign.py`,
`tests/test_notification_window_geometry.py`, `tests/test_patch_watch.py` y
`tests/test_patch_watch_release.py` (60) para #59; `tests/test_profile_page.py`
(20) para #36. Se cierran #55, #59, #36, #62 y #64; #65 queda como seguimiento
pidiendo un `StartupLag` sobre `main` actual. El #63 se separa en la mejora
**R-9c2e4a71** y el cambio de engine **Q-043** (pendiente en `CONFIRM.MD`; no
se autoaprueba por la carga de DLL/SO externas). Sin cambios de motor ni
release: siguen cambios de engine aprobados sin implementar y el periodo sin
reportes nuevos no se ha cumplido.

## Ciclo 151 — AIDE, tarjeta de notificaciones y envío de reportes (2026-12-03)

**Origen.** Cuatro reportes nuevos del propietario desde la aplicación
(`v3.2.7-26.05-20.13`): #66 (`StartupLag`), #67 (aspecto de la notificación),
#68 (progreso del envío de reportes) y #69 (AIDE no responde).

**Hallazgos.**

- **R-3f7a2c95 (issue #69).** `_new_copilot_client()` reintentaba con
  `mode="copilot-cli"` cuando el SDK exigía `mode`, pero el SDK sólo acepta
  `coding-agent` o `empty`; la respuesta era «No se pudo responder: mode must be
  'coding-agent' or 'empty'». Ahora se prueban los dos valores válidos en orden
  y los errores ajenos a `mode` siguen propagándose.
- **R-7c1d4e28 (issue #67).** El desenfoque de Windows que añadió el ciclo 149
  se aplicaba a la ventana completa de la notificación (400×167 px), cuyos
  márgenes de 30 px existen sólo para la sombra; el resultado era un cristal
  mayor que la tarjeta con la capa blanca en el centro y un fundido sucio. Se
  retira el `SetWindowCompositionAttribute`; la tarjeta conserva su capa blanca,
  el radio y la sombra.
- **R-8a2e5b41 (issue #68).** El envío de un reporte y el reenvío de la cola
  bloqueaban el hilo de la interfaz, no había progreso visible y el resultado se
  escribía en un rótulo temporal. Ahora corren en un `QThread`, la barra de
  actividad se enciende, los controles que podrían interrumpir el envío se
  deshabilitan y el resultado se anuncia con la notificación flotante.
- **#66.** Mismo equipo y código que #62/#64/#65: la ventana baja de 4,06 s
  (#65) a 1,74 s y la página inicial de 3,03 s a 0,62 s. Variación de carga, no
  regresión; se cierra y el seguimiento sigue en #65.

**Cierre.** Suite completa y `pyflakes` limpios. Los tres bugs/mejoras se
archivan en `docs/bugs_resueltos.md` y no entran en `bugs.md`. No se prepara
release: siguen cambios de engine aprobados y pendientes y falta el periodo sin
reportes nuevos.

## Ciclo 154 — AIDE: modelos reales de Copilot (2026-12-04)

**Origen.** Dos reportes del propietario desde la aplicación: #71 y #77 (el
segundo duplica el primero). AIDE no procesaba ninguna consulta porque el SDK
de Copilot respondía `JSON-RPC Error -32603: Execution failed: Model "gpt-5.4"
is not available`.

**Hallazgos.**

- **R-6f2a9d17.** `DEFAULT_MODEL` era `gpt-5.4`, un nombre que el SDK no
  conoce; además se guardaba en `aide_model` al editar credenciales, así que el
  error volvía tras cada ajuste. Ahora el predeterminado es `gpt-4.1`, el
  marcador antiguo se lee como vacío sólo para Copilot (un endpoint OpenAI
  propio conserva su modelo) y, antes de abrir la sesión, se consulta
  `list_models()`. Si el modelo configurado no está en la lista se usa uno
  publicado; si la versión del SDK no lista modelos, se reintenta con
  `gpt-4.1`/`gpt-5`/`claude-sonnet-4.5` únicamente cuando el error es del
  modelo. Si ninguno sirve, la barra de estado explica los disponibles y dónde
  cambiarlo (`aide.model_unavailable` y `aide.model_unavailable_hint`, en los
  14 catálogos).
- **#76 y #78.** Eran preguntas de estado, no bugs: se respondieron con la cola
  viva (`bugs.md`/`CONFIRM.MD`) y se cerraron. «GlassCube» sigue como Q-007
  aprobado y pendiente, y la migración a Leviathan como Q-042.

**Cierre.** Suite completa (1947 pasan, 1 omitida, 64 subtests) y `pyflakes`
limpios. R-6f2a9d17 se archiva en `docs/bugs_resueltos.md`, queda en
observación en `docs/bugs_en_observacion.md` hasta la confirmación en Windows,
y sale de `bugs.md`. No se prepara release: siguen cambios de engine pendientes de aprobación
y pendientes, R-7e3a1b95 bloqueado y falta el periodo sin reportes nuevos.

## Ciclo 155 — AIDE: modelos concretos y sin congelar la interfaz (2026-12-05)

**Origen.** Dos reportes del propietario desde la aplicación: #79 y #80
(duplicados). AIDE fallaba con `JSON-RPC Error -32603: Execution failed: Auto
couldn't pick a model: the routing service is unavailable`, la interfaz se
congelaba al abrir la extensión y al enviar un mensaje, y se pedían mejoras de
chatbot (historial, acuses, Markdown, burbujas más anchas, desplazamiento,
redirección a páginas y control de la interfaz por JSON).

**Hallazgos.**

- **R-7a9c3e51.** El SDK publica «auto» en `list_models()`. Como el modelo
  predeterminado no estaba en esa lista, `_create_copilot_session()` abría la
  sesión con «auto», un nombre que delega en el servicio de routing; si ese
  servicio falla, el envío revienta con el traceback. Ahora `normalize_model()`
  mapea «auto»/«default» a un modelo concreto, `_create_copilot_session()`
  descarta los enrutadores y el fallo de routing se traduce a
  `aide.model_routing` en los 14 catálogos.
- **R-4b2d8f60.** `copilot_available()` hacía `__import__(copilot)` en el hilo
  de la GUI al construir la página; en el equipo del reporte (2 núcleos,
  1,9 GB) importar el SDK bloqueaba la ventana. Ahora usa
  `importlib.util.find_spec()` y la importación real ocurre en el hilo
  `pm-aide`. El contexto del proyecto también se recolecta dentro de ese hilo
  (`ask_async(..., context_root=...)`).
- **Mejora normal.** Las respuestas se pintan como Markdown, las burbujas pasan
  a 680 px y la transcripción baja sola al último mensaje.
- **Separación.** El historial persistente y los acuses honestos quedan como
  **R-2e7b9a43** (mejora normal); el control de la interfaz por JSON/ids y la
  redirección a páginas quedan como **Q-044** (cambio de engine, pendiente de
  respuesta; no se autoaprueba porque no se puede probar aquí de extremo a
  extremo y exige lista blanca y confirmación).

**Cierre.** Suite completa (1956 pasan, 1 omitida, 64 subtests) y `pyflakes`
limpios. R-7a9c3e51 y R-4b2d8f60 se archivan en `docs/bugs_resueltos.md` y
salen de `bugs.md`. No se prepara release: siguen cambios de engine pendientes de aprobación
y pendientes, R-7e3a1b95 bloqueado y falta el periodo sin reportes nuevos.

## Ciclo 156 — AIDE: reintento del modelo al enviar (2026-12-05)

**Origen.** Reporte del propietario desde la aplicación: issue #81, «AIDE
EXTENSION», con el traceback `JsonRpcClient.request JSON-RPC request finished`
y `JsonRpcError: JSON-RPC Error -32603: Execution failed: Model "gpt-4.1" is
not available`. El mismo envío adjuntó el reporte automático `StartupLag` #82
(ventana 3,04 s), del mismo equipo del seguimiento #65.

**Hallazgo (R-3d9f1a62).** El SDK de Copilot acepta
`create_session(model=...)` y valida la disponibilidad del modelo al procesar
el mensaje. El reintento de modelos del ciclo 154 sólo cubría `create_session`,
así que un modelo que el SDK acepta al crear la sesión pero rechaza al enviar
llegaba hasta `_ask_copilot` como error genérico y la interfaz mostraba el
traceback completo. `_available_models()` tampoco basta: la lista del SDK puede
incluir modelos a los que la cuenta no tiene acceso.

**Corrección.**

- `_candidate_models()` calcula los modelos concretos que se van a probar.
- `_send_with_copilot()` recorre esa lista en la creación y en el envío; un
  `model ... not available` pasa al siguiente candidato, mientras que un fallo
  de routing se eleva de inmediato para explicarlo como `aide.model_routing`.
- `_short_error()` deja la última línea del error, sin el traceback que adjunta
  el cliente JSON-RPC.
- El aviso `aide.model_unavailable_hint` deja de proponer `gpt-4.1` (podía ser
  el modelo rechazado) en los 14 catálogos; `tests/test_aide_backend.py`
  comprueba que ningún catálogo lo nombre.

**Cierre.** Suite completa (1959 pasan, 1 omitida, 64 subtests) y `pyflakes`
limpios. R-3d9f1a62 se archiva en `docs/bugs_resueltos.md` y sale de la cola.
El `StartupLag` #82 se trió como variación de carga del mismo equipo y se cerró
con enlace al seguimiento #65. No se prepara release: siguen cambios de engine
aprobados y pendientes, R-7e3a1b95 bloqueado y falta el periodo sin reportes
nuevos.

## Ciclo 157 — AIDE: historial persistente y estados honestos (2026-12-05)

**Origen.** Mejora normal **R-2e7b9a43**, separada en el ciclo 155 de los
issues #79 y #80: la conversación de AIDE vivía sólo en memoria y se perdía al
cerrar la app, y no había estado por mensaje.

**Implementación.**

- `lib/aide_history.py` guarda los turnos en `data/aide_history.json` bajo una
  clave por usuario (`github_identity.load_profile().login`, o `local`), con
  límites de 50 turnos y 8000 caracteres. La escritura es atómica (temporal +
  `os.replace`) y el archivo nunca sale del equipo.
- `AidePage._restore_history()` reconstruye la transcripción al abrir la página
  y `clear_conversation()` borra también el archivo. `_on_answer()` guarda el
  turno cuando el proveedor responde.
- `_Transcript` añade una etiqueta de estado por burbuja de usuario:
  «Enviando…» al salir y «Enviado» al responder. No hay «Leído»: el SDK no
  confirma la lectura y no se simula.
- Las claves `aide.status_sending`/`aide.status_sent` se añadieron a los 14
  catálogos.

**Cierre.** Suite completa (1969 pasan, 1 omitida, 64 subtests) y `pyflakes`
limpios. R-2e7b9a43 se archiva en `docs/bugs_resueltos.md` y sale de la cola;
quedan 11 entradas pendientes (1 bug bloqueado, 1 mejora normal y 9 cambios de
engine). No se prepara release: siguen cambios de engine aprobados y pendientes
y falta el periodo sin reportes nuevos.

## Ciclo 158 — Acerca de con desplazamiento y reportes pendientes completos (2026-12-05)

**Origen.** Issues #83 («Reportes locales y mejoras») y #84 («error de
extension»), enviados desde la aplicación en el mismo equipo del propietario
(Windows 10, Celeron N2805, 1,9 GB de RAM, Qt 6.11). El #83 trae diez
peticiones mezcladas; el #84 describe el Acerca de recortado y el arrastre de
la ventana maximizada.

**Triaje.** Se atienden primero los defectos reproducibles:

- **R-4a8e2c73 (issue #84).** `init_about_tab()` montaba el contenido
  directamente en el layout de la pestaña. Medido en offscreen con la ventana a
  1000×500, la página tenía una altura mínima de 704 px y el layout comprimía
  las etiquetas: `BlindCube v2.1` y `GNU GPL v3` quedaban a 4 px de alto y la
  descripción del motor no se veía. Ahora la barra de acciones permanece fija y
  el cuerpo vive en un `QScrollArea` transparente con la barra del sistema de
  diseño; con la misma ventana el cuerpo mide 527 px, el desplazamiento
  vertical llega a 186 px y las etiquetas recuperan sus 14 px de línea.
- **R-7f3b9d15 (issue #83, punto 1).** La casilla «Adjuntar los reportes
  automáticos pendientes» construía una lista de títulos y tipos, sin la
  descripción ni el traceback. `_pending_reports_text()` adjunta ahora el
  contenido completo (descripción, traceback y tabla de entorno) de hasta 20
  reportes en `reportes_pendientes.txt`.

**Lo que queda del #84.** El arrastre de la titlebar maximizada ya restaura la
ventana antes de moverla (`restore_for_drag`, cubierto por
`tests/test_window_manager_bridge.py::MaximizedDragTests` desde Q-011/F-004) y
no se reproduce en Linux/offscreen. La pausa al maximizar depende del coste de
recomponer la ventana translúcida en el equipo del reporte. Ambas partes quedan
en la cola como **R-6d2a8f31** a la espera de una grabación en Windows.

**Lo que queda del #83.** Las demás peticiones se separan por naturaleza:
notificaciones y QMessageBox (**R-8f3a1c64**), supervisor de actualización
(**R-5b7c2e19**), telemetría ante fallos internos (**R-7d4a2b86**) y addons,
YAML y notificaciones como extensión (**Q-045**, cambio de engine).

**R-9e4b1d72 (issue #85, parte segura).** El campo de modelo es ahora un
desplegable editable que se rellena con el catálogo real de Copilot, consultado
en el hilo `pm-aide-models` al abrir AIDE y al cambiar de proveedor. El backend
recuerda los modelos rechazados en la sesión, los salta mientras quede otro
candidato y los oculta del catálogo; al cambiar el modelo a mano se olvidan.
No se pudo reproducir la congelación reportada: el envío ya corre en el hilo
`pm-aide` desde el ciclo 155 (commit `ce7c9f5`, incluido en el `5ff3367` del
reporte), así que la ficha queda abierta a la espera de una captura o del
desglose de tiempos del equipo.

**Cierre.** Suite completa (1979 pasan, 1 omitida, 64 subtests) y `pyflakes` y
`py_compile` limpios. R-4a8e2c73 y R-7f3b9d15 se archivan en
`docs/bugs_resueltos.md`; la cola queda con las entradas pendientes de #83,
#84 y #85.


## Ciclo 159 — AIDE: cancelar la espera en curso (2026-12-05)

**Origen.** Push del propietario a `main` (`61e5694`, «New bugs and suggested
recomendations»). No era sólo documentación: añadió el parámetro `cancel_event`
en `ask_async`, un `copilot_models_async` sin uso y dos pruebas. La del botón
de cancelación fallaba; la del `QScrollArea` del Acerca de ya pasaba.

**R-9a3c7e21.** Mientras AIDE esperaba, `_on_send` deshabilitaba el botón y
cualquier pulsación se ignoraba, así que la pregunta quedaba retenida sin forma
de cancelar. Ahora el botón pasa a «Cancelar» y sigue activo; al pulsarlo se
marca el `threading.Event`, se retira la burbuja pendiente, se devuelve el texto
al campo y se descarta la respuesta que llegue tarde (comprobación en
`ask_async`). La llamada al SDK en vuelo no se aborta, pero su resultado no
llega a la interfaz.

**i18n.** `tr("cancel")` devolvía el literal inglés porque la clave vive en
`common.cancel`; `I18nManager.translate()` prueba ahora `common.<clave>` para
claves sueltas. El botón usa `_t("common.cancel")` y el estado de cancelación
reutiliza `tui.cancelled`, ya traducido en los catorce catálogos.

**Limpieza.** Se retira `copilot_models_async`, duplicado de `models_async`.

**Cierre.** Suite completa (1983 pasan, 1 omitida, 64 subtests) y `pyflakes` y
`py_compile` limpios. R-9a3c7e21 se archiva en `docs/bugs_resueltos.md`; la cola
sigue sin bugs nuevos y R-9e4b1d72 actualiza su estado con la cancelación hecha.

## Ciclo 162 — AIDE: errores por causa y catálogo al cambiar ajustes (2026-12-05)

**Origen.** Issue #85 (R-9e4b1d72), el punto pendiente del reporte de AIDE: el
mensaje de fallo no distinguía si el problema era de sesión, de plan o de red.

**Diagnóstico.** `_ask_copilot` y `_ask_openai` devolvían `Answer(error=...)` sin
`error_key`, así que la página caía en `aide.error` y mostraba el texto crudo del
proveedor. No había ninguna clasificación: un 401, un 429 y un DNS caído se
veían igual.

**Corrección.** `aide_backend.classify_error()` usa el código HTTP (`code`,
`status`, `status_code`) y, cuando no hay código, marcadores del texto
(`unauthorized`, `quota`, `rate limit`, `getaddrinfo`, …). Devuelve `auth`,
`plan`, `connection` o `unknown`; `_error_key()` lo convierte en
`aide.error_<categoría>` y sólo devuelve cadena vacía para `unknown`, que
conserva el mensaje genérico anterior. Se aplica en los dos caminos del
proveedor. Además, `AidePage.refresh_settings()` vuelve a pedir el catálogo si
la configuración guardada cambió de proveedor o de modelo, como pedía el issue.

**Pruebas.** `ErrorClassificationTest` cubre 401/403/429/5xx, el 403 con cuota,
los marcadores sin código, el caso desconocido y los caminos de Copilot y
OpenAI. `ErrorCategoryCatalogTest` exige las tres claves en los catorce
catálogos y que ninguna quede en inglés. `test_saving_a_new_model_refreshes_the_catalog`
comprueba que guardar otro modelo relanza la consulta y que repetir sin cambios
no la duplica.

**Cierre.** Suite completa (1987 pasan, 1 omitida, 64 subtests) y `pyflakes` y
`py_compile` limpios. R-9e4b1d72 queda resuelto salvo la confirmación de la
congelación en el equipo del reporte; el issue #88 sigue abierto por ese punto.

## Ciclo 163 — Bandeja de notificaciones con contador y sin saltos (2026-12-05)

**Origen.** Issue #90 (R-8f3a1c64), punto 2 del reporte #83: al llegar una
notificación mientras la anterior se cerraba, la nueva quedaba parcialmente
oculta, y se pedía un contador independiente debajo de la bandeja.

**Diagnóstico.** Dos causas. (1) No existía ningún contador: el manager sólo
apilaba tarjetas. (2) `NotificationWidget.show_notification()` anima `pos`
desde fuera de pantalla y `NotificationManager._reposition_notifications()`
creaba otra animación sobre la misma propiedad; si la anterior se cerraba
mientras la nueva entraba, la animación de entrada imponía su valor final y la
tarjeta saltaba sobre la que se estaba yendo.

**Corrección.** `NotificationCounter` es una ventana `Tool` translúcida y sin
foco, con la píldora del acento del sistema; se oculta con 0 o 1 aviso y
satura en «9+». El manager la muestra desde el segundo aviso, sube la bandeja
`COUNTER_SPACING + COUNTER_OVERHANG` para que la ventana de la tarjeta no se
solape con la del contador y detiene `anim_pos` antes de reacomodar,
reutilizando `_reposition_anim`. `_calculate_position()` acepta
`bottom_shift`.

**Pruebas.** `tests/test_notification_counter.py` (12 casos): visibilidad con
0/1/2, ocultación al volver a uno, saturación en «9+», alineación con el borde
de la tarjeta, no solapamiento tarjeta/contador, orden del apilado tras el
desplazamiento y parada de la animación de entrada.

**Cierre.** Suite completa (2017 pasan, 1 omitida, 64 subtests) y `pyflakes` y
`py_compile` limpios. El issue #90 sigue abierto por los iconos SVG y el
`QMessageBox` estilo iOS.

## Ciclo 164 — Iconos SVG de notificación y confirmación iOS (2026-12-05)

**Origen.** Issue #90 (R-8f3a1c64), puntos que quedaban abiertos tras el
ciclo 163: los emojis de la tarjeta, el icono de la aplicación con distintivo
de tipo y la confirmación con `QMessageBox` estilo iOS.

**Diagnóstico.** `NotificationWidget.ICONS` usaba `ℹ️`, `⚠️`, `❌` y `✅`, que
dependen de la fuente de emojis del sistema y se ven distintos en cada
plataforma; además el icono de la app se perdía cuando no se pasaba
`icon_path`. La confirmación de autoactualización seguía abriendo un
`QMessageBox.question` nativo aunque `lib/alert_dialog.py` ya ofrece el
diálogo iOS.

**Cambio.** `lib/app_icons.py` genera SVG por tipo (`info`, `question`,
`warning`, `error`, `success`) con el color del aviso. La tarjeta usa como
icono principal el de la aplicación (`icon_path` o `app/app-icon.png`) y
superpone un distintivo SVG del tipo; `warning`/`error` parpadean tres veces
con una sola `QPropertyAnimation` y opacidad inicial 1,0. `_confirm_self_update`
delega en `pm_confirm()`.

**Pruebas.** `tests/test_notification_icons.py` (10 casos) y dos casos nuevos
en `tests/test_alert_dialog.py`.

**Cierre.** Suite completa y `pyflakes`/`py_compile` limpios. El issue #90 se
cierra: sus dos puntos pendientes quedan cubiertos. La expansión del mensaje
mantiene el cambio de tamaño instantáneo por la restricción de las ventanas
translúcidas en Windows (R-2b9e4c17).

## Ciclo 165 — La cola de reportes se vacía desde el CLI y al arrancar (2026-12-05)

**Origen.** Issue #92 (R-7d4a2b86), derivado del reporte #83: si un fallo
interno impide abrir la interfaz, el reporte debe iniciarse solo, quedar en
cola sin conexión, poder enviarse desde consola y no duplicarse.

**Hallazgo.** `crash_capture` ya encolaba los fallos, pero no había forma de
vaciarlos sin abrir la página de Reportes, el arranque no los reintentaba y
`report_queue.enqueue()` aceptaba la misma huella tantas veces como se
reintentara el fallo. Además, los errores internos que cortaban el arranque
sólo se mostraban en `StartupErrorWindow`; no se encolaban.

**Cambio.** `flush_queued_reports()` y `--flush-reports` comparten
`github_issue_reporter.send_entry()`. `enqueue()` descarta huellas ya enviadas
o pendientes. El arranque (GUI y TUI) lanza el vaciado en un hilo daemon sólo
con envío automático activo, red sin restricción y `PM_REPORT_FLUSH` distinto
de `0`. `queue_startup_errors()` encola los errores que impiden abrir la
ventana antes de salir. Tres claves `cli.reports_*` traducidas en los catorce
catálogos y `cli.help_flush_reports` en español e inglés.

**Pruebas.** `tests/test_report_flush.py` (21 casos): deduplicado con y sin
huella, mapeo de campos, fallo de la API, flag y despacho del CLI, vaciado con
y sin sesión, reencolado de fallidos, errores de arranque y guardas del
reintento automático (env, ajuste y red medida).

**Cierre.** Suite completa y `pyflakes` limpios. Issue #92 cerrado. No se
prepara release: siguen abiertos los bugs bloqueados por evidencia (#86, #87,
#88) y los cambios de engine aprobados.

## Ciclo 166 — Ayuda con índice, glosario y actualizaciones (2026-12-05)

**Origen.** Issue #89 (R-9c2e4a71), derivado del reporte #63: la ayuda tenía
nueve temas fijos y pedía glosario, definiciones e índice con contenido
enriquecido. Los tres bugs abiertos (#86, #87 y #88) siguen bloqueados por
evidencia del equipo del reporte, así que el ciclo avanza con la mejora normal.

**Diagnóstico.** `lib/help_page.py` sólo pintaba tarjetas de texto: no había
forma de saltar a un tema ni un índice, y dos áreas del comportamiento —el
glosario de términos y el ciclo de actualizaciones— no estaban documentadas.
La búsqueda ya filtraba por título y cuerpo, pero el lector tenía que recorrer
toda la página.

**Cambio.** `HelpPage` añade `self.index_label`, un `QLabel` con enlaces
`href="<tema>"` que se reconstruye en `_render_index()` y sigue al filtro; si no
queda ningún tema visible, el índice se esconde. `_jump_to()` desplaza la barra
hasta la tarjeta y, si el tema estaba filtrado, limpia antes el buscador. Los
temas nuevos son `updates` (comprobación de parches, `fetch` + `merge --ff-only`
y reversión) y `glossary` (publisher, app, plataforma, versión, paquete, motor,
entorno aislado, blindaje, parche y addon). Las claves `help.index` y los dos
temas se añaden a `lang/es.json` y `lang/en.json` y se curan en las doce lenguas
restantes desde `tools/translations_help.py`.

**Pruebas.** `test_index_lists_every_topic_and_jumps` comprueba un enlace por
tema y el desplazamiento real con la página visible; `test_index_follows_the_filter_and_hides_when_empty`
el filtrado y la ocultación; `test_glossary_documents_the_core_terms` los
términos del glosario; la búsqueda por tema gana los casos `merge --ff-only` y
`build/pm-sandbox`, y la retraducción verifica el índice en inglés y español. La
aserción exacta de un solo tema pasa a «el tema esperado está entre los
resultados», porque un término puede aparecer en varios temas.

**Cierre.** Suite completa (2053 pasan, 1 omitida, 64 subtests) y `pyflakes` y
`py_compile` limpios. Issue #89 cerrado. No se prepara release: siguen abiertos
los bugs bloqueados por evidencia (#86, #87, #88) y los cambios de engine
aprobados.

## Ciclo 167 — Supervisión de reinicio y actualización por diferencias (2026-12-06)

**Origen.** Issue #91 (R-5b7c2e19), punto 3 del reporte #83: al terminar una
descarga de parche o release debe arrancar un supervisor que reinicie la
aplicación, comparar archivos nuevos/cambiados/eliminados, respetar la
estructura de la versión nueva y conservar los datos del usuario. Los tres bugs
abiertos (#86, #87, #88) siguen bloqueados por evidencia del equipo del reporte,
así que el ciclo avanza con la mejora normal.

**Diagnóstico.** `lib/self_update.py` aplicaba el fast-forward de git pero no
dejaba rastro del diff ni relanzaba la aplicación; `InstallerWorker` e
`IFLAPPInstallerWorker` sobrescribían el destino archivo a archivo, sin borrar
los obsoletos ni respaldar lo reemplazado, y el updater de los proyectos
generados hacía lo mismo. No existía una pieza que esperara al proceso actual
para volver a abrirlo.

**Cambio.** `lib/update_supervisor.py` concentra las piezas: `snapshot`,
`diff_snapshots` y `git_changes` para el diff; `apply_tree` para aplicar con
respaldo reversible y `rollback` para deshacer; `spawn_restart` y el modo
`--pm-supervisor` para esperar al PID y relanzar. `self_update.apply()` guarda
el diff en `data/update_report.json`; la ventana y `ModernUpdaterWindow` usan el
supervisor; los dos workers y la plantilla `project/updater.py.template` aplican
por diferencias conservando `data/`; el CLI gana `--apply-update`, `--rollback`
y `--restart`.

**Pruebas.** Veinticuatro casos nuevos en `tests/test_update_supervisor.py`,
`tests/test_updater_apply_update.py`, `tests/test_self_update.py`,
`tests/test_patch_watch_ui.py` y `tests/test_template_updater_iflapp.py`:
huellas, diff de git, aplicación y reversión, preservación de `data/`, fallo de
copia con rollback, respeto del ejecutable en uso, línea de comandos del
supervisor, espera/relanzamiento, informe y los instaladores de extremo a
extremo.

**Cierre.** Suite completa (2077 pasan, 1 omitida, 64 subtests), `pyflakes` y
`py_compile` limpios. Issue #91 cerrado. No se prepara release: siguen abiertos
los bugs bloqueados por evidencia (#86, #87, #88) y los cambios de engine
aprobados.

## Ciclo 170 — Nombres con espacios o guiones repetidos (2026-12-06)

**Origen.** Auditoría interna sin reporte externo. Los tres bugs abiertos
(#86, #87, #88) siguen bloqueados por evidencia del equipo del reporte y los
cambios de engine aprobados son de alcance grande, así que el ciclo corrige un
fallo funcional reproducible en la creación de proyectos.

**Diagnóstico.** `ProjectNameFormatter.normalize_publisher()` y
`normalize_app_id()` sustituían cada espacio por un guion, pero no colapsaban
los separadores consecutivos. `My  Company` (dos espacios) y `My - Company`
(espacio-guion-espacio) producían `My--Company`, que el patrón
`^[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*$` rechaza. El usuario recibía «Publisher
inválido: use solo letras, números, espacios o guiones» aunque su entrada
cumplía justo lo que el mensaje permite, y no podía crear el proyecto.

**Cambio.** `_collapse_separators()` reduce `[\s-]+` a un único guion y recorta
los guiones de los extremos antes de validar. Se aplica a publisher (conserva
capitalización) y a app (minúsculas). Los caracteres no permitidos (`/`, `.`,
`@`…) siguen rechazándose y una entrada sin letras ni números cae a `Influent`
/ `myapp`.

**Pruebas.** `SeparatorNormalizationTests` en
`tests/test_project_name_formatter.py`: espacios dobles, espacio-guion-espacio,
guiones consecutivos y en los extremos, la carpeta canónica resultante y su
`parse_project_folder()`, la caída a los valores por defecto y el rechazo de
caracteres inseguros.

**Cierre.** Suite completa (2088 pasan, 1 omitida, 64 subtests), `pyflakes` y
`py_compile` limpios. Issue #122 cerrado. No se prepara release: siguen abiertos
los bugs bloqueados por evidencia (#86, #87, #88) y los cambios de engine
aprobados.

## Ciclo 171 — La ventana cerrada deja de sondear el tema (2026-12-06)

**Origen.** Auditoría interna al repetir la suite completa: el archivo
`tests/test_action_bar_theme.py` pasó en aislado pero falló una vez dentro de la
suite con `bar_counter.count == 1`. Los tres bugs abiertos (#86, #87, #88)
siguen bloqueados por evidencia del equipo del reporte y los cambios de engine
aprobados son de alcance grande, así que el ciclo corrige este fallo de ciclo de
vida reproducible.

**Diagnóstico.** `PackageTodoGUI.theme_timer` se creaba como `QTimer()` sin
padre y `closeEvent` no lo detenía. El cierre animado ignora el evento y la
ventana sigue viva hasta que termina la animación; el temporizador continúa
latiendo cada segundo y, si `system_theme_mode()` no coincide con su
`last_theme_mode`, llama a `apply_theme()`. Esa función repinta todas las barras
de `page_action_bar._BARS`, incluidas las de otras ventanas. Un script de
reproducción confirmó un `StyleChange` en la barra de la segunda ventana y que
el temporizador de la primera seguía activo con `parent() is None`.

**Cambio.** `QTimer(self)` y `_stop_window_timers()` al inicio de `closeEvent`,
que detiene `theme_timer` y `_patch_timer` de forma idempotente. El tema se
aplica igual mientras la ventana está viva.

**Pruebas.** `tests/test_window_timer_lifecycle.py` con tres casos: propiedad
del temporizador, parada al cerrar (tema y parches) y ausencia de `StyleChange`
en la barra de otra ventana durante 120 ms con un temporizador de 10 ms y un
tema pendiente distinto. Las tres fallan con el código anterior.

**Cierre.** Suite completa (2091 pasan, 1 omitida, 64 subtests), `pyflakes` y
`py_compile` limpios. Ocho ejecuciones seguidas de la barra de acciones sin
fallos. Issue #123 cerrado. No se prepara release: siguen abiertos los bugs
bloqueados por evidencia (#86, #87, #88) y los cambios de engine aprobados.

## Ciclo 172 — El saneado de reportes oculta todas las rutas (2026-12-06)

**Origen.** Auditoría interna sin reporte externo. Los tres bugs abiertos
(#86, #87, #88) siguen bloqueados por evidencia del equipo del reporte y los
cambios de engine aprobados son de alcance grande, así que el ciclo corrige un
fallo de privacidad reproducible en el saneado de los reportes.

**Diagnóstico.** `report_telemetry.sanitize()` y `errorReporter.sanitize()`
sustituían el `home` del usuario y aplicaban `_ABSOLUTE_PATH_RE`, pero la
expresión sólo cubría `C:\...`, rutas POSIX y URLs con `http(s)://`. Una ruta
Windows con barras inclinadas (`D:/Proyectos/Alice/app.py`), un recurso UNC
(`\\servidor\recurso\app.py`) o una URL `file:///C:/Users/Bob/x.py` pasaban
intactas. En una ruta entre comillas con espacios
(`File "C:\Program Files\App\app.exe", line 5`) el patrón se detenía en el
primer espacio y publicaba la cola (`Files\App\app.exe`). El texto saneado se
usa en el cuerpo del issue de GitHub, en el endpoint de telemetría y en el
contexto que `aide_backend` envía al proveedor.

**Cambio.** `_ABSOLUTE_PATH_RE` reconoce ahora rutas Windows con `\` o `/`,
recursos UNC y URLs `file://`; el bloque entre comillas va primero y se oculta
entero para conservar los espacios. `errorReporter.sanitize()` sustituye el
`home` con cualquiera de los dos separadores. Las URLs `http(s)://` y las rutas
relativas no se tocan.

**Pruebas.** Siete casos nuevos entre `tests/test_report_extension.py` y
`tests/test_error_reporter.py`: rutas Windows con `/`, UNC, `file://`, rutas
entrecomilladas con espacios en Windows y POSIX, el `home` con ambos
separadores y la conservación de URLs y rutas relativas. Cinco fallan con el
código anterior y pasan con el arreglo.

**Cierre.** Suite completa (2098 pasan, 1 omitida, 64 subtests), `pyflakes` y
`py_compile` limpios. Issue #124 cerrado. No se prepara release: siguen abiertos
los bugs bloqueados por evidencia (#86, #87, #88) y los cambios de engine
aprobados.

## Ciclo 173 — El asistente de proyecto respeta la plataforma y la versión (2026-12-06)

**Triaje.** No hay reportes nuevos ni pull requests. Los tres bugs abiertos
siguen bloqueados por evidencia del equipo del reporte (#86 y #87 necesitan una
grabación en Windows; #88 espera confirmar si la congelación de AIDE persiste).
Los cambios de engine aprobados (#93–#104) son de alcance grande, así que el
ciclo corrige un fallo reproducible del asistente de nuevo proyecto.

**Diagnóstico.** `NewProjectWizard.create_project()` (`lib/pm_dashboard.py`)
deducía la plataforma del texto visible del desplegable con un mapa de etiquetas
en español (`"Windows"`, `"Linux"`, `"Multiplataforma"`). Como los ítems se
rellenan con `tr(...)`, en inglés la opción «Cross-platform» no coincidía y el
proyecto se creaba como `Knosthalij`. Además, la versión se pasaba cruda a
`format_project_folder()`: un `2` o `v2`, válidos en el diálogo principal, la
CLI y las plantillas, abortaba con «Versión inválida».

**Cambio.** La plataforma canónica viaja como dato del ítem
(`addItem(tr(clave), "Knosthalij"|"Danenone"|"AlphaCube")`) y se lee con
`currentData()`. La versión se normaliza con
`ProjectNameFormatter.normalize_version_base()` antes de construir la carpeta,
igual que el resto de la aplicación.

**Pruebas.** `tests/test_dashboard_new_project.py` añade ocho casos (datos
canónicos en español, inglés, francés y alemán; «Cross-platform» → `-AlphaCube`
con `details.xml` `AlphaCube`; Windows y Linux conservan su plataforma; versión
`2` → `v2.0`; versión sin números → `1.0`). Siete fallan con el código anterior.
`test_dashboard_notifications.py` ejerce la ruta de error con un identificador
inválido (`bad/name`), porque la versión ya no es una entrada inválida.

**Cierre.** Suite completa (2106 pasan, 1 omitida, 64 subtests), `pyflakes` y
`py_compile` limpios. Issue #125 cerrado. No se prepara release: siguen abiertos
los bugs bloqueados por evidencia (#86, #87, #88) y los cambios de engine
aprobados.

## Ciclo 174 — El publisher conserva su capitalización en los metadatos y en la ficha (2026-12-06)

**Triaje.** No hay reportes nuevos ni pull requests. Los tres bugs abiertos
siguen bloqueados por evidencia del equipo del reporte (#86 y #87 necesitan una
grabación en Windows; #88 espera confirmar si la congelación de AIDE persiste).
Los cambios de engine aprobados (#93–#104) son de alcance grande, así que el
ciclo corrige un fallo reproducible de la ley de nombres.

**Diagnóstico.** La ley exige conservar la capitalización del publisher, pero
`build_variables()` (`lib/makeselfEngine/templates.py`) calculaba
`COMPANY = publisher_slug.capitalize()`. `__COMPANY__` alimenta `version.res`,
así que el proyecto generado declaraba `CompanyName`, `FileDescription`,
`ProductName` y `LegalCopyright` con el publisher en minúsculas
(`Jesusquijada34`) mientras `details.xml` conservaba `JesusQuijada34`.
`ProjectDetailsDialog` (`lib/projectDetailsDialog.py`) aplicaba el mismo
`.capitalize()` al publisher de la ficha, y `create_version_res()` de la
fábrica histórica (`lib/projectFactory.py`) lo repetía.

**Cambio.** Las tres rutas usan el publisher normalizado tal cual. Sigue
pasando por `normalize_publisher()` (translitera acentos y colapsa separadores),
pero ya no altera mayúsculas ni minúsculas.

**Pruebas.** `tests/test_publisher_capitalization.py` añade cuatro casos:
variables de plantilla, proyecto creado de extremo a extremo
(`details.xml` + `version.res`), fábrica histórica y ficha del proyecto. Los
cuatro fallan con el código anterior y pasan con el arreglo.

**Cierre.** Suite completa (2110 pasan, 1 omitida, 64 subtests), `pyflakes` y
`py_compile` limpios. Issue #126 cerrado. No se prepara release: siguen abiertos
los bugs bloqueados por evidencia (#86, #87, #88) y los cambios de engine
aprobados.

## Ciclo 175 — La página Crear conserva la capitalización del publisher (2026-12-06)

**Triaje.** No hay reportes nuevos ni pull requests. Los tres bugs abiertos
siguen bloqueados por evidencia del equipo del reporte (#86 y #87 necesitan una
grabación en Windows; #88 espera confirmar si la congelación de AIDE persiste).
Los cambios de engine aprobados (#93–#104) son de alcance grande, así que el
ciclo corrige un fallo reproducible de la ley de nombres en la interfaz.

**Diagnóstico.** La ley exige conservar la capitalización del publisher, pero
`on_github_verification_finished()` (`packagemaker.py`) calculaba
`empresa = self.input_empresa.text().strip().lower().replace(" ", "-")` antes de
llamar a `build_variables()` y `create_project_from_templates()`. Un publisher
`JesusQuijada34` producía la carpeta
`jesusquijada34.demoapp.v1.0-…-Knosthalij` y `details.xml` guardaba
`jesusquijada34`. El asistente `pm_dashboard`, la CLI, las plantillas y la ruta
histórica ya conservaban la capitalización desde R-5d8b3a26; la página Crear
era la única ruta que quedaba.

**Cambio.** Se retira el `.lower()` del fabricante. Los espacios siguen
convirtiéndose en guiones antes de `validate_build_fields()`, y
`ProjectNameFormatter.normalize_publisher()` translitera acentos y colapsa
separadores sin tocar mayúsculas ni minúsculas.

**Pruebas.** `tests/test_create_page_publisher_case.py` construye la GUI real
(`PackageTodoGUI`), rellena el formulario de Crear y crea un proyecto de
extremo a extremo: la carpeta y `details.xml` conservan `JesusQuijada34`; el
segundo caso comprueba que `Jesús` se translitera a `Jesus` sin perder la
mayúscula. Los dos fallan con el código anterior.

**Cierre.** Suite completa (2112 pasan, 1 omitida, 64 subtests), `pyflakes` y
`py_compile` limpios. Issue #127 cerrado. No se prepara release: siguen abiertos
los bugs bloqueados por evidencia (#86, #87, #88) y los cambios de engine
aprobados.

## Ciclo 176 — La compilación acepta los alias históricos de plataforma (2026-12-06)

**Triaje.** No hay reportes nuevos ni pull requests. Los tres bugs abiertos
siguen bloqueados por evidencia del equipo del reporte (#86 y #87 necesitan una
grabación en Windows; #88 espera confirmar si la congelación de AIDE persiste).
Los cambios de engine aprobados (#93–#104) son de alcance grande, así que el
ciclo corrige un fallo reproducible de compatibilidad en el build.

**Diagnóstico.** La ley de nombres sólo admite `Danenone`, `Knosthalij` y
`AlphaCube`, pero los proyectos creados por versiones anteriores pueden
declarar `Windows`, `Linux` o `Multi` en `details.xml`.
`FlangCompiler.parse_details_xml()` guardaba el valor crudo en `platform_type`
y `should_compile_for_platform()` lo comparaba con las tres formas canónicas.
Cualquier alias devolvía `False` para todas las plataformas, así que el build
abortaba con el error de plataforma y no generaba el paquete. La reproducción
con un `details.xml` que declara `Windows` confirmó que ni `Windows` ni `Linux`
pasaban la puerta.

**Cambio.** `parse_details_xml()` normaliza la plataforma con
`ProjectNameFormatter.normalize_platform()`, la misma autoridad que usan la
creación de proyectos, la CLI y el localizador. Un valor desconocido se
conserva tal cual para que el error del build muestre exactamente lo declarado.

**Pruebas.** `tests/test_build_platform_aliases.py` cubre `Windows`, `Linux`,
`Multi`, `windows` y `all`; comprueba que `platform_type` queda canónico, que
el proyecto pasa la puerta de plataforma y que `StoneCube` se conserva para el
mensaje de error. Los nueve subtests de alias fallan con el código anterior y
pasan con el arreglo.

**Cierre.** Suite completa (2115 pasan, 1 omitida, 73 subtests), `pyflakes` y
`py_compile` limpios. Issue #128 cerrado. No se prepara release: siguen abiertos
los bugs bloqueados por evidencia (#86, #87, #88) y los cambios de engine
aprobados.

## Ciclo 177 — El diálogo de creación acepta el payload del CLI (2026-12-06)

**Triaje.** El único reporte nuevo es el issue #129 (R-7f2c4a91, prioridad
media, auditoría interna): el flujo GUI de `create` recibía el diccionario del
CLI y lo trataba como ruta. Los bugs #86 y #87 siguen bloqueados por evidencia
de Windows; #88 espera confirmar la congelación de AIDE. Los cambios de engine
aprobados (#93–#104) siguen pendientes y no se tocan en un ciclo de corrección.

**Diagnóstico.** `_handle_gui_actions()` llama a `showCreateProjectDialog(data)`
con el `dict` que construye `CLIHandler.get_action()`. El método hacía
`os.path.basename(projectPath)` y, con un diccionario, lanzaba `TypeError`; el
diálogo mostraba un error y no creaba nada. Además, el formulario no leía
`--name`, `--version`, `--author`, `--publisher`, `--description` ni
`--platform`, y `_ejecutarCreacionProyecto()` escribía `Knosthalij` tanto en la
carpeta canónica como en `details.xml` aunque se pidiera Linux o Multi.

**Cambio.** Nuevo `_create_project_dialog_defaults()` que acepta la ruta
histórica o el payload del CLI y devuelve los valores iniciales del formulario.
El diálogo prerrellena nombre, versión, autor, publisher, descripción y
plataforma; la ruta simple conserva el nombre de la carpeta y `Knosthalij`.
`_ejecutarCreacionProyecto()` acepta `platform` y `shortname`, usa el
`shortname` como identificador de la aplicación y normaliza la plataforma con
`ProjectNameFormatter.normalize_platform()`. Un valor desconocido se rechaza con
el mensaje de validación antes de crear ninguna carpeta.

**Pruebas.** `tests/test_create_dialog_cli_payload.py` (5 casos; los 5 fallan
con el código anterior): payload del CLI y ruta simple, prerrelleno real del
diálogo sin `TypeError`, creación con `--platform linux` y `--shortname
mi-app` (carpeta `Acme.mi-app.v1.0.0-…-Danenone` y `<platform>Danenone</platform>`)
y rechazo de `StoneCube` sin escribir nada.

**Cierre.** Suite completa (2120 pasan, 1 omitida, 73 subtests), `pyflakes` y
`py_compile` limpios. Issue #129 cerrado. No se prepara release: siguen abiertos
los bugs bloqueados por evidencia (#86, #87, #88) y los cambios de engine
aprobados.

## Ciclo 178 — Notificaciones y pestaña Construir (2026-12-06)

**Triaje.** Tres reportes del propietario: #136 (notificación ilegible), #135
(la pestaña Construir permite repetir el build) y #132 (progreso global,
cabecera comprimida, fallo de red tratado como aviso y notificación que no se
cierra con la «x»). Los bugs #86 y #87 siguen bloqueados por evidencia de
Windows; #88 espera confirmar la congelación de AIDE. Los cambios de engine
aprobados (#93–#104) siguen pendientes.

**Diagnóstico.** El distintivo del tipo era un `QLabel` con
`QGraphicsOpacityEffect` anidado en la sombra del contenedor; Qt lo pintaba
desplazado sobre la descripción. La ficha del proyecto sólo deshabilitaba
«Compilar». El progreso se copiaba bajo el título y el marquee era global. Un
fallo de `pip` sin internet se registraba como `[WARN]`. La tarjeta crecía hacia
abajo y la «x» esperaba a que el puntero saliera.

**Cambio.** `lib/notification_card.py`: `_BadgeLabel` pinta el distintivo y
anima `badge_opacity`; el título reserva `ICON_SIZE - TEXT_SPACING`; la tarjeta
se ancla por su borde inferior; la «x» fuerza el cierre.
`lib/projectDetailsDialog.py`: `_set_building()` bloquea ejecutar, instalar,
borrar, desinstalar y compilar. `packagemaker.py`: el progreso vive sólo en la
barra de estado y el marquee se resuelve por página.
`lib/blindcubeEngine/build_sandbox.py`: `is_network_failure()` y `[ERROR]` con
paso al backend embebido y dependencias locales.

**Pruebas.** `tests/test_notification_icons.py`,
`tests/test_notification_card_redesign.py`,
`tests/test_activity_bar_and_subtitle.py`, `tests/test_live_mode.py`,
`tests/test_project_details_build_lock.py` y
`tests/test_build_sandbox_network.py`.

**Cierre.** Suite completa (2138 pasan, 1 omitida, 73 subtests), `pyflakes` y
`py_compile` limpios. Issues #135 y #132 cerrados; #136 queda abierto sólo por
la petición de actualización automática con reinicio, registrada como Q-046 en
`CONFIRM.MD`. No se prepara release: siguen abiertos los bugs bloqueados por
evidencia y los cambios de engine aprobados.

## Ciclo 180 — El arranque recuerda la familia tipográfica (2026-12-07)

**Triaje.** Sin bugs nuevos ni evidencia nueva en los bloqueados (#86, #87, #88
y el `WIN32: ACCESO DENEGADO` de #133). No hay pull requests abiertos. La cola
accionable son las mejoras de arranque P-0130 (#130), P-0131 (#131) y P-0134
(#134). Q-046 y Q-047 siguen esperando al propietario.

**Diagnóstico.** La fase «fuente» costó 7,19 s en #134. `QFontDatabase.families()`
se ejecutaba en cada arranque; las cachés existentes sólo evitaban repetirla
dentro del mismo proceso. La familia elegida casi nunca cambia entre sesiones.

**Cambio.** `lib/font_manager.py` persiste la familia resuelta en
`data/fonts/.preferred_families.json` con la firma de la caché de fuentes y una
caducidad de 7 días; descargar o borrar una fuente invalida el recuerdo.
`lib/fluent_theme.py` la consulta antes de enumerar (UI y monoespaciada).

**Medición.** Dos procesos offscreen: primer arranque 1 enumeración, segundo 0.

**Pruebas.** Cuatro casos nuevos en `tests/test_font_startup_caching.py` y el
fixture aislado en `tmp_path`.

**Cierre.** Suite completa (2146 pasan, 1 omitida, 73 subtests), `pyflakes` y
`py_compile` limpios. Las mejoras siguen abiertas hasta medir «página inicial»
en el equipo del reporte. No se prepara release.

## Ciclo 181 — La limpieza del build conserva las carpetas del usuario (2026-12-07)

**Triaje.** Sin evidencia nueva en los bugs bloqueados (#86, #87, #88 y el
`WIN32: ACCESO DENEGADO` de #133). No hay pull requests abiertos. Se revisa el
reporte #133 y se reproduce en Linux el borrado destructivo de `build/` y
`dist/` con un proyecto de plantilla.

**Diagnóstico.** `FlangCompiler._cleanup_build_artifacts()` borraba `dist` y
`build` completos siempre que existieran, incluso cuando ya estaban en el
proyecto y el build había fallado. Un proyecto con `build/user_asset.txt` y
`dist/user_asset.txt` perdía ambos archivos tras el fallo de Nuitka.

**Cambio.** Instantánea en `FlangCompiler.__init__` de los hijos de
`dist`/`build`, los `*.spec` y las carpetas de Nuitka. La limpieza elimina sólo
lo que no estaba en la instantánea; si la carpeta no existía, se borra entera.

**Pruebas.** `BuildArtifactCleanupTests` cubre conservar archivos previos y
borrar artefactos nuevos, y eliminar carpetas que no existían. Build real del
proyecto de plantilla: el fallo de Nuitka ya no borra los archivos del usuario.

**Cierre.** Suite completa (2147 pasan, 1 omitida, 73 subtests), `pyflakes` y
`py_compile` limpios. Issue #133 sigue abierto por el `WIN32: ACCESO DENEGADO`.
No se prepara release.


## Ciclo 182 — El aviso de parche por git permite actualizar (2026-12-07)

**Triaje.** Sin evidencia nueva en los bugs bloqueados (#86, #87, #88 y el
`WIN32: ACCESO DENEGADO` de #133). No hay pull requests abiertos. El reporte
#136 pide actualizaciones automáticas; la parte de renderizado ya está
corregida y en observación. Se revisa la petición y se separa lo seguro de lo
que necesita decisión del propietario.

**Diagnóstico.** `_update_notification_actions()` sólo devolvía una acción para
el canal de releases («Ver release»). En un clon de git, el aviso automático de
un commit nuevo no tenía ninguna acción: el usuario debía abrir Configuración y
buscar el botón «Actualizar ahora».

**Cambio.** El aviso del canal git ofrece ahora «Actualizar ahora», que llama
al flujo existente de confirmación y aplicación (Q-041). La acción sólo aparece
si `self_update.plan().can_apply` es verdadero, así que no se ofrece cuando el
árbol está sucio o la actualización está desactivada. Aplicar y reiniciar sin
intervención sigue en Q-046 (requiere decisión del propietario por ejecutar
código remoto y reiniciar el proceso).

**Pruebas.** `tests/test_patch_watch_ui.py`: la acción existe y su callback
llama a `_on_self_update_requested`; no se ofrece si `plan()` no puede aplicar;
el aviso real la recibe en `actions`. Los 22 tests del módulo pasan.

**Cierre.** Suite completa, `pyflakes` y `py_compile` limpios. Issue #136 sigue
abierto por Q-046. No se prepara release (siguen cambios de engine aprobados y
pendientes, y hay reportes de menos de 7 días).

## Ciclo 183 — El aviso de parche consulta el clon una sola vez (2026-12-07)

**Triaje.** Sin evidencia nueva en los bugs bloqueados (#86, #87, #88 y el
`WIN32: ACCESO DENEGADO` de #133) y sin pull requests abiertos. #130, #131 y
#134 siguen esperando el perfilado en el equipo del reporte; el arranque
sintético en este equipo es de milisegundos por fase, así que no hay una causa
reproducible que atacar. Q-046 (aplicación y reinicio automáticos) y Q-047
(motores y formatos) siguen pendientes de la decisión del propietario.

**Diagnóstico.** El aviso de parche resolvía `self_update.plan()` dos veces en
el hilo de la GUI: una en `_refresh_self_update_button()` y otra en
`_update_notification_actions()`. Cada `plan()` lanza cinco procesos `git`.
Además, el corte de avisos repetidos estaba después de la primera consulta, de
modo que el modo en vivo volvía a sondear el clon en cada tick de dos minutos
aunque el commit remoto no cambiara.

**Cambio.** `_on_patch_checked()` calcula el plan una sola vez con
`_self_update_plan_for()`, lo comparte con el botón y con la acción de la
notificación, y devuelve antes de consultar cuando el estado y el commit remoto
se repiten. `_refresh_self_update_button()` acepta el plan ya calculado; un
`None` explícito significa «no disponible» y no vuelve a lanzar `git`. No hay
cambio de motor, de formato `.iflapp` ni de API.

**Pruebas.** `tests/test_patch_watch_ui.py`: el aviso consulta el clon una sola
vez, un tick repetido no lo vuelve a consultar, un commit nuevo sí, y el botón
reutiliza el plan recibido. Los 25 tests del módulo pasan.

**Cierre.** Suite completa: 2153 pasan, 1 omitida, 73 subtests; `pyflakes` y
`py_compile` limpios. Issue #136 sigue abierto por Q-046. No se prepara release
(siguen cambios de engine aprobados y pendientes, y hay reportes de menos de
7 días).


## Ciclo 184 — La versión de la app no depende del directorio de trabajo (2026-12-07)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Los bugs bloqueados
(#86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133) siguen esperando evidencia
del equipo del reporte; #130, #131 y #134 esperan perfilado. En la auditoría
interna aparece un bug reproducible: al arrancar la GUI desde otra carpeta el
título muestra «Influent Package Maker vNot available» y la TUI «3.x».

**Diagnóstico.** `get_app_version()` y `tui._get_version()` leían `details.xml`
desde `os.getcwd()`. La versión de la aplicación depende de su propio
`details.xml`, no del directorio de lanzamiento; además, arrancar dentro de un
proyecto mostraba la versión del proyecto. El CLI ya resolvía la ruta con
`cliHandler._find_details_xml()`.

**Cambio.** `lib/app_version.py` centraliza las raíces candidatas (bundle
congelado, ejecutable, módulo y CWD como último respaldo) y devuelve la primera
versión legible, saltando XML corruptos. GUI y TUI delegan en él.

**Pruebas.** `tests/test_app_version_cwd.py` (6 casos): CWD sin efecto, señuelo
en el CWD, versión de la TUI, respaldo sin archivo, XML corrupto y prioridad
del bundle congelado. La ventana real construida desde `/tmp` pasa de
«vNot available» a «v3.2.7-26.05-20.13».

**Cierre.** Suite completa: 2159 pasan, 1 omitida, 73 subtests; `pyflakes` y
`py_compile` limpios. No se prepara release: siguen cambios de engine pendientes de aprobación
y pendientes, la observación de cuatro correcciones termina el 2026-12-09/10 y
no han pasado 7 días sin reportes.


## Ciclo 185 — El build no escribe `app-icon.png` en el proyecto (issue #133)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados
#86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #130, #131 y #134 esperan
perfilado. Se reproduce en Linux una parte del reporte de #133 que no estaba
cubierta: el build inyecta archivos en el proyecto.

**Reproducción.** Se crea un proyecto con el CLI headless (`create --headless`)
y se compila con zipapp. La carpeta `app/` del proyecto nace con
`app-icon.ico`; tras el build aparece `app/app-icon.png`, que el usuario no
creó y que además se copia al paquete. Si el proyecto ya tuviera un PNG propio,
la conversión lo sobrescribía con una miniatura de 64 px.

**Causa.** `BuildThread._compile_binary()` calculaba
`png_icon = str(icon_to_use).replace(".ico", ".png")`, es decir, escribía la
conversión junto al icono original, y nunca la borraba.

**Cambio.** `_prepare_linux_icon()` usa el PNG que ya exista junto al ICO; si no
hay, convierte en `<build_dir>/pm-icon/`, un directorio temporal que el
`finally` de `_compile_binary` ya elimina. `create_package()` llama a
`_ensure_package_icon()`, que genera `app/app-icon.png` sobre la **copia
empaquetada** cuando falta, de modo que el paquete Linux conserva el icono sin
mutar la fuente.

**Pruebas.** `tests/test_build_icon_artifact.py` (2 casos): el build no crea el
PNG en el proyecto y el paquete Linux sí lo lleva; un PNG propio se conserva
byte a byte. Verificado también con un build real: el proyecto queda con
`app-icon.ico` y el paquete con `app-icon.ico` + `app-icon.png`.

**Cierre.** Suite completa: 2161 pasan, 1 omitida, 73 subtests; `pyflakes` y
`py_compile` limpios. No se prepara release: siguen cambios de engine
pendientes de aprobación, la observación de cuatro correcciones termina el
2026-12-09/10 y no han pasado 7 días sin reportes.

## Ciclo 186 — La bandeja de notificaciones no apila avisos fuera de la pantalla (issue #136)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados
#86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #130, #131 y #134 esperan
perfilado y Q-046/Q-047 siguen pendientes de aprobación. En la auditoría
interna del reporte de notificaciones aparece un bug reproducible de geometría:
el apilado no mira la altura de la pantalla.

**Reproducción.** Con el manager real y la pantalla de pruebas (800x800) se
abren cinco avisos persistentes: el quinto queda en `y = -123`, fuera de la
pantalla. En el equipo del reporte (1366x768) ocurre lo mismo: cinco tarjetas de
167 px más el contador superan la altura disponible.

**Causa.** `NotificationManager._show_notification()` apilaba desde abajo con
la altura real de cada tarjeta y el desplazamiento del contador, pero el límite
era un número fijo (`MAX_NOTIFICATIONS = 5`) sin comprobar si la siguiente
cabía.

**Cambio.** Antes de mostrar se calcula la posición con el alto real de la
tarjeta y el desplazamiento que tendrá el contador (`_bottom_shift_for()`, que
generaliza `_bottom_shift()`). Si la ventana cruzaría `TOP_MARGIN` (8 px) y ya
hay un aviso visible, el aviso se encola y aparece al cerrar otro. El primero
siempre se muestra para no dejar la bandeja vacía en pantallas muy pequeñas.

**Pruebas.** `tests/test_notification_stack_fit.py` (6 casos) cubre la cola, el
margen superior, el caso 1366x768, el drenaje de la cola al cerrar, la pantalla
diminuta y el límite de cinco en pantalla alta. `test_notification_counter.py`
usa una pantalla alta para medir sólo el contador.

**Cierre.** Suite completa: 2167 pasan, 1 omitida, 73 subtests; `pyflakes` y `py_compile` limpios. No se
prepara release: siguen cambios de engine pendientes de aprobación, la
observación de varias correcciones termina el 2026-12-09/10/11 y no han pasado
7 días sin reportes.

## Ciclo 187 — El empaquetado respeta las negaciones del `.gitignore` (issue #133)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados
#86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #130, #131 y #134 esperan
perfilado en el equipo del reporte y Q-046/Q-047 siguen pendientes de
aprobación. En la parte de `.gitignore` del reporte de #133 queda un bug
reproducible: las negaciones se ignoraban.

**Reproducción.** Proyecto con `.gitignore` que contiene `*.log` y
`!importante.log`. Con el compilador real,
`_should_exclude("importante.log", patrones)` devolvía `True`: el archivo
desaparecía del paquete aunque el usuario lo había excluido de la exclusión.

**Causa.** `_should_exclude()` salía en la primera coincidencia y comparaba la
línea `!importante.log` como texto literal, que nunca coincide con un nombre de
archivo. Como `*.log` ya había coincidido antes, la decisión quedaba en
«excluir». Además, `_load_gitignore_patterns()` descartaba el `/` inicial, así
que un patrón anclado a la raíz valía en cualquier subcarpeta.

**Cambio.** Los patrones se evalúan en orden y la última coincidencia manda,
como en git: cada coincidencia actualiza la decisión y las líneas `!patrón`
vuelven a incluir. El `/` inicial se conserva al leer el archivo y
`_matches_gitignore()` lo trata como ancla a la raíz del proyecto. Los patrones
por defecto (`build`, `dist`, `*.py`, `*.pyc`, ...) siguen actuando mientras el
usuario no los niegue.

**Pruebas.** `tests/test_package_gitignore_paths.py` añade tres casos: copia
real con negación, última coincidencia gana (incluida una negación que rescata
un `.py` del patrón por defecto) y anclaje del `/` inicial.

**Cierre.** Suite completa: 2170 pasan, 1 omitida, 73 subtests; `pyflakes` y
`py_compile` limpios. No se prepara release: siguen cambios de engine pendientes
de aprobación, la observación de varias correcciones termina el
2026-12-09/10/11 y no han pasado 7 días sin reportes.

## Ciclo 188 — El reporte de tirones ya no culpa a lo que el splash ocultó (issue #130)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados
#86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133 (falta evidencia del equipo
del reporte); #131 y #134 esperan perfilado en ese mismo equipo; Q-046 y Q-047
siguen pendientes de aprobación. Al revisar #130 se ve que su propio reporte se
contradice: «Espera mínima del splash: 5,00 s» e «Interfaz lista en: 5,02 s», con
un tirón de 2,9 s que el usuario no pudo ver.

**Reproducción.** `startup_lag_report()` con `minimum=5.0`, `ready=5.02` y las
fases del reporte real (`fuente` 1,12 s, `ventana` 2,86 s, página inicial
1,97 s) devolvía «[auto] Arranque con tirones (2.9 s en ventana)». La cortina
cubrió todo el arranque; el issue era ruido.

**Causa.** El enmascarado de las fases previas a `compuerta` sólo se aplicaba
con `measured < expected` (estrictamente menor). Con 5,02 s sobre 5,00 s la
comparación era falsa y se reportaban todas las fases lentas, aunque el exceso
(0,02 s) estuviera muy por debajo de la tolerancia de jitter de 0,5 s que el
mismo módulo usa para decidir si la interfaz llegó tarde.

**Cambio.** La cobertura del splash usa `OVERDUE_TOLERANCE_SECONDS`: mientras
`measured - expected < 0,5 s` sólo se reportan los tramos posteriores a la
compuerta (`espera_extra`, desvanecido, notificaciones). A partir de medio
segundo de exceso se reporta como antes, así que #131 y #134 siguen generando su
issue. Además, `init_create_tab()` cierra dos tramos propios
(`ventana_pagina_barra` y `ventana_pagina_formulario`) para que el siguiente
reporte diga en qué parte de la página inicial se va el tiempo, y
`_startup_mark()` deja de anotar cuando la ventana ya está construida para que
abrir una página diferida no alargue el desglose.

**Pruebas.** `tests/test_startup_timing.py` añade el caso de #130 (en rojo antes
del cambio) y comprueba el límite de 0,5 s. `tests/test_startup_phase_labels.py`
fija el nuevo desglose, exige las dos etiquetas nuevas en los 14 catálogos y
verifica que `page_build` no añade tramos.

**Cierre.** Suite completa: 2172 pasan, 1 omitida, 73 subtests; `pyflakes` y
`py_compile` limpios. No se prepara release: siguen cambios de engine pendientes
de aprobación, la observación de varias correcciones termina el
2026-12-09/10/11 y no han pasado 7 días sin reportes.

## Ciclo 189 — El backend PyInstaller no escribe el icono en el proyecto (issue #133)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados
#86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133 (falta evidencia del equipo
del reporte); #131 y #134 esperan perfilado en ese mismo equipo; Q-046 y Q-047
siguen pendientes de aprobación. El ciclo 185 corrigió la inyección de
`app/app-icon.png` en `BuildThread`, pero al revisar las demás rutas de
compilación aparece la misma escritura en el backend PyInstaller.

**Reproducción.** Proyecto temporal con `app/app-icon.ico` y `demo.py`;
`EmbeddedPyInstaller.compile_to_exe()` con el backend real (PyInstaller 6.22.3)
dejaba `app/app-icon.png` junto al `.ico`. Tras el cambio, la carpeta sólo
conserva `app-icon.ico`.

**Causa.** `compile_to_exe()` convertía el `.ico` con
`icon_path.replace(".ico", ".png")`, es decir, en la carpeta del proyecto, y no
borraba el resultado. La ruta se usa desde `iflapp_ide.compile_project()` y desde
cualquier llamada directa al backend; `BuildThread` ya pasaba un PNG temporal,
así que el bug quedaba oculto en el flujo principal.

**Cambio.** `_linux_icon()` escribe la conversión en
`<build>/pm-icon/app-icon.png` y devuelve esa ruta; si falla, conserva el icono
original. El directorio de compilación es temporal en `iflapp_ide` y lo borra
`BuildThread`, de modo que el PNG no queda en la fuente del usuario.

**Pruebas.** `tests/test_pyinstaller_icon_temp.py` cubre la ruta de la
conversión, el PNG que se usa tal cual, el fallo de conversión y el argumento
`--icon` con `PyInstaller.__main__.run` aislado.

**Cierre.** Suite completa: 2176 pasan, 1 omitida, 73 subtests; `pyflakes` y
`py_compile` limpios. R-5c8e2a91 queda en observación hasta el 2026-12-11. No se
prepara release: siguen cambios de engine pendientes de aprobación, la
observación de varias correcciones termina el 2026-12-09/10/11 y no han pasado 7
días sin reportes.

## Ciclo 190 — La ayuda describe el paquete que el build genera de verdad (issue #133)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados
#86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan perfilado
en el equipo del reporte. Q-046 (actualización y reinicio automáticos) y Q-047
(motores y formatos) no cumplen las restricciones duras de la sección 21 y
siguen pendientes del propietario. Al revisar la documentación visible para el
issue #133 aparece una contradicción con el producto.

**Reproducción.** Compilación real con `--compiler zipapp` y con
`--engine flatcube` sobre un proyecto temporal: en ambos casos el único
artefacto es `Acme.demo-uno.v1.0-26.12-08.08-Danenone.iflapp`. El manifiesto
lleva el binario compilado, `iflapp_format.py`, `updater.py` y los marcadores
`.container`; no incluye `dist/`, `__pycache__`, `.pyc`, `.spec` ni el `.py`
fuente. La ayuda, en cambio, decía que el build generaba también un
`.blindkpkg`.

**Causa.** `help.topics.artifacts.body` se redactó para los contenedores nuevos
de los motores (`.blindkpkg`/`.flatkpkg`), que existen en `container.py` pero
que `BuildThread` todavía no usa: el empaquetado sigue en `pack_iflapp()`. El
README ya describía el `.iflapp`, así que la ayuda era la única superficie
desactualizada.

**Cambio.** Se actualizan los 12 catálogos curados de
`tools/translations_help.py` y los textos base `lang/es.json`/`lang/en.json`; el
resto se regenera con `python -m tools.generate_lang_files` (dos líneas por
archivo). La ayuda dice ahora que el `.iflapp` lleva el binario blindado dentro
y que el `.run` es opcional. `--list-engines` añade una nota traducida que
aclara que el build empaqueta `.iflapp` y que los contenedores
`.blindkpkg`/`.flatkpkg` aún no se generan.

**Pruebas.** `tests/test_help_page.py::test_artifacts_topic_describes_the_real_build_output`
recorre los 14 catálogos: falla si aparece `.blindkpkg`/`.flatkpkg` o si falta
`.iflapp`. `tests/test_cli_i18n.py::test_engine_report_explains_the_real_build_output`
comprueba la nota del CLI. Ambas fallan con el texto anterior.

**Cierre.** Suite completa: 2178 pasan, 1 omitida, 73 subtests; `pyflakes` y
`py_compile` limpios. No se prepara release: Q-046/Q-047 siguen pendientes y no
han pasado 7 días sin reportes. La observación de R-4c8d2f61, R-7a1e5c93 y
R-2f9b6d47 termina el 2026-12-09.

## Ciclo 196 — La ficha del proyecto sigue el idioma de la interfaz (P-0141, issue #138)

**Triaje.** Sin bugs nuevos reproducibles ni pull requests abiertos. Siguen
bloqueados #86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134
esperan perfilado en el equipo del reporte. Q-046 y Q-047 siguen pendientes de
la decisión del propietario porque no cumplen las restricciones duras de la
sección 21. El único trabajo nuevo es la mejora **P-0141** (issue #138), i18n de
la ficha del proyecto.

**Reproducción.** Con la interfaz en francés, `ProjectDetailsDialog` mostraba
«Proyecto: Mi App», «Scripts ejecutables:» e «Instalado» en español y los
valores de reserva «Unknown» en inglés, mientras el resto del diálogo ya salía
traducido.

**Causa.** Cuatro textos visibles se construían con literales en `init_ui()` y
no tenían clave en los catálogos; los avisos de error de desinstalar/borrar
usaban además el literal «Error».

**Cambio.** El título usa `manager.title_app`/`manager.title_project` con
`{name}`, la cabecera `manager.scripts`, la insignia `manager.installed` y los
valores de reserva `common.unknown`; los avisos de error pasan a
`common.error`. Las cinco claves se añaden a `lang/es.json`/`lang/en.json` y a
los doce idiomas restantes en `tools/translations_curated.py`; los catálogos se
regeneran con `python -m tools.generate_lang_files` (nueve líneas por archivo).

**Pruebas.** `tests/test_project_details_i18n.py` (5 casos): título, cabecera,
categoría e insignia en francés y japonés, vuelta al inglés, cobertura de las
cinco claves en los catorce catálogos con `{name}` conservado y guardia contra
los literales antiguos. Los cuatro primeros fallan con el código anterior.

**Cierre.** Suite completa: 2232 pasan, 1 omitida, 73 subtests; `pyflakes` y
`py_compile` limpios. No requiere observación ni release: es una mejora de
traducción sin cambios de comportamiento del engine, y Q-046/Q-047 siguen
pendientes.


## Ciclo 250 — La prueba del cierre automático no depende del temporizador de Qt (R-8e4c1f72)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados #86,
#87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan perfilado en
el equipo del reporte. Q-046 (actualización y reinicio automáticos) y Q-047
(motores y formatos) no cumplen las restricciones duras de la sección 21 y
siguen pendientes del propietario. La novedad es que la suite completa no está
verde en este entorno.

**Reproducción.** `QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q`
termina con `1 failed, 2469 passed, 1 skipped`:
`tests/test_notification_card_timers.py::TestAutoCloseTimer::test_show_arms_the_close_timer`
espera `remainingTime() <= 5000` y recibe 5236 ms. El caso falla igual en
aislamiento.

**Causa.** El `QTimer` de la tarjeta usa el tipo por defecto (`CoarseTimer`), que
Qt estira hasta un 5 % para agrupar temporizadores. `interval()` es 5000 pero
`remainingTime()` puede devolver más. La tarjeta funciona bien; la aserción
medía una propiedad no garantizada por Qt.

**Cambio.** La prueba verifica el contrato real: temporizador activo,
`interval() == 5000` y `remainingTime() > 0`. No se modifica la tarjeta ni se
fuerza `PreciseTimer`.

**Pruebas.** Los 8 casos de `tests/test_notification_card_timers.py` pasan en
aislamiento y con la suite completa.

**Cierre.** Suite completa: 2470 pasan, 1 omitida, 73 subtests; `pyflakes` y
`py_compile` limpios. No se prepara release: Q-046/Q-047 siguen pendientes y los
issues abiertos no han cerrado.


## Ciclo 251 — El asistente de creación de la TUI no cae con rutas sin permisos (R-4c7e9b21)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados #86,
#87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan perfilado en
el equipo del reporte. Q-046 (actualización y reinicio automáticos) y Q-047
(motores y formatos) no cumplen las restricciones duras de la sección 21 y
siguen pendientes del propietario. La suite completa está verde en este entorno.

**Reproducción.** Con Python 3.13, una carpeta sin permiso de lectura hace que
`Path.is_file()` lance `PermissionError`. El asistente de creación comprobaba el
icono con `Path(...).is_file()` directo: escribir una ruta dentro de esa carpeta
cerraba la TUI con traceback antes de crear el proyecto. El mismo patrón estaba
en `_apply_project_icon()` (`source.is_file()`) y en el respaldo de
`_resolve_created_project()` (`candidate.is_dir()`).

**Causa.** La TUI ya tenía `_safe_exists()` para las rutas del usuario, pero los
tres puntos que distinguen archivo o carpeta seguían llamando a los métodos de
`Path` sin protección. Desde Python 3.13 esos métodos propagan `OSError` cuando
el directorio padre no es accesible.

**Cambio.** Se añaden `_safe_is_file()` y `_safe_is_dir()`, que devuelven
`False` ante `OSError`, y se usan en la validación del icono del asistente, en
la copia del icono y en el respaldo por nombre de la carpeta creada. Una ruta
ilegible se trata como inexistente: el asistente avisa y continúa.

**Pruebas.** `tests/test_tui_unreadable_paths.py` (3 casos nuevos): el asistente
crea el proyecto y avisa del icono inválido, el respaldo de la carpeta devuelve
`None` y la copia del icono devuelve `False`, sin traceback. Los tres fallan con
el código anterior.

**Cierre.** Suite completa: 2473 pasan, 1 omitida, 73 subtests; `pyflakes` y
`py_compile` limpios. No se prepara release: Q-046/Q-047 siguen pendientes y los
issues abiertos no han cerrado.


## Ciclo 252 — El build manual de la TUI usa lo que el usuario escribe y los enlaces ya no dan 404 (R-3b6e8c24, R-7d2c5a91)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados #86,
#87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan perfilado en
el equipo del reporte. Q-046 (actualización y reinicio automáticos) y Q-047
(motores y formatos) no cumplen las restricciones duras de la sección 21 y
siguen pendientes del propietario. La suite completa está verde en este entorno.

**Reproducción.** En «Construir paquete» → ruta manual, la TUI pedía fabricante,
nombre interno y versión, mostraba los valores editados en el resumen y luego
construía con los metadatos de `details.xml`: los tres campos no llegaban al
CLI. Una ruta `~/proyecto` se rechazaba como inexistente aunque la carpeta
existiera. Además, «Acerca de» y el cuerpo de la ayuda enlazaban a
`https://github.com/Influent-PackageMaker`, que responde 404.

**Causa.** `_screen_build()` ofrecía campos que `--buildthis` no acepta como
sobreescritura y comprobaba la ruta con `_safe_exists()` sin `expanduser()`. El
enlace se había escrito a mano en `lib/tui.py` y en `tui.help_body` de los
catorce catálogos; la organización real es `JesusQuijada34`.

**Cambio.** El modo manual muestra los metadatos leídos de `details.xml` y pide
sólo la carpeta de salida; la ruta del proyecto se normaliza con
`Path.expanduser()`. El enlace se sustituye en `lib/tui.py`, `lang/es.json` y
`lang/en.json`, y los doce catálogos restantes se regeneran con
`python -m tools.generate_lang_files`.

**Pruebas.** `tests/test_tui_build_command.py`: el modo manual hace sólo dos
preguntas y `~/demo` llega al comando como la carpeta real.
`tests/test_tui_about_link.py`: «Acerca de» y `tr("tui.help_body")` contienen el
repositorio real y no la organización inexistente. Los casos nuevos fallan con
el código anterior.

**Cierre.** Suite completa: 2476 pasan, 1 omitida, 73 subtests; `pyflakes` y `py_compile` limpios. No se
prepara release: Q-046/Q-047 siguen pendientes y los issues abiertos no han
cerrado. Se archivan R-4e8b1d27 y R-2f9d4b17 tras cumplir su observación.


## Ciclo 253 — La carpeta de proyectos con `~` se guarda expandida (R-5f2c8a41)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados #86,
#87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan perfilado en
el equipo del reporte; #136 queda abierto sólo por Q-046. Q-046 y Q-047 siguen
pendientes del propietario. La suite completa está verde en este entorno.

**Reproducción.** Guardar `~/proyectos` en Configuración (GUI o TUI) dejaba la
cadena literal en `pm.data`. `ensure_config_directories` creaba entonces
`./~/proyectos`, `to_legacy_app_config` devolvía `BASE_DIR` sin expandir y el
CLI `create` construía los proyectos en una ruta distinta de la que la TUI
mostraba al leer (`_base_dir` sí expandía).

**Causa.** `PMDataStore.set_user()` almacenaba el valor tal cual y no había
ninguna normalización al cargar la configuración ni al crear las carpetas.

**Cambio.** `lib/file_ops.expand_user_path()` centraliza la expansión.
`set_user()` lo aplica a `base_dir` y `fluthin_apps`; `load_merged_app_config()`
normaliza los valores ya guardados; `to_legacy_app_config()` devuelve
`BASE_DIR`/`Fluthin_APPS` expandidos; y `ensure_config_directories()` expande
antes de crear.

**Pruebas.** `tests/test_config_base_dir_expanduser.py` (9 casos): guardado y
recarga, migración de un `pm.data` con `~` literal, salida de
`to_legacy_app_config()`, `load_merged_app_config()`, creación de carpetas sin
un directorio `~` y guardado desde la Configuración de la TUI. Los casos de
`set_user`, `ensure_config_directories` y TUI fallan con el código anterior.

**Cierre.** Suite completa: 2485 pasan, 1 omitida, 73 subtests; `pyflakes` y
`py_compile` limpios. No se prepara release: Q-046/Q-047 siguen pendientes y los
issues abiertos no han cerrado.


## Ciclo 254 — La TUI arranca en el idioma configurado y traduce su menú (R-8c3d5f21)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados #86,
#87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan perfilado en
el equipo del reporte; #136 queda abierto sólo por Q-046. Q-046 y Q-047 siguen
pendientes del propietario. La suite completa está verde en este entorno.

**Reproducción.** `--tui` mostraba «Menú Principal» y las entradas
`tui.menu_create`, `tui.menu_build`, `tui.menu_manager`… aunque `language`
fuese otro. Cambiar el idioma en Configuración no cambiaba nada ni en la sesión
ni al reiniciar.

**Causa.** `run_tui()` nunca inicializaba `i18n`; sólo la GUI llamaba a
`i18n.initialize`. `_MAIN_MENU` guarda las claves en variables, así que
`tr(label)` no permitía auditarlas y las siete etiquetas nunca se añadieron a
`lang/*.json`. `_screen_config()` guardaba el idioma pero no recargaba el
catálogo. Sin inicializar, una clave ausente podía además intentar la
traducción automática por red desde la terminal.

**Cambio.** `lib/tui.py` gana `_configured_language()` y `_apply_language()`;
`run_tui()` carga el idioma de `data/pm.data` al arrancar y `_screen_config()`
recarga el catálogo al guardar o restablecer. Las siete etiquetas `tui.menu_*`
se añaden a los 14 catálogos mediante `tools/translations_curated.py` y
`python -m tools.generate_lang_files`.

**Pruebas.** `tests/test_tui_i18n.py` (5 casos): las siete claves existen en los
14 catálogos, `run_tui()` muestra el menú en inglés con `language=en`, guardar y
restablecer Configuración recargan el idioma y un catálogo ilegible cae a
español. `tests/test_tui_config_language.py` aísla el recargado para no filtrar
el idioma entre pruebas.

**Cierre.** Suite completa: 2490 pasan, 1 omitida, 73 subtests; `pyflakes` y
`py_compile` limpios. No se prepara release: Q-046/Q-047 siguen pendientes y los
issues abiertos no han cerrado.

## Ciclo 255 — La TUI ya no se cierra al pulsar Enter en el menú (R-6d3f8a12)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados #86,
#87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan el perfilado
en el equipo del reporte; #136 queda abierto sólo por Q-046 y #133 por Q-047,
ambos pendientes del propietario. La suite de partida estaba en verde (2490
pasan, 1 omitida, 73 subtests).

**Reproducción.** `printf '\n' | python packagemaker.py --tui` imprimía «Hasta
pronto» y terminaba con código 0. Lo mismo ocurría con `abc`, `1 2` o `-`, y
dentro de un submenú la entrada inválida volvía a la pantalla anterior. La ayuda
de la TUI dice que Enter confirma selecciones, así que el cierre era engañoso.

**Causa.** `_select_menu()` devolvía `-1` tanto para «volver/salir» (`q`, `b`,
`quit`, `back`, Ctrl+C o EOF) como para una entrada no numérica.
`run_tui()` interpreta `-1` como salir y los submenús como volver, así que un
error de parseo se confundía con una orden explícita.

**Cambio.** `_select_menu()` devuelve `-2` cuando la entrada no es un número y
conserva `-1` para volver/salir y las interrupciones. Los tres llamadores ya
ignoraban los valores fuera de rango, de modo que `-2` repinta el menú actual.
También se movió la cadena de documentación de `_print_menu()`, que estaba
después de una asignación.

**Pruebas.** `tests/test_tui_menu_input.py` (12 casos): entrada vacía y textos
no numéricos devuelven `-2`; `q`/`b`/`quit`/`back` y EOF conservan `-1`; una
opción válida se devuelve tal cual; y `run_tui()` con `["", "0"]` pide dos
entradas (Enter repinta, `0` sale). Los 89 tests de TUI siguen pasando.

**Cierre.** Suite completa: 2502 pasan, 1 omitida, 73 subtests; `pyflakes` y
`py_compile` limpios. No se prepara release: Q-046/Q-047 siguen pendientes y los
issues abiertos no han cerrado.

## Ciclo 256 — La ayuda de la TUI sobrevive a líneas en blanco con espacios (R-9b4e1c72)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados #86,
#87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan el perfilado
en el equipo del reporte; #136 y #133 esperan Q-046/Q-047. La suite de partida
estaba en verde (2502 pasan, 1 omitida, 73 subtests).

**Reproducción.** `_screen_help()` con un `tui.help_body` que contiene una línea
de dos espacios lanzaba `IndexError: string index out of range`. El mismo camino
se dispara con un salto `\r\n` (la línea queda como «  \r»), que es lo que deja
un catálogo editado en Windows. `run_tui()` sólo captura `KeyboardInterrupt`, así
que la TUI se cerraba.

**Causa.** La pantalla comprobaba `not _line` para decidir si la línea estaba
vacía, pero después indexaba `_line.strip()[0]` cuando la línea empezaba por dos
espacios. Una línea de sólo espacios (o de espacios más `\r`) pasaba el primer
filtro y el índice reventaba.

**Cambio.** Se calcula `stripped = _line.strip()` una vez; si está vacío se
imprime una línea en blanco, y la negrita sólo se aplica cuando la línea empieza
por dos espacios y el primer carácter visible es un dígito. El texto normal se
imprime intacto.

**Pruebas.** `tests/test_tui_help_rendering.py` (5 casos): línea de sólo
espacios, línea `\r\n` vacía, cuerpo vacío y cuerpo de sólo espacios no lanzan;
las opciones numeradas con dos espacios siguen en negrita y el texto normal
(incluido el que empieza por tabulador) no se altera. Los casos de línea en
blanco con espacios fallan con el código anterior.

**Cierre.** Suite completa: 2507 pasan, 1 omitida, 73 subtests; `pyflakes` y
`py_compile` limpios. No se prepara release: Q-046/Q-047 siguen pendientes y los
issues abiertos no han cerrado.


## Ciclo 257 — Los modificadores del build y `--ide-scan-json` sueltos ya no abren la ventana (R-8e5c2a91)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados #86,
#87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan el perfilado en
el equipo del reporte; #136 y #133 esperan Q-046/Q-047. La suite de partida
estaba en verde (2522 pasan, 1 omitida, 81 subtests).

**Reproducción.** `python packagemaker.py --ide-scan-json` en un equipo sin
pantalla se quedaba esperando: `get_action()` devolvía `None` y `main()` abría la
GUI/TUI como si no hubiera argumentos. Lo mismo con `--output DIR`,
`--platform Linux`, `--compiler nuitka`, `--engine blindcube`, `--password …`,
`--no-sandbox`, `--dropper` y `--harden all` a solas.

**Causa.** `CLIHandler.MODIFIER_ACTIONS`, añadido en R-4d8f1a63 para que un
modificador sin su acción diera `usage_error`, no incluía `--ide-scan-json` ni
los flags del build compartidos por `compile`, `--buildthis` y
`--compile-project`.

**Cambio.** Se añaden esos nueve modificadores a la guarda con la acción que los
lee. La comprobación sólo se evalúa cuando ninguna acción coincidió, así que
`compile … --compiler zipapp`, `--buildthis … --output …` y
`--platform Linux create …` siguen resolviendo su acción.

**Pruebas.** `tests/test_cli_orphan_modifiers.py`: dos casos nuevos con subtests
para `--ide-scan-json` y los ocho flags del build sueltos, y una combinación
completa de `--buildthis` con todos ellos. Los casos sueltos devolvían `None`
con el código anterior. Verificado también con el CLI real: los flags sueltos
salen con `[ERROR] … requiere …` y código 1.

**Cierre.** Suite completa: 2524 pasan, 1 omitida, 89 subtests; `pyflakes` y
`py_compile` limpios. No se prepara release: Q-046/Q-047 siguen pendientes y los
issues abiertos no han cerrado.


## Ciclo 258 — La entrada manual de la TUI ya no compila el undécimo proyecto (R-3f7b2c84)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados #86,
#87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan el perfilado en
el equipo del reporte; #136 y #133 esperan Q-046/Q-047. La suite de partida
estaba en verde (2524 pasan, 1 omitida, 89 subtests).

**Reproducción.** Con doce proyectos en la carpeta configurada, el menú de
Construir paquete muestra diez nombres y la entrada «Introducir ruta manual». Al
elegir esa entrada (índice 10), la TUI compilaba `projects[10]` en lugar de pedir
la ruta: no había forma de compilar una carpeta fuera de la lista. La pantalla
MoonFix repetía el mismo error.

**Causa.** La comprobación era `if idx < len(projects)`, pero la lista mostrada
sólo contiene `projects[:10]` más la entrada manual. Con once o más proyectos,
el índice de la entrada manual seguía siendo menor que `len(projects)`.

**Cambio.** Las dos pantallas comparan el índice con `len(display) - 1` y exigen
un índice no negativo. La entrada manual vuelve a pedir la ruta.

**Pruebas.** `tests/test_tui_build_command.py`: dos casos nuevos con doce
proyectos que eligen la entrada manual y comprueban que se pide la ruta y que el
comando apunta a ella. Ambos fallan con el código anterior.

**Cierre.** Suite completa: 2526 pasan, 1 omitida, 89 subtests; `pyflakes` y
`py_compile` limpios. No se prepara release: Q-046/Q-047 siguen pendientes y los
issues abiertos no han cerrado.


## Ciclo 259 — MoonFix repara la ruta manual fuera de la carpeta base (R-9a4f2c71)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados #86,
#87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan el perfilado en
el equipo del reporte; #136 y #133 esperan Q-046/Q-047. La suite de partida
estaba en verde (2526 pasan, 1 omitida, 89 subtests).

**Reproducción.** Proyecto creado en `/tmp` fuera de `BASE_DIR`; al ejecutar
`python packagemaker.py --headless moonfix --name Demo --shortname demo
--publisher Acme --version 1.0` el CLI respondió
`[ERROR] No se encontró proyecto que coincida con Acme.demo en …`. La TUI
«MoonFix → Introducir ruta manual» construye exactamente esa orden: lee
`details.xml` del proyecto elegido, pero no le pasa la ruta al CLI, así que la
búsqueda por metadatos ocurre en la carpeta base y una carpeta externa nunca se
repara.

**Causa.** El subcomando `moonfix`/`repair` sólo aceptaba metadatos y la acción
`repair_project` resolvía siempre con `locate_project(base_dir, …)`; no había
forma de indicar la carpeta exacta.

**Cambio.** Se añade `--project DIR` al subcomando y se propaga en `data`. En la
acción headless, una ruta explícita se valida (`cli.err_path_missing`,
`cli.err_not_a_project`) y se repara directamente; sin ella se conserva la
búsqueda por metadatos. `_moonfix_project_direct()` pasa `--project` con la ruta
elegida. La ayuda nueva vive en `tools/translations_cli_help.py` y se regeneró
en los 14 catálogos.

**Pruebas.** Un caso de comando en `tests/test_tui_build_command.py`, dos casos
de CLI en `tests/test_maintenance_cli_regressions.py` (ruta externa reparada y
carpeta sin `details.xml` con código 1) y uno de colocación de flags en
`tests/test_cli_subcommand_flag_placement.py`. Verificación manual con el CLI
real: reparó el proyecto externo y avisó de los dos errores de ruta.

**Cierre.** Suite completa: 2530 pasan, 1 omitida, 89 subtests; `pyflakes` y
`py_compile` limpios. No se prepara release: Q-046/Q-047 siguen pendientes y los
issues abiertos no han cerrado.

## Ciclo 260 — Las clases POSIX del `.gitignore` excluyen archivos del paquete (R-7f3a9c25)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados
#86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan el
perfilado en el equipo del reporte; #136 y #133 esperan Q-046/Q-047. La suite
de partida estaba en verde (2530 pasan, 1 omitida, 89 subtests).

**Reproducción.** Un fuzz diferencial de `_should_exclude()` contra
`git check-ignore --no-index` con 64 patrones marcó 86 discrepancias; tras
descartar las entradas de `.git` (que el empaquetador excluye por defecto y
git no reporta) quedaron 26, todas de clases POSIX: `[[:alpha:]]*.txt`,
`*[[:digit:]].txt` y `x[[:digit:]]y` excluían archivos en git pero no en el empaquetador, así que el paquete se
llevaba basura que el usuario había ignorado.

**Causa.** `BuildThread._matches_gitignore()` delega en `fnmatch`, que no
implementa las clases POSIX de `gitignore(5)`; el patrón se interpretaba como
una clase literal y no casaba con los nombres reales.

**Cambio.** `_expand_posix_classes()` traduce las doce clases de git a rangos
equivalentes antes de `fnmatch`, sólo dentro de corchetes, conservando la
negación y las clases combinadas. `punct` y `graph` se escriben como rangos que
no necesitan `]` literal ni empiezan por `!`, porque `fnmatch` no acepta
escapes dentro de la clase. Una clase desconocida queda intacta, como en git.

**Pruebas.** `tests/test_package_gitignore_paths.py`: traducción de cada clase,
matriz diferencial con patrones POSIX sueltos, negados y anidados, y copia real
del paquete. Los dos casos de integración fallan con el código anterior. El
fuzz de raíz y el de `.gitignore` anidados quedaron en cero discrepancias.

**Cierre.** Suite completa: 2533 pasan, 1 omitida, 89 subtests; `pyflakes` y
`py_compile` limpios. No se prepara release: Q-046/Q-047 siguen pendientes y los
issues abiertos no han cerrado.

## Ciclo 261 — La TUI y el asistente de proyecto resuelven `~` en la carpeta elegida (R-6b1f8d24, R-9c3a7e15)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados
#86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan el
perfilado en el equipo del reporte; #136 y #133 esperan Q-046/Q-047. La suite
de partida estaba en verde (2533 pasan, 1 omitida, 89 subtests).

**Reproducción.** Dos pantallas pedían una carpeta escribible a mano y no
resolvían `~`:

- `tui._screen_moonfix()` con `~/demo` respondía «Ruta inválida» aunque la
  carpeta existiera, mientras `_screen_build()` sí la aceptaba.
- `pm_dashboard.NewProjectWizard.create_project()` con `~/Proyectos` creaba el
  proyecto en `~/Proyectos/...` relativo al directorio de trabajo, dejando un
  directorio llamado `~`.

**Causa.** MoonFix comparaba la ruta literal contra el disco y el asistente
usaba `input_location.text()` sin `expand_user_path()`, el envoltorio que ya
aplica el resto de la aplicación.

**Cambio.** MoonFix expande la ruta antes de validarla, igual que Construir
paquete; el asistente del dashboard pasa la carpeta por `expand_user_path()` y
mantiene la carpeta predeterminada cuando el campo está vacío. Sin `~` el
comportamiento es idéntico.

**Pruebas.** `tests/test_tui_build_command.py` y
`tests/test_dashboard_new_project.py`: una prueba nueva en cada archivo, ambas
fallan con el código anterior.

**Cierre.** Suite completa: 2535 pasan, 1 omitida, 89 subtests; `pyflakes` y
`py_compile` limpios. No se prepara release: Q-046/Q-047 siguen pendientes y los
issues abiertos no han cerrado.

## Ciclo 262 — La página Crear y MoonFix de la GUI también resuelven `~` (R-f0acd1d8, R-ab3659a6)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados
#86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan el
perfilado en el equipo del reporte; #136 y #133 esperan Q-046/Q-047. La suite
de partida estaba en verde (2535 pasan, 1 omitida, 89 subtests).

**Reproducción.** Dos campos de la GUI seguían sin resolver `~`, aunque el
resto de la aplicación ya lo hacía:

- La página Crear con `~/elegido.png` aplicaba el icono por defecto en vez del
  elegido.
- MoonFix con `~/moonfix-project` mostraba «ruta no encontrada» aunque la
  carpeta existiera.

**Causa.** Ambas pantallas comprobaban `os.path.exists()` sobre el texto
literal. `apply_project_icon()` y `expand_user_path()` ya aceptaban `~`, pero
la comprobación previa descartaba la ruta.

**Cambio.** `create_package_action()` expande el campo del icono antes de
comprobarlo y descargarlo; `mf_start_scan()` expande la carpeta antes de
validarla. Sin `~` el comportamiento es idéntico.

**Pruebas.** `tests/test_create_page_icon_path.py` y
`tests/test_gui_moonfix_home_path.py`; ambas fallan con el código anterior.

**Cierre.** Suite completa: 2537 pasan, 1 omitida, 89 subtests; `pyflakes` y
`py_compile` limpios. No se prepara release: Q-046/Q-047 siguen pendientes y los
issues abiertos no han cerrado.

## Ciclo 263 — MoonFix restaura los recursos elegidos y reparte bien los packs de iconos (R-c4a7e2b9, R-d1b8f3a6)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados
#86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan el
perfilado en el equipo del reporte; #136 y #133 esperan Q-046/Q-047. La suite
de partida estaba en verde (2537 pasan, 1 omitida, 89 subtests).

**Reproducción.** El asistente de MoonFix perdía recursos elegidos sin avisar:

- Con `~/elegido.ico` en el campo del icono, `apply_project_fixes()` devolvía
  éxito y el proyecto quedaba sin `app/app-icon.ico`.
- Un `*.ipm-iconpck` con `app-icon.ico` y `product_logo.png` dejaba
  `app/app-icon.ico` con el contenido del PNG y `app/product_logo.png` sin
  crear.

**Causa.** Los campos se comprobaban con `os.path.exists()` sobre el texto
literal, sin `expand_user_path()`, y el mapa del pack escribía el logo en el
campo del icono como respaldo, sobrescribiéndolo al iterar el diccionario.

**Cambio.** `asset_path()` expande `~` para los cinco campos de recurso. El pack
de iconos usa un mapa ordenado que separa icono, icono del updater y logo, y
sólo recurre al logo como icono cuando el pack no trae `app-icon.ico`.

**Pruebas.** `tests/test_moonfix_assets.py` (3 casos); los dos primeros fallan
con el código anterior.

**Cierre.** Suite completa: 2540 pasan, 1 omitida, 89 subtests; `pyflakes` y
`py_compile` limpios. No se prepara release: Q-046/Q-047 siguen pendientes y los
issues abiertos no han cerrado.

## Ciclo 264 — MoonFix reparte el logo del asset pack y guarda un ICO real (R-a7e4c2f9, R-b3d9e1c5)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados
#86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan el
perfilado en el equipo del reporte; #136 y #133 esperan Q-046/Q-047. La suite
de partida estaba en verde (2540 pasan, 1 omitida, 89 subtests).

**Reproducción.** El asistente de MoonFix rompía los iconos de dos maneras:

- Un `*.ipm-assetpck` con `metadata.json` `{"splash", "storelogo", "setuplabel"}`
  dejaba el PNG del logo en el campo del icono y el campo del logo vacío.
- Al reparar con un PNG como icono, `app/app-icon.ico` contenía bytes PNG
  (`\x89PNG`), así que el icono del proyecto era ilegible.

**Causa.** El mapa del asset pack apuntaba `storelogo` a `extra_icon` y
`_apply_project_fixes()` copiaba los recursos con `shutil.copy()` sin la
normalización de `lib/project_icon.py` que ya aplicaba la página Crear
(R-5c1a9e42).

**Cambio.** `storelogo` llena `extra_logo`, con el icono como respaldo cuando el
proyecto no declara logo. La reparación usa `apply_project_icon()` y el nuevo
`apply_project_logo()`, que convierte a PNG real un logo ICO.

**Pruebas.** `tests/test_moonfix_assets.py` suma tres casos; los tres fallan con
el código anterior.

**Cierre.** Suite completa: 2543 pasan, 1 omitida, 89 subtests; `pyflakes` y
`py_compile` limpios. No se prepara release: Q-046/Q-047 siguen pendientes y los
issues abiertos no han cerrado.

## Ciclo 265 — El CLI acepta los nombres canónicos de plataforma (R-2b7e5c93)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados
#86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan el
perfilado en el equipo del reporte; #136 y #133 esperan Q-046/Q-047. La suite
de partida estaba en verde (2543 pasan, 1 omitida, 89 subtests).

**Reproducción.** El CLI rechazaba las etiquetas que el resto de la aplicación
usa para la plataforma:

- `create --platform Danenone` (y `Linux`, `Knosthalij`, `AlphaCube`, `multi`)
  abortaba con `invalid choice: ... (choose from 'win', 'linux', 'all')`.
- `compile --platform linux` fallaba por el motivo contrario: sólo aceptaba
  `Linux`/`Windows`.

**Causa.** Cada `add_argument('--platform')` fijaba su propia lista `choices`
con una grafía distinta y `lib.platform_detect.normalize_platform()`, que
conoce todos los alias, nunca se aplicaba al parsear.

**Cambio.** `_platform_label()` normaliza la etiqueta al nombre canónico antes
de validarla, así que todas las grafías valen en `create` y en `compile`, y un
valor desconocido sigue rechazándose con la lista de nombres válidos.
`_build_target_platform()` traduce el nombre canónico a `Windows`/`Linux`/
`None` para el build. La ayuda de `--help` documenta los tres nombres y `auto`
en los catorce catálogos.

**Pruebas.** `tests/test_cli_platform_aliases.py` (24 casos); los dieciséis
casos de grafía fallan con el código anterior. Verificado además con el CLI
real: `create --platform Danenone` produce la carpeta canónica `...-Danenone` y
`compile --platform Danenone` compila y empaqueta el `.iflapp`.

**Cierre.** Suite completa: 2567 pasan, 1 omitida, 89 subtests; `pyflakes` y `py_compile` limpios. No
se prepara release: Q-046/Q-047 siguen pendientes y los issues abiertos no han
cerrado.

## Ciclo 266 — Instalar un paquete o una carpeta en Fluthin Apps ya copia de verdad (R-4f8b2d71)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados
#86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan el
perfilado en el equipo del reporte; #136 y #133 esperan Q-046/Q-047. La suite
de partida estaba en verde.

**Reproducción.** Con un `.iflapp` real creado por el CLI (`create` +
`compile --compiler zipapp`), la pantalla «Instalar paquete .iflapp» recorría
sus cinco pasos y anunciaba «Paquete instalado correctamente», pero Fluthin
Apps seguía sin el paquete: el método sólo añadía líneas al log. La instalación
de una carpeta escribía un `details.xml` con raíz `<package>` y
`<platform>Windows</platform>` fijo dentro del proyecto de origen, y borraba la
instalación anterior antes de copiar, así que un fallo de copia la perdía.
Desinstalar y eliminar usaban `shutil.rmtree` sin reintento: un binario de sólo
lectura o bloqueado abortaba con acceso denegado.

**Causa.** `_ejecutarInstalacionPaquete()` era un esqueleto de interfaz y la
ruta de carpetas no reutilizaba `install_iflapp()`, que ya extrae el contenedor
y aplica las diferencias conservando `data/`.

**Cambio.** `lib/coreUpdater/installer.py` gana `install_iflapp_to_apps()` y
`install_folder_to_apps()` (devuelven `(ok, detalle, destino)`) y
`write_missing_details_xml()`, que completa los metadatos en la copia a partir
del nombre canónico. `lib/file_ops.py` gana `replace_tree()`, que copia a un
directorio hermano e intercambia el destino sólo cuando la copia terminó.
`lib/projectDetailsDialog.py` usa `remove_tree()` para desinstalar y eliminar.
Las dos pantallas de instalación llaman a los helpers reales y muestran el
destino verdadero.

**Pruebas.** `tests/test_install_package_flow.py` (11 casos): extracción real de
un `.iflapp`, rechazo de un paquete corrupto sin dejar carpeta vacía, rechazo de
archivo y carpeta inexistentes, `details.xml` completado sólo en la copia,
respeto del `details.xml` existente, conservación de la instalación previa si
la copia falla y dos guardias estáticas de que las pantallas usan los helpers.
Los casos de instalación real fallan con el código anterior.

**Cierre.** Suite completa: 2578 pasan, 1 omitida, 89 subtests; `pyflakes` y `py_compile` limpios. No se
prepara release: Q-046/Q-047 siguen pendientes y los issues abiertos no han
cerrado.

## Ciclo 269 — La instalación gráfica de `.iflapp` ya ejecuta su bucle de eventos (R-8d2f6c41)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados
#86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan perfilado
en el equipo del reporte. Q-046 y Q-047 siguen pendientes porque no cumplen las
restricciones duras de la sección 21. La suite de partida estaba en verde
(2588 pasan, 1 omitida, 89 subtests).

**Reproducción.** `QT_QPA_PLATFORM=offscreen python updater.py --install
demo.iflapp --target out` terminaba con código 0 y sin crear `out/`. En el log
aparecía `[Splash Error] InmersiveSplash.__init__() got an unexpected keyword
argument 'brand'`.

**Causa.** `install_iflapp()` creaba la `QApplication` y la ventana, pero dejaba
el `app.exec()` detrás de `if not QApplication.instance():`, que siempre era
falso porque la instancia se acababa de crear. Devolvía `(True, "Ventana
mostrada")` sin esperar al hilo que instala. Los tres caminos gráficos
construían el splash con `brand`/`tagline`/`accent`/`icon_path`/`duration`, que
`InmersiveSplash` no acepta, lo mostraban con `show()` en vez de `launch()` y lo
cerraban con `finish()`, que no existe.

**Cambio.** `lib/coreUpdater/installer.py` gana `_start_splash()` (firma real +
`launch()`); `install_iflapp()` corre el bucle sólo si creó la aplicación, espera
el resultado de la ventana y devuelve `updater.install_cancelled` si se cierra
antes; `_update_from_exe` y `_update_from_iflapp` usan el mismo helper. La clave
`updater.install_cancelled` entra en los 14 catálogos.

**Pruebas.** `tests/test_updater_gui_install.py` (5 casos) y
`tests/test_updater_windows_i18n.py` actualizado a `subtitle`. Verificación
manual del flujo gráfico completo con un `.iflapp` real.

**Cierre.** Suite completa: 2593 pasan, 1 omitida, 89 subtests; `pyflakes` y
`py_compile` limpios. No se prepara release: Q-046/Q-047 siguen pendientes y los
issues abiertos no han cerrado.

## Ciclo 270 — El actualizador sincroniza las plantillas en la carpeta real (R-5c3e9a17)

**Triaje.** Sin reportes nuevos: #136 y #133 sólo tienen comentarios del bot,
#86/#87/#88 están bloqueados por falta de evidencia del equipo del reporte,
P-0131/P-0134 esperan el perfilado del reportero y Q-046/Q-047 siguen sin
respuesta en `CONFIRM.MD`. El arranque medido en offscreen no muestra punto
caliente (`PackageTodoGUI` ≈ 45 ms en 11 subtramos), así que el tirón de
#131/#134 es de la máquina del reporte.

**Reproducción.** `get_templates_target_dir()` devolvía
`<repo>/lib/src/templates` mientras `get_templates_root()` lee
`<repo>/src/templates`. Con un árbol temporal de actualización, una plantilla
cambiada con `st_mtime` anterior a la instalada se descartaba y el sincronizador
informaba «Plantillas ya actualizadas».

**Causa.** El destino subía dos niveles desde `lib/coreUpdater/installer.py`
(deja en `lib/`) y la copia se decidía comparando fechas, que en un ZIP de
parche son las del equipo que lo generó.

**Cambio.** El modo código fuente delega en `get_templates_root()` (misma
autoridad que la creación de proyectos); el modo congelado conserva `_MEIPASS` o
la carpeta del ejecutable. La copia compara contenido con `_same_content()`
(tamaño + bytes) y no reescribe la fecha si ya coincide.

**Pruebas.** `tests/test_updater_template_sync.py` (7 casos); los dos de
regresión fallan con el código anterior.

**Cierre.** Suite completa: 2600 pasan, 1 omitida, 89 subtests; `pyflakes` y
`py_compile` limpios. Push `4dc532d`. No se prepara release: Q-046/Q-047 siguen
pendientes y los issues abiertos no han cerrado.

## Ciclo 271 — MoonFix repara proyectos dañados y el arranque se puede perfilar

**Triaje.** Sin reportes nuevos: #136 y #133 sólo tienen comentarios del bot,
#86/#87/#88 siguen bloqueados por falta de evidencia del equipo del reporte,
P-0131/P-0134 esperan el perfilado del reportero y Q-046/Q-047 siguen sin
respuesta en `CONFIRM.MD`. Al probar el CLI de extremo a extremo aparecieron dos
defectos reproducibles en la ruta de reparación, así que se atendieron antes que
las mejoras.

**R-6e2f1a83 — MoonFix no reparaba un proyecto sin `details.xml`.**
`repair --project <carpeta>` (y el comando que lanza la TUI) abortaba con «no es
un proyecto válido (falta details.xml o no se puede leer)», justo el archivo que
la reparación reconstruye; la interfaz gráfica sí lo regeneraba. Ahora basta el
nombre canónico de la carpeta o cualquiera de los archivos obligatorios, y sin
`details.xml` la identidad y la marca temporal salen de
`parse_project_folder()`, con los argumentos del CLI como respaldo. Una carpeta
vacía se sigue rechazando. Pruebas: `MoonFixMissingDetailsTests` (2 casos).

**R-4a8c1e07 — la reparación dejaba intacto un `config/settings.json`
corrupto.** Sólo escribía archivos ausentes, así que el build seguía abortando
con «No se pudo leer config/settings.json». Ahora se reconstruye si no es un
objeto JSON legible (`_json_object_readable()`); uno válido con claves propias se
respeta. Pruebas: `tests/test_moonfix_damaged_metadata.py` (3 casos).

**Verificación de extremo a extremo.** Proyecto dañado a propósito (sin
`details.xml` y con `settings.json` truncado): `repair` restaura los dos
archivos conservando la marca temporal del nombre y el `compile` posterior
genera el `.iflapp` con `zipapp` y lo verifica en sandbox.

**Mejora — `PM_STARTUP_PROFILE=1`.** El acuse de #131/#134 pedía esa variable
para perfilar el arranque en la máquina del reporte, pero no existía: la
aplicación sólo hablaba del arranque cuando ya había decidido que había tirones.
`lib/startup_timing` expone `profile_requested()`/`format_startup_profile()` y
`main()` vuelca a stderr la espera mínima, el tiempo hasta la interfaz lista,
todas las fases y el total. Verificado arrancando la GUI en offscreen; se
comentó la vía en ambos issues.

**Cierre.** Suite completa: 2605 pasan, 1 omitida, 89 subtests; `pyflakes` y
`py_compile` limpios. Push `33a1a06`, `5d6bccc` y `1942254`. No se prepara
release: Q-046/Q-047 siguen pendientes, #131/#134 esperan el perfil del
reportero y los issues abiertos no han cerrado.

## Ciclo 272 — El rechazo de un `.mexf` dice qué falta

**Triaje.** Sin reportes nuevos: #136 y #133 sólo tienen comentarios del bot,
#86/#87/#88 siguen bloqueados por falta de evidencia del equipo del reporte,
P-0131/P-0134 esperan el perfilado del reportero y Q-046/Q-047 siguen sin
respuesta en `CONFIRM.MD`. Al probar de extremo a extremo el CLI (crear →
compilar con PyInstaller → `.iflapp` → inspeccionar → plan de shell → compilar
`.mexf` → instalar `.asksome` → removedor → desinstalar) todo funcionó; el único
defecto reproducible estaba en el mensaje de error del `.mexf`.

**R-5f8c2a71 — «Formato .mexf desconocido» para cualquier documento.**
`parse_mexf()` lanzaba un texto fijo cuando el documento no era YAML v1, así que
un YAML con una lista sin cerrar, uno sin `version: 1`, otro con `version: '1'`
y un archivo vacío daban el mismo mensaje: no había forma de saber qué
corregir. Ahora `_describe_unknown_format()` nombra el problema (línea y columna
del YAML no válido, documento vacío, raíz que no es objeto, `format` ausente o
distinto, `version` ausente, entre comillas o con otro valor) y el prefijo se
conserva para no romper los mensajes ya conocidos. El rechazo no cambia: sólo el
texto. Pruebas: `tests/test_mexf_parser_diagnostics.py` (9 casos), incluida la
propagación como `MexfCompileError` sin traceback.

**Documentación.** `docs/plan_mexf_asksome.md` (Fase 1) recuerda la cabecera
obligatoria `format: mexf` + `version: 1` sin comillas.

**Cierre.** Suite completa: 2618 pasan, 1 omitida, 89 subtests; `pyflakes` y
`py_compile` limpios. No se prepara release: Q-046/Q-047 siguen pendientes,
#131/#134 esperan el perfil del reportero y los issues abiertos no han cerrado.

## Ciclo 273 — El CLI puede verificar un `.iflapp` sin instalarlo

**Triaje.** Sin reportes nuevos ni pull requests. Siguen bloqueados #86, #87 y
#88 (falta evidencia del equipo del reporte) y el `WIN32: ACCESO DENEGADO` de
#133; #131/#134 esperan el perfil del arranque de esa máquina, que ya se obtiene
con `PM_STARTUP_PROFILE=1`. Q-046 (actualización automática con reinicio) y
Q-047 siguen pendientes porque tocan ejecución de código remoto y reinicio del
proceso. La suite de partida estaba en verde (2618 pasan, 1 omitida, 89
subtests).

**Hallazgo.** `iflapp_format.verify_iflapp()` comprobaba digest del payload,
digest de las secciones en claro (icono y `details.xml`) y firma HMAC-SHA256,
pero el CLI no lo exponía: para saber si un paquete recibido estaba manipulado
había que instalarlo o escribir código. `--inspect` lee la cabecera y la muestra
aunque el archivo no cuadre, y el README afirmaba que además comprobaba la
firma.

**Solución.** `--verify <archivo>` y `--verify-json` como acciones headless
(`PackageInspectHelper.verify()`), con el mismo reparto que `--inspect-json`:
documento en stdout, errores en stderr, y código de salida 1 con el motivo real
(«El digest del payload no coincide.», «La sección 'icon' no coincide con su
digest.», «La firma del paquete no es válida.»). `--verify-json` sin `--verify`
es error de uso en vez de abrir la GUI.

**Verificación manual.** Con un paquete real (`zipapp`, 22 archivos) la salida
humana y JSON coinciden; manipular un byte del payload, del icono o de
`details.xml` se rechaza con el motivo correcto; alterar sólo la cola redundante
del contenedor no invalida el paquete, que es lo esperado porque esa copia es de
recuperación.

**Pruebas.** `tests/test_cli_verify.py` (16 casos) y las guardas de acciones
headless y modificadores huérfanos, que ahora incluyen la acción nueva.

**Cierre.** Suite completa: 2634 pasan, 1 omitida, 90 subtests; `pyflakes` y
`py_compile` limpios. No se prepara release: hay reportes del mismo día, Q-046 y
Q-047 sin responder y varios issues abiertos.

## Ciclo 274 — La descripción del aviso empieza en el borde inferior del icono

**Triaje.** Sin reportes nuevos ni pull requests. #86, #87 y #88 siguen
bloqueados por falta de evidencia del equipo del reporte; #133 espera el
`WIN32: ACCESO DENEGADO` de Windows; #131/#134 esperan el perfil del arranque
(`PM_STARTUP_PROFILE=1`); Q-046 y Q-047 siguen sin respuesta en `CONFIRM.MD`.
La suite de partida estaba en verde (2634 pasan, 1 omitida, 90 subtests).

**R-8e3c1f52 — el icono y el título comparten la línea, y la descripción
empieza en el borde del icono (issue #136).** R-3d8a1f62 hizo que la línea de
cabecera creciera con la métrica real de la fuente, pero el icono seguía
centrado en esa caja mientras la descripción empezaba en su borde inferior. Con
una fuente de interfaz más alta que el icono de 32 px, el hueco entre el icono
dibujado y la descripción crecía con la tipografía: medido en offscreen, 4 px
con una métrica de 30 px, 9 px con 35, 14 px con 40 y 20 px con 46. Es el
«icono arriba y texto más abajo» del reporte. Ahora el icono y el título se
apoyan en el borde inferior de la línea (`AlignBottom`), así que la descripción
empieza exactamente donde termina el icono; el distintivo del tipo lo sigue
hasta su esquina inferior derecha. Con la fuente por defecto la geometría no
cambia. Se añaden tres casos de regresión (26, 34 y 40 px) y se parametriza el
del distintivo a 40 px; los tres nuevos fallan con la alineación anterior.
También se completan las constantes de alineación del respaldo sin Qt.

**Cierre.** Suite completa: 2638 pasan, 1 omitida, 90 subtests; `pyflakes` y
`py_compile` limpios. No se prepara release: hay reportes del mismo día, Q-046 y
Q-047 sin responder y varios issues abiertos. R-8e3c1f52 queda en observación
hasta el 2026-12-18 en el equipo del reporte.

## Ciclo 275 — El removedor `.asksome` y la reinstalación reintentan bloqueos

**Triaje.** Sin reportes nuevos ni pull requests. #86, #87 y #88 siguen
bloqueados por falta de evidencia del equipo del reporte; #133 espera el
`WIN32: ACCESO DENEGADO` de Windows; #131/#134 esperan el perfil del arranque
(`PM_STARTUP_PROFILE=1`); #136 sigue en observación hasta el 2026-12-18; Q-046 y
Q-047 siguen sin respuesta en `CONFIRM.MD`. La suite de partida estaba en verde
(2638 pasan, 1 omitida, 90 subtests).

**R-8f2c4d61 — desinstalar y reinstalar un `.asksome` sobrevive a un bloqueo
pasajero.** El removedor autónomo generado (`removeme.py`/`removeme.exe`) llamaba
`shutil.rmtree()` una sola vez: ante un `WinError 32/5` —la aplicación recién
cerrada, el antivirus o el explorador con un fichero abierto— salía con código 1
y dejaba la instalación a medias, con los accesos directos ya borrados.
`install_asksome()` también borraba el destino con `shutil.rmtree()` directo en
vez de `lib.file_ops.remove_tree()`, así que reinstalar sobre esa carpeta fallaba
con «No se pudo preparar el destino de instalación … [Errno 13]». La
desinstalación del CLI ya reintentaba; estas dos rutas no. Ahora la plantilla
incorpora un `_remove_tree()` autocontenido (sólo stdlib) con ocho intentos de
espera creciente ante `WinError 5/32/33` y `EBUSY`/`ETXTBSY`/`EACCES`/`EPERM`, y
retira el bit de sólo lectura antes de reintentar cada entrada; la reinstalación
usa `remove_tree()` y, si no puede liberar el destino, informa con
`AsksomeInstallError`. Se añaden dos pruebas con inyección de un
`PermissionError` transitorio (removedor generado y reinstalación); ambas fallan
con el código anterior.

**Cierre.** Suite completa: 2640 pasan, 1 omitida, 90 subtests; `pyflakes` y
`py_compile` limpios. No se prepara release: #136 en observación, #131/#134 y
#133 sin evidencia del equipo del reporte, Q-046/Q-047 sin responder y varios
issues abiertos. R-8f2c4d61 queda pendiente de confirmar en Windows con la
aplicación abierta durante la desinstalación; no bloquea el release.

## Ciclo 276 — El proyecto creado desde el CLI ya trae el icono del updater (R-4a7d2c19)

**Triaje.** Sin reportes nuevos ni pull requests. #86, #87 y #88 siguen
bloqueados por falta de evidencia del equipo del reporte; #133 espera el
`WIN32: ACCESO DENEGADO` de Windows; #131/#134 esperan el perfil del arranque
(`PM_STARTUP_PROFILE=1`); #136 sigue en observación hasta el 2026-12-18; Q-046 y
Q-047 siguen sin respuesta en `CONFIRM.MD`. La suite de partida estaba en verde
(2640 pasan, 1 omitida, 90 subtests).

**R-4a7d2c19 — un proyecto recién creado desde el CLI ya no aparece dañado.**
`packagemaker.py create` copiaba `app/app-icon.ico` pero no
`app/updater-icon.ico`, que sí copia la página Crear. `check_project_issues()`
trata la falta del icono del updater como incidencia crítica y abre el asistente
de MoonFix, así que todo proyecto creado desde consola —y desde el asistente de
la TUI, que delega en el CLI— pedía subir un pack de iconos nada más nacer.
`_bundled_app_asset(name)` generaliza la búsqueda del recurso en las raíces de
la instalación y el CLI copia también el icono del updater. Dos pruebas nuevas
crean un proyecto real con `handle_cli_action("create_project", headless=True)`
y comprueban el archivo y que el diagnóstico devuelve `[]`; ambas fallan con el
código anterior.

**Cierre.** Suite completa: 2642 pasan, 1 omitida, 90 subtests; `pyflakes` y
`py_compile` limpios. No se prepara release: #136 en observación, #131/#134 y
#133 sin evidencia del equipo del reporte, Q-046/Q-047 sin responder y varios
issues abiertos. La corrección no requiere observación en el equipo de
desarrollo.

## Ciclo 280 — El sidebar de `--shell-mode` se vuelve a desplegar (R-2c6f8d31)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados
#86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan el
perfilado en el equipo del reporte (`PM_STARTUP_PROFILE=1`). Q-046 y Q-047
siguen sin respuesta en `CONFIRM.MD`. La suite de partida estaba en verde
(2663 pasan, 1 omitida, 90 subtests).

**Reproducción.** `python packagemaker.py --shell-mode` arranca con el sidebar
plegado (60 px). Al pulsar el botón de plegar, `sidebar_collapsed` pasaba a
`False` y el icono cambiaba a «plegar», pero `sidebar.maximumWidth()` seguía en
60: los rótulos se pintaban recortados dentro de la franja de iconos. Medido en
offscreen con `PackageTodoGUI(compact_mode=True, shell_mode=True)`:
`target=60`, `max=60` antes y después del clic. Con `--compact` el mismo gesto
devolvía 270.

**Causa.** `enterCompactShellMode()` plegaba la barra y después fijaba
`self.sidebar_target_width = 60`. Ese atributo es el ancho al que
`_apply_sidebar_state(False)` despliega el sidebar, así que el destino de la
expansión era el mismo que el del plegado: `start_width == target_width` y el
método se limitaba a fijar min/max en 60. El modo `--compact` no tocaba el
atributo y desplegaba al ancho guardado.

**Cambio.** El método sólo pliega. El ancho de expansión sigue siendo el
guardado en `data/pm.data` (270 por defecto, 180–480 al arrastrar el tirador),
igual que en `--compact`.

**Pruebas.** `tests/test_sidebar_shell_mode_expand.py` (3 casos): el modo shell
conserva un ancho de expansión de usuario, el botón despliega hasta ese ancho y
`--compact` sigue desplegando. Los dos primeros fallan con el código anterior
(`assert 60 > 60`). Verificado además con la ventana visible y la animación real
(60 → 270 → 60).

**Cierre.** Suite completa: 2666 pasan, 1 omitida, 90 subtests; `pyflakes` y
`py_compile` limpios. No se prepara release: #136 en observación, #131/#134 y
#133 sin evidencia del equipo del reporte, Q-046/Q-047 sin responder y varios
issues abiertos. La corrección no requiere observación.

## Ciclo 281 — La bandeja reutiliza una animación por aviso al reacomodar (R-5d7a1c94)

**Síntoma.** Con dos avisos persistentes, cada llamada a
`NotificationManager._reposition_notifications()` dejaba un `QPropertyAnimation`
más por tarjeta. El reacomodo ocurre al cerrar un aviso, al expandir o contraer
el mensaje y al aparecer o desaparecer el contador, así que una sesión normal
acumulaba objetos.

**Reproducción.** En offscreen, dos avisos y diez reacomodos: los
`findChildren(QPropertyAnimation)` de la primera tarjeta pasaban de 3 a 13 y los
de la segunda de 2 a 12.

**Causa.** `_reposition_notifications()` creaba
`QPropertyAnimation(notification, b"pos", notification)` en cada pasada y
sobrescribía `notification._reposition_anim`. La tarjeta es el padre, así que Qt
mantiene el objeto C++ aunque la referencia de Python se sustituya.

**Cambio.** La animación se crea una sola vez por tarjeta y se reutiliza
(`stop()`, nuevos valores, `start()`), como ya hacen `hover_animation`,
`SidebarItem` y el distintivo del aviso.

**Pruebas.** `tests/test_notification_reposition_animation.py` (3 casos): doce
reacomodos no aumentan el número de animaciones, la instancia se reutiliza y el
destino final es la posición apilada. Los tres fallan con el código anterior.

**Cierre.** Suite completa: 2669 pasan, 1 omitida, 90 subtests; `pyflakes` y
`py_compile` limpios. No se prepara release: #136 en observación, #131/#134 y
#133 sin evidencia del equipo del reporte, Q-046/Q-047 sin responder y varios
issues abiertos. La corrección no requiere observación.

## Ciclo 288 — El recorte del hover sobrevive a los cambios de contenido (R-4f9a2d63)

**Síntoma.** Con el puntero encima de un aviso, ampliar su mensaje o recibir una
actualización de texto en un aviso de progreso devolvía la tarjeta a su tamaño
completo. Medido con la tarjeta real en offscreen: hover `336x96`, tras ampliar
`340x254`; el recorte no volvía hasta salir y entrar de nuevo.

**Reproducción.** `NotificationWidget` con un mensaje largo, `enterEvent()`,
espera de 200 ms y `_toggle_expanded()`: el contenedor pasaba a la geometría
completa. Lo mismo con `set_message()` durante el hover.

**Causa.** `_resize_to_content()` terminaba con
`self.container.setGeometry(self._card_geometry())`, sin considerar
`is_hovered`. Además `enterEvent()` y `leaveEvent()` creaban una
`QPropertyAnimation` nueva cada uno (sin padre) por cada paso del ratón.

**Cambio.** El contenedor se coloca en `_hovered_geometry()` cuando
`is_hovered` y en la completa en caso contrario, deteniendo antes la animación
de hover para que su valor final no lo deje descolocado. Ida y vuelta comparten
una sola animación por tarjeta (`_animate_container_to()`), porque Qt admite una
sola animación por objeto y propiedad.

**Pruebas.** `tests/test_notification_hover_state.py` (5 casos): recorte
conservado al ampliar y al actualizar el mensaje, restauración completa al
salir, animación única hija de la tarjeta y ciclos de hover sin objetos nuevos.
Tres fallan con el código anterior (`340x254` en lugar de `336x250` y ausencia
de `_hover_animation`).

**Cierre.** Suite completa: 2712 pasan, 1 omitida, 90 subtests; `pyflakes` y
`py_compile` limpios. No se prepara release: #136 en observación, #131/#134 y
#133 sin evidencia del equipo del reporte, Q-046/Q-047 sin responder y varios
issues abiertos. La corrección no requiere observación.

## Ciclo 289 — La tarjeta de avisos ya no pierde la última línea del mensaje (R-4a9c2e71)

**Síntoma.** Un mensaje cuya última línea necesitaba entre 225 y 226 px perdía
esa línea: la tarjeta fijaba un alto de una línea menos, la línea sobrante no se
dibujaba y tampoco aparecía el botón de ampliar, así que el texto desaparecía
sin puntos suspensivos ni forma de leerlo. Medido con la tarjeta real en
offscreen: `"un un … un"` (12 veces) necesita `28 px` (dos líneas) en la
etiqueta y la tarjeta le fijaba `14 px` (una).

**Reproducción.** `NotificationWidget` con ese mensaje en offscreen: la etiqueta
mide `224 px` de ancho y su `heightForWidth(224)` da `28`, pero
`_measure_message()` devolvía `14` porque medía con `TEXT_WIDTH = 226`.

**Causa.** `TEXT_WIDTH` restaba márgenes, acento, icono, controles y espaciados
pero olvidaba el borde de 1 px por lado que el contenedor lleva en su QSS. El
layout vive dentro del `contentsRect`, que excluye ese borde, así que la columna
de texto mide 2 px menos que la constante usada para medir el mensaje y para
abreviar el título.

**Cambio.** El borde pasa a ser la constante `CARD_BORDER`, se interpola en el
QSS del contenedor y `TEXT_WIDTH` lo descuenta por los dos lados
(`226 → 224`). El ancho medido coincide con el de las etiquetas de título y
mensaje, la altura medida cubre todas las líneas y el botón de ampliar aparece
cuando el texto necesita más de tres.

**Pruebas.** `tests/test_notification_text_width.py` (4 casos): ancho medido
igual al de las dos columnas de texto, la medición nunca se queda corta frente
al salto real de la etiqueta sobre un corpus de 342 mensajes, el caso de 12 «un»
conserva sus dos líneas y el título abreviado cabe en su etiqueta. Tres fallan
con el código anterior (`226` frente a `224` y `14 px` frente a `28 px`).

**Cierre.** Suite completa: 2716 pasan, 1 omitida, 90 subtests; `pyflakes` y
`py_compile` limpios. No se prepara release: #136 en observación, #131/#134 y
#133 sin evidencia del equipo del reporte, Q-046/Q-047 sin responder y varios
issues abiertos. La corrección no requiere observación.

## Ciclo 294 — Ampliar un aviso con la bandeja llena ya no esconde texto (R-2f8a5c31)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados
#86, #87 y #88, el `WIN32: ACCESO DENEGADO` de #133 y el perfilado de #131/#134
en el equipo del reporte. Q-046 y Q-047 siguen pendientes en `CONFIRM.MD`
porque no cumplen las restricciones duras de la sección 21. La suite de partida
estaba en verde (2744 pasan, 1 omitida, 90 subtests).

**Reproducción.** Con el manager real en offscreen y una pantalla simulada de
1366x768, cuatro avisos persistentes con `"Linea de error muy larga. " * 200`
y el aviso inferior ampliado: `message_label.height()` pasaba de 42 px (tres
líneas) a 14 px (una). El límite de la tarjeta era `77` px, menos que el alto
mínimo de su ventana (167 px). Con dos o tres avisos el botón funcionaba.

**Causa.** `_card_height_limit()` sumaba el alto de *ventana* de las demás
tarjetas (100 px de tarjeta + 67 px de márgenes transparentes de sombra) y
volvía a restar los suyos, de modo que descontaba 67 px por tarjeta en vez de
una sola vez. `_resize_to_content()` además usaba ese alto de ventana como alto
de tarjeta. El recorte calculado quedaba por debajo de las líneas plegadas y la
tarjeta, anclada a su mínimo de 100 px, dejaba el hueco vacío.

**Cambio.** `_card_height_limit()` despeja el alto de tarjeta de la fórmula de
`_calculate_position()` (la pila cabe mientras la ventana superior no cruce
`TOP_MARGIN`) y lo devuelve como alto de ventana, que es la unidad de
`set_height_limit()`. `_resize_to_content()` lo convierte a alto de tarjeta
antes de calcular las líneas. El recorte nunca baja de las líneas plegadas.

**Pruebas.** `tests/test_notification_stack_fit.py::TestExpandingWithAFullTray`
(3 casos): ampliar con cuatro avisos enseña más líneas que plegado (falla con
el código anterior: `14 > 42`), la pila ampliada sigue dentro de la pantalla y
un límite por debajo del mínimo nunca esconde el texto plegado.

**Cierre.** Suite completa: 2747 pasan, 1 omitida, 90 subtests; `pyflakes` y
`py_compile` limpios. No se prepara release: #136 sigue abierto por Q-046,
#131/#134 y #133 sin evidencia del equipo del reporte, Q-046/Q-047 sin
responder y varios issues de engine abiertos. La corrección no requiere
observación.

## Ciclo 295 — La tarjeta de avisos no interpreta su texto como HTML (R-8c1d4a72)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados
#86, #87 y #88, el `WIN32: ACCESO DENEGADO` de #133 y el perfilado de #131/#134
en el equipo del reporte; el arranque medido en este equipo es de 0,16 s, así
que no hay una fase lenta que corregir aquí. Q-046 y Q-047 siguen pendientes en
`CONFIRM.MD` porque no cumplen las restricciones duras de la sección 21. La
suite de partida estaba en verde (2747 pasan, 1 omitida, 90 subtests).

**Reproducción.** Con la tarjeta real en offscreen, un mensaje
`"linea1<br>linea2<br>linea3<br>linea4<br>linea5"` daba
`message_label.heightForWidth(224) == 70` (cinco líneas) mientras la tarjeta le
fijaba `height() == 28` y `_message_clamped` era `False`: tres líneas
desaparecían sin puntos suspensivos ni botón de ampliar. `<p>…</p><p>…</p>`
necesitaba 40 px frente a 28 medidos, y `"Build falló: <b>error</b>"` se
pintaba con «error» en negrita y sin las etiquetas.

**Causa.** `QLabel` usa `Qt.TextFormat.AutoText` por defecto: al ver `<b>`,
`<br>` o `<p>` interpreta el texto como HTML. La medición y los cortes de
tokens leen el texto literal con `QFontMetrics`, así que el alto calculado no
incluía las líneas que añadía el HTML.

**Cambio.** El título y el mensaje se declaran `Qt.TextFormat.PlainText` antes
de asignar su texto. Lo que se pinta coincide con lo que se mide y las
etiquetas se ven tal cual.

**Pruebas.** `tests/test_notification_plain_text.py` (5 casos): ambos rótulos
usan texto plano, las etiquetas se muestran literales, un título con `<b>` no
se parsea y `<br>`/`<p>` no añaden líneas que la tarjeta recorte. Tres fallan
con el código anterior.

**Cierre.** Suite completa: 2752 pasan, 1 omitida, 90 subtests; `pyflakes` y
`py_compile` limpios. No se prepara release: #136 sigue abierto por Q-046,
#131/#134 y #133 sin evidencia del equipo del reporte, Q-046/Q-047 sin
responder y varios issues de engine abiertos. La corrección no requiere
observación.

## Ciclo 295 — La confirmación de «error copiado» se traduce (R-4a7c9e12)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados
#86, #87 y #88, el `WIN32: ACCESO DENEGADO` de #133 y el perfilado de #131/#134
en el equipo del reporte. Q-046 y Q-047 siguen pendientes en `CONFIRM.MD`.
La suite de partida estaba en verde (2752 pasan, 1 omitida, 90 subtests).

**Reproducción.** `lib/notificationSystem.py` llamaba a
`success("Copiado", "Error copiado al portapapeles")` desde la acción de copiar
de `error_handler()`: con `tr()` en inglés la interfaz traducía todo menos esa
confirmación. Las claves `notifications.copy_done` y
`notifications.copy_done_message` no existían en `lang/es.json` ni en
`lang/en.json`.

**Cambio.** `error_handler()` usa `tr("notifications.copy_done")` y
`tr("notifications.copy_done_message")`. Las claves se añaden a los catálogos
base y a `tools/translations_curated.py` para fr, de, it, pt, nl, pl, tr, ru,
ja, ko, zh y ar; `python -m tools.generate_lang_files` regenera los catorce
archivos (tres líneas de diff por idioma).

**Pruebas.** `tests/test_notification_error_handler.py` añade
`test_every_catalog_translates_the_copy_confirmation` y
`test_copy_confirmation_follows_the_active_language`. La segunda falla con el
literal anterior (`Copiado` en vez de `Copied`). Suite completa: 2754 pasan, 1
omitida, 90 subtests; `pyflakes` y `py_compile` limpios.

**Cierre.** No se prepara release: #136 sigue abierto por Q-046, #131/#134 y
#133 sin evidencia del equipo del reporte, Q-046/Q-047 sin responder y varios
issues de engine abiertos. La corrección no requiere observación.

## Ciclo 296 — El alto del mensaje de un aviso sale de la etiqueta que lo pinta (R-1c9f4a72)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Seguían bloqueados
#86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperaban el
perfil del equipo del reporte. Q-046 y Q-047 pendientes de la decisión del
propietario. La suite de partida estaba en verde (2759 pasan, 1 omitida, 90
subtests).

**Reproducción.** Un aviso con el mensaje `"sha256:9f2b…a7b build \t — <br>"`
necesitaba 56 px en la etiqueta y la tarjeta le fijaba 42 px; `_message_clamped`
era `False` y el botón de ampliar no aparecía, así que la última línea se
perdía sin forma de recuperarla. Un barrido de 300 mensajes aleatorios
encontraba 27 casos con la etiqueta recortada y sin botón.

**Causa.** `_measure_message()` medía con
`QFontMetrics.boundingRect(..., TextWordWrap)`, pero la etiqueta pinta con
`QTextLayout`. En algunos textos el rectángulo medido se queda una línea corto.

**Cambio.** `_needed_message_height()` pregunta a la propia etiqueta
(`heightForWidth(TEXT_WIDTH_HOVERED)`) y conserva `boundingRect` como respaldo
cuando la etiqueta no puede responder.

**Pruebas.** `tests/test_notification_message_height.py` (6 casos) cubre el
alto medido, el botón de ampliar, la expansión y el mensaje corto. Suite
completa: 2760 pasan, 1 omitida, 90 subtests; `pyflakes` y `py_compile`
limpios.

**Cierre.** Publicado en `main`; no requiere observación.

## Ciclo 297 — AIDE recibe la versión real de la aplicación en el prompt (R-5f2a9b13)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. La cola seguía igual:
#86, #87, #88 y #133 bloqueados por falta de evidencia del equipo del reporte;
#131/#134 esperando `PM_STARTUP_PROFILE=1`; Q-046/Q-047 sin responder. La suite
de partida estaba en verde (2760 pasan, 1 omitida, 90 subtests).

**Reproducción.** `build_system_prompt(tr("app.version"))` producía
`(versión app.version)`: `app.version` no existe en los catálogos y `tr()`
devuelve la clave cuando no la encuentra. El modelo recibía el nombre de una
clave de traducción como si fuera la versión de la aplicación.

**Causa.** `AidePage._on_send()` pasaba `app_version=_t("app.version")` en vez
de resolver la versión con `lib.app_version.read_app_version()`.

**Cambio.** `lib/aide_page.py` importa `read_app_version()` y lo pasa a
`aide_backend.ask_async()`. Es la misma fuente que usan la GUI y la TUI
(`details.xml` del bundle, del ejecutable o del módulo, con el CWD como último
respaldo).

**Pruebas.** `tests/test_aide_chat.py::test_send_passes_the_real_app_version`
intercepta `ask_async` y comprueba que `app_version` es la versión resuelta y no
la clave `app.version`; con el código anterior falla. Suite completa: 2761
pasan, 1 omitida, 90 subtests; `pyflakes` y `py_compile` limpios.

**Cierre.** Publicado en `main` (commit `f86117f`); no requiere observación. No se prepara release:
siguen abiertos #136 por Q-046, #131/#134 y #133 sin evidencia, y Q-046/Q-047
sin respuesta.

## Ciclo 298 — Los botones de acción de un aviso conservan su etiqueta completa (R-9c3a7f21)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. La cola seguía igual:
#86, #87, #88 y #133 bloqueados por falta de evidencia del equipo del reporte;
#131/#134 esperando `PM_STARTUP_PROFILE=1`; Q-046/Q-047 sin responder. La suite
de partida estaba en verde (2761 pasan, 1 omitida, 90 subtests).

**Reproducción.** Un aviso con tres acciones largas pintaba los botones con el
texto cortado a media palabra («pi error co», «peta de», «tar com»), sin puntos
suspensivos ni tooltip. Medido con la tarjeta real en offscreen: «Abrir carpeta
de registros» necesita 167 px y recibía 69; «Ver registro del build completo»
necesitaba 196 px y recibía 126. La captura de la tarjeta lo mostraba a simple
vista.

**Causa.** `_setup_ui()` metía todas las acciones en un único `QHBoxLayout` con
un `addStretch()` al final. Qt reparte el ancho de la columna de texto (224 px)
entre los botones y los encoge por debajo de su `sizeHint`; `QPushButton` no
abrevia el texto, lo recorta.

**Cambio.** `_action_rows()` mide el ancho que pide cada botón (`sizeHint()`),
lo fija con `setFixedWidth()` y reparte las acciones en las filas que quepan en
`TEXT_WIDTH_HOVERED`; la tarjeta crece el alto de las filas añadidas
(`ACTION_HEIGHT`/`ACTION_SPACING`). Un botón más ancho que la columna se limita
al ancho de ésta y se abrevia con «…» y tooltip completo.

**Pruebas.** `tests/test_notification_action_rows.py` (7 casos) cubre el ancho
de cada etiqueta, el salto de fila, la fila compartida, la elisión con tooltip y
el interior de la tarjeta al ampliar el mensaje. Seis de los siete fallan con
el código anterior (`68 < 158`). Suite completa: 2768 pasan, 1 omitida, 90
subtests; `pyflakes` y `py_compile` limpios.

**Cierre.** Publicado en `main` (commit `f86117f`); no requiere observación. No se prepara release:
siguen abiertos #136 por Q-046, #131/#134 y #133 sin evidencia, y Q-046/Q-047
sin respuesta.

## Ciclo 299 — Un aviso ampliado aprovecha el hueco que deja un cierre (R-8a3d6f21)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. #86, #87, #88 y #133
seguían bloqueados por falta de evidencia del equipo del reporte; #131/#134
esperando `PM_STARTUP_PROFILE=1`; Q-046/Q-047 sin responder. Suite de partida en
verde (2768 pasan, 1 omitida, 90 subtests).

**Reproducción.** Con la bandeja llena (cuatro avisos en una pantalla simulada
de 1366x768) y un mensaje de 560 px, el aviso ampliado mostraba 56 px. Al cerrar
el aviso inferior su límite subía de 181 a 358 px y la tarjeta seguía en 56 px,
con el hueco liberado en blanco.

**Causa.** `NotificationWidget.set_height_limit()` sólo guardaba el límite para
el siguiente ajuste; `_resize_to_content()` no se ejecutaba al liberarse espacio
en la pila.

**Cambio.** `set_height_limit()` vuelve a medir en el acto cuando el límite
crece y la tarjeta está visible; al encoger no se recalcula para no recolocar la
pila dos veces.

**Pruebas.** `tests/test_notification_stack_fit.py::TestExpandedCardUsesTheFreedSpace`
(2 casos). Suite completa: 2770 pasan, 1 omitida, 90 subtests.

**Cierre.** Publicado en `main`; no requiere observación. No se prepara release.

## Ciclo 300 — AIDE responde siempre, aunque no pueda leer el proyecto (R-7d4a1e92)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. La cola seguía igual:
#86, #87, #88 y #133 bloqueados por falta de evidencia del equipo del reporte;
#131/#134 esperando `PM_STARTUP_PROFILE=1`; Q-046/Q-047 sin responder. Suite de
partida en verde (2770 pasan, 1 omitida, 90 subtests); `pyflakes` limpio.

**Reproducción.** Con una carpeta de proyecto bajo un directorio con permisos
`000`, `ask_async(..., context_root=...)` imprimía el traceback del hilo
`pm-aide` (`PermissionError` en `Path.is_dir()`) y el callback no se llamaba
nunca: AIDE quedaba en «Pensando…» con el botón en «Cancelar». La página sólo
sale de ese estado cuando llega un `Answer`.

**Causa.** `collect_project_context()` usaba `Path.is_dir()`, que en Python 3.13
propaga `PermissionError` si la carpeta padre no es legible. El cuerpo de
`ask_async()` no tenía `try/except`, así que la excepción terminaba el hilo
daemon en silencio.

**Cambio.** `collect_project_context()` comprueba la carpeta con
`lib.file_ops.path_is_dir` (un `OSError` equivale a «no es una carpeta») y
protege la conversión a `Path`. El hilo de `ask_async()` envuelve contexto,
consulta y comprobación de cancelación, y siempre llama a `on_done`; un fallo
inesperado llega como `Answer(ok=False)` con la última línea del error y la
categoría de `classify_error()` cuando se reconoce.

**Pruebas.** `tests/test_aide_backend.py::AskAsyncNeverLeavesTheWaitUnansweredTest`
(3 casos: contexto vacío con carpeta ilegible, respuesta entregada con esa
carpeta y fallo inesperado como `Answer` de error). Los tres fallan con el
código anterior. Suite completa: 2773 pasan, 1 omitida, 90 subtests; `pyflakes`
y `py_compile` limpios.

**Cierre.** Publicado en `main` (commit `f86117f`); no requiere observación. No se prepara release:
siguen abiertos #136 por Q-046, #131/#134 y #133 sin evidencia, y Q-046/Q-047
sin respuesta.

## Ciclo 301 — Un asset absoluto se rechaza y la documentación del build dice la verdad (R-2c8f4a96, R-9d1f3b62)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. La cola sigue igual:
#86, #87, #88 y #133 bloqueados por falta de evidencia del equipo del reporte;
#131/#134 esperando `PM_STARTUP_PROFILE=1`; Q-046/Q-047 sin responder. Suite de
partida en verde (2773 pasan, 1 omitida, 90 subtests); `pyflakes` limpio.

**Reproducción.** Un `.mexf` con `assets: [{path: "<raíz>/assets/a.txt"}]`
(la ruta absoluta que devuelve `Path.resolve()`) pasaba `parse_mexf()`, pero
`_stage_assets()` no dejaba nada en el staging y reescribía el archivo fuente:
`staged files: []` y `source rewritten: True`, con el mtime cambiado.

**Causa.** `validate_mexf()` sólo comparaba la ruta resuelta con la raíz del
proyecto, y una ruta absoluta que apunta dentro la cumple. En
`_stage_assets()`, `staging / "assets" / relative` con `relative` absoluto
descarta la base (`Path.join`), así que el destino era el propio fuente.

**Cambio.** `is_absolute_asset_path()` (POSIX `/…`, UNC `\\…`, unidad `C:…`) y
un diagnóstico que pide una ruta relativa en `validate_mexf()`;
`_stage_assets()` rechaza lo mismo como defensa. Los assets relativos no
cambian.

**Documentación.** Al verificar los dos motores con un proyecto real se vio que
`--engine blindcube --compiler zipapp` (el comando del README y de tres skills)
imprime `se ignora --compiler zipapp` y compila con Nuitka; sin `patchelf` el
build termina con código 1, y el README recomendaba justo ese comando como
remedio. README y skills `release`, `cli`, `package-lifecycle` y `compiler`
ahora separan el comando por motor del backend explícito (`--compiler zipapp`
sin `--engine`). R-9d1f3b62.

**Pruebas.** `tests/test_mexf_assets.py` (17 casos). Suite completa: 2790
pasan, 1 omitida, 90 subtests; `pyflakes` y `py_compile` limpios. Build real de
`Influent.relcheck.v1.0-26.12-22.30-AlphaCube`: BlindCube (Nuitka) falla sin
`patchelf` con código 1, FlatCube (PyInstaller) y `--compiler zipapp` generan
`.iflapp` que pasan `--verify` (firma e integridad, 22 archivos) y `--inspect`.

**Cierre.** Publicado en `main` (commit `f86117f`); no requiere observación. No se prepara release:
siguen abiertos #136 por Q-046, #131/#134 y #133 sin evidencia, y Q-046/Q-047
sin respuesta.

## Ciclo 302 — Las credenciales entrecomilladas de un JSON se ocultan en los reportes (R-4f8c2a15)

**Síntoma.** `report_telemetry.sanitize('{"api_key": "sk-live-1234567890"}')`
devolvía el texto intacto y `Authorization: Bearer ghp_…` tampoco se ocultaba.
Ese texto es el que va al issue de GitHub, al endpoint de telemetría y al
proveedor de AIDE cuando se adjunta el contexto del proyecto, donde
`config/settings.json` y `data/pm.data` tienen exactamente esa forma.

**Causa.** `_SECRET_RE` exigía la clave sin comillas seguida de `=` o `:`
(`\b(clave)\b(\s*[=:]\s*)\S+`); en JSON/YAML el separador llega después de la
comilla de cierre, así que no casaba. Cada ruta de reporte tenía su copia del
patrón, de modo que un arreglo se aplicaba sólo a una.

**Cambio.** `report_telemetry.redact_secrets()` centraliza el saneado: clave
suelta o entrecomillada, valor entero aunque lleve espacios, `Bearer <token>` y
tokens de GitHub (`ghp_…`, `github_pat_…`) sin nombre de clave.
`errorReporter.sanitize()` usa la misma función. URL, rutas relativas y frases
como «the token expired» se conservan.

**Pruebas.** `tests/test_report_extension.py` (5 casos) y
`tests/test_error_reporter.py` (1 caso); los seis fallan con el código
anterior. Suite completa y `pyflakes` verdes.

**Cierre.** Publicado en `main` (commit `f86117f`); no requiere observación. No se prepara release:
siguen abiertos #136 por Q-046, #131/#134 y #133 sin evidencia, y Q-046/Q-047
sin respuesta.

## Ciclo 306 — La verificación previa del build ya no ejecuta el updater (R-8f3a6d21)

**Síntoma.** Cada build de la GUI se quedaba unos 20 s parado en las pruebas
previas. `run_preflight()` ejecutaba `updater.py`, que no es una aplicación: la
plantilla abre su ventana y entra en el bucle de eventos, así que el arranque
offscreen sólo terminaba al vencer el tope de 20 s. Con la copia del updater de
PackageMaker el mismo paso fallaba con `ModuleNotFoundError` y detenía el build,
porque esa copia sólo funciona dentro de su instalación.

**Causa.** `discover_scripts()` devuelve todos los `.py` de la raíz y de
`source/`, y `check_offscreen()` los ejecutaba todos. `updater.py` e
`iflapp_format.py` son auxiliares reservados (`lib/package_scripts.INFRA_SCRIPTS`):
se empaquetan como fuente, pero no se compilan ni se lanzan como aplicaciones
(issue #133, R-7b2e4c95). El preflight era el único punto que aún los trataba
como apps.

**Cambio.** `executable_scripts()` filtra los auxiliares reservados y
`check_offscreen()` lo aplica antes de lanzar nada. La comprobación de sintaxis
sigue cubriendo todos los guiones, incluidos los auxiliares. `run_preflight()`
sobre un proyecto recién creado pasa de esperar el tope del updater a 0,0 s.

**Pruebas.** `tests/test_build_preflight.py` gana tres casos (auxiliares no
ejecutados, updater con ventana que no hace esperar, fallo real del punto de
entrada todavía detectado). Los dos primeros fallan con el código anterior; el
segundo tarda los 30 s completos del tope. Suite completa y `pyflakes` verdes.

**Cierre.** Publicado en `main` (commit `f86117f`); no requiere observación. No se prepara release:
siguen abiertos #136 por Q-046, #131/#134 y #133 sin evidencia, y Q-046/Q-047
sin respuesta.

## Ciclo 307 — El build ya no puede usar la carpeta del proyecto como salida (R-1c7e4a92)

**Síntoma.** Compilar con la carpeta de salida igual a la carpeta que contiene
el proyecto (`--output .` desde el padre, o `--output <padre>` en
`scripts/build_headless.py`) vaciaba el proyecto: desaparecían `app/`,
`assets/`, `config/`, `docs/`, `lib/` y `source/`, y en el peor caso la carpeta
entera. En Windows el borrado de archivos en uso aparecía como
`WIN32: ACCESO DENEGADO`, y el «paquete» resultante era el propio proyecto con
`dist/` y `.pyc` dentro, como describe el issue #133.

**Causa.** `format_package_folder()` y `format_project_folder()` producen el
mismo nombre canónico, así que para un proyecto `…-Knosthalij` compilado en
Windows `output_path / package_name` es `repo_path` cuando la salida es la
carpeta padre. `create_package()` no lo comprobaba: `_copy_package_files()`
borraba cada subcarpeta antes de copiarla sobre sí misma, el fallo por binarios
ausentes borraba `package_path` (el proyecto) y `_cleanup_package_folder()` lo
borraba al crear el `.iflapp`.

**Cambio.** `create_package()` rechaza la salida que es el proyecto o cuya
carpeta de paquete coincide con él, y `_cleanup_package_folder()` nunca borra el
proyecto. El nombre del paquete se calcula en un único sitio
(`_package_folder_name`) y el sufijo de plataforma en `_platform_suffix`; la
clave `build_log.err_output_is_project` se tradujo en los 14 catálogos.

**Pruebas.** `tests/test_build_output_is_not_the_project.py` (5 casos). Los dos
destructivos fallan con el código anterior. Suite completa y `pyflakes` verdes.

**Cierre.** Publicado en `main` (commit `f86117f`); no requiere observación. No se prepara release:
siguen abiertos #136 por Q-046, #131/#134 y #133 sin evidencia, y Q-046/Q-047
sin respuesta.

## Ciclo 315 — La cola de reportes no se vacía antes de enviar (R-5a8d3f72/#144, R-8c1d4f63/#145)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados #86,
#87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan perfilado en
el equipo del reporte. Q-046 y Q-047 siguen pendientes de la decisión del
propietario porque no cumplen las restricciones duras de la sección 21. Se
auditaron la cola de reportes y el diagnóstico de proyectos.

**Síntoma 1.** Un reporte pendiente podía desaparecer sin publicarse. El
reintento del arranque corre en un hilo daemon; si la ventana se cierra mientras
se envía el primero, los demás se pierden.

**Causa 1.** `report_queue.drain()` vaciaba `data/report_queue.json` con
`take_all()` antes de enviar y sólo reescribía los fallos al final. Reproducido
con un `sender` que lanza `SystemExit`: la cola quedaba vacía.

**Cambio 1.** Cada entrada se retira después de su envío (`_remove_entry()`);
lo que falla se queda y lo que llega durante el envío se conserva. Un
`_DRAIN_LOCK` no bloqueante impide dos drains simultáneos y una huella ya
marcada se retira sin reenviarse. `take_all()` se elimina.

**Síntoma 2.** Un proyecto con `<version>1.0.0-AlphaCube</version>` pasaba el
diagnóstico como sano y MoonFix no normalizaba la versión, aunque el sufijo de
plataforma pertenece al nombre.

**Causa 2.** `_PROHIBITED_VERSION_MARKERS` no incluía `alphacube`, a diferencia
de `danenone` y `knosthalij`.

**Cambio 2.** La lista sale de `ProjectNameFormatter.ALLOWED_PLATFORMS`, la
autoridad de la ley de nombres.

**Pruebas.** `tests/test_report_flush.py` gana tres casos (cierre a mitad del
envío, retirada sólo de la entrada enviada y huella ya registrada) y
`tests/test_project_diagnostics.py` uno (`1.0.0-AlphaCube`). Todos fallan con el
código anterior. Suite completa y `pyflakes` verdes.

**Cierre.** Publicado en `main` (commit `f86117f`); no requiere observación. No se prepara release:
siguen abiertos #136 por Q-046, #131/#134 y #133 sin evidencia, y Q-046/Q-047
sin respuesta.

## Ciclo 316 — La copia reintenta bloqueos y el `.iflapp` recupera su trailer (R-6f2b8d94/#146, R-8e4a1c73/#147)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados #86,
#87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan perfilado en
el equipo del reporte. Q-046 y Q-047 siguen pendientes de la decisión del
propietario porque no cumplen las restricciones duras de la sección 21. Se
auditaron `lib/file_ops.py` y el lector del contenedor `.iflapp`.

**Síntoma 1.** `copy_tree()` no reintentaba un archivo bloqueado: la copia se
rendía al primer intento, `BuildThread` sólo registraba un `[WARN]` y el
paquete salía sin esa carpeta.

**Causa 1.** `shutil.copytree()` guarda cada fallo como texto dentro de
`shutil.Error`; `is_file_lock_error(why)` recibía una cadena y `_retry` no veía
`errno` ni `winerror`. El test existente fabricaba el `OSError` original y no
reproducía ese comportamiento.

**Cambio 1.** `_copytree()` pasa una `copy_function` propia que envuelve el
bloqueo y lo relanza como `OSError`, de modo que `_retry` lo reconoce. Los
errores que no son bloqueos se agrupan igual que antes.

**Síntoma 2.** Un `.iflapp` con la cabecera delantera dañada no se podía
recuperar aunque el trailer del final estuviera intacto.

**Causa 2.** `_read_trailer()` buscaba el magic sólo en los últimos 256 bytes,
pero con `HEADER_ALIGN = 4096` queda a más de 4 KiB del final.

**Cambio 2.** La búsqueda va hacia atrás por bloques y sólo acepta la
coincidencia cuya longitud declarada encaje exactamente con el final del
archivo; un `IFLAPPTR` del manifiesto no se confunde con el marcador.

**Pruebas.** Un caso nuevo en `tests/test_engine_isolation.py` y dos en
`tests/test_iflapp_format.py::RedundantTrailerTests`; los tres fallan con el
código anterior. Suite completa: 2865 pasan, 1 omitida, 90 subtests;
`pyflakes` y `py_compile` limpios.

**Cierre.** Publicado en `main` (commit `6f7b0ae`); no requiere observación. No
se prepara release: siguen abiertos #136 por Q-046, #131/#134 y #133 sin
evidencia, y Q-046/Q-047 sin respuesta.

## Ciclo 317 — El guardián anti-debug respeta el docstring, `__future__` y la codificación (R-9f4a2c71/#148)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados
#86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan perfilado
en el equipo del reporte. Q-046 y Q-047 siguen pendientes de la decisión del
propietario porque no cumplen las restricciones duras de la sección 21. Se
auditó el blindaje (`lib/blindcubeEngine/hardening.py`).

**Síntoma.** Con `anti-debug` activo, un guion que empieza por
`from __future__ import annotations` dejaba de compilar
(`SyntaxError: from __future__ imports must occur at the beginning of the
file`). Una fuente con cookie PEP 263 (`# -*- coding: cp1252 -*-`) perdía la
declaración de las dos primeras líneas y Python ya no podía decodificarla.

**Causa.** `inject_anti_debug()` escribía `ANTI_DEBUG_GUARD + "\n" + text`, es
decir, anteponía código de nivel superior al docstring, a los imports de
`__future__` y a la cookie de codificación.

**Cambio.** El guardián se inserta después del bloque de comentarios inicial,
del docstring y de los imports de `from __future__`; así la cookie sigue en las
dos primeras líneas y los futuros siguen siendo las primeras sentencias. El
guardián usa sólo ASCII y el guion se codifica antes de escribirlo, así que una
fuente `ascii` tampoco se corrompe. Si la fuente no se puede analizar, el método
informa `fuente no analizable` en vez de escribir un archivo roto. El detector
de guardián ya presente no cambia.

**Pruebas.** `tests/test_hardening.py` gana
`test_anti_debug_keeps_future_imports_at_the_top`,
`test_anti_debug_keeps_the_coding_cookie_in_the_first_two_lines` y
`test_anti_debug_works_with_an_ascii_declared_source`; los tres ejecutan el
guion resultante y fallan con el código anterior. Suite completa y `pyflakes`
limpios.

**Cierre.** Publicado en `main` (commit `eb84d45`); no requiere observación. No
se prepara release: siguen abiertos #136 por Q-046, #131/#134 y #133 sin
evidencia, y Q-046/Q-047 sin respuesta.

## Ciclo 318 — El ofuscador de cadenas respeta `match` y `Literal` (R-4b7e2d91)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados
#86, #87 y el `WIN32: ACCESO DENEGADO` de #133; #88, #131 y #134 esperan
evidencia del equipo del reporte. Q-046 y Q-047 siguen pendientes de la decisión
del propietario porque no cumplen las restricciones duras de la sección 21. La
suite de partida estaba en verde (2868 pasan, 1 omitida, 90 subtests).

**Reproducción.** Auditoría de `lib/blindcubeEngine/hardening.py`. Un guion con
un patrón mapping de `match` (`case {"kind": "deploy", "environment": env}:`)
dejaba de compilar tras `obfuscate_strings()`: `SyntaxError: invalid syntax`.
Reproducido con el código real: el ofuscador escribía
`case {"kind": "deploy", __import__('base64')...: env}:`. En
`Literal["production", "staging", "development"]` sustituía los valores por
llamadas, aunque la anotación declara literales (PEP 586).

**Causa.** `_string_literal_spans()` omitía el literal sólo cuando su padre
directo era un `Subscript`: `Literal["a"]` cuelga del `Subscript` y se salvaba,
pero `Literal["a", "b"]` cuelga de una `Tuple` y se ofuscaba. Las claves de un
patrón mapping no se miraban, y la gramática de `match` sólo admite literales
ahí.

**Cambio.** `_needs_literal()` sube por los padres del literal y lo omite si es
clave de un `ast.MatchMapping` o si cuelga del `slice` de un
`Literal`/`Annotated`.

**Pruebas.** `tests/test_hardening.py` gana
`test_obfuscate_keeps_match_mapping_patterns_valid` (ejecuta el guion antes y
después y compara la salida) y
`test_obfuscate_skips_literal_annotation_with_several_values`; ambos fallan con
el código anterior. Suite completa: 2870 pasan, 1 omitida, 90 subtests;
`pyflakes` y `py_compile` limpios.

**Cierre.** Publicado en `main` (commit `f86117f`); no requiere observación. No se prepara release:
siguen abiertos #136 por Q-046, #131/#134 y #133 sin evidencia, y Q-046/Q-047
sin respuesta.

## Ciclo 320 — El sandbox no fija la app a un núcleo ajeno (R-3d9f2a64)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados
#86, #87 y el `WIN32: ACCESO DENEGADO` de #133; #88, #131 y #134 esperan
evidencia del equipo del reporte. Q-046 y Q-047 siguen pendientes de la decisión
del propietario. La suite de partida estaba en verde.

**Reproducción.** Auditoría de `lib/blindcubeEngine/hardware_sandbox.py`. Con el
proceso limitado a la CPU 2 (`taskset -c 2 python …`), `HardwareSandbox.run()`
ejecutaba `taskset -c 0 …` y, al terminar, `os.sched_getaffinity(0)` era `[0]`:
la afinidad del proceso de PackageMaker quedaba fijada al núcleo 0. En un cgroup
sin la CPU 0, `taskset` falla y el sandbox informa un fallo falso.

**Causa.** `_cpu_prefix()` usaba la máscara literal `"0"` cuando no se pedían
CPUs, y `run()` llamaba a `_pin_current_process()`, que hacía
`os.sched_setaffinity(0, {0})` sobre el propio proceso sin restaurar el valor
anterior.

**Cambio.** El núcleo por defecto sale de `os.sched_getaffinity(0)` y, si no se
conoce la afinidad, no se añade `taskset` en vez de adivinar. Se retira
`_pin_current_process()`: el límite lo recibe el comando aislado.

**Pruebas.** `tests/test_iflapp_dropper_sandbox.py::HardwareSandboxTests` gana
`test_cpu_prefix_avoids_a_cpu_the_process_cannot_use` y
`test_run_does_not_pin_the_caller_process`; ambos fallan con el código anterior.
Suite completa: 2876 pasan, 1 omitida, 90 subtests; `pyflakes` y `py_compile`
limpios.

**Cierre.** Publicado en `main` (commit `d62e3eb`, issue #152); no requiere
observación. No se prepara release: siguen abiertos #136 por Q-046, #131/#134 y
#133 sin evidencia, y Q-046/Q-047 sin respuesta.

## Ciclo 321 — El saneador de reportes oculta las claves de acceso de AWS (R-9a4c2e71)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados
#86, #87 y el `WIN32: ACCESO DENEGADO` de #133; #88, #131 y #134 esperan
evidencia del equipo del reporte. Q-046 y Q-047 siguen pendientes de la decisión
del propietario. La suite de partida estaba en verde (2876 pasan, 1 omitida, 90
subtests).

**Reproducción.** Auditoría del saneado de credenciales que acompaña a los
reportes (`lib/report_telemetry.py`). `sanitize()` devolvía intacto un `AKIA…`
de 20 caracteres: el identificador de clave de acceso de AWS salía tal cual en
el issue, en la telemetría, en la traza y en el contexto de AIDE.
`sanitize("aws_secret_access_key=…")` sí lo ocultaba, así que el hueco era el
token sin nombre de clave.

**Causa.** `_BARE_TOKEN_RE` cubría GitHub, Slack, Google, GitLab, npm, Hugging
Face, OpenAI, Anthropic y Stripe, pero no los prefijos de AWS.

**Cambio.** Se añade `(?:AKIA|ASIA)[0-9A-Z]{16}` al patrón, con los límites de
palabra existentes. No cambia el motor, el formato `.iflapp`, la API, la ley de
nombres ni la compilación.

**Pruebas.** `tests/test_report_extension.py::TelemetrySanitizeTest` gana
`AKIA…` y `ASIA…` sintéticos en `test_bare_provider_tokens_are_redacted` y
conserva `AKIA` suelto en `test_token_like_words_are_preserved`;
`tests/test_error_reporter.py::test_sanitize_redacts_bare_provider_tokens_and_jwts`
cubre el mismo camino en `errorReporter.sanitize()`. Las dos pruebas fallan con
el patrón anterior (verificado retirando la línea). Suite completa: 2876 pasan,
1 omitida, 90 subtests; `pyflakes` y `py_compile` limpios.

**Cierre.** Publicado en `main` (commit `1e673ff`, ciclo 321); no requiere
observación. No se prepara release: siguen abiertos #136 por Q-046, #131/#134 y
#133 sin evidencia, y Q-046/Q-047 sin respuesta.


## Ciclo 322 — El texto que llega de GitHub y AIDE se pinta literal (R-5e7c2b94)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados
#86, #87 y el `WIN32: ACCESO DENEGADO` de #133; #88, #131 y #134 esperan
evidencia del equipo del reporte. Q-046 y Q-047 siguen pendientes de la decisión
del propietario. La suite de partida estaba en verde (2876 pasan, 1 omitida, 90
subtests).

**Reproducción.** Auditoría de los widgets que muestran datos de la red. El
nombre, el login, la biografía y la descripción de los repositorios vienen de la
API de GitHub; el estado de AIDE puede mostrar el mensaje del proveedor. Todos
usaban el formato automático de `QLabel`: un nombre `The <b>Octocat</b>` se
pintaba en negrita, una descripción `a < b & c` se cortaba en el `<` y la fila
del repositorio (que ya lleva una negrita propia) se rompía con un `<` en el
nombre.

**Causa.** `Qt.TextFormat.AutoText` es el valor por defecto de `QLabel` y Qt
interpreta el texto como HTML cuando «parece» HTML. El dato remoto no se
escapaba.

**Cambio.** `PlainText` en las etiquetas de datos remotos de `ProfilePage` y
`GitHubProfileCard`, y en el estado de `AidePage`; `html.escape` en el nombre y
la descripción de cada fila de repositorio, conservando la negrita propia. Las
respuestas de AIDE siguen en `MarkdownText` por diseño. No cambia el motor, el
formato `.iflapp`, la API, la ley de nombres ni la compilación.

**Pruebas.** Cinco pruebas nuevas en `tests/test_profile_page.py`,
`tests/test_github_landing_ui.py` y `tests/test_aide_chat.py`; las cinco fallan
con el código anterior. Suite completa: 2881 pasan, 1 omitida, 90 subtests;
`pyflakes` y `py_compile` limpios.

**Cierre.** Publicado en `main` (commit `6ad9076`, ciclo 322); no requiere
observación. No se prepara release: siguen abiertos #136 por Q-046, #131/#134 y
#133 sin evidencia, y Q-046/Q-047 sin respuesta.

## Ciclo 323 — Los manifiestos de blindaje ya no se describen a sí mismos (R-3c7b9e42)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Se comprobó la
sanidad del árbol antes de tocar nada: CLI headless completa (`--list-compilers`,
`--list-engines`, `--list-hardening`, `--list-fonts`, `--list-addons`,
`--app-version`, `--ide-scan`, `--shell-plan`, `--shell-info`, `--debug-mexf`,
`--tui` con stdin por tubería) y un recorrido de extremo a extremo del motor
(crear → compilar con `zipapp` → `--verify` → extraer → ejecutar `.pyz` y
`autorun` → `updater.py --install` en un destino): todo correcto. El arranque
medido en este equipo es de 0,067 s para la ventana completa, así que el tirón de
17,5 s de #134 es del equipo del reporte y no hay punto caliente aquí. #86, #87
y el `WIN32: ACCESO DENEGADO` de #133 siguen bloqueados; #88, #131 y #134 esperan
evidencia; Q-046 y Q-047 siguen pendientes de la decisión del propietario. La
suite de partida estaba en verde (2881 pasan, 1 omitida, 90 subtests).

**Reproducción.** Auditoría de `lib/blindcubeEngine/hardening.py`. Aplicar
`integrity` dos veces sobre la misma carpeta deja un manifiesto que se describe a
sí mismo: la segunda pasada añade una entrada `.iflapp.integrity` con el digest
que el archivo tenía antes de reescribirse, así que esa entrada nunca coincide
con el archivo y la raíz Merkle cambia sin que cambie nada. `checksum` hace lo
mismo cuando su salida cae dentro del árbol. Además, al reutilizar la carpeta del
paquete, `--harden checksum,integrity` produce un manifiesto de digests distinto
entre dos builds idénticos, porque `checksum` se ejecuta antes que `integrity`.

**Causa.** Los dos manifiestos recorrían el árbol sin excluir el archivo que
estaban escribiendo y `apply_all()` daba a `checksum` e `integrity` la misma
prioridad. `integrity` además leía cada archivo entero con `read_bytes()`: con un
archivo grande reservaba su tamaño completo en memoria (el equipo del reporte de
arranque tiene 1,9 GB) y, sin memoria, `apply_all()` sólo anotaba «error: …».

**Cambio.** `_same_path()` (con `os.path.samefile` y respaldo de ruta absoluta
cuando el archivo aún no existe) excluye el manifiesto que se escribe; el nombre
vive en `INTEGRITY_FILE`. `integrity` hashea con `_sha256_file()` por bloques de
1 MiB y toma el tamaño de `stat()`, informando el archivo ilegible en vez de
abortar. `apply_all()` ejecuta `integrity` antes que `checksum`, así el manifiesto
de digests cubre el de integridad y dos pasadas dejan los mismos archivos. No
cambia el motor, el formato `.iflapp`, la API, la ley de nombres ni la
compilación.

**Pruebas.** Cuatro pruebas nuevas en `tests/test_hardening.py`
(idempotencia y autodescripción de `integrity`, hasheo por bloques con
`Path.read_bytes` prohibido, `checksum` dentro del árbol y reproducibilidad de
los dos manifiestos); las cuatro fallan con el código anterior. Suite completa:
2885 pasan, 1 omitida, 90 subtests; `pyflakes` y `py_compile` limpios.

**Cierre.** Publicado en `main` (commits `fa2a830` y `8a40f14`, ciclo 323); no
requiere observación. No se prepara release: siguen abiertos #136 por Q-046,
#131/#134 y #133 sin evidencia, y Q-046/Q-047 sin respuesta.

## Ciclo 324 — Un ZIP extraído conserva los permisos de sus archivos (R-8d4e2a15)

**Triaje.** Sin reportes nuevos ni pull requests abiertos: los últimos
comentarios de #136, #133, #134, #131 y #88 son respuestas del propio bot, y
#86/#87 siguen bloqueados por falta de evidencia del equipo del reporte. La
suite de partida estaba en verde (2885 pasan, 1 omitida, 90 subtests, 688 s) y
`pyflakes`/`py_compile` limpios. Q-046 y Q-047 siguen pendientes de la decisión
del propietario, así que el ciclo se dedica a auditar un camino reproducible.

**Reproducción.** `safe_extract_zip()` dejaba todos los miembros con el modo por
defecto: un ZIP con `autorun` en `0o755` se extraía como `0o644`. Comprobado con
un miembro sintético y con un ZIP real de `git archive`, donde `packagemaker.py`
declara `0o755` y se extraía sin permiso de ejecución. El contenedor v2 no tiene
ese problema porque `extract_iflapp()` aplica `member.mode & 0o777`.

**Impacto.** `updater.py` descarga el ZIP del parche, lo extrae con
`safe_extract_zip()` y aplica el árbol con `update_supervisor.apply_tree()`, que
copia los permisos con `shutil.copy2`: el lanzador instalado quedaba sin `+x` y
`restart_command()` ya no podía usarlo (caía a `packagemaker.py`, que no existe
en una instalación empaquetada). `self_update` usa el mismo camino con el
zipball de GitHub, que sí declara modos POSIX.

**Cambio.** `_member_mode()` lee `(external_attr >> 16) & 0o777` y el archivo
extraído recibe ese modo cuando el ZIP lo declara; se recorta a `0o777` para no
reproducir setuid/setgid/sticky. Un ZIP creado en Windows (sin permisos POSIX)
conserva el modo por defecto. No cambia la validación previa: el archivo se
valida entero antes de escribir y se siguen rechazando enlaces y traversal.

**Pruebas.** Tres pruebas nuevas en `tests/test_safe_zip.py` (modo ejecutable
conservado, bits especiales descartados y ZIP de Windows sin cambios); las dos
primeras fallan con el código anterior. Suite completa: 2888 pasan, 1 omitida,
90 subtests; `pyflakes` y `py_compile` limpios.

**Cierre.** Publicado en `main` (ciclo 324); no requiere observación. No se
prepara release: siguen abiertos #136 por Q-046, #131/#134 y #133 sin evidencia,
y Q-046/Q-047 sin respuesta.

## Ciclo 325 — El entorno aislado deja de culpar a la red y de saltarse el pip install (R-5a9c3e17, R-2f7c8d51)

**Triaje.** Sin reportes nuevos ni pull requests abiertos: los últimos
comentarios de #136, #133, #134, #131 y #88 son respuestas del propio bot, y
#86/#87 siguen bloqueados por falta de evidencia del equipo del reporte. La
suite de partida estaba en verde (2888 pasan, 1 omitida, 90 subtests, 670 s) y
`pyflakes`/`py_compile` limpios. Q-046 y Q-047 siguen pendientes de la decisión
del propietario, así que el ciclo audita `lib/blindcubeEngine/build_sandbox.py`.

**Reproducción 1 (R-5a9c3e17).** Con el `BuildSandbox` real y un `pip` simulado
que devuelve «ERROR: Could not find a version that satisfies the requirement
paquete-inexistente==9.9», `prepare()` marcaba el fallo como de red y escribía
«sin conexión a internet…»; `IsolatedBackend` volvía a evaluar
`is_offline_failure()` sobre ese mismo mensaje, encontraba «sin conexión» y
llamaba a `switch_to_metered_mode()`. La preferencia de red quedaba en «uso
medido» para siempre y los builds siguientes no descargaban nada, aunque el
equipo tuviera internet.

**Cambio 1.** `BuildSandbox` guarda `offline_error` (sólo cuando
`is_offline_failure(detail)` lo demuestra) y sólo ese caso escribe el mensaje de
«sin conexión»; `IsolatedBackend` decide con ese atributo y, si falta, con la
comprobación anterior sobre el mensaje. Un fallo de red que no prueba la falta
de conexión se informa como `[WARN]` y la preferencia no cambia.

**Reproducción 2 (R-2f7c8d51).** El marcador de paquetes vive en
`<backend>/installed.json`, junto al venv y no dentro. Tras preparar el entorno y
borrar sólo `venv/`, `prepare()` recreaba el venv pero se saltaba el
`pip install` porque la lista del marcador seguía coincidiendo: el entorno
quedaba vacío y el build compilaba sin las dependencias del proyecto.

**Cambio 2.** Al crear un venv nuevo, `prepare()` invalida el marcador
(`_write_marker(())`), así que el `pip install` se repite.

**Pruebas.** Cinco pruebas nuevas en `tests/test_build_sandbox_network.py` con
el `BuildSandbox` real y un `pip` simulado: paquete inexistente sin mensaje de
«sin conexión», falta de conexión real marcada como tal, preferencia intacta con
un paquete inexistente, preferencia guardada con un fallo de conexión real y
venv recreado que vuelve a instalar. Las dos del paquete inexistente y la del
venv fallan con el código anterior. Suite completa: 2893 pasan, 1 omitida, 90
subtests; `pyflakes` y `py_compile` limpios.

**Cierre.** Publicado en `main` (ciclo 325); no requiere observación. No se
prepara release: siguen abiertos #136 por Q-046, #131/#134 y #133 sin evidencia,
y Q-046/Q-047 sin respuesta.

## Ciclo 326 — El detector de formato ve la cabecera de cola (R-5f1c8a42)

**Triaje.** Sin reportes nuevos ni pull requests abiertos: los últimos
comentarios de #136, #133, #134, #131 y #88 son respuestas del propio bot, y
#86/#87 siguen bloqueados por falta de evidencia del equipo del reporte. La
suite de partida estaba en verde (2895 pasan, 1 omitida, 90 subtests, 670 s) y
`pyflakes`/`py_compile` limpios. Q-046 y Q-047 siguen pendientes de la decisión
del propietario, así que el ciclo audita
`lib/blindcubeEngine/iflapp_format.py`.

**Reproducción.** Se empaquetó un `.iflapp` real con `pack_iflapp()`, se
dañaron sus ocho primeros bytes (`MAGIC`) y se preguntó por el formato:
`sniff_format()` devolvía `unknown` e `is_valid_container()` `False`, mientras
`read_iflapp_header()` leía el contenedor por la cola redundante y
`verify_iflapp()` devolvía `valid=True`. En el otro sentido, un archivo
cualquiera con los bytes `IFLAPPTR` cerca del final se anunciaba como
`iflapp2`.

**Causa.** `sniff_format()` buscaba la cola en una ventana fija de los últimos
256 bytes. El bloque de cola es `MAGIC + longitud + cabecera + firma`, así que
el marcador queda `header_len + 68` bytes antes del final y la cabecera está
alineada a 4 KiB (mínimo 4096): nunca entraba en esa ventana. `_read_trailer()`,
que sí lo encuentra y comprueba que la longitud declarada encaje con el final
del archivo, no se consultaba desde el detector.

**Cambio.** `sniff_format()` usa `_read_trailer()`: el formato, la lectura y la
verificación coinciden. Un archivo sin cola válida sigue siendo `unknown` y un
ZIP sigue siendo `zip`. El coste sólo aparece cuando el magic delantero no es
reconocible: 24 ms en un archivo de 64 MiB sin cola, y la primera ventana de
64 KiB basta para un contenedor real.

**Pruebas.** `tests/test_iflapp_format.py::RedundantTrailerTests` gana
`test_the_format_is_still_detected_after_the_damage` (formato, `IflappReader` y
verificación sobre el contenedor dañado) y
`test_a_file_with_only_the_marker_is_not_a_container` (sin falsos positivos).
Las dos fallan con el código anterior. Suite completa: 2895 pasan, 1 omitida,
90 subtests; `pyflakes` y `py_compile` limpios.

**Cierre.** Publicado en `main` (ciclo 326); no requiere observación. No se
prepara release: siguen abiertos #136 por Q-046, #131/#134 y #133 sin evidencia,
y Q-046/Q-047 sin respuesta.

## Ciclo 327 — Desinstalar el shell retira el generador de miniaturas (R-7b3e2d58, R-2c9f4a17)

**Triaje.** Sin reportes nuevos ni pull requests abiertos: los últimos
comentarios de los issues abiertos son respuestas del propio bot y #86/#87
siguen bloqueados por falta de evidencia del equipo del reporte. La suite de
partida estaba en verde (2895 pasan, 1 omitida, 90 subtests) y `pyflakes`
limpio. Q-046 y Q-047 siguen pendientes de la decisión del propietario, así que
el ciclo audita `lib/mexf_shell.py` y `lib/native_shell.py`, la integración de
shell que declara un `.mexf`.

**Reproducción.** Se instaló un plan en un directorio temporal y se desinstaló:
`uninstall_plan()` retiraba la asociación MIME y el `.desktop`, pero dejaba
`thumbnailers/packagemaker.thumbnailer` y su lanzador
`thumbnailers/packagemaker-thumbnailer`. Además, `install_plan()` sólo
anunciaba la entrada `.thumbnailer` en `written`, no el lanzador que también
escribía. En el mismo módulo, dos asociaciones con `prog_id: Editor` producían
un solo `.desktop` y dos menús con la etiqueta `Abrir` un solo `servicemenu`:
la segunda entrada desaparecía.

**Causa.** `write_thumbnailer()` escribe dos archivos pero devuelve sólo la
ruta de la entrada, y la lista de objetivos de `uninstall_plan()` se construía
únicamente con los renderizadores, sin la carpeta `thumbnailers/`.
`render_desktop_entries()` y `render_servicemenus()` usaban
`_slug(prog_id)`/`_slug(label)` como clave del diccionario, así que dos valores
distintos con el mismo slug se pisaban.

**Cambio.** `native_shell` expone `THUMBNAILER_ENTRY_NAME`,
`THUMBNAILER_RUNNER_NAME` y `thumbnailer_files()`; los dos instaladores
informan de ambas rutas y `uninstall_plan()` las retira (con el parámetro
`thumbnailer` espejo del de `install_plan()`). `mexf_shell._unique_key()`
desambigua las claves repetidas con un sufijo determinista (`-2`, `-3`…), de
modo que el orden no cambia y la desinstalación recalcula los mismos nombres.

**Pruebas.** `tests/test_mexf_shell.py` gana
`test_install_plan_reports_every_file_it_writes`,
`test_uninstall_plan_removes_the_thumbnailer_files`,
`test_renderers_keep_entries_whose_key_would_collide` y
`test_colliding_keys_still_round_trip_on_uninstall`; el ida y vuelta exige que
desaparezca todo lo escrito y
`tests/test_native_shell.py::test_install_shell_integration_freedesktop` exige
el lanzador en `written`. Los cuatro casos nuevos fallan con el código
anterior. Suite completa: 2899 pasan, 1 omitida, 90 subtests (678 s);
`pyflakes` y `py_compile` limpios.

**Cierre.** Publicado en `main` (ciclo 327); no requiere observación. No se
prepara release: siguen abiertos #136 por Q-046, #131/#134 y #133 sin evidencia,
y Q-046/Q-047 sin respuesta.

## Ciclo 328 — Desinstalar un Python portable sólo borra dentro de `python/` (R-9c4f1a76)

**Triaje.** El único reporte nuevo es la auditoría de `lib/python_portable_manager.py`
abierta como issue #153 (etiqueta `bug`, `openhands-created`): desinstalar un
Python portable borra la carpeta que diga `config.json`. Los demás issues siguen
bloqueados por falta de evidencia del equipo del reporte (#86, #87, #88, #131,
#133, #134) o pendientes de la decisión del propietario (Q-046 en #136, Q-047 en
#133), así que el ciclo se dedica a ese bug.

**Reproducción.** Con un `data/pmCodeEditor/config.json` cuya entrada `3.12`
apuntaba a `<tmp>/documentos`, `PythonPortableManager.uninstall_version("3.12")`
devolvía `True` («Python 3.12 desinstalado») y la carpeta del usuario
desaparecía con su contenido. Los cuatro casos de la fuga escritos en
`UnmanagedRecordTests` fallaban con el código anterior.

**Causa.** `_load_config()` cargaba cada entrada del JSON sin mirar la ruta y
`uninstall_version()` ejecutaba `remove_tree(install.path)`. `config.json` vive
en `data/`, se edita a mano y se copia entre equipos: una ruta absoluta de otra
máquina, una entrada obsoleta o un valor retocado dirigían un borrado recursivo
fuera de `python/`.

**Cambio.** `_is_managed_path()` exige que la ruta resuelta esté dentro de
`python_dir` y que no sea la propia raíz gestionada. `_load_config()` descarta
las entradas que no cumplen la condición (tampoco aparecen en la lista de
intérpretes) y `uninstall_version()` vuelve a comprobarlo antes de borrar: una
ruta inyectada en memoria se descarta del registro, se guarda y se avisa por
`status_message`. La desinstalación legítima no cambia.

**Pruebas.** `tests/test_python_portable_uninstall.py::UnmanagedRecordTests`
(5 casos); `tests/test_local_config_robustness.py::test_valid_installation_is_loaded`
pasa a usar una ruta dentro de `python/`, que es la que el gestor acepta. Suite
completa: 2904 pasan, 1 omitida, 90 subtests (674 s); `pyflakes` y `py_compile`
limpios.

**Cierre.** Publicado en `main` (ciclo 328, commit `05e6cc6`); el issue #153 se
cierra con la verificación. Queda en `docs/bugs_en_observacion.md` por ser una
pérdida de datos del usuario. No se prepara release: siguen abiertos #136 por
Q-046, #131/#134 y #133 sin evidencia, y Q-046/Q-047 sin respuesta.

## Ciclo 330 — Un intercambio fallido al instalar una app ya no borra la instalación (R-4b8e2f61)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados #86,
#87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan el perfilado en
el equipo del reporte. Q-046 y Q-047 siguen pendientes de la decisión del
propietario porque no cumplen las restricciones duras de la sección 21. La suite
de partida estaba en verde (2908 pasan, 1 omitida, 90 subtests). El ciclo audita
`lib/file_ops.py::replace_tree`, el intercambio de carpetas que usa el instalador
de apps.

**Reproducción.** `replace_tree(source, destino)` con un `os.replace` que falla
al intercambiar devolvía `False` y el destino ya no existía: la instalación
anterior se había borrado antes de intentar el intercambio. El caso del
renombrado fallido era peor: `remove_tree(destino)` se ejecutaba primero, así que
un fallo inmediato del intercambio dejaba la carpeta de apps sin la app.

**Causa.** El orden era `copiar a staging` → `remove_tree(destino)` →
`os.replace(staging, destino)`. El borrado previo es irreversible y abre una
ventana (bloqueo del destino, antivirus, permisos del padre, corte del proceso)
en la que no existe ninguna versión. El docstring prometía justo lo contrario:
«un fallo no deja la instalación anterior a medias».

**Cambio.** La instalación anterior se aparta con un **renombrado**
(`.<nombre>.pm-old-<token>`), se intercambia la copia y sólo entonces se borra el
respaldo. Si el intercambio falla, el respaldo vuelve a su sitio; si ni el
renombrado de vuelta funciona, el árbol anterior se conserva en el respaldo en
vez de perderse. `install_folder_to_apps()` no cambia.

**Pruebas.** `tests/test_file_ops_replace_tree.py` (6 casos): intercambio normal,
destino inexistente, fallo del intercambio (la instalación anterior sigue
completa y no quedan temporales), fallo al apartar el destino (no se toca nada),
último recurso (el árbol anterior queda en el respaldo) y origen inexistente. Los
dos casos de fallo dejan el destino borrado con el código anterior. Suite
completa: 2914 pasan, 1 omitida, 90 subtests; `pyflakes` y `py_compile` limpios.

**Cierre.** Publicado en `main` (ciclo 330); el issue #155 se cierra con la
verificación. Queda en `docs/bugs_en_observacion.md` por ser una pérdida de datos
del usuario. No se prepara release: siguen abiertos #136 por Q-046, #131/#134 y
#133 sin evidencia, y Q-046/Q-047 sin respuesta.

## Ciclo 332 — Un archivo que no es una app ya no vacía la instalación (R-6f8a3d15)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados #86,
#87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan el perfilado en
el equipo del reporte. Q-046 y Q-047 siguen pendientes de la decisión del
propietario porque no cumplen las restricciones duras de la sección 21. La suite
de partida estaba en verde (2919 pasan, 1 omitida, 90 subtests). El ciclo audita
`lib/coreUpdater/workers.py`, la ruta que usan la instalación silenciosa
(`updater.py --install`), la ventana gráfica y la página del gestor.

**Reproducción.** Instalar sobre una app existente un ZIP legible renombrado a
`.iflapp` (sólo un `readme.txt`) borraba `details.xml`, el lanzador y un
`notas.txt` del usuario en la raíz de la app, creaba `data/update-backup` y
devolvía `(True, "", destino)`. En un destino nuevo creaba una carpeta con el
archivo suelto y también devolvía éxito.

**Causa.** `IFLAPPInstallerWorker` extraía el paquete a un temporal y lo aplicaba
con `update_supervisor.apply_tree`, que elimina los archivos del destino ausentes
en el paquete. `extract_iflapp` y `safe_extract_zip` validan el contenedor y las
rutas, no que el contenido sea una aplicación, así que cualquier archivo legible
podía dirigir el borrado por diferencias.

**Cambio.** `looks_like_package()` exige al menos un archivo propio de una app
(`details.xml`, `version.res`, `autorun`, `autorun.bat`, `.storedetail`,
`updater.py` o `config/settings.json`). El worker valida el temporal **antes** de
crear el destino y, si no es un paquete, se niega con un motivo claro sin tocar
nada. Un paquete mínimo con `details.xml` sigue instalándose y una actualización
legítima sigue eliminando los obsoletos y conservando `data/`.

**Pruebas.** `tests/test_install_package_validation.py` (5 casos). Con el código
anterior fallan los dos del archivo ajeno: la instalación se vacía y la función
devuelve éxito. Suite completa: 2924 pasan, 1 omitida, 90 subtests; `pyflakes` y
`py_compile` limpios.

**Cierre.** Publicado en `main` (ciclo 332); el issue #157 se cierra con la
verificación. Queda en `docs/bugs_en_observacion.md` por ser una pérdida de datos
del usuario. No se prepara release: siguen abiertos #136 por Q-046, #131/#134 y
#133 sin evidencia, y Q-046/Q-047 sin respuesta.

## Ciclo 338 — Un icono que no es una imagen ya no se guarda como tal (R-3d7e5a94)

**Triaje.** Sin pull requests abiertos. El único reporte nuevo es el issue #159,
una auditoría del propio repositorio sobre `lib/project_icon.py`. Siguen
bloqueados #86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan
el perfilado en el equipo del reporte; Q-046 y Q-047 siguen sin respuesta en
`CONFIRM.MD`. La suite de partida estaba en verde (2966 pasan, 1 omitida, 90
subtests).

**Reproducción.** Con las funciones reales: `apply_project_icon` devolvía `True`
y escribía el texto o el SVG elegido como `app/app-icon.ico`;
`apply_project_logo` hacía lo mismo con `app/product_logo.png`; un `.png`
corrupto devolvía `False` pero dejaba `app/app-icon.png` con la basura, que en
Linux es el icono que prefiere `project_icon_path()`; MoonFix copiaba el icono
del actualizador con `shutil.copy`, así que un PNG quedaba como
`updater-icon.ico`.

**Causa.** `_write_png()` caía a `shutil.copyfile` cuando Pillow no podía abrir
el archivo y `apply_project_icon()` decidía por la extensión: todo sufijo fuera
de `IMAGE_SUFFIXES` se copiaba como ICO sin mirar la cabecera.

**Cambio.** Decisión por contenido (cabecera ICO o conversión con Pillow), nada
se escribe si el archivo no se puede abrir y todas las escrituras usan un
temporal con `os.replace`. Nuevo `apply_updater_icon()` para MoonFix y aviso
`tui.icon_not_applied` en el TUI.

**Pruebas.** `tests/test_project_icon.py` (9 casos nuevos fallan con el código
anterior), `tests/test_tui_create_flow.py` y `tests/test_moonfix_assets.py` con
imágenes reales. Suite completa: 2968 pasan, 1 omitida, 90 subtests; `pyflakes`
y `py_compile` limpios.

**Cierre.** Publicado en `main` (`6f94478`, ciclo 338); el issue #159 se cierra
con la verificación. No se prepara release: siguen abiertos #136 por Q-046,
#131/#134 y #133 sin evidencia, y Q-046/Q-047 sin respuesta.

## Ciclo 339 — El editor no anuncia dependencias resueltas cuando pip falla (R-7b5c9e21)

**Triaje.** Sin issues ni pull requests nuevos desde el issue #159 (ciclo 338).
Siguen bloqueados #86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134
esperan el perfilado en el equipo del reporte; Q-046 y Q-047 siguen sin
respuesta en `CONFIRM.MD`. El índice de `bugs.md` daba Q-014 por «aprobado,
pendiente de implementación», pero el propietario lo aplazó en el issue #97
(«no se implementa hasta que lo reactive»); se corrigió esa fila. La suite de
partida estaba en verde (2968 pasan, 1 omitida, 90 subtests). El ciclo audita
`lib/dependency_manager.py`, la ruta que usa «Verificar dependencias» del
editor.

**Reproducción.** Con el `DependencyChecker` real, un guion que importa un
módulo ausente y un intérprete cuyo `pip` rechaza todo, el resultado emitido era
`(True, "Instalados 0/1 paquetes")`: `pmCodeEditor._on_dependency_check_finished()`
escribía `[DEP] [OK] Instalados 0/1 paquetes` y ponía la etiqueta «Dependencias
OK». Al ejecutar, la app moría con `ModuleNotFoundError` y el usuario no tenía
pista de qué paquete faltaba. Una instalación parcial (`1/3`) también se
informaba como éxito.

**Causa.** `DependencyChecker.run()` emitía `finished.emit(True, …)` de forma
fija tras `_install_missing_packages()`; sólo se informaba de fallo si algo
lanzaba una excepción. El recuento de `missing_packages` frente a
`installed_packages` existía, pero no decidía el resultado.

**Cambio.** Nuevo `_install_outcome()`: el éxito exige que no quede ningún
paquete sin instalar y, cuando falta alguno, el mensaje nombra los paquetes de
PyPI que fallaron (`Instalados 1/2 paquetes; fallaron: beta_pkg`). El editor ya
escribía `[DEP] [ERR]` y «Dependencias pendientes» ante un resultado falso, así
que el aviso llega sin tocar la interfaz.

**Pruebas.** `tests/test_dependency_install_reporting.py` (5 casos: pip rechaza
todo, instalación parcial, instalación completa, dependencias ya presentes y
traducción del import al nombre de PyPI); los tres de fallo fallan con el código
anterior. El intérprete se sustituye por un doble porque es el límite con un
proceso externo (`pip`/red) y lo que se prueba es la agregación del resultado.
Suite completa: 2973 pasan, 1 omitida, 90 subtests; `pyflakes` y `py_compile`
limpios.

**Cierre.** Publicado en `main` (ciclo 339, issue #160). No requiere
observación: no toca datos del usuario y los casos nuevos fallan con el código
anterior. No se prepara release: siguen abiertos #136 por Q-046, #131/#134 y
#133 sin evidencia, #86/#87/#88 bloqueados, y Q-046/Q-047 sin respuesta.

## Ciclo 341 — MoonFix no guarda un splash ilegible y avisa de los recursos no aplicados (R-6f3d8a24)

**Triaje.** Sin issues nuevos de usuarios ni pull requests; siguen bloqueados
#86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan el
perfilado en el equipo del reporte; Q-046 y Q-047 siguen sin respuesta en
`CONFIRM.MD`. La suite de partida estaba en verde (2985 pasan, 1 omitida, 90
subtests). El ciclo audita `lib/moonFixWizard.py`, la restauración de recursos
del asistente.

**Reproducción.** Con el `MoonFixWizard` real, un proyecto canónico sin icono
ni splash y un archivo de texto en los campos `extra_icon` y `extra_splash`:
`apply_project_fixes(0)` devolvía `True` sin mostrar ningún diálogo,
`assets/splash.png` quedaba con `b"no soy una imagen"` y `app/app-icon.ico` no
se creaba, pero el usuario no recibía ninguna pista.

**Causa.** `_apply_project_fixes()` copiaba los splash con `shutil.copy`, sin
la validación por contenido que los iconos usan desde R-3d7e5a94/R-9c2f4a18, e
ignoraba el resultado booleano de `apply_project_icon()`, `apply_project_logo()`
y `apply_updater_icon()`.

**Cambio.** Nuevo `apply_project_splash()` en `lib/project_icon.py`: acepta un
PNG sólo si Pillow lo abre (`verify()`), convierte otras imágenes a PNG y
escribe con `_atomic_write`; rechaza un `filename` con separadores.
`_apply_project_fixes()` devuelve la lista de recursos no aplicados y
`apply_project_fixes()` los muestra en un aviso sin bloquear la reparación (los
campos `extra_*` son ocultos y no se pueden limpiar a mano). Nueva clave
`wizard.assets_not_applied` en los 14 idiomas.

**Pruebas.** `tests/test_moonfix_asset_validation.py` (6 casos: PNG válido
intacto, texto rechazado sin escribir, PNG truncado rechazado, JPG convertido a
PNG, traversal en `filename` y aviso con los dos recursos) y
`tests/test_moonfix_assets.py` con PNG reales en los splash. Suite completa:
2991 pasan, 1 omitida, 90 subtests; `pyflakes` y `py_compile` limpios.

**Cierre.** Publicado en `main` (ciclo 341, issue #162). No requiere
observación: no toca datos del usuario y los casos nuevos fallan con el código
anterior. No se prepara release: siguen abiertos #136 por Q-046, #131/#134 y
#133 sin evidencia, #86/#87/#88 bloqueados, y Q-046/Q-047 sin respuesta.

## Ciclo 343 — Un fallo temporal de GitHub no cierra la sesión guardada (R-5d8b3f17)

**Triaje.** Sin issues ni pull requests nuevos; siguen bloqueados #86, #87, #88
y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan el perfilado en el
equipo del reporte; Q-046 y Q-047 siguen sin respuesta en `CONFIRM.MD`. La
suite de partida estaba en verde (2993 pasan, 1 omitida, 90 subtests). El ciclo
audita `lib/github_identity.py` y la validación de la sesión en
`packagemaker.py`.

**Reproducción.** Con `ghp_valid` guardado en un `pm.data` temporal y el código
real, `PackageTodoGUI._on_session_validated()` ante un resultado de `403`
dejaba `github_identity.load_token() == ""`, borraba el perfil y llamaba a
`show_github_landing()`. Lo mismo ocurría con `429`, `500`, `502`, `503` y con
el HTML de un portal cautivo (respuesta 200 que no es JSON).

**Causa.** `_request()` lanzaba `GitHubIdentityError` para cualquier respuesta
de error, y los llamantes interpretaban esa clase como «token inválido»:
`_on_session_validated()` sólo respetaba `offline` y
`_resolve_landing_github(quiet=True)` borraba la identidad ante cualquier
error. La distinción «sin red» / «credencial mala» existía
(`GitHubOfflineError`), pero no cubría los rechazos temporales del servicio.

**Cambio.** `GitHubIdentityError` lleva `invalid_token` (falso por defecto;
sólo el `401` o una cabecera imposible lo marcan). Nuevo
`GitHubTransientError` (subclase, para no romper los `except` existentes) que
cubre `403`/`429`, `5xx` y respuestas que no son JSON. El hilo de validación
propaga `invalid_token` y la interfaz sólo borra la sesión cuando es verdadero;
el resto de fallos conserva la sesión cacheada.

**Pruebas.** `tests/test_github_identity.py` (6 casos nuevos y el del portal cautivo
actualizado) y `tests/test_session_validation_async.py` (3 casos nuevos); los 9
nuevos y el del portal cautivo fallan con el código anterior. Suite completa: 3002 pasan, 1 omitida, 90 subtests;
`pyflakes` y `py_compile` limpios.

**Cierre.** Publicado en `main` (`0794974`, ciclo 343); el issue #164 se cierra
con la verificación. No se prepara release: siguen abiertos #136 por Q-046,
#131/#134 y #133 sin evidencia, #86/#87/#88 bloqueados, y Q-046/Q-047 sin
respuesta.

## Ciclo 344 — El cuerpo del reporte no rompe la cerca y cabe en el límite de GitHub (R-2b4c8e61)

**Triaje.** Sin issues ni pull requests nuevos; siguen bloqueados #86, #87, #88
y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan el perfilado en el
equipo del reporte; Q-046 y Q-047 siguen sin respuesta en `CONFIRM.MD`. El
ciclo audita el camino con el que la aplicación publica sus propios reportes
(`lib/github_issue_reporter.py`), porque un fallo ahí silencia todos los
reportes futuros.

**Reproducción.** Con el código real:
`Report(description="d", attachments=[("log.txt", "```python\nprint(1)\n```")])`
→ `build_issue_body()` abría ```` ```txt ```` y la primera cerca del contenido
la cerraba; el resto del cuerpo se pintaba como Markdown (un
`<!-- openhands-reply -->` del log quedaba suelto como HTML). Y con cinco
adjuntos de 50 000 caracteres (el tope de `sanitize()` es 20 000 por texto) el
cuerpo medía más de 100 000: GitHub responde 422 «Body is too long» y el issue
no se publica nunca.

**Causa.** La cerca de los bloques (adjuntos y traza) era la constante
` ``` ` y no miraba el contenido; `build_issue_body()` no medía el cuerpo.
`sanitize()` recorta cada texto a 20 000, pero descripción, traza y cinco
adjuntos suman hasta 140 000, por encima del máximo de 65 536 de GitHub.

**Cambio.** `_fence_for()` devuelve una cerca más larga que cualquier tramo de
acentos graves del contenido (tope de 32). `_attachment_block()` recibe el
presupuesto que deja el resto del cuerpo y `build_issue_body()` calcula ese
espacio (`MAX_BODY_CHARS = 65536`) antes de añadir los adjuntos; lo que no cabe
se recorta con `… [contenido truncado]`. El pie del issue se conserva.

**Pruebas.** `tests/test_report_body_fences.py` (8 casos; 5 fallan con el
código anterior). `tests/test_report_extension.py` sigue pasando y la suite
completa da 3010 pasan, 1 omitida y 90 subtests; `pyflakes` y `py_compile`
limpios.

**Cierre.** Publicado en `main` (ciclo 344, issue #165, creado por la auditoría
del propio repositorio). No se prepara release: siguen abiertos #136 por Q-046,
#131/#134 y #133 sin evidencia, #86/#87/#88 bloqueados, y Q-046/Q-047 sin
respuesta.

## Ciclo 345 — Un PNG truncado ya no sustituye el logo del producto (R-6a7d2f41)

**Triaje.** Sin issues ni pull requests nuevos; siguen bloqueados #86, #87, #88
y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan el perfilado en el
equipo del reporte; Q-046 y Q-047 siguen sin respuesta en `CONFIRM.MD`. El
ciclo audita la aplicación de imágenes en `lib/project_icon.py`, donde el splash
ya tenía validación de contenido pero el logo del producto no.

**Reproducción.** Con el código real y un proyecto con
`app/product_logo.png` ya escrito:
`apply_project_logo(proyecto, "logo.png")` con
`logo.png = PNG_MAGIC + b"cuerpo truncado"` devolvía `True` y dejaba
`product_logo.png` con esos bytes ilegibles. Sin logo previo, el archivo se
creaba igualmente.

**Causa.** `apply_project_logo()` usaba `is_png_bytes()`, que sólo compara los
ocho bytes mágicos. `apply_project_splash()` ya usaba `_verified_png_bytes()`
para el mismo problema (R-6f3d8a24), pero el logo se quedó con la comprobación
superficial.

**Cambio.** `apply_project_logo()` pasa los bytes por `_verified_png_bytes()`:
un PNG se abre y se verifica con Pillow; cualquier otra imagen se convierte a
PNG real; si no se puede abrir no se escribe nada. La escritura sigue siendo
atómica.

**Pruebas.** `tests/test_project_icon.py` gana
`test_truncated_png_with_magic_is_not_written_as_logo` y
`test_truncated_png_does_not_replace_the_existing_logo`; con el código anterior
el primero devuelve `True` y el segundo pisa el logo existente. Suite completa
(3012 pasan, 1 omitida, 90 subtests) y `pyflakes`/`py_compile` limpios.

**Cierre.** Publicado en `main` (ciclo 345, issue #166, creado por la auditoría
del propio repositorio). No se prepara release: siguen abiertos #136 por Q-046,
#131/#134 y #133 sin evidencia, #86/#87/#88 bloqueados, y Q-046/Q-047 sin
respuesta.

## Ciclo 346 — Los envoltorios de `--mexf-wrappers` arrancan fuera del árbol de PackageMaker (R-2f5b8d71)

**Triaje.** Sin issues ni pull requests nuevos; siguen bloqueados #86, #87, #88
y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan el perfilado en el
equipo del reporte; Q-046 y Q-047 siguen sin respuesta en `CONFIRM.MD`. El
ciclo audita la compilación `.mexf` (`lib/mexf_compiler.py`), en concreto los
envoltorios que entrega `--mexf-wrappers` junto al `.asksome`.

**Reproducción.** `python packagemaker.py --compile-mexf proyecto --mexf-wrappers`
genera `demo.check-syntax.py` y `demo.check-env.py`. Ejecutados en la carpeta de
salida con `PYTHONPATH` limpio:

    env -u PYTHONPATH python demo.check-syntax.py
    ModuleNotFoundError: No module named 'lib'

Lo mismo ocurría desde la raíz del repositorio: al ser un guion, Python sólo
añade su propia carpeta a `sys.path`, no el directorio de trabajo.

**Causa.** Ambos envoltorios hacían
`from lib.blindcubeEngine.asksome_format import verify_asksome`. El artefacto se
escribe en la carpeta que elija el usuario, así que `lib` sólo está disponible
si el `.asksome` cae dentro de PackageMaker o si se exporta `PYTHONPATH`. La
prueba existente `test_syntax_wrapper_runs_against_valid_artifact` lo ocultaba
porque añadía la raíz del repositorio al `PYTHONPATH`.

**Cambio.** La verificación de cabecera, digest y firma se incrusta en los dos
envoltorios con la biblioteca estándar (`hashlib`, `hmac`, `json`): magic
`ASKSOME1\0`, longitud de cabecera, JSON del objeto, SHA-256 del payload y
HMAC-SHA256 con la misma clave y el mismo JSON canónico que
`asksome_format.py`. Un artefacto ausente, truncado o manipulado se informa con
`[syntax] invalid artifact: …` o `[env] invalid artifact: …` y código 1.

**Pruebas.** `tests/test_mexf_asksome.py`: el caso existente se ejecuta sin
`PYTHONPATH` y desde otra carpeta; se añaden
`test_env_wrapper_runs_next_to_the_artifact_without_package_maker`,
`test_wrappers_are_self_contained` y `test_wrappers_reject_a_tampered_artifact`.
Los cuatro fallan con el código anterior. Suite completa (3015 pasan, 1 omitida,
90 subtests) y `pyflakes`/`py_compile` limpios.

**Cierre.** Publicado en `main` (ciclo 346, issue #167, creado por la auditoría
del propio repositorio). No se prepara release: siguen abiertos #136 por Q-046,
#131/#134 y #133 sin evidencia, #86/#87/#88 bloqueados, y Q-046/Q-047 sin
respuesta.

## Ciclo 347 — MoonFix acepta `app/app-icon.png` en el diagnóstico (R-5b9c3e74, issue #168)

**Síntoma.** `project_diagnostics.check_project_issues()` devolvía
`missing_icon` en un proyecto sano con icono PNG, así que MoonFix ofrecía
reparar un proyecto que no estaba dañado.

**Causa.** El diagnóstico sólo miraba `app/app-icon.ico`, mientras el asistente,
`platform_detect` y `linux_icon_handler` ya aceptaban el PNG (mismo patrón que
R-9c2f4a18).

**Cambio.** `lib.project_icon.find_project_icon()` centraliza los nombres
válidos (`PROJECT_ICON_NAMES`, ICO y luego PNG) y exige que sea un archivo;
`project_diagnostics` y `moonFixWizard.project_icon_path()` lo usan.

**Pruebas.** `tests/test_project_diagnostics.py` y
`tests/test_project_icon.py::FindProjectIconTests`. Suite completa (3020 pasan,
1 omitida, 90 subtests) y `pyflakes`/`py_compile` limpios.

**Cierre.** Publicado en `main` (issue #168, auditoría del repositorio) y en
observación.

## Ciclo 348 — La conversación de AIDE que se envía ya tiene tope (R-7f2a9c41, issue #169)

**Síntoma.** Cada consulta a AIDE viajaba con toda la conversación de la
sesión. 300 turnos de 1000/2000 caracteres producían un prompt de 913 715
caracteres (~228 000 tokens) y 602 mensajes para el camino de OpenAI; un
historial guardado al máximo (50 turnos × 8000 caracteres por campo) llegaba a
800 000 caracteres.

**Causa.** `aide_history` recorta lo que se guarda, pero `AidePage.history`
crece sin tope durante la sesión y `aide_backend.build_history_block()` /
`build_messages()` metían todos los turnos en la petición: no había presupuesto
de tamaño, sólo de tiempo.

**Cambio.** `aide_backend.trim_history()` (`MAX_HISTORY_TURNS = 20`,
`MAX_HISTORY_CHARS = 24 000`) conserva siempre el turno más nuevo, añade los
anteriores mientras quepan y descarta entradas mal formadas. Se aplica en los
dos caminos (Copilot aplanado y OpenAI con roles).

**Pruebas.** `tests/test_aide_backend.py::HistoryBudgetTest` (5 casos); los dos
que miden el prompt fallan con el código anterior por tamaño y los tres de
`trim_history` porque el ayudante no existía.

**Cierre.** Publicado en `main` (issue #169, auditoría del repositorio) y en
observación. El issue #88 sigue abierto.

## Ciclo 350 — Credenciales sin nombre de clave y la forma documentada del CLI (R-3a9f6d21 y R-4b7e2a93, issues #170 y #171)

**Síntoma.** Dos hallazgos de auditoría sin reporte de usuario previo. (1) El
saneador que comparten los reportes, la telemetría y el contexto de AIDE
publicaba intactas cinco credenciales: token de bot de Telegram, URL de webhook
de Discord, clave de SendGrid, token de DigitalOcean y token OAuth de Google.
(2) El README y tres skills documentan `--inspect-json` / `--verify-json`
seguidos de la ruta del paquete; esa forma abortaba con
`argument command: invalid choice` y código 2, porque los flags eran
`store_true` y la ruta caía en el subcomando posicional.

**Causa.** (1) `_BARE_TOKEN_RE` enumeraba sólo los prefijos ya conocidos; el
token de Telegram y el webhook de Discord no llevan prefijo alfabético y los
otros tres prefijos no estaban en la lista. (2) Los dos flags JSON se
declararon como modificadores sin valor, así que no podían llevar la ruta que
la documentación les pone detrás.

**Cambio.** (1) Los cinco formatos entran en `_BARE_TOKEN_RE` con la misma
frontera de palabra. (2) `--inspect-json` y `--verify-json` pasan a `nargs="?"`
con `const=True`; `get_action()` toma la ruta del propio flag y `PATH_MODIFIERS`
evita tratarlo como modificador huérfano. El ejemplo de `--inspect-extract` se
corrige en el README y en la skill del CLI.

**Pruebas.**
`tests/test_error_reporter.py::test_sanitize_redacts_tokens_whose_format_has_no_key_name`
(los cinco quedan en `<redacted>`; falla con el código anterior) y
`::test_sanitize_preserves_identifiers_that_only_look_like_tokens`;
`tests/test_cli_verify.py::VerifyDispatchTests::test_verify_json_accepts_the_package_path_as_documented`
y `::test_inspect_json_accepts_the_package_path_as_documented`. Verificado con
el paquete real: `--verify-json <archivo>` devuelve el JSON completo,
`--inspect-extract <dir> --inspect <archivo>` exporta icono y detalles y
`--verify-json` suelto sigue avisando de que necesita `--verify`.

**Cierre.** Publicado en `main` (issues #170 y #171, auditoría del repositorio)
y en observación.

## Ciclo 351 — El entorno aislado lee el `requirements.txt` como lo lee `pip` (R-9a4c7b28, issue #172)

**Síntoma.** Auditoría de las dependencias del build, sin reporte de usuario
previo. El entorno aislado (Q-019) instala las dependencias del proyecto con
`pip install <líneas del requirements.txt>`. Un comentario al final de la línea
(`PyQt6==6.7.0  # ventana`) hacía abortar ese `pip install` con
`ERROR: Invalid requirement`; una línea `-r requirements-dev.txt` o `-e .`
buscaba el archivo desde la carpeta de PackageMaker. El build no fallaba:
avisaba `[WARN] Entorno aislado no disponible` y compilaba con el backend
embebido, sin las dependencias del proyecto y sin volver a preparar el entorno
en los builds siguientes. `PyQt6~=6.5`, `PyQt6[Qt6]` y
`PyQt6; python_version >= "3.10"` tampoco se reconocían como PyQt6, así que se
perdía el plugin de Qt de Nuitka.

**Causa.** `pip` sólo aplica las reglas de comentarios y de `-r`/`-e` cuando lee
el archivo con `-r`; aquí el archivo se partía por líneas y cada línea viajaba
como argumento suelto. `build_sandbox.project_requirements()` conservaba
comentarios y opciones; `engine_core.load_requirements()` (que usa el entorno de
los motores con el `requirements.txt` del proyecto) descartaba las opciones pero
no los comentarios. `_venv_has_pyqt6()` deducía el nombre cortando por
`=`/`>`/`<`.

**Cambio.** Nuevo `lib/requirement_lines.py`: `strip_comment()` aplica las
reglas de `pip` (`#` abre la línea o va tras un espacio, de modo que
`...whl#sha256=…` se conserva; `\#` escapa), `requirement_name()` extrae el
nombre del paquete y `requirement_lines()` quita los comentarios, parte cada
opción en sus argumentos, resuelve las rutas locales de `-r/--requirement`,
`-c/--constraint`, `-e/--editable` y `-f/--find-links` contra la carpeta del
propio archivo y descarta las opciones cuando el llamador no las admite. Lo usan
`build_sandbox.project_requirements()` (con opciones), `engine_core.load_requirements()`
(sin opciones) y `dependency_manager.requirement_name()`, que deja una sola
implementación del nombre. `_venv_has_pyqt6()` pasa a usar ese nombre. No cambia
el motor, el formato `.iflapp`, la API pública, la ley de nombres ni el método
de compilación.

**Pruebas.** `tests/test_requirement_lines.py` (9 casos: comentarios en línea,
fragmentos de URL, `\#`, opciones con y sin valor, rutas relativas, absolutas y
de VCS) y `tests/test_build_sandbox.py::test_project_requirements_cleans_inline_comments`,
`::test_project_requirements_resolves_option_paths_against_the_project`,
`::test_prepare_installs_requirements_with_inline_comments` y
`tests/test_engine_isolation.py::test_project_requirements_with_inline_comments_reach_pip_clean`;
los cuatro últimos fallan con el código anterior. Reproducido antes del arreglo
con `pip install --dry-run "requests==2.31  # comentario"` (Invalid requirement)
y con `project_requirements()`/`load_requirements()` devolviendo la línea con su
comentario. Suite completa en verde (3032 pasan, 1 omitida, 90 subtests) y
`pyflakes`/`py_compile` limpios.

**Cierre.** Publicado en `main` (issue #172, auditoría del repositorio) y en
observación.

## Ciclo 352 — El entorno aislado entiende las continuaciones y las opciones agrupadas (R-2a7f5c93, issue #173)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. `bugs.md` sólo tenía
las tres entradas bloqueadas por el propietario (R-7e3a1b95, R-9e4b1d72 y
R-4d9e2a71); `CONFIRM.MD` no tenía respuestas nuevas que aplicar. La suite de
partida estaba en verde (3045 pasan, 1 omitida, 90 subtests). Como no había nada
reportado, el ciclo fue de auditoría: se recorrieron el CLI documentado
(`--app-version`, `--list-*`, `--inspect`, `--inspect-json`, `--inspect-extract`,
`--verify`, `--verify-json`), la creación de un proyecto con `create`, la
compilación con `compile` y con `--buildthis --compiler zipapp`, y la limpieza de
artefactos del build; todo funcionó. El fallo apareció al cotejar
`lib/requirement_lines.py` con las reglas reales de `pip`.

**Reproducción.** Con el paquete real:

- `requirement_lines("-r base.txt -c constraints.txt", allow_options=True)`
  devolvía `['-r', '<carpeta>/base.txt -c constraints.txt']` y
  `pip install --dry-run --no-index -r "<carpeta>/base.txt -c constraints.txt"`
  respondía `ERROR: Could not open requirements file: [Errno 2] No such file or
  directory`.
- `requirement_lines("requests==2.31.0 \\\n", ...)` devolvía
  `['requests==2.31.0 \\']` y `pip install` respondía
  `ERROR: Invalid requirement: 'requests==2.31.0 \'`.
- `requirement_lines('--find-links "./mis wheels"', ...)` resolvía la ruta con
  las comillas dentro (`<carpeta>/"./mis wheels"`).

**Causa.** `requirement_lines()` partía el archivo por líneas físicas y cada
línea de opciones por el primer espacio. `pip` lee el archivo con `-r` de otra
forma: `join_lines()` une la línea que acaba en `\` con la siguiente (salvo los
comentarios) y `break_args_options()`/`shlex` separan cada opción con su valor.
Como el entorno aislado recibe la lista ya troceada, `pip` no podía aplicar esas
reglas y abortaba; el build sólo avisaba `Entorno aislado no disponible` y
seguía con el backend embebido y sin las dependencias del proyecto, el mismo
síntoma silencioso de R-9a4c7b28.

**Solución.** `join_continuations()` reproduce `join_lines()` de `pip` (una
línea que acaba en `\` continúa en la siguiente; un comentario o una línea vacía
no arrastra a la de después y, al unirse, se le antepone un espacio para que
siga siendo comentario). `_split_options()` devuelve una lista `[nombre, valor]`
por opción usando una expresión regular que localiza el comienzo de cada opción,
quita un `=` pegado, descompone las formas cortas pegadas (`-rbase.txt`) y
recorta las comillas del valor sin tratar la barra invertida como escape (una
ruta `wheels\win64` se conserva). Con una sola opción por línea se sigue usando
`_split_option()`, así que el comportamiento anterior no cambia. Sólo se toca
`lib/requirement_lines.py`: no cambia el motor, el formato `.iflapp`, la API
pública, la ley de nombres ni el método de compilación.

**Pruebas.** `tests/test_requirement_lines.py` (7 casos nuevos: opciones
agrupadas, opciones sin valor, línea continuada de opciones, línea continuada de
requisito, comentario que acaba en `\`, valor entre comillas con espacios y
barras invertidas que no son escapes) y
`tests/test_build_sandbox.py::test_project_requirements_splits_several_options_on_one_line`,
`::test_project_requirements_joins_continued_lines`; cuatro de los siete casos
nuevos y los dos del sandbox fallan con el código anterior (los otros tres fijan
comportamiento que ya era correcto). Suite completa en verde (3054 pasan, 1
omitida, 90 subtests) y `pyflakes`/`py_compile` limpios.

**Cierre.** Publicado en `main` (issue #173, auditoría del repositorio) y en
observación en `docs/bugs_en_observacion.md`.

## Ciclo 353 — Elegir un icono ICO refresca el `app-icon.png` en Linux (R-7c1e5b42, issue #174)

**Triaje.** Sin reportes nuevos ni pull requests abiertos; `CONFIRM.MD` no tenía
respuestas nuevas que aplicar (Q-046 y Q-047 siguen pendientes). `bugs.md` sólo
tenía las entradas bloqueadas por el propietario y las dos mejoras de arranque
que esperan el perfilado en su equipo. La suite de partida estaba en verde (3054
pasan, 1 omitida, 90 subtests). El ciclo fue de auditoría: se recorrieron los
comandos headless del CLI (`--list-compilers`, `--list-hardening`,
`--list-engines`, `--list-addons`, `--list-fonts`, `--version`), todos correctos,
y se revisó `lib/project_icon.py`, reescrito en los ciclos 338–347.

**Reproducción.** Con imágenes reales de Pillow:

1. Proyecto con `app/app-icon.png` rojo 32×32 y `app/app-icon.ico` rojo 32×32.
2. `apply_project_icon(proyecto, "azul.ico")` con un ICO azul 64×64.
3. `apply_project_icon()` devuelve `True` y el `.ico` es azul, pero
   `app/app-icon.png` sigue rojo 32×32. `platform_detect._icon_path()` devuelve
   el PNG, así que el icono elegido no se pinta.

**Causa.** La regeneración del PNG en Linux estaba condicionada a
`if not is_png_file(png)`. Cubría el PNG roto de R-9c2f4a18, pero no el PNG
válido y obsoleto: un proyecto que ya tenía `app-icon.png` (MoonFix aplicado
antes con un PNG o un logo, proyecto creado en Windows y retomado en Linux)
conservaba el icono anterior. En Linux el PNG gana sobre el `.ico` en
`platform_detect` y en `linux_icon_handler.get_linux_icon_path()`.

**Solución.** `apply_project_icon()` recuerda si acaba de escribir un PNG nuevo
(rama de imagen no ICO) y, si no, en Linux convierte el `.ico` recién escrito con
`convert_ico_to_png()`, sin mirar cómo era el PNG anterior. La conversión es la
misma, así que tampoco deja bytes de ICO con nombre `.png` (R-9c2f4a18); si
falla, el PNG válido que había se conserva. Sólo se toca `lib/project_icon.py`:
no cambia el motor, el formato `.iflapp`, la API pública, la ley de nombres ni el
método de compilación.

**Pruebas.** `tests/test_linux_icon_png_conversion.py::test_apply_project_icon_refreshes_a_valid_but_stale_png`
(PNG rojo 32×32 + ICO azul 64×64: tras aplicar el ICO, el PNG es un PNG real y
su píxel es azul). Falla con el código anterior (`assert (0 > 200)`) y pasa con
la corrección. Suite completa en verde (3055 pasan, 1 omitida, 90 subtests) y
`pyflakes`/`py_compile` limpios.

**Cierre.** Publicado en `main` (issue #174) y en observación en
`docs/bugs_en_observacion.md`.


## Ciclo 355 — `requirements.txt` con `--hash` en el entorno aislado (R-5c7e2b94, issue #176)

**Síntoma.** Un proyecto cuyo `requirements.txt` lleva opciones por requisito
(el `--hash=sha256:…` de `pip-compile --generate-hashes` y de
`pip download --require-hashes`) compilaba con el backend embebido y sin las
dependencias del proyecto: `[WARN] Entorno aislado no disponible (pip install
falló: ERROR: Invalid requirement: 'six==1.16.0     --hash=sha256:…')`.

**Causa.** `requirement_lines()` unía las continuaciones como `pip` y devolvía
la línea lógica entera como un solo argumento. `pip` sólo entiende `--hash` al
leer un archivo de requisitos; en la línea de órdenes responde `Invalid
requirement` y, como argumento suelto, `no such option: --hash`.

**Solución.** `split_requirement_options()` (regla `break_args_options` de
`pip`) y `has_requirement_options()` en `lib/requirement_lines.py`;
`requirement_lines()` descarta las opciones por requisito para conservar un
requisito válido y su nombre de paquete. `project_requirements_file()` devuelve
el archivo cuando lleva esas opciones, `SandboxPlan.requirements_file` lo expone
y `BuildSandbox._install_steps()` instala con `-r` en una orden y los paquetes
del backend en otra: el modo de huellas obligatorias que activa el archivo exige
que todos los requisitos lleven versión fijada y, en la misma orden, `pip`
abortaba con `In --require-hashes mode, all requirements must have their
versions pinned with ==`. El marcador `installed.json` guarda la huella SHA-256
del archivo para que un cambio vuelva a instalar.

**Pruebas.** Nueve casos en `tests/test_requirement_lines.py` (incluido el `pip`
real con `--no-index`) y `tests/test_build_sandbox.py`. Suite completa (3075
pasan, 1 omitida, 90 subtests) y `pyflakes`/`py_compile` limpios. Build real de
PyInstaller en entorno aislado con un `requirements.txt` de
`pip-compile --generate-hashes`: instala `six` con su huella y el backend en su
orden aparte, y el `.iflapp` se verifica en sandbox; con el código anterior el
mismo build avisaba «Entorno aislado no disponible».

**Cierre.** Publicado en `main` (commit `d3d6c10`) y en observación en
`docs/bugs_en_observacion.md`.


## Ciclo 359 — URIs `file://` del generador de miniaturas y `Exec=` del shell `.mexf` (R-5d9b3e71 y R-1f7c4a28, issues #180 y #181)

**Síntoma.** (1) Ningún `.iflapp`/`.asksome` mostraba la vista previa de su
icono en el escritorio tras `--install-shell-integration` o
`--install-mexf-shell`, aunque el `.thumbnailer` estuviera registrado. (2) Un
`.mexf` con el ejecutable entrecomillado generaba un `.desktop` cuyo `Exec=`
apuntaba a `demo.exe` (inexistente en freedesktop) y dejaba `%f` dentro de un
argumento entrecomillado.

**Causa.** (1) El protocolo de miniaturas pasa `%i`/`%o` como URIs y
`_thumbnail_main()` las trataba como rutas: `Path("file:///…").is_file()` es
falso, `detect_kind()` devolvía `unknown` y el proceso salía con 1. (2)
`_WINDOWS_EXE_RE` estaba anclada al principio de la línea y no reconocía el
ejecutable entre comillas; el marcador `%1` se sustituía sobre el texto completo
y conservaba las comillas del `.mexf`.

**Solución.** `lib/native_shell.py`: `_local_path()` traduce las URIs `file://`
(con `unquote`) y rechaza las remotas; `_thumbnail_main()` la usa para entrada y
salida. `lib/mexf_shell.py`: `_exec_argv()` divide el comando, `_exec_argument()`
emite `%f` como argumento propio y entrecomilla/escapa los caracteres
reservados, y el `.exe` se quita del primer argumento aunque vaya entrecomillado.

**Pruebas.** `tests/test_native_shell.py` (2 casos nuevos) y
`tests/test_mexf_shell.py` (2 casos nuevos y la expectativa de `%f` suelto);
las cuatro pruebas nuevas fallan con el código anterior. Suite completa (3088
pasan, 1 omitida, 90 subtests) y `pyflakes`/`py_compile` limpios.

**Cierre.** Publicado en `main` (commits `b1c53b1` y `9224c40`) y en
observación en `docs/bugs_en_observacion.md`.



## Ciclo 361 — `data/pm.data` con BOM o en UTF-16 se descartaba (R-6e4c1a92, issue #183)

**Triaje.** Sin reportes nuevos ni pull requests abiertos desde el ciclo 360;
`CONFIRM.MD` sin respuestas nuevas (Q-046, Q-047 y Q-048 siguen pendientes) y
`bugs.md` sólo con las entradas bloqueadas por el propietario y las dos mejoras
de arranque que esperan el perfilado en su equipo. La suite de partida estaba en
verde. El ciclo fue de auditoría: se recorrieron la lectura de preferencias
(`lib/pm_data.py`), las operaciones de fichero (`lib/file_ops.py`), la cola de
reportes (`lib/report_queue.py`), el instalador de `.asksome`
(`lib/blindcubeEngine/asksome_installer.py`) y el motor de addons
(`lib/addons_engine.py`), además de comprobar que todos los QSS de
`source/qss` se renderizan sin marcadores `__NOMBRE__` sueltos.

**Reproducción.** Con el paquete real:

1. `data/pm.data` con `user.language = "en"`, `user.base_dir =
   "/home/ana/proyectos"` y `user.github_token`, guardado con
   `encoding="utf-8-sig"` (Bloc de notas: «UTF-8 con BOM»).
2. `PMDataStore(path)` devuelve `language = "es"`, `base_dir = ""` y
   `github_token = None`.
3. `store.save()` deja el archivo con los valores por defecto: la configuración
   del usuario desaparece del disco.

Con `encoding="utf-16"` («Unicode») el resultado es el mismo, y un
`config/settings.json` legado con BOM no se importa nunca.

**Causa.** `PMDataStore.load()` y `load_merged_app_config()` leían con
`open(..., encoding="utf-8")`. `json.load` responde `Unexpected UTF-8 BOM
(decode using utf-8-sig)` ante el BOM y lanza `UnicodeDecodeError` ante UTF-16;
el `except` lo convertía en `data = {}`, `_ensure_structure()` rellenaba con
`DEFAULT_USER` y el siguiente `save()` sobrescribía el archivo del usuario. Es
la misma clase de fallo que R-4f8c2e91 (ciclo 354, `requirements.txt`) y
R-4d7b1a96 (ciclo 360, `.env`).

**Solución.** `_read_json_file()` lee los bytes y los decodifica con
`decode_requirements_bytes()`, que deduce la codificación del contenido (BOM de
UTF-8/UTF-16/UTF-32, UTF-16 sin BOM por el patrón de NUL y la codificación del
sistema como respaldo). `load()` y la migración del archivo legado usan ese
lector. Sólo se toca `lib/pm_data.py`: no cambia el motor, el formato
`.iflapp`, la API pública, la ley de nombres ni el método de compilación.

**Pruebas.** `tests/test_pm_data_encoding.py` (4 casos: UTF-8 con BOM, UTF-16,
guardado posterior a la lectura sin reinicio y migración del `settings.json`
legado con BOM); los cuatro fallan con el código anterior. Las pruebas
existentes de la migración, la corrupción del archivo y las rutas siguen
pasando.

**Cierre.** Publicado en `main` (commit `da71477`, issue #183, auditoría del
repositorio) y en observación en `docs/bugs_en_observacion.md`.


## Ciclo 362 — La vista previa del instalador `.mexf` no mostraba los metadatos (R-2e9a7c41, issue #184)

**Triaje.** Sin reportes nuevos ni pull requests abiertos desde el ciclo 361;
`CONFIRM.MD` sin respuestas nuevas (Q-046, Q-047 y Q-048 siguen pendientes) y
`bugs.md` sólo con las entradas bloqueadas por el propietario y las dos mejoras
de arranque que esperan el perfilado en su equipo. La suite de partida estaba en
verde. El ciclo fue de auditoría de los lectores de archivos: se comparó cada
lector de un archivo editable por el usuario con el formato real que escribe la
aplicación.

**Reproducción.** Con el repositorio real:

1. `packagemaker._mexf_preview_metadata(Path("example.mexf"))` devuelve `None`.
2. Un `.mexf` YAML v1 (`format: mexf`, `version: 1`, `metadata.name/version/
   description`) devuelve `None`, igual que uno guardado con BOM.
3. El diálogo de instalación de extensiones (`--install-mexf`) sólo mostraba el
   nombre del archivo: sin nombre, versión ni descripción.

**Causa.** `_mexf_preview_metadata()` leía con `open(..., encoding="utf-8")` y
`json.load()`, y buscaba `name`/`version`/`description` en la raíz del objeto. El
formato canónico de `.mexf` es el YAML v1 con esos datos dentro de `metadata`,
así que `json.load` lanzaba `JSONDecodeError` y la función devolvía `None`. El
resto de la aplicación ya usa `lib/mexf_parser.parse_mexf()`; la vista previa era
el único lector que seguía en JSON plano.

**Solución.** `_mexf_preview_metadata()` lee el texto con `utf-8-sig` y acepta el
YAML v1 (bloque `metadata`) y el JSON histórico (claves en la raíz). No usa
`parse_mexf()` a propósito: su validación estricta escondería el nombre de un
documento con un error en otra sección, y la instalación ya lo valida. En un
documento YAML la `version` de la raíz es la del formato, así que no se toma como
versión de la aplicación. Sólo se toca `packagemaker.py`: no cambia el motor, el
formato `.mexf`/`.iflapp`, la API pública, la ley de nombres ni el método de
compilación.

**Pruebas.** `tests/test_mexf_preview_metadata.py` (7 funciones, 9 casos: YAML
v1, YAML con BOM, JSON con BOM, `example.mexf` del repositorio, claves en la
raíz, campos incompletos y documentos sin metadatos); cinco fallan con el código
anterior. Suite completa: 3102 pasan, 1 omitida, 90 subtests; `pyflakes` y
`py_compile` limpios.

**Cierre.** Publicado en `main` (ciclo 362, issue #184, auditoría del
repositorio) y en observación en `docs/bugs_en_observacion.md`.

## Ciclo 368 — Un `.gitignore` con BOM o en UTF-16 dejaba el paquete con lo excluido (R-9a7d3e61, issue #190)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados
#86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan perfilado
en el equipo del reporte. Q-046, Q-047 y Q-048 siguen pendientes porque no
cumplen las restricciones duras de la sección 21. La suite de partida estaba en
verde.

**Reproducción.** Un proyecto con `secrets/token.txt` y un `.gitignore` con
`secrets/` guardado como «UTF-8 con BOM» o como «Unicode» (UTF-16) compilaba
sin error y el paquete se llevaba `secrets/`. Reproducido con dos casos reales
en `_copy_package_files` antes de tocar el código.

**Causa.** `FlangCompiler._read_gitignore_lines()` abría el archivo con
`read_text(encoding="utf-8")`. En UTF-16 lanzaba `UnicodeDecodeError` —que no
es `OSError`— y el `except` devolvía una lista vacía de patrones; en UTF-8 con
BOM el `\ufeff` quedaba dentro del primer patrón y ya no casaba. Los
`.gitignore` anidados pasan por la misma función.

**Solución.** El lector usa `lib.file_ops.read_text_tolerant()`, que deduce la
codificación por el BOM y por el patrón de NUL, como el resto de archivos que
el usuario puede editar. No cambia la semántica de los patrones, el motor ni el
formato del paquete.

**Pruebas.**
`tests/test_package_gitignore_paths.py::test_gitignore_saved_with_bom_or_utf16_still_excludes`
(2 casos con `.gitignore` raíz y anidado; ambos fallan con el código anterior).
Suite completa: 3155 pasan, 1 omitida, 90 subtests; `pyflakes` y `py_compile`
limpios.

**Cierre.** Publicado en `main` (ciclo 368, issue #190, auditoría del
repositorio) y en observación en `docs/bugs_en_observacion.md`.

## Ciclo 370 — `config/settings.json` del proyecto con BOM o en UTF-16 (R-4a8d2e93, issue #192)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados
#86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan perfilado
en el equipo del reporte. Q-046, Q-047 y Q-048 siguen pendientes porque no
cumplen las restricciones duras de la sección 21. La suite de partida estaba en
verde.

**Reproducción.** Un proyecto con `config/settings.json` que declara
`build.scripts` y una clave propia, guardado como «Unicode» (UTF-16): el build
se detenía con `'utf-8' codec can't decode byte 0xff`, `find_scripts()` devolvía
todos los `.py` de la raíz, MoonFix lo marcaba como ilegible y
`_persist_env_payload()` dejaba el archivo en `{"environment": …}`. Los cuatro
síntomas reproducidos antes de tocar el código.

**Causa.** Los cuatro lectores usaban `read_text(encoding="utf-8-sig")`, que
acepta el BOM pero no UTF-16: `FlangCompiler._load_scripts_to_compile()` y
`BuildThread._persist_env_payload()` (`lib/blindcubeEngine/BuildThread.py`),
`_declared_scripts()` (`lib/iflapp_ide.py`) y `_json_object_readable()`
(`lib/makeselfEngine/templates.py`).

**Solución.** Los cuatro leen con `lib.file_ops.read_json_tolerant()`.
`_persist_env_payload()` ya no sobrescribe un archivo que no puede leer: avisa y
lo conserva. No cambia el motor, el formato del paquete ni la ley de nombres.

**Pruebas.** `tests/test_project_settings_encoding.py` (10 casos; los cinco de
UTF-16 y el del archivo ilegible fallan con el código anterior). Suite completa
en verde; `pyflakes` y `py_compile` limpios.

**Cierre.** Publicado en `main` (ciclo 370, issue #192, auditoría del
repositorio) y en observación en `docs/bugs_en_observacion.md`.

## Ciclo 371 — `.ipm-assetpck` de MoonFix con `metadata.json` en UTF-16 o con BOM (R-2b7e4c18, issue #193)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados
#86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan perfilado
en el equipo del reporte. Q-046, Q-047 y Q-048 siguen pendientes porque no
cumplen las restricciones duras de la sección 21. La suite de partida estaba en
verde (3170 pasan, 1 omitida, 90 subtests).

**Reproducción.** Un `.ipm-assetpck` con `metadata.json`, `splash.png` y
`logo.png`, con el JSON guardado como «UTF-8 con BOM» y como «Unicode»
(UTF-16): MoonFix mostraba «Error de Pack» con `Unexpected UTF-8 BOM (decode
using utf-8-sig)` o `'utf-8' codec can't decode byte 0xff in position 0` y no
rellenaba ningún campo. Los dos modos reproducidos antes de tocar el código.

**Causa.** `MoonFixWizard.process_ipm_assetpck()` (`lib/moonFixWizard.py`) abría
el `metadata.json` extraído con `open(..., encoding="utf-8")`. El
`JSONDecodeError` del BOM y el `UnicodeDecodeError` de UTF-16 (que es
`ValueError`, no `OSError`) caían en el `except Exception` que muestra el
diálogo de error.

**Solución.** Se lee con `lib.file_ops.read_json_tolerant()`, como el resto de
archivos que llegan del usuario. Un pack realmente corrupto sigue avisando. Se
retiró el import de `json`, que quedaba sin uso. No cambia el motor, el formato
del paquete ni la ley de nombres.

**Pruebas.** `tests/test_moonfix_assets.py::test_asset_pack_reads_metadata_with_bom_or_utf16`
(2 casos; ambos fallan con el código anterior). Suite completa en verde;
`pyflakes` limpio.

**Cierre.** Publicado en `main` (ciclo 371, issue #193, auditoría del
repositorio) y en observación en `docs/bugs_en_observacion.md`.

## Ciclo 372 — Las preferencias de «Abrir con» sobreviven a un archivo con BOM o en UTF-16 (R-3c7f9a24, R-7d4c1a85)

**Triaje.** Un reporte nuevo: el issue #194, creado por la auditoría interna de
la configuración local del diálogo «Abrir con». Un bug reproducible, sin
cambio de motor. La auditoría del mismo día encontró el mismo patrón en el
`config/settings.json` de la aplicación (issue #195). Siguen bloqueados #86, #87, #88 y el `WIN32: ACCESO DENEGADO`
de #133; #131/#134 esperan perfilado en el equipo del reporte. Q-046, Q-047 y
Q-048 siguen pendientes de la decisión del propietario porque no cumplen las
restricciones duras de la sección 21.

**Reproducción.** Un `config/project_config.json` con
`{"projects": {"/uno": "code", "/dos": "vim"}}` guardado como «UTF-8 con BOM» y
como «Unicode» (UTF-16): `get_project_editor()` devolvía `None` para los dos
proyectos y la consola mostraba `[ERROR] Error cargando configuración:
Unexpected UTF-8 BOM (decode using utf-8-sig)`. Al asignar un editor a un
tercer proyecto, el archivo quedaba sólo con esa entrada. Reproducido con
`tests/test_local_config_robustness.py::TestProjectConfigShapes::test_windows_encodings_keep_the_config`
antes de tocar el código.

**Causa.** `ProjectConfig.get_config()` (`lib/projectConfig.py`) abría el
archivo con `open(..., encoding="utf-8")`. El BOM deja un `JSONDecodeError` y
UTF-16 un `UnicodeDecodeError`, que es `ValueError`, no `OSError`; ambos caían
en el `except Exception` que devuelve `{}`, y `save_config()` escribía después
esa configuración vacía más la novedad.

**Solución.** `get_config()` lee con `lib.file_ops.read_json_tolerant()`, que
deduce la codificación por el BOM y el patrón de NUL, como el resto de archivos
del usuario. Las escrituras siguen en UTF-8 sin BOM (`write_json_atomic`). Se
retiró el import de `json`, que quedaba sin uso. No cambia el motor, el formato
del paquete ni la ley de nombres.

**Pruebas.** El caso nuevo (2 escenarios: UTF-8 con BOM y UTF-16) comprueba
que las dos preferencias se leen, que guardar una tercera no borra las
anteriores y que el archivo queda sin BOM; falla con el código anterior. Suite
completa en verde; `pyflakes` limpio.

**Segundo bug del ciclo.** El mismo patrón aparecía en el
`config/settings.json` de la aplicación (editor predeterminado y `BASE_DIR`):
`get_default_editor()`/`save_default_editor()` (`lib/.walkcube/editorDetector.py`)
leían con `read_text(encoding="utf-8")` capturando sólo
`JSONDecodeError`/`OSError`. Con BOM el contenido se descartaba y el guardado
dejaba el archivo sólo con `default_editor`; en UTF-16 el `UnicodeDecodeError`
escapaba y «Abrir con» ni abría. Reportado como issue #195 (R-7d4c1a85),
reproducido antes de tocar el código, corregido con `_load_settings()` sobre
`read_json_tolerant()` y `write_json_atomic()`, y cubierto por
`tests/test_config_and_removeme_robustness.py::test_default_editor_survives_windows_encodings`
(2 casos que fallan con el código anterior).

**Cierre.** Publicado en `main` (ciclo 372, issues #194 y #195) y en
observación en `docs/bugs_en_observacion.md`.

## Ciclo 375 — El `details.xml` de la propia instalación en «Unicode» impedía arrancar la aplicación (R-5e9d1c42, issue #198)

**Triaje.** Sin reportes nuevos ni pull requests abiertos. Siguen bloqueados
#86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan perfilado
en el equipo del reporte (aquí, con `PM_STARTUP_PROFILE=1`, el arranque medido
fue de 0.18 s: compuerta 0.10 s, ventana 0.05 s, estilos 0.02 s, sin tirones).
Q-046, Q-047 y Q-048 siguen pendientes de la decisión del propietario. La suite
de partida estaba en verde (3211 pasan, 1 omitida, 90 subtests). Se eligió la
auditoría de los metadatos de la instalación tras comprobar que los dos motores
compilan, empaquetan, verifican y arrancan (FlatCube con el entorno aislado de
PyInstaller, BlindCube con zipapp, `--inspect`/`--verify` y `./autorun` del
paquete extraído).

**Reproducción.** Con el `details.xml` de la instalación guardado como
«Unicode» (UTF-16), `python packagemaker.py --app-version` —y cualquier otro
argumento, y la GUI— moría antes de leer los argumentos con
`UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff in position 0` en
`lib/cliHandler.py`. La GUI y la TUI mostraban la versión como `Not available` /
`desconocida` y `data/pm.data` guardaba `readonly.app_version = "0.0.0"`. Con
«UTF-8 con BOM» todo funcionaba. `scripts/ci_build.py` abortaba el build con
«Error al parsear details.xml».

**Causa.** Tres lectores del `details.xml` de la instalación —no del de un
proyecto— seguían decodificando por los bytes, el mismo defecto que R-5a8d3e72
corrigió en los de proyecto: `lib/cliHandler.py` lo leía en el **nivel de
módulo** (`_DETAILS_XML_PATH.open("r", encoding="utf-8")` + `ET.parse`) para
`__version__`, sin ningún `except`, y `UnicodeDecodeError` es `ValueError`, no
`OSError`, así que el import de `lib.cliHandler` —que `main()` hace siempre—
abortaba el arranque; `lib/app_version.py` usaba `ET.parse` y convertía el
fallo en «Not available»; `lib/pm_data.py::_detect_app_version` lo usaba dentro
de un `except Exception` que devolvía «0.0.0»; y `scripts/ci_build.py` repetía
el `ET.parse`.

**Solución.** Los cuatro usan `lib.file_ops.read_xml_tolerant()`, que decodifica
con la codificación real del archivo y analiza el texto. El nuevo
`_read_details_version()` de `lib/cliHandler.py` corre al importar y devuelve
`""` si el archivo es ilegible, así que la aplicación arranca siempre y
`--version` cae a «desconocida» en vez de morir. Las escrituras siguen en UTF-8
sin BOM. No cambia el motor, el formato del paquete, la API pública ni la ley de
nombres.

**Pruebas.** `tests/test_details_xml_readers_encoding.py`, seis casos nuevos:
`read_app_version`, `PMDataStore._detect_app_version`,
`cli_handler._read_details_version` y `scripts/ci_build.py::get_metadata` con
UTF-8, «UTF-8 con BOM» y «Unicode» (UTF-16), más el respaldo con un
`details.xml` corrupto. Los casos de UTF-16 fallan con el código anterior
(verificado con `git stash`: 5 fallos). De extremo a extremo: con el archivo en
UTF-16, `--app-version` imprime `Influent Package Maker v3.2.7-26.05-20.13`, la
TUI devuelve la versión, `data/pm.data` la registra y `scripts/ci_build.py`
genera `Influent.packagemaker.v3.2.7-26.05-20.13-AlphaCube.iflapp`. Suite
completa: 3217 pasan, 1 omitida, 90 subtests; `pyflakes` y `py_compile` limpios.

**Cierre.** Publicado en `main` (ciclo 375, issue #198) y en observación en
`docs/bugs_en_observacion.md`.

## Ciclo 378 — `find_flarm_project` no encuentra el proyecto con `package_config.json` en UTF-16 o con BOM (R-2f8d5a34, issue #201)

**Triaje.** Sin reportes nuevos ni pull requests abiertos; el último issue
cerrado fue #200 (ciclo 377). Siguen bloqueados #86, #87, #88 y el
`WIN32: ACCESO DENEGADO` de #133; #131/#134 esperan perfilado en el equipo del
reporte. Q-046, Q-047 y Q-048 siguen pendientes en `CONFIRM.MD`. Como no había
bugs pendientes accionables, la auditoría interna de los lectores de archivos
del usuario continuó por `pmCodeEditor.py`.

**Reproducción.** `pmCodeEditor.find_flarm_project()` busca un proyecto por
título/empresa/id leyendo el `package_config.json` de cada carpeta. Con un
archivo guardado en «UTF-8 con BOM» o en «Unicode» (UTF-16) y un nombre de
carpeta que no contiene el título, la función devolvía `None` aunque el JSON
fuera correcto. Confirmado con un árbol temporal y `os.path.expanduser`
parcheado.

**Causa.** Los dos lectores usaban `open(config_path, 'r', encoding='utf-8')` +
`json.load(f)`. El BOM lanza `JSONDecodeError` y UTF-16 `UnicodeDecodeError`;
ambos son `ValueError`, que el `except (OSError, ValueError)` silenciaba.

**Solución.** Los dos lectores usan `lib.file_ops.read_json_tolerant()`. Se
elimina el `import json` de `pmCodeEditor.py`, que queda sin uso. No cambia el
motor, el formato del paquete, la API pública ni la ley de nombres.

**Pruebas.** `tests/test_startup_corruption_robustness.py::FindFlarmProjectTests`,
dos casos nuevos (`utf-8-sig` y `utf-16`) con nombre de carpeta que no coincide
con el título; fallan con el código anterior y pasan con el arreglo.

**Cierre.** Publicado en `main` (ciclo 378, issue #201) y en observación en
`docs/bugs_en_observacion.md`.

## Entradas de la cola movidas desde `bugs.md` (ciclos 361–379, ciclo 380)

Estas entradas vivían en la cabecera de `bugs.md`; se mueven aquí para que
`bugs.md` contenga sólo lo pendiente. El texto es el original.

El ciclo 379 corrigió R-3a4d9f61 (`data/patch_state.json` y
`data/update_report.json` se leían con `json.loads(...read_text(encoding="utf-8"))`:
guardados como «Unicode» (UTF-16) o como «UTF-8 con BOM» se trataban como vacíos,
y como `patch_watch.write_state()` mezcla sobre `read_state()`, el siguiente
guardado borraba `applied_commit` y `last_check`, así que una instalación sin
`.git` volvía a ofrecer un parche ya aplicado y reiniciaba el intervalo de
consulta; ahora los dos usan `read_json_tolerant()`; issue #202, hallazgo de la
auditoría interna de los almacenes `data/`). Corregido, probado y publicado; el
detalle vive en `CHANGELOG.md`, en `docs/bugs_en_observacion.md` y en el issue.
No había reportes nuevos: siguen bloqueados #86, #87, #88 y el
`WIN32: ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo del
reporte, y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del propietario.

El ciclo 378 corrigió R-2f8d5a34 (`pmCodeEditor.find_flarm_project()` no
encontraba un proyecto si su `package_config.json` estaba guardado como
«Unicode» (UTF-16) o como «UTF-8 con BOM»: los dos lectores usaban
`open(..., encoding="utf-8")` + `json.load`, y el `JSONDecodeError` del BOM o el
`UnicodeDecodeError` de UTF-16 caían en el `except (OSError, ValueError)`, así
que el proyecto se descartaba en silencio; ahora usan `read_json_tolerant()`;
issue #201, hallazgo de la auditoría interna de la búsqueda de proyectos del
editor). Corregido, probado y publicado; el detalle vive en `CHANGELOG.md`, en
`docs/bugs_en_observacion.md` y en el issue. No había reportes nuevos: siguen
bloqueados #86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133, #131/#134
esperan perfilado en el equipo del reporte, y Q-046, Q-047 y Q-048 siguen
pendientes de la decisión del propietario.

El ciclo 377 corrigió R-3e9a7c15 (el editor de código abría los archivos del
usuario como UTF-8: un `.py` guardado como «UTF-8 con BOM» se cargaba con
`\ufeff` delante y `check_syntax` marcaba un error de sintaxis falso en la línea
1 aunque el archivo fuera válido, y un archivo en «Unicode» (UTF-16) ni abría;
`EditorWindow.open_file` y los dos lectores de `DiffDialog` usan ahora el helper
`_read_user_text()`, que decodifica con la codificación real y normaliza los
saltos de línea como el modo texto de `open()`; issue #200, hallazgo de la
auditoría interna del editor). Corregido, probado y publicado; el detalle vive
en `CHANGELOG.md`, en `docs/bugs_en_observacion.md` y en el issue. No había
reportes nuevos: siguen bloqueados #86, #87, #88 y el `WIN32: ACCESO DENEGADO`
de #133, #131/#134 esperan perfilado en el equipo del reporte, y Q-046, Q-047 y
Q-048 siguen pendientes de la decisión del propietario.

El ciclo 376 corrigió R-7b3e9d14 (los catálogos `lang/*.json` —documentos de
texto que edita una persona— se leían siempre como UTF-8: guardado como
«Unicode» (UTF-16) o como «UTF-8 con BOM», el catálogo se descartaba entero y
toda la interfaz, el CLI y la TUI mostraban la clave cruda
(`sidebar.create_project`), y en `lib/live_i18n.py` el `UnicodeDecodeError`
—que es `ValueError`, no `JSONDecodeError`— escapaba desde `_canonical_keys()`
y abortaba la retraducción en vivo al cambiar de idioma; ahora `_load_lang_file`
y los cuatro lectores de `live_i18n` usan `read_json_tolerant()`; issue #199,
hallazgo de la auditoría interna de los catálogos de idioma). Corregido, probado
y publicado; el detalle vive en `CHANGELOG.md`, en
`docs/bugs_en_observacion.md` y en el issue. En el mismo ciclo se cerró el issue
#198 (R-5e9d1c42) tras verificar su corrección en `main`. No había reportes
nuevos: siguen bloqueados #86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133,
#131/#134 esperan perfilado en el equipo del reporte, y Q-046, Q-047 y Q-048
siguen pendientes de la decisión del propietario.

El ciclo 375 corrigió R-5e9d1c42 (el `details.xml` que describe la **propia
instalación** —no el de un proyecto— se leía por los bytes en tres sitios:
`lib/cliHandler.py` lo leía en el nivel de módulo para `__version__` con
`open(..., encoding="utf-8")` + `ET.parse`, `lib/app_version.py` con
`ET.parse` y `lib/pm_data.py::_detect_app_version` igual; guardado como
«Unicode» (UTF-16) el `UnicodeDecodeError` —que es `ValueError`, no `OSError`—
no tenía `except` al importar `lib.cliHandler`, así que **la aplicación no
arrancaba**: cualquier invocación, la GUI incluida, moría antes de leer los
argumentos; además la GUI/TUI mostraban la versión como `Not available` /
`desconocida` y `data/pm.data` guardaba `readonly.app_version = "0.0.0"`; ahora
los tres usan `read_xml_tolerant()`, `_read_details_version()` devuelve `""` en
vez de reventar y `scripts/ci_build.py` —que empaqueta la aplicación en el
release— lee con el mismo helper; issue #198, hallazgo de la auditoría interna
de los metadatos de la instalación). Corregido, probado y publicado; el detalle
vive en `CHANGELOG.md`, en `docs/bugs_en_observacion.md` y en el issue. En el mismo
ciclo no había reportes nuevos: siguen bloqueados #86, #87, #88 y el
`WIN32: ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo del
reporte (el arranque medido aquí con `PM_STARTUP_PROFILE=1` es de 0.18 s, sin
tirones), y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del
propietario.

El ciclo 374 corrigió R-4d9f7a23 (el documento `.mexf` —YAML v1 e JSON
histórico— se leía con `read_text(encoding="utf-8-sig")`, que acepta el BOM de
UTF-8 pero no «Unicode» (UTF-16): guardado así, un `.mexf` válido no se
instalaba —«El documento .mexf no está en UTF-8»—, la vista previa del
instalador no mostraba nombre ni versión, `--compile-mexf` rechazaba el
proyecto, `--shell-plan` y `--debug-mexf` no lo cargaban y el editor ni abría el
archivo; ahora `parse_mexf()`, `detect_mexf_format()`, la vista previa y el
cargador del editor usan `read_text_tolerant()`; issue #197, hallazgo de la
auditoría interna de los documentos `.mexf`). Corregido, probado y publicado; el
detalle vive en `CHANGELOG.md`, en `docs/bugs_en_observacion.md` y en el issue.
En el mismo ciclo no había reportes nuevos: siguen bloqueados #86, #87, #88 y el
`WIN32: ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo del
reporte, y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del
propietario.

El ciclo 373 corrigió R-5a8d3e72 (el `details.xml` de un proyecto se leía con
`ET.parse` en todos sus consumidores —build, `locate_project`, IDE de Proyectos,
dashboard, TUI, MoonFix, compilador `.mexf` y actualizador—: guardado como
«Unicode» (UTF-16) conserva la declaración `encoding="utf-8"` de la plantilla y
expat abortaba con «encoding specified in the XML declaration is incorrect», así
que el build se detenía, la identidad aparecía como `Unknown`, MoonFix lo
marcaba como corrupto, el proyecto no se reconocía por sus metadatos, el `.mexf`
no compilaba y el actualizador no leía la versión; ahora todos usan
`read_xml_tolerant()`, que decodifica con la codificación real del archivo y
analiza el texto; issue #196, hallazgo de la auditoría interna de los metadatos
de proyecto). Corregido, probado y publicado; el detalle vive en `CHANGELOG.md`,
en `docs/bugs_en_observacion.md` y en el issue. En el mismo ciclo no había
reportes nuevos: siguen bloqueados #86, #87, #88 y el `WIN32: ACCESO DENEGADO`
de #133, #131/#134 esperan perfilado en el equipo del reporte, y Q-046, Q-047 y
Q-048 siguen pendientes de la decisión del propietario.

El ciclo 372 corrigió R-3c7f9a24 (el `config/project_config.json` que guarda el
editor elegido en «Abrir con» se leía siempre como UTF-8: guardado como
«UTF-8 con BOM» el `JSONDecodeError` del BOM y en UTF-16 el
`UnicodeDecodeError` caían en el `except Exception` que devuelve `{}`, así que
el diálogo olvidaba el editor de todos los proyectos y el siguiente guardado
reescribía el archivo sin las preferencias anteriores; ahora se lee con
`read_json_tolerant()`; issue #194, hallazgo de la auditoría interna de la
configuración local del diálogo) y R-7d4c1a85 (el `config/settings.json` de la
aplicación —editor predeterminado y `BASE_DIR`— se leía con
`read_text(encoding="utf-8")` capturando sólo `JSONDecodeError`/`OSError`: con
BOM se tragaba como `{}` y el guardado dejaba el archivo sólo con
`default_editor`, y en UTF-16 el `UnicodeDecodeError` escapaba y «Abrir con» ni
abría; ahora un `_load_settings()` usa `read_json_tolerant()` y la escritura va
por `write_json_atomic()`; issue #195, hallazgo de la auditoría interna de la
configuración de editores). Los dos corregidos, probados y publicados; el
detalle vive en `CHANGELOG.md`, en `docs/bugs_en_observacion.md` y en cada
issue. En el mismo ciclo no había reportes nuevos: siguen bloqueados #86, #87,
#88 y el `WIN32: ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el
equipo del reporte, y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del
propietario.

El ciclo 371 corrigió R-2b7e4c18 (un `.ipm-assetpck` de MoonFix con
`metadata.json` guardado como «Unicode» (UTF-16) o como «UTF-8 con BOM» se
rechazaba con «Error de Pack» y no aplicaba ningún recurso, aunque el pack y sus
imágenes fueran correctos: el `JSONDecodeError` del BOM y el
`UnicodeDecodeError` de UTF-16 caían en el diálogo de error; en Windows
PowerShell escribe UTF-16 por omisión y el Bloc de notas añade BOM, así que es
el caso normal de un pack hecho allí; ahora `metadata.json` se lee con
`read_json_tolerant()`; issue #193, hallazgo de la auditoría interna de los
packs de recursos). Corregido, probado y publicado; el detalle vive en
`CHANGELOG.md`, en `docs/bugs_en_observacion.md` y en el issue. En el mismo
ciclo no había reportes nuevos: siguen bloqueados #86, #87, #88 y el
`WIN32: ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo del
reporte, y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del propietario.

El ciclo 370 corrigió R-4a8d2e93 (el `config/settings.json` del proyecto —el que
declara `build.scripts` y guarda las claves propias del autor— se leía siempre
como «UTF-8 con BOM» en sus cuatro consumidores: guardado como «Unicode»
(UTF-16) el build se detenía con un error de códec aunque el JSON fuera válido,
el panel «IDE de Proyectos» compilaba todos los `.py` de la raíz, MoonFix lo
reconstruía desde la plantilla y guardar la inyección del `.env` dejaba el
archivo en `{"environment": …}`, perdiendo el resto de la configuración; ahora
los cuatro lectores usan `read_json_tolerant()` y la inyección del `.env` ya no
sobrescribe un archivo ilegible; issue #192, hallazgo de la auditoría interna de
la configuración de proyecto). Corregido, probado y publicado; el detalle vive
en `CHANGELOG.md`, en `docs/bugs_en_observacion.md` y en el issue.

El ciclo 369 corrigió R-8c3a7f12 (los manifiestos de extensión del sidebar
—`lib/addons/`, `addons/` y `data/addons/`— se leían siempre como UTF-8:
guardado como «Unicode» (UTF-16) el `UnicodeDecodeError` —que no es `OSError`—
dejaba la instalación sin mensaje porque la interfaz sólo captura `AddonError`,
y un addon ya instalado desaparecía del sidebar con un error de códec en
`Addon.skipped`; la copia instalada de un manifiesto «UTF-8 con BOM» conservaba
el BOM; ahora los dos lectores usan `read_text_tolerant()`; issue #191, hallazgo
de la auditoría interna de las extensiones del sidebar). Corregido, probado y
publicado; el detalle vive en `CHANGELOG.md`, en
`docs/bugs_en_observacion.md` y en el issue. En el mismo ciclo se cerró el issue
#190 (R-9a7d3e61) tras verificar su corrección en `main`.

El ciclo 368 corrigió R-9a7d3e61 (el empaquetado leía el `.gitignore` con
`read_text(encoding="utf-8")`: guardado como «UTF-8 con BOM» el primer patrón
quedaba con `\ufeff` delante y no excluía nada, y en UTF-16 el
`UnicodeDecodeError` descartaba todos los patrones, así que el paquete se
llevaba archivos y carpetas que el usuario había excluido; también los
`.gitignore` anidados; ahora usa `read_text_tolerant()`; issue #190, hallazgo de
la auditoría interna de la selección de archivos del paquete). Corregido,
probado y publicado; el detalle vive en `CHANGELOG.md`, en
`docs/bugs_en_observacion.md` y en el issue.

El ciclo 367 corrigió R-5f2a7b91 (los ajustes locales del IDE
—`data/pmCodeEditor/editor_config.json` y el `config.json` de los Pythons
portables— se leían siempre como UTF-8: un archivo guardado como «UTF-8 con
BOM» o en UTF-16 hacía que el panel «IDE de Proyectos» abortara con
`UnicodeDecodeError` —que no es `OSError`—, que guardar los ajustes del editor
fallara y que el gestor de Python portable perdiera sus instalaciones; con BOM
el contenido se descartaba y el siguiente guardado lo sobrescribía; ahora los
cuatro lectores usan `read_json_tolerant()`; issue #189, hallazgo de la
auditoría interna de los almacenes locales del IDE). Corregido, probado y
publicado; el detalle vive en `CHANGELOG.md`, en
`docs/bugs_en_observacion.md` y en el issue.

El ciclo 366 corrigió R-4b8e1d37 (un `details.xml` guardado como «UTF-8 con
BOM» o en UTF-16 rompía MoonFix: `read_text(encoding="utf-8")` lanzaba
`UnicodeDecodeError` —que no es `OSError`— y la reparación abortaba justo en el
archivo que reconstruye, mientras `ET.parse(path)` lo rechazaba por la
declaración `encoding="utf-8"` y se perdían descripción, año, marca temporal y
etiquetas propias; ahora se lee con `read_text_tolerant()` y se normaliza a
UTF-8 sin BOM; issue #188, hallazgo de la auditoría interna de los metadatos de
proyecto). Corregido, probado y publicado; el detalle vive en `CHANGELOG.md`,
en `docs/bugs_en_observacion.md` y en el issue.

El ciclo 365 corrigió R-8f4d2a71 (el diálogo «Instalar extensiones MEXF» leía el
`.mexf` con `json.load`, así que el formato canónico —YAML v1— abortaba con
`JSONDecodeError` y un documento JSON anunciaba «instaladas» sin escribir nada;
ahora instala la integración de shell real con el mismo instalador que
`--install-mexf-shell`; issue #187, hallazgo de la auditoría interna de la
instalación de extensiones). Corregido, probado y publicado; el detalle vive en
`CHANGELOG.md`, en `docs/bugs_en_observacion.md` y en el issue.

El ciclo 364 corrigió R-7a2c9f53 (el `details.xml` que se fabrica al instalar
una carpeta en Fluthin Apps no escapaba los valores XML —una carpeta `Tom &
Jerry` dejaba el archivo mal formado y el `updater.py` instalado no podía
comprobar actualizaciones— y perdía la marca temporal de la versión, así que el
actualizador ofrecía la misma actualización en cada arranque; el editor `.mexf`
tenía el mismo defecto en `compile_source()`; issue #186, hallazgo de la
auditoría interna de los metadatos de instalación). Corregido, probado y
publicado; el detalle vive en `CHANGELOG.md`, en
`docs/bugs_en_observacion.md` y en el issue.

Los ciclos 349–369 corrigieron R-6b8f1c93, R-3a9f6d21, R-4b7e2a93,
R-9a4c7b28, R-2a7f5c93, R-7c1e5b42, R-4f8c2e91, R-5c7e2b94, R-4e7b9a13,
R-3f9c7a52, R-8c1d4f72, R-5d9b3e71, R-1f7c4a28, R-4d7b1a96, R-6e4c1a92,
R-2e9a7c41, R-3b8e5d14, R-7a2c9f53, R-8f4d2a71, R-4b8e1d37, R-5f2a7b91,
R-9a7d3e61 y R-8c3a7f12 (codificaciones de archivos del usuario, líneas de
`requirements.txt`, plugins de Qt de Nuitka, fusión de `.mexf` y metadatos de
instalación, entre otros). Todos corregidos, probados y publicados; el detalle
vive en `CHANGELOG.md`, en `docs/archive/ciclos_mantenimiento.md` y en el
issue correspondiente.

El ciclo 380 corrigió R-7f4d2a68 (la integración de shell de Linux se escribía
siempre en `~/.local/share` y `~/.config`, ignorando `XDG_DATA_HOME` y
`XDG_CONFIG_HOME`; ahora `lib/xdg_paths.py` resuelve ambas variables, descarta
los valores relativos y mantiene el valor por defecto cuando faltan; issue
#203). Corregido, probado y publicado.

El ciclo 381 corrigió R-4d2b9e71 (el adjunto de la página Reportes y el contexto
de AIDE se leían como UTF-8 estricto con `errors="replace"`, así que un archivo
en «Unicode» (UTF-16), «UTF-8 con BOM» o cp1252 llegaba con NUL y signos de
reemplazo; ahora ambos usan `lib.file_ops.read_text_tolerant()`; issue #204).
Corregido, probado y publicado.

El ciclo 382 corrigió R-9b7e2c14 (el registro `install.json` de un `.asksome`
instalado se leía como UTF-8 estricto: guardado como «UTF-8 con BOM» o en
«Unicode» (UTF-16) la app desaparecía de `--list-asksome`, la desinstalación
borraba la carpeta pero dejaba los accesos directos huérfanos y el removedor
autónomo `removeme.py` se negaba a desinstalar su propia carpeta; ahora los tres
lectores usan `lib.file_ops.read_json_tolerant()` y la plantilla del removedor
lleva su propio `_decode_text()`; issue #205). Corregido, probado y publicado.

El ciclo 383 corrigió R-2f8d4a63 (el editor de código leía los `.py` con el
decodificador tolerante —ignorando la cookie PEP 263— y escribía siempre en
UTF-8: un guion en ANSI abría el `€` como `U+0080` y, tras guardarlo sin
cambios, Python lo releía como cp1252 («Â€»); con una cookie estricta el guion
dejaba de compilar. Ahora lee con `read_python_source()` y escribe con la
codificación declarada, reescribiendo la cookie cuando el texto no cabe en ella;
issue #206). Corregido, probado y publicado.

El ciclo 384 corrigió R-4c8b9e72 (el actualizador que viaja dentro de cada
paquete, `src/templates/project/updater.py.template`, aceptaba cualquier archivo
legible y lo aplicaba por diferencias —que elimina los archivos del destino
ausentes en el paquete—, así que una descarga equivocada vaciaba la aplicación
instalada y aun así informaba de `OK:`. Ahora `install_archive()` exige al menos
un marcador propio de una app después de extraer y antes de cerrar la app o
crear el destino, igual que la instalación de PackageMaker desde R-6f8a3d15;
issue #207). Corregido, probado y publicado.

El ciclo 385 corrigió R-5b8e3a72 (el empaquetador excluía `.git` como un patrón
por defecto más, así que una negación del `.gitignore` que casara con él —`!*`,
`!.*`, `!.git`…— volvía a incluirlo: el `.iflapp` distribuido llevaba
`.git/HEAD`, `.git/objects/…` y `.git/config` con la URL remota y su token, algo
que git nunca permite. Ahora `.git`, carpeta o archivo de submódulo y en
cualquier nivel, es una exclusión dura que ninguna negación deshace, sin cambiar
el resto de negaciones; issue #208, hallazgo de una matriz diferencial aleatoria
contra `git ls-files -o --exclude-standard`). Corregido, probado y publicado.

El ciclo 386 corrigió R-2c6f1a84 (los tres caminos que instalan un backend con
`pip` y vuelven a comprobar la disponibilidad en el mismo proceso
—`ensure_backend`, `ensure_pyinstaller`, `ensure_nuitka`— fallaban en equipos
donde `pip` instala en la carpeta del usuario: esa carpeta no existía al
arrancar, el intérprete no la puso en `sys.path` y el build abortaba con
«instalado pero no importable», aunque el paquete estaba en el disco y el
siguiente arranque lo encontraba. Ahora `lib/import_paths.py` la añade antes de
revalidar; issue #209, hallazgo de una auditoría interna). Corregido, probado y
publicado.

## Ciclo 416 — una entrada mal escrita del `.mexf` se explica

El ciclo 416 corrigió un hallazgo de auditoría interna de la integración de shell
del `.mexf` (issue #237, sin reporte externo): `validate_mexf()` comprobaba que
`file_associations`, `context_menus` y `registry` fueran listas, pero no sus
entradas, y `plan_from_document()` normaliza con `str()` y descarta lo que no
reconoce. Un documento con `file_associations: ["texto"]` informaba
«Asociaciones: 0» e instalaba la integración sin asociar el tipo de archivo, y un
`open_command: [1, 2]` dejaba un `.desktop` con `Exec=[1, 2]` (R-8a5f2c14). Ahora
`_validate_shell_sections()` revisa cada entrada y el diagnóstico nombra la
entrada y el campo. Publicado y registrado en `CHANGELOG.md`, con la observación
en `docs/bugs_en_observacion.md`. Siguen bloqueados #86, #87, #88 y el `WIN32:
ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo del reporte y
Q-046, Q-047 y Q-048 siguen pendientes de la decisión del propietario.

## Ciclo 417 — la integración de shell registra los tipos MIME

El ciclo 417 corrigió un hallazgo de auditoría interna de la integración de shell
(issue #238, sin reporte externo): `--install-shell-integration` escribía el
`.desktop` con `MimeType=application/x-iflapp;application/x-asksome;` y el
`.thumbnailer`, pero ningún paquete `shared-mime-info`, así que el gestor de
archivos seguía viendo los dos formatos como `application/octet-stream` y el
doble clic no abría nada; además, el `.reg` de Windows no tenía
`shell\open\command` y su `DefaultIcon` valía `"%1"`, que no es una ruta
(R-4f7d2b83). Ahora se publica `mime/packages/packagemaker.xml` con los dos
tipos y sus `glob`, y el `.reg` declara `Content Type`, el icono real y la orden
`--open-package "%1"`. Publicado y registrado en `CHANGELOG.md`, con la
observación en `docs/bugs_en_observacion.md`. Siguen bloqueados #86, #87, #88 y
el `WIN32: ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo
del reporte y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del
propietario.

## Ciclos 396–415 — resúmenes que vivían en `bugs.md`

Bloque movido desde `bugs.md` al dejar ese archivo sólo con lo pendiente
(sección 13 del flujo de mantenimiento). El detalle de cada corrección está
en `CHANGELOG.md` y en el issue correspondiente.

El ciclo 414 corrigió un hallazgo de auditoría interna de la desinstalación de
`.asksome` (issue #235, sin reporte externo): la clave `shortcuts` de
`install.json` —un archivo del usuario— se usaba tal cual para borrar archivos,
así que `--uninstall-asksome` y el `removeme.py` autónomo eliminaban cualquier
ruta anotada ahí y no sólo el acceso directo que publicó la instalación
(R-9c4b1e72). Ahora `_is_installed_shortcut()` acepta sólo `<app_id>.desktop` y
`<app_id>.cmd`, y la plantilla del removedor filtra igual con `_owned()`.
Publicado y registrado en `CHANGELOG.md`, con la observación en
`docs/bugs_en_observacion.md`. Siguen bloqueados #86, #87, #88 y el `WIN32:
ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo del reporte
y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del propietario.

El ciclo 413 corrigió un hallazgo de auditoría interna del paso `.mexf` del
build (issue #234, sin reporte externo): `FlangCompiler.run()` llamaba al paso
`.mexf` antes de compilar los `.iflapp`, pero las dos ramas headless de
`lib/cliHandler.py` (`compile_project` y `buildthis`) reproducen los pasos a
mano y se saltaban justo ese, así que el mismo proyecto con `.mexf` dejaba
`.iflapp` y `.asksome` desde la ventana y sólo el `.iflapp` desde el CLI o la TUI
(R-7d5a2c18). Ahora `FlangCompiler.compile_mexf_artifacts()` es la entrada
pública del paso y la llaman las tres vías, y `MexfCompiler.run()` nombra el
artefacto con `_safe_app_segment()`. Publicado y registrado en `CHANGELOG.md`,
con la observación en `docs/bugs_en_observacion.md`. Siguen bloqueados #86, #87,
#88 y el `WIN32: ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el
equipo del reporte y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del
propietario.

El ciclo 412 corrigió dos hallazgos de auditoría interna del compilador `.mexf`
(issue #233, sin reporte externo): `compile_mexf_project()` usaba el `<app>` de
`details.xml` tal cual para el nombre por defecto del artefacto y para el
prefijo del icono, así que un `<app>` con `..` guardaba el `.asksome` fuera del
proyecto y leía el icono de allí (R-4a6c2e71), y un asset con un carácter de
control reventaba `--shell-plan` con `ValueError` en vez de dar un diagnóstico
(R-9b3f5c82). Publicado y registrado en `CHANGELOG.md`, con la observación en
`docs/bugs_en_observacion.md`. Siguen bloqueados #86, #87, #88 y el `WIN32:
ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo del reporte
y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del propietario.

El ciclo 411 corrigió R-6a1c9d38 (auditoría interna del instalador de
`.asksome`, issue #232, sin reporte externo): `install_asksome()` nunca leía el
icono que el artefacto lleva en claro en su cabecera, así que el `.desktop` se
escribía sin `Icon=`, no se publicaba nada en `icons/hicolor` y el menú de
aplicaciones mostraba el icono genérico. Ahora `publish_icon()` lo normaliza a
PNG de 64 px y lo publica, el lanzador declara `Icon=<app_id>` y la
desinstalación (y el `removeme.py` autónomo) retira el PNG. Publicado y
registrado en `CHANGELOG.md`, con la observación en
`docs/bugs_en_observacion.md`. Siguen bloqueados #86, #87, #88 y el `WIN32:
ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo del reporte
y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del propietario.

El ciclo 410 corrigió R-4d8b2e73 (auditoría interna del camino de actualización
por diferencias, issue #231, sin reporte externo): `update_supervisor.apply_tree()` lanzaba
`PermissionError` cuando la carpeta padre del origen no era legible —desde
Python 3.13 `Path.is_dir()` propaga ese error—, así que `updater.py
--apply-update <origen> --target <destino>` con un destino que aún no era
paquete terminaba con el traceback en vez de un `ERROR:` legible, y lo mismo
podía ocurrir en `self_update.apply_from_web()`. Ahora devuelve
`ApplyResult(False, "source_unavailable: …")` y el destino queda intacto.
Publicado y registrado en `CHANGELOG.md`, con la observación en
`docs/bugs_en_observacion.md`. Siguen bloqueados #86, #87, #88 y el `WIN32:
ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo del reporte
y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del propietario.

El ciclo 409 corrigió R-7a3e5c92 (issue #230): un `.mexf` (o cualquier archivo
del usuario que pasa por `read_text_tolerant()`) cuya ruta existía pero no era
un archivo regular —un FIFO, un socket, un dispositivo— dejaba la apertura
bloqueada y `--shell-plan`, `--shell-plan-json`, `--debug-mexf` y
`--install-mexf-shell` se quedaban esperando para siempre. Ahora
`require_regular_file()` mira el tipo con `os.stat` antes de abrir, los lectores
tolerantes fallan rápido con «No es un archivo regular» y los comandos del CLI
terminan con código 1. Publicado y registrado en `CHANGELOG.md`, con la
observación en `docs/bugs_en_observacion.md`. Siguen bloqueados #86, #87, #88 y
el `WIN32: ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo
del reporte y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del
propietario.

El ciclo 408 corrigió R-5e8b3d41 (issue #229): `requirement_name()` no nombraba
un archivo local sin prefijo de ruta (un wheel o sdist suelto en el proyecto,
`PyQt6-6.7.0-…whl` o `wheels/…whl`), así que `_venv_has_pyqt6()` no veía PyQt6 y
Nuitka compilaba sin `--enable-plugin=pyqt6` (misma familia que R-3f9c7a52), y
`merge_requirements()` añadía un requisito duplicado. Ahora cualquier línea cuyo
último segmento termine en un sufijo de archivo conocido se nombra por el
paquete. Publicado y registrado en `CHANGELOG.md`, con la observación en
`docs/bugs_en_observacion.md`. Siguen bloqueados #86, #87, #88 y el `WIN32:
ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo del reporte y
Q-046, Q-047 y Q-048 siguen pendientes de la decisión del propietario.

El ciclo 407 corrigió R-8e5a3d17 (issue #228): la integración de shell resolvía
el `icon` del `.mexf` contra la carpeta del documento, así que en el documento
canónico de un proyecto (`<proyecto>/.mexf/main.mexf`) el icono de
`<proyecto>/app/` no se encontraba, `--install-mexf-shell` no publicaba nada en
`icons/hicolor` y los `.desktop`/el XML de MIME se quedaban con el icono
genérico (o con un `<icon name="app-icon"/>` que ningún tema resuelve). Ahora el
icono se resuelve contra la raíz del proyecto —como las demás rutas del
documento— con la carpeta del `.mexf` como respaldo. Publicado y registrado en
`CHANGELOG.md`, con la observación en `docs/bugs_en_observacion.md`. Siguen
bloqueados #86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133, #131/#134
esperan perfilado en el equipo del reporte y Q-046, Q-047 y Q-048 siguen
pendientes de la decisión del propietario.

El ciclo 406 corrigió R-2f6e4b91 (issue #227): con una ruta que existe pero no
es un archivo normal (un FIFO, un socket, un dispositivo), `--inspect` y
`--verify` se quedaban esperando para siempre, y la ventana (vista previa de
cabecera, miniaturas, «Abrir paquete» y el worker de instalación) se bloqueaba
en `open()`. Ahora los lectores miran el tipo con `os.stat`/`stat.S_ISREG` antes
de abrir, `sniff_format()` devuelve `unknown` y los lectores lanzan
`IflappError`/`AsksomeError` («No es un archivo regular»). Publicado y
registrado en `CHANGELOG.md`, con la observación en
`docs/bugs_en_observacion.md`. Siguen bloqueados #86, #87, #88 y el
`WIN32: ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo del
reporte y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del propietario.

El ciclo 405 corrigió R-6d4a8f31 (issue #226): en un equipo sin PyYAML, el
editor `.mexf` no podía verificar ni compilar el `main.mexf` canónico —el JSON
que escribe el empaquetador—. `lint_source()` devolvía «PyYAML no está
instalado» antes de mirar el texto, y «Compilar» se detenía en la verificación
previa; el CLI y el compilador sí leían ese documento desde el ciclo 403. Ahora
el editor analiza primero con `json.loads` y sólo el YAML real exige PyYAML.
Publicado y registrado en `CHANGELOG.md`, con la observación en
`docs/bugs_en_observacion.md`. Siguen bloqueados #86, #87, #88 y el
`WIN32: ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo del
reporte y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del propietario.

El ciclo 404 corrigió R-6f3d1a84 (issue #225): `updater.py::_require_gui()` sólo
comprobaba que PyQt6 estuviera instalado, así que en una máquina sin pantalla
(SSH, CI, un servidor, WSL sin X) `updater.py --install paquete.iflapp` y
`updater.py` sin argumentos morían con `Aborted` y código 134 —Qt no podía cargar
el complemento de plataforma— sin decir que la operación se puede hacer con
`--silent`, y la instalación no llegaba a ejecutarse. Ahora `_display_available()`
decide y, sin pantalla, el updater sale con código 1 explicando `--silent` (o
`--check`); la plantilla que copia el updater a cada proyecto
(`src/templates/project/updater.py.template`) lleva la misma comprobación.
Publicado y registrado en `CHANGELOG.md`, con la observación en
`docs/bugs_en_observacion.md`. Siguen bloqueados #86, #87, #88 y el
`WIN32: ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo del
reporte y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del propietario.

El ciclo 403 corrigió R-5c9a1f74 (issue #224): en un entorno sin PyYAML, el
`main.mexf` canónico —el JSON que escribe el empaquetador y que viaja dentro de
cada `.asksome`— reventaba con `AttributeError: 'NoneType' object has no
attribute 'safe_load'` en `--shell-plan`, `--install-mexf-shell`,
`--compile-mexf` y `--debug-mexf`. Ahora el documento v1 se analiza con
`json.loads` cuando es JSON y sólo el YAML real exige PyYAML, con el mensaje que
lo explica. Publicado y registrado en `CHANGELOG.md`, con la observación en
`docs/bugs_en_observacion.md`. Siguen bloqueados #86, #87, #88 y el
`WIN32: ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo del
reporte y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del propietario.
El ciclo 402 corrigió R-3e7c9a21 (issue #223): el `updater.py` que viaja con
cada proyecto llamaba a `os.makedirs(target)` fuera de cualquier `try/except` y
calculaba la huella de los archivos cambiados sin capturar `OSError`, así que un
`--target` que era un archivo (o un archivo del origen ilegible) imprimía el
traceback en vez de `ERROR:` y el código 1. Ahora informa del motivo, el destino
queda intacto y un archivo ilegible se trata como cambiado. Publicado y
registrado en `CHANGELOG.md`, con la observación en
`docs/bugs_en_observacion.md`. Siguen bloqueados #86, #87, #88 y el
`WIN32: ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo del
reporte y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del propietario.
El ciclo 401 corrigió R-7b4e1c93 (issue #222): `update_supervisor.apply_tree()`
dejaba escapar `OSError` al crear el respaldo (`data/update-backup`), así que
`updater.py --apply-update` sobre una instalación de sólo lectura o con `data/`
ocupado por un archivo imprimía el traceback en vez de informar, y «Actualizar
ahora» propagaba la excepción a la ventana. Ahora devuelve
`ApplyResult(False, "backup_failed: …")` y el destino queda intacto. Publicado y
registrado en `CHANGELOG.md`, con la observación en
`docs/bugs_en_observacion.md`. Siguen bloqueados #86, #87, #88 y el
`WIN32: ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo del
reporte y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del propietario.
El ciclo 400 corrigió R-4b7f2c68 y R-8c1d3e75 (issue #221): `updater.py
--apply-update` con una carpeta de origen que no era un paquete vaciaba la
aplicación instalada (se llevaba `details.xml`, `autorun` y el resto e
informaba `OK` con código 0), y el `manifest.json` del respaldo no se podía
revertir si estaba guardado como «UTF-8 con BOM» o «Unicode» (UTF-16), ni con
un `changes` que no fuera lista. Ahora el comando rechaza el origen ajeno con
`looks_like_package()` y el manifiesto se lee con la codificación real en la
aplicación y en el updater de cada proyecto. Publicado y registrado en
`CHANGELOG.md`, con la observación en `docs/bugs_en_observacion.md`. Siguen
bloqueados #86, #87, #88 y el `WIN32: ACCESO DENEGADO` de #133, #131/#134
esperan perfilado en el equipo del reporte y Q-046, Q-047 y Q-048 siguen
pendientes de la decisión del propietario.
El ciclo 399 corrigió R-6b9e2d47 y R-3d8c5a11 (issue #220): consultar la
cabecera de un `.asksome` cargaba el paquete entero en memoria —67,1 MB de pico
con un artefacto de 64 MB— y el resumen del paquete perdía el autor. Ahora la
cabecera se lee en streaming (5,2 KB de pico) y la identidad incluye `author`.
Publicado y registrado en `CHANGELOG.md`, con la observación en
`docs/bugs_en_observacion.md`. Siguen bloqueados #86, #87, #88 y el
`WIN32: ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo del
reporte y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del propietario.
El ciclo 398 corrigió R-4f7b2e93 (issue #219): los lanzadores que instala un
`.mexf` ejecutaban `packagemaker`, un programa que no existe, así que la
asociación, los `servicemenus` y el acceso directo terminaban con el código 127;
ahora usan la orden real de la aplicación y el lanzador del menú arranca la
aplicación sin `%f`. Publicado y registrado en `CHANGELOG.md`, con la
observación en `docs/bugs_en_observacion.md`.
El ciclo 397 corrigió R-2a7c9d54 (issue #218): el `.desktop` de la integración
de shell entregaba el paquete suelto (`Exec=<app> %f`) y `argparse` lo tomaba
por un subcomando, así que el doble clic en un `.iflapp`/`.asksome` terminaba
con el uso y el código 2; ahora pasa `--open-package %f`, el CLI acepta el
paquete suelto como esa acción y el diálogo «Paquete Abierto» lee los dos
formatos. Publicado y registrado en `CHANGELOG.md`, con la observación en
`docs/bugs_en_observacion.md`. Siguen bloqueados #86, #87, #88 y el
`WIN32: ACCESO DENEGADO` de #133, #131/#134 esperan perfilado en el equipo del
reporte y Q-046, Q-047 y Q-048 siguen pendientes de la decisión del propietario.
El ciclo 396 corrigió R-4a9c7e35 (issue #217): la integración de shell escribía
`Exec=packagemaker %f` y `python -m lib.native_shell --thumbnail`, órdenes que
no arrancan la aplicación compilada, y `--thumbnail` no estaba atendido.
El ciclo 395 cerró dos
hallazgos de auditoría interna —la integración de shell declaraba el icono con la
ruta relativa del `.mexf` y ningún archivo llegaba al tema de iconos
(R-5f8a2c36, issue #215), y un fallo de lectura del catálogo de idioma dejaba
la interfaz con la clave cruda hasta reiniciar (R-5c7e9a14, issue #216)—,
publicados y registrados en `CHANGELOG.md`; su observación se sigue en
`docs/bugs_en_observacion.md`.
