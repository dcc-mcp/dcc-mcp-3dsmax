"""Render a deterministic N-frame turntable orbit sequence in 3ds Max."""

from __future__ import annotations

import math
import os
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from dcc_mcp_3dsmax._camera_light_utils import (
    _append_scene_object,
    _construct_runtime_object,
    _delete_node,
    _node_handle_is_absent,
    _point3,
    _set_name,
    _set_node_position,
    _set_optional_attr,
)
from dcc_mcp_3dsmax._lookdev_utils import get_display_view_transform
from dcc_mcp_3dsmax._render_utils import (
    IMAGE_EXTENSIONS,
    _atomic_capture_target,
    _same_node,
    apply_runtime_setting,
    artifact_info,
    current_renderer,
    render_error,
    render_success,
    set_render_output,
    set_resolution,
)
from dcc_mcp_3dsmax._scene_utils import (
    is_camera_node,
    iter_scene_nodes,
    node_bounding_box,
    node_identity,
    point3_to_list,
    resolve_node_object,
)
from dcc_mcp_3dsmax.api import get_runtime, with_max

MIN_FRAMES = 1
MAX_FRAMES = 120
MIN_ELEVATION_DEG = -89.0
MAX_ELEVATION_DEG = 89.0
DEFAULT_FRAME_COUNT = 8
DEFAULT_ELEVATION_DEG = 15.0
DEFAULT_START_ANGLE_DEG = 0.0
DEFAULT_IMAGE_FORMAT = "png"
DEFAULT_FILENAME_PREFIX = "turntable"
DEFAULT_CAMERA_PREFIX = "_turntable_cam"
MIN_AUTO_RADIUS = 1.0
AUTO_RADIUS_MARGIN = 1.15
DEFAULT_FRAMING_FOV_DEG = 45.0
_UNSET = object()


def _is_finite_number(value: Any) -> bool:
    if isinstance(value, bool):
        return False
    try:
        return math.isfinite(float(value))
    except (TypeError, ValueError):
        return False


def _validate_vector3(value: Any, name: str) -> Tuple[Optional[List[float]], Optional[Dict[str, Any]]]:
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes)) or len(value) != 3:
        return None, render_error("{} must be a 3-element numeric sequence".format(name), field=name)
    out = []  # type: List[float]
    for item in value:
        if not _is_finite_number(item):
            return None, render_error("{} entries must be finite numbers".format(name), field=name, value=item)
        out.append(float(item))
    return out, None


def _sanitize_prefix(prefix: str, field: str) -> Tuple[Optional[str], Optional[Dict[str, Any]]]:
    if not isinstance(prefix, str) or not prefix.strip():
        return None, render_error("{} must be a non-empty string".format(field), field=field)
    cleaned = prefix.strip()
    if "/" in cleaned or "\\" in cleaned or ".." in cleaned:
        return None, render_error(
            "{} must not contain path separators or traversal segments".format(field),
            field=field,
            value=prefix,
        )
    return cleaned, None


def _bbox_center_and_radius(bbox_min: Sequence[float], bbox_max: Sequence[float]) -> Tuple[List[float], float]:
    center = [
        0.5 * (float(bbox_min[0]) + float(bbox_max[0])),
        0.5 * (float(bbox_min[1]) + float(bbox_max[1])),
        0.5 * (float(bbox_min[2]) + float(bbox_max[2])),
    ]
    dx = float(bbox_max[0]) - float(bbox_min[0])
    dy = float(bbox_max[1]) - float(bbox_min[1])
    dz = float(bbox_max[2]) - float(bbox_min[2])
    half_diag = 0.5 * math.sqrt(dx * dx + dy * dy + dz * dz)
    return center, half_diag


