"""Compilador de proyectos ``.mexf`` a artefactos ``.asksome``.

Encadena la lectura de ``details.xml``, el parseo y la validación de
``.mexf/main.mexf`` junto con sus submódulos, y el empaquetado determinista del
contenedor ``.asksome`` (cabecera firmada + payload comprimido).

El resultado es reproducible: los mismos módulos y assets producen bytes
idénticos, porque el manifiesto y el payload se ordenan de forma estable y no
se incrustan marcas de tiempo.
"""
from __future__ import annotations

import tempfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from lib.blindcubeEngine.asksome_format import pack_asksome
from lib.file_ops import read_xml_tolerant
from lib.mexf_parser import (
    Diagnostic,
    MexfDocument,
    MexfError,
    canonicalize_mexf,
    is_absolute_asset_path,
    parse_mexf,
    validate_mexf,
)

MEXF_DIRNAME = ".mexf"
MAIN_MEXF_NAME = "main.mexf"
LAUNCHER_NAME = "launcher.py"

_LIST_SECTIONS = ("triggers", "commands", "assets", "file_associations", "context_menus")
_DICT_SECTIONS = ("shortcuts", "environments")

_LAUNCHER_SOURCE = '''"""Launcher generado por PackageMaker para un artefacto .asksome."""
import json
import sys
from pathlib import Path


def load_plan(root):
    return json.loads((Path(root) / "main.mexf").read_text(encoding="utf-8"))


def main(argv=None):
    root = Path(__file__).resolve().parent
    plan = load_plan(root)
    metadata = plan.get("metadata", {})
    print(f"{metadata.get('name', 'mexf')} {metadata.get('version', '')}".strip())
    print(f"triggers={len(plan.get('triggers', []))} commands={len(plan.get('commands', []))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
'''


class MexfCompileError(ValueError):
    """Error al compilar un proyecto ``.mexf``."""


@dataclass
class CompileResult:
    output: Path
    modules: List[str] = field(default_factory=list)
    diagnostics: List[Diagnostic] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    wrappers: List[Path] = field(default_factory=list)


def read_project_details(project_root: Path | str) -> Dict[str, Any]:
    """Extrae los metadatos de ``details.xml`` con los mismos alias que el build."""
    root = Path(project_root)
    details = root / "details.xml"
    try:
        present = details.is_file()
    except OSError as exc:
        raise MexfCompileError(f"No se pudo leer details.xml en {root}: {exc}") from exc
    if not present:
        raise MexfCompileError(f"No se encontró details.xml en {root}")
    try:
        node = read_xml_tolerant(details)
    except (ET.ParseError, OSError) as exc:
        raise MexfCompileError(f"details.xml inválido: {exc}") from exc
    return {
        "publisher": node.findtext("publisher") or node.findtext("empresa") or "Unknown",
        "app": node.findtext("app") or node.findtext("name") or "Unknown",
        "name": node.findtext("name") or node.findtext("titulo") or "Unknown",
        "version": node.findtext("version") or "v1.0",
        "platform": node.findtext("platform") or node.findtext("plataforma") or "AlphaCube",
        "author": node.findtext("author") or node.findtext("autor") or "Unknown",
    }


def discover_mexf_modules(project_root: Path | str) -> List[Path]:
    """Devuelve ``main.mexf`` primero y luego los submódulos, ordenados."""
    mexf_dir = Path(project_root) / MEXF_DIRNAME
    try:
        if not mexf_dir.is_dir():
            raise MexfCompileError(f"No existe el directorio {MEXF_DIRNAME}/ en {project_root}")
        main = mexf_dir / MAIN_MEXF_NAME
        if not main.is_file():
            raise MexfCompileError(f"Falta {MEXF_DIRNAME}/{MAIN_MEXF_NAME}")
        modules = [main]
        modules.extend(sorted(path for path in mexf_dir.rglob("*.mexf") if path != main))
    except OSError as exc:
        raise MexfCompileError(f"No se pudo leer {mexf_dir}: {exc}") from exc
    return modules


def merge_documents(documents: List[MexfDocument]) -> Dict[str, Any]:
    """Funde los módulos en un único documento; ``main.mexf`` tiene prioridad."""
    if not documents:
        raise MexfCompileError("No hay documentos .mexf que fusionar.")
    base = documents[0].data
    metadata = base.get("metadata")
    runtime = base.get("runtime")
    merged: Dict[str, Any] = {
        "format": "mexf",
        "version": 1,
        "metadata": dict(metadata) if isinstance(metadata, dict) else {},
        "runtime": dict(runtime) if isinstance(runtime, dict) else {},
    }
    for section in _LIST_SECTIONS:
        value = base.get(section)
        merged[section] = list(value) if isinstance(value, list) else []
    for section in _DICT_SECTIONS:
        value = base.get(section)
        merged[section] = dict(value) if isinstance(value, dict) else {}
    for document in documents[1:]:
        data = document.data
        for section in _LIST_SECTIONS:
            extra = data.get(section, [])
            if isinstance(extra, list):
                merged[section].extend(extra)
        for section in _DICT_SECTIONS:
            extra = data.get(section, {})
            if isinstance(extra, dict):
                # ``main.mexf`` manda: el submódulo sólo rellena claves nuevas.
                for key, value in extra.items():
                    merged[section].setdefault(key, value)
    return merged


