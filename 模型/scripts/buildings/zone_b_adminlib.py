"""Zone_B（圖書館／行政樓／實訓大樓東西區）Collegiate Classical Revival 建築群量產腳本。

嚴格依據 `開發文檔/footprints.json` v2.0 建構 4 棟建築（自動跳過已完成之 `B01_SouthGate`）：
- `B02a_Library`（圖書館，6F × 3.8m，3 翼，南向大跨石砌門廳＋抬高中庭主翼）
- `B02b_Admin`（行政樓，4F × 3.8m，4 翼，Wing 0 內縮避共面、兩翼抬高、北向主廳突出）
- `B03_Training_West`（實訓大樓西區／篤行樓西區，5F × 3.7m，6 翼含 -2°/+15° 轉折翼）
- `B04_Training_East`（實訓大樓東區／篤行樓東區，5F × 3.7m，3 翼含 +20° 轉折翼）

僅使用 `common.building_kit.BuildingBM` 與 `common.materials.MATERIAL_SPECS` 既有材質鍵值。
"""

from __future__ import annotations

import math
from typing import Any

import bpy

from common.building_kit import (
    BuildingBM,
    hide_preview_objects,
    load_zone_buildings,
)
from common.materials import init_all_materials
from common.mesh_utils import ensure_metric_units, reset_collection

COLLECTION_NAME = "Zone_B_AdminLib"

# AgX 校正古典復興校舍配色（僅使用 MATERIAL_SPECS 既有鍵值）
MAT_WALL = "wall_cream"
MAT_TRIM = "wall_white_gray"
MAT_BRICK = "wall_red_brick"
MAT_TERRACOTTA = "terracotta_pillar"
MAT_STONE = "stone_ashlar_gray"
MAT_SKIRT = "stone_base_gray"
MAT_ROOF = "roof_red_tile"
MAT_GLASS = "glass_semi_refl"
MAT_RECESS = "window_dark_recess"
MAT_PLAZA = "concrete_plaza"
MAT_METAL = "metal_stainless"
MAT_METAL_DARK = "metal_dark_gray"


def _add_octagonal_turret(
    bbm: BuildingBM,
    z_base: float,
    radius: float,
    shaft_h: float,
    belvedere_h: float,
    roof_h: float,
    wall_mat: str = MAT_WALL,
    trim_mat: str = MAT_TRIM,
    roof_mat: str = MAT_ROOF,
    pier_mat: str = MAT_TERRACOTTA,
    glass_mat: str = MAT_GLASS,
    recess_mat: str = MAT_RECESS,
    finial_mat: str = MAT_METAL_DARK,
) -> None:
    """於當前翼座標原點建立八角形／切角鐘樓式屋頂觀景亭（零布林、純淨 BMesh）。"""
    sides = 8
    phase = math.pi / sides  # 平邊朝向 -Y/+Y/-X/+X

    def _make_prism(r: float, z0: float, z1: float, mat_key: str) -> None:
        mi = bbm.mat_idx(mat_key)
        bot = []
        top = []
        for k in range(sides):
            ang = phase + (2.0 * math.pi * k) / sides
            x = r * math.cos(ang)
            y = r * math.sin(ang)
            bot.append(bbm._new_vert((x, y, z0)))
            top.append(bbm._new_vert((x, y, z1)))
        for k in range(sides):
            kn = (k + 1) % sides
            bbm._make_face((bot[k], bot[kn], top[kn], top[k]), mi)
        bbm._make_face(top, mi)
        bbm._make_face(list(reversed(bot)), mi)

    def _make_pyramid(r: float, z0: float, z_apex: float, mat_key: str) -> None:
        mi = bbm.mat_idx(mat_key)
        ring = []
        for k in range(sides):
            ang = phase + (2.0 * math.pi * k) / sides
            ring.append(bbm._new_vert((r * math.cos(ang), r * math.sin(ang), z0)))
        apex = bbm._new_vert((0.0, 0.0, z_apex))
        for k in range(sides):
            kn = (k + 1) % sides
            bbm._make_face((ring[k], ring[kn], apex), mi)
        bbm._make_face(list(reversed(ring)), mi)

    # 1. 嵌入屋頂之八角基座（防懸空）
    z_plinth_bot = z_base - 1.20
    z_plinth_top = z_base + 0.55
    _make_prism(radius + 0.28, z_plinth_bot, z_plinth_top, trim_mat)

    # 2. 八角塔身＋各面窗框與深色退縮玻璃
    z_shaft_top = z_plinth_top + shaft_h
    _make_prism(radius, z_plinth_top, z_shaft_top, wall_mat)

    side_len = 2.0 * radius * math.sin(math.pi / sides)
    apothem = radius * math.cos(math.pi / sides)
    for k in range(sides):
        ang_deg = math.degrees((2.0 * math.pi * k) / sides)
        ang = math.radians(ang_deg)
        nx, ny = math.cos(ang), math.sin(ang)
        z_mid = (z_plinth_top + z_shaft_top) * 0.5
        win_w = side_len * 0.50
        win_h = shaft_h * 0.62
        # 深色退縮背景
        bbm.box(
            (0.10, win_w + 0.14, win_h + 0.14),
            (nx * (apothem + 0.04), ny * (apothem + 0.04), z_mid),
            recess_mat,
            rot_z_deg=ang_deg,
        )
        # 玻璃面板
        bbm.box(
            (0.05, win_w, win_h),
            (nx * (apothem + 0.08), ny * (apothem + 0.08), z_mid),
            glass_mat,
            rot_z_deg=ang_deg,
        )
        # 窗下赤陶色裙板
        bbm.box(
            (0.12, win_w + 0.22, 0.28),
            (nx * (apothem + 0.06), ny * (apothem + 0.06), z_plinth_top + 0.22),
            pier_mat,
            rot_z_deg=ang_deg,
        )

    # 3. 階梯式八角腰線簷口
    _make_prism(radius + 0.20, z_shaft_top, z_shaft_top + 0.22, trim_mat)
    _make_prism(radius + 0.42, z_shaft_top + 0.22, z_shaft_top + 0.48, trim_mat)

    # 4. 敞廊式八角觀景層（參考 s_3623736/pano_b.jpg：8 根轉角柱＋低矮護欄）
    z_bel0 = z_shaft_top + 0.48
    z_bel1 = z_bel0 + belvedere_h
    col_r = radius * 0.90
    for k in range(sides):
        ang = phase + (2.0 * math.pi * k) / sides
        cx = col_r * math.cos(ang)
        cy = col_r * math.sin(ang)
        bbm.box(
            (0.46, 0.46, belvedere_h),
            (cx, cy, (z_bel0 + z_bel1) * 0.5),
            wall_mat,
            rot_z_deg=math.degrees(ang),
        )
        # 柱腳赤陶裝飾箍
        bbm.box(
            (0.56, 0.56, 0.30),
            (cx, cy, z_bel0 + 0.15),
            pier_mat,
            rot_z_deg=math.degrees(ang),
        )
    # 護欄圍邊（赤陶實牆條＋淺白扶手）
    rail_apothem = col_r * math.cos(math.pi / sides)
    rail_len = 2.0 * col_r * math.sin(math.pi / sides)
    for k in range(sides):
        ang_deg = math.degrees((2.0 * math.pi * k) / sides)
        ang = math.radians(ang_deg)
        nx, ny = math.cos(ang), math.sin(ang)
        bbm.box(
            (0.16, rail_len * 0.92, 0.72),
            (nx * rail_apothem, ny * rail_apothem, z_bel0 + 0.36),
            pier_mat,
            rot_z_deg=ang_deg,
        )
        bbm.box(
            (0.24, rail_len * 0.96, 0.10),
            (nx * rail_apothem, ny * rail_apothem, z_bel0 + 0.78),
            trim_mat,
            rot_z_deg=ang_deg,
        )

    # 5. 頂部寬出簷八角白色封邊與紅瓦攢尖頂
    _make_prism(radius + 0.30, z_bel1, z_bel1 + 0.22, trim_mat)
    _make_prism(radius + 0.68, z_bel1 + 0.22, z_bel1 + 0.46, trim_mat)
    _make_pyramid(radius + 0.95, z_bel1 + 0.46, z_bel1 + 0.46 + roof_h, roof_mat)
    # 寶頂細尖收頭
    bbm.box((0.28, 0.28, 0.45), (0.0, 0.0, z_bel1 + 0.46 + roof_h + 0.16), finial_mat)