def _resolve_output_aspect_ratio(
    runtime: Any,
    width: Optional[int],
    height: Optional[int],
) -> float:
    """Resolve display aspect ratio ``(width * pixel_aspect) / height``."""
    raw_w = width if width is not None else getattr(runtime, "renderWidth", None)
    raw_h = height if height is not None else getattr(runtime, "renderHeight", None)
    raw_pa = getattr(runtime, "renderPixelAspect", 1.0)
    try:
        w = float(raw_w)
        h = float(raw_h)
    except (TypeError, ValueError):
        return 1.0
    if not (math.isfinite(w) and math.isfinite(h) and w > 0.0 and h > 0.0):
        return 1.0
    try:
        pa = float(raw_pa)
    except (TypeError, ValueError):
        pa = 1.0
    if not (math.isfinite(pa) and pa > 0.0):
        pa = 1.0
    return (w * pa) / h


def compute_auto_radius(
    bbox_min: Sequence[float],
    bbox_max: Sequence[float],
    *,
    fov_deg: float = DEFAULT_FRAMING_FOV_DEG,
    aspect_ratio: Optional[float] = None,
) -> float:
    """Compute a deterministic orbit radius that frames the bounding sphere.

    ``fov_deg`` is treated as horizontal FOV. When ``aspect_ratio`` (display
    ``width * pixel_aspect / height``) is greater than ``1.0``, vertical FOV is
    narrower and is used for framing so corners stay inside the frame.
    """
    _center, half_diag = _bbox_center_and_radius(bbox_min, bbox_max)
    if half_diag <= 0.0:
        return MIN_AUTO_RADIUS
    if not _is_finite_number(fov_deg) or not (0.0 < float(fov_deg) < 180.0):
        raise ValueError("fov_deg must be a finite number strictly between 0 and 180")
    half_hfov_rad = math.radians(float(fov_deg) * 0.5)
    limiting_half_fov_rad = half_hfov_rad
    if aspect_ratio is not None and _is_finite_number(aspect_ratio):
        aspect = float(aspect_ratio)
        if aspect > 1.0:
            limiting_half_fov_rad = min(half_hfov_rad, math.atan(math.tan(half_hfov_rad) / aspect))
    distance = (half_diag / math.sin(limiting_half_fov_rad)) * AUTO_RADIUS_MARGIN
    return max(distance, MIN_AUTO_RADIUS)


def compute_turntable_orbit_poses(
    center: Sequence[float],
    *,
    radius: float,
    frame_count: int,
    elevation_deg: float = DEFAULT_ELEVATION_DEG,
    start_angle_deg: float = DEFAULT_START_ANGLE_DEG,
) -> List[Dict[str, Any]]:
    """Compute deterministic Z-up right-handed orbit camera poses around ``center``."""
    cx, cy, cz = float(center[0]), float(center[1]), float(center[2])
    el_rad = math.radians(float(elevation_deg))
    cos_el = math.cos(el_rad)
    sin_el = math.sin(el_rad)
    step_deg = 360.0 / float(frame_count)

    poses = []  # type: List[Dict[str, Any]]
    for index in range(frame_count):
        azimuth_deg = float(start_angle_deg) + step_deg * float(index)
        az_rad = math.radians(azimuth_deg)
        px = cx + float(radius) * cos_el * math.cos(az_rad)
        py = cy + float(radius) * cos_el * math.sin(az_rad)
        pz = cz + float(radius) * sin_el
        dx, dy, dz = cx - px, cy - py, cz - pz
        length = math.sqrt(dx * dx + dy * dy + dz * dz)
        if length > 0.0:
            look_dir = [dx / length, dy / length, dz / length]
        else:
            look_dir = [0.0, 0.0, 0.0]
        poses.append(
            {
                "index": index,
                "angle_deg": round(azimuth_deg, 6),
                "elevation_deg": round(float(elevation_deg), 6),
                "radius": round(float(radius), 6),
                "position": [round(px, 6), round(py, 6), round(pz, 6)],
                "target": [round(cx, 6), round(cy, 6), round(cz, 6)],
                "look_direction": [round(look_dir[0], 6), round(look_dir[1], 6), round(look_dir[2], 6)],
            }
        )
    return poses


