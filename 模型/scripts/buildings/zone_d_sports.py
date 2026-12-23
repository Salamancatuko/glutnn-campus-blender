"""階段三分區建築量產：Zone_D（體育與其他建築群 `Zone_D_SportsOther`）。

包含 4 棟建築（資料嚴格讀取自 `開發文檔/footprints.json` v2.0）：
- `D01_Gymnasium`：體育館（白灰立面、壁柱、藍灰裙板、中央玻璃中庭、淺拱形直立鎖邊金屬屋頂、4.5m 石材裙腳）
- `D02_Stadium_WestStand`：體育場西看台與主席台（朝東 +X、10 階藍座看台、4 條紅橘階梯走道、中央懸挑平頂主席台與玻璃轉播室）
- `D03_Stadium_NorthStand`：體育場北側弧形看台（依 `arc_params` 建構 8 階弧形藍座看台、3 條紅橘徑向階梯走道、後牆與裙腳）
- `D04_CommandCenter`：校區建設指揮部（2F 條形建築、藍灰腰線與裙板、四面規則窗洞、北向入口雨棚門廊、紅瓦廡殿頂）

僅使用 `common.building_kit.BuildingBM` 與 `common.materials.MATERIAL_SPECS` 既有材質鍵值。
"""

from __future__ import annotations

import math

import bpy

from common.building_kit import BuildingBM, hide_preview_objects, load_zone_buildings
from common.materials import init_all_materials
from common.mesh_utils import ensure_metric_units, reset_collection

COLLECTION_NAME = "Zone_D_SportsOther"


# ---------------------------------------------------------------------------
# D01_Gymnasium 輔助：淺拱形直立鎖邊屋頂、端山牆與立面壁柱開窗
# ---------------------------------------------------------------------------

def _vault_z(y: float, hd: float, z_eave: float, vault_h: float) -> float:
    """計算半弦長 hd、拱高 vault_h 之圓弧拱頂於座標 y 處的底面標高。"""
    r_arc = (hd * hd + vault_h * vault_h) / (2.0 * vault_h)
    z_center = z_eave + vault_h - r_arc
    dy = min(abs(y), hd)
    return z_center + math.sqrt(max(0.0, r_arc * r_arc - dy * dy))


def _add_prism_strip(
    bb: BuildingBM,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0_bot: float,
    z1_bot: float,
    z0_top: float,
    z1_top: float,
    top_mat: str,
    bot_mat: str,
    side_mat: str,
) -> None:
    """建立沿 Y 方向延伸之單段六面稜柱薄片（供拱頂殼層、鎖邊肋與山牆封口）。"""
    mi_top = bb.mat_idx(top_mat)
    mi_bot = bb.mat_idx(bot_mat)
    mi_side = bb.mat_idx(side_mat)

    v_l0b = bb._new_vert((x0, y0, z0_bot))
    v_l1b = bb._new_vert((x0, y1, z1_bot))
    v_r0b = bb._new_vert((x1, y0, z0_bot))
    v_r1b = bb._new_vert((x1, y1, z1_bot))

    v_l0t = bb._new_vert((x0, y0, z0_top))
    v_l1t = bb._new_vert((x0, y1, z1_top))
    v_r0t = bb._new_vert((x1, y0, z0_top))
    v_r1t = bb._new_vert((x1, y1, z1_top))

    # 頂面與底面
    bb._make_face((v_l0t, v_r0t, v_r1t, v_l1t), mi_top)
    bb._make_face((v_l1b, v_r1b, v_r0b, v_l0b), mi_bot)
    # 左右端面 (-X / +X)
    bb._make_face((v_l1b, v_l0b, v_l0t, v_l1t), mi_side)
    bb._make_face((v_r0b, v_r1b, v_r1t, v_r0t), mi_side)
    # 前後端面 (-Y / +Y)
    bb._make_face((v_l0b, v_r0b, v_r0t, v_l0t), mi_side)
    bb._make_face((v_r1b, v_l1b, v_l1t, v_r1t), mi_side)


