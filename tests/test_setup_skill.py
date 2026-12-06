"""Tests for the agent-facing 3ds Max setup skill script."""

from __future__ import annotations

import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "dcc-mcp-3dsmax-setup" / "scripts" / "setup_dcc_mcp_3dsmax.py"


def _load_setup_module():
    spec = importlib.util.spec_from_file_location("setup_dcc_mcp_3dsmax", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_startup_script_starts_runtime_from_checkout(tmp_path):
    setup = _load_setup_module()
    repo = tmp_path / "repo"
    repo.mkdir()

    text = setup.build_startup_script(source="local", repo_root=repo)

    assert "sys.path.insert(0, path)" in text
    assert "DCC_MCP_3DSMAX_ROOT" in text
    assert "inspect.signature(dcc_mcp_3dsmax.main).parameters" in text
    assert "dcc_mcp_3dsmax.main(strict_ui=True)" in text
    assert "capture_bootstrap_errors" in text
    assert "DCC_MCP_GATEWAY_PORT" not in text


def test_startup_script_enforces_the_public_core_and_server_range(tmp_path):
    setup = _load_setup_module()
    repo = tmp_path / "repo"
    repo.mkdir()

    text = setup.build_startup_script(source="local", repo_root=repo)

    assert "min_core_version = '0.22.2'" in text
    assert "max_core_version = '1.0.0'" in text
    assert "min_server_version = '0.22.2'" in text
    assert "max_server_version = '1.0.0'" in text
    assert "*.dist-info/METADATA" in text
    assert "from email.parser import Parser" in text
    assert "getattr(dcc_mcp_core, '__version__'" not in text
    assert "re.fullmatch('[0-9]+(?:[.][0-9]+)*', value)" in text
    assert "unsupported dcc-mcp-core version" in text
    assert "unsupported dcc-mcp-server version" in text


def test_write_startup_hook_installs_and_generates_copy(tmp_path):
    setup = _load_setup_module()
    startup_dir = tmp_path / "startup"
    out_dir = tmp_path / "out"

    installed = setup.write_startup_hook(
        startup_dir=startup_dir,
        out_dir=out_dir,
        source="pypi",
        repo_root=tmp_path,
        skip_startup_hook=False,
    )

    generated = out_dir / setup.STARTUP_SCRIPT_NAME
    assert installed == startup_dir / setup.STARTUP_SCRIPT_NAME
    assert generated.is_file()
    assert installed.is_file()
    assert installed.read_text(encoding="utf-8") == generated.read_text(encoding="utf-8")


def test_write_startup_hook_can_generate_without_installing(tmp_path):
    setup = _load_setup_module()

    installed = setup.write_startup_hook(
        startup_dir=tmp_path / "startup",
        out_dir=tmp_path / "out",
        source="pypi",
        repo_root=tmp_path,
        skip_startup_hook=True,
    )

    assert installed is None
    assert (tmp_path / "out" / setup.STARTUP_SCRIPT_NAME).is_file()
    assert not (tmp_path / "startup").exists()


def test_fallback_startup_dir_uses_max_year_and_local_appdata(tmp_path, monkeypatch):
    setup = _load_setup_module()
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    maxpy = Path("C:/Program Files/Autodesk/3ds Max 2025/3dsmaxpy.exe")

    assert setup.fallback_startup_dir(maxpy) == (
        tmp_path / "local" / "Autodesk" / "3dsMax" / "2025 - 64bit" / "ENU" / "scripts" / "startup"
    )


def test_query_startup_dir_uses_last_nonempty_output_line(monkeypatch):
    setup = _load_setup_module()

    monkeypatch.setattr(setup, "capture", lambda _cmd: "startup noise\n\nC:/Users/me/3dsmax/startup\n")

    assert setup.query_3dsmax_startup_dir(Path("3dsmaxpy.exe")) == Path("C:/Users/me/3dsmax/startup")


def test_install_package_uses_uv_for_embedded_python(tmp_path, monkeypatch):
    setup = _load_setup_module()
    commands = []
    maxpy = Path("C:/Program Files/Autodesk/3ds Max 2024/Python/python.exe")
    monkeypatch.setattr(setup.shutil, "which", lambda name: "C:/tools/uv.exe" if name == "uv" else None)
    monkeypatch.setattr(setup, "run", lambda command, cwd=None: commands.append((command, cwd)))

    setup.install_package(maxpy, "local", tmp_path, skip_install=False)

    assert commands == [(["C:/tools/uv.exe", "pip", "install", "--python", str(maxpy), "-e", "."], tmp_path)]


def _extract_embedded_python(maxscript_text):
    import ast

    lines = []
    for raw_line in maxscript_text.splitlines():
        stripped = raw_line.strip()
        if stripped.startswith("py += "):
            lines.append(ast.literal_eval(stripped[len("py += ") :]))
    return "".join(lines)


def _write_dist(root, module_name, dist_name, version):
    pkg_dir = root / module_name
    pkg_dir.mkdir(parents=True, exist_ok=True)
    (pkg_dir / "__init__.py").write_text("", encoding="utf-8")
    dist_info = root / "{}-{}.dist-info".format(dist_name.replace("-", "_"), version)
    dist_info.mkdir(parents=True, exist_ok=True)
    (dist_info / "METADATA").write_text(
        "Metadata-Version: 2.1\nName: {}\nVersion: {}\n".format(dist_name, version),
        encoding="utf-8",
    )


def test_pypi_skip_install_hook_supports_legacy_adapter_without_strict_ui(tmp_path, monkeypatch):
    import contextlib
    import sys
    import types

    setup = _load_setup_module()
    startup_dir = tmp_path / "startup"
    out_dir = tmp_path / "out"
    setup.write_startup_hook(
        startup_dir=startup_dir,
        out_dir=out_dir,
        source="pypi",
        repo_root=tmp_path,
        skip_startup_hook=True,
    )
    python_code = _extract_embedded_python((out_dir / setup.STARTUP_SCRIPT_NAME).read_text(encoding="utf-8"))

    pkg_root = tmp_path / "site"
    _write_dist(pkg_root, "dcc_mcp_core", "dcc-mcp-core", "0.22.2")
    _write_dist(pkg_root, "dcc_mcp_server", "dcc-mcp-server", "0.22.2")
    _write_dist(pkg_root, "dcc_mcp_3dsmax", "dcc-mcp-3dsmax", "0.2.19")

    calls = []
    core_mod = types.ModuleType("dcc_mcp_core")
    core_mod.__file__ = str(pkg_root / "dcc_mcp_core" / "__init__.py")

    @contextlib.contextmanager
    def _capture(*args, **kwargs):
        yield

    core_mod.capture_bootstrap_errors = _capture
    server_mod = types.ModuleType("dcc_mcp_server")
    server_mod.__file__ = str(pkg_root / "dcc_mcp_server" / "__init__.py")
    adapter_mod = types.ModuleType("dcc_mcp_3dsmax")
    adapter_mod.install_menu = lambda: calls.append("install_menu")
    adapter_mod.install_shutdown_callback = lambda: calls.append("install_shutdown_callback")
    adapter_mod.main = lambda: calls.append("main")

    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    monkeypatch.setitem(sys.modules, "dcc_mcp_core", core_mod)
    monkeypatch.setitem(sys.modules, "dcc_mcp_server", server_mod)
    monkeypatch.setitem(sys.modules, "dcc_mcp_3dsmax", adapter_mod)

    exec(compile(python_code, "<setup-hook>", "exec"), {"__name__": "__main__"})

    assert calls == ["install_menu", "install_shutdown_callback", "main"]


def test_pypi_skip_install_hook_uses_strict_ui_on_new_adapter(tmp_path, monkeypatch):
    import contextlib
    import sys
    import types

    setup = _load_setup_module()
    out_dir = tmp_path / "out"
    setup.write_startup_hook(
        startup_dir=tmp_path / "startup",
        out_dir=out_dir,
        source="pypi",
        repo_root=tmp_path,
        skip_startup_hook=True,
    )
    python_code = _extract_embedded_python((out_dir / setup.STARTUP_SCRIPT_NAME).read_text(encoding="utf-8"))

    pkg_root = tmp_path / "site"
    _write_dist(pkg_root, "dcc_mcp_core", "dcc-mcp-core", "0.22.2")
    _write_dist(pkg_root, "dcc_mcp_server", "dcc-mcp-server", "0.22.2")

    calls = []
    core_mod = types.ModuleType("dcc_mcp_core")
    core_mod.__file__ = str(pkg_root / "dcc_mcp_core" / "__init__.py")

    @contextlib.contextmanager
    def _capture(*args, **kwargs):
        yield

    core_mod.capture_bootstrap_errors = _capture
    server_mod = types.ModuleType("dcc_mcp_server")
    server_mod.__file__ = str(pkg_root / "dcc_mcp_server" / "__init__.py")
    adapter_mod = types.ModuleType("dcc_mcp_3dsmax")
    adapter_mod.install_menu = lambda: calls.append("install_menu")
    adapter_mod.install_shutdown_callback = lambda: calls.append("install_shutdown_callback")

    def _new_main(*, strict_ui=False):
        calls.append(("main", strict_ui))

    adapter_mod.main = _new_main

    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    monkeypatch.setitem(sys.modules, "dcc_mcp_core", core_mod)
    monkeypatch.setitem(sys.modules, "dcc_mcp_server", server_mod)
    monkeypatch.setitem(sys.modules, "dcc_mcp_3dsmax", adapter_mod)

    exec(compile(python_code, "<setup-hook>", "exec"), {"__name__": "__main__"})

    assert calls == [("main", True)]