def _add_belt_course(
    bbm: BuildingBM,
    w: float,
    d: float,
    z_base: float,
    band_mat: str = MAT_TERRACOTTA,
    trim_mat: str = MAT_TRIM,
    overhang: float = 0.28,
) -> None:
    """於底層拱廊頂部上方建立赤陶色腰線＋白灰壓頂（避開拱廊頂邊 Z-fighting）。"""
    bbm.cornice(w, d, z_base=z_base, h=0.22, overhang=overhang, mat_key=band_mat)
    bbm.cornice(
        w, d, z_base=z_base + 0.22, h=0.14, overhang=overhang + 0.10, mat_key=trim_mat
    )


def _build_b02a_library(b: dict[str, Any], col: bpy.types.Collection) -> bpy.types.Object:
    """建構 B02a_Library（圖書館，6F × 3.8m，南向石砌門廳＋抬高中庭主翼）。"""
    bbm = BuildingBM()
    floors = int(b["floors"])
    floor_h = float(b["floor_height"])
    skirt_d = float(b["skirt_depth"])
    base_h = floors * floor_h  # 22.8 m
    gf_h = floor_h  # 3.8 m
    upper_floors = max(1, floors - 1)
    wings = b["wings"]

    # Wing 0：主北翼（抬高 +0.35 m 高於兩側翼 1/2）
    w0_cfg = wings[0]
    w0, d0 = float(w0_cfg["width"]), float(w0_cfg["depth"])
    w0_h = base_h + 0.35  # 23.15 m
    with bbm.wing(float(w0_cfg["dx"]), float(w0_cfg["dy"]), float(w0_cfg["rotation_z"])):
        bbm.skirt(w0, d0, skirt_d, z_top=0.14, expand=0.18, mat_key=MAT_SKIRT)
        # 底層石砌基座量體
        bbm.box((w0, d0, gf_h), (0.0, 0.0, gf_h * 0.5), MAT_STONE)
        # 2-6 層米黃主牆
        upper_h = base_h - gf_h
        bbm.box((w0, d0, upper_h), (0.0, 0.0, gf_h + upper_h * 0.5), MAT_WALL)
        # 抬高檐下女兒帶（+0.35 m，避免拉歪標準層窗距）
        bbm.box((w0, d0, 0.35), (0.0, 0.0, base_h + 0.175), MAT_TRIM)

        # 底層連續石砌拱廊（北／西／東全覆蓋，避開南向中央大門廳）
        for side in ("+Y", "-X", "+X"):
            bbm.ground_arcade(
                w0, d0, z0=0.0, h=gf_h, side=side, bay_target=4.2,
                pier_mat=MAT_STONE, trim_mat=MAT_WALL, back_mat=MAT_RECESS, glass_mat=MAT_GLASS,
            )

        # 層間腰線（置於拱廊頂邊 +0.16 m 以上）
        _add_belt_course(bbm, w0, d0, z_base=gf_h + 0.16, band_mat=MAT_TERRACOTTA, trim_mat=MAT_TRIM, overhang=0.34)

        # 2-6 層古典窗格（紅磚窗下裙板、米黃豎向壁柱、頂層拱楣窗）
        for side in ("-Y", "+Y", "-X", "+X"):
            bbm.facade_windows(
                w0, d0, z_start=gf_h, floors=upper_floors, floor_h=floor_h, side=side,
                bay_target=3.4, frame_mat=MAT_TRIM, glass_mat=MAT_GLASS,
                spandrel_mat=MAT_BRICK, pilaster_mat=MAT_WALL, pilaster_every=2,
                top_arch=True, edge_margin=1.1,
            )

        # 中央突出主翼（南北對稱微突 1.4m，呼應 s_3623730/pano_b.jpg 與 s_3623720/pano_r.jpg）
        pav_w = 22.0
        pav_d = d0 + 2.8  # 21.8 m：南面與北面各突出 1.4 m
        pav_h = w0_h + 0.08  # 與主翼頂略微錯高 0.08 m 避開共面
        with bbm.wing(0.0, 0.0, 0.0):
            bbm.skirt(pav_w, pav_d, skirt_d, z_top=0.14, expand=0.14, mat_key=MAT_SKIRT)
            bbm.box((pav_w, pav_d, gf_h), (0.0, 0.0, gf_h * 0.5), MAT_STONE)
            bbm.box((pav_w, pav_d, upper_h), (0.0, 0.0, gf_h + upper_h * 0.5), MAT_WALL)
            bbm.box((pav_w, pav_d, pav_h - base_h), (0.0, 0.0, base_h + (pav_h - base_h) * 0.5), MAT_TRIM)
            for pside in ("-Y", "+Y"):
                bbm.facade_windows(
                    pav_w, pav_d, z_start=gf_h, floors=upper_floors, floor_h=floor_h, side=pside,
                    bay_target=3.6, win_w_ratio=0.60, frame_mat=MAT_TRIM, glass_mat=MAT_GLASS,
                    spandrel_mat=MAT_BRICK, pilaster_mat=MAT_WALL, pilaster_every=1,
                    top_arch=True, edge_margin=0.9,
                )
            bbm.cornice(pav_w, pav_d, z_base=pav_h, h=0.60, overhang=0.56, mat_key=MAT_TRIM, stepped=True)
            bbm.hip_roof(
                pav_w, pav_d, z_base=pav_h + 0.60, ridge_h=3.7,
                overhang=0.68, roof_mat=MAT_ROOF, ridge_mat=MAT_ROOF,
                fascia_h=0.28, fascia_mat=MAT_TRIM, along_axis="y",
            )

        # 主翼頂階梯白簷口＋紅瓦廡殿頂（較兩側翼高 +0.35 m）
        bbm.cornice(w0, d0, z_base=w0_h, h=0.58, overhang=0.54, mat_key=MAT_TRIM, stepped=True)
        bbm.hip_roof(
            w0, d0, z_base=w0_h + 0.58, ridge_h=3.8, overhang=0.72,
            roof_mat=MAT_ROOF, ridge_mat=MAT_ROOF, fascia_h=0.28, fascia_mat=MAT_TRIM,
            along_axis="x",
        )

        # 南向大跨石砌主門廳與台階（參考 s_3623720/pano_r.jpg，頂高壓於二樓窗台 4.86m 下方）
        port_w = 28.0
        port_d = 9.4
        port_cy = -pav_d * 0.5 - port_d * 0.5 + 0.30  # 略嵌入突出翼避免漏縫
        podium_h = 0.48
        pier_h = 2.90
        lintel_h = 0.48
        with bbm.wing(0.0, port_cy, 0.0):
            # 門廳台基與防坡地裙腳
            bbm.skirt(port_w + 0.8, port_d + 0.8, skirt_d, z_top=podium_h, expand=0.22, mat_key=MAT_SKIRT)
            bbm.box((port_w + 0.6, port_d + 0.6, podium_h + 0.02), (0.0, 0.0, (podium_h + 0.02) * 0.5), MAT_PLAZA)

            # 4 級寬大花崗岩台階（向南延伸，穩妥位於兩側翼內庭範圍內）
            step_w = 20.0
            for si in range(4):
                sh = podium_h - si * 0.11
                sy = -port_d * 0.5 - 0.55 - si * 0.52
                bbm.box((step_w + si * 0.6, 0.56, sh + 0.60), (0.0, sy, (sh - 0.60) * 0.5), MAT_PLAZA)

            # 兩側厚實石砌門墩（留出中央 13.6m 寬敞門廊）
            for sx in (-1.0, 1.0):
                px = sx * (port_w * 0.5 - 3.6)
                bbm.box((7.2, port_d, pier_h), (px, 0.0, podium_h + pier_h * 0.5), MAT_STONE)
                # 門墩兩側深色拱窗內嵌
                bbm.box((3.2, 0.16, 1.95), (px, -port_d * 0.5 - 0.06, podium_h + 1.45), MAT_RECESS)
                bbm.box((2.7, 0.06, 1.65), (px, -port_d * 0.5 - 0.11, podium_h + 1.45), MAT_GLASS)
                bbm.box((0.16, port_d * 0.60, 2.05), (px + sx * 3.64, 0.0, podium_h + 1.45), MAT_RECESS)
                bbm.box((0.08, port_d * 0.52, 1.75), (px + sx * 3.69, 0.0, podium_h + 1.45), MAT_GLASS)

            # 退縮玻璃大廳門牆（深色底＋半反射玻璃＋不鏽鋼門框立挺）
            lobby_y = 2.4
            bbm.box((14.4, 0.24, pier_h), (0.0, lobby_y, podium_h + pier_h * 0.5), MAT_RECESS)
            bbm.box((13.4, 0.08, pier_h - 0.24), (0.0, lobby_y - 0.14, podium_h + (pier_h - 0.24) * 0.5), MAT_GLASS)
            for mx in (-6.6, -3.3, 0.0, 3.3, 6.6):
                bbm.box((0.12, 0.18, pier_h - 0.16), (mx, lobby_y - 0.16, podium_h + (pier_h - 0.16) * 0.5), MAT_METAL)
            bbm.box((13.6, 0.18, 0.10), (0.0, lobby_y - 0.16, podium_h + pier_h - 0.16), MAT_METAL)
            bbm.box((13.6, 0.18, 0.09), (0.0, lobby_y - 0.16, podium_h + 2.08), MAT_METAL)

            # 門廳頂部石砌楣樑＋牌匾飾帶＋低坡紅瓦雨棚（屋脊 4.68m < 2F 窗台 4.86m）
            z_lintel0 = podium_h + pier_h
            bbm.box((port_w + 0.3, port_d + 0.3, lintel_h), (0.0, 0.0, z_lintel0 + lintel_h * 0.5), MAT_STONE)
            z_port_top = z_lintel0 + lintel_h
            bbm.box((8.6, 0.14, 0.38), (0.0, -port_d * 0.5 - 0.19, z_lintel0 + lintel_h * 0.5), MAT_METAL)
            bbm.cornice(port_w + 0.4, port_d + 0.4, z_base=z_port_top, h=0.18, overhang=0.34, mat_key=MAT_TRIM, stepped=True)
            bbm.hip_roof(
                port_w + 0.3, port_d + 0.3, z_base=z_port_top + 0.18, ridge_h=0.50,
                overhang=0.52, roof_mat=MAT_ROOF, ridge_mat=MAT_ROOF,
                fascia_h=0.14, fascia_mat=MAT_TRIM, along_axis="x",
            )

    # Wing 1 & Wing 2：東西側翼（標準高度 22.80 m，比 Wing 0 低 0.35 m）
    for i in (1, 2):
        w_cfg = wings[i]
        ww, wd = float(w_cfg["width"]), float(w_cfg["depth"])
        sk_exp = 0.18 - 0.03 * (i % 4)
        with bbm.wing(float(w_cfg["dx"]), float(w_cfg["dy"]), float(w_cfg["rotation_z"])):
            bbm.skirt(ww, wd, skirt_d, z_top=0.12, expand=sk_exp, mat_key=MAT_SKIRT)
            bbm.box((ww, wd, gf_h), (0.0, 0.0, gf_h * 0.5), MAT_STONE)
            bbm.box((ww, wd, upper_h), (0.0, 0.0, gf_h + upper_h * 0.5), MAT_WALL)

            # 底層石砌拱廊（南前立面與外側／內庭側立面）
            for side in ("-Y", "-X", "+X"):
                bbm.ground_arcade(
                    ww, wd, z0=0.0, h=gf_h, side=side, bay_target=4.2,
                    pier_mat=MAT_STONE, trim_mat=MAT_WALL, back_mat=MAT_RECESS, glass_mat=MAT_GLASS,
                )
            _add_belt_course(bbm, ww, wd, z_base=gf_h + 0.16, band_mat=MAT_TERRACOTTA, trim_mat=MAT_TRIM, overhang=0.30)

            for side in ("-Y", "-X", "+X"):
                bbm.facade_windows(
                    ww, wd, z_start=gf_h, floors=upper_floors, floor_h=floor_h, side=side,
                    bay_target=3.4, frame_mat=MAT_TRIM, glass_mat=MAT_GLASS,
                    spandrel_mat=MAT_BRICK, pilaster_mat=MAT_WALL, pilaster_every=2,
                    top_arch=True, edge_margin=1.0,
                )
            bbm.cornice(ww, wd, z_base=base_h, h=0.52, overhang=0.46, mat_key=MAT_TRIM, stepped=True)
            bbm.hip_roof(
                ww, wd, z_base=base_h + 0.52, ridge_h=3.2, overhang=0.62,
                roof_mat=MAT_ROOF, ridge_mat=MAT_ROOF, fascia_h=0.26, fascia_mat=MAT_TRIM,
                along_axis="y",
            )

    return bbm.finalize(
        name=b["id"],
        collection=col,
        location=(float(b["x"]), float(b["y"]), float(b["base_z"])),
        rotation_z_deg=float(b["rotation_z"]),
    )