def _add_gym_long_facade(
    bb: BuildingBM,
    w: float,
    d: float,
    floors: int,
    floor_h: float,
    total_h: float,
    sgn: float,
) -> None:
    """建構體育館南 (-1) / 北 (+1) 主立面：轉角量體、壁柱、藍灰裙板窗帶與中央玻璃中庭。"""
    wc = sgn * d * 0.5
    atrium_hw = 6.8
    corner_w = 5.6

    # 1. 兩端突出轉角量體墩柱
    for sx in (-1.0, 1.0):
        cx = sx * (w * 0.5 - corner_w * 0.5)
        bb.box((corner_w, 0.56, total_h), (cx, wc + sgn * 0.24, total_h * 0.5), "wall_white_gray")
        bb.box(
            (corner_w + 0.14, 0.66, 0.90),
            (cx, wc + sgn * 0.26, 0.65),
            "stone_ashlar_gray",
        )
        # 轉角細長雙豎窗（模擬實景轉角垂直採光槽）
        for sub_x in (-1.15, 1.15):
            wx = cx + sub_x
            bb.box((1.05, 0.10, total_h - 3.2), (wx, wc + sgn * 0.50, 1.2 + (total_h - 3.2) * 0.5), "accent_blue_gray")
            for r in range(floors):
                zf0 = r * floor_h
                bb.box((0.76, 0.08, floor_h * 0.54), (wx, wc + sgn * 0.58, zf0 + floor_h * 0.54), "glass_semi_refl")

    # 2. 左右兩翼節奏感壁柱與雙連窗跨（每翼 4 跨）
    wing_in = atrium_hw
    wing_out = w * 0.5 - corner_w
    wing_span = wing_out - wing_in
    n_bays = 4
    bay_w = wing_span / n_bays
    pilaster_w = 0.86

    for sx in (-1.0, 1.0):
        x_start = sx * wing_in
        for bi in range(1, n_bays + 1):
            px = x_start + sx * (bi * bay_w)
            bb.box((pilaster_w, 0.50, total_h), (px, wc + sgn * 0.23, total_h * 0.5), "wall_white_gray")
            # 柱腳石材包邊
            bb.box((pilaster_w + 0.12, 0.58, 0.90), (px, wc + sgn * 0.25, 0.65), "stone_ashlar_gray")

        for bi in range(n_bays):
            bx = x_start + sx * ((bi + 0.5) * bay_w)
            inner_w = bay_w - pilaster_w
            for r in range(floors):
                zf0 = r * floor_h
                # 藍灰窗下裙板帶
                sp_h = 1.20 if r == 0 else 1.28
                sp_z = zf0 + (0.95 if r == 0 else 0.08) + sp_h * 0.5
                bb.box((inner_w + 0.06, 0.18, sp_h), (bx, wc + sgn * 0.09, sp_z), "accent_blue_gray")

                # 該層窗洞背景與雙開窗（頂層止於百葉帶下方）
                win_z0 = zf0 + (2.15 if r == 0 else 1.36)
                win_z1 = (total_h - 1.48) if r == floors - 1 else (zf0 + floor_h - 0.58)
                win_h = max(1.6, win_z1 - win_z0)
                win_zm = (win_z0 + win_z1) * 0.5

                bb.box((inner_w - 0.20, 0.08, win_h + 0.10), (bx, wc + sgn * 0.04, win_zm), "window_dark_recess")
                pair_w = (inner_w - 0.68) * 0.5
                for sub_u in (-1.0, 1.0):
                    wx = bx + sub_u * (pair_w * 0.5 + 0.16)
                    bb.box((pair_w, 0.06, win_h - 0.12), (wx, wc + sgn * 0.09, win_zm), "glass_semi_refl")
                    # 窗框水平中橫桿與豎中梃
                    bb.box((pair_w + 0.04, 0.10, 0.08), (wx, wc + sgn * 0.11, win_zm + 0.22), "metal_dark_gray")
                    bb.box((0.07, 0.10, win_h - 0.08), (wx, wc + sgn * 0.11, win_zm), "metal_dark_gray")

    # 3. 中央高挑玻璃中庭入口（X in [-6.8, +6.8]）
    for sx in (-1.0, 1.0):
        px = sx * atrium_hw
        bb.box((1.24, 0.84, total_h), (px, wc + sgn * 0.36, total_h * 0.5), "wall_white_gray")
        bb.box((1.38, 0.94, 0.92), (px, wc + sgn * 0.38, 0.66), "stone_ashlar_gray")

    atrium_clear_w = atrium_hw * 2.0 - 1.24
    # 中庭暗色退縮背板
    bb.box((atrium_clear_w, 0.12, 11.45), (0.0, wc + sgn * 0.06, 5.75), "window_dark_recess")
    # 挑高半反射玻璃幕牆
    bb.box((atrium_clear_w - 0.36, 0.08, 11.00), (0.0, wc + sgn * 0.16, 5.70), "glass_semi_refl")

    # 幕牆豎向與橫向金屬梃
    n_mull = 5
    for mi in range(n_mull + 1):
        mx = -(atrium_clear_w - 0.44) * 0.5 + mi * ((atrium_clear_w - 0.44) / n_mull)
        bb.box((0.12, 0.16, 11.10), (mx, wc + sgn * 0.22, 5.70), "metal_dark_gray")
    for hz in (2.85, 5.20, 7.60, 9.85, 11.20):
        bb.box((atrium_clear_w - 0.28, 0.16, 0.12), (0.0, wc + sgn * 0.22, hz), "metal_dark_gray")

    # 入口雨棚（懸挑於 Z = 4.55m）
    canopy_d = 2.5
    bb.box((atrium_clear_w + 0.60, canopy_d, 0.30), (0.0, wc + sgn * (canopy_d * 0.5 + 0.10), 4.55), "accent_blue_gray")
    bb.box((atrium_clear_w + 0.72, canopy_d + 0.10, 0.14), (0.0, wc + sgn * (canopy_d * 0.5 + 0.10), 4.72), "wall_white_gray")
    for sx in (-1.0, 1.0):
        bb.box((0.36, 0.36, 4.35), (sx * 4.4, wc + sgn * 2.25, 2.22), "wall_white_gray")

    # 入口三階石材台階
    for si in range(3):
        sd = 2.7 - si * 0.55
        sz = -0.05 + si * 0.14
        bb.box((atrium_clear_w + 1.4 - si * 0.4, sd, 0.16), (0.0, wc + sgn * (sd * 0.5 + 0.05), sz + 0.08), "stone_ashlar_gray")

    for j in range(1,8):
        bb.box((14.4,.43,3.2),(0,wc+sgn*(2.55+j*.41),-1.47-j*.145),'stone_ashlar_gray')
    for x in (-6.45,6.45):
        for j in range(5):
            bb.box((.078,.078,1.03),(x,wc+sgn*(2.5+j*.73),.58-j*.255),'metal_stainless')
        bb.box((.09,3.22,.095),(x,wc+sgn*3.96,.56),'metal_stainless',rot_x_deg=-19.4*sgn)
    for x in (-26,-20,-14,-9,9,14,20,26):
        bb.box((3.66,.18,.67),(x,wc+sgn*.56,13.61),'glass_arch_dark')
    for x in (-28,-22,-16,-10,10,16,22,28):
        for dx in (-1.3,1.3):
            bb.box((.112,.24,10.1),(x+dx,wc+sgn*.49,6.5),'wall_white_gray')
    bb.box((2.2,.22,3.58),(0,wc+sgn*.72,11.29),'canopy_sandstone')
    for i in range(9):
        bb.box((.2,.42,.56),((i-4)*.6,wc+sgn*.43,13.69),'wall_white_gray')
    # 中庭上方牌匾 frieze 帶（Z = 11.45 .. 13.94，止於簷口下方防共面）
    bb.box((atrium_clear_w + 0.16, 0.30, 2.48), (0.0, wc + sgn * 0.15, 12.70), "accent_blue_gray")
    bb.box((5.2, 0.44, 2.00), (0.0, wc + sgn * 0.34, 12.70), "wall_white_gray")
    bb.box((4.4, 0.12, 1.38), (0.0, wc + sgn * 0.58, 12.70), "stone_ashlar_gray")

    # 4. 兩翼頂層百葉女兒牆節奏細肋帶（Z = 13.10 .. 13.96）
    frieze_h = 0.86
    frieze_z = total_h - 0.87
    for sx in (-1.0, 1.0):
        fx = sx * (wing_in + wing_span * 0.5)
        bb.box((wing_span, 0.18, frieze_h), (fx, wc + sgn * 0.09, frieze_z), "accent_blue_gray")
        n_fins = 18
        for fi in range(n_fins + 1):
            fin_x = sx * (wing_in + 0.4 + fi * ((wing_span - 0.8) / n_fins))
            bb.box((0.20, 0.32, frieze_h), (fin_x, wc + sgn * 0.18, frieze_z), "wall_white_gray")


