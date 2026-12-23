"""階段三 Zone_C 建築群量產腳本（宿舍區、食堂、商學院、校醫室，共 14 棟）。

依據：
- 開發文檔/footprints.json v2.0（嚴格讀取 base_z、rotation_z、skirt_depth、wings）
- 實景參考：s_3623710 (pano_b/pano_r/pano_l)、s_3623715 (pano_r 秀雅園入口與外窗)
- 共用工具：common.building_kit.BuildingBM、common.materials (零新材質建立)

建築清單（14 棟，Collection: Zone_C_Dorms）：
- C01_Canteen (3F×4.0m, 紅瓦折邊平屋頂＋採光天窗＋樓梯間)
- C02_BusinessCollege (3F×3.4m, 5 翼米白合院＋連續內凹走廊)
- C03_Qinggong_1 (5F×3.1m, 旋轉 21°)
- C04_Qinggong_2 (5F×3.1m)
- C04b_Clinic (3F×3.4m, 底層藍灰裙帶＋白灰上層)
- C05_Junyi (6F×3.1m, 5 翼合院)
- C07_Yiqun (6F×3.1m, 5 翼合院)
- C09_Xiuya_South (5F×3.1m, 4 翼, skirt 4.5m, 南側山牆入口門廊)
- C10_Xiuya_Mid (5F×3.1m, 3 翼, skirt 4.5m)
- C11_Xiuya_North (5F×3.1m, 3 翼含 45° 角樓 +0.40m 拔高攢尖紅瓦頂, skirt 4.5m)
- C12_Xuanyu_3A (5F×3.1m, 2 折角翼, skirt 4.5m)
- C13_Yulan_3B (5F×3.1m, 2 折角翼, skirt 4.5m)
- C14_Dorm_9 (5F×3.1m, 2 平行翼, skirt 4.5m)
- C15_Boya_5 (5F×3.1m, 6 翼, skirt 4.5m)
"""

from __future__ import annotations

from common.building_kit import BuildingBM, load_zone_buildings
from common.materials import init_all_materials
from common.mesh_utils import ensure_metric_units, reset_collection

COLLECTION_NAME = "Zone_C_Dorms"


# ---------------------------------------------------------------------------
# 反 Z-fighting 與基礎幾何輔助
# ---------------------------------------------------------------------------

def _wing_anti_z_params(
    idx: int,
    wing: dict,
    ew_idx: int,
    is_xiuya_tower: bool = False,
) -> tuple[float, float, float, float, float]:
    """回傳 (w_eff, d_eff, dz_roof, skirt_expand, skirt_z_top) 避免共面閃爍。

    規則：
    - C11 45° 角樓：維持原尺寸 15×15m，dz_roof=+0.40m 明顯拔高。
    - 主要東西向翼 (w >= d 且 |rot_z| <= 1°)：dz_roof = -0.04 * (ew_idx % 3)；
      若為後續重複東西向翼則微內縮避免平行貼面共面（如 C14 / C05）。
    - 次要南北向或斜交翼 (d > w 或 |rot_z| > 1°)：dz_roof = -0.10 - 0.03 * (idx % 3)，
      長度與進深各端內縮 0.06m（總減 0.12m）。
    - 裙腳外擴依 idx % 4 遞減 0.18 -> 0.09m，頂面亦微錯位 0.008m。
    """
    w = float(wing["width"])
    d = float(wing["depth"])
    rot_z = float(wing.get("rotation_z", 0.0))

    if is_xiuya_tower:
        return w, d, 0.40, 0.20, 0.14

    skirt_expand = 0.18 - 0.03 * (idx % 4)
    skirt_z_top = 0.13 - 0.008 * idx

    if w >= d and abs(rot_z) <= 1.0:
        dz_roof = -0.04 * (ew_idx % 3)
        if ew_idx == 0:
            return w, d, dz_roof, skirt_expand, skirt_z_top
        return max(1.0, w - 0.12), max(1.0, d - 0.06), dz_roof, skirt_expand, skirt_z_top

    dz_roof = -0.10 - 0.03 * (idx % 3)
    return max(1.0, w - 0.12), max(1.0, d - 0.12), dz_roof, skirt_expand, skirt_z_top


def _add_projecting_bay_windows(
    bbm: BuildingBM,
    w: float,
    d: float,
    z_start: float,
    floors: int,
    floor_h: float,
    side: str,
    bay_target: float = 3.8,
    edge_margin: float = 1.2,
    frame_mat: str = "wall_white_gray",
    glass_mat: str = "glass_semi_refl",
) -> None:
    """於宿舍長立面間隔附加凸出白框飄窗（呼應 s_3623715/pano_r.jpg 實景語彙）。"""
    span, wc, sgn, is_y = bbm._side_frame(w, d, side)
    usable = span - edge_margin * 2.0
    if usable < 3.6 or floors <= 0:
        return

    n_bays = max(1, int(round(usable / max(2.2, bay_target))))
    bay_w = usable / n_bays
    proj_w = min(bay_w * 0.66, bay_w - 0.55)
    proj_h = floor_h * 0.60
    sill_h = floor_h * 0.24
    proj_depth = 0.34

    for r in range(floors):
        zf0 = z_start + r * floor_h
        z_mid = zf0 + sill_h + proj_h * 0.5
        for bi in range(n_bays):
            if bi % 2 != 0:
                continue
            u_c = -usable * 0.5 + (bi + 0.5) * bay_w
            # 白框外凸飄窗箱體上下與兩側框
            bbm._place_on_side(
                is_y, wc, sgn, u_c, proj_depth * 0.5, zf0 + sill_h - 0.05,
                proj_w + 0.14, proj_depth + 0.06, 0.11, frame_mat,
            )
            bbm._place_on_side(
                is_y, wc, sgn, u_c, proj_depth * 0.5, zf0 + sill_h + proj_h + 0.05,
                proj_w + 0.14, proj_depth + 0.06, 0.11, frame_mat,
            )
            for su_s in (-1.0, 1.0):
                bbm._place_on_side(
                    is_y, wc, sgn, u_c + su_s * (proj_w * 0.5), proj_depth * 0.5, z_mid,
                    0.12, proj_depth, proj_h + 0.08, frame_mat,
                )
            # 飄窗前景玻璃與中梃
            bbm._place_on_side(
                is_y, wc, sgn, u_c, proj_depth - 0.04, z_mid,
                proj_w - 0.16, 0.06, proj_h - 0.08, glass_mat,
            )
            bbm._place_on_side(
                is_y, wc, sgn, u_c, proj_depth - 0.02, z_mid,
                0.06, 0.08, proj_h - 0.06, frame_mat,
            )