def _build_b02b_admin(b: dict[str, Any], col: bpy.types.Collection) -> bpy.types.Object:
    """建構 B02b_Admin（行政樓，4F × 3.8m，Wing 0 內縮避共面＋兩側翼突出＋北向主廳）。"""
    bbm = BuildingBM()
    floors = int(b["floors"])
    floor_h = float(b["floor_height"])
    skirt_d = float(b["skirt_depth"])
    base_h = floors * floor_h  # 15.2 m
    gf_h = floor_h  # 3.8 m
    upper_floors = max(1, floors - 1)
    upper_h = base_h - gf_h
    wings = b["wings"]

    # Wing 0：中央東西長翼（寬度內縮 0.30m/側 => w - 0.60，徹底避開與 Wing 1/2 外側共面 Z-fighting）
    w0_cfg = wings[0]
    w0 = float(w0_cfg["width"]) - 0.60  # 83.40 m
    d0 = float(w0_cfg["depth"])  # 15.00 m
    with bbm.wing(float(w0_cfg["dx"]), float(w0_cfg["dy"]), float(w0_cfg["rotation_z"])):
        bbm.skirt(w0, d0, skirt_d, z_top=0.12, expand=0.18, mat_key=MAT_SKIRT)
        bbm.box((w0, d0, gf_h), (0.0, 0.0, gf_h * 0.5), MAT_STONE)
        bbm.box((w0, d0, upper_h), (0.0, 0.0, gf_h + upper_h * 0.5), MAT_WALL)

        for side in ("-Y", "+Y"):
            bbm.ground_arcade(
                w0, d0, z0=0.0, h=gf_h, side=side, bay_target=4.2,
                pier_mat=MAT_STONE, trim_mat=MAT_WALL, back_mat=MAT_RECESS, glass_mat=MAT_GLASS,
            )
        _add_belt_course(bbm, w0, d0, z_base=gf_h + 0.16, band_mat=MAT_TERRACOTTA, trim_mat=MAT_TRIM, overhang=0.30)

        for side in ("-Y", "+Y"):
            bbm.facade_windows(
                w0, d0, z_start=gf_h, floors=upper_floors, floor_h=floor_h, side=side,
                bay_target=3.4, frame_mat=MAT_TRIM, glass_mat=MAT_GLASS,
                spandrel_mat=MAT_BRICK, pilaster_mat=MAT_WALL, pilaster_every=2,
                top_arch=True, edge_margin=1.2,
            )
        bbm.cornice(w0, d0, z_base=base_h, h=0.48, overhang=0.42, mat_key=MAT_TRIM, stepped=True)
        bbm.hip_roof(
            w0, d0, z_base=base_h + 0.48, ridge_h=2.8, overhang=0.60,
            roof_mat=MAT_ROOF, ridge_mat=MAT_ROOF, fascia_h=0.24, fascia_mat=MAT_TRIM,
            along_axis="x",
        )

        # 南向行政樓門廳雨棚與石階（頂高壓於二樓窗台 4.86m 下方）
        pw, pd = 14.0, 4.2
        with bbm.wing(0.0, -d0 * 0.5 - pd * 0.5 + 0.25, 0.0):
            bbm.skirt(pw, pd, skirt_d, z_top=0.44, expand=0.14, mat_key=MAT_SKIRT)
            bbm.box((pw, pd, 0.46), (0.0, 0.0, 0.23), MAT_PLAZA)
            for si in range(3):
                sh = 0.44 - si * 0.14
                bbm.box((11.0 + si * 0.5, 0.48, sh + 0.40), (0.0, -pd * 0.5 - 0.35 - si * 0.46, (sh - 0.40) * 0.5), MAT_PLAZA)
            pier_h = 2.95
            for sx in (-1.0, 1.0):
                bbm.box((1.3, 1.3, pier_h), (sx * (pw * 0.5 - 1.0), -pd * 0.5 + 0.85, 0.44 + pier_h * 0.5), MAT_STONE)
            bbm.box((pw - 2.6, 0.18, pier_h - 0.05), (0.0, pd * 0.5 - 0.5, 0.44 + (pier_h - 0.05) * 0.5), MAT_RECESS)
            bbm.box((pw - 3.4, 0.08, pier_h - 0.35), (0.0, pd * 0.5 - 0.62, 0.44 + (pier_h - 0.35) * 0.5), MAT_GLASS)
            z_lintel = 0.44 + pier_h
            bbm.box((pw + 0.2, pd + 0.2, 0.48), (0.0, 0.0, z_lintel + 0.24), MAT_STONE)
            bbm.cornice(pw + 0.2, pd + 0.2, z_base=z_lintel + 0.48, h=0.18, overhang=0.28, mat_key=MAT_TRIM)
            bbm.hip_roof(
                pw + 0.2, pd + 0.2, z_base=z_lintel + 0.66, ridge_h=0.58,
                overhang=0.46, roof_mat=MAT_ROOF, ridge_mat=MAT_ROOF,
                fascia_h=0.16, fascia_mat=MAT_TRIM, along_axis="x",
            )

    # Wing 1 & Wing 2：東西突出翼（+0.12 m 屋簷／屋頂抬高，顯著區別於 Wing 0）
    for i in (1, 2):
        w_cfg = wings[i]
        ww, wd = float(w_cfg["width"]), float(w_cfg["depth"])
        wh = base_h + 0.12  # 15.32 m
        sk_exp = 0.18 - 0.03 * (i % 4)
        with bbm.wing(float(w_cfg["dx"]), float(w_cfg["dy"]), float(w_cfg["rotation_z"])):
            bbm.skirt(ww, wd, skirt_d, z_top=0.12, expand=sk_exp, mat_key=MAT_SKIRT)
            bbm.box((ww, wd, gf_h), (0.0, 0.0, gf_h * 0.5), MAT_STONE)
            bbm.box((ww, wd, upper_h), (0.0, 0.0, gf_h + upper_h * 0.5), MAT_WALL)
            bbm.box((ww, wd, 0.12), (0.0, 0.0, base_h + 0.06), MAT_TRIM)

            outer_side = "-X" if i == 1 else "+X"
            inner_side = "+X" if i == 1 else "-X"
            for side in ("-Y", "+Y", outer_side):
                bbm.ground_arcade(
                    ww, wd, z0=0.0, h=gf_h, side=side, bay_target=4.0,
                    pier_mat=MAT_STONE, trim_mat=MAT_WALL, back_mat=MAT_RECESS, glass_mat=MAT_GLASS,
                )
            _add_belt_course(bbm, ww, wd, z_base=gf_h + 0.16, band_mat=MAT_TERRACOTTA, trim_mat=MAT_TRIM, overhang=0.30)

            for side in ("-Y", "+Y", outer_side, inner_side):
                bbm.facade_windows(
                    ww, wd, z_start=gf_h, floors=upper_floors, floor_h=floor_h, side=side,
                    bay_target=3.4, frame_mat=MAT_TRIM, glass_mat=MAT_GLASS,
                    spandrel_mat=MAT_BRICK, pilaster_mat=MAT_WALL, pilaster_every=2,
                    top_arch=True, edge_margin=0.9,
                )
            bbm.cornice(ww, wd, z_base=wh, h=0.52, overhang=0.46, mat_key=MAT_TRIM, stepped=True)
            bbm.hip_roof(
                ww, wd, z_base=wh + 0.52, ridge_h=3.0, overhang=0.64,
                roof_mat=MAT_ROOF, ridge_mat=MAT_ROOF, fascia_h=0.26, fascia_mat=MAT_TRIM,
                along_axis="y",
            )

    # Wing 3：中央北向突出主廳（+0.20 m 屋頂抬高，參考 s_3623724/pano_f.jpg 拱形玻璃大門）
    w3_cfg = wings[3]
    w3, d3 = float(w3_cfg["width"]), float(w3_cfg["depth"])
    w3_h = base_h + 0.20  # 15.40 m
    with bbm.wing(float(w3_cfg["dx"]), float(w3_cfg["dy"]), float(w3_cfg["rotation_z"])):
        bbm.skirt(w3, d3, skirt_d, z_top=0.12, expand=0.09, mat_key=MAT_SKIRT)
        bbm.box((w3, d3, gf_h), (0.0, 0.0, gf_h * 0.5), MAT_TERRACOTTA)
        bbm.box((w3, d3, upper_h), (0.0, 0.0, gf_h + upper_h * 0.5), MAT_WALL)
        bbm.box((w3, d3, 0.20), (0.0, 0.0, base_h + 0.10), MAT_TRIM)

        # 北立面底層拱廊＋中央拱門玻璃大廳
        bbm.ground_arcade(
            w3, d3, z0=0.0, h=gf_h, side="+Y", bay_target=4.2,
            pier_mat=MAT_STONE, trim_mat=MAT_WALL, back_mat=MAT_RECESS, glass_mat=MAT_GLASS,
        )
        # 突出赤陶門框＋拱形玻璃中庭入口
        bbm.box((10.6, 1.4, gf_h + 2.4), (0.0, d3 * 0.5 + 0.65, (gf_h + 2.4) * 0.5), MAT_TERRACOTTA)
        bbm.box((7.4, 0.16, gf_h + 1.2), (0.0, d3 * 0.5 + 1.38, (gf_h + 1.2) * 0.5), MAT_RECESS)
        bbm.box((6.6, 0.08, gf_h + 0.8), (0.0, d3 * 0.5 + 1.44, (gf_h + 0.8) * 0.5), MAT_GLASS)
        bbm.box((0.12, 0.14, gf_h + 0.8), (0.0, d3 * 0.5 + 1.47, (gf_h + 0.8) * 0.5), MAT_TRIM)
        bbm.box((6.8, 0.14, 0.12), (0.0, d3 * 0.5 + 1.47, gf_h * 0.90), MAT_TRIM)
        bbm.cornice(10.8, 1.6, z_base=gf_h + 2.4, h=0.28, overhang=0.32, mat_key=MAT_TRIM, stepped=True)

        _add_belt_course(bbm, w3, d3, z_base=gf_h + 0.16, band_mat=MAT_TERRACOTTA, trim_mat=MAT_TRIM, overhang=0.30)
        bbm.facade_windows(
            w3, d3, z_start=gf_h, floors=upper_floors, floor_h=floor_h, side="+Y",
            bay_target=3.4, frame_mat=MAT_TRIM, glass_mat=MAT_GLASS,
            spandrel_mat=MAT_BRICK, pilaster_mat=MAT_WALL, pilaster_every=2,
            top_arch=True, edge_margin=1.0,
        )
        bbm.cornice(w3, d3, z_base=w3_h, h=0.54, overhang=0.48, mat_key=MAT_TRIM, stepped=True)
        bbm.hip_roof(
            w3, d3, z_base=w3_h + 0.54, ridge_h=3.4, overhang=0.66,
            roof_mat=MAT_ROOF, ridge_mat=MAT_ROOF, fascia_h=0.26, fascia_mat=MAT_TRIM,
            along_axis="x",
        )

    return bbm.finalize(
        name=b["id"],
        collection=col,
        location=(float(b["x"]), float(b["y"]), float(b["base_z"])),
        rotation_z_deg=float(b["rotation_z"]),
    )