def _resolve_target_bounds(
    runtime: Any,
    *,
    target_name: Optional[str],
    target_handle: Optional[int],
    bbox_min: Optional[Sequence[float]],
    bbox_max: Optional[Sequence[float]],
) -> Tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:
    if (bbox_min is None) != (bbox_max is None):
        return None, render_error("bbox_min and bbox_max must be supplied together")

    if bbox_min is not None and bbox_max is not None:
        lo, err = _validate_vector3(bbox_min, "bbox_min")
        if err is not None:
            return None, err
        hi, err = _validate_vector3(bbox_max, "bbox_max")
        if err is not None:
            return None, err
        if lo[0] > hi[0] or lo[1] > hi[1] or lo[2] > hi[2]:
            return None, render_error(
                "bbox_min must be less than or equal to bbox_max on every axis",
                bbox_min=lo,
                bbox_max=hi,
            )
        return {"min": lo, "max": hi, "source": "explicit_bbox"}, None

    if target_name is not None or target_handle is not None:
        result, node = resolve_node_object(runtime, node_name=target_name, handle=target_handle)
        if node is None:
            return None, render_error(result.get("message", "Target node could not be resolved"), resolution=result)
        bbox = node_bounding_box(node)
        lo = bbox.get("min")
        hi = bbox.get("max")
        if lo is None or hi is None:
            pos = point3_to_list(getattr(node, "position", getattr(node, "pos", None)))
            if pos is None:
                return None, render_error(
                    "Target node does not expose a readable bounding box or position",
                    target=node_identity(node),
                )
            lo = list(pos)
            hi = list(pos)
        return {"min": lo, "max": hi, "source": "target_node", "target": node_identity(node)}, None

    # Fallback: combined bounding box of non-camera scene nodes that expose bounds.
    mins = []  # type: List[List[float]]
    maxs = []  # type: List[List[float]]
    for node in iter_scene_nodes(runtime):
        if is_camera_node(node, runtime=runtime):
            continue
        bbox = node_bounding_box(node)
        lo = bbox.get("min")
        hi = bbox.get("max")
        if lo is not None and hi is not None:
            mins.append(lo)
            maxs.append(hi)
    if not mins:
        return None, render_error("No target bounds available; pass target_name, target_handle, or bbox_min/bbox_max")
    combined_min = [min(item[i] for item in mins) for i in range(3)]
    combined_max = [max(item[i] for item in maxs) for i in range(3)]
    return {"min": combined_min, "max": combined_max, "source": "scene_bounds"}, None


def _read_color_management(
    runtime: Any,
    *,
    byref: Optional[Callable[[Any], Any]],
) -> Dict[str, Any]:
    display_view = get_display_view_transform(runtime, byref=byref)
    view_transform = display_view.get("view_transform")
    verified = bool(display_view.get("supported")) and view_transform is not None
    return {
        "display_view": display_view,
        "display": display_view.get("display"),
        "view_transform": view_transform,
        "color_management_verified": verified,
        "color_management_status": "verified" if verified else "unknown",
    }


def _create_orbit_camera(
    runtime: Any,
    *,
    name: str,
    position: Sequence[float],
    target_position: Sequence[float],
    fov_deg: Optional[float],
) -> Tuple[Optional[Any], Optional[Any], List[str]]:
    camera, warnings = _construct_runtime_object(runtime, ("Targetcamera", "TargetCamera", "FreeCamera", "Freecamera"))
    if camera is None:
        return None, None, warnings
    _set_name(camera, name)
    _set_optional_attr(camera, "camera_type", "target")
    _set_optional_attr(camera, "is_camera", True)
    _set_node_position(camera, _point3(runtime, position))
    if fov_deg is not None:
        _set_optional_attr(camera, "fov", float(fov_deg))

    target, target_warnings = _construct_runtime_object(runtime, ("Targetobject", "TargetObject"))
    warnings.extend(target_warnings)
    if target is None:
        _delete_node(runtime, camera)
        warnings.append("Could not construct temporary turntable target object to aim orbit camera")
        return None, None, warnings
    _set_name(target, "{}.Target".format(name))
    _set_node_position(target, _point3(runtime, target_position))
    _set_optional_attr(camera, "target", target)

    _append_scene_object(runtime, camera)
    _append_scene_object(runtime, target)
    return camera, target, warnings