def _add_dorm_facade_detail(
    bbm: BuildingBM,
    w: float,
    d: float,
    z_start: float,
    floors: int,
    floor_h: float,
    bay_target_long: float = 3.8,
) -> None:
    """為單翼宿舍量體配置長面凹陷陽台＋白框飄窗＋山牆端面簡潔開窗。"""
    if w >= d:
        long_balcony_side, long_bay_side = "-Y", "+Y"
        end_sides = ("-X", "+X")
    else:
        long_balcony_side, long_bay_side = "+X", "-X"
        end_sides = ("-Y", "+Y")

    # 主向陽／內庭長立面：連續凹陷陽台＋白色實板護欄
    bbm.facade_windows(
        w, d, z_start, floors, floor_h,
        side=long_balcony_side,
        bay_target=bay_target_long,
        win_w_ratio=0.62,
        win_h_ratio=0.56,
        sill_ratio=0.22,
        frame_mat="wall_white_gray",
        glass_mat="glass_semi_refl",
        balcony_recess=True,
        rail_mat="wall_white_gray",
        recess_mat="window_dark_recess",
        edge_margin=1.1,
    )
    # 另一側長立面：規整窗列＋間隔凸出白框飄窗
    bbm.facade_windows(
        w, d, z_start, floors, floor_h,
        side=long_bay_side,
        bay_target=bay_target_long,
        win_w_ratio=0.54,
        win_h_ratio=0.54,
        sill_ratio=0.26,
        frame_mat="wall_white_gray",
        glass_mat="glass_semi_refl",
        balcony_recess=False,
        edge_margin=1.2,
    )
    _add_projecting_bay_windows(
        bbm, w, d, z_start, floors, floor_h,
        side=long_bay_side,
        bay_target=bay_target_long,
        edge_margin=1.2,
    )
    # 兩端窄山牆面：克制規整的小開窗
    for side in end_sides:
        bbm.facade_windows(
            w, d, z_start, floors, floor_h,
            side=side,
            bay_target=4.8,
            win_w_ratio=0.38,
            win_h_ratio=0.44,
            sill_ratio=0.30,
            frame_mat="wall_white_gray",
            glass_mat="glass_semi_refl",
            edge_margin=1.6,
        )


def _add_canteen_ribbon_windows(
    bbm: BuildingBM,
    w: float,
    d: float,
    floors: int,
    floor_h: float,
    side: str,
    bay_target: float = 4.8,
    edge_margin: float = 1.2,
) -> None:
    """為 C01 食堂建立水平帶狀採光窗、白色豎向壁柱與淺藍灰窗台飾條。"""
    span, wc, sgn, is_y = bbm._side_frame(w, d, side)
    usable = span - edge_margin * 2.0
    if usable < 2.4 or floors <= 0:
        return

    n_bays = max(1, int(round(usable / max(3.0, bay_target))))
    bay_w = usable / n_bays
    total_h = floors * floor_h

    # 連續白灰外凸壁柱
    for bi in range(n_bays + 1):
        u_p = -usable * 0.5 + bi * bay_w
        bbm._place_on_side(
            is_y, wc, sgn, u_p, 0.14, total_h * 0.5,
            0.34, 0.28, total_h, "wall_white_gray",
        )

    for r in range(floors):
        zf0 = r * floor_h
        sill_h = floor_h * 0.26
        win_h = floor_h * 0.48
        z_mid = zf0 + sill_h + win_h * 0.5
        # 水平連續窗帶暗影退縮槽＋半反射玻璃
        bbm._place_on_side(
            is_y, wc, sgn, 0.0, 0.03, z_mid,
            usable, 0.06, win_h, "window_dark_recess",
        )
        bbm._place_on_side(
            is_y, wc, sgn, 0.0, 0.07, z_mid,
            usable - 0.16, 0.04, win_h - 0.10, "glass_semi_refl",
        )
        # 窗台藍灰細線飾帶與頂底白灰水平框
        bbm._place_on_side(
            is_y, wc, sgn, 0.0, 0.09, zf0 + sill_h - 0.08,
            usable + 0.10, 0.14, 0.16, "accent_blue_gray",
        )
        bbm._place_on_side(
            is_y, wc, sgn, 0.0, 0.10, zf0 + sill_h + win_h + 0.06,
            usable + 0.12, 0.16, 0.12, "wall_white_gray",
        )
        # 層間樓板腰線
        if r > 0:
            bbm._place_on_side(
                is_y, wc, sgn, 0.0, 0.12, zf0,
                usable + 0.36, 0.24, 0.24, "wall_white_gray",
            )
        # 每開間兩條細豎中梃
        for bi in range(n_bays):
            u_c = -usable * 0.5 + (bi + 0.5) * bay_w
            for frac in (-0.18, 0.18):
                bbm._place_on_side(
                    is_y, wc, sgn, u_c + bay_w * frac, 0.09, z_mid,
                    0.07, 0.08, win_h - 0.08, "wall_white_gray",
                )