def _apply_details_defaults(merged: Dict[str, Any], details: Dict[str, Any]) -> None:
    metadata = merged.setdefault("metadata", {})
    metadata.setdefault("id", f"{details['publisher']}.{details['app']}".lower())
    metadata.setdefault("name", details["name"])
    metadata.setdefault("version", details["version"])


def _stage_assets(project_root: Path, staging: Path, merged: Dict[str, Any]) -> None:
    root = project_root.resolve()
    for index, asset in enumerate(merged.get("assets", [])):
        if not isinstance(asset, dict) or not isinstance(asset.get("path"), str):
            raise MexfCompileError(f"assets[{index}] necesita un path válido.")
        relative = asset["path"].replace("\\", "/")
        if not relative.strip() or is_absolute_asset_path(relative):
            raise MexfCompileError(
                f"assets[{index}] necesita una ruta relativa al proyecto: {relative!r}"
            )
        try:
            source = (root / relative).resolve()
        except (OSError, ValueError) as exc:
            raise MexfCompileError(
                f"assets[{index}] tiene una ruta no válida: {relative!r}"
            ) from exc
        if root not in source.parents and source != root:
            raise MexfCompileError(f"asset fuera de la raíz del proyecto: {relative}")
        if not source.is_file():
            raise MexfCompileError(f"asset no encontrado: {relative}")
        target = staging / "assets" / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source.read_bytes())


def _stage_project(project_root: Path, staging: Path, merged: Dict[str, Any]) -> None:
    staging.mkdir(parents=True, exist_ok=True)
    (staging / "main.mexf").write_bytes(canonicalize_mexf(merged))
    (staging / LAUNCHER_NAME).write_text(_LAUNCHER_SOURCE, encoding="utf-8")
    details = project_root / "details.xml"
    if details.is_file():
        (staging / "details.xml").write_bytes(details.read_bytes())
    _stage_assets(project_root, staging, merged)


# Los envoltorios se escriben **junto al artefacto**, que puede estar en
# cualquier carpeta: no pueden importar ``lib`` (fuera del árbol de
# PackageMaker fallaban siempre con ``ModuleNotFoundError: No module named
# 'lib'``). Llevan su propia verificación, sólo con la biblioteca estándar, con
# el mismo formato de cabecera, digest y firma que
# ``lib/blindcubeEngine/asksome_format.py``.
_VERIFY_HELPERS = '''
ASKSOME_MAGIC = b"ASKSOME1\\x00"
ASKSOME_KEY = b"Influent.asksome.local.integrity.key"


def _canonical_header(header):
    return json.dumps(
        header, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


def verify_asksome(path):
    """Comprueba cabecera, digest y firma del .asksome sin extraer el payload."""
    data = Path(path).read_bytes()
    start = len(ASKSOME_MAGIC) + 4
    if not data.startswith(ASKSOME_MAGIC) or len(data) < start:
        raise ValueError("cabecera .asksome inválida")
    size = int.from_bytes(data[len(ASKSOME_MAGIC):start], "little")
    end = start + size
    if size <= 0 or end > len(data):
        raise ValueError("cabecera .asksome truncada")
    header = json.loads(data[start:end])
    if not isinstance(header, dict):
        raise ValueError("cabecera .asksome inválida: se esperaba un objeto")
    payload = data[end:]
    if hashlib.sha256(payload).hexdigest() != header.get("payload_sha256"):
        raise ValueError("digest del payload no coincide")
    unsigned = dict(header)
    signature = unsigned.pop("signature", "")
    expected = hmac.new(
        ASKSOME_KEY, _canonical_header(unsigned) + payload, hashlib.sha256
    ).hexdigest()
    if not hmac.compare_digest(str(signature), expected):
        raise ValueError("firma .asksome no válida")
    return header
'''

