"""階段四步驟 2：實例化植栽、外圍 150 m DEM 山坡林帶、校內路燈與廣場長椅。

Collections：
- `Assets_Templates`（隱藏）：6 款風格化低面數母版（闊葉行道樹、亞熱帶棕櫚、山坡針闊林樹、灌木叢、校內雙頭路燈、長椅）
- `Env_Props`：下轄 4 個子集合，全面採用 **共用 Mesh Data 連結實例（Linked Duplicates）**
  - `Env_Props_StreetTrees`
  - `Env_Props_PalmsShrubs`
  - `Env_Props_HillForest`
  - `Env_Props_Furniture`

安全鐵律：
1. 每個實例直接採樣 `Env_Terrain` (`Campus_Terrain_Graded`) 實際高度並微陷（樹木 -0.08m、路燈長椅 -0.02m）防斜坡懸空。
2. 嚴格碰撞排除：全校 31 棟建築（含全部 `wings` 與 `D03` 弧形，外擴安全距）、全路網（含微修後的 `1534347546`）、
   全部 13 處運動場地＋400m 跑道外環、飛夢湖（保留湖心島）、秀雅園小水池與慧智園核心鋪裝區。
3. 所有材質統一取自 `common.materials`（零 `.00x` 重複材質）。
"""

from __future__ import annotations

import json
import math
import random
from typing import Callable, Sequence

import bmesh
import bpy
from mathutils import Matrix, Vector

from common import DOCS_DIR
from common.build_terrain import DEM_X_MAX, DEM_X_MIN, DEM_Y_MAX, DEM_Y_MIN
from common.building_kit import BuildingBM
from common.import_osm import _dist_pt_seg, _point_in_poly
from common.materials import init_all_materials
from common.mesh_utils import ensure_metric_units, get_or_create_collection, reset_collection
from common.preview_footprints import _load_osm_context, _subdivide_polyline, _wing_world_rect

from buildings.env_ground_roads import (
    FEIMENG_ISLAND_CENTER,
    FEIMENG_ISLAND_RX,
    FEIMENG_ISLAND_RY,
    FEIMENG_LAKE_POLY,
    HUIZHI_CENTER,
    HUIZHI_NORTH_PLAZA,
    HUIZHI_R_OUT,
    SOUTH_GATE_BOX,
    TRACK_CENTER,
    TRACK_OUTER_R,
    TRACK_STRAIGHT_L,
    XIUYA_POND_POLY,
    _chaikin_smooth_closed,
    get_adjusted_osm_roads,
    get_live_terrain_sampler,
)

TEMPLATES_COL = "Assets_Templates"
PROPS_COL = "Env_Props"
FOOTPRINTS_PATH = DOCS_DIR / "footprints.json"


# ---------------------------------------------------------------------------
# 1. 風格化低面數母版製作（Assets_Templates，全數隱藏並共享 Mesh Data）
# ---------------------------------------------------------------------------

def _add_cone(
    bb: BuildingBM,
    r1: float,
    r2: float,
    depth: float,
    center: tuple[float, float, float],
    mat_key: str,
    segs: int = 8,
    rot_x_deg: float = 0.0,
    rot_y_deg: float = 0.0,
    rot_z_deg: float = 0.0,
) -> None:
    mi = bb.mat_idx(mat_key)
    m_rot = (
        Matrix.Rotation(math.radians(rot_z_deg), 4, "Z")
        @ Matrix.Rotation(math.radians(rot_y_deg), 4, "Y")
        @ Matrix.Rotation(math.radians(rot_x_deg), 4, "X")
    )
    xf = bb.xform @ Matrix.Translation(center) @ m_rot
    ret = bmesh.ops.create_cone(
        bb.bm,
        cap_ends=True,
        cap_tris=False,
        segments=segs,
        radius1=r1,
        radius2=r2,
        depth=depth,
        matrix=xf,
    )
    seen = set()
    for v in ret["verts"]:
        for f in v.link_faces:
            if f not in seen:
                f.material_index = mi
                seen.add(f)


def _add_ico(
    bb: BuildingBM,
    radii: tuple[float, float, float],
    center: tuple[float, float, float],
    mat_key: str,
    subdivisions: int = 2,
) -> None:
    mi = bb.mat_idx(mat_key)
    xf = bb.xform @ Matrix.Translation(center) @ Matrix.Diagonal((radii[0], radii[1], radii[2], 1.0))
    ret = bmesh.ops.create_icosphere(bb.bm, subdivisions=subdivisions, radius=1.0, matrix=xf)
    seen = set()
    for v in ret["verts"]:
        for f in v.link_faces:
            if f not in seen:
                f.material_index = mi
                seen.add(f)