def _build_d01_gymnasium(b: dict, col: bpy.types.Collection) -> bpy.types.Object:
    w = float(b["width"])          # 74.0
    d = float(b["depth"])          # 37.5
    floors = int(b["floors"])      # 3
    floor_h = float(b["floor_height"])  # 4.8
    skirt_depth = float(b.get("skirt_depth", 4.5))
    total_h = floors * floor_h     # 14.4

    bb = BuildingBM()

    # 深灰毛石裙腳（4.5m 防坡地懸空）
    bb.skirt(w, d, skirt_depth, z_top=0.22, expand=0.25, mat_key="stone_base_gray")

    # 主體白灰混凝土量體與底層石材勒腳
    bb.box((w, d, total_h), (0.0, 0.0, total_h * 0.5), "wall_white_gray")
    bb.box((w + 0.16, d + 0.16, 0.90), (0.0, 0.0, 0.65), "stone_ashlar_gray")

    # 頂部通長簷口線腳
    bb.cornice(w, d, total_h - 0.42, h=0.46, overhang=0.42, mat_key="wall_white_gray", stepped=True)

    # 南北雙向主立面（壁柱 + 藍灰裙板 + 中央高挑玻璃中庭）
    _add_gym_long_facade(bb, w, d, floors, floor_h, total_h, sgn=-1.0)
    _add_gym_long_facade(bb, w, d, floors, floor_h, total_h, sgn=1.0)

    # 東西端山牆立面（與主立面呼應之壁柱、藍灰裙板與玻璃窗跨）
    for side in ("-X", "+X"):
        bb.facade_windows(
            w,
            d,
            z_start=0.25,
            floors=floors,
            floor_h=(total_h - 1.35) / floors,
            side=side,
            bay_target=5.4,
            win_w_ratio=0.62,
            win_h_ratio=0.52,
            sill_ratio=0.30,
            frame_mat="wall_white_gray",
            glass_mat="glass_semi_refl",
            spandrel_mat="accent_blue_gray",
            pilaster_mat="wall_white_gray",
            pilaster_every=1,
            edge_margin=2.2,
        )

    # 淺拱形直立鎖邊金屬屋頂（沿 depth 彎曲，12 段）
    over_x = 1.15
    over_y = 1.45
    roof_w = w + over_x * 2.0
    roof_d = d + over_y * 2.0
    hw = roof_w * 0.5
    hd = roof_d * 0.5
    z_eave = total_h + 0.04
    vault_h = 3.45
    roof_t = 0.34
    segs = 24

    ys = [-hd + roof_d * (i / segs) for i in range(segs + 1)]
    zs_bot = [_vault_z(y, hd, z_eave, vault_h) for y in ys]
    zs_top = [z + roof_t for z in zs_bot]

    for i in range(segs):
        _add_prism_strip(
            bb,
            -hw,
            hw,
            ys[i],
            ys[i + 1],
            zs_bot[i],
            zs_bot[i + 1],
            zs_top[i],
            zs_top[i + 1],
            top_mat="roof_metal_lightblue",
            bot_mat="wall_white_gray",
            side_mat="wall_white_gray",
        )

    # 屋面直立鎖邊細肋（沿 X 方向等距排列）
    n_ribs = 38
    rib_half_w = 0.036
    rib_h = 0.042
    for ri in range(n_ribs + 1):
        rx = (-hw + 1.2) + ri * ((roof_w - 2.4) / n_ribs)
        for i in range(segs):
            _add_prism_strip(
                bb,
                rx - rib_half_w,
                rx + rib_half_w,
                ys[i],
                ys[i + 1],
                zs_top[i] - 0.02,
                zs_top[i + 1] - 0.02,
                zs_top[i] + rib_h,
                zs_top[i + 1] + rib_h,
                top_mat="metal_stainless",
                bot_mat="roof_metal_lightblue",
                side_mat="metal_stainless",
            )

    # 中央屋脊收邊條
    z_ridge_top = _vault_z(0.0, hd, z_eave, vault_h) + roof_t
    bb.box((roof_w + 0.12, 0.42, 0.16), (0.0, 0.0, z_ridge_top + 0.07), "metal_stainless")

    # 南北出簷白灰封邊板（Fascia）
    for sy in (-1.0, 1.0):
        bb.box(
            (roof_w + 0.10, 0.36, 0.56),
            (0.0, sy * (hd - 0.12), z_eave + 0.16),
            "wall_white_gray",
        )

    # 東西端山牆封口（Tympanum）＋拱形出簷包邊＋上部採光玻璃帶
    whw = w * 0.5
    whd = d * 0.5
    g_ys = [-whd + d * (i / segs) for i in range(segs + 1)]
    g_z_tops = [_vault_z(y, hd, z_eave, vault_h) + 0.08 for y in g_ys]

    for sx in (-1.0, 1.0):
        gx0 = sx * (whw - 0.36) if sx > 0 else -whw
        gx1 = sx * whw if sx > 0 else -(whw - 0.36)
        # 封閉山牆體
        for i in range(segs):
            _add_prism_strip(
                bb,
                gx0,
                gx1,
                g_ys[i],
                g_ys[i + 1],
                total_h - 0.06,
                total_h - 0.06,
                g_z_tops[i],
                g_z_tops[i + 1],
                top_mat="wall_white_gray",
                bot_mat="wall_white_gray",
                side_mat="wall_white_gray",
            )

        # 山牆外緣拱形包邊（Bargeboard）
        bx0 = sx * (hw - 0.28) if sx > 0 else -hw
        bx1 = sx * hw if sx > 0 else -(hw - 0.28)
        for i in range(segs):
            _add_prism_strip(
                bb,
                bx0,
                bx1,
                ys[i],
                ys[i + 1],
                zs_bot[i] - 0.22,
                zs_bot[i + 1] - 0.22,
                zs_top[i] + 0.06,
                zs_top[i + 1] + 0.06,
                top_mat="wall_white_gray",
                bot_mat="wall_white_gray",
                side_mat="wall_white_gray",
            )

        # 山牆上部拱形採光高窗帶（Y in [-11.0, +11.0]）
        cl_half = 11.0
        cl_segs = 8
        cl_ys = [-cl_half + (cl_half * 2.0) * (i / cl_segs) for i in range(cl_segs + 1)]
        out_x = sx * (whw + 0.06)
        in_x = sx * (whw - 0.02)
        wx0, wx1 = (min(in_x, out_x), max(in_x, out_x))
        for i in range(cl_segs):
            zt0 = _vault_z(cl_ys[i], hd, z_eave, vault_h) - 0.42
            zt1 = _vault_z(cl_ys[i + 1], hd, z_eave, vault_h) - 0.42
            zb = total_h + 0.22
            if zt0 > zb + 0.25 and zt1 > zb + 0.25:
                _add_prism_strip(
                    bb,
                    wx0,
                    wx1,
                    cl_ys[i],
                    cl_ys[i + 1],
                    zb,
                    zb,
                    zt0,
                    zt1,
                    top_mat="wall_white_gray",
                    bot_mat="wall_white_gray",
                    side_mat="glass_semi_refl",
                )
        # 高窗豎向窗框分格
        for cy in cl_ys:
            zt = _vault_z(cy, hd, z_eave, vault_h) - 0.36
            zb = total_h + 0.16
            if zt > zb + 0.25:
                bb.box(
                    (0.18, 0.18, zt - zb),
                    (sx * (whw + 0.08), cy, (zt + zb) * 0.5),
                    "wall_white_gray",
                )

    return bb.finalize(
        name=b["id"],
        collection=col,
        location=(float(b["x"]), float(b["y"]), float(b["base_z"])),
        rotation_z_deg=float(b.get("rotation_z", 0.0)),
    )


