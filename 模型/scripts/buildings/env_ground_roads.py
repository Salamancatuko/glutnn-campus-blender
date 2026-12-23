"""階段四步驟 1：真實坡地路網、400m 標準田徑場、12 處運動球場、飛夢湖、慧智園與秀雅園小水池。

Collection：`Env_Ground`
鐵律：
1. 全面貼合 Copernicus GLO-30 真實坡地 `Env_Terrain` (`Campus_Terrain_Graded`)，徹底廢除 Z = 0 假設。
2. 嚴格層高差防 Z-fighting：地形 +0.00m、路面 +0.052~0.058m、標線/斑馬線 +0.064m、人行道緣石 +0.135m，
   南門區域（X∈[215,305], Y∈[-244,-216]）保留與 `SG_Apron_Plaza` (+0.068m) 之平順銜接。
3. 西側舊邊界路 `1534347546` 依實景向西微調 2.0m（北段沿 C15 向北微調 2.0m）徹底避開宿舍。
4. 局部下凹飛夢湖與秀雅園東側小水池湖盆、整平慧智園圓形廣場台地，防止地形穿出水面或斜切廣場。
"""

from __future__ import annotations

import math
from typing import Callable, Sequence

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from common.build_terrain import DEM_X_MAX, DEM_X_MIN, DEM_Y_MAX, DEM_Y_MIN
from common.building_kit import BuildingBM
from common.import_osm import _dist_pt_seg, _point_in_poly
from common.materials import get_material, init_all_materials
from common.mesh_utils import _finalize_bmesh, ensure_metric_units, reset_collection
from common.preview_footprints import (
    TERRAIN_STEP_M,

    _load_osm_context,
    _subdivide_polyline,
)

COLLECTION_NAME = "Env_Ground"

# ---------------------------------------------------------------------------
# 衛星實景量測之三大水景／廣場地標座標（Esri Z18 1:1 本地公尺座標）
# ---------------------------------------------------------------------------

FEIMENG_LAKE_POLY: list[tuple[float, float]] = [
    (282.0, -162.0),
    (287.0, -174.0),
    (298.0, -183.0),
    (318.0, -188.0),
    (338.0, -192.0),
    (352.0, -188.0),
    (360.0, -172.0),
    (368.0, -155.0),
    (373.0, -135.0),
    (368.0, -120.0),
    (356.0, -115.0),
    (342.0, -123.0),
    (332.0, -130.0),
    (318.0, -138.0),
    (304.0, -145.0),
    (295.0, -155.0),
    (285.0, -158.0),
]
FEIMENG_ISLAND_CENTER = (338.0, -150.0)
FEIMENG_ISLAND_RX = 9.5
FEIMENG_ISLAND_RY = 14.5

HUIZHI_CENTER = (250.5, -49.0)
HUIZHI_R_OUT = 13.5
HUIZHI_NORTH_PLAZA = (251.0, 4.0)
HUIZHI_SOUTH_TERRACE = (250.5, -83.0)

XIUYA_POND_POLY: list[tuple[float, float]] = [
    (158.0, 46.0),
    (176.0, 43.0),
    (196.0, 46.0),
    (200.0, 56.0),
    (195.0, 70.0),
    (180.0, 74.0),
    (165.0, 72.0),
    (157.0, 62.0),
]

# 田徑場標準中心與半徑（對應 OSM_L16）
TRACK_CENTER = (-111.1, -86.2)
TRACK_STRAIGHT_L = 100.0
TRACK_INNER_R = 31.6
TRACK_OUTER_R = 40.6

# 南門緩衝鋪面範圍（避免人行道緣石穿過南門廣場）
SOUTH_GATE_BOX = (212.0, 306.0, -244.0, -216.0)


# ---------------------------------------------------------------------------
# 多邊形與距離輔助
# ---------------------------------------------------------------------------

def _chaikin_smooth_closed(
    pts: Sequence[tuple[float, float]], iterations: int = 2
) -> list[tuple[float, float]]:
    cur = list(pts)
    for _ in range(iterations):
        nxt: list[tuple[float, float]] = []
        n = len(cur)
        for i in range(n):
            p0 = cur[i]
            p1 = cur[(i + 1) % n]
            nxt.append((0.75 * p0[0] + 0.25 * p1[0], 0.75 * p0[1] + 0.25 * p1[1]))
            nxt.append((0.25 * p0[0] + 0.75 * p1[0], 0.25 * p0[1] + 0.75 * p1[1]))
        cur = nxt
    return cur


def _poly_signed_dist(x: float, y: float, poly: Sequence[tuple[float, float]]) -> float:
    """多邊形有號距離：內部 < 0，外部 > 0。"""
    n = len(poly)
    min_d = 1e9
    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]
        d = _dist_pt_seg(x, y, a[0], a[1], b[0], b[1])
        if d < min_d:
            min_d = d
    return -min_d if _point_in_poly(x, y, poly) else min_d


def _in_south_gate_box(x: float, y: float) -> bool:
    return (
        SOUTH_GATE_BOX[0] <= x <= SOUTH_GATE_BOX[1]
        and SOUTH_GATE_BOX[2] <= y <= SOUTH_GATE_BOX[3]
    )


# ---------------------------------------------------------------------------
# 即時地形採樣器 & 局部湖盆／廣場地形修整
# ---------------------------------------------------------------------------

def get_live_terrain_sampler() -> Callable[[float, float], float]:
    """自場景中 `Campus_Terrain_Graded` 網格建立快速雙線性高程採樣器。"""
    obj = bpy.data.objects.get("Campus_Terrain_Graded")
    if obj is None or obj.type != "MESH":
        raise RuntimeError("找不到 Env_Terrain/Campus_Terrain_Graded 地形網格。")

    xs = np.arange(DEM_X_MIN, DEM_X_MAX + 0.1, TERRAIN_STEP_M, dtype=np.float64)
    ys = np.arange(DEM_Y_MIN, DEM_Y_MAX + 0.1, TERRAIN_STEP_M, dtype=np.float64)
    nx, ny = len(xs), len(ys)
    verts = obj.data.vertices
    if len(verts) != nx * ny:
        raise RuntimeError(f"地形頂點數 ({len(verts)}) 與規則格點 ({nx}x{ny}) 不符。")

    z_arr = np.empty(nx * ny, dtype=np.float64)
    for i, v in enumerate(verts):
        z_arr[i] = v.co.z
    z_grid = z_arr.reshape((ny, nx))

    step_x = float(xs[1] - xs[0])
    step_y = float(ys[1] - ys[0])
    x0 = float(xs[0])
    y0 = float(ys[0])

    def _sample(x: float, y: float) -> float:
        fx = max(0.0, min(nx - 1.000001, (float(x) - x0) / step_x))
        fy = max(0.0, min(ny - 1.000001, (float(y) - y0) / step_y))
        ix = int(fx)
        iy = int(fy)
        tx = fx - ix
        ty = fy - iy
        z00 = z_grid[iy, ix]
        z10 = z_grid[iy, ix + 1]
        z01 = z_grid[iy + 1, ix]
        z11 = z_grid[iy + 1, ix + 1]
        return float(
            (z00 * (1.0 - tx) + z10 * tx) * (1.0 - ty)
            + (z01 * (1.0 - tx) + z11 * tx) * ty
        )

    return _sample