def _snapshot_viewport_camera(viewport: Any) -> Any:
    """Read the current viewport camera, distinguishing ``None`` from unavailable."""
    if viewport is None:
        return _UNSET
    getter = getattr(viewport, "getCamera", None)
    if callable(getter):
        try:
            cam = getter()
            if cam is not None:
                return cam
            # Fall back to .camera if present and non-None, otherwise preserve known None.
            cam_attr = getattr(viewport, "camera", _UNSET)
            if cam_attr is not _UNSET and not callable(cam_attr) and cam_attr is not None:
                return cam_attr
            return None
        except Exception:  # noqa: BLE001 - fall back to attribute readback.
            pass
    cam_attr = getattr(viewport, "camera", _UNSET)
    if cam_attr is not _UNSET and not callable(cam_attr):
        return cam_attr
    return _UNSET


def _restore_camera_state(
    runtime: Any,
    *,
    previous_camera: Any,
    previous_viewport_camera: Any,
) -> Tuple[Optional[bool], List[str]]:
    warnings = []  # type: List[str]
    if previous_camera is _UNSET and previous_viewport_camera is _UNSET:
        return None, warnings

    restored = True
    if previous_camera is not _UNSET:
        if previous_camera is None:
            try:
                setattr(runtime, "activeCamera", None)
                if getattr(runtime, "activeCamera", _UNSET) is not None:
                    restored = False
                    warnings.append("Could not clear activeCamera back to None")
            except Exception as exc:  # noqa: BLE001
                restored = False
                warnings.append("Could not restore activeCamera to None: {}".format(exc))
        else:
            row = apply_runtime_setting(
                runtime, "activeCamera", previous_camera, label="active_camera", compare=_same_node
            )
            if row["status"] == "rejected":
                restored = False
                warnings.append("Could not restore activeCamera: {}".format(row.get("error")))
            elif row["status"] == "unverified":
                warnings.append("Could not verify activeCamera restoration")

    viewport = getattr(runtime, "viewport", None)
    if viewport is not None and previous_viewport_camera is not _UNSET:
        setter = getattr(viewport, "setCamera", None)
        if callable(setter):
            try:
                setter(previous_viewport_camera)
            except Exception as exc:  # noqa: BLE001
                restored = False
                warnings.append("Could not restore viewport camera via setCamera: {}".format(exc))
        try:
            viewport.camera = previous_viewport_camera
        except Exception as exc:  # noqa: BLE001
            restored = False
            warnings.append("Could not restore viewport.camera: {}".format(exc))
    return restored, warnings


def _cleanup_camera_nodes(runtime: Any, nodes: Sequence[Any]) -> Tuple[bool, List[str]]:
    warnings = []  # type: List[str]
    has_handle_lookup = callable(getattr(getattr(runtime, "maxOps", None), "getNodeByHandle", None))
    cleaned_all = True
    for node in nodes:
        if node is None:
            continue
        handle = None  # type: Optional[int]
        try:
            raw_handle = getattr(node, "handle", None)
            handle = int(raw_handle) if raw_handle is not None else None
        except (TypeError, ValueError):
            handle = None
        _delete_node(runtime, node)
        if has_handle_lookup and handle is not None:
            if not _node_handle_is_absent(runtime, handle):
                cleaned_all = False
                warnings.append("Temporary orbit node handle {} could not be verified deleted".format(handle))
        else:
            scene_nodes = iter_scene_nodes(runtime)
            if any(candidate is node for candidate in scene_nodes):
                cleaned_all = False
                warnings.append(
                    "Temporary orbit node '{}' remained in runtime.objects after cleanup".format(
                        getattr(node, "name", "")
                    )
                )
    return cleaned_all, warnings


