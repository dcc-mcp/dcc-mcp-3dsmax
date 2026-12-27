"""Offline contract tests for the bundled 3ds Max mesh-ops recipe pack."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple
from unittest.mock import MagicMock

import pytest
from dcc_mcp_core import scan_and_load_strict, yaml_loads
from dcc_mcp_core.recipes import (
    _RecipeSchemaValidator,
    load_recipe_pack,
    register_recipes_tools,
    validate_recipe_inputs,
)

SKILL_DIR = Path(__file__).resolve().parents[1] / "src" / "dcc_mcp_3dsmax" / "skills" / "3dsmax-mesh-ops"
TOOLS_PATH = SKILL_DIR / "tools.yaml"
RECIPES_PATH = SKILL_DIR / "references" / "RECIPES.yaml"

EXPECTED_RECIPES: Set[str] = {
    "triangulate_mesh",
    "cleanup_mesh",
    "combine_meshes",
    "boolean_op",
    "get_poly_count",
    "apply_subdivision",
    "create_proxy_meshes",
    "detach_selected_faces",
    "set_explicit_normals",
    "clear_explicit_normals",
    "assign_smoothing_group",
    "create_mesh",
}

VALID_INPUTS: Dict[str, Dict[str, Any]] = {
    "triangulate_mesh": {"node_names": ["hero_mesh"]},
    "cleanup_mesh": {"node_names": ["hero_mesh"], "weld_threshold": 0.01},
    "combine_meshes": {"target_name": "hero_mesh", "source_names": ["helper_mesh"]},
    "boolean_op": {"base_node": "wall_block", "operands": ["window_opening"], "operation": "subtraction"},
    "get_poly_count": {"node_names": ["hero_mesh"]},
    "apply_subdivision": {"node_names": ["hero_mesh"], "iterations": 2},
    "create_proxy_meshes": {"node_names": ["hero_mesh"], "reduction_percent": 25},
    "detach_selected_faces": {"node_name": "hero_mesh", "face_indices": [1, 2]},
    "set_explicit_normals": {"node_names": ["hero_mesh"], "normal": [0.0, 0.0, 1.0]},
    "clear_explicit_normals": {"node_names": ["hero_mesh"]},
    "assign_smoothing_group": {"node_names": ["hero_mesh"], "smoothing_group": 4},
    "create_mesh": {
        "vertices": [[0.0, 0.0, 0.0], [10.0, 0.0, 0.0], [10.0, 10.0, 0.0]],
        "faces": [[1, 2, 3]],
    },
}

INVALID_CASES: List[Tuple[str, Dict[str, Any], str]] = [
    ("triangulate_mesh", {}, "Missing required input: node_names"),
    ("triangulate_mesh", {"node_names": []}, "fewer than the minimum"),
    ("triangulate_mesh", {"node_names": ["a", "a"]}, "unique"),
    ("cleanup_mesh", {"node_names": ["hero_mesh"], "weld_threshold": -0.1}, "below the minimum"),
    ("combine_meshes", {"target_name": "hero_mesh"}, "Missing required input: source_names"),
    ("combine_meshes", {"target_name": "hero_mesh", "source_names": []}, "fewer than the minimum"),
    (
        "boolean_op",
        {"base_node": "wall", "operands": ["cut"], "operation": "xor"},
        "not one of the allowed options",
    ),
    ("boolean_op", {"base_node": "wall", "operation": "union"}, "Missing required input: operands"),
    ("get_poly_count", {"node_names": ["hero_mesh"], "extra": True}, "Additional properties are not allowed"),
    ("apply_subdivision", {"node_names": ["hero_mesh"], "iterations": 7}, "exceeds the maximum"),
    ("create_proxy_meshes", {"node_names": ["hero_mesh"], "reduction_percent": 0}, "below the minimum"),
    ("detach_selected_faces", {"node_name": "hero_mesh", "face_indices": [0]}, "below the minimum"),
    ("set_explicit_normals", {"node_names": ["hero_mesh"], "normal": [0.0, 1.0]}, "fewer than the minimum"),
    ("clear_explicit_normals", {"handles": [42]}, "Missing required input: node_names"),
    ("assign_smoothing_group", {"node_names": ["hero_mesh"], "smoothing_group": 33}, "exceeds the maximum"),
    ("assign_smoothing_group", {"node_names": ["hero_mesh"], "smoothing_group": 0}, "below the minimum"),
    ("create_mesh", {"vertices": [[0, 0, 0], [1, 0, 0]], "faces": [[1, 2, 3]]}, "fewer than the minimum"),
    (
        "create_mesh",
        {"vertices": [[0, 0, 0], [1, 0, 0], [0, 1, 0]], "faces": [[1, 2]]},
        "fewer than the minimum",
    ),
]


def _published_tools() -> Dict[str, Dict[str, Any]]:
    manifest = yaml_loads(TOOLS_PATH.read_text(encoding="utf-8"))
    return {"3dsmax_mesh_ops__{}".format(tool["name"]): tool for tool in manifest.get("tools", [])}


def _recipe_handlers() -> Dict[str, Any]:
    loaded, skipped = scan_and_load_strict(extra_paths=[str(SKILL_DIR.parent)], dcc_name="3dsmax")
    assert skipped == []

    server = MagicMock()
    handlers: Dict[str, Any] = {}
    server.register_handler.side_effect = lambda name, handler: handlers.__setitem__(name, handler)
    register_recipes_tools(server, skills=loaded, dcc_name="3dsmax")
    return handlers


def _validate_schema(schema: Dict[str, Any], instance: Any) -> List[str]:
    return _RecipeSchemaValidator(schema).validate(instance)


def _materialize_arguments(
    arguments: Dict[str, Any],
    inputs: Dict[str, Any],
    inputs_schema: Dict[str, Any],
) -> Dict[str, Any]:
    properties = inputs_schema.get("properties", {})
    materialized: Dict[str, Any] = {}
    for name, value in arguments.items():
        if isinstance(value, str) and value.startswith("${") and value.endswith("}"):
            param = value[2:-1]
            if param in inputs:
                materialized[name] = inputs[param]
            else:
                materialized[name] = properties[param]["default"]
        else:
            materialized[name] = value
    return materialized


def _sample_node(name: str = "hero_mesh", verts: int = 8, edges: int = 12, faces: int = 6) -> Dict[str, Any]:
    return {
        "node": {"node_name": name, "object_id": 42, "class_name": "Editable_Poly"},
        "vertex_count": verts,
        "edge_count": edges,
        "face_count": faces,
    }


def _sample_receipt(recipe_name: str) -> Dict[str, Any]:
    data: Dict[str, Any]
    if recipe_name == "combine_meshes":
        data = {"target": _sample_node("hero_mesh"), "sources": [_sample_node("helper_mesh")], "warnings": []}
    elif recipe_name == "boolean_op":
        data = {
            "node": {"node_name": "boolean_result", "object_id": 99, "class_name": "ProBoolean"},
            "boolean_class": "ProBoolean",
            "operation": "subtraction",
            "operands": [
                {"node_name": "wall_block", "object_id": 1},
                {"node_name": "window_opening", "object_id": 2},
            ],
            "operand_count": 2,
        }
    elif recipe_name == "get_poly_count":
        data = {"nodes": [_sample_node("hero_mesh")], "count": 1}
    elif recipe_name == "create_proxy_meshes":
        data = {"proxies": [_sample_node("hero_mesh_proxy")], "count": 1, "warnings": []}
    elif recipe_name == "detach_selected_faces":
        data = {"source": _sample_node("hero_mesh"), "detached": _sample_node("DetachedMesh"), "warnings": []}
    elif recipe_name == "assign_smoothing_group":
        data = {
            "nodes": [
                {
                    "node": {"node_name": "hero_mesh", "object_id": 42, "class_name": "Editable_Poly"},
                    "face_count": 6,
                    "groups": {"4": 6},
                }
            ],
            "warnings": [],
        }
    elif recipe_name == "create_mesh":
        data = {
            "node": {"node_name": "panel", "object_id": 100, "class_name": "Editable_Poly"},
            "vertex_count": 3,
            "edge_count": 3,
            "face_count": 1,
            "requested_face_count": 1,
            "triangulated_faces": [],
        }
    else:
        data = {"nodes": [_sample_node("hero_mesh")], "warnings": []}
    return {"success": True, "status": "success", "message": "ok", "data": data}


def test_recipe_pack_loads_with_expected_metadata() -> None:
    pack = load_recipe_pack(str(RECIPES_PATH), skill_name="3dsmax-mesh-ops")
    assert {item.name for item in pack} == EXPECTED_RECIPES
    for item in pack:
        assert item.dcc == "3dsmax"
        assert item.toolset_profiles == ["mesh-ops"]
        assert item.steps


def test_all_routed_tools_are_published_in_3dsmax_mesh_ops_and_schemas_match() -> None:
    published = _published_tools()
    pack = load_recipe_pack(str(RECIPES_PATH), skill_name="3dsmax-mesh-ops")

    routed: Set[str] = set()
    for recipe in pack:
        required_inputs = set(recipe.inputs_schema.get("required", []))
        properties = recipe.inputs_schema.get("properties", {})

        for step in recipe.steps or []:
            tool_name = step["tool"]
            routed.add(tool_name)
            assert tool_name in published, "Routed tool not published in 3dsmax-mesh-ops: {}".format(tool_name)

            tool_contract = published[tool_name]
            for value in (step.get("arguments") or {}).values():
                if isinstance(value, str) and value.startswith("${") and value.endswith("}"):
                    param = value[2:-1]
                    assert param in properties, "Unregistered placeholder ${{{}}} in {}".format(param, recipe.name)
                    assert param in required_inputs or "default" in properties[param], (
                        "Placeholder ${{{}}} in {} is neither required nor defaulted".format(param, recipe.name)
                    )

            materialized = _materialize_arguments(
                step.get("arguments") or {},
                VALID_INPUTS[recipe.name],
                recipe.inputs_schema,
            )
            errors = _validate_schema(tool_contract["input_schema"], materialized)
            assert errors == [], "Materialized args failed {} schema: {}".format(tool_name, errors)

            # Verify default-only payloads also satisfy the tool input schema.
            minimal_inputs = {k: v for k, v in VALID_INPUTS[recipe.name].items() if k in required_inputs}
            minimal_args = _materialize_arguments(
                step.get("arguments") or {},
                minimal_inputs,
                recipe.inputs_schema,
            )
            minimal_errors = _validate_schema(tool_contract["input_schema"], minimal_args)
            assert minimal_errors == [], "Defaulted args failed {} schema: {}".format(tool_name, minimal_errors)

        receipt = _sample_receipt(recipe.name)
        receipt_errors = _validate_schema(recipe.output_contract, receipt)
        assert receipt_errors == [], "Receipt failed {} output_contract: {}".format(recipe.name, receipt_errors)
        if len(recipe.steps or []) == 1:
            final_tool = published[recipe.steps[0]["tool"]]
            if "output_schema" in final_tool:
                tool_out_errors = _validate_schema(final_tool["output_schema"], receipt)
                assert tool_out_errors == [], "Receipt failed {} output_schema: {}".format(recipe.name, tool_out_errors)

    assert routed <= set(published)


def test_recipes_are_discoverable_and_applicable_through_core_handlers() -> None:
    handlers = _recipe_handlers()

    listed = handlers["recipes__list"](json.dumps({"skill": "3dsmax-mesh-ops"}))
    assert listed["success"] is True
    assert {recipe["name"] for recipe in listed["context"]["recipes"]} == EXPECTED_RECIPES

    search = handlers["recipes__search"](json.dumps({"query": "turbosmooth", "dcc": "3dsmax"}))
    assert search["success"] is True
    assert [recipe["name"] for recipe in search["context"]["recipes"]] == ["apply_subdivision"]

    triangulate_search = handlers["recipes__search"](json.dumps({"query": "triangulate", "dcc": "3dsmax"}))
    assert triangulate_search["success"] is True
    assert "triangulate_mesh" in [recipe["name"] for recipe in triangulate_search["context"]["recipes"]]

    fetched = handlers["recipes__get"](json.dumps({"skill": "3dsmax-mesh-ops", "anchor": "boolean_op"}))
    assert fetched["success"] is True
    assert fetched["context"]["recipe"]["name"] == "boolean_op"

    for recipe_name, payload in VALID_INPUTS.items():
        validated = handlers["recipes__validate"](
            json.dumps({"skill": "3dsmax-mesh-ops", "recipe": recipe_name, "inputs": payload})
        )
        assert validated["success"] is True, recipe_name
        assert validated["context"]["valid"] is True, (recipe_name, validated["context"]["errors"])

        applied = handlers["recipes__apply"](
            json.dumps({"skill": "3dsmax-mesh-ops", "recipe": recipe_name, "inputs": payload})
        )
        assert applied["success"] is True, recipe_name
        assert applied["context"]["inputs"] == payload
        assert applied["context"]["steps"]


@pytest.mark.parametrize(("recipe_name", "payload", "expected_fragment"), INVALID_CASES)
def test_invalid_inputs_are_rejected(recipe_name: str, payload: Dict[str, Any], expected_fragment: str) -> None:
    handlers = _recipe_handlers()
    pack = {item.name: item.to_dict() for item in load_recipe_pack(str(RECIPES_PATH), skill_name="3dsmax-mesh-ops")}

    direct_errors = validate_recipe_inputs(pack[recipe_name], payload)
    assert direct_errors, "Expected validation errors for {}: {}".format(recipe_name, payload)
    assert any(expected_fragment in error for error in direct_errors), direct_errors

    applied = handlers["recipes__apply"](
        json.dumps({"skill": "3dsmax-mesh-ops", "recipe": recipe_name, "inputs": payload})
    )
    assert applied["success"] is False
    assert applied["message"] == "Recipe inputs are invalid."


def test_invalid_input_values_are_not_echoed() -> None:
    handlers = _recipe_handlers()
    sentinel = "do-not-echo-this-value"

    invalid = handlers["recipes__apply"](
        json.dumps(
            {
                "skill": "3dsmax-mesh-ops",
                "recipe": "apply_subdivision",
                "inputs": {"node_names": ["hero_mesh"], "iterations": sentinel},
            }
        )
    )
    assert invalid["success"] is False
    assert sentinel not in json.dumps(invalid)


def test_output_contracts_reject_failed_or_incomplete_envelopes() -> None:
    pack = {item.name: item for item in load_recipe_pack(str(RECIPES_PATH), skill_name="3dsmax-mesh-ops")}

    for recipe_name, recipe in pack.items():
        valid = _sample_receipt(recipe_name)
        assert _validate_schema(recipe.output_contract, valid) == []

        failed = dict(valid, success=False, status="error")
        assert _validate_schema(recipe.output_contract, failed), recipe_name

        missing_data = {key: value for key, value in valid.items() if key != "data"}
        assert _validate_schema(recipe.output_contract, missing_data), recipe_name

    boolean_contract = pack["boolean_op"].output_contract
    bad_boolean = _sample_receipt("boolean_op")
    bad_boolean["data"] = dict(bad_boolean["data"], operand_count=1)
    assert _validate_schema(boolean_contract, bad_boolean)

    poly_contract = pack["get_poly_count"].output_contract
    bad_poly = _sample_receipt("get_poly_count")
    bad_poly["data"] = dict(bad_poly["data"], nodes=[])
    assert _validate_schema(poly_contract, bad_poly)