# ---------------------------------------------------------------------------
# D02_Stadium_WestStand：西看台與中央主席台（朝東 +X）
# ---------------------------------------------------------------------------

def _build_d02_west_stand(b: dict, col: bpy.types.Collection, *, n_tiers: int = 10) -> bpy.types.Object:
    w = float(b["width"])          # 13.0 (X: -6.5 .. +6.5)
    d = float(b["depth"])          # 70.0 (Y: -35.0 .. +35.0)
    skirt_depth = float(b.get("skirt_depth", 3.0))
    hw = w * 0.5                   # 6.5
    hd = d * 0.5                   # 35.0

    bb = BuildingBM()

    # 基礎石材裙腳
    bb.skirt(w, d, skirt_depth, z_top=0.14, expand=0.22, mat_key="stone_base_gray")

    # 整體底部混凝土墊層
    bb.box((w, d, 0.16), (0.0, 0.0, 0.08), "wall_white_gray")

    # 西側實心混凝土後牆（X: -6.5 .. -5.5，含頂部壓頂石與外側壁柱）
    back_t = 1.0
    back_h = 5.95
    bb.box((back_t, d, back_h), (-hw + back_t * 0.5, 0.0, back_h * 0.5), "wall_white_gray")
    bb.box((back_t + 0.18, d + 0.16, 0.22), (-hw + back_t * 0.5, 0.0, back_h + 0.11), "stone_ashlar_gray")
    for pi in range(11):
        py = -hd + 1.2 + pi * ((d - 2.4) / 10.0)
        bb.box((0.36, 0.52, back_h), (-hw - 0.14, py, back_h * 0.5), "wall_white_gray")

    # 南北看台翼參數：10 階藍座自 X=+6.5 (Z=0.4m) 升至 X=-5.5 (Z=5.2m)
    x_front = hw                   # +6.5
    x_back = -hw + back_t          # -5.5
    x_span = x_front - x_back      # 12.0
    assert n_tiers > 1
    tier_dx = x_span / n_tiers     # 1.20
    z_tier_min = 0.40
    z_tier_max = 5.20
    tier_dz = (z_tier_max - z_tier_min) / (n_tiers - 1)

    vip_hy = min(10.0, hd * 0.36)
    aisle_w = 1.65
    cheek_t = 0.40

    # 兩端封閉階梯狀側擋牆（Cheek walls）
    for sy in (-1.0, 1.0):
        cy = sy * (hd - cheek_t * 0.5)
        for ti in range(n_tiers):
            tx = x_front - (ti + 0.5) * tier_dx
            tz_top = z_tier_min + ti * tier_dz + 0.48
            bb.box((tier_dx + 0.02, cheek_t, tz_top), (tx, cy, tz_top * 0.5), "wall_white_gray")

    # 4 條紅橘階梯走道 Y 範圍（兩翼各於外側與緊鄰主席台處，保留 0.02m 淨隙防共面）
    wing_outer = hd - cheek_t - 0.02  # 34.56
    wing_inner = vip_hy + 0.02        # 11.02
    aisle_ranges = [
        (-wing_outer, -wing_outer + aisle_w),      # 南外走道
        (-wing_inner - aisle_w, -wing_inner),      # 南內走道（鄰主席台）
        (wing_inner, wing_inner + aisle_w),        # 北內走道（鄰主席台）
        (wing_outer - aisle_w, wing_outer),        # 北外走道
    ]
    blue_ranges = [
        (-wing_outer + aisle_w + 0.02, -wing_inner - aisle_w - 0.02),
        (wing_inner + aisle_w + 0.02, wing_outer - aisle_w - 0.02),
    ]

    # 建構藍座看台階梯（混凝土下部＋寶藍座椅面板）
    for y0, y1 in blue_ranges:
        span_y = y1 - y0
        cy = (y0 + y1) * 0.5
        for ti in range(n_tiers):
            tx = x_front - (ti + 0.5) * tier_dx
            zt = z_tier_min + ti * tier_dz
            # 下部實心支撐（無鏤空）
            sub_h = max(0.08, zt - 0.22)
            bb.box((tier_dx, span_y, sub_h), (tx, cy, sub_h * 0.5), "wall_white_gray")
            for j in range(int(span_y/.55)):
                bb.box((.42,.49,.105),(tx-.15,y0+.29+j*.55,zt+.044),'stand_blue')
            # 寶藍座椅階面
            bb.box((tier_dx + 0.03, span_y, 0.22), (tx + 0.015, cy, zt - 0.11), "stand_blue")

        # 看台前緣低矮白灰矮牆與不鏽鋼護欄
        bb.box((0.26, span_y, 0.48), (x_front + 0.04, cy, 0.24), "wall_white_gray")
        bb.box((0.06, span_y, 0.06), (x_front + 0.06, cy, 1.05), "metal_stainless")
        n_posts = max(3, int(round(span_y / 3.2)))
        for pi in range(n_posts + 1):
            py = y0 + pi * (span_y / n_posts)
            bb.box((0.06, 0.06, 0.58), (x_front + 0.06, py, 0.76), "metal_stainless")

    # 建構 4 條紅橘階梯走道（抬高 +0.03m 且略前突，徹底杜絕 Z-fighting）
    n_aisle_steps = n_tiers * 2
    step_dx = x_span / n_aisle_steps
    for y0, y1 in aisle_ranges:
        span_y = y1 - y0
        cy = (y0 + y1) * 0.5
        for si in range(n_aisle_steps):
            ti_f = (si / (n_aisle_steps - 1)) * (n_tiers - 1)
            zt = z_tier_min + ti_f * tier_dz + 0.03
            sx = x_front - (si + 0.5) * step_dx + 0.02
            bb.box((step_dx, span_y, zt), (sx, cy, zt * 0.5), "track_red")

    # -----------------------------------------------------------------------
    # 中央挑高主席台 / VIP 轉播室（Y in [-11.0, +11.0]）
    # -----------------------------------------------------------------------
    vip_w_y = vip_hy * 2.0         # 22.0
    # 前部低平台與入口踏步（與底座無縫銜接）
    bb.box((1.7, vip_w_y, 0.44), (5.75, 0.0, 0.22), "stone_ashlar_gray")
    bb.box((0.90, 5.4, 0.24), (x_front + 0.45, 0.0, 0.12), "stone_ashlar_gray")

    # 下層主席台實心底座 (Z = 0.0 .. 3.5m)
    pod_h = 3.50
    pod_x0 = -hw
    pod_x1 = 4.90
    pod_w = pod_x1 - pod_x0
    pod_cx = (pod_x0 + pod_x1) * 0.5
    bb.box((pod_w, vip_w_y, pod_h), (pod_cx, 0.0, pod_h * 0.5), "wall_white_gray")
    # 下層前立面藍灰裝飾腰帶與中央入口門洞
    bb.box((0.14, vip_w_y - 0.8, 0.46), (pod_x1 + 0.05, 0.0, 3.15), "accent_blue_gray")
    bb.box((0.16, 4.6, 2.70), (pod_x1 + 0.04, 0.0, 1.48), "window_dark_recess")
    bb.box((0.10, 4.2, 2.52), (pod_x1 + 0.09, 0.0, 1.48), "glass_semi_refl")
    bb.box((0.12, 0.10, 2.56), (pod_x1 + 0.11, 0.0, 1.48), "metal_dark_gray")
    # 下層兩側對稱觀禮窗
    for sy in (-1.0, 1.0):
        bb.box((0.14, 4.8, 1.45), (pod_x1 + 0.04, sy * 6.5, 1.95), "window_dark_recess")
        bb.box((0.08, 4.4, 1.30), (pod_x1 + 0.08, sy * 6.5, 1.95), "glass_semi_refl")
    # 主席台前護欄
    bb.box((0.06, vip_w_y - 5.6, 0.06), (x_front - 0.04, -5.8, 1.08), "metal_stainless")
    bb.box((0.06, vip_w_y - 5.6, 0.06), (x_front - 0.04, 5.8, 1.08), "metal_stainless")

    # 上層轉播室與玻璃觀禮牆 (Z = 3.5 .. 6.75m)
    box_z0 = pod_h
    box_h = 3.25
    box_zm = box_z0 + box_h * 0.5
    # 後牆與側翼牆
    bb.box((1.10, vip_w_y, box_h), (-hw + 0.55, 0.0, box_zm), "wall_white_gray")
    for sy in (-1.0, 1.0):
        bb.box((11.0, 0.85, box_h), (-hw + 5.5, sy * (vip_hy - 0.425), box_zm), "wall_white_gray")
    # 內凹暗色轉播室背襯
    bb.box((0.40, vip_w_y - 1.9, box_h - 0.30), (3.45, 0.0, box_zm), "window_dark_recess")
    # 東向 (+X) 寬幅半反射玻璃觀禮幕牆
    glass_w_y = vip_w_y - 2.0
    bb.box((0.08, glass_w_y, box_h - 0.42), (4.05, 0.0, box_zm + 0.05), "glass_semi_refl")
    # 玻璃窗框豎梃與橫檔
    n_vip_mull = 7
    for mi in range(n_vip_mull + 1):
        my = -glass_w_y * 0.5 + mi * (glass_w_y / n_vip_mull)
        bb.box((0.14, 0.10, box_h - 0.36), (4.10, my, box_zm + 0.05), "metal_dark_gray")
    bb.box((0.14, glass_w_y + 0.12, 0.12), (4.10, 0.0, box_z0 + 0.92), "metal_dark_gray")
    bb.box((0.14, glass_w_y + 0.12, 0.12), (4.10, 0.0, box_z0 + box_h - 0.22), "metal_dark_gray")
    # 西側面向指揮部之轉播室後窗
    bb.facade_windows(
        w,
        vip_w_y - 1.6,
        z_start=box_z0,
        floors=1,
        floor_h=box_h,
        side="-X",
        bay_target=3.4,
        win_w_ratio=0.64,
        win_h_ratio=0.50,
        sill_ratio=0.28,
        frame_mat="wall_white_gray",
        glass_mat="glass_semi_refl",
        edge_margin=1.4,
    )

    # 懸挑平頂屋面板（Z = 7.0m 處，`roof_flat_gray`＋白灰四邊封板與女兒牆壓邊）
    roof_x0 = -hw - 0.65
    roof_x1 = x_front + 0.45
    roof_wx = roof_x1 - roof_x0
    roof_cx = (roof_x0 + roof_x1) * 0.5
    roof_wy = vip_w_y + 1.80
    roof_z = 7.00
    bb.box((roof_wx, roof_wy, 0.36), (roof_cx, 0.0, roof_z - 0.02), "roof_flat_gray")
    for sy in (-1,1):
        bb.box((.35,.37,3.86),(4.75,sy*9.53,5.21),'wall_white_gray',rot_y_deg=30)
        for j in range(n_tiers+1):
            bb.box((.053,.062,1.04),(x_front-(j+.1)*tier_dx,sy*11.61,.85+j*4.9/n_tiers),'metal_stainless')
        bb.box((12.64,.065,.083),(.53,sy*11.61,3.82),'metal_stainless',rot_y_deg=23.4)
    for x in (-5.7,5.7):
        bb.box((.24,roof_wy,.23),(x,0,7.32),'stone_base_gray')
    # 白灰簷口底板與四週封邊（Fascia）
    bb.box((roof_wx + 0.08, roof_wy + 0.08, 0.10), (roof_cx, 0.0, roof_z - 0.22), "wall_white_gray")
    fascia_h = 0.50
    bb.box((roof_wx + 0.16, 0.18, fascia_h), (roof_cx, -roof_wy * 0.5, roof_z + 0.02), "wall_white_gray")
    bb.box((roof_wx + 0.16, 0.18, fascia_h), (roof_cx, roof_wy * 0.5, roof_z + 0.02), "wall_white_gray")
    bb.box((0.18, roof_wy - 0.18, fascia_h), (roof_x0, 0.0, roof_z + 0.02), "wall_white_gray")
    bb.box((0.18, roof_wy - 0.18, fascia_h), (roof_x1, 0.0, roof_z + 0.02), "wall_white_gray")

    return bb.finalize(
        name=b["id"],
        collection=col,
        location=(float(b["x"]), float(b["y"]), float(b["base_z"])),
        rotation_z_deg=float(b.get("rotation_z", 0.0)),
    )