def _add_canteen_mansard_collar(
    bbm: BuildingBM,
    w: float,
    d: float,
    z_eave: float,
    collar_w: float = 2.8,
    overhang: float = 0.65,
    collar_h: float = 1.55,
    deck_z: float = 12.22,
) -> None:
    """為食堂平屋頂建立封閉式 45° 斜接紅瓦四周坡簷環（非單一大坡頂）。"""
    hw_o = w * 0.5 + overhang
    hd_o = d * 0.5 + overhang
    hw_i = w * 0.5 - collar_w
    hd_i = d * 0.5 - collar_w
    z0 = z_eave
    z1 = z_eave + collar_h

    # 外圈白色簷口封邊底板（承托紅瓦斜坡）
    bbm.box((hw_o * 2.0, hd_o * 2.0, 0.28), (0.0, 0.0, z0 - 0.14), "wall_white_gray")
    # 內側平屋頂深灰水泥樓面
    bbm.box((w - 0.2, d - 0.2, deck_z - (z0 - 0.02)), (0.0, 0.0, (deck_z + z0 - 0.02) * 0.5), "roof_flat_gray")

    mi_tile = bbm.mat_idx("roof_red_tile")
    mi_wall = bbm.mat_idx("wall_white_gray")

    o = [
        bbm._new_vert((-hw_o, -hd_o, z0)),
        bbm._new_vert((hw_o, -hd_o, z0)),
        bbm._new_vert((hw_o, hd_o, z0)),
        bbm._new_vert((-hw_o, hd_o, z0)),
    ]
    t = [
        bbm._new_vert((-hw_i, -hd_i, z1)),
        bbm._new_vert((hw_i, -hd_i, z1)),
        bbm._new_vert((hw_i, hd_i, z1)),
        bbm._new_vert((-hw_i, hd_i, z1)),
    ]
    b = [
        bbm._new_vert((-hw_i, -hd_i, z0)),
        bbm._new_vert((hw_i, -hd_i, z0)),
        bbm._new_vert((hw_i, hd_i, z0)),
        bbm._new_vert((-hw_i, hd_i, z0)),
    ]

    for i in range(4):
        j = (i + 1) % 4
        # 四向紅瓦斜坡外環
        bbm._make_face((o[i], o[j], t[j], t[i]), mi_tile)
        # 內側白灰女兒牆立面
        bbm._make_face((t[i], t[j], b[j], b[i]), mi_wall)
        # 底部封口簷底板
        bbm._make_face((o[j], o[i], b[i], b[j]), mi_wall)

    # 頂端紅瓦壓脊條與內側細壓頂
    cap_w = 0.26
    cap_h = 0.16
    zc = z1 + cap_h * 0.5 - 0.02
    bbm.box((hw_i * 2.0 + cap_w, cap_w, cap_h), (0.0, -hd_i, zc), "roof_red_tile")
    bbm.box((hw_i * 2.0 + cap_w, cap_w, cap_h), (0.0, hd_i, zc), "roof_red_tile")
    bbm.box((cap_w, hd_i * 2.0 - cap_w, cap_h), (-hw_i, 0.0, zc), "roof_red_tile")
    bbm.box((cap_w, hd_i * 2.0 - cap_w, cap_h), (hw_i, 0.0, zc), "roof_red_tile")


def _add_skylight(
    bbm: BuildingBM,
    cx: float,
    cy: float,
    z_deck: float,
    sw: float,
    sd: float,
    curb_h: float = 0.48,
    ridge_h: float = 1.40,
) -> None:
    """建立食堂屋頂雙坡玻璃採光天窗（含水泥底座、玻璃坡面與深灰鋼構骨料）。"""
    with bbm.wing(dx=cx, dy=cy, dz=z_deck):
        # 水泥反坎底座
        bbm.box((sw + 0.30, sd + 0.30, curb_h), (0.0, 0.0, curb_h * 0.5), "concrete_plaza")
        z0 = curb_h
        z1 = curb_h + ridge_h
        hw, hd = sw * 0.5, sd * 0.5

        mi_glass = bbm.mat_idx("glass_semi_refl")
        mi_metal = bbm.mat_idx("metal_dark_gray")
        v0 = bbm._new_vert((-hw, -hd, z0))
        v1 = bbm._new_vert((hw, -hd, z0))
        v2 = bbm._new_vert((hw, hd, z0))
        v3 = bbm._new_vert((-hw, hd, z0))
        r0 = bbm._new_vert((0.0, -hd, z1))
        r1 = bbm._new_vert((0.0, hd, z1))

        bbm._make_face((v1, v2, r1, r0), mi_glass)
        bbm._make_face((v3, v0, r0, r1), mi_glass)
        bbm._make_face((v0, v1, r0), mi_metal)
        bbm._make_face((v2, v3, r1), mi_metal)
        bbm._make_face((v3, v2, v1, v0), mi_metal)

        # 脊梁與兩側簷框
        bbm.box((0.16, sd + 0.12, 0.14), (0.0, 0.0, z1 + 0.04), "metal_dark_gray")
        for sx in (-hw, hw):
            bbm.box((0.14, sd + 0.14, 0.12), (sx, 0.0, z0 + 0.05), "metal_dark_gray")
        # 橫向鋁框肋條
        n_ribs = max(3, int(round(sd / 3.4)))
        for i in range(n_ribs + 1):
            ry = -hd + sd * (i / n_ribs)
            bbm.box((sw * 0.56, 0.10, 0.10), (hw * 0.5, ry, z0 + ridge_h * 0.5 + 0.03), "metal_dark_gray", rot_y_deg=29.0)
            bbm.box((sw * 0.56, 0.10, 0.10), (-hw * 0.5, ry, z0 + ridge_h * 0.5 + 0.03), "metal_dark_gray", rot_y_deg=-29.0)


