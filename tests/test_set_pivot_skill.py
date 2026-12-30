"""Tests for the 3dsmax-scene set_pivot tool."""

from __future__ import annotations

import importlib.util
import struct
import sys
import types
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

SKILL_DIR = Path(__file__).resolve().parents[1] / "src" / "dcc_mcp_3dsmax" / "skills" / "3dsmax-scene"


def _load_action():
    path = SKILL_DIR / "action_set_pivot.py"
    spec = importlib.util.spec_from_file_location("action_set_pivot_test_module", str(path))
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


class _BoxObject:
    pass


class _FakeNode:
    def __init__(
        self,
        name: str,
        handle: int,
        *,
        pivot=(0.0, 0.0, 0.0),
        minimum=(-1.0, -2.0, -3.0),
        maximum=(1.0, 2.0, 3.0),
        transform=None,
        drop_pivot_write: bool = False,
        return_none_after_write: bool = False,
        raise_on_write: bool = False,
    ) -> None:
        self.name = name
        self.handle = handle
        self.baseObject = _BoxObject()
        self.isHidden = False
        self.parent = None
        self._pivot = _Point3(*pivot) if pivot is not None else None
        self.min = _Point3(*minimum) if minimum is not None else None
        self.max = _Point3(*maximum) if maximum is not None else None
        self.transform = (
            transform
            if transform is not None
            else [
                _Point3(1.0, 0.0, 0.0),
                _Point3(0.0, 1.0, 0.0),
                _Point3(0.0, 0.0, 1.0),
                _Point3(0.0, 0.0, 0.0),
            ]
        )
        self._drop_pivot_write = drop_pivot_write
        self._return_none_after_write = return_none_after_write
        self._raise_on_write = raise_on_write

    @property
    def pivot(self):
        return self._pivot

    @pivot.setter
    def pivot(self, value) -> None:
        if self._raise_on_write:
            raise RuntimeError("pivot write rejected")
        if self._return_none_after_write:
            self._pivot = None
            return
        if self._drop_pivot_write:
            return
        self._pivot = value


class _FakeRuntime:
    Point3 = _Point3

    def __init__(self, nodes) -> None:
        self.objects = list(nodes)

    def getNodeByName(self, name):  # noqa: N802 - mirrors pymxs runtime naming.
        for node in self.objects:
            if node.name == name:
                return node
        return None


def _install_fake_pymxs(monkeypatch, nodes):
    runtime = _FakeRuntime(nodes)
    monkeypatch.setitem(sys.modules, "pymxs", types.SimpleNamespace(runtime=runtime))
    return runtime


def test_set_pivot_world_absolute_by_node_name_and_dict_position(monkeypatch):
    rotor = _FakeNode("main_rotor", 10, pivot=(0.0, 0.0, 0.0))
    _install_fake_pymxs(monkeypatch, [rotor])

    result = _load_action().main(node_name="main_rotor", position=[1.5, -2.0, 3.25])
    assert result["success"] is True
    assert result["data"]["count"] == 1
    assert result["data"]["space"] == "world"
    assert result["data"]["relative"] is False
    assert result["data"]["nodes"][0]["before_pivot"] == [0.0, 0.0, 0.0]
    assert result["data"]["nodes"][0]["after_pivot"] == [1.5, -2.0, 3.25]
    assert result["data"]["postcondition"]["verified"] is True
    assert result["data"]["postcondition"]["checks"][0]["max_error"] == 0.0

    result_dict = _load_action().main(node_name="main_rotor", position={"x": 2.0, "y": 4.0, "z": 6.0})
    assert result_dict["success"] is True
    assert [rotor.pivot.x, rotor.pivot.y, rotor.pivot.z] == [2.0, 4.0, 6.0]


