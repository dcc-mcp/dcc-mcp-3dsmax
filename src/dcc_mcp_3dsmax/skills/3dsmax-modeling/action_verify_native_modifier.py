"""Verify a native modifier write on a node with a strict readback."""

from __future__ import annotations

from typing import Any, Dict, Optional

from dcc_mcp_3dsmax._model_state_host import verify_modifier_write


def main(
    node_name: str,
    modifier_class: str,
    properties: Optional[Dict[str, Any]] = None,
    rejected_parameters: Optional[list] = None,
    verify_geometry: bool = True,
) -> Dict[str, Any]:
    """Verify modifier parameters and geometry, keeping rejected parameters visible."""
    if not isinstance(node_name, str) or not node_name.strip():
        return {"success": False, "status": "error", "message": "node_name is required", "data": {}}
    if not isinstance(modifier_class, str) or not modifier_class.strip():
        return {"success": False, "status": "error", "message": "modifier_class is required", "data": {}}
    if properties is not None and not isinstance(properties, dict):
        return {"success": False, "status": "error", "message": "properties must be a JSON object", "data": {}}
    probe = verify_modifier_write(
        node_name.strip(),
        modifier_class.strip(),
        properties or {},
        rejected_parameters=rejected_parameters or [],
        verify_geometry=verify_geometry,
    )
    return {
        "success": probe["status"] != "fail",
        "status": "success" if probe["status"] != "fail" else "error",
        "message": "Native modifier verdict: {}".format(probe["status"]),
        "data": {"probe": probe},
    }
