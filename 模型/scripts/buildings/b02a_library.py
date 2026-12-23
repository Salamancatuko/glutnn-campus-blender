"""B02a_Library（圖書館）720yun 實景級高精度重建腳本。

嚴格保留 `開發文檔/footprints.json` v2.0 座標 `(154.0, -23.5)`、`base_z=2.60`、`skirt_depth=3.0` 與多翼外包絡，
完全依 `開發文檔/spec_refine_B02a_Library.md` 與 8 張放大裁切 720yun 原圖重塑：
- 7 層階梯跌落體量（2 層藍灰毛石基座 + 4 層米白紅磚豎窗列 + 退縮頂層半圓拱窗閣樓；東南/西南角塔低 1 層）
- 北向（+Y）正門灰石大門廊＋「圖 書 館」銀色立體字＋紅瓦披簷＋兩側 3 連灰石拱廊＋4 級花崗岩大台階與無障礙坡道
- 北向中央外凸半圓弧形玻璃中庭立面（3 層通高豎窗＋紅磚裙板＋弧形齒飾挑簷）
- 南向（-Y）中央 5 開間深凹走廊陽台（磚紅欄板）＋頂層 6 連半圓拱＋純白古典三角形山牆與圓形牛眼窗
- 圍合式多段鮮紅瓦雙重簷口屋頂（齒飾托架＋紅瓦裙簷＋白泛水條）＋中央淺灰平頂天窗井
- 東西兩側 2 層灰石大拱＋米白雙拱連廊橋（連接 B02b_Admin）與東側外露花崗岩大台階
"""

from __future__ import annotations

import json
import math
from typing import Any

import bpy
from mathutils import Vector

from common import DOCS_DIR
from common.arch_primitives import (
    add_dentil_cornice,
    add_double_eave_hip_roof,
    add_extruded_poly_face,
    add_open_arch_wall,
    add_ribbon_window_column,
    add_true_arched_window,
    place_wall_box,
)
from common.building_kit import BuildingBM, hide_preview_objects
from common.materials import get_material, init_all_materials
from common.mesh_utils import ensure_metric_units, get_or_create_collection, remove_collection_tree

BUILDING_ID = "B02a_Library"
PARENT_COLLECTION = "Zone_B_AdminLib"

MAT_WALL = "wall_ivory_white"
MAT_CREAM = "wall_cream"
MAT_STONE = "stone_ashlar_cool"
MAT_SKIRT = "stone_base_gray"
MAT_SPANDREL = "spandrel_terracotta"
MAT_ROOF = "roof_crimson_tile"
MAT_ROOF_FLAT = "roof_flat_gray"
MAT_GLASS = "glass_arch_dark"
MAT_MULLION = "mullion_charcoal"
MAT_RECESS = "window_dark_recess"
MAT_PLAZA = "concrete_plaza"
MAT_PLAZA_BRICK = "plaza_red_brick"
MAT_METAL = "metal_stainless"
MAT_SHRUB = "shrub_green"
MAT_LED = "sign_led_red"


def _load_footprint() -> dict[str, Any]:
    data = json.loads((DOCS_DIR / "footprints.json").read_text(encoding="utf-8"))
    for b in data.get("buildings", []):
        if b.get("id") == BUILDING_ID:
            return b
    raise KeyError(f"footprints.json 找不到 {BUILDING_ID}")


def _add_stone_windows(
    bbm: BuildingBM,
    w: float,
    d: float,
    side: str,
    u_positions: list[float],
    win_w: float,
    z_bands: list[tuple[float, float]],
) -> None:
    """於 1F~2F 灰毛石基座立面添加暗色深凹窗格與細石材窗框。"""
    is_y = side in ("-Y", "+Y")
    wc = (-d * 0.5) if side == "-Y" else ((d * 0.5) if side == "+Y" else ((-w * 0.5) if side == "-X" else w * 0.5))
    sgn = -1.0 if side in ("-Y", "-X") else 1.0
    for u in u_positions:
        for z0, z1 in z_bands:
            zm = (z0 + z1) * 0.5
            zh = z1 - z0
            place_wall_box(bbm, is_y, wc, sgn, u, 0.04, zm, win_w, 0.06, zh, MAT_GLASS)
            place_wall_box(bbm, is_y, wc, sgn, u, 0.08, zm, 0.06, 0.06, zh, MAT_MULLION)
            place_wall_box(bbm, is_y, wc, sgn, u, 0.08, zm, win_w, 0.06, 0.06, MAT_MULLION)
            place_wall_box(bbm, is_y, wc, sgn, u, 0.09, z0 - 0.05, win_w + 0.18, 0.14, 0.10, MAT_CREAM)


