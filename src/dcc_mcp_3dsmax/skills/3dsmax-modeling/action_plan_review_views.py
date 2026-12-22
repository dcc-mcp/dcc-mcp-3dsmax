"""Deterministic fixed-view review plan and capture validation."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from dcc_mcp_3dsmax._model_state import plan_review_views, validate_review_evidence


def main(
    captures: Optional[List[Dict[str, Any]]] = None,
    views: Optional[List[str]] = None,
    resolution: Optional[List[int]] = None,
) -> Dict[str, Any]:
    """Emit the fixed-view plan, or validate capture metadata against it."""
    try:
        if captures is None:
            result = plan_review_views(views=views, resolution=resolution)
            return {
                "success": True,
                "status": "success",
                "message": "Planned {} review view(s).".format(len(result["plan"])),
                "data": {"result": result},
            }
        result = validate_review_evidence(captures, views=views, resolution=resolution)
    except ValueError as exc:
        return {"success": False, "status": "error", "message": str(exc), "data": {}}
    passed = result["passed"]
    return {
        "success": True,
        "status": "success",
        "message": "All review views passed."
        if passed
        else "{} review view(s) failed.".format(len(result["failures"])),
        "data": {"result": result},
    }