def _add_xiuya_south_porch(
    bbm: BuildingBM,
    cx: float,
    cy: float,
    skirt_depth: float,
) -> None:
    """建立 C09_Xiuya_South 南側黃色山牆入口門廊（參考 s_3623715/pano_r.jpg）。"""
    pw, pd, wall_h = 11.8, 5.4, 6.1
    with bbm.wing(dx=cx, dy=cy):
        # 延伸至坡地下的深灰毛石基座與門廊平台
        bbm.skirt(pw + 0.6, pd + 0.6, skirt_depth, z_top=0.16, expand=0.16, mat_key="stone_base_gray")
        bbm.box((pw + 1.0, pd + 1.0, 0.22), (0.0, 0.0, 0.11), "concrete_plaza")
        # 南側 4 級入口寬石階
        from buildings.env_ground_roads import get_live_terrain_sampler
        ground=get_live_terrain_sampler()
        drop=18.82-ground(67,41.6)
        for si in range(16):
            step_y = -pd * 0.5 - 0.55 - si * 0.39
            step_z = 0.16 - si * drop/15
            bbm.box((pw - 1.2, .405, 4.8), (0.0, step_y, step_z - 2.4), "stone_ashlar_gray")

            bbm.box((pw-1.17,.049,.045),(0,step_y-.189,step_z-.015),'wall_cream')
            for sx in (-1,1):
                bbm.box((.52,.41,4.8),(sx*5.55,step_y,step_z-2.12),'stone_base_gray')
        # 門廊左右黃牆柱墩與上部山牆橫楣
        bbm.box((pw, pd, wall_h), (0.0, 0.0, wall_h * 0.5), "wall_dorm_yellow")
        # 南側內凹入口陰影門洞與玻璃門
        door_w, door_h = 7.6, 3.2
        bbm.box((door_w, 0.28, door_h), (0.0, -pd * 0.5 + 0.02, door_h * 0.5 + 0.16), "window_dark_recess")
        bbm.box((door_w - 0.8, 0.10, door_h - 0.30), (0.0, -pd * 0.5 - 0.15, door_h * 0.5 + 0.16), "glass_semi_refl")
        for mx in (-1.8, 0.0, 1.8):
            bbm.box((0.12, 0.16, door_h - 0.20), (mx, -pd * 0.5 - 0.19, door_h * 0.5 + 0.16), "metal_dark_gray")
        # 門洞深灰橫梁與金色校區牌匾飾條（秀雅園位置提示）
        bbm.box((door_w + 0.6, 0.38, 0.38), (0.0, -pd * 0.5 - 0.08, door_h + 0.34), "metal_dark_gray")
        bbm.box((5.35,.16,1.05),(0,-2.74,5.76),'glass_arch_dark')
        for x in (-2.64,-1.32,0,1.32,2.64):
            bbm.box((.08,.09,1.06),(x,-2.86,5.76),'wall_white_gray')

        # 南向黃色三角形雙坡山牆＋紅瓦屋面
        bbm.gable_roof(
            pw, pd, wall_h,
            ridge_h=2.7,
            overhang=0.035,
            roof_mat="roof_red_tile",
            gable_mat="wall_dorm_yellow",
            fascia_mat="wall_white_gray",
            along_axis="y",
        )
        # 山牆內弧形高窗提示（階梯狀大跨距窗格＋白色窗欞）
        bbm._make_face([bbm._new_vert(v) for v in ((-5.935,-2.75,6.3),(5.935,-2.75,6.3),(0,-2.75,9.0))],bbm.mat_idx("wall_dorm_yellow"))
        fy = -pd * 0.5 - 0.10
        bbm.box((4.8, 0.12, 1.45), (0.0, fy, wall_h + 1.05), "glass_semi_refl")
        bbm.box((3.0, 0.12, 0.52), (0.0, fy, wall_h + 1.98), "glass_semi_refl")
        for wx in (-2.4, -1.2, 0.0, 1.2, 2.4):
            h_m = 1.95 if abs(wx) <= 1.2 else 1.48
            bbm.box((0.10, 0.16, h_m), (wx, fy - 0.03, wall_h + 0.32 + h_m * 0.5), "wall_white_gray")
        bbm.box((5.0, 0.18, 0.12), (0.0, fy - 0.03, wall_h + 0.34), "wall_white_gray")
        bbm.box((5.0, 0.18, 0.12), (0.0, fy - 0.03, wall_h + 1.05), "wall_white_gray")
        bbm.box((4.9, 0.18, 0.12), (0.0, fy - 0.03, wall_h + 1.76), "wall_white_gray")


# ---------------------------------------------------------------------------
# 各類型建築建構函式
# ---------------------------------------------------------------------------

