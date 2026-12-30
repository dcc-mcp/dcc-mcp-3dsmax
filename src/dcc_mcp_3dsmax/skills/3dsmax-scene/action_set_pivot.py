"""Set pivot positions for 3ds Max nodes with postcondition readback."""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence

from dcc_mcp_3dsmax._scene_utils import (
    coerce_vector3,
    matrix_rows,
    node_identity,
    point3_to_list,
    resolve_node_objects,
    vector_equal,
)
from dcc_mcp_3dsmax.api import get_runtime, with_max

SPACES = ("world", "local")
ALIGN_MODES = ("center", "bottom_center", "top_center", "min", "max", "origin")
DEFAULT_TOLERANCE = 1e-4


def _validate_tolerance(value: Any) -> float:
    if isinstance(value, bool):
        raise ValueError("tolerance must be a positive number")
    try:
        tol = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError("tolerance must be a positive number") from exc
    if not math.isfinite(tol) or tol <= 0.0:
        raise ValueError("tolerance must be a finite positive number")
    return tol


def _validate_vector(value: Any, name: str) -> Optional[List[float]]:
    if value is None:
        return None
    vec = coerce_vector3(value, name)
    if vec is not None and not all(math.isfinite(component) for component in vec):
        raise ValueError("{} values must be finite numbers".format(name))
    return vec


def _compute_aligned_pivot(node: Any, align: str) -> Optional[List[float]]:
    if align == "origin":
        return [0.0, 0.0, 0.0]
    bmin = point3_to_list(getattr(node, "min", None))
    bmax = point3_to_list(getattr(node, "max", None))
    if bmin is None or bmax is None:
        return None
    cx = (bmin[0] + bmax[0]) * 0.5
    cy = (bmin[1] + bmax[1]) * 0.5
    cz = (bmin[2] + bmax[2]) * 0.5
    if align == "center":
        return [cx, cy, cz]
    if align == "bottom_center":
        return [cx, cy, bmin[2]]
    if align == "top_center":
        return [cx, cy, bmax[2]]
    if align == "min":
        return list(bmin)
    return list(bmax)


def _local_to_world(rows: List[List[float]], vec: Sequence[float], *, include_translation: bool) -> List[float]:
    rx = rows[0][0] * vec[0] + rows[1][0] * vec[1] + rows[2][0] * vec[2]
    ry = rows[0][1] * vec[0] + rows[1][1] * vec[1] + rows[2][1] * vec[2]
    rz = rows[0][2] * vec[0] + rows[1][2] * vec[1] + rows[2][2] * vec[2]
    if include_translation:
        return [rx + rows[3][0], ry + rows[3][1], rz + rows[3][2]]
    return [rx, ry, rz]


def _max_error(left: Optional[Sequence[float]], right: Sequence[float]) -> Optional[float]:
    if left is None or len(left) != 3:
        return None
    return max(abs(left[0] - right[0]), abs(left[1] - right[1]), abs(left[2] - right[2]))


def _dedupe_nodes(nodes: Sequence[Any]) -> List[Any]:
    seen = set()
    unique: List[Any] = []
    for node in nodes:
        identity = node_identity(node)
        object_id = identity.get("object_id")
        if object_id is not None:
            key: Any = ("handle", object_id)
        else:
            key = ("name", identity.get("node_name"), id(node))
        if key in seen:
            continue
        seen.add(key)
        unique.append(node)
    return unique


