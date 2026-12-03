# Extensiones del sidebar

PackageMaker construye su sidebar y sus páginas desde **manifiestos YAML**: cada
entrada visible —Crear, Compilar, Configuración, MoonFix, Report, Ayuda, AIDE,
Perfil, Acerca de— es un addon declarado en `lib/addons/<id>.yaml`. La misma
mecánica sirve para instalar extensiones propias sin tocar `packagemaker.py`.

- Manifiestos incluidos: `lib/addons/*.yaml`.
- Extensiones instaladas por el usuario: `data/addons/*.yaml`.
- Motor de carga y validación: `lib/addons_engine.py`.
- Instalación desde la interfaz: **Configuración → Extensiones**.

El primero que define un `id` gana: una extensión de `data/addons/` nunca puede
suplantar una entrada incluida.

## Manifiesto mínimo

```yaml
id: mi_pagina
order: 35
section: tools
label: sidebar.mi_pagina
description: sidebar_desc.10
icon: config
builder: build_mi_pagina_page
```

| Campo | Obligatorio | Descripción |
|---|---|---|
| `id` | Sí | Identificador estable: minúsculas, dígitos y `_`. Debe coincidir con el nombre del fichero (`mi_pagina.yaml`). |
| `order` | No (100) | Posición dentro de su sección. Los huecos de 10 en 10 dejan sitio para insertar addons ajenos. |
| `section` | No (`tools`) | `main` (arriba), `tools` (bloque de herramientas) o `footer` (junto a «Acerca de»). |
| `label` | Sí | Clave de i18n del texto del sidebar (`sidebar.<id>`). Nunca texto literal. |
| `description` | No | Clave de i18n de la descripción inferior (`sidebar_desc.<n>`). |
| `icon` | No (`id`) | Nombre del icono en `lib/app_icons.py`. Si no existe, cae al icono `about`. |
| `builder` | Uno de los tres | Método de `PackageTodoGUI` que devuelve el `QWidget` de la página. |
| `class` | Uno de los tres | `ruta.del.modulo:Clase`; se instancia sin argumentos y debe ser un `QWidget`. |
| `plugin` | Uno de los tres | Ruta (relativa al manifiesto) a un `.py` que define `build(host)`. |
| `enabled` | No (`true`) | `false` deja el addon fuera del sidebar sin borrar el fichero. |
| `requires` | No | Módulos que deben importarse para cargar el addon. |

Sólo puede haber **uno** de `builder`, `class` o `plugin`.

## Ejemplo con plugin

`data/addons/mi_pagina.yaml`:

```yaml
id: mi_pagina
order: 35
section: tools
label: sidebar.mi_pagina
description: sidebar_desc.10
icon: config
plugin: mi_pagina.py
```

`data/addons/mi_pagina.py`:

```python
from PyQt6.QtWidgets import QLabel, QVBoxLayout, QWidget


def build(host):
    page = QWidget()
    layout = QVBoxLayout(page)
    layout.addWidget(QLabel("Mi extensión"))
    layout.addStretch()
    return page
```

`host` es la ventana (`PackageTodoGUI`): desde el plugin se puede leer
`host.settings_panel`, `host.stack` o cualquier método público.

## Textos y traducciones

`label` y `description` son **claves**, no texto. Añade la entrada a `lang/es.json`
(fuente de verdad) y a `lang/en.json`, y después regenera los demás idiomas:

```bash
python -m tools.generate_lang_files
```

Si la clave falta en un catálogo, la interfaz muestra el identificador crudo. La
suite (`tests/test_i18n_curated.py`) comprueba que toda clave usada por `tr()`
existe en español e inglés y tiene traducción propia en el resto de idiomas.

## Iconos

Los iconos son SVG con un marcador de color (`{ACCENT}`) que se sustituye por el
tema vigente. Para un icono propio, añádelo al diccionario `ICONS_SVG` de
`lib/app_icons.py` con la misma forma que los existentes:

```python
"mi_icono": f"""<svg width="64" height="64" stroke-width="1.5" viewBox="0 0 24 24"
 fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M4 12H20" stroke="{ACCENT}" stroke-linecap="round"/>
</svg>""",
```

Un icono desconocido no rompe la ventana: `get_sidebar_icon()` cae al de
«Acerca de». En tema claro el icono se repinta con `SIDEBAR_TEXT_GRAY`; el
`SidebarItem` guarda la clave para poder repintarlo al cambiar de tema.

## Validación y diagnóstico

- `parse_manifest()` valida cada campo y nombra el fichero en el error.
- En carga normal un manifiesto roto se ignora y la aplicación sigue abriendo;
  el motivo queda en `Addon.skipped`.
- Con `strict=True` (tests y herramientas) el error se propaga.
- Sin `PyYAML` se usan los addons integrados (`DEFAULT_ADDONS`) en vez de dejar
  el sidebar vacío.

Errores habituales:

| Mensaje | Causa |
|---|---|
| `falta el campo obligatorio 'id'` | Falta un campo requerido. |
| `'id' debe coincidir con el nombre del fichero` | `id: report` dentro de `mi_pagina.yaml`. |
| `'section' debe ser uno de main, tools, footer` | Sección desconocida. |
| `usa sólo uno de builder, class o plugin` | Hay dos estrategias de construcción. |
| `el host no tiene build_x_page()` | `builder` mal escrito o página no implementada. |

## Seguridad

- Instalar un manifiesto es seguro por sí mismo: sólo declara una página.
- `class` y `plugin` **ejecutan código Python**. Instala únicamente extensiones
  de confianza y revisa el `.py` antes de copiarlo a `data/addons/`.
- El aviso de la tarjeta **Configuración → Extensiones** recuerda esta regla.
- La aplicación no descarga extensiones: siempre se instalan desde un fichero
  local elegido por el usuario.

## Estructura de la página de Configuración

El panel de Configuración agrupa sus tarjetas por áreas (`General`, `Interfaz`,
`Actualizaciones y red`, `Avanzado`). La tarjeta **Carpetas y datos** abre
`data/`, la carpeta de proyectos y `data/addons/`, donde viven las extensiones
instaladas. El botón **Ver documentación** de la tarjeta Extensiones abre este
mismo documento.