_SYNTAX_WRAPPER = '''#!/usr/bin/env python3
"""Envoltorio de prueba de sintaxis para {name}.

Verifica que el artefacto {artifact} tenga cabecera válida y firma correcta sin
extraer ni ejecutar el payload.
"""
import hashlib
import hmac
import json
import sys
from pathlib import Path

ARTIFACT = Path(__file__).with_name({artifact!r})
''' + _VERIFY_HELPERS + '''

def main():
    if not ARTIFACT.is_file():
        print(f"[syntax] missing artifact: {{ARTIFACT}}", file=sys.stderr)
        return 1
    try:
        header = verify_asksome(ARTIFACT)
    except (OSError, ValueError) as exc:
        print(f"[syntax] invalid artifact: {{exc}}", file=sys.stderr)
        return 1
    modules = header.get("metadata", {{}}).get("modules", [])
    print(f"[syntax] OK {{len(modules)}} module(s): {{', '.join(modules)}}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''

_ENV_WRAPPER = '''#!/usr/bin/env python3
"""Envoltorio de prueba de entorno para {name}.

Comprueba que el intérprete y la plataforma declarada sean compatibles con el
artefacto antes de instalarlo.
"""
import hashlib
import hmac
import json
import platform
import sys
from pathlib import Path

ARTIFACT = Path(__file__).with_name({artifact!r})
EXPECTED_PLATFORM = {platform!r}
''' + _VERIFY_HELPERS + '''

