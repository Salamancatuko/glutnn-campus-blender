"""階段二樣板地標：桂林理工大學南寧分校（空港校區）南門（B01_SouthGate）。

依據：
- 開發文檔/spec_b01_south_gate.md
- 全景實景：s_3623718 (f/l/b/r/d)、s_3623730 (r/f)、s_3623731 (f)
- OSM 入口錨點：(253.8, -230.5, 0.0)，平行空港大道 (rotation_z = -1.9°)

特色：
- 冪等重建：僅清除並重建 B01_SouthGate Collection，嚴禁影響 OSM_Base。
- 全數使用共用材質庫 materials.py（含擴充石材、磚紅柱、金色牌匾、灌木、不鏽鋼等）。
- 校名石碑「桂林理工大学」載入系統楷體 simkai.ttf 轉乾淨 3D 網格貼合內凹石面。
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Sequence

import bmesh
import bpy
from mathutils import Matrix, Vector

from common.materials import get_material, init_all_materials
from common.mesh_utils import (
    _add_box_to_bm,
    _finalize_bmesh,
    assign_material,
    ensure_metric_units,
    reset_collection,
)

ANCHOR_XY = (253.8, -230.5)
ROTATION_Z_DEG = -1.9  # 平行空港大道切線方位角 91.9°
COLLECTION_NAME = "B01_SouthGate"
ROOT_NAME = "B01_SouthGate_Root"


# ---------------------------------------------------------------------------
# 基礎幾何輔助
# ---------------------------------------------------------------------------

def _parent_local(obj: bpy.types.Object, root: bpy.types.Object) -> bpy.types.Object:
    obj.parent = root
    obj.matrix_parent_inverse = Matrix.Identity(4)
    return obj


def _make_mesh_obj(
    name: str,
    bm: bmesh.types.BMesh,
    mat_keys: Sequence[str],
    col: bpy.types.Collection,
    root: bpy.types.Object,
) -> bpy.types.Object:
    obj = _finalize_bmesh(bm, name=name, collection=col)
    for mk in mat_keys:
        obj.data.materials.append(get_material(mk))
    return _parent_local(obj, root)


def _add_hip_roof_to_bm(
    bm: bmesh.types.BMesh,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z_base: float,
    ridge_h: float,
    overhang: float = 0.55,
    mat_index: int = 0,
    ridge_mat_index: int | None = None,
) -> None:
    """在 BMesh 中建立四坡紅瓦廡殿頂（含屋脊壓條與簷底封板）。"""
    ox0, ox1 = x0 - overhang, x1 + overhang
    oy0, oy1 = y0 - overhang, y1 + overhang
    w = ox1 - ox0
    d = oy1 - oy0
    cx = (ox0 + ox1) * 0.5
    cy = (oy0 + oy1) * 0.5
    z1 = z_base + ridge_h

    v0 = bm.verts.new((ox0, oy0, z_base))
    v1 = bm.verts.new((ox1, oy0, z_base))
    v2 = bm.verts.new((ox1, oy1, z_base))
    v3 = bm.verts.new((ox0, oy1, z_base))

    faces = []
    if w >= d:
        inset = min(w * 0.44, d * 0.5)
        r0 = bm.verts.new((ox0 + inset, cy, z1))
        r1 = bm.verts.new((ox1 - inset, cy, z1))
        faces.extend([
            bm.faces.new((v0, v1, r1, r0)),
            bm.faces.new((v2, v3, r0, r1)),
            bm.faces.new((v1, v2, r1)),
            bm.faces.new((v3, v0, r0)),
        ])
        ridge_center = (cx, cy, z1 + 0.05)
        ridge_size = (max(0.2, (ox1 - inset) - (ox0 + inset) + 0.14), 0.18, 0.14)
    else:
        inset = min(d * 0.44, w * 0.5)
        r0 = bm.verts.new((cx, oy0 + inset, z1))
        r1 = bm.verts.new((cx, oy1 - inset, z1))
        faces.extend([
            bm.faces.new((v1, v2, r1, r0)),
            bm.faces.new((v3, v0, r0, r1)),
            bm.faces.new((v0, v1, r0)),
            bm.faces.new((v2, v3, r1)),
        ])
        ridge_center = (cx, cy, z1 + 0.05)
        ridge_size = (0.18, max(0.2, (oy1 - inset) - (oy0 + inset) + 0.14), 0.14)

    bot = bm.faces.new((v3, v2, v1, v0))
    for f in faces:
        f.material_index = mat_index
    bot.material_index = mat_index

    if ridge_mat_index is not None:
        _add_box_to_bm(bm, ridge_size, ridge_center, ridge_mat_index)
    # 屋面簷緣薄邊（增強建築輪廓厚度感）
    eave_t = 0.10
    _add_box_to_bm(bm, (w, eave_t, eave_t), (cx, oy0 + eave_t * 0.5, z_base + eave_t * 0.4), mat_index)
    _add_box_to_bm(bm, (w, eave_t, eave_t), (cx, oy1 - eave_t * 0.5, z_base + eave_t * 0.4), mat_index)
    _add_box_to_bm(bm, (eave_t, d, eave_t), (ox0 + eave_t * 0.5, cy, z_base + eave_t * 0.4), mat_index)
    _add_box_to_bm(bm, (eave_t, d, eave_t), (ox1 - eave_t * 0.5, cy, z_base + eave_t * 0.4), mat_index)


def _add_stepped_cornice(
    bm: bmesh.types.BMesh,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z_base: float,
    height: float = 0.50,
    overhang: float = 0.52,
    mat_index: int = 1,
) -> None:
    """階梯式白色簷口線腳（底層收斂、頂層寬挑）。"""
    cx = (x0 + x1) * 0.5
    cy = (y0 + y1) * 0.5
    w = x1 - x0
    d = y1 - y0
    h1 = height * 0.34
    h2 = height * 0.34
    h3 = height * 0.32
    _add_box_to_bm(bm, (w + overhang * 0.45, d + overhang * 0.45, h1), (cx, cy, z_base + h1 * 0.5), mat_index)
    _add_box_to_bm(bm, (w + overhang * 1.15, d + overhang * 1.15, h2), (cx, cy, z_base + h1 + h2 * 0.5), mat_index)
    _add_box_to_bm(bm, (w + overhang * 1.90, d + overhang * 1.90, h3), (cx, cy, z_base + h1 + h2 + h3 * 0.5), mat_index)


def _add_pilaster(
    bm: bmesh.types.BMesh,
    x: float,
    y: float,
    w: float,
    d: float,
    z_plinth: float,
    z_top: float,
    stone_idx: int,
    pillar_idx: int,
    cap_idx: int,
) -> None:
    """標準南門壁柱／門柱：毛石柱礎 → 磚紅柱身 → 白色雙階柱頭。"""
    _add_box_to_bm(bm, (w + 0.14, d + 0.14, z_plinth), (x, y, z_plinth * 0.5), stone_idx)
    cap_h = .82 if w>.62 else .56
    shaft_h = max(0.3, z_top - z_plinth - cap_h)
    _add_box_to_bm(bm, (w, d, shaft_h), (x, y, z_plinth + shaft_h * 0.5), pillar_idx)
    # 下柱頭環帶與上柱頭方墩
    c1 = 0.14
    c2 = cap_h - c1
    _add_box_to_bm(bm, (w + 0.12, d + 0.12, c1), (x, y, z_top - cap_h + c1 * 0.5), cap_idx)
    _add_box_to_bm(bm, (w + 0.06, d + 0.06, c2), (x, y, z_top - c2 * 0.5), cap_idx)


def _add_window_on_y(
    bm: bmesh.types.BMesh,
    cx: float,
    wall_y: float,
    facing: int,  # -1 = 南向(-Y), +1 = 北向(+Y)
    z0: float,
    win_w: float,
    win_h: float,
    frame_idx: int,
    glass_idx: int,
) -> None:
    """於 Y 法線牆面附加立體白框高身窗（含中梃與上部亮窗橫梃）。"""
    ft = 0.08
    fy = wall_y + facing * 0.04
    gy = wall_y + facing * 0.015
    cz = z0 + win_h * 0.5
    transom_z = z0 + win_h * 0.68

    # 玻璃
    _add_box_to_bm(bm, (win_w - ft * 1.4, 0.03, win_h - ft * 1.4), (cx, gy, cz), glass_idx)
    # 四邊外框
    _add_box_to_bm(bm, (win_w, 0.12, ft), (cx, fy, z0 + ft * 0.5), frame_idx)
    _add_box_to_bm(bm, (win_w, 0.12, ft), (cx, fy, z0 + win_h - ft * 0.5), frame_idx)
    _add_box_to_bm(bm, (ft, 0.12, win_h), (cx - win_w * 0.5 + ft * 0.5, fy, cz), frame_idx)
    _add_box_to_bm(bm, (ft, 0.12, win_h), (cx + win_w * 0.5 - ft * 0.5, fy, cz), frame_idx)
    # 窗台微凸
    _add_box_to_bm(bm, (win_w + 0.14, 0.18, 0.09), (cx, wall_y + facing * 0.07, z0 - 0.02), frame_idx)
    # 橫梃與中豎梃
    _add_box_to_bm(bm, (win_w - ft, 0.10, ft * 0.8), (cx, fy, transom_z), frame_idx)
    _add_box_to_bm(bm, (ft * 0.8, 0.10, win_h - ft), (cx, fy, cz), frame_idx)


def _add_window_on_x(
    bm: bmesh.types.BMesh,
    wall_x: float,
    cy: float,
    facing: int,  # -1 = 西向(-X), +1 = 東向(+X)
    z0: float,
    win_w: float,
    win_h: float,
    frame_idx: int,
    glass_idx: int,
) -> None:
    """於 X 法線牆面附加立體白框窗。"""
    ft = 0.08
    fx = wall_x + facing * 0.04
    gx = wall_x + facing * 0.015
    cz = z0 + win_h * 0.5
    transom_z = z0 + win_h * 0.68

    _add_box_to_bm(bm, (0.03, win_w - ft * 1.4, win_h - ft * 1.4), (gx, cy, cz), glass_idx)
    _add_box_to_bm(bm, (0.12, win_w, ft), (fx, cy, z0 + ft * 0.5), frame_idx)
    _add_box_to_bm(bm, (0.12, win_w, ft), (fx, cy, z0 + win_h - ft * 0.5), frame_idx)
    _add_box_to_bm(bm, (0.12, ft, win_h), (fx, cy - win_w * 0.5 + ft * 0.5, cz), frame_idx)
    _add_box_to_bm(bm, (0.12, ft, win_h), (fx, cy + win_w * 0.5 - ft * 0.5, cz), frame_idx)
    _add_box_to_bm(bm, (0.18, win_w + 0.14, 0.09), (wall_x + facing * 0.07, cy, z0 - 0.02), frame_idx)
    _add_box_to_bm(bm, (0.10, win_w - ft, ft * 0.8), (fx, cy, transom_z), frame_idx)
    _add_box_to_bm(bm, (0.10, ft * 0.8, win_h - ft), (fx, cy, cz), frame_idx)


def _add_oval_planter(
    bm: bmesh.types.BMesh,
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    z_base: float,
    curb_h: float,
    curb_idx: int,
    green_idx: int,
    purple_idx: int,
    segments: int = 24,
) -> None:
    """建立橢圓形花壇（白柵邊緣＋高低層次綠紫灌木叢）。"""
    # 花池邊緣圈（分段立體方條模擬白色低柵欄）
    ring_verts_b_out = []
    ring_verts_b_in = []
    ring_verts_t_out = []
    ring_verts_t_in = []
    curb_t = 0.16
    for i in range(segments):
        ang = 2.0 * math.pi * i / segments
        ca, sa = math.cos(ang), math.sin(ang)
        ox, oy = cx + rx * ca, cy + ry * sa
        ix, iy = cx + max(0.2, rx - curb_t) * ca, cy + max(0.2, ry - curb_t) * sa
        ring_verts_b_out.append(bm.verts.new((ox, oy, z_base)))
        ring_verts_b_in.append(bm.verts.new((ix, iy, z_base)))
        ring_verts_t_out.append(bm.verts.new((ox, oy, z_base + curb_h)))
        ring_verts_t_in.append(bm.verts.new((ix, iy, z_base + curb_h)))

    for i in range(segments):
        j = (i + 1) % segments
        for quad in (
            (ring_verts_b_out[i], ring_verts_b_out[j], ring_verts_t_out[j], ring_verts_t_out[i]),
            (ring_verts_b_in[j], ring_verts_b_in[i], ring_verts_t_in[i], ring_verts_t_in[j]),
            (ring_verts_t_out[i], ring_verts_t_out[j], ring_verts_t_in[j], ring_verts_t_in[i]),
        ):
            f = bm.faces.new(quad)
            f.material_index = curb_idx

    # 內部土壤／綠灌木座
    m_base = Matrix.Translation((cx, cy, z_base + curb_h * 0.85)) @ Matrix.Diagonal((rx * 0.88, ry * 0.86, 0.28, 1.0))
    ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0, matrix=m_base)
    vs = set(ret["verts"])
    for f in bm.faces:
        if all(v in vs for v in f.verts):
            f.material_index = green_idx

    # 中心深紫紅灌木點綴
    for ox, sx, sy, sz in (
        (-rx * 0.36, rx * 0.26, ry * 0.32, 0.30),
        (0.0, rx * 0.32, ry * 0.36, 0.38),
        (rx * 0.36, rx * 0.26, ry * 0.32, 0.30),
    ):
        mp = Matrix.Translation((cx + ox, cy, z_base + curb_h + 0.14)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
        ret2 = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0, matrix=mp)
        vs2 = set(ret2["verts"])
        for f in bm.faces:
            if all(v in vs2 for v in f.verts):
                f.material_index = purple_idx


# ---------------------------------------------------------------------------
# 各組件建構函式
# ---------------------------------------------------------------------------

def _build_apron_and_markings(col: bpy.types.Collection, root: bpy.types.Object) -> None:
    # 1. 水泥緩衝鋪面（Z = 0..0.068 蓋過 OSM_Roads 0.024 與 OSM_Campus_Boundary 0.05，杜絕紅線穿出）
    bm = bmesh.new()
    _add_box_to_bm(bm, (82.0, 25.0, 0.068), (11.0, 1.0, 0.034), 0)
    # 兩側人行台階平台（Z = 0.068..0.18）
    _add_box_to_bm(bm, (16.5, 8.8, 0.112), (-20.0, 2.0, 0.124), 0)
    _add_box_to_bm(bm, (36.5, 8.8, 0.112), (30.5, 2.0, 0.124), 0)
    _make_mesh_obj("SG_Apron_Plaza", bm, ["concrete_plaza"], col, root)

    # 2. 門前黃色禁停網格線（Z = 0.074）
    bm_y = bmesh.new()
    x_min, x_max = -24.0, 28.0
    y_min, y_max = -10.8, -5.2
    stripe_w = 0.24
    z_m = 0.074
    # 外框四邊
    _add_box_to_bm(bm_y, (x_max - x_min, stripe_w, 0.012), ((x_min + x_max) * 0.5, y_min, z_m), 0)
    _add_box_to_bm(bm_y, (x_max - x_min, stripe_w, 0.012), ((x_min + x_max) * 0.5, y_max, z_m), 0)
    _add_box_to_bm(bm_y, (stripe_w, y_max - y_min, 0.012), (x_min, (y_min + y_max) * 0.5, z_m), 0)
    _add_box_to_bm(bm_y, (stripe_w, y_max - y_min, 0.012), (x_max, (y_min + y_max) * 0.5, z_m), 0)
    # 內部 45° 斜交叉網格
    step = 3.2
    c0 = x_min - (y_max - y_min)
    c = c0
    while c < x_max + (y_max - y_min):
        for sgn in (1.0, -1.0):
            # y = y_min..y_max, x = c + sgn * (y - y_min)
            pts = []
            for yy in (y_min, y_max):
                xx = c + sgn * (yy - y_min)
                if x_min <= xx <= x_max:
                    pts.append((xx, yy))
            for xx in (x_min, x_max):
                yy = y_min + sgn * (xx - c)
                if y_min < yy < y_max:
                    pts.append((xx, yy))
            if len(pts) >= 2:
                p0, p1 = pts[0], pts[-1]
                dx, dy = p1[0] - p0[0], p1[1] - p0[1]
                seg_l = math.hypot(dx, dy)
                if seg_l > 0.6:
                    ang = math.atan2(dy, dx)
                    mx, my = (p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5
                    xf = (
                        Matrix.Translation((mx, my, z_m))
                        @ Matrix.Rotation(ang, 4, "Z")
                        @ Matrix.Diagonal((seg_l, stripe_w * 0.78, 0.012, 1.0))
                    )
                    bmesh.ops.create_cube(bm_y, size=1.0, matrix=xf)
        c += step
    _make_mesh_obj("SG_Yellow_Grid", bm_y, ["road_yellow_line"], col, root)


def _build_central_monument(col: bpy.types.Collection, root: bpy.types.Object) -> None:
    """中央粗鑿米灰石校名碑「桂林理工大学」與弧形磚邊花壇。"""
    # 1. 花壇與灌木（slots: 0=terracotta, 1=shrub_green, 2=shrub_purple）
    bm_p = bmesh.new()
    # 膠囊形磚砌花池（直段 8.6m + 兩端半圓 r=1.4m => 總寬 11.4m × 深 2.8m）
    half_straight = 4.2
    rad = 1.4
    wall_t = 0.20
    h_curb = 0.44
    pts_out = []
    pts_in = []
    for i in range(13):
        ang = -math.pi * 0.5 + math.pi * i / 12.0
        pts_out.append((half_straight + rad * math.cos(ang), rad * math.sin(ang)))
        pts_in.append((half_straight + (rad - wall_t) * math.cos(ang), (rad - wall_t) * math.sin(ang)))
    for i in range(13):
        ang = math.pi * 0.5 + math.pi * i / 12.0
        pts_out.append((-half_straight + rad * math.cos(ang), rad * math.sin(ang)))
        pts_in.append((-half_straight + (rad - wall_t) * math.cos(ang), (rad - wall_t) * math.sin(ang)))

    bo = [bm_p.verts.new((x, y, 0.068)) for x, y in pts_out]
    bi = [bm_p.verts.new((x, y, 0.068)) for x, y in pts_in]
    to = [bm_p.verts.new((x, y, 0.068 + h_curb)) for x, y in pts_out]
    ti = [bm_p.verts.new((x, y, 0.068 + h_curb)) for x, y in pts_in]
    n = len(pts_out)
    for i in range(n):
        j = (i + 1) % n
        for q in (
            (bo[i], bo[j], to[j], to[i]),
            (bi[j], bi[i], ti[i], ti[j]),
            (to[i], to[j], ti[j], ti[i]),
        ):
            f = bm_p.faces.new(q)
            f.material_index = 0

    # 內部填土灌木墊（綠底＋緊貼石碑南側之深紫紅灌木帶）
    _add_box_to_bm(bm_p, (9.8, 2.2, 0.38), (0.0, 0.0, 0.23), 1)
    for ix in (-4.4, -3.4, -2.3, -1.2, 0.0, 1.2, 2.3, 3.4, 4.4):
        m_g = Matrix.Translation((ix, -0.92, 0.54)) @ Matrix.Diagonal((0.72, 0.42, 0.26, 1.0))
        ret = bmesh.ops.create_icosphere(bm_p, subdivisions=2, radius=1.0, matrix=m_g)
        vs = set(ret["verts"])
        for f in bm_p.faces:
            if all(v in vs for v in f.verts):
                f.material_index = 1
        m_p = Matrix.Translation((ix * 0.92, -0.68, 0.78)) @ Matrix.Diagonal((0.68, 0.34, 0.28, 1.0))
        ret2 = bmesh.ops.create_icosphere(bm_p, subdivisions=2, radius=1.0, matrix=m_p)
        vs2 = set(ret2["verts"])
        for f in bm_p.faces:
            if all(v in vs2 for v in f.verts):
                f.material_index = 2
        # 北側綠灌木
        m_n = Matrix.Translation((ix, 0.88, 0.58)) @ Matrix.Diagonal((0.72, 0.42, 0.30, 1.0))
        ret3 = bmesh.ops.create_icosphere(bm_p, subdivisions=2, radius=1.0, matrix=m_n)
        vs3 = set(ret3["verts"])
        for f in bm_p.faces:
            if all(v in vs3 for v in f.verts):
                f.material_index = 1

    _make_mesh_obj("SG_Center_Planter", bm_p, ["terracotta_pillar", "shrub_green", "shrub_purple"], col, root)

    # 2. 粗鑿米灰石碑本體（slots: 0=stone_monument, 1=stone_base_gray）
    bm_m = bmesh.new()
    # 基座隱藏墩體（落地 Z=0.04..0.55）
    _add_box_to_bm(bm_m, (9.8, 1.08, 0.55), (0.0, 0.0, 0.315), 1)
    # 主石塊體（10.2 × 1.15 × 2.85，頂 Z=3.25）
    w_s, d_s, h_s = 10.2, 1.15, 2.80
    cz_s = 0.45 + h_s * 0.5
    _add_box_to_bm(bm_m, (w_s, d_s, h_s), (0.0, 0.0, cz_s), 0)
    # 四邊粗鑿外框塊（不規則長度與厚度，營造 s_3623718 粗鑿毛石質感）
    tx = -w_s * 0.5
    rng_idx = 0
    while tx < w_s * 0.5 - 0.05:
        seg_w = min(0.72 + 0.34 * abs(math.sin(rng_idx * 2.1 + 0.3)), w_s * 0.5 - tx)
        cx_b = tx + seg_w * 0.5
        bump_top = 0.07 * math.sin(rng_idx * 2.7 + 0.4)
        bump_y = 0.06 * math.cos(rng_idx * 1.9 + 0.8)
        _add_box_to_bm(bm_m, (seg_w + 0.03, d_s + 0.16 + bump_y, 0.44 + abs(bump_top)), (cx_b, -0.02, 3.06 + bump_top * 0.5), 0)
        _add_box_to_bm(bm_m, (seg_w + 0.03, d_s + 0.12 + bump_y * 0.5, 0.36), (cx_b, -0.01, 0.62), 0)
        tx += seg_w
        rng_idx += 1
    for j in range(5):
        tz = 0.76 + j * 0.48
        bump_x = 0.10 * math.sin(j * 2.3 + 0.9)
        bump_y = 0.05 * math.cos(j * 1.7)
        _add_box_to_bm(bm_m, (0.70 + abs(bump_x), d_s + 0.16 + bump_y, 0.56), (-w_s * 0.5 + 0.28 - bump_x * 0.3, -0.02, tz), 0)
        _add_box_to_bm(bm_m, (0.70 + abs(bump_x), d_s + 0.16 + bump_y, 0.56), (w_s * 0.5 - 0.28 + bump_x * 0.3, -0.02, tz), 0)

    # 南面平滑內凹框背景底板 + 細深色陰影邊線（層次更清晰）
    _add_box_to_bm(bm_m, (8.92, 0.05, 1.96), (0.0, -d_s * 0.5 - 0.005, 1.84), 1)
    _add_box_to_bm(bm_m, (8.76, 0.06, 1.82), (0.0, -d_s * 0.5 - 0.015, 1.84), 0)
    _make_mesh_obj("SG_Stone_Monolith", bm_m, ["stone_monument", "stone_base_gray"], col, root)

    # 3. 校名立體金字：「桂林理工大学」（simkai.ttf 轉乾淨網格）
    font_candidates = [
        Path(r"C:\Windows\Fonts\simkai.ttf"),
        Path(r"C:\Windows\Fonts\msyhbd.ttc"),
        Path(r"C:\Windows\Fonts\simhei.ttf"),
    ]
    font_path = next((fp for fp in font_candidates if fp.exists()), None)
    if font_path is None:
        raise FileNotFoundError("找不到可用的中文字型檔（simkai.ttf / msyhbd.ttc / simhei.ttf）。")

    fnt = bpy.data.fonts.load(str(font_path), check_existing=True)
    txt_curve = bpy.data.curves.new(name="_Tmp_PlaqueTextCurve", type="FONT")
    txt_curve.body = "桂林理工大学"
    txt_curve.font = fnt
    txt_curve.size = 1.18
    txt_curve.space_character = 1.12
    txt_curve.align_x = "CENTER"
    txt_curve.align_y = "CENTER"
    txt_curve.extrude = 0.065
    txt_curve.bevel_depth = 0.014
    txt_curve.bevel_resolution = 1

    tmp_obj = bpy.data.objects.new("_Tmp_PlaqueTextObj", txt_curve)
    col.objects.link(tmp_obj)
    tmp_obj.rotation_euler = (math.pi * 0.5, 0.0, 0.0)
    bpy.context.view_layer.update()

    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = tmp_obj.evaluated_get(depsgraph)
    mesh = bpy.data.meshes.new_from_object(eval_obj, preserve_all_data_layers=False, depsgraph=depsgraph)
    mesh.name = "SG_Plaque_Text"

    # 移除臨時 Font 物件與資料塊
    bpy.data.objects.remove(tmp_obj, do_unlink=True)
    bpy.data.curves.remove(txt_curve)

    # 將轉換後的文字網格烘焙至石碑南面凹框表面，面向 -Y 由左至右閱讀
    bm_t = bmesh.new()
    bm_t.from_mesh(mesh)
    bmesh.ops.rotate(bm_t, cent=(0.0, 0.0, 0.0), matrix=Matrix.Rotation(math.pi * 0.5, 3, "X"), verts=bm_t.verts)
    xs = [v.co.x for v in bm_t.verts]
    ys = [v.co.y for v in bm_t.verts]
    zs = [v.co.z for v in bm_t.verts]
    tx_c = (min(xs) + max(xs)) * 0.5
    ty_back = max(ys)  # 靠石碑內側那面
    tz_c = (min(zs) + max(zs)) * 0.5
    panel_front_y = -d_s * 0.5 - 0.04  # 平滑底板前緣
    bmesh.ops.translate(bm_t, verts=bm_t.verts, vec=(-tx_c, panel_front_y - ty_back + 0.01, 1.84 - tz_c))
    bmesh.ops.recalc_face_normals(bm_t, faces=bm_t.faces)
    bm_t.to_mesh(mesh)
    bm_t.free()
    mesh.update()

    txt_obj = bpy.data.objects.new("SG_Plaque_Text", mesh)
    col.objects.link(txt_obj)
    assign_material(txt_obj, "gold_plaque")
    _parent_local(txt_obj, root)


def _build_retractable_gate(
    name: str,
    x0: float,
    x1: float,
    y_pos: float,
    col: bpy.types.Collection,
    root: bpy.types.Object,
    head_side: str = "left",
) -> None:
    """不鏽鋼電動伸縮門（閉合或收折狀態）。"""
    bm = bmesh.new()
    z_base = 0.068
    h = 1.62
    span = x1 - x0
    n_bays = max(4, int(round(span / 0.42)))
    bay_w = span / n_bays
    # 0=metal_stainless, 1=metal_dark_gray, 2=gold_plaque
    _add_box_to_bm(bm, (span, 0.36, 0.14), ((x0 + x1) * 0.5, y_pos, z_base + 0.07), 0)
    _add_box_to_bm(bm, (span, 0.24, 0.10), ((x0 + x1) * 0.5, y_pos, z_base + h - 0.05), 0)

    for i in range(n_bays + 1):
        px = x0 + i * bay_w
        # 雙側豎柱
        _add_box_to_bm(bm, (0.055, 0.055, h), (px, y_pos - 0.16, z_base + h * 0.5), 0)
        _add_box_to_bm(bm, (0.055, 0.055, h), (px, y_pos + 0.16, z_base + h * 0.5), 0)
        if i < n_bays:
            # 交叉斜撐
            diag_l = math.hypot(bay_w, h * 0.72)
            ang = math.atan2(h * 0.72, bay_w)
            mx = px + bay_w * 0.5
            mz = z_base + h * 0.52
            for side_y in (-0.16, 0.16):
                for sgn in (1.0, -1.0):
                    xf = (
                        Matrix.Translation((mx, y_pos + side_y, mz))
                        @ Matrix.Rotation(sgn * ang, 4, "Y")
                        @ Matrix.Diagonal((diag_l, 0.032, 0.036, 1.0))
                    )
                    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=xf)
                    vs = set(ret["verts"])
                    for f in bm.faces:
                        if all(v in vs for v in f.verts):
                            f.material_index = 0

    # 門頭機箱
    hx = x0 + 0.28 if head_side == "left" else x1 - 0.28
    _add_box_to_bm(bm, (0.58, 0.56, h + 0.14), (hx, y_pos, z_base + (h + 0.14) * 0.5), 0)
    _add_box_to_bm(bm, (0.50, 0.58, 0.22), (hx, y_pos, z_base + h - 0.16), 1)
    _add_box_to_bm(bm, (0.42, 0.60, 0.06), (hx, y_pos, z_base + h - 0.16), 2)

    for j in range(5):
        _add_box_to_bm(bm,(.35,.038,.024),(hx,y_pos-.283,z_base+.35+j*.06),1)
    _add_box_to_bm(bm,(.64,.62,.068),(hx,y_pos,z_base+h+.145),1)
    _make_mesh_obj(name, bm, ["metal_stainless", "metal_dark_gray", "gold_plaque"], col, root)


def _build_west_gatehouse(col: bpy.types.Collection, root: bpy.types.Object) -> None:
    """西側門衛群：1 層西翼 + 2 層轉角塔樓 + 車道側單層挑高前廊 + 前花壇。"""
    # 共用材質槽位索引
    mats = [
        "stone_base_gray",     # 0
        "wall_warm_yellow",    # 1
        "wall_white_gray",     # 2
        "terracotta_pillar",   # 3
        "roof_red_tile",       # 4
        "glass_semi_refl",     # 5
        "metal_dark_gray",     # 6
        "shrub_green",         # 7
        "shrub_purple",        # 8
    ]
    bm = bmesh.new()
    z_g = 0.18  # 台階平台面

    # --- A. 西側 1 層翼房 (-27.5 .. -20.0, Y: -1.5 .. +5.7) ---
    wx0, wx1, wy0, wy1 = -27.5, -20.0, -1.5, 5.7
    wcx, wcy = (wx0 + wx1) * 0.5, (wy0 + wy1) * 0.5
    ww, wd = wx1 - wx0, wy1 - wy0
    _add_box_to_bm(bm, (ww + 0.08, wd + 0.08, 0.88), (wcx, wcy, z_g + 0.44), 0)
    _add_box_to_bm(bm, (ww, wd, 2.95), (wcx, wcy, z_g + 0.88 + 1.475), 1)
    # 轉角與中間壁柱
    for px in (-27.35, -23.75, -20.15):
        _add_pilaster(bm, px, wy0 - 0.06, 0.46, 0.24, z_g + 0.88, z_g + 3.83, 0, 3, 2)
        _add_pilaster(bm, px, wy1 + 0.06, 0.46, 0.24, z_g + 0.88, z_g + 3.83, 0, 3, 2)
    # 窗戶（南 2、北 2、西 1）
    for cx_win in (-25.55, -21.95):
        _add_window_on_y(bm, cx_win, wy0, -1, z_g + 1.15, 1.55, 2.05, 2, 5)
        _add_window_on_y(bm, cx_win, wy1, +1, z_g + 1.15, 1.55, 2.05, 2, 5)
    _add_window_on_x(bm, wx0, wcy, -1, z_g + 1.15, 1.80, 2.05, 2, 5)
    _add_stepped_cornice(bm, wx0, wx1, wy0, wy1, z_g + 3.83, height=0.50, overhang=0.50, mat_index=2)
    _add_hip_roof_to_bm(bm, wx0, wx1, wy0, wy1, z_g + 4.33, ridge_h=1.08, overhang=0.62, mat_index=4, ridge_mat_index=4)

    # --- B. 西側 2 層角樓 (-20.0 .. -15.0, Y: -1.8 .. +5.8) ---
    tx0, tx1, ty0, ty1 = -20.0, -15.0, -1.8, 5.8
    tcx, tcy = (tx0 + tx1) * 0.5, (ty0 + ty1) * 0.5
    tw, td = tx1 - tx0, ty1 - ty0
    _add_box_to_bm(bm, (tw + 0.12, td + 0.12, 0.96), (tcx, tcy, z_g + 0.48), 0)
    # 一層黃牆 + 磚紅角柱 + 南/北/東窗
    _add_box_to_bm(bm, (tw, td, 3.00), (tcx, tcy, z_g + 0.96 + 1.50), 1)
    for px in (tx0 + 0.18, tx1 - 0.18):
        for py in (ty0 - 0.06, ty1 + 0.06):
            _add_pilaster(bm, px, py, 0.52, 0.28, z_g + 0.96, z_g + 3.96, 0, 3, 2)
    _add_window_on_y(bm, tcx, ty0, -1, z_g + 1.15, 1.95, 2.20, 2, 5)
    _add_window_on_y(bm, tcx, ty1, +1, z_g + 1.15, 1.95, 2.20, 2, 5)
    _add_window_on_x(bm, tx1, tcy, +1, z_g + 1.15, 1.95, 2.20, 2, 5)
    # 一二層腰線
    _add_stepped_cornice(bm, tx0, tx1, ty0, ty1, z_g + 3.96, height=0.34, overhang=0.30, mat_index=2)
    # 二層白牆量體（Z: 4.48 .. 6.54），上方退縮形成真實可見的閣樓陰影凹帶＋四角短柱（還原 s_3623718/pano_b.jpg）
    z2 = z_g + 4.30
    _add_box_to_bm(bm, (tw, td, 2.06), (tcx, tcy, z2 + 1.03), 2)
    for px in (tx0 + 0.20, tx1 - 0.20):
        _add_box_to_bm(bm, (0.50, 0.24, 2.66), (px, ty0 - 0.06, z2 + 1.33), 2)
        _add_box_to_bm(bm, (0.50, 0.24, 2.66), (px, ty1 + 0.06, z2 + 1.33), 2)
    # 東西側短柱補齊四角圍合
    for py in (ty0 + 0.20, ty1 - 0.20):
        _add_box_to_bm(bm, (0.24, 0.50, 2.66), (tx0 - 0.04, py, z2 + 1.33), 2)
        _add_box_to_bm(bm, (0.24, 0.50, 2.66), (tx1 + 0.04, py, z2 + 1.33), 2)
    # 二層南/北面經典方形裝飾線框（微深灰內襯＋立體白線框）
    for fy_wall, sgn in ((ty0 - 0.06, -1), (ty1 + 0.06, +1)):
        fw, fh = 2.15, 1.32
        fcz = z2 + 1.06
        _add_box_to_bm(bm, (fw - 0.16, 0.04, fh - 0.16), (tcx, fy_wall + sgn * 0.03, fcz), 0)
        _add_box_to_bm(bm, (fw, 0.14, 0.12), (tcx, fy_wall + sgn * 0.04, fcz + fh * 0.5), 2)
        _add_box_to_bm(bm, (fw, 0.14, 0.12), (tcx, fy_wall + sgn * 0.04, fcz - fh * 0.5), 2)
        _add_box_to_bm(bm, (0.12, 0.14, fh), (tcx - fw * 0.5, fy_wall + sgn * 0.04, fcz), 2)
        _add_box_to_bm(bm, (0.12, 0.14, fh), (tcx + fw * 0.5, fy_wall + sgn * 0.04, fcz), 2)
    # 二層頂部真實退縮暗影凹帶（Z: z2+2.06 .. z2+2.58）
    _add_box_to_bm(bm, (tw - 0.56, td - 0.56, 0.54), (tcx, tcy, z2 + 2.33), 6)
    _add_stepped_cornice(bm, tx0, tx1, ty0, ty1, z2 + 2.58, height=0.52, overhang=0.55, mat_index=2)
    _add_hip_roof_to_bm(bm, tx0, tx1, ty0, ty1, z2 + 3.10, ridge_h=1.18, overhang=0.68, mat_index=4, ridge_mat_index=4)

    # --- C. 西側車道旁前廊 (-15.0 .. -12.6, Y: -1.2 .. +5.2) ---
    px0, px1, py0, py1 = -15.0, -12.6, -1.2, 5.2
    _add_pilaster(bm, -12.95, py0 + 0.36, 0.62, 0.62, z_g + 0.90, z_g + 3.88, 0, 3, 2)
    _add_pilaster(bm, -12.95, py1 - 0.36, 0.62, 0.62, z_g + 0.90, z_g + 3.88, 0, 3, 2)
    # 頂梁與前廊低護欄
    _add_box_to_bm(bm, (px1 - px0 + 0.25, py1 - py0 + 0.20, 0.36), ((px0 + px1) * 0.5, (py0 + py1) * 0.5, z_g + 3.86), 2)
    _add_box_to_bm(bm, (2.1, 0.08, 0.08), (-13.95, py0 + 0.36, z_g + 0.95), 6)
    for rx in (-14.6, -14.1, -13.6, -13.2):
        _add_box_to_bm(bm, (0.05, 0.05, 0.95), (rx, py0 + 0.36, z_g + 0.48), 6)
    _add_stepped_cornice(bm, px0, px1, py0, py1, z_g + 4.00, height=0.48, overhang=0.45, mat_index=2)
    _add_hip_roof_to_bm(bm, px0, px1, py0, py1, z_g + 4.48, ridge_h=0.68, overhang=0.56, mat_index=4, ridge_mat_index=4)

    # --- D. 西前橢圓花壇 ---
    _add_oval_planter(bm, -17.5, -3.7, 2.25, 1.08, 0.068, 0.28, 2, 7, 8)

    _make_mesh_obj("SG_West_Complex", bm, mats, col, root)


def _build_east_guardhouse_and_wing(col: bpy.types.Collection, root: bpy.types.Object) -> None:
    """東側門衛群：挑高柱廊前廊 + 4 開間門衛室 + 柱式圍牆 + 東延伸 1 層翼房 + 花壇牌示。"""
    mats = [
        "stone_base_gray",     # 0
        "wall_warm_yellow",    # 1
        "wall_white_gray",     # 2
        "terracotta_pillar",   # 3
        "roof_red_tile",       # 4
        "glass_semi_refl",     # 5
        "metal_dark_gray",     # 6
        "shrub_green",         # 7
        "shrub_purple",        # 8
        "sign_blue",           # 9
    ]
    bm = bmesh.new()
    z_g = 0.18

    # --- A. 東側挑高柱廊前廊 (+12.6 .. +15.8, Y: -1.6 .. +5.6) ---
    px0, px1, py0, py1 = 12.6, 15.8, -1.6, 5.6
    _add_pilaster(bm, 13.05, py0 + 0.42, 0.68, 0.68, z_g + 0.94, z_g + 4.10, 0, 3, 2)
    _add_pilaster(bm, 13.05, py1 - 0.42, 0.68, 0.68, z_g + 0.94, z_g + 4.10, 0, 3, 2)
    _add_box_to_bm(bm, (px1 - px0 + 0.30, py1 - py0 + 0.24, 0.42), ((px0 + px1) * 0.5, (py0 + py1) * 0.5, z_g + 4.02), 2)
    # 南側低金屬護欄
    _add_box_to_bm(bm, (2.6, 0.08, 0.08), (14.45, py0 + 0.42, z_g + 0.98), 6)
    for rx in (13.45, 13.95, 14.45, 14.95, 15.45):
        _add_box_to_bm(bm, (0.05, 0.05, 0.98), (rx, py0 + 0.42, z_g + 0.49), 6)
    # 「校園警務」黑框吊牌箱（掛於南前柱）
    _add_box_to_bm(bm, (0.62, 0.14, 0.44), (13.58, py0 + 0.42, z_g + 2.48), 6)
    _add_box_to_bm(bm, (0.50, 0.16, 0.30), (13.58, py0 + 0.42, z_g + 2.48), 2)
    # 挑高簷口與屋頂
    _add_stepped_cornice(bm, px0, px1, py0, py1, z_g + 4.18, height=0.56, overhang=0.55, mat_index=2)
    _add_hip_roof_to_bm(bm, px0, px1, py0, py1, z_g + 4.74, ridge_h=0.88, overhang=0.68, mat_index=4, ridge_mat_index=4)

    # --- B. 東側 1 層 4 開間門衛室 (+15.8 .. +25.2, Y: -1.6 .. +5.6) ---
    gx0, gx1, gy0, gy1 = 15.8, 25.2, -1.6, 5.6
    gcx, gcy = (gx0 + gx1) * 0.5, (gy0 + gy1) * 0.5
    gw, gd = gx1 - gx0, gy1 - gy0
    _add_box_to_bm(bm, (gw + 0.10, gd + 0.10, 0.96), (gcx, gcy, z_g + 0.48), 0)
    _add_box_to_bm(bm, (gw, gd, 3.06), (gcx, gcy, z_g + 0.96 + 1.53), 1)
    # 5 根壁柱（4 開間）
    bay_w = gw / 4.0
    for i in range(5):
        px = gx0 + i * bay_w
        if i == 0:
            px += 0.16
        elif i == 4:
            px -= 0.16
        _add_pilaster(bm, px, gy0 - 0.06, 0.46, 0.24, z_g + 0.96, z_g + 4.02, 0, 3, 2)
        _add_pilaster(bm, px, gy1 + 0.06, 0.46, 0.24, z_g + 0.96, z_g + 4.02, 0, 3, 2)
    # 4 扇高身白框窗（南/北）+ 西側入口門窗
    for i in range(4):
        cx_w = gx0 + (i + 0.5) * bay_w
        _add_window_on_y(bm, cx_w, gy0, -1, z_g + 1.12, 1.48, 2.28, 2, 5)
        _add_window_on_y(bm, cx_w, gy1, +1, z_g + 1.12, 1.48, 2.28, 2, 5)
    _add_window_on_x(bm, gx0, gcy - 1.2, -1, z_g + 0.96, 1.10, 2.40, 2, 5)
    _add_window_on_x(bm, gx0, gcy + 1.2, -1, z_g + 1.12, 1.45, 2.20, 2, 5)
    _add_stepped_cornice(bm, gx0, gx1, gy0, gy1, z_g + 4.02, height=0.50, overhang=0.52, mat_index=2)
    _add_hip_roof_to_bm(bm, gx0, gx1, gy0, gy1, z_g + 4.52, ridge_h=0.98, overhang=0.64, mat_index=4, ridge_mat_index=4)

    for y in (-1.18,5.18):
        for z,w,h,k in [(1.13,.76,.09,0),(3.52,.94,.12,2),(3.94,.69,.68,2)]:
            _add_box_to_bm(bm,(w,w,h),(13.05,y,z),k)
        _add_box_to_bm(bm,(.89,.89,.12),(13.05,y,1.09),0)
    for i in range(4):
        _add_box_to_bm(bm,(1.48,.06,.058),(15.8+(i+.5)*bay_w,-1.71,3.04),2)
    for i in range(12):
        _add_box_to_bm(bm,(.028,.028,.92),(13.51+i*.18,-1.18,.67),6)
    for i in range(28):
        a=i*math.tau/28
        _add_box_to_bm(bm,(.61,.54,.4+.045*(i%3)),(19.8+2.34*math.cos(a),-3.65+.84*math.sin(a),.39),7)
    for i in range(56):
        a=i*math.tau/56
        _add_box_to_bm(bm,(.09,.09,.28),(19.8+2.75*math.cos(a),-3.65+1.12*math.sin(a),.18),2)
    for i in range(58):
        _add_box_to_bm(bm,(.115,.24,.075),(15.25+i*.184,-2.16,4.74),4)
    # --- C. 東前橢圓花壇與藍色「來訪登記」立牌 ---
    _add_oval_planter(bm, 19.8, -3.65, 2.75, 1.12, 0.068, 0.28, 2, 7, 8)
    # 藍色 A 型登記立牌（置於花壇東端旁，貼地 Z=0.04）
    sx, sy = 23.0, -3.65
    _add_box_to_bm(bm, (0.92, 0.08, 1.28), (sx, sy - 0.16, 0.68), 6)
    _add_box_to_bm(bm, (0.82, 0.10, 1.14), (sx, sy - 0.16, 0.72), 9)
    _add_box_to_bm(bm, (0.92, 0.08, 1.28), (sx, sy + 0.16, 0.68), 6)

    # --- D. 東側柱式鐵藝圍牆 (+25.2 .. +29.5, Y: +0.5) ---
    fx0, fx1, fy = 25.2, 29.5, 0.5
    _add_box_to_bm(bm, (fx1 - fx0, 0.42, 0.76), ((fx0 + fx1) * 0.5, fy, z_g + 0.38), 0)
    for px in (25.55, 27.35, 29.15):
        _add_pilaster(bm, px, fy, 0.52, 0.52, z_g + 0.76, z_g + 2.38, 0, 3, 2)
    # 鐵藝格柵
    for seg_x0, seg_x1 in ((25.85, 27.05), (27.65, 28.85)):
        _add_box_to_bm(bm, (seg_x1 - seg_x0, 0.08, 0.08), ((seg_x0 + seg_x1) * 0.5, fy, z_g + 2.15), 6)
        _add_box_to_bm(bm, (seg_x1 - seg_x0, 0.08, 0.08), ((seg_x0 + seg_x1) * 0.5, fy, z_g + 0.90), 6)
        nb = 7
        for k in range(nb):
            bx = seg_x0 + (k + 0.5) * (seg_x1 - seg_x0) / nb
            _add_box_to_bm(bm, (0.045, 0.045, 1.25), (bx, fy, z_g + 1.52), 6)

    # --- E. 東側 1 層延伸附屬翼房 (+29.5 .. +47.5, Y: -0.8 .. +5.8, 長 18.0 m) ---
    ex0, ex1, ey0, ey1 = 29.5, 47.5, -0.8, 5.8
    ecx, ecy = (ex0 + ex1) * 0.5, (ey0 + ey1) * 0.5
    ew, ed = ex1 - ex0, ey1 - ey0
    _add_box_to_bm(bm, (ew + 0.10, ed + 0.10, 0.88), (ecx, ecy, z_g + 0.44), 0)
    _add_box_to_bm(bm, (ew, ed, 2.86), (ecx, ecy, z_g + 0.88 + 1.43), 1)
    ebay = ew / 5.0
    for i in range(6):
        px = ex0 + i * ebay
        if i == 0:
            px += 0.16
        elif i == 5:
            px -= 0.16
        _add_pilaster(bm, px, ey0 - 0.06, 0.44, 0.22, z_g + 0.88, z_g + 3.74, 0, 3, 2)
        _add_pilaster(bm, px, ey1 + 0.06, 0.44, 0.22, z_g + 0.88, z_g + 3.74, 0, 3, 2)
    for i in range(5):
        cx_e = ex0 + (i + 0.5) * ebay
        _add_window_on_y(bm, cx_e, ey0, -1, z_g + 1.10, 1.65, 2.02, 2, 5)
        _add_window_on_y(bm, cx_e, ey1, +1, z_g + 1.10, 1.65, 2.02, 2, 5)
    _add_window_on_x(bm, ex1, ecy, +1, z_g + 1.10, 1.85, 2.02, 2, 5)
    _add_stepped_cornice(bm, ex0, ex1, ey0, ey1, z_g + 3.74, height=0.48, overhang=0.48, mat_index=2)
    _add_hip_roof_to_bm(bm, ex0, ex1, ey0, ey1, z_g + 4.22, ridge_h=1.02, overhang=0.60, mat_index=4, ridge_mat_index=4)

    _make_mesh_obj("SG_East_Complex", bm, mats, col, root)


def _build_lampposts(col: bpy.types.Collection, root: bpy.types.Object) -> None:
    """門前雙頭細長校園路燈。"""
    bm = bmesh.new()
    # 0=metal_dark_gray, 1=wall_white_gray, 2=gold_plaque
    positions = [(-24.0, -5.8), (27.2, -5.8), (-13.5, 8.2), (13.5, 8.2)]
    for lx, ly in positions:
        _add_box_to_bm(bm, (0.42, 0.42, 0.50), (lx, ly, 0.29), 0)
        m_pole = Matrix.Translation((lx, ly, 4.35))
        ret = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=12, radius1=0.11, radius2=0.065, depth=7.8, matrix=m_pole
        )
        vs = set(ret["verts"])
        for f in bm.faces:
            if all(v in vs for v in f.verts):
                f.material_index = 1
        # 橫臂與雙燈頭
        _add_box_to_bm(bm, (1.10, 0.08, 0.08), (lx, ly, 8.25), 0)
        _add_box_to_bm(bm, (0.28, 0.22, 0.14), (lx - 0.50, ly, 8.30), 2)
        _add_box_to_bm(bm, (0.28, 0.22, 0.14), (lx + 0.50, ly, 8.30), 2)
    _make_mesh_obj("SG_Lampposts", bm, ["metal_dark_gray", "wall_white_gray", "gold_plaque"], col, root)


# ---------------------------------------------------------------------------
# 主入口
# ---------------------------------------------------------------------------

def build_south_gate() -> dict:
    """冪等建立南門（B01_SouthGate）樣板地標。"""
    ensure_metric_units()
    init_all_materials(force_update=True)

    col = reset_collection(COLLECTION_NAME)
    root = bpy.data.objects.new(ROOT_NAME, None)
    root.empty_display_type = "ARROWS"
    root.empty_display_size = 4.0
    root.location = Vector((ANCHOR_XY[0], ANCHOR_XY[1], 0.0))
    root.rotation_euler = (0.0, 0.0, math.radians(ROTATION_Z_DEG))
    col.objects.link(root)

    _build_apron_and_markings(col, root)
    _build_central_monument(col, root)
    _build_retractable_gate("SG_Gate_West", -12.5, -5.7, 0.5, col, root, head_side="left")
    _build_retractable_gate("SG_Gate_East", 10.2, 12.5, 0.5, col, root, head_side="right")
    _build_west_gatehouse(col, root)
    _build_east_guardhouse_and_wing(col, root)
    _build_lampposts(col, root)

    bpy.context.view_layer.update()
    return {
        "collection": COLLECTION_NAME,
        "root": ROOT_NAME,
        "anchor_xy": ANCHOR_XY,
        "rotation_z_deg": ROTATION_Z_DEG,
        "object_count": len(col.objects),
        "objects": [o.name for o in col.objects],
    }


if __name__ == "__main__":
    info = build_south_gate()
    print("[b01_south_gate] built:", info)
