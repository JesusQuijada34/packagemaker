# -*- coding: utf-8 -*-
"""Datos de entorno que acompañan a un reporte de bug.

Lo que se envía aquí sale de la máquina del usuario, así que la regla es
recolectar sólo lo que sirve para diagnosticar y nunca lo que identifica a la
persona: ni rutas, ni nombre de usuario del sistema, ni variables de entorno,
ni credenciales. ``sanitize`` se aplica al texto libre antes de publicarlo.
"""

from __future__ import annotations

import hashlib
import os
import platform
import re
import shutil
import subprocess
import sys
import uuid
from pathlib import Path
from typing import Any, Dict, Optional

_REPO_ROOT = Path(__file__).resolve().parent.parent

# Rutas absolutas POSIX y Windows (con \ o /), recursos UNC y URLs ``file://``.
# El bloque entre comillas va primero para conservar los espacios de una ruta
# como ``"C:\Program Files\App\app.exe"``; sin él sólo se ocultaba la primera
# palabra y el resto de la ruta quedaba en el reporte.
_ABSOLUTE_PATH_RE = re.compile(
    r"(?<![\w:/~])(?:"
    r"file://[^\s'\"]+"
    r"|[\"'](?:[A-Za-z]:[\\/]|\\\\|/)[^\"']*[\"']"
    r"|[A-Za-z]:[\\/][^\s'\"]+"
    r"|\\\\[^\s'\"]+"
    r"|/(?:[\w.\-]+/)*[\w.\-]+"
    r")"
)
# Valores con pinta de credencial dentro de texto libre. La clave puede ir
# suelta (``token=abc``), entrecomillada como en JSON/YAML
# (``"api_key": "sk-…"``) o compuesta (``client_secret``,
# ``aws_secret_access_key``, ``access_token``): el nombre se compone de
# segmentos y la palabra de credencial tiene que ser uno de ellos, así que un
# valor como ``tokenizer: 42`` no se toca. El lookbehind impide empezar dentro
# de un nombre ya recorrido: sin él cada posición de un token largo volvía a
# buscar la palabra y el saneado de 20 000 caracteres tardaba segundos. Sin
# cubrir las comillas, un JSON pegado en un reporte o en el contexto de AIDE
# salía con la clave intacta. Un valor entrecomillado se oculta entero, aunque
# lleve espacios (una contraseña puede tenerlos) o comillas escapadas.
_SECRET_RE = re.compile(
    r"(?i)(?P<head>(?<![\w.-])"
    r"(?:[A-Za-z0-9]+[_.-])*"
    r"(?:token|password|passwd|secret|api[_.-]?key|private[_.-]?key)"
    r"(?:[_.-][A-Za-z0-9]+)*"
    r"\b[\"']?\s*[=:]\s*)"
    r"(?:\"(?P<double>(?:\\.|[^\"\\])*)\"|'(?P<single>[^']*)'|"
    r"(?P<bare>[^\s\"',;}\]]+))"
)
# ``Authorization: Bearer <token>`` (o ``Basic`` con las credenciales en
# base64) no nombra la clave.
_AUTH_SCHEME_RE = re.compile(
    r"(?i)\b((?:Bearer|Basic)\s+)[A-Za-z0-9._~+/=\-]{8,}"
)
# Credenciales embebidas en la URL: ``https://usuario:contraseña@host``.
_URL_CREDENTIALS_RE = re.compile(
    r"(?i)\b([a-z][a-z0-9+.-]*://[^/\s:@]+:)([^@\s/]+)(@)"
)
# Bloques PEM de clave privada. Se oculta el bloque entero; si el reporte lo
# trae truncado (sin la línea ``END``) se oculta lo que quede, porque una clave
# a medias sigue siendo una clave.
_PRIVATE_KEY_RE = re.compile(
    r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----"
    r".*?(?:-----END (?:[A-Z0-9 ]+ )?PRIVATE KEY-----|\Z)",
    re.DOTALL,
)
# Tokens con prefijo propio que aparecen sin nombre de clave en un log o en un
# archivo de configuración. Los de GitHub ya se cubrían; el resto de proveedores
# (Slack, Google, AWS, GitLab, npm, Hugging Face, OpenAI, Anthropic y Stripe) se
# publicaban intactos en el issue, en la telemetría y en el contexto de AIDE.
# Un token de bot de Telegram y una URL de webhook de Discord no llevan prefijo
# que los distinga de un identificador: se reconocen por su forma (un bot de
# Telegram es ``<id de 8-10 dígitos>:<35 caracteres>``). Los de SendGrid,
# DigitalOcean y el flujo OAuth de Google sí llevan prefijo, pero no estaban.
_BARE_TOKEN_RE = re.compile(
    r"(?<![A-Za-z0-9_-])(?:"
    r"gh[pousr]_[A-Za-z0-9]{16,}"
    r"|github_pat_[A-Za-z0-9_]{20,}"
    r"|glpat-[A-Za-z0-9_-]{20,}"
    r"|npm_[A-Za-z0-9]{30,}"
    r"|hf_[A-Za-z0-9]{30,}"
    r"|xox[abposr]-[A-Za-z0-9-]{10,}"
    r"|AIza[0-9A-Za-z_-]{30,}"
    r"|(?:AKIA|ASIA)[0-9A-Z]{16}"
    r"|sk-(?:ant-|proj-|svcacct-)?[A-Za-z0-9_-]{20,}"
    r"|[sr]k_(?:live|test)_[A-Za-z0-9]{20,}"
    r"|\d{8,10}:[A-Za-z0-9_-]{30,}"
    r"|(?:ptb\.|canary\.)?discord(?:app)?\.com/api/webhooks/\d+/[A-Za-z0-9_-]+"
    r"|SG\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{16,}"
    r"|dop_v1_[0-9a-f]{64}"
    r"|ya29\.[A-Za-z0-9._-]{20,}"
    r")(?![A-Za-z0-9_-])"
)
# JSON Web Token: cabecera y carga en base64url separadas por puntos.
_JWT_RE = re.compile(
    r"(?<![A-Za-z0-9_-])eyJ[A-Za-z0-9_-]{8,}"
    r"\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}(?![A-Za-z0-9_-])"
)
_MAX_TEXT_CHARS = 20000

