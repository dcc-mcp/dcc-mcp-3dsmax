"""Export ``dcc-mcp/model-state@1`` from the live 3ds Max scene."""

from __future__ import annotations

from typing import Any, Dict, Optional

from dcc_mcp_3dsmax._model_state import check_model_state
from dcc_mcp_3dsmax._model_state_host import export_model_state
from dcc_mcp_3dsmax.api import get_runtime, with_max


@with_max
def main(
    spec: Optional[Dict[str, Any]] = None,
    max_objects: Optional[int] = None,
) -> Dict[str, Any]:
    """Export normalized modeling state, optionally evaluating a model spec."""
    runtime = get_runtime()
    if runtime is None:
        return {"success": False, "status": "error", "message": "pymxs runtime is not available", "data": {}}
    try:
        state = export_model_state(runtime, **({"max_objects": max_objects} if max_objects is not None else {}))
        data: Dict[str, Any] = {"model_state": state}
        verdict = None
        if spec is not None:
            verdict = check_model_state(state, spec)
            data["verdict"] = verdict
    except ValueError as exc:
        return {"success": False, "status": "error", "message": str(exc), "data": {}}
    status = "success" if verdict is None or verdict["status"] != "fail" else "error"
    message = (
        "Exported dcc-mcp/model-state@1"
        if verdict is None
        else "Exported dcc-mcp/model-state@1; spec verdict {}".format(verdict["status"])
    )
    return {"success": status == "success", "status": status, "message": message, "data": data}