def _carve_lake_basins_and_plaza_pad() -> dict[str, float]:
    """局部下凹飛夢湖與秀雅園小水池盆地、整平慧智園廣場台地，避免地形穿模。"""
    obj = bpy.data.objects.get("Campus_Terrain_Graded")
    if obj is None or obj.type != "MESH":
        raise RuntimeError("找不到 Campus_Terrain_Graded。")

    pre_sampler = get_live_terrain_sampler()

    # 以湖岸周邊高程最小值偏下決定水面高度，確保水面不懸空於低岸
    fm_smooth = _chaikin_smooth_closed(FEIMENG_LAKE_POLY, iterations=2)
    fm_shore_zs = [pre_sampler(px, py) for px, py in fm_smooth]
    z_feimeng = round(min(fm_shore_zs) + 0.10, 2)

    xy_smooth = _chaikin_smooth_closed(XIUYA_POND_POLY, iterations=2)
    xy_shore_zs = [pre_sampler(px, py) for px, py in xy_smooth]
    z_xiuya = round(min(xy_shore_zs) + 0.15, 2)

    z_huizhi = round(pre_sampler(HUIZHI_CENTER[0], HUIZHI_CENTER[1]), 2)

    mesh = obj.data
    for v in mesh.vertices:
        vx, vy, vz = v.co.x, v.co.y, v.co.z

        # 1. 飛夢湖湖盆（排除湖心島）
        if 270.0 <= vx <= 386.0 and -204.0 <= vy <= -104.0:
            sd = _poly_signed_dist(vx, vy, fm_smooth)
            if sd < 6.0:
                # 距離湖心島邊緣之標準化距離
                ir = math.hypot(
                    (vx - FEIMENG_ISLAND_CENTER[0]) / FEIMENG_ISLAND_RX,
                    (vy - FEIMENG_ISLAND_CENTER[1]) / FEIMENG_ISLAND_RY,
                )
                if sd <= 0.0:
                    # 湖內：壓低至水面下 1.4m（湖心島處升回水面以上 +1.25m）
                    if ir < 1.0:
                        t_isl = 1.0 - ir * ir
                        target_z = z_feimeng + 0.15 + 1.15 * t_isl
                    elif ir < 1.35:
                        u = (ir - 1.0) / 0.35
                        w_isl = 1.0 - (3.0 * u * u - 2.0 * u * u * u)
                        target_z = (z_feimeng - 1.40) * (1.0 - w_isl) + (z_feimeng + 0.10) * w_isl
                    else:
                        target_z = z_feimeng - 1.40
                    v.co.z = min(vz, target_z) if ir >= 1.0 else target_z
                else:
                    # 湖岸 0..6m 平順過渡至至少高於水面 +0.35m，防低窪處穿水
                    u = sd / 6.0
                    w_bank = 1.0 - (3.0 * u * u - 2.0 * u * u * u)
                    bank_target = max(vz, z_feimeng + 0.35)
                    v.co.z = vz * (1.0 - w_bank) + bank_target * w_bank

        # 2. 秀雅園東側小水池盆地
        if 146.0 <= vx <= 212.0 and 32.0 <= vy <= 86.0:
            sd_p = _poly_signed_dist(vx, vy, xy_smooth)
            if sd_p <= 0.0:
                v.co.z = min(vz, z_xiuya - 1.25)
            elif sd_p < 5.5:
                u = sd_p / 5.5
                w_b = 1.0 - (3.0 * u * u - 2.0 * u * u * u)
                bank_target = max(vz, z_xiuya + 0.30)
                v.co.z = vz * (1.0 - w_b) + bank_target * w_b

        # 3. 慧智園圓形廣場台地整平
        dh = math.hypot(vx - HUIZHI_CENTER[0], vy - HUIZHI_CENTER[1])
        if dh < 22.0:
            if dh <= 14.5:
                v.co.z = z_huizhi
            else:
                u = (dh - 14.5) / 7.5
                w_h = 1.0 - (3.0 * u * u - 2.0 * u * u * u)
                v.co.z = vz * (1.0 - w_h) + z_huizhi * w_h

    mesh.update()
    return {
        "z_feimeng": z_feimeng,
        "z_xiuya": z_xiuya,
        "z_huizhi": z_huizhi,
    }


# ---------------------------------------------------------------------------
# 道路調整與升級（含 Way 1534347546 向西微調 2m、緣石與斑馬線）
# ---------------------------------------------------------------------------

def get_adjusted_osm_roads() -> list[dict]:
    """讀取 OSM 路網並對西側邊界路 `1534347546` 執行實景對齊微修（向西 2m／北段向北 2m）。"""
    _, roads, _, _ = _load_osm_context()
    for r in roads:
        if r["id"] == "1534347546":
            new_chains = []
            for ch in r["chains"]:
                adj = []
                for x, y in ch:
                    nx, ny = float(x), float(y)
                    if nx < -330.0 and ny < 135.0:
                        nx -= 2.0
                    elif ny > 140.0 and -210.0 < nx < -45.0:
                        ny += 2.0
                    adj.append((nx, ny))
                new_chains.append(adj)
            r["chains"] = new_chains
    return roads


def _offset_polyline(pts: Sequence[tuple[float, float]], offset_m: float) -> list[tuple[float, float]]:
    """將 2D 折線沿法線方向平移 offset_m（供人行道與緣石生成）。"""
    n = len(pts)
    if n < 2:
        return []
    norms = []
    for i in range(n - 1):
        dx = pts[i + 1][0] - pts[i][0]
        dy = pts[i + 1][1] - pts[i][1]
        ln = math.hypot(dx, dy)
        norms.append((0.0, 1.0) if ln < 1e-6 else (-dy / ln, dx / ln))
    out = []
    for i in range(n):
        if i == 0:
            nx, ny = norms[0]
        elif i == n - 1:
            nx, ny = norms[-1]
        else:
            mx = norms[i - 1][0] + norms[i][0]
            my = norms[i - 1][1] + norms[i][1]
            ml = math.hypot(mx, my)
            nx, ny = (norms[i] if ml < 1e-4 else (mx / ml, my / ml))
        out.append((pts[i][0] + nx * offset_m, pts[i][1] + ny * offset_m))
    return out