#: Valor interno cuando un dato no se puede leer. Se traduce sólo al mostrarlo:
#: ``fingerprint`` usa ``_app_version()`` en crudo y un texto cambiante por
#: idioma rompería la deduplicación de fallos repetidos.
_UNKNOWN = "desconocida"

#: El commit no cambia mientras la aplicación corre, pero el panel de Reportes
#: llama a ``collect_environment()`` en cada refresco (y al construirse). Sin
#: memoizar, cada refresco lanzaba ``git rev-parse`` y en Windows ese proceso
#: se paga durante el arranque.
_git_commit_cache: Dict[str, str] = {}


def _redact_secret(match: "re.Match[str]") -> str:
    """Conserva la clave y las comillas; oculta sólo el valor."""
    head = match.group("head")
    if match.group("double") is not None:
        return f'{head}"<redacted>"'
    if match.group("single") is not None:
        return f"{head}'<redacted>'"
    return f"{head}<redacted>"


def redact_secrets(value: str) -> str:
    """Sustituye credenciales reconocibles por ``<redacted>``.

    Lo comparten los dos caminos de reporte (``report_telemetry`` y
    ``errorReporter``) y el contexto de AIDE: antes cada uno tenía su copia del
    patrón y ambos dejaban pasar las claves entrecomilladas de un JSON.
    """
    value = _PRIVATE_KEY_RE.sub("<redacted>", value)
    value = _SECRET_RE.sub(_redact_secret, value)
    value = _AUTH_SCHEME_RE.sub(r"\1<redacted>", value)
    value = _URL_CREDENTIALS_RE.sub(r"\1<redacted>\3", value)
    value = _JWT_RE.sub("<redacted>", value)
    return _BARE_TOKEN_RE.sub("<redacted>", value)


def sanitize(text: str, home: Optional[str] = None) -> str:
    """Quita rutas absolutas y credenciales de un texto libre."""
    value = str(text or "")
    home_path = home or _home()
    if home_path and home_path not in ("~", "/"):
        value = value.replace(home_path, "~")
        value = value.replace(home_path.replace("\\", "/"), "~")
    value = redact_secrets(value)
    value = _ABSOLUTE_PATH_RE.sub("<path>", value)
    return value[:_MAX_TEXT_CHARS]


def _home() -> str:
    try:
        return str(Path.home())
    except Exception:
        return ""


def _app_version() -> str:
    try:
        from lib.cliHandler import __version__

        return str(__version__ or _UNKNOWN)
    except Exception:
        return _UNKNOWN


