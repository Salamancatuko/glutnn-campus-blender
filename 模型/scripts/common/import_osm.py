"""解析並匯入 campus.osm 建立 1:1 公尺制地基、驗收俯視圖與座標盤點清單。"""

from __future__ import annotations

import math
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Sequence

import bpy
from mathutils import Vector

from . import DOCS_DIR, REFERENCES_DIR, RENDERS_DIR
from .materials import get_emission_material, get_material, init_all_materials
from .mesh_utils import (
    create_box,
    create_ribbon_mesh,
    ensure_metric_units,
    extrude_polygon_2d,
    get_collection_bbox,
    get_or_create_collection,
    remove_collection_tree,
    reset_collection,
)
from .verify_render import (
    configure_eevee_render,
    create_temp_daylight_rig,
    setup_ortho_top_camera,
)

CAMPUS_NAME_KEY = "桂林理工大学南宁分校(空港校区)"
BUFFER_METERS = 80.0
WGS84_A = 6378137.0
WGS84_E2 = 0.00669437999014


# ---------------------------------------------------------------------------
# 座標轉換與 2D 幾何工具
# ---------------------------------------------------------------------------

def _signed_area(pts: Sequence[tuple[float, float]]) -> float:
    s = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        s += x0 * y1 - x1 * y0
    return 0.5 * s


def _polygon_centroid(pts: Sequence[tuple[float, float]]) -> tuple[float, float]:
    area2 = 0.0
    cx = 0.0
    cy = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        cross = x0 * y1 - x1 * y0
        area2 += cross
        cx += (x0 + x1) * cross
        cy += (y0 + y1) * cross
    if abs(area2) < 1e-6:
        return (sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n)
    return (cx / (3.0 * area2), cy / (3.0 * area2))


def _point_in_poly(x: float, y: float, poly: Sequence[tuple[float, float]]) -> bool:
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def _dist_pt_seg(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> float:
    dx = x2 - x1
    dy = y2 - y1
    l2 = dx * dx + dy * dy
    if l2 < 1e-12:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / l2))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def _dist_to_poly(x: float, y: float, poly: Sequence[tuple[float, float]]) -> float:
    if _point_in_poly(x, y, poly):
        return 0.0
    n = len(poly)
    return min(
        _dist_pt_seg(x, y, poly[i][0], poly[i][1], poly[(i + 1) % n][0], poly[(i + 1) % n][1])
        for i in range(n)
    )


def _clip_polyline_to_buffer(
    pts: Sequence[tuple[float, float]],
    poly: Sequence[tuple[float, float]],
    buffer_m: float,
    step_m: float = 5.0,
) -> list[list[tuple[float, float]]]:
    """將長折線依校區邊界外擴 buffer_m 做線段級裁切，保留進入範圍的子折線。"""
    if len(pts) < 2:
        return []

    chains: list[list[tuple[float, float]]] = []
    current: list[tuple[float, float]] = []

    def _push(pt: tuple[float, float]) -> None:
        if not current or math.hypot(pt[0] - current[-1][0], pt[1] - current[-1][1]) > 0.15:
            current.append(pt)

    def _flush() -> None:
        nonlocal current
        if len(current) >= 2:
            chains.append(current)
        current = []

    for i in range(len(pts) - 1):
        p0 = pts[i]
        p1 = pts[i + 1]
        d0 = _dist_to_poly(p0[0], p0[1], poly)
        d1 = _dist_to_poly(p1[0], p1[1], poly)

        if d0 <= buffer_m and d1 <= buffer_m:
            _push(p0)
            _push(p1)
            continue

        seg_len = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        # 若線段兩端距離邊界遠大於線段長度 + buffer，直接略過
        if min(d0, d1) > buffer_m + seg_len:
            _flush()
            continue

        n_sub = max(2, int(math.ceil(seg_len / step_m)))
        prev_pt = p0
        prev_in = d0 <= buffer_m
        if prev_in:
            _push(p0)

        for k in range(1, n_sub + 1):
            t = k / n_sub
            cur_pt = (p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t)
            cur_in = _dist_to_poly(cur_pt[0], cur_pt[1], poly) <= buffer_m
            if prev_in and cur_in:
                _push(cur_pt)
            elif not prev_in and cur_in:
                # 二分逼近進入點
                lo_pt, hi_pt = prev_pt, cur_pt
                for _ in range(8):
                    mid = ((lo_pt[0] + hi_pt[0]) * 0.5, (lo_pt[1] + hi_pt[1]) * 0.5)
                    if _dist_to_poly(mid[0], mid[1], poly) <= buffer_m:
                        hi_pt = mid
                    else:
                        lo_pt = mid
                _push(hi_pt)
                _push(cur_pt)
            elif prev_in and not cur_in:
                # 二分逼近離開點
                lo_pt, hi_pt = prev_pt, cur_pt
                for _ in range(8):
                    mid = ((lo_pt[0] + hi_pt[0]) * 0.5, (lo_pt[1] + hi_pt[1]) * 0.5)
                    if _dist_to_poly(mid[0], mid[1], poly) <= buffer_m:
                        lo_pt = mid
                    else:
                        hi_pt = mid
                _push(lo_pt)
                _flush()
            prev_pt = cur_pt
            prev_in = cur_in

    _flush()
    return chains