def _invoke_render(renderer: Callable[..., Any], output_path: Path, camera: Any) -> Any:
    render_kwargs = {"outputfile": str(output_path), "vfb": False}
    if camera is not None:
        render_kwargs["camera"] = camera
    try:
        return renderer(**render_kwargs)
    except TypeError:
        try:
            return renderer(str(output_path))
        except TypeError:
            return renderer()


def render_turntable(
    runtime: Any,
    output_dir: str,
    *,
    target_name: Optional[str] = None,
    target_handle: Optional[int] = None,
    bbox_min: Optional[Sequence[float]] = None,
    bbox_max: Optional[Sequence[float]] = None,
    frame_count: int = DEFAULT_FRAME_COUNT,
    elevation_deg: float = DEFAULT_ELEVATION_DEG,
    start_angle_deg: float = DEFAULT_START_ANGLE_DEG,
    radius: Optional[float] = None,
    fov_deg: Optional[float] = None,
    width: Optional[int] = None,
    height: Optional[int] = None,
    image_format: str = DEFAULT_IMAGE_FORMAT,
    filename_prefix: str = DEFAULT_FILENAME_PREFIX,
    camera_name: str = DEFAULT_CAMERA_PREFIX,
    keep_camera: bool = False,
    overwrite: bool = False,
    byref: Optional[Callable[[Any], Any]] = None,
) -> Dict[str, Any]:
    """Render an N-frame deterministic turntable orbit around a target."""
    if isinstance(frame_count, bool) or not isinstance(frame_count, int):
        return render_error("frame_count must be an integer", frame_count=frame_count)
    if frame_count < MIN_FRAMES or frame_count > MAX_FRAMES:
        return render_error(
            "frame_count must be between {} and {}".format(MIN_FRAMES, MAX_FRAMES),
            frame_count=frame_count,
            min_frames=MIN_FRAMES,
            max_frames=MAX_FRAMES,
        )
    if not _is_finite_number(elevation_deg):
        return render_error("elevation_deg must be a finite number", elevation_deg=elevation_deg)
    elevation = float(elevation_deg)
    if elevation < MIN_ELEVATION_DEG or elevation > MAX_ELEVATION_DEG:
        return render_error(
            "elevation_deg must be between {} and {}".format(MIN_ELEVATION_DEG, MAX_ELEVATION_DEG),
            elevation_deg=elevation_deg,
        )
    if not _is_finite_number(start_angle_deg):
        return render_error("start_angle_deg must be a finite number", start_angle_deg=start_angle_deg)
    start_angle = float(start_angle_deg)

    if radius is not None:
        if not _is_finite_number(radius) or float(radius) <= 0.0:
            return render_error("radius must be a positive finite number", radius=radius)

    if fov_deg is not None:
        if not _is_finite_number(fov_deg) or not (0.0 < float(fov_deg) < 180.0):
            return render_error("fov_deg must be a finite number between 0 and 180", fov_deg=fov_deg)

    if (width is None) != (height is None):
        return render_error("width and height must be supplied together")
    if width is not None and height is not None:
        if isinstance(width, bool) or not isinstance(width, int) or width < 1:
            return render_error("width must be a positive integer", width=width)
        if isinstance(height, bool) or not isinstance(height, int) or height < 1:
            return render_error("height must be a positive integer", height=height)

    fmt = str(image_format).strip().lstrip(".").lower()
    ext = "." + fmt
    if ext not in IMAGE_EXTENSIONS:
        return render_error(
            "Unsupported image_format",
            image_format=image_format,
            allowed_extensions=sorted(IMAGE_EXTENSIONS),
        )

    prefix, prefix_err = _sanitize_prefix(filename_prefix, "filename_prefix")
    if prefix_err is not None:
        return prefix_err
    cam_prefix, cam_err = _sanitize_prefix(camera_name, "camera_name")
    if cam_err is not None:
        return cam_err

    out_dir = Path(output_dir).expanduser()
    if not out_dir.exists() or not out_dir.is_dir():
        return render_error("output_dir must be an existing directory", output_dir=str(out_dir))

    renderer = (
        getattr(runtime, "render", None)
        or getattr(runtime, "renderScene", None)
        or getattr(runtime, "render_scene", None)
    )
    if not callable(renderer):
        return render_error("No render operation is available")

    bounds, bounds_err = _resolve_target_bounds(
        runtime,
        target_name=target_name,
        target_handle=target_handle,
        bbox_min=bbox_min,
        bbox_max=bbox_max,
    )
    if bounds_err is not None:
        return bounds_err

    planned_paths = [out_dir / "{}_{:04d}{}".format(prefix, index, ext) for index in range(frame_count)]
    if not overwrite:
        existing = [str(p) for p in planned_paths if p.exists()]
        if existing:
            return render_error(
                "One or more turntable frame files already exist; pass overwrite=true to replace them",
                existing_paths=existing,
            )

    center, _half_diag = _bbox_center_and_radius(bounds["min"], bounds["max"])
    effective_fov = float(fov_deg) if fov_deg is not None else DEFAULT_FRAMING_FOV_DEG
    aspect_ratio = _resolve_output_aspect_ratio(runtime, width, height)
    resolved_radius = (
        float(radius)
        if radius is not None
        else compute_auto_radius(
            bounds["min"],
            bounds["max"],
            fov_deg=effective_fov,
            aspect_ratio=aspect_ratio,
        )
    )
    poses = compute_turntable_orbit_poses(
        center,
        radius=resolved_radius,
        frame_count=frame_count,
        elevation_deg=elevation,
        start_angle_deg=start_angle,
    )

    color_info = _read_color_management(runtime, byref=byref)
    warnings = []  # type: List[str]
    if not color_info["color_management_verified"]:
        warnings.append(
            "Color management view_transform is unknown/unverified on this host ({})".format(
                color_info["display_view"].get("reason")
            )
        )

    previous_camera = getattr(runtime, "activeCamera", _UNSET)
    viewport = getattr(runtime, "viewport", None)
    previous_viewport_camera = _snapshot_viewport_camera(viewport)

    orbit_camera = None
    orbit_target = None
    frames = []  # type: List[Dict[str, Any]]
    output_paths = []  # type: List[str]
    active_camera_restored = None  # type: Optional[bool]
    camera_cleaned_up = None  # type: Optional[bool]
    render_failure = None  # type: Optional[Dict[str, Any]]

    try:
        if width is not None and height is not None:
            res_result = set_resolution(runtime, width, height)
            if not res_result.get("success"):
                render_failure = res_result

        if render_failure is None:
            orbit_camera, orbit_target, create_warnings = _create_orbit_camera(
                runtime,
                name=cam_prefix,
                position=poses[0]["position"],
                target_position=center,
                fov_deg=float(fov_deg) if fov_deg is not None else None,
            )
            warnings.extend(create_warnings)
            if orbit_camera is None:
                render_failure = render_error(
                    "Could not construct temporary turntable camera or target object",
                    warnings=warnings,
                )

        if render_failure is None:
            cam_row = apply_runtime_setting(runtime, "activeCamera", orbit_camera, label="camera", compare=_same_node)
            if cam_row["status"] == "rejected":
                render_failure = render_error(
                    "Could not activate temporary turntable camera",
                    error=cam_row.get("error"),
                    warnings=warnings,
                )
            elif cam_row["status"] == "unverified":
                warnings.append("Could not verify activeCamera assignment for temporary turntable camera")

        if render_failure is None:
            if viewport is not None:
                setter = getattr(viewport, "setCamera", None)
                if callable(setter):
                    try:
                        setter(orbit_camera)
                    except Exception as exc:  # noqa: BLE001
                        warnings.append("Could not update viewport camera via setCamera: {}".format(exc))
                try:
                    viewport.camera = orbit_camera
                except Exception as exc:  # noqa: BLE001
                    warnings.append("Could not assign viewport.camera: {}".format(exc))

            for pose, frame_path in zip(poses, planned_paths):
                _set_node_position(orbit_camera, _point3(runtime, pose["position"]))
                if orbit_target is not None:
                    _set_node_position(orbit_target, _point3(runtime, pose["target"]))

                temp_path = _atomic_capture_target(frame_path)
                try:
                    out_result = set_render_output(runtime, output_path=str(temp_path), save_file=True)
                    if not out_result.get("success"):
                        render_failure = out_result
                        break

                    try:
                        raw_result = _invoke_render(renderer, temp_path, orbit_camera)
                    except Exception as exc:  # noqa: BLE001
                        render_failure = render_error(
                            "Turntable render failed on frame {}".format(pose["index"]),
                            frame_index=pose["index"],
                            artifact=artifact_info(frame_path),
                            exception_type=type(exc).__name__,
                            error=str(exc),
                            completed_frames=len(frames),
                            output_paths=list(output_paths),
                        )
                        break

                    if raw_result is False:
                        render_failure = render_error(
                            "Turntable render did not complete on frame {}".format(pose["index"]),
                            frame_index=pose["index"],
                            artifact=artifact_info(frame_path),
                            completed_frames=len(frames),
                            output_paths=list(output_paths),
                        )
                        break
                    if not temp_path.is_file():
                        render_failure = render_error(
                            "Turntable render did not produce an output file on frame {}".format(pose["index"]),
                            frame_index=pose["index"],
                            artifact=artifact_info(frame_path),
                            completed_frames=len(frames),
                            output_paths=list(output_paths),
                        )
                        break
                    if temp_path.stat().st_size <= 0:
                        render_failure = render_error(
                            "Turntable render produced an empty output file on frame {}".format(pose["index"]),
                            frame_index=pose["index"],
                            artifact=artifact_info(frame_path),
                            size_bytes=0,
                            completed_frames=len(frames),
                            output_paths=list(output_paths),
                        )
                        break
                    os.replace(temp_path, frame_path)
                finally:
                    if temp_path.exists():
                        try:
                            temp_path.unlink()
                        except OSError:
                            pass

                if not frame_path.is_file() or frame_path.stat().st_size <= 0:
                    render_failure = render_error(
                        "Turntable render artifact verification failed on frame {}".format(pose["index"]),
                        frame_index=pose["index"],
                        artifact=artifact_info(frame_path),
                        completed_frames=len(frames),
                        output_paths=list(output_paths),
                    )
                    break

                art = artifact_info(frame_path)
                frame_entry = dict(pose)
                frame_entry["output_path"] = str(frame_path)
                frame_entry["artifact"] = art
                frames.append(frame_entry)
                output_paths.append(str(frame_path))
    finally:
        active_camera_restored, restore_warnings = _restore_camera_state(
            runtime,
            previous_camera=previous_camera,
            previous_viewport_camera=previous_viewport_camera,
        )
        warnings.extend(restore_warnings)
        if not keep_camera and (orbit_camera is not None or orbit_target is not None):
            camera_cleaned_up, cleanup_warnings = _cleanup_camera_nodes(runtime, (orbit_camera, orbit_target))
            warnings.extend(cleanup_warnings)

    if render_failure is not None:
        failure_data = dict(render_failure.get("data") or {})
        failure_data["active_camera_restored"] = active_camera_restored
        failure_data["camera_kept"] = bool(keep_camera)
        failure_data["camera_cleaned_up"] = camera_cleaned_up
        failure_data["warnings"] = warnings
        failure_data["view_transform"] = color_info["view_transform"]
        failure_data["display"] = color_info["display"]
        failure_data["display_view"] = color_info["display_view"]
        failure_data["color_management_verified"] = color_info["color_management_verified"]
        failure_data["color_management_status"] = color_info["color_management_status"]
        return render_error(render_failure.get("message", "Turntable render failed"), **failure_data)

    resolution = {
        "width": int(getattr(runtime, "renderWidth", 0) or 0),
        "height": int(getattr(runtime, "renderHeight", 0) or 0),
    }
    renderer_name = type(current_renderer(runtime)).__name__
    manifest = {
        "frame_count": len(frames),
        "frames": frames,
        "output_paths": output_paths,
        "target_center": [round(v, 6) for v in center],
        "bbox": bounds,
        "radius": round(resolved_radius, 6),
        "elevation_deg": round(elevation, 6),
        "start_angle_deg": round(start_angle, 6),
        "resolution": resolution,
        "renderer": renderer_name,
        "camera_name": cam_prefix,
        "camera_kept": bool(keep_camera),
        "camera_cleaned_up": camera_cleaned_up,
        "active_camera_restored": active_camera_restored,
        "view_transform": color_info["view_transform"],
        "display": color_info["display"],
        "display_view": color_info["display_view"],
        "color_management_verified": color_info["color_management_verified"],
        "color_management_status": color_info["color_management_status"],
    }

    return render_success(
        "Rendered {} turntable frames".format(len(frames)),
        frame_count=len(frames),
        output_paths=output_paths,
        frames=frames,
        target_center=manifest["target_center"],
        bbox=bounds,
        radius=manifest["radius"],
        elevation_deg=manifest["elevation_deg"],
        start_angle_deg=manifest["start_angle_deg"],
        resolution=resolution,
        renderer=renderer_name,
        camera_name=cam_prefix,
        camera_kept=bool(keep_camera),
        camera_cleaned_up=camera_cleaned_up,
        active_camera_restored=active_camera_restored,
        view_transform=color_info["view_transform"],
        display=color_info["display"],
        display_view=color_info["display_view"],
        color_management_verified=color_info["color_management_verified"],
        color_management_status=color_info["color_management_status"],
        warnings=warnings,
        manifest=manifest,
    )