def _add_north_curved_rotunda(
    bbm: BuildingBM,
    y_chord: float,
    rx: float,
    ry: float,
    z_bot: float,
    z_top: float,
    segs: int = 16,
) -> None:
    """建立北向（+Y）中央外凸半圓弧形玻璃中庭立面（s_3623720/pano_r.jpg 核心地標）。"""
    mi_wall = bbm.mat_idx(MAT_WALL)
    mi_sp = bbm.mat_idx(MAT_SPANDREL)
    mi_gl = bbm.mat_idx(MAT_GLASS)
    mi_mul = bbm.mat_idx(MAT_MULLION)
    mi_roof = bbm.mat_idx(MAT_ROOF)

    # 1. 半橢圓弧形米白主體牆殼（z_bot .. z_top）
    bot_v = []
    top_v = []
    for k in range(segs + 1):
        ang = math.pi * (k / segs)  # 0 (+X) -> pi (-X), sin >= 0 (+Y 外凸)
        x = rx * math.cos(ang)
        y = y_chord + ry * math.sin(ang)
        bot_v.append(bbm._new_vert((x, y, z_bot)))
        top_v.append(bbm._new_vert((x, y, z_top)))
    # 內側弦點封閉
    c_bot_l = bbm._new_vert((-rx, y_chord - 0.8, z_bot))
    c_bot_r = bbm._new_vert((rx, y_chord - 0.8, z_bot))
    c_top_l = bbm._new_vert((-rx, y_chord - 0.8, z_top))
    c_top_r = bbm._new_vert((rx, y_chord - 0.8, z_top))

    for k in range(segs):
        bbm._make_face((bot_v[k], bot_v[k + 1], top_v[k + 1], top_v[k]), mi_wall)
    bbm._make_face(top_v + [c_top_l, c_top_r], mi_wall)
    bbm._make_face(list(reversed(bot_v)) + [c_bot_r, c_bot_l], mi_wall)

    # 2. 弧面 5 條高大豎向窗列 + 暖紅磚層間裙板（對應 ref_crop_05：門廊上方可見 2 大層高窗＋頂部完整米白弧形簷帶）
    n_bays = 5
    z_tiers = [(8.4, 15.2), (15.2, 22.2)]
    for bi in range(n_bays):
        ang_c = math.pi * ((bi + 0.5) / n_bays)
        cx = (rx + 0.06) * math.cos(ang_c)
        cy = y_chord + (ry + 0.06) * math.sin(ang_c)
        nx = math.cos(ang_c) / max(0.1, rx)
        ny = math.sin(ang_c) / max(0.1, ry)
        nl = math.hypot(nx, ny)
        nx, ny = nx / nl, ny / nl
        rot_z = math.degrees(math.atan2(ny, nx)) - 90.0
        win_w = 2.05
        for ti, (zt0, zt1) in enumerate(z_tiers):
            th = zt1 - zt0
            # 紅磚層間裙板（高大窗間厚磚帶）
            bbm.box(
                (win_w + 0.20, 0.16, 1.25),
                (cx + nx * 0.06, cy + ny * 0.06, zt0 + 0.62),
                MAT_SPANDREL,
                rot_z_deg=rot_z,
            )
            # 深色反光落地長窗（4 格高 × 2 格寬）
            gl_h = th - 1.35
            z_gm = zt0 + 1.28 + gl_h * 0.5
            bbm.box(
                (win_w, 0.12, gl_h),
                (cx + nx * 0.04, cy + ny * 0.04, z_gm),
                MAT_GLASS,
                rot_z_deg=rot_z,
            )
            # 窗框外邊與暗灰中梃格柵
            for sx_m in (-win_w * 0.5, 0.0, win_w * 0.5):
                bbm.box((0.06, 0.16, gl_h), (cx + nx * 0.08 - ny * sx_m, cy + ny * 0.08 + nx * sx_m, z_gm), MAT_MULLION, rot_z_deg=rot_z)
            for q in (0.0, 0.25, 0.50, 0.75, 1.0):
                bbm.box(
                    (win_w, 0.16, 0.06),
                    (cx + nx * 0.08, cy + ny * 0.08, z_gm - gl_h * 0.5 + gl_h * q),
                    MAT_MULLION,
                    rot_z_deg=rot_z,
                )

    # 3. 弧形頂部雙重白色挑簷線腳與紅瓦弧形屋簷＋3 座小拱形裝飾老虎窗冠
    for z_band, dr, bh, mk in (
        (z_top - 0.95, 0.24, 0.24, MAT_WALL),
        (z_top - 0.10, 0.52, 0.34, MAT_WALL),
        (z_top + 0.24, 0.85, 0.26, MAT_ROOF),
    ):
        b0, b1 = [], []
        for k in range(segs + 1):
            ang = math.pi * (k / segs)
            b0.append(bbm._new_vert(((rx + dr) * math.cos(ang), y_chord + (ry + dr) * math.sin(ang), z_band)))
            b1.append(bbm._new_vert(((rx + dr) * math.cos(ang), y_chord + (ry + dr) * math.sin(ang), z_band + bh)))
        m_i = bbm.mat_idx(mk)
        for k in range(segs):
            bbm._make_face((b0[k], b0[k + 1], b1[k + 1], b1[k]), m_i)
        bbm._make_face(b1 + [bbm._new_vert((-rx, y_chord, z_band + bh)), bbm._new_vert((rx, y_chord, z_band + bh))], m_i)
        bbm._make_face(list(reversed(b0)) + [bbm._new_vert((rx, y_chord, z_band)), bbm._new_vert((-rx, y_chord, z_band))], m_i)

    # 弧形圓錐紅瓦頂（收斂至後方主坡）
    z_r0 = z_top + 0.48
    z_r1 = z_top + 3.05
    apex = bbm._new_vert((0.0, y_chord - 2.0, z_r1))
    ring_r = [
        bbm._new_vert(((rx + 0.82) * math.cos(math.pi * k / segs), y_chord + (ry + 0.82) * math.sin(math.pi * k / segs), z_r0))
        for k in range(segs + 1)
    ]
    for k in range(segs):
        bbm._make_face((ring_r[k], ring_r[k + 1], apex), mi_roof)

    # 弧簷上方小拱冠裝飾（呼應 s_3623720/pano_r.jpg 頂緣小圓弧老虎窗冠）
    for ang_deg in (42.0, 90.0, 138.0):
        ang = math.radians(ang_deg)
        px = (rx + 0.30) * math.cos(ang)
        py = y_chord + (ry + 0.30) * math.sin(ang)
        rot_z = ang_deg - 90.0
        bbm.box((1.9, 0.55, 0.90), (px, py, z_top + 0.72), MAT_WALL, rot_z_deg=rot_z)
        bbm.box((2.15, 0.65, 0.22), (px, py, z_top + 1.22), MAT_ROOF, rot_z_deg=rot_z)


