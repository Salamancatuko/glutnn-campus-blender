"""B02b_Admin（行政樓）720yun 實景級高精度重建腳本。

嚴格保留 `開發文檔/footprints.json` v2.0 座標 `(149.5, -64.5)`、`base_z=2.09`、`skirt_depth=3.0` 與 4 翼外包絡，
完全依 `開發文檔/spec_refine_B02b_Admin.md` 與 7 張放大裁切 720yun 原圖重塑：
- 經典三段式分色：1F 藍灰毛石架空穿透大拱廊（可直視內部）＋ 2-3F 濃郁深磚紅牆 ＋ 4F 純淨米白半圓拱窗頂層
- 5 段式城堡對稱紅瓦屋頂天際線：東西低方亭（近攢尖四坡頂）＋ 左右偏北高 1 層雙塔樓（5F、東西 4 拱）＋ 中央東西長脊
- 中央長脊南立面 6 道雙層通高深色玻璃豎窗（2+2+2）＋ 4F 對應 12 連窄半圓拱窗
- 南側正中二層架空石橋大平台＋正南向雙跑直下大台階（含中平台、毛石欄牆與綠籬花槽）＋雙高柱暖卡其帶天窗平頂雨棚
"""

from __future__ import annotations

import json
import math
from typing import Any

import bpy

from common import DOCS_DIR
from common.arch_primitives import (
    add_double_eave_hip_roof,
    add_open_arch_wall,
    add_true_arched_window,
    place_wall_box,
)
from common.building_kit import BuildingBM, hide_preview_objects
from common.materials import init_all_materials
from common.mesh_utils import ensure_metric_units, get_or_create_collection, remove_collection_tree

BUILDING_ID = "B02b_Admin"
PARENT_COLLECTION = "Zone_B_AdminLib"

MAT_WALL = "wall_ivory_white"
MAT_CREAM = "wall_cream"
MAT_BRICK = "wall_admin_brick"
MAT_STONE = "stone_ashlar_cool"
MAT_SKIRT = "stone_base_gray"
MAT_ROOF = "roof_crimson_tile"
MAT_ROOF_FLAT = "roof_flat_gray"
MAT_GLASS = "glass_arch_dark"
MAT_MULLION = "mullion_charcoal"
MAT_RECESS = "window_dark_recess"
MAT_PLAZA = "concrete_plaza"
MAT_CANOPY = "canopy_sandstone"
MAT_SHRUB = "shrub_green"


def _load_footprint() -> dict[str, Any]:
    data = json.loads((DOCS_DIR / "footprints.json").read_text(encoding="utf-8"))
    for b in data.get("buildings", []):
        if b.get("id") == BUILDING_ID:
            return b
    raise KeyError(f"footprints.json 找不到 {BUILDING_ID}")


def _add_brick_band_window(
    bbm: BuildingBM,
    w: float,
    d: float,
    side: str,
    u_c: float,
    win_w: float,
    z0: float,
    z1: float,
    v_panes: int = 3,
    h_panes: int = 2,
) -> None:
    """於 2F/3F 深磚紅外牆建立附白色過樑與窗台之深色橫向格柵窗。"""
    is_y = side in ("-Y", "+Y")
    wc = (-d * 0.5) if side == "-Y" else ((d * 0.5) if side == "+Y" else ((-w * 0.5) if side == "-X" else w * 0.5))
    sgn = -1.0 if side in ("-Y", "-X") else 1.0
    zh = z1 - z0
    zm = (z0 + z1) * 0.5

    # 深色退縮玻璃
    place_wall_box(bbm, is_y, wc, sgn, u_c, 0.04, zm, win_w, 0.06, zh, MAT_GLASS)
    # 暗灰金屬窗框與中梃
    ft = 0.07
    for su in (-1.0, 1.0):
        place_wall_box(bbm, is_y, wc, sgn, u_c + su * (win_w * 0.5 - ft * 0.5), 0.08, zm, ft, 0.08, zh, MAT_MULLION)
    for p in range(1, v_panes):
        u_m = u_c - win_w * 0.5 + win_w * (p / v_panes)
        place_wall_box(bbm, is_y, wc, sgn, u_m, 0.08, zm, 0.05, 0.07, zh, MAT_MULLION)
    for q in range(1, h_panes):
        z_m = z0 + zh * (q / h_panes)
        place_wall_box(bbm, is_y, wc, sgn, u_c, 0.08, z_m, win_w, 0.07, 0.05, MAT_MULLION)
    # 白色上過樑與下窗台線條（ref_crop_02 紅磚牆上清晰白條）
    place_wall_box(bbm, is_y, wc, sgn, u_c, 0.11, z1 + 0.07, win_w + 0.34, 0.18, 0.15, MAT_WALL)
    place_wall_box(bbm, is_y, wc, sgn, u_c, 0.10, z0 - 0.06, win_w + 0.26, 0.16, 0.11, MAT_WALL)