def test_set_pivot_multiple_nodes_by_names_and_handles(monkeypatch):
    a = _FakeNode("blade_a", 1, pivot=(0.0, 0.0, 0.0))
    b = _FakeNode("blade_b", 2, pivot=(1.0, 1.0, 1.0))
    _install_fake_pymxs(monkeypatch, [a, b])

    result = _load_action().main(node_names=["blade_a"], handles=[2], position=[0.0, 0.0, 5.0])
    assert result["success"] is True
    assert result["data"]["count"] == 2
    assert len(result["data"]["postcondition"]["checks"]) == 2
    assert all(check["verified"] for check in result["data"]["postcondition"]["checks"])
    assert [a.pivot.x, a.pivot.y, a.pivot.z] == [0.0, 0.0, 5.0]
    assert [b.pivot.x, b.pivot.y, b.pivot.z] == [0.0, 0.0, 5.0]


def test_set_pivot_world_relative_offset(monkeypatch):
    node = _FakeNode("tail_rotor", 7, pivot=(1.0, 2.0, 3.0))
    _install_fake_pymxs(monkeypatch, [node])

    result = _load_action().main(node_name="tail_rotor", position=[-0.5, 1.5, 2.0], relative=True)
    assert result["success"] is True
    assert result["data"]["relative"] is True
    assert result["data"]["nodes"][0]["after_pivot"] == [0.5, 3.5, 5.0]
    assert result["data"]["postcondition"]["verified"] is True


def test_set_pivot_local_space_absolute_and_relative(monkeypatch):
    # 90-degree rotation around Z: local +X -> world +Y, local +Y -> world -X
    rotated = [
        _Point3(0.0, 1.0, 0.0),
        _Point3(-1.0, 0.0, 0.0),
        _Point3(0.0, 0.0, 1.0),
        _Point3(10.0, 20.0, 30.0),
    ]
    node = _FakeNode("turret", 22, pivot=(10.0, 20.0, 30.0), transform=rotated)
    _install_fake_pymxs(monkeypatch, [node])

    abs_res = _load_action().main(node_name="turret", position=[2.0, 0.0, 1.0], space="local", relative=False)
    assert abs_res["success"] is True
    assert abs_res["data"]["nodes"][0]["after_pivot"] == pytest.approx([10.0, 22.0, 31.0])

    rel_res = _load_action().main(node_name="turret", position=[0.0, 3.0, 0.0], space="local", relative=True)
    assert rel_res["success"] is True
    assert rel_res["data"]["nodes"][0]["after_pivot"] == pytest.approx([7.0, 22.0, 31.0])


@pytest.mark.parametrize(
    ("align", "expected"),
    [
        ("center", [1.0, 2.0, 5.0]),
        ("bottom_center", [1.0, 2.0, 2.0]),
        ("top_center", [1.0, 2.0, 8.0]),
        ("min", [0.0, 0.0, 2.0]),
        ("max", [2.0, 4.0, 8.0]),
        ("origin", [0.0, 0.0, 0.0]),
    ],
)
def test_set_pivot_align_modes(monkeypatch, align, expected):
    node = _FakeNode("fuselage", 3, pivot=(5.0, 5.0, 5.0), minimum=(0.0, 0.0, 2.0), maximum=(2.0, 4.0, 8.0))
    _install_fake_pymxs(monkeypatch, [node])

    result = _load_action().main(node_name="fuselage", align=align)
    assert result["success"] is True
    assert result["data"]["align"] == align
    assert result["data"]["nodes"][0]["after_pivot"] == expected
    assert result["data"]["postcondition"]["verified"] is True


def test_set_pivot_validation_errors(monkeypatch):
    node = _FakeNode("hero", 1)
    _install_fake_pymxs(monkeypatch, [node])
    action = _load_action().main

    assert action(node_name="hero")["success"] is False
    assert action(node_name="hero", position=[0, 0, 0], align="center")["success"] is False
    assert action(node_name="hero", align="center", relative=True)["success"] is False
    assert action(node_name="hero", position=[0, 0, 0], space="screen")["success"] is False
    assert action(node_name="hero", align="pivot_to_sun")["success"] is False
    assert action(node_name="hero", position=[1.0, float("nan"), 0.0])["success"] is False
    assert action(node_name="hero", position=[1.0, 2.0])["success"] is False
    assert action(node_name="hero", position=[0, 0, 0], tolerance=0)["success"] is False
    assert action(node_name="hero", position=[0, 0, 0], tolerance=True)["success"] is False
    assert action(node_name="   ", position=[0, 0, 0])["success"] is False
    assert action(node_names=["hero", ""], position=[0, 0, 0])["success"] is False