def _build_c01_canteen(b: dict, col) -> object:
    """C01_Canteen：白灰水平帶狀窗＋平屋頂四周紅瓦斜坡環＋玻璃天窗＋雙紅瓦樓梯間。"""
    bbm = BuildingBM()
    w = float(b["width"])
    d = float(b["depth"])
    floors = int(b["floors"])
    fh = float(b["floor_height"])
    h = floors * fh
    skirt_d = float(b["skirt_depth"])

    # 毛石裙腳與主體白灰外牆
    bbm.skirt(w, d, skirt_d, z_top=0.22, expand=0.22, mat_key="stone_base_gray")
    bbm.box((w, d, h), (0.0, 0.0, h * 0.5), "wall_white_gray")

    # 四立面水平帶狀採光窗
    for side, bay_t in (("-Y", 4.8), ("+Y", 4.8), ("-X", 5.0), ("+X", 5.0)):
        _add_canteen_ribbon_windows(bbm, w, d, floors, fh, side=side, bay_target=bay_t)

    # 東側（面向運動場）與南側入口雨棚
    bbm.box((2.4, 16.0, 0.28), (w * 0.5 + 1.15, -6.0, 3.85), "accent_blue_gray")
    bbm.box((2.1, 15.2, 0.12), (w * 0.5 + 1.05, -6.0, 3.70), "glass_semi_refl")
    bbm.box((14.0, 2.2, 0.28), (0.0, -d * 0.5 - 1.05, 3.85), "accent_blue_gray")
    bbm.box((13.2, 1.9, 0.12), (0.0, -d * 0.5 - 0.95, 3.70), "glass_semi_refl")

    bbm.box((13,.27,3.3),(0,-d/2-.29,1.83),'glass_arch_dark')
    for j in range(-5,6):
        bbm.box((.11,.26,3.32),(j*1.21,-d/2-.46,1.84),'metal_stainless')
    for j in range(4):
        bbm.box((11,.52,1),(0,-d/2-.64-.51*j,-.04-.15*j),'stone_ashlar_gray')
    bbm.box((2,6,.21),(6.5,-d/2-3,.115),'concrete_plaza',rot_x_deg=5)
    # 封閉式紅瓦四周斜坡環＋深灰水泥平屋頂
    deck_z = h + 0.22
    _add_canteen_mansard_collar(
        bbm, w, d,
        z_eave=h + 0.10,
        collar_w=2.8,
        overhang=0.65,
        collar_h=1.55,
        deck_z=deck_z,
    )

    # 3 座雙坡玻璃採光天窗（平行長軸配置）
    _add_skylight(bbm, -10.5, -14.5, deck_z, sw=5.0, sd=20.0)
    _add_skylight(bbm, -10.5, 16.0, deck_z, sw=5.0, sd=18.0)
    _add_skylight(bbm, 8.2, 1.5, deck_z, sw=5.2, sd=22.0)

    # 2 座紅瓦廡殿頂屋頂樓梯間（東側近紅瓦環，呼應 pano_b/pano_r）
    for py in (-24.5, 24.5):
        with bbm.wing(dx=19.2, dy=py, dz=deck_z):
            pw, pd, ph = 8.4, 8.8, 3.2
            bbm.box((pw, pd, ph), (0.0, 0.0, ph * 0.5), "wall_white_gray")
            bbm.box((2.4, 0.16, 2.2), (0.0, -pd * 0.5 - 0.02, 1.15), "window_dark_recess")
            bbm.box((0.16, 2.8, 1.3), (-pw * 0.5 - 0.02, 0.0, 1.9), "window_dark_recess")
            bbm.hip_roof(
                pw, pd, ph,
                ridge_h=1.85,
                overhang=0.55,
                roof_mat="roof_red_tile",
                ridge_mat="roof_red_tile",
                fascia_h=0.22,
                fascia_mat="wall_white_gray",
            )

    # 2 組低矮空調／排風機組箱體（增添鳥瞰真實感）
    for my in (-30.0, 29.0):
        with bbm.wing(dx=-16.5, dy=my, dz=deck_z):
            bbm.box((4.4, 5.2, 0.25), (0.0, 0.0, 0.125), "concrete_plaza")
            bbm.box((3.2, 3.8, 1.35), (0.0, 0.0, 0.92), "metal_dark_gray")

    return bbm.finalize(
        name=b["id"],
        collection=col,
        location=(float(b["x"]), float(b["y"]), float(b["base_z"])),
        rotation_z_deg=float(b.get("rotation_z", 0.0)),
    )


