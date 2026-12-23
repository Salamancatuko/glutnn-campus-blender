"""自動多視角算圖驗收工具（Blender 5.2 LTS / BLENDER_EEVEE）。"""

from __future__ import annotations

import math
import shutil
import subprocess
from pathlib import Path
from typing import Sequence

import bpy
from mathutils import Vector

from . import COMMON_SCRIPTS_DIR, REFERENCES_DIR
from .mesh_utils import (
    _gather_collection_objects,
    get_collection_bbox,
    get_or_create_collection,
    remove_collection_tree,
)


def _aim_object_at(obj: bpy.types.Object, target: Vector) -> None:
    direction = target - obj.location
    if direction.length < 1e-6:
        return
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def setup_ortho_top_camera(
    cam_obj: bpy.types.Object,
    bbox: dict,
    res_x: int,
    res_y: int,
    margin: float = 1.12,
) -> float:
    """將攝影機設定為精準正北向上正交俯視，回傳 ortho_scale。"""
    cx, cy, cz = bbox["center"]
    sx, sy, sz = bbox["size"]
    aspect = float(res_x) / float(max(1, res_y))
    ortho_scale = max(sx, sy * aspect, 1.0) * margin
    cam_z = max(bbox["max"][2] + max(sz, 10.0) + 120.0, 200.0)

    cam_obj.data.type = "ORTHO"
    cam_obj.data.ortho_scale = ortho_scale
    cam_obj.data.clip_start = 0.5
    cam_obj.data.clip_end = max(5000.0, cam_z * 4.0)
    cam_obj.location = Vector((cx, cy, cam_z))
    cam_obj.rotation_euler = (0.0, 0.0, 0.0)  # +Y 正北朝畫面正上方
    return ortho_scale


def setup_perspective_view_camera(
    cam_obj: bpy.types.Object,
    bbox: dict,
    view: str,
    res_x: int,
    res_y: int,
    margin: float = 1.18,
    lens_mm: float = 35.0,
) -> None:
    """依目標 Bounding Box 自動計算各角度透視攝影機位置與焦距。"""
    center = Vector(bbox["center"])
    sx, sy, sz = bbox["size"]
    radius = max(math.sqrt(sx * sx + sy * sy + sz * sz) * 0.5, 1.0)

    cam_data = cam_obj.data
    cam_data.type = "PERSP"
    cam_data.lens = lens_mm
    cam_data.sensor_width = 36.0
    aspect = float(res_x) / float(max(1, res_y))
    fov_h = 2.0 * math.atan(cam_data.sensor_width / (2.0 * lens_mm))
    fov_v = 2.0 * math.atan(math.tan(fov_h * 0.5) / aspect)
    min_fov = min(fov_h, fov_v)

    dist = (radius / max(math.sin(min_fov * 0.5), 0.15)) * margin
    dirs = {
        "front": Vector((0.0, -1.0, 0.16)),
        "back": Vector((0.0, 1.0, 0.16)),
        "left": Vector((-1.0, 0.0, 0.16)),
        "right": Vector((1.0, 0.0, 0.16)),
        "iso": Vector((0.68, -0.78, 0.62)),
    }
    dvec = dirs.get(view, dirs["iso"]).normalized()
    cam_obj.location = center + dvec * dist
    cam_data.clip_start = max(0.1, dist * 0.005)
    cam_data.clip_end = max(5000.0, dist * 5.0)
    _aim_object_at(cam_obj, center)


