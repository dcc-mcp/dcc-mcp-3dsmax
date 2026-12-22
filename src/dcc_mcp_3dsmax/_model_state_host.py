"""3ds Max host readback for ``dcc-mcp/model-state@1`` and modifier verification.

Every capability the host does not expose is reported as ``unknown`` through
the state export's ``partial`` / ``unavailable`` contract rather than being
defaulted to zero or a clean boolean. Host access goes through the passed
``runtime`` so a pymxs double can substitute a fake in offline tests.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

from dcc_mcp_3dsmax._model_state import (
    MAX_OBJECTS,
    MAX_VERTICES,
    MODEL_CHECK_NAMES,
    SCHEMA_NAME,
    SCHEMA_VERSION,
    build_accepted_modifier_probe,
    validate_model_state_export,
)
from dcc_mcp_3dsmax._scene_query import scene_nodes
from dcc_mcp_3dsmax._scene_utils import json_safe
from dcc_mcp_3dsmax.api import get_runtime, with_max

# Readback method candidates, in preference order, for capabilities whose MAXScript
# name varies by 3ds Max version.
_NUM_VERTS = ("getNumVerts", "numVerts")
_NUM_FACES = ("getNumFaces", "numFaces")
_NUM_MAPS = ("getNumMaps", "numMaps", "numMapChannels")
_MAP_VERTS = ("getNumMapVerts",)
_EDGE_USE_COUNT = ("getEdgeUseCount",)
_FACE_EDGES = ("getFaceEdges",)
_POLY_FACE_EDGES = ("getFaceEdges", "getFaceEdge")
_EDGE_FACES = ("getEdgeFaces", "getEdgeFace")


def _call(owner: Any, names: Sequence[str], args: Tuple[Any, ...]) -> Tuple[bool, Any]:
    """Call the first ``owner.<name>(*args)`` that works, or report failure."""
    for name in names:
        function = getattr(owner, name, None)
        if not callable(function):
            continue
        try:
            return True, function(*args)
        except Exception:  # noqa: BLE001 - try the next API spelling.
            continue
    return False, None


def _int_value(value: Any) -> Optional[int]:
    if isinstance(value, bool) or value is None:
        return None
    try:
        result = int(value)
    except (TypeError, ValueError):
        return None
    return result if result >= 0 else None


def _number_list(value: Any) -> Optional[List[float]]:
    if isinstance(value, (str, bytes)) or not hasattr(value, "__iter__"):
        return None
    try:
        items = list(value)
    except TypeError:
        return None
    if len(items) != 3:
        return None
    result: List[float] = []
    for item in items:
        if isinstance(item, bool):
            return None
        try:
            number = float(item)
        except (TypeError, ValueError):
            return None
        if not math.isfinite(number):
            return None
        result.append(number)
    return result


def _point3_list(value: Any) -> Optional[List[float]]:
    # 3ds Max Quat also exposes .x/.y/.z plus .w; those are Euler components
    # only after explicit conversion via asEulerAngles().
    if hasattr(value, "w"):
        return None
    if hasattr(value, "x") and hasattr(value, "y") and hasattr(value, "z"):
        try:
            return _number_list([value.x, value.y, value.z])
        except TypeError:
            return None
    return _number_list(value)


def _node_name(node: Any) -> str:
    return str(getattr(node, "name", "") or "")


def _node_handle(node: Any) -> Optional[int]:
    return _int_value(getattr(node, "handle", None))


def _euler_from_rotation(runtime: Any, rotation: Any) -> Optional[List[float]]:
    """Convert a quaternion or Euler-like rotation into XYZ degrees."""
    if rotation is None:
        return None
    if hasattr(rotation, "w"):
        # 3ds Max node.rotation is a Quat whose x/y/z are not Euler degrees.
        quat_to_euler = getattr(runtime, "quatToEuler", None)
        if callable(quat_to_euler):
            try:
                converted = quat_to_euler(rotation)
                if hasattr(converted, "w"):
                    return None
                return _point3_list(converted)
            except Exception:  # noqa: BLE001 - try other conversion helpers.
                pass
        as_euler = getattr(rotation, "asEulerAngles", None)
        if callable(as_euler):
            try:
                return _point3_list(as_euler())
            except Exception:  # noqa: BLE001 - try other candidates.
                pass
        return None
    return _point3_list(rotation)


def _read_euler(runtime: Any, node: Any) -> Tuple[bool, Optional[List[float]]]:
    """Read XYZ Euler rotation in degrees, or report that it is unavailable."""
    values = _euler_from_rotation(runtime, getattr(node, "rotation", None))
    if values is not None:
        return True, values
    for name in ("rotationEuler", "euler", "rotation_xyz"):
        values = _euler_from_rotation(runtime, getattr(node, name, None))
        if values is not None:
            return True, values
    getter = getattr(runtime, "getProperty", None)
    if callable(getter):
        for name in ("rotation", "rotationEuler"):
            try:
                values = _euler_from_rotation(runtime, getter(node, name))
                if values is not None:
                    return True, values
            except Exception:  # noqa: BLE001
                continue
    return False, None


def _read_transform(runtime: Any, node: Any) -> Dict[str, Any]:
    transform: Dict[str, Any] = {}
    for key in ("position", "scale"):
        values = _point3_list(getattr(node, key, None))
        if values is not None:
            transform[key] = values
    found, euler = _read_euler(runtime, node)
    if found and euler is not None:
        transform["rotation_degrees"] = euler
    return transform


def _read_bounds(runtime: Any, node: Any) -> Optional[Dict[str, List[float]]]:
    getter = getattr(runtime, "nodeGetBoundingBox", None)
    if not callable(getter):
        return None
    try:
        matrix_factory = getattr(runtime, "Matrix3", None)
        matrix = matrix_factory(1) if callable(matrix_factory) else None
        corners = getter(node, matrix) if matrix is not None else getter(node)
        low, high = corners[0], corners[1]
        minimum, maximum = _point3_list(low), _point3_list(high)
        if minimum is None or maximum is None:
            return None
        if any(maximum[i] < minimum[i] for i in range(3)):
            return None
        return {"min": minimum, "max": maximum}
    except Exception:  # noqa: BLE001 - bounds are optional evidence.
        return None


def _read_uv_sets(runtime: Any, node: Any) -> Optional[int]:
    poly_op = getattr(runtime, "polyOp", None)
    if poly_op is not None:
        ok, value = _call(poly_op, _NUM_MAPS, (node,))
        if ok:
            count = _int_value(value)
            if count is not None:
                return count
    mesh_op = getattr(runtime, "meshOp", None)
    if mesh_op is not None:
        ok, value = _call(mesh_op, _NUM_MAPS, (node,))
        if ok:
            count = _int_value(value)
            if count is not None:
                return count
    for attr in ("numMaps", "uv_channels", "mapChannels"):
        value = getattr(node, attr, None)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return max(0, int(value))
        if isinstance(value, (dict, list, tuple)):
            return len(value)
    return None


def _read_vertex_count(runtime: Any, node: Any) -> Optional[int]:
    poly_op = getattr(runtime, "polyOp", None)
    if poly_op is not None:
        ok, value = _call(poly_op, _NUM_VERTS, (node,))
        if ok:
            count = _int_value(value)
            if count is not None:
                return count
    mesh_op = getattr(runtime, "meshOp", None)
    if mesh_op is not None:
        ok, value = _call(mesh_op, _NUM_VERTS, (node,))
        if ok:
            count = _int_value(value)
            if count is not None:
                return count
    for attr in ("numVerts", "vertex_count", "vertices"):
        value = getattr(node, attr, None)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return max(0, int(value))
        if hasattr(value, "__len__"):
            try:
                return len(value)
            except TypeError:
                continue
    return None


def _edge_use_counts(runtime: Any, node: Any, edge_count: int) -> Optional[List[int]]:
    """Return one face-use count per edge, or ``None`` when unreadable."""
    poly_op = getattr(runtime, "polyOp", None)
    if poly_op is None:
        return None
    for args in ((node,), (node, 1, edge_count)):
        ok, value = _call(poly_op, _EDGE_USE_COUNT, args)
        if not ok:
            continue
        if isinstance(value, dict):
            counts = [_int_value(item) for item in value.values()]
            if counts and all(item is not None for item in counts):
                return [int(item) for item in counts]
            continue
        try:
            entries = list(value)
        except TypeError:
            continue
        degrees = [
            _int_value(entry) if _int_value(entry) is not None else (len(entry) if hasattr(entry, "__len__") else None)
            for entry in entries
        ]
        if degrees and len(degrees) == edge_count and all(degree is not None for degree in degrees):
            return [int(degree) for degree in degrees]
    # 3ds Max exposes ``polyOp.getEdgeFaces <node> <edge_index>`` per edge.
    get_edge_faces = getattr(poly_op, "getEdgeFaces", None)
    if callable(get_edge_faces):
        degrees: List[int] = []
        for edge_index in range(1, edge_count + 1):
            try:
                faces = get_edge_faces(node, edge_index)
            except Exception:  # noqa: BLE001 - positional form may be unsupported.
                degrees = []
                break
            degree = _int_value(faces)
            if degree is None:
                try:
                    degree = len(faces)
                except TypeError:
                    degrees = []
                    break
            degrees.append(degree)
        if len(degrees) == edge_count:
            return degrees
    return None


def _read_non_manifold(runtime: Any, node: Any) -> Optional[bool]:
    """Return True/False for mesh manifoldness, or ``None`` when unproven."""
    poly_op = getattr(runtime, "polyOp", None)
    if poly_op is None:
        return None
    ok, edge_count = _call(poly_op, ("getNumEdges", "numEdges"), (node,))
    count = _int_value(edge_count) if ok else None
    if count is None or count < 0:
        return None
    if count > MAX_VERTICES:
        return None
    if count == 0:
        return False
    uses = _edge_use_counts(runtime, node, count)
    if uses is not None and len(uses) == count:
        return any(degree != 2 for degree in uses)

    # Derive edge usage from per-face edge indices: every edge on a closed
    # manifold surface is referenced by exactly two faces.
    face_edges = _call(poly_op, _POLY_FACE_EDGES, (node,))
    if face_edges[0]:
        try:
            faces = list(face_edges[1])
        except TypeError:
            faces = []
        usage: Dict[int, int] = {}
        valid = True
        for face in faces:
            try:
                indices = list(face)
            except TypeError:
                valid = False
                break
            for index in indices:
                number = _int_value(index)
                if number is None:
                    valid = False
                    break
                usage[number] = usage.get(number, 0) + 1
            if not valid:
                break
        if valid and len(usage) == count:
            return any(degree != 2 for degree in usage.values())
    return None


def _read_material(node: Any) -> Tuple[bool, Optional[str], Optional[str]]:
    """Return ``(known, material_name, reason)`` for one node."""
    try:
        material = getattr(node, "material", None)
    except Exception as exc:  # noqa: BLE001
        return False, None, "material could not be read: {}".format(exc)
    if material is None:
        return True, None, None
    name = getattr(material, "name", None)
    if isinstance(name, str) and name:
        return True, name, None
    if isinstance(material, str) and material:
        return True, material, None
    return False, None, "material has no readable name"


def _is_geometry_node(node: Any, runtime: Any) -> bool:
    """Return whether *node* contributes geometry facts to the state export."""
    base = getattr(node, "baseObject", None)
    class_name = type(base).__name__ if base is not None else type(node).__name__
    tokens = (class_name + " " + type(node).__name__).lower()
    if any(word in tokens for word in ("camera", "light", "dummy", "pointhelper", "helper")):
        return False
    poly_op = getattr(runtime, "polyOp", None)
    mesh_op = getattr(runtime, "meshOp", None)
    if poly_op is not None:
        ok, value = _call(poly_op, _NUM_VERTS, (node,))
        if ok and _int_value(value) is not None:
            return True
    if mesh_op is not None:
        ok, value = _call(mesh_op, _NUM_VERTS, (node,))
        if ok and _int_value(value) is not None:
            return True
    for attr in ("numVerts", "vertex_count", "vertices"):
        value = getattr(node, attr, None)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return True
        if hasattr(value, "__len__"):
            return True
    return False


def _hierarchy_paths(node: Any, names: set) -> Tuple[bool, str]:
    """Build ancestor paths, reporting when traversal had to stop early."""
    segments: List[str] = []
    current = node
    seen = set()
    complete = False
    for _ in range(MAX_OBJECTS):
        name = _node_name(current)
        if not name:
            return False, ""
        segments.append(name)
        parent = getattr(current, "parent", None)
        if parent is None:
            complete = True
            break
        key = id(parent)
        if key in seen:
            # A cycle means the ancestor chain cannot be represented completely.
            return False, ""
        seen.add(key)
        if _node_name(parent) not in names:
            complete = True
            break
        current = parent
    if not complete:
        return False, ""
    return True, "/".join(reversed(segments))


def export_model_state(runtime: Any, *, max_objects: int = MAX_OBJECTS) -> Dict[str, Any]:
    """Export the live scene as a ``dcc-mcp/model-state@1`` payload.

    Each of the six canonical checks is marked ``unavailable`` whenever the
    host cannot supply the underlying evidence, and ``partial`` is True in
    that case. The export never claims a check it could not read.
    """
    try:
        nodes = scene_nodes(runtime)
    except Exception as exc:  # noqa: BLE001 - a failed enumeration is not an empty scene.
        return {
            "schema_name": SCHEMA_NAME,
            "schema_version": SCHEMA_VERSION,
            "partial": True,
            "unavailable": list(MODEL_CHECK_NAMES),
            "parts": [],
            "hierarchy": [],
            "meshes": [],
            "objects": [],
            "errors": {"scene_nodes": str(exc)},
        }
    truncated = len(nodes) > max_objects
    if truncated:
        nodes = nodes[:max_objects]

    parts: List[str] = []
    hierarchy: List[str] = []
    meshes: List[Dict[str, Any]] = []
    objects: List[Dict[str, Any]] = []
    errors: Dict[str, str] = {}
    missing: set = set()

    hierarchy_readable = True
    materials_readable = True
    uv_readable = True
    manifold_readable = True
    euler_readable = True

    names = set(_node_name(node) for node in nodes if _node_name(node))
    for node in nodes:
        name = _node_name(node)
        if not name:
            hierarchy_readable = False
            continue
        parts.append(name)
        complete_path, path = _hierarchy_paths(node, names)
        if complete_path and path:
            hierarchy.append(path)
        else:
            hierarchy_readable = False

        transform = _read_transform(runtime, node)
        obj: Dict[str, Any] = {"name": name, "transform": transform}
        found, euler = _read_euler(runtime, node)
        if found and euler is not None:
            obj["euler"] = euler
        else:
            euler_readable = False
        bounds = _read_bounds(runtime, node)
        if bounds is not None:
            obj["bounds"] = bounds
        objects.append(obj)

        if not _is_geometry_node(node, runtime):
            if _read_vertex_count(runtime, node) is None:
                uv_readable = False
                manifold_readable = False
                materials_readable = False
            continue

        uv_sets = _read_uv_sets(runtime, node)
        if uv_sets is None:
            uv_readable = False
        vertex_count = _read_vertex_count(runtime, node)
        if vertex_count is None:
            manifold_readable = False
        material_known, material_name, material_reason = _read_material(node)
        if not material_known:
            materials_readable = False
            errors.setdefault("materials", "{}: {}".format(name, material_reason))
        is_non_manifold = None
        manifold_proof_available = vertex_count is not None and vertex_count <= MAX_VERTICES
        if manifold_proof_available:
            is_non_manifold = _read_non_manifold(runtime, node)
        if is_non_manifold is None:
            manifold_readable = False

        mesh_entry: Dict[str, Any] = {
            "name": name,
            "uv_sets": uv_sets if uv_sets is not None else 0,
            "vertex_count": vertex_count if vertex_count is not None else 0,
            "material": material_name if material_known else None,
            # Core's model-state@1 schema requires a boolean; unproven
            # manifoldness is declared unavailable and must not read as clean.
            "is_non_manifold": True if is_non_manifold is None else bool(is_non_manifold),
        }
        if bounds is not None:
            mesh_entry["bounds"] = bounds
        meshes.append(mesh_entry)

    unavailable: List[str] = []
    if not parts:
        missing.add("parts")
    if not hierarchy_readable:
        missing.add("hierarchy")
    if not materials_readable:
        missing.add("materials")
    if not uv_readable:
        missing.add("uv_coverage")
    if not manifold_readable:
        missing.add("non_manifold")
    if not euler_readable or not objects:
        missing.add("euler")
    unavailable = [check for check in MODEL_CHECK_NAMES if check in missing]

    payload: Dict[str, Any] = {
        "schema_name": SCHEMA_NAME,
        "schema_version": SCHEMA_VERSION,
        "partial": bool(unavailable) or truncated,
        "unavailable": unavailable,
        "parts": parts,
        "hierarchy": hierarchy,
        "meshes": meshes,
        "objects": objects,
    }
    if errors:
        payload["errors"] = errors
    validate_model_state_export(payload)
    from dcc_mcp_core.verification.schemas import validate_state_export

    validate_state_export(payload, SCHEMA_NAME)
    return payload


def _read_modifier_properties(runtime: Any, modifier: Any, names: Sequence[str]) -> Tuple[Dict[str, Any], List[str]]:
    """Read back named modifier properties, returning values and unreadable names."""
    found: Dict[str, Any] = {}
    missing: List[str] = []
    getter = getattr(runtime, "getProperty", None)
    for name in names:
        candidates = [name, str.capitalize(name)]
        value = None
        read = False
        for candidate in candidates:
            try:
                value = getattr(modifier, candidate)
                read = True
                break
            except Exception:  # noqa: BLE001 - try the capitalized spelling.
                continue
        if not read and callable(getter):
            for candidate in candidates:
                try:
                    value = getter(modifier, candidate)
                    read = True
                    break
                except Exception:  # noqa: BLE001
                    continue
        if read:
            found[name] = json_safe(value)
        else:
            missing.append(name)
    return found, missing


def _host_modifier_class_name(runtime: Any, modifier_class: str) -> str:
    """Resolve a requested modifier class through the host's class lookup."""
    target = str(modifier_class)
    lookup = getattr(runtime, "getClass", None)
    if callable(lookup):
        try:
            resolved = lookup(target)
            name = getattr(resolved, "className", None) or getattr(resolved, "name", None)
            if isinstance(name, str) and name:
                return name.lower()
        except Exception:  # noqa: BLE001 - fall back to the requested spelling.
            pass
    return target.lower()


