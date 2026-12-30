"""Array 3ds Max nodes linearly or radially as instances, copies, or references."""

from __future__ import annotations

import contextlib
import math
from typing import Any, Dict, Iterator, List, Optional, Sequence, Tuple

from dcc_mcp_3dsmax._scene_utils import (
    coerce_vector3,
    euler_degrees_to_list,
    iter_scene_nodes,
    node_identity,
    point3_to_list,
    quat_to_list,
    resolve_node_objects,
    vector_equal,
)
from dcc_mcp_3dsmax._undo_utils import undo_step
from dcc_mcp_3dsmax.api import get_runtime, with_max

ARRAY_MODES = ("linear", "radial")
CLONE_MODES = ("instance", "copy", "reference")
AXES = {
    "x": (1.0, 0.0, 0.0),
    "y": (0.0, 1.0, 0.0),
    "z": (0.0, 0.0, 1.0),
}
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


def _validate_count(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("count must be an integer >= 1")
    if value < 1:
        raise ValueError("count must be >= 1")
    return value


def _validate_angle(value: Any) -> float:
    if isinstance(value, bool):
        raise ValueError("total_angle must be a finite number")
    try:
        angle = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError("total_angle must be a finite number") from exc
    if not math.isfinite(angle):
        raise ValueError("total_angle must be a finite number")
    return angle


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


def _rotate_point_around_axis(
    point: Sequence[float],
    center: Sequence[float],
    axis_vec: Tuple[float, float, float],
    angle_deg: float,
) -> List[float]:
    """Rotate ``point`` around ``axis_vec`` passing through ``center`` by ``angle_deg``."""
    theta = math.radians(angle_deg)
    cos_t = math.cos(theta)
    sin_t = math.sin(theta)
    vx = point[0] - center[0]
    vy = point[1] - center[1]
    vz = point[2] - center[2]
    kx, ky, kz = axis_vec
    cx = ky * vz - kz * vy
    cy = kz * vx - kx * vz
    cz = kx * vy - ky * vx
    dot = kx * vx + ky * vy + kz * vz
    factor = dot * (1.0 - cos_t)
    return [
        center[0] + vx * cos_t + cx * sin_t + kx * factor,
        center[1] + vy * cos_t + cy * sin_t + ky * factor,
        center[2] + vz * cos_t + cz * sin_t + kz * factor,
    ]


def _axis_angle_quat(axis_vec: Tuple[float, float, float], angle_deg: float) -> List[float]:
    half = math.radians(angle_deg) * 0.5
    sin_h = math.sin(half)
    return [
        axis_vec[0] * sin_h,
        axis_vec[1] * sin_h,
        axis_vec[2] * sin_h,
        math.cos(half),
    ]


def _quat_multiply(left: Sequence[float], right: Sequence[float]) -> List[float]:
    ax, ay, az, aw = left
    bx, by, bz, bw = right
    return [
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
        aw * bw - ax * bx - ay * by - az * bz,
    ]


def _quat_max_error(actual: Optional[Sequence[float]], expected: Sequence[float]) -> Optional[float]:
    if actual is None or len(actual) != 4:
        return None
    direct = max(abs(actual[i] - expected[i]) for i in range(4))
    negated = max(abs(actual[i] + expected[i]) for i in range(4))
    return min(direct, negated)


def _max_error(left: Optional[Sequence[float]], right: Sequence[float]) -> Optional[float]:
    if left is None or len(left) != 3:
        return None
    return max(abs(left[0] - right[0]), abs(left[1] - right[1]), abs(left[2] - right[2]))


def _unique_name(base_name: str, suffix: str, index: int, used_names: set) -> str:
    prefix = "{}{}_{}".format(base_name, suffix, index) if suffix else "{}_{}".format(base_name, index)
    if prefix not in used_names:
        used_names.add(prefix)
        return prefix
    collision = 1
    while True:
        candidate = "{}_{}".format(prefix, collision)
        if candidate not in used_names:
            used_names.add(candidate)
            return candidate
        collision += 1


def _serialize_rotation(value: Any) -> Optional[List[float]]:
    quat = quat_to_list(value)
    if quat is not None:
        return quat
    return euler_degrees_to_list(value)


def _radial_step_angle(total_angle: float, count: int) -> float:
    if count <= 1:
        return 0.0
    if math.isclose(abs(total_angle), 360.0, rel_tol=0.0, abs_tol=1e-6):
        return total_angle / float(count)
    return total_angle / float(count - 1)


@contextlib.contextmanager
def _undo_scope(rt: Any, label: str) -> Iterator[Dict[str, Any]]:
    """Run array mutations inside a native 3ds Max undo scope when available."""
    undo_factory = None
    try:
        import pymxs

        candidate = getattr(pymxs, "undo", None)
        if callable(candidate):
            undo_factory = candidate
    except Exception:  # noqa: BLE001 - fall back to theHold if pymxs.undo is unavailable.
        undo_factory = None

    if undo_factory is not None:
        with undo_factory(True, label):
            yield {"engaged": True, "mechanism": "pymxs.undo", "reason": ""}
        return

    with undo_step(rt, label) as hold_state:
        yield {
            "engaged": bool(hold_state.get("engaged")),
            "mechanism": "theHold" if hold_state.get("engaged") else "none",
            "reason": str(hold_state.get("reason") or ""),
        }


@with_max
def main(
    node_name: Optional[str] = None,
    node_names: Optional[Sequence[str]] = None,
    handles: Optional[Sequence[int]] = None,
    count: int = 2,
    mode: str = "linear",
    clone_mode: str = "instance",
    offset: Any = None,
    center: Any = None,
    axis: str = "z",
    total_angle: float = 360.0,
    name_suffix: str = "_array",
    tolerance: float = DEFAULT_TOLERANCE,
) -> Dict[str, Any]:
    """Create a linear or radial array of cloned nodes with readback checks.

    ``count`` is the total number of items per source node, including the
    source itself (so ``count - 1`` new nodes are created). In ``linear`` mode,
    each item ``i`` is offset by ``i * offset`` from the source position. In
    ``radial`` mode, items are distributed around ``center`` and ``axis`` over
    ``total_angle`` degrees (full 360-degree arrays step by ``total_angle /
    count`` so the first and last items do not overlap; partial arcs step by
    ``total_angle / (count - 1)``).
    """
    normalized_mode = str(mode or "linear").strip().lower()
    if normalized_mode not in ARRAY_MODES:
        return {
            "success": False,
            "message": "Unsupported array mode",
            "data": {"mode": mode, "supported": list(ARRAY_MODES)},
        }

    normalized_clone_mode = str(clone_mode or "instance").strip().lower()
    if normalized_clone_mode not in CLONE_MODES:
        return {
            "success": False,
            "message": "Unsupported clone_mode",
            "data": {"clone_mode": clone_mode, "supported": list(CLONE_MODES)},
        }

    normalized_axis = str(axis or "z").strip().lower()
    if normalized_axis not in AXES:
        return {
            "success": False,
            "message": "Unsupported rotation axis",
            "data": {"axis": axis, "supported": list(AXES)},
        }

    try:
        array_count = _validate_count(count)
        tol = _validate_tolerance(tolerance)
        angle_sweep = _validate_angle(total_angle)
        offset_vec = _validate_vector(offset, "offset")
        center_vec = _validate_vector(center, "center")
    except ValueError as exc:
        return {"success": False, "message": str(exc), "data": {}}

    if normalized_mode == "linear" and offset_vec is None:
        return {
            "success": False,
            "message": "offset is required for linear array mode",
            "data": {"mode": normalized_mode},
        }
    if normalized_mode == "radial" and center_vec is None:
        center_vec = [0.0, 0.0, 0.0]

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

    source_nodes = _dedupe_nodes(resolved["objects"])
    factory = getattr(rt, normalized_clone_mode, None)
    if array_count > 1 and not callable(factory):
        return {
            "success": False,
            "message": "3ds Max runtime does not expose this clone_mode",
            "data": {"clone_mode": normalized_clone_mode},
        }

    used_names = {str(getattr(node, "name", "")) for node in iter_scene_nodes(rt)}
    suffix = "" if name_suffix is None else str(name_suffix)
    step_angle = _radial_step_angle(angle_sweep, array_count)
    axis_vec = AXES[normalized_axis]

    items: List[Dict[str, Any]] = []
    created_records: List[Dict[str, Any]] = []
    checks: List[Dict[str, Any]] = []
    warnings: List[str] = []

    def _created_names() -> List[str]:
        return [entry["node"]["node_name"] for entry in created_records]

    def _failure_payload(
        message: str,
        *,
        node_info: Dict[str, Any],
        extra: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "node": node_info,
            "created_count": len(created_records),
            "created_nodes": _created_names(),
            "items": items,
            "postcondition": {"verified": False, "tolerance": tol, "checks": checks},
        }
        if extra:
            payload.update(extra)
        if warnings:
            payload["warnings"] = warnings
        return {"success": False, "message": message, "data": payload}

    with _undo_scope(rt, "Array instances") as undo_state:
        if array_count > 1 and not undo_state["engaged"]:
            warnings.append(
                "Undo recording was not engaged ({}); clones may not be grouped into a single undo entry".format(
                    undo_state["reason"] or "unavailable"
                )
            )

        for node in source_nodes:
            source_identity = node_identity(node)
            source_pos = point3_to_list(getattr(node, "pos", None))
            if source_pos is None:
                return _failure_payload("Source node position is not readable", node_info=source_identity)

            source_rot_raw = getattr(node, "rotation", None)
            source_quat = quat_to_list(source_rot_raw)
            source_euler = None if source_quat is not None else euler_degrees_to_list(source_rot_raw)
            source_rot_serialized = _serialize_rotation(source_rot_raw)

            items.append(
                {
                    "source": source_identity,
                    "node": source_identity,
                    "index": 0,
                    "is_source": True,
                    "position": source_pos,
                    "rotation": source_rot_serialized,
                    "angle_deg": 0.0,
                    "shares_geometry": True,
                }
            )

            for index in range(1, array_count):
                try:
                    new_node = factory(node)
                except Exception as exc:  # noqa: BLE001
                    return _failure_payload(
                        "3ds Max could not clone the source node",
                        node_info=source_identity,
                        extra={
                            "index": index,
                            "clone_mode": normalized_clone_mode,
                            "error": "{}: {}".format(type(exc).__name__, exc),
                        },
                    )

                new_identity = node_identity(new_node)
                if new_identity.get("object_id") is not None and new_identity.get("object_id") == source_identity.get(
                    "object_id"
                ):
                    return _failure_payload(
                        "Clone did not create a new node",
                        node_info=source_identity,
                        extra={"index": index, "clone_mode": normalized_clone_mode},
                    )

                created_record: Dict[str, Any] = {
                    "source": source_identity,
                    "node": new_identity,
                    "index": index,
                }
                created_records.append(created_record)

                target_name = _unique_name(str(getattr(node, "name", "node")), suffix, index, used_names)
                try:
                    new_node.name = target_name
                except Exception as exc:  # noqa: BLE001
                    new_identity = node_identity(new_node)
                    created_record["node"] = new_identity
                    return _failure_payload(
                        "Array clone was created but could not be named",
                        node_info=source_identity,
                        extra={
                            "clone": new_identity,
                            "index": index,
                            "target_name": target_name,
                            "error": "{}: {}".format(type(exc).__name__, exc),
                        },
                    )
                new_identity = node_identity(new_node)
                created_record["node"] = new_identity
                readback_name = str(getattr(new_node, "name", ""))
                if readback_name != target_name:
                    return _failure_payload(
                        "Array clone name did not take effect",
                        node_info=source_identity,
                        extra={
                            "clone": new_identity,
                            "index": index,
                            "target_name": target_name,
                            "readback_name": readback_name,
                        },
                    )

                source_base = getattr(node, "baseObject", None)
                clone_base = getattr(new_node, "baseObject", None)
                shared = source_base is not None and clone_base is not None and source_base == clone_base
                if normalized_clone_mode == "copy" and shared:
                    return _failure_payload(
                        "Copy clone shares the source geometry",
                        node_info=source_identity,
                        extra={"clone": new_identity, "clone_mode": normalized_clone_mode},
                    )
                if normalized_clone_mode == "instance" and not shared:
                    return _failure_payload(
                        "Instance clone does not share the source geometry",
                        node_info=source_identity,
                        extra={"clone": new_identity, "clone_mode": normalized_clone_mode},
                    )
                if normalized_clone_mode == "reference":
                    predicate = getattr(rt, "areNodesInstances", None)
                    if callable(predicate):
                        try:
                            if bool(predicate(node, new_node)):
                                return _failure_payload(
                                    "Reference clone was reported as an instance",
                                    node_info=source_identity,
                                    extra={"clone": new_identity, "clone_mode": normalized_clone_mode},
                                )
                        except Exception:  # noqa: BLE001
                            warnings.append(
                                "Could not confirm reference semantics for {}".format(new_identity.get("node_name"))
                            )
                    else:
                        warnings.append(
                            "Runtime does not expose areNodesInstances; reference semantics for {} are unverified".format(
                                new_identity.get("node_name")
                            )
                        )

                angle_deg = 0.0
                expected_rot: Optional[List[float]] = None
                rot_kind: Optional[str] = None
                rot_verified: Optional[bool] = None
                rot_error: Optional[float] = None
                if normalized_mode == "linear":
                    assert offset_vec is not None
                    target_pos = [
                        source_pos[0] + offset_vec[0] * index,
                        source_pos[1] + offset_vec[1] * index,
                        source_pos[2] + offset_vec[2] * index,
                    ]
                else:
                    assert center_vec is not None
                    angle_deg = step_angle * index
                    target_pos = _rotate_point_around_axis(source_pos, center_vec, axis_vec, angle_deg)
                    if source_quat is not None and callable(getattr(rt, "Quat", None)):
                        target_quat = _quat_multiply(_axis_angle_quat(axis_vec, angle_deg), source_quat)
                        try:
                            written_rot = rt.Quat(
                                float(target_quat[0]),
                                float(target_quat[1]),
                                float(target_quat[2]),
                                float(target_quat[3]),
                            )
                            new_node.rotation = written_rot
                        except Exception as exc:  # noqa: BLE001
                            return _failure_payload(
                                "3ds Max rejected the radial clone rotation",
                                node_info=new_identity,
                                extra={
                                    "clone": new_identity,
                                    "index": index,
                                    "requested_rotation": target_quat,
                                    "error": "{}: {}".format(type(exc).__name__, exc),
                                },
                            )
                        rot_kind = "quat"
                        expected_rot = quat_to_list(written_rot) or target_quat
                    elif source_euler is not None and callable(getattr(rt, "EulerAngles", None)):
                        target_euler = list(source_euler)
                        axis_idx = {"x": 0, "y": 1, "z": 2}[normalized_axis]
                        target_euler[axis_idx] = target_euler[axis_idx] + angle_deg
                        try:
                            written_rot = rt.EulerAngles(
                                float(target_euler[0]),
                                float(target_euler[1]),
                                float(target_euler[2]),
                            )
                            new_node.rotation = written_rot
                        except Exception as exc:  # noqa: BLE001
                            return _failure_payload(
                                "3ds Max rejected the radial clone rotation",
                                node_info=new_identity,
                                extra={
                                    "clone": new_identity,
                                    "index": index,
                                    "requested_rotation": target_euler,
                                    "error": "{}: {}".format(type(exc).__name__, exc),
                                },
                            )
                        rot_kind = "euler"
                        expected_rot = euler_degrees_to_list(written_rot) or target_euler
                    else:
                        warnings.append(
                            "Rotation readback/write unavailable for {}; only position was verified".format(
                                new_identity.get("node_name")
                            )
                        )

                try:
                    written_pos = rt.Point3(float(target_pos[0]), float(target_pos[1]), float(target_pos[2]))
                    new_node.pos = written_pos
                except Exception as exc:  # noqa: BLE001
                    return _failure_payload(
                        "3ds Max rejected the array clone position",
                        node_info=new_identity,
                        extra={
                            "clone": new_identity,
                            "index": index,
                            "requested_position": target_pos,
                            "error": "{}: {}".format(type(exc).__name__, exc),
                        },
                    )

                after_pos = point3_to_list(getattr(new_node, "pos", None))
                expected_pos = point3_to_list(written_pos)
                if expected_pos is None:
                    expected_pos = target_pos
                pos_error = _max_error(after_pos, expected_pos)
                pos_verified = after_pos is not None and vector_equal(after_pos, expected_pos, tolerance=tol)

                final_rot_raw = getattr(new_node, "rotation", None)
                if rot_kind == "quat" and expected_rot is not None:
                    actual_rot_cmp = quat_to_list(final_rot_raw)
                    rot_error = _quat_max_error(actual_rot_cmp, expected_rot)
                    rot_verified = rot_error is not None and rot_error <= tol
                    after_rot = actual_rot_cmp if actual_rot_cmp is not None else _serialize_rotation(final_rot_raw)
                elif rot_kind == "euler" and expected_rot is not None:
                    actual_rot_cmp = euler_degrees_to_list(final_rot_raw)
                    rot_error = _max_error(actual_rot_cmp, expected_rot)
                    rot_verified = rot_error is not None and rot_error <= tol
                    after_rot = actual_rot_cmp if actual_rot_cmp is not None else _serialize_rotation(final_rot_raw)
                else:
                    after_rot = _serialize_rotation(final_rot_raw)

                item_verified = pos_verified and (rot_verified is not False)
                check = {
                    "node": new_identity,
                    "index": index,
                    "expected_position": expected_pos,
                    "actual_position": after_pos,
                    "position_max_error": pos_error,
                    "position_verified": pos_verified,
                    "expected_rotation": expected_rot,
                    "actual_rotation": after_rot,
                    "rotation_max_error": rot_error,
                    "rotation_verified": rot_verified,
                    "shares_geometry": bool(shared),
                    "verified": item_verified,
                }
                checks.append(check)

                if not item_verified:
                    message = (
                        "Array clone position could not be read back"
                        if after_pos is None
                        else (
                            "Array clone position write did not take effect"
                            if not pos_verified
                            else "Array clone rotation write did not take effect"
                        )
                    )
                    return _failure_payload(
                        message,
                        node_info=new_identity,
                        extra={
                            "clone": new_identity,
                            "index": index,
                            "requested_position": target_pos,
                            "readback_position": after_pos,
                            "expected_rotation": expected_rot,
                            "readback_rotation": after_rot,
                        },
                    )

                entry = {
                    "source": source_identity,
                    "node": new_identity,
                    "index": index,
                    "is_source": False,
                    "position": after_pos,
                    "rotation": after_rot,
                    "angle_deg": angle_deg,
                    "shares_geometry": bool(shared),
                }
                items.append(entry)

    data: Dict[str, Any] = {
        "mode": normalized_mode,
        "clone_mode": normalized_clone_mode,
        "count": array_count,
        "source_count": len(source_nodes),
        "created_count": len(created_records),
        "created_nodes": _created_names(),
        "items": items,
        "postcondition": {
            "verified": True,
            "tolerance": tol,
            "checks": checks,
        },
    }
    if warnings:
        data["warnings"] = warnings
    return {
        "success": True,
        "message": "Arrayed {} node(s) in {} mode ({} clone(s) created)".format(
            len(source_nodes), normalized_mode, len(created_records)
        ),
        "data": data,
    }