def create_temp_daylight_rig(
    col_name: str = "_Temp_VerifyRender",
    bg_color: tuple[float, float, float] = (0.82, 0.86, 0.90),
    sun_energy: float = 3.0,
) -> tuple[bpy.types.Collection, bpy.types.Object, bpy.types.World]:
    """建立臨時驗證用攝影機、日光與世界環境。"""
    remove_collection_tree(col_name)
    temp_col = get_or_create_collection(col_name)

    cam_data = bpy.data.cameras.new("_VerifyCam")
    cam_obj = bpy.data.objects.new("_VerifyCam", cam_data)
    temp_col.objects.link(cam_obj)

    sun_data = bpy.data.lights.new("_VerifySun", type="SUN")
    sun_data.energy = sun_energy
    sun_data.angle = math.radians(2.0)
    sun_data.color = (1.0, 0.98, 0.94)
    sun_obj = bpy.data.objects.new("_VerifySun", sun_data)
    sun_obj.location = (80.0, -60.0, 120.0)
    sun_obj.rotation_euler = (math.radians(38.0), math.radians(15.0), math.radians(32.0))
    temp_col.objects.link(sun_obj)

    world = bpy.data.worlds.new("_VerifyWorld")
    world.use_nodes = True
    nt = world.node_tree
    if nt is not None:
        bg = next((n for n in nt.nodes if n.type == "BACKGROUND"), None)
        if bg is None:
            bg = nt.nodes.new(type="ShaderNodeBackground")
            out_n = nt.nodes.new(type="ShaderNodeOutputWorld")
            nt.links.new(bg.outputs["Background"], out_n.inputs["Surface"])
        bg.inputs["Color"].default_value = (bg_color[0], bg_color[1], bg_color[2], 1.0)
        bg.inputs["Strength"].default_value = 0.78

    return temp_col, cam_obj, world


def configure_eevee_render(
    scene: bpy.types.Scene,
    res_x: int,
    res_y: int,
    samples: int = 16,
) -> None:
    """設定穩定之 Blender 5.2 EEVEE 算圖參數。"""
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = samples


def render_collection_views(
    col_name: str,
    out_dir: str | Path,
    views: Sequence[str] = ("front", "back", "left", "iso", "top"),
    resolution: tuple[int, int] = (1280, 960),
    samples: int = 16,
    margin: float = 1.18,
    ortho_top: bool = True,
    hide_others: bool = False,
    bg_color: tuple[float, float, float] = (0.82, 0.86, 0.90),
) -> dict:
    """依指定 Collection 的 Bounding Box 自動算圖多視角 PNG，結束後清理臨時物件。"""
    bbox = get_collection_bbox(col_name)
    if bbox is None:
        raise ValueError(f"Collection '{col_name}' 不存在或不含可視幾何物件。")

    cx, cy, cz = bbox["center"]
    sx, sy, sz = bbox["size"]
    print(
        f"[verify_render] {col_name}: objects={bbox['object_count']} "
        f"center=({cx:.2f}, {cy:.2f}, {cz:.2f}) size=({sx:.2f}m x {sy:.2f}m x {sz:.2f}m)"
    )

    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    res_x, res_y = resolution
    scene = bpy.context.scene

    # 備份場景狀態
    prev_camera = scene.camera
    prev_world = scene.world
    prev_engine = scene.render.engine
    prev_res_x = scene.render.resolution_x
    prev_res_y = scene.render.resolution_y
    prev_res_pct = scene.render.resolution_percentage
    prev_fmt = scene.render.image_settings.file_format
    prev_color_mode = scene.render.image_settings.color_mode
    prev_filepath = scene.render.filepath
    prev_samples = getattr(scene.eevee, "taa_render_samples", 16)
    prev_hide_render: dict[str, bool] = {}

    temp_col_name = "_Temp_VerifyRender"
    temp_world = None
    rendered_files: list[str] = []

    try:
        if hide_others:
            target_col = bpy.data.collections[col_name]
            keep_objs = set(_gather_collection_objects(target_col))
            for obj in bpy.data.objects:
                prev_hide_render[obj.name] = obj.hide_render
                if obj not in keep_objs and obj.type in {"MESH", "CURVE", "FONT", "SURFACE"}:
                    obj.hide_render = True

        _, cam_obj, temp_world = create_temp_daylight_rig(
            col_name=temp_col_name,
            bg_color=bg_color,
        )
        scene.camera = cam_obj
        scene.world = temp_world
        configure_eevee_render(scene, res_x, res_y, samples=samples)

        for view in views:
            if view == "top" and ortho_top:
                setup_ortho_top_camera(cam_obj, bbox, res_x, res_y, margin=margin)
            else:
                setup_perspective_view_camera(cam_obj, bbox, view, res_x, res_y, margin=margin)
            png_file = out_path / f"{view}.png"
            scene.render.filepath = str(png_file)
            bpy.ops.render.render(write_still=True)
            rendered_files.append(str(png_file))
    finally:
        # 還原物件可見度與場景設定
        for obj_name, was_hidden in prev_hide_render.items():
            obj = bpy.data.objects.get(obj_name)
            if obj is not None:
                obj.hide_render = was_hidden

        scene.camera = prev_camera
        scene.world = prev_world
        scene.render.engine = prev_engine
        scene.render.resolution_x = prev_res_x
        scene.render.resolution_y = prev_res_y
        scene.render.resolution_percentage = prev_res_pct
        scene.render.image_settings.file_format = prev_fmt
        scene.render.image_settings.color_mode = prev_color_mode
        scene.render.filepath = prev_filepath
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = prev_samples

        remove_collection_tree(temp_col_name, purge_orphans=True)
        if temp_world is not None and temp_world.name in bpy.data.worlds:
            bpy.data.worlds.remove(temp_world)

    return {
        "collection": col_name,
        "bbox": bbox,
        "rendered_files": rendered_files,
    }