# ---------------------------------------------------------------------------
# D03_Stadium_NorthStand：北側弧形看台（嚴格依 arc_params 建構）
# ---------------------------------------------------------------------------

def _build_d03_north_stand(b: dict, col: bpy.types.Collection, *, n_tiers: int = 8) -> bpy.types.Object:
    arc = b["arc_params"]
    r_in = float(arc["inner_radius"])            # 42.0
    r_out = float(arc["outer_radius"])           # 54.0
    a0 = float(arc["start_angle_deg"])           # 32.0
    a1 = float(arc["end_angle_deg"])             # 148.0
    segs = int(arc["segments"])                  # 16
    skirt_depth = float(b.get("skirt_depth", 3.0))
    total_h = float(b["floors"]) * float(b["floor_height"])  # 4.2

    bb = BuildingBM()

    # 1. 弧形 3.0m 深灰毛石基礎裙腳（角度寬度依弧半徑動態換算，相容淺弧與深弧）
    r_mid = 0.5 * (r_in + r_out)
    cheek_deg = math.degrees(0.55 / max(10.0, r_mid))
    aisle_deg = math.degrees(1.90 / max(10.0, r_mid))
    ang_pad = math.degrees(0.04 / max(10.0, r_mid))

    bb.arc_tier(
        r_in - 0.28,
        r_out + 0.28,
        a0 - cheek_deg * 1.1,
        a1 + cheek_deg * 1.1,
        segs,
        -skirt_depth,
        0.08,
        "stone_base_gray",
    )

    # 2. 外側弧形混凝土後牆與壓頂石 (r_out - 0.8 .. r_out, Z = 0.0 .. 4.2m)
    r_wall_in = r_out - 0.80
    bb.arc_tier(r_wall_in, r_out, a0 - cheek_deg, a1 + cheek_deg, segs, 0.0, total_h, "wall_white_gray")
    bb.arc_tier(
        r_wall_in - 0.08,
        r_out + 0.08,
        a0 - cheek_deg * 1.05,
        a1 + cheek_deg * 1.05,
        segs,
        total_h,
        total_h + 0.18,
        "stone_ashlar_gray",
    )

    # 兩端封閉徑向收邊矮牆
    for ea0, ea1 in ((a0 - cheek_deg, a0 - ang_pad), (a1 + ang_pad, a1 + cheek_deg)):
        bb.arc_tier(r_in - 0.10, r_out, ea0, ea1, 1, 0.0, total_h * 0.96, "wall_white_gray")

    # 3. 弧形低矮前緣護墩 (r_in - 0.18 .. r_in + 0.02) 與不鏽鋼安全欄杆
    bb.arc_tier(r_in - 0.18, r_in + 0.02, a0 - cheek_deg, a1 + cheek_deg, segs, 0.0, 0.40, "wall_white_gray")
    bb.arc_tier(r_in - 0.11, r_in - 0.05, a0, a1, segs, 1.02, 1.08, "metal_stainless")
    n_rail_posts = 52
    post_deg = math.degrees(0.06 / max(10.0, r_mid))
    for pi in range(n_rail_posts + 1):
        pa = a0 + (a1 - a0) * (pi / n_rail_posts)
        bb.arc_tier(r_in - 0.11, r_in - 0.05, pa - post_deg, pa + post_deg, 1, 0.40, 1.04, "metal_stainless")

    # 4. 8 階徑向寶藍看台層 ＋ 4 條紅橘徑向階梯走道（零角度重疊且 Z/R 微偏移防 Z-fighting）
    assert n_tiers > 1
    dr = (r_wall_in - r_in) / n_tiers
    z_tier_min = 0.35
    z_tier_max = 3.95
    dz = (z_tier_max - z_tier_min) / (n_tiers - 1)

    total_deg = a1 - a0
    a_t1 = a0 + total_deg / 3.0
    a_t2 = a0 + 2.0 * total_deg / 3.0
    aisles = [
        (a0, a0 + aisle_deg),
        (a_t1 - aisle_deg * 0.5, a_t1 + aisle_deg * 0.5),
        (a_t2 - aisle_deg * 0.5, a_t2 + aisle_deg * 0.5),
        (a1 - aisle_deg, a1),
    ]
    blue_gaps = [
        (aisles[0][1] + ang_pad, aisles[1][0] - ang_pad),
        (aisles[1][1] + ang_pad, aisles[2][0] - ang_pad),
        (aisles[2][1] + ang_pad, aisles[3][0] - ang_pad),
    ]

    # 寶藍看台區（混凝土下部實體＋寶藍面層）
    for ga0, ga1 in blue_gaps:
        gap_segs = max(4, int(math.ceil(segs * ((ga1 - ga0) / total_deg))))
        for ti in range(n_tiers):
            rt0 = r_in + ti * dr
            rt1 = rt0 + dr
            zt = z_tier_min + ti * dz
            sub_h = max(0.08, zt - 0.20)
            bb.arc_tier(rt0, rt1, ga0, ga1, gap_segs, 0.0, sub_h, "stand_blue")
            bb.arc_tier(rt0, rt1, ga0, ga1, gap_segs, sub_h, zt, "stand_blue")

            bb.arc_tier(rt0+.44*8/n_tiers,rt0+.92*8/n_tiers,ga0,ga1,gap_segs,zt-.01,zt+.11,'stand_blue')
    for angle in (a_t1,a_t2):
        with bb.wing(0,0,angle):
            for i in range(n_tiers+1):
                bb.box((.056,.056,1.04),(r_in+i*dr,0,.75+i*3.92/n_tiers),'metal_stainless')
            bb.box((10.1,.074,.085),(r_in+n_tiers*dr*.5,0,3.22),'metal_stainless',rot_y_deg=-23)
    # 3 條紅橘徑向階梯走道（每階再細分 2 踏步，高出 +0.03m 且內緣略前凸 -0.02m、外緣內縮 -0.02m）
    n_steps = n_tiers * 2
    step_dr = (r_wall_in - r_in) / n_steps
    for aa0, aa1 in aisles:
        for si in range(n_steps):
            rs0 = r_in + si * step_dr - 0.02
            rs1 = min(r_in + (si + 1) * step_dr, r_wall_in - 0.02)
            ti_f = (si / (n_steps - 1)) * (n_tiers - 1)
            zt = z_tier_min + ti_f * dz + 0.03
            bb.arc_tier(rs0, rs1, aa0, aa1, 2, 0.0, zt, "track_red")

    return bb.finalize(
        name=b["id"],
        collection=col,
        location=(float(b["x"]), float(b["y"]), float(b["base_z"])),
        rotation_z_deg=float(b.get("rotation_z", 0.0)),
    )