def _build_templates() -> dict[str, bpy.types.Mesh]:
    col = reset_collection(TEMPLATES_COL)
    templates: dict[str, bpy.types.Mesh] = {}

    steel,wood,leaf='metal_dark_gray','tree_trunk','foliage_broadleaf'
    def finish(key,smooth=False):
        o=bb.finalize('TPL_'+key,col,(0,0,0))
        templates[key]=o.data
        if smooth:
            for f in o.data.polygons: f.use_smooth=True
            assert 400<=len(o.data.polygons)<=1500,(key,len(o.data.polygons))
    for key in ('broadleaf','flower','shrub','hill_pine'):
        bb=BuildingBM()
        pine=key=='hill_pine'
        shrub=key=='shrub'
        height=8.5 if pine else (.65 if shrub else 4.98)
        _add_cone(bb,.235,.056,height,(0,0,height/2),wood,12)
        for j in range(13):
            with bb.wing(0,0,j*137.508):
                q=j/13
                if pine:
                    z=3+q*6.5
                    r=2.34-1.87*q
                    _add_cone(bb,r,.16,2.85,(0,0,z),'foliage_hill_pine' if j%3 else leaf,11)
                    _add_ico(bb,(r*.76,r*.55,1.27),(r*.59,0,z-.24),'foliage_hill_pine',1)
                elif shrub:
                    _add_ico(bb,(.57,.53,.48),(.77*(1-q),0,.38+.46*q),'shrub_green' if j%4 else leaf,2)
                else:
                    z=3.14+2.53*q
                    r=1.72-1.05*q
                    _add_cone(bb,.114,.04,math.hypot(r,1.33),(r/2,0,z-.665),wood,7,rot_y_deg=math.degrees(math.atan(r/1.33)))
                    _add_ico(bb,(1.17+.23*math.sin(j),1.13,.85+.29*q),(r,0,z),leaf if j%3 else 'shrub_green',2)
                    if key=='flower':
                        _add_ico(bb,(.48,.58,.34),(r+.94,0,z+.63),'shrub_purple',1)
        finish(key,True)
    bb=BuildingBM()
    _add_cone(bb,.24,.14,6.55,(0,0,3.26),wood,12)
    for j in range(16):
        _add_cone(bb,.215,.214,.066,(0,0,.43+j*.37),wood,10)
    for j in range(14):
        with bb.wing(0,0,j*137.5):
            rings=[]
            for k in range(11):
                t=k/10
                z=6.41+(2.8+.48*(j%4))*t-4.14*t*t
                x=t*(3.4-.25*(j%4))
                w=.025+.39*math.sin(math.pi*t)**.65
                rings.append([bb._new_vert((x,sy*w,z-abs(sy)*.21)) for sy in (-1,0,1)])
                if k:
                    for i in (0,1):
                        p,r=rings[-2:]
                        bb._make_face((p[i],p[i+1],r[i+1],r[i]),bb.mat_idx('foliage_palm' if j%3 else leaf))
                    if k<10:
                        for sign in (-1,1):
                            v=bb._new_vert((x+.29,sign*w*1.52,z-.45))
                            bb._make_face((rings[-2][1+sign],rings[-1][1+sign],v),bb.mat_idx('foliage_palm'))
    finish('palm',True)
    for key in ('lamp','single'):
        bb=BuildingBM()
        _add_cone(bb,.28,.21,.62,(0,0,.31),'stone_base_gray',12)
        _add_cone(bb,.115,.054,6.42,(0,0,3.76),steel,12)
        for z in (.65,5.88,6.93): _add_cone(bb,.14,.14,.09,(0,0,z),'gold_plaque',12)
        for sign in ((1,-1) if key=='lamp' else (1,)):
            for i in range(7):
                a=(i+.5)*math.pi/14
                bb.box((.234,.085,.091),(sign*.96*math.sin(a),0,6.0+.815*math.cos(a)),steel,rot_y_deg=sign*math.degrees(a))
            with bb.wing(sign*.96,0):
                _add_cone(bb,.23,.165,.61,(0,0,5.775),'lamp_glow',8)
                for z in (5.46,6.11): _add_cone(bb,.28,.21,.11,(0,0,z),steel,8)
                for j in range(4):
                    with bb.wing(0,0,j*90): bb.box((.036,.036,.63),(.213,0,5.77),steel)
        finish(key)
    bb=BuildingBM()
    for sx in (-.72,.72):
        bb.box((.085,.51,.46),(sx,0,.23),steel)
        bb.box((.08,.08,.56),(sx,-.2,.68),steel)
    for j in range(5):
        bb.box((1.8,.085,.064),(0,j*.1-.2,.46),'bench_wood')
        if j<4: bb.box((1.8,.065,.08),(0,-.21,.59+j*.1),'bench_wood')
    finish('bench')
    bb=BuildingBM()
    for j,m in enumerate(('accent_blue_gray','foliage_broadleaf','accent_orange')):
        bb.box((.412,.48,.95),((j-1)*.46,0,.475),m)
        bb.box((.32,.54,.16),((j-1)*.46,0,.77),steel)
    bb.box((1.52,.66,.13),(0,0,1.04),steel)
    finish('bins')
    bb=BuildingBM()
    for sign in (-1,1): bb.box((.09,.11,2.39),(sign*1.45,0,1.16),steel)
    bb.box((3,.15,1.48),(0,0,1.59),'sign_blue')
    bb.box((3.38,.73,.12),(0,0,2.39),'roof_slate_blue')
    for j in range(4): bb.box((.62,.17,1.06),((j-1.5)*.706,0,1.52),'wall_white_gray')
    finish('board')
    bb=BuildingBM()
    _add_cone(bb,.078,.042,12,(0,0,6),'metal_stainless',10)
    bb.box((2.27,.044,1.51),(1.14,0,11.18),'roof_crimson_tile')
    bb.box((2.4,2.4,.39),(0,0,.18),'stone_ashlar_gray')
    finish('flag')
    for j,m in enumerate(('wall_white_gray','accent_blue_gray','wall_red_brick')):
        bb=BuildingBM()
        bb.box((4.58,2.31,.16),(0,0,-.053),'road_asphalt')
        bb.box((4.08,1.79,.66),(0,0,.64),m)
        bb.box((1.93,1.64,.58),(-.18,0,1.189),'glass_arch_dark')
        for sign in (-1,1):
            bb.box((.69,1.635,.22),(-.18+sign*1.118,0,1.145),'glass_arch_dark',rot_y_deg=sign*51)
            bb.box((.092,1.77,.11),(sign*2.055,0,.456),steel)
            bb.box((.23,.21,.1),(.62,sign*.921,1.034),m)
            bb.box((.104,.52,.128),(-2.028,sign*.55,.785),'roof_crimson_tile')
        bb.box((1.94,1.68,.086),(-.18,0,1.47),m)
        for sy in (-1,1):
            bb.box((.11,.085,.57),(-.24,sy*.81,1.2),m)
            bb.box((.08,.43,.155),(2.035,.58*sy,.75),'wall_ivory_white')
            for sx in (-1,1):
                _add_cone(bb,.326,.326,.235,(sx*1.32,sy*.866,.349),steel,12,rot_x_deg=90)
                _add_cone(bb,.168,.168,.246,(sx*1.32,sy*.866,.349),'metal_stainless',12,rot_x_deg=90)
        finish('car'+str(j))
    bb=BuildingBM()
    bb.box((6.9,2.66,.17),(0,0,-.052),'concrete_plaza')
    bb.box((6.86,2.64,.13),(0,0,2.42),'roof_metal_lightblue',rot_x_deg=6)
    for x in (-3.17,0,3.17):
        bb.box((.092,.092,2.57),(x,.97,1.26),steel)
        bb.box((.09,2.56,.092),(x,0,2.31),steel,rot_x_deg=6)
    for i in range(8):
        x=-2.73+.78*i
        for sy in (-.54,.54):
            _add_cone(bb,.258,.258,.088,(x,sy,.28),steel,12,rot_y_deg=90)
        bb.box((.32,1,.28),(x,0,.525),'accent_blue_gray')
        bb.box((.33,.62,.14),(x,.12,.768),steel)
        bb.box((.08,.11,.74),(x,-.46,.68),steel)
        bb.box((.58,.07,.07),(x,-.46,1.05),steel)
    finish('shed')
    # 隱藏母版集合（但保持 Mesh Data 供連結實例使用）
    col.hide_viewport = True
    col.hide_render = True
    for o in col.objects:
        o.hide_viewport = True
        o.hide_render = True
        o.data.use_fake_user = False
    return templates