def _git_commit() -> str:
    """Commit del repo si se ejecuta desde el árbol de trabajo.

    Sin ``git`` o en una instalación congelada no hay commit que reportar: es
    un dato informativo, no un requisito. Se consulta una sola vez por sesión.
    """
    if "value" in _git_commit_cache:
        return _git_commit_cache["value"]
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=str(_REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
        commit = (result.stdout or "").strip()
        commit = commit if re.fullmatch(r"[0-9a-f]{4,40}", commit) else ""
    except (OSError, subprocess.SubprocessError):
        commit = ""
    _git_commit_cache["value"] = commit
    return commit


def _os_version() -> str:
    """Versión legible del SO sin tocar datos personales."""
    try:
        if sys.platform.startswith("win"):
            return platform.version() or platform.release()
        if sys.platform == "darwin":
            return platform.mac_ver()[0] or platform.release()
        # Linux: el nombre de la distribución vive en os-release.
        for path in ("/etc/os-release", "/usr/lib/os-release"):
            try:
                for line in Path(path).read_text(encoding="utf-8").splitlines():
                    if line.startswith("PRETTY_NAME="):
                        return line.split("=", 1)[1].strip().strip('"')
            except OSError:
                continue
        return platform.release()
    except Exception:
        return _UNKNOWN


def _is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False)) or hasattr(sys, "_MEIPASS")


def _qt_version() -> str:
    try:
        from PyQt6.QtCore import QT_VERSION_STR

        return str(QT_VERSION_STR)
    except Exception:
        return ""


def _ui_language() -> str:
    """Idioma con el que el usuario está viendo la aplicación."""
    try:
        from lib.i18n import i18n

        return str(i18n.get_current_lang() or "")
    except Exception:
        return ""


def _distribution_label() -> str:
    """Tipo de distribución en el idioma activo, con respaldo en español."""
    if _is_frozen():
        return _env_label("distribution_frozen", "congelada")
    return _env_label("distribution_source", "código fuente")


def _display(value: str) -> str:
    """Traduce el marcador interno de dato desconocido para la tabla."""
    if value == _UNKNOWN:
        return _env_label("unknown", _UNKNOWN)
    return value


#: Las sondas de hardware lanzan procesos (PowerShell, lspci, sysctl) y el
#: panel de Reportes refresca el entorno varias veces. Se leen una sola vez.
_hardware_cache: Dict[str, Any] = {}


def _run_text(args, timeout: float = 4.0) -> str:
    try:
        result = subprocess.run(
            args, capture_output=True, text=True, timeout=timeout, check=False
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return (result.stdout or "").strip()


def _read_text(path: str) -> str:
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return ""


def _winreg_value(path: str, name: str) -> str:
    """Lee un valor de ``HKLM`` sin lanzar PowerShell.

    ``Get-CimInstance`` puede tardar más que el tiempo de espera en equipos
    lentos y dejaba «Equipo» y «Procesador» como desconocidos (issue #47). El
    registro responde al instante y no necesita permisos de administrador.
    """
    try:
        import winreg
    except ImportError:
        return ""
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path) as key:
            value, _ = winreg.QueryValueEx(key, name)
        return str(value or "").strip()
    except OSError:
        return ""


def _winreg_subkeys(path: str) -> list:
    try:
        import winreg
    except ImportError:
        return []
    names = []
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path) as key:
            index = 0
            while True:
                try:
                    names.append(winreg.EnumKey(key, index))
                except OSError:
                    break
                index += 1
    except OSError:
        return []
    return names


#: Clase de los adaptadores de pantalla en el registro de Windows.
_DISPLAY_CLASS_KEY = (
    r"SYSTEM\CurrentControlSet\Control\Class"
    r"\{4d36e968-e325-11ce-bfc1-08002be10318}"
)


def _win_gpu_model() -> str:
    """Controladores gráficos desde el registro, sin lanzar PowerShell."""
    names = []
    for subkey in _winreg_subkeys(_DISPLAY_CLASS_KEY):
        if not subkey.isdigit():
            continue
        desc = _winreg_value(f"{_DISPLAY_CLASS_KEY}\\{subkey}", "DriverDesc")
        if desc and desc not in names:
            names.append(desc)
    return ", ".join(names)


def _machine_model() -> str:
    if sys.platform.startswith("win"):
        vendor = _winreg_value(
            r"HARDWARE\DESCRIPTION\System\BIOS", "SystemManufacturer"
        )
        model = _winreg_value(
            r"HARDWARE\DESCRIPTION\System\BIOS", "SystemProductName"
        )
        if not vendor and not model:
            vendor = _run_text(
                [
                    "powershell",
                    "-NoProfile",
                    "-Command",
                    "(Get-CimInstance Win32_ComputerSystem).Manufacturer",
                ],
                timeout=8.0,
            )
            model = _run_text(
                [
                    "powershell",
                    "-NoProfile",
                    "-Command",
                    "(Get-CimInstance Win32_ComputerSystem).Model",
                ],
                timeout=8.0,
            )
        return " ".join(part for part in (vendor, model) if part)
    if sys.platform == "darwin":
        return _run_text(["sysctl", "-n", "hw.model"])
    vendor = _read_text("/sys/class/dmi/id/sys_vendor")
    model = _read_text("/sys/class/dmi/id/product_name")
    return " ".join(part for part in (vendor, model) if part)