@with_max
def main(
    output_dir: str,
    target_name: Optional[str] = None,
    target_handle: Optional[int] = None,
    bbox_min: Optional[List[float]] = None,
    bbox_max: Optional[List[float]] = None,
    frame_count: int = DEFAULT_FRAME_COUNT,
    elevation_deg: float = DEFAULT_ELEVATION_DEG,
    start_angle_deg: float = DEFAULT_START_ANGLE_DEG,
    radius: Optional[float] = None,
    fov_deg: Optional[float] = None,
    width: Optional[int] = None,
    height: Optional[int] = None,
    image_format: str = DEFAULT_IMAGE_FORMAT,
    filename_prefix: str = DEFAULT_FILENAME_PREFIX,
    camera_name: str = DEFAULT_CAMERA_PREFIX,
    keep_camera: bool = False,
    overwrite: bool = False,
) -> Dict[str, Any]:
    """Render a deterministic N-frame turntable orbit sequence."""
    try:
        import pymxs

        byref = getattr(pymxs, "byref", None)
    except ImportError:
        byref = None
    return render_turntable(
        get_runtime(),
        output_dir,
        target_name=target_name,
        target_handle=target_handle,
        bbox_min=bbox_min,
        bbox_max=bbox_max,
        frame_count=frame_count,
        elevation_deg=elevation_deg,
        start_angle_deg=start_angle_deg,
        radius=radius,
        fov_deg=fov_deg,
        width=width,
        height=height,
        image_format=image_format,
        filename_prefix=filename_prefix,
        camera_name=camera_name,
        keep_camera=keep_camera,
        overwrite=overwrite,
        byref=byref,
    )