def _build_training_complex(
    b: dict[str, Any],
    col: bpy.types.Collection,
    turret_wing_idx: int,
    arcade_wing_indices: set[int],
    turret_scale: float = 1.0,
    coplanar_depth_insets: dict[int, float] | None = None,
) -> bpy.types.Object:
    """建構篤行樓實訓大樓群（B03_Training_West / B04_Training_East）。

    具備防 Z-fighting 確定性錯高：`dh = -0.08 * (i % 4)`、`skirt_expand = 0.18 - 0.03 * (i % 4)`。
    """
    bbm = BuildingBM()
    floors = int(b["floors"])
    floor_h = float(b["floor_height"])
    skirt_d = float(b["skirt_depth"])
    base_h = floors * floor_h  # 18.5 m
    gf_h = floor_h  # 3.7 m
    upper_floors = max(1, floors - 1)
    insets = coplanar_depth_insets or {}
    from common.arch_primitives import add_open_arch_wall
    if b['id'].startswith('B03'):
        # Lake-facing elevated gallery, with a crosswalk into the centre wing.
        with bbm.wing(-31,-1,90):
            add_open_arch_wall(bbm,-46,50,-2,4.3,2.1,.65,True,
                 [(-43+6*j,5.34,2.62) for j in range(16)],MAT_BRICK,MAT_TRIM)
            for z in (4.38,5.4):
                bbm.box((96,4.96 if z<5 else .09,.2 if z<5 else .08),(2,0 if z<5 else 2.22,z),MAT_WALL if z<5 else MAT_METAL_DARK)
            for j in range(369):
                bbm.box((.046,.048,.96),(-46+j*.26,2.22,4.92),MAT_METAL_DARK)
            for x in range(-46,51,6):
                bbm.box((.56,.54,6.4),(x,-2,1.1),MAT_TRIM)
            for j in (-1,1):
                bbm.box((.47,.47,17.1),(j*2.2,2.2,12.8),MAT_TRIM)
            for j in range(4):
                z=4.45+j*3.8
                bbm.box((4.3,3.95,3.81),(0,.16,z+1.87),MAT_GLASS)
                bbm.box((4.38,.32,.67),(0,2.13,z+.32),MAT_TERRACOTTA)
                for u in (-1,0,1):
                    bbm.box((.07,.13,3.16),(u,2.15,z+2.19),MAT_METAL_DARK)
            _add_octagonal_turret(bbm,20.4,3.42,.64,2.3,1.22,pier_mat=MAT_TRIM)
        # Raised forecourt with stone plinth, entrance canopy and glazed lobby.
        with bbm.wing(-15.5,3):
            bbm.box((28,82,5.76),(0,0,1.52),MAT_STONE)
            bbm.box((28.2,82.3,.18),(0,0,4.41),MAT_PLAZA)
            for y in (-20,19):
                bbm.box((10,9,.24),(9,y,8.28),MAT_TRIM)
                for sy in (-3.7,3.7):
                    bbm.box((.45,.45,3.78),(4.64,y+sy,6.34),MAT_TERRACOTTA)
            for y in (-37,37):
                bbm.box((.15,6,.92),(-13.88,y,4.96),MAT_BRICK)
        for x,y,length in [(1,22,8)]:
            bbm.box((length,4,.36),(x,y,4.27),MAT_WALL)
            for sy in (-1,1):
                bbm.box((length,.15,.96),(x,y+sy*1.88,4.91),MAT_BRICK)
                bbm.box((.45,.45,6.12),(x,y+sy*1.8,1.05),MAT_TRIM)
    else:
        with bbm.wing(-29,9,90):
            add_open_arch_wall(bbm,-14,14,-2,4,1.5,.5,True,
                [(-11.2+5.6*k,5,2.35) for k in range(5)],MAT_BRICK,MAT_TRIM)
            bbm.box((28,4,.36),(0,0,4.13),MAT_WALL)
            bbm.box((28,.22,.91),(0,1.76,4.76),MAT_BRICK)
            bbm.box((28,4.3,.3),(0,0,7.45),MAT_TRIM)
            for x in range(-14,15,7):
                bbm.box((.45,.45,3.1),(x,1.6,5.82),MAT_TERRACOTTA)
                bbm.box((.45,.45,6),(x,-1.6,1),MAT_TRIM)

    for i, w_cfg in enumerate(b["wings"]):
        ww = float(w_cfg["width"])
        wd = float(w_cfg["depth"]) - insets.get(i, 0.0)
        dx = float(w_cfg["dx"])
        dy = float(w_cfg["dy"])
        rot_z = float(w_cfg["rotation_z"])

        # 確定性錯高與裙腳微縮（徹底避免 -2° / +15° / +20° 交錯翼 Z-fighting）
        dh = -0.08 * (i % 4)
        sk_exp = 0.18 - 0.03 * (i % 4)
        wing_h = base_h + dh
        upper_h = wing_h - gf_h

        with bbm.wing(dx, dy, rot_z):
            bbm.skirt(ww, wd, skirt_d, z_top=0.12, expand=sk_exp, mat_key=MAT_SKIRT)
            # 底層：前臨湖／主軸翼用石砌基座＋拱廊，其餘輔翼亦保持石砌底層質感
            bbm.box((ww, wd, gf_h), (0.0, 0.0, gf_h * 0.5), MAT_STONE)
            bbm.box((ww, wd, upper_h), (0.0, 0.0, gf_h + upper_h * 0.5), MAT_WALL)

            # 連續底層石砌拱廊
            if i in arcade_wing_indices:
                arcade_sides = ("-Y", "+Y", "-X", "+X") if max(ww, wd) >= 40.0 else ("-Y", "+Y")
                for side in arcade_sides:
                    bbm.ground_arcade(
                        ww, wd, z0=0.0, h=gf_h, side=side, bay_target=4.2,
                        pier_mat=MAT_STONE, trim_mat=MAT_WALL, back_mat=MAT_RECESS, glass_mat=MAT_GLASS,
                    )
            else:
                long_sides = ("-Y", "+Y") if ww >= wd else ("-X", "+X")
                for side in long_sides:
                    bbm.ground_arcade(
                        ww, wd, z0=0.0, h=gf_h, side=side, bay_target=4.4,
                        pier_mat=MAT_STONE, trim_mat=MAT_WALL, back_mat=MAT_RECESS, glass_mat=MAT_GLASS,
                    )

            # 赤陶色樓層腰線（置於底層拱廊頂邊 +0.16 m 以上）
            _add_belt_course(
                bbm, ww, wd, z_base=gf_h + 0.16,
                band_mat=MAT_TERRACOTTA, trim_mat=MAT_TRIM, overhang=0.28,
            )

            # 上部標準層古典開窗（紅磚窗下板、米黃柱、頂層拱楣窗）
            for side in ("-Y", "+Y", "-X", "+X"):
                span = ww if side in ("-Y", "+Y") else wd
                if span < 8.0:
                    continue
                bbm.facade_windows(
                    ww, wd, z_start=gf_h, floors=upper_floors, floor_h=floor_h, side=side,
                    bay_target=3.5, frame_mat=MAT_TRIM, glass_mat=MAT_GLASS,
                    spandrel_mat=MAT_BRICK, pilaster_mat=MAT_WALL, pilaster_every=2,
                    top_arch=True, edge_margin=0.9,
                )

            # 頂層階梯白簷口＋赤陶紅瓦四坡廡殿頂
            cornice_h = 0.50
            bbm.cornice(ww, wd, z_base=wing_h, h=cornice_h, overhang=0.46, mat_key=MAT_TRIM, stepped=True)
            ridge_h = max(2.4, min(3.4, min(ww, wd) * 0.20))
            bbm.hip_roof(
                ww, wd, z_base=wing_h + cornice_h, ridge_h=ridge_h, overhang=0.62,
                roof_mat=MAT_ROOF, ridge_mat=MAT_ROOF, fascia_h=0.24, fascia_mat=MAT_TRIM,
                along_axis="auto",
            )

            # 主臨湖前翼中央八角切角地標屋頂亭（呼應 s_3623736/pano_b.jpg 篤行樓）
            if i == turret_wing_idx:
                from common.arch_primitives import add_open_arch_wall
                edge=-wd/2
                n=int(ww/4.9)
                pitch=(ww-1)/n
                add_open_arch_wall(bbm,-ww/2,ww/2,-.46,3.79,edge-2.4,.46,True,
                    [(-ww/2+.5+(k+.5)*pitch,pitch-.56,2.37) for k in range(n)],MAT_BRICK,MAT_TRIM)
                bbm.box((ww,2.9,.24),(0,edge-1.25,3.86),MAT_TRIM)
                for sign in (-1,1):
                    with bbm.wing(sign*(ww*.25+1.6),edge-2.54):
                        span=ww/2-3.4
                        bbm.box((span,.08,.09),(0,0,4.94),MAT_METAL_DARK)
                        for j in range(int(span/.26)):
                            bbm.box((.037,.037,.97),(-span/2+j*.26,0,4.45),MAT_METAL_DARK)
                with bbm.wing(0,edge+.35):
                    for k in (-1,0,1):
                        with bbm.wing(0,0,k*45):
                            bbm.box((.42,.4,16.5),(-1.24,-2.88,12.04),MAT_TRIM)
                            for j in range(4):
                                z=4+j*floor_h
                                bbm.box((2.39,.18,3.58),(0,-2.65,z+1.8),MAT_GLASS if j==3 else MAT_RECESS)
                                bbm.box((2.49,.28,.61),(0,-2.9,z+.34),MAT_TERRACOTTA)
                                bbm.box((2.5,.09,.076),(0,-2.94,z+1.18),MAT_METAL_DARK)
                    bbm.box((6.5,4.5,.35),(0,-1.25,20.1),MAT_TRIM)
                    _add_octagonal_turret(
                    bbm,
                    z_base=20.28,
                    radius=3.4 * turret_scale,
                    shaft_h=2.4 * turret_scale,
                    belvedere_h=2.6 * turret_scale,
                    roof_h=2.3 * turret_scale,
                    wall_mat=MAT_WALL,
                    trim_mat=MAT_TRIM,
                    roof_mat=MAT_ROOF,
                    pier_mat=MAT_TERRACOTTA,
                    glass_mat=MAT_GLASS,
                    recess_mat=MAT_RECESS,
                )
                # 前翼中央低台階入口廣場襯托（skirt 與 plaza 同一區域座標）
                with bbm.wing(0.0, -wd * 0.5 - 1.6, 0.0):
                    bbm.skirt(14.0, 3.6, skirt_d, z_top=0.32, expand=0.14, mat_key=MAT_SKIRT)
                    bbm.box((14.0, 3.6, 0.34), (0.0, 0.0, 0.17), MAT_PLAZA)

    return bbm.finalize(
        name=b["id"],
        collection=col,
        location=(float(b["x"]), float(b["y"]), float(b["base_z"])),
        rotation_z_deg=float(b["rotation_z"]),
    )


