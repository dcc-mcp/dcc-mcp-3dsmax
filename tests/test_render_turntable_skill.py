"""Tests for the bundled 3dsmax-render render_turntable action."""

from __future__ import annotations

import importlib.util
import math
import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

SKILL_DIR = Path(__file__).resolve().parents[1] / "src" / "dcc_mcp_3dsmax" / "skills" / "3dsmax-render"


def _load_action():
    path = SKILL_DIR / "action_render_turntable.py"
    spec = importlib.util.spec_from_file_location("action_render_turntable_test_module", str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class _Point3:
    def __init__(self, x: float, y: float, z: float) -> None:
        self.x = float(x)
        self.y = float(y)
        self.z = float(z)


class _Viewport:
    def __init__(self, camera=None) -> None:
        self.camera = camera
        self.set_calls = []

    def setCamera(self, cam):  # noqa: N802 - mirrors MAXScript API.
        self.set_calls.append(cam)
        self.camera = cam


class _FakeNode:
    def __init__(
        self,
        name: str,
        handle: int,
        *,
        is_camera: bool = False,
        position=(0.0, 0.0, 0.0),
        bbox_min=None,
        bbox_max=None,
    ) -> None:
        self.name = name
        self.handle = handle
        self.is_camera = is_camera
        self.position = _Point3(*position)
        self.pos = self.position
        self.min = _Point3(*bbox_min) if bbox_min is not None else None
        self.max = _Point3(*bbox_max) if bbox_max is not None else None
        self.isHidden = False
        self.parent = None
        self.target = None


class _MaxOps:
    def __init__(self, runtime) -> None:
        self._runtime = runtime

    def getNodeByHandle(self, handle: int):  # noqa: N802 - mirrors MAXScript API.
        for obj in self._runtime.objects:
            if getattr(obj, "handle", None) == handle:
                return obj
        return None


class _ColorPipelineManager:
    def __init__(self, display: str = "sRGB", view_transform: str = "ACES 1.0 SDR-video") -> None:
        self._display = display
        self._view_transform = view_transform

    def GetDefaultDisplayViewTransform(self, target, automatic, display, view_transform):  # noqa: N802
        assert target == "FrameBuffer"
        return None, False, self._display, self._view_transform


class _FakeRuntime:
    def __init__(self, *, with_color_mgr: bool = True) -> None:
        self._next_handle = 200
        self.orig_camera = _FakeNode("main_camera", 84, is_camera=True, position=(0.0, -50.0, 20.0))
        self.hero = _FakeNode(
            "hero_mesh",
            42,
            position=(10.0, 0.0, 5.0),
            bbox_min=(5.0, -5.0, 0.0),
            bbox_max=(15.0, 5.0, 10.0),
        )
        self.objects = [self.orig_camera, self.hero]
        self.maxOps = _MaxOps(self)
        self.viewport = _Viewport(camera=self.orig_camera)
        self.activeCamera = self.orig_camera
        self.renderWidth = 640
        self.renderHeight = 480
        self.rendOutputFilename = ""
        self.rendSaveFile = False
        self.currentRenderer = object()
        self.render_calls = []
        self.deleted_nodes = []
        self.fail_on_frame = None
        self.return_false_on_frame = None
        self.skip_write_on_frame = None
        if with_color_mgr:
            self.ColorPipelineMgr = _ColorPipelineManager()

    def Name(self, value):  # noqa: N802
        return value

    def Point3(self, x, y, z):  # noqa: N802
        return _Point3(x, y, z)

    def classOf(self, node):  # noqa: N802
        return "Targetcamera" if getattr(node, "is_camera", False) else type(node).__name__

    def getNodeByName(self, name):  # noqa: N802
        for obj in self.objects:
            if obj.name == name:
                return obj
        return None

    def Targetcamera(self):  # noqa: N802
        handle = self._next_handle
        self._next_handle += 1
        return _FakeNode("cam_{}".format(handle), handle, is_camera=True)

    def Targetobject(self):  # noqa: N802
        handle = self._next_handle
        self._next_handle += 1
        return _FakeNode("tgt_{}".format(handle), handle, is_camera=False)

    def delete(self, node):
        self.deleted_nodes.append(node)
        if node in self.objects:
            self.objects.remove(node)

    def render(self, *, outputfile, camera=None, vfb=True):
        idx = len(self.render_calls)
        pos = (camera.position.x, camera.position.y, camera.position.z) if camera is not None else None
        self.render_calls.append({"outputfile": outputfile, "camera": camera, "vfb": vfb, "position": pos})
        if self.fail_on_frame == idx:
            raise RuntimeError("simulated renderer crash")
        if self.return_false_on_frame == idx:
            return False
        if self.skip_write_on_frame == idx:
            return True
        Path(outputfile).write_bytes(b"PNGDATA")
        return True


def _fake_byref(value):
    return value


def test_compute_turntable_orbit_poses_is_deterministic_and_z_up():
    action = _load_action()
    poses = action.compute_turntable_orbit_poses(
        [10.0, 0.0, 5.0],
        radius=20.0,
        frame_count=4,
        elevation_deg=0.0,
        start_angle_deg=0.0,
    )
    assert len(poses) == 4
    assert poses[0]["angle_deg"] == 0.0
    assert poses[0]["position"] == [30.0, 0.0, 5.0]
    assert poses[0]["look_direction"] == [-1.0, 0.0, 0.0]
    assert poses[1]["angle_deg"] == 90.0
    assert poses[1]["position"] == [10.0, 20.0, 5.0]
    assert poses[1]["look_direction"] == [0.0, -1.0, 0.0]
    assert poses[2]["angle_deg"] == 180.0
    assert poses[2]["position"] == [-10.0, 0.0, 5.0]
    assert poses[3]["angle_deg"] == 270.0
    assert poses[3]["position"] == [10.0, -20.0, 5.0]

    for pose in poses:
        dx, dy, dz = pose["look_direction"]
        assert math.isclose(math.sqrt(dx * dx + dy * dy + dz * dz), 1.0, abs_tol=1e-5)


def test_compute_auto_radius_frames_bbox():
    action = _load_action()
    r = action.compute_auto_radius([0.0, 0.0, 0.0], [10.0, 10.0, 10.0], fov_deg=45.0)
    assert r > 10.0
    assert action.compute_auto_radius([1.0, 1.0, 1.0], [1.0, 1.0, 1.0]) == action.MIN_AUTO_RADIUS


def test_render_turntable_succeeds_with_manifest_and_cleans_up_camera(tmp_path):
    action = _load_action()
    runtime = _FakeRuntime(with_color_mgr=True)

    res = action.render_turntable(
        runtime,
        str(tmp_path),
        target_name="hero_mesh",
        frame_count=4,
        elevation_deg=30.0,
        radius=25.0,
        width=320,
        height=240,
        byref=_fake_byref,
    )

    assert res["success"] is True
    data = res["data"]
    assert data["frame_count"] == 4
    assert len(data["output_paths"]) == 4
    assert all(Path(p).is_file() for p in data["output_paths"])
    assert data["view_transform"] == "ACES 1.0 SDR-video"
    assert data["display"] == "sRGB"
    assert data["color_management_verified"] is True
    assert data["color_management_status"] == "verified"
    assert data["target_center"] == [10.0, 0.0, 5.0]
    assert data["active_camera_restored"] is True
    assert data["camera_kept"] is False
    assert data["camera_cleaned_up"] is True
    assert runtime.activeCamera is runtime.orig_camera
    assert runtime.viewport.camera is runtime.orig_camera
    assert len(runtime.objects) == 2  # only orig_camera + hero remain
    assert len(runtime.deleted_nodes) == 2  # temp camera + target deleted
    assert data["manifest"]["frame_count"] == 4
    assert len(data["manifest"]["frames"]) == 4
    assert data["manifest"]["frames"][0]["output_path"] == data["output_paths"][0]


def test_render_turntable_reports_unknown_color_management_without_faking(tmp_path):
    action = _load_action()
    runtime = _FakeRuntime(with_color_mgr=False)

    res = action.render_turntable(
        runtime,
        str(tmp_path),
        bbox_min=[0.0, 0.0, 0.0],
        bbox_max=[2.0, 2.0, 2.0],
        frame_count=2,
        radius=10.0,
        byref=None,
    )

    assert res["success"] is True
    data = res["data"]
    assert data["view_transform"] is None
    assert data["display"] is None
    assert data["color_management_verified"] is False
    assert data["color_management_status"] == "unknown"
    assert data["display_view"]["supported"] is False
    assert any("unknown/unverified" in w for w in data["warnings"])


def test_render_turntable_keep_camera_preserves_orbit_camera(tmp_path):
    action = _load_action()
    runtime = _FakeRuntime(with_color_mgr=True)

    res = action.render_turntable(
        runtime,
        str(tmp_path),
        target_name="hero_mesh",
        frame_count=2,
        camera_name="tt_keep_cam",
        keep_camera=True,
        byref=_fake_byref,
    )

    assert res["success"] is True
    data = res["data"]
    assert data["camera_kept"] is True
    assert data["camera_cleaned_up"] is None
    assert data["active_camera_restored"] is True
    assert runtime.activeCamera is runtime.orig_camera
    assert any(obj.name == "tt_keep_cam" for obj in runtime.objects)
    assert not runtime.deleted_nodes


def test_render_turntable_restores_camera_and_cleans_up_on_render_exception(tmp_path):
    action = _load_action()
    runtime = _FakeRuntime(with_color_mgr=True)
    runtime.fail_on_frame = 1

    res = action.render_turntable(
        runtime,
        str(tmp_path),
        target_name="hero_mesh",
        frame_count=4,
        radius=20.0,
        byref=_fake_byref,
    )

    assert res["success"] is False
    data = res["data"]
    assert data["frame_index"] == 1
    assert data["completed_frames"] == 1
    assert data["active_camera_restored"] is True
    assert data["camera_cleaned_up"] is True
    assert runtime.activeCamera is runtime.orig_camera
    assert runtime.viewport.camera is runtime.orig_camera
    assert len(runtime.objects) == 2
    assert len(runtime.deleted_nodes) == 2


def test_render_turntable_cleans_up_when_render_returns_false_or_no_file(tmp_path):
    action = _load_action()
    runtime = _FakeRuntime(with_color_mgr=True)
    runtime.return_false_on_frame = 0

    res = action.render_turntable(runtime, str(tmp_path), target_name="hero_mesh", frame_count=2, byref=_fake_byref)
    assert res["success"] is False
    assert res["data"]["active_camera_restored"] is True
    assert res["data"]["camera_cleaned_up"] is True
    assert len(runtime.objects) == 2

    runtime2 = _FakeRuntime(with_color_mgr=True)
    runtime2.skip_write_on_frame = 0
    res2 = action.render_turntable(runtime2, str(tmp_path), target_name="hero_mesh", frame_count=2, byref=_fake_byref)
    assert res2["success"] is False
    assert res2["data"]["active_camera_restored"] is True
    assert res2["data"]["camera_cleaned_up"] is True
    assert len(runtime2.objects) == 2


def test_render_turntable_validates_inputs_before_mutating_scene(tmp_path):
    action = _load_action()
    runtime = _FakeRuntime(with_color_mgr=True)

    assert not action.render_turntable(runtime, str(tmp_path), frame_count=0)["success"]
    assert not action.render_turntable(runtime, str(tmp_path), frame_count=121)["success"]
    assert not action.render_turntable(runtime, str(tmp_path), elevation_deg=90.0)["success"]
    assert not action.render_turntable(runtime, str(tmp_path), elevation_deg=-90.0)["success"]
    assert not action.render_turntable(runtime, str(tmp_path), radius=0.0)["success"]
    assert not action.render_turntable(runtime, str(tmp_path), image_format="exr")["success"]
    assert not action.render_turntable(runtime, str(tmp_path), filename_prefix="../escape")["success"]
    assert not action.render_turntable(runtime, str(tmp_path), bbox_min=[0.0, 0.0, 0.0])["success"]
    assert not action.render_turntable(runtime, str(tmp_path), bbox_min=[5.0, 0.0, 0.0], bbox_max=[1.0, 1.0, 1.0])[
        "success"
    ]
    assert not action.render_turntable(runtime, str(tmp_path / "missing_dir"))["success"]
    assert not action.render_turntable(runtime, str(tmp_path), width=320)["success"]
    assert not runtime.render_calls
    assert len(runtime.objects) == 2


def test_render_turntable_overwrite_guard(tmp_path):
    action = _load_action()
    runtime = _FakeRuntime(with_color_mgr=True)
    existing = tmp_path / "turntable_0000.png"
    existing.write_bytes(b"OLD")

    blocked = action.render_turntable(
        runtime,
        str(tmp_path),
        target_name="hero_mesh",
        frame_count=2,
        overwrite=False,
        byref=_fake_byref,
    )
    assert blocked["success"] is False
    assert str(existing) in blocked["data"]["existing_paths"]
    assert existing.read_bytes() == b"OLD"
    assert not runtime.render_calls

    replaced = action.render_turntable(
        runtime,
        str(tmp_path),
        target_name="hero_mesh",
        frame_count=2,
        overwrite=True,
        byref=_fake_byref,
    )
    assert replaced["success"] is True
    assert existing.read_bytes() == b"PNGDATA"


def test_render_turntable_main_entrypoint_with_mock_pymxs(tmp_path, monkeypatch):
    action = _load_action()
    runtime = _FakeRuntime(with_color_mgr=True)
    fake_pymxs = types.SimpleNamespace(runtime=runtime, byref=_fake_byref)
    monkeypatch.setitem(sys.modules, "pymxs", fake_pymxs)

    res = action.main(
        output_dir=str(tmp_path),
        target_name="hero_mesh",
        frame_count=2,
        radius=15.0,
    )
    assert res["success"] is True
    assert res["data"]["frame_count"] == 2
    assert res["data"]["view_transform"] == "ACES 1.0 SDR-video"


def test_compute_auto_radius_preserves_narrow_fov_and_vertical_aspect():
    action = _load_action()
    r_narrow = action.compute_auto_radius([-5.0, -5.0, -5.0], [5.0, 5.0, 5.0], fov_deg=0.1)
    r_one = action.compute_auto_radius([-5.0, -5.0, -5.0], [5.0, 5.0, 5.0], fov_deg=1.0)
    assert r_narrow > r_one * 9.0

    r_square = action.compute_auto_radius([-5.0, -5.0, -5.0], [5.0, 5.0, 5.0], fov_deg=45.0, aspect_ratio=1.0)
    r_wide = action.compute_auto_radius([-5.0, -5.0, -5.0], [5.0, 5.0, 5.0], fov_deg=45.0, aspect_ratio=1920.0 / 1080.0)
    assert r_wide > r_square
    # Verify near corner vertical projection stays inside half-vertical tangent.
    half_hfov = math.radians(45.0 * 0.5)
    v_limit = math.tan(half_hfov) / (1920.0 / 1080.0)
    corner_slope = 5.0 / (r_wide - 5.0)
    assert corner_slope < v_limit


def test_render_turntable_fails_cleanly_when_target_object_unavailable(tmp_path):
    action = _load_action()
    runtime = _FakeRuntime(with_color_mgr=True)
    runtime.Targetobject = None

    res = action.render_turntable(
        runtime,
        str(tmp_path),
        target_name="hero_mesh",
        frame_count=2,
        byref=_fake_byref,
    )
    assert res["success"] is False
    data = res["data"]
    assert data["active_camera_restored"] is True
    assert data["camera_cleaned_up"] is None
    assert "view_transform" in data
    assert not runtime.render_calls
    assert len(runtime.objects) == 2
    assert len(runtime.deleted_nodes) == 1  # temporary camera deleted


def test_render_turntable_restores_known_none_camera_even_when_keep_camera(tmp_path):
    action = _load_action()
    runtime = _FakeRuntime(with_color_mgr=True)
    runtime.activeCamera = None
    runtime.viewport.camera = None

    res = action.render_turntable(
        runtime,
        str(tmp_path),
        target_name="hero_mesh",
        frame_count=2,
        keep_camera=True,
        byref=_fake_byref,
    )
    assert res["success"] is True
    assert res["data"]["active_camera_restored"] is True
    assert runtime.activeCamera is None
    assert runtime.viewport.camera is None


def test_render_turntable_snapshots_viewport_via_get_camera(tmp_path):
    action = _load_action()
    runtime = _FakeRuntime(with_color_mgr=True)

    class _GetOnlyViewport:
        def __init__(self, cam):
            self._cam = cam

        def getCamera(self):  # noqa: N802
            return self._cam

        def setCamera(self, cam):  # noqa: N802
            self._cam = cam

    runtime.viewport = _GetOnlyViewport(runtime.orig_camera)
    res = action.render_turntable(
        runtime,
        str(tmp_path),
        target_name="hero_mesh",
        frame_count=2,
        byref=_fake_byref,
    )
    assert res["success"] is True
    assert res["data"]["active_camera_restored"] is True
    assert runtime.viewport.getCamera() is runtime.orig_camera


def test_render_turntable_early_camera_failure_includes_lifecycle_fields(tmp_path):
    action = _load_action()
    runtime = _FakeRuntime(with_color_mgr=True)
    runtime.Targetcamera = None

    res = action.render_turntable(
        runtime,
        str(tmp_path),
        target_name="hero_mesh",
        frame_count=2,
        byref=_fake_byref,
    )
    assert res["success"] is False
    data = res["data"]
    assert data["active_camera_restored"] is True
    assert data["camera_kept"] is False
    assert data["camera_cleaned_up"] is None
    assert data["view_transform"] == "ACES 1.0 SDR-video"
    assert data["color_management_status"] == "verified"


def test_render_turntable_overwrite_preserves_existing_file_on_skipped_or_empty_write(tmp_path):
    action = _load_action()
    runtime = _FakeRuntime(with_color_mgr=True)
    existing = tmp_path / "turntable_0000.png"
    existing.write_bytes(b"OLD")
    runtime.skip_write_on_frame = 0

    res = action.render_turntable(
        runtime,
        str(tmp_path),
        target_name="hero_mesh",
        frame_count=2,
        overwrite=True,
        byref=_fake_byref,
    )
    assert res["success"] is False
    assert existing.read_bytes() == b"OLD"
    assert res["data"]["active_camera_restored"] is True
    assert res["data"]["camera_cleaned_up"] is True

    # Also reject a 0-byte file created by the renderer.
    runtime2 = _FakeRuntime(with_color_mgr=True)

    def _write_empty(*, outputfile, camera=None, vfb=True):
        Path(outputfile).write_bytes(b"")
        return True

    runtime2.render = _write_empty
    res2 = action.render_turntable(
        runtime2,
        str(tmp_path),
        target_name="hero_mesh",
        frame_count=2,
        overwrite=True,
        byref=_fake_byref,
    )
    assert res2["success"] is False
    assert "empty" in res2["message"].lower()
    assert existing.read_bytes() == b"OLD"
    assert res2["data"]["active_camera_restored"] is True
    assert res2["data"]["camera_cleaned_up"] is True