@with_max
def verify_modifier_write(
    node_name: str,
    modifier_class: str,
    properties: Dict[str, Any],
    *,
    rejected_parameters: Optional[Sequence[Dict[str, Any]]] = None,
    verify_geometry: bool = True,
) -> Dict[str, Any]:
    """Read back one native modifier's parameters and geometry bound.

    Returns a ``pass`` / ``unknown`` / ``fail`` probe. A partial host, a
    missing modifier, or missing geometry readback is ``unknown`` rather than
    ``pass``; rejected parameters are always returned in the payload.
    """
    runtime = get_runtime()
    if runtime is None:
        raise RuntimeError("pymxs runtime is not available")
    node = runtime.getNodeByName(str(node_name)) if callable(getattr(runtime, "getNodeByName", None)) else None
    requested = {"modifier_class": modifier_class, "properties": dict(properties or {})}
    if node is None:
        return build_accepted_modifier_probe(requested, {}, rejected_parameters or [], geometry_verified=None)
    modifiers = list(getattr(node, "modifiers", []) or [])
    expected_class = _host_modifier_class_name(runtime, modifier_class)
    modifier = None
    for entry in modifiers:
        actual_class = type(entry).__name__.lower()
        if actual_class == expected_class or actual_class == modifier_class.lower():
            modifier = entry
            break
    if modifier is None:
        return build_accepted_modifier_probe(requested, {}, rejected_parameters or [], geometry_verified=None)
    readback_props, missing = _read_modifier_properties(runtime, modifier, list(properties or {}))
    geometry_verified: Optional[bool] = None
    if verify_geometry:
        bounds = _read_bounds(runtime, node)
        geometry_verified = bounds is not None and all(math.isfinite(value) for value in bounds["min"] + bounds["max"])
    probe = build_accepted_modifier_probe(
        requested,
        {"modifier_class": type(modifier).__name__, "properties": readback_props},
        rejected_parameters or [],
        geometry_verified=geometry_verified,
    )
    if missing:
        probe["unverified_parameters"] = sorted(set(probe["unverified_parameters"]) | set(missing))
        if probe["status"] == "pass":
            probe["status"] = "unknown"
            probe["passed"] = False
    probe["node_name"] = str(node_name)
    return probe