def _build_c02_business_college(b: dict, col) -> object:
    """C02_BusinessCollege：5 翼米白合院＋連續內凹走廊＋紅瓦廡殿頂。"""
    bbm = BuildingBM()
    floors = int(b["floors"])
    fh = float(b["floor_height"])
    base_h = floors * fh
    skirt_d = float(b["skirt_depth"])
    wings = b.get("wings") or [{"dx": 0.0, "dy": 0.0, "width": b["width"], "depth": b["depth"], "rotation_z": 0.0}]

    ew_idx = 0
    for idx, wing in enumerate(wings):
        w_raw = float(wing["width"])
        d_raw = float(wing["depth"])
        rot_z = float(wing.get("rotation_z", 0.0))
        is_ew = w_raw >= d_raw and abs(rot_z) <= 1.0
        w_eff, d_eff, dz_roof, skirt_exp, skirt_z_top = _wing_anti_z_params(idx, wing, ew_idx)
        if is_ew:
            ew_idx += 1

        total_h = base_h + dz_roof
        win_fh = (total_h - 0.14) / floors

        with bbm.wing(dx=float(wing["dx"]), dy=float(wing["dy"]), rot_z_deg=rot_z):
            bbm.skirt(w_eff, d_eff, skirt_d, z_top=skirt_z_top, expand=skirt_exp, mat_key="stone_base_gray")
            bbm.box((w_eff, d_eff, total_h), (0.0, 0.0, total_h * 0.5), "wall_cream")
            # 層間白色腰線與挑簷
            for fl in range(1, floors):
                bbm.cornice(w_eff, d_eff, fl * win_fh + 0.10, h=0.20, overhang=0.20, mat_key="wall_white_gray")
            bbm.cornice(w_eff, d_eff, total_h - 0.16, h=0.22, overhang=0.30, mat_key="wall_white_gray")

            # 長邊採連續內凹走廊陽台，短端採規整窗格
            if w_eff >= d_eff:
                long_sides, short_sides = ("-Y", "+Y"), ("-X", "+X")
            else:
                long_sides, short_sides = ("-X", "+X"), ("-Y", "+Y")

            for s_i, side in enumerate(long_sides):
                bbm.facade_windows(
                    w_eff, d_eff, 0.14, floors, win_fh,
                    side=side,
                    bay_target=3.8,
                    win_w_ratio=0.66 if s_i == 0 else 0.58,
                    win_h_ratio=0.56,
                    sill_ratio=0.24,
                    frame_mat="wall_white_gray",
                    glass_mat="glass_semi_refl",
                    balcony_recess=(s_i == 0),
                    rail_mat="wall_white_gray",
                    recess_mat="window_dark_recess",
                    edge_margin=1.1,
                )
            for side in short_sides:
                bbm.facade_windows(
                    w_eff, d_eff, 0.14, floors, win_fh,
                    side=side,
                    bay_target=4.2,
                    win_w_ratio=0.46,
                    win_h_ratio=0.48,
                    sill_ratio=0.28,
                    frame_mat="wall_white_gray",
                    glass_mat="glass_semi_refl",
                    edge_margin=1.4,
                )

            ridge_h = min(3.1, max(2.1, min(w_eff, d_eff) * 0.18))
            bbm.hip_roof(
                w_eff, d_eff, total_h,
                ridge_h=ridge_h,
                overhang=0.58,
                roof_mat="roof_red_tile",
                ridge_mat="roof_red_tile",
                fascia_h=0.22,
                fascia_mat="wall_white_gray",
            )

    for sy in (-12,10):
        for z in (3.4,6.8):
            bbm.box((9.5,3,.27),(-13.45,sy,z),'wall_cream')
            for dy in (-1.43,1.43):
                bbm.box((9.4,.14,.93),(-13.45,sy+dy,z+.56),'wall_white_gray')
        for dx in (-3,3):
            bbm.box((.45,.45,7.9),(-13.45+dx,sy,2.8),'stone_base_gray')
    for z in (3.4,6.8):
        bbm.box((3,32,.26),(32,4,z),'wall_cream')
        bbm.box((.18,32,.88),(33.42,4,z+.54),'wall_white_gray')
    for y in range(-12,21,4):
        bbm.box((.4,.4,11.4),(33.22,y,4.43),'wall_cream')
    # 南翼入口雨棚提示
    bbm.box((10.0, 2.0, 0.24), (-3.0, -29.4, 3.45), "wall_white_gray")
    bbm.box((9.2, 1.7, 0.10), (-3.0, -29.3, 3.30), "glass_semi_refl")

    return bbm.finalize(
        name=b["id"],
        collection=col,
        location=(float(b["x"]), float(b["y"]), float(b["base_z"])),
        rotation_z_deg=float(b.get("rotation_z", 0.0)),
    )


def _build_c04b_clinic(b: dict, col) -> object:
    """C04b_Clinic：底層藍灰裙帶＋白灰上層牆體＋紅瓦廡殿頂。"""
    bbm = BuildingBM()
    w = float(b["width"])
    d = float(b["depth"])
    floors = int(b["floors"])
    fh = float(b["floor_height"])
    h = floors * fh
    skirt_d = float(b["skirt_depth"])

    bbm.skirt(w, d, skirt_d, z_top=0.18, expand=0.20, mat_key="stone_base_gray")
    # 底層藍灰外飾裙帶（微外擴避免與上層牆共面）
    bbm.box((w + 0.06, d + 0.06, fh), (0.0, 0.0, fh * 0.5), "accent_blue_gray")
    # 上部白灰牆體
    upper_h = max(1.0, h - fh)
    bbm.box((w, d, upper_h), (0.0, 0.0, fh + upper_h * 0.5), "wall_white_gray")
    # 層間白灰腰線與頂部挑簷
    bbm.cornice(w, d, fh - 0.10, h=0.24, overhang=0.24, mat_key="wall_white_gray")
    bbm.cornice(w, d, h - 0.16, h=0.22, overhang=0.30, mat_key="wall_white_gray")

    # 四立面規整窗列
    for side in ("-Y", "+Y"):
        bbm.facade_windows(
            w, d, 0.14, floors, (h - 0.14) / floors,
            side=side,
            bay_target=3.8,
            win_w_ratio=0.56,
            win_h_ratio=0.52,
            sill_ratio=0.28,
            frame_mat="wall_white_gray",
            glass_mat="glass_semi_refl",
            edge_margin=1.4,
        )
    for side in ("-X", "+X"):
        bbm.facade_windows(
            w, d, 0.14, floors, (h - 0.14) / floors,
            side=side,
            bay_target=4.5,
            win_w_ratio=0.44,
            win_h_ratio=0.46,
            sill_ratio=0.28,
            frame_mat="wall_white_gray",
            glass_mat="glass_semi_refl",
            edge_margin=1.6,
        )

    bbm.box((6,.42,2.92),(0,-d/2-.16,1.5),'glass_arch_dark')
    for x in range(-3,4):
        bbm.box((.09,.13,2.86),(x,-d/2-.38,1.51),'metal_stainless')
    for x in (-4,4):
        bbm.box((.38,.38,4.1),(x,-d/2-1.84,1.08),'wall_cream')
    # 南側校醫室入口小雨棚
    bbm.box((9.6, 2.2, 0.28), (0.0, -d * 0.5 - 1.05, fh - 0.10), "accent_blue_gray")
    bbm.box((8.8, 1.9, 0.10), (0.0, -d * 0.5 - 0.95, fh - 0.26), "glass_semi_refl")

    bbm.hip_roof(
        w, d, h,
        ridge_h=3.0,
        overhang=0.60,
        roof_mat="roof_red_tile",
        ridge_mat="roof_red_tile",
        fascia_h=0.24,
        fascia_mat="wall_white_gray",
    )

    return bbm.finalize(
        name=b["id"],
        collection=col,
        location=(float(b["x"]), float(b["y"]), float(b["base_z"])),
        rotation_z_deg=float(b.get("rotation_z", 0.0)),
    )