def _split_outside_south_gate(
    pts: Sequence[tuple[float, float]],
) -> list[list[tuple[float, float]]]:
    """將人行道折線在南門鋪面範圍處切開，避免穿過南門緩衝廣場。"""
    sub = _subdivide_polyline(pts, max_seg=4.0)
    out: list[list[tuple[float, float]]] = []
    cur: list[tuple[float, float]] = []
    for p in sub:
        if _in_south_gate_box(p[0], p[1]):
            if len(cur) >= 2:
                out.append(cur)
            cur = []
        else:
            cur.append(p)
    if len(cur) >= 2:
        out.append(cur)
    return out


def _create_draped_ribbon(name,chains,width,lift,sample,closed,col,key):
    from mathutils.bvhtree import BVHTree
    tree=BVHTree.FromObject(bpy.data.objects['Campus_Terrain_Graded'],bpy.context.evaluated_depsgraph_get())
    paint='Markings' in name or 'Yellow' in name
    if paint:
        road=col.objects['Env_Road_Primary']
        tree=BVHTree.FromObject(road,bpy.context.evaluated_depsgraph_get())
    curb='Curbs' in name
    cols=max(1,math.ceil(width/.85))
    if curb: cols=6
    verts=[]
    faces=[]
    for chain in chains:
        pts=_subdivide_polyline(list(chain)+([chain[0]] if closed else []),max_seg=.32 if paint else .88)
        if len(pts)<2: continue
        a=_offset_polyline(pts,-width/2)
        b=_offset_polyline(pts,width/2)
        for i,(left,right) in enumerate(zip(a,b)):
            for j in range(cols+1):
                t=(0,.026,.064,.5,.936,.974,1)[j] if curb else j/cols
                x,y=[u+(v-u)*t for u,v in zip(left,right)]
                hit=tree.ray_cast((x,y,200),(0,0,-1))[0]
                z=hit.z if hit else sample(x,y)
                dz=(.005 if hit else .057) if paint else lift
                if curb: dz+=(-.16,-.028,0,0,0,-.028,-.16)[j]
                if 'Walkway' in name: dz=.145
                k=len(verts)
                verts.append((x,y,z+dz))
                if i and j: faces.append((k-cols-2,k-1,k,k-cols-1))
    if not verts: return
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.materials.append(get_material(key))
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    col.objects.link(obj)
    if paint: obj.visible_shadow=False
    if curb or 'Walkway' in name:
        mod=obj.modifiers.new('Edge depth','SOLIDIFY')
        mod.thickness=.23
        mod.offset=-1

def _build_roads_and_markings(
    col: bpy.types.Collection,
    sampler: Callable[[float, float], float],
) -> list[dict]:
    roads = get_adjusted_osm_roads()
    groups: dict[str, list[list[tuple[float, float]]]] = {
        "primary": [],
        "secondary": [],
        "tertiary": [],
        "axis": [],
        "campus": [],
        "other": [],
    }
    axis_ids = {"1534347540", "1534347541"}
    for r in roads:
        hw = r["highway"]
        if hw == "primary":
            groups["primary"].extend(r["chains"])
        elif hw == "secondary":
            groups["secondary"].extend(r["chains"])
        elif hw in ("tertiary", "construction"):
            groups["tertiary"].extend(r["chains"])
        elif hw == "residential":
            if r["id"] in axis_ids:
                groups["axis"].extend(r["chains"])
            else:
                groups["campus"].extend(r["chains"])
        else:
            groups["other"].extend(r["chains"])

    # 1. 分級貼地瀝青與校內混凝土路面
    road_specs = [
        ("Env_Road_Primary", "primary", 12.0, "road_asphalt", 0.052),
        ("Env_Road_Secondary", "secondary", 9.0, "road_asphalt", 0.054),
        ("Env_Road_Tertiary", "tertiary", 6.5, "road_asphalt", 0.056),
        ("Env_Road_MainAxis", "axis", 6.2, "road_campus", 0.058),
        ("Env_Road_Campus", "campus", 5.2, "road_campus", 0.058),
        ("Env_Road_Other", "other", 3.6, "road_campus", 0.060),
    ]
    for nm, key, w, mk, zoff in road_specs:
        if groups[key]:
            _create_draped_ribbon(nm, groups[key], w, zoff, sampler, False, col, mk)

    for j,offset in enumerate((-.18,.18)):
        chains=[_offset_polyline(ch,offset) for ch in groups['primary'] if len(ch)>1]
        _create_draped_ribbon('Env_DoubleYellow_'+str(j),chains,.125,.081,sampler,False,col,'road_yellow_line')
    bumps=BuildingBM()
    for ch in groups['axis']+groups['campus']:
        sub=_subdivide_polyline(ch,max_seg=3)
        if len(sub)<30: continue
        x,y=sub[6]
        dx,dy=sub[7][0]-x,sub[7][1]-y
        a=math.atan2(dy,dx)
        for j in range(-5,6):
            px,py=x-.423*j*math.sin(a),y+.423*j*math.cos(a)
            bumps.box((.44,.416,.13),(px,py,sampler(px,py)+.087),'road_yellow_line' if j%2 else 'metal_dark_gray',rot_z_deg=math.degrees(a))
    if len(bumps.bm.verts): bumps.finalize('Env_SpeedHumps',col,location=(0,0,0))
    # 2. 空港大道白色虛線車道分界線 (+0.064m)
    dash_lines: list[list[tuple[float, float]]] = []
    for ch in groups["primary"]:
        sub = _subdivide_polyline(ch, max_seg=3.0)
        for i in range(0, len(sub) - 1, 3):
            p0, p1 = sub[i], sub[i + 1]
            if not _in_south_gate_box(p0[0], p0[1]):
                dash_lines.extend(_offset_polyline([p0,p1],k) for k in (-3,3))
    if dash_lines:
        _create_draped_ribbon(
            "Env_Road_LaneMarkings", dash_lines, 0.24, 0.064, sampler, False, col, "road_marking_white"
        )

    # 3. 空港大道雙側與校內主軸人行道緣石 (+0.135m，避開南門緩衝鋪面)
    curb_lines: list[list[tuple[float, float]]] = []
    for ch in groups["primary"]:
        for sgn in (-1.0, 1.0):
            off = _offset_polyline(ch, sgn * 6.85)
            curb_lines.extend(_split_outside_south_gate(off))
    for ch in groups["axis"]:
        for sgn in (-1.0, 1.0):
            off = _offset_polyline(ch, sgn * 3.75)
            curb_lines.extend(_split_outside_south_gate(off))
    if curb_lines:
        _create_draped_ribbon(
            "Env_Road_SidewalkCurbs", curb_lines, 1.35, 0.135, sampler, False, col, "sidewalk_curb"
        )

    # 4. 關鍵路口白色斑馬線 (+0.065m)
    # (cx, cy, rot_deg, road_w, crossing_len)
    crossings = [
        (246.2, -206.0, 0.0, 6.2, 3.6),   # 南門北側西車道
        (261.2, -206.0, 0.0, 6.2, 3.6),   # 南門北側東車道
        (246.2, -148.0, 0.0, 6.2, 3.6),   # 教學樓主幹道口西
        (261.2, -148.0, 0.0, 6.2, 3.6),   # 教學樓主幹道口東
        (253.5, -94.0, 0.0, 11.0, 3.8),   # 慧智園南口主軸
        (-48.0, -145.0, 90.0, 5.8, 3.2),  # 田徑場東側教學路口
        (-111.0, 22.0, 90.0, 5.6, 3.2),   # 體育館南側通道口
    ]
    bm_z = bmesh.new()
    for cx, cy, rot_deg, cw, cl in crossings:
        ang = math.radians(rot_deg)
        ca, sa = math.cos(ang), math.sin(ang)
        n_stripes = max(4, int(round(cw / 0.85)))
        step = cw / n_stripes
        for si in range(n_stripes):
            u = -cw * 0.5 + (si + 0.5) * step
            sx = cx + u * ca
            sy = cy + u * sa
            sz = sampler(sx, sy) + 0.065
            xf = (
                Matrix.Translation((sx, sy, sz))
                @ Matrix.Rotation(ang, 4, "Z")
                @ Matrix.Diagonal((0.40, cl, 0.014, 1.0))
            )
            bmesh.ops.create_cube(bm_z, size=1.0, matrix=xf)
    _finalize_bmesh(bm_z, "Env_Road_Crosswalks", collection=col, material="road_marking_white")
    return roads


