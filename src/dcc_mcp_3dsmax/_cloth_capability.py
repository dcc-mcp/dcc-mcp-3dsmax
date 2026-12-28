"""Read-only native 3ds Max Cloth simulation capability probe."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple

from dcc_mcp_3dsmax._mesh_ops import modifier_parameters, modifier_stack_entries
from dcc_mcp_3dsmax._rigging_utils import rig_error, rig_success
from dcc_mcp_3dsmax._scene_utils import json_safe, node_identity

STATUS_UNAVAILABLE = "unavailable"
STATUS_UNSUPPORTED = "unsupported"
STATUS_SUPPORTED = "supported"

# Runtime symbols indicating native Cloth plugin / modifier availability.
_HOST_CLOTH_SYMBOLS: Tuple[str, ...] = ("Cloth", "ClothModifier", "mCloth")

# Exact normalized modifier names/types recognized as native Cloth modifiers.
_CLOTH_TOKENS: Tuple[str, ...] = ("cloth", "clothmodifier", "mcloth")

# Candidate attribute names read strictly without calling mutating methods.
_VERSION_ATTRS: Tuple[str, ...] = ("version", "clothVersion", "pluginVersion", "solverVersion")
_RANGE_START_ATTRS: Tuple[str, ...] = ("simStartFrame", "startFrame", "start_frame", "simStart")
_RANGE_END_ATTRS: Tuple[str, ...] = ("simEndFrame", "endFrame", "end_frame", "simEnd")
_RANGE_ENABLE_END_ATTRS: Tuple[str, ...] = ("enableEndFrame", "enable_end_frame", "useEndFrame")
_CLOTH_NODE_ATTRS: Tuple[str, ...] = ("clothNodes", "cloth_nodes", "clothObjects")
_COLLIDER_NODE_ATTRS: Tuple[str, ...] = (
    "collisionNodes",
    "collision_nodes",
    "colliderNodes",
    "collider_nodes",
    "collisionObjects",
)

# Read-only interface presence probes (attributes/methods are NEVER invoked).
_OPERATION_CANDIDATES: Dict[str, Tuple[str, ...]] = {
    "simulate": ("simulate", "simulateLocal", "simulateLocalDamped", "startSimulation"),
    "bake": ("bake", "createKeys", "bakeSimulation", "bakeToKeys"),
    "reset": ("resetState", "reset", "eraseSimulation", "resetSimulation"),
    "cache": ("getCache", "setCache", "cacheFile", "cache_file", "useCache", "cachePath", "saveCache", "loadCache"),
}


def inspect_cloth_capability(
    runtime: Any,
    nodes: Sequence[Any],
    *,
    property_names: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """Probe native Cloth modifier capability on explicit nodes without mutation.

    Distinguishes strictly between:
    - ``unavailable``: host does not expose a native Cloth class/plugin.
    - ``unsupported``: host exposes Cloth, but the target node's modifier stack
      contains no native Cloth modifier (e.g. plain mesh or pure ``Skin`` rig).
    - ``supported``: target node's actual modifier stack contains a native Cloth
      modifier.

    Never infers solver availability from vertex motion or skin animation, never
    adds/removes/modifies modifiers, and never invokes simulate/bake/reset/cache.
    """
    host_symbols = _probe_host_symbols(runtime)
    host_available = any(host_symbols.values())
    host_version = _read_runtime_version(runtime)

    node_rows: List[Dict[str, Any]] = []
    all_cloth_nodes: Optional[List[Any]] = None
    all_collider_nodes: Optional[List[Any]] = None
    first_sim_range: Optional[Dict[str, Any]] = None
    first_version: Optional[str] = host_version
    top_operations: Dict[str, bool] = {key: False for key in _OPERATION_CANDIDATES}
    top_detected_methods: Dict[str, List[str]] = {key: [] for key in _OPERATION_CANDIDATES}
    top_unreadable: Dict[str, str] = {}

    stack_errors: List[Dict[str, Any]] = []
    for node in nodes:
        row = _inspect_node_cloth(
            runtime,
            node,
            host_available=host_available,
            host_version=host_version,
            property_names=property_names,
        )
        node_rows.append(row)
        if row["modifier_stack_error"]:
            stack_errors.append(
                {
                    "node": row["node"],
                    "error": row["modifier_stack_error"],
                }
            )

        if first_version is None and row["native_version"] is not None:
            first_version = row["native_version"]
        if first_sim_range is None and row["simulation_range"] is not None:
            first_sim_range = row["simulation_range"]

        if row["cloth_nodes"] is not None:
            if all_cloth_nodes is None:
                all_cloth_nodes = []
            for item in row["cloth_nodes"]:
                if item not in all_cloth_nodes:
                    all_cloth_nodes.append(item)

        if row["collider_nodes"] is not None:
            if all_collider_nodes is None:
                all_collider_nodes = []
            for item in row["collider_nodes"]:
                if item not in all_collider_nodes:
                    all_collider_nodes.append(item)

        for op_name, present in row["operations"].items():
            if present:
                top_operations[op_name] = True
        for op_name, methods in row["detected_methods"].items():
            for method in methods:
                if method not in top_detected_methods[op_name]:
                    top_detected_methods[op_name].append(method)

    if stack_errors:
        return rig_error(
            "Failed to read modifier stack while checking native Cloth simulation capability",
            host_available=host_available,
            host_symbols=host_symbols,
            native_version=first_version,
            inferred_from_motion=False,
            stack_errors=stack_errors,
            nodes=node_rows,
            count=len(node_rows),
        )

    supported_count = sum(1 for row in node_rows if row["status"] == STATUS_SUPPORTED)
    if supported_count > 0:
        capability_status = STATUS_SUPPORTED
    elif not host_available:
        capability_status = STATUS_UNAVAILABLE
    else:
        capability_status = STATUS_UNSUPPORTED

    if first_version is None:
        top_unreadable["native_version"] = (
            "Host runtime did not expose a native Cloth version"
            if not host_available
            else "No readable native Cloth version was exposed"
        )
    if first_sim_range is None:
        top_unreadable["simulation_range"] = (
            "Native Cloth solver is unavailable"
            if capability_status == STATUS_UNAVAILABLE
            else (
                "Target node has no native Cloth modifier"
                if capability_status == STATUS_UNSUPPORTED
                else "Cloth modifier did not expose readable simulation range attributes"
            )
        )
    if all_cloth_nodes is None:
        top_unreadable["cloth_nodes"] = _missing_list_reason(capability_status, "cloth nodes")
    if all_collider_nodes is None:
        top_unreadable["collider_nodes"] = _missing_list_reason(capability_status, "collider nodes")

    return rig_success(
        "Checked native Cloth simulation capability ({})".format(capability_status),
        capability_status=capability_status,
        host_available=host_available,
        host_symbols=host_symbols,
        native_version=first_version,
        simulation_range=first_sim_range,
        cloth_nodes=all_cloth_nodes,
        collider_nodes=all_collider_nodes,
        operations=top_operations,
        detected_methods=top_detected_methods,
        unreadable=top_unreadable,
        inferred_from_motion=False,
        nodes=node_rows,
        count=len(node_rows),
    )


def _probe_host_symbols(runtime: Any) -> Dict[str, bool]:
    """Check whether native Cloth classes are exposed on the runtime."""
    symbols: Dict[str, bool] = {}
    for name in _HOST_CLOTH_SYMBOLS:
        try:
            symbols[name] = getattr(runtime, name, None) is not None
        except Exception:  # noqa: BLE001
            symbols[name] = False
    return symbols


def _read_runtime_version(runtime: Any) -> Optional[str]:
    """Read host Cloth plugin version strictly without fabricating defaults."""
    for attr in ("clothVersion", "cloth_version"):
        try:
            value = getattr(runtime, attr, None)
        except Exception:  # noqa: BLE001
            value = None
        if value is not None:
            return str(value)
    return None


def _modifier_native_type(runtime: Any, modifier: Any) -> str:
    """Return the host modifier class name via ``runtime.classOf`` when available."""
    class_of = getattr(runtime, "classOf", None)
    if not callable(class_of):
        return ""
    try:
        return str(class_of(modifier) or "")
    except Exception:  # noqa: BLE001
        return ""


def _is_cloth_modifier(runtime: Any, modifier: Any) -> bool:
    """Return True only when a modifier's native class matches Cloth."""
    native_type = _modifier_native_type(runtime, modifier)
    if native_type:
        return native_type.lower().replace("_", "").replace(" ", "") in _CLOTH_TOKENS
    type_name = type(modifier).__name__.lower().replace("_", "").replace(" ", "")
    return type_name in _CLOTH_TOKENS