def _add_end_pavilion(
    bbm: BuildingBM,
    side_sgn: float,
    skirt_d: float,
) -> None:
    """建立行政樓東西兩端 4 層方亭（1F 真實架空灰石拱廊＋2-3F 深紅磚牆＋4F 米白拱窗＋高坡四坡紅瓦頂）。"""
    pw, pd = 16.0, 17.6
    z_gf = 4.00
    z_brick_top = 11.40
    z_top = 14.95
    outer_s = "+X" if side_sgn > 0 else "-X"

    with bbm.wing(side_sgn * 34.0, -2.8, 0.0):
        # 1. 1F 地坪與裙腳（僅墊於地坪以下，保留 1F 內部 100% 穿透架空，絕不放實心內核！）
        bbm.skirt(pw, pd, skirt_d, z_top=0.06, expand=0.14, mat_key=MAT_SKIRT)
        bbm.box((pw + 1.2, pd + 1.2, 0.14), (0.0, 0.0, 0.05), MAT_PLAZA)
        # 內部架空停車位白線與結構暗柱（營造 ref_crop_02 架空車庫深邃感）
        bbm.box((0.92, 0.92, z_gf), (0.0, 0.0, z_gf * 0.5), MAT_STONE)
        for py_line in (-4.8, -1.6, 1.6, 4.8):
            bbm.box((5.4, 0.10, 0.02), (side_sgn * 1.8, py_line, 0.13), MAT_WALL)
        # 四角石墩加厚柱腳與拱起線淺白柱頭線條（ref_crop_02 細節）
        for sx_p in (-1.0, 1.0):
            for sy_p in (-1.0, 1.0):
                px = sx_p * (pw * 0.5 - 0.65)
                py = sy_p * (pd * 0.5 - 0.65)
                bbm.box((1.65, 1.65, 0.42), (px, py, 0.21), MAT_STONE)
                bbm.box((1.48, 1.48, 0.14), (px, py, 1.52), MAT_CREAM)
        # 1F 天花樓板
        bbm.box((pw - 0.2, pd - 0.2, 0.34), (0.0, 0.0, z_gf - 0.17), MAT_WALL)

        # 東/西外立面：真實穿透 2 大跨不對稱灰石拱門（ref_crop_02：靠南中拱＋靠北特大跨弧拱！）
        wall_t = 1.25
        add_open_arch_wall(
            bbm,
            u_start=-pd * 0.5,
            u_end=pd * 0.5,
            z0=0.0,
            z1=z_gf,
            wall_y_or_x=side_sgn * (pw * 0.5 - wall_t * 0.5),
            thickness=wall_t,
            is_y_wall=False,
            arch_spans=[
                (-4.7, 4.4, 1.55),  # 靠南中跨半圓拱
                (2.5, 7.6, 1.35),   # 靠北特大跨弧拱（可直接看到內部停車空間）
            ],
            wall_mat=MAT_STONE,
            trim_mat=MAT_WALL,
            segs=14,
        )
        # 南立面（-Y）：真實穿透 2 對稱半圓灰石拱門
        add_open_arch_wall(
            bbm,
            u_start=-pw * 0.5,
            u_end=pw * 0.5,
            z0=0.0,
            z1=z_gf,
            wall_y_or_x=-pd * 0.5 + wall_t * 0.5,
            thickness=wall_t,
            is_y_wall=True,
            arch_spans=[
                (-3.6, 4.8, 1.55),
                (3.6, 4.8, 1.55),
            ],
            wall_mat=MAT_STONE,
            trim_mat=MAT_WALL,
            segs=12,
        )
        # 北立面（+Y）：2 穿透灰石拱門
        add_open_arch_wall(
            bbm,
            u_start=-pw * 0.5,
            u_end=pw * 0.5,
            z0=0.0,
            z1=z_gf,
            wall_y_or_x=pd * 0.5 - wall_t * 0.5,
            thickness=wall_t,
            is_y_wall=True,
            arch_spans=[
                (-3.6, 4.8, 1.55),
                (3.6, 4.8, 1.55),
            ],
            wall_mat=MAT_STONE,
            trim_mat=MAT_WALL,
            segs=12,
        )
        # 內側（面對中軸廣場側）：開敞 2 拱
        add_open_arch_wall(
            bbm,
            u_start=-pd * 0.5,
            u_end=pd * 0.5,
            z0=0.0,
            z1=z_gf,
            wall_y_or_x=-side_sgn * (pw * 0.5 - wall_t * 0.5),
            thickness=wall_t,
            is_y_wall=False,
            arch_spans=[
                (-4.2, 4.6, 1.55),
                (3.2, 5.2, 1.55),
            ],
            wall_mat=MAT_STONE,
            trim_mat=MAT_WALL,
            segs=10,
        )

        # 1F 頂部粗壯白色水平腰線（隔開灰石與深紅磚）
        bbm.cornice(pw, pd, z_base=z_gf, h=0.34, overhang=0.34, mat_key=MAT_WALL)

        # 2. 2F & 3F（z = 4.34 .. 11.40m）：濃郁深磚紅面磚主牆
        bh = z_brick_top - (z_gf + 0.34)
        bbm.box((pw, pd, bh), (0.0, 0.0, z_gf + 0.34 + bh * 0.5), MAT_BRICK)

        # 2F/3F 層間細白水平腰線（位於窗台下微突）
        bbm.cornice(pw, pd, z_base=7.75, h=0.14, overhang=0.10, mat_key=MAT_WALL)
        # 3F 頂部粗白水平腰線（隔開深紅磚與 4F 米白層）
        bbm.cornice(pw, pd, z_base=z_brick_top, h=0.34, overhang=0.32, mat_key=MAT_WALL)

        # 東/西外立面 2F & 3F：精確 3 窗列（寬－窄－寬，ref_crop_02 完全一致！）
        for z_w0, z_w1 in ((4.75, 6.95), (8.25, 10.45)):
            _add_brick_band_window(bbm, pw, pd, outer_s, -5.0, 3.10, z_w0, z_w1, v_panes=3, h_panes=2)
            _add_brick_band_window(bbm, pw, pd, outer_s, 0.2, 1.90, z_w0, z_w1, v_panes=2, h_panes=2)
            _add_brick_band_window(bbm, pw, pd, outer_s, 5.2, 3.10, z_w0, z_w1, v_panes=3, h_panes=2)
            # 南立面 2F & 3F：2 寬橫條窗
            _add_brick_band_window(bbm, pw, pd, "-Y", -3.9, 4.10, z_w0, z_w1, v_panes=4, h_panes=2)
            _add_brick_band_window(bbm, pw, pd, "-Y", 3.9, 4.10, z_w0, z_w1, v_panes=4, h_panes=2)
            # 北立面 2F & 3F：2 寬橫條窗
            _add_brick_band_window(bbm, pw, pd, "+Y", -3.9, 3.80, z_w0, z_w1, v_panes=3, h_panes=2)
            _add_brick_band_window(bbm, pw, pd, "+Y", 3.9, 3.80, z_w0, z_w1, v_panes=3, h_panes=2)

        # 3. 4F 頂層（z = 11.74 .. 14.95m）：純淨米白粉刷牆＋半圓拱窗
        uh = z_top - (z_brick_top + 0.34)
        bbm.box((pw, pd, uh), (0.0, 0.0, z_brick_top + 0.34 + uh * 0.5), MAT_WALL)

        # 東/西外立面 4F：3 個均勻半圓拱窗（ref_crop_02）
        for u_a in (-5.0, 0.2, 5.2):
            add_true_arched_window(
                bbm, pw, pd, outer_s, u_a, z_sill=z_brick_top + 0.82, win_w=1.95, win_h=2.25,
                trim_mat=MAT_CREAM, glass_mat=MAT_GLASS, mullion_mat=MAT_MULLION,
            )
        # 南立面 4F：4 個窄半圓拱窗（2+2 成對分組，中間較寬壁柱，完全對應 ref_crop_02！）
        for u_a in (-5.4, -2.6, 2.6, 5.4):
            add_true_arched_window(
                bbm, pw, pd, "-Y", u_a, z_sill=z_brick_top + 0.82, win_w=1.42, win_h=2.20,
                trim_mat=MAT_CREAM, glass_mat=MAT_GLASS, mullion_mat=MAT_MULLION,
            )
        # 南立面 4F 細微豎向壁柱線條
        for xp in (-7.6, -0.0, 7.6):
            bbm.box((0.55, 0.16, uh), (xp, -pd * 0.5 - 0.06, z_brick_top + 0.34 + uh * 0.5), MAT_WALL)

        # 北立面 4F：3 個半圓拱窗
        for u_a in (-4.8, 0.0, 4.8):
            add_true_arched_window(
                bbm, pw, pd, "+Y", u_a, z_sill=z_brick_top + 0.82, win_w=1.85, win_h=2.20,
                trim_mat=MAT_CREAM, glass_mat=MAT_GLASS, mullion_mat=MAT_MULLION,
            )

        # 4. 屋頂：精準坡度（ridge_h=3.15m，不遮擋後方 5F 高塔白牆，完美對齊 ref_crop_01 & ref_crop_03！）
        add_double_eave_hip_roof(
            bbm, pw, pd, z_base=z_top, ridge_h=3.15, overhang=1.02,
            roof_mat=MAT_ROOF, trim_mat=MAT_WALL, along_axis="y", with_dentils=True,
        )