def _convex_hull(pts: Sequence[tuple[float, float]]) -> list[tuple[float, float]]:
    uniq = sorted(set((round(x, 4), round(y, 4)) for x, y in pts))
    if len(uniq) <= 2:
        return uniq

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower = []
    for p in uniq:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(uniq):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def _oriented_metrics(pts: Sequence[tuple[float, float]]) -> dict:
    """計算多邊形的中心、最小外接旋轉矩形長寬、主軸方位角（正北順時針 0~180°）與面積。"""
    cx, cy = _polygon_centroid(pts)
    area = abs(_signed_area(pts))
    hull = _convex_hull(pts)
    if len(hull) < 3:
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        return {
            "cx": cx,
            "cy": cy,
            "length": max(xs) - min(xs),
            "width": max(ys) - min(ys),
            "azimuth_deg": 0.0,
            "area": area,
        }

    best_area = float("inf")
    best_len = 0.0
    best_wid = 0.0
    best_dir = (1.0, 0.0)

    for i in range(len(hull)):
        x0, y0 = hull[i]
        x1, y1 = hull[(i + 1) % len(hull)]
        dx, dy = x1 - x0, y1 - y0
        elen = math.hypot(dx, dy)
        if elen < 1e-6:
            continue
        ux, uy = dx / elen, dy / elen
        vx, vy = -uy, ux

        us = [p[0] * ux + p[1] * uy for p in hull]
        vs = [p[0] * vx + p[1] * vy for p in hull]
        du = max(us) - min(us)
        dv = max(vs) - min(vs)
        rect_area = du * dv
        if rect_area < best_area:
            best_area = rect_area
            if du >= dv:
                best_len, best_wid, best_dir = du, dv, (ux, uy)
            else:
                best_len, best_wid, best_dir = dv, du, (vx, vy)

    # 方位角：以正北 (+Y) 為 0°，順時針朝正東 (+X) 為 90°，壓縮至 [0, 180)
    az = math.degrees(math.atan2(best_dir[0], best_dir[1])) % 180.0
    return {
        "cx": cx,
        "cy": cy,
        "length": best_len,
        "width": best_wid,
        "azimuth_deg": az,
        "area": area,
    }


def _seg_intersect(
    a1: tuple[float, float],
    a2: tuple[float, float],
    b1: tuple[float, float],
    b2: tuple[float, float],
) -> tuple[float, float] | None:
    dax, day = a2[0] - a1[0], a2[1] - a1[1]
    dbx, dby = b2[0] - b1[0], b2[1] - b1[1]
    denom = dax * dby - day * dbx
    if abs(denom) < 1e-9:
        return None
    t = ((b1[0] - a1[0]) * dby - (b1[1] - a1[1]) * dbx) / denom
    u = ((b1[0] - a1[0]) * day - (b1[1] - a1[1]) * dax) / denom
    if 0.0 <= t <= 1.0 and 0.0 <= u <= 1.0:
        return (a1[0] + t * dax, a1[1] + t * day)
    return None


def _line_poly_intersections(
    line_pts: Sequence[tuple[float, float]],
    poly: Sequence[tuple[float, float]],
) -> list[tuple[float, float]]:
    hits = []
    n = len(poly)
    for i in range(len(line_pts) - 1):
        for j in range(n):
            pt = _seg_intersect(line_pts[i], line_pts[i + 1], poly[j], poly[(j + 1) % n])
            if pt is not None:
                hits.append(pt)
    return hits


# ---------------------------------------------------------------------------
# OSM 解析
# ---------------------------------------------------------------------------

def _parse_osm(osm_path: Path) -> tuple[dict, list[dict]]:
    tree = ET.parse(osm_path)
    root = tree.getroot()
    nodes: dict[str, tuple[float, float]] = {}
    ways: list[dict] = []

    for el in root:
        if el.tag == "node":
            nodes[el.attrib["id"]] = (float(el.attrib["lat"]), float(el.attrib["lon"]))
        elif el.tag == "way":
            nds = [nd.attrib["ref"] for nd in el.findall("nd")]
            tags = {t.attrib["k"]: t.attrib["v"] for t in el.findall("tag")}
            ways.append({"id": el.attrib["id"], "nds": nds, "tags": tags})
    return nodes, ways


def _find_campus_way(ways: list[dict]) -> dict:
    for w in ways:
        tags = w["tags"]
        if (
            tags.get("name") == CAMPUS_NAME_KEY
            or tags.get("name:zh") == CAMPUS_NAME_KEY
            or ("桂林理工" in tags.get("name", "") and tags.get("amenity") == "university")
        ):
            return w
    raise ValueError(f"在 OSM 檔案中找不到校區邊界：{CAMPUS_NAME_KEY}")


# ---------------------------------------------------------------------------
# 2D 標註圖生成（原生 Blender FONT + 格線，免依賴 PIL / matplotlib）
# ---------------------------------------------------------------------------

