"""Guard against unregistered duplicate tool names across bundled 3ds Max skills."""

from __future__ import annotations

import collections
from pathlib import Path
from typing import Dict, List, Set, Tuple

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
BUNDLED_SKILLS_DIR = REPO_ROOT / "src" / "dcc_mcp_3dsmax" / "skills"

# Existing cross-skill tool name overlaps retained for backwards compatibility
# because each pair exposes a different action signature or payload contract.
# Do not add new entries here; give new tools distinct unqualified names.
ALLOWED_DUPLICATE_TOOL_NAMES = {
    "capture_viewport": frozenset({"3dsmax-render", "3dsmax-viewport"}),
    "import_to_scene": frozenset({"3dsmax-asset-import", "3dsmax-import-to-scene"}),
    "list_cameras": frozenset({"3dsmax-camera-lighting", "3dsmax-scene"}),
}  # type: Dict[str, Set[str]]


def _collect_tool_names() -> Dict[str, List[str]]:
    by_name = collections.defaultdict(list)  # type: Dict[str, List[str]]
    for tools_yaml in sorted(BUNDLED_SKILLS_DIR.glob("*/tools.yaml")):
        skill_name = tools_yaml.parent.name
        data = yaml.safe_load(tools_yaml.read_text(encoding="utf-8")) or {}
        for entry in data.get("tools") or []:
            if isinstance(entry, dict):
                name = entry.get("name")
                if name:
                    by_name[str(name)].append(skill_name)
    return by_name


def test_no_unregistered_duplicate_tool_names_across_bundled_skills() -> None:
    by_name = _collect_tool_names()
    assert by_name, "Expected bundled skill tools.yaml files to declare tools"

    observed_duplicates = {
        name: frozenset(skills)
        for name, skills in sorted(by_name.items())
        if len(skills) > 1
    }

    unexpected = {
        name: sorted(skills)
        for name, skills in observed_duplicates.items()
        if ALLOWED_DUPLICATE_TOOL_NAMES.get(name) != skills
    }
    stale_allowlist = sorted(
        name
        for name in ALLOWED_DUPLICATE_TOOL_NAMES
        if name not in observed_duplicates
    )

    assert not unexpected, (
        "Found unregistered cross-skill duplicate tool names: {!r}. "
        "Prefer unique tool names across bundled skills."
    ).format(unexpected)
    assert not stale_allowlist, (
        "Stale entries in ALLOWED_DUPLICATE_TOOL_NAMES (no longer duplicated): {!r}"
    ).format(stale_allowlist)


def test_no_duplicate_tool_names_within_single_skill() -> None:
    within_skill_dups = []  # type: List[Tuple[str, str]]
    for tools_yaml in sorted(BUNDLED_SKILLS_DIR.glob("*/tools.yaml")):
        skill_name = tools_yaml.parent.name
        data = yaml.safe_load(tools_yaml.read_text(encoding="utf-8")) or {}
        seen = set()  # type: Set[str]
        for entry in data.get("tools") or []:
            if isinstance(entry, dict):
                name = entry.get("name")
                if name:
                    name_str = str(name)
                    if name_str in seen:
                        within_skill_dups.append((skill_name, name_str))
                    seen.add(name_str)

    assert not within_skill_dups, (
        "Found duplicate tool names within the same skill tools.yaml: {!r}"
    ).format(within_skill_dups)


def test_no_stale_root_import_to_scene_copy() -> None:
    stale_dir = REPO_ROOT / "skills" / "3dsmax-import-to-scene"
    assert not stale_dir.exists(), (
        "Stale root copy {} should remain removed; authoritative skill lives under "
        "src/dcc_mcp_3dsmax/skills/3dsmax-import-to-scene/"
    ).format(stale_dir)