def _add_inner_tall_tower(
    bbm: BuildingBM,
    side_sgn: float,
    skirt_d: float,
) -> None:
    """建立左右偏北 5 層高塔（比中央長脊與東西方亭高出整整 1.6 層，露出完整 4F 米白牆與 5F 4 連拱窗，對齊 ref_crop_01~03 與衛星圖）。"""
    tw, td = 11.4, 13.4
    z_gf = 4.00
    z_brick_top = 11.40
    z_l4_top = 16.55   # 抬高至 16.55m，使 4F 米白牆與腰線完全清晰露於端亭與長脊屋頂之上！
    z_l5_top = 19.95   # 5F 頂層拱窗簷口高 19.95m
    outer_s = "+X" if side_sgn > 0 else "-X"
    inner_s = "-X" if side_sgn > 0 else "+X"

    with bbm.wing(side_sgn * 21.5, 2.9, 0.0):
        bbm.skirt(tw, td, skirt_d, z_top=0.12, expand=0.12, mat_key=MAT_SKIRT)
        bbm.box((tw, td, z_gf), (0.0, 0.0, z_gf * 0.5), MAT_STONE)
        bbm.cornice(tw, td, z_base=z_gf, h=0.28, overhang=0.24, mat_key=MAT_WALL)
        bbm.box((tw, td, z_brick_top - z_gf), (0.0, 0.0, (z_gf + z_brick_top) * 0.5), MAT_BRICK)
        # 4F 高挑平滑米白過渡層（含角部豎向微突壁柱與中間分隔線，匹配 ref_crop_03）
        h4 = z_l4_top - z_brick_top
        bbm.box((tw, td, h4), (0.0, 0.0, z_brick_top + h4 * 0.5), MAT_WALL)
        for sx_p in (-1.0, 1.0):
            for sy_p in (-1.0, 1.0):
                bbm.box((0.55, 0.55, h4), (sx_p * (tw * 0.5 - 0.22), sy_p * (td * 0.5 - 0.22), z_brick_top + h4 * 0.5), MAT_CREAM)
        bbm.cornice(tw, td, z_base=z_l4_top, h=0.32, overhang=0.32, mat_key=MAT_WALL)
        # 5F 頂層拱窗層（純淨米白＋四面緊湊半圓拱窗）
        h5 = z_l5_top - z_l4_top
        bbm.box((tw, td, h5), (0.0, 0.0, z_l4_top + h5 * 0.5), MAT_WALL)

        # 東/西外立面 5F：精確 4 個緊湊均勻半圓拱窗（ref_crop_01~03）
        for u_a in (-4.45, -1.48, 1.48, 4.45):
            add_true_arched_window(
                bbm, tw, td, outer_s, u_a, z_sill=z_l4_top + 0.78, win_w=1.55, win_h=1.98,
                trim_mat=MAT_CREAM, glass_mat=MAT_GLASS, mullion_mat=MAT_MULLION,
            )
            add_true_arched_window(
                bbm, tw, td, inner_s, u_a, z_sill=z_l4_top + 0.78, win_w=1.55, win_h=1.98,
                trim_mat=MAT_CREAM, glass_mat=MAT_GLASS, mullion_mat=MAT_MULLION,
            )
        # 南/北立面 5F：2 個半圓拱窗
        for s in ("-Y", "+Y"):
            for u_a in (-2.4, 2.4):
                add_true_arched_window(
                    bbm, tw, td, s, u_a, z_sill=z_l4_top + 0.78, win_w=1.60, win_h=1.98,
                    trim_mat=MAT_CREAM, glass_mat=MAT_GLASS, mullion_mat=MAT_MULLION,
                )

        # 頂部雙重簷口鮮紅瓦四坡屋頂（統御全樓天際線！）
        add_double_eave_hip_roof(
            bbm, tw, td, z_base=z_l5_top, ridge_h=2.55, overhang=0.96,
            roof_mat=MAT_ROOF, trim_mat=MAT_WALL, along_axis="y", with_dentils=True,
        )


