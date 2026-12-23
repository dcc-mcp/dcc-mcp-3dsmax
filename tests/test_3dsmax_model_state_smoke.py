"""Minimal 3ds Max smoke case for dcc-mcp/model-state@1 adoption.

Marked ``integration`` so the offline suite stays host-free. Run against a
live 3ds Max session with the adapter installed to confirm native readback.
"""

from __future__ import annotations

import pytest

from dcc_mcp_3dsmax._model_state import check_model_state
from dcc_mcp_3dsmax._model_state_host import export_model_state
from dcc_mcp_3dsmax.api import get_runtime


@pytest.mark.integration
def test_live_scene_exports_model_state_and_verifies_a_native_primitive():
    """Create a bounded native box, export state, and verify the spec."""
    rt = get_runtime()
    if rt is None:
        pytest.skip("requires a live 3ds Max pymxs runtime")

    box = rt.Box(width=40.0, height=40.0, length=40.0, name="smoke_state_box")
    try:
        state = export_model_state(rt)
        assert state["schema_name"] == "dcc-mcp/model-state"
        assert state["schema_version"] == 1
        assert "smoke_state_box" in state["parts"]
        assert any(entry["name"] == "smoke_state_box" for entry in state["meshes"])
        assert any(entry["name"] == "smoke_state_box" for entry in state["objects"])

        verdict = check_model_state(state, {"checks": ["parts", "hierarchy", "euler"]})
        assert verdict["status"] in ("pass", "unknown")
        assert all(check["status"] != "fail" for check in verdict["checks"])
    finally:
        rt.delete(box)
