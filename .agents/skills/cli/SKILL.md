---
name: cli
description: Usar el CLI headless de Package Maker: crear, compilar, inspeccionar, listar motores y backends, y operar sin interfaz gráfica.
---

# CLI

## Información

```bash
python packagemaker.py --help
python packagemaker.py --app-version
python packagemaker.py --list-engines
python packagemaker.py --list-compilers
python packagemaker.py --list-hardening
python packagemaker.py --list-fonts
```

## Crear

```bash
python packagemaker.py create \
  --name "Mi App" --shortname "mi-app" \
  --author "JesusQuijada34" --publisher "Influent" \
  --version "1.0" --platform win
```

`--platform` acepta `win`, `linux` o `all`.

## Compilar

```bash
python packagemaker.py compile \
  --name "Mi App" --shortname "mi-app" \
  --publisher "Influent" --version "1.0" \
  --engine blindcube --compiler zipapp

python packagemaker.py --buildthis ruta/al/proyecto \
  --engine blindcube --compiler zipapp --output dist/
```

## Inspeccionar

```bash
python packagemaker.py --inspect dist/<archivo>.iflapp
python packagemaker.py --inspect-json dist/<archivo>.iflapp
python packagemaker.py --inspect-extract dist/<archivo>.iflapp /tmp/salida
```

## Modo sin ventana

```bash
python packagemaker.py --tui
python packagemaker.py --headless
```

Cualquier acción nueva "de shell" debe añadirse a la lista headless de `main()`
en `packagemaker.py`, o el flujo seguirá como si fuera una ventana.

## Pruebas

```bash
QT_QPA_PLATFORM=offscreen python -m pytest \
  tests/test_cli_headless_actions.py \
  tests/test_cli_compile_backend_options.py \
  tests/test_cli_subcommand_flag_placement.py \
  tests/test_cli_version_reporting.py -q
```
