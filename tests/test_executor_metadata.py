"""Regression coverage for request metadata forwarded to skill scripts."""

from __future__ import annotations

from pathlib import Path

from dcc_mcp_3dsmax._executor import run_skill_script


def _script(tmp_path: Path, source: str) -> str:
    path = tmp_path / "action_probe.py"
    path.write_text(source, encoding="utf-8")
    return str(path)


def test_run_skill_script_drops_meta_for_fixed_signature(tmp_path: Path):
    script = _script(
        tmp_path,
        "def main(width=1.0):\n"
        "    return {'success': True, 'width': width}\n",
    )
    result = run_skill_script(script, {"width": 2.5, "_meta": {"dcc": {"scope": "3dsmax"}}})
    assert result == {"success": True, "width": 2.5}


def test_run_skill_script_keeps_meta_for_explicit_or_var_keyword(tmp_path: Path):
    explicit = _script(
        tmp_path,
        "def main(_meta=None):\n"
        "    return {'success': True, 'meta': _meta}\n",
    )
    assert run_skill_script(explicit, {"_meta": {"request_id": "r1"}}) == {
        "success": True,
        "meta": {"request_id": "r1"},
    }

    var_kw = _script(
        tmp_path,
        "def main(**kwargs):\n"
        "    return {'success': True, 'meta': kwargs.get('_meta')}\n",
    )
    assert run_skill_script(var_kw, {"_meta": {"request_id": "r2"}}) == {
        "success": True,
        "meta": {"request_id": "r2"},
    }
