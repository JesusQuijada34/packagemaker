# -*- coding: utf-8 -*-
"""Métodos de blindaje para paquetes y binarios de PackageMaker.

Cada método es independiente y se puede aplicar en cualquier combinación. El
objetivo es endurecer el artefacto sin depender de una sola técnica:

* ``strip``        — elimina símbolos de depuración del binario.
* ``upx``          — comprime el ejecutable cuando UPX está disponible.
* ``checksum``     — incrusta un manifiesto de digests junto al artefacto.
* ``anti-debug``   — inyecta un guardián de depuración en el arranque.
* ``obfuscate``    — ofusca cadenas sensibles del código fuente Python.
* ``resource``     — adjunta metadatos/icono a binarios PE mediante ``objcopy``.

El módulo usa sólo la biblioteca estándar y degrada con elegancia cuando la
herramienta externa no está instalada: cada método devuelve un informe con su
estado en lugar de fallar.
"""

from __future__ import annotations

import ast
import base64
import hashlib
import hmac
import json
import os
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from lib.blindcubeEngine.source_io import SourceEncodingError, read_python_source

HARDENING_VERSION = 1

#: Manifiesto que escribe ``integrity`` dentro de la carpeta del paquete.
INTEGRITY_FILE = ".iflapp.integrity"

# Guardián de depuración mínimo, inyectable en el arranque del paquete.
# El guardián se escribe dentro del guion del usuario con su codificación
# declarada (puede ser ascii): todos sus textos son ASCII para no romper la
# escritura de una fuente que no admite acentos.
ANTI_DEBUG_GUARD = '''\
# --- Influent Package Maker: guardian de depuracion ---
def _iflapp_guard():
    import sys
    if sys.gettrace() is not None:
        raise SystemExit("Ejecucion bajo depurador no permitida.")
    try:
        import ctypes
        if sys.platform.startswith("win"):
            if ctypes.windll.kernel32.IsDebuggerPresent():
                raise SystemExit("Depurador detectado.")
        elif sys.platform.startswith("linux"):
            with open("/proc/self/status", "r", encoding="utf-8", errors="ignore") as handle:
                for line in handle:
                    if line.startswith("TracerPid:") and line.split(":")[1].strip() != "0":
                        raise SystemExit("Depurador detectado.")
    except SystemExit:
        raise
    except Exception:
        pass


_iflapp_guard()
'''


@dataclass
class HardeningReport:
    """Resultado de aplicar un método de blindaje."""

    method: str
    applied: bool
    detail: str = ""
    artifacts: List[str] = field(default_factory=list)

    def as_dict(self) -> Dict[str, object]:
        return {
            "method": self.method,
            "applied": self.applied,
            "detail": self.detail,
            "artifacts": list(self.artifacts),
        }


def method_names() -> List[str]:
    """Nombres canónicos de los métodos de blindaje soportados."""
    return [
        "strip",
        "upx",
        "checksum",
        "anti-debug",
        "obfuscate",
        "resource",
        "sign",
        "integrity",
        "compile-only",
        "rename-symbols",
    ]


def _run(argv: Sequence[str], *, timeout: int = 300) -> subprocess.CompletedProcess:
    return subprocess.run(argv, capture_output=True, text=True, timeout=timeout)


def strip_binary(binary: Path | str) -> HardeningReport:
    """Elimina símbolos de depuración con ``strip`` (o ``llvm-strip``)."""
    binary = Path(binary)
    tool = shutil.which("strip") or shutil.which("llvm-strip")
    if not tool:
        return HardeningReport("strip", False, "herramienta 'strip' no disponible")
    if not binary.is_file():
        return HardeningReport("strip", False, f"no existe el binario: {binary}")
    before = binary.stat().st_size
    try:
        proc = _run([tool, "--strip-all", str(binary)])
    except (OSError, subprocess.SubprocessError) as exc:
        return HardeningReport("strip", False, str(exc))
    if proc.returncode != 0:
        return HardeningReport("strip", False, (proc.stderr or proc.stdout).strip()[:400])
    after = binary.stat().st_size
    return HardeningReport(
        "strip",
        True,
        f"tamaño {before} -> {after} bytes",
        [str(binary)],
    )


