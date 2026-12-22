"""Validate a ``dcc-mcp/model-state@1`` export or live scene against a spec."""

from __future__ import annotations

from typing import Any, Dict, Optional

from dcc_mcp_3dsmax._model_state import check_model_state
from dcc_mcp_3dsmax._model_state_host import export_model_state
from dcc_mcp_3dsmax.api import get_runtime, with_max


@with_max
def main(
    spec: Dict[str, Any],
    model_state: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Run the six canonical modeling checks on a state export or live scene."""
    if not isinstance(spec, dict):
        return {"success": False, "status": "error", "message": "spec must be a JSON object", "data": {}}
    if model_state is None:
        runtime = get_runtime()
        if runtime is None:
            return {"success": False, "status": "error", "message": "pymxs runtime is not available", "data": {}}
        model_state = export_model_state(runtime)
    try:
        verdict = check_model_state(model_state, spec)
    except ValueError as exc:
        return {"success": False, "status": "error", "message": str(exc), "data": {}}
    return {
        "success": verdict["status"] != "fail",
        "status": "success" if verdict["status"] != "fail" else "error",
        "message": "Modeling state verdict: {}".format(verdict["status"]),
        "data": {"result": verdict, "model_state": model_state},
    }