def build_zone_b() -> dict[str, Any]:
    """冪等建構 Zone_B 全部 4 棟建築（嚴格跳過已完成之 B01_SouthGate）。"""
    ensure_metric_units()
    init_all_materials(force_update=False)
    col = reset_collection(COLLECTION_NAME)

    buildings = load_zone_buildings("Zone_B")
    hide_preview_objects([b["id"] for b in buildings], hide=True)

    objs: list[bpy.types.Object] = []
    summaries: list[dict[str, Any]] = []
    total_faces = 0

    for b in buildings:
        bid = b["id"]
        if bid == "B02a_Library":
            from buildings.b02a_library import build_b02a_library

            lib_res = build_b02a_library(parent_col=col)
            obj = bpy.data.objects[lib_res["object"]]
        elif bid == "B02b_Admin":
            from buildings.b02b_admin import build_b02b_admin

            adm_res = build_b02b_admin(parent_col=col)
            obj = bpy.data.objects[adm_res["object"]]
        elif bid == "B03_Training_West":
            # Wing 3 與 Wing 2 的 +Y 面原共面 (-14.0)，微縮 Wing 3 景深 0.36m 消除 Z-fighting
            obj = _build_training_complex(
                b,
                col,
                turret_wing_idx=5,
                arcade_wing_indices={0, 5},
                turret_scale=0.92,
                coplanar_depth_insets={3: 0.36},
            )
        elif bid == "B04_Training_East":
            obj = _build_training_complex(
                b,
                col,
                turret_wing_idx=2,
                arcade_wing_indices={0, 2},
                turret_scale=1.08,
            )
        else:
            continue

        faces = len(obj.data.polygons)
        verts = len(obj.data.vertices)
        objs.append(obj)
        total_faces += faces
        summaries.append(
            {
                "id": bid,
                "name": b["name"],
                "faces": faces,
                "verts": verts,
            }
        )

    return {
        "collection": COLLECTION_NAME,
        "buildings": summaries,
        "object_count": len(objs),
        "total_faces": total_faces,
    }


if __name__ == "__main__":
    print(build_zone_b())
