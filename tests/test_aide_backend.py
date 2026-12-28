# -*- coding: utf-8 -*-
"""AIDE: disponibilidad honesta, saneado del contexto y privacidad."""

import asyncio
import json
import os
import shutil
import socket
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lib import aide_backend
from lib.i18n import tr


class AvailabilityTest(unittest.TestCase):
    def test_copilot_without_sdk_reports_missing_sdk(self):
        with mock.patch.dict(sys.modules, {"copilot": None}):
            state = aide_backend.copilot_available()
        self.assertFalse(state.ok)
        self.assertEqual(state.reason, "missing_sdk")
        # La interfaz traduce el motivo; el backend no lleva texto de usuario.
        self.assertTrue(tr("aide.state_missing_sdk").startswith("Falta"))

    def test_openai_without_endpoint_is_unavailable(self):
        state = aide_backend.openai_available({"endpoint": "", "api_key": "k"})
        self.assertFalse(state.ok)
        self.assertEqual(state.reason, "no_endpoint")

    def test_openai_without_key_is_unavailable(self):
        state = aide_backend.openai_available(
            {"endpoint": "https://x/v1", "api_key": ""}
        )
        self.assertFalse(state.ok)
        self.assertEqual(state.reason, "no_key")

    def test_openai_with_endpoint_and_key_is_available(self):
        state = aide_backend.openai_available(
            {"endpoint": "https://x/v1", "api_key": "k"}
        )
        self.assertTrue(state.ok)
        self.assertTrue(bool(state))

    def test_availability_routes_by_provider(self):
        with mock.patch.object(
            aide_backend,
            "openai_available",
            return_value=aide_backend.Availability(True, "ready"),
        ) as spy:
            aide_backend.availability({"provider": "openai"})
        spy.assert_called_once()

    def test_ask_refuses_when_provider_unavailable(self):
        answer = aide_backend.ask(
            "hola", settings={"provider": "openai", "endpoint": "", "api_key": ""}
        )
        self.assertFalse(answer.ok)
        self.assertTrue(answer.error)

    def test_copilot_availability_does_not_import_the_sdk(self):
        """Abrir AIDE no debe importar el SDK en el hilo de la GUI (#79/#80)."""
        import builtins

        imports = []
        real_import = builtins.__import__

        def guarded(name, *args, **kwargs):
            if name == "copilot":
                imports.append(name)
            return real_import(name, *args, **kwargs)

        with mock.patch("builtins.__import__", guarded), mock.patch(
            "importlib.util.find_spec", return_value=object()
        ), mock.patch("lib.github_identity.load_token", return_value="t"):
            state = aide_backend.copilot_available()
        self.assertTrue(state.ok)
        self.assertEqual(imports, [], "la comprobación no debe importar el SDK")


class PromptTest(unittest.TestCase):
    def test_system_prompt_mentions_repo_rules(self):
        prompt = aide_backend.build_system_prompt("3.2.7")
        self.assertIn("PackageMaker", prompt)
        self.assertIn("3.2.7", prompt)
        self.assertIn("projectNameFormatter", prompt)

    def test_prompt_without_files_has_no_context_block(self):
        prompt = aide_backend.compose_prompt("solo esto")
        self.assertIn("solo esto", prompt)
        self.assertNotIn("Contexto del proyecto", prompt)

    def test_context_block_sanitises_credentials(self):
        files = {"config.py": "TOKEN=ghp_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\n"}
        block = aide_backend.build_context_block(files)
        self.assertNotIn("ghp_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", block)
        self.assertIn("config.py", block)

    def test_compose_prompt_orders_system_context_message(self):
        prompt = aide_backend.compose_prompt("pregunta", {"a.py": "x = 1"})
        self.assertLess(prompt.index("PackageMaker"), prompt.index("Contexto del proyecto"))
        self.assertLess(prompt.index("Contexto del proyecto"), prompt.index("pregunta"))


class HistoryBudgetTest(unittest.TestCase):
    """La conversación que viaja en cada consulta tiene un tope.

    ``aide_history`` ya recorta lo que se guarda, pero la página acumula todos
    los turnos de la sesión; sin este tope el prompt crecía sin límite.
    """

    def _turns(self, count, question_chars=1000, reply_chars=2000):
        return [
            (f"pregunta-{index} " + "a" * question_chars, f"respuesta-{index} " + "b" * reply_chars)
            for index in range(count)
        ]

    def test_a_long_conversation_stays_within_the_budget(self):
        block = aide_backend.build_history_block(self._turns(300))
        self.assertLessEqual(len(block), aide_backend.MAX_HISTORY_CHARS + 1000)
        self.assertIn("pregunta-299", block)
        self.assertNotIn("pregunta-0 ", block)

    def test_build_messages_keeps_only_the_recent_turns(self):
        messages = aide_backend.build_messages("hola", None, "3.2.7", self._turns(300))
        self.assertLessEqual(len(messages), 1 + 2 * aide_backend.MAX_HISTORY_TURNS + 1)
        self.assertEqual(messages[-1]["content"], "hola")
        self.assertIn("pregunta-299", messages[-3]["content"])
        self.assertNotIn("pregunta-0 ", json.dumps(messages))

    def test_the_newest_turn_always_travels(self):
        huge = ("pregunta enorme " + "x" * 100000, "respuesta enorme " + "y" * 100000)
        kept = aide_backend.trim_history([("vieja", "vieja"), huge])
        self.assertEqual(kept, [huge])

    def test_a_short_conversation_is_kept_whole(self):
        turns = self._turns(3)
        self.assertEqual(aide_backend.trim_history(turns), turns)

    def test_malformed_entries_are_skipped(self):
        kept = aide_backend.trim_history(["suelto", None, ("pregunta", "respuesta")])
        self.assertEqual(kept, [("pregunta", "respuesta")])