def _is_skin_modifier(modifier: Any) -> bool:
    """Return True when a modifier represents Skin."""
    name = str(getattr(modifier, "name", "") or "").lower()
    type_name = type(modifier).__name__.lower()
    return "skin" in name or "skin" in type_name


def _inspect_node_cloth(
    runtime: Any,
    node: Any,
    *,
    host_available: bool,
    host_version: Optional[str],
    property_names: Optional[Sequence[str]],
) -> Dict[str, Any]:
    """Inspect a single node's modifier stack for native Cloth capability."""
    identity = node_identity(node)
    raw_modifiers, stack_error = modifier_stack_entries(node)

    stack_summary: List[Dict[str, Any]] = []
    cloth_entries: List[Tuple[int, Any]] = []
    has_skin = False

    for index, modifier in enumerate(raw_modifiers, start=1):
        native_type = _modifier_native_type(runtime, modifier)
        is_cloth = _is_cloth_modifier(runtime, modifier)
        is_skin = _is_skin_modifier(modifier)
        if is_skin:
            has_skin = True
        if is_cloth:
            cloth_entries.append((index, modifier))
        stack_summary.append(
            {
                "index": index,
                "name": str(getattr(modifier, "name", "") or type(modifier).__name__),
                "type": type(modifier).__name__,
                "native_type": native_type or None,
                "enabled": bool(getattr(modifier, "enabled", True)),
                "is_cloth": is_cloth,
                "is_skin": is_skin,
            }
        )

    cloth_modifier_details = [
        _inspect_cloth_modifier(
            runtime,
            modifier,
            index=index,
            host_version=host_version,
            property_names=property_names,
        )
        for index, modifier in cloth_entries
    ]

    if stack_error:
        status: Optional[str] = "error"
    elif cloth_modifier_details:
        status = STATUS_SUPPORTED
    elif not host_available:
        status = STATUS_UNAVAILABLE
    else:
        status = STATUS_UNSUPPORTED

    node_unreadable: Dict[str, str] = {}
    if stack_error:
        node_unreadable["modifier_stack"] = stack_error

    if stack_error:
        native_version = host_version
        simulation_range = None
        cloth_nodes = None
        collider_nodes = None
        operations = {key: False for key in _OPERATION_CANDIDATES}
        detected_methods = {key: [] for key in _OPERATION_CANDIDATES}
    elif cloth_modifier_details:
        primary = cloth_modifier_details[0]
        native_version = primary["native_version"]
        simulation_range = primary["simulation_range"]
        cloth_nodes = primary["cloth_nodes"]
        collider_nodes = primary["collider_nodes"]
        operations = dict(primary["operations"])
        detected_methods = {k: list(v) for k, v in primary["detected_methods"].items()}
        for key, reason in primary["unreadable"].items():
            node_unreadable[key] = reason
    else:
        native_version = host_version
        simulation_range = None
        cloth_nodes = None
        collider_nodes = None
        operations = {key: False for key in _OPERATION_CANDIDATES}
        detected_methods = {key: [] for key in _OPERATION_CANDIDATES}
        if native_version is None:
            node_unreadable["native_version"] = _missing_list_reason(status, "native Cloth version")
        node_unreadable["simulation_range"] = _missing_list_reason(status, "simulation range")
        node_unreadable["cloth_nodes"] = _missing_list_reason(status, "cloth nodes")
        node_unreadable["collider_nodes"] = _missing_list_reason(status, "collider nodes")

    return {
        "node": identity,
        "status": status,
        "has_cloth_modifier": bool(cloth_modifier_details),
        "has_skin_modifier": has_skin,
        "inferred_from_motion": False,
        "modifier_stack": stack_summary,
        "modifier_stack_error": stack_error,
        "cloth_modifiers": cloth_modifier_details,
        "native_version": native_version,
        "simulation_range": simulation_range,
        "cloth_nodes": cloth_nodes,
        "collider_nodes": collider_nodes,
        "operations": operations,
        "detected_methods": detected_methods,
        "unreadable": node_unreadable,
    }