# ---------------------------------------------------------------------------
# D04_CommandCenter：校區建設指揮部（96 × 12m, 2F）
# ---------------------------------------------------------------------------

def _build_d04_command_center(b: dict, col: bpy.types.Collection) -> bpy.types.Object:
    w = float(b["width"])          # 96.0
    d = float(b["depth"])          # 12.0
    floors = int(b["floors"])      # 2
    floor_h = float(b["floor_height"])  # 3.6
    skirt_depth = float(b.get("skirt_depth", 3.0))
    total_h = floors * floor_h     # 7.2

    bb = BuildingBM()

    # 基礎深灰毛石裙腳
    bb.skirt(w, d, skirt_depth, z_top=0.16, expand=0.20, mat_key="stone_base_gray")

    # 主體量體與石材勒腳
    bb.box((w, d, total_h), (0.0, 0.0, total_h * 0.5), "wall_white_gray")
    bb.box((w + 0.16, d + 0.16, 0.58), (0.0, 0.0, 0.44), "stone_ashlar_gray")

    # 藍灰層間腰線與頂部白灰簷口
    bb.cornice(w, d, floor_h - 0.10, h=0.24, overhang=0.14, mat_key="accent_blue_gray")
    bb.cornice(w, d, total_h - 0.24, h=0.26, overhang=0.22, mat_key="wall_white_gray")

    # 四面規則開窗（含藍灰窗下裙板與豎向壁柱）
    for side in ("+Y", "-Y"):
        bb.facade_windows(
            w,
            d,
            z_start=0.0,
            floors=floors,
            floor_h=floor_h,
            side=side,
            bay_target=3.8,
            win_w_ratio=0.62,
            win_h_ratio=0.50,
            sill_ratio=0.30,
            frame_mat="wall_white_gray",
            glass_mat="glass_semi_refl",
            spandrel_mat="accent_blue_gray",
            pilaster_mat="wall_white_gray",
            pilaster_every=2,
            edge_margin=1.4,
        )
    for side in ("-X", "+X"):
        bb.facade_windows(
            w,
            d,
            z_start=0.0,
            floors=floors,
            floor_h=floor_h,
            side=side,
            bay_target=3.4,
            win_w_ratio=0.58,
            win_h_ratio=0.50,
            sill_ratio=0.30,
            frame_mat="wall_white_gray",
            glass_mat="glass_semi_refl",
            spandrel_mat="accent_blue_gray",
            pilaster_mat="wall_white_gray",
            pilaster_every=1,
            edge_margin=1.1,
        )

    # 北向 (+Y) 入口門廊與雨棚
    ny = d * 0.5
    # 踏步與門廊平台
    bb.box((10.0, 2.5, 0.30), (0.0, ny + 1.25, 0.15), "stone_ashlar_gray")
    bb.box((9.4, 1.0, 0.16), (0.0, ny + 2.75, 0.08), "stone_ashlar_gray")
    # 玻璃雙門入口（前凸於標準窗框防共面閃爍）
    bb.box((5.6, 0.18, 3.08), (0.0, ny + 0.11, 1.66), "window_dark_recess")
    bb.box((5.0, 0.06, 2.86), (0.0, ny + 0.22, 1.66), "glass_semi_refl")
    bb.box((0.12, 0.14, 2.92), (0.0, ny + 0.26, 1.66), "metal_dark_gray")
    for sx in (-1.0, 1.0):
        bb.box((0.12, 0.14, 2.92), (sx * 1.45, ny + 0.26, 1.66), "metal_dark_gray")
    # 懸挑雨棚與雙柱
    bb.box((10.2, 2.85, 0.32), (0.0, ny + 1.42, floor_h - 0.04), "accent_blue_gray")
    bb.box((10.4, 2.98, 0.16), (0.0, ny + 1.44, floor_h + 0.18), "wall_white_gray")
    for sx in (-1.0, 1.0):
        px = sx * 4.35
        bb.box((0.46, 0.46, floor_h - 0.30), (px, ny + 2.38, (floor_h - 0.30) * 0.5 + 0.25), "wall_white_gray")
        bb.box((0.58, 0.58, 0.42), (px, ny + 2.38, 0.42), "stone_ashlar_gray")

    for j in range(5):
        bb.box((10,.42,2.6),(0,-ny-.31-j*.405,-1.03-.14*j),'stone_ashlar_gray')
    bb.box((5.2,.4,3.1),(0,-ny-.24,1.75),'glass_arch_dark')
    bb.box((8,2.16,.24),(0,-ny-1.04,3.4),'accent_blue_gray')
    for x in (-3.5,3.5):
        bb.box((.3,.33,4),(x,-ny-1.88,1.33),'wall_white_gray')
    for x in (-28,28):
        bb.box((3.9,.27,3.1),(x,-ny-.26,1.67),'glass_semi_refl')
        bb.box((5.2,1.72,.22),(x,-ny-.79,3.4),'accent_blue_gray')
        for j in range(4):
            bb.box((5,.43,1.9),(x,-ny-.35-j*.4,-.64-j*.136),'sidewalk_curb')
    # 藍瓦四坡廡殿頂（含白灰簷口封邊）
    bb.hip_roof(
        w,
        d,
        z_base=total_h,
        ridge_h=2.55,
        overhang=0.65,
        roof_mat="roof_blue_tile",
        ridge_mat="roof_blue_tile",
        fascia_h=0.24,
        fascia_mat="wall_white_gray",
        along_axis="x",
    )

    return bb.finalize(
        name=b["id"],
        collection=col,
        location=(float(b["x"]), float(b["y"]), float(b["base_z"])),
        rotation_z_deg=float(b.get("rotation_z", 0.0)),
    )