# ---------------------------------------------------------------------------
# 2. 空間碰撞排除遮罩（建築、道路、運動場、水體、廣場）
# ---------------------------------------------------------------------------

class SpatialMask:
    """快速空間排除檢查器：確保零樹木或路燈穿入建築、道路、跑道或湖面。"""

    def __init__(self) -> None:
        fp = json.loads(FOOTPRINTS_PATH.read_text(encoding="utf-8"))
        self.rect_zones: list[tuple[float, float, float, float, float, float, float]] = []
        self.arc_zones: list[dict] = []

        for b in fp["buildings"]:
            if b.get("shape_type") == "arc":
                ap = b["arc_params"]
                self.arc_zones.append({
                    "cx": float(b["x"]),
                    "cy": float(b["y"]),
                    "r_in": float(ap["inner_radius"]),
                    "r_out": float(ap["outer_radius"]),
                    "a0": math.radians(float(ap["start_angle_deg"])),
                    "a1": math.radians(float(ap["end_angle_deg"])),
                })
            elif b.get("wings"):
                for w in b["wings"]:
                    wr = _wing_world_rect(b, w)
                    ang = math.radians(-wr["rotation_z_deg"])
                    self.rect_zones.append((
                        wr["cx"], wr["cy"], wr["width"] * 0.5, wr["depth"] * 0.5,
                        math.cos(ang), math.sin(ang), math.hypot(wr["width"], wr["depth"]) * 0.5,
                    ))
            else:
                cx, cy = float(b["x"]), float(b["y"])
                hw, hd = float(b["width"]) * 0.5, float(b["depth"]) * 0.5
                ang = math.radians(-float(b.get("rotation_z", 0.0)))
                self.rect_zones.append((cx, cy, hw, hd, math.cos(ang), math.sin(ang), math.hypot(hw, hd)))

        # 加入南門緩衝鋪面
        sg_cx = (SOUTH_GATE_BOX[0] + SOUTH_GATE_BOX[1]) * 0.5
        sg_cy = (SOUTH_GATE_BOX[2] + SOUTH_GATE_BOX[3]) * 0.5
        sg_hw = (SOUTH_GATE_BOX[1] - SOUTH_GATE_BOX[0]) * 0.5
        sg_hd = (SOUTH_GATE_BOX[3] - SOUTH_GATE_BOX[2]) * 0.5
        self.rect_zones.append((sg_cx, sg_cy, sg_hw, sg_hd, 1.0, 0.0, math.hypot(sg_hw, sg_hd)))

        # 道路線段清單 (x0, y0, x1, y1, half_width, bb_minx, bb_maxx, bb_miny, bb_maxy)
        self.road_segs: list[tuple[float, float, float, float, float, float, float, float, float]] = []
        hw_map = {
            "primary": 6.5,
            "secondary": 4.8,
            "tertiary": 3.5,
            "construction": 3.5,
            "residential": 3.0,
        }
        for r in get_adjusted_osm_roads():
            rhw = hw_map.get(r["highway"], 2.4)
            if r["id"] in ("1534347540", "1534347541"):
                rhw = 3.5
            for ch in r["chains"]:
                for i in range(len(ch) - 1):
                    x0, y0 = ch[i]
                    x1, y1 = ch[i + 1]
                    self.road_segs.append((
                        x0, y0, x1, y1, rhw,
                        min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1),
                    ))

        # 13 處保留運動場地
        self.campus_poly, _, active_l, _ = _load_osm_context()
        self.leisure_polys: list[tuple[list[tuple[float, float]], float, float, float, float]] = []
        for it in active_l:
            pts = it["pts"]
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            self.leisure_polys.append((pts, min(xs), max(xs), min(ys), max(ys)))

        # 水體多邊形
        self.feimeng_poly = _chaikin_smooth_closed(FEIMENG_LAKE_POLY, iterations=2)
        self.xiuya_poly = _chaikin_smooth_closed(XIUYA_POND_POLY, iterations=2)

    def hits_building(self, x: float, y: float, margin: float = 3.5) -> bool:
        for cx, cy, hw, hd, ca, sa, rad in self.rect_zones:
            if abs(x - cx) > rad + margin or abs(y - cy) > rad + margin:
                continue
            dx, dy = x - cx, y - cy
            lx = dx * ca - dy * sa
            ly = dx * sa + dy * ca
            if abs(lx) <= hw + margin and abs(ly) <= hd + margin:
                return True
        for az in self.arc_zones:
            dx, dy = x - az["cx"], y - az["cy"]
            rr = math.hypot(dx, dy)
            if az["r_in"] - margin <= rr <= az["r_out"] + margin:
                ang = math.atan2(dy, dx)
                pad_a = margin / max(10.0, rr)
                if az["a0"] - pad_a <= ang <= az["a1"] + pad_a:
                    return True
        return False

    def hits_road(self, x: float, y: float, extra_margin: float = 1.6) -> bool:
        for x0, y0, x1, y1, rhw, bx0, bx1, by0, by1 in self.road_segs:
            lim = rhw + extra_margin
            if x < bx0 - lim or x > bx1 + lim or y < by0 - lim or y > by1 + lim:
                continue
            if _dist_pt_seg(x, y, x0, y0, x1, y1) <= lim:
                return True
        return False

    def hits_sports(self, x: float, y: float, margin: float = 2.5) -> bool:
        # 標準 400m 跑道橢圓
        tcx, tcy = TRACK_CENTER
        hs = TRACK_STRAIGHT_L * 0.5
        dy_clamped = max(-hs, min(hs, y - tcy))
        if math.hypot(x - tcx, (y - tcy) - dy_clamped) <= TRACK_OUTER_R + 3.0 + margin:
            return True
        # 其餘 12 處球場
        for pts, x0, x1, y0, y1 in self.leisure_polys:
            if x < x0 - margin or x > x1 + margin or y < y0 - margin or y > y1 + margin:
                continue
            if _point_in_poly(x, y, pts):
                return True
            for i in range(len(pts)):
                a, b = pts[i], pts[(i + 1) % len(pts)]
                if _dist_pt_seg(x, y, a[0], a[1], b[0], b[1]) <= margin:
                    return True
        return False

    def hits_water(self, x: float, y: float, margin: float = 1.8, allow_island: bool = False) -> bool:
        if 275.0 <= x <= 380.0 and -198.0 <= y <= -108.0:
            if allow_island:
                ir = math.hypot(
                    (x - FEIMENG_ISLAND_CENTER[0]) / (FEIMENG_ISLAND_RX - 1.5),
                    (y - FEIMENG_ISLAND_CENTER[1]) / (FEIMENG_ISLAND_RY - 1.5),
                )
                if ir <= 1.0:
                    return False
            if _point_in_poly(x, y, self.feimeng_poly):
                return True
            for i in range(len(self.feimeng_poly)):
                a, b = self.feimeng_poly[i], self.feimeng_poly[(i + 1) % len(self.feimeng_poly)]
                if _dist_pt_seg(x, y, a[0], a[1], b[0], b[1]) <= margin:
                    return True
        if 150.0 <= x <= 208.0 and 36.0 <= y <= 82.0:
            if _point_in_poly(x, y, self.xiuya_poly):
                return True
            for i in range(len(self.xiuya_poly)):
                a, b = self.xiuya_poly[i], self.xiuya_poly[(i + 1) % len(self.xiuya_poly)]
                if _dist_pt_seg(x, y, a[0], a[1], b[0], b[1]) <= margin:
                    return True
        return False

    def hits_plaza(self, x: float, y: float) -> bool:
        if math.hypot(x - HUIZHI_CENTER[0], y - HUIZHI_CENTER[1]) <= HUIZHI_R_OUT + 1.2:
            return True
        if math.hypot(x - HUIZHI_NORTH_PLAZA[0], y - HUIZHI_NORTH_PLAZA[1]) <= 11.2:
            return True
        return False

    def is_clear_for_tree(self, x: float, y: float, b_margin: float = 3.8, r_margin: float = 1.8) -> bool:
        if self.hits_building(x, y, b_margin):
            return False
        if self.hits_road(x, y, r_margin):
            return False
        if self.hits_sports(x, y, 2.8):
            return False
        if self.hits_water(x, y, 2.0, allow_island=False):
            return False
        if self.hits_plaza(x, y):
            return False
        return True

    def is_clear_for_furniture(self, x: float, y: float) -> bool:
        if self.hits_building(x, y, 2.4):
            return False
        if self.hits_road(x, y, 0.35):
            return False
        if self.hits_sports(x, y, 2.0):
            return False
        if self.hits_water(x, y, 1.2, allow_island=False):
            return False
        return True