def _inspect_cloth_modifier(
    runtime: Any,
    modifier: Any,
    *,
    index: int,
    host_version: Optional[str],
    property_names: Optional[Sequence[str]],
) -> Dict[str, Any]:
    """Read metadata from one native Cloth modifier without mutating or executing it."""
    unreadable: Dict[str, str] = {}

    native_version = _read_first_scalar(modifier, _VERSION_ATTRS) or host_version
    if native_version is None:
        unreadable["native_version"] = "Cloth modifier did not expose a readable version attribute"

    sim_range, range_reason = _read_simulation_range(modifier)
    if range_reason:
        unreadable["simulation_range"] = range_reason

    cloth_nodes, cloth_reason = _read_node_reference_list(modifier, _CLOTH_NODE_ATTRS, label="cloth nodes")
    if cloth_nodes is None and cloth_reason:
        unreadable["cloth_nodes"] = cloth_reason

    collider_nodes, collider_reason = _read_node_reference_list(modifier, _COLLIDER_NODE_ATTRS, label="collider nodes")
    if collider_nodes is None and collider_reason:
        unreadable["collider_nodes"] = collider_reason

    operations, detected_methods = _probe_operations(modifier)
    parameters, param_unreadable, parameter_error, truncated = modifier_parameters(runtime, modifier, property_names)

    result: Dict[str, Any] = {
        "index": index,
        "name": str(getattr(modifier, "name", "") or type(modifier).__name__),
        "type": type(modifier).__name__,
        "enabled": bool(getattr(modifier, "enabled", True)),
        "native_version": native_version,
        "simulation_range": sim_range,
        "cloth_nodes": cloth_nodes,
        "collider_nodes": collider_nodes,
        "operations": operations,
        "detected_methods": detected_methods,
        "parameters": parameters,
        "unreadable": unreadable,
    }
    if param_unreadable:
        result["parameter_unreadable"] = param_unreadable
    if parameter_error:
        result["parameter_error"] = parameter_error
    if truncated:
        result["parameters_truncated"] = True
    return result


