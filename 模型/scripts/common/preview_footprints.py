"""階段 2.5：地形整地削平、貼地道路更新、多翼／弧形建築足跡白模預覽、過期場地歸檔與驗收算圖。"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Sequence

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import DOCS_DIR, REFERENCES_DIR, RENDERS_DIR
from .build_terrain import (
    DEM_X_MAX,
    DEM_X_MIN,
    DEM_Y_MAX,
    DEM_Y_MIN,
    SOUTH_GATE_XY,
    TerrainField,
    _meters_per_deg,
    apply_grading,
    fetch_or_load_dem,
)
from .import_osm import (
    BUFFER_METERS,
    _clip_polyline_to_buffer,
    _dist_pt_seg,
    _find_campus_way,
    _parse_osm,
    _point_in_poly,
    _polygon_centroid,
)
from .materials import get_emission_material, get_material, init_all_materials
from .mesh_utils import (
    _add_box_to_bm,
    _finalize_bmesh,
    assign_material,
    create_box,
    create_ribbon_mesh,
    ensure_metric_units,
    get_or_create_collection,
    remove_collection_tree,
    reset_collection,
)
from .verify_render import configure_eevee_render, create_temp_daylight_rig

FOOTPRINTS_PATH = DOCS_DIR / "footprints.json"
RENDER_DIR = RENDERS_DIR / "phase025_terrain_footprints"

# 細分地形格距（公尺）
TERRAIN_STEP_M = 5.0

# 經 Esri Z18 衛星圖比對確認與真實建築重疊之過期 OSM 運動場地標註（移入 OSM_Leisure_Archived 隱藏並排除整地/稽核）
ARCHIVED_LEISURE_NAMES = {"OSM_L03", "OSM_L05", "OSM_L06"}

ZONE_MAT_MAP = {
    "Zone_A": "zone_a_preview",
    "Zone_B": "zone_b_preview",
    "Zone_C": "zone_c_preview",
    "Zone_D": "zone_d_preview",
}


def _building_label_anchor(b: dict) -> tuple[float, float]:
    """回傳標籤與 base_z 採樣參考點（弧形看台取弧段中點而非圓心）。"""
    if b.get("shape_type") == "arc":
        ap = b["arc_params"]
        r_mid = 0.5 * (float(ap["inner_radius"]) + float(ap["outer_radius"]))
        a_mid = math.radians(0.5 * (float(ap["start_angle_deg"]) + float(ap["end_angle_deg"])))
        return (
            float(b["x"]) + r_mid * math.cos(a_mid),
            float(b["y"]) + r_mid * math.sin(a_mid),
        )
    return (float(b["x"]), float(b["y"]))


def _wing_world_rect(b: dict, wing: dict) -> dict:
    """將相對於母建築中心的子翼轉換為世界座標矩形。"""
    bx, by = float(b["x"]), float(b["y"])
    brot = math.radians(float(b.get("rotation_z", 0.0)))
    ca, sa = math.cos(brot), math.sin(brot)
    dx, dy = float(wing.get("dx", 0.0)), float(wing.get("dy", 0.0))
    return {
        "cx": bx + dx * ca - dy * sa,
        "cy": by + dx * sa + dy * ca,
        "width": float(wing["width"]),
        "depth": float(wing["depth"]),
        "rotation_z_deg": float(b.get("rotation_z", 0.0)) + float(wing.get("rotation_z", 0.0)),
    }


def _rect_corners(cx: float, cy: float, w: float, d: float, rot_deg: float) -> list[tuple[float, float]]:
    ang = math.radians(rot_deg)
    ca, sa = math.cos(ang), math.sin(ang)
    return [
        (cx + lx * ca - ly * sa, cy + lx * sa + ly * ca)
        for lx, ly in ((-w * 0.5, -d * 0.5), (w * 0.5, -d * 0.5), (w * 0.5, d * 0.5), (-w * 0.5, d * 0.5))
    ]


def _arc_polygon_2d(b: dict) -> list[tuple[float, float]]:
    ap = b["arc_params"]
    cx, cy = float(b["x"]), float(b["y"])
    r_in = float(ap["inner_radius"])
    r_out = float(ap["outer_radius"])
    a0 = math.radians(float(ap["start_angle_deg"]))
    a1 = math.radians(float(ap["end_angle_deg"]))
    segs = max(4, int(ap.get("segments", 16)))
    outer = []
    inner = []
    for i in range(segs + 1):
        a = a0 + (a1 - a0) * (i / segs)
        outer.append((cx + r_out * math.cos(a), cy + r_out * math.sin(a)))
        inner.append((cx + r_in * math.cos(a), cy + r_in * math.sin(a)))
    return outer + list(reversed(inner))


def _building_sub_polygons(b: dict) -> list[list[tuple[float, float]]]:
    if b.get("shape_type") == "arc":
        return [_arc_polygon_2d(b)]
    wings = b.get("wings")
    if wings:
        out = []
        for w in wings:
            wr = _wing_world_rect(b, w)
            out.append(_rect_corners(wr["cx"], wr["cy"], wr["width"], wr["depth"], wr["rotation_z_deg"]))
        return out
    return [_rect_corners(float(b["x"]), float(b["y"]), float(b["width"]), float(b["depth"]), float(b.get("rotation_z", 0.0)))]


def _segs_intersect(a1, a2, b1, b2) -> bool:
    def orient(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    o1 = orient(a1, a2, b1)
    o2 = orient(a1, a2, b2)
    o3 = orient(b1, b2, a1)
    o4 = orient(b1, b2, a2)
    return (o1 * o2 < 0.0) and (o3 * o4 < 0.0)


def _poly_min_dist_to_seg(poly: list[tuple[float, float]], p0, p1) -> float:
    n = len(poly)
    for i in range(n):
        if _segs_intersect(poly[i], poly[(i + 1) % n], p0, p1):
            return 0.0
    if _point_in_poly(p0[0], p0[1], poly) or _point_in_poly(p1[0], p1[1], poly):
        return 0.0
    dists = [_dist_pt_seg(c[0], c[1], p0[0], p0[1], p1[0], p1[1]) for c in poly]
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        dists.append(_dist_pt_seg(p0[0], p0[1], a[0], a[1], b[0], b[1]))
        dists.append(_dist_pt_seg(p1[0], p1[1], a[0], a[1], b[0], b[1]))
    return min(dists)


def _polys_overlap(p1: list[tuple[float, float]], p2: list[tuple[float, float]]) -> bool:
    if any(_point_in_poly(x, y, p2) for x, y in p1):
        return True
    if any(_point_in_poly(x, y, p1) for x, y in p2):
        return True
    n1, n2 = len(p1), len(p2)
    for i in range(n1):
        for j in range(n2):
            if _segs_intersect(p1[i], p1[(i + 1) % n1], p2[j], p2[(j + 1) % n2]):
                return True
    return False


def _audit_collisions(buildings: list[dict], roads: list[dict], active_leisure: list[dict]) -> dict:
    road_half_w = {"primary": 6.0, "secondary": 4.5, "tertiary": 3.25, "construction": 3.25, "residential": 2.5}
    road_hits = []
    leisure_hits = []
    for b in buildings:
        if b["id"] == "B01_SouthGate":
            continue
        sub_polys = _building_sub_polygons(b)
        b_road_hit = None
        for poly in sub_polys:
            for r in roads:
                hw = road_half_w.get(r["highway"], 2.0)
                for ch in r["chains"]:
                    for i in range(len(ch) - 1):
                        d = _poly_min_dist_to_seg(poly, ch[i], ch[i + 1])
                        if d < hw:
                            b_road_hit = (b["id"], r["id"], r["highway"], round(d, 2), hw)
                            break
                    if b_road_hit:
                        break
                if b_road_hit:
                    break
            if b_road_hit:
                break
        if b_road_hit:
            road_hits.append(b_road_hit)

        for it in active_leisure:
            if any(_polys_overlap(poly, it["pts"]) for poly in sub_polys):
                leisure_hits.append((b["id"], it["name"], it["tags"].get("sport", it["tags"].get("leisure", ""))))

    return {
        "road_conflicts": road_hits,
        "leisure_conflicts": leisure_hits,
    }


def _load_osm_context() -> tuple[list[tuple[float, float]], list[dict], list[dict], list[dict]]:
    """讀取校區邊界、裁切後道路折線，以及區分為保留／歸檔之運動場地清單。"""
    nodes, ways = _parse_osm(REFERENCES_DIR / "campus.osm")
    c_way = _find_campus_way(ways)
    raw_c = [nodes[n] for n in c_way["nds"] if n in nodes]
    if len(raw_c) > 1 and raw_c[0] == raw_c[-1]:
        raw_c = raw_c[:-1]
    lat0 = sum(p[0] for p in raw_c) / len(raw_c)
    lon0 = sum(p[1] for p in raw_c) / len(raw_c)
    mp_lat, mp_lon = _meters_per_deg(lat0)
    raw_poly = [((lon - lon0) * mp_lon, (lat - lat0) * mp_lat) for lat, lon in raw_c]
    sx, sy = _polygon_centroid(raw_poly)

    def ll2xy(lat: float, lon: float) -> tuple[float, float]:
        return ((lon - lon0) * mp_lon - sx, (lat - lat0) * mp_lat - sy)

    campus_poly = [(x - sx, y - sy) for x, y in raw_poly]
    roads = []
    leisure_all = []
    for w in ways:
        if w["id"] == c_way["id"]:
            continue
        tags = w["tags"]
        pts = [ll2xy(*nodes[n]) for n in w["nds"] if n in nodes]
        if len(pts) < 2:
            continue
        if "highway" in tags:
            chains = _clip_polyline_to_buffer(pts, campus_poly, BUFFER_METERS, step_m=5.0)
            if chains:
                roads.append({"id": w["id"], "highway": tags["highway"], "chains": chains})
        elif "leisure" in tags and len(pts) >= 4 and pts[0] == pts[-1]:
            ring = pts[:-1]
            cx, cy = _polygon_centroid(ring)
            if _point_in_poly(cx, cy, campus_poly):
                leisure_all.append({"id": w["id"], "pts": ring, "tags": tags})

    leisure_all.sort(key=lambda it: (-round(_polygon_centroid(it["pts"])[1] / 25.0), _polygon_centroid(it["pts"])[0]))
    active_leisure = []
    archived_leisure = []
    for idx, it in enumerate(leisure_all, start=1):
        cx, cy = _polygon_centroid(it["pts"])
        xs = [p[0] for p in it["pts"]]
        ys = [p[1] for p in it["pts"]]
        it["name"] = f"OSM_L{idx:02d}"
        it["cx"] = cx
        it["cy"] = cy
        it["w"] = max(xs) - min(xs)
        it["d"] = max(ys) - min(ys)
        if it["name"] in ARCHIVED_LEISURE_NAMES:
            archived_leisure.append(it)
        else:
            active_leisure.append(it)

    return campus_poly, roads, active_leisure, archived_leisure


def _archive_outdated_leisure_in_scene(osm_base: bpy.types.Collection) -> list[str]:
    """將過期的 OSM_L03 / L05 / L06 移入 OSM_Leisure_Archived 並設為視口／算圖隱藏。"""
    col_active = get_or_create_collection("OSM_Leisure", parent=osm_base)
    col_arch = get_or_create_collection("OSM_Leisure_Archived", parent=osm_base)
    col_arch.hide_viewport = True
    col_arch.hide_render = True

    moved = []
    for name in sorted(ARCHIVED_LEISURE_NAMES):
        obj = bpy.data.objects.get(name)
        if obj is None:
            continue
        if obj.name in col_active.objects:
            col_active.objects.unlink(obj)
        if obj.name not in col_arch.objects:
            col_arch.objects.link(obj)
        obj.hide_viewport = True
        obj.hide_render = True
        moved.append(name)
    return moved


def update_footprints_base_z(tf: TerrainField, fp_path: Path = FOOTPRINTS_PATH) -> tuple[dict, list[dict]]:
    """保留既有 footprints.json 的全部平面座標與 wings/arc 結構不動，僅依 DEM 高程場更新 base_z。"""
    fp_data = json.loads(fp_path.read_text(encoding="utf-8"))
    diffs: list[dict] = []
    for b in fp_data["buildings"]:
        old_z = float(b.get("base_z", 0.0))
        if b["id"] == "B01_SouthGate":
            new_z = 0.0
        else:
            sx, sy = _building_label_anchor(b)
            new_z = round(tf.sample(sx, sy), 2)
        b["base_z"] = new_z
        diffs.append({
            "id": b["id"],
            "name": b["name"],
            "old_base_z": old_z,
            "new_base_z": new_z,
            "delta_m": round(new_z - old_z, 2),
        })
    fp_data["dem_sources"] = tf.dem_data.get("sources", [])
    fp_data["dem_tif_file"] = tf.dem_data.get("tif_file", "")
    fp_data["smooth_sigma"] = tf.smooth_sigma
    fp_path.write_text(json.dumps(fp_data, ensure_ascii=False, indent=2), encoding="utf-8")
    return fp_data, diffs


def _build_graded_pads(buildings: list[dict], active_leisure: list[dict], tf: TerrainField) -> list[dict]:
    pads: list[dict] = []
    # 1. 建築基底整平（支援多翼 wings 與弧形 arc）
    for b in buildings:
        if b["id"] == "B01_SouthGate":
            continue
        target_z = float(b["base_z"])
        if b.get("shape_type") == "arc":
            ap = b["arc_params"]
            pads.append({
                "shape_type": "arc",
                "cx": float(b["x"]),
                "cy": float(b["y"]),
                "inner_radius": float(ap["inner_radius"]) - 1.5,
                "outer_radius": float(ap["outer_radius"]) + 1.5,
                "start_angle_deg": float(ap["start_angle_deg"]),
                "end_angle_deg": float(ap["end_angle_deg"]),
                "target_z": target_z,
                "blend_m": 5.0,
            })
        elif b.get("wings"):
            for wing in b["wings"]:
                wr = _wing_world_rect(b, wing)
                pads.append({
                    "cx": wr["cx"],
                    "cy": wr["cy"],
                    "width": wr["width"] + 3.0,
                    "depth": wr["depth"] + 3.0,
                    "rotation_z_deg": wr["rotation_z_deg"],
                    "target_z": target_z,
                    "blend_m": 5.0,
                })
        else:
            pads.append({
                "cx": float(b["x"]),
                "cy": float(b["y"]),
                "width": float(b["width"]) + 3.0,
                "depth": float(b["depth"]) + 3.0,
                "rotation_z_deg": float(b.get("rotation_z", 0.0)),
                "target_z": target_z,
                "blend_m": 5.0,
            })

    # 2. 僅針對經衛星確認保留之 13 處運動場地削平（排除過期 L03/L05/L06）
    for it in active_leisure:
        tz = round(tf.sample(it["cx"], it["cy"]), 2)
        it["platform_z"] = tz
        if it["name"] == "OSM_L16":
            pads.append({
                "cx": it["cx"],
                "cy": it["cy"],
                "width": it["w"] + 22.0,
                "depth": it["d"] + 38.0,
                "rotation_z_deg": 0.0,
                "target_z": tz,
                "blend_m": 7.0,
            })
        else:
            pads.append({
                "cx": it["cx"],
                "cy": it["cy"],
                "width": it["w"] + 4.0,
                "depth": it["d"] + 4.0,
                "rotation_z_deg": 0.0,
                "target_z": tz,
                "blend_m": 6.0,
            })

    # 3. 南門區域強制壓平為 Z = 0.0（最後套用，外緣 8 m 平滑過渡）
    pads.append({
        "cx": 264.8,
        "cy": -230.0,
        "width": 88.0,
        "depth": 30.0,
        "rotation_z_deg": -1.9,
        "target_z": 0.0,
        "blend_m": 8.0,
    })
    return pads


def _add_rotated_box_to_bm(
    bm: bmesh.types.BMesh,
    size: tuple[float, float, float],
    center: tuple[float, float, float],
    rot_z_deg: float,
    mat_index: int = 0,
) -> None:
    sx, sy, sz = size
    xf = (
        Matrix.Translation(center)
        @ Matrix.Rotation(math.radians(rot_z_deg), 4, "Z")
        @ Matrix.Diagonal((sx, sy, sz, 1.0))
    )
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=xf)
    verts = set(ret["verts"])
    for f in bm.faces:
        if all(v in verts for v in f.verts):
            f.material_index = mat_index


def _add_arc_solid_to_bm(
    bm: bmesh.types.BMesh,
    r_in: float,
    r_out: float,
    a0_deg: float,
    a1_deg: float,
    segs: int,
    z0: float,
    z1: float,
    mat_index: int,
) -> None:
    a0 = math.radians(a0_deg)
    a1 = math.radians(a1_deg)
    bi, bo, ti, to = [], [], [], []
    for i in range(segs + 1):
        a = a0 + (a1 - a0) * (i / segs)
        ca, sa = math.cos(a), math.sin(a)
        bi.append(bm.verts.new((r_in * ca, r_in * sa, z0)))
        bo.append(bm.verts.new((r_out * ca, r_out * sa, z0)))
        ti.append(bm.verts.new((r_in * ca, r_in * sa, z1)))
        to.append(bm.verts.new((r_out * ca, r_out * sa, z1)))

    created = []
    for i in range(segs):
        created.append(bm.faces.new((bo[i], bo[i + 1], to[i + 1], to[i])))
        created.append(bm.faces.new((bi[i + 1], bi[i], ti[i], ti[i + 1])))
        created.append(bm.faces.new((ti[i], to[i], to[i + 1], ti[i + 1])))
        created.append(bm.faces.new((bo[i], bi[i], bi[i + 1], bo[i + 1])))
    created.append(bm.faces.new((bi[0], bo[0], to[0], ti[0])))
    created.append(bm.faces.new((bo[-1], bi[-1], ti[-1], to[-1])))
    for f in created:
        f.material_index = mat_index


def _subdivide_polyline(pts: Sequence[tuple[float, float]], max_seg: float = 4.0) -> list[tuple[float, float]]:
    out: list[tuple[float, float]] = []
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        d = math.hypot(x1 - x0, y1 - y0)
        n = max(1, int(math.ceil(d / max_seg)))
        for k in range(n):
            t = k / n
            out.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
    out.append(pts[-1])
    return out


def _create_draped_ribbon(
    name: str,
    polylines_xy: list[list[tuple[float, float]]],
    width: float,
    z_offset: float,
    sample_fn,
    closed: bool,
    col: bpy.types.Collection,
    mat_key: str,
) -> bpy.types.Object | None:
    half_w = width * 0.5
    bm = bmesh.new()
    faces_created = 0
    for raw_line in polylines_xy:
        if len(raw_line) < 2:
            continue
        pts_in = list(raw_line)
        if closed:
            pts_in.append(raw_line[0])
        sub = _subdivide_polyline(pts_in, max_seg=4.0)
        if closed and len(sub) > 2:
            sub.pop()
        n = len(sub)
        if n < 2:
            continue

        seg_cnt = n if closed else n - 1
        norms = []
        for i in range(seg_cnt):
            dx = sub[(i + 1) % n][0] - sub[i][0]
            dy = sub[(i + 1) % n][1] - sub[i][1]
            ln = math.hypot(dx, dy)
            norms.append((0.0, 1.0) if ln < 1e-6 else (-dy / ln, dx / ln))

        lv, rv = [], []
        for i in range(n):
            if not closed and i == 0:
                ox, oy = norms[0][0] * half_w, norms[0][1] * half_w
            elif not closed and i == n - 1:
                ox, oy = norms[-1][0] * half_w, norms[-1][1] * half_w
            else:
                n0, n1 = norms[(i - 1) % seg_cnt], norms[i % seg_cnt]
                mx, my = n0[0] + n1[0], n0[1] + n1[1]
                ml = math.hypot(mx, my)
                if ml < 1e-4:
                    ox, oy = n1[0] * half_w, n1[1] * half_w
                else:
                    mx /= ml
                    my /= ml
                    denom = mx * n1[0] + my * n1[1]
                    sc = 2.2 if abs(denom) < 1e-3 else max(-2.2, min(2.2, 1.0 / denom))
                    ox, oy = mx * half_w * sc, my * half_w * sc
            px, py = sub[i]
            pl = (px + ox, py + oy)
            pr = (px - ox, py - oy)
            lv.append(bm.verts.new((pl[0], pl[1], sample_fn(pl[0], pl[1]) + z_offset)))
            rv.append(bm.verts.new((pr[0], pr[1], sample_fn(pr[0], pr[1]) + z_offset)))

        for i in range(seg_cnt):
            j = (i + 1) % n
            try:
                bm.faces.new((rv[i], rv[j], lv[j], lv[i]))
                faces_created += 1
            except ValueError:
                pass

    if faces_created == 0:
        bm.free()
        return None
    return _finalize_bmesh(bm, name=name, collection=col, material=mat_key)


def _make_terrain_sampler(xs: np.ndarray, ys: np.ndarray, z_grid: np.ndarray):
    step_x = float(xs[1] - xs[0])
    step_y = float(ys[1] - ys[0])
    nx = len(xs)
    ny = len(ys)

    def _sample(x: float, y: float) -> float:
        fx = max(0.0, min(nx - 1.000001, (x - float(xs[0])) / step_x))
        fy = max(0.0, min(ny - 1.000001, (y - float(ys[0])) / step_y))
        ix = int(fx)
        iy = int(fy)
        tx = fx - ix
        ty = fy - iy
        z00 = z_grid[iy, ix]
        z10 = z_grid[iy, ix + 1]
        z01 = z_grid[iy + 1, ix]
        z11 = z_grid[iy + 1, ix + 1]
        return float((z00 * (1.0 - tx) + z10 * tx) * (1.0 - ty) + (z01 * (1.0 - tx) + z11 * tx) * ty)

    return _sample


def _build_temp_top_labels(col_name: str, buildings: list[dict], active_leisure: list[dict]) -> bpy.types.Collection:
    remove_collection_tree(col_name)
    col = get_or_create_collection(col_name)

    bg_dark = get_emission_material("_MAT_P25_BgDark", (0.06, 0.08, 0.12, 1.0), strength=1.0)
    bg_gate = get_emission_material("_MAT_P25_BgGate", (0.72, 0.12, 0.10, 1.0), strength=1.0)
    txt_w = get_emission_material("_MAT_P25_TxtW", (1.0, 1.0, 1.0, 1.0), strength=1.05)
    txt_y = get_emission_material("_MAT_P25_TxtY", (1.0, 0.92, 0.30, 1.0), strength=1.05)
    grid_m = get_emission_material("_MAT_P25_Grid", (0.28, 0.32, 0.36, 1.0), strength=0.85)

    glines = []
    for gx in range(-400, 601, 100):
        glines.append([(float(gx), -300.0), (float(gx), 380.0)])
    for gy in range(-250, 351, 100):
        glines.append([(-480.0, float(gy)), (620.0, float(gy))])
    o_grid = create_ribbon_mesh("_P25_Grid", glines, width=0.9, z=56.0, collection=col, material=grid_m)
    if o_grid is not None:
        o_grid.visible_shadow = False

    nx, ny = -435.0, 330.0
    ns = create_ribbon_mesh("_P25_NorthShaft", [[(nx, ny - 26.0), (nx, ny + 14.0)]], width=5.0, z=58.0, collection=col, material=bg_dark)
    if ns is not None:
        ns.visible_shadow = False
    nbg = create_box("_P25_NorthBg", (24.0, 22.0, 0.4), location=(nx, ny + 36.0, 58.0), collection=col, material=bg_gate)
    nbg.visible_shadow = False
    c_n = bpy.data.curves.new("_P25_NorthTxt", type="FONT")
    c_n.body = "N"
    c_n.size = 20.0
    c_n.align_x = "CENTER"
    c_n.align_y = "CENTER"
    c_n.materials.append(txt_w)
    o_n = bpy.data.objects.new("_P25_NorthTxt", c_n)
    o_n.location = Vector((nx, ny + 36.0, 58.6))
    o_n.visible_shadow = False
    col.objects.link(o_n)

    for b in buildings:
        short_id = b["id"].split("_")[0]
        if b["id"] == "B01_SouthGate":
            short_id = "B01 Gate"
        lx, ly = _building_label_anchor(b)
        text = f"{short_id}\n{b['base_z']:+.1f}m"
        fsize = 7.4 if b["zone"] == "Zone_C" else 8.0
        est_w = max(len(short_id), 6) * fsize * 0.62 + 3.6
        est_h = fsize * 2.50 + 2.6
        z_top = 58.0
        bg_obj = create_box(
            f"_Bg_{b['id']}",
            (est_w, est_h, 0.3),
            location=(lx, ly, z_top),
            collection=col,
            material=(bg_gate if b["id"] == "B01_SouthGate" else bg_dark),
        )
        bg_obj.visible_shadow = False
        crv = bpy.data.curves.new(f"_Tx_{b['id']}", type="FONT")
        crv.body = text
        crv.size = fsize
        crv.align_x = "CENTER"
        crv.align_y = "CENTER"
        crv.space_line = 1.05
        crv.materials.append(txt_w if b["id"] == "B01_SouthGate" else txt_y)
        obj = bpy.data.objects.new(f"_Tx_{b['id']}", crv)
        obj.location = Vector((lx, ly, z_top + 0.5))
        obj.visible_shadow = False
        col.objects.link(obj)

    for it in active_leisure:
        if it["name"] == "OSM_L16":
            txt = f"L16 Soccer\n{it['platform_z']:+.1f}m"
            bg16 = create_box("_Bg_L16", (46.0, 22.0, 0.3), location=(it["cx"], it["cy"], 58.0), collection=col, material=bg_dark)
            bg16.visible_shadow = False
            crv = bpy.data.curves.new("_Tx_L16", type="FONT")
            crv.body = txt
            crv.size = 8.5
            crv.align_x = "CENTER"
            crv.align_y = "CENTER"
            crv.space_line = 1.05
            crv.materials.append(txt_w)
            obj = bpy.data.objects.new("_Tx_L16", crv)
            obj.location = Vector((it["cx"], it["cy"], 58.5))
            obj.visible_shadow = False
            col.objects.link(obj)

    return col


def _build_temp_profile_guides(col_name: str) -> bpy.types.Collection:
    remove_collection_tree(col_name)
    col = get_or_create_collection(col_name)
    line_m = get_emission_material("_MAT_P25_ProfLine", (0.20, 0.24, 0.30, 1.0), strength=0.95)
    zero_m = get_emission_material("_MAT_P25_ProfZero", (0.78, 0.16, 0.12, 1.0), strength=1.0)
    txt_m = get_emission_material("_MAT_P25_ProfTxt", (0.10, 0.12, 0.16, 1.0), strength=1.0)

    x_plane = 700.0
    for z in (0.0, 10.0, 20.0, 30.0, 40.0):
        ln_o = create_box(
            f"_ProfLine_{int(z)}",
            (0.5, 760.0, 0.45 if z == 0.0 else 0.25),
            location=(x_plane, 45.0, z),
            collection=col,
            material=(zero_m if z == 0.0 else line_m),
            base_z_zero=False,
        )
        ln_o.visible_shadow = False
        crv = bpy.data.curves.new(f"_ProfTxt_{int(z)}", type="FONT")
        crv.body = f"Z={z:+.0f}m"
        crv.size = 13.0
        crv.align_x = "LEFT"
        crv.align_y = "BOTTOM"
        crv.materials.append(txt_m)
        obj = bpy.data.objects.new(f"_ProfTxt_{int(z)}", crv)
        obj.location = Vector((x_plane + 1.0, -320.0, z + 1.2))
        obj.rotation_euler = (math.pi * 0.5, 0.0, math.pi * 0.5)
        obj.visible_shadow = False
        col.objects.link(obj)
    return col


def _render_phase025_views(buildings: list[dict], active_leisure: list[dict]) -> list[str]:
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    prev_cam, prev_world = scene.camera, scene.world
    prev_rx, prev_ry = scene.render.resolution_x, scene.render.resolution_y
    prev_fp = scene.render.filepath
    prev_engine = scene.render.engine
    prev_samples = getattr(scene.eevee, "taa_render_samples", 16)

    rig_name = "_Temp_P25_Rig"
    lbl_name = "_Temp_P25_Labels"
    prof_name = "_Temp_P25_Prof"
    temp_world = None
    rendered: list[str] = []

    try:
        _, cam_obj, temp_world = create_temp_daylight_rig(rig_name, bg_color=(0.76, 0.84, 0.92), sun_energy=3.0)
        scene.camera = cam_obj
        scene.world = temp_world

        # 1. 正上方足跡標註鳥瞰圖（1920x1200）
        configure_eevee_render(scene, 1920, 1200, samples=16)
        _build_temp_top_labels(lbl_name, buildings, active_leisure)
        cam_obj.data.type = "ORTHO"
        cam_obj.data.ortho_scale = 1180.0
        cam_obj.data.clip_start = 1.0
        cam_obj.data.clip_end = 3000.0
        cam_obj.location = Vector((75.0, 40.0, 420.0))
        cam_obj.rotation_euler = (0.0, 0.0, 0.0)
        p_top = RENDER_DIR / "top_footprints_labeled.png"
        scene.render.filepath = str(p_top)
        bpy.ops.render.render(write_still=True)
        rendered.append(str(p_top))
        remove_collection_tree(lbl_name, purge_orphans=True)

        # 2. 全校等角地形白模鳥瞰圖（1920x1080）
        configure_eevee_render(scene, 1920, 1080, samples=16)
        cam_obj.data.type = "PERSP"
        cam_obj.data.lens = 28.0
        cam_obj.data.clip_start = 1.0
        cam_obj.data.clip_end = 5000.0
        cam_obj.location = Vector((700.0, -680.0, 340.0))
        tgt = Vector((65.0, 10.0, 12.0))
        cam_obj.rotation_euler = (tgt - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
        p_iso = RENDER_DIR / "iso_terrain_footprints.png"
        scene.render.filepath = str(p_iso)
        bpy.ops.render.render(write_still=True)
        rendered.append(str(p_iso))

        # 3. 南北剖面側視圖（1920x900）
        configure_eevee_render(scene, 1920, 900, samples=16)
        _build_temp_profile_guides(prof_name)
        cam_obj.data.type = "ORTHO"
        cam_obj.data.ortho_scale = 820.0
        cam_obj.data.clip_start = 1.0
        cam_obj.data.clip_end = 4000.0
        cam_obj.location = Vector((1150.0, 45.0, 26.0))
        tgt_p = Vector((0.0, 45.0, 26.0))
        cam_obj.rotation_euler = (tgt_p - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
        p_side = RENDER_DIR / "side_profile_ns.png"
        scene.render.filepath = str(p_side)
        bpy.ops.render.render(write_still=True)
        rendered.append(str(p_side))
        remove_collection_tree(prof_name, purge_orphans=True)
    finally:
        remove_collection_tree(lbl_name, purge_orphans=True)
        remove_collection_tree(prof_name, purge_orphans=True)
        remove_collection_tree(rig_name, purge_orphans=True)
        if temp_world is not None and temp_world.name in bpy.data.worlds:
            bpy.data.worlds.remove(temp_world)
        for mat in list(bpy.data.materials):
            if mat.name.startswith("_MAT_P25_") and mat.users == 0:
                bpy.data.materials.remove(mat)

        scene.camera = prev_cam
        scene.world = prev_world
        scene.render.engine = prev_engine
        scene.render.resolution_x = prev_rx
        scene.render.resolution_y = prev_ry
        scene.render.filepath = prev_fp
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = prev_samples

    return rendered


def run_phase025(
    render_views: bool = True,
    update_base_z_only: bool = True,
) -> dict:
    """冪等執行階段 2.5：歸檔過期場地、依 footprints.json 整地削平、貼地道路與多翼／弧形彩模預覽。"""
    ensure_metric_units()
    init_all_materials(force_update=False)
    for k in ("terrain_campus", "zone_a_preview", "zone_b_preview", "zone_c_preview", "zone_d_preview"):
        get_material(k, fake_user=True, force_update=True)

    dem = fetch_or_load_dem()
    tf = TerrainField(dem)
    campus_poly, roads, active_leisure, archived_leisure = _load_osm_context()

    if not FOOTPRINTS_PATH.exists():
        raise FileNotFoundError(f"找不到建築足跡檔：{FOOTPRINTS_PATH}")
    if update_base_z_only:
        fp_data, base_z_diffs = update_footprints_base_z(tf, FOOTPRINTS_PATH)
    else:
        fp_data = json.loads(FOOTPRINTS_PATH.read_text(encoding="utf-8"))
        base_z_diffs = []
    buildings = fp_data["buildings"]

    osm_base = get_or_create_collection("OSM_Base")
    archived_moved = _archive_outdated_leisure_in_scene(osm_base)

    # 碰撞稽核（僅對保留的 13 處運動場地與道路）
    audit = _audit_collisions(buildings, roads, active_leisure)

    # 細分地形整地削平
    xs = np.arange(DEM_X_MIN, DEM_X_MAX + 0.1, TERRAIN_STEP_M, dtype=np.float64)
    ys = np.arange(DEM_Y_MIN, DEM_Y_MAX + 0.1, TERRAIN_STEP_M, dtype=np.float64)
    x_2d, y_2d = np.meshgrid(xs, ys)
    z_raw = tf.sample_grid(x_2d, y_2d)
    pads = _build_graded_pads(buildings, active_leisure, tf)
    z_graded = apply_grading(x_2d, y_2d, z_raw, pads)

    ny, nx = z_graded.shape
    col_terr = reset_collection("Env_Terrain")
    verts = [
        (float(x_2d[iy, ix]), float(y_2d[iy, ix]), float(z_graded[iy, ix]))
        for iy in range(ny)
        for ix in range(nx)
    ]
    faces = []
    for iy in range(ny - 1):
        row0 = iy * nx
        row1 = (iy + 1) * nx
        for ix in range(nx - 1):
            faces.append((row0 + ix, row0 + ix + 1, row1 + ix + 1, row1 + ix))

    mesh_t = bpy.data.meshes.new("Campus_Terrain_Graded")
    mesh_t.from_pydata(verts, [], faces)
    mesh_t.update()
    for poly_f in mesh_t.polygons:
        poly_f.use_smooth = True
    obj_t = bpy.data.objects.new("Campus_Terrain_Graded", mesh_t)
    col_terr.objects.link(obj_t)
    assign_material(obj_t, "terrain_campus")

    ground_pad = bpy.data.objects.get("OSM_Ground_Pad")
    if ground_pad is not None:
        ground_pad.hide_viewport = True
        ground_pad.hide_render = True

    sampler = _make_terrain_sampler(xs, ys, z_graded)

    # 重建貼地道路（OSM_Roads，維持於 OSM_Base 下）
    col_roads = reset_collection("OSM_Roads", parent=osm_base)
    groups: dict[str, list[list[tuple[float, float]]]] = {
        "primary": [], "secondary": [], "tertiary": [], "campus": [], "other": []
    }
    for r in roads:
        hw = r["highway"]
        if hw == "primary":
            groups["primary"].extend(r["chains"])
        elif hw == "secondary":
            groups["secondary"].extend(r["chains"])
        elif hw in ("tertiary", "construction"):
            groups["tertiary"].extend(r["chains"])
        elif hw == "residential":
            groups["campus"].extend(r["chains"])
        else:
            groups["other"].extend(r["chains"])

    road_specs = [
        ("OSM_Roads_Primary", "primary", 12.0, "road_asphalt", 0.052),
        ("OSM_Roads_Secondary", "secondary", 9.0, "road_asphalt", 0.054),
        ("OSM_Roads_Tertiary", "tertiary", 6.5, "road_asphalt", 0.056),
        ("OSM_Roads_Campus", "campus", 5.0, "road_campus", 0.058),
        ("OSM_Roads_Other", "other", 3.5, "road_campus", 0.060),
    ]
    for nm, key, w, mk, zoff in road_specs:
        if groups[key]:
            _create_draped_ribbon(nm, groups[key], w, zoff, sampler, False, col_roads, mk)

    # 重建貼地校界紅線
    col_bnd = get_or_create_collection("OSM_Boundary", parent=osm_base)
    old_bnd = bpy.data.objects.get("OSM_Campus_Boundary")
    if old_bnd is not None:
        bpy.data.objects.remove(old_bnd, do_unlink=True)
    _create_draped_ribbon("OSM_Campus_Boundary", [campus_poly], 3.0, 0.050, sampler, True, col_bnd, "boundary_line")

    # 抬升保留之 13 處運動場地至各自水平平台高度
    for it in active_leisure:
        obj_l = bpy.data.objects.get(it["name"])
        if obj_l is not None:
            obj_l.location.z = float(it["platform_z"]) + 0.02

    # 建立多翼／弧形彩色分區白模預覽（Footprints_Preview）含個別 skirt_depth 基礎裙腳
    col_prev = reset_collection("Footprints_Preview")
    skirt_mat = get_material("stone_base_gray")
    for b in buildings:
        if b.get("status") == "completed":
            continue
        h_total = float(b["floors"]) * float(b["floor_height"])
        z0 = float(b["base_z"])
        skirt_d = float(b.get("skirt_depth", 3.0))
        bm = bmesh.new()

        if b.get("shape_type") == "arc":
            ap = b["arc_params"]
            r_in = float(ap["inner_radius"])
            r_out = float(ap["outer_radius"])
            a0 = float(ap["start_angle_deg"])
            a1 = float(ap["end_angle_deg"])
            segs = max(6, int(ap.get("segments", 16)))
            _add_arc_solid_to_bm(bm, r_in, r_out, a0, a1, segs, 0.0, h_total, 0)
            _add_arc_solid_to_bm(bm, r_in - 0.2, r_out + 0.2, a0, a1, segs, -skirt_d, 0.0, 1)
        elif b.get("wings"):
            for wing in b["wings"]:
                dx, dy = float(wing.get("dx", 0.0)), float(wing.get("dy", 0.0))
                w, d = float(wing["width"]), float(wing["depth"])
                wrot = float(wing.get("rotation_z", 0.0))
                _add_rotated_box_to_bm(bm, (w, d, h_total), (dx, dy, h_total * 0.5), wrot, 0)
                _add_rotated_box_to_bm(bm, (w + 0.4, d + 0.4, skirt_d), (dx, dy, -skirt_d * 0.5), wrot, 1)
        else:
            w, d = float(b["width"]), float(b["depth"])
            _add_box_to_bm(bm, (w, d, h_total), (0.0, 0.0, h_total * 0.5), 0)
            _add_box_to_bm(bm, (w + 0.4, d + 0.4, skirt_d), (0.0, 0.0, -skirt_d * 0.5), 1)

        obj_b = _finalize_bmesh(
            bm,
            name=f"PV_{b['id']}",
            collection=col_prev,
            location=(float(b["x"]), float(b["y"]), z0),
            rotation_z=math.radians(float(b.get("rotation_z", 0.0))),
        )
        obj_b.data.materials.append(get_material(ZONE_MAT_MAP.get(b["zone"], "placeholder_white")))
        obj_b.data.materials.append(skirt_mat)

    bpy.context.view_layer.update()
    gate_z = sampler(SOUTH_GATE_XY[0], SOUTH_GATE_XY[1])
    rendered = _render_phase025_views(buildings, active_leisure) if render_views else []

    return {
        "stats": tf.campus_elevation_stats(campus_poly),
        "smooth_sigma": tf.smooth_sigma,
        "south_gate_graded_z": round(gate_z, 4),
        "archived_leisure": archived_moved,
        "active_leisure_count": len(active_leisure),
        "collision_audit": audit,
        "footprints_count": len(buildings),
        "preview_count": len(col_prev.objects),
        "base_z_diffs": base_z_diffs,
        "rendered_files": rendered,
    }


if __name__ == "__main__":
    print("[preview_footprints] done:", run_phase025())