def _add_south_pediment_facade(
    bbm: BuildingBM,
    y_wall: float,
    z_stone_top: float,
    z_l6_top: float,
    z_l7_top: float,
    z_ridge: float,
) -> None:
    """建立南向（-Y）中央 5 開間深凹走廊陽台（5 層紅磚欄板）＋頂層 6 拱＋流暢純白古典三角形山牆與圓形牛眼窗。"""
    bay_edges = [-17.2, -10.6, -3.53, 3.53, 10.6, 17.2]
    # 實景 ref_crop_02：南面底層石拱上方共有 5 道紅磚橫條欄板（z=4.2..21.4 共 5 層凹廊，每層 3.44m）
    z_arch_top = 4.20
    balcony_floors = [(4.20 + k * 3.44, 4.20 + (k + 1) * 3.44) for k in range(5)]

    # 1. 南面底部灰毛石大跨半圓拱基座（z=0..4.20m，深凹 1.6m）
    add_open_arch_wall(
        bbm,
        u_start=-17.4,
        u_end=17.4,
        z0=0.0,
        z1=z_arch_top,
        wall_y_or_x=y_wall - 0.35,
        thickness=0.90,
        is_y_wall=True,
        arch_spans=[
            (-13.9, 4.8, 1.55),
            (-7.05, 5.0, 1.55),
            (0.0, 5.0, 1.55),
            (7.05, 5.0, 1.55),
            (13.9, 4.8, 1.55),
        ],
        wall_mat=MAT_STONE,
        trim_mat=MAT_WALL,
        segs=10,
    )
    bbm.box((34.2, 0.35, z_arch_top), (0.0, y_wall + 1.35, z_arch_top * 0.5), MAT_RECESS)
    bbm.box((35.2, 1.4, 0.24), (0.0, y_wall - 0.15, z_arch_top + 0.12), MAT_WALL)

    # 2. 6 根貫通米白大壁柱（流暢上連三角形山牆，無橫斷重線腳）
    for idx, x_p in enumerate(bay_edges):
        is_center = idx in (1, 2, 3, 4)
        y_front = y_wall - (1.05 if is_center else 0.45)
        pier_d = 2.40 if is_center else 1.80
        pier_w = 1.25 if idx in (1, 4) else 0.96
        z_p_top = z_l7_top if is_center else z_l6_top + 1.25
        bbm.box((pier_w, pier_d, z_p_top - z_arch_top), (x_p, y_front + pier_d * 0.5, (z_arch_top + z_p_top) * 0.5), MAT_WALL)

    # 3. 五層深凹陽台（ref_crop_02 精確 5 條紅磚欄板橫帶＋暗灰金屬護欄＋退縮落地窗）
    for bi in range(5):
        x0, x1 = bay_edges[bi], bay_edges[bi + 1]
        xc = (x0 + x1) * 0.5
        bw = (x1 - x0) - 0.96
        is_center = bi in (1, 2, 3)
        y_face = y_wall - (0.95 if is_center else 0.38)
        y_back = y_wall + 1.45

        bbm.box((bw + 0.2, 0.25, z_l7_top - z_arch_top), (xc, y_back, (z_arch_top + z_l7_top) * 0.5), MAT_RECESS)

        for zf0, zf1 in balcony_floors:
            bbm.box((bw + 0.2, (y_back - y_face) + 0.3, 0.22), (xc, (y_face + y_back) * 0.5, zf0 + 0.11), MAT_WALL)
            bbm.box((bw + 0.08, 0.26, 0.96), (xc, y_face + 0.14, zf0 + 0.58), MAT_SPANDREL)
            bbm.box((bw + 0.14, 0.30, 0.09), (xc, y_face + 0.14, zf0 + 0.08), MAT_WALL)
            bbm.box((bw + 0.14, 0.30, 0.08), (xc, y_face + 0.14, zf0 + 1.09), MAT_WALL)
            # 暗灰金屬安全護欄
            bbm.box((bw, 0.06, 0.06), (xc, y_face + 0.18, zf0 + 1.48), MAT_MULLION)
            for rx_k in range(5):
                rx_u = xc - bw * 0.42 + bw * 0.84 * (rx_k / 4.0)
                bbm.box((0.04, 0.04, 0.38), (rx_u, y_face + 0.18, zf0 + 1.29), MAT_MULLION)
            bbm.box((bw * 0.82, 0.08, 2.25), (xc, y_back - 0.16, zf0 + 1.38), MAT_GLASS)

        # L7 頂層處理
        bbm.box((bw + 0.2, (y_back - y_face) + 0.3, 0.26), (xc, (y_face + y_back) * 0.5, z_l6_top + 0.13), MAT_WALL)
        if is_center:
            arch_clear = (bw - 0.62) * 0.5
            u_l = xc - bw * 0.25
            u_r = xc + bw * 0.25
            # 前表面精確與山牆 y_ped_front = y_wall - 1.05 齊平（消除橫切陰影縫！）
            add_open_arch_wall(
                bbm,
                u_start=x0 + 0.42,
                u_end=x1 - 0.42,
                z0=z_l6_top + 0.22,
                z1=z_l7_top,
                wall_y_or_x=y_wall - 0.80,
                thickness=0.50,
                is_y_wall=True,
                arch_spans=[
                    (u_l, arch_clear, z_l7_top - 1.35),
                    (u_r, arch_clear, z_l7_top - 1.35),
                ],
                wall_mat=MAT_WALL,
                trim_mat=MAT_CREAM,
                segs=10,
            )
            bbm.box((bw, 0.07, 0.90), (xc, y_face + 0.24, z_l6_top + 0.67), MAT_MULLION)
            bbm.box((bw * 0.84, 0.08, 2.55), (xc, y_back - 0.16, z_l6_top + 1.50), MAT_GLASS)
        else:
            bbm.box((bw, 0.06, 0.06), (xc, y_face + 0.18, z_l6_top + 1.15), MAT_MULLION)
            for rx_k in range(6):
                rx_u = xc - bw * 0.44 + bw * 0.88 * (rx_k / 5.0)
                bbm.box((0.04, 0.04, 0.95), (rx_u, y_face + 0.18, z_l6_top + 0.68), MAT_MULLION)
            add_open_arch_wall(
                bbm,
                u_start=x0 + 0.42,
                u_end=x1 - 0.42,
                z0=z_l6_top + 0.22,
                z1=z_l7_top,
                wall_y_or_x=y_back - 0.55,
                thickness=0.50,
                is_y_wall=True,
                arch_spans=[(xc, bw * 0.72, z_l6_top + 1.15)],
                wall_mat=MAT_WALL,
                trim_mat=MAT_CREAM,
                segs=12,
            )

    # 4. 中央 3 開間頂部：平順無橫切線腳之純白古典三角形山牆（Pediment Gable）＋圓形牛眼窗＋緩坡紅瓦頂
    ped_w = 22.46
    ped_hw = ped_w * 0.5
    y_ped_front = y_wall - 1.05
    y_ped_back = y_wall + 8.0
    z_ped0 = z_l7_top - 0.04
    z_ped_apex = z_l7_top + 3.85  # 更接近實景約 19° 之優雅古典山牆坡度

    # 實體三角形山花牆（前表面與壁柱及雙拱牆 y_wall - 1.05 嚴格齊平，零接縫！）
    tri_pts = [(-ped_hw, z_ped0), (ped_hw, z_ped0), (0.0, z_ped_apex)]
    add_extruded_poly_face(bbm, tri_pts, True, y_ped_front, -1.0, -0.58, 0.00, MAT_WALL)

    # 圓形牛眼窗（Oculus，精細比例 r=0.54m 位於山花正中偏上）
    oc_z = z_ped0 + (z_ped_apex - z_ped0) * 0.58
    oc_r = 0.54
    oc_segs = 16
    oc_glass = [(oc_r * math.cos(2 * math.pi * k / oc_segs), oc_z + oc_r * math.sin(2 * math.pi * k / oc_segs)) for k in range(oc_segs)]
    add_extruded_poly_face(bbm, oc_glass, True, y_ped_front, -1.0, 0.00, 0.06, MAT_GLASS)
    for k in range(oc_segs):
        a0 = 2 * math.pi * (k / oc_segs)
        a1 = 2 * math.pi * ((k + 1) / oc_segs)
        ring_q = [
            (oc_r * math.cos(a0), oc_z + oc_r * math.sin(a0)),
            ((oc_r + 0.13) * math.cos(a0), oc_z + (oc_r + 0.13) * math.sin(a0)),
            ((oc_r + 0.13) * math.cos(a1), oc_z + (oc_r + 0.13) * math.sin(a1)),
            (oc_r * math.cos(a1), oc_z + oc_r * math.sin(a1)),
        ]
        add_extruded_poly_face(bbm, ring_q, True, y_ped_front, -1.0, 0.00, 0.12, MAT_CREAM)

    # 山牆斜簷白線腳 + 鮮紅瓦雙坡屋頂（僅留兩側斜簷白線，絕不在三角形底部加橫線！）
    mi_roof = bbm.mat_idx(MAT_ROOF)
    mi_trim = bbm.mat_idx(MAT_WALL)
    yf = y_ped_front - 0.52
    yb = y_ped_back
    ov_x = ped_hw + 0.55
    z_eave = z_ped0 - 0.12
    z_top_r = z_ped_apex + 0.24

    vl_f = bbm._new_vert((-ov_x, yf, z_eave))
    vr_f = bbm._new_vert((ov_x, yf, z_eave))
    va_f = bbm._new_vert((0.0, yf, z_top_r))
    vl_b = bbm._new_vert((-ov_x, yb, z_eave))
    vr_b = bbm._new_vert((ov_x, yb, z_eave))
    va_b = bbm._new_vert((0.0, yb, z_top_r))
    bbm._make_face((vl_f, vl_b, va_b, va_f), mi_roof)
    bbm._make_face((va_f, va_b, vr_b, vr_f), mi_roof)
    bbm._make_face((vl_b, vr_b, va_b), mi_trim)
    bbm._make_face((vl_f, vr_f, vr_b, vl_b), mi_trim)
    bbm.box((0.28, yb - yf + 0.2, 0.22), (0.0, (yf + yb) * 0.5, z_top_r + 0.05), MAT_ROOF)
    slope_len = math.hypot(ov_x, z_top_r - z_eave)
    slope_ang = math.degrees(math.atan2(z_top_r - z_eave, ov_x))
    bbm.box((slope_len, 0.52, 0.24), (-ov_x * 0.5, y_ped_front - 0.20, (z_eave + z_top_r) * 0.5 - 0.10), MAT_WALL, rot_y_deg=-slope_ang)
    bbm.box((slope_len, 0.52, 0.24), (ov_x * 0.5, y_ped_front - 0.20, (z_eave + z_top_r) * 0.5 - 0.10), MAT_WALL, rot_y_deg=slope_ang)

    # 內庭中央架空磚紅連橋（ref_crop_02 中下方清晰可見，從南中庭連向行政樓北側）
    with bbm.wing(0.0, y_wall - 6.8, 0.0):
        bbm.box((5.6, 13.0, 0.65), (0.0, 0.0, 4.15), MAT_SPANDREL)
        bbm.box((5.8, 13.2, 0.18), (0.0, 0.0, 4.55), MAT_WALL)
        for sx in (-2.75, 2.75):
            bbm.box((0.18, 13.0, 0.95), (sx, 0.0, 5.05), MAT_WALL)
        for sy in (-4.8, 0.0, 4.8):
            for sx in (-2.4, 2.4):
                bbm.box((0.55, 0.55, 4.0), (sx, sy, 2.0), MAT_STONE)