@with_max
def main(
    node_name: Optional[str] = None,
    node_names: Optional[Sequence[str]] = None,
    handles: Optional[Sequence[int]] = None,
    position: Any = None,
    space: str = "world",
    relative: bool = False,
    align: Optional[str] = None,
    tolerance: float = DEFAULT_TOLERANCE,
) -> Dict[str, Any]:
    """Set pivot position for one or more nodes and verify by readback.

    Accepts either an explicit ``position`` vector (``[x, y, z]`` or
    ``{"x": ..., "y": ..., "z": ...}``) or a bounding-box / origin ``align``
    mode. With ``relative=True``, ``position`` is applied as an offset from the
    current pivot in the chosen ``space``. Every write is read back from
    ``node.pivot`` and reported in ``data.postcondition``.
    """
    normalized_space = str(space or "world").strip().lower()
    if normalized_space not in SPACES:
        return {
            "success": False,
            "message": "Unsupported pivot space",
            "data": {"space": space, "supported": list(SPACES)},
        }

    normalized_align: Optional[str] = None
    if align is not None:
        normalized_align = str(align).strip().lower()
        if normalized_align not in ALIGN_MODES:
            return {
                "success": False,
                "message": "Unsupported pivot align mode",
                "data": {"align": align, "supported": list(ALIGN_MODES)},
            }

    try:
        tol = _validate_tolerance(tolerance)
        pos_values = _validate_vector(position, "position")
    except ValueError as exc:
        return {"success": False, "message": str(exc), "data": {}}

    if pos_values is None and normalized_align is None:
        return {
            "success": False,
            "message": "Either position or align is required",
            "data": {},
        }
    if pos_values is not None and normalized_align is not None:
        return {
            "success": False,
            "message": "position and align are mutually exclusive",
            "data": {},
        }
    if normalized_align is not None and relative:
        return {
            "success": False,
            "message": "align cannot be combined with relative=true",
            "data": {},
        }

    merged_names: List[str] = []
    if node_name is not None:
        raw_name = str(node_name)
        if not raw_name.strip():
            return {"success": False, "message": "node_name must be a non-empty string", "data": {}}
        merged_names.append(raw_name)
    if node_names is not None:
        for item in node_names:
            raw_name = str(item)
            if not raw_name.strip():
                return {"success": False, "message": "node_names entries must be non-empty strings", "data": {}}
            merged_names.append(raw_name)

    rt = get_runtime()
    resolved = resolve_node_objects(rt, node_names=merged_names or None, handles=handles)
    if not resolved.get("success"):
        return {"success": False, "message": resolved["message"], "data": resolved}

    updated: List[Dict[str, Any]] = []
    checks: List[Dict[str, Any]] = []
    for node in _dedupe_nodes(resolved["objects"]):
        identity = node_identity(node)
        before_pivot = point3_to_list(getattr(node, "pivot", None))
        if before_pivot is None:
            return {
                "success": False,
                "message": "Node pivot is not readable",
                "data": {
                    "node": identity,
                    "nodes": updated,
                    "postcondition": {"verified": False, "tolerance": tol, "checks": checks},
                },
            }

        if normalized_align is not None:
            target = _compute_aligned_pivot(node, normalized_align)
            if target is None:
                return {
                    "success": False,
                    "message": "Node bounding box is not readable for pivot alignment",
                    "data": {
                        "node": identity,
                        "align": normalized_align,
                        "nodes": updated,
                        "postcondition": {"verified": False, "tolerance": tol, "checks": checks},
                    },
                }
        elif normalized_space == "world":
            assert pos_values is not None
            if relative:
                target = [
                    before_pivot[0] + pos_values[0],
                    before_pivot[1] + pos_values[1],
                    before_pivot[2] + pos_values[2],
                ]
            else:
                target = list(pos_values)
        else:
            assert pos_values is not None
            rows = matrix_rows(getattr(node, "transform", None))
            if rows is None:
                return {
                    "success": False,
                    "message": "Node transform matrix is not readable for local pivot space",
                    "data": {
                        "node": identity,
                        "nodes": updated,
                        "postcondition": {"verified": False, "tolerance": tol, "checks": checks},
                    },
                }
            if relative:
                delta = _local_to_world(rows, pos_values, include_translation=False)
                target = [
                    before_pivot[0] + delta[0],
                    before_pivot[1] + delta[1],
                    before_pivot[2] + delta[2],
                ]
            else:
                target = _local_to_world(rows, pos_values, include_translation=True)

        try:
            written = rt.Point3(float(target[0]), float(target[1]), float(target[2]))
            node.pivot = written
        except Exception as exc:  # noqa: BLE001
            return {
                "success": False,
                "message": "3ds Max rejected the pivot value",
                "data": {
                    "node": identity,
                    "requested_pivot": target,
                    "error": "{}: {}".format(type(exc).__name__, exc),
                    "nodes": updated,
                    "postcondition": {"verified": False, "tolerance": tol, "checks": checks},
                },
            }

        after_pivot = point3_to_list(getattr(node, "pivot", None))
        expected = point3_to_list(written)
        if expected is None:
            expected = target
        err = _max_error(after_pivot, expected)
        verified = after_pivot is not None and vector_equal(after_pivot, expected, tolerance=tol)
        check = {
            "node": identity,
            "expected_pivot": expected,
            "actual_pivot": after_pivot,
            "max_error": err,
            "verified": verified,
        }
        checks.append(check)

        if not verified:
            return {
                "success": False,
                "message": (
                    "Pivot could not be read back" if after_pivot is None else "Pivot write did not take effect"
                ),
                "data": {
                    "node": identity,
                    "before_pivot": before_pivot,
                    "requested_pivot": target,
                    "readback_pivot": after_pivot,
                    "max_error": err,
                    "nodes": updated,
                    "postcondition": {"verified": False, "tolerance": tol, "checks": checks},
                },
            }

        updated.append(
            {
                "node": identity,
                "before_pivot": before_pivot,
                "requested_pivot": target,
                "after_pivot": after_pivot,
                "max_error": err,
                "verified": True,
            }
        )

    return {
        "success": True,
        "message": "Set pivot for {} node(s)".format(len(updated)),
        "data": {
            "space": normalized_space,
            "relative": bool(relative),
            "align": normalized_align,
            "count": len(updated),
            "nodes": updated,
            "postcondition": {
                "verified": True,
                "tolerance": tol,
                "checks": checks,
            },
        },
    }