def _plant(bb,w,d,h,r):
    import math
    def cylinder(cx,cy,cz,radius,length,upright=False):
        rings=[]
        for t in (-length/2,length/2):
            row=[]
            for j in range(16):
                a=math.tau*j/16
                p,q=radius*math.cos(a),radius*math.sin(a)
                row.append(bb._new_vert((cx+p,cy+q,cz+t) if upright else (cx+t,cy+p,cz+q)))
            rings.append(row)
        m=bb.mat_idx('metal_stainless')
        for row in rings: bb._make_face(row,m)
        for j in range(16):
            bb._make_face((rings[0][j-1],rings[0][j],rings[1][j],rings[1][j-1]),m)
    z=h+r+.32
    bb.box((4.8,4,h+r+2.12-h),(-4,0,h+(r+2.12)/2),'wall_dorm_yellow')
    bb.box((5.2,4.35,.22),(-4,0,z+1.81),'wall_white_gray')
    bb.box((2,.09,1),(-4,-2,z+.88),'window_dark_recess')
    bb.box((2.8,2.8,r+.34),(0,0,h+(r+.34)/2),'stone_base_gray')
    cylinder(0,0,z+.95,1.11,1.84,True)
    for j in range(max(2,min(8,int((w/2-5)/2.45)))):
        x=2.95+j*2.42
        bb.box((2.16,2.07,.13),(x,-1.61,z-.33),'glass_arch_dark',rot_x_deg=24)
        cylinder(x,-.59,z+.19,.222,2.23)
        for dx in (-1,1):
            bb.box((.09,.09,1.32),(x+dx,-.66,z-.44),'metal_dark_gray')
            bb.box((.075,2.09,.17),(x+dx,-1.61,z-.33),'metal_stainless',rot_x_deg=24)

def _gallery(bb,w,d,floors,fh):
    n=max(2,round((w-2.2)/3.8))
    bay=(w-2.2)/n
    edge=-d/2
    for j in range(n+1):
        x=-w/2+1.1+j*bay
        bb.box((.34,.38,fh+1),(x,edge-1.14,(fh-1)/2),'wall_cream')
        bb.box((.16,1.32,(floors-1)*fh),(x,edge-.64,(floors+1)*fh/2),'wall_dorm_yellow')
        if j==n: continue
        for i in range(1,floors):
            z=i*fh+.1
            bb.box((.84,.48,.57),(x+.52,edge-.31,z+.52),'wall_white_gray')
            bb.box((.62,.06,.39),(x+.52,edge-.56,z+.52),'metal_dark_gray')
            for k in range(1,9):
                bb.box((.042,.05,1.02),(x+bay*k/9,edge-1.28,z+.51),'metal_dark_gray')
    for i in range(1,floors):
        z=i*fh+.1
        bb.box((w-1.94,1.45,.18),(0,edge-.67,z),'wall_white_gray')
        bb.box((w-1.93,.16,.16),(0,edge-1.34,z-.115),'canopy_sandstone')
        bb.box((w-2,.08,.085),(0,edge-1.28,z+1.04),'metal_dark_gray')
        bb.box((w+.18,d+.14,.096),(0,0,z+.05),'wall_white_gray')