def _add_north_entrance_portico(bbm: BuildingBM, y_north_wall: float, skirt_d: float) -> None:
    """建立北向（+Y）「圖 書 館」灰石大門廊、紅瓦披簷、4 級大台階、無障礙坡道與兩側 3 連灰石拱廊。"""
    z_plaza = 3.50  # 北側紅磚廣場高程（對應本體 2F 地板）
    z_port_floor = 4.10  # 4 級花崗岩台階頂高
    z_port_top = 8.15  # 門廊石楣頂（留足 1.55m 灰石楣高，精準置中「圖 書 館」立體字）

    # 1. 北側高架紅磚廣場台基＋深灰裙腳（緊貼門廊與 4 級台階範圍 6.8m，絕不超界衛星圖！）
    with bbm.wing(0.0, y_north_wall + 3.4, 0.0):
        bbm.skirt(77.2, 6.8, skirt_d + z_plaza, z_top=z_plaza, expand=0.10, mat_key=MAT_SKIRT)
    bbm.box((77.4, 6.8, 0.24), (0.0, y_north_wall + 3.4, z_plaza - 0.12), MAT_PLAZA_BRICK)

    # 2. 中央突出灰毛石門廊（寬 22.0m，伸出至 y_north_wall + 5.2m）
    pw = 22.0
    pd = 5.2
    y_front = y_north_wall + pd
    # 門廊石板台基
    bbm.box((pw + 0.6, pd + 0.4, z_port_floor - z_plaza + 0.20), (0.0, y_north_wall + pd * 0.5, (z_plaza + z_port_floor) * 0.5 - 0.10), MAT_PLAZA)
    # 4 級寬大淺灰花崗岩台階（寬 22.4m，向北延伸 1.6m）
    for si in range(4):
        sh = z_port_floor - si * 0.15
        sy = y_front + 0.25 + si * 0.42
        bbm.box((pw + 0.4, 0.44, sh - z_plaza + 0.15), (0.0, sy, (z_plaza + sh) * 0.5 - 0.05), MAT_PLAZA)

        bbm.box((pw+.43,.059,.045),(0,sy+.208,sh-.007),MAT_STONE)
    for x in (-10.7,10.7):
        for j in range(4):
            bbm.box((.07,.07,.94),(x,y_front+.25+j*.42,4.56-j*.15),MAT_METAL)
        bbm.box((.085,1.48,.085),(x,y_front+.88,4.81),MAT_METAL,rot_x_deg=-19.65)
    for j in range(41):
        bbm.box((.19,.34,.2),((j-20)*.535,y_front+.11,8.06),MAT_WALL)
    for x in (-4.4,-2.2,0,2.2,4.4):
        bbm.box((.066,.15,2.34),(x,y_north_wall+1.21,5.27),MAT_METAL)
    # 門廊前牆（中央寬 13.0m 矩形大洞＋左右各 1 道窄 1.5m 側穿洞）
    h_open = 2.55
    z_lintel0 = z_port_floor + h_open
    # 4 根厚實灰石柱墩（外左、內左、內右、外右）
    for x0, x1 in ((-11.0, -9.6), (-8.1, -6.5), (6.5, 8.1), (9.6, 11.0)):
        bbm.box((x1 - x0, 1.15, h_open), ((x0 + x1) * 0.5, y_front - 0.58, z_port_floor + h_open * 0.5), MAT_STONE)
    # 門廊頂部整體灰石厚楣樑（供懸掛「圖 書 館」銀色立體字）
    bbm.box((pw, 1.18, z_port_top - z_lintel0), (0.0, y_front - 0.59, (z_lintel0 + z_port_top) * 0.5), MAT_STONE)
    # 門廊左右側牆（附大矩形側穿洞）
    for sx in (-1.0, 1.0):
        bbm.box((0.90, 1.40, h_open), (sx * (pw * 0.5 - 0.45), y_north_wall + 0.70, z_port_floor + h_open * 0.5), MAT_STONE)
        bbm.box((0.90, pd, z_port_top - z_lintel0), (sx * (pw * 0.5 - 0.45), y_north_wall + pd * 0.5, (z_lintel0 + z_port_top) * 0.5), MAT_STONE)
    # 門廊平頂天花與屋面
    bbm.box((pw + 0.4, pd + 0.6, 0.32), (0.0, y_north_wall + pd * 0.5 + 0.15, z_port_top + 0.16), MAT_WALL)

    # 門廊頂部鮮紅陶瓦外挑披簷（s_3623720/pano_r.jpg 極具辨識度之紅瓦挑簷）
    mi_roof = bbm.mat_idx(MAT_ROOF)
    ov_p = 0.85
    p0 = bbm._new_vert((-pw * 0.5 - ov_p, y_front + ov_p, z_port_top + 0.10))
    p1 = bbm._new_vert((pw * 0.5 + ov_p, y_front + ov_p, z_port_top + 0.10))
    p2 = bbm._new_vert((pw * 0.5 + ov_p, y_north_wall, z_port_top + 0.10))
    p3 = bbm._new_vert((-pw * 0.5 - ov_p, y_north_wall, z_port_top + 0.10))
    q0 = bbm._new_vert((-pw * 0.5 + 0.2, y_front - 0.5, z_port_top + 0.62))
    q1 = bbm._new_vert((pw * 0.5 - 0.2, y_front - 0.5, z_port_top + 0.62))
    q2 = bbm._new_vert((pw * 0.5 - 0.2, y_north_wall, z_port_top + 0.62))
    q3 = bbm._new_vert((-pw * 0.5 + 0.2, y_north_wall, z_port_top + 0.62))
    bbm._make_face((p0, p1, q1, q0), mi_roof)
    bbm._make_face((p1, p2, q2, q1), mi_roof)
    bbm._make_face((p3, p0, q0, q3), mi_roof)
    bbm._make_face((q0, q1, q2, q3), mi_roof)
    bbm._make_face((p3, p2, p1, p0), bbm.mat_idx(MAT_WALL))

    # 退縮鋁框玻璃大門與紅色 LED 滾動條
    y_door = y_north_wall + 1.0
    bbm.box((12.6, 0.20, h_open + 0.15), (0.0, y_door, z_port_floor + (h_open + 0.15) * 0.5), MAT_RECESS)
    bbm.box((11.8, 0.08, h_open - 0.10), (0.0, y_door + 0.12, z_port_floor + (h_open - 0.10) * 0.5), MAT_GLASS)
    for mx in (-5.8, -3.5, -1.2, 1.2, 3.5, 5.8):
        bbm.box((0.09, 0.14, h_open - 0.05), (mx, y_door + 0.14, z_port_floor + (h_open - 0.05) * 0.5), MAT_METAL)
    bbm.box((11.8, 0.14, 0.09), (0.0, y_door + 0.14, z_port_floor + 2.05), MAT_METAL)
    bbm.box((9.6, 0.10, 0.22), (0.0, y_door + 0.16, z_port_floor + 2.26), MAT_LED)

    # 兩側石砌花壇＋灌木＋鏤空不鏽鋼無障礙坡道扶手
    for sx in (-1.0, 1.0):
        bx = sx * 12.6
        bbm.box((3.2, 2.0, 0.72), (bx, y_front - 0.3, z_plaza + 0.36), MAT_STONE)
        bbm.box((2.8, 1.6, 0.55), (bx, y_front - 0.3, z_plaza + 0.90), MAT_SHRUB)
        # 鏤空扶手（上下兩根橫桿 + 3 根細立柱，不再是實心板！）
        for rx_off in (-1.2, -0.1):
            rx = bx - sx * rx_off
            bbm.box((0.05, 2.0, 0.05), (rx, y_front + 0.85, z_plaza + 0.92), MAT_METAL)
            bbm.box((0.05, 2.0, 0.04), (rx, y_front + 0.85, z_plaza + 0.52), MAT_METAL)
            for py_k in (0.0, 0.95, 1.85):
                bbm.box((0.05, 0.05, 0.92), (rx, y_front - 0.05 + py_k, z_plaza + 0.46), MAT_METAL)

    # 3. 兩側延伸之 3 連灰石半圓拱廊（涵蓋 x ∈ [-38.0, -11.0] 與 [+11.0, +38.0]）
    y_arc = y_north_wall + 2.4
    for sx in (-1.0, 1.0):
        u0 = 11.0 if sx > 0 else -38.0
        u1 = 38.0 if sx > 0 else -11.0
        span = u1 - u0
        step = span / 3.0
        arches = [(u0 + (k + 0.5) * step, step * 0.62, z_plaza + 1.35) for k in range(3)]
        add_open_arch_wall(
            bbm,
            u_start=u0,
            u_end=u1,
            z0=z_plaza,
            z1=7.15,
            wall_y_or_x=y_arc,
            thickness=0.80,
            is_y_wall=True,
            arch_spans=arches,
            wall_mat=MAT_STONE,
            trim_mat=MAT_WALL,
            segs=10,
        )
        # 拱廊頂板與外緣白壓頂
        bbm.box((span + 0.2, 3.0, 0.30), ((u0 + u1) * 0.5, y_north_wall + 1.45, 7.15), MAT_WALL)
        # 端側石拱洞（東西外側各 1 拱）
        x_end = 37.6 if sx > 0 else -37.6
        add_open_arch_wall(
            bbm,
            u_start=y_north_wall,
            u_end=y_arc + 0.4,
            z0=z_plaza,
            z1=7.15,
            wall_y_or_x=x_end,
            thickness=0.80,
            is_y_wall=False,
            arch_spans=[(y_north_wall + 1.35, 1.75, z_plaza + 1.35)],
            wall_mat=MAT_STONE,
            trim_mat=MAT_WALL,
            segs=8,
        )