def _add_central_spine_and_grand_stairs(bbm: BuildingBM, skirt_d: float) -> None:
    """建立中央東西長脊（6 道雙層通高玻璃豎窗＋4F 12 連拱窗）與南側正中二層大台階＋帶天窗暖卡其平頂雨棚。"""
    sw, sd = 35.6, 14.6
    y_center = -0.8
    z_gf = 4.00
    z_brick_top = 11.40
    z_top = 15.10

    with bbm.wing(0.0, y_center, 0.0):
        bbm.skirt(sw, sd, skirt_d, z_top=0.08, expand=0.12, mat_key=MAT_SKIRT)
        # 1F 核心退縮暗牆＋南向左右各 2 個灰石穿透拱廊（中央留出雨棚下方架空大廳車道）
        bbm.box((sw - 0.8, sd - 2.6, z_gf), (0.0, 0.8, z_gf * 0.5), MAT_STONE)
        bbm.box((sw - 2.0, 0.35, z_gf), (0.0, -sd * 0.5 + 1.85, z_gf * 0.5), MAT_RECESS)
        add_open_arch_wall(
            bbm,
            u_start=-sw * 0.5,
            u_end=sw * 0.5,
            z0=0.0,
            z1=z_gf,
            wall_y_or_x=-sd * 0.5 + 0.52,
            thickness=1.04,
            is_y_wall=True,
            arch_spans=[
                (-13.8, 3.8, 1.55),
                (-8.6, 3.8, 1.55),
                (0.0, 9.2, 2.25),   # 雨棚正下方寬大門廳架空跨度
                (8.6, 3.8, 1.55),
                (13.8, 3.8, 1.55),
            ],
            wall_mat=MAT_STONE,
            trim_mat=MAT_WALL,
            segs=10,
        )
        bbm.cornice(sw, sd, z_base=z_gf, h=0.34, overhang=0.34, mat_key=MAT_WALL)

        # 2F-3F 深紅磚主體（z = 4.34 .. 11.40m）
        bh = z_brick_top - (z_gf + 0.34)
        bbm.box((sw, sd, bh), (0.0, 0.0, z_gf + 0.34 + bh * 0.5), MAT_BRICK)
        bbm.cornice(sw, sd, z_base=z_brick_top, h=0.36, overhang=0.36, mat_key=MAT_WALL)

        # 南立面 2F-3F：6 道宏偉雙層通高深色玻璃豎窗（2 左 + 2 中 + 2 右，ref_crop_01 & ref_crop_06！）
        bay_xs = [-13.6, -8.4, -3.1, 3.1, 8.4, 13.6]
        win_w = 3.15
        z_v0, z_v1 = 4.50, 11.10
        z_vm = (z_v0 + z_v1) * 0.5
        vh = z_v1 - z_v0
        y_s = -sd * 0.5

        for bx in bay_xs:
            # 退縮深色反光玻璃幕牆
            bbm.box((win_w, 0.14, vh), (bx, y_s - 0.02, z_vm), MAT_GLASS)
            # 豎向與橫向深炭灰幕牆格柵（3 豎格 × 6 橫格）
            for p in range(4):
                u_m = bx - win_w * 0.5 + win_w * (p / 3.0)
                bbm.box((0.06, 0.18, vh), (u_m, y_s - 0.06, z_vm), MAT_MULLION)
            for q in range(7):
                z_m = z_v0 + vh * (q / 6.0)
                bbm.box((win_w, 0.18, 0.06), (bx, y_s - 0.06, z_m), MAT_MULLION)
            # 窗頂與窗底白石材挑條（ref_crop_06 清晰白楣）
            bbm.box((win_w + 0.42, 0.28, 0.16), (bx, y_s - 0.12, z_v1 + 0.08), MAT_WALL)
            bbm.box((win_w + 0.36, 0.24, 0.14), (bx, y_s - 0.10, z_v0 - 0.06), MAT_WALL)
            # 左右細窄白邊線勾勒紅磚壁柱邊緣
            for su in (-1.0, 1.0):
                bbm.box((0.12, 0.18, vh + 0.12), (bx + su * (win_w * 0.5 + 0.08), y_s - 0.06, z_vm), MAT_WALL)

        # 北立面 2F-3F（朝向內庭）：6 列對稱紅磚窗
        for bx in bay_xs:
            for z_w0, z_w1 in ((4.8, 7.0), (8.2, 10.4)):
                _add_brick_band_window(bbm, sw, sd, "+Y", bx, 2.85, z_w0, z_w1, v_panes=3, h_panes=2)

        # 4F 頂層（z = 11.76 .. 15.10m）：純淨米白拱窗層
        uh = z_top - (z_brick_top + 0.36)
        bbm.box((sw, sd, uh), (0.0, 0.0, z_brick_top + 0.36 + uh * 0.5), MAT_WALL)

        # 南立面 4F：12 連窄半圓拱窗（每道豎窗正上方成對配置 2 拱，附薄米白分隔壁柱！）
        for bx in bay_xs:
            for du in (-0.88, 0.88):
                add_true_arched_window(
                    bbm, sw, sd, "-Y", bx + du, z_sill=z_brick_top + 0.78, win_w=1.22, win_h=2.18,
                    trim_mat=MAT_CREAM, glass_mat=MAT_GLASS, mullion_mat=MAT_MULLION,
                )
            # 每組雙拱之間的細白豎柱
            bbm.box((0.36, 0.22, uh), (bx - 2.60, y_s - 0.08, z_brick_top + 0.36 + uh * 0.5), MAT_WALL)
        bbm.box((0.36, 0.22, uh), (16.20, y_s - 0.08, z_brick_top + 0.36 + uh * 0.5), MAT_WALL)

        # 北立面 4F：10 個半圓拱窗
        for k in range(10):
            u_a = -14.2 + k * (28.4 / 9.0)
            add_true_arched_window(
                bbm, sw, sd, "+Y", u_a, z_sill=z_brick_top + 0.78, win_w=1.45, win_h=2.15,
                trim_mat=MAT_CREAM, glass_mat=MAT_GLASS, mullion_mat=MAT_MULLION,
            )

        # 中央長脊雙重簷口鮮紅瓦四坡屋頂（壓低脊高至 2.45m，凸顯兩側 5F 高塔！）
        add_double_eave_hip_roof(
            bbm, sw, sd, z_base=z_top, ridge_h=2.45, overhang=0.92,
            roof_mat=MAT_ROOF, trim_mat=MAT_WALL, along_axis="x", with_dentils=True,
        )

        # 南側 2F 細緻白色陽台護欄（位於雨棚兩側長窗前方腰線挑沿，ref_crop_06 & ref_crop_07 清晰可見）
        for sx_r in (-1.0, 1.0):
            rx_c = sx_r * 11.2
            bbm.box((11.6, 0.08, 0.08), (rx_c, -sd * 0.5 - 0.30, z_gf + 0.92), MAT_WALL)
            for k in range(11):
                px = rx_c - 5.6 + k * 1.12
                bbm.box((0.05, 0.05, 0.60), (px, -sd * 0.5 - 0.30, z_gf + 0.60), MAT_WALL)

        # 南向入口與架空區淺米灰混凝土前廣場墊板（精確收束於衛星前庭範圍 14.5m，抬升至 z=0.14 零穿地，附草格停車坪！）
        bbm.box((76.0, 14.5, 0.54), (0.0, -sd * 0.5 - 7.1, -0.13), MAT_PLAZA)
        # 東西兩側植草磚生態停車坪（ref_crop_01 & ref_crop_06 標誌性鋪裝肌理）
        for sx_g in (-1.0, 1.0):
            bbm.box((16.5, 8.8, 0.04), (sx_g * 17.5, -sd * 0.5 - 7.4, 0.15), "grass_campus")
            bbm.box((16.9, 9.2, 0.03), (sx_g * 17.5, -sd * 0.5 - 7.4, 0.145), MAT_STONE)

        # =====================================================================
        # 南側正中：二層架空石橋平台 ＋ 雙柱帶天窗暖卡其平頂雨棚 ＋ 正南向雙跑直下大台階
        # （嚴格對齊 ref_crop_06_stairs_se.jpg 與 ref_crop_07_stairs_sw.jpg！）
        # =====================================================================
        y_wall_s = -sd * 0.5  # -7.30
        bridge_w = 9.2        # 收窄橋面，凸顯雨棚左右外挑！
        bridge_d = 6.2
        z_bridge = 4.00
        y_br_end = y_wall_s - bridge_d  # -13.50

        # 1. 二層架空水平到達石橋（下方 0..3.55m 完全架空通透！）
        bbm.box((bridge_w, bridge_d, 0.45), (0.0, y_wall_s - bridge_d * 0.5, z_bridge - 0.225), MAT_PLAZA)
        # 左右灰毛石側樑與花槽欄牆＋分段有機綠籬灌木帶
        for sx in (-1.0, 1.0):
            wx = sx * (bridge_w * 0.5 - 0.36)
            bbm.box((0.74, bridge_d, 1.25), (wx, y_wall_s - bridge_d * 0.5, z_bridge + 0.18), MAT_STONE)
            bbm.box((0.82, bridge_d + 0.06, 0.08), (wx, y_wall_s - bridge_d * 0.5, z_bridge + 0.82), MAT_WALL)
            bbm.box((0.72, bridge_d - 0.15, 0.68), (wx, y_wall_s - bridge_d * 0.5, z_bridge + 1.16), MAT_SHRUB)

        # 2. 兩根貫通修長米白方柱（由地面 z=0 直達雨棚底 z=8.05m，位於橋台前角內側）
        z_canopy_bot = 8.05
        for sx in (-1.0, 1.0):
            cx = sx * 3.85
            cy = y_br_end + 0.55
            bbm.box((0.76, 0.76, z_bridge), (cx, cy, z_bridge * 0.5), MAT_WALL)
            bbm.box((0.96, 0.96, 0.28), (cx, cy, 0.14), MAT_STONE)
            bbm.box((0.74, 0.74, z_canopy_bot - z_bridge), (cx, cy, (z_bridge + z_canopy_bot) * 0.5), MAT_WALL)
            bbm.box((0.94, 0.94, 0.22), (cx, cy, z_canopy_bot - 0.11), MAT_CANOPY)

            for z,w in ((4.32,.86),(7.72,.87),(7.86,1.08)):
                bbm.box((w,w,.11),(cx,cy,z),MAT_CANOPY)
        for j in range(11):
            bbm.box((.064,.14,3.46),((j-5)*.57,y_wall_s-.25,5.74),'mullion_charcoal')
        # 3. 暖卡其砂岩階梯挑簷平頂雨棚（w=11.4m, d=6.9m，明顯寬出橋身）＋中央四坡採光玻璃小天窗
        can_w, can_d = 11.4, 6.9
        can_cy = y_wall_s - can_d * 0.5 + 0.15
        bbm.box((can_w - 0.3, can_d - 0.3, 0.32), (0.0, can_cy, z_canopy_bot + 0.16), MAT_CANOPY)
        bbm.box((can_w, can_d, 0.42), (0.0, can_cy, z_canopy_bot + 0.53), MAT_CANOPY)
        bbm.box((can_w + 0.36, can_d + 0.36, 0.24), (0.0, can_cy, z_canopy_bot + 0.86), MAT_CANOPY)
        z_can_roof = z_canopy_bot + 0.98
        bbm.box((can_w - 0.5, can_d - 0.5, 0.14), (0.0, can_cy, z_can_roof), MAT_ROOF_FLAT)
        for sx in (-1.0, 1.0):
            bbm.box((0.26, can_d - 0.2, 0.50), (sx * (can_w * 0.5 - 0.18), can_cy, z_can_roof + 0.24), MAT_STONE)
        bbm.box((can_w - 0.2, 0.26, 0.50), (0.0, can_cy - can_d * 0.5 + 0.18, z_can_roof + 0.24), MAT_STONE)
        # 中央四坡玻璃採光小天窗（改用半透明淺銀藍玻璃＋白框脊線，ref_crop_07 實景高光還原！）
        sk_w, sk_d, sk_h = 2.4, 3.0, 0.86
        sk_z0 = z_can_roof + 0.08
        mi_gl = bbm.mat_idx("glass_semi_refl")
        sv0 = bbm._new_vert((-sk_w * 0.5, can_cy - sk_d * 0.5, sk_z0))
        sv1 = bbm._new_vert((sk_w * 0.5, can_cy - sk_d * 0.5, sk_z0))
        sv2 = bbm._new_vert((sk_w * 0.5, can_cy + sk_d * 0.5, sk_z0))
        sv3 = bbm._new_vert((-sk_w * 0.5, can_cy + sk_d * 0.5, sk_z0))
        sr0 = bbm._new_vert((0.0, can_cy - sk_d * 0.22, sk_z0 + sk_h))
        sr1 = bbm._new_vert((0.0, can_cy + sk_d * 0.22, sk_z0 + sk_h))
        bbm._make_face((sv0, sv1, sr0), mi_gl)
        bbm._make_face((sv2, sv3, sr1), mi_gl)
        bbm._make_face((sv1, sv2, sr1, sr0), mi_gl)
        bbm._make_face((sv3, sv0, sr0, sr1), mi_gl)
        bbm.box((sk_w + 0.18, sk_d + 0.18, 0.16), (0.0, can_cy, sk_z0), MAT_WALL)
        bbm.box((0.12, sk_d * 0.48, 0.12), (0.0, can_cy, sk_z0 + sk_h + 0.02), MAT_WALL)

        # 4. 正南向雙跑直下宏偉石階（精修寬度 st_w=7.4m，無冗餘中柱，純粹懸空樑式大梯！）
        st_w = 7.4
        n_up = 10
        for k in range(n_up):
            t0 = k / float(n_up)
            t1 = (k + 1) / float(n_up)
            sy = y_br_end - (t0 + t1) * 0.5 * 4.80
            sz = z_bridge - t1 * 2.00
            bbm.box((st_w, 0.52, 0.44), (0.0, sy, sz - 0.18), MAT_PLAZA)
            bbm.box((st_w,.045,.058),(0,sy-.25,sz+.013),MAT_STONE)
        y_mid_c = y_br_end - 5.90
        bbm.box((st_w + 0.3, 2.25, 0.42), (0.0, y_mid_c, 1.79), MAT_PLAZA)
        n_dn = 10
        for k in range(n_dn):
            t0 = k / float(n_dn)
            t1 = (k + 1) / float(n_dn)
            sy = (y_br_end - 7.00) - (t0 + t1) * 0.5 * 4.80
            sz = 2.00 - t1 * 2.00
            bbm.box((st_w, 0.52, max(0.35, sz + 0.55)), (0.0, sy, (sz - 0.55) * 0.5), MAT_PLAZA)

            bbm.box((st_w,.045,.058),(0,sy-.25,sz-.026),MAT_STONE)
        # 階梯兩側順坡毛石欄板牆＋白壓條＋修剪綠籬花槽
        slope_deg = math.degrees(math.atan2(2.00, 4.80))
        flight_len = math.hypot(4.80, 2.00)
        for sx in (-1.0, 1.0):
            wx = sx * (st_w * 0.5 + 0.38)
            bbm.box((0.76, flight_len + 0.25, 1.15), (wx, y_br_end - 2.40, 3.12), MAT_STONE, rot_x_deg=slope_deg)
            bbm.box((0.72, flight_len + 0.15, 0.68), (wx, y_br_end - 2.40, 3.98), MAT_SHRUB, rot_x_deg=slope_deg)
            bbm.box((0.76, 2.35, 1.15), (wx, y_mid_c, 2.15), MAT_STONE)
            bbm.box((0.72, 2.25, 0.68), (wx, y_mid_c, 3.00), MAT_SHRUB)
            # 下跑欄牆 + 綠籬 + 底部落地石墩（確保階梯末端完全實貼廣場，零尖角懸空！）
            bbm.box((0.76, flight_len + 0.25, 1.15), (wx, y_br_end - 9.40, 1.12), MAT_STONE, rot_x_deg=slope_deg)
            bbm.box((0.72, flight_len + 0.15, 0.68), (wx, y_br_end - 9.40, 1.98), MAT_SHRUB, rot_x_deg=slope_deg)
            bbm.box((0.84, 0.95, 1.35), (wx, y_br_end - 11.85, 0.28), MAT_STONE)
            bbm.box((0.76, 0.86, 0.60), (wx, y_br_end - 11.85, 1.18), MAT_SHRUB)