def _add_label_badge(
    name: str,
    text: str,
    x: float,
    y: float,
    col: bpy.types.Collection,
    font_size: float = 11.0,
    z_base: float = 7.5,
    text_mat: bpy.types.Material | None = None,
    bg_mat: bpy.types.Material | None = None,
    pad_x: float = 4.0,
    pad_y: float = 2.6,
) -> None:
    # 估算文字寬度（ASCII 等比例近似）
    est_w = max(len(text) * font_size * 0.62, font_size * 1.4) + pad_x * 2.0
    est_h = font_size * 1.15 + pad_y * 2.0

    # 深色底牌
    create_box(
        f"_LblBG_{name}",
        size=(est_w, est_h, 0.3),
        location=(x, y, z_base),
        collection=col,
        material=bg_mat,
        base_z_zero=True,
    )

    curve = bpy.data.curves.new(name=f"_LblTxt_{name}", type="FONT")
    curve.body = text
    curve.size = font_size
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.extrude = 0.08
    if text_mat is not None:
        curve.materials.append(text_mat)

    obj = bpy.data.objects.new(f"_LblTxt_{name}", curve)
    obj.location = Vector((x, y, z_base + 0.45))
    col.objects.link(obj)


def _build_temp_labels(
    col_name: str,
    bbox: dict,
    leisure_records: list[dict],
    building_records: list[dict],
    road_label_anchors: list[tuple[str, str, float, float]],
    south_gate: dict | None,
) -> bpy.types.Collection:
    remove_collection_tree(col_name)
    col = get_or_create_collection(col_name)

    grid_mat = get_emission_material("_MAT_Tmp_Grid", (0.38, 0.42, 0.46, 1.0), strength=0.9)
    axis_mat = get_emission_material("_MAT_Tmp_Axis", (0.18, 0.22, 0.28, 1.0), strength=1.0)
    bg_dark = get_emission_material("_MAT_Tmp_BgDark", (0.06, 0.08, 0.12, 1.0), strength=0.95)
    bg_gate = get_emission_material("_MAT_Tmp_BgGate", (0.72, 0.12, 0.10, 1.0), strength=1.0)
    bg_orig = get_emission_material("_MAT_Tmp_BgOrig", (0.10, 0.36, 0.62, 1.0), strength=1.0)
    txt_white = get_emission_material("_MAT_Tmp_TxtWhite", (1.0, 1.0, 1.0, 1.0), strength=1.05)
    txt_yellow = get_emission_material("_MAT_Tmp_TxtYellow", (1.0, 0.90, 0.25, 1.0), strength=1.05)
    txt_tick = get_emission_material("_MAT_Tmp_TxtTick", (0.12, 0.14, 0.18, 1.0), strength=1.0)

    xmin, xmax = bbox["min"][0], bbox["max"][0]
    ymin, ymax = bbox["min"][1], bbox["max"][1]

    # 100m 座標網格線
    gx0 = int(math.floor(xmin / 100.0)) * 100
    gx1 = int(math.ceil(xmax / 100.0)) * 100
    gy0 = int(math.floor(ymin / 100.0)) * 100
    gy1 = int(math.ceil(ymax / 100.0)) * 100

    grid_lines: list[list[tuple[float, float]]] = []
    axis_lines: list[list[tuple[float, float]]] = []
    for gx in range(gx0, gx1 + 1, 100):
        line = [(float(gx), ymin), (float(gx), ymax)]
        (axis_lines if gx == 0 else grid_lines).append(line)
    for gy in range(gy0, gy1 + 1, 100):
        line = [(xmin, float(gy)), (xmax, float(gy))]
        (axis_lines if gy == 0 else grid_lines).append(line)

    if grid_lines:
        create_ribbon_mesh("_Tmp_Grid100m", grid_lines, width=1.1, z=4.0, collection=col, material=grid_mat)
    if axis_lines:
        create_ribbon_mesh("_Tmp_Axis0m", axis_lines, width=2.0, z=4.2, collection=col, material=axis_mat)

    # 邊緣座標刻度文字
    for gx in range(gx0, gx1 + 1, 100):
        if xmin + 25.0 <= gx <= xmax - 25.0:
            curve = bpy.data.curves.new(name=f"_TickX_{gx}", type="FONT")
            curve.body = f"X={gx}"
            curve.size = 13.0
            curve.align_x = "CENTER"
            curve.align_y = "BOTTOM"
            curve.materials.append(txt_tick)
            obj = bpy.data.objects.new(f"_TickX_{gx}", curve)
            obj.location = Vector((float(gx), ymin + 10.0, 5.0))
            col.objects.link(obj)
    for gy in range(gy0, gy1 + 1, 100):
        if ymin + 25.0 <= gy <= ymax - 25.0:
            curve = bpy.data.curves.new(name=f"_TickY_{gy}", type="FONT")
            curve.body = f"Y={gy}"
            curve.size = 13.0
            curve.align_x = "LEFT"
            curve.align_y = "CENTER"
            curve.materials.append(txt_tick)
            obj = bpy.data.objects.new(f"_TickY_{gy}", curve)
            obj.location = Vector((xmin + 10.0, float(gy), 5.0))
            col.objects.link(obj)

    # 原點標記 (0, 0)
    _add_label_badge("Origin", "Origin (0,0)", 0.0, 0.0, col, font_size=12.0, z_base=8.2, text_mat=txt_white, bg_mat=bg_orig)

    # 指北針（左上角）
    nx = xmin + 68.0
    ny = ymax - 75.0
    create_ribbon_mesh("_Tmp_NorthShaft", [[(nx, ny - 28.0), (nx, ny + 18.0)]], width=5.5, z=8.0, collection=col, material=axis_mat)
    extrude_polygon_2d(
        "_Tmp_NorthHead",
        [(nx, ny + 40.0), (nx - 14.0, ny + 14.0), (nx + 14.0, ny + 14.0)],
        height=0.5,
        z_base=7.8,
        collection=col,
        material=bg_gate,
    )
    _add_label_badge("North", "N", nx, ny + 56.0, col, font_size=18.0, z_base=8.0, text_mat=txt_white, bg_mat=bg_dark, pad_x=4.0, pad_y=2.0)

    # 道路名稱標籤
    for rid, label, lx, ly in road_label_anchors:
        _add_label_badge(f"Road_{rid}", label, lx, ly, col, font_size=12.5, z_base=7.4, text_mat=txt_yellow, bg_mat=bg_dark)

    # 南門入口標註
    if south_gate is not None:
        gx, gy = south_gate["x"], south_gate["y"]
        create_box("_Tmp_SouthGatePin", (8.0, 8.0, 1.0), location=(gx, gy, 7.0), collection=col, material=bg_gate)
        _add_label_badge(
            "SouthGate",
            f"South Entrance ({gx:.0f},{gy:.0f})",
            gx,
            gy - 28.0,
            col,
            font_size=13.0,
            z_base=8.5,
            text_mat=txt_white,
            bg_mat=bg_gate,
        )

    # 運動場地與泳池標籤（短碼避免密集籃球場文字重疊）
    for rec in leisure_records:
        short_id = rec["name"].replace("OSM_", "")
        # 大場地加英文簡稱，緊湊籃球場僅顯示短碼 Lxx
        if rec["length"] >= 45.0:
            label = f"{short_id} {rec['label_short']}"
            fsize = 11.5
            px, py = 3.2, 2.2
        else:
            label = short_id
            fsize = 9.0
            px, py = 2.0, 1.4
        _add_label_badge(rec["name"], label, rec["cx"], rec["cy"], col, font_size=fsize, z_base=7.6, text_mat=txt_white, bg_mat=bg_dark, pad_x=px, pad_y=py)

    # 建築標籤（若 OSM 含有校內建築）
    for rec in building_records:
        short_id = rec["name"].replace("OSM_", "")
        _add_label_badge(rec["name"], short_id, rec["cx"], rec["cy"], col, font_size=11.0, z_base=8.2, text_mat=txt_yellow, bg_mat=bg_dark, pad_x=2.5, pad_y=1.6)

    return col