def test_set_pivot_missing_and_ambiguous_nodes(monkeypatch):
    dup_a = _FakeNode("dup", 1)
    dup_b = _FakeNode("dup", 2)
    _install_fake_pymxs(monkeypatch, [dup_a, dup_b])
    action = _load_action().main

    missing = action(node_name="nonexistent", position=[0, 0, 0])
    ambiguous = action(node_name="dup", position=[0, 0, 0])

    assert missing["success"] is False
    assert "could not be resolved" in missing["message"]
    assert ambiguous["success"] is False
    assert len(ambiguous["data"]["errors"][0]["matches"]) == 2


def test_set_pivot_reports_readback_and_host_failures(monkeypatch):
    silent = _FakeNode("silent", 1, pivot=(0.0, 0.0, 0.0), drop_pivot_write=True)
    vanished = _FakeNode("vanished", 2, pivot=(0.0, 0.0, 0.0), return_none_after_write=True)
    rejected = _FakeNode("rejected", 3, pivot=(0.0, 0.0, 0.0), raise_on_write=True)
    unreadable_pivot = _FakeNode("no_pivot", 4, pivot=None)
    unreadable_bbox = _FakeNode("no_bbox", 5, minimum=None, maximum=None)
    unreadable_tm = _FakeNode("no_tm", 6, transform=False)
    _install_fake_pymxs(monkeypatch, [silent, vanished, rejected, unreadable_pivot, unreadable_bbox, unreadable_tm])
    action = _load_action().main

    res_silent = action(node_name="silent", position=[1.0, 2.0, 3.0])
    assert res_silent["success"] is False
    assert "did not take effect" in res_silent["message"]
    assert res_silent["data"]["postcondition"]["verified"] is False
    assert res_silent["data"]["readback_pivot"] == [0.0, 0.0, 0.0]

    res_vanished = action(node_name="vanished", position=[1.0, 2.0, 3.0])
    assert res_vanished["success"] is False
    assert "could not be read back" in res_vanished["message"]
    assert res_vanished["data"]["postcondition"]["verified"] is False

    res_rejected = action(node_name="rejected", position=[1.0, 2.0, 3.0])
    assert res_rejected["success"] is False
    assert "rejected" in res_rejected["message"]

    res_no_pivot = action(node_name="no_pivot", position=[1.0, 2.0, 3.0])
    assert res_no_pivot["success"] is False
    assert "not readable" in res_no_pivot["message"]

    res_no_bbox = action(node_name="no_bbox", align="center")
    assert res_no_bbox["success"] is False
    assert "bounding box" in res_no_bbox["message"]

    res_no_tm = action(node_name="no_tm", position=[1.0, 0.0, 0.0], space="local")
    assert res_no_tm["success"] is False
    assert "transform matrix" in res_no_tm["message"]


