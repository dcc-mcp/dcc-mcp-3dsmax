"""Read-only native Cloth simulation capability probe."""

from __future__ import annotations

from typing import Any, Dict, Optional

from dcc_mcp_3dsmax._cloth_capability import inspect_cloth_capability
from dcc_mcp_3dsmax._rigging_utils import resolve_rig_targets
from dcc_mcp_3dsmax.api import get_runtime, with_max


@with_max
def main(
    node_names: Optional[list] = None,
    handles: Optional[list] = None,
    use_selection: bool = False,
    property_names: Optional[list] = None,
) -> Dict[str, Any]:
    """Inspect explicit or selected nodes for native Cloth simulation support."""
    rt = get_runtime()
    targets = resolve_rig_targets(rt, node_names=node_names, handles=handles, use_selection=use_selection)
    if not targets.get("success"):
        return targets
    return inspect_cloth_capability(rt, targets["objects"], property_names=property_names)