def _cpu_model() -> str:
    if sys.platform.startswith("win"):
        name = _winreg_value(
            r"HARDWARE\DESCRIPTION\System\CentralProcessor\0",
            "ProcessorNameString",
        )
        if name:
            return name
        name = _run_text(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "(Get-CimInstance Win32_Processor).Name",
            ],
            timeout=8.0,
        )
        return name or platform.processor()
    if sys.platform == "darwin":
        return _run_text(["sysctl", "-n", "machdep.cpu.brand_string"])
    for line in _read_text("/proc/cpuinfo").splitlines():
        if line.lower().startswith("model name"):
            return line.split(":", 1)[-1].strip()
    return platform.processor()


def _gpu_model() -> str:
    if sys.platform.startswith("win"):
        registry = _win_gpu_model()
        if registry:
            return registry
        return _run_text(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "Get-CimInstance Win32_VideoController | "
                "ForEach-Object { $_.Name + ' ' + $_.DriverVersion }",
            ],
            timeout=8.0,
        ).replace("\r\n", ", ").replace("\n", ", ")
    if sys.platform == "darwin":
        text = _run_text(["system_profiler", "SPDisplaysDataType"], timeout=8)
        for line in text.splitlines():
            if "Chipset Model:" in line:
                return line.split(":", 1)[-1].strip()
        return ""
    lspci = shutil.which("lspci")
    if lspci:
        text = _run_text([lspci, "-nn"])
        for line in text.splitlines():
            if any(tag in line for tag in ("VGA compatible", "3D controller", "Display controller")):
                return line.split(": ", 1)[-1].strip()
    return ""