def test_set_pivot_tools_yaml_contract_and_executor(monkeypatch):
    tools = yaml.safe_load((SKILL_DIR / "tools.yaml").read_text(encoding="utf-8"))["tools"]
    matches = [tool for tool in tools if tool["name"] == "set_pivot"]
    assert len(matches) == 1
    tool = matches[0]
    assert tool["source_file"] == "action_set_pivot.py"
    assert (SKILL_DIR / tool["source_file"]).is_file()
    assert tool["input_schema"]["additionalProperties"] is False
    assert "node_name" in tool["input_schema"]["properties"]
    assert "node_names" in tool["input_schema"]["properties"]
    assert "position" in tool["input_schema"]["properties"]
    assert "align" in tool["input_schema"]["properties"]
    assert "postcondition" in tool["output_schema"]["properties"]["data"]["properties"]
    assert tool["undo"]["supported"] is True
    assert tool["undo"]["granularity"] == "batch_call"

    rotor = _FakeNode("rotor_exec", 99, pivot=(0.0, 0.0, 0.0))
    _install_fake_pymxs(monkeypatch, [rotor])
    from dcc_mcp_3dsmax._executor import run_skill_script

    result = run_skill_script(
        str(SKILL_DIR / "action_set_pivot.py"),
        {"node_name": "rotor_exec", "position": [0.0, 0.0, 2.5]},
    )
    assert result["success"] is True
    assert result["data"]["postcondition"]["verified"] is True


def test_set_pivot_preserves_exact_whitespace_node_names(monkeypatch):
    trimmed = _FakeNode("hero", 1, pivot=(0.0, 0.0, 0.0))
    padded = _FakeNode(" hero ", 2, pivot=(0.0, 0.0, 0.0))
    _install_fake_pymxs(monkeypatch, [trimmed, padded])
    action = _load_action().main

    res_single = action(node_name=" hero ", position=[1.0, 2.0, 3.0])
    assert res_single["success"] is True
    assert [trimmed.pivot.x, trimmed.pivot.y, trimmed.pivot.z] == [0.0, 0.0, 0.0]
    assert [padded.pivot.x, padded.pivot.y, padded.pivot.z] == [1.0, 2.0, 3.0]

    res_multi = action(node_names=[" hero "], position=[4.0, 5.0, 6.0])
    assert res_multi["success"] is True
    assert [trimmed.pivot.x, trimmed.pivot.y, trimmed.pivot.z] == [0.0, 0.0, 0.0]
    assert [padded.pivot.x, padded.pivot.y, padded.pivot.z] == [4.0, 5.0, 6.0]


def test_set_pivot_deduplicates_relative_offset_references(monkeypatch):
    hero = _FakeNode("hero", 1, pivot=(0.0, 0.0, 0.0))
    _install_fake_pymxs(monkeypatch, [hero])

    result = _load_action().main(
        node_names=["hero", "hero"],
        handles=[1],
        position=[1.0, 0.0, 0.0],
        relative=True,
    )
    assert result["success"] is True
    assert result["data"]["count"] == 1
    assert len(result["data"]["postcondition"]["checks"]) == 1
    assert [hero.pivot.x, hero.pivot.y, hero.pivot.z] == [1.0, 0.0, 0.0]


def test_set_pivot_verifies_against_float32_point3_readback(monkeypatch):
    def _to_f32(value: float) -> float:
        return struct.unpack("f", struct.pack("f", float(value)))[0]

    class _Float32Point3:
        def __init__(self, x: float, y: float, z: float) -> None:
            self.x = _to_f32(x)
            self.y = _to_f32(y)
            self.z = _to_f32(z)

    class _Float32Runtime(_FakeRuntime):
        Point3 = _Float32Point3

    node = _FakeNode("far_node", 42, pivot=(0.0, 0.0, 0.0))
    runtime = _Float32Runtime([node])
    monkeypatch.setitem(sys.modules, "pymxs", types.SimpleNamespace(runtime=runtime))

    result = _load_action().main(node_name="far_node", position=[5000.2, 0.0, 0.0])
    assert result["success"] is True
    assert result["data"]["postcondition"]["verified"] is True
    assert result["data"]["nodes"][0]["requested_pivot"] == [5000.2, 0.0, 0.0]
    assert result["data"]["nodes"][0]["after_pivot"] == [_to_f32(5000.2), 0.0, 0.0]
    assert result["data"]["postcondition"]["checks"][0]["expected_pivot"] == [_to_f32(5000.2), 0.0, 0.0]
    assert result["data"]["postcondition"]["checks"][0]["max_error"] == 0.0
