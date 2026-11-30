# Influent Package Maker

Influent Package Maker es una aplicación PyQt6 para crear, compilar, inspeccionar e instalar paquetes `.iflapp`. La interfaz usa una barra de título personalizada, tokens centralizados de diseño y Roboto como primera opción tipográfica.

## Estado actual

La aplicación incluye cinco áreas principales: Crear, Compilar, Configuración, MoonFix y Acerca de. La compilación ofrece backends Nuitka, PyInstaller, zipapp, cx_Freeze y PyOxidizer cuando están disponibles. El contenedor `.iflapp` v2 incorpora manifiesto, verificación y extracción segura.

La integración `.mexf`/`.asksome` usa ahora un contrato YAML v1 declarativo, con validación de metadatos, IDs, argumentos y rutas de assets. `example.mexf` se conserva como JSON legacy detectable y migrable explícitamente. `.asksome` es un contenedor determinista con manifiesto, digest, firma local y extracción segura; no ejecuta comandos heredados como shell sin validación.

## Capturas

| Crear | Compilar |
| --- | --- |
| <img src="assets/screenshots/gui-1.png" alt="Página Crear" width="440"> | <img src="assets/screenshots/gui-2.png" alt="Página Compilar" width="440"> |
| **Configuración** | **MoonFix** |
| <img src="assets/screenshots/gui-3.png" alt="Configuración" width="440"> | <img src="assets/screenshots/gui-4.png" alt="MoonFix" width="440"> |
| **Acerca de** | |
| <img src="assets/screenshots/gui-5.png" alt="Acerca de" width="440"> | |

## Instalación

PackageMaker es una aplicación de escritorio (PyQt6). Todavía **no hay
instalador ni binario nativo**: el artefacto del release es un ZIP con el
código fuente, así que la aplicación se ejecuta desde el código. Requisitos
comunes: **Python 3.10 o superior** y **Git**.

### macOS

En la ley de nombres del proyecto, macOS se normaliza a la plataforma
`Danenone` (igual que Linux). Pasos:

```bash
# 1. Python 3 y Git (Homebrew); también vale el instalador de python.org
brew install python git

# 2. Clona el repositorio
git clone https://github.com/JesusQuijada34/packagemaker.git
cd packagemaker

# 3. Entorno virtual y dependencias
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r lib/requirements.txt

# 4. Arranca la aplicación
python packagemaker.py
```

Si `leviathan-ui` no tiene rueda para tu versión de macOS, instala el resto de
dependencias y arranca igual: la interfaz incluye respaldo sin esa dependencia.

```bash
python -m pip install PyQt6 Requests PyYAML Pillow cryptography nuitka ordered-set zstandard pyinstaller
python packagemaker.py
```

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

### Sin interfaz gráfica

En un servidor, por SSH o en Termux la aplicación arranca en modo texto:

```bash
python packagemaker.py --tui
python packagemaker.py --list-compilers
python packagemaker.py --inspect ruta/al/paquete.iflapp
```

## Desarrollo

```bash
python -m pip install -r lib/requirements-dev.txt
QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q
python -m py_compile $(git ls-files '*.py')
python -m pyflakes $(git ls-files '*.py')
```

Para inspeccionar la interfaz sin hardware gráfico se puede regenerar el conjunto de capturas con:

```bash
QT_QPA_PLATFORM=offscreen python scripts/capture_screenshots.py
```

## Convenciones

- El trabajo se realiza directamente sobre `main`.
- `lib/design_tokens.py` es la fuente única de paleta, tipografía, radios y espaciados.
- Las ventanas y diálogos usan titlebar personalizada y botones SVG del proyecto.
- Las acciones de shell y compilación deben funcionar también en modo headless.
- Los cambios de interfaz deben incluir regresiones automatizadas y conservar fallback cuando PyQt6 o `leviathan_ui` no estén disponibles.
