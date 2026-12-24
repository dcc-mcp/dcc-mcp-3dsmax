"""Install SOP v1 runbook and CI contract for the 3ds Max adapter."""

import re
from pathlib import Path

import yaml

try:
    import tomllib
except ImportError:  # pragma: no cover - Python < 3.11
    import tomli as tomllib


ROOT = Path(__file__).resolve().parents[1]
SOP_URL = "https://dcc-mcp.github.io/dcc-mcp-core/guide/adapter-install-sop"
REQUIRED_SECTIONS = (
    "Requirements",
    "Supported versions",
    "Agent quick path",
    "Manual path",
    "Verify",
    "Upgrade",
    "Uninstall",
    "Troubleshooting",
)
STANDARD_VERBS = ("install", "status", "verify", "uninstall", "upgrade")
STANDARD_FLAGS = ("--json", "--yes", "--dry-run", "--dcc-path", "--python")
EXIT_CODES = {0: "ok", 10: "preflight", 20: "acquire", 30: "install", 40: "verify", 50: "requires_restart"}


def _runbook():
    return (ROOT / "install.md").read_text(encoding="utf-8")


def test_install_md_declares_sop_version_and_required_sections():
    text = _runbook()
    marker = re.findall(r"<!--\s*install-sop-version:\s*(\d+)\s*-->", text[:4096])
    assert marker == ["1"], "runbook must declare install-sop-version: 1 in its header"
    assert SOP_URL in text
    assert "Windows only" in text
    assert "macOS and Linux" in text
    for section in REQUIRED_SECTIONS:
        assert re.search(r"^## %s$" % re.escape(section), text, re.MULTILINE), "missing section: %s" % section


def test_install_md_documents_uniform_cli_surface_and_exit_codes():
    text = _runbook()
    assert "dccmcp install --dcc-type 3dsmax --json" in text
    assert "dccmcp install --dcc-type 3dsmax --execute --json" in text
    for verb in STANDARD_VERBS:
        assert "dcc-mcp-3dsmax %s " % verb in text
    for flag in STANDARD_FLAGS:
        assert flag in text
    for code, meaning in EXIT_CODES.items():
        assert re.search(r"^\| %d \|" % code, text, re.MULTILINE)
        assert meaning in text
    assert '"schema_version": 1' not in text  # examples stay compact; schema comes from Core
    assert "directly_usable=true" in text
    assert "next_steps[]" in text
    assert "install-sop-version" in text


def test_install_md_describes_both_install_paths_and_ownership_boundary():
    text = _runbook()
    assert "dcc-mcp-3dsmax-<version>-win64.mzp" in text
    assert "packaging/README.txt" in text
    assert "current.txt" in text
    assert "capture_bootstrap_errors" in text
    assert "safe_remove_tree" in text
    assert "separate ownership domains" in text
    assert "README.md" in text


def test_install_md_documents_core_floor_and_readiness_probe():
    text = _runbook()
    deps = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["dependencies"]
    core_dep = next(raw for raw in deps if raw.startswith("dcc-mcp-core"))
    assert core_dep in text
    assert "wait_for_sidecar_ready" in text
    assert "3dsmax-animation__get_time_settings" in text
    assert "windows-file-id-v1" in text
    assert "bootstrap_error" in text


def test_install_md_declares_catalog_instructions_url():
    text = _runbook()
    urls = re.findall(r"https://raw\.githubusercontent\.com/dcc-mcp/dcc-mcp-3dsmax/[0-9a-f]{40}/install\.md", text)
    assert len(urls) == 1
    assert urls[0].startswith("https://raw.githubusercontent.com/dcc-mcp/dcc-mcp-3dsmax/")
    assert "currently published" in text
    assert "catalog release process" in text


def test_install_md_distinguishes_packaged_deps_and_cli_compatibility_range():
    text = _runbook()
    cli = (ROOT / "src" / "dcc_mcp_3dsmax" / "install_cli.py").read_text(encoding="utf-8")
    constants = {
        name: re.search(r'^%s = "([^"]+)"$' % name, cli, re.MULTILINE).group(1)
        for name in ("MIN_CORE_VERSION", "MAX_CORE_VERSION", "MIN_SERVER_VERSION", "MAX_SERVER_VERSION")
    }
    assert len(set(constants.values())) == 2
    floor, ceiling = constants["MIN_CORE_VERSION"], constants["MAX_CORE_VERSION"]
    assert constants["MIN_SERVER_VERSION"] == floor
    assert constants["MAX_SERVER_VERSION"] == ceiling
    packaged = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["dependencies"]
    core_dep = next(raw for raw in packaged if raw.startswith("dcc-mcp-core"))
    server_dep = next(raw for raw in packaged if raw.startswith("dcc-mcp-server"))
    assert core_dep in text
    assert server_dep in text
    assert "packaged dependency range" in text
    assert "runtime compatibility range `>=%s,<%s`" % (floor, ceiling) in text
    assert "core_version_unsupported" in text
    assert "server_version_unsupported" in text


def test_install_md_documents_ownership_exit_codes_per_command():
    text = _runbook()
    ownership_reasons = (
        "receipt_missing",
        "receipt_invalid",
        "receipt_ownership_invalid",
        "startup_hook_missing_or_modified",
    )
    for reason in ownership_reasons:
        assert reason in text
    assert "`uninstall` encountered a `partial` installation state" in text
    assert "| Exit `30`, `startup_hook_missing_or_modified` |" in text
    assert "`verify` found ambiguous or tampered ownership" in text
    assert "Exit `10` covers ambiguous receipt/hook ownership on every verb" in text


def test_install_md_documents_plan_confirmation_and_post_commit_readiness():
    text = _runbook()
    assert "`--dry-run` requests a plan, while `--yes` authorizes mutation" in text
    assert "`confirmation_required`" in text
    assert "Exit `40` means standalone `verify`" in text
    assert "returns `requires_restart` and exit `50` without requiring Windows file" in text
    assert "| Exit `50`, `requires_restart` |" in text
    assert "only when both the receipt and the startup hook are absent" in text
    assert "exit `10` with `receipt_missing` because the restored hook is unreceipted" in " ".join(text.split())


def test_readme_cross_references_both_install_paths():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "[`install.md`](install.md)" in text
    assert "[MZP runbook](https://github.com/dcc-mcp/dcc-mcp-3dsmax/blob/main/packaging/README.txt)" in text


def test_ci_runs_install_sop_and_py37_compatibility_gate():
    workflow = yaml.safe_load((ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"))
    jobs = workflow["jobs"]
    test_steps = [str(step.get("run", "")) for step in jobs["test"]["steps"]]
    assert any("tests/test_install_sop_cli.py" in step for step in test_steps)
    assert any("tests/test_install_sop_docs.py" in step for step in test_steps)
    py37_steps = [str(step.get("run", "")) for step in jobs["py37-syntax-check"]["steps"]]
    assert any("check_py37_syntax.py" in step for step in py37_steps)
