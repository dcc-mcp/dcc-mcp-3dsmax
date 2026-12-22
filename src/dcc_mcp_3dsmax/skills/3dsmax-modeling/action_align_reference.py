"""Bounded reference alignment and deterministic reference-fit verification."""

from __future__ import annotations

from typing import Any, Dict

from dcc_mcp_3dsmax._model_state import evaluate_reference_fit


def main(
    reference: Dict[str, Any],
    candidate: Dict[str, Any],
    max_translation: float = 5.0,
    max_rotation_degrees: float = 15.0,
    max_scale_delta: float = 0.05,
    grid: Any = None,
    position_tolerance: float = 1e-3,
    color_tolerance: float = 1e-3,
    silhouette_iou_min: float = 0.9,
    hash_distance_max: int = 8,
) -> Dict[str, Any]:
    """Evaluate reference fit strictly inside bounded pose deltas."""
    if not isinstance(reference, dict) or not isinstance(candidate, dict):
        return {
            "success": False,
            "status": "error",
            "message": "reference and candidate must be JSON objects",
            "data": {},
        }
    try:
        if grid is None:
            result = evaluate_reference_fit(
                reference,
                candidate,
                max_translation=max_translation,
                max_rotation_degrees=max_rotation_degrees,
                max_scale_delta=max_scale_delta,
                position_tolerance=position_tolerance,
                color_tolerance=color_tolerance,
                silhouette_iou_min=silhouette_iou_min,
                hash_distance_max=hash_distance_max,
            )
        else:
            result = evaluate_reference_fit(
                reference,
                candidate,
                max_translation=max_translation,
                max_rotation_degrees=max_rotation_degrees,
                max_scale_delta=max_scale_delta,
                grid=grid,
                position_tolerance=position_tolerance,
                color_tolerance=color_tolerance,
                silhouette_iou_min=silhouette_iou_min,
                hash_distance_max=hash_distance_max,
            )
    except ValueError as exc:
        return {"success": False, "status": "error", "message": str(exc), "data": {}}
    status = result["status"]
    return {
        "success": status != "fail",
        "status": "success" if status != "fail" else "error",
        "message": "Reference fit verdict: {}".format(status),
        "data": {"alignment": result},
    }