def upx_compress(binary: Path | str) -> HardeningReport:
    """Comprime el ejecutable con UPX si está instalado."""
    binary = Path(binary)
    tool = shutil.which("upx") or shutil.which("upx-ucl")
    if not tool:
        return HardeningReport("upx", False, "UPX no disponible")
    if not binary.is_file():
        return HardeningReport("upx", False, f"no existe el binario: {binary}")
    before = binary.stat().st_size
    try:
        proc = _run([tool, "--best", "--lzma", str(binary)])
    except (OSError, subprocess.SubprocessError) as exc:
        return HardeningReport("upx", False, str(exc))
    if proc.returncode != 0:
        return HardeningReport("upx", False, (proc.stderr or proc.stdout).strip()[:400])
    after = binary.stat().st_size
    return HardeningReport("upx", True, f"tamaño {before} -> {after} bytes", [str(binary)])


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _same_path(first: Path, second: Path) -> bool:
    """``True`` si ambas rutas designan el mismo archivo (exista o no)."""
    try:
        return os.path.samefile(first, second)
    except OSError:
        return os.path.normcase(os.path.abspath(first)) == os.path.normcase(
            os.path.abspath(second)
        )


def write_checksum_manifest(
    target: Path | str,
    output: Optional[Path | str] = None,
) -> HardeningReport:
    """Escribe un manifiesto de integridad junto al artefacto.

    Si *target* es un directorio se recorren todos sus archivos; si es un
    archivo se registra sólo él. El manifiesto incluye un digest global para
    verificación en un solo paso.
    """
    target = Path(target)
    if not target.exists():
        return HardeningReport("checksum", False, f"no existe: {target}")

    output = Path(output) if output else target.with_suffix(target.suffix + ".manifest.json")

    entries: List[Dict[str, str]] = []
    if target.is_dir():
        for path in sorted(target.rglob("*")):
            # El manifiesto no se describe a sí mismo: si se escribe dentro del
            # árbol, la segunda pasada registraba el manifiesto anterior con un
            # digest ya caducado y el digest global cambiaba sin que hubiera
            # cambiado ningún archivo del paquete.
            if path.is_file() and not _same_path(path, output):
                entries.append(
                    {"path": path.relative_to(target).as_posix(), "sha256": _sha256_file(path)}
                )
    else:
        entries.append({"path": target.name, "sha256": _sha256_file(target)})

    global_digest = hashlib.sha256(
        json.dumps(entries, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    manifest = {
        "hardening_version": HARDENING_VERSION,
        "target": target.name,
        "algorithm": "sha256",
        "global": global_digest,
        "files": entries,
    }
    output.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return HardeningReport(
        "checksum",
        True,
        f"{len(entries)} archivos, digest global {global_digest[:16]}…",
        [str(output)],
    )


def _anti_debug_insert_index(text: str, tree: ast.AST) -> int:
    """Índice de línea donde va el guardián sin romper el arranque del módulo.

    El guardián no puede quedar antes del docstring, de un
    ``from __future__ import`` ni de la cookie de codificación: lo primero
    desplaza el docstring y hace ilegal el futuro, y lo último saca la
    declaración de codificación de las dos primeras líneas, así que una fuente
    cp1252 deja de decodificarse. Se salta el bloque de comentarios inicial y,
    después, el docstring y los imports de ``__future__``.
    """
    lines = text.splitlines(keepends=True)
    leading = 0
    while leading < len(lines):
        stripped = lines[leading].strip()
        if stripped and not stripped.startswith("#"):
            break
        leading += 1

    after_statements = 0
    for node in tree.body:
        if (
            after_statements == 0
            and isinstance(node, ast.Expr)
            and isinstance(node.value, ast.Constant)
            and isinstance(node.value.value, str)
        ):
            after_statements = getattr(node, "end_lineno", node.lineno)
            continue
        if isinstance(node, ast.ImportFrom) and node.module == "__future__":
            after_statements = getattr(node, "end_lineno", node.lineno)
            continue
        break
    return max(leading, after_statements)


def inject_anti_debug(script: Path | str) -> HardeningReport:
    """Inyecta el guardián de depuración al inicio del código del script."""
    script = Path(script)
    if not script.is_file():
        return HardeningReport("anti-debug", False, f"no existe el script: {script}")
    try:
        text, encoding = read_python_source(script)
    except OSError as exc:
        return HardeningReport("anti-debug", False, f"no se pudo leer el script: {exc}")
    except SourceEncodingError as exc:
        return HardeningReport("anti-debug", False, f"fuente no analizable: {exc}")
    if "_iflapp_guard()" in text:
        return HardeningReport("anti-debug", True, "guardián ya presente", [str(script)])
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError) as exc:
        return HardeningReport("anti-debug", False, f"fuente no analizable: {exc}")

    newline = "\r\n" if "\r\n" in text else "\n"
    guard = ANTI_DEBUG_GUARD.replace("\n", newline)
    if not guard.endswith(newline):
        guard += newline
    lines = text.splitlines(keepends=True)
    index = _anti_debug_insert_index(text, tree)
    if index and not lines[index - 1].endswith(("\n", "\r")):
        lines[index - 1] += newline
    lines.insert(index, guard + newline)
    try:
        payload = "".join(lines).encode(encoding)
    except (UnicodeEncodeError, LookupError) as exc:
        return HardeningReport(
            "anti-debug",
            False,
            f"no se pudo codificar el guion como {encoding}: {exc}",
        )
    script.write_bytes(payload)
    return HardeningReport("anti-debug", True, "guardián inyectado", [str(script)])


def _char_index(line: str, byte_column: int) -> int:
    """Traduce una columna en bytes UTF-8 (la que usa ``ast``) a caracteres."""
    if byte_column <= 0:
        return 0
    return len(line.encode("utf-8")[:byte_column].decode("utf-8"))


def _string_literal_spans(text: str, tree: ast.AST) -> List[Tuple[int, int, str]]:
    """Devuelve ``(inicio, fin, valor)`` de los literales de texto ofuscables.

    Se omiten los docstrings, las partes literales de un f-string, los patrones
    de ``match`` (incluidas las claves de un patrón mapping) y los valores de
    ``Literal``/``Annotated``: sustituirlos rompería el código o cambiaría su
    semántica. Los literales concatenados de forma implícita se tratan como uno
    solo, porque ``ast`` los une en un único ``Constant``.
    """
    lines = text.split("\n")
    starts: List[int] = []
    offset = 0
    for line in lines:
        starts.append(offset)
        offset += len(line) + 1

    parents = {}
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            parents[child] = node

    def _is_docstring(node: ast.Constant) -> bool:
        statement = parents.get(node)
        if not isinstance(statement, ast.Expr) or statement.value is not node:
            return False
        container = parents.get(statement)
        if isinstance(container, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            return bool(container.body) and container.body[0] is statement
        return False

    def _needs_literal(node: ast.Constant) -> bool:
        """¿El literal debe quedarse literal por gramática o por tipado?

        La clave de un patrón mapping (``case {"clave": valor}``) sólo admite
        literales: sustituirla por una llamada deja el módulo con un
        ``SyntaxError``. Los argumentos de ``Literal``/``Annotated`` también se
        declaran como literales, y en ``Literal["a", "b"]`` el nodo cuelga de
        una tupla, no del ``Subscript``, así que hay que subir por los padres.
        """
        child: ast.AST = node
        parent = parents.get(child)
        while parent is not None and not isinstance(parent, (ast.stmt, ast.Module)):
            if isinstance(parent, ast.MatchMapping) and any(
                key is child for key in parent.keys
            ):
                return True
            if isinstance(parent, ast.Subscript) and child is parent.slice:
                value = parent.value
                name = (
                    value.attr
                    if isinstance(value, ast.Attribute)
                    else getattr(value, "id", "")
                )
                if name in ("Literal", "Annotated"):
                    return True
            child, parent = parent, parents.get(parent)
        return False

    spans: List[Tuple[int, int, str]] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Constant) or type(node.value) is not str:
            continue
        if len(node.value) < 8:
            continue
        parent = parents.get(node)
        if isinstance(parent, (ast.JoinedStr, ast.MatchValue)):
            continue
        if _is_docstring(node) or _needs_literal(node):
            continue
        start = starts[node.lineno - 1] + _char_index(lines[node.lineno - 1], node.col_offset)
        end = starts[node.end_lineno - 1] + _char_index(
            lines[node.end_lineno - 1], node.end_col_offset
        )
        spans.append((start, end, node.value))
    return spans


def obfuscate_strings(source: Path | str, *, output: Optional[Path | str] = None) -> HardeningReport:
    """Ofusca literales de cadena sustituyéndolos por base64 decodificado.

    Es una transformación reversible y conserva la semántica: cada literal se
    reemplaza por ``__import__('base64').b64decode(...).decode()``. No pretende
    ser criptografía; eleva el coste de la inspección casual del código.
    """
    source = Path(source)
    if not source.is_file():
        return HardeningReport("obfuscate", False, f"no existe el fuente: {source}")
    try:
        text, encoding = read_python_source(source)
    except OSError as exc:
        return HardeningReport("obfuscate", False, f"no se pudo leer el fuente: {exc}")
    except SourceEncodingError as exc:
        return HardeningReport("obfuscate", False, f"fuente no analizable: {exc}", [str(source)])
    if "b64decode(" in text:
        return HardeningReport("obfuscate", False, "el fuente ya está ofuscado", [str(source)])
    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        return HardeningReport("obfuscate", False, f"fuente no analizable: {exc}", [str(source)])

    spans = _string_literal_spans(text, tree)
    new_text = text
    for start, end, value in sorted(spans, reverse=True):
        encoded = base64.b64encode(value.encode("utf-8")).decode("ascii")
        replacement = f"__import__('base64').b64decode('{encoded}').decode('utf-8')"
        new_text = new_text[:start] + replacement + new_text[end:]

    output = Path(output) if output else source
    output.write_text(new_text, encoding=encoding)
    return HardeningReport(
        "obfuscate",
        bool(spans),
        f"{len(spans)} literales ofuscados",
        [str(output)],
    )


def attach_resource(binary: Path | str, icon: Optional[Path | str] = None) -> HardeningReport:
    """Adjunta el icono como sección ``.iflapp.ico`` con ``objcopy``.

    Es una incrustación de sección cruda (válida en ELF y aceptada por
    ``objcopy`` en PE). No sustituye el recurso de icono nativo de Windows: para
    eso el icono debe pasarse al compilador (Nuitka ``--windows-icon-from-ico``).
    Cuando la operación no es viable el método se marca como no aplicado y el
    flujo continúa.
    """
    binary = Path(binary)
    tool = shutil.which("objcopy") or shutil.which("llvm-objcopy")
    if not tool:
        return HardeningReport("resource", False, "objcopy no disponible")
    if not binary.is_file():
        return HardeningReport("resource", False, f"no existe el binario: {binary}")
    if icon is None:
        return HardeningReport("resource", False, "no se indicó icono")
    icon = Path(icon)
    if not icon.is_file():
        return HardeningReport("resource", False, f"no existe el icono: {icon}")
    try:
        proc = _run([tool, "--add-section", f".iflapp.ico={icon}", str(binary)])
    except (OSError, subprocess.SubprocessError) as exc:
        return HardeningReport("resource", False, str(exc))
    if proc.returncode != 0:
        return HardeningReport("resource", False, (proc.stderr or proc.stdout).strip()[:400])
    return HardeningReport("resource", True, "sección .iflapp.ico añadida", [str(binary)])


def sign_binary(
    binary: Path | str,
    *,
    signing_key: bytes = b"",
    output: Optional[Path | str] = None,
) -> HardeningReport:
    """Adjunta una firma HMAC-SHA256 al binario (sidecar ``.sig``).

    Es un *sello de integridad*, no una firma Authenticode: sirve para que el
    dropper y el lector puedan verificar que el artefacto no se alteró. Cuando
    hay ``osslsigncode`` disponible se intenta además la firma Authenticode.
    """
    binary = Path(binary)
    if not binary.is_file():
        return HardeningReport("sign", False, f"no existe el binario: {binary}")
    digest = hashlib.sha256(binary.read_bytes()).hexdigest()
    key = signing_key or b"influent-hardening-signature"
    mac = hmac.new(key, binary.read_bytes(), hashlib.sha256).hexdigest()
    sig_path = Path(output) if output else binary.with_suffix(binary.suffix + ".sig")
    payload = {
        "file": binary.name,
        "sha256": digest,
        "hmac_sha256": mac,
        "alg": "hmac-sha256",
        "hardening_version": HARDENING_VERSION,
    }
    sig_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    artifacts = [str(sig_path)]
    detail = "sello HMAC-SHA256 generado"
    tool = shutil.which("osslsigncode")
    if tool and binary.suffix.lower() == ".exe":
        signed = binary.with_suffix(".signed.exe")
        proc = _run([tool, "sign", "-in", str(binary), "-out", str(signed)])
        if proc.returncode == 0:
            artifacts.append(str(signed))
            detail += "; Authenticode aplicado"
    return HardeningReport("sign", True, detail, artifacts)


def embed_integrity_manifest(package_dir: Path | str) -> HardeningReport:
    """Escribe un manifiesto de integridad recursivo (``.iflapp.integrity``).

    A diferencia de ``checksum``, incluye tamaños y una raíz Merkle simple que
    permite verificar el conjunto completo con un único valor.
    """
    package_dir = Path(package_dir)
    if not package_dir.is_dir():
        return HardeningReport("integrity", False, f"no existe el directorio: {package_dir}")
    manifest_path = package_dir / INTEGRITY_FILE
    entries: List[Dict[str, object]] = []
    leaves: List[str] = []
    for path in sorted(package_dir.rglob("*")):
        if not path.is_file():
            continue
        # El manifiesto no se describe a sí mismo: al volver a aplicarlo, su
        # entrada anterior quedaba con un digest caducado y la raíz cambiaba
        # aunque ningún archivo del paquete hubiera cambiado.
        if _same_path(path, manifest_path):
            continue
        rel = path.relative_to(package_dir).as_posix()
        try:
            size = path.stat().st_size
            digest = _sha256_file(path)
        except OSError as exc:
            return HardeningReport("integrity", False, f"no se pudo leer {rel}: {exc}")
        entries.append({"path": rel, "size": size, "sha256": digest})
        leaves.append(digest)
    root = hashlib.sha256("".join(sorted(leaves)).encode("ascii")).hexdigest()
    manifest = {
        "hardening_version": HARDENING_VERSION,
        "root_sha256": root,
        "count": len(entries),
        "files": entries,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return HardeningReport("integrity", True, f"raíz Merkle {root[:16]}…", [str(manifest_path)])


# El `updater.py` forma parte del contrato de estructura del paquete, así que
# `compile-only` nunca lo retira aunque el resto de fuentes desaparezcan.
COMPILE_ONLY_KEEP = frozenset({"updater.py"})


def compile_to_bytecode(
    script: Path | str, *, optimize: int = 2, remove_source: bool = True
) -> HardeningReport:
    """Compila un script a ``.pyc`` optimizado y retira el fuente.

    El ``.pyc`` se escribe junto al ``.py`` (ubicación clásica sin fuente), que
    Python importa sin el original. ``remove_source=False`` conserva el ``.py``
    para los builds ``zipapp``, que empaquetan módulos ``.py`` por definición.
    """
    script = Path(script)
    if not script.is_file():
        return HardeningReport("compile-only", False, f"no existe el script: {script}")
    import py_compile

    target = script.with_suffix(".pyc")
    try:
        py_compile.compile(str(script), cfile=str(target), doraise=True, optimize=optimize)
    except py_compile.PyCompileError as exc:
        return HardeningReport("compile-only", False, str(exc))
    detail = f"bytecode optimizado (O{optimize})"
    if remove_source:
        try:
            script.unlink()
        except OSError as exc:
            detail += f"; no se pudo retirar el fuente: {exc}"
        else:
            detail += "; fuente retirado"
    return HardeningReport("compile-only", True, detail, [str(target)])


def _compile_only_targets(
    script: Optional[Path | str], package_dir: Optional[Path | str]
) -> List[Path]:
    if package_dir:
        root = Path(package_dir)
        return [
            candidate
            for candidate in sorted(root.rglob("*.py"))
            if candidate.is_file() and candidate.name not in COMPILE_ONLY_KEEP
        ]
    return [Path(script)] if script else []


def _compile_package_sources(
    targets: Sequence[Path], *, optimize: int = 2, remove_source: bool = True
) -> HardeningReport:
    if not targets:
        return HardeningReport("compile-only", False, "no hay fuentes que compilar")
    artifacts: List[str] = []
    failures: List[str] = []
    for target in targets:
        report = compile_to_bytecode(target, optimize=optimize, remove_source=remove_source)
        if report.applied:
            artifacts.extend(report.artifacts)
        else:
            failures.append(f"{target.name}: {report.detail}")
    if not artifacts:
        return HardeningReport("compile-only", False, "; ".join(failures)[:400])
    detail = f"bytecode optimizado (O{optimize}) de {len(artifacts)} archivo(s)"
    detail += "; fuentes retirados" if remove_source else "; fuentes conservados (zipapp)"
    if failures:
        detail += f"; {len(failures)} fallo(s): " + "; ".join(failures)[:200]
    return HardeningReport("compile-only", True, detail, artifacts)


def rename_symbols(binary: Path | str) -> HardeningReport:
    """Elimina símbolos locales y de depuración (``strip --strip-all``).

    Complementa ``strip`` (que quita la tabla de símbolos) borrando además los
    nombres locales, lo que dificulta la ingeniería inversa del binario.
    """
    binary = Path(binary)
    tool = shutil.which("strip") or shutil.which("llvm-strip")
    if not tool:
        return HardeningReport("rename-symbols", False, "strip no disponible")
    if not binary.is_file():
        return HardeningReport("rename-symbols", False, f"no existe el binario: {binary}")
    proc = _run([tool, "--strip-all", "--strip-unneeded", str(binary)])
    if proc.returncode != 0:
        return HardeningReport("rename-symbols", False, (proc.stderr or proc.stdout).strip()[:400])
    return HardeningReport("rename-symbols", True, "símbolos locales eliminados", [str(binary)])


def apply_all(
    *,
    binary: Optional[Path | str] = None,
    script: Optional[Path | str] = None,
    package_dir: Optional[Path | str] = None,
    icon: Optional[Path | str] = None,
    methods: Optional[Sequence[str]] = None,
    remove_source: bool = True,
    log_callback=None,
) -> List[HardeningReport]:
    """Aplica los métodos de blindaje solicitados y devuelve sus informes.

    Los métodos que no aplican al artefacto disponible se registran como no
    aplicados en lugar de interrumpir el flujo. ``remove_source=False`` conserva
    los ``.py`` del paquete para los builds ``zipapp``.
    """
    selected = [m for m in (methods or method_names())]
    results: List[Optional[HardeningReport]] = [None] * len(selected)

    def _log(message: str) -> None:
        if log_callback:
            log_callback(message)

    # Los manifiestos de digests deben describir el árbol final, así que
    # `compile-only` se ejecuta después de las transformaciones de fuente y
    # antes de `integrity`/`checksum`, aunque se hayan pedido en otro orden.
    # `integrity` va antes que `checksum` para que este último cubra también el
    # manifiesto de integridad: al reutilizar la carpeta del paquete, el orden
    # inverso hacía que el manifiesto de digests cambiara entre builds idénticos.
    def _priority(method: str) -> int:
        if method == "compile-only":
            return 2
        if method == "integrity":
            return 3
        if method == "checksum":
            return 4
        return 1

    for index in sorted(range(len(selected)), key=lambda i: (_priority(selected[i]), i)):
        method = selected[index]
        try:
            if method == "strip" and binary:
                report = strip_binary(binary)
            elif method == "upx" and binary:
                report = upx_compress(binary)
            elif method == "checksum" and package_dir:
                report = write_checksum_manifest(package_dir)
            elif method == "anti-debug" and script:
                report = inject_anti_debug(script)
            elif method == "obfuscate" and script:
                report = obfuscate_strings(script)
            elif method == "resource" and binary:
                report = attach_resource(binary, icon)
            elif method == "sign" and binary:
                report = sign_binary(binary)
            elif method == "integrity" and package_dir:
                report = embed_integrity_manifest(package_dir)
            elif method == "compile-only" and (script or package_dir):
                report = _compile_package_sources(
                    _compile_only_targets(script, package_dir),
                    remove_source=remove_source,
                )
            elif method == "rename-symbols" and binary:
                report = rename_symbols(binary)
            else:
                report = HardeningReport(method, False, "artefacto no aplicable")
        except Exception as exc:  # el blindaje nunca debe abortar la compilación
            report = HardeningReport(method, False, f"error: {exc}")
        results[index] = report
        status = "OK" if report.applied else "OMITIDO"
        _log(f"[harden:{method}] {status} — {report.detail}")
    return [report for report in results if report is not None]


def available_methods() -> Dict[str, bool]:
    """Estado de disponibilidad de las herramientas de cada método."""
    return {
        "strip": bool(shutil.which("strip") or shutil.which("llvm-strip")),
        "upx": bool(shutil.which("upx") or shutil.which("upx-ucl")),
        "checksum": True,
        "anti-debug": True,
        "obfuscate": True,
        "resource": bool(shutil.which("objcopy") or shutil.which("llvm-objcopy")),
        "sign": True,
        "integrity": True,
        "compile-only": True,
        "rename-symbols": bool(shutil.which("strip") or shutil.which("llvm-strip")),
    }
