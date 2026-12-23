"""Offline contract and pymxs-double tests for dcc-mcp/model-state@1 adoption."""

from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from dcc_mcp_3dsmax import _model_state as contract  # noqa: E402
from dcc_mcp_3dsmax._model_state import MAX_OBJECTS  # noqa: E402

MODELING_DIR = ROOT / "src" / "dcc_mcp_3dsmax" / "skills" / "3dsmax-modeling"


def _load(script_name: str):
    path = MODELING_DIR / script_name
    spec = importlib.util.spec_from_file_location("modeling_" + path.stem, str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _install(monkeypatch, runtime) -> None:
    monkeypatch.setitem(sys.modules, "pymxs", types.SimpleNamespace(runtime=runtime))


def _state(**overrides):
    payload = {
        "schema_name": "dcc-mcp/model-state",
        "schema_version": 1,
        "partial": False,
        "unavailable": [],
        "parts": ["body", "rotor_main"],
        "hierarchy": ["root", "root/body", "root/rotor_main"],
        "meshes": [
            {
                "name": "body",
                "uv_sets": 1,
                "vertex_count": 24,
                "material": "mat_metal",
                "is_non_manifold": False,
            },
            {
                "name": "rotor_main",
                "uv_sets": 1,
                "vertex_count": 12,
                "material": "mat_dark",
                "is_non_manifold": False,
            },
        ],
        "objects": [
            {"name": "body", "transform": {"position": [0.0, 0.0, 0.0]}, "euler": [0.0, 0.0, 0.0]},
            {"name": "rotor_main", "transform": {"position": [0.0, 0.0, 10.0]}, "euler": [0.0, 0.0, 90.0]},
        ],
    }
    payload.update(overrides)
    return payload


def _spec(**overrides):
    document = {
        "schema_name": "dcc-mcp/model-spec",
        "schema_version": 1,
        "checks": list(contract.MODEL_CHECK_NAMES),
        "required_parts": ["body", "rotor_main"],
        "required_hierarchy": ["root/body"],
        "required_materials": ["mat_metal", "mat_dark"],
        "min_uv_coverage": 1.0,
        "allow_non_manifold": False,
        "euler_max_abs_degrees": 360.0,
    }
    document.update(overrides)
    return document


def _reference_summary(**overrides):
    summary = {
        "translation": [0.0, 0.0, 0.0],
        "rotation_degrees": [0.0, 0.0, 0.0],
        "scale": [1.0, 1.0, 1.0],
        "bounds_min": [-10.0, -10.0, -5.0],
        "bounds_max": [10.0, 10.0, 5.0],
        "color": [0.4, 0.5, 0.6],
        "silhouette": [0, 1, 1, 0],
        "perceptual_hash": 0b10101010,
    }
    summary.update(overrides)
    return summary


# ── Pure contract ──────────────────────────────────────────────────────


def test_export_matches_core_schema_and_passes_full_spec():
    state = _state()
    contract.validate_model_state_export(state)
    assert contract.check_model_state(state, _spec())["status"] == "pass"

    from dcc_mcp_core.verification.scene_spec import validate_scene_vs_spec
    from dcc_mcp_core.verification.schemas import validate_state_export

    validate_state_export(state, "dcc-mcp/model-state")
    core_result = validate_scene_vs_spec(state, _spec())
    assert core_result.status == "pass"


def test_unavailable_checks_roll_up_to_unknown_not_pass():
    state = _state(unavailable=["uv_coverage"])
    verdict = contract.check_model_state(state, _spec())
    assert verdict["status"] == "unknown"
    assert next(item for item in verdict["checks"] if item["check"] == "uv_coverage")["status"] == "unknown"

    state_partial = _state(partial=True)
    assert contract.check_model_state(state_partial, _spec())["status"] == "unknown"


def test_concrete_failure_wins_over_unknown():
    meshes = [dict(entry) for entry in _state()["meshes"]]
    meshes[0]["uv_sets"] = 0
    state = _state(meshes=meshes, unavailable=["non_manifold"])
    verdict = contract.check_model_state(state, _spec())
    assert verdict["status"] == "fail"
    assert any(item["check"] == "uv_coverage" for item in verdict["failures"])


@pytest.mark.parametrize(
    "mutated",
    [
        {"schema_version": 2},
        {"unavailable": ["not_a_check"]},
        {"unavailable": ["parts", "parts"]},
    ],
)
def test_invalid_state_export_is_rejected(mutated):
    with pytest.raises(ValueError):
        contract.validate_model_state_export(_state(**mutated))


def test_alignment_is_bounded_deterministic_and_reports_incomplete_evidence():
    reference = _reference_summary()
    aligned = contract.evaluate_reference_fit(reference, _reference_summary())
    assert aligned["status"] == "pass"

    shifted = contract.evaluate_reference_fit(reference, _reference_summary(translation=[0.0, 0.0, 1.0]))
    assert shifted["status"] == "fail"
    assert any(item["check"] == "surface_alignment" for item in shifted["failures"])

    unbounded = contract.evaluate_reference_fit(
        reference,
        _reference_summary(translation=[0.0, 0.0, 500.0]),
        max_translation=1.0,
    )
    assert unbounded["within_alignment_bounds"] is False
    assert unbounded["status"] == "fail"

    incomplete = contract.evaluate_reference_fit(
        reference,
        _reference_summary(silhouette=None),
    )
    assert incomplete["status"] == "unknown"


def test_fixed_view_plan_and_capture_validation():
    planned = contract.plan_review_views()
    assert [entry["view"] for entry in planned["plan"]] == list(contract.REVIEW_VIEWS)
    assert planned["resolution"] == [1920, 1080]

    good = [{"view": view, "width": 1920, "height": 1080} for view in contract.REVIEW_VIEWS]
    assert contract.validate_review_evidence(good)["passed"] is True
    bad = list(good)
    bad[1] = {"view": "side", "width": 800, "height": 600, "blank": True}
    assert contract.validate_review_evidence(bad)["passed"] is False


def test_modifier_probe_keeps_rejected_parameters_and_rolls_unknown_up():
    requested = {"modifier_class": "Lathe", "properties": {"degrees": 360.0, "segs": 16}}
    readback = {"modifier_class": "Lathe", "properties": {"degrees": 360.0}}
    rejected = [{"parameter": "segs", "requested": 16, "error": "ignored"}]
    probe = contract.build_accepted_modifier_probe(requested, readback, rejected, geometry_verified=True)
    assert probe["status"] == "fail"
    assert probe["rejected_parameters"] == rejected

    unknown = contract.build_accepted_modifier_probe(
        requested,
        {"modifier_class": "Lathe", "properties": {"degrees": 360.0, "segs": 16}},
        [],
        geometry_verified=None,
    )
    assert unknown["status"] == "unknown"
    assert "geometry" in unknown["unverified_parameters"]

    assert contract.determine_modeling_status("pass", "pass", "pass", "unknown")["status"] == "unknown"
    assert contract.determine_modeling_status("pass", "fail", "pass", "pass")["status"] == "fail"


def test_modifier_probe_handles_numeric_boolean_and_other_property_types():
    requested = {
        "modifier_class": "Lathe",
        "properties": {
            "degrees": 360.0,
            "weldCore": True,
            "name": "lathe_01",
            "enum_value": "smooth",
        },
    }
    exact = contract.build_accepted_modifier_probe(
        requested,
        {"modifier_class": "Lathe", "properties": {
            "degrees": 360.0,
            "weldCore": True,
            "name": "lathe_01",
            "enum_value": "smooth",
        }},
        [],
        geometry_verified=True,
    )
    assert exact["status"] == "pass"

    loose_bool = contract.build_accepted_modifier_probe(
        {"modifier_class": "Lathe", "properties": {"weldCore": True}},
        {"modifier_class": "Lathe", "properties": {"weldCore": 1}},
        [],
        geometry_verified=True,
    )
    assert loose_bool["status"] == "fail"
    assert loose_bool["mismatched_parameters"][0]["parameter"] == "weldCore"

    non_numeric = contract.build_accepted_modifier_probe(
        {"modifier_class": "Lathe", "properties": {"degrees": "full", "weldCore": "yes"}},
        {"modifier_class": "Lathe", "properties": {"degrees": "full", "weldCore": "yes"}},
        [],
        geometry_verified=True,
    )
    assert non_numeric["status"] == "pass"


# ── pymxs doubles ──────────────────────────────────────────────────────


class Point3:
    def __init__(self, x, y, z):
        self.x, self.y, self.z = float(x), float(y), float(z)

    def __iter__(self):
        return iter((self.x, self.y, self.z))


class Quat:
    def __init__(self, x, y, z, w, euler):
        self.x, self.y, self.z, self.w = float(x), float(y), float(z), float(w)
        self._euler = euler

    def asEulerAngles(self):
        return Point3(*self._euler)


class FakeModifier:
    def __init__(self, name, **properties):
        self.__class__.__name__ = name
        self._properties = dict(properties)

    def __getattr__(self, name):
        try:
            return self._properties[name]
        except KeyError as exc:
            raise AttributeError(name) from exc


class FakeNode:
    def __init__(
        self,
        name,
        *,
        vertex_count=8,
        uv_sets=1,
        material="mat_metal",
        euler=(0.0, 0.0, 0.0),
        rotation=None,
        modifiers=None,
        non_manifold=False,
        bounds=None,
        suppress_euler=False,
    ):
        self._suppress_euler = suppress_euler
        self.name = name
        self.handle = abs(hash(name)) % 100000
        self.parent = None
        self.position = Point3(0.0, 0.0, 0.0)
        self.scale = Point3(1.0, 1.0, 1.0)
        self.rotation = rotation if rotation is not None else (None if self._suppress_euler else Point3(*euler))
        self.material = types.SimpleNamespace(name=material) if material else None
        self.modifiers = modifiers or []
        self.vertex_count = vertex_count
        self.uv_channels = list(range(uv_sets)) if uv_sets else []
        self.is_non_manifold = non_manifold
        self._bounds = bounds

    @property
    def baseObject(self):
        return self


class FakePolyOp:
    def __init__(self, runtime):
        self.runtime = runtime

    def getNumVerts(self, node):
        return node.vertex_count

    def getNumMaps(self, node):
        return len(node.uv_channels)

    def getNumEdges(self, node):
        return 12 if getattr(node, "vertex_count", None) else None

    def getEdgeFaces(self, node, edge_index=None):
        if edge_index is None:
            return self.runtime.edge_faces if self.runtime.expose_manifold else None
        faces = self.runtime.edge_faces
        if not faces or edge_index > len(faces):
            return ()
        return faces[edge_index - 1]


class FakeRuntime:
    def __init__(
        self, *, expose_manifold=False, edge_faces=None, expose_bounds=True, suppress_euler=False, no_poly_op=False
    ):
        self.nodes = []
        self.expose_manifold = expose_manifold
        self.edge_faces = edge_faces
        self.expose_bounds = expose_bounds
        self.suppress_euler = suppress_euler
        self.polyOp = None if no_poly_op else FakePolyOp(self)

    @property
    def objects(self):
        return list(self.nodes)

    def getNodeByName(self, name):
        return next((node for node in self.nodes if node.name == name), None)

    def Matrix3(self, value):
        return value

    def nodeGetBoundingBox(self, node, matrix):
        if not self.expose_bounds:
            raise RuntimeError("bounds unavailable")
        return [Point3(-10.0, -10.0, 0.0), Point3(10.0, 10.0, 20.0)]


def test_export_model_state_action_uses_pymxs_double(monkeypatch):
    runtime = FakeRuntime(expose_manifold=True, edge_faces=[[1, 2]] * 12)
    body = FakeNode("body", modifiers=[FakeModifier("Lathe", degrees=360.0, segs=16)])
    rotor = FakeNode("rotor_main", euler=(0.0, 0.0, 90.0))
    rotor.parent = body
    runtime.nodes.extend([body, rotor])
    _install(monkeypatch, runtime)

    module = _load("action_export_model_state.py")
    result = module.main(spec=_spec(required_hierarchy=["body/rotor_main"]))

    assert result["success"] is True, result
    state = result["data"]["model_state"]
    assert state["schema_name"] == "dcc-mcp/model-state"
    assert state["partial"] is False
    assert state["unavailable"] == []
    assert "body/rotor_main" in state["hierarchy"]
    assert result["data"]["verdict"]["status"] == "pass"


def test_export_declares_unavailable_checks_when_host_cannot_prove_them(monkeypatch):
    runtime = FakeRuntime(expose_bounds=False, no_poly_op=True)
    runtime.nodes.append(FakeNode("body", material=None, suppress_euler=True))
    _install(monkeypatch, runtime)

    module = _load("action_export_model_state.py")
    result = module.main(spec=_spec())

    state = result["data"]["model_state"]
    assert state["partial"] is True
    assert {"non_manifold", "euler"}.issubset(set(state["unavailable"]))
    assert result["data"]["verdict"]["status"] == "unknown"
    assert result["success"] is True


def test_verify_native_modifier_readback_exposes_rejected_parameters(monkeypatch):
    runtime = FakeRuntime()
    runtime.nodes.append(FakeNode("body", modifiers=[FakeModifier("Lathe", degrees=360.0, segs=16)]))
    _install(monkeypatch, runtime)

    module = _load("action_verify_native_modifier.py")
    rejected = [{"parameter": "weldCore", "requested": True, "error": "ignored"}]
    result = module.main(
        node_name="body",
        modifier_class="Lathe",
        properties={"degrees": 360.0, "segs": 16},
        rejected_parameters=rejected,
    )
    assert result["success"] is False
    probe = result["data"]["probe"]
    assert probe["status"] == "fail"
    assert probe["rejected_parameters"] == rejected

    missing = module.main(
        node_name="body",
        modifier_class="Lathe",
        properties={"degrees": 360.0, "notExposed": 7},
    )
    assert missing["data"]["probe"]["status"] == "unknown"
    assert "notExposed" in missing["data"]["probe"]["unverified_parameters"]


def test_quat_rotation_converts_to_euler_degrees(monkeypatch):
    runtime = FakeRuntime()
    # 3ds Max pymxs returns a Quat whose x/y/z are quaternion components.
    runtime.nodes.append(FakeNode("body", rotation=Quat(0.0, 0.0, 1.0, 0.0, (180.0, 0.0, 0.0))))
    _install(monkeypatch, runtime)

    module = _load("action_export_model_state.py")
    result = module.main()
    state = result["data"]["model_state"]
    assert state["objects"][0]["euler"] == [180.0, 0.0, 0.0]
    assert state["objects"][0]["transform"]["rotation_degrees"] == [180.0, 0.0, 0.0]


def test_max_objects_truncation_marks_export_partial(monkeypatch):
    runtime = FakeRuntime()
    runtime.nodes.extend(FakeNode("node_{}".format(index)) for index in range(6))
    _install(monkeypatch, runtime)

    module = _load("action_export_model_state.py")
    result = module.main(max_objects=3)
    state = result["data"]["model_state"]
    assert len(state["parts"]) == 3
    assert state["partial"] is True


def test_verify_modifier_write_does_not_fallback_to_unrelated_modifier(monkeypatch):
    runtime = FakeRuntime()
    runtime.nodes.append(FakeNode("body", modifiers=[FakeModifier("Lathe", degrees=360.0, segs=16)]))
    _install(monkeypatch, runtime)

    module = _load("action_verify_native_modifier.py")
    result = module.main(node_name="body", modifier_class="TurboSmooth", properties={"iterations": 2})
    probe = result["data"]["probe"]
    assert probe["status"] == "unknown"
    assert probe["passed"] is False
    assert probe["geometry_verified"] is None
    assert probe["readback_properties"] == {}
    assert "iterations" in probe["unverified_parameters"]


def test_action_tools_for_reference_and_review_evidence():
    reference = _reference_summary()
    align = _load("action_align_reference.py")
    assert align.main(reference, _reference_summary())["data"]["alignment"]["status"] == "pass"
    assert align.main(reference, _reference_summary(rotation_degrees=[0.0, 0.0, 90.0]))["success"] is False

    review = _load("action_plan_review_views.py")
    plan = review.main()
    assert len(plan["data"]["result"]["plan"]) == 4
    captures = [{"view": entry["view"], "width": 1920, "height": 1080} for entry in plan["data"]["result"]["plan"]]
    assert review.main(captures=captures)["data"]["result"]["passed"] is True


def test_review_fixes_guard_partial_alignment_and_host_errors(monkeypatch):
    # Partial exports remain unknown unless retained evidence proves a failure.
    state = _state(partial=True, objects=[
        {"name": "body", "transform": {}, "euler": [90.0, 0.0, 0.0]},
        {"name": "rotor_main", "transform": {}},
    ])
    verdict = contract.check_model_state(state, _spec(checks=["parts", "euler"], euler_max_abs_degrees=45.0))
    assert verdict["status"] == "fail"
    assert any(item["check"] == "euler" for item in verdict["failures"])
    unknown = contract.check_model_state(_state(partial=True), _spec(checks=["parts", "euler"]))
    assert unknown["status"] == "unknown"

    # Missing euler evidence on a supplied complete state is unknown, not pass.
    no_euler = _state(objects=[{"name": "body", "transform": {}}])
    missing_verdict = contract.check_model_state(no_euler, _spec(checks=["euler"]))
    assert missing_verdict["status"] == "unknown"

    # Position tolerance must not widen rotation or scale limits.
    reference = _reference_summary()
    scaled = contract.evaluate_reference_fit(
        reference,
        _reference_summary(scale=[1.5, 1.5, 1.5]),
        position_tolerance=1.0,
        max_scale_delta=0.05,
        max_translation=1.0,
    )
    assert scaled["within_alignment_bounds"] is False
    rotated = contract.evaluate_reference_fit(
        reference,
        _reference_summary(rotation_degrees=[0.0, 0.0, 90.0]),
        position_tolerance=1.0,
        max_rotation_degrees=15.0,
        max_translation=1.0,
    )
    assert rotated["within_alignment_bounds"] is False

    # Candidate bounds affect the surface deviation in both directions.
    larger = contract.evaluate_reference_fit(
        reference, _reference_summary(bounds_max=[12.0, 10.0, 5.0]), max_scale_delta=0.05, max_translation=1.0
    )
    smaller = contract.evaluate_reference_fit(
        reference, _reference_summary(bounds_max=[8.0, 10.0, 5.0]), max_scale_delta=0.05, max_translation=1.0
    )
    assert larger["status"] == "fail"
    assert any(item["check"] == "surface_alignment" for item in larger["failures"])
    assert smaller["status"] == "fail"
    assert smaller["surface_max_deviation"] > 0.0
    assert any(item["check"] == "surface_alignment" for item in smaller["failures"])
    assert contract.evaluate_reference_fit(reference, _reference_summary())["surface_max_deviation"] == 0.0
    with pytest.raises(ValueError):
        contract.evaluate_reference_fit(reference, _reference_summary(color=[None, 0.0, 0.0]))

    # Bounds deviations are measured in transformed world units, not local units.
    tiny = {"translation": [0.0, 0.0, 0.0], "rotation_degrees": [0.0, 0.0, 0.0], "scale": [0.01, 0.01, 0.01]}
    fits = contract.evaluate_reference_fit(
        dict(tiny, bounds_min=[0.0, 0.0, 0.0], bounds_max=[1.0, 1.0, 1.0]),
        dict(tiny, bounds_min=[0.0, 0.0, 0.0], bounds_max=[2.0, 1.0, 1.0]),
        position_tolerance=0.02,
    )
    assert fits["status"] == "pass"
    assert fits["surface_max_deviation"] == pytest.approx(0.01, abs=1e-6)

    # Plan-only mode must not report failed captures.
    review = _load("action_plan_review_views.py")
    plan = review.main()
    assert plan["success"] is True
    assert "failed" not in plan["message"]
    assert review.main(captures=[])["data"]["result"]["passed"] is False

    # Host errors from with_max must not be reported as success.
    modifier_action = _load("action_verify_native_modifier.py")
    monkeypatch.setattr(
        "dcc_mcp_3dsmax._model_state_host.verify_modifier_write",
        lambda *args, **kwargs: {"status": "error", "message": "pymxs runtime is not available"},
    )
    error = modifier_action.main(node_name="body", modifier_class="Lathe")
    assert error["success"] is False
    assert error["status"] == "error"
    assert "pymxs" in error["message"]


def test_partial_host_export_satisfies_core_schema_and_flags_unproven_checks(monkeypatch):
    from dcc_mcp_core.verification.schemas import validate_state_export

    runtime = FakeRuntime(no_poly_op=True)
    runtime.nodes.append(FakeNode("body", material=None, suppress_euler=True))
    _install(monkeypatch, runtime)

    result = _load("action_export_model_state.py").main(spec=_spec())
    state = result["data"]["model_state"]
    validate_state_export(state, "dcc-mcp/model-state")
    assert state["partial"] is True
    assert state["meshes"][0]["is_non_manifold"] is True
    assert "non_manifold" in state["unavailable"]
    assert result["data"]["verdict"]["status"] == "unknown"


def test_deep_hierarchy_and_unreadable_geometry_declare_unavailable(monkeypatch):
    runtime = FakeRuntime(expose_manifold=True, edge_faces=[[1, 2]] * 12)
    nodes = [FakeNode("node_{}".format(index), vertex_count=8) for index in range(70)]
    for index in range(1, len(nodes)):
        nodes[index].parent = nodes[index - 1]
    runtime.nodes.extend(nodes)
    _install(monkeypatch, runtime)

    state = _load("action_export_model_state.py").main(max_objects=70)["data"]["model_state"]
    assert state["partial"] is False
    assert "hierarchy" not in state["unavailable"]

    # Beyond MAX_OBJECTS, the ancestor chain can no longer be fully resolved.
    deep = [FakeNode("deep_{}".format(index), vertex_count=8) for index in range(MAX_OBJECTS + 2)]
    for index in range(1, len(deep)):
        deep[index].parent = deep[index - 1]
    runtime.nodes = deep
    _install(monkeypatch, runtime)
    state = _load("action_export_model_state.py").main(max_objects=MAX_OBJECTS + 2)["data"]["model_state"]
    assert state["partial"] is True
    assert "hierarchy" in state["unavailable"]

    unreadable = FakeNode("native_box", vertex_count=None)
    unreadable.numVerts = None
    unreadable.vertices = None
    unreadable.uv_channels = None
    unreadable.numMaps = None
    unreadable.material = None
    runtime = FakeRuntime(no_poly_op=True)
    runtime.nodes.append(unreadable)
    _install(monkeypatch, runtime)
    state = _load("action_export_model_state.py").main()["data"]["model_state"]
    assert {"uv_coverage", "non_manifold", "materials"}.issubset(set(state["unavailable"]))


def test_p1_regressions_for_modifier_bounds_and_non_geometry_nodes(monkeypatch):
    # Unavailable bounds readback must stay unknown, not fail.
    runtime = FakeRuntime(expose_bounds=False)
    runtime.nodes.append(FakeNode("body", modifiers=[FakeModifier("Lathe", degrees=360.0)]))
    _install(monkeypatch, runtime)
    result = _load("action_verify_native_modifier.py").main(
        node_name="body", modifier_class="Lathe", properties={"degrees": 360.0}
    )
    probe = result["data"]["probe"]
    assert probe["status"] == "unknown"
    assert probe["geometry_verified"] is None
    assert "geometry" in probe["unverified_parameters"]

    # Known non-geometry helpers must not mark mesh checks unavailable.
    class Camera(FakeNode):
        pass

    class Light(FakeNode):
        pass

    class Dummy(FakeNode):
        pass

    class PointHelper(FakeNode):
        pass

    runtime = FakeRuntime(expose_manifold=True, edge_faces=[[1, 2]] * 12)
    runtime.nodes.append(FakeNode("body"))
    for class_type in (Camera, Light, Dummy, PointHelper):
        helper = class_type(class_type.__name__.lower(), vertex_count=None)
        helper.uv_channels = None
        helper.material = None
        runtime.nodes.append(helper)
    _install(monkeypatch, runtime)
    state = _load("action_export_model_state.py").main()["data"]["model_state"]
    assert state["partial"] is False
    assert state["unavailable"] == []
    assert [entry["name"] for entry in state["meshes"]] == ["body"]


def test_modifier_matching_uses_host_class_of(monkeypatch):
    class MXSWrapperBase:
        def __init__(self, **properties):
            self._properties = dict(properties)

        def __getattr__(self, name):
            try:
                return self._properties[name]
            except KeyError as exc:
                raise AttributeError(name) from exc

    class MaxClass:
        def __init__(self, name):
            self.className = name

        def __str__(self):
            return self.className

    class FakeClassOfRuntime(FakeRuntime):
        def classOf(self, value):
            return MaxClass(value._properties["max_class"])

    runtime = FakeClassOfRuntime()
    modifier = MXSWrapperBase(max_class="Lathe", degrees=360.0, segs=16)
    runtime.nodes.append(FakeNode("body", modifiers=[modifier]))
    _install(monkeypatch, runtime)

    matched = _load("action_verify_native_modifier.py").main(
        node_name="body", modifier_class="Lathe", properties={"degrees": 360.0, "segs": 16}
    )
    assert matched["data"]["probe"]["status"] == "pass"
    assert matched["data"]["probe"]["readback_properties"] == {"degrees": 360.0, "segs": 16}

    missing = _load("action_verify_native_modifier.py").main(
        node_name="body", modifier_class="TurboSmooth", properties={"iterations": 2}
    )
    assert missing["data"]["probe"]["status"] == "unknown"


def test_modeling_tools_yaml_exposes_verification_contracts():
    data = yaml.safe_load((MODELING_DIR / "tools.yaml").read_text(encoding="utf-8"))
    by_name = {tool["name"]: tool for tool in data["tools"]}
    for name in (
        "export_model_state",
        "verify_modeling_state",
        "verify_native_modifier",
        "align_reference",
        "plan_review_views",
    ):
        assert name in by_name
        assert (MODELING_DIR / by_name[name]["source_file"]).is_file()
