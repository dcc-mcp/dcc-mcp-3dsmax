"""Tests for the 3dsmax-scene array_instances tool."""

from __future__ import annotations

import importlib.util
import math
import struct
import sys
import types
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

SKILL_DIR = Path(__file__).resolve().parents[1] / "src" / "dcc_mcp_3dsmax" / "skills" / "3dsmax-scene"


def _load_action():
    path = SKILL_DIR / "action_array_instances.py"
    spec = importlib.util.spec_from_file_location("action_array_instances_test_module", str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class _Point3:
    def __init__(self, x: float, y: float, z: float) -> None:
        self.x = float(x)
        self.y = float(y)
        self.z = float(z)

    def __repr__(self) -> str:
        return "Point3({}, {}, {})".format(self.x, self.y, self.z)


class _Quat:
    def __init__(self, x: float, y: float, z: float, w: float) -> None:
        self.x = float(x)
        self.y = float(y)
        self.z = float(z)
        self.w = float(w)

    def __repr__(self) -> str:
        return "Quat({}, {}, {}, {})".format(self.x, self.y, self.z, self.w)


class _BoxObject:
    def __init__(self, key: object = None) -> None:
        self.key = object() if key is None else key

    def __eq__(self, other: object) -> bool:
        return isinstance(other, _BoxObject) and self.key == other.key


class _FakeNode:
    def __init__(
        self,
        name: str,
        handle: int,
        *,
        pos=(0.0, 0.0, 0.0),
        rotation=(0.0, 0.0, 0.0, 1.0),
        base_object=None,
        wrap_base_object_on_read: bool = False,
        mutate_rot_on_pos_write=None,
        drop_pos_write: bool = False,
        return_none_pos_after_write: bool = False,
        drop_rot_write: bool = False,
        drop_name_write: bool = False,
    ) -> None:
        self.handle = handle
        self._base_object = base_object if base_object is not None else _BoxObject()
        self._wrap_base_object_on_read = wrap_base_object_on_read
        self._mutate_rot_on_pos_write = mutate_rot_on_pos_write
        self.isHidden = False
        self.parent = None
        self._pos = _Point3(*pos) if pos is not None else None
        self._rotation = _Quat(*rotation) if rotation is not None else None
        self._drop_pos_write = drop_pos_write
        self._return_none_pos_after_write = return_none_pos_after_write
        self._drop_rot_write = drop_rot_write
        self._drop_name_write = drop_name_write
        self._name = name

    @property
    def baseObject(self):  # noqa: N802 - mirrors pymxs node attribute.
        if self._wrap_base_object_on_read:
            return _BoxObject(key=self._base_object.key)
        return self._base_object

    @baseObject.setter
    def baseObject(self, value) -> None:  # noqa: N802 - mirrors pymxs node attribute.
        self._base_object = value

    @property
    def name(self):
        return self._name

    @name.setter
    def name(self, value) -> None:
        if getattr(self, "_drop_name_write", False):
            return
        self._name = str(value)

    @property
    def pos(self):
        return self._pos

    @pos.setter
    def pos(self, value) -> None:
        if self._return_none_pos_after_write:
            self._pos = None
            return
        if self._drop_pos_write:
            return
        self._pos = value
        if self._mutate_rot_on_pos_write is not None:
            self._rotation = self._mutate_rot_on_pos_write

    @property
    def rotation(self):
        return self._rotation

    @rotation.setter
    def rotation(self, value) -> None:
        if self._drop_rot_write:
            return
        self._rotation = value


class _FakeHold:
    def __init__(self) -> None:
        self.begins = 0
        self.accepts = []
        self.cancels = 0
        self._holding = False

    def Begin(self) -> None:  # noqa: N802 - mirrors pymxs theHold API.
        self.begins += 1
        self._holding = True

    def Accept(self, label) -> None:  # noqa: N802 - mirrors pymxs theHold API.
        self.accepts.append(str(label))
        self._holding = False

    def Cancel(self) -> None:  # noqa: N802 - mirrors pymxs theHold API.
        self.cancels += 1
        self._holding = False

    def Holding(self) -> bool:  # noqa: N802 - mirrors pymxs theHold API.
        return self._holding


class _FakeRuntime:
    Point3 = _Point3
    Quat = _Quat

    def __init__(
        self,
        nodes,
        *,
        expose_are_nodes_instances: bool = True,
        refs_report_instance: bool = False,
        wrap_base_object_on_read: bool = False,
        the_hold=None,
    ) -> None:
        self.objects = list(nodes)
        self._next_handle = max((n.handle for n in nodes), default=0) + 1
        self._refs_report_instance = refs_report_instance
        self._wrap_base_object_on_read = wrap_base_object_on_read
        self._references = set()
        if the_hold is not None:
            self.theHold = the_hold
        if expose_are_nodes_instances:
            self.areNodesInstances = self._are_nodes_instances

    def _spawn(self, node, base_object):
        new_node = _FakeNode(
            node.name,
            self._next_handle,
            pos=(node.pos.x, node.pos.y, node.pos.z) if node.pos is not None else None,
            rotation=(node.rotation.x, node.rotation.y, node.rotation.z, node.rotation.w)
            if node.rotation is not None
            else None,
            base_object=base_object,
            wrap_base_object_on_read=self._wrap_base_object_on_read,
        )
        self._next_handle += 1
        self.objects.append(new_node)
        return new_node

    def instance(self, node):
        return self._spawn(node, node.baseObject)

    def copy(self, node):
        return self._spawn(node, _BoxObject())

    def reference(self, node):
        # In 3ds Max, a reference shares its baseObject with its source node.
        new_node = self._spawn(node, node.baseObject)
        self._references.add((node.handle, new_node.handle))
        return new_node

    def _are_nodes_instances(self, left, right):
        if (left.handle, right.handle) in self._references or (right.handle, left.handle) in self._references:
            return self._refs_report_instance
        return left.baseObject == right.baseObject

    def getNodeByName(self, name):  # noqa: N802 - mirrors pymxs runtime naming.
        for node in self.objects:
            if node.name == name:
                return node
        return None


def _install_fake_pymxs(monkeypatch, nodes, *, undo_calls=None, **kwargs):
    runtime = _FakeRuntime(nodes, **kwargs)
    if undo_calls is not None:
        import contextlib

        @contextlib.contextmanager
        def _fake_undo(enabled, label):
            undo_calls.append(("enter", bool(enabled), str(label)))
            try:
                yield
            finally:
                undo_calls.append(("exit", bool(enabled), str(label)))

        monkeypatch.setitem(sys.modules, "pymxs", types.SimpleNamespace(runtime=runtime, undo=_fake_undo))
    else:
        monkeypatch.setitem(sys.modules, "pymxs", types.SimpleNamespace(runtime=runtime))
    return runtime


def test_array_instances_linear_instance_mode(monkeypatch):
    pillar = _FakeNode("pillar", 1, pos=(1.0, 2.0, 3.0))
    rt = _install_fake_pymxs(monkeypatch, [pillar])

    result = _load_action().main(
        node_name="pillar",
        count=4,
        mode="linear",
        offset=[10.0, 0.0, 0.0],
    )
    assert result["success"] is True
    data = result["data"]
    assert data["mode"] == "linear"
    assert data["clone_mode"] == "instance"
    assert data["count"] == 4
    assert data["source_count"] == 1
    assert data["created_count"] == 3
    assert data["created_nodes"] == ["pillar_array_1", "pillar_array_2", "pillar_array_3"]
    assert data["postcondition"]["verified"] is True
    assert len(data["postcondition"]["checks"]) == 3

    positions = [item["position"] for item in data["items"]]
    assert positions == [
        [1.0, 2.0, 3.0],
        [11.0, 2.0, 3.0],
        [21.0, 2.0, 3.0],
        [31.0, 2.0, 3.0],
    ]
    assert all(n.baseObject is pillar.baseObject for n in rt.objects)


def test_array_instances_linear_dict_offset_and_count_one(monkeypatch):
    bolt = _FakeNode("bolt", 2, pos=(0.0, 0.0, 0.0))
    rt = _install_fake_pymxs(monkeypatch, [bolt])
    action = _load_action().main

    single = action(node_name="bolt", count=1, mode="linear", offset={"x": 5.0, "y": 0.0, "z": 0.0})
    assert single["success"] is True
    assert single["data"]["created_count"] == 0
    assert single["data"]["created_nodes"] == []
    assert single["data"]["postcondition"]["verified"] is True
    assert len(rt.objects) == 1


def test_array_instances_radial_full_circle_four_blades(monkeypatch):
    blade = _FakeNode("blade", 10, pos=(2.0, 0.0, 5.0), rotation=(0.0, 0.0, 0.0, 1.0))
    rt = _install_fake_pymxs(monkeypatch, [blade])

    result = _load_action().main(
        node_name="blade",
        count=4,
        mode="radial",
        center=[0.0, 0.0, 5.0],
        axis="z",
        total_angle=360.0,
        clone_mode="instance",
    )
    assert result["success"] is True
    data = result["data"]
    assert data["created_count"] == 3
    assert data["postcondition"]["verified"] is True

    items = data["items"]
    assert [item["angle_deg"] for item in items] == [0.0, 90.0, 180.0, 270.0]
    assert items[0]["position"] == pytest.approx([2.0, 0.0, 5.0], abs=1e-4)
    assert items[1]["position"] == pytest.approx([0.0, 2.0, 5.0], abs=1e-4)
    assert items[2]["position"] == pytest.approx([-2.0, 0.0, 5.0], abs=1e-4)
    assert items[3]["position"] == pytest.approx([0.0, -2.0, 5.0], abs=1e-4)
    # 90 deg around Z -> quat (0, 0, sin(45), cos(45))
    s45 = math.sin(math.radians(45.0))
    c45 = math.cos(math.radians(45.0))
    assert items[1]["rotation"] == pytest.approx([0.0, 0.0, s45, c45], abs=1e-4)
    assert len(rt.objects) == 4


def test_array_instances_radial_partial_arc_and_copy_mode(monkeypatch):
    fin = _FakeNode("fin", 5, pos=(4.0, 0.0, 0.0))
    rt = _install_fake_pymxs(monkeypatch, [fin])

    result = _load_action().main(
        node_name="fin",
        count=4,
        mode="radial",
        center=[0.0, 0.0, 0.0],
        axis="z",
        total_angle=180.0,
        clone_mode="copy",
    )
    assert result["success"] is True
    assert [item["angle_deg"] for item in result["data"]["items"]] == [0.0, 60.0, 120.0, 180.0]
    assert result["data"]["items"][-1]["position"] == pytest.approx([-4.0, 0.0, 0.0], abs=1e-4)
    assert all(item["shares_geometry"] is False for item in result["data"]["items"][1:])
    assert len({id(n.baseObject) for n in rt.objects}) == 4


def test_array_instances_reference_mode_with_and_without_predicate(monkeypatch):
    strut = _FakeNode("strut", 1, pos=(0.0, 0.0, 0.0))
    _install_fake_pymxs(monkeypatch, [strut], expose_are_nodes_instances=False)

    res_warn = _load_action().main(
        node_name="strut",
        count=2,
        mode="linear",
        offset=[1.0, 0.0, 0.0],
        clone_mode="reference",
    )
    assert res_warn["success"] is True
    assert "warnings" in res_warn["data"]
    assert res_warn["data"]["items"][1]["shares_geometry"] is True

    strut_ok = _FakeNode("strut_ok", 11, pos=(0.0, 0.0, 0.0))
    _install_fake_pymxs(monkeypatch, [strut_ok], expose_are_nodes_instances=True, refs_report_instance=False)
    res_ok = _load_action().main(
        node_name="strut_ok",
        count=2,
        mode="linear",
        offset=[1.0, 0.0, 0.0],
        clone_mode="reference",
    )
    assert res_ok["success"] is True
    assert res_ok["data"]["items"][1]["shares_geometry"] is True

    strut2 = _FakeNode("strut2", 2, pos=(0.0, 0.0, 0.0))
    _install_fake_pymxs(monkeypatch, [strut2], expose_are_nodes_instances=True, refs_report_instance=True)
    res_fail = _load_action().main(
        node_name="strut2",
        count=2,
        mode="linear",
        offset=[1.0, 0.0, 0.0],
        clone_mode="reference",
    )
    assert res_fail["success"] is False
    assert "reported as an instance" in res_fail["message"]
    assert res_fail["data"]["created_nodes"] == ["strut2_array_1"]
    assert res_fail["data"]["clone"]["node_name"] == "strut2_array_1"


def test_array_instances_uses_base_object_equality_not_identity(monkeypatch):
    pillar = _FakeNode("pillar", 1, pos=(0.0, 0.0, 0.0), wrap_base_object_on_read=True)
    _install_fake_pymxs(monkeypatch, [pillar], wrap_base_object_on_read=True)

    assert pillar.baseObject is not pillar.baseObject
    assert pillar.baseObject == pillar.baseObject

    result = _load_action().main(
        node_name="pillar",
        count=3,
        mode="linear",
        offset=[2.0, 0.0, 0.0],
        clone_mode="instance",
    )
    assert result["success"] is True
    assert result["data"]["created_count"] == 2
    assert all(item["shares_geometry"] is True for item in result["data"]["items"][1:])


def test_array_instances_radial_detects_rotation_drift_after_pos_write(monkeypatch):
    class _DriftRuntime(_FakeRuntime):
        def instance(self, node):
            new_node = super().instance(node)
            new_node._mutate_rot_on_pos_write = _Quat(0.0, 0.0, 0.0, 1.0)
            return new_node

    blade = _FakeNode("blade", 1, pos=(2.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0, 1.0))
    monkeypatch.setitem(sys.modules, "pymxs", types.SimpleNamespace(runtime=_DriftRuntime([blade])))

    result = _load_action().main(
        node_name="blade",
        count=4,
        mode="radial",
        center=[0.0, 0.0, 0.0],
        axis="z",
        total_angle=360.0,
    )
    assert result["success"] is False
    assert "rotation write did not take effect" in result["message"]
    check = result["data"]["postcondition"]["checks"][0]
    assert check["rotation_verified"] is False
    assert check["verified"] is False
    assert check["actual_rotation"] == [0.0, 0.0, 0.0, 1.0]
    assert result["data"]["created_nodes"] == ["blade_array_1"]


def test_array_instances_undo_scope_and_hold_fallback(monkeypatch):
    undo_calls = []
    node = _FakeNode("undo_box", 1, pos=(0.0, 0.0, 0.0))
    _install_fake_pymxs(monkeypatch, [node], undo_calls=undo_calls)

    result = _load_action().main(node_name="undo_box", count=2, mode="linear", offset=[1.0, 0.0, 0.0])
    assert result["success"] is True
    assert undo_calls == [
        ("enter", True, "Array instances"),
        ("exit", True, "Array instances"),
    ]

    hold = _FakeHold()
    node2 = _FakeNode("hold_box", 2, pos=(0.0, 0.0, 0.0))
    _install_fake_pymxs(monkeypatch, [node2], the_hold=hold)

    res_hold = _load_action().main(node_name="hold_box", count=2, mode="linear", offset=[1.0, 0.0, 0.0])
    assert res_hold["success"] is True
    assert hold.begins == 1
    assert hold.accepts == ["Array instances"]
    assert hold.cancels == 0

    node3 = _FakeNode("warn_box", 3, pos=(0.0, 0.0, 0.0))
    _install_fake_pymxs(monkeypatch, [node3])
    res_warn = _load_action().main(node_name="warn_box", count=2, mode="linear", offset=[1.0, 0.0, 0.0])
    assert res_warn["success"] is True
    assert any("Undo recording was not engaged" in w for w in res_warn["data"].get("warnings", []))


def test_array_instances_unique_names_and_deduplication(monkeypatch):
    blade = _FakeNode("blade", 1, pos=(0.0, 0.0, 0.0))
    existing = _FakeNode("blade_array_1", 2, pos=(9.0, 9.0, 9.0))
    _install_fake_pymxs(monkeypatch, [blade, existing])

    result = _load_action().main(
        node_names=["blade", "blade"],
        handles=[1],
        count=3,
        mode="linear",
        offset=[1.0, 0.0, 0.0],
        name_suffix="_array",
    )
    assert result["success"] is True
    assert result["data"]["source_count"] == 1
    assert result["data"]["created_nodes"] == ["blade_array_1_1", "blade_array_2"]


def test_array_instances_validation_errors(monkeypatch):
    hero = _FakeNode("hero", 1)
    _install_fake_pymxs(monkeypatch, [hero])
    action = _load_action().main

    assert action(node_name="hero", count=0, mode="linear", offset=[1, 0, 0])["success"] is False
    assert action(node_name="hero", count=-2, mode="linear", offset=[1, 0, 0])["success"] is False
    assert action(node_name="hero", count=True, mode="linear", offset=[1, 0, 0])["success"] is False
    assert action(node_name="hero", count=2.5, mode="linear", offset=[1, 0, 0])["success"] is False
    assert action(node_name="hero", count=2, mode="spiral", offset=[1, 0, 0])["success"] is False
    assert (
        action(node_name="hero", count=2, mode="linear", offset=[1, 0, 0], clone_mode="duplicate")["success"] is False
    )
    assert action(node_name="hero", count=2, mode="radial", axis="w")["success"] is False
    assert action(node_name="hero", count=2, mode="linear")["success"] is False
    assert action(node_name="hero", count=2, mode="linear", offset=[1.0, float("nan"), 0.0])["success"] is False
    assert action(node_name="hero", count=2, mode="radial", total_angle=float("inf"))["success"] is False
    assert action(node_name="hero", count=2, mode="linear", offset=[1, 0, 0], tolerance=0)["success"] is False
    assert action(node_name="   ", count=2, mode="linear", offset=[1, 0, 0])["success"] is False
    assert action(node_names=["hero", ""], count=2, mode="linear", offset=[1, 0, 0])["success"] is False


def test_array_instances_missing_and_ambiguous_nodes(monkeypatch):
    dup_a = _FakeNode("dup", 1)
    dup_b = _FakeNode("dup", 2)
    _install_fake_pymxs(monkeypatch, [dup_a, dup_b])
    action = _load_action().main

    missing = action(node_name="missing_node", count=2, mode="linear", offset=[1, 0, 0])
    ambiguous = action(node_name="dup", count=2, mode="linear", offset=[1, 0, 0])

    assert missing["success"] is False
    assert "could not be resolved" in missing["message"]
    assert ambiguous["success"] is False
    assert len(ambiguous["data"]["errors"][0]["matches"]) == 2


def test_array_instances_readback_failures(monkeypatch):
    class _DropPosRuntime(_FakeRuntime):
        def instance(self, node):
            new_node = super().instance(node)
            new_node._drop_pos_write = True
            return new_node

    node = _FakeNode("silent", 1, pos=(0.0, 0.0, 0.0))
    monkeypatch.setitem(sys.modules, "pymxs", types.SimpleNamespace(runtime=_DropPosRuntime([node])))

    result = _load_action().main(node_name="silent", count=2, mode="linear", offset=[5.0, 0.0, 0.0])
    assert result["success"] is False
    assert "position write did not take effect" in result["message"]
    assert result["data"]["postcondition"]["verified"] is False
    assert result["data"]["created_nodes"] == ["silent_array_1"]
    assert result["data"]["created_count"] == 1
    assert result["data"]["clone"]["node_name"] == "silent_array_1"

    class _DropNameRuntime(_FakeRuntime):
        def instance(self, node):
            new_node = super().instance(node)
            new_node._drop_name_write = True
            return new_node

    node2 = _FakeNode("unnamed", 2, pos=(0.0, 0.0, 0.0))
    monkeypatch.setitem(sys.modules, "pymxs", types.SimpleNamespace(runtime=_DropNameRuntime([node2])))

    res_name = _load_action().main(node_name="unnamed", count=2, mode="linear", offset=[5.0, 0.0, 0.0])
    assert res_name["success"] is False
    assert "name did not take effect" in res_name["message"]
    assert res_name["data"]["created_nodes"] == ["unnamed"]
    assert res_name["data"]["created_count"] == 1
    assert res_name["data"]["clone"]["object_id"] == 3


def test_array_instances_float32_point3_readback(monkeypatch):
    def _to_f32(value: float) -> float:
        return struct.unpack("f", struct.pack("f", float(value)))[0]

    class _Float32Point3:
        def __init__(self, x: float, y: float, z: float) -> None:
            self.x = _to_f32(x)
            self.y = _to_f32(y)
            self.z = _to_f32(z)

    class _Float32Runtime(_FakeRuntime):
        Point3 = _Float32Point3

    node = _FakeNode("far_strut", 7, pos=(0.0, 0.0, 0.0))
    monkeypatch.setitem(sys.modules, "pymxs", types.SimpleNamespace(runtime=_Float32Runtime([node])))

    result = _load_action().main(node_name="far_strut", count=2, mode="linear", offset=[5000.2, 0.0, 0.0])
    assert result["success"] is True
    assert result["data"]["postcondition"]["verified"] is True
    assert result["data"]["items"][1]["position"] == [_to_f32(5000.2), 0.0, 0.0]


def test_array_instances_tools_yaml_contract_and_executor(monkeypatch):
    tools = yaml.safe_load((SKILL_DIR / "tools.yaml").read_text(encoding="utf-8"))["tools"]
    matches = [tool for tool in tools if tool["name"] == "array_instances"]
    assert len(matches) == 1
    tool = matches[0]
    assert tool["source_file"] == "action_array_instances.py"
    assert (SKILL_DIR / tool["source_file"]).is_file()
    assert tool["input_schema"]["additionalProperties"] is False
    assert "count" in tool["input_schema"]["required"]
    assert "mode" in tool["input_schema"]["properties"]
    assert "clone_mode" in tool["input_schema"]["properties"]
    assert "postcondition" in tool["output_schema"]["properties"]["data"]["properties"]
    assert tool["undo"]["supported"] is True
    assert tool["undo"]["granularity"] == "single_call"

    blade = _FakeNode("blade_exec", 99, pos=(1.0, 0.0, 0.0))
    _install_fake_pymxs(monkeypatch, [blade])
    from dcc_mcp_3dsmax._executor import run_skill_script

    result = run_skill_script(
        str(SKILL_DIR / "action_array_instances.py"),
        {"node_name": "blade_exec", "count": 4, "mode": "radial", "center": [0.0, 0.0, 0.0]},
    )
    assert result["success"] is True
    assert result["data"]["created_count"] == 3
    assert result["data"]["postcondition"]["verified"] is True