# ---------------------------------------------------------------------------
# 400m 標準田徑操場 + 12 處保留運動場地
# ---------------------------------------------------------------------------

def _oval_points(
    cx: float, cy: float, straight_l: float, radius: float, segs_arc: int = 24
) -> list[tuple[float, float]]:
    """生成南北向標準田徑場圓弧＋直線閉合輪廓點。"""
    hs = straight_l * 0.5
    pts: list[tuple[float, float]] = []
    # 北半圓 (0 .. pi)
    for i in range(segs_arc + 1):
        a = math.pi * (i / segs_arc)
        pts.append((cx + radius * math.cos(a), cy + hs + radius * math.sin(a)))
    # 南半圓 (pi .. 2pi)
    for i in range(segs_arc + 1):
        a = math.pi + math.pi * (i / segs_arc)
        pts.append((cx + radius * math.cos(a), cy - hs + radius * math.sin(a)))
    return pts


def _add_flat_poly_to_bm(
    bm: bmesh.types.BMesh,
    pts_xy: Sequence[tuple[float, float]],
    z: float,
    mat_idx: int,
) -> None:
    verts = [bm.verts.new((x, y, z)) for x, y in pts_xy]
    try:
        f = bm.faces.new(verts)
        f.material_index = mat_idx
        if len(verts) > 4:
            ret = bmesh.ops.triangulate(bm, faces=[f], quad_method="BEAUTY", ngon_method="EAR_CLIP")
            for nf in ret["faces"]:
                nf.material_index = mat_idx
    except ValueError:
        pass


def _add_ring_strip_to_bm(
    bm: bmesh.types.BMesh,
    inner_xy: Sequence[tuple[float, float]],
    outer_xy: Sequence[tuple[float, float]],
    z: float,
    mat_idx: int,
) -> None:
    n = min(len(inner_xy), len(outer_xy))
    vi = [bm.verts.new((inner_xy[i][0], inner_xy[i][1], z)) for i in range(n)]
    vo = [bm.verts.new((outer_xy[i][0], outer_xy[i][1], z)) for i in range(n)]
    for i in range(n):
        j = (i + 1) % n
        try:
            f = bm.faces.new((vi[i], vo[i], vo[j], vi[j]))
            f.material_index = mat_idx
        except ValueError:
            pass