def _find_uv_executable() -> str:
    """在 Blender 或 PowerShell 環境中可靠定位 uv.exe。"""
    found = shutil.which("uv")
    if found:
        return found

    home = Path.home()
    candidates = [
        home / ".local" / "bin" / "uv.exe",
        home / "AppData" / "Local" / "Microsoft" / "WinGet" / "Links" / "uv.exe",
    ]
    pkg_dir = home / "AppData" / "Local" / "Microsoft" / "WinGet" / "Packages"
    if pkg_dir.exists():
        candidates.extend(pkg_dir.glob("astral-sh.uv_*/uv.exe"))

    for c in candidates:
        if c.exists():
            return str(c)
    raise FileNotFoundError("找不到 uv.exe，請確認 uv 已安裝且位於 PATH 或 WinGet 目錄。")


def _compute_bounds_and_res(bbox: dict, pad_m: float, max_panel_px: int) -> tuple[float, float, float, float, int, int]:
    bx0 = bbox["min"][0] - pad_m
    bx1 = bbox["max"][0] + pad_m
    by0 = bbox["min"][1] - pad_m
    by1 = bbox["max"][1] + pad_m
    span_x = max(1.0, bx1 - bx0)
    span_y = max(1.0, by1 - by0)
    if span_x >= span_y:
        res_x = max_panel_px
        res_y = max(256, int(round(max_panel_px * (span_y / span_x) / 2.0)) * 2)
    else:
        res_y = max_panel_px
        res_x = max(256, int(round(max_panel_px * (span_x / span_y) / 2.0)) * 2)
    return bx0, bx1, by0, by1, res_x, res_y