# ---------------------------------------------------------------------------
# 3. 連結實例放置與空間去重
# ---------------------------------------------------------------------------

def _link_instance(
    name: str,
    mesh: bpy.types.Mesh,
    col: bpy.types.Collection,
    loc: tuple[float, float, float],
    rot_z: float,
    scale: float,
) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = (0.0, 0.0, rot_z)
    obj.scale = (scale, scale, scale)
    col.objects.link(obj)
    return obj


class GridDeduper:
    """簡易空間雜湊去重器，避免樹木互相重疊穿插。"""

    def __init__(self, cell_size: float = 6.0) -> None:
        self.cs = cell_size
        self.buckets: dict[tuple[int, int], list[tuple[float, float]]] = {}

    def try_add(self, x: float, y: float, min_dist: float) -> bool:
        gx, gy = int(math.floor(x / self.cs)), int(math.floor(y / self.cs))
        r_cells = max(1, int(math.ceil(min_dist / self.cs)))
        md2 = min_dist * min_dist
        for ix in range(gx - r_cells, gx + r_cells + 1):
            for iy in range(gy - r_cells, gy + r_cells + 1):
                for px, py in self.buckets.get((ix, iy), ()):
                    if (x - px) ** 2 + (y - py) ** 2 < md2:
                        return False
        self.buckets.setdefault((gx, gy), []).append((x, y))
        return True