def _build_track_and_courts(
    col: bpy.types.Collection,
    sampler: Callable[[float, float], float],
) -> None:
    _, _, active_leisure, _ = _load_osm_context()

    # 1. 標準 400m 田徑跑道與足球場（於 OSM_L16 水平平台）
    cx, cy = TRACK_CENTER
    l16_obj = bpy.data.objects.get("OSM_L16")
    z_plat = float(l16_obj.location.z) - 0.02 if l16_obj is not None else sampler(cx, cy)

    bb_st = BuildingBM()
    # 外圈混凝土緩衝圍邊 (+0.025m)
    apron_pts = _oval_points(cx, cy, TRACK_STRAIGHT_L, TRACK_OUTER_R + 2.4, segs_arc=24)
    _add_flat_poly_to_bm(bb_st.bm, apron_pts, z_plat + 0.025, bb_st.mat_idx("concrete_plaza"))

    # 紅色八道塑膠跑道環帶 (+0.050m)
    inner_track = _oval_points(cx, cy, TRACK_STRAIGHT_L, TRACK_INNER_R, segs_arc=28)
    outer_track = _oval_points(cx, cy, TRACK_STRAIGHT_L, TRACK_OUTER_R, segs_arc=28)
    _add_ring_strip_to_bm(bb_st.bm, inner_track, outer_track, z_plat + 0.050, bb_st.mat_idx("track_red"))

    # 內部草坪（含兩端半圓 D 區草地，+0.054m）
    _add_flat_poly_to_bm(bb_st.bm, inner_track, z_plat + 0.054, bb_st.mat_idx("grass_campus"))

    # 7 條白色跑道分道線 (+0.064m)
    lane_w = (TRACK_OUTER_R - TRACK_INNER_R) / 8.0
    for li in range(9):
        r_l = TRACK_INNER_R + li * lane_w
        p_in = _oval_points(cx, cy, TRACK_STRAIGHT_L, r_l - 0.06, segs_arc=28)
        p_out = _oval_points(cx, cy, TRACK_STRAIGHT_L, r_l + 0.06, segs_arc=28)
        _add_ring_strip_to_bm(bb_st.bm, p_in, p_out, z_plat + 0.064, bb_st.mat_idx("track_white"))

    # 足球場標準白線（62m x 102m，+0.066m）
    pw, pl = 60.0, 100.0
    lw = 0.22
    zl = z_plat + 0.066
    # 邊線與中線
    bb_st.box((pw, lw, 0.012), (cx, cy + pl * 0.5, zl), "track_white")
    bb_st.box((pw, lw, 0.012), (cx, cy - pl * 0.5, zl), "track_white")
    bb_st.box((lw, pl, 0.012), (cx - pw * 0.5, cy, zl), "track_white")
    bb_st.box((lw, pl, 0.012), (cx + pw * 0.5, cy, zl), "track_white")
    bb_st.box((pw, lw, 0.012), (cx, cy, zl), "track_white")
    # 禁區與小禁區
    for sy in (-1.0, 1.0):
        gy = cy + sy * pl * 0.5
        # 大禁區 40.3m x 16.5m
        bb_st.box((40.3, lw, 0.012), (cx, gy - sy * 16.5, zl), "track_white")
        for sx in (-1.0, 1.0):
            bb_st.box((lw, 16.5, 0.012), (cx + sx * 20.15, gy - sy * 8.25, zl), "track_white")
        # 小禁區 18.3m x 5.5m
        bb_st.box((18.3, lw, 0.012), (cx, gy - sy * 5.5, zl), "track_white")
        for sx in (-1.0, 1.0):
            bb_st.box((lw, 5.5, 0.012), (cx + sx * 9.15, gy - sy * 2.75, zl), "track_white")
        # 白色足球門 (7.32m 寬 × 2.44m 高)
        goal_y = gy + sy * 0.4
        bb_st.box((0.14, 0.14, 2.44), (cx - 3.66, goal_y, z_plat + 1.27), "metal_stainless")
        bb_st.box((0.14, 0.14, 2.44), (cx + 3.66, goal_y, z_plat + 1.27), "metal_stainless")
        bb_st.box((7.46, 0.14, 0.14), (cx, goal_y, z_plat + 2.49), "metal_stainless")
        # 球門後支撐架
        for sx in (-1.0, 1.0):
            bb_st.box((0.08, 1.8, 0.08), (cx + sx * 3.66, goal_y + sy * 0.9, z_plat + 0.12), "metal_stainless")
            bb_st.box((0.08, 0.08, 2.40), (cx + sx * 3.66, goal_y + sy * 1.75, z_plat + 1.25), "metal_stainless")
        bb_st.box((7.40, 0.08, 0.08), (cx, goal_y + sy * 1.75, z_plat + 2.42), "metal_stainless")

        for i in range(33):
            bb_st.box((.015,.018,2.36),(cx-3.64+i*.2275,goal_y+sy*1.75,z_plat+1.24),'track_white')
        for i in range(11):
            bb_st.box((7.32,.017,.018),(cx,goal_y+sy*1.75,z_plat+.17+i*.215),'track_white')
        bb_st.box((9.12,.18,.014),(cx+36.1,cy+sy*49,z_plat+.081),'track_white')
    for r in (41.34,41.9):
        pts=_oval_points(cx,cy,TRACK_STRAIGHT_L,r,36)
        for a,p in zip(pts,pts[1:]+pts[:1]):
            dx,dy=p[0]-a[0],p[1]-a[1]
            h=z_plat+.08 if r<41.5 else max(z_plat+.16,sampler(*a)+.14,sampler(*p)+.14)
            if abs(dy)>90: h=z_plat+.14
            bb_st.box((math.hypot(dx,dy)+.023,.32,h-z_plat+4),((a[0]+p[0])/2,(a[1]+p[1])/2,(h+z_plat-4)/2),'metal_dark_gray' if r<41.5 else 'stone_base_gray',rot_z_deg=math.degrees(math.atan2(dy,dx)))
    # 中圈 (r = 9.15m)
    c_in = [(cx + 9.04 * math.cos(2.0 * math.pi * i / 36), cy + 9.04 * math.sin(2.0 * math.pi * i / 36)) for i in range(36)]
    c_out = [(cx + 9.26 * math.cos(2.0 * math.pi * i / 36), cy + 9.26 * math.sin(2.0 * math.pi * i / 36)) for i in range(36)]
    _add_ring_strip_to_bm(bb_st.bm, c_in, c_out, zl, bb_st.mat_idx("track_white"))

    bb_st.finalize("Env_Track_And_Pitch", col, location=(0.0, 0.0, 0.0))

    # 2. 其餘 12 處保留運動球場（籃球／排球／北側球場）
    bb_c = BuildingBM()
    for it in active_leisure:
        if it["name"] == "OSM_L16":
            continue
        pts = it["pts"]
        icx, icy = float(it["cx"]), float(it["cy"])
        obj_l = bpy.data.objects.get(it["name"])
        zp = float(obj_l.location.z) if obj_l is not None else (sampler(icx, icy) + 0.02)

        # 算出多邊形主方向（最長邊方向）
        best_len = 0.0
        best_ang = 0.0
        for i in range(len(pts)):
            p0, p1 = pts[i], pts[(i + 1) % len(pts)]
            ln = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
            if ln > best_len:
                best_len = ln
                best_ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])

        # 轉入局部座標求精確長寬
        ca, sa = math.cos(-best_ang), math.sin(-best_ang)
        lpts = [((p[0] - icx) * ca - (p[1] - icy) * sa, (p[0] - icx) * sa + (p[1] - icy) * ca) for p in pts]
        lw_u = max(p[0] for p in lpts) - min(p[0] for p in lpts)
        ld_v = max(p[1] for p in lpts) - min(p[1] for p in lpts)

        is_north = it["name"] in ("OSM_L01", "OSM_L02")
        outer_mat = "sidewalk_curb" if is_north else "court_terracotta"
        inner_mat = "court_sport" if is_north else "court_green"

        with bb_c.wing(dx=icx, dy=icy, rot_z_deg=math.degrees(best_ang), dz=zp):
            # 外圍緩衝區與內部塑膠球場
            bb_c.box((lw_u, ld_v, 0.06), (0.0, 0.0, 0.03), outer_mat)
            in_u = max(4.0, lw_u - 2.2)
            in_v = max(4.0, ld_v - 2.2)
            bb_c.box((in_u, in_v, 0.02), (0.0, 0.0, 0.065), inner_mat)

            # 白色場地邊線與中線
            zl_c = 0.082
            bb_c.box((in_u, 0.14, 0.012), (0.0, in_v * 0.5 - 0.1, zl_c), "track_white")
            bb_c.box((in_u, 0.14, 0.012), (0.0, -in_v * 0.5 + 0.1, zl_c), "track_white")
            bb_c.box((0.14, in_v, 0.012), (in_u * 0.5 - 0.1, 0.0, zl_c), "track_white")
            bb_c.box((0.14, in_v, 0.012), (-in_u * 0.5 + 0.1, 0.0, zl_c), "track_white")
            bb_c.box((0.14, in_v, 0.012), (0.0, 0.0, zl_c), "track_white")

            _court(bb_c,in_u+1.86,in_v+1.86,it['name'])
            # 單場籃球場補上簡易籃球架（s_3623727）
            if it["name"] in ("OSM_L08", "OSM_L09", "OSM_L10", "OSM_L11", "OSM_L12", "OSM_L13", "OSM_L14", "OSM_L15"):
                for sx in (-1.0, 1.0):
                    hx = sx * (in_u * 0.5 + 0.35)
                    bb_c.box((0.18, 0.18, 3.25), (hx, 0.0, 1.65), "foliage_broadleaf")
                    bb_c.box((1.10, 0.12, 0.12), (hx - sx * 0.45, 0.0, 3.15), "foliage_broadleaf")
                    bb_c.box((0.08, 1.80, 1.05), (hx - sx * 0.95, 0.0, 3.30), "wall_white_gray")
    bb_c.finalize("Env_Sports_Courts", col, location=(0.0, 0.0, 0.0))