def _render_ortho_transparent_top(
    keep_objs: set[bpy.types.Object],
    bx0: float,
    bx1: float,
    by0: float,
    by1: float,
    z_max: float,
    res_x: int,
    res_y: int,
    out_png: Path,
    samples: int = 16,
) -> None:
    """以精確 1:1 水平正交攝影機算圖透明背景頂視圖（bx0..bx1, by0..by1 嚴格對應像素邊緣）。"""
    out_png.parent.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene

    prev_camera = scene.camera
    prev_world = scene.world
    prev_engine = scene.render.engine
    prev_rx, prev_ry = scene.render.resolution_x, scene.render.resolution_y
    prev_rp = scene.render.resolution_percentage
    prev_fmt = scene.render.image_settings.file_format
    prev_cm = scene.render.image_settings.color_mode
    prev_fp = scene.render.filepath
    prev_trans = scene.render.film_transparent
    prev_samples = getattr(scene.eevee, "taa_render_samples", 16)
    prev_hide_render: dict[str, bool] = {}

    temp_col_name = "_Temp_SatDiffRender"
    temp_world = None
    try:
        for obj in bpy.data.objects:
            prev_hide_render[obj.name] = obj.hide_render
            if obj.type in {"MESH", "CURVE", "FONT", "SURFACE"}:
                obj.hide_render = obj not in keep_objs

        _, cam_obj, temp_world = create_temp_daylight_rig(col_name=temp_col_name, sun_energy=3.0)
        cx = (bx0 + bx1) * 0.5
        cy = (by0 + by1) * 0.5
        cam_z = max(z_max + 220.0, 320.0)

        cam_obj.data.type = "ORTHO"
        cam_obj.data.sensor_fit = "HORIZONTAL"
        cam_obj.data.ortho_scale = float(bx1 - bx0)
        cam_obj.data.clip_start = 0.5
        cam_obj.data.clip_end = max(5000.0, cam_z * 4.0)
        cam_obj.location = Vector((cx, cy, cam_z))
        cam_obj.rotation_euler = (0.0, 0.0, 0.0)

        scene.camera = cam_obj
        scene.world = temp_world
        scene.render.film_transparent = True
        configure_eevee_render(scene, res_x, res_y, samples=samples)
        scene.render.filepath = str(out_png)
        if prev_engine == 'CYCLES':
            scene.render.engine = prev_engine
            old_samples = scene.cycles.samples
            scene.cycles.samples = samples
            try:
                bpy.ops.render.render(write_still=True)
            finally:
                scene.cycles.samples = old_samples
        else:
            bpy.ops.render.render(write_still=True)
    finally:
        for obj_name, was_hidden in prev_hide_render.items():
            obj = bpy.data.objects.get(obj_name)
            if obj is not None:
                obj.hide_render = was_hidden
        scene.camera = prev_camera
        scene.world = prev_world
        scene.render.engine = prev_engine
        scene.render.resolution_x, scene.render.resolution_y = prev_rx, prev_ry
        scene.render.resolution_percentage = prev_rp
        scene.render.image_settings.file_format = prev_fmt
        scene.render.image_settings.color_mode = prev_cm
        scene.render.filepath = prev_fp
        scene.render.film_transparent = prev_trans
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = prev_samples
        remove_collection_tree(temp_col_name, purge_orphans=True)
        if temp_world is not None and temp_world.name in bpy.data.worlds:
            bpy.data.worlds.remove(temp_world)


