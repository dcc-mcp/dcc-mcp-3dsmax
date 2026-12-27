"""Apply a material to objects in 3ds Max."""

# Import future modules
from __future__ import annotations

# Import local modules
import hashlib

from dcc_mcp_3dsmax._material_utils import (
    _is_undefined,
    _same_material,
    assign_material,
    find_material,
    material_error,
    material_success,
)
from dcc_mcp_3dsmax._scene_utils import iter_scene_nodes
from dcc_mcp_3dsmax.api import get_runtime, with_max


def _apply_slots(rt, name, targets, slots):
    if not targets or len(targets) != 1 or not isinstance(slots, list) or not 1 <= len(slots) <= 64:
        return material_error("Specify one named node and 1-64 ordered submaterials")
    matches = [node for node in iter_scene_nodes(rt) if str(node.name) == targets[0]]
    if len(matches) != 1 or not _is_undefined(matches[0].material):
        return material_error("Expected one unassigned node")
    node = matches[0]
    mesh = None
    try:
        mesh = rt.snapshotAsMesh(node)
        if mesh is None:
            return material_error("Could not snapshot node as mesh")
        face_count = int(mesh.numFaces)
        if not 0 < face_count <= 100000:
            return material_error("Unsupported face count")
        groups = [bytearray() for _ in slots]
        for i in range(face_count):
            index = int(rt.getFaceMatID(mesh, i + 1)) - 1
            if not 0 <= index < len(slots):
                return material_error("Face ID outside supplied slots")
            groups[index].extend(i.to_bytes(4, "little"))
    except Exception as exc:
        return material_error("Could not inspect node faces: {}".format(exc))
    finally:
        if mesh is not None:
            delete = getattr(rt, "delete", None)
            if callable(delete):
                try:
                    delete(mesh)
                except Exception:  # noqa: BLE001 - best-effort TriMesh release.
                    pass
    for slot, indices in zip(slots, groups):
        rgb = slot.get("diffuse")
        if not indices or hashlib.sha256(indices).hexdigest() != slot.get("indices_sha256"):
            return material_error("Face membership changed or slot missing")
        if (
            not slot.get("name")
            or not isinstance(rgb, list)
            or len(rgb) != 3
            or not all(type(v) is int and 0 <= v <= 255 for v in rgb)
        ):
            return material_error("Expected a named RGB slot")
    multi = rt.MultiMaterial(numsubs=len(slots))
    multi.name = name
    for i, slot in enumerate(slots):
        child = rt.StandardMaterial()
        child.name = slot["name"]
        child.diffuse = rt.color(*slot["diffuse"])
        multi.materialList[i] = child
        actual = multi.materialList[i]
        if (
            int(multi.materialIDList[i]) != i + 1
            or actual.name != child.name
            or any(
                abs(a - b) > 0.51
                for a, b in zip((actual.diffuse.r, actual.diffuse.g, actual.diffuse.b), slot["diffuse"])
            )
        ):
            return material_error("Submaterial verification failed")
    import pymxs

    with pymxs.undo(True, "Assign verified face materials"):
        node.material = multi
    if not _same_material(getattr(node, "material", None), multi):
        return material_error("Material assignment not retained")
    return material_success("Applied verified face materials", applied_count=1, slots=slots, node_name=node.name)


@with_max
def main(material_name: str = None, node_names: list = None, face_slots: list = None) -> dict:
    """Apply a material to specified objects or selection.

    Nodes that cannot be resolved and nodes whose assignment the host did not
    keep are reported instead of being dropped from the count, so
    ``applied_count`` always means \"nodes that verify as carrying the
    material\".

    Returns
    -------
    dict
        The action response.
    """
    if not material_name:
        return material_error("material_name is required")

    rt = get_runtime()
    if face_slots is not None:
        return _apply_slots(rt, material_name, node_names, face_slots)

    mat = find_material(rt, material_name)

    if mat is None:
        return material_error("Material not found", material_name=material_name)

    # Get target nodes
    skipped = []
    if node_names:
        nodes = []
        for node_name in node_names:
            node = rt.getNodeByName(node_name)
            if node is None:
                skipped.append(str(node_name))
                continue
            nodes.append(node)
    else:
        # Use current selection
        nodes = list(rt.selection)

    if not nodes:
        return material_error("No nodes to apply material to", material_name=material_name, skipped=skipped)

    applied, errors = assign_material(nodes, mat)
    data = {
        "material_name": material_name,
        "applied": applied,
        "applied_count": len(applied),
        "requested_count": len(nodes),
        "skipped": skipped,
        "errors": errors,
    }
    if errors or skipped:
        return material_error("Could not apply the material to every requested node", **data)
    return material_success("Applied material '{}' to {} node(s)".format(material_name, len(applied)), **data)