# ---------------------------------------------------------------------------
# 3 處實景水體與廣場地標（飛夢湖、慧智園、秀雅園東側小水池）
# ---------------------------------------------------------------------------

def _build_water_and_plazas(
    col: bpy.types.Collection,
    sampler: Callable[[float, float], float],
    elevs: dict[str, float],
) -> None:
    z_fm = elevs["z_feimeng"]
    z_xy = elevs["z_xiuya"]
    z_hz = elevs["z_huizhi"]

    # --- 1. 飛夢湖 + 湖心島 + 環湖景觀岸石與步道 ---
    fm_smooth = _chaikin_smooth_closed(FEIMENG_LAKE_POLY, iterations=2)
    bb_fm = BuildingBM()
    _add_flat_poly_to_bm(bb_fm.bm, fm_smooth, z_fm, bb_fm.mat_idx("lake_water"))

    # 湖岸石材駁岸（緊貼水面外緣）
    fm_outer = _offset_polyline(fm_smooth + [fm_smooth[0]], -1.4)[:-1]
    fm_inner = _offset_polyline(fm_smooth + [fm_smooth[0]], 0.5)[:-1]
    n_fm = len(fm_smooth)
    vi_b, vo_b, vi_t, vo_t = [], [], [], []
    for i in range(n_fm):
        ix, iy = fm_inner[i]
        ox, oy = fm_outer[i]
        zt = max(z_fm + .32, sampler(ox,oy)+.26, sampler(ix,iy)+.25)
        vi_b.append(bb_fm.bm.verts.new((ix, iy, z_fm - 0.55)))
        vo_b.append(bb_fm.bm.verts.new((ox, oy, z_fm - 0.55)))
        vi_t.append(bb_fm.bm.verts.new((ix, iy, zt)))
        vo_t.append(bb_fm.bm.verts.new((ox, oy, zt)))
    mi_bank = bb_fm.mat_idx("lake_bank_stone")
    for i in range(n_fm):
        j = (i + 1) % n_fm
        for quad in (
            (vi_t[i], vo_t[i], vo_t[j], vi_t[j]),
            (vi_b[j], vi_b[i], vi_t[i], vi_t[j]),
            (vo_b[i], vo_b[j], vo_t[j], vo_t[i]),
        ):
            try:
                f = bb_fm.bm.faces.new(quad)
                f.material_index = mi_bank
            except ValueError:
                pass

    # 湖心島（平滑橢圓草丘＋石砌護岸）
    icx, icy = FEIMENG_ISLAND_CENTER
    n_isl = 24
    ring_base = []
    ring_rim = []
    ring_mid = []
    for i in range(n_isl):
        a = 2.0 * math.pi * i / n_isl
        ca, sa = math.cos(a), math.sin(a)
        ring_base.append(bb_fm.bm.verts.new((icx + (FEIMENG_ISLAND_RX + 0.6) * ca, icy + (FEIMENG_ISLAND_RY + 0.6) * sa, z_fm - 0.50)))
        ring_rim.append(bb_fm.bm.verts.new((icx + FEIMENG_ISLAND_RX * ca, icy + FEIMENG_ISLAND_RY * sa, z_fm + 0.28)))
        ring_mid.append(bb_fm.bm.verts.new((icx + FEIMENG_ISLAND_RX * 0.58 * ca, icy + FEIMENG_ISLAND_RY * 0.58 * sa, z_fm + 1.05)))
    v_peak = bb_fm.bm.verts.new((icx, icy, z_fm + 1.40))
    mi_grass = bb_fm.mat_idx("grass_campus")
    for i in range(n_isl):
        j = (i + 1) % n_isl
        f1 = bb_fm.bm.faces.new((ring_base[i], ring_base[j], ring_rim[j], ring_rim[i]))
        f1.material_index = mi_bank
        f2 = bb_fm.bm.faces.new((ring_rim[i], ring_rim[j], ring_mid[j], ring_mid[i]))
        f2.material_index = mi_grass
        f3 = bb_fm.bm.faces.new((ring_mid[i], ring_mid[j], v_peak))
        f3.material_index = mi_grass

    bb_fm.finalize("Env_Feimeng_Lake", col, location=(0.0, 0.0, 0.0))

    # 飛夢湖環湖景觀步道
    fm_walk = _offset_polyline(fm_smooth + [fm_smooth[0]], -3.2)[:-1]
    _create_draped_ribbon("Env_Feimeng_Walkway", [fm_walk], 2.2, 0.28, lambda x,y:max(sampler(x+u,y+v) for u,v in ((0,0),(.7,0),(-.7,0),(0,.7),(0,-.7))), True, col, "sidewalk_curb")

    # --- 2. 慧智園圓形雕塑廣場（s_3623731 實景） ---
    hcx, hcy = HUIZHI_CENTER
    bb_hz = BuildingBM()
    with bb_hz.wing(dx=hcx, dy=hcy, dz=z_hz):
        # 圓形鋪裝外環 (R=13.5m) 與石階台座 (R=8.5m)
        segs = 32
        p_out = [(HUIZHI_R_OUT * math.cos(2.0 * math.pi * i / segs), HUIZHI_R_OUT * math.sin(2.0 * math.pi * i / segs)) for i in range(segs)]
        p_mid = [(8.5 * math.cos(2.0 * math.pi * i / segs), 8.5 * math.sin(2.0 * math.pi * i / segs)) for i in range(segs)]
        p_in = [(4.2 * math.cos(2.0 * math.pi * i / segs), 4.2 * math.sin(2.0 * math.pi * i / segs)) for i in range(segs)]

        # 基礎裙邊防止邊緣露縫
        bb_hz.arc_tier(0.1, HUIZHI_R_OUT + 0.3, 0.0, 360.0, segs, -0.45, 0.08, "sidewalk_curb")
        bb_hz.arc_tier(0.1, 8.6, 0.0, 360.0, segs, 0.08, 0.30, "concrete_plaza")
        bb_hz.arc_tier(3.8, 4.4, 0.0, 360.0, segs, 0.30, 0.72, "stone_ashlar_gray")
        bb_hz.arc_tier(.05,3.98,0,360,48,.3,.62,'shrub_green')

        # 中央堆疊立方體中空金屬雕塑（還原 s_3623731/pano_f,r）
        bb_hz.box((2.4, 2.4, 1.2), (0.0, 0.0, 1.15), "stone_ashlar_gray")
        # Diamond grid of pierced bronze cubes on a central spine.
        bb_hz.box((.31,.31,4.4),(0,0,3.6),'metal_stainless')
        for i in range(-1,2):
            for j in range(-1,2):
                with bb_hz.wing((i-j)*.955,0,0,4.52+(i+j)*.955):
                    for k in range(4):
                        a=math.radians(45+90*k)
                        bb_hz.box((1.35,1.21,.105),(-.635*math.sin(a),0,.635*math.cos(a)),'gold_plaque',rot_y_deg=-45-90*k)
                    for k in range(18):
                        a=k*math.tau/18
                        bb_hz.box((.205,1.16,.082),(.523*math.cos(a),0,.523*math.sin(a)),'metal_stainless',rot_y_deg=90-math.degrees(a))

    # 慧智園南側扇形台階廣場 (250.5, -83.0) 與北側圓形廣場 (251.0, +4.0)
    z_st = sampler(HUIZHI_SOUTH_TERRACE[0], HUIZHI_SOUTH_TERRACE[1])
    with bb_hz.wing(dx=HUIZHI_SOUTH_TERRACE[0], dy=HUIZHI_SOUTH_TERRACE[1], dz=z_st):
        bb_hz.arc_tier(10.0, 22.0, 52.0, 128.0, 16, -0.50, 0.12, "sidewalk_curb")
        bb_hz.arc_tier(14.0, 19.0, 58.0, 122.0, 14, 0.12, 0.30, "concrete_plaza")

    z_np = sampler(HUIZHI_NORTH_PLAZA[0], HUIZHI_NORTH_PLAZA[1])
    with bb_hz.wing(dx=HUIZHI_NORTH_PLAZA[0], dy=HUIZHI_NORTH_PLAZA[1], dz=z_np):
        bb_hz.arc_tier(0.1, 10.5, 0.0, 360.0, 24, -0.45, 0.10, "sidewalk_curb")

    bb_hz.finalize("Env_Huizhi_Garden", col, location=(0.0, 0.0, 0.0))

    # 慧智園南北軸向連接步道
    hz_paths = [
        [(250.5, -88.0), (250.5, -62.5)],
        [(250.5, -35.5), (251.0, -6.5)],
        [(237.0, -49.0), (221.0, -49.0)],
        [(264.0, -49.0), (282.0, -49.0)],
    ]
    _create_draped_ribbon("Env_Huizhi_Paths", hz_paths, 2.8, 0.075, sampler, False, col, "sidewalk_curb")

    # --- 3. 秀雅園東側小水池 ---
    xy_smooth = _chaikin_smooth_closed(XIUYA_POND_POLY, iterations=2)
    bb_xy = BuildingBM()
    _add_flat_poly_to_bm(bb_xy.bm, xy_smooth, z_xy, bb_xy.mat_idx("lake_water"))

    xy_outer = _offset_polyline(xy_smooth + [xy_smooth[0]], -1.2)[:-1]
    xy_inner = _offset_polyline(xy_smooth + [xy_smooth[0]], 0.4)[:-1]
    n_xy = len(xy_smooth)
    vi_b, vo_b, vi_t, vo_t = [], [], [], []
    for i in range(n_xy):
        ix, iy = xy_inner[i]
        ox, oy = xy_outer[i]
        zt = max(z_xy + 0.28, sampler(ox, oy) + 0.08)
        vi_b.append(bb_xy.bm.verts.new((ix, iy, z_xy - 0.50)))
        vo_b.append(bb_xy.bm.verts.new((ox, oy, z_xy - 0.50)))
        vi_t.append(bb_xy.bm.verts.new((ix, iy, zt)))
        vo_t.append(bb_xy.bm.verts.new((ox, oy, zt)))
    mi_bank_xy = bb_xy.mat_idx("lake_bank_stone")
    for i in range(n_xy):
        j = (i + 1) % n_xy
        for quad in (
            (vi_t[i], vo_t[i], vo_t[j], vi_t[j]),
            (vi_b[j], vi_b[i], vi_t[i], vi_t[j]),
            (vo_b[i], vo_b[j], vo_t[j], vo_t[i]),
        ):
            try:
                f = bb_xy.bm.faces.new(quad)
                f.material_index = mi_bank_xy
            except ValueError:
                pass
    bb_xy.finalize("Env_Xiuya_Pond", col, location=(0.0, 0.0, 0.0))