def _total_ram_gb() -> str:
    try:
        if sys.platform.startswith("win"):
            import ctypes

            class _MemoryStatus(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            status = _MemoryStatus()
            status.dwLength = ctypes.sizeof(_MemoryStatus)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return f"{status.ullTotalPhys / (1024 ** 3):.1f}"
            return ""
        if sys.platform == "darwin":
            value = _run_text(["sysctl", "-n", "hw.memsize"])
            return f"{int(value) / (1024 ** 3):.1f}" if value.isdigit() else ""
        pages = os.sysconf("SC_PHYS_PAGES")
        page_size = os.sysconf("SC_PAGE_SIZE")
        return f"{pages * page_size / (1024 ** 3):.1f}"
    except Exception:
        return ""


def _screen_resolution() -> str:
    try:
        from PyQt6.QtGui import QGuiApplication

        screen = QGuiApplication.primaryScreen()
        if screen is None:
            return ""
        size = screen.geometry().size()
        return f"{size.width()}x{size.height()}"
    except Exception:
        return ""


def _machine_id() -> str:
    """Identificador anónimo y estable de la máquina.

    Permite saber si dos reportes vienen del mismo equipo sin publicar el
    hostname, el usuario ni el identificador real del sistema.
    """
    parts = [platform.node()]
    for path in ("/etc/machine-id", "/var/lib/dbus/machine-id"):
        parts.append(_read_text(path))
    try:
        parts.append(str(uuid.getnode()))
    except Exception:
        pass
    raw = "|".join(part for part in parts if part)
    if not raw:
        return ""
    return hashlib.sha256(raw.encode("utf-8", "replace")).hexdigest()[:12]


#: Claves que rellena ``_hardware``. Una sonda que falló no se memoriza para
#: poder reintentarla en el siguiente refresco del panel de Reportes.
_HARDWARE_KEYS = ("machine", "cpu", "gpu", "ram_gb", "screen", "machine_id")

#: Sondas que se reintentan si devuelven vacío: eran las que dependían del
#: tiempo de espera de PowerShell. El resto se memoriza aunque falle para no
#: repetir procesos lentos en cada refresco.
_RETRYABLE_PROBES = {"machine", "cpu"}


def _hardware() -> Dict[str, str]:
    if all(key in _hardware_cache for key in _HARDWARE_KEYS):
        return _hardware_cache
    probes = {
        "machine": _machine_model,
        "cpu": _cpu_model,
        "gpu": _gpu_model,
        "ram_gb": _total_ram_gb,
        "screen": _screen_resolution,
        "machine_id": _machine_id,
    }
    for key, probe in probes.items():
        if key in _hardware_cache:
            continue
        try:
            value = probe()
        except Exception:
            value = ""
        if value or key not in _RETRYABLE_PROBES:
            _hardware_cache[key] = value
    return _hardware_cache


def collect_environment() -> Dict[str, Any]:
    """Instantánea del entorno para adjuntar al reporte.

    No incluye rutas de usuario, nombre de usuario del SO, hostname ni
    variables de entorno. ``machine_id`` es un hash anónimo y estable que sólo
    sirve para saber si dos reportes vienen del mismo equipo.
    """
    try:
        cpu_count = os.cpu_count() or 0
    except Exception:
        cpu_count = 0
    hardware = _hardware()
    return {
        "app_version": _display(_app_version()),
        "commit": _git_commit(),
        "python_version": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "os": platform.system(),
        "os_version": _display(_os_version()),
        "architecture": platform.machine(),
        "qt_version": _qt_version(),
        "distribution": _distribution_label(),
        "cpu_count": cpu_count,
        "cpu": _display(hardware.get("cpu") or _UNKNOWN),
        "gpu": _display(hardware.get("gpu") or _UNKNOWN),
        "ram_gb": hardware.get("ram_gb") or "",
        "machine": _display(hardware.get("machine") or _UNKNOWN),
        "screen": hardware.get("screen") or "",
        "machine_id": hardware.get("machine_id") or "",
        "language": _ui_language(),
    }


def _report_label(key: str, fallback: str) -> str:
    """Traduce una etiqueta de reporte; sin catálogo usa el español."""
    try:
        from lib.i18n import tr

        translated = tr(key)
    except Exception:
        return fallback
    return fallback if translated == key else translated


def _env_label(key: str, fallback: str) -> str:
    """Traduce una etiqueta del entorno; sin i18n usa el español."""
    return _report_label(f"env.{key}", fallback)


#: Contextos conocidos de captura: el texto con el que se leen en el reporte.
_CONTEXT_KEYS = {
    "arranque": ("crash.where.startup", "el arranque"),
    "interfaz": ("crash.where.interface", "la interfaz"),
    "build": ("crash.where.build", "la compilación"),
}


def context_label(context: str) -> str:
    """Contexto legible de un reporte; uno desconocido se deja tal cual."""
    entry = _CONTEXT_KEYS.get(str(context or ""))
    if entry is None:
        return str(context or "")
    key, fallback = entry
    return _report_label(key, fallback)


def thread_context(name: str) -> str:
    """Contexto de un fallo en un hilo secundario, ya traducido."""
    return _report_label("crash.where.thread", "el hilo {name}").format(name=name)


def environment_markdown(environment: Dict[str, Any]) -> str:
    """Tabla markdown con el entorno, lista para pegar en un issue.

    Las etiquetas salen en el idioma con el que el usuario ve la aplicación: la
    tabla se mostraba en español aunque la interfaz estuviera en otro idioma.
    """
    labels = (
        ("app_version", "PackageMaker"),
        ("commit", "Commit"),
        ("python_version", "Python"),
        ("python_implementation", _env_label("implementation", "Implementación")),
        ("os", _env_label("os", "Sistema operativo")),
        ("os_version", _env_label("os_version", "Versión del SO")),
        ("architecture", _env_label("architecture", "Arquitectura")),
        ("machine", _env_label("machine", "Equipo")),
        ("cpu", _env_label("cpu", "Procesador")),
        ("cpu_count", _env_label("cpu_count", "Núcleos de CPU")),
        ("gpu", _env_label("gpu", "Controlador gráfico")),
        ("ram_gb", _env_label("ram_gb", "Memoria RAM (GB)")),
        ("screen", _env_label("screen", "Pantalla")),
        ("machine_id", _env_label("machine_id", "ID de equipo (anónimo)")),
        ("qt_version", "Qt"),
        ("distribution", _env_label("distribution", "Distribución")),
        ("language", _env_label("language", "Idioma")),
    )
    rows = [
        f"| {label} | {environment.get(key) or '—'} |"
        for key, label in labels
        if environment.get(key) not in (None, "")
    ]
    header = f"| {_env_label('field', 'Dato')} | {_env_label('value', 'Valor')} |"
    return "\n".join([header, "|---|---|"] + rows)


def fingerprint(kind: str, message: str) -> str:
    """Huella estable de un fallo, para no abrir un issue por cada repetición."""
    import hashlib

    raw = f"{kind}|{message}|{_app_version()}".encode("utf-8", "replace")
    return hashlib.sha256(raw).hexdigest()[:16]