def _add_connecting_bridges(bbm: BuildingBM, skirt_d: float) -> None:
    """建立東西兩側 2 層灰石拱橋＋米白雙拱連廊（連接圖書館與行政樓，含西側挑簷與東側外露花崗岩大台階）。"""
    # 配合縮緊後的東南/西南角塔（南緣 y=-14.6），連廊涵蓋 y ∈ [-31.6, -14.4]（長 17.2m）
    for side_idx, bx in enumerate((-30.5, 29.5)):
        bw = 7.6
        bd = 17.2
        by = -23.0  # 涵蓋 y ∈ [-31.6, -14.4]
        with bbm.wing(bx, by, 0.0):
            bbm.skirt(bw, bd, skirt_d, z_top=0.14, expand=0.14, mat_key=MAT_SKIRT)
            bbm.box((bw - 1.2, bd, 7.0), (0.0, 0.0, 3.5), MAT_RECESS)
            for wall_x in (-bw * 0.5 + 0.42, bw * 0.5 - 0.42):
                add_open_arch_wall(
                    bbm,
                    u_start=-bd * 0.5,
                    u_end=bd * 0.5,
                    z0=0.0,
                    z1=7.0,
                    wall_y_or_x=wall_x,
                    thickness=0.84,
                    is_y_wall=False,
                    arch_spans=[(0.5, 6.8, 2.3)],
                    wall_mat=MAT_STONE,
                    trim_mat=MAT_WALL,
                    segs=12,
                )
            # 外側石拱下方挑出遮雨斜板（ref_crop_03 右下與 ref_crop_01 中下可見）
            out_sgn = -1.0 if side_idx == 0 else 1.0
            bbm.box((1.35, 7.8, 0.24), (out_sgn * (bw * 0.5 + 0.55), 0.5, 2.95), MAT_SPANDREL)
            # 樓層腰線
            bbm.cornice(bw, bd, z_base=7.0, h=0.28, overhang=0.24, mat_key=MAT_WALL)
            # 上層（z=7.28..11.2m）：米白平頂連廊＋兩側各 2 個細長半圓拱窗（附窗台金屬欄杆）＋屋頂女兒牆
            uh = 3.92
            bbm.box((bw, bd, uh), (0.0, 0.0, 7.28 + uh * 0.5), MAT_WALL)
            for s in ("-X", "+X"):
                for u_win in (-2.0, 2.8):
                    add_true_arched_window(
                        bbm, bw, bd, s, u_win, z_sill=7.75, win_w=1.70, win_h=2.75,
                        trim_mat=MAT_CREAM, glass_mat=MAT_GLASS, mullion_mat=MAT_MULLION,
                        recess_mat=MAT_RECESS, segs=10,
                    )
            bbm.cornice(bw, bd, z_base=11.2, h=0.28, overhang=0.26, mat_key=MAT_WALL)
            # P07 s_3623730 兩側灰色面層高於檐口 55 mm，板底維持 11.32 m，避免共面黑斑。
            bbm.box((bw - 0.6, bd - 0.6, 0.215), (0.0, 0.0, 11.4275), MAT_ROOF_FLAT)

            # 東連廊外側外露花崗岩大台階（ref_crop_01 清晰可見由南往北爬升）
            if side_idx == 1:
                n_steps = 18
                st_w = 4.6
                for k in range(n_steps):
                    t = k / float(n_steps - 1)
                    sz = 0.20 + t * 3.55
                    sy = -bd * 0.5 + 0.6 + t * 10.2
                    bbm.box((st_w, 0.62, sz + 0.6), (bw * 0.5 + st_w * 0.5 + 0.1, sy, (sz - 0.6) * 0.5), MAT_PLAZA)
                bbm.box((0.55, 10.4, 0.72), (bw * 0.5 + 0.25, -bd * 0.5 + 5.7, 2.35), MAT_SHRUB, rot_x_deg=19.5)


