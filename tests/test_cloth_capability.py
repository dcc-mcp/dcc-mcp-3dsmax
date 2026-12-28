"""Unit tests for the read-only native Cloth capability probe."""

from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path
from typing import Any, Dict, List

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
SKILL_DIR = SRC_DIR / "dcc_mcp_3dsmax" / "skills" / "3dsmax-rigging"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


def _load_action():
    path = SKILL_DIR / "action_get_cloth_capability.py"
    spec = importlib.util.spec_from_file_location("action_get_cloth_capability_test", str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class _FakeModifier:
    def __init__(self, name: str, **attrs: Any) -> None:
        self.name = name
        self.enabled = True
        for key, value in attrs.items():
            setattr(self, key, value)


class _ClothModifier(_FakeModifier):
    def __init__(self, name: str = "Cloth", **attrs: Any) -> None:
        super().__init__(name, **attrs)
        self.called: List[str] = []

    def simulate(self):
        self.called.append("simulate")
        raise AssertionError("simulate must never be called by get_cloth_capability")

    def bake(self):
        self.called.append("bake")
        raise AssertionError("bake must never be called by get_cloth_capability")

    def resetState(self):  # noqa: N802 - mirrors 3ds Max naming
        self.called.append("resetState")
        raise AssertionError("resetState must never be called by get_cloth_capability")


class _UnreadableNodesCloth(_FakeModifier):
    @property
    def clothNodes(self):  # noqa: N802 - mirrors 3ds Max naming
        raise RuntimeError("host denied clothNodes read")


class _FakeNode:
    def __init__(self, name: str, handle: int, modifiers: List[Any] = None, class_name: str = "Editable_Poly") -> None:
        self.name = name
        self.handle = handle
        self.className = class_name
        self.parent = None
        self.isHidden = False
        self.modifiers = list(modifiers or [])


class _FakeRuntime:
    def __init__(self, nodes: List[_FakeNode], *, selection: List[_FakeNode] = None, expose_cloth: bool = True) -> None:
        self.objects = list(nodes)
        self.selection = list(selection if selection is not None else nodes[:1])
        self.add_modifier_calls = 0
        if expose_cloth:
            self.Cloth = object()

    def getNodeByName(self, name: str):  # noqa: N802 - mirrors pymxs naming
        for node in self.objects:
            if node.name == name:
                return node
        return None

    def addModifier(self, node: Any, modifier: Any) -> None:  # noqa: N802 - mirrors pymxs naming
        self.add_modifier_calls += 1
        raise AssertionError("addModifier must never be called by get_cloth_capability")


def _install_runtime(monkeypatch, runtime: _FakeRuntime) -> _FakeRuntime:
    monkeypatch.setitem(sys.modules, "pymxs", types.SimpleNamespace(runtime=runtime))
    return runtime


def test_cloth_capability_reports_unavailable_when_host_lacks_cloth(monkeypatch):
    skin_node = _FakeNode("hero_skin", 10, [_FakeModifier("Skin")])
    runtime = _install_runtime(monkeypatch, _FakeRuntime([skin_node], expose_cloth=False))

    result = _load_action().main(use_selection=True)

    assert result["success"] is True
    data = result["data"]
    assert data["capability_status"] == "unavailable"
    assert data["host_available"] is False
    assert data["inferred_from_motion"] is False
    assert data["native_version"] is None
    assert data["simulation_range"] is None
    assert data["cloth_nodes"] is None
    assert data["collider_nodes"] is None
    assert set(data["unreadable"].keys()) >= {"native_version", "simulation_range", "cloth_nodes", "collider_nodes"}
    assert data["nodes"][0]["status"] == "unavailable"
    assert data["nodes"][0]["has_skin_modifier"] is True
    assert data["nodes"][0]["has_cloth_modifier"] is False
    assert runtime.add_modifier_calls == 0


def test_cloth_capability_reports_unsupported_for_plain_skin_node(monkeypatch):
    skin_node = _FakeNode("animated_skin", 11, [_FakeModifier("Skin")])
    runtime = _install_runtime(monkeypatch, _FakeRuntime([skin_node], expose_cloth=True))
    original_selection = list(runtime.selection)

    result = _load_action().main(node_names=["animated_skin"])

    assert result["success"] is True
    data = result["data"]
    assert data["capability_status"] == "unsupported"
    assert data["host_available"] is True
    assert data["inferred_from_motion"] is False
    assert data["simulation_range"] is None
    assert data["cloth_nodes"] is None
    assert data["collider_nodes"] is None
    assert data["operations"] == {"simulate": False, "bake": False, "reset": False, "cache": False}
    node = data["nodes"][0]
    assert node["status"] == "unsupported"
    assert node["has_skin_modifier"] is True
    assert node["has_cloth_modifier"] is False
    assert node["modifier_stack"][0]["is_skin"] is True
    assert node["modifier_stack"][0]["is_cloth"] is False
    assert runtime.selection == original_selection
    assert runtime.add_modifier_calls == 0


def test_cloth_capability_reports_supported_with_metadata_and_zero_side_effects(monkeypatch):
    drape = _FakeNode("cape_mesh", 20)
    collider = _FakeNode("body_collider", 21)
    cloth_mod = _ClothModifier(
        "Cloth",
        version="2024.1",
        simStartFrame=0,
        simEndFrame=100,
        clothNodes=[drape],
        collisionNodes=[collider],
        cacheFile="cape.mcx",
    )
    drape.modifiers = [cloth_mod, _FakeModifier("Skin")]
    runtime = _install_runtime(monkeypatch, _FakeRuntime([drape, collider], selection=[drape], expose_cloth=True))

    result = _load_action().main(use_selection=True)

    assert result["success"] is True
    data = result["data"]
    assert data["capability_status"] == "supported"
    assert data["host_available"] is True
    assert data["native_version"] == "2024.1"
    assert data["simulation_range"] == {"start": 0, "end": 100}
    assert data["cloth_nodes"][0]["node_name"] == "cape_mesh"
    assert data["collider_nodes"][0]["node_name"] == "body_collider"
    assert data["operations"] == {"simulate": True, "bake": True, "reset": True, "cache": True}
    assert "simulate" in data["detected_methods"]["simulate"]
    assert "bake" in data["detected_methods"]["bake"]
    assert "resetState" in data["detected_methods"]["reset"]
    assert "cacheFile" in data["detected_methods"]["cache"]
    assert cloth_mod.called == []
    assert runtime.add_modifier_calls == 0
    assert runtime.selection == [drape]
    assert len(drape.modifiers) == 2


def test_cloth_capability_reports_unreadable_fields_honestly(monkeypatch):
    cloth_mod = _UnreadableNodesCloth("Cloth")
    node = _FakeNode("partial_cloth", 30, [cloth_mod])
    _install_runtime(monkeypatch, _FakeRuntime([node], expose_cloth=True))

    result = _load_action().main(handles=[30])

    assert result["success"] is True
    data = result["data"]
    assert data["capability_status"] == "supported"
    assert data["native_version"] is None
    assert data["simulation_range"] is None
    assert data["cloth_nodes"] is None
    assert data["collider_nodes"] is None
    node_unreadable = data["nodes"][0]["cloth_modifiers"][0]["unreadable"]
    assert "host denied clothNodes read" in node_unreadable["cloth_nodes"]
    assert "version" in node_unreadable["native_version"].lower()
    assert "simulation" in node_unreadable["simulation_range"].lower()
    assert "collider" in node_unreadable["collider_nodes"].lower()


def test_cloth_capability_distinguishes_mixed_skin_and_cloth_nodes(monkeypatch):
    skin_node = _FakeNode("rig_skin", 40, [_FakeModifier("Skin")])
    cloth_node = _FakeNode("rig_cloth", 41, [_ClothModifier("Cloth", simStartFrame=1, simEndFrame=50)])
    _install_runtime(monkeypatch, _FakeRuntime([skin_node, cloth_node], expose_cloth=True))

    result = _load_action().main(node_names=["rig_skin", "rig_cloth"])

    assert result["success"] is True
    data = result["data"]
    assert data["capability_status"] == "supported"
    by_name = {row["node"]["node_name"]: row for row in data["nodes"]}
    assert by_name["rig_skin"]["status"] == "unsupported"
    assert by_name["rig_cloth"]["status"] == "supported"


def test_cloth_capability_errors_on_empty_selection_and_missing_node(monkeypatch):
    node = _FakeNode("box", 50)
    _install_runtime(monkeypatch, _FakeRuntime([node], selection=[], expose_cloth=True))

    empty_sel = _load_action().main(use_selection=True)
    missing = _load_action().main(node_names=["does_not_exist"])

    assert empty_sel["success"] is False
    assert missing["success"] is False


def test_cloth_capability_tool_declaration_is_read_only():
    tools_yaml = SKILL_DIR / "tools.yaml"
    data = yaml.safe_load(tools_yaml.read_text(encoding="utf-8"))
    matches: List[Dict[str, Any]] = [entry for entry in data["tools"] if entry.get("name") == "get_cloth_capability"]
    assert len(matches) == 1
    tool = matches[0]
    assert tool["source_file"] == "action_get_cloth_capability.py"
    assert tool["read_only"] is True
    assert tool["destructive"] is False
    assert tool["idempotent"] is True
    assert tool["annotations"]["read_only_hint"] is True
    assert tool["annotations"]["destructive_hint"] is False
    assert tool["annotations"]["idempotent_hint"] is True
    assert tool["side_effects"]["creates"] is False
    assert tool["side_effects"]["modifies"] is False
    assert tool["side_effects"]["deletes"] is False
    assert tool["side_effects"]["file_output"] is False
