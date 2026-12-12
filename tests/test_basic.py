"""Basic tests for dcc-mcp-3dsmax."""

# Import built-in modules
import importlib.util
import json
import os
import subprocess
import sys
import time
import types
import urllib.error
import urllib.request
from pathlib import Path

import pytest

# Add src to path for testing
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))


def _load_action_module(path):
    spec = importlib.util.spec_from_file_location(path.stem + "_test_module", str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class _FakePoint3:
    def __init__(self, x, y, z):
        self.x = float(x)
        self.y = float(y)
        self.z = float(z)

    def __add__(self, other):
        return _FakePoint3(self.x + other.x, self.y + other.y, self.z + other.z)


class _FakeNode:
    def __init__(self, name="Node", handle=1001):
        self.name = name
        self.handle = handle
        self.pos = _FakePoint3(0, 0, 0)


class _FakeRuntime:
    def __init__(self):
        self.created = []
        self.nodes = {}
        self.selection = []
        self.executed_script = None

    def Point3(self, x, y, z):  # noqa: N802 - mirrors pymxs runtime naming.
        return _FakePoint3(x, y, z)

    def Sphere(self, radius=50.0):  # noqa: N802 - mirrors pymxs runtime naming.
        node = _FakeNode("Sphere{:03d}".format(len(self.created) + 1), 2000 + len(self.created))
        node.radius = radius
        self.created.append(node)
        self.nodes[node.name] = node
        return node

    def getNodeByName(self, name):  # noqa: N802 - mirrors pymxs runtime naming.
        return self.nodes.get(name)

    def execute(self, script):
        self.executed_script = script
        return {"ok": True, "script": script}


class TestImports:
    """Test that core modules can be imported."""

    def test_import_package(self):
        """Test importing the main package."""
        import dcc_mcp_3dsmax

        assert hasattr(dcc_mcp_3dsmax, "__version__")
        assert dcc_mcp_3dsmax.__version__ != ""

    def test_import_package_keeps_core_native_extension_lazy(self):
        """Menu-only startup imports should not lock dcc_mcp_core._core.pyd."""
        env = dict(os.environ)
        src = Path(__file__).parent.parent / "src"
        env["PYTHONPATH"] = str(src) + os.pathsep + env.get("PYTHONPATH", "")
        code = (
            "import sys\n"
            "import dcc_mcp_3dsmax\n"
            "dcc_mcp_3dsmax.install_menu\n"
            "dcc_mcp_3dsmax.install_shutdown_callback\n"
            "print('dcc_mcp_core' in sys.modules)\n"
        )

        result = subprocess.run(
            [sys.executable, "-c", code],
            check=True,
            capture_output=True,
            env=env,
            text=True,
        )

        assert result.stdout.strip() == "False"

    def test_stop_sidecar_hook_keeps_core_native_extension_lazy(self):
        """Install/uninstall cleanup can stop runtime without loading core."""
        env = dict(os.environ)
        src = Path(__file__).parent.parent / "src"
        env["PYTHONPATH"] = str(src) + os.pathsep + env.get("PYTHONPATH", "")
        code = (
            "import sys\n"
            "import dcc_mcp_3dsmax\n"
            "dcc_mcp_3dsmax.stop_sidecar_bridge()\n"
            "print('dcc_mcp_core' in sys.modules)\n"
        )

        result = subprocess.run(
            [sys.executable, "-c", code],
            check=True,
            capture_output=True,
            env=env,
            text=True,
        )

        assert result.stdout.strip() == "False"

    def test_import_server(self):
        """Test importing the server module."""
        from dcc_mcp_3dsmax.server import MaxMcpServer, MaxServerOptions

        assert MaxMcpServer is not None
        assert MaxServerOptions is not None

    def test_import_api(self):
        """Test importing the api module."""
        from dcc_mcp_3dsmax.api import max_error, max_success, with_max

        assert max_success is not None
        assert max_error is not None
        assert with_max is not None


class TestServerOptions:
    """Test adapter options passed through the core 0.17 server contract."""

    def test_options_preserve_adapter_skill_paths(self, tmp_path):
        """Configured adapter skill paths are retained for core discovery."""
        from dcc_mcp_3dsmax.server import MaxMcpServer, MaxServerOptions

        skill_dir = tmp_path / "skills"
        skill_dir.mkdir()

        server = MaxMcpServer(
            options=MaxServerOptions(
                port=0,
                extra_skill_paths=[str(skill_dir)],
                enable_gateway_failover=False,
                job_storage_path="",
            )
        )

        paths = server._collect_skill_paths()
        assert str(skill_dir) in paths

    def test_server_binds_core_ui_control_to_exact_3dsmax_scope(self, monkeypatch):
        """Core 0.20 owns UI Control through dcc-cua; the adapter only grants scope."""
        from dcc_mcp_3dsmax.server import MaxMcpServer, MaxServerOptions

        monkeypatch.setenv("DCC_MCP_UI_CONTROL_BACKEND", "mock")
        monkeypatch.setenv("DCC_MCP_UI_CONTROL_PROCESS_ID", "1")
        monkeypatch.setenv("DCC_MCP_UI_CONTROL_WINDOW_HANDLE", "2")
        monkeypatch.setenv("DCC_MCP_APP_UI_BACKEND", "windows-uia")
        monkeypatch.setenv("DCC_MCP_3DSMAX_APP_UI", "1")

        MaxMcpServer(
            options=MaxServerOptions(
                port=0,
                dcc_pid=321,
                dcc_window_handle=654,
                enable_gateway_failover=False,
                job_storage_path="",
            )
        )

        assert os.environ["DCC_MCP_UI_CONTROL_BACKEND"] == "cua"
        assert os.environ["DCC_MCP_UI_CONTROL_PROCESS_ID"] == "321"
        assert os.environ["DCC_MCP_UI_CONTROL_WINDOW_HANDLE"] == "654"
        assert "DCC_MCP_APP_UI_BACKEND" not in os.environ
        assert "DCC_MCP_3DSMAX_APP_UI" not in os.environ

    def test_options_wire_core_execution_dispatcher(self):
        """Dispatcher options are converted into core execution settings."""
        from dcc_mcp_3dsmax.dispatcher import MaxStandaloneDispatcher
        from dcc_mcp_3dsmax.server import MaxMcpServer, MaxServerOptions

        dispatcher = MaxStandaloneDispatcher()
        server = MaxMcpServer(
            options=MaxServerOptions(
                port=0,
                dispatcher=dispatcher,
                enable_gateway_failover=False,
                job_storage_path="",
            )
        )

        assert server._dcc_dispatcher is dispatcher
        assert server._inprocess_executor_registered is True

    def test_direct_start_server_installs_default_standalone_dispatcher(self):
        """Bare start_server()/MaxMcpServer in batch-like Python gets a dispatcher."""
        from dcc_mcp_3dsmax.server import MaxMcpServer, MaxServerOptions

        server = MaxMcpServer(
            options=MaxServerOptions(
                port=0,
                enable_gateway_failover=False,
                job_storage_path="",
            )
        )

        assert type(server._max_dispatcher).__name__ == "MaxStandaloneDispatcher"
        assert server._execution_bridge.dispatcher is server._max_dispatcher
        assert server.readiness_report()["main_thread_executor"] is True

    def test_execution_bridge_uses_3dsmax_runner(self):
        """Server registers the adapter runner instead of core's main-only runner."""
        from dcc_mcp_3dsmax import _executor
        from dcc_mcp_3dsmax.server import MaxMcpServer, MaxServerOptions

        server = MaxMcpServer(
            options=MaxServerOptions(
                port=0,
                enable_gateway_failover=False,
                job_storage_path="",
            )
        )

        assert server._execution_bridge.runner is _executor.run_skill_script

    def test_core_host_ui_dispatcher_attaches_to_http_route(self):
        """Core HostUiDispatcherBase subclasses should be exposed to HTTP routing."""
        from dcc_mcp_core import HostUiDispatcherBase

        from dcc_mcp_3dsmax import _executor
        from dcc_mcp_3dsmax.dispatcher import MaxUiDispatcher
        from dcc_mcp_3dsmax.server import MaxMcpServer, MaxServerOptions

        dispatcher = MaxUiDispatcher()
        server = MaxMcpServer(
            options=MaxServerOptions(
                port=0,
                dispatcher=dispatcher,
                enable_gateway_failover=False,
                job_storage_path="",
            )
        )

        assert isinstance(dispatcher, HostUiDispatcherBase)
        assert server._dcc_dispatcher is dispatcher
        assert server._execution_bridge.dispatcher is dispatcher
        assert server._execution_bridge.host_dispatcher is dispatcher.host_dispatcher
        assert callable(dispatcher.host_dispatcher.post)
        assert callable(dispatcher.host_dispatcher.tick)
        assert server._execution_bridge.runner is _executor.run_skill_script
        assert server._inprocess_executor_registered is True

    def test_custom_execution_bridge_is_registered(self):
        """Explicit execution bridges are passed through to core registration."""
        from dcc_mcp_core import HostExecutionBridge

        from dcc_mcp_3dsmax.server import MaxMcpServer, MaxServerOptions

        bridge = HostExecutionBridge(runner=lambda script_path, params: {"success": True})
        server = MaxMcpServer(
            options=MaxServerOptions(
                port=0,
                execution_bridge=bridge,
                enable_gateway_failover=False,
                job_storage_path="",
            )
        )

        assert server._execution_bridge is bridge
        assert server._inprocess_executor_registered is True

    def test_standalone_skill_load_transform_disables_affinity_enforcement(self):
        """3dsmax -batch direct HTTP adjusts detached core skill metadata before loading."""
        from dcc_mcp_3dsmax.server import MaxMcpServer

        class Tool:
            def __init__(self, enforce_thread_affinity):
                self.enforce_thread_affinity = enforce_thread_affinity

        class Skill:
            def __init__(self):
                self.tools = [Tool(True), Tool(False)]

        skill = Skill()

        assert MaxMcpServer._standalone_skill_load_transform(skill) is None
        assert [tool.enforce_thread_affinity for tool in skill.tools] == [False, False]

    def test_standalone_transform_persists_for_core_catalog_load(self):
        """Core-owned MCP load_skill sees 3ds Max standalone metadata overrides."""
        from dcc_mcp_3dsmax.dispatcher import MaxStandaloneDispatcher
        from dcc_mcp_3dsmax.server import MaxMcpServer, MaxServerOptions

        server = MaxMcpServer(
            options=MaxServerOptions(
                port=0,
                dispatcher=MaxStandaloneDispatcher(),
                enable_gateway_failover=False,
                job_storage_path="",
            )
        )
        try:
            server.register_builtin_actions(include_bundled=False)
            loaded = server._server.load_skill("3dsmax-scene")
            assert "3dsmax_scene__get_scene_info" in loaded
            meta = server._server.registry.get_action("3dsmax_scene__get_scene_info")
            assert meta is not None
            assert meta["thread_affinity"] == "main"
            assert meta.get("enforce_thread_affinity", False) is False
        finally:
            server.stop()

    def test_standalone_rest_call_returns_payload_for_main_affinity_skill(self, tmp_path):
        """Batch-style direct /v1/call executes main-affinity skills synchronously."""
        from dcc_mcp_3dsmax.server import MaxMcpServer, MaxServerOptions

        skill_dir = tmp_path / "max-batch-probe"
        scripts_dir = skill_dir / "scripts"
        scripts_dir.mkdir(parents=True)
        (skill_dir / "SKILL.md").write_text(
            """---
name: max-batch-probe
description: Batch dispatcher probe
metadata:
  dcc-mcp:
    dcc: 3dsmax
    version: "1.0.0"
    layer: test
    tags: "test"
    tools: tools.yaml
---

# Batch Dispatcher Probe
""",
            encoding="utf-8",
        )
        (skill_dir / "tools.yaml").write_text(
            """tools:
  - name: scene_payload
    description: Return a deterministic scene payload
    source_file: scripts/action_scene_payload.py
    execution: sync
    affinity: main
    enforce_thread_affinity: true
    input_schema:
      type: object
      additionalProperties: false
      properties: {}
""",
            encoding="utf-8",
        )
        (scripts_dir / "action_scene_payload.py").write_text(
            """def main():
    return {"success": True, "scene": {"name": "batch-probe"}}
""",
            encoding="utf-8",
        )

        server = MaxMcpServer(
            options=MaxServerOptions(
                port=0,
                extra_skill_paths=[str(tmp_path)],
                enable_gateway_failover=False,
                job_storage_path="",
            )
        )
        try:
            server.register_builtin_actions(include_bundled=False)
            assert "max_batch_probe__scene_payload" in server._server.load_skill("max-batch-probe")
            server.start(install_atexit_hook=False)
            time.sleep(0.2)

            payload = json.dumps(
                {"tool_slug": "max_batch_probe__scene_payload", "arguments": {}},
            ).encode("utf-8")
            request = urllib.request.Request(
                f"http://127.0.0.1:{server.port}/v1/call",
                data=payload,
                headers={"Content-Type": "application/json", "Accept": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(request, timeout=10) as response:
                body = json.loads(response.read().decode("utf-8"))

            assert body["output"]["success"] is True
            assert body["output"]["scene"]["name"] == "batch-probe"
            assert "queued" not in json.dumps(body).lower()
            assert "thread-affinity-violation" not in json.dumps(body).lower()
        except urllib.error.HTTPError as exc:
            pytest.fail(exc.read().decode("utf-8"))
        finally:
            server.stop()

    def test_pymxs_without_ui_uses_standalone_dispatcher(self, monkeypatch):
        """3dsmax -batch exposes pymxs but has no UI pump, so choose standalone."""
        from dcc_mcp_3dsmax.dispatcher import pump as pump_module

        pump_module.reset_dispatcher()
        monkeypatch.setitem(sys.modules, "pymxs", types.SimpleNamespace(runtime=types.SimpleNamespace()))
        try:
            dispatcher, pump = pump_module.create_dispatcher()
            assert type(dispatcher).__name__ == "MaxStandaloneDispatcher"
            assert pump is None
        finally:
            pump_module.reset_dispatcher()

    def test_pymxs_with_main_window_is_interactive(self):
        """A visible 3ds Max main window keeps the UI dispatcher path enabled."""
        from dcc_mcp_3dsmax.dispatcher import pump as pump_module

        runtime = types.SimpleNamespace(
            windows=types.SimpleNamespace(getMAXHWND=lambda: 12345),
        )

        assert pump_module._has_interactive_3dsmax_ui(runtime) is True


class TestExecution:
    """Test 3ds Max adapter execution helpers."""

    def test_executor_runs_main_entrypoint(self, tmp_path):
        """Adapter runner executes the current main(**params) convention."""
        from dcc_mcp_3dsmax._executor import run_skill_script

        script = tmp_path / "action_main.py"
        script.write_text(
            "\n".join(
                [
                    "def main(width=1):",
                    "    return {'success': True, 'message': 'ok', 'data': {'width': width}}",
                ]
            ),
            encoding="utf-8",
        )

        result = run_skill_script(str(script), {"width": 12})
        assert result == {"success": True, "message": "ok", "data": {"width": 12}}

    def test_executor_rejects_non_dict_main_result(self, tmp_path):
        """Adapter runner enforces the current dict envelope contract."""
        from dcc_mcp_3dsmax._executor import run_skill_script

        script = tmp_path / "action_bad.py"
        script.write_text("def main():\n    return 'ok'\n", encoding="utf-8")

        result = run_skill_script(str(script), {})
        assert result["success"] is False
        assert "must return a dict" in result["message"]

    def test_standalone_dispatcher_supports_core_protocol(self):
        """Standalone dispatcher accepts HostExecutionBridge metadata kwargs."""
        from dcc_mcp_3dsmax.dispatcher import MaxStandaloneDispatcher

        dispatcher = MaxStandaloneDispatcher()
        result = dispatcher.dispatch_callable(
            lambda value: value + 1,
            41,
            affinity="main",
            action_name="unit",
            skill_name="test",
        )
        assert result == 42

    def test_ui_dispatcher_executes_inline_when_already_on_owner_thread(self):
        """HTTP main-thread hops must not enqueue a second blocking UI dispatch."""
        from dcc_mcp_3dsmax.dispatcher import MaxUiDispatcher

        dispatcher = MaxUiDispatcher()
        assert dispatcher.dispatch_callable(lambda value: value + 1, 41, affinity="main") == 42
        assert dispatcher.queue_size() == 0


class TestSidecar:
    """Test structured sidecar dispatch and bridge plumbing."""

    @staticmethod
    def _flag_value(cmd, flag):
        index = cmd.index(flag)
        return cmd[index + 1]

    @pytest.mark.parametrize(
        ("detected_version", "configured_version", "expected_version"),
        [("2024", "2023", "2024"), ("unknown", "2023", "2023"), ("unknown", None, None)],
    )
    def test_sidecar_server_uses_core_lifecycle_launcher(
        self, tmp_path, monkeypatch, capsys, detected_version, configured_version, expected_version
    ):
        """External sidecar mode delegates launch details to dcc-mcp-core."""
        import dcc_mcp_core.install_lifecycle as lifecycle

        from dcc_mcp_3dsmax import max_bootstrap

        binary = tmp_path / ("dcc-mcp-server.exe" if os.name == "nt" else "dcc-mcp-server")
        binary.write_text("stub", encoding="utf-8")
        captured = {}

        class FakeProcess:
            pid = 4321

            def poll(self):
                return None

        def fake_launch_sidecar(**kwargs):
            captured.update(kwargs)
            command = [
                str(kwargs["server_bin"]),
                "sidecar",
                "--dcc",
                kwargs["dcc_type"],
                "--host-rpc",
                kwargs["host_rpc"],
                "--watch-pid",
                str(kwargs["watch_pid"]),
                "--registry-dir",
                str(tmp_path / "registry"),
                "--gateway-port",
                str(kwargs["gateway_port"]),
                "--instance-id",
                kwargs["instance_id"],
                "--display-name",
                kwargs["display_name"],
                "--adapter-version",
                kwargs["adapter_version"],
                "--discovery-mcp-url",
                kwargs["discovery_mcp_url"],
                "--gateway-name",
                kwargs["gateway_name"],
                "--gateway-remote-host",
                kwargs["gateway_remote_host"],
                "--gateway-remote-port",
                str(kwargs["gateway_remote_port"]),
            ]
            return {
                "success": True,
                "role": "per-dcc-sidecar",
                "gateway_port": kwargs["gateway_port"],
                "command": command,
                "environment": {"set": {"DCC_MCP_REGISTRY_DIR": str(tmp_path / "registry")}},
                "process": FakeProcess(),
            }

        monkeypatch.setattr(max_bootstrap, "_server_binary_path", lambda: binary)
        monkeypatch.setattr(max_bootstrap, "qt_bridge_port", lambda: 9876)
        monkeypatch.setattr(max_bootstrap, "_gateway_name", lambda _env: "dcc-mcp-gateway@workstation-01")
        monkeypatch.setattr(max_bootstrap, "_max_version_label", lambda: detected_version)
        monkeypatch.setattr(max_bootstrap, "_sidecar_process", None)
        monkeypatch.setattr(max_bootstrap, "_sidecar_launch_contract", None)
        if configured_version is None:
            monkeypatch.delenv("DCC_MCP_APP_VERSION", raising=False)
        else:
            monkeypatch.setenv("DCC_MCP_APP_VERSION", configured_version)
        monkeypatch.setattr(lifecycle, "launch_sidecar", fake_launch_sidecar)

        process = max_bootstrap.start_sidecar_server(
            instance_id="aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee",
            discovery_mcp_url="http://127.0.0.1:8765/mcp",
        )
        assert process.pid == 4321
        assert captured["dcc_type"] == "3dsmax"
        assert captured["host_rpc"] == "qtserver://127.0.0.1:9876"
        assert captured["watch_pid"] == os.getpid()
        assert captured["server_bin"] == str(binary)
        assert captured["instance_id"] == "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee"
        assert captured["display_name"] == "3ds Max {} pid {}".format(expected_version or "unknown", os.getpid())
        assert captured["env"].get("DCC_MCP_APP_VERSION") == expected_version
        assert os.environ.get("DCC_MCP_APP_VERSION") == configured_version
        assert captured["adapter_version"]
        assert captured["discovery_mcp_url"] == "http://127.0.0.1:8765/mcp"
        assert captured["gateway_name"] == "dcc-mcp-gateway@workstation-01"
        assert captured["gateway_port"] == 9765
        assert captured["gateway_remote_host"] == "0.0.0.0"
        assert captured["gateway_remote_port"] == 59765
        assert captured["detached"] is True
        assert captured["liveness_check_secs"] == 0.75
        assert captured["return_process"] is True
        assert max_bootstrap._sidecar_launch_contract["role"] == "per-dcc-sidecar"
        output = capsys.readouterr().out
        assert "dcc-mcp-3dsmax sidecar server started" in output

    def test_sidecar_server_honors_gateway_port_zero(self, tmp_path, monkeypatch, capsys):
        """Gateway auto-launch can be explicitly disabled for isolated diagnostics."""
        import dcc_mcp_core.install_lifecycle as lifecycle

        from dcc_mcp_3dsmax import max_bootstrap

        binary = tmp_path / ("dcc-mcp-server.exe" if os.name == "nt" else "dcc-mcp-server")
        binary.write_text("stub", encoding="utf-8")
        captured = {}

        class FakeProcess:
            pid = 4321

            def poll(self):
                return None

        def fake_launch_sidecar(**kwargs):
            captured.update(kwargs)
            return {
                "success": True,
                "role": "per-dcc-sidecar",
                "gateway_port": kwargs["gateway_port"],
                "command": ["dcc-mcp-server", "sidecar"],
                "process": FakeProcess(),
            }

        monkeypatch.setattr(max_bootstrap, "_server_binary_path", lambda: binary)
        monkeypatch.setattr(max_bootstrap, "qt_bridge_port", lambda: 9876)
        monkeypatch.setattr(lifecycle, "launch_sidecar", fake_launch_sidecar)
        monkeypatch.setenv("DCC_MCP_GATEWAY_PORT", "0")
        max_bootstrap._sidecar_process = None

        max_bootstrap.start_sidecar_server()

        assert captured["gateway_port"] == 0
        assert captured["env"]["DCC_MCP_GATEWAY_PORT"] == "0"
        assert "gateway auto-launch disabled" in capsys.readouterr().out

    def test_main_defaults_to_qt_sidecar_runtime(self, monkeypatch):
        """Startup scripts use the Maya-style sidecar plus Qt bridge by default."""
        from dcc_mcp_3dsmax import max_bootstrap

        monkeypatch.delenv("DCC_MCP_3DSMAX_BOOT_MODE", raising=False)
        monkeypatch.setattr(max_bootstrap, "start_sidecar_bridge", lambda: {"mode": "sidecar"})

        assert max_bootstrap.main() == {"mode": "sidecar"}

    @pytest.mark.parametrize("installed", [True, False])
    def test_sidecar_bridge_publishes_discovery_url(self, monkeypatch, installed):
        """Default sidecar startup wires direct discovery calls to the UI dispatcher."""
        import dcc_mcp_3dsmax.dispatcher as dispatcher_module
        from dcc_mcp_3dsmax import max_bootstrap

        captured = {}
        server_kwargs = {}
        fake_dispatcher = object()
        install_calls = []
        fake_pump = types.SimpleNamespace(install=lambda: install_calls.append("install") or installed)
        fake_server = types.SimpleNamespace(port=8765)
        monkeypatch.setattr(max_bootstrap, "_register_process_cleanup", lambda: None)
        monkeypatch.setattr(max_bootstrap, "_install_max_integration", lambda: None)
        monkeypatch.setattr(
            max_bootstrap,
            "start_embedded_server",
            lambda **kwargs: server_kwargs.update(kwargs) or fake_server,
        )
        monkeypatch.setattr(max_bootstrap, "start_qt_bridge", lambda port=None: {"port": 9876})
        monkeypatch.setattr(dispatcher_module, "create_dispatcher", lambda: (fake_dispatcher, fake_pump))
        monkeypatch.setattr(
            max_bootstrap,
            "start_sidecar_server",
            lambda **kwargs: captured.update(kwargs) or types.SimpleNamespace(pid=4321),
        )

        result = max_bootstrap.start_sidecar_bridge(9876)

        assert result["discovery_server"] is fake_server
        assert result["dispatcher"] is fake_dispatcher
        assert result["pump"] is fake_pump
        assert result["qt_bridge"] == {"port": 9876}
        assert install_calls == ["install"]
        assert server_kwargs["dispatcher"] is fake_dispatcher
        assert "execution_bridge" not in server_kwargs
        assert captured["discovery_mcp_url"] == "http://127.0.0.1:8765/mcp"

    def test_embedded_runtime_uses_core_ui_dispatcher(self, monkeypatch):
        """Default embedded runtime wires core's HTTP main-thread route."""
        import dcc_mcp_3dsmax.dispatcher as dispatcher_module
        from dcc_mcp_3dsmax import max_bootstrap

        captured = {}
        install_calls = []
        fake_dispatcher = object()
        fake_pump = types.SimpleNamespace(install=lambda: install_calls.append("install") or True)
        fake_server_module = types.SimpleNamespace(
            start_server=lambda **kwargs: captured.update(kwargs) or {"server": True}
        )
        monkeypatch.setitem(sys.modules, "dcc_mcp_3dsmax.server", fake_server_module)
        monkeypatch.setattr(max_bootstrap, "start_bridge", lambda bridge_port=None: {"bridge": True})
        monkeypatch.setattr(dispatcher_module, "create_dispatcher", lambda: (fake_dispatcher, fake_pump))

        result = max_bootstrap.start_embedded_sidecar_bridge()

        assert result["server"] == {"server": True}
        assert result["dispatcher"] is fake_dispatcher
        assert result["pump"] is fake_pump
        assert install_calls == ["install"]
        assert captured["dispatcher"] is fake_dispatcher
        assert "execution_bridge" not in captured

    def test_embedded_runtime_keeps_ui_affinity_when_pump_not_installed(self, monkeypatch):
        """Missing timers must not turn an interactive dispatcher into an inline executor."""
        import dcc_mcp_3dsmax.dispatcher as dispatcher_module
        from dcc_mcp_3dsmax import max_bootstrap

        captured = {}
        install_calls = []
        fake_dispatcher = object()
        fake_pump = types.SimpleNamespace(install=lambda: install_calls.append("install") or False)
        fake_server_module = types.SimpleNamespace(
            start_server=lambda **kwargs: captured.update(kwargs) or {"server": True}
        )
        monkeypatch.setitem(sys.modules, "dcc_mcp_3dsmax.server", fake_server_module)
        monkeypatch.setattr(max_bootstrap, "start_bridge", lambda bridge_port=None: {"bridge": True})
        monkeypatch.setattr(dispatcher_module, "create_dispatcher", lambda: (fake_dispatcher, fake_pump))

        result = max_bootstrap.start_embedded_sidecar_bridge()

        assert result["pump"] is fake_pump
        assert install_calls == ["install"]
        assert captured["dispatcher"] is fake_dispatcher
        assert "execution_bridge" not in captured

    def test_main_keeps_embedded_runtime_as_explicit_mode(self, monkeypatch):
        """Operators can still opt into the old embedded HTTP runtime."""
        from dcc_mcp_3dsmax import max_bootstrap

        monkeypatch.setenv("DCC_MCP_3DSMAX_BOOT_MODE", "embedded")
        monkeypatch.setattr(max_bootstrap, "_register_process_cleanup", lambda: None)
        monkeypatch.setattr(max_bootstrap, "_install_max_integration", lambda: None)
        monkeypatch.setattr(max_bootstrap, "start_embedded_sidecar_bridge", lambda: {"mode": "embedded-runtime"})
        monkeypatch.setattr(
            max_bootstrap,
            "start_sidecar_bridge",
            lambda: (_ for _ in ()).throw(AssertionError("sidecar should not be used")),
        )

        assert max_bootstrap.main() == {"mode": "embedded-runtime"}

    def test_stop_sidecar_bridge_stops_loaded_embedded_server(self, monkeypatch):
        """Uninstall/shutdown cleanup stops the default embedded runtime when loaded."""
        from dcc_mcp_3dsmax import max_bootstrap

        calls = []
        fake_server = types.SimpleNamespace(stop_server=lambda: calls.append("stop_server"))
        monkeypatch.setitem(sys.modules, "dcc_mcp_3dsmax.server", fake_server)
        monkeypatch.setattr(max_bootstrap, "stop_qt_bridge", lambda: calls.append("stop_qt_bridge"))
        monkeypatch.setattr(max_bootstrap, "stop_bridge", lambda: calls.append("stop_bridge"))
        max_bootstrap._sidecar_process = None

        max_bootstrap.stop_sidecar_bridge()

        assert calls == ["stop_server", "stop_qt_bridge", "stop_bridge"]

    def test_server_binary_path_accepts_rez_style_server_root(self, tmp_path, monkeypatch):
        """Pipeline package roots can provide the sidecar binary without pip install."""
        from dcc_mcp_3dsmax.max_bootstrap import _server_binary_path

        binary_name = "dcc-mcp-server.exe" if os.name == "nt" else "dcc-mcp-server"
        binary = tmp_path / "bin" / binary_name
        binary.parent.mkdir()
        binary.write_text("stub", encoding="utf-8")
        monkeypatch.delenv("DCC_MCP_SERVER_BIN", raising=False)
        monkeypatch.setenv("DCC_MCP_SERVER_ROOT", str(tmp_path))

        assert _server_binary_path() == binary

    def test_server_binary_path_prefers_env_bin_when_it_exists(self, tmp_path, monkeypatch):
        """DCC_MCP_SERVER_BIN is the only override above the versioned payload."""
        from dcc_mcp_3dsmax import max_bootstrap

        binary_name = "dcc-mcp-server.exe" if os.name == "nt" else "dcc-mcp-server"
        package_root = tmp_path / "installed" / "python"
        package_dir = package_root / "dcc_mcp_3dsmax"
        bundled_binary = package_root / "scripts" / binary_name
        override_binary = tmp_path / "override" / binary_name
        package_dir.mkdir(parents=True)
        bundled_binary.parent.mkdir(parents=True)
        override_binary.parent.mkdir(parents=True)
        bundled_binary.write_text("bundled", encoding="utf-8")
        override_binary.write_text("override", encoding="utf-8")

        monkeypatch.setenv("DCC_MCP_SERVER_BIN", str(override_binary))
        monkeypatch.setattr(max_bootstrap, "__file__", str(package_dir / "max_bootstrap.py"))

        assert max_bootstrap._server_binary_path() == override_binary

    def test_server_binary_path_falls_back_to_bundled_when_env_bin_is_missing(self, tmp_path, monkeypatch):
        """A stale DCC_MCP_SERVER_BIN should not block the versioned fallback."""
        from dcc_mcp_3dsmax import max_bootstrap

        binary_name = "dcc-mcp-server.exe" if os.name == "nt" else "dcc-mcp-server"
        package_root = tmp_path / "installed" / "python"
        package_dir = package_root / "dcc_mcp_3dsmax"
        bundled_binary = package_root / "scripts" / binary_name
        package_dir.mkdir(parents=True)
        bundled_binary.parent.mkdir(parents=True)
        bundled_binary.write_text("bundled", encoding="utf-8")

        monkeypatch.setenv("DCC_MCP_SERVER_BIN", str(tmp_path / "missing" / binary_name))
        monkeypatch.delenv("DCC_MCP_SERVER_ROOT", raising=False)
        monkeypatch.setattr(max_bootstrap, "__file__", str(package_dir / "max_bootstrap.py"))

        assert max_bootstrap._server_binary_path() == bundled_binary

    def test_server_binary_path_prefers_bundled_payload_over_server_root(self, tmp_path, monkeypatch):
        """Stale DCC_MCP_SERVER_ROOT must not outrank the current MZP payload."""
        from dcc_mcp_3dsmax import max_bootstrap

        binary_name = "dcc-mcp-server.exe" if os.name == "nt" else "dcc-mcp-server"
        package_root = tmp_path / "installed" / "python"
        package_dir = package_root / "dcc_mcp_3dsmax"
        bundled_binary = package_root / "scripts" / binary_name
        stale_root_binary = tmp_path / "stale-root" / "scripts" / binary_name
        package_dir.mkdir(parents=True)
        bundled_binary.parent.mkdir(parents=True)
        stale_root_binary.parent.mkdir(parents=True)
        bundled_binary.write_text("bundled", encoding="utf-8")
        stale_root_binary.write_text("stale", encoding="utf-8")

        monkeypatch.delenv("DCC_MCP_SERVER_BIN", raising=False)
        monkeypatch.setenv("DCC_MCP_SERVER_ROOT", str(stale_root_binary.parent.parent))
        monkeypatch.setattr(max_bootstrap, "__file__", str(package_dir / "max_bootstrap.py"))

        assert max_bootstrap._server_binary_path() == bundled_binary

    def test_server_binary_path_prefers_bundled_payload_over_user_scripts(self, tmp_path, monkeypatch):
        """MZP installs must use the bundled sidecar binary before stale user installs."""
        from dcc_mcp_3dsmax import max_bootstrap

        binary_name = "dcc-mcp-server.exe" if os.name == "nt" else "dcc-mcp-server"
        scripts_dir = "Scripts" if os.name == "nt" else "bin"
        package_root = tmp_path / "installed" / "python"
        package_dir = package_root / "dcc_mcp_3dsmax"
        bundled_binary = package_root / "scripts" / binary_name
        stale_binary = tmp_path / "user-base" / scripts_dir / binary_name
        sysconfig_binary = tmp_path / "sysconfig" / scripts_dir / binary_name
        package_dir.mkdir(parents=True)
        bundled_binary.parent.mkdir(parents=True)
        bundled_binary.write_text("bundled", encoding="utf-8")
        stale_binary.parent.mkdir(parents=True)
        stale_binary.write_text("stale", encoding="utf-8")
        sysconfig_binary.parent.mkdir(parents=True)
        sysconfig_binary.write_text("sysconfig", encoding="utf-8")

        monkeypatch.delenv("DCC_MCP_SERVER_BIN", raising=False)
        monkeypatch.delenv("DCC_MCP_SERVER_ROOT", raising=False)
        monkeypatch.setattr(max_bootstrap, "__file__", str(package_dir / "max_bootstrap.py"))
        monkeypatch.setattr(max_bootstrap.sysconfig, "get_path", lambda name: str(sysconfig_binary.parent))
        monkeypatch.setattr(max_bootstrap.site, "USER_BASE", str(stale_binary.parent.parent), raising=False)
        monkeypatch.setattr(
            max_bootstrap.site,
            "getusersitepackages",
            lambda: str(stale_binary.parent.parent / "Python310" / "site-packages"),
        )

        assert max_bootstrap._server_binary_path() == bundled_binary

    def test_server_binary_path_prefers_current_python_scripts_over_stale_package_location(
        self, tmp_path, monkeypatch
    ):
        """Embedded Max Python must not launch a stale sidecar from another interpreter."""
        import sys
        from types import SimpleNamespace

        from dcc_mcp_3dsmax import max_bootstrap

        binary_name = "dcc-mcp-server.exe" if os.name == "nt" else "dcc-mcp-server"
        current_binary = tmp_path / "max-python" / "Scripts" / binary_name
        stale_binary = tmp_path / "system-python" / "Scripts" / binary_name
        current_binary.parent.mkdir(parents=True)
        stale_binary.parent.mkdir(parents=True)
        current_binary.write_text("current", encoding="utf-8")
        stale_binary.write_text("stale", encoding="utf-8")

        monkeypatch.delenv("DCC_MCP_SERVER_BIN", raising=False)
        monkeypatch.delenv("DCC_MCP_SERVER_ROOT", raising=False)
        monkeypatch.setattr(max_bootstrap, "_bundled_server_binary_candidates", lambda _name: [])
        monkeypatch.setattr(max_bootstrap.sysconfig, "get_path", lambda _name: str(current_binary.parent))
        monkeypatch.setitem(sys.modules, "dcc_mcp_server", SimpleNamespace(binary_path=lambda: stale_binary))

        assert max_bootstrap._server_binary_path() == current_binary

    def test_sidecar_dispatch_accepts_script_path_payload(self, tmp_path):
        """Sidecar payloads execute explicit script paths."""
        import json

        from dcc_mcp_3dsmax.sidecar import dispatch_payload

        script = tmp_path / "action_echo.py"
        script.write_text(
            "def main(value=None):\n    return {'success': True, 'data': {'value': value}}\n",
            encoding="utf-8",
        )

        raw = dispatch_payload(
            {
                "script_path": str(script),
                "args": {"value": "ok"},
                "request_id": "r1",
            }
        )
        result = json.loads(raw)
        assert result["success"] is True
        assert result["data"]["value"] == "ok"
        assert result["request_id"] == "r1"

    def test_sidecar_dispatch_resolves_bundled_action_name(self):
        """Bundled action names resolve to their package script path."""
        import json

        from dcc_mcp_3dsmax.sidecar import dispatch_payload

        result = json.loads(
            dispatch_payload(
                {
                    "action": "3dsmax-modeling__create_box",
                    "args": {"width": 10},
                    "request_id": "r2",
                }
            )
        )
        assert result["request_id"] == "r2"
        assert result["action"] == "3dsmax-modeling__create_box"
        assert result.get("status") == "error" or result.get("success") is False

    def test_sidecar_dispatch_load_skill_updates_catalog_state(self):
        """Advertised load_skill requests activate the discovery catalog."""
        from dcc_mcp_3dsmax.sidecar._dispatcher import dispatch_payload_dict

        class FakeServer:
            def __init__(self):
                self.loaded = set()

            def is_skill_loaded(self, skill_name):
                return skill_name in self.loaded

            def load_skill(self, skill_name):
                if skill_name != "3dsmax-scene":
                    return False
                self.loaded.add(skill_name)
                return True

            def list_actions(self):
                if "3dsmax-scene" not in self.loaded:
                    return []
                return [
                    {
                        "name": "3dsmax_scene__get_scene_info",
                        "skill_name": "3dsmax-scene",
                    }
                ]

        server = FakeServer()
        result = dispatch_payload_dict(
            {
                "action": "load_skill",
                "args": {"skill_name": "3dsmax-scene"},
                "request_id": "load-1",
            },
            server_lookup=lambda: server,
        )

        assert result["success"] is True
        assert result["loaded"] is True
        assert result["skill_name"] == "3dsmax-scene"
        assert result["registered_tools"] == ["3dsmax_scene__get_scene_info"]
        assert result["request_id"] == "load-1"
        assert server.is_skill_loaded("3dsmax-scene") is True

        missing = dispatch_payload_dict(
            {"action": "load_skill", "args": {"skill_name": "missing-skill"}},
            server_lookup=lambda: server,
        )
        assert missing["success"] is False
        assert missing["error"] == "skill-load-failed"
        assert "loaded" not in missing

    def test_bridge_http_dispatch_roundtrip(self, tmp_path):
        """Bridge accepts structured dispatch requests over localhost HTTP."""
        import json
        import socket
        import urllib.request

        from dcc_mcp_3dsmax.sidecar.bridge import start_bridge, stop_bridge

        script = tmp_path / "action_echo.py"
        script.write_text(
            "def main(value=None):\n    return {'success': True, 'data': {'value': value}}\n", encoding="utf-8"
        )

        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]

        start_bridge(port)
        try:
            body = json.dumps({"script_path": str(script), "args": {"value": 7}}).encode("utf-8")
            request = urllib.request.Request(
                "http://127.0.0.1:{}/dispatch".format(port),
                data=body,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(request, timeout=5) as response:
                result = json.loads(response.read())
            assert result["success"] is True
            assert result["data"]["value"] == 7
        finally:
            stop_bridge()

    def test_bridge_default_port_is_ephemeral(self, monkeypatch):
        """Bridge picks a random localhost port unless explicitly configured."""
        import os

        from dcc_mcp_3dsmax.sidecar.bridge import ENV_BRIDGE_PORT, start_bridge, stop_bridge

        monkeypatch.delenv(ENV_BRIDGE_PORT, raising=False)
        server = start_bridge()
        try:
            port = int(server.server_address[1])
            assert port > 0
            assert os.environ[ENV_BRIDGE_PORT] == str(port)
        finally:
            stop_bridge()

    @pytest.mark.skip(reason="qtserver:// transport not compatible with raw TCP; pre-existing main branch issue")
    def test_qt_bridge_json_line_dispatch(self, tmp_path):
        """The qtserver-compatible bridge dispatches JSON-line requests."""
        import json
        import socket

        from dcc_mcp_3dsmax.sidecar.qt_bridge import start_qt_bridge, stop_qt_bridge

        script = tmp_path / "action_echo.py"
        script.write_text(
            "def main(value=None):\n    return {'success': True, 'data': {'value': value}}\n", encoding="utf-8"
        )

        server = start_qt_bridge()
        port = int(server.port)
        try:
            payload = {
                "id": "req-1",
                "method": "dispatch",
                "params": {
                    "script_path": str(script),
                    "args": {"value": 13},
                    "request_id": "req-1",
                },
            }
            with socket.create_connection(("127.0.0.1", port), timeout=5) as sock:
                sock.sendall(json.dumps(payload).encode("utf-8") + b"\n")
                response = sock.makefile("rb").readline()
            result = json.loads(response)
            assert result["id"] == "req-1"
            assert result["result"]["success"] is True
            assert result["result"]["data"]["value"] == 13
        finally:
            stop_qt_bridge()


class TestMenuIntegration:
    """Test generated 3ds Max menu/callback scripts."""

    def test_menu_script_contains_expected_commands(self):
        """Menu script exposes diagnostics without manual lifecycle commands."""
        from dcc_mcp_3dsmax.menu import _menu_script_legacy

        script = _menu_script_legacy()
        assert 'menuMan.findMenu "DCC MCP"' in script
        assert 'menuMan.createSubMenuItem "DCC Buddy" dccMenu' in script
        assert 'category:"DCC MCP"' in script
        assert 'buttonText:"About DCC Buddy"' in script
        assert "StartSidecar" not in script
        assert "StopSidecar" not in script
        assert "DccMcp3dsmax_CopyInstanceId" in script
        assert "dcc_mcp_3dsmax.copy_instance_id()" in script
        assert "DccMcp3dsmax_OpenAdmin" in script
        assert "http://127.0.0.1:9765/admin?panel=instances" in script
        assert "DccMcp3dsmax_AboutDccMcp" in script
        assert "dcc_mcp_3dsmax.about_dcc_mcp()" in script

    def test_new_menu_rebuild_follows_callback_registration(self):
        from dcc_mcp_3dsmax.menu import _menu_script_2025

        script = "\n".join(line for line in _menu_script_2025().splitlines() if not line.strip().startswith("--"))
        assert script.index("callbacks.addScript #cuiRegisterMenus") < script.index("cuiMenuMgr.LoadConfiguration")
        assert "if cuiMenuMgr != undefined" in script
        assert 'currentConfig != ""' in script

    def test_new_menu_keeps_diagnostics_without_manual_lifecycle(self):
        from dcc_mcp_3dsmax.menu import _menu_script_2025

        script = _menu_script_2025()
        assert "StartSidecar" not in script
        assert "StopSidecar" not in script
        assert "DccMcp3dsmax_CopyInstanceId" in script
        assert "DccMcp3dsmax_OpenAdmin" in script
        assert "dcc_mcp_3dsmax.print_status()" in script
        assert "dcc_mcp_3dsmax.about_dcc_mcp()" in script

    def test_public_print_status_matches_menu_macro(self):
        """The persisted Print Status macro calls the package-level public API."""
        import dcc_mcp_3dsmax
        from dcc_mcp_3dsmax.menu import print_status

        assert dcc_mcp_3dsmax.print_status is print_status

    @pytest.mark.parametrize("new_menu", [False, True])
    def test_menu_rebuild_preserves_shutdown_cleanup(self, monkeypatch, new_menu):
        from dcc_mcp_3dsmax import menu

        scripts = []
        runtime = type("Runtime", (), {"execute": staticmethod(scripts.append)})()
        monkeypatch.setattr(menu, "_runtime", lambda: runtime)
        monkeypatch.setattr(menu, "_uses_new_menu_system", lambda: new_menu)
        assert menu.install_menu()
        assert len(scripts) == 3
        assert 'macros.delete "DccMcp3dsmax_StartSidecar"' in scripts[0]
        assert 'macros.delete "DccMcp3dsmax_StopSidecar"' in scripts[0]
        assert "StartSidecar" not in scripts[1]
        assert "StopSidecar" not in scripts[1]
        assert "#preSystemShutdown" in scripts[2]
        assert "stop_sidecar_bridge" in scripts[2]

    def test_shutdown_callback_stops_sidecar_before_max_shutdown(self):
        """Shutdown callback uses the early 3ds Max shutdown notification."""
        from dcc_mcp_3dsmax.menu import _shutdown_callback_script

        script = _shutdown_callback_script()
        assert "#preSystemShutdown" in script
        assert "stop_sidecar_bridge" in script
        assert "persistent:false" in script

    @pytest.mark.parametrize("new_menu", [False, True])
    @pytest.mark.parametrize("failure_step", [0, 1])
    def test_failed_menu_rebuild_restores_shutdown_cleanup(self, monkeypatch, new_menu, failure_step):
        from dcc_mcp_3dsmax import menu

        scripts = []

        def execute(script):
            scripts.append(script)
            if len(scripts) == failure_step + 1:
                raise RuntimeError("menu rebuild failed")

        runtime = type("Runtime", (), {"execute": staticmethod(execute)})()
        monkeypatch.setattr(menu, "_runtime", lambda: runtime)
        monkeypatch.setattr(menu, "_uses_new_menu_system", lambda: new_menu)
        with pytest.raises(RuntimeError, match="menu rebuild failed"):
            menu.install_menu()
        assert "#preSystemShutdown" in scripts[-1]
        assert "stop_sidecar_bridge" in scripts[-1]

    def test_remove_menu_script_cleans_mcr_files(self):
        """remove_menu deletes persisted .mcr files from #userMacros."""
        from dcc_mcp_3dsmax.menu import _remove_menu_script_legacy

        script = _remove_menu_script_legacy()
        assert "getDir #userMacros" in script
        assert "DCC MCP-DccMcp3dsmax_StartSidecar.mcr" in script
        assert "DCC MCP-DccMcp3dsmax_StopSidecar.mcr" in script
        assert "DCC MCP-DccMcp3dsmax_OpenAdmin.mcr" in script
        assert "DCC MCP-DccMcp3dsmax_CopyInstanceId.mcr" in script
        assert "DCC MCP-DccMcp3dsmax_AboutDccMcp.mcr" in script
        assert "DCC MCP-DccMcp3dsmax_PrintStatus.mcr" in script
        # Idempotent — all cleanup wrapped in try/catch
        assert "deleteFile" in script
        assert "callbacks.removeScripts" in script

    def test_legacy_menu_is_detached_and_unregistered_before_reinstall(self):
        from dcc_mcp_3dsmax.menu import _remove_menu_script_legacy

        script = _remove_menu_script_legacy()
        assert "item.getSubMenu() == dccMenu" in script
        assert script.index("mainMenuBar.removeItemByPosition i") < script.index("menuMan.unRegisterMenu dccMenu")
        assert "mainMenuBar.removeItem i" not in script


class TestSkillMetadata:
    """Test bundled skills follow the dcc-mcp-core 0.17 authoring contract."""

    def test_bundled_tools_have_explicit_contracts(self):
        """Every bundled tool declares execution, affinity, schema, and source."""
        from pathlib import Path

        import yaml

        skills_dir = Path(__file__).resolve().parents[1] / "src" / "dcc_mcp_3dsmax" / "skills"
        for tools_path in skills_dir.glob("*/tools.yaml"):
            data = yaml.safe_load(tools_path.read_text(encoding="utf-8"))
            assert isinstance(data, dict)
            assert data.get("tools"), tools_path
            for tool in data["tools"]:
                source_file = tool.get("source_file")
                assert source_file, (tools_path, tool.get("name"))
                assert (tools_path.parent / source_file).is_file(), (tools_path, source_file)
                assert tool.get("execution") in {"sync", "async"}, (tools_path, tool.get("name"))
                assert tool.get("affinity") == "main", (tools_path, tool.get("name"))
                assert isinstance(tool.get("input_schema"), dict), (tools_path, tool.get("name"))
                assert "read_only" in tool, (tools_path, tool.get("name"))
                assert "destructive" in tool, (tools_path, tool.get("name"))
                assert "idempotent" in tool, (tools_path, tool.get("name"))

    def test_bundled_skill_frontmatter_has_dcc_mcp_stage(self):
        """Each bundled skill declares host, layer, stage, and tools metadata."""
        from pathlib import Path

        import yaml

        skills_dir = Path(__file__).resolve().parents[1] / "src" / "dcc_mcp_3dsmax" / "skills"
        for skill_path in skills_dir.glob("*/SKILL.md"):
            raw = skill_path.read_text(encoding="utf-8")
            assert raw.startswith("---\n"), skill_path
            frontmatter = raw.split("---", 2)[1]
            metadata = yaml.safe_load(frontmatter)
            dcc_mcp = metadata["metadata"]["dcc-mcp"]
            assert dcc_mcp["dcc"] == "3dsmax"
            assert dcc_mcp["layer"] == "domain"
            assert dcc_mcp["stage"] in {"scene", "authoring"}
            assert dcc_mcp["tools"] == "tools.yaml"


class TestSceneAuthoringActions:
    """Test basic authoring skill actions with a fake pymxs runtime."""

    def test_create_sphere_accepts_position(self, monkeypatch):
        """Primitive creation tools can place nodes directly."""
        runtime = _FakeRuntime()
        monkeypatch.setitem(sys.modules, "pymxs", types.SimpleNamespace(runtime=runtime))
        action = _load_action_module(
            Path(__file__).resolve().parents[1]
            / "src"
            / "dcc_mcp_3dsmax"
            / "skills"
            / "3dsmax-modeling"
            / "action_create_sphere.py"
        )

        result = action.main(radius=12.0, name="hero_ball", position={"x": 1, "y": 2, "z": 3})

        assert result["success"] is True
        assert result["data"]["node_name"] == "hero_ball"
        assert result["data"]["position"] == [1.0, 2.0, 3.0]
        assert runtime.created[0].pos.x == 1.0

    def test_set_node_position_updates_existing_node(self, monkeypatch):
        """Transform skill sets absolute node positions."""
        runtime = _FakeRuntime()
        runtime.nodes["hero_ball"] = _FakeNode("hero_ball", 42)
        monkeypatch.setitem(sys.modules, "pymxs", types.SimpleNamespace(runtime=runtime))
        action = _load_action_module(
            Path(__file__).resolve().parents[1]
            / "src"
            / "dcc_mcp_3dsmax"
            / "skills"
            / "3dsmax-transform"
            / "action_set_node_position.py"
        )

        result = action.main(node_name="hero_ball", position=[10, 20, 30])

        assert result["success"] is True
        assert result["data"]["position"] == [10.0, 20.0, 30.0]
        assert runtime.nodes["hero_ball"].pos.z == 30.0

    def test_move_nodes_offsets_named_nodes(self, monkeypatch):
        """Transform skill moves nodes by a relative offset."""
        runtime = _FakeRuntime()
        node = _FakeNode("hero_ball", 42)
        node.pos = _FakePoint3(10, 20, 30)
        runtime.nodes["hero_ball"] = node
        monkeypatch.setitem(sys.modules, "pymxs", types.SimpleNamespace(runtime=runtime))
        action = _load_action_module(
            Path(__file__).resolve().parents[1]
            / "src"
            / "dcc_mcp_3dsmax"
            / "skills"
            / "3dsmax-transform"
            / "action_move_nodes.py"
        )

        result = action.main(node_names=["hero_ball"], offset={"x": 1, "y": -2, "z": 3})

        assert result["success"] is True
        assert result["data"]["nodes"][0]["position"] == [11.0, 18.0, 33.0]

    def test_execute_python_returns_stdout_and_result(self, monkeypatch):
        """Scripting skill exposes pymxs and returns JSON-safe output."""
        runtime = _FakeRuntime()
        monkeypatch.setitem(sys.modules, "pymxs", types.SimpleNamespace(runtime=runtime))
        action = _load_action_module(
            Path(__file__).resolve().parents[1]
            / "src"
            / "dcc_mcp_3dsmax"
            / "skills"
            / "3dsmax-scripting"
            / "action_execute_python.py"
        )

        result = action.main("print('hello from max')\nresult = {'node_count': len(rt.nodes)}", confirm_execution=True)

        assert result["success"] is True
        assert result["data"]["stdout"] == "hello from max\n"
        assert result["data"]["result"] == {"node_count": 0}

    def test_execute_python_honors_disable_env(self, monkeypatch):
        """Python execution can be disabled for locked-down deployments."""
        runtime = _FakeRuntime()
        monkeypatch.setitem(sys.modules, "pymxs", types.SimpleNamespace(runtime=runtime))
        monkeypatch.setenv("DCC_MCP_3DSMAX_DISABLE_EXECUTE_PYTHON", "1")
        action = _load_action_module(
            Path(__file__).resolve().parents[1]
            / "src"
            / "dcc_mcp_3dsmax"
            / "skills"
            / "3dsmax-scripting"
            / "action_execute_python.py"
        )

        result = action.main("result = 1", confirm_execution=True)

        assert result["status"] == "error"
        assert "disabled" in result["message"]

    def test_execute_maxscript_delegates_to_runtime_execute(self, monkeypatch):
        """Scripting skill executes MaxScript through pymxs.runtime.execute."""
        runtime = _FakeRuntime()
        monkeypatch.setitem(sys.modules, "pymxs", types.SimpleNamespace(runtime=runtime))
        action = _load_action_module(
            Path(__file__).resolve().parents[1]
            / "src"
            / "dcc_mcp_3dsmax"
            / "skills"
            / "3dsmax-scripting"
            / "action_execute_maxscript.py"
        )

        result = action.main("selection.count", confirm_execution=True)

        assert result["success"] is True
        assert runtime.executed_script == "selection.count"
        assert result["data"]["result"] == {"ok": True, "script": "selection.count"}

    def test_execute_maxscript_honors_arbitrary_script_disable_env(self, monkeypatch):
        """The shared arbitrary-script guard blocks MaxScript too."""
        runtime = _FakeRuntime()
        monkeypatch.setitem(sys.modules, "pymxs", types.SimpleNamespace(runtime=runtime))
        monkeypatch.setenv("DCC_MCP_3DSMAX_DISABLE_ARBITRARY_SCRIPT", "true")
        action = _load_action_module(
            Path(__file__).resolve().parents[1]
            / "src"
            / "dcc_mcp_3dsmax"
            / "skills"
            / "3dsmax-scripting"
            / "action_execute_maxscript.py"
        )

        result = action.main("selection.count", confirm_execution=True)

        assert result["status"] == "error"
        assert "disabled" in result["message"]

    def test_capture_viewport_writes_to_requested_image_path(self, tmp_path, monkeypatch):
        """Viewport skill emits a MaxScript capture script and durably writes the image."""
        runtime = _FakeRuntime()
        # Simulate MaxScript writing the captured image to the temp path it is
        # told to write to, so the atomic rename can move a non-empty file.
        original_execute = runtime.execute

        def execute(script):
            # The script assigns ``viewportBitmap.filename = "<temp path>"``;
            # materialize a non-empty payload there so size > 0 holds.
            import re

            match = re.search(r"viewportBitmap\.filename = \"([^\"]+)\"", script)
            if match:
                Path(match.group(1).replace("/", os.sep)).write_text("png-bytes", encoding="utf-8")
            return original_execute(script)

        runtime.execute = execute
        monkeypatch.setitem(sys.modules, "pymxs", types.SimpleNamespace(runtime=runtime))
        action = _load_action_module(
            Path(__file__).resolve().parents[1]
            / "src"
            / "dcc_mcp_3dsmax"
            / "skills"
            / "3dsmax-viewport"
            / "action_capture_viewport.py"
        )
        output = tmp_path / "viewport.png"

        result = action.main(str(output))

        assert result["success"] is True
        assert result["data"]["file_path"] == str(output)
        assert result["data"]["size_bytes"] == len("png-bytes")
        assert output.exists()
        assert output.stat().st_size == len("png-bytes")
        assert "gw.getViewportDib()" in runtime.executed_script

    def test_capture_viewport_reports_error_when_no_file_written(self, tmp_path, monkeypatch):
        """Viewport capture fails loudly instead of reporting success on an empty capture."""
        runtime = _FakeRuntime()  # execute() records but never writes real bytes
        monkeypatch.setitem(sys.modules, "pymxs", types.SimpleNamespace(runtime=runtime))
        action = _load_action_module(
            Path(__file__).resolve().parents[1]
            / "src"
            / "dcc_mcp_3dsmax"
            / "skills"
            / "3dsmax-viewport"
            / "action_capture_viewport.py"
        )
        output = tmp_path / "viewport.png"

        result = action.main(str(output))

        assert result["status"] == "error"
        assert "empty file" in result["message"]
        assert not output.exists()

    def test_capture_viewport_rejects_non_image_path(self, monkeypatch):
        """Viewport capture only writes known image extensions."""
        runtime = _FakeRuntime()
        monkeypatch.setitem(sys.modules, "pymxs", types.SimpleNamespace(runtime=runtime))
        action = _load_action_module(
            Path(__file__).resolve().parents[1]
            / "src"
            / "dcc_mcp_3dsmax"
            / "skills"
            / "3dsmax-viewport"
            / "action_capture_viewport.py"
        )

        result = action.main("notes.txt")

        assert result["status"] == "error"
        assert "file_path must end" in result["message"]


class TestVersion:
    """Test version detection."""

    def test_max_version_label_prefers_clean_product_year(self, monkeypatch):
        """MXS array reprs with embedded quotes collapse to a clean Max year."""
        from dcc_mcp_3dsmax.max_bootstrap import _max_version_label

        class MxsArray:
            values = [26000, 64, 0, 26, 2, 11, 20199, 2024, '".2.11 Security Fix"']

            def __getitem__(self, index):
                return self.values[index]

            def __str__(self):
                return '#(26000, 64, 0, 26, 2, 11, 20199, 2024, ".2.11 Security Fix")'

        pymxs = types.SimpleNamespace(
            runtime=types.SimpleNamespace(
                maxVersion=lambda: MxsArray(),
                productVersion="Autodesk 3ds Max 2024",
            )
        )
        monkeypatch.setitem(sys.modules, "pymxs", pymxs)

        assert _max_version_label() == "2024"

    def test_max_version_label_sanitizes_repr_fallback(self, monkeypatch):
        """Fallback labels never preserve shell-sensitive quotes or newlines."""
        from dcc_mcp_3dsmax.max_bootstrap import _max_version_label

        class BrokenMxsArray:
            def __getitem__(self, index):
                raise TypeError("not a Python sequence")

            def __str__(self):
                return '#(26000, "bad"\n\tlabel)'

        pymxs = types.SimpleNamespace(
            runtime=types.SimpleNamespace(
                maxVersion=lambda: BrokenMxsArray(),
            )
        )
        monkeypatch.setitem(sys.modules, "pymxs", pymxs)

        label = _max_version_label()
        assert '"' not in label
        assert "'" not in label
        assert "\n" not in label
        assert "\t" not in label

    def test_max_version_label_falls_back_to_unknown(self, monkeypatch):
        """Version probe failures produce the stable unknown label."""
        from dcc_mcp_3dsmax.max_bootstrap import _max_version_label

        pymxs = types.SimpleNamespace(
            runtime=types.SimpleNamespace(
                maxVersion=lambda: (_ for _ in ()).throw(RuntimeError("boom")),
            )
        )
        monkeypatch.setitem(sys.modules, "pymxs", pymxs)

        assert _max_version_label() == "unknown"

    def test_version_probe_import(self):
        """Test that version probe can be imported."""
        from dcc_mcp_3dsmax._version_probe import get_3dsmax_version_string, is_3dsmax_available

        assert get_3dsmax_version_string is not None
        assert is_3dsmax_available is not None

    def test_version_probe_reports_2024_from_raw_26000(self, monkeypatch):
        """3ds Max 2024 reports raw major version 26000."""
        from dcc_mcp_3dsmax._version_probe import get_3dsmax_version_string

        pymxs = types.SimpleNamespace(
            runtime=types.SimpleNamespace(
                maxVersion=lambda: (26000, 64, 0, 26, 2, 11, 20199, 2024),
            )
        )
        monkeypatch.setitem(sys.modules, "pymxs", pymxs)

        assert get_3dsmax_version_string() == "2024"

    def test_version_string_not_crash(self):
        """Test that version detection doesn't crash."""
        from dcc_mcp_3dsmax._version_probe import get_3dsmax_version_string

        # Should return a string (either version or "unknown")
        result = get_3dsmax_version_string()
        assert isinstance(result, str)


class TestCapabilities:
    """Test capabilities module."""

    def test_capabilities_import(self):
        """Test that capabilities can be imported."""
        from dcc_mcp_3dsmax.capabilities import get_3dsmax_capabilities, get_3dsmax_capabilities_dict

        assert get_3dsmax_capabilities is not None
        assert get_3dsmax_capabilities_dict is not None

    def test_get_capabilities_list(self):
        """Test getting capabilities as list."""
        from dcc_mcp_3dsmax.capabilities import get_3dsmax_capabilities

        caps = get_3dsmax_capabilities()
        assert isinstance(caps, list)
        assert len(caps) > 0

    def test_get_capabilities_dict(self):
        """Test getting capabilities as dict."""
        from dcc_mcp_3dsmax.capabilities import get_3dsmax_capabilities_dict

        caps_dict = get_3dsmax_capabilities_dict()
        assert isinstance(caps_dict, dict)
        assert "dcc_name" in caps_dict
        assert caps_dict["dcc_name"] == "3dsmax"


def test_bootstrap_rebuilds_menu_and_registers_shutdown_once(monkeypatch):
    from dcc_mcp_3dsmax import max_bootstrap, menu

    executions = []
    monkeypatch.setattr(menu, "_runtime", lambda: types.SimpleNamespace(execute=executions.append))
    monkeypatch.setattr(menu, "remove_menu", lambda: None)
    monkeypatch.setattr(menu, "_uses_new_menu_system", lambda: False)
    monkeypatch.setattr(menu, "_menu_script_legacy", lambda: "menu")
    monkeypatch.setattr(menu, "_shutdown_callback_script", lambda: "shutdown")

    max_bootstrap._install_max_integration()

    assert executions == ["menu", "shutdown"]


def test_bootstrap_propagates_menu_install_failure(monkeypatch):
    from dcc_mcp_3dsmax import max_bootstrap, menu

    def _execute(script):
        if script == "menu":
            raise RuntimeError("menu failed")

    monkeypatch.setattr(max_bootstrap, "_register_process_cleanup", lambda: None)
    monkeypatch.setattr(menu, "_runtime", lambda: types.SimpleNamespace(execute=_execute))
    monkeypatch.setattr(menu, "remove_menu", lambda: None)
    monkeypatch.setattr(menu, "_uses_new_menu_system", lambda: False)
    monkeypatch.setattr(menu, "_menu_script_legacy", lambda: "menu")
    monkeypatch.setattr(menu, "_shutdown_callback_script", lambda: "shutdown")

    with pytest.raises(RuntimeError, match="menu failed"):
        max_bootstrap.main(strict_ui=True)


def test_bootstrap_propagates_shutdown_callback_failure(monkeypatch):
    from dcc_mcp_3dsmax import max_bootstrap, menu

    def _execute(script):
        if script == "shutdown":
            raise RuntimeError("shutdown failed")

    monkeypatch.setattr(max_bootstrap, "_register_process_cleanup", lambda: None)
    monkeypatch.setattr(menu, "_runtime", lambda: types.SimpleNamespace(execute=_execute))
    monkeypatch.setattr(menu, "remove_menu", lambda: None)
    monkeypatch.setattr(menu, "_uses_new_menu_system", lambda: False)
    monkeypatch.setattr(menu, "_menu_script_legacy", lambda: "menu")
    monkeypatch.setattr(menu, "_shutdown_callback_script", lambda: "shutdown")

    with pytest.raises(RuntimeError, match="shutdown failed"):
        max_bootstrap.main(strict_ui=True)


def test_manual_start_sidecar_bridge_recovers_from_menu_failure(monkeypatch, capsys):
    import dcc_mcp_3dsmax.dispatcher as dispatcher_mod
    from dcc_mcp_3dsmax import max_bootstrap, menu

    def _execute(script):
        if script == "menu":
            raise RuntimeError("menu failed")

    calls = []
    fake_pump = types.SimpleNamespace(install=lambda: True)
    fake_server = types.SimpleNamespace(port=19001)
    fake_process = types.SimpleNamespace(pid=4321)

    monkeypatch.setattr(max_bootstrap, "_register_process_cleanup", lambda: None)
    monkeypatch.setattr(menu, "_runtime", lambda: types.SimpleNamespace(execute=_execute))
    monkeypatch.setattr(menu, "remove_menu", lambda: None)
    monkeypatch.setattr(menu, "_uses_new_menu_system", lambda: False)
    monkeypatch.setattr(menu, "_menu_script_legacy", lambda: "menu")
    monkeypatch.setattr(menu, "_shutdown_callback_script", lambda: "shutdown")
    monkeypatch.setattr(
        dispatcher_mod,
        "create_dispatcher",
        lambda: (calls.append("dispatcher") or "disp", fake_pump),
    )
    monkeypatch.setattr(max_bootstrap, "start_embedded_server", lambda **kw: calls.append("embedded") or fake_server)
    monkeypatch.setattr(max_bootstrap, "start_qt_bridge", lambda port: calls.append("qt") or "qt")
    monkeypatch.setattr(max_bootstrap, "start_sidecar_server", lambda **kw: calls.append("sidecar") or fake_process)

    result = max_bootstrap.start_sidecar_bridge()

    assert "dcc-mcp-3dsmax Max UI integration skipped: menu failed" in capsys.readouterr().out
    assert calls == ["dispatcher", "embedded", "qt", "sidecar"]
    assert result["sidecar_process"] is fake_process


def test_manual_main_recovers_from_shutdown_callback_failure(monkeypatch, capsys):
    import dcc_mcp_3dsmax.dispatcher as dispatcher_mod
    from dcc_mcp_3dsmax import max_bootstrap, menu

    def _execute(script):
        if script == "shutdown":
            raise RuntimeError("shutdown failed")

    calls = []
    fake_pump = types.SimpleNamespace(install=lambda: True)
    fake_server = types.SimpleNamespace(port=19002)
    fake_process = types.SimpleNamespace(pid=4322)

    monkeypatch.delenv("DCC_MCP_3DSMAX_BOOT_MODE", raising=False)
    monkeypatch.setattr(max_bootstrap, "_register_process_cleanup", lambda: None)
    monkeypatch.setattr(menu, "_runtime", lambda: types.SimpleNamespace(execute=_execute))
    monkeypatch.setattr(menu, "remove_menu", lambda: None)
    monkeypatch.setattr(menu, "_uses_new_menu_system", lambda: False)
    monkeypatch.setattr(menu, "_menu_script_legacy", lambda: "menu")
    monkeypatch.setattr(menu, "_shutdown_callback_script", lambda: "shutdown")
    monkeypatch.setattr(
        dispatcher_mod,
        "create_dispatcher",
        lambda: (calls.append("dispatcher") or "disp", fake_pump),
    )
    monkeypatch.setattr(max_bootstrap, "start_embedded_server", lambda **kw: calls.append("embedded") or fake_server)
    monkeypatch.setattr(max_bootstrap, "start_qt_bridge", lambda port: calls.append("qt") or "qt")
    monkeypatch.setattr(max_bootstrap, "start_sidecar_server", lambda **kw: calls.append("sidecar") or fake_process)

    result = max_bootstrap.main()

    assert "dcc-mcp-3dsmax Max UI integration skipped: shutdown failed" in capsys.readouterr().out
    assert calls == ["dispatcher", "embedded", "qt", "sidecar"]
    assert result["sidecar_process"] is fake_process


def test_install_shutdown_callback_skips_batch_mode(monkeypatch):
    from dcc_mcp_3dsmax import menu

    executions = []
    monkeypatch.setattr(menu, "_runtime", lambda: types.SimpleNamespace(execute=executions.append))
    monkeypatch.setattr(menu, "_is_batch_mode", lambda: True)

    assert menu.install_shutdown_callback() is False
    assert executions == []


def test_stop_sidecar_bridge_leaves_registry_to_core_write_transaction(tmp_path, monkeypatch):
    """Shutdown must never rewrite services.json behind Core's write lock.

    Core 0.22.2 reloads the live snapshot inside ``services.lock`` for every
    registry write. An adapter-side delete of our own row would publish a
    stale snapshot and erase any instance another DCC registered in the
    meantime. Cleanup belongs to the sidecar's transactional deregistration
    and to the gateway's dead-sentinel/dead-host reaper.
    """
    from dcc_mcp_3dsmax import max_bootstrap

    reg_dir = tmp_path / "reg"
    locks_dir = reg_dir / "locks"
    locks_dir.mkdir(parents=True)
    sentinel = locks_dir / "3dsmax-abc.lock"
    sentinel.write_text("", encoding="utf-8")
    services_path = reg_dir / "services.json"
    original_entries = [
        {
            "dcc_type": "3dsmax",
            "instance_id": "abc",
            "pid": 43210,
            "sentinel_path": str(sentinel),
        },
        {
            "dcc_type": "maya",
            "instance_id": "maya-1",
            "pid": 99998,
        },
        {
            "dcc_type": "__gateway__",
            "instance_id": "gw-1",
            "pid": 99999,
        },
    ]
    services_path.write_text(json.dumps(original_entries), encoding="utf-8")

    class _FakeProc:
        pid = 43210

        def poll(self):
            return None

        def terminate(self):
            return None

        def wait(self, timeout=None):
            return 0

    monkeypatch.setattr(max_bootstrap, "_sidecar_process", _FakeProc())
    monkeypatch.setattr(
        max_bootstrap,
        "_sidecar_launch_contract",
        {"registry_dir": str(reg_dir), "readiness_selector": {"dcc_type": "3dsmax", "instance_id": "abc"}},
    )
    monkeypatch.setattr(max_bootstrap, "_stop_embedded_server_if_loaded", lambda: None)
    monkeypatch.setattr(max_bootstrap, "_uninstall_embedded_pump", lambda: None)
    monkeypatch.setattr(max_bootstrap, "stop_qt_bridge", lambda: None)
    monkeypatch.setattr(max_bootstrap, "stop_bridge", lambda: None)

    max_bootstrap.stop_sidecar_bridge()

    # The adapter must not touch the shared registry file or our sentinel:
    # Core owns removal through its lock-protected write transaction.
    assert json.loads(services_path.read_text(encoding="utf-8")) == original_entries
    assert sentinel.exists()


def test_stop_sidecar_bridge_does_not_call_registry_helpers(monkeypatch):
    """No unlocked registry cleanup helper may be invoked on shutdown."""
    from dcc_mcp_3dsmax import max_bootstrap

    assert not hasattr(max_bootstrap, "_cleanup_sidecar_registry_entry")

    monkeypatch.setattr(max_bootstrap, "_sidecar_process", None)
    monkeypatch.setattr(max_bootstrap, "_sidecar_launch_contract", None)
    monkeypatch.setattr(max_bootstrap, "_stop_embedded_server_if_loaded", lambda: None)
    monkeypatch.setattr(max_bootstrap, "_uninstall_embedded_pump", lambda: None)
    monkeypatch.setattr(max_bootstrap, "stop_qt_bridge", lambda: None)
    monkeypatch.setattr(max_bootstrap, "stop_bridge", lambda: None)

    max_bootstrap.stop_sidecar_bridge()
