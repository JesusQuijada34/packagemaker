---
name: package-lifecycle
description: Ciclo completo de proyectos y paquetes de Influent Package Maker: crear, desarrollar, editar, compilar y probar un proyecto y sus paquetes .iflapp/.blindkpkg. Úsala cuando haya que trabajar de principio a fin con un proyecto o paquete.
---

# Ciclo de proyecto y paquete

## Objetivo

Llevar un proyecto desde la creación hasta un paquete verificado, sin romper la
ley de nombres, la estructura obligatoria ni la compatibilidad.

## 1. Crear

GUI: página **Crear**.

CLI:

```bash
python packagemaker.py create \
  --name "Mi App" --shortname "mi-app" \
  --author "JesusQuijada34" --publisher "Influent" \
  --version "1.0" --platform win
```

`--platform` acepta `win`, `linux` o `all`. El nombre canónico es
`publisher.appname.vX.x[.z]-YY.MM-HH.MM-Platform`; las únicas plataformas son
`Danenone`, `Knosthalij` y `AlphaCube`. La autoridad es
`lib/projectNameFormatter.py`.

Estructura obligatoria: `details.xml`, `version.res`, `autorun`,
`autorun.bat`, `.storedetail`, `updater.py`, `config/settings.json` y los
marcadores `.container` de cada subdirectorio.

## 2. Desarrollar y editar

- Lee `AGENTS.md` antes de tocar la UI o el motor.
- `lib/design_tokens.py` es la única fuente de colores, radios y tipografía.
- Los QSS viven en `source/qss/*.qss`; edita el `.qss`, no el `.py`.
- Añade o actualiza pruebas en `tests/` para cada cambio funcional.
- No crees ramas: trabaja y publica en `main`.

## 3. Compilar

BlindCube v2 (estándar):

```bash
python packagemaker.py --buildthis ruta/al/proyecto \
  --engine blindcube
```

FlatCube v1 (legacy):

```bash
python packagemaker.py --buildthis ruta/al/proyecto \
  --engine flatcube
```

Subcomando `compile`:

```bash
python packagemaker.py compile \
  --name "Mi App" --shortname "mi-app" \
  --publisher "Influent" --version "1.0" \
  --engine blindcube
```

Cada motor fija su backend (BlindCube → `nuitka`, FlatCube → `pyinstaller`), así
que `--compiler` sólo elige backend cuando se omite `--engine` (por ejemplo
`--compiler zipapp`, que sólo necesita la stdlib).

Backends: `nuitka` (por defecto), `pyinstaller`, `zipapp` (siempre disponible),
`cxfreeze`, `pyoxidizer`. Comprueba con `--list-compilers` y `--list-engines`.

El paquete propio del repositorio se genera con:

```bash
python scripts/ci_build.py
```

## 4. Probar

```bash
QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q
python -m pyflakes $(git ls-files '*.py')
python -m py_compile $(git ls-files '*.py')
```

## 5. Verificar el paquete

```bash
python packagemaker.py --inspect dist/<archivo>.iflapp
python packagemaker.py --inspect-json dist/<archivo>.iflapp
```

Comprueba cabecera, identidad, firma y que el payload no filtre texto en claro.
`tests/test_canonical_law_and_structure.py` ejerce el ciclo completo.

## 6. Cerrar

- Registra el cambio en `CHANGELOG.md` antes de cerrar el issue.
- Comenta el resultado en el issue y ciérralo cuando esté probado y publicado.
- Commit descriptivo y push a `main`; nunca force push.