def _create_sign_text_object(
    col: bpy.types.Collection,
    loc_world: tuple[float, float, float],
) -> bpy.types.Object:
    """建立北向大門楣正中「圖 書 館」銀色立體字物件（使用系統中文字型）。"""
    curve = bpy.data.curves.new(name=f"{BUILDING_ID}_SignText", type="FONT")
    curve.body = "圖  書  館"
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.size = 1.22
    curve.extrude = 0.09
    curve.bevel_depth = 0.015

    # 載入 Windows 內建繁/簡楷體或微軟雅黑字型
    for font_fp in (
        r"C:\Windows\Fonts\simkai.ttf",
        r"C:\Windows\Fonts\STXINGKA.TTF",
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\msyh.ttc",
    ):
        try:
            curve.font = bpy.data.fonts.load(font_fp, check_existing=True)
            break
        except Exception:
            continue

    obj = bpy.data.objects.new(name=f"{BUILDING_ID}_SignText", object_data=curve)
    obj.location = loc_world
    # 面向 +Y（正北）：繞 X 轉 90° 再繞 Z 轉 180°
    obj.rotation_euler = (math.radians(90.0), 0.0, math.radians(180.0))
    obj.data.materials.append(get_material(MAT_METAL))
    col.objects.link(obj)
    return obj