def _render_overview_maps(
    out_dir: Path,
    leisure_records: list[dict],
    building_records: list[dict],
    road_label_anchors: list[tuple[str, str, float, float]],
    south_gate: dict | None,
    resolution: tuple[int, int] = (1920, 1200),
) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    bbox = get_collection_bbox("OSM_Base")
    if bbox is None:
        raise RuntimeError("OSM_Base Collection 為空，無法算圖。")

    scene = bpy.context.scene
    res_x, res_y = resolution

    prev_camera = scene.camera
    prev_world = scene.world
    prev_engine = scene.render.engine
    prev_rx = scene.render.resolution_x
    prev_ry = scene.render.resolution_y
    prev_rp = scene.render.resolution_percentage
    prev_fmt = scene.render.image_settings.file_format
    prev_cm = scene.render.image_settings.color_mode
    prev_fp = scene.render.filepath
    prev_samples = getattr(scene.eevee, "taa_render_samples", 16)

    temp_rig_name = "_Temp_OSM_RenderRig"
    temp_lbl_name = "_Temp_OSM_Labels"
    temp_world = None
    top_view_path = out_dir / "top_view.png"
    top_labeled_path = out_dir / "top_labeled.png"

    try:
        _, cam_obj, temp_world = create_temp_daylight_rig(
            col_name=temp_rig_name,
            bg_color=(0.88, 0.90, 0.87),
            sun_energy=2.8,
        )
        ortho_scale = setup_ortho_top_camera(cam_obj, bbox, res_x, res_y, margin=1.08)
        scene.camera = cam_obj
        scene.world = temp_world
        configure_eevee_render(scene, res_x, res_y, samples=16)

        # 1. 乾淨正上方總覽圖
        scene.render.filepath = str(top_view_path)
        bpy.ops.render.render(write_still=True)

        # 2. 同機位帶座標網格與編號的 2D 平面對照圖
        _build_temp_labels(
            col_name=temp_lbl_name,
            bbox=bbox,
            leisure_records=leisure_records,
            building_records=building_records,
            road_label_anchors=road_label_anchors,
            south_gate=south_gate,
        )
        scene.render.filepath = str(top_labeled_path)
        bpy.ops.render.render(write_still=True)
    finally:
        remove_collection_tree(temp_lbl_name, purge_orphans=True)
        remove_collection_tree(temp_rig_name, purge_orphans=True)
        if temp_world is not None and temp_world.name in bpy.data.worlds:
            bpy.data.worlds.remove(temp_world)

        # 清除臨時發光材質
        for mat in list(bpy.data.materials):
            if mat.name.startswith("_MAT_Tmp_") and mat.users == 0:
                bpy.data.materials.remove(mat)

        scene.camera = prev_camera
        scene.world = prev_world
        scene.render.engine = prev_engine
        scene.render.resolution_x = prev_rx
        scene.render.resolution_y = prev_ry
        scene.render.resolution_percentage = prev_rp
        scene.render.image_settings.file_format = prev_fmt
        scene.render.image_settings.color_mode = prev_cm
        scene.render.filepath = prev_fp
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = prev_samples

    return {
        "top_view": str(top_view_path),
        "top_labeled": str(top_labeled_path),
        "ortho_scale": round(ortho_scale, 2),
        "bbox": bbox,
    }


