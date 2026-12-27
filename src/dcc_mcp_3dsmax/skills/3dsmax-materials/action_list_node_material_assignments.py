"""List node material assignments."""

from __future__ import annotations

import hashlib
from typing import Any, Dict, Optional

from dcc_mcp_3dsmax._material_utils import material_error, material_identity, material_success, resolve_material_targets
from dcc_mcp_3dsmax._scene_utils import iter_scene_nodes, node_identity
from dcc_mcp_3dsmax.api import get_runtime, with_max


def _face_ids(rt, node, limit):
    """Read IDs from an evaluated copy. Never collapse or convert the live object."""
    mesh = None
    try:
        mesh = rt.snapshotAsMesh(node)
        if mesh is None:
            return {"complete": False, "error": "snapshotAsMesh returned no mesh"}
        total = int(mesh.numFaces)
        counts = {}
        groups = {}
        for index in range(1, min(total, limit) + 1):
            key = str(int(rt.getFaceMatID(mesh, index)))
            counts[key] = counts.get(key, 0) + 1
            groups.setdefault(key, bytearray()).extend((index - 1).to_bytes(4, "little"))
        return {
            "total": total,
            "sampled": min(total, limit),
            "complete": total <= limit,
            "counts": counts,
            "indices_sha256": {k: hashlib.sha256(v).hexdigest() for k, v in groups.items()},
        }
    except Exception as exc:
        return {"complete": False, "error": str(exc)}
    finally:
        if mesh is not None:
            delete = getattr(rt, "delete", None)
            if callable(delete):
                try:
                    delete(mesh)
                except Exception:  # noqa: BLE001 - best-effort TriMesh release.
                    pass


@with_max
def main(
    node_names: Optional[list] = None,
    handles: Optional[list] = None,
    use_selection: bool = False,
    face_limit: int = 0,
) -> Dict[str, Any]:
    """List material assignments for explicit targets, selection, or the whole scene."""
    if type(face_limit) is not int or not 0 <= face_limit <= 100000:
        return material_error("face_limit must be between 0 and 100000")
    if face_limit and (use_selection or not (node_names or handles)):
        return material_error("Face ID inspection needs an explicit target without use_selection")
    rt = get_runtime()
    if not node_names and not handles and not use_selection:
        nodes = iter_scene_nodes(rt)
    else:
        targets = resolve_material_targets(rt, node_names=node_names, handles=handles, use_selection=use_selection)
        if not targets.get("success"):
            return targets
        nodes = targets["objects"]
    if face_limit and len(nodes) != 1:
        return material_error("Face ID inspection needs one target")
    rows = []
    for node in nodes:
        material = getattr(node, "material", None)
        rows.append(
            {"node": node_identity(node), "material": material_identity(material) if material is not None else None}
        )
        if face_limit:
            rows[-1]["face_ids"] = _face_ids(rt, node, face_limit)
    return material_success("Listed node material assignments", assignments=rows, count=len(rows))