# ---------------------------------------------------------------------------
# 分區總建構入口（冪等）
# ---------------------------------------------------------------------------

_BUILDERS = {
    "D01_Gymnasium": _build_d01_gymnasium,
    "D02_Stadium_WestStand": _build_d02_west_stand,
    "D03_Stadium_NorthStand": _build_d03_north_stand,
    "D04_CommandCenter": _build_d04_command_center,
}


def build_zone_d() -> dict:
    """冪等重建 `Zone_D_SportsOther` 全部分區建築並回傳可序列化摘要。"""
    ensure_metric_units()
    init_all_materials(force_update=False)
    col = reset_collection(COLLECTION_NAME)

    buildings = load_zone_buildings("Zone_D")
    objs: list[bpy.types.Object] = []
    summary_items: list[dict] = []
    total_faces = 0

    for b in buildings:
        bid = b["id"]
        builder = _BUILDERS.get(bid)
        if builder is None:
            raise KeyError(f"Missing builder for Zone_D building '{bid}'")
        obj = builder(b, col)
        objs.append(obj)
        faces = len(obj.data.polygons)
        verts = len(obj.data.vertices)
        total_faces += faces
        summary_items.append(
            {
                "id": bid,
                "name": b.get("name", bid),
                "faces": faces,
                "verts": verts,
            }
        )

    hide_preview_objects([b["id"] for b in buildings], hide=True)

    return {
        "collection": COLLECTION_NAME,
        "buildings": summary_items,
        "object_count": len(objs),
        "total_faces": total_faces,
    }


if __name__ == "__main__":
    print(build_zone_d())