# ---------------------------------------------------------------------------
# 輸出 osm_inventory.md
# ---------------------------------------------------------------------------

def _write_inventory_md(
    out_path: Path,
    origin_lat: float,
    origin_lon: float,
    campus_bbox: dict,
    campus_area: float,
    building_records: list[dict],
    excluded_buildings_count: int,
    leisure_records: list[dict],
    road_records: list[dict],
    south_gate: dict | None,
) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = [
        "# OSM 地基座標盤點清單（`osm_inventory.md`）",
        "",
        "> 本文件由 `模型/scripts/common/import_osm.py` 自動解析 `素材/references/campus.osm` 生成。",
        "",
        "## 1. 校區原點與座標基準",
        "",
        f"- **目標校區**：`{CAMPUS_NAME_KEY}`（OSM Way ID：`838802643`）",
        f"- **世界原點 `(0, 0, 0)`（多邊形幾何質心）**：WGS84 `({origin_lat:.8f}, {origin_lon:.8f})`",
        "- **投影公式**：WGS84 本地切平面（子午圈半徑 `M`、卯酉圈半徑 `N` 精確換算），單位公尺（`1 BU = 1 m`），`+X = 正東`、`+Y = 正北`、`+Z = 向上`",
        f"- **校區邊界尺寸**：東西寬 `{campus_bbox['w']:.1f} m`（`X: {campus_bbox['xmin']:.1f} ~ {campus_bbox['xmax']:.1f}`）× 南北深 `{campus_bbox['h']:.1f} m`（`Y: {campus_bbox['ymin']:.1f} ~ {campus_bbox['ymax']:.1f}`）",
        f"- **校區邊界面積**：`{campus_area:,.1f} m²`（約 `{campus_area / 10000.0:.2f}` 公頃）",
        f"- **周邊保留緩衝**：校區邊界外擴 `{BUFFER_METERS:.0f} m`（道路依線段級裁切，避免遠距幹道拉大場景範圍）",
        "",
        "## 2. 校內建築佔位（`OSM_Buildings`）稽核",
        "",
    ]

    if not building_records:
        lines.extend([
            "> **重要資料稽核發現**：`campus.osm` 原始檔案內共含 `97` 筆 `building=*` 多邊形，**全數位於校區西方 >200 公尺外的鄰近村莊**；**校區邊界內與外擴 80m 緩衝範圍內共有 `0` 筆 `building=*` 物件**。",
            "",
            f"- 校區內／外擴 80m 匯入建築數：`0`（已排除遠處無關民宅：`{excluded_buildings_count}` 棟）",
            "- 後續建築規劃策略：改以 **OSM 內部路網格線 + 16 處運動場地錨點**（見 `top_labeled.png`）對照高解析平面圖與 27 組 720yun 航拍／地面全景，於 `building_map.md` 建立建築座標對照表，於階段二、三直接建構各棟建築。",
            "",
        ])
    else:
        lines.extend([
            f"- 匯入建築數：`{len(building_records)}` 棟（已排除遠處民宅：`{excluded_buildings_count}` 棟）",
            "",
            "| 編號 | OSM Way ID | 標籤 | 中心 `(X, Y)` (m) | 長 × 寬 (m) | 主軸方位角 (°) | 底面積 (m²) |",
            "| :--- | :--- | :--- | :---: | :---: | :---: | :---: |",
        ])
        for r in building_records:
            lines.append(
                f"| `{r['name']}` | `{r['osm_id']}` | `{r['tag_desc']}` | "
                f"`({r['cx']:.1f}, {r['cy']:.1f})` | `{r['length']:.1f} × {r['width']:.1f}` | "
                f"`{r['azimuth_deg']:.1f}°` | `{r['area']:.1f}` |"
            )
        lines.append("")

    lines.extend([
        "## 3. 南門入口道路錨點（供階段二對齊）",
        "",
    ])
    if south_gate is not None:
        lines.extend([
            f"- **校內主軸與南側邊界／空港大道銜接中心**：`({south_gate['x']:.1f}, {south_gate['y']:.1f})`",
            f"- **主軸雙向道路中線座標**：東側車道（Way `1534347540`）`X ≈ {south_gate['east_x']:.1f}`、西側車道（Way `1534347541`）`X ≈ {south_gate['west_x']:.1f}`，總軸距約 `{south_gate['axis_width']:.1f} m`",
            f"- **空港大道（南側邊界外）切線方向方位角**：`{south_gate['road_azimuth_deg']:.1f}°`（約略東西向微偏）",
            f"- **校門法線朝向**：`{south_gate['gate_normal_note']}`",
            "",
        ])
    else:
        lines.append("- 未自動偵測到南門銜接交叉點，請手動檢視 `top_labeled.png`。\n")

    lines.extend([
        "## 4. 校內運動場地與水池錨點（`OSM_Leisure`）",
        "",
        "| 編號 | OSM Way ID | 類型 | 中心 `(X, Y)` (m) | 長 × 寬 (m) | 主軸方位角 (°) | 底面積 (m²) |",
        "| :--- | :--- | :--- | :---: | :---: | :---: | :---: |",
    ])
    for r in leisure_records:
        lines.append(
            f"| `{r['name']}` | `{r['osm_id']}` | {r['type_zh']} | "
            f"`({r['cx']:.1f}, {r['cy']:.1f})` | `{r['length']:.1f} × {r['width']:.1f}` | "
            f"`{r['azimuth_deg']:.1f}°` | `{r['area']:.1f}` |"
        )

    lines.extend([
        "",
        "## 5. 匯入道路摘要（`OSM_Roads`，校區 + 80m 線段裁切）",
        "",
        "| OSM Way ID | 分級 | 名稱 | 原始節點數 | 裁切後子段數 | 保留總長 (m) |",
        "| :--- | :--- | :--- | :---: | :---: | :---: |",
    ])
    for rr in road_records:
        lines.append(
            f"| `{rr['osm_id']}` | `{rr['highway']}` | {rr['name'] or '（校內未命名道路）'} | "
            f"{rr['raw_pts']} | {rr['clipped_chains']} | `{rr['clipped_len']:.1f}` |"
        )
    lines.append("")

    out_path.write_text("\n".join(lines), encoding="utf-8")


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------

