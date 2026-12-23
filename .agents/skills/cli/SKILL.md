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
  --shortname "mi-app" --publisher "Influent" --version "1.0" \
  --engine blindcube

python packagemaker.py --buildthis ruta/al/proyecto \
  --engine blindcube --output dist/

# Backend elegido a mano: se omite --engine
python packagemaker.py --buildthis ruta/al/proyecto \
  --compiler zipapp --output dist/
```

Cada motor fija su backend (BlindCube → `nuitka`, FlatCube → `pyinstaller`); si
se pasa `--engine`, un `--compiler` distinto se ignora con un aviso.

`compile` lee los metadatos del propio `details.xml`: `--shortname` basta para
localizar el proyecto y `--name` es opcional (sólo se usa si falta
`--shortname`). `--publisher` es una pista de búsqueda; sin él se busca por app
y versión.

## Inspeccionar

```bash
python packagemaker.py --inspect dist/<archivo>.iflapp
python packagemaker.py --inspect-json dist/<archivo>.iflapp
python packagemaker.py --inspect-extract /tmp/salida --inspect dist/<archivo>.iflapp
python packagemaker.py --verify dist/<archivo>.iflapp
python packagemaker.py --verify-json dist/<archivo>.iflapp
```

`--verify` comprueba el digest del payload, el de las secciones en claro y la
firma HMAC-SHA256 sin extraer nada; sale con código 1 si el paquete fue
manipulado. `--inspect` sólo lee la cabecera.

## Reparar

```bash
python packagemaker.py moonfix --project <carpeta> --headless
```

`--project` basta: la identidad (publisher, app, versión y plataforma) sale del
nombre canónico de la carpeta y, si existe, de `details.xml`; `--name` y
`--shortname` sólo son el respaldo. Sin ruta ni identidad el comando sale con
código 1 y explica qué falta. `repair` es el alias del subcomando.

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
