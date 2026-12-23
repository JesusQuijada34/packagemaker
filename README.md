# Influent Package Maker

<p align="center">
  <img src="assets/product_logo.png" alt="Influent Package Maker" width="120">
</p>

<p align="center">
  <strong>Crea, compila, inspecciona e instala paquetes de escritorio con FlatCube y BlindCube.</strong><br>
  Aplicación PyQt6 + CLI headless para Windows, Linux y macOS.
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white">
  <img alt="PyQt6" src="https://img.shields.io/badge/UI-PyQt6-41CD52?logo=qt&logoColor=white">
  <img alt="License" src="https://img.shields.io/badge/License-GPL--3.0-blue">
  <img alt="Tests" src="https://img.shields.io/badge/tests-pytest-0A9EDC">
</p>

## Tabla de contenido

- [Qué es](#qué-es)
- [Características](#características)
- [Requisitos](#requisitos)
- [Instalación](#instalación)
- [Uso rápido](#uso-rápido)
- [CLI](#cli)
- [Crear un proyecto](#crear-un-proyecto)
- [Compilar](#compilar)
- [Probar](#probar)
- [Desarrollo](#desarrollo)
- [Estructura del repositorio](#estructura-del-repositorio)
- [Skills para agentes](#skills-para-agentes)
- [Solución de problemas](#solución-de-problemas)
- [Convenciones](#convenciones)
- [Licencia](#licencia)

## Qué es

Influent Package Maker es una aplicación de escritorio y una herramienta de
línea de comandos para crear proyectos, compilarlos y empaquetarlos. La
interfaz usa PyQt6, una barra de título personalizada, tokens centralizados de
diseño y Roboto como primera opción tipográfica.

La aplicación incluye cinco áreas: **Crear**, **Compilar**, **Configuración**,
**MoonFix** y **Acerca de**. La compilación ofrece los motores **BlindCube v2**
(estándar) y **FlatCube v1** (legacy), con backends Nuitka, PyInstaller,
zipapp, cx_Freeze y PyOxidizer cuando están disponibles.

## Características

| Área | Qué aporta |
|---|---|
| **Crear** | Proyectos con nombre canónico, estructura obligatoria y plantillas. |
| **Compilar** | Build headless o con GUI, selección de motor y backend, sandbox aislado por proyecto. |
| **BlindCube v2** | Contenedor `.iflapp` con cabecera indexada, manifiesto, firma HMAC-SHA256 y payload cifrado. |
| **Tipografía en caliente** | La fuente elegida o automática se aplica de inmediato a QSS y widgets con `QFont` explícita, sin reiniciar. |
| **Diagnóstico de arranque** | El reporte de rendimiento separa el tiempo deliberado del splash del trabajo visible para evitar falsos positivos. |
| **FlatCube v1** | Sandbox básico para entornos portables; se conserva por compatibilidad. |
| **`.mexf` / `.asksome`** | Contrato YAML v1 declarativo, validación de metadatos, IDs, argumentos y assets. |
| **CLI headless** | Crear, compilar, inspeccionar, listar motores/backends y operar sin ventana. |
| **i18n** | 14 catálogos: es, en, fr, de, it, pt, nl, pl, tr, ru, zh, ja, ko y ar. |
| **UI** | Temas claro/oscuro, action bar estilo macOS, sidebar con indicador y tokens de diseño. |
| **AIDE** | Asistente integrado con proveedores, contexto de proyecto y configuración propia. |
| **Calidad** | Suite de pytest, `pyflakes`, `py_compile` y pruebas de estructura canónica. |

## Extensiones del sidebar

El sidebar y sus páginas se construyen desde manifiestos YAML
(`lib/addons/*.yaml`). Cualquier usuario puede añadir una página propia dejando
su manifiesto en `data/addons/` o instalándolo desde
**Configuración → Extensiones**. El formato, los campos, los ejemplos, los
iconos, las traducciones y las reglas de seguridad están en
[`docs/sidebar_extensions.md`](docs/sidebar_extensions.md).

## Capturas

| Crear | Compilar |
| --- | --- |
| <img src="assets/screenshots/gui-1.png" alt="Página Crear" width="440"> | <img src="assets/screenshots/gui-2.png" alt="Página Compilar" width="440"> |
| **Configuración** | **MoonFix** |
| <img src="assets/screenshots/gui-3.png" alt="Configuración" width="440"> | <img src="assets/screenshots/gui-4.png" alt="MoonFix" width="440"> |
| **Acerca de** | |
| <img src="assets/screenshots/gui-5.png" alt="Acerca de" width="440"> | |

## Requisitos

- **Python 3.10 o superior**.
- **Git**.
- **PyQt6** para la interfaz gráfica.
- En Linux, las bibliotecas de Qt: `libegl1`, `libgl1` y `libxkbcommon-x11-0`.
- Los backends externos (`nuitka`, `pyinstaller`, `cxfreeze`, `pyoxidizer`) son
  opcionales; `zipapp` siempre está disponible.

## Instalación

El release se distribuye como código fuente: todavía no hay instalador ni
binario nativo. La aplicación se ejecuta desde el repositorio.

### Linux

```bash
sudo apt-get update
sudo apt-get install -y libegl1 libgl1 libxkbcommon-x11-0 git python3-venv
git clone https://github.com/JesusQuijada34/packagemaker.git
cd packagemaker
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r lib/requirements.txt
python packagemaker.py
```

### macOS

```bash
brew install python git
git clone https://github.com/JesusQuijada34/packagemaker.git
cd packagemaker
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r lib/requirements.txt
python packagemaker.py
```

Si `leviathan-ui` no tiene rueda para tu versión de macOS, instala el resto de
dependencias y arranca igual: la interfaz incluye respaldo sin esa dependencia.

### Windows

```powershell
git clone https://github.com/JesusQuijada34/packagemaker.git
cd packagemaker
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r lib/requirements.txt
python packagemaker.py
```

### Sin interfaz gráfica

En un servidor, por SSH o en Termux:

```bash
python packagemaker.py --tui
python packagemaker.py --list-compilers
python packagemaker.py --list-engines
python packagemaker.py --inspect ruta/al/paquete.iflapp
```

## Uso rápido

```bash
# 1. Arranca la GUI
python packagemaker.py

# 2. O usa el CLI
python packagemaker.py --app-version
python packagemaker.py --list-engines
python packagemaker.py --list-compilers
```

## CLI

| Comando | Para qué |
|---|---|
| `python packagemaker.py --help` | Ayuda completa y ejemplos. |
| `python packagemaker.py --app-version` | Versión canónica de `details.xml`. |
| `python packagemaker.py --list-engines` | Motores FlatCube/BlindCube disponibles. |
| `python packagemaker.py --list-compilers` | Backends disponibles. |
| `python packagemaker.py --list-hardening` | Métodos de endurecimiento. |
| `python packagemaker.py --list-fonts` | Fuentes detectadas. |
| `python packagemaker.py --inspect <archivo>.iflapp` | Cabecera y metadatos del paquete. |
| `python packagemaker.py --inspect-json <archivo>` | Lo mismo, en JSON. |
| `python packagemaker.py --inspect-extract <dir> --inspect <archivo>` | Extrae icono y detalles de la cabecera a `<dir>`. |
| `python packagemaker.py --verify <archivo>.iflapp` | Comprueba integridad y firma del contenedor. |
| `python packagemaker.py --verify-json <archivo>` | Lo mismo, en JSON. |
| `python packagemaker.py --tui` | Interfaz de texto. |
| `python packagemaker.py --headless` | Acciones de shell sin ventana. |

## Crear un proyecto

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

Estructura obligatoria del proyecto: `details.xml`, `version.res`, `autorun`,
`autorun.bat`, `.storedetail`, `updater.py`, `config/settings.json` y los
marcadores `.container` de cada subdirectorio.

## Compilar

Cada motor fija su backend: BlindCube usa Nuitka y FlatCube usa PyInstaller.
Si se pasa `--engine`, un `--compiler` distinto se ignora con un aviso. Para
elegir el backend a mano (por ejemplo `zipapp`, que sólo necesita la stdlib)
hay que omitir `--engine`.

### BlindCube v2 (estándar)

```bash
python packagemaker.py --buildthis ruta/al/proyecto \
  --engine blindcube --output dist/
```

### FlatCube v1 (legacy)

```bash
python packagemaker.py --buildthis ruta/al/proyecto \
  --engine flatcube
```

### Backend explícito para CI

```bash
python packagemaker.py --buildthis ruta/al/proyecto \
  --compiler zipapp --output dist/
```

### Subcomando `compile`

```bash
python packagemaker.py compile \
  --shortname "mi-app" --publisher "Influent" --version "1.0" \
  --engine blindcube
```

`--shortname` basta para localizar el proyecto: los metadatos salen de su
`details.xml` y `--name` es opcional.

Los flags del build (`--engine`, `--compiler`, `--output`, `--platform`,
`--password`, `--no-sandbox`, `--dropper`, `--harden`) funcionan antes o
después del subcomando `compile`.

### Backends

| Backend | Nota |
|---|---|
| `nuitka` | Por defecto; traduce a C/C++. |
| `pyinstaller` | Empaqueta bytecode. |
| `zipapp` | Stdlib, siempre disponible; el más seguro para CI. |
| `cxfreeze` | Requiere herramienta externa. |
| `pyoxidizer` | Requiere herramienta externa. |

### Paquete del repositorio

```bash
python scripts/ci_build.py
```

Genera `dist/<publisher>.<app>.<version>-<platform>.iflapp` desde `details.xml`
con `pack_iflapp()`. No es un ZIP: es el contenedor `.iflapp` v2.

### Verificar

```bash
python packagemaker.py --verify dist/<archivo>.iflapp
python packagemaker.py --verify-json dist/<archivo>.iflapp
python packagemaker.py --inspect dist/<archivo>.iflapp
```

`--verify` comprueba el digest del payload, el de las secciones en claro
(icono y `details.xml`) y la firma HMAC-SHA256, y sale con código 1 si algo no
cuadra. `--inspect` sólo lee la cabecera: sirve para ver la identidad, no para
confiar en el archivo.

## Probar

```bash
QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q
python -m pyflakes $(git ls-files '*.py')
python -m py_compile $(git ls-files '*.py')
```

Pruebas dirigidas:

```bash
QT_QPA_PLATFORM=offscreen python -m pytest tests/test_canonical_law_and_structure.py -q
QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q -k "cli or splash"
```

## Desarrollo

```bash
python -m pip install -r lib/requirements-dev.txt
QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q
python -m pyflakes $(git ls-files '*.py')
python -m py_compile $(git ls-files '*.py')
```

Para regenerar las capturas sin hardware gráfico:

```bash
QT_QPA_PLATFORM=offscreen python scripts/capture_screenshots.py
```

Herramientas de terminal:

```bash
python scripts/watch_main.py --once          # último commit/CI de main
python scripts/watch_and_act.py --run-tests  # reacciona a cada push
python scripts/oh_chat.py status             # estado de OpenHands
```

## Estructura del repositorio

| Ruta | Contenido |
|---|---|
| `packagemaker.py` | Entrada de la GUI y del CLI. |
| `lib/` | Núcleo: UI, datos, proyecto, i18n, reportes y utilidades. |
| `lib/blindcubeEngine/` | BlindCube v2: build, sandbox, `.iflapp`, hardening y addons. |
| `lib/flatcubeEngine/` | FlatCube v1. |
| `lib/makeselfEngine/` | Plantillas y soporte makeself. |
| `source/qss/` | Plantillas QSS por control. |
| `lang/` | 14 catálogos de idioma. |
| `tests/` | Suite de pytest. |
| `scripts/` | Build, capturas, escritorio VNC y herramientas de terminal. |
| `tools/` | Generadores de traducciones y utilidades de desarrollo. |
| `docs/` | Cola de bugs, índice de resueltos y archivo histórico. |
| `assets/` | Iconos, logo, splash y capturas. |

## Skills para agentes

Las skills viven en `.agents/skills/` y se cargan automáticamente. Cada una
incluye comandos y rutas reales del repositorio.

| Skill | Cuándo usarla |
|---|---|
| `detective` | Investigar un bug, reproducirlo y encontrar la causa raíz. |
| `ceo` | Priorizar el trabajo por impacto, urgencia, esfuerzo y riesgo. |
| `owner-proxy` | Decidir y autoaprobar en nombre del propietario con restricciones duras. |
| `package-lifecycle` | Crear, desarrollar, editar, compilar y probar proyectos/paquetes. |
| `compiler` | Compilar FlatCube/BlindCube, elegir backend y diagnosticar el build. |
| `testing` | Suite completa, offscreen, `pyflakes`, `py_compile` y pruebas dirigidas. |
| `debugging` | Método de solución de problemas y cierre con changelog. |
| `release` | Versión canónica, ambos formatos, pruebas, tag y publicación. |
| `i18n` | Traducir la interfaz y el CLI sin dejar literales. |
| `ui-theme` | Tokens, QSS, temas claro/oscuro, action bar y capturas. |
| `cli` | Crear, compilar, inspeccionar y operar sin GUI. |
| `repo-maintenance` | issues de GitHub, `CHANGELOG.md` y ciclo pull/push/revisión. |

## Automatización de issues

La app crea issues con la etiqueta `app-report` y la GitHub App `openhands-ai`
entrega los eventos `issues` e `issue_comment`. Si un bot no reacciona, revisa
la automatización antes de tocar la app:

```bash
python scripts/setup_issues_automation.py list
python scripts/setup_issues_automation.py show <id>
python scripts/setup_issues_automation.py runs <id>
```

Para reemplazar una automatización que apunta a un plugin local en `/tmp`:

```bash
export OPENHANDS_API_KEY="..."
python scripts/setup_issues_automation.py replace ac8c88e1-3da9-46a3-b0ed-06eb1338547c --yes
```

El reemplazo es un prompt preset permanente, sin plugins locales. Detalle:
[`automation/issues-bot/README.md`](automation/issues-bot/README.md).

## Solución de problemas

| Síntoma | Solución |
|---|---|
| `ModuleNotFoundError: PyQt6` | `python -m pip install -r lib/requirements.txt`. |
| `libGL.so.1` o `xcb` en Linux | `sudo apt-get install -y libegl1 libgl1 libxkbcommon-x11-0`. |
| No hay pantalla | `QT_QPA_PLATFORM=offscreen` o `python packagemaker.py --tui`. |
| `leviathan-ui` no instala | Instala el resto y arranca: hay respaldo sin esa dependencia. |
| Nuitka falla en Linux | Instala `patchelf` o compila sin `--engine` con `--compiler zipapp`. |
| El build aislado tarda | `PM_BUILD_ISOLATION=0` para pruebas locales. |
| Las pruebas de UI se saltan | Falta PyQt6; instálalo para ejecutarlas de verdad. |
| No aparece el paquete | Revisa `dist/`, el `--output` y el código de salida. |

## Convenciones

- El trabajo se hace directamente sobre `main`; **no se crean ramas**.
- No se usa `git rebase` ni `git push --force`.
- `lib/design_tokens.py` es la fuente única de paleta, tipografía, radios y
  espaciados.
- Los QSS se editan en `source/qss/*.qss`, no en el `.py`.
- Toda acción de shell debe funcionar también en modo headless.
- Todo cambio funcional lleva prueba y entrada en `CHANGELOG.md`.
- Los bugs resueltos se archivan en `CHANGELOG.md` y el detalle vive
  en `CHANGELOG.md`.

## Licencia

Este proyecto se distribuye bajo la **GNU General Public License v3.0**.
Consulta [`LICENSE`](LICENSE) para el texto completo.

---

<p align="center">
  Hecho con PyQt6 y cariño por <a href="https://github.com/JesusQuijada34">JesusQuijada34</a>.
</p>
