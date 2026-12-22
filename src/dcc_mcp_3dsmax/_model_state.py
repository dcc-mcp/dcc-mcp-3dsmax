"""Bounded ``dcc-mcp/model-state@1`` export and modeling verification helpers.

The core verification contract publishes ``dcc-mcp/model-state@1`` and consumes
it in ``validate_scene_vs_spec``, but the adapter owns the host readback: what
3ds Max can actually report, and what must be declared ``unavailable`` instead
of guessed. This module keeps the pure, host-free logic (validation, view
planning, reference-fit scoring, verdict rollup) separate from the pymxs
readback in :mod:`dcc_mcp_3dsmax._model_state_host`.

All functions are pure Python and Python 3.7 compatible: no third-party
imports, no compiled extensions, and no ``pymxs`` dependency.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

SCHEMA_NAME = "dcc-mcp/model-state"
SCHEMA_VERSION = 1
SPEC_SCHEMA_NAME = "dcc-mcp/model-spec"

MODEL_CHECK_NAMES = ("parts", "hierarchy", "materials", "uv_coverage", "non_manifold", "euler")
REVIEW_VIEWS = ("front", "side", "top", "three_quarter")
REVIEW_VIEW_TO_MAX = {
    "front": "front",
    "side": "left",
    "top": "top",
    "three_quarter": "perspective",
}
DEFAULT_REVIEW_RESOLUTION = (1920, 1080)
MAX_RESOLUTION = 4096
MAX_OBJECTS = 512
MAX_VERTICES = 200000

# Bounds for a bounded reference-alignment search around the requested pose.
DEFAULT_MAX_TRANSLATION = 5.0
DEFAULT_MAX_ROTATION_DEGREES = 15.0
DEFAULT_MAX_SCALE_DELTA = 0.05
DEFAULT_SAMPLE_GRID = (8, 8)

_VERDICT_RANK = {"pass": 0, "unknown": 1, "fail": 2}


def _finite_float(value: Any, name: str) -> float:
    if isinstance(value, bool) or value is None:
        raise ValueError("{} must be a finite number".format(name))
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError("{} must be a finite number".format(name)) from exc
    if not math.isfinite(number):
        raise ValueError("{} must be a finite number".format(name))
    return number


def _positive_int(value: Any, name: str, maximum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= maximum:
        raise ValueError("{} must be an integer between 1 and {}".format(name, maximum))
    return value


def _unique_names(values: Any, name: str, maximum: int) -> List[str]:
    if isinstance(values, (str, bytes)) or not isinstance(values, Sequence):
        raise ValueError("{} must be an array of strings".format(name))
    if len(values) > maximum:
        raise ValueError("{} must contain at most {} entries".format(name, maximum))
    result: List[str] = []
    seen = set()
    for value in values:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("{} entries must be non-empty strings".format(name))
        text = value.strip()
        if text not in seen:
            seen.add(text)
            result.append(text)
    return result


def validate_spec(spec: Any) -> Dict[str, Any]:
    """Validate and normalize a ``dcc-mcp/model-spec@1`` document.

    Unlike the core's internal ``validate_spec_document`` this also checks
    ``schema_name`` / ``schema_version`` when present and enforces explicit
    bounds so a malformed spec cannot silently widen a verification.
    """
    if not isinstance(spec, Mapping):
        raise ValueError("spec must be a JSON object")
    if "schema_name" in spec and spec["schema_name"] != SPEC_SCHEMA_NAME:
        raise ValueError("spec.schema_name must be {}".format(SPEC_SCHEMA_NAME))
    if "schema_version" in spec and spec["schema_version"] != 1:
        raise ValueError("spec.schema_version must be 1")
    allowed = {
        "schema_name",
        "schema_version",
        "checks",
        "required_parts",
        "required_hierarchy",
        "required_materials",
        "min_uv_coverage",
        "allow_non_manifold",
        "euler_max_abs_degrees",
    }
    unknown = sorted(set(spec).difference(allowed))
    if unknown:
        raise ValueError("spec contains unsupported keys: {}".format(", ".join(unknown)))
    checks = _unique_names(spec.get("checks"), "spec.checks", len(MODEL_CHECK_NAMES))
    if not checks or any(check not in MODEL_CHECK_NAMES for check in checks):
        raise ValueError("spec.checks must contain supported model checks")
    normalized: Dict[str, Any] = {"checks": checks}
    for key in ("required_parts", "required_hierarchy", "required_materials"):
        if key in spec:
            normalized[key] = _unique_names(spec[key], "spec.{}".format(key), MAX_OBJECTS)
    if "min_uv_coverage" in spec:
        value = _finite_float(spec["min_uv_coverage"], "spec.min_uv_coverage")
        if not 0.0 <= value <= 1.0:
            raise ValueError("spec.min_uv_coverage must be between 0 and 1")
        normalized["min_uv_coverage"] = value
    if "allow_non_manifold" in spec:
        if not isinstance(spec["allow_non_manifold"], bool):
            raise ValueError("spec.allow_non_manifold must be a boolean")
        normalized["allow_non_manifold"] = spec["allow_non_manifold"]
    if "euler_max_abs_degrees" in spec:
        value = _finite_float(spec["euler_max_abs_degrees"], "spec.euler_max_abs_degrees")
        if value < 0.0:
            raise ValueError("spec.euler_max_abs_degrees must be non-negative")
        normalized["euler_max_abs_degrees"] = value
    return normalized


def validate_model_state_export(payload: Any) -> None:
    """Structurally validate a ``dcc-mcp/model-state@1`` payload offline.

    Mirrors ``dcc_mcp_core.verification.schemas.validate_state_export`` so the
    adapter enforces the schema even when an older Core is installed. Extra
    properties are allowed by the published schema.
    """
    if not isinstance(payload, Mapping):
        raise ValueError("model state must be a JSON object")
    if payload.get("schema_name") != SCHEMA_NAME or payload.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("model state must declare {schema_name: dcc-mcp/model-state, schema_version: 1}")
    if not isinstance(payload.get("partial"), bool):
        raise ValueError("model state partial must be a boolean")
    unavailable = payload.get("unavailable")
    if not isinstance(unavailable, list) or any(not isinstance(name, str) for name in unavailable):
        raise ValueError("model state unavailable must be an array of strings")
    if any(name not in MODEL_CHECK_NAMES for name in unavailable) or len(unavailable) != len(set(unavailable)):
        raise ValueError("model state unavailable contains unsupported or duplicate checks")
    for key in ("parts", "hierarchy"):
        values = payload.get(key)
        if not isinstance(values, list) or any(not isinstance(item, str) or not item for item in values):
            raise ValueError("model state {} must be an array of non-empty strings".format(key))
    meshes = payload.get("meshes")
    if not isinstance(meshes, list):
        raise ValueError("model state meshes must be an array")
    for mesh in meshes:
        if not isinstance(mesh, Mapping):
            raise ValueError("model state meshes entries must be objects")
        if not isinstance(mesh.get("name"), str) or not mesh["name"]:
            raise ValueError("mesh name must be a non-empty string")
        for key in ("uv_sets", "vertex_count"):
            value = mesh.get(key)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError("mesh {} must be a non-negative integer".format(key))
        if mesh.get("material") is not None and not isinstance(mesh.get("material"), str):
            raise ValueError("mesh material must be a string or null")
        if "is_non_manifold" in mesh and not isinstance(mesh["is_non_manifold"], bool):
            raise ValueError("mesh is_non_manifold must be a boolean")
        if "bounds" in mesh:
            bounds = mesh["bounds"]
            if not isinstance(bounds, Mapping):
                raise ValueError("mesh bounds must be an object")
            for key in ("min", "max"):
                triple = bounds.get(key)
                if (
                    not isinstance(triple, list)
                    or len(triple) != 3
                    or any(isinstance(item, bool) or not isinstance(item, (int, float)) for item in triple)
                ):
                    raise ValueError("mesh bounds.{} must contain three numbers".format(key))
    objects = payload.get("objects")
    if not isinstance(objects, list):
        raise ValueError("model state objects must be an array")
    for obj in objects:
        if not isinstance(obj, Mapping):
            raise ValueError("model state objects entries must be objects")
        if not isinstance(obj.get("name"), str) or not obj["name"]:
            raise ValueError("object name must be a non-empty string")
        if not isinstance(obj.get("transform"), Mapping):
            raise ValueError("object transform must be an object")
        if "euler" in obj:
            euler = obj["euler"]
            if (
                not isinstance(euler, list)
                or len(euler) != 3
                or any(isinstance(item, bool) or not isinstance(item, (int, float)) for item in euler)
            ):
                raise ValueError("object euler must contain three numbers")


_CONCRETE_FAILURE_MESSAGES: Dict[str, frozenset] = {
    "parts": frozenset(("missing required part",)),
    "hierarchy": frozenset(("missing hierarchy path",)),
    "materials": frozenset(("mesh has no material", "mesh material not in required_materials")),
    "uv_coverage": frozenset(("UV coverage below minimum",)),
    "non_manifold": frozenset(("mesh is non-manifold",)),
    "euler": frozenset(("object euler exceeds bounds",)),
}


def _proven_partial_failures(
    state: Mapping[str, Any],
    spec: Mapping[str, Any],
    partial: bool,
    unavailable: set,
) -> List[Tuple[str, str, Dict[str, Any]]]:
    """Collect violations that retained evidence proves even on a partial export."""
    proven: List[Tuple[str, str, Dict[str, Any]]] = []
    if not partial and "euler" not in unavailable:
        return proven
    maximum = float(spec.get("euler_max_abs_degrees", 360.0))
    for obj in state.get("objects") or []:
        if "euler" not in obj or not isinstance(obj["euler"], (list, tuple)) or len(obj["euler"]) != 3:
            continue
        try:
            values = _triple(obj["euler"], "object euler")
        except ValueError:
            continue
        if any(abs(value) > maximum for value in values):
            proven.append(
                (
                    "euler",
                    "object euler exceeds bounds",
                    {"object": obj["name"], "euler": values, "max_abs_degrees": maximum},
                )
            )
    return proven


def check_model_state(state: Mapping[str, Any], spec: Mapping[str, Any]) -> Dict[str, Any]:
    """Run the requested modeling checks against a state export.

    A declared ``unavailable`` check or ``partial`` state yields ``unknown``
    for that check; a concrete failure yields ``fail`` even when other checks
    are unknown. The aggregate is ``fail`` > ``unknown`` > ``pass``, so a
    partial host can never report a full pass.
    """
    validate_model_state_export(state)
    normalized_spec = validate_spec(spec)
    unavailable = set(state.get("unavailable") or [])
    partial = bool(state.get("partial", False))
    checks: List[Dict[str, Any]] = []
    failures: List[Dict[str, Any]] = []
    for name in MODEL_CHECK_NAMES:
        if name not in normalized_spec["checks"]:
            continue
        if partial or name in unavailable:
            checks.append(
                {
                    "check": name,
                    "status": "unknown",
                    "passed": False,
                    "reason": "partial modeling state export" if partial else "check unavailable",
                }
            )
            continue
        # Even a partial export can retain evidence that proves a concrete
        # failure; never let an ``unknown`` check erase a proven violation.
        check_failures = _run_check(state, normalized_spec, name)
        proven = [item for item in check_failures if item["message"] in _CONCRETE_FAILURE_MESSAGES[name]]
        missing_euler = bool(name == "euler" and any(
            item["message"] == "object euler unavailable" for item in check_failures
        ))
        status = "fail" if proven else "unknown" if missing_euler else "pass"
        checks.append({"check": name, "status": status, "passed": status == "pass"})
        failures.extend(proven)
    for name, message, detail in _proven_partial_failures(state, normalized_spec, partial, unavailable):
        if name not in normalized_spec["checks"]:
            continue
        failures.append({"check": name, "message": message, "detail": detail})
        for check in checks:
            if check["check"] == name:
                check["status"] = "fail"
                check.pop("reason", None)
    status = "fail" if failures else "unknown" if any(check["status"] == "unknown" for check in checks) else "pass"
    return {"status": status, "passed": status == "pass", "checks": checks, "failures": failures}


def _run_check(state: Mapping[str, Any], spec: Mapping[str, Any], name: str) -> List[Dict[str, Any]]:
    failures: List[Dict[str, Any]] = []
    if name == "parts":
        present = set(state.get("parts") or [])
        for part in spec.get("required_parts", []):
            if part not in present:
                failures.append({"check": "parts", "message": "missing required part", "detail": {"part": part}})
    elif name == "hierarchy":
        present = set(state.get("hierarchy") or [])
        for path in spec.get("required_hierarchy", []):
            if path not in present:
                failures.append({"check": "hierarchy", "message": "missing hierarchy path", "detail": {"path": path}})
    elif name == "materials":
        required = set(spec.get("required_materials", []))
        for mesh in state.get("meshes") or []:
            material = mesh.get("material")
            if not material:
                failures.append(
                    {"check": "materials", "message": "mesh has no material", "detail": {"mesh": mesh["name"]}}
                )
            elif required and material not in required:
                failures.append(
                    {
                        "check": "materials",
                        "message": "mesh material not in required_materials",
                        "detail": {"mesh": mesh["name"], "material": material},
                    }
                )
    elif name == "uv_coverage":
        meshes = state.get("meshes") or []
        threshold = float(spec.get("min_uv_coverage", 0.9))
        if meshes:
            covered = sum(1 for mesh in meshes if mesh["uv_sets"] > 0)
            coverage = float(covered) / len(meshes)
            if coverage < threshold:
                failures.append(
                    {
                        "check": "uv_coverage",
                        "message": "UV coverage below minimum",
                        "detail": {"coverage": round(coverage, 4), "min_coverage": threshold},
                    }
                )
    elif name == "non_manifold":
        if not spec.get("allow_non_manifold", False):
            for mesh in state.get("meshes") or []:
                if mesh["is_non_manifold"]:
                    failures.append(
                        {"check": "non_manifold", "message": "mesh is non-manifold", "detail": {"mesh": mesh["name"]}}
                    )
    elif name == "euler":
        maximum = float(spec.get("euler_max_abs_degrees", 360.0))
        missing_evidence = False
        for obj in state.get("objects") or []:
            if "euler" not in obj:
                missing_evidence = True
                continue
            values = _triple(obj["euler"], "object euler")
            if any(abs(value) > maximum for value in values):
                failures.append(
                    {
                        "check": "euler",
                        "message": "object euler exceeds bounds",
                        "detail": {"object": obj["name"], "euler": values, "max_abs_degrees": maximum},
                    }
                )
        if missing_evidence:
            failures.append(
                {"check": "euler", "message": "object euler unavailable", "detail": {"reason": "missing euler"}}
            )
    return failures


def rollup_verdicts(verdicts: Sequence[str]) -> str:
    """Combine ``pass`` / ``unknown`` / ``fail`` verdicts conservatively."""
    if not verdicts:
        return "unknown"
    if any(verdict not in _VERDICT_RANK for verdict in verdicts):
        raise ValueError("verdicts must be pass, unknown, or fail")
    return max(verdicts, key=lambda verdict: _VERDICT_RANK[verdict])


def determine_modeling_status(
    mutation_verdict: str,
    state_verdict: str,
    reference_verdict: str,
    evidence_verdict: str,
) -> Dict[str, Any]:
    """Roll up the four verification legs into one conservative verdict."""
    status = rollup_verdicts((mutation_verdict, state_verdict, reference_verdict, evidence_verdict))
    return {
        "status": status,
        "passed": status == "pass",
        "checks": {
            "mutation_readback": mutation_verdict,
            "modeling_state": state_verdict,
            "reference_fit": reference_verdict,
            "review_evidence": evidence_verdict,
        },
    }


def plan_review_views(
    views: Optional[Sequence[str]] = None,
    resolution: Optional[Sequence[int]] = None,
) -> Dict[str, Any]:
    """Emit the deterministic review-view plan for fixed-view captures."""
    selected = list(views) if views is not None else list(REVIEW_VIEWS)
    if not selected or any(view not in REVIEW_VIEW_TO_MAX for view in selected) or len(selected) != len(set(selected)):
        raise ValueError("views must be unique entries from {}".format(", ".join(REVIEW_VIEWS)))
    size = list(resolution) if resolution is not None else list(DEFAULT_REVIEW_RESOLUTION)
    if len(size) != 2:
        raise ValueError("resolution must contain [width, height]")
    width = _positive_int(size[0], "resolution.width", MAX_RESOLUTION)
    height = _positive_int(size[1], "resolution.height", MAX_RESOLUTION)
    plan = [{"view": view, "max_view": REVIEW_VIEW_TO_MAX[view], "resolution": [width, height]} for view in selected]
    return {"views": selected, "resolution": [width, height], "plan": plan}


def validate_review_evidence(
    captures: Any,
    views: Optional[Sequence[str]] = None,
    resolution: Optional[Sequence[int]] = None,
) -> Dict[str, Any]:
    """Validate capture metadata against the fixed-view plan."""
    planned = plan_review_views(views, resolution)
    failures: List[Dict[str, Any]] = []
    by_view: Dict[str, Any] = {}
    for capture in captures or []:
        if isinstance(capture, Mapping) and isinstance(capture.get("view"), str):
            by_view.setdefault(capture["view"], capture)
    for entry in planned["plan"]:
        view = entry["view"]
        capture = by_view.get(view)
        if capture is None:
            failures.append({"view": view, "check": "missing", "message": "no capture for required view"})
            continue
        width, height = entry["resolution"]
        if capture.get("width") != width or capture.get("height") != height:
            failures.append(
                {
                    "view": view,
                    "check": "resolution",
                    "message": "capture resolution {}x{} != {}x{}".format(
                        capture.get("width"), capture.get("height"), width, height
                    ),
                }
            )
        if capture.get("blank") or capture.get("is_blank") or capture.get("hidden") or capture.get("blocked"):
            failures.append({"view": view, "check": "capture_quality", "message": "blank, hidden, or blocked capture"})
    return {
        "plan": planned["plan"],
        "status": "pass" if not failures else "fail",
        "passed": not failures,
        "failures": failures,
    }


def _triple(value: Any, name: str) -> List[float]:
    if isinstance(value, (str, bytes)) or not isinstance(value, Sequence) or len(value) != 3:
        raise ValueError("{} must contain three numbers".format(name))
    return [_finite_float(item, name) for item in value]


def _scale_triple(value: Any, name: str) -> List[float]:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        number = _finite_float(value, name)
        return [number, number, number]
    return _triple(value, name)


def validate_alignment_request(
    reference: Mapping[str, Any],
    candidate: Mapping[str, Any],
    *,
    max_translation: float = DEFAULT_MAX_TRANSLATION,
    max_rotation_degrees: float = DEFAULT_MAX_ROTATION_DEGREES,
    max_scale_delta: float = DEFAULT_MAX_SCALE_DELTA,
    grid: Sequence[int] = DEFAULT_SAMPLE_GRID,
) -> Dict[str, Any]:
    """Validate a bounded reference-alignment request before running it."""
    for label, payload in (("reference", reference), ("candidate", candidate)):
        if not isinstance(payload, Mapping):
            raise ValueError("{} must be a JSON object".format(label))
        _triple(payload.get("translation"), "{}.translation".format(label))
        _triple(payload.get("rotation_degrees"), "{}.rotation_degrees".format(label))
        _triple(payload.get("bounds_min"), "{}.bounds_min".format(label))
        _triple(payload.get("bounds_max"), "{}.bounds_max".format(label))
        _scale_triple(payload.get("scale", [1.0, 1.0, 1.0]), "{}.scale".format(label))
        for axis in range(3):
            if float(payload["bounds_max"][axis]) < float(payload["bounds_min"][axis]):
                raise ValueError("{}.bounds_max must be >= bounds_min".format(label))
    limit_translation = _finite_float(max_translation, "max_translation")
    limit_rotation = _finite_float(max_rotation_degrees, "max_rotation_degrees")
    limit_scale = _finite_float(max_scale_delta, "max_scale_delta")
    if min(limit_translation, limit_rotation, limit_scale) < 0.0:
        raise ValueError("alignment bounds must be non-negative")
    if isinstance(grid, (str, bytes)) or not isinstance(grid, Sequence) or len(grid) != 2:
        raise ValueError("grid must contain [width, height]")
    grid_x = _positive_int(grid[0], "grid.width", 32)
    grid_y = _positive_int(grid[1], "grid.height", 32)
    return {
        "max_translation": limit_translation,
        "max_rotation_degrees": limit_rotation,
        "max_scale_delta": limit_scale,
        "grid": [grid_x, grid_y],
    }


def _axis_angle_matrix(angles_deg: Sequence[float]) -> List[List[float]]:
    """Row-major XYZ Euler rotation matrix (degrees, matching 3ds Max)."""
    rx, ry, rz = [math.radians(float(angle)) for angle in angles_deg]
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    return [
        [cy * cz, sx * sy * cz - cx * sz, cx * sy * cz + sx * sz],
        [cy * sz, sx * sy * sz + cx * cz, cx * sy * sz - sx * cz],
        [-sy, sx * cy, cx * cy],
    ]


def _apply_transform(
    point: Sequence[float],
    translation: Sequence[float],
    rotation_deg: Sequence[float],
    scale: Sequence[float],
) -> List[float]:
    matrix = _axis_angle_matrix(rotation_deg)
    scaled = [float(point[i]) * float(scale[i]) for i in range(3)]
    rotated = [sum(matrix[row][col] * scaled[col] for col in range(3)) for row in range(3)]
    return [rotated[i] + float(translation[i]) for i in range(3)]


def _sample_box(bounds_min: Sequence[float], bounds_max: Sequence[float], grid: Sequence[int]) -> List[List[float]]:
    nx, ny = int(grid[0]), int(grid[1])
    samples: List[List[float]] = []
    for ix in range(nx):
        u = (ix + 0.5) / nx
        x = float(bounds_min[0]) + u * (float(bounds_max[0]) - float(bounds_min[0]))
        for iy in range(ny):
            v = (iy + 0.5) / ny
            y = float(bounds_min[1]) + v * (float(bounds_max[1]) - float(bounds_min[1]))
            for z in (float(bounds_min[2]), float(bounds_max[2])):
                samples.append([x, y, z])
    return samples


def _map_to_bounds(
    point: Sequence[float],
    src_min: Sequence[float],
    src_max: Sequence[float],
    dst_min: Sequence[float],
    dst_max: Sequence[float],
) -> List[float]:
    """Map a normalized box-surface coordinate from one bounds box into another."""
    mapped: List[float] = []
    for axis in range(3):
        span = float(src_max[axis]) - float(src_min[axis])
        if span == 0.0:
            mapped.append(float(dst_min[axis]))
        else:
            fraction = (float(point[axis]) - float(src_min[axis])) / span
            mapped.append(float(dst_min[axis]) + fraction * (float(dst_max[axis]) - float(dst_min[axis])))
    return mapped


def _surface_extent_mismatch(
    reference: Mapping[str, Any],
    candidate: Mapping[str, Any],
    tolerance: float,
) -> float:
    """Report how far candidate bounds exceed the reference box, if at all."""
    deviation = 0.0
    for axis in range(3):
        low_gap = float(reference["bounds_min"][axis]) - float(candidate["bounds_min"][axis])
        high_gap = float(candidate["bounds_max"][axis]) - float(reference["bounds_max"][axis])
        deviation = max(deviation, low_gap, high_gap)
    return deviation if deviation > tolerance else 0.0


def evaluate_reference_fit(
    reference: Mapping[str, Any],
    candidate: Mapping[str, Any],
    *,
    max_translation: float = DEFAULT_MAX_TRANSLATION,
    max_rotation_degrees: float = DEFAULT_MAX_ROTATION_DEGREES,
    max_scale_delta: float = DEFAULT_MAX_SCALE_DELTA,
    grid: Sequence[int] = DEFAULT_SAMPLE_GRID,
    position_tolerance: float = 1e-3,
    color_tolerance: float = 1e-3,
    silhouette_iou_min: float = 0.9,
    hash_distance_max: int = 8,
) -> Dict[str, Any]:
    """Run a deterministic, bounded reference-fit check on state summaries.

    The check compares sampled 3D box surfaces (positions + RGB colors) and
    optional 2D silhouettes/perceptual hashes supplied by the caller. It never
    searches beyond the declared pose bounds, and returns ``unknown`` whenever
    the reference evidence is incomplete.
    """
    limits = validate_alignment_request(
        reference,
        candidate,
        max_translation=max_translation,
        max_rotation_degrees=max_rotation_degrees,
        max_scale_delta=max_scale_delta,
        grid=grid,
    )
    tolerance = _finite_float(position_tolerance, "position_tolerance")
    color_tol = _finite_float(color_tolerance, "color_tolerance")
    iou_min = _finite_float(silhouette_iou_min, "silhouette_iou_min")
    if not 0.0 <= iou_min <= 1.0:
        raise ValueError("silhouette_iou_min must be between 0 and 1")
    if isinstance(hash_distance_max, bool) or not isinstance(hash_distance_max, int) or hash_distance_max < 0:
        raise ValueError("hash_distance_max must be a non-negative integer")

    deltas = [float(candidate["translation"][i]) - float(reference["translation"][i]) for i in range(3)]
    rotation_deltas = [
        float(candidate["rotation_degrees"][i]) - float(reference["rotation_degrees"][i]) for i in range(3)
    ]
    candidate_scale = _scale_triple(candidate.get("scale", [1.0, 1.0, 1.0]), "candidate.scale")
    ref_scale = _scale_triple(reference.get("scale", [1.0, 1.0, 1.0]), "reference.scale")
    scale_deltas = [candidate_scale[i] - ref_scale[i] for i in range(3)]

    epsilon = 1e-9
    within_bounds = (
        all(abs(value) <= limits["max_translation"] + tolerance for value in deltas)
        and all(abs(value) <= limits["max_rotation_degrees"] + epsilon for value in rotation_deltas)
        and all(abs(value) <= limits["max_scale_delta"] + epsilon for value in scale_deltas)
    )
    aligned: Dict[str, Any] = {
        "translation_delta": [round(value, 6) for value in deltas],
        "rotation_delta_degrees": [round(value, 6) for value in rotation_deltas],
        "scale_delta": [round(value, 6) for value in scale_deltas],
        "within_alignment_bounds": within_bounds,
        "grid": limits["grid"],
    }
    if not within_bounds:
        aligned["status"] = "fail"
        aligned["passed"] = False
        aligned["reason"] = "candidate pose is outside the bounded alignment search"
        return aligned

    ref_points = _sample_box(reference["bounds_min"], reference["bounds_max"], limits["grid"])
    candidate_points = [
        _map_to_bounds(
            point,
            candidate["bounds_min"],
            candidate["bounds_max"],
            reference["bounds_min"],
            reference["bounds_max"],
        )
        for point in _sample_box(candidate["bounds_min"], candidate["bounds_max"], limits["grid"])
    ]
    ref_color = _triple(reference.get("color", [0.5, 0.5, 0.5]), "reference.color")
    candidate_color = _triple(candidate.get("color", ref_color), "candidate.color")
    max_distance = 0.0
    for point in ref_points + candidate_points:
        expected = _apply_transform(point, reference["translation"], reference["rotation_degrees"], ref_scale)
        actual = _apply_transform(point, candidate["translation"], candidate["rotation_degrees"], candidate_scale)
        distance = math.sqrt(sum((expected[i] - actual[i]) ** 2 for i in range(3)))
        max_distance = max(max_distance, distance)
    max_distance = max(max_distance, _surface_extent_mismatch(reference, candidate, tolerance))
    aligned["surface_max_deviation"] = round(max_distance, 6)
    aligned["color_delta"] = [round(candidate_color[i] - ref_color[i], 6) for i in range(3)]
    failures: List[Dict[str, Any]] = []
    if max_distance > tolerance:
        failures.append({"check": "surface_alignment", "deviation": round(max_distance, 6)})
    if any(abs(value) > color_tol for value in aligned["color_delta"]):
        failures.append({"check": "color", "delta": aligned["color_delta"]})

    ref_silhouette = reference.get("silhouette")
    candidate_silhouette = candidate.get("silhouette")
    if ref_silhouette is not None and candidate_silhouette is not None:
        if (
            isinstance(ref_silhouette, (str, bytes))
            or not isinstance(ref_silhouette, Sequence)
            or isinstance(candidate_silhouette, (str, bytes))
            or not isinstance(candidate_silhouette, Sequence)
            or len(ref_silhouette) != len(candidate_silhouette)
        ):
            raise ValueError("silhouettes must be equal-length 0/1 arrays")
        intersection = sum(1 for a, b in zip(ref_silhouette, candidate_silhouette) if a and b)
        union = sum(1 for a, b in zip(ref_silhouette, candidate_silhouette) if a or b)
        iou = 1.0 if union == 0 else float(intersection) / union
        aligned["silhouette_iou"] = round(iou, 6)
        if iou < iou_min:
            failures.append({"check": "silhouette_iou", "actual": round(iou, 6), "minimum": iou_min})
    elif ref_silhouette is not None or candidate_silhouette is not None:
        aligned["status"] = "unknown"
        aligned["passed"] = False
        aligned["reason"] = "silhouette evidence is incomplete"
        aligned["failures"] = failures
        return aligned

    ref_hash = reference.get("perceptual_hash")
    candidate_hash = candidate.get("perceptual_hash")
    if ref_hash is not None and candidate_hash is not None:
        if any(
            isinstance(value, bool)
            or not isinstance(value, int)
            or not 0 <= value < 2**64
            for value in (ref_hash, candidate_hash)
        ):
            raise ValueError("perceptual_hash must be a 64-bit integer")
        distance = bin(ref_hash ^ candidate_hash).count("1")
        aligned["perceptual_hash_distance"] = distance
        if distance > hash_distance_max:
            failures.append({"check": "perceptual_hash", "distance": distance, "maximum": hash_distance_max})
    elif ref_hash is not None or candidate_hash is not None:
        aligned["status"] = "unknown"
        aligned["passed"] = False
        aligned["reason"] = "perceptual hash evidence is incomplete"
        aligned["failures"] = failures
        return aligned

    aligned["failures"] = failures
    aligned["status"] = "fail" if failures else "pass"
    aligned["passed"] = not failures
    return aligned


def _modifier_property_matches(expected: Any, actual: Any) -> Optional[bool]:
    """Compare one requested modifier property with its readback value.

    Returns ``None`` when the value cannot be verified rather than guessing.
    """
    if isinstance(expected, bool):
        return isinstance(actual, bool) and actual == expected
    if isinstance(expected, (int, float)):
        if isinstance(actual, bool) or not isinstance(actual, (int, float)):
            return False
        expected_number, actual_number = float(expected), float(actual)
        if not (math.isfinite(expected_number) and math.isfinite(actual_number)):
            return None
        return math.isclose(expected_number, actual_number, rel_tol=1e-6, abs_tol=1e-6)
    if isinstance(expected, (str, list, dict)):
        return isinstance(actual, type(expected)) and actual == expected
    return None


def build_accepted_modifier_probe(
    requested: Mapping[str, Any],
    readback: Mapping[str, Any],
    rejected: Sequence[Mapping[str, Any]],
    geometry_verified: Optional[bool] = None,
) -> Dict[str, Any]:
    """Build the readback evidence for one native modifier write.

    ``unknown`` rather than ``pass`` whenever the host could not verify a
    parameter or geometry, and rejected parameters always stay visible.
    """
    requested_props = dict(requested.get("properties") or {})
    observed_props = dict(readback.get("properties") or {})
    mismatches: List[Dict[str, Any]] = []
    unverified: List[str] = []
    for name, expected in requested_props.items():
        if name not in observed_props or observed_props[name] is None:
            unverified.append(name)
            continue
        actual = observed_props[name]
        matched = _modifier_property_matches(expected, actual)
        if matched is None:
            unverified.append(name)
        elif not matched:
            mismatches.append({"parameter": name, "requested": expected, "actual": actual})
    rejected_list = [dict(entry) for entry in rejected]
    if mismatches or rejected_list:
        status = "fail"
    elif geometry_verified is False:
        status = "fail"
    elif unverified or geometry_verified is None:
        status = "unknown"
        if geometry_verified is None:
            unverified.append("geometry")
    else:
        status = "pass"
    return {
        "status": status,
        "passed": status == "pass",
        "modifier_class": requested.get("modifier_class") or readback.get("modifier_class"),
        "requested_properties": requested_props,
        "readback_properties": observed_props,
        "mismatched_parameters": mismatches,
        "unverified_parameters": unverified,
        "rejected_parameters": rejected_list,
        "geometry_verified": geometry_verified,
    }