class CollectContextTest(unittest.TestCase):
    def test_collects_only_allowed_text_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "main.py").write_text("print(1)\n", encoding="utf-8")
            (root / "datos.json").write_text("{}\n", encoding="utf-8")
            (root / "foto.png").write_bytes(b"\x89PNG\r\n")
            (root / ".env").write_text("SECRETO=1\n", encoding="utf-8")
            (root / ".git").mkdir()
            (root / ".git" / "config").write_text("x", encoding="utf-8")
            context = aide_backend.collect_project_context(root)
        self.assertEqual(sorted(context), ["datos.json", "main.py"])

    def test_respects_file_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for i in range(10):
                (root / f"f{i}.py").write_text("x = 1\n", encoding="utf-8")
            context = aide_backend.collect_project_context(root, max_files=3)
        self.assertEqual(len(context), 3)

    def test_truncates_long_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "largo.py").write_text("x" * 5000, encoding="utf-8")
            context = aide_backend.collect_project_context(root, max_chars=100)
        self.assertEqual(len(context["largo.py"]), 100)

    def test_missing_directory_returns_empty(self):
        self.assertEqual(aide_backend.collect_project_context("/no/existe"), {})

    def test_file_in_utf16_is_decoded(self):
        """R-4d2b9e71: un fichero en «Unicode» (UTF-16) se enviaba con NUL."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "datos.json").write_bytes('{"nombre": "ñ"}\n'.encode("utf-16"))
            context = aide_backend.collect_project_context(root)
        self.assertEqual(context["datos.json"], '{"nombre": "ñ"}\n')
        self.assertNotIn("\x00", context["datos.json"])


class CollectContextTraversalTest(unittest.TestCase):
    """R-9e4b1d72 (issue #88): el contexto del proyecto se recorría entero.

    ``sorted(root.rglob("*"))`` materializaba el árbol completo antes de mirar
    ``max_files``: en un proyecto con ``__pycache__``/``build`` el asistente
    recibía bytecode en vez del código y, con miles de ficheros, el envío se
    quedaba congelado.
    """

    def test_generated_directories_are_not_sent_as_context(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app.py").write_text("print('hola')\n", encoding="utf-8")
            for heavy in ("__pycache__", "build", "dist", "node_modules", "venv"):
                folder = root / heavy
                folder.mkdir()
                (folder / "cache.py").write_text("x = 1\n", encoding="utf-8")
            (root / "proyecto.egg-info").mkdir()
            (root / "proyecto.egg-info" / "metadata.txt").write_text(
                "Name: x\n", encoding="utf-8"
            )
            context = aide_backend.collect_project_context(root)
        self.assertEqual(sorted(context), ["app.py"])

    def test_root_files_come_before_subfolders(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "main.py").write_text("print(1)\n", encoding="utf-8")
            (root / "docs").mkdir()
            (root / "docs" / "readme.md").write_text("# doc\n", encoding="utf-8")
            context = aide_backend.collect_project_context(root, max_files=1)
        self.assertEqual(sorted(context), ["main.py"])

    def test_stops_walking_when_the_limit_is_reached(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app.py").write_text("print(1)\n", encoding="utf-8")
            heavy = root / "build"
            heavy.mkdir()
            for index in range(300):
                (heavy / f"f{index}.py").write_text("x = 1\n", encoding="utf-8")

            visited = []
            real_iterdir = Path.iterdir

            def spy(self):
                visited.append(self)
                return real_iterdir(self)

            with mock.patch.object(Path, "iterdir", spy):
                context = aide_backend.collect_project_context(root)

        self.assertEqual(sorted(context), ["app.py"])
        # Sólo se lista la raíz: no se recorre el árbol completo.
        self.assertEqual([str(path) for path in visited], [str(root)])

    def test_entry_budget_bounds_a_flat_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for index in range(50):
                (root / f"foto{index}.png").write_bytes(b"\x89PNG\r\n")
            context = aide_backend.collect_project_context(
                root, max_files=10, max_entries=5
            )
        self.assertEqual(context, {})

    def test_symlinked_directories_are_not_followed(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as out:
            root = Path(tmp)
            outside = Path(out)
            (root / "app.py").write_text("print(1)\n", encoding="utf-8")
            (outside / "secreto.py").write_text("x = 1\n", encoding="utf-8")
            (root / "enlace").symlink_to(outside, target_is_directory=True)
            context = aide_backend.collect_project_context(root)
        self.assertEqual(sorted(context), ["app.py"])


class CollectContextSpecialFilesTest(unittest.TestCase):
    """R-9f2b6a31 (issue #214): un FIFO con sufijo de texto congelaba el envío.

    ``read_text_tolerant()`` abre el camino y espera a un escritor que no
    llega, así que el hilo ``pm-aide`` se quedaba dentro de la lectura.
    """

    def _collect_with_watchdog(self, root, timeout=10.0):
        result = {}
        done = threading.Event()

        def run():
            try:
                result["context"] = aide_backend.collect_project_context(root)
            finally:
                done.set()

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        if not done.wait(timeout):
            self.fail("collect_project_context() no terminó: se quedó leyendo")
        return result["context"]

    @unittest.skipUnless(hasattr(os, "mkfifo"), "mkfifo no existe en Windows")
    def test_fifo_with_text_suffix_is_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "main.py").write_text("x = 1\n", encoding="utf-8")
            os.mkfifo(root / "notas.txt")
            context = self._collect_with_watchdog(root)
        self.assertEqual(sorted(context), ["main.py"])

    @unittest.skipUnless(hasattr(os, "mkfifo"), "mkfifo no existe en Windows")
    def test_fifo_in_subfolder_is_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "main.py").write_text("x = 1\n", encoding="utf-8")
            (root / "datos").mkdir()
            (root / "datos" / "cola.json").write_text("{}", encoding="utf-8")
            os.mkfifo(root / "datos" / "cola.txt")
            context = self._collect_with_watchdog(root)
        self.assertEqual(sorted(context), ["datos/cola.json", "main.py"])

    @unittest.skipUnless(hasattr(os, "mkfifo"), "mkfifo no existe en Windows")
    def test_socket_file_is_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "main.py").write_text("x = 1\n", encoding="utf-8")
            server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            try:
                server.bind(str(root / "canal.txt"))
                context = self._collect_with_watchdog(root)
            finally:
                server.close()
        self.assertEqual(sorted(context), ["main.py"])

    def test_symlink_to_a_regular_file_is_still_sent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "main.py").write_text("x = 1\n", encoding="utf-8")
            (root / "enlace.py").symlink_to(root / "main.py")
            context = aide_backend.collect_project_context(root)
        self.assertEqual(sorted(context), ["enlace.py", "main.py"])
        self.assertEqual(context["enlace.py"], "x = 1\n")


class CopilotClientCompatibilityTest(unittest.TestCase):
    """R-6b8d4a21 (issue #48) y #69: el SDK exige un ``mode`` válido."""

    def test_a_client_that_requires_mode_is_created_in_coding_agent_mode(self):
        calls = []

        class Client:
            def __init__(self, **kwargs):
                calls.append(dict(kwargs))
                if "mode" not in kwargs:
                    raise TypeError(
                        "Client.__init__() missing 1 required keyword-only "
                        "argument: 'mode'"
                    )

        aide_backend._new_copilot_client(Client)
        self.assertEqual(calls, [{}, {"mode": "coding-agent"}])

    def test_an_invalid_mode_is_retried_with_an_accepted_value(self):
        """Issue #69: «mode must be 'coding-agent' or 'empty'»."""
        calls = []

        class Client:
            def __init__(self, **kwargs):
                calls.append(dict(kwargs))
                mode = kwargs.get("mode", "copilot-cli")
                if mode not in ("coding-agent", "empty"):
                    raise ValueError("mode must be 'coding-agent' or 'empty'")

        aide_backend._new_copilot_client(Client)
        self.assertEqual(calls, [{}, {"mode": "coding-agent"}])

    def test_empty_is_used_when_coding_agent_is_rejected(self):
        calls = []

        class Client:
            def __init__(self, **kwargs):
                calls.append(dict(kwargs))
                if kwargs.get("mode") != "empty":
                    raise ValueError("mode must be 'coding-agent' or 'empty'")

        aide_backend._new_copilot_client(Client)
        self.assertEqual(calls, [{}, {"mode": "coding-agent"}, {"mode": "empty"}])

    def test_a_client_without_mode_is_created_unchanged(self):
        calls = []

        class Client:
            def __init__(self):
                calls.append(True)

        aide_backend._new_copilot_client(Client)
        self.assertEqual(calls, [True])

    def test_unrelated_type_errors_are_not_swallowed(self):
        class Client:
            def __init__(self):
                raise TypeError("boom")

        with self.assertRaises(TypeError):
            aide_backend._new_copilot_client(Client)

    def test_unrelated_value_errors_are_not_swallowed(self):
        class Client:
            def __init__(self):
                raise ValueError("boom")

        with self.assertRaises(ValueError):
            aide_backend._new_copilot_client(Client)


class _FakeSession:
    def __init__(self, text="hola"):
        self._text = text

    async def send_and_wait(self, _prompt):
        class Response:
            data = type("Data", (), {"content": self._text})()

        return Response()


class _RoutingFailureSession:
    """Sesión «auto»: el servicio de routing no responde (issues #79/#80)."""

    async def send_and_wait(self, _prompt):
        raise RuntimeError(
            "JSON-RPC Error -32603: Execution failed: Auto couldn't pick a model: "
            "the routing service is unavailable (a network error after 2 attempts). "
            "Try again, or choose a different model."
        )


class _FakeCopilotClient:
    """SDK mínimo: sólo lo que usa ``_ask_copilot``."""

    models: tuple = ("gpt-4.1", "claude-sonnet-4.5")
    list_models_available = True

    def __init__(self):
        self.created = []
        self.started = False
        self.stopped = False

    async def start(self):
        self.started = True

    async def stop(self):
        self.stopped = True

    async def list_models(self):
        return list(self.models)

    async def create_session(self, model):
        self.created.append(model)
        if model not in self.models:
            raise RuntimeError(
                "JSON-RPC Error -32603: Execution failed: "
                f'Model "{model}" is not available.'
            )
        return _FakeSession()


def _slow_client(step: float) -> "_FakeCopilotClient":
    """Cliente que tarda ``step`` segundos en cada paso del envío."""

    class Session:
        async def send_and_wait(self, _prompt):
            await asyncio.sleep(step)

            class Response:
                data = type("Data", (), {"content": "hola"})()

            return Response()

    class Client(_FakeCopilotClient):
        async def start(self):
            await asyncio.sleep(step)
            self.started = True

        async def list_models(self):
            await asyncio.sleep(step)
            return list(self.models)

        async def create_session(self, model):
            self.created.append(model)
            await asyncio.sleep(step)
            return Session()

    return Client()


class CopilotModelResolutionTest(unittest.TestCase):
    """R-6f2a9d17 (issues #71 y #77): «gpt-5.4» no existe en Copilot."""

    def setUp(self):
        aide_backend._rejected_models.clear()
        self.addCleanup(aide_backend._rejected_models.clear)

    def _ask(self, client, model):
        module = mock.Mock(CopilotClient=lambda: client)
        with mock.patch.dict(sys.modules, {"copilot": module}):
            return aide_backend._ask_copilot(
                "hola",
                {"provider": "copilot", "model": model},
                timeout=5,
            )

    def test_default_model_is_not_the_legacy_placeholder(self):
        self.assertEqual(aide_backend.DEFAULT_MODEL, "gpt-4.1")
        self.assertNotEqual(aide_backend.normalize_model("gpt-5.4"), "gpt-5.4")

    def test_blank_or_legacy_model_falls_back_to_the_default(self):
        self.assertEqual(aide_backend.normalize_model(""), aide_backend.DEFAULT_MODEL)
        self.assertEqual(
            aide_backend.normalize_model(" gpt-5.4 "), aide_backend.DEFAULT_MODEL
        )
        self.assertEqual(aide_backend.normalize_model("gpt-5"), "gpt-5")

    def test_routing_model_is_never_requested(self):
        """Issues #79/#80: «auto» delega en el routing, que puede no estar."""
        self.assertEqual(aide_backend.normalize_model("auto"), aide_backend.DEFAULT_MODEL)
        self.assertEqual(aide_backend.normalize_model("AUTO"), aide_backend.DEFAULT_MODEL)

    def test_availability_check_does_not_import_the_sdk(self):
        """Abrir AIDE no debe ejecutar el SDK en el hilo de la GUI (R-4b2d8f60)."""
        import builtins

        real_import = builtins.__import__
        imported = []

        def guard(name, *args, **kwargs):
            imported.append(name)
            return real_import(name, *args, **kwargs)

        with mock.patch.object(aide_backend, "_module_available", return_value=True):
            with mock.patch("builtins.__import__", guard):
                aide_backend.copilot_available()
        self.assertNotIn(aide_backend.COPILOT_MODULE, imported)

    def test_configured_model_is_kept_when_available(self):
        client = _FakeCopilotClient()
        answer = self._ask(client, "claude-sonnet-4.5")
        self.assertTrue(answer.ok)
        self.assertEqual(answer.model, "claude-sonnet-4.5")
        self.assertEqual(client.created, ["claude-sonnet-4.5"])

    def test_missing_model_is_replaced_by_an_available_one(self):
        client = _FakeCopilotClient()
        answer = self._ask(client, "modelo-inventado")
        self.assertTrue(answer.ok)
        self.assertEqual(answer.model, "gpt-4.1")
        self.assertEqual(client.created, ["gpt-4.1"])

    def test_routing_model_in_the_list_is_skipped(self):
        """El SDK ofrece «auto»; nunca debe elegirse como modelo de la sesión."""

        class Client(_FakeCopilotClient):
            models = ("auto", "gpt-5")

            async def create_session(self, model):
                self.created.append(model)
                if model == "auto":
                    return _RoutingFailureSession()
                return _FakeSession()

        client = Client()
        answer = self._ask(client, aide_backend.DEFAULT_MODEL)
        self.assertTrue(answer.ok)
        self.assertEqual(answer.model, "gpt-5")
        self.assertNotIn("auto", client.created)

    def test_routing_failure_at_send_time_is_explained(self):
        """Si el routing falla igualmente, se explica en vez de volcar el error."""

        class Client(_FakeCopilotClient):
            models = ("gpt-4.1",)

            async def create_session(self, model):
                self.created.append(model)
                return _RoutingFailureSession()

        client = Client()
        answer = self._ask(client, aide_backend.DEFAULT_MODEL)
        self.assertFalse(answer.ok)
        self.assertEqual(answer.error_key, "aide.model_routing")

    def test_legacy_model_is_never_sent_to_the_sdk(self):
        client = _FakeCopilotClient()
        answer = self._ask(client, "gpt-5.4")
        self.assertTrue(answer.ok)
        self.assertNotIn("gpt-5.4", client.created)

    def test_model_error_is_retried_when_listing_is_unavailable(self):
        client = _FakeCopilotClient()
        client.models = ("gpt-5",)
        client.list_models_available = False
        client.list_models = None
        answer = self._ask(client, "modelo-inventado")
        self.assertTrue(answer.ok)
        self.assertEqual(answer.model, "gpt-5")
        self.assertEqual(client.created, ["modelo-inventado", "gpt-4.1", "gpt-5"])

    def test_all_models_failing_reports_the_available_ones(self):
        client = _FakeCopilotClient()
        client.models = ()
        answer = self._ask(client, "modelo-inventado")
        self.assertFalse(answer.ok)
        self.assertEqual(answer.error_key, "aide.model_unavailable_hint")

    def test_model_listing_accepts_objects_dicts_and_strings(self):
        import asyncio

        class Model:
            def __init__(self, model_id):
                self.id = model_id

        class Client:
            async def list_models(self):
                return {
                    "models": [
                        Model("gpt-4.1"),
                        {"id": "gpt-5"},
                        "claude-sonnet-4.5",
                    ]
                }

        self.assertEqual(
            asyncio.run(aide_backend._available_models(Client())),
            ["gpt-4.1", "gpt-5", "claude-sonnet-4.5"],
        )

    def test_unrelated_errors_are_not_retried(self):
        class Client(_FakeCopilotClient):
            async def create_session(self, model):
                self.created.append(model)
                raise ValueError("boom")

        client = Client()
        answer = self._ask(client, "gpt-4.1")
        self.assertFalse(answer.ok)
        self.assertIn("boom", answer.error)
        self.assertEqual(client.created, ["gpt-4.1"])


class _SendTimeRejectingSession:
    """El SDK acepta la sesión pero rechaza el modelo al enviar (issue #81).

    El SDK real valida la disponibilidad del modelo al procesar el mensaje, no
    al crear la sesión, y devuelve el error con su traceback dentro del texto.
    """

    def __init__(self, model, entitled):
        self.model = model
        self.entitled = entitled

    async def send_and_wait(self, _prompt):
        if self.model not in self.entitled:
            raise RuntimeError(
                "JsonRpcClient.request JSON-RPC request finished\n"
                "Traceback (most recent call last):\n"
                '  File "copilot/_jsonrpc.py", line 330, in request\n'
                "copilot._jsonrpc.JsonRpcError: JSON-RPC Error -32603: "
                f'Execution failed: Model "{self.model}" is not available.'
            )
        return await _FakeSession().send_and_wait(_prompt)


class SendTimeModelResolutionTest(unittest.TestCase):
    """Issue #81: el modelo puede rechazarse al enviar, no al crear sesión."""

    def _ask(self, client, model):
        module = mock.Mock(CopilotClient=lambda: client)
        with mock.patch.dict(sys.modules, {"copilot": module}):
            return aide_backend._ask_copilot(
                "hola",
                {"provider": "copilot", "model": model},
                timeout=5,
            )

    def _client(self, models, entitled):
        class Client(_FakeCopilotClient):
            async def create_session(self, model):
                self.created.append(model)
                return _SendTimeRejectingSession(model, entitled)

        client = Client()
        client.models = models
        return client

    def test_model_rejected_at_send_time_is_retried_with_another(self):
        client = self._client(("gpt-4.1", "gpt-5"), ("gpt-5",))
        answer = self._ask(client, "gpt-4.1")
        self.assertTrue(answer.ok)
        self.assertEqual(answer.model, "gpt-5")
        self.assertEqual(client.created, ["gpt-4.1", "gpt-5"])

    def test_all_models_rejected_at_send_time_are_explained(self):
        client = self._client(("gpt-4.1",), ())
        answer = self._ask(client, "gpt-4.1")
        self.assertFalse(answer.ok)
        self.assertEqual(answer.error_key, "aide.model_unavailable")
        self.assertIn("gpt-4.1", answer.error_params["models"])
        # El traceback del SDK no debe llegar a la interfaz.
        self.assertNotIn("Traceback", answer.error)

    def test_unrelated_send_error_is_shortened(self):
        class Session:
            async def send_and_wait(self, _prompt):
                raise RuntimeError("traza\nTraceback (most recent call last):\nValueError: boom")

        class Client(_FakeCopilotClient):
            async def create_session(self, model):
                self.created.append(model)
                return Session()

        answer = self._ask(Client(), "gpt-4.1")
        self.assertFalse(answer.ok)
        self.assertEqual(answer.error, "ValueError: boom")


class SendPathTimeoutTest(unittest.TestCase):
    """R-9e4b1d72 (issue #88): la espera al enviar no puede quedar sin fin.

    Sólo ``send_and_wait`` estaba acotado. Un catálogo, un arranque del SDK o
    una creación de sesión que no respondían dejaban AIDE «pensando» para
    siempre aunque el envío tuviera un tiempo límite.
    """

    def setUp(self):
        aide_backend._rejected_models.clear()
        self.addCleanup(aide_backend._rejected_models.clear)

    def _ask(self, client, timeout=0.05):
        module = mock.Mock(CopilotClient=lambda: client)
        with mock.patch.dict(sys.modules, {"copilot": module}):
            return aide_backend._ask_copilot(
                "hola", {"provider": "copilot", "model": "gpt-4.1"}, timeout=timeout
            )

    def test_hung_model_listing_does_not_block_the_send(self):
        class Client(_FakeCopilotClient):
            async def list_models(self):
                await asyncio.sleep(2)
                return list(self.models)

        started = time.monotonic()
        answer = self._ask(Client())
        self.assertTrue(answer.ok)
        self.assertLess(time.monotonic() - started, 1.0)

    def test_hung_client_start_is_reported_as_a_connection_error(self):
        class Client(_FakeCopilotClient):
            async def start(self):
                await asyncio.sleep(2)

        client = Client()
        started = time.monotonic()
        answer = self._ask(client)
        self.assertFalse(answer.ok)
        self.assertLess(time.monotonic() - started, 1.0)
        self.assertEqual(answer.error_key, "aide.error_connection")
        self.assertTrue(client.stopped, "el cliente debe cerrarse aunque falle el arranque")

    def test_hung_session_creation_is_reported_as_a_connection_error(self):
        class Client(_FakeCopilotClient):
            async def create_session(self, model):
                await asyncio.sleep(2)

        started = time.monotonic()
        answer = self._ask(Client())
        self.assertFalse(answer.ok)
        self.assertLess(time.monotonic() - started, 1.0)
        self.assertEqual(answer.error_key, "aide.error_connection")

    def test_timeout_is_classified_as_connection(self):
        self.assertEqual(aide_backend.classify_error(TimeoutError()), "connection")

    def test_the_whole_send_shares_a_single_time_budget(self):
        """R-4c1f9e27 (issue #88): los tramos sumaban el ``timeout`` cada uno.

        Con un servicio que responde justo antes del límite, el arranque, el
        catálogo, la creación de sesión y el envío encadenaban cuatro esperas
        completas: medido con el código anterior, ``timeout=0.2`` tardaba
        0,72 s (3,6 veces) y con el valor por defecto podía superar los veinte
        minutos contando los reintentos por modelo.
        """
        started = time.monotonic()
        answer = self._ask(_slow_client(0.18), timeout=0.2)
        elapsed = time.monotonic() - started
        self.assertFalse(answer.ok)
        self.assertEqual(answer.error_key, "aide.error_connection")
        self.assertLess(elapsed, 0.35, "el envío superó su presupuesto")

    def test_a_slow_but_successful_send_still_fits_the_budget(self):
        answer = self._ask(_slow_client(0.05), timeout=1.0)
        self.assertTrue(answer.ok)
        self.assertEqual(answer.text, "hola")


class ModelSettingsTest(unittest.TestCase):
    class _Store:
        def __init__(self, values):
            self.values = values

        def get_user(self, key, default=None):
            return self.values.get(key, default)

    def _settings(self, **values):
        with mock.patch.object(
            aide_backend, "_store", lambda: self._Store(values)
        ):
            return aide_backend.get_settings()

    def test_saved_legacy_model_is_read_as_the_default(self):
        settings = self._settings(aide_provider="copilot", aide_model="gpt-5.4")
        self.assertEqual(settings["model"], aide_backend.DEFAULT_MODEL)

    def test_custom_openai_model_is_kept(self):
        settings = self._settings(
            aide_provider="openai", aide_model="mi-modelo-local"
        )
        self.assertEqual(settings["model"], "mi-modelo-local")


class ModelErrorCatalogTest(unittest.TestCase):
    def test_every_language_explains_the_model_failure(self):
        lang_dir = Path(__file__).resolve().parents[1] / "lang"
        catalogs = {
            path.stem: json.loads(path.read_text(encoding="utf-8"))
            for path in lang_dir.glob("*.json")
        }
        self.assertEqual(len(catalogs), 14)
        english = catalogs["en"]["aide"]
        for code, catalog in catalogs.items():
            aide = catalog["aide"]
            for key in ("model_unavailable", "model_unavailable_hint"):
                self.assertIn(key, aide, f"{code} no traduce {key}")
                self.assertIn("{model}", aide[key], f"{code} pierde {{model}}")
            self.assertIn("{models}", aide["model_unavailable"])
            # El aviso no debe sugerir un modelo concreto: puede ser justo el
            # que acaba de rechazarse (issue #81).
            self.assertNotIn(
                "gpt-4.1",
                aide["model_unavailable_hint"],
                f"{code} sugiere el modelo que acaba de fallar",
            )
            if code != "en":
                self.assertNotEqual(
                    aide["model_unavailable_hint"],
                    english["model_unavailable_hint"],
                    f"{code} deja el mensaje en inglés",
                )


class OpenAITransportTest(unittest.TestCase):
    def test_ask_openai_parses_content(self):
        payload = b'{"choices": [{"message": {"content": "hola"}}]}'

        class FakeResponse:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self):
                return payload

        with mock.patch.object(
            aide_backend.urllib.request, "urlopen", return_value=FakeResponse()
        ):
            answer = aide_backend._ask_openai(
                "x",
                {"endpoint": "https://x/v1", "api_key": "k", "model": "m"},
                timeout=5,
            )
        self.assertTrue(answer.ok)
        self.assertEqual(answer.text, "hola")
        self.assertEqual(answer.model, "m")

    def test_ask_openai_reports_unexpected_shape(self):
        payload = b'{"nada": 1}'

        class FakeResponse:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self):
                return payload

        with mock.patch.object(
            aide_backend.urllib.request, "urlopen", return_value=FakeResponse()
        ):
            answer = aide_backend._ask_openai(
                "x", {"endpoint": "https://x/v1", "api_key": "k"}, timeout=5
            )
        self.assertFalse(answer.ok)
        self.assertIn("inesperada", answer.error)


class ModelRejectionCacheTest(unittest.TestCase):
    """Issue #85: no repetir un modelo rechazado ni mostrarlo en el catálogo."""

    def setUp(self):
        aide_backend._rejected_models.clear()
        self.addCleanup(aide_backend._rejected_models.clear)

    def _ask(self, client, model):
        module = mock.Mock(CopilotClient=lambda: client)
        with mock.patch.dict(sys.modules, {"copilot": module}):
            return aide_backend._ask_copilot(
                "hola",
                {"provider": "copilot", "model": model},
                timeout=5,
            )

    def test_rejected_model_is_not_requested_again(self):
        class Client(_FakeCopilotClient):
            models = ("gpt-4.1", "gpt-5")

            async def create_session(self, model):
                self.created.append(model)
                if model == "gpt-4.1":
                    raise RuntimeError(
                        'JSON-RPC Error -32603: Execution failed: '
                        'Model "gpt-4.1" is not available.'
                    )
                return _FakeSession()

        client = Client()
        first = self._ask(client, "gpt-4.1")
        second = self._ask(client, "gpt-4.1")

        self.assertTrue(first.ok)
        self.assertEqual(first.model, "gpt-5")
        self.assertTrue(second.ok)
        self.assertEqual(second.model, "gpt-5")
        self.assertEqual(client.created, ["gpt-4.1", "gpt-5", "gpt-5"])

    def test_catalog_hides_rejected_models(self):
        client = _FakeCopilotClient()
        client.models = ("gpt-4.1", "gpt-5")
        aide_backend._rejected_models.add("gpt-4.1")
        module = mock.Mock(CopilotClient=lambda: client)
        with mock.patch.dict(sys.modules, {"copilot": module}):
            models = aide_backend._list_copilot_models(timeout=5)
        self.assertEqual(models, ["gpt-5"])


class ErrorClassificationTest(unittest.TestCase):
    """Issue #85 (R-9e4b1d72): distinguir sesión, plan/cuota y conexión."""

    class _HttpError(Exception):
        def __init__(self, code, message="error"):
            super().__init__(message)
            self.code = code

    def test_status_codes_map_to_categories(self):
        cases = {
            401: "auth",
            403: "auth",
            429: "plan",
            500: "connection",
            503: "connection",
        }
        for code, expected in cases.items():
            self.assertEqual(
                aide_backend.classify_error(self._HttpError(code)),
                expected,
                f"HTTP {code}",
            )

    def test_quota_words_in_a_forbidden_response_mean_plan(self):
        exc = self._HttpError(403, "Forbidden: quota exceeded for this plan")
        self.assertEqual(aide_backend.classify_error(exc), "plan")

    def test_text_markers_are_understood_without_a_status(self):
        self.assertEqual(
            aide_backend.classify_error(RuntimeError("Unauthorized: bad credentials")),
            "auth",
        )
        self.assertEqual(
            aide_backend.classify_error(RuntimeError("rate limit reached")),
            "plan",
        )
        self.assertEqual(
            aide_backend.classify_error(RuntimeError("getaddrinfo failed: no DNS")),
            "connection",
        )

    def test_an_unrelated_error_stays_unknown(self):
        self.assertEqual(aide_backend.classify_error(RuntimeError("boom")), "unknown")
        self.assertEqual(aide_backend._error_key(RuntimeError("boom")), "")

    def test_copilot_auth_failure_is_explained(self):
        class Client(_FakeCopilotClient):
            async def create_session(self, model):
                self.created.append(model)
                raise RuntimeError("Unauthorized: session expired")

        module = mock.Mock(CopilotClient=lambda: Client())
        with mock.patch.dict(sys.modules, {"copilot": module}):
            answer = aide_backend._ask_copilot(
                "hola", {"provider": "copilot", "model": "gpt-4.1"}, timeout=5
            )
        self.assertFalse(answer.ok)
        self.assertEqual(answer.error_key, "aide.error_auth")
        self.assertIn("error", answer.error_params)

    def test_openai_http_error_is_explained(self):
        import io

        exc = urllib.error.HTTPError(
            "https://x/v1/chat/completions",
            401,
            "Unauthorized",
            {},
            io.BytesIO(b"invalid token"),
        )
        with mock.patch.object(
            aide_backend.urllib.request, "urlopen", side_effect=exc
        ):
            answer = aide_backend._ask_openai(
                "x", {"endpoint": "https://x/v1", "api_key": "k"}, timeout=5
            )
        self.assertFalse(answer.ok)
        self.assertEqual(answer.error_key, "aide.error_auth")
        self.assertIn("HTTP 401", answer.error)


class ErrorCategoryCatalogTest(unittest.TestCase):
    def test_every_language_translates_each_category(self):
        lang_dir = Path(__file__).resolve().parents[1] / "lang"
        catalogs = {
            path.stem: json.loads(path.read_text(encoding="utf-8"))
            for path in lang_dir.glob("*.json")
        }
        self.assertEqual(len(catalogs), 14)
        english = catalogs["en"]["aide"]
        for key in ("error_auth", "error_plan", "error_connection"):
            self.assertIn(key, english)
            for code, catalog in catalogs.items():
                self.assertIn(key, catalog["aide"], f"{code} no traduce aide.{key}")
                if code != "en":
                    self.assertNotEqual(
                        catalog["aide"][key],
                        english[key],
                        f"{code} deja aide.{key} en inglés",
                    )


class AskAsyncCancellationTests(unittest.TestCase):
    """El resultado de una espera cancelada no debe llegar a la interfaz."""

    def _wait(self, received):
        deadline = time.monotonic() + 5
        while not received and time.monotonic() < deadline:
            time.sleep(0.01)
        self.assertTrue(received, "ask_async no entregó el resultado")

    def test_cancelled_wait_discards_the_answer(self):
        cancel = threading.Event()
        cancel.set()
        received = []
        with mock.patch.object(
            aide_backend, "ask", return_value=aide_backend.Answer(True, text="ok")
        ):
            aide_backend.ask_async("q", received.append, cancel_event=cancel)
            self._wait(received)
        self.assertFalse(received[0].ok)
        self.assertEqual(received[0].error_key, "cancelled")

    def test_active_wait_delivers_the_answer(self):
        received = []
        with mock.patch.object(
            aide_backend, "ask", return_value=aide_backend.Answer(True, text="ok")
        ):
            aide_backend.ask_async(
                "q", received.append, cancel_event=threading.Event()
            )
            self._wait(received)
        self.assertTrue(received[0].ok)
        self.assertEqual(received[0].text, "ok")


class AskAsyncNeverLeavesTheWaitUnansweredTest(unittest.TestCase):
    """R-7d4a1e92 (issue #88): una excepción no puede matar el hilo de AIDE.

    La interfaz sólo sale del estado «pensando» cuando llega un ``Answer``. Una
    carpeta de proyecto ilegible hacía que ``Path.is_dir()`` lanzara
    ``PermissionError`` (Python 3.13) dentro del hilo ``pm-aide``: el hilo moría
    en silencio y AIDE se quedaba esperando para siempre.
    """

    def _wait(self, received):
        deadline = time.monotonic() + 5
        while not received and time.monotonic() < deadline:
            time.sleep(0.01)
        self.assertTrue(received, "ask_async no entregó ningún resultado")

    def _unreadable_project(self, root: Path) -> Path:
        locked = root / "locked"
        project = locked / "proj"
        project.mkdir(parents=True)
        (project / "main.py").write_text("print(1)\n", encoding="utf-8")
        locked.chmod(0)
        return locked

    @unittest.skipIf(os.name == "nt", "chmod no restringe la lectura en Windows")
    def test_unreadable_project_returns_no_context(self):
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            self.skipTest("root ignora los permisos de lectura")
        tmp = tempfile.mkdtemp()
        try:
            locked = self._unreadable_project(Path(tmp))
            try:
                context = aide_backend.collect_project_context(locked / "proj")
            finally:
                locked.chmod(0o755)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        self.assertEqual(context, {})

    @unittest.skipIf(os.name == "nt", "chmod no restringe la lectura en Windows")
    def test_unreadable_context_still_delivers_the_answer(self):
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            self.skipTest("root ignora los permisos de lectura")
        tmp = tempfile.mkdtemp()
        try:
            locked = self._unreadable_project(Path(tmp))
            received = []
            try:
                with mock.patch.object(
                    aide_backend,
                    "ask",
                    return_value=aide_backend.Answer(True, text="ok"),
                ):
                    aide_backend.ask_async(
                        "hola",
                        received.append,
                        context_root=str(locked / "proj"),
                    )
                    self._wait(received)
            finally:
                locked.chmod(0o755)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        self.assertTrue(received[0].ok)
        self.assertEqual(received[0].text, "ok")

    def test_unexpected_worker_failure_arrives_as_an_error_answer(self):
        received = []
        with mock.patch.object(
            aide_backend, "ask", side_effect=RuntimeError("fallo interno")
        ):
            aide_backend.ask_async("hola", received.append)
            self._wait(received)
        self.assertFalse(received[0].ok)
        self.assertIn("fallo interno", received[0].error)


class AskAsyncThreadStartFailureTest(unittest.TestCase):
    """R-3e5a7c81 (issue #88): sin hilo, la espera recibe un error.

    El equipo del reporte tiene 1.9 GB de RAM: ``Thread.start()`` puede fallar
    con ``RuntimeError: can't start new thread``. La excepción escapaba del
    slot de la GUI, ``AidePage._busy`` seguía en ``True`` y AIDE mostraba
    «Pensando…» para siempre, sin forma de reintentar salvo cancelar.
    """

    def test_thread_start_failure_is_delivered_as_an_error(self):
        received = []
        with mock.patch.object(
            threading,
            "Thread",
            side_effect=RuntimeError("can't start new thread"),
        ):
            aide_backend.ask_async("hola", received.append)
        self.assertEqual(len(received), 1)
        self.assertFalse(received[0].ok)
        self.assertIn("can't start new thread", received[0].error)

    def test_models_thread_start_failure_does_not_raise(self):
        called = []
        with mock.patch.object(
            threading,
            "Thread",
            side_effect=RuntimeError("can't start new thread"),
        ):
            aide_backend.models_async(called.append)
        self.assertEqual(called, [])


if __name__ == "__main__":
    unittest.main()