def _hide_superseded_osm_layers() -> list[str]:
    """隱藏已由 Env_Ground 取代的舊 OSM_Roads、OSM_Leisure 與校界紅線（保留於檔案內備查）。"""
    hidden: list[str] = []
    for cname in ("OSM_Roads", "OSM_Leisure", "OSM_Boundary"):
        c = bpy.data.collections.get(cname)
        if c is not None:
            c.hide_viewport = True
            c.hide_render = True
            for o in c.objects:
                o.hide_viewport = True
                o.hide_render = True
            hidden.append(cname)
    return hidden


# ---------------------------------------------------------------------------
# 主入口
# ---------------------------------------------------------------------------

def _site_details(col,ground,elevs):
    from buildings.env_props import _add_cone,_add_ico
    bb=BuildingBM()
    # Follow measured heights. Side walls bury below each tread.
    for x,y,end,width in [(-130,18,47,7),(-85,21,52,4),(126,7,55,4),
                          (45,76,95,4),(62,117,135,4),(-180,144,166,3),(-251,138,164,4)]:
        count=math.ceil((end-y)/.49)
        run=(end-y)/count
        levels=[max(ground(x+dx,y+(i+t)*run) for dx in (-width/2,0,width/2) for t in (0,1))+.09 for i in range(count)]
        for i,z in enumerate(levels):
            cy=y+(i+.5)*run
            bb.box((width,run+.002,2.6),(x,cy,z-1.3),'concrete_plaza')
            for sign in (-1,1):
                px=x+sign*(width/2+.19)
                bb.box((.42,run+.004,3.54),(px,cy,z-1.58),'stone_ashlar_gray')
                if i%3==0:
                    j=min(count-1,i+3)
                    bb.box((.065,.065,.91),(px,cy,z+.58),'metal_dark_gray')
                    dz=levels[j]-z
                    dy=(j-i)*run
                    bb.box((.09,math.hypot(dy,dz)+.035,.09),(px,cy+dy/2,z+1+dz/2),'metal_stainless',rot_x_deg=math.degrees(math.atan2(dz,dy)))
    for x0,x1,y in [(-165,-134,48),(-126,-94,48),(-180,-92,104),(4,41,95),(50,70,95),(20,57,135),(-277,-255,166),(-216,-184,166),(132,162,16)]:
        for x in range(x0,x1):
            z=ground(x+.5,y)
            bb.box((1,.56,2.9),(x+.5,y,z-1.07),'stone_ashlar_gray',rot_x_deg=-8)
            bb.box((1,.69,.13),(x+.5,y+.15,z+.41),'concrete_plaza')
    # Library and gate approaches.
    bb.box((27,5.7,4),(154,2.41,4.11),'plaza_red_brick')
    for x,y,z in [(118.5,-181,1.93),(121,-133.5,3.13),(26,-178,2.43),(26,-130,4.29),(37,-76,5.15),(200.5,-183,2.85),(205.5,-135,4.5),(28,-39,9.22),(-111,-209,-1.5)]:
        bb.box((12,5.8,1.5),(x,y,z-.666),'concrete_plaza')
        for j in range(10):
            bb.box((1.6,.39,1.6),(x+6.64,y+1.5-j*.38,z-.55-.026*j),'sidewalk_curb')
    for i in range(3):
        bb.box((22,.41,1.8),(154,5.46+i*.406,5.09-i*.15),'stone_ashlar_gray')
    bb.finalize('Env_Pad_Stairs',col,location=(0,0,0))
    bb=BuildingBM()
    x,y=304,-129
    z=ground(x,y)
    with bb.wing(x,y,0,z):
        _add_cone(bb,4.1,4.1,2.4,(0,0,-.94),'stone_ashlar_gray',8)
        for j in range(8):
            with bb.wing(0,0,45*j):
                _add_cone(bb,.21,.17,3.7,(3,0,2.1),'wall_ivory_white',12)
                bb.box((.36,2.7,.39),(2.81,0,3.83),'wall_cream')
                if j%2: bb.box((.5,2,.49),(2.51,0,.5),'stone_base_gray')
        rings=[]
        for r,h,up in [(4.83,4.04,.58),(4.74,4.27,.54),(3,4.55,.18),(1.7,5.27,.05),(.15,6.52,0)]:
            rings.append([bb._new_vert((r*math.cos(j*math.pi/24),r*math.sin(j*math.pi/24),h+up*math.cos(j*math.pi/6)**6)) for j in range(48)])
        for j in range(48):
            for a,b in zip(rings,rings[1:]):
                bb._make_face((a[j-1],a[j],b[j],b[j-1]),bb.mat_idx('gold_plaque' if j%6 else 'canopy_sandstone'))
        _add_cone(bb,.3,.04,1.2,(0,0,6.72),'gold_plaque')
    for i in range(16):
        a=i*2.4
        px,py=304+6.5*math.cos(a),-129+5.7*math.sin(a)
        _add_ico(bb,(.83,.56,.69),(px,py,ground(px,py)+.13),'stone_ashlar_gray',1)
    bb.finalize('Env_Feimeng_Pavilion',col,location=(0,0,0))
    bb=BuildingBM()
    with bb.wing(*HUIZHI_CENTER,0,elevs['z_huizhi']):
        for r,z in ((5.2,.32),(6.6,.32),(8.87,.19),(10,.102),(12.87,.105),(13.51,.22)):
            bb.arc_tier(r-.17,r,0,360,80,-.05,z,'canopy_sandstone')
        for j in range(44):
            with bb.wing(0,0,360*j/44):
                bb.box((.29,.29,.042),(7.5,0,.313),'metal_dark_gray',rot_z_deg=45)
    bb.finalize('Env_Huizhi_Inlays',col,location=(0,0,0))