def render_satellite_diff(
    col_name: str,
    out_dir: str | Path,
    pad_m: float = 15.0,
    max_panel_px: int = 1200,
    show_context: bool = True,
    samples: int = 16,
) -> dict:
    """產出 1:1 衛星比對三聯圖 sat_diff.png（左：衛星｜中：50% 疊合｜右：Blender 頂視）。"""
    sat_png = REFERENCES_DIR / "campus_sat_ortho.png"
    sat_meta = REFERENCES_DIR / "sat_meta.json"
    if not sat_png.exists() or not sat_meta.exists():
        raise FileNotFoundError("找不到 campus_sat_ortho.png 或 sat_meta.json，請先執行 fetch_sat_ortho.py。")

    bbox = get_collection_bbox(col_name)
    if bbox is None:
        raise ValueError(f"Collection '{col_name}' 不存在或不含可視幾何物件。")

    bx0, bx1, by0, by1, res_x, res_y = _compute_bounds_and_res(bbox, pad_m=pad_m, max_panel_px=max_panel_px)
    target_col = bpy.data.collections[col_name]
    keep_objs = set(_gather_collection_objects(target_col))
    if show_context:
        for ctx_name in ("OSM_Roads", "B01_SouthGate", "OSM_Leisure"):
            c = bpy.data.collections.get(ctx_name)
            if c is not None:
                keep_objs.update(_gather_collection_objects(c))

    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    blender_png = out_path / "blender_top.png"
    diff_png = out_path / "sat_diff.png"

    _render_ortho_transparent_top(
        keep_objs=keep_objs,
        bx0=bx0,
        bx1=bx1,
        by0=by0,
        by1=by1,
        z_max=bbox["max"][2],
        res_x=res_x,
        res_y=res_y,
        out_png=blender_png,
        samples=samples,
    )

    uv_exe = _find_uv_executable()
    compositor = COMMON_SCRIPTS_DIR / "compose_sat_diff.py"
    cmd = [
        uv_exe, "run", "--with", "pillow", "python", str(compositor),
        "diff", str(sat_png), str(sat_meta), str(blender_png),
        f"{bx0:.4f}", f"{bx1:.4f}", f"{by0:.4f}", f"{by1:.4f}",
        col_name, str(diff_png),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        raise RuntimeError(f"compose_sat_diff.py 失敗：{proc.stderr or proc.stdout}")

    return {
        "collection": col_name,
        "bbox": bbox,
        "bounds_xy": [round(bx0, 2), round(bx1, 2), round(by0, 2), round(by1, 2)],
        "panel_resolution": [res_x, res_y],
        "blender_top": str(blender_png),
        "sat_diff": str(diff_png),
    }


def render_multi_collection_satellite_diff(
    col_names: Sequence[str],
    out_dir: str | Path,
    label: str = "Campus_Buildings",
    pad_m: float = 20.0,
    max_panel_px: int = 1400,
    show_context: bool = True,
    samples: int = 16,
) -> dict:
    """產出多集合合併之 1:1 衛星比對三聯圖 sat_diff.png（供階段三全校總驗收）。"""
    sat_png = REFERENCES_DIR / "campus_sat_ortho.png"
    sat_meta = REFERENCES_DIR / "sat_meta.json"
    if not sat_png.exists() or not sat_meta.exists():
        raise FileNotFoundError("找不到 campus_sat_ortho.png 或 sat_meta.json，請先執行 fetch_sat_ortho.py。")

    keep_objs: set[bpy.types.Object] = set()
    xs: list[float] = []
    ys: list[float] = []
    z_mins: list[float] = []
    z_maxs: list[float] = []
    matched_cols: list[str] = []

    for cname in col_names:
        c = bpy.data.collections.get(cname)
        if c is None:
            continue
        bb = get_collection_bbox(cname)
        if bb is None:
            continue
        keep_objs.update(_gather_collection_objects(c))
        xs.extend([bb["min"][0], bb["max"][0]])
        ys.extend([bb["min"][1], bb["max"][1]])
        z_mins.append(bb["min"][2])
        z_maxs.append(bb["max"][2])
        matched_cols.append(cname)

    if not keep_objs or not xs:
        raise ValueError(f"指定的 Collections 均不存在或不含可視幾何物件：{list(col_names)}")

    bbox = {
        "min": (min(xs), min(ys), min(z_mins)),
        "max": (max(xs), max(ys), max(z_maxs)),
        "center": ((min(xs) + max(xs)) * 0.5, (min(ys) + max(ys)) * 0.5, (min(z_mins) + max(z_maxs)) * 0.5),
        "size": (max(xs) - min(xs), max(ys) - min(ys), max(z_maxs) - min(z_mins)),
    }
    bx0, bx1, by0, by1, res_x, res_y = _compute_bounds_and_res(bbox, pad_m=pad_m, max_panel_px=max_panel_px)

    if show_context:
        for ctx_name in ("OSM_Roads", "B01_SouthGate", "OSM_Leisure"):
            c = bpy.data.collections.get(ctx_name)
            if c is not None:
                keep_objs.update(_gather_collection_objects(c))

    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    blender_png = out_path / "blender_top.png"
    diff_png = out_path / "sat_diff.png"

    _render_ortho_transparent_top(
        keep_objs=keep_objs,
        bx0=bx0,
        bx1=bx1,
        by0=by0,
        by1=by1,
        z_max=bbox["max"][2],
        res_x=res_x,
        res_y=res_y,
        out_png=blender_png,
        samples=samples,
    )

    uv_exe = _find_uv_executable()
    compositor = COMMON_SCRIPTS_DIR / "compose_sat_diff.py"
    cmd = [
        uv_exe, "run", "--with", "pillow", "python", str(compositor),
        "diff", str(sat_png), str(sat_meta), str(blender_png),
        f"{bx0:.4f}", f"{bx1:.4f}", f"{by0:.4f}", f"{by1:.4f}",
        label, str(diff_png),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        raise RuntimeError(f"compose_sat_diff.py 失敗：{proc.stderr or proc.stdout}")

    return {
        "collections": matched_cols,
        "label": label,
        "bbox": bbox,
        "bounds_xy": [round(bx0, 2), round(bx1, 2), round(by0, 2), round(by1, 2)],
        "panel_resolution": [res_x, res_y],
        "blender_top": str(blender_png),
        "sat_diff": str(diff_png),
    }


def render_sat_calibration_check(
    out_path: str | Path,
    pad_m: float = 40.0,
    max_px: int = 1920,
    samples: int = 16,
) -> dict:
    """將 OSM_Roads + OSM_Leisure (L01~L16) + B01_SouthGate 疊合於正射衛星圖，產出對齊精度驗收圖。"""
    sat_png = REFERENCES_DIR / "campus_sat_ortho.png"
    sat_meta = REFERENCES_DIR / "sat_meta.json"
    if not sat_png.exists() or not sat_meta.exists():
        raise FileNotFoundError("找不到 campus_sat_ortho.png 或 sat_meta.json，請先執行 fetch_sat_ortho.py。")

    keep_objs: set[bpy.types.Object] = set()
    xs, ys, zs = [], [], []
    for cname in ("OSM_Roads", "OSM_Leisure", "B01_SouthGate"):
        c = bpy.data.collections.get(cname)
        if c is None:
            continue
        keep_objs.update(_gather_collection_objects(c))
        bb = get_collection_bbox(cname)
        if bb is not None:
            xs.extend([bb["min"][0], bb["max"][0]])
            ys.extend([bb["min"][1], bb["max"][1]])
            zs.append(bb["max"][2])

    if not keep_objs or not xs:
        raise ValueError("找不到可供校正的 OSM_Roads / OSM_Leisure / B01_SouthGate 物件。")

    # 聚焦校區本體與南側空港大道
    bbox = {
        "min": (max(min(xs), -490.0), max(min(ys), -290.0), 0.0),
        "max": (min(max(xs), 640.0), min(max(ys), 360.0), max(zs) if zs else 20.0),
    }
    bx0, bx1, by0, by1, res_x, res_y = _compute_bounds_and_res(bbox, pad_m=pad_m, max_panel_px=max_px)

    out_png = Path(out_path)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    tmp_overlay = out_png.parent / "_tmp_calib_overlay.png"

    try:
        _render_ortho_transparent_top(
            keep_objs=keep_objs,
            bx0=bx0,
            bx1=bx1,
            by0=by0,
            by1=by1,
            z_max=bbox["max"][2],
            res_x=res_x,
            res_y=res_y,
            out_png=tmp_overlay,
            samples=samples,
        )
        uv_exe = _find_uv_executable()
        compositor = COMMON_SCRIPTS_DIR / "compose_sat_diff.py"
        cmd = [
            uv_exe, "run", "--with", "pillow", "python", str(compositor),
            "calib", str(sat_png), str(sat_meta), str(tmp_overlay),
            f"{bx0:.4f}", f"{bx1:.4f}", f"{by0:.4f}", f"{by1:.4f}",
            str(out_png),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if proc.returncode != 0:
            raise RuntimeError(f"compose_sat_diff.py calib 失敗：{proc.stderr or proc.stdout}")
    finally:
        if tmp_overlay.exists():
            tmp_overlay.unlink()

    return {
        "bounds_xy": [round(bx0, 2), round(bx1, 2), round(by0, 2), round(by1, 2)],
        "resolution": [res_x, res_y],
        "calib_png": str(out_png),
    }


def _probe_image_size(img_path: Path) -> tuple[int, int]:
    """免外部相依讀取圖片寬高（優先透過 bpy.data.images.load 迅速取得尺寸）。"""
    img = bpy.data.images.load(str(img_path), check_existing=False)
    try:
        w, h = int(img.size[0]), int(img.size[1])
    finally:
        bpy.data.images.remove(img)
    return max(1, w), max(1, h)


def render_pano_comparison(
    col_name: str,
    ref_crop_path: str | Path,
    cam_pos: Sequence[float],
    target_pos: Sequence[float],
    fov_deg: float,
    out_path: str | Path,
    panel_width: int = 960,
    samples: int = 24,
    hide_others: bool = False,
    use_scene_lighting: bool = True,
    sun_euler_deg: tuple[float, float, float] | None = None,
    use_cycles: bool = False,
) -> dict:
    """架設與 720yun 實景一致方位與仰角之攝影機，輸出「左：實景裁切圖｜右：Blender 同角度算圖」pano_diff.png。"""
    ref_path = Path(ref_crop_path)
    if not ref_path.exists():
        raise FileNotFoundError(f"找不到實景參考圖：{ref_path}")

    ref_w, ref_h = _probe_image_size(ref_path)
    res_x = max(320, int(round(panel_width / 2.0)) * 2)
    res_y = max(4, int(round(res_x * (ref_h / float(ref_w)) / 2.0)) * 2)

    out_png = Path(out_path)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    tmp_render = out_png.parent / f"_tmp_pano_{out_png.stem}.png"

    scene = bpy.context.scene
    prev_camera = scene.camera
    prev_world = scene.world
    prev_engine = scene.render.engine
    prev_rx, prev_ry = scene.render.resolution_x, scene.render.resolution_y
    prev_rp = scene.render.resolution_percentage
    prev_fmt = scene.render.image_settings.file_format
    prev_cm = scene.render.image_settings.color_mode
    prev_fp = scene.render.filepath
    prev_trans = scene.render.film_transparent
    prev_samples = getattr(scene.eevee, "taa_render_samples", 16)
    prev_hide_render: dict[str, bool] = {}

    previous_cycles = scene.cycles.samples
    temp_col_name = "_Temp_PanoCompRender"
    temp_world = None

    try:
        if hide_others:
            target_col = bpy.data.collections.get(col_name)
            keep_objs = set(_gather_collection_objects(target_col)) if target_col is not None else set()
            if not keep_objs:
                obj_single = bpy.data.objects.get(col_name)
                if obj_single is not None:
                    keep_objs.add(obj_single)
            for obj in bpy.data.objects:
                prev_hide_render[obj.name] = obj.hide_render
                if obj not in keep_objs and obj.type in {"MESH", "CURVE", "FONT", "SURFACE"}:
                    obj.hide_render = True

        remove_collection_tree(temp_col_name)
        temp_col = get_or_create_collection(temp_col_name)

        cam_data = bpy.data.cameras.new("_PanoCompCam")
        cam_data.type = "PERSP"
        cam_data.sensor_fit = "HORIZONTAL"
        cam_data.lens_unit = "FOV"
        cam_data.angle = math.radians(max(5.0, min(150.0, float(fov_deg))))
        cam_data.clip_start = 0.2
        cam_data.clip_end = 5000.0
        cam_obj = bpy.data.objects.new("_PanoCompCam", cam_data)
        cam_obj.location = Vector((float(cam_pos[0]), float(cam_pos[1]), float(cam_pos[2])))
        _aim_object_at(cam_obj, Vector((float(target_pos[0]), float(target_pos[1]), float(target_pos[2]))))
        temp_col.objects.link(cam_obj)

        has_scene_sun = any(o.type == "LIGHT" and o.data.type == "SUN" and not o.hide_render for o in bpy.data.objects)
        if (not use_scene_lighting) or (scene.world is None) or (not has_scene_sun and not use_cycles) or (sun_euler_deg is not None):
            sun_data = bpy.data.lights.new("_PanoCompSun", type="SUN")
            sun_data.energy = 3.6
            sun_data.angle = math.radians(1.8)
            sun_data.color = (1.0, 0.98, 0.95)
            sun_obj = bpy.data.objects.new("_PanoCompSun", sun_data)
            sun_obj.location = (180.0, -120.0, 160.0)
            rx, ry, rz = sun_euler_deg if sun_euler_deg is not None else (42.0, 12.0, 35.0)
            sun_obj.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))
            temp_col.objects.link(sun_obj)

            if (not use_scene_lighting) or (scene.world is None):
                temp_world = bpy.data.worlds.new("_VerifyPanoWorld")
                temp_world.use_nodes = True
                nt = temp_world.node_tree
                if nt is not None:
                    bg = next((n for n in nt.nodes if n.type == "BACKGROUND"), None)
                    if bg is None:
                        bg = nt.nodes.new(type="ShaderNodeBackground")
                        out_n = nt.nodes.new(type="ShaderNodeOutputWorld")
                        nt.links.new(bg.outputs["Background"], out_n.inputs["Surface"])
                    bg.inputs["Color"].default_value = (0.58, 0.76, 0.96, 1.0)
                    bg.inputs["Strength"].default_value = 0.85
                scene.world = temp_world

        scene.camera = cam_obj
        scene.render.film_transparent = False
        configure_eevee_render(scene, res_x, res_y, samples=samples)
        if use_cycles:
            scene.render.engine = "CYCLES"
            scene.cycles.samples = samples
        scene.render.filepath = str(tmp_render)
        bpy.ops.render.render(write_still=True)

        uv_exe = _find_uv_executable()
        compositor = COMMON_SCRIPTS_DIR / "compose_sat_diff.py"
        cmd = [
            uv_exe, "run", "--with", "pillow", "python", str(compositor),
            "pano", str(ref_path), str(tmp_render), col_name, str(out_png),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if proc.returncode != 0:
            raise RuntimeError(f"compose_sat_diff.py pano 失敗：{proc.stderr or proc.stdout}")
    finally:
        for obj_name, was_hidden in prev_hide_render.items():
            obj = bpy.data.objects.get(obj_name)
            if obj is not None:
                obj.hide_render = was_hidden
        scene.camera = prev_camera
        scene.world = prev_world
        scene.render.engine = prev_engine
        scene.render.resolution_x, scene.render.resolution_y = prev_rx, prev_ry
        scene.render.resolution_percentage = prev_rp
        scene.render.image_settings.file_format = prev_fmt
        scene.render.image_settings.color_mode = prev_cm
        scene.render.filepath = prev_fp
        scene.render.film_transparent = prev_trans
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = prev_samples
        remove_collection_tree(temp_col_name, purge_orphans=True)
        if temp_world is not None and temp_world.name in bpy.data.worlds:
            bpy.data.worlds.remove(temp_world)
        scene.cycles.samples = previous_cycles
        if tmp_render.exists():
            tmp_render.unlink()

    return {
        "collection": col_name,
        "ref_crop": str(ref_path),
        "cam_pos": [round(float(v), 2) for v in cam_pos],
        "target_pos": [round(float(v), 2) for v in target_pos],
        "fov_deg": float(fov_deg),
        "panel_resolution": [res_x, res_y],
        "pano_diff": str(out_png),
    }