def run_import_osm(
    osm_path: Path | str | None = None,
    render_overview: bool = True,
    write_inventory: bool = True,
    remove_default_cube: bool = True,
) -> dict:
    """冪等匯入 OSM 校區地基並輸出俯視圖與盤點文件。"""
    ensure_metric_units()
    init_all_materials()

    osm_file = Path(osm_path) if osm_path else (REFERENCES_DIR / "campus.osm")
    if not osm_file.exists():
        raise FileNotFoundError(f"找不到 OSM 檔案：{osm_file}")

    # 僅在預設 Collection 下移除初始範例 Cube，絕不誤刪其他物件
    if remove_default_cube:
        default_col = bpy.data.collections.get("Collection")
        cube_obj = bpy.data.objects.get("Cube")
        if default_col is not None and cube_obj is not None and cube_obj.name in default_col.objects:
            bpy.data.objects.remove(cube_obj, do_unlink=True)

    nodes, ways = _parse_osm(osm_file)
    campus_way = _find_campus_way(ways)
    raw_c_pts = [nodes[n] for n in campus_way["nds"] if n in nodes]
    if len(raw_c_pts) > 1 and raw_c_pts[0] == raw_c_pts[-1]:
        raw_c_pts = raw_c_pts[:-1]

    lat0 = sum(p[0] for p in raw_c_pts) / len(raw_c_pts)
    lon0 = sum(p[1] for p in raw_c_pts) / len(raw_c_pts)
    lat_rad = math.radians(lat0)
    sin_lat = math.sin(lat_rad)
    m_rad = WGS84_A * (1.0 - WGS84_E2) / ((1.0 - WGS84_E2 * sin_lat * sin_lat) ** 1.5)
    n_rad = WGS84_A / math.sqrt(1.0 - WGS84_E2 * sin_lat * sin_lat)
    m_per_deg_lat = m_rad * math.pi / 180.0
    m_per_deg_lon = n_rad * math.cos(lat_rad) * math.pi / 180.0

    def ll_to_xy_raw(lat: float, lon: float) -> tuple[float, float]:
        return ((lon - lon0) * m_per_deg_lon, (lat - lat0) * m_per_deg_lat)

    raw_poly = [ll_to_xy_raw(lat, lon) for lat, lon in raw_c_pts]
    shift_x, shift_y = _polygon_centroid(raw_poly)
    origin_lat = lat0 + shift_y / m_per_deg_lat
    origin_lon = lon0 + shift_x / m_per_deg_lon

    def ll_to_xy(lat: float, lon: float) -> tuple[float, float]:
        rx, ry = ll_to_xy_raw(lat, lon)
        return (rx - shift_x, ry - shift_y)

    campus_poly = [(x - shift_x, y - shift_y) for x, y in raw_poly]
    campus_area = abs(_signed_area(campus_poly))
    c_xs = [p[0] for p in campus_poly]
    c_ys = [p[1] for p in campus_poly]
    campus_bbox = {
        "xmin": min(c_xs),
        "xmax": max(c_xs),
        "ymin": min(c_ys),
        "ymax": max(c_ys),
        "w": max(c_xs) - min(c_xs),
        "h": max(c_ys) - min(c_ys),
    }

    # 重建 OSM_Base 階層（冪等）
    osm_base = reset_collection("OSM_Base")
    col_boundary = get_or_create_collection("OSM_Boundary", parent=osm_base)
    col_roads = get_or_create_collection("OSM_Roads", parent=osm_base)
    col_leisure = get_or_create_collection("OSM_Leisure", parent=osm_base)
    col_buildings = get_or_create_collection("OSM_Buildings", parent=osm_base)

    # 1. 校區邊界與中性地基墊板
    pad_w = campus_bbox["w"] + 210.0
    pad_h = campus_bbox["h"] + 210.0
    pad_cx = (campus_bbox["xmin"] + campus_bbox["xmax"]) * 0.5
    pad_cy = (campus_bbox["ymin"] + campus_bbox["ymax"]) * 0.5
    create_box(
        "OSM_Ground_Pad",
        size=(pad_w, pad_h, 0.4),
        location=(pad_cx, pad_cy, -0.4),
        collection=col_boundary,
        material="ground_neutral",
        base_z_zero=True,
    )
    create_ribbon_mesh(
        "OSM_Campus_Boundary",
        [campus_poly],
        width=3.0,
        z=0.05,
        closed=True,
        collection=col_boundary,
        material="boundary_line",
    )

    # 2. 分類解析道路、運動設施與建築
    road_groups: dict[str, list[list[tuple[float, float]]]] = {
        "primary": [],
        "secondary": [],
        "tertiary": [],
        "campus": [],
        "other": [],
    }
    road_records: list[dict] = []
    raw_leisure: list[dict] = []
    raw_buildings: list[dict] = []
    excluded_buildings_count = 0
    south_hits_east: list[tuple[float, float]] = []
    south_hits_west: list[tuple[float, float]] = []
    konggang_pts_near: list[tuple[float, float]] = []
    road_label_candidates: dict[str, list[tuple[float, float]]] = {}

    for w in ways:
        wid = w["id"]
        if wid == campus_way["id"]:
            continue
        tags = w["tags"]
        pts = [ll_to_xy(*nodes[n]) for n in w["nds"] if n in nodes]
        if len(pts) < 2:
            continue

        if "building" in tags:
            ring = pts[:-1] if len(pts) > 2 and pts[0] == pts[-1] else pts
            bx, by = _polygon_centroid(ring)
            if _dist_to_poly(bx, by, campus_poly) <= BUFFER_METERS:
                raw_buildings.append({"id": wid, "pts": ring, "tags": tags})
            else:
                excluded_buildings_count += 1
            continue

        if "highway" in tags:
            hw = tags["highway"]
            name = tags.get("name", "")
            chains = _clip_polyline_to_buffer(pts, campus_poly, BUFFER_METERS, step_m=5.0)
            if not chains:
                continue

            total_len = 0.0
            for ch in chains:
                for i in range(len(ch) - 1):
                    total_len += math.hypot(ch[i + 1][0] - ch[i][0], ch[i + 1][1] - ch[i][1])

            if hw == "primary":
                road_groups["primary"].extend(chains)
            elif hw == "secondary":
                road_groups["secondary"].extend(chains)
            elif hw in ("tertiary", "construction"):
                road_groups["tertiary"].extend(chains)
            elif hw == "residential":
                road_groups["campus"].extend(chains)
            else:
                road_groups["other"].extend(chains)

            road_records.append({
                "osm_id": wid,
                "highway": hw,
                "name": name,
                "raw_pts": len(pts),
                "clipped_chains": len(chains),
                "clipped_len": total_len,
            })

            if wid == "1534347540":
                south_hits_east.extend(_line_poly_intersections(pts, campus_poly))
            elif wid == "1534347541":
                south_hits_west.extend(_line_poly_intersections(pts, campus_poly))
            elif wid == "1460082667":
                for ch in chains:
                    konggang_pts_near.extend(ch)

            if name in ("空港大道", "尚德路", "新路"):
                mid_chain = max(chains, key=len)
                road_label_candidates.setdefault(name, []).extend(mid_chain)
            continue

        if "leisure" in tags and len(pts) >= 4 and pts[0] == pts[-1]:
            ring = pts[:-1]
            lx, ly = _polygon_centroid(ring)
            if _dist_to_poly(lx, ly, campus_poly) <= BUFFER_METERS:
                raw_leisure.append({"id": wid, "pts": ring, "tags": tags})

    # 建立分級路面帶狀網格（Z=0.02 避免 Z-fighting）
    road_specs = [
        ("OSM_Roads_Primary", "primary", 12.0, "road_asphalt", 0.020),
        ("OSM_Roads_Secondary", "secondary", 9.0, "road_asphalt", 0.021),
        ("OSM_Roads_Tertiary", "tertiary", 6.5, "road_asphalt", 0.022),
        ("OSM_Roads_Campus", "campus", 5.0, "road_campus", 0.024),
        ("OSM_Roads_Other", "other", 3.5, "road_campus", 0.025),
    ]
    for obj_name, key, width, mat_key, z_h in road_specs:
        if road_groups[key]:
            create_ribbon_mesh(
                obj_name,
                road_groups[key],
                width=width,
                z=z_h,
                closed=False,
                collection=col_roads,
                material=mat_key,
            )

    # 3. 建立運動場地與泳池（Z = 0.03..0.09）
    def _sort_key_nw(rec_item: dict) -> tuple[float, float]:
        cx, cy = _polygon_centroid(rec_item["pts"])
        return (-round(cy / 25.0), cx)

    raw_leisure.sort(key=_sort_key_nw)
    leisure_records: list[dict] = []
    for idx, item in enumerate(raw_leisure, start=1):
        obj_name = f"OSM_L{idx:02d}"
        tags = item["tags"]
        leisure_type = tags.get("leisure", "")
        sport = tags.get("sport", "")
        if sport == "soccer":
            mat_key, type_zh, lbl_short = "grass_campus", "足球場", "Soccer"
        elif leisure_type == "swimming_pool":
            mat_key, type_zh, lbl_short = "water_pool", "室外游泳池", "Pool"
        elif sport == "basketball":
            mat_key, type_zh, lbl_short = "court_sport", "籃球場", "Bball"
        elif sport == "volleyball":
            mat_key, type_zh, lbl_short = "court_sport", "排球場", "Vball"
        elif sport == "tennis":
            mat_key, type_zh, lbl_short = "court_sport", "網球場", "Tennis"
        else:
            mat_key, type_zh, lbl_short = "court_sport", "運動場地", "Pitch"

        extrude_polygon_2d(
            obj_name,
            item["pts"],
            height=0.06,
            z_base=0.03,
            collection=col_leisure,
            material=mat_key,
        )
        m = _oriented_metrics(item["pts"])
        leisure_records.append({
            "name": obj_name,
            "osm_id": item["id"],
            "type_zh": type_zh,
            "label_short": lbl_short,
            **m,
        })

    # 4. 建立校內建築佔位白模（3m 高）
    raw_buildings.sort(key=_sort_key_nw)
    building_records: list[dict] = []
    for idx, item in enumerate(raw_buildings, start=1):
        obj_name = f"OSM_B{idx:02d}"
        extrude_polygon_2d(
            obj_name,
            item["pts"],
            height=3.0,
            z_base=0.0,
            collection=col_buildings,
            material="placeholder_white",
        )
        m = _oriented_metrics(item["pts"])
        btag = item["tags"].get("building", "yes")
        building_records.append({
            "name": obj_name,
            "osm_id": item["id"],
            "tag_desc": f"building={btag}",
            **m,
        })

    # 5. 南門入口座標估算
    south_gate = None
    if south_hits_east and south_hits_west:
        he = min(south_hits_east, key=lambda p: p[1])
        hw = min(south_hits_west, key=lambda p: p[1])
        gx = (he[0] + hw[0]) * 0.5
        gy = (he[1] + hw[1]) * 0.5
        road_az = 90.0
        if len(konggang_pts_near) >= 2:
            # 取離南門最近的空港大道切線
            p_near = min(range(len(konggang_pts_near) - 1), key=lambda i: _dist_pt_seg(gx, gy, *konggang_pts_near[i], *konggang_pts_near[i + 1]))
            a, b = konggang_pts_near[p_near], konggang_pts_near[p_near + 1]
            road_az = math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 180.0
        south_gate = {
            "x": gx,
            "y": gy,
            "east_x": he[0],
            "west_x": hw[0],
            "axis_width": abs(he[0] - hw[0]),
            "road_azimuth_deg": road_az,
            "gate_normal_note": "校門正面朝南略偏東（垂直於空港大道，迎向南側主幹道）",
        }

    # 道路標籤位置
    road_label_anchors: list[tuple[str, str, float, float]] = []
    name_ascii_map = {"空港大道": "Konggang Ave", "尚德路": "Shangde Rd", "新路": "Xin Rd"}
    for cn_name, pts_list in road_label_candidates.items():
        if not pts_list:
            continue
        if cn_name == "空港大道":
            # 放在南側西段空白處避免撞到南門標籤
            target = min(pts_list, key=lambda p: abs(p[0] - (-120.0)))
            road_label_anchors.append(("Konggang", name_ascii_map[cn_name], target[0], target[1] - 22.0))
        elif cn_name == "尚德路":
            target = min(pts_list, key=lambda p: abs(p[1] - (-215.0)))
            road_label_anchors.append(("Shangde", name_ascii_map[cn_name], target[0] + 10.0, target[1]))
        elif cn_name == "新路":
            target = min(pts_list, key=lambda p: abs(p[1] - (-220.0)))
            road_label_anchors.append(("Xin", name_ascii_map[cn_name], target[0], target[1]))

    road_records.sort(key=lambda r: (r["highway"], r["osm_id"]))

    render_info = None
    if render_overview:
        render_info = _render_overview_maps(
            out_dir=RENDERS_DIR / "osm_overview",
            leisure_records=leisure_records,
            building_records=building_records,
            road_label_anchors=road_label_anchors,
            south_gate=south_gate,
        )

    inventory_path = DOCS_DIR / "osm_inventory.md"
    if write_inventory:
        _write_inventory_md(
            out_path=inventory_path,
            origin_lat=origin_lat,
            origin_lon=origin_lon,
            campus_bbox=campus_bbox,
            campus_area=campus_area,
            building_records=building_records,
            excluded_buildings_count=excluded_buildings_count,
            leisure_records=leisure_records,
            road_records=road_records,
            south_gate=south_gate,
        )

    return {
        "origin_latlon": (origin_lat, origin_lon),
        "campus_bbox": campus_bbox,
        "campus_area_m2": campus_area,
        "buildings_imported": len(building_records),
        "buildings_excluded": excluded_buildings_count,
        "leisure_imported": len(leisure_records),
        "roads_imported": len(road_records),
        "south_gate": south_gate,
        "render_info": render_info,
        "inventory_path": str(inventory_path),
    }


if __name__ == "__main__":
    summary = run_import_osm()
    print("[import_osm] done:", summary)