def _read_first_scalar(obj: Any, attrs: Sequence[str]) -> Optional[str]:
    for attr in attrs:
        try:
            value = getattr(obj, attr, None)
        except Exception:  # noqa: BLE001
            continue
        if value is not None and not callable(value):
            return str(json_safe(value))
    return None


def _read_simulation_range(modifier: Any) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    start = None
    end = None
    end_enabled: Optional[bool] = None
    for attr in _RANGE_START_ATTRS:
        try:
            value = getattr(modifier, attr, None)
        except Exception:  # noqa: BLE001
            continue
        if value is not None and not callable(value):
            start = json_safe(value)
            break
    for attr in _RANGE_END_ATTRS:
        try:
            value = getattr(modifier, attr, None)
        except Exception:  # noqa: BLE001
            continue
        if value is not None and not callable(value):
            end = json_safe(value)
            break
    for attr in _RANGE_ENABLE_END_ATTRS:
        try:
            value = getattr(modifier, attr, None)
        except Exception:  # noqa: BLE001
            continue
        if value is not None and not callable(value):
            end_enabled = bool(value)
            break
    if start is None and end is None:
        return None, "Cloth modifier did not expose readable simulation start/end attributes"
    reasons: List[str] = []
    if start is None:
        reasons.append("simulation start frame is unreadable")
    if end is None:
        reasons.append("simulation end frame is unreadable")
    if end_enabled is None:
        reasons.append("simulation enableEndFrame flag is unreadable")
    return {"start": start, "end": end, "end_enabled": end_enabled}, ("; ".join(reasons) if reasons else None)


def _read_node_reference_list(
    modifier: Any, attrs: Sequence[str], *, label: str
) -> Tuple[Optional[List[Any]], Optional[str]]:
    for attr in attrs:
        try:
            raw = getattr(modifier, attr)
        except AttributeError:
            continue
        except Exception as exc:  # noqa: BLE001
            return None, "Could not read {} via '{}': {}".format(label, attr, exc)

        if raw is None:
            continue
        if callable(raw):
            # Never invoke unknown methods blindly on live host objects.
            continue
        try:
            items = list(raw)
        except Exception as exc:  # noqa: BLE001
            return None, "Could not iterate {} via '{}': {}".format(label, attr, exc)

        serialized: List[Any] = []
        for item in items:
            if isinstance(item, (str, int, float)):
                serialized.append(item)
            else:
                identity = node_identity(item)
                serialized.append(identity if identity.get("node_name") else json_safe(item))
        return serialized, None
    return None, "Cloth modifier did not expose a readable {} attribute".format(label)


def _probe_operations(modifier: Any) -> Tuple[Dict[str, bool], Dict[str, List[str]]]:
    """Read-only check for presence of simulate / bake / reset / cache interfaces."""
    operations: Dict[str, bool] = {}
    detected: Dict[str, List[str]] = {}
    for op_name, candidates in _OPERATION_CANDIDATES.items():
        found: List[str] = []
        for attr in candidates:
            try:
                value = getattr(modifier, attr, None)
            except Exception:  # noqa: BLE001
                continue
            if value is not None:
                found.append(attr)
        operations[op_name] = bool(found)
        detected[op_name] = found
    return operations, detected


def _missing_list_reason(status: str, label: str) -> str:
    if status == STATUS_UNAVAILABLE:
        return "Native Cloth solver is unavailable; {} not readable".format(label)
    if status == STATUS_UNSUPPORTED:
        return "Target node has no native Cloth modifier; {} not applicable".format(label)
    return "Cloth modifier did not expose readable {}".format(label)