def build_b02a_library(parent_col: bpy.types.Collection | None = None) -> dict[str, Any]:
    """冪等重建 B02a_Library 於專屬子集合 `B02a_Library`（隸屬 `Zone_B_AdminLib`）。"""
    ensure_metric_units()
    init_all_materials(force_update=True)

    b = _load_footprint()
    hide_preview_objects([BUILDING_ID], hide=True)

    if parent_col is None:
        parent_col = get_or_create_collection(PARENT_COLLECTION)

    # 清除舊版直接掛在 Zone_B_AdminLib 下的 B02a_Library 物件與子集合
    old_obj = bpy.data.objects.get(BUILDING_ID)
    if old_obj is not None:
        old_mesh = old_obj.data if old_obj.type == "MESH" else None
        bpy.data.objects.remove(old_obj, do_unlink=True)
        if old_mesh is not None and old_mesh.users == 0:
            bpy.data.meshes.remove(old_mesh)

    remove_collection_tree(BUILDING_ID, purge_orphans=True)
    sub_col = bpy.data.collections.new(BUILDING_ID)
    parent_col.children.link(sub_col)

    bbm = BuildingBM()
    skirt_d = float(b["skirt_depth"])  # 3.0 m
    z_stone_top = 7.00  # L1(3.5) + L2(3.5)
    z_l6_top = 21.40    # L3..L6 (4 × 3.6m)
    z_l7_top = 24.80    # L7 拱窗頂層 (3.4m)
    z_ridge = 28.90     # 主屋頂脊高

    std_4_floors = [(7.0, 10.6), (10.6, 14.2), (14.2, 17.8), (17.8, 21.4)]
    tower_3_floors = [(7.0, 10.6), (10.6, 14.2), (14.2, 17.8)]
    stone_2_bands = [(0.55, 2.85), (4.05, 6.35)]

    # =========================================================================
    # 1. 東西兩側主北翼（East & West Main North Blocks: x = ±27.5, y = +6.0, w=21.0, d=20.0）
    # =========================================================================
    for side_sgn in (-1.0, 1.0):
        ew, ed = 21.0, 20.0
        with bbm.wing(side_sgn * 27.5, 6.0, 0.0):
            bbm.skirt(ew, ed, skirt_d, z_top=0.16, expand=0.18, mat_key=MAT_SKIRT)
            # L1-L2 灰毛石基座
            bbm.box((ew, ed, z_stone_top), (0.0, 0.0, z_stone_top * 0.5), MAT_STONE)
            bbm.cornice(ew, ed, z_base=3.42, h=0.16, overhang=0.14, mat_key=MAT_CREAM)
            bbm.cornice(ew, ed, z_base=z_stone_top, h=0.30, overhang=0.28, mat_key=MAT_WALL)
            # L3-L6 米白主牆體
            bbm.box((ew, ed, z_l6_top - z_stone_top), (0.0, 0.0, (z_stone_top + z_l6_top) * 0.5), MAT_WALL)
            bbm.cornice(ew, ed, z_base=z_l6_top, h=0.28, overhang=0.34, mat_key=MAT_WALL)

            outer_side = "+X" if side_sgn > 0 else "-X"
            # 外側（東/西）立面：4 豎列修長窗帶＋紅磚裙板＋2 層毛石基座窗（ref_crop_03 修長比例）
            u_4bays = [-6.8, -2.3, 2.3, 6.8]
            _add_stone_windows(bbm, ew, ed, outer_side, u_4bays, win_w=1.85, z_bands=stone_2_bands)
            for u_w in u_4bays:
                add_ribbon_window_column(
                    bbm, ew, ed, outer_side, u_w, win_w=1.80, z_floors=std_4_floors,
                    spandrel_mat=MAT_SPANDREL, glass_mat=MAT_GLASS, mullion_mat=MAT_MULLION,
                    trim_mat=MAT_WALL, v_panes=2, h_panes=3,
                )

            # 北面（+Y）外端塊：4 豎列長窗＋紅磚裙板
            u_n4 = [-7.2, -2.6, 2.2, 6.8] if side_sgn < 0 else [-6.8, -2.2, 2.6, 7.2]
            for u_w in u_n4:
                add_ribbon_window_column(
                    bbm, ew, ed, "+Y", u_w, win_w=1.85, z_floors=std_4_floors,
                    spandrel_mat=MAT_SPANDREL, glass_mat=MAT_GLASS, mullion_mat=MAT_MULLION,
                    trim_mat=MAT_WALL, v_panes=2, h_panes=3,
                )

            # 東北/西北角挑出陽台與細欄杆（ref_crop_01, ref_crop_07）
            for z_bal in (14.2, 17.8, 21.4):
                bbm.box((1.5, 4.2, 0.20), (side_sgn * (ew * 0.5 + 0.65), ed * 0.5 - 2.6, z_bal), MAT_WALL)
                bbm.box((0.06, 4.1, 0.92), (side_sgn * (ew * 0.5 + 1.32), ed * 0.5 - 2.6, z_bal + 0.52), MAT_MULLION)
                bbm.box((1.4, 0.06, 0.92), (side_sgn * (ew * 0.5 + 0.65), ed * 0.5 - 0.55, z_bal + 0.52), MAT_MULLION)

            # L7 明顯退縮半圓拱窗頂層（東西外側內退 1.1m 露出露台矮女兒牆，完全對齊 ref_crop_03）
            l7_w, l7_d = ew - 1.30, ed - 0.70
            bbm.box((l7_w, l7_d, z_l7_top - z_l6_top), (-side_sgn * 0.55, 0.0, (z_l6_top + z_l7_top) * 0.5), MAT_WALL)
            # L6 外側露台低女兒牆壓頂
            bbm.box((0.28, ed, 0.55), (side_sgn * (ew * 0.5 - 0.14), 0.0, z_l6_top + 0.45), MAT_WALL)
            with bbm.wing(-side_sgn * 0.55, 0.0, 0.0):
                for k in range(6):
                    u_a = -l7_d * 0.5 + 1.65 + k * ((l7_d - 3.3) / 5.0)
                    add_true_arched_window(
                        bbm, l7_w, l7_d, outer_side, u_a, z_sill=z_l6_top + 0.72, win_w=1.55, win_h=1.95,
                        trim_mat=MAT_CREAM, glass_mat=MAT_GLASS, mullion_mat=MAT_MULLION,
                    )
                for k in range(5):
                    u_a = -l7_w * 0.5 + 1.9 + k * ((l7_w - 3.8) / 4.0)
                    add_true_arched_window(
                        bbm, l7_w, l7_d, "+Y", u_a, z_sill=z_l6_top + 0.72, win_w=1.60, win_h=1.95,
                        trim_mat=MAT_CREAM, glass_mat=MAT_GLASS, mullion_mat=MAT_MULLION,
                    )
                for k in range(4):
                    u_a = -l7_w * 0.5 + 2.2 + k * ((l7_w - 4.4) / 3.0)
                    add_true_arched_window(
                        bbm, l7_w, l7_d, "-Y", u_a, z_sill=z_l6_top + 0.72, win_w=1.70, win_h=2.00,
                        trim_mat=MAT_CREAM, glass_mat=MAT_GLASS, mullion_mat=MAT_MULLION,
                    )

                # 頂部雙重簷口鮮紅瓦四坡屋頂（南北脊線 along_axis="y"）
                add_double_eave_hip_roof(
                    bbm, l7_w, l7_d, z_base=z_l7_top, ridge_h=3.45, overhang=0.95,
                    roof_mat=MAT_ROOF, trim_mat=MAT_WALL, along_axis="y", with_dentils=True,
                )

    # =========================================================================
    # 2. 中央主脊／中庭核心量體（x = 0.0, y = +6.0, w = 34.8, d = 19.2）
    # =========================================================================
    cw, cd = 34.8, 19.2
    with bbm.wing(0.0, 6.0, 0.0):
        bbm.skirt(cw, cd, skirt_d, z_top=0.14, expand=0.12, mat_key=MAT_SKIRT)
        # 核心實體（略退縮於南凹廊後方與北弧形後方，形成真實深度）
        bbm.box((cw, cd - 2.6, z_l7_top), (0.0, 0.8, z_l7_top * 0.5), MAT_WALL)

        # 北面退縮左右翼（介於中央弧形中庭與東西主翼之間，每側 2 開間）
        for sx in (-1.0, 1.0):
            for u_w in (sx * 10.6, sx * 14.5):
                add_ribbon_window_column(
                    bbm, cw, cd - 1.0, "+Y", u_w, win_w=2.45, z_floors=[(7.2, 11.4), (11.4, 15.8), (15.8, 20.6)],
                    spandrel_mat=MAT_SPANDREL, glass_mat=MAT_GLASS, mullion_mat=MAT_MULLION,
                    trim_mat=MAT_WALL, n_base=0.0, v_panes=3, h_panes=2,
                )
                add_true_arched_window(
                    bbm, cw, cd - 1.0, "+Y", u_w, z_sill=21.65, win_w=2.35, win_h=2.25,
                    trim_mat=MAT_CREAM, glass_mat=MAT_GLASS, mullion_mat=MAT_MULLION,
                )

        # 北側中央長條坡頂（沿東西向覆蓋北半幅 y ∈ [+3.5, +9.6]）
        with bbm.wing(0.0, 5.8, 0.0):
            add_double_eave_hip_roof(
                bbm, 35.4, 7.6, z_base=z_l7_top, ridge_h=3.10, overhang=0.88,
                roof_mat=MAT_ROOF, trim_mat=MAT_WALL, along_axis="x", with_dentils=True,
            )

        # 中央淺灰平頂天窗採光井（ref_crop_08_sat_ortho.png 清晰呈現之中央灰平頂）
        bbm.box((33.2, 7.4, 0.36), (0.0, -0.5, z_l7_top + 0.18), MAT_ROOF_FLAT)
        bbm.box((14.0, 4.2, 0.75), (0.0, -0.5, z_l7_top + 0.65), MAT_GLASS)
        bbm.box((14.4, 4.6, 0.24), (0.0, -0.5, z_l7_top + 0.36), MAT_WALL)

    # 北向中央外凸半圓弧形玻璃中庭（位於建築座標 y_chord = +15.0, rx = 8.4, ry = 3.2）
    _add_north_curved_rotunda(bbm, y_chord=14.8, rx=8.4, ry=3.3, z_bot=7.2, z_top=24.8, segs=18)

    # 北向（+Y）正入口灰石大門廊＋「圖 書 館」＋紅瓦披簷＋兩側 3 連石拱廊
    _add_north_entrance_portico(bbm, y_north_wall=15.6, skirt_d=skirt_d)

    # 南向（-Y）中央 5 開間深凹走廊陽台＋頂層 6 拱＋純白古典三角形山牆與圓形牛眼窗
    _add_south_pediment_facade(
        bbm, y_wall=-3.6, z_stone_top=z_stone_top, z_l6_top=z_l6_top, z_l7_top=z_l7_top, z_ridge=z_ridge
    )

    # =========================================================================
    # 3. 東南／西南獨立低一階角塔（依衛星與西立面精修：w=15.0, d=10.6, 貼齊外緣 x=±30.5, y=-9.3）
    # =========================================================================
    for side_sgn in (-1.0, 1.0):
        tw, td = 15.0, 10.6
        z_t_l5_top = 17.80  # 3 層標準豎窗（L3..L5）
        z_t_l6_top = 21.05  # L6 頂層拱窗（比主體低整整 1 層！）
        with bbm.wing(side_sgn * 30.5, -9.3, 0.0):
            bbm.skirt(tw, td, skirt_d, z_top=0.14, expand=0.15, mat_key=MAT_SKIRT)
            bbm.box((tw, td, z_stone_top), (0.0, 0.0, z_stone_top * 0.5), MAT_STONE)
            bbm.cornice(tw, td, z_base=3.42, h=0.15, overhang=0.12, mat_key=MAT_CREAM)
            bbm.cornice(tw, td, z_base=z_stone_top, h=0.28, overhang=0.26, mat_key=MAT_WALL)
            bbm.box((tw, td, z_t_l6_top - z_stone_top), (0.0, 0.0, (z_stone_top + z_t_l6_top) * 0.5), MAT_WALL)
            bbm.cornice(tw, td, z_base=z_t_l5_top, h=0.22, overhang=0.26, mat_key=MAT_WALL)

            outer_s = "+X" if side_sgn > 0 else "-X"
            inner_s = "-X" if side_sgn > 0 else "+X"

            # 南立面（-Y）：ref_crop_01 / ref_crop_03 顯示「1 寬樓梯窗（靠外）＋ 2 窄豎窗（靠內）」與頂層 4 個半圓拱窗
            u_south_cols = [3.6, -1.5, -4.6] if side_sgn > 0 else [-3.6, 1.5, 4.6]
            w_south_cols = [2.35, 1.45, 1.45]
            _add_stone_windows(bbm, tw, td, "-Y", [u_south_cols[0]], win_w=2.35, z_bands=stone_2_bands)
            for u_c, w_c in zip(u_south_cols, w_south_cols):
                add_ribbon_window_column(
                    bbm, tw, td, "-Y", u_c, win_w=w_c, z_floors=tower_3_floors,
                    spandrel_mat=MAT_SPANDREL, glass_mat=MAT_GLASS, mullion_mat=MAT_MULLION,
                    trim_mat=MAT_WALL, v_panes=2, h_panes=3, top_spandrel=True,
                )
            for u_a in (-4.9, -2.1, 2.1, 4.9):
                add_true_arched_window(
                    bbm, tw, td, "-Y", u_a, z_sill=z_t_l5_top + 0.60, win_w=1.55, win_h=2.05,
                    trim_mat=MAT_CREAM, glass_mat=MAT_GLASS, mullion_mat=MAT_MULLION,
                )

            # 東/西外立面（較窄 td=10.6）：1 條寬樓梯窗（靠南）＋頂層 2 個緊湊半圓拱窗（完全對齊 ref_crop_03！）
            _add_stone_windows(bbm, tw, td, outer_s, [-1.0], win_w=2.30, z_bands=stone_2_bands)
            add_ribbon_window_column(
                bbm, tw, td, outer_s, -1.0, win_w=2.30, z_floors=tower_3_floors,
                spandrel_mat=MAT_SPANDREL, glass_mat=MAT_GLASS, mullion_mat=MAT_MULLION,
                trim_mat=MAT_WALL, v_panes=2, h_panes=3, top_spandrel=True,
            )
            for u_a in (-2.0, 1.8):
                add_true_arched_window(
                    bbm, tw, td, outer_s, u_a, z_sill=z_t_l5_top + 0.60, win_w=1.55, win_h=2.05,
                    trim_mat=MAT_CREAM, glass_mat=MAT_GLASS, mullion_mat=MAT_MULLION,
                )

            # 內庭側立面（inner_s）：1 條豎窗＋頂層 2 拱窗
            add_ribbon_window_column(
                bbm, tw, td, inner_s, -0.8, win_w=2.00, z_floors=tower_3_floors,
                spandrel_mat=MAT_SPANDREL, glass_mat=MAT_GLASS, mullion_mat=MAT_MULLION,
                trim_mat=MAT_WALL, v_panes=2, h_panes=3,
            )
            for u_a in (-2.0, 1.8):
                add_true_arched_window(
                    bbm, tw, td, inner_s, u_a, z_sill=z_t_l5_top + 0.60, win_w=1.55, win_h=2.05,
                    trim_mat=MAT_CREAM, glass_mat=MAT_GLASS, mullion_mat=MAT_MULLION,
                )

            # 角塔獨立雙重簷口鮮紅瓦四坡頂（沿東西短脊，比例緊湊匹配衛星圖）
            add_double_eave_hip_roof(
                bbm, tw, td, z_base=z_t_l6_top, ridge_h=2.35, overhang=0.85,
                roof_mat=MAT_ROOF, trim_mat=MAT_WALL, along_axis="x", with_dentils=True,
            )

    # =========================================================================
    # 4. 東西兩側 2 層灰石拱橋連廊（連接行政樓）＋東側外露花崗岩大台階
    # =========================================================================
    _add_connecting_bridges(bbm, skirt_d=skirt_d)

    # 落地定型 BMesh 主體
    bx, by, bz = float(b["x"]), float(b["y"]), float(b["base_z"])
    rot_z = float(b["rotation_z"])
    obj = bbm.finalize(
        name=BUILDING_ID,
        collection=sub_col,
        location=(bx, by, bz),
        rotation_z_deg=rot_z,
    )

    # 建立北門「圖 書 館」銀色立體字（精確置中於 z=6.65..8.15 之 1.50m 灰石門楣正中）
    sign_world = (bx, by + 20.86, bz + 7.38)
    sign_obj = _create_sign_text_object(sub_col, sign_world)

    return {
        "id": BUILDING_ID,
        "collection": sub_col.name,
        "object": obj.name,
        "sign_object": sign_obj.name,
        "faces": len(obj.data.polygons),
        "verts": len(obj.data.vertices),
    }


if __name__ == "__main__":
    print(build_b02a_library())
