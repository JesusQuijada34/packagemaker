#!/usr/bin/env python3
"""Crea o repara la automatización de issues de Package Maker.

La automatización rota ``ac8c88e1-...`` apunta a un plugin local en ``/tmp``.
Este script crea un prompt preset permanente (sin rutas locales) y puede
desactivar la automatización rota. No borra nada sin ``--yes``.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

DEFAULT_HOST = "https://app.all-hands.dev"
DEFAULT_REPO = "JesusQuijada34/packagemaker"
DEFAULT_NAME = f"Issues - {DEFAULT_REPO}"
BROKEN_AUTOMATION_ID = "ac8c88e1-3da9-46a3-b0ed-06eb1338547c"
PROMPT_PATH = Path(__file__).resolve().parent.parent / "automation" / "issues-bot" / "PROMPT.md"


def _host(value: Optional[str]) -> str:
    return (value or os.environ.get("OPENHANDS_HOST") or DEFAULT_HOST).rstrip("/")


def _api_key() -> str:
    key = os.environ.get("OPENHANDS_API_KEY", "").strip()
    if not key:
        raise SystemExit(
            "Falta OPENHANDS_API_KEY. Genera una clave nueva en OpenHands y expórtala."
        )
    return key


def _request(method: str, path: str, payload: Optional[Dict[str, Any]] = None, *, host: str) -> Any:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        f"{_host(host)}{path}",
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {_api_key()}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as response:
            raw = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            detail = json.loads(raw).get("detail") or json.loads(raw).get("message") or raw
        except Exception:
            detail = raw
        if exc.code == 401:
            raise SystemExit(
                "OPENHANDS_API_KEY inválida o expirada (HTTP 401). "
                "Genera una clave nueva en OpenHands y vuelve a ejecutar el script."
            ) from exc
        raise SystemExit(f"HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise SystemExit(f"No se pudo conectar con {_host(host)}: {exc.reason}") from exc
    if not raw.strip():
        return {}
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"Respuesta no JSON de {path}: {raw[:300]}") from exc


def build_payload(
    prompt: str,
    *,
    repo: str = DEFAULT_REPO,
    name: str = DEFAULT_NAME,
    timeout: int = 3600,
) -> Dict[str, Any]:
    """Payload del prompt preset. Sin plugins locales ni rutas /tmp."""
    return {
        "name": name,
        "prompt": prompt,
        "trigger": {
            "type": "event",
            "source": "github",
            "on": ["issues.opened", "issue_comment.created"],
            "filter": f"repository.full_name == '{repo}'",
        },
        "repos": [{"url": f"https://github.com/{repo}", "ref": "main"}],
        "timeout": timeout,
    }


def _automations(response: Any) -> List[Dict[str, Any]]:
    if isinstance(response, list):
        return response
    if isinstance(response, dict):
        for key in ("automations", "items", "data"):
            value = response.get(key)
            if isinstance(value, list):
                return value
    return []


def _print_automation(item: Dict[str, Any]) -> None:
    trigger = item.get("trigger") or {}
    plugin = item.get("plugin_spec") or {}
    print(f"{item.get('id')} | enabled={item.get('enabled')} | {item.get('name')}")
    print(f"  trigger: {json.dumps(trigger, ensure_ascii=False)}")
    print(f"  tarball: {item.get('tarball_path')} | entrypoint: {item.get('entrypoint')}")
    if plugin:
        print(f"  plugin_spec: {json.dumps(plugin, ensure_ascii=False)}")


def cmd_list(args: argparse.Namespace) -> int:
    data = _request("GET", "/api/automation/v1?limit=50", host=args.host)
    items = _automations(data)
    if not items:
        print("No hay automatizaciones visibles.")
        return 0
    for item in items:
        marker = "  <-- ROTA" if item.get("id") == BROKEN_AUTOMATION_ID else ""
        print(f"{item.get('id')} | enabled={item.get('enabled')} | {item.get('name')}{marker}")
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    item = _request("GET", f"/api/automation/v1/{args.id}", host=args.host)
    _print_automation(item)
    return 0


def cmd_runs(args: argparse.Namespace) -> int:
    data = _request("GET", f"/api/automation/v1/{args.id}/runs?limit=20", host=args.host)
    runs = data.get("runs", data) if isinstance(data, dict) else data
    if not isinstance(runs, list):
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0
    if not runs:
        print("Sin runs.")
        return 0
    for run in runs:
        print(
            f"{run.get('created_at')} | {run.get('status')} | "
            f"conversation={run.get('conversation_id')} | error={run.get('error_detail')}"
        )
    return 0


def cmd_create(args: argparse.Namespace) -> int:
    prompt = Path(args.prompt).read_text(encoding="utf-8")
    payload = build_payload(prompt, repo=args.repo, name=args.name, timeout=args.timeout)
    if args.dry_run:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    created = _request("POST", "/api/automation/v1/preset/prompt", payload, host=args.host)
    print(f"Creada: {created.get('id')} | {created.get('name')}")
    print(f"trigger: {json.dumps(created.get('trigger'), ensure_ascii=False)}")
    return 0


def cmd_disable(args: argparse.Namespace) -> int:
    if not args.yes:
        raise SystemExit("Desactivar una automatización requiere --yes.")
    result = _request(
        "PATCH", f"/api/automation/v1/{args.id}", {"enabled": False}, host=args.host
    )
    print(f"Desactivada: {result.get('id')} | enabled={result.get('enabled')}")
    return 0


def cmd_replace(args: argparse.Namespace) -> int:
    if not args.yes:
        raise SystemExit("Reemplazar una automatización requiere --yes.")
    prompt = Path(args.prompt).read_text(encoding="utf-8")
    payload = build_payload(prompt, repo=args.repo, name=args.name, timeout=args.timeout)
    created = _request("POST", "/api/automation/v1/preset/prompt", payload, host=args.host)
    print(f"Creada: {created.get('id')} | {created.get('name')}")
    old = _request(
        "PATCH", f"/api/automation/v1/{args.id}", {"enabled": False}, host=args.host
    )
    print(f"Desactivada la anterior: {old.get('id')} | enabled={old.get('enabled')}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default=None, help="Host de automatizaciones (o OPENHANDS_HOST).")
    parser.add_argument("--repo", default=DEFAULT_REPO, help="owner/repo que atiende el bot.")
    parser.add_argument("--name", default=DEFAULT_NAME, help="Nombre de la automatización nueva.")
    parser.add_argument("--timeout", type=int, default=3600, help="Timeout del run en segundos.")
    parser.add_argument(
        "--prompt",
        default=str(PROMPT_PATH),
        help="Ruta del prompt (por defecto automation/issues-bot/PROMPT.md).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser("list", help="Lista automatizaciones.")
    p_list.set_defaults(func=cmd_list)

    p_show = sub.add_parser("show", help="Muestra una automatización.")
    p_show.add_argument("id", nargs="?", default=BROKEN_AUTOMATION_ID)
    p_show.set_defaults(func=cmd_show)

    p_runs = sub.add_parser("runs", help="Lista los últimos runs de una automatización.")
    p_runs.add_argument("id", nargs="?", default=BROKEN_AUTOMATION_ID)
    p_runs.set_defaults(func=cmd_runs)

    p_create = sub.add_parser("create", help="Crea el prompt preset de issues.")
    p_create.add_argument("--dry-run", action="store_true", help="Solo imprime el payload.")
    p_create.set_defaults(func=cmd_create)

    p_disable = sub.add_parser("disable", help="Desactiva una automatización rota.")
    p_disable.add_argument("id", nargs="?", default=BROKEN_AUTOMATION_ID)
    p_disable.add_argument("--yes", action="store_true", help="Confirma la desactivación.")
    p_disable.set_defaults(func=cmd_disable)

    p_replace = sub.add_parser("replace", help="Crea la nueva y desactiva la rota.")
    p_replace.add_argument("id", nargs="?", default=BROKEN_AUTOMATION_ID)
    p_replace.add_argument("--yes", action="store_true", help="Confirma el reemplazo.")
    p_replace.set_defaults(func=cmd_replace)
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