def _build_dormitory(b: dict, col) -> object:
    """通用暖黃色紅瓦宿舍建構（支援多翼錯高防閃爍、C11 45°角樓拔高、C09 南側入口門廊）。"""
    bid = b["id"]
    bbm = BuildingBM()
    floors = int(b["floors"])
    fh = float(b["floor_height"])
    base_h = floors * fh
    skirt_d = float(b["skirt_depth"])
    wings = b.get("wings") or [
        {"dx": 0.0, "dy": 0.0, "width": b["width"], "depth": b["depth"], "rotation_z": 0.0}
    ]

    ew_idx = 0
    for idx, wing in enumerate(wings):
        w_raw = float(wing["width"])
        d_raw = float(wing["depth"])
        rot_z = float(wing.get("rotation_z", 0.0))
        is_xiuya_tower = (bid == "C11_Xiuya_North" and idx == 2)
        is_ew = (w_raw >= d_raw and abs(rot_z) <= 1.0) and not is_xiuya_tower

        w_eff, d_eff, dz_roof, skirt_exp, skirt_z_top = _wing_anti_z_params(
            idx, wing, ew_idx, is_xiuya_tower=is_xiuya_tower
        )
        if is_ew:
            ew_idx += 1

        total_h = base_h + dz_roof
        win_z0 = 0.14
        win_fh = (total_h - win_z0) / floors

        with bbm.wing(dx=float(wing["dx"]), dy=float(wing["dy"]), rot_z_deg=rot_z):
            bbm.skirt(
                w_eff, d_eff, skirt_d,
                z_top=skirt_z_top,
                expand=skirt_exp,
                mat_key="stone_base_gray",
            )
            bbm.box((w_eff, d_eff, total_h), (0.0, 0.0, total_h * 0.5), "wall_dorm_yellow")

            if is_xiuya_tower:
                # C11 45° 角樓：四面開窗＋轉角白壁柱＋階梯簷口＋攢尖四坡紅瓦頂＋金屬塔頂
                for side in ("-Y", "+Y", "-X", "+X"):
                    bbm.facade_windows(
                        w_eff, d_eff, win_z0, floors, win_fh,
                        side=side,
                        bay_target=3.8,
                        win_w_ratio=0.52,
                        win_h_ratio=0.52,
                        sill_ratio=0.26,
                        frame_mat="wall_white_gray",
                        glass_mat="glass_semi_refl",
                        edge_margin=1.4,
                    )
                for sx in (-1.0, 1.0):
                    for sy in (-1.0, 1.0):
                        bbm.box(
                            (0.56, 0.56, total_h),
                            (sx * (w_eff * 0.5 - 0.12), sy * (d_eff * 0.5 - 0.12), total_h * 0.5),
                            "wall_white_gray",
                        )
                bbm.cornice(w_eff, d_eff, total_h - 0.28, h=0.34, overhang=0.34, mat_key="wall_white_gray", stepped=True)
                bbm.hip_roof(
                    w_eff, d_eff, total_h,
                    ridge_h=3.6,
                    overhang=0.65,
                    roof_mat="roof_red_tile",
                    ridge_mat="roof_red_tile",
                    fascia_h=0.28,
                    fascia_mat="wall_white_gray",
                )
                bbm.box((0.46, 0.46, 0.90), (0.0, 0.0, total_h + 4.18), "metal_dark_gray")
            else:
                # 標準暖黃宿舍立面（長面凹陷陽台＋白框飄窗，短端簡潔開窗）
                flip=180 if bid.startswith('C09') and w_eff>d_eff else 0
                with bbm.wing(0,0,flip):
                    _add_dorm_facade_detail(bbm,w_eff,d_eff,win_z0,floors,win_fh,bay_target_long=3.8)
                    if max(w_eff,d_eff)>24:
                        with bbm.wing(0,0,90 if d_eff>w_eff else 0):
                            _gallery(bbm,max(w_eff,d_eff),min(w_eff,d_eff),floors,win_fh)
                if idx==0:
                    _plant(bbm,w_eff,d_eff,total_h,min(3.4,max(2.1,min(w_eff,d_eff)*.165)))
                    ey=-d_eff/2
                    bbm.box((7.2,2.5,.22),(0,ey-1.19,3.02),'accent_blue_gray')
                    bbm.box((4.5,.24,2.74),(0,ey-.25,1.4),'glass_arch_dark')
                    for x in (-3,3):
                        bbm.box((.32,.32,3.8),(x,ey-2.15,1.01),'wall_cream')
                bbm.cornice(w_eff, d_eff, total_h - 0.16, h=0.22, overhang=0.28, mat_key="wall_white_gray")
                ridge_h = min(3.4, max(2.1, min(w_eff, d_eff) * 0.165))
                bbm.hip_roof(
                    w_eff, d_eff, total_h,
                    ridge_h=ridge_h,
                    overhang=0.55,
                    roof_mat="roof_red_tile",
                    ridge_mat="roof_red_tile",
                    fascia_h=0.24,
                    fascia_mat="wall_white_gray",
                )

    # C09 秀雅園南翼：南側入口黃色山牆門廊（接於 Wing 1 dx=5.0 南面 y=-10.0）
    if bid == "C09_Xiuya_South":
        _add_xiuya_south_porch(bbm, cx=5.0, cy=-12.5, skirt_depth=skirt_d)

    return bbm.finalize(
        name=bid,
        collection=col,
        location=(float(b["x"]), float(b["y"]), float(b["base_z"])),
        rotation_z_deg=float(b.get("rotation_z", 0.0)),
    )


def build_zone_c() -> dict:
    """冪等建構 Zone_C 全部 14 棟建築至 `Zone_C_Dorms` Collection。"""
    ensure_metric_units()
    init_all_materials(force_update=False)
    col = reset_collection(COLLECTION_NAME)

    buildings = load_zone_buildings("Zone_C")
    objs = []
    summaries = []
    total_faces = 0

    for b in buildings:
        bid = b["id"]
        if bid == "C01_Canteen":
            obj = _build_c01_canteen(b, col)
        elif bid == "C02_BusinessCollege":
            obj = _build_c02_business_college(b, col)
        elif bid == "C04b_Clinic":
            obj = _build_c04b_clinic(b, col)
        else:
            obj = _build_dormitory(b, col)

        if bid=='C09_Xiuya_South':
            from pathlib import Path
            import bpy
            font=bpy.data.curves.new('Xiuya_Sign','FONT')
            font.font=bpy.data.fonts.load(str(Path('C:/Windows/Fonts/simkai.ttf')),check_existing=True)
            font.body='秀 雅 园'
            font.size=1.04
            font.align_x=font.align_y='CENTER'
            font.extrude=.068
            font.materials.append(bpy.data.materials['MAT_Gold_Plaque'])
            label=bpy.data.objects.new('Xiuya_Sign',font)
            col.objects.link(label)
            label.parent=obj
            label.location=(5,-15.25,4.55)
            label.rotation_euler.x=1.57079633
        n_faces = len(obj.data.polygons)
        n_verts = len(obj.data.vertices)
        objs.append(obj)
        total_faces += n_faces
        summaries.append({
            "id": bid,
            "name": b.get("name", bid),
            "faces": n_faces,
            "verts": n_verts,
        })

    return {
        "collection": COLLECTION_NAME,
        "buildings": summaries,
        "object_count": len(objs),
        "total_faces": total_faces,
    }
