---
name: compiler
description: Compilar proyectos y paquetes de Package Maker con los motores FlatCube y BlindCube, elegir backend, verificar la salida y diagnosticar fallos de build.
---

# Compilador

## Motores

| Motor | Estado | Uso |
|---|---|---|
| `blindcube` | v2, estándar | Paquete `.iflapp` con cabecera, manifiesto, firma y payload cifrado. |
| `flatcube` | v1, legacy | Sandbox básico; no recibe soporte nuevo. |

## Backends

| Backend | Nota |
|---|---|
| `nuitka` | Por defecto; traduce a C/C++. |
| `pyinstaller` | Empaqueta bytecode. |
| `zipapp` | Stdlib, siempre disponible; el más seguro para CI. |
| `cxfreeze` | Requiere herramienta externa. |
| `pyoxidizer` | Requiere herramienta externa. |

Comprueba el estado real:

```bash
python packagemaker.py --list-engines
python packagemaker.py --list-compilers
python packagemaker.py --list-hardening
```

## Compilar

```bash
# Proyecto existente con el backend por defecto del motor
python packagemaker.py --buildthis ruta/al/proyecto \
  --engine blindcube --output dist/

# Elegir backend sin fijar motor (el motor se resuelve por el backend)
python packagemaker.py --buildthis ruta/al/proyecto \
  --compiler zipapp --output dist/

# Subcomando compile
python packagemaker.py compile \
  --name "Mi App" --shortname "mi-app" \
  --publisher "Influent" --version "1.0" \
  --compiler zipapp

# Alias legacy
python packagemaker.py --compile-project ruta/al/proyecto \
  --engine flatcube
```

Los flags del build (`--engine`, `--compiler`, `--output`, `--platform`,
`--password`, `--no-sandbox`, `--dropper`, `--harden`) funcionan antes o
después del subcomando `compile`.

`--engine` fija el backend del motor (BlindCube → `nuitka`, FlatCube →
`pyinstaller`), así que manda sobre `--compiler`. Si se piden los dos y no
coinciden, el build usa el del motor y el CLI lo avisa con
`cli.warn_engine_backend`; para usar otro backend, omite `--engine`.

## Paquete del repositorio

```bash
python scripts/ci_build.py
```

Genera `dist/<publisher>.<app>.<version>-<platform>.iflapp` desde `details.xml`
con `pack_iflapp()`. No es un ZIP: es el contenedor `.iflapp` v2.

## Verificar

```bash
python packagemaker.py --inspect dist/<archivo>.iflapp
python packagemaker.py --inspect-json dist/<archivo>.iflapp
```

Pruebas útiles:

```bash
QT_QPA_PLATFORM=offscreen python -m pytest \
  tests/test_canonical_law_and_structure.py \
  tests/test_cli_compile_backend_options.py \
  tests/test_build_validation.py \
  tests/test_build_sandbox.py -q
```

## Diagnóstico

- **Nuitka falla en Linux:** instala `patchelf` o compila sin `--engine` con
  `--compiler zipapp` (con `--engine` el backend del motor manda).
- **Backend no disponible:** `resolve_backend()` cae a Nuitka → PyInstaller →
  zipapp; comprueba `--list-compilers`.
- **Build aislado:** `lib/blindcubeEngine/build_sandbox.py` crea
  `<proyecto>/build/pm-sandbox/<backend>/venv`. `PM_BUILD_ISOLATION=0` lo
  desactiva para pruebas. Las líneas del `requirements.txt` del proyecto se
  limpian en `lib/requirement_lines.py` (comentarios en línea y rutas de
  `-r`/`-e` resueltas contra el proyecto): no las pases crudas a `pip`.
- **`.env` del proyecto:** `lib/blindcubeEngine/build_preflight.py` lo detecta y
  pide confirmación; en headless usa las opciones documentadas.
- **Sin salida:** revisa `dist/`, el `--output` pedido y el código de salida.