def build_b02b_admin(parent_col: bpy.types.Collection | None = None) -> dict[str, Any]:
    """冪等重建 B02b_Admin 於專屬子集合 `B02b_Admin`（隸屬 `Zone_B_AdminLib`）。"""
    ensure_metric_units()
    init_all_materials(force_update=True)

    b = _load_footprint()
    hide_preview_objects([BUILDING_ID], hide=True)

    if parent_col is None:
        parent_col = get_or_create_collection(PARENT_COLLECTION)

    # 清除舊版直接掛在 Zone_B_AdminLib 下的 B02b_Admin 物件與子集合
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

    # 1. 東西兩端 4 層方亭（1F 真實架空灰石拱廊＋2-3F 深紅磚牆＋4F 米白拱窗＋高坡紅瓦頂）
    for sgn in (-1.0, 1.0):
        _add_end_pavilion(bbm, side_sgn=sgn, skirt_d=skirt_d)

    # 2. 左右偏北 5 層高塔（比端亭與長脊高 1 層，東西 4 連半圓拱窗）
    for sgn in (-1.0, 1.0):
        _add_inner_tall_tower(bbm, side_sgn=sgn, skirt_d=skirt_d)

    # 3. 中央東西長脊（6 道雙層通高豎窗＋4F 12 連拱窗）＋南側二層大台階與帶天窗暖卡其平頂雨棚
    _add_central_spine_and_grand_stairs(bbm, skirt_d=skirt_d)

    bx, by, bz = float(b["x"]), float(b["y"]), float(b["base_z"])
    rot_z = float(b["rotation_z"])
    obj = bbm.finalize(
        name=BUILDING_ID,
        collection=sub_col,
        location=(bx, by, bz),
        rotation_z_deg=rot_z,
    )

    return {
        "id": BUILDING_ID,
        "collection": sub_col.name,
        "object": obj.name,
        "faces": len(obj.data.polygons),
        "verts": len(obj.data.vertices),
    }


if __name__ == "__main__":
    print(build_b02b_admin())