def _sample_road_side_points(
    pts: Sequence[tuple[float, float]],
    spacing: float,
    lateral_offset: float,
) -> list[tuple[float, float, float]]:
    """沿折線等距採樣兩側偏移點，回傳 (x, y, tangent_angle_rad)。"""
    sub = _subdivide_polyline(pts, max_seg=3.0)
    out: list[tuple[float, float, float]] = []
    acc = spacing * 0.5
    for i in range(len(sub) - 1):
        x0, y0 = sub[i]
        x1, y1 = sub[i + 1]
        dx, dy = x1 - x0, y1 - y0
        seg = math.hypot(dx, dy)
        if seg < 1e-4:
            continue
        tx, ty = dx / seg, dy / seg
        nx, ny = -ty, tx
        ang = math.atan2(dy, dx)
        dist = 0.0
        while acc <= seg - dist:
            dist += acc
            px = x0 + tx * dist
            py = y0 + ty * dist
            out.append((px + nx * lateral_offset, py + ny * lateral_offset, ang))
            acc = spacing
        acc -= (seg - dist)
    return out


# ---------------------------------------------------------------------------
# 主入口
# ---------------------------------------------------------------------------

def build_env_props(seed: int = 2026) -> dict:
    """冪等建構階段四實例化環境配景（`Assets_Templates` + `Env_Props`）。"""
    ensure_metric_units()
    init_all_materials(force_update=False)

    rng = random.Random(seed)
    sampler = get_live_terrain_sampler()
    mask = SpatialMask()
    col_root = reset_collection(PROPS_COL)
    templates = _build_templates()
    col_street = get_or_create_collection("Env_Props_StreetTrees", parent=col_root)
    col_palms = get_or_create_collection("Env_Props_PalmsShrubs", parent=col_root)
    col_forest = get_or_create_collection("Env_Props_HillForest", parent=col_root)
    col_furn = get_or_create_collection("Env_Props_Furniture", parent=col_root)

    tree_dedup = GridDeduper(cell_size=7.0)
    furn_dedup = GridDeduper(cell_size=8.0)

    counts = {"street_trees": 0, "palms": 0, "shrubs": 0, "hill_forest": 0, "lamps": 0, "benches": 0}
    roads = get_adjusted_osm_roads()

    # --- 1. 沿空港大道與校內主幹道／支路佈置闊葉行道樹與路燈 ---
    for r in roads:
        hw = r["highway"]
        is_axis = r["id"] in ("1534347540", "1534347541")
        if hw == "primary":
            tree_off, tree_sp = 9.2, 18.0
            lamp_off, lamp_sp = 7.2, 28.0
        elif is_axis:
            tree_off, tree_sp = 5.6, 13.0
            lamp_off, lamp_sp = 4.1, 22.0
        elif hw == "residential":
            tree_off, tree_sp = 5.4, 17.0
            lamp_off, lamp_sp = 3.6, 34.0
        else:
            continue

        for ch in r["chains"]:
            for sgn in (-1.0, 1.0):
                for tx, ty, _ in _sample_road_side_points(ch, tree_sp, sgn * tree_off):
                    if not (DEM_X_MIN + 15 <= tx <= DEM_X_MAX - 15 and DEM_Y_MIN + 15 <= ty <= DEM_Y_MAX - 15):
                        continue
                    if not mask.is_clear_for_tree(tx, ty, b_margin=3.6, r_margin=1.5):
                        continue
                    if not tree_dedup.try_add(tx, ty, min_dist=6.8):
                        continue
                    z = sampler(tx, ty) - 0.08
                    use_palm = is_axis and (rng.random() < 0.55)
                    if use_palm:
                        counts["palms"] += 1
                        _link_instance(
                            f"Palm_Ax_{counts['palms']:03d}",
                            templates["palm"],
                            col_palms,
                            (tx, ty, z),
                            rng.uniform(0.0, math.tau),
                            rng.uniform(0.88, 1.15),
                        )
                    else:
                        counts["street_trees"] += 1
                        _link_instance(
                            f"Tree_St_{counts['street_trees']:04d}",
                            templates["broadleaf"],
                            col_street,
                            (tx, ty, z),
                            rng.uniform(0.0, math.tau),
                            rng.uniform(0.85, 1.22),
                        )

                # 路燈（每條路置於單側或雙側，避免過密）
                if hw == "residential" and not is_axis and sgn < 0:
                    continue
                for lx, ly, lang in _sample_road_side_points(ch, lamp_sp, sgn * lamp_off):
                    if not (DEM_X_MIN + 15 <= lx <= DEM_X_MAX - 15 and DEM_Y_MIN + 15 <= ly <= DEM_Y_MAX - 15):
                        continue
                    if not mask.is_clear_for_furniture(lx, ly):
                        continue
                    if not furn_dedup.try_add(lx, ly, min_dist=15.0):
                        continue
                    z = sampler(lx, ly) - 0.02
                    counts["lamps"] += 1
                    _link_instance(
                        f"Lamp_{counts['lamps']:03d}",
                        templates["lamp"],
                        col_furn,
                        (lx, ly, z),
                        lang + math.pi * 0.5,
                        1.0,
                    )

    # --- 2. 飛夢湖畔棕櫚、湖心島樹叢、慧智園環形植栽與長椅 ---
    # 2a. 飛夢湖湖心島樹叢（還原 s_3623730/pano_f & s_3623734）
    icx, icy = FEIMENG_ISLAND_CENTER
    island_offsets = [
        (0.0, 0.0, "broadleaf", 1.25),
        (-3.2, 4.8, "palm", 1.05),
        (3.5, 5.2, "broadleaf", 1.00),
        (-3.6, -5.0, "broadleaf", 0.95),
        (3.4, -4.6, "palm", 1.00),
        (0.2, 8.8, "palm", 0.92),
        (-0.5, -8.5, "broadleaf", 0.90),
    ]
    for dx, dy, kind, sc in island_offsets:
        px, py = icx + dx, icy + dy
        z = sampler(px, py) - 0.08
        if kind == "palm":
            counts["palms"] += 1
            _link_instance(f"Palm_Isl_{counts['palms']:03d}", templates["palm"], col_palms, (px, py, z), rng.uniform(0, math.tau), sc)
        else:
            counts["street_trees"] += 1
            _link_instance(f"Tree_Isl_{counts['street_trees']:04d}", templates["broadleaf"], col_street, (px, py, z), rng.uniform(0, math.tau), sc)

    # 2b. 飛夢湖周邊景觀帶（棕櫚、闊葉樹、灌木與湖畔長椅）
    fm_smooth = _chaikin_smooth_closed(FEIMENG_LAKE_POLY, iterations=1)
    for i, (fx, fy) in enumerate(fm_smooth):
        # 往湖外方向推 5.5m
        vx, vy = fx - icx, fy - icy
        ln = max(1.0, math.hypot(vx, vy))
        ux, uy = vx / ln, vy / ln
        tx, ty = fx + ux * 6.5, fy + uy * 6.5
        if mask.is_clear_for_tree(tx, ty, b_margin=3.8, r_margin=1.8) and tree_dedup.try_add(tx, ty, min_dist=7.5):
            z = sampler(tx, ty) - 0.08
            if i % 2 == 0:
                counts["palms"] += 1
                _link_instance(f"Palm_Lk_{counts['palms']:03d}", templates["palm"], col_palms, (tx, ty, z), rng.uniform(0, math.tau), rng.uniform(0.92, 1.18))
            else:
                counts["street_trees"] += 1
                _link_instance(f"Tree_Lk_{counts['street_trees']:04d}", templates["broadleaf"], col_street, (tx, ty, z), rng.uniform(0, math.tau), rng.uniform(0.95, 1.25))
        # 每隔 3 點放 1 張湖畔面向湖心的長椅
        if i % 3 == 0:
            bx, by = fx + ux * 4.2, fy + uy * 4.2
            if mask.is_clear_for_furniture(bx, by) and furn_dedup.try_add(bx, by, min_dist=10.0):
                z = sampler(bx, by) - 0.02
                ang_to_lake = math.atan2(-uy, -ux) - math.pi * 0.5
                counts["benches"] += 1
                _link_instance(f"Bench_Lk_{counts['benches']:03d}", templates["bench"], col_furn, (bx, by, z), ang_to_lake, 1.0)

    # 2c. 慧智園外環棕櫚、灌木與長椅
    hcx, hcy = HUIZHI_CENTER
    for i in range(12):
        a = 2.0 * math.pi * i / 12.0
        # 避開 4 條正交出入口
        if min(abs((a % (math.pi * 0.5))), abs((math.pi * 0.5) - (a % (math.pi * 0.5)))) < 0.24:
            continue
        bx = hcx + (HUIZHI_R_OUT - 1.2) * math.cos(a)
        by = hcy + (HUIZHI_R_OUT - 1.2) * math.sin(a)
        counts["benches"] += 1
        _link_instance(f"Bench_Hz_{counts['benches']:03d}", templates["bench"], col_furn, (bx, by, sampler(bx, by) + 0.06), a + math.pi * 0.5, 1.0)

        px = hcx + (HUIZHI_R_OUT + 4.8) * math.cos(a)
        py = hcy + (HUIZHI_R_OUT + 4.8) * math.sin(a)
        if mask.is_clear_for_tree(px, py, b_margin=3.5, r_margin=1.5) and tree_dedup.try_add(px, py, min_dist=6.0):
            counts["palms"] += 1
            _link_instance(f"Palm_Hz_{counts['palms']:03d}", templates["palm"], col_palms, (px, py, sampler(px, py) - 0.08), rng.uniform(0, math.tau), rng.uniform(0.95, 1.15))

        sx = hcx + (HUIZHI_R_OUT + 2.2) * math.cos(a + 0.12)
        sy = hcy + (HUIZHI_R_OUT + 2.2) * math.sin(a + 0.12)
        if not mask.hits_road(sx, sy, 1.2):
            counts["shrubs"] += 1
            _link_instance(f"Shrub_Hz_{counts['shrubs']:03d}", templates["shrub"], col_palms, (sx, sy, sampler(sx, sy) - 0.06), rng.uniform(0, math.tau), rng.uniform(0.9, 1.25))

    # 2d. 校內核心綠地帶點綴（飛夢湖至慧智園之間、圖書館周圍、教學樓前綠帶）
    green_pockets = [
        # (x_min, x_max, y_min, y_max, step, min_dist, palm_prob)
        (275.0, 395.0, -110.0, -10.0, 14.0, 9.5, 0.25),   # 慧智園與實訓樓間山林公園
        (195.0, 232.0, -90.0, 20.0, 13.0, 8.5, 0.30),     # 圖書館東側綠坡
        (115.0, 215.0, 10.0, 95.0, 15.0, 10.0, 0.15),     # 秀雅園南/東側水池綠坡
        (-65.0, -25.0, -175.0, -5.0, 14.0, 8.5, 0.10),    # 操場東側林蔭帶
    ]
    for gx0, gx1, gy0, gy1, step, md, p_palm in green_pockets:
        x = gx0
        while x <= gx1:
            y = gy0
            while y <= gy1:
                px = x + rng.uniform(-step * 0.35, step * 0.35)
                py = y + rng.uniform(-step * 0.35, step * 0.35)
                if mask.is_clear_for_tree(px, py, b_margin=4.2, r_margin=2.0) and tree_dedup.try_add(px, py, min_dist=md):
                    z = sampler(px, py) - 0.08
                    if rng.random() < p_palm:
                        counts["palms"] += 1
                        _link_instance(f"Palm_Pk_{counts['palms']:03d}", templates["palm"], col_palms, (px, py, z), rng.uniform(0, math.tau), rng.uniform(0.88, 1.15))
                    else:
                        counts["street_trees"] += 1
                        _link_instance(f"Tree_Pk_{counts['street_trees']:04d}", templates["broadleaf"], col_street, (px, py, z), rng.uniform(0, math.tau), rng.uniform(0.90, 1.30))
                y += step
            x += step

    # --- 3. 校區北側與東側外圍 150 m 真實 DEM 山坡林帶（高效率共用 Mesh 連結實例） ---
    # 覆蓋北坡 (Y: 160..465) 與東坡 (X: 380..715, Y: -170..465)，以及西北丘陵
    forest_step = 20.0
    x = DEM_X_MIN + 20.0
    while x <= DEM_X_MAX - 20.0:
        y = DEM_Y_MIN + 150.0  # 排除最南側空港大道對面平地
        while y <= DEM_Y_MAX - 20.0:
            in_north_hills = y > 195.0 or (y > 145.0 and x > 95.0)
            in_east_hills = (x > 390.0 and y > -90.0) or (x > 585.0 and y > -200.0)
            in_nw_hills = x < -420.0 and y > 40.0
            if in_north_hills or in_east_hills or in_nw_hills:
                px = x + rng.uniform(-7.5, 7.5)
                py = y + rng.uniform(-7.5, 7.5)
                if (
                    DEM_X_MIN + 12.0 <= px <= DEM_X_MAX - 12.0
                    and DEM_Y_MIN + 12.0 <= py <= DEM_Y_MAX - 12.0
                    and mask.is_clear_for_tree(px, py, b_margin=6.0, r_margin=3.5)
                    and tree_dedup.try_add(px, py, min_dist=13.5)
                ):
                    z = sampler(px, py) - 0.12
                    counts["hill_forest"] += 1
                    tpl_mesh = templates["hill_pine"] if rng.random() < 0.72 else templates["broadleaf"]
                    sc = rng.uniform(0.95, 1.55) if tpl_mesh == templates["hill_pine"] else rng.uniform(1.10, 1.65)
                    _link_instance(
                        f"HillTree_{counts['hill_forest']:04d}",
                        tpl_mesh,
                        col_forest,
                        (px, py, z),
                        rng.uniform(0.0, math.tau),
                        sc,
                    )
            y += forest_step
        x += forest_step

    from mathutils.bvhtree import BVHTree
    tree=BVHTree.FromObject(bpy.data.objects['Campus_Terrain_Graded'],bpy.context.evaluated_depsgraph_get())
    def sample(x,y):
        hit=tree.ray_cast((x,y,200),(0,0,-1))[0]
        return hit.z if hit else sampler(x,y)
    def conflict(x,y,r):
        for a,b,c,d in [(-135,-125,16,53),(-89,-81,18,55),(122,130,6,58),(41,49,74,96),(57,67,115,137),(-183,-177,142,168),(-255,-247,137,168),(137,172,-7,14),(55,78,29,54),(298,310,-136,-122),(403,438,-158,-66),(234,278,-246,-226)]:
            if a-r<x<b+r and c-r<y<d+r: return True
        return False
    occupied=[]
    for obj in list(col_root.all_objects):
        x,y,_=obj.location
        island='_Isl_' in obj.name
        lamp=obj.name.startswith('Lamp_')
        radius=.38 if lamp else (1 if obj.name.startswith(('Bench','Shrub')) else 2.45)
        if conflict(x,y,radius) or mask.hits_building(x,y,radius) or mask.hits_water(x,y,.1,True) or mask.hits_road(x,y,0):
            bpy.data.objects.remove(obj,do_unlink=True)
            continue
        if not island: obj.location.z=sample(x,y)-(.082 if radius>2 else .012)
        if obj.data==templates['broadleaf'] and 'Hill' not in obj.name and rng.random()<.135:
            obj.data=templates['flower']
        if lamp and rng.random()<.44: obj.data=templates['single']
        occupied.append((x,y,radius))
    def place(key,x,y,r,ang=0):
        if conflict(x,y,r) or mask.hits_building(x,y,r) or mask.hits_water(x,y,r) or mask.hits_road(x,y,r) or mask.hits_sports(x,y,r) or mask.hits_plaza(x,y): return False
        if any((px-x)**2+(py-y)**2<(r+pr+.35)**2 for px,py,pr in occupied): return False
        if key.startswith(('car','shed')):
            if max(abs(sample(x+r*dx,y+r*dy)-sample(x,y)) for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)])>.23: return False
        name='Lamp' if key=='single' else key
        _link_instance(f'{name}_{len(occupied):05d}',templates[key],col_furn,(x,y,sample(x,y)),ang,1)
        occupied.append((x,y,r))
        return True
    for x,y in [(245,-203),(154,-94),(263,-202),(139,-91)]: place('flag',x,y,1.75)
    for x,y in [(103,-189),(113,-99),(35,-141),(45,37),(-340,30),(-210,22),(-137,-201),(16,-36),(180,-95),(85,92),(-148,103)]:
        for k in range(10):
            if place('shed',x+k*2,y,3.7): break
        for k in range(15):
            if place('board',x-k*1.4,y,1.65): break
    for x,y in [(35,-199),(95,-197),(176,-200),(-123,-215),(-241,-202),(320,-204),(97,-97),(-331,26),(-211,17),(119,28),(-295,-93)]:
        for j in range(10):
            if sum(place('car'+str(rng.randrange(3)),x+k*5.6,y+j*2.6,2.5) for k in range(7))>=3: break
    lamps=sum(o.name.startswith('Lamp_') for o in col_furn.objects)
    for road in roads:
        for ch in road['chains']:
            for side in (-1,1):
                for x,y,ang in _sample_road_side_points(ch,16,side*(8.15 if road['highway']=='primary' else 5.1)):
                    if lamps<245 and all(math.hypot(x-px,y-py)>10 for px,py,pr in occupied if pr==.38):
                        lamps+=int(place('single',x,y,.38,ang))
                    elif rng.random()<.06: place('bins',x,y,1,ang)
    from collections import Counter
    objs=list(col_root.all_objects)
    counts=dict(Counter(o.data.name for o in objs))
    audit=dict(building_hits=0,road_center_hits=0,water_hits=0)
    for o in objs:
        x,y,z=o.location
        audit['building_hits']+=int(mask.hits_building(x,y,0))
        audit['road_center_hits']+=int(mask.hits_road(x,y,0))
        audit['water_hits']+=int(mask.hits_water(x,y,0,True))
    assert not any(audit.values()),audit
    print('ASSETS',counts,audit,lamps)
    bpy.context.view_layer.update()
    unique_meshes = {o.data.name for c in (col_street, col_palms, col_forest, col_furn) for o in c.objects if o.type == "MESH"}
    return {
        "collection": PROPS_COL,
        "counts": counts, "audit": audit, "lamps":lamps,
        "total_instances": sum(counts.values()),
        "shared_mesh_datablocks": sorted(unique_meshes),
    }


if __name__ == "__main__":
    print("[env_props] done:", build_env_props())