def _court(bb,w,d,name):
    steel='foliage_broadleaf'
    white='track_white'
    for dx,dy,ang,span in ((0,d/2,0,w),(0,-d/2,0,w),(w/2,0,90,d),(-w/2,0,90,d)):
        with bb.wing(dx,dy,ang):
            for i in range(int(span/.24)):
                x=-span/2+i*.24
                if abs(x)<1.2 and ang: continue
                t=.07 if i%10==0 else .014
                bb.box((t,t,3.14),(x,0,1.57),steel)
            for j in range(13):
                for sign in (-1,1):
                    a=1.2 if ang else 0
                    bb.box((span/2-a,.02,.019),(sign*(span/4+a/2),0,.21+.24*j),steel)
    if name in ('OSM_L01','OSM_L02','OSM_L04'):
        tennis=name!='OSM_L04'
        h=1.05 if tennis else 2.43
        for y in (-d*.43,d*.43):
            bb.box((.1,.11,h),(0,y,h/2+.08),'metal_dark_gray')
        for j in range(10):
            bb.box((.027,d*.86,.024),(0,0,h+.08-.094*j),white)
        for sign in (-1,1):
            bb.box((.095,d-.4,.012),(sign*min(w*.27,6.4 if tennis else 3),0,.097),white)
    else:
        bb.arc_tier(1.76,1.86,0,360,32,.084,.104,white)
        for sign in (-1,1):
            x=sign*(w/2-.99)
            with bb.wing(x,0,180 if sign>0 else 0):
                bb.arc_tier(.19,.24,0,360,16,3.061,3.12,'accent_orange')
                for side in (-1,1):
                    bb.box((5.6,.09,.014),(1.92,side*2.4,.097),white)
                bb.box((.09,4.9,.014),(4.7,0,.097),white)
                with bb.wing(4.7,0):
                    bb.arc_tier(1.77,1.86,-90,90,24,.087,.102,white)
                if name=='OSM_L07':
                    bb.box((.16,.16,3.23),(-1.4,0,1.66),steel)
                    bb.box((1.15,.12,.13),(-.82,0,3.16),steel)
                    bb.box((.08,1.8,1.05),(-.28,0,3.31),white)

def build_env_ground() -> dict:
    """冪等建構階段四地景集合 `Env_Ground`（分級貼地路網、運動場、飛夢湖、慧智園、秀雅園小水池）。"""
    ensure_metric_units()
    init_all_materials(force_update=False)

    # Never re-carve an existing graded surface.
    old=bpy.data.objects.get('Env_Feimeng_Lake')
    if old is None:
        elevs=_carve_lake_basins_and_plaza_pad()
    else:
        elevs=dict(z_feimeng=round(old.data.vertices[0].co.z,2),
                   z_xiuya=round(bpy.data.objects['Env_Xiuya_Pond'].data.vertices[0].co.z,2),
                   z_huizhi=round(get_live_terrain_sampler()(*HUIZHI_CENTER),2))
    get_material('terrain_campus',force_update=True)
    sampler = get_live_terrain_sampler()

    col = reset_collection(COLLECTION_NAME)
    _build_roads_and_markings(col, sampler)
    _build_track_and_courts(col, sampler)
    _build_water_and_plazas(col, sampler, elevs)
    _site_details(col,sampler,elevs)
    hidden_osm = _hide_superseded_osm_layers()

    bpy.context.view_layer.update()
    meshes = [o for o in col.objects if o.type == "MESH"]
    return {
        "collection": COLLECTION_NAME,
        "elevations": elevs,
        "object_count": len(col.objects),
        "objects": [o.name for o in col.objects],
        "total_faces": sum(len(o.data.polygons) for o in meshes),
        "hidden_osm": hidden_osm,
    }


if __name__ == "__main__":
    print("[env_ground_roads] done:", build_env_ground())