def main():
    print(f"[env] python {{sys.version.split()[0]}} on {{platform.system()}}")
    if not ARTIFACT.is_file():
        print(f"[env] missing artifact: {{ARTIFACT}}", file=sys.stderr)
        return 1
    try:
        header = verify_asksome(ARTIFACT)
    except (OSError, ValueError) as exc:
        print(f"[env] invalid artifact: {{exc}}", file=sys.stderr)
        return 1
    declared = header.get("metadata", {{}}).get("platform", "")
    if EXPECTED_PLATFORM and declared != EXPECTED_PLATFORM:
        print(f"[env] declared platform {{declared}} != {{EXPECTED_PLATFORM}}", file=sys.stderr)
        return 1
    print(f"[env] OK platform {{declared}}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''


def _safe_app_segment(app: object) -> str:
    """Componente de nombre de archivo a partir del ``<app>`` de ``details.xml``.

    ``details.xml`` lo edita una persona: un ``<app>`` con separadores o ``..``
    hacía que el artefacto por defecto se escribiera fuera del proyecto
    (``../../otro.asksome``) y que la búsqueda del icono mirara fuera de él. Se
    conserva el nombre tal cual cuando ya es un único componente.
    """
    name = Path(str(app or "").replace("\\", "/")).name
    name = "".join(ch for ch in name if ch.isprintable()).strip()
    return name if name not in ("", ".", "..") else "app"


def _find_project_icon(project_root: Path, app: str) -> Optional[bytes]:
    """Busca un icono del proyecto para incrustarlo en claro en la cabecera.

    Prioriza el icono específico de la app sobre el genérico y ``.ico`` sobre
    ``.png``, igual que hace el resto del build.
    """
    stems = [f"{app}-icon", "app-icon", "icon"]
    try:
        for directory in (project_root / "app", project_root):
            for stem in stems:
                for ext in (".ico", ".png"):
                    candidate = directory / f"{stem}{ext}"
                    if candidate.is_file():
                        return candidate.read_bytes()
    except OSError:
        # El icono es opcional: una carpeta ``app/`` ilegible no debe abortar
        # el empaquetado, que puede continuar sin icono incrustado.
        return None
    return None


def write_test_wrappers(
    merged: Dict[str, Any],
    output: Path,
    metadata: Dict[str, Any],
) -> List[Path]:
    """Escribe los envoltorios de prueba de sintaxis y entorno junto al artefacto.

    Los envoltorios son autocontenidos (sólo biblioteca estándar) porque se
    entregan junto al ``.asksome``, en cualquier carpeta, y deben verificar la
    cabecera y la firma sin depender de la instalación de PackageMaker. Se
    ejecutan antes del build del ``.iflapp`` para detectar un ``.asksome``
    corrupto o una plataforma incompatible sin instalar nada.
    """
    output = Path(output)
    name = metadata.get("name") or metadata.get("app") or "asksome"
    artifact = output.name
    platform_name = metadata.get("platform", "")
    written: List[Path] = []
    for suffix, template in (("check-syntax.py", _SYNTAX_WRAPPER), ("check-env.py", _ENV_WRAPPER)):
        wrapper = output.with_name(f"{output.stem}.{suffix}")
        wrapper.write_text(
            template.format(name=name, artifact=artifact, platform=platform_name),
            encoding="utf-8",
        )
        wrapper.chmod(0o755)
        written.append(wrapper)
    return written


def compile_mexf_project(
    project_root: Path | str,
    output_file: Path | str | None = None,
    *,
    staging_dir: Path | str | None = None,
    password: str | None = None,
    wrappers: bool = False,
) -> CompileResult:
    """Compila un proyecto ``.mexf`` a un ``.asksome`` firmado.

    Sigue la jerarquía: ``details.xml`` → ``.mexf/main.mexf`` → submódulos.
    Con ``password`` el payload viaja cifrado (cabecera en claro, payload no).
    Con ``wrappers`` se emiten además los envoltorios de prueba de sintaxis y
    entorno junto al artefacto.
    """
    root = Path(project_root).resolve()
    details = read_project_details(root)
    modules = discover_mexf_modules(root)
    try:
        documents = [parse_mexf(module, project_root=root) for module in modules]
    except (MexfError, OSError) as exc:
        raise MexfCompileError(str(exc)) from exc
    merged = merge_documents(documents)
    _apply_details_defaults(merged, details)

    diagnostics = validate_mexf(merged, project_root=root)
    errors = [item for item in diagnostics if item.severity == "error"]
    if errors:
        raise MexfCompileError("; ".join(f"{item.path}: {item.message}" for item in errors))

    module_names = [module.relative_to(root).as_posix() for module in modules]
    metadata = {
        "id": merged["metadata"]["id"],
        "name": merged["metadata"]["name"],
        "version": merged["metadata"]["version"],
        "publisher": details["publisher"],
        "app": details["app"],
        "platform": details["platform"],
        "author": details["author"],
        "modules": module_names,
    }

    app_segment = _safe_app_segment(details["app"])
    output = Path(output_file) if output_file else root / f"{app_segment}.asksome"

    icon = _find_project_icon(root, app_segment)
    result = CompileResult(
        output=output,
        modules=module_names,
        diagnostics=diagnostics,
        metadata=metadata,
    )
    try:
        if staging_dir is not None:
            _stage_project(root, Path(staging_dir), merged)
            pack_asksome(staging_dir, output, metadata=metadata, launcher=LAUNCHER_NAME, password=password, icon=icon)
        else:
            with tempfile.TemporaryDirectory(prefix="mexf-build-") as tmp:
                _stage_project(root, Path(tmp), merged)
                pack_asksome(tmp, output, metadata=metadata, launcher=LAUNCHER_NAME, password=password, icon=icon)
        if wrappers:
            result.wrappers = write_test_wrappers(merged, output, metadata)
    except OSError as exc:
        raise MexfCompileError(
            f"No se pudo preparar o escribir el .asksome en {output}: {exc}"
        ) from exc
    return result


class MexfCompiler:
    """Envoltorio con log y procedimiento, para encadenarlo al build del ``.iflapp``."""

    def __init__(
        self,
        project_root: Path | str,
        output_path: Path | str | None = None,
        log_callback=None,
        password: str | None = None,
        wrappers: bool = False,
    ):
        self.project_root = Path(project_root).resolve()
        self.output_path = Path(output_path).resolve() if output_path else None
        self.log_callback = log_callback
        self.password = password
        self.wrappers = wrappers
        self.last_error = ""
        self.procedure: List[str] = []

    def log(self, message: str) -> None:
        if self.log_callback:
            self.log_callback(message)
        else:
            print(message)

    def _record(self, step: str) -> None:
        self.procedure.append(step)

    def run(self) -> Optional[Path]:
        try:
            if not (self.project_root / MEXF_DIRNAME).is_dir():
                return None
        except OSError as error:
            # Raíz ilegible: el paso ``.mexf`` es opcional, así que se informa y
            # se omite en lugar de dejar escapar ``PermissionError``.
            self.last_error = f"No se pudo leer {MEXF_DIRNAME}/ en {self.project_root}: {error}"
            self.log(f"[ERROR] {self.last_error}")
            return None
        try:
            details = read_project_details(self.project_root)
            modules = discover_mexf_modules(self.project_root)
            self._record(f"Leer details.xml ({details['publisher']}/{details['app']})")
            self._record(
                "Procesar .mexf: " + ", ".join(str(m.relative_to(self.project_root)) for m in modules)
            )
            output = None
            if self.output_path is not None:
                # Mismo componente seguro que ``compile_mexf_project()``: el
                # ``<app>`` de ``details.xml`` lo edita una persona.
                output = self.output_path / f"{_safe_app_segment(details['app'])}.asksome"
            result = compile_mexf_project(
                self.project_root,
                output,
                password=self.password,
                wrappers=self.wrappers,
            )
        except (MexfCompileError, OSError) as exc:
            self.last_error = str(exc)
            self.log(f"[ERROR] Compilación .mexf fallida: {exc}")
            return None
        self._record(f"Empaquetar .asksome firmado: {result.output.name}")
        if result.wrappers:
            self._record(
                "Generar envoltorios de prueba: "
                + ", ".join(wrapper.name for wrapper in result.wrappers)
            )
        self.log(f"[INFO] .asksome generado: {result.output}")
        return result.output
