"""階段三建築量產：Zone_A 教學樓區（Zone_A_Teaching，共 8 棟）。

依據：
- 開發文檔/footprints.json v2.0（所有座標、尺寸、base_z、rotation_z、skirt_depth、wings 均動態讀取）
- 實景參考：
  - s_3623710/pano_l.jpg（啟智樓 A01、崇明樓 A02、物華樓 A03 鳥瞰）
  - s_4052712/pano_f.jpg（教學樓入口橘色門框、藍色雨棚、白灰立面、深灰石基座）
  - s_3623730/pano_b.jpg（教學樓群整體屋頂與佈局）
  - s_4052727/pano_b.jpg（致行樓 A08、上善樓 A07、蘊德樓 A05、玉成樓 A06 近景鳥瞰）

風格與材質（AgX 校正，全數引用 common.materials.MATERIAL_SPECS）：
- 主牆體／簷口／窗框／陽台板：wall_white_gray
- 四坡廡殿屋頂／屋頂機房頂：roof_slate_blue（屋脊壓條：metal_dark_gray）
- 窗間／窗下裙板與山牆飾帶：accent_blue_gray
- 縱向壁柱、跳色裙板與入口門套：accent_orange
- 入口採光雨棚框架與陽台護欄：stand_blue
- 窗玻璃／雨棚玻璃／門扇玻璃：glass_semi_refl
- 首層石材基座與防懸空裙腳：stone_base_gray（延伸至 -skirt_depth）
- 內凹走廊／樓梯陰影與門廳暗底：window_dark_recess
- 不鏽鋼大門框條：metal_stainless

防 Z-Fighting 設計：
- H 型 3 翼（A02–A08）：
  - 主翼 Wing 0 兩端各內縮 0.30 m（且不突出端翼外側），屋頂與簷口降低 0.12 m，
    裙腳 expand 減小 0.06 m（0.12 vs 0.18），裙腳頂/底及基座頂高度均錯開，
    確保零共面破面。
- 多翼 4 翼（A01_Qizhi）：
  - 主翼 Wing 0：dz_roof = 0.0, skirt_expand = 0.18
  - 次翼 Wings 1/2/3：dz_roof = -0.10 - 0.03 * (i - 1)，
    skirt_expand = 0.12 - 0.02 * (i - 1)，裙腳頂/底與基座頂均逐翼錯開。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Sequence

import bpy
import math

_SCRIPTS_ROOT = Path(__file__).resolve().parents[1]
if str(_SCRIPTS_ROOT) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_ROOT))

from common.building_kit import (
    BuildingBM,
    hide_preview_objects,
    load_zone_buildings,
)
from common.materials import init_all_materials
from common.mesh_utils import ensure_metric_units, reset_collection

COLLECTION_NAME = "Zone_A_Teaching"

# ---------------------------------------------------------------------------
# 全區共用材質鍵（strictly from common.materials.MATERIAL_SPECS）
# ---------------------------------------------------------------------------
MAT_WALL = "wall_white_gray"
MAT_ROOF = "roof_slate_blue"
MAT_RIDGE = "metal_dark_gray"
MAT_ACCENT_BG = "accent_blue_gray"
MAT_ACCENT_OR = "accent_orange"
MAT_BLUE = "stand_blue"
MAT_GLASS = "glass_semi_refl"
MAT_STONE = "stone_base_gray"
MAT_RECESS = "window_dark_recess"
MAT_STEEL = "metal_stainless"


# ---------------------------------------------------------------------------
# 基礎幾何輔助
# ---------------------------------------------------------------------------

def _side_params(w: float, d: float, side: str) -> tuple[float, float, float, bool]:
    """回傳指定立面之 (span, wall_coord, outward_sign, is_y_face)。"""
    if side == "-Y":
        return w, -d * 0.5, -1.0, True
    if side == "+Y":
        return w, d * 0.5, 1.0, True
    if side == "-X":
        return d, -w * 0.5, -1.0, False
    if side == "+X":
        return d, w * 0.5, 1.0, False
    raise ValueError(f"Unsupported side '{side}'; expected -Y/+Y/-X/+X")


def _place_side_box(
    bbm: BuildingBM,
    is_y: bool,
    wc: float,
    sgn: float,
    u: float,
    n_center: float,
    z: float,
    su: float,
    sn: float,
    sz: float,
    mat_key: str,
    rot_tilt_deg: float = 0.0,
) -> None:
    """在指定立面以區域 (u, normal_offset, z) 放置長方體，支援沿外傾角旋轉。"""
    if su <= 1e-4 or sn <= 1e-4 or sz <= 1e-4:
        return
    if is_y:
        bbm.box(
            (su, sn, sz),
            (u, wc + sgn * n_center, z),
            mat_key,
            rot_x_deg=rot_tilt_deg,
        )
    else:
        bbm.box(
            (sn, su, sz),
            (wc + sgn * n_center, u, z),
            mat_key,
            rot_y_deg=-rot_tilt_deg,
        )


def _subtract_intervals(
    base: tuple[float, float],
    blocks: Sequence[tuple[float, float]],
) -> list[tuple[float, float]]:
    """自 base 區間扣除多個遮擋區間，回傳仍露出之淨區間列表。"""
    intervals = [base]
    for b0, b1 in blocks:
        next_iv: list[tuple[float, float]] = []
        for a0, a1 in intervals:
            if b1 <= a0 or b0 >= a1:
                next_iv.append((a0, a1))
            else:
                if b0 > a0:
                    next_iv.append((a0, b0))
                if b1 < a1:
                    next_iv.append((b1, a1))
        intervals = next_iv
    return intervals


# ---------------------------------------------------------------------------
# 教學樓建築構件
# ---------------------------------------------------------------------------

def _add_wing_shell(
    bbm: BuildingBM,
    w: float,
    d: float,
    body_h: float,
    skirt_z_bot: float,
    skirt_z_top: float,
    skirt_expand: float,
    plinth_h: float,
    plinth_expand: float,
    cornice_h: float,
    cornice_overhang: float,
    roof_ridge_h: float,
    roof_overhang: float,
    roof_fascia_h: float,
    roof_along: str,
) -> None:
    """建立單翼毛石基礎裙腳、首層石基座、主牆體、階梯簷口與深石板藍四坡頂。"""
    # 1. 地下防懸空毛石裙腳（延伸至 skirt_z_bot，最多至 -skirt_depth）
    sh = skirt_z_top - skirt_z_bot
    if sh > 1e-3:
        bbm.box(
            (w + skirt_expand * 2.0, d + skirt_expand * 2.0, sh),
            (0.0, 0.0, skirt_z_bot + sh * 0.5),
            MAT_STONE,
        )

    # 2. 首層深灰石材基座（與裙腳頂面銜接，頂緣加白色滴水壓線）
    ph = plinth_h - skirt_z_top
    if ph > 1e-3:
        bbm.box(
            (w + plinth_expand * 2.0, d + plinth_expand * 2.0, ph),
            (0.0, 0.0, skirt_z_top + ph * 0.5),
            MAT_STONE,
        )
        bbm.box(
            (w + plinth_expand * 2.0 + 0.08, d + plinth_expand * 2.0 + 0.08, 0.09),
            (0.0, 0.0, plinth_h + 0.045),
            MAT_WALL,
        )

    # 3. 主牆體（自 z=0 延伸至 body_h，與各翼高度錯開避免頂面共面）
    bbm.box((w, d, body_h), (0.0, 0.0, body_h * 0.5), MAT_WALL)

    # 4. 白色階梯式簷口線腳
    bbm.cornice(
        w=w,
        d=d,
        z_base=body_h,
        h=cornice_h,
        overhang=cornice_overhang,
        mat_key=MAT_WALL,
        stepped=True,
    )

    # 5. 深石板藍灰四坡廡殿頂（白色封簷＋深灰金屬屋脊壓條）
    bbm.hip_roof(
        w=w,
        d=d,
        z_base=body_h + cornice_h,
        ridge_h=roof_ridge_h,
        overhang=roof_overhang,
        roof_mat=MAT_ROOF,
        ridge_mat=MAT_RIDGE,
        fascia_h=roof_fascia_h,
        fascia_mat=MAT_WALL,
        along_axis=roof_along,
    )


def _add_teaching_facade_span(
    bbm: BuildingBM,
    w: float,
    d: float,
    side: str,
    u0: float,
    u1: float,
    floors: int,
    floor_h: float,
    bay_target: float = 3.7,
    plinth_h: float = 1.08,
    skip_floor_u: dict[int, tuple[float, float]] | None = None,
    pilaster_every: int = 2,
    orange_offset: int = 0,
    include_end_pilasters: bool = True,
) -> None:
    """於指定立面 [u0, u1] 淨區間建構教學樓典型立面：
    - 白灰連續窗台挑線
    - 藍灰／橘紅交替矩形裙板
    - 白框玻璃雙扇窗＋中央豎中梃（嚴格錯開法向距離，零共面）
    - 橘紅縱向壁柱與頂層白色階梯柱頭
    """
    _, wc, sgn, is_y = _side_params(w, d, side)
    usable = u1 - u0
    if usable < 2.2 or floors <= 0:
        return

    n_bays = max(1, int(round(usable / max(2.2, bay_target))))
    bay_w = usable / n_bays
    win_w = min(bay_w * 0.64, bay_w - 0.62)
    win_h = floor_h * 0.54
    sill_h = floor_h * 0.27
    total_h = floors * floor_h

    # 各樓層連續水平窗台壓條（單框節省面數，法向前端 0.14）
    for r in range(floors):
        z_sill = r * floor_h + sill_h
        if skip_floor_u and r in skip_floor_u:
            segs = _subtract_intervals((u0, u1), [skip_floor_u[r]])
        else:
            segs = [(u0, u1)]
        for sa, sb in segs:
            slen = sb - sa
            if slen > 0.6:
                _place_side_box(
                    bbm, is_y, wc, sgn, (sa + sb) * 0.5, 0.07, z_sill - 0.05,
                    slen, 0.14, 0.10, MAT_WALL,
                )

    # 橘紅縱向壁柱（法向前端 0.20）與頂層白色階梯柱頭（前端 0.26）
    skip_gf = skip_floor_u.get(0) if skip_floor_u else None
    skip_f2 = skip_floor_u.get(1) if skip_floor_u else None
    for bi in range(n_bays + 1):
        is_edge = bi == 0 or bi == n_bays
        if is_edge and not include_end_pilasters:
            continue
        if not is_edge and (pilaster_every <= 0 or bi % pilaster_every != 0):
            continue
        u_p = u0 + bi * bay_w
        # 若入口門套遮擋底層／二層，壁柱自較高樓層起始
        z_p_start = plinth_h * 0.85
        if skip_gf and skip_gf[0] - 0.35 <= u_p <= skip_gf[1] + 0.35:
            z_p_start = floor_h
            if skip_f2 and skip_f2[0] - 0.35 <= u_p <= skip_f2[1] + 0.35:
                z_p_start = floor_h * 2.0
        p_h = total_h - z_p_start
        if p_h > 0.8:
            _place_side_box(
                bbm, is_y, wc, sgn, u_p, 0.10, z_p_start + p_h * 0.5,
                0.42, 0.20, p_h, MAT_ACCENT_OR,
            )
            # 頂層白色階梯柱頭
            _place_side_box(
                bbm, is_y, wc, sgn, u_p, 0.13, total_h - 0.34,
                0.56, 0.26, 0.24, MAT_WALL,
            )

    # 逐層逐開間建立窗洞視覺組合（嚴格區隔法向深度避免 Z-fighting）
    for r in range(floors):
        zf0 = r * floor_h
        z_sill = zf0 + sill_h
        z_mid = z_sill + win_h * 0.5
        skip_rng = skip_floor_u.get(r) if skip_floor_u else None

        for bi in range(n_bays):
            u_c = u0 + (bi + 0.5) * bay_w
            if skip_rng and (skip_rng[0] - 0.15) <= u_c <= (skip_rng[1] + 0.15):
                continue

            # 窗間交替藍灰／橘紅裙板（法向前端 0.085）
            sp_h = max(0.32, sill_h - 0.14)
            sp_z = zf0 + sp_h * 0.5 + 0.04
            sp_mat = MAT_ACCENT_OR if ((bi + orange_offset + (1 if side=="-Y" else 0)) % 4 == 1 and r >= 1) else MAT_ACCENT_BG
            if r == 0:
                sp_h = max(0.28, (z_sill - plinth_h) - 0.12)
                sp_z = plinth_h + 0.09 + sp_h * 0.5
                sp_mat = MAT_ACCENT_BG
            if sp_h > 0.16:
                _place_side_box(
                    bbm, is_y, wc, sgn, u_c, 0.0425, sp_z,
                    win_w + 0.10, 0.085, sp_h, sp_mat,
                )

            # 窗框外白邊襯底（法向前端 0.10）
            _place_side_box(
                bbm, is_y, wc, sgn, u_c, 0.05, z_mid,
                win_w, 0.10, win_h, MAT_WALL,
            )
            # 玻璃面板（內縮形成四邊白框，法向 0.095..0.125）
            _place_side_box(
                bbm, is_y, wc, sgn, u_c, 0.11, z_mid,
                max(0.35, win_w - 0.18), 0.03, max(0.35, win_h - 0.18), MAT_GLASS,
            )
            _place_side_box(bbm,is_y,wc,sgn,u_c,.14,z_mid+.54,win_w-.11,.067,.069,MAT_WALL)
            _place_side_box(bbm,is_y,wc,sgn,u_c,.18,z_mid-win_h*.5,win_w+.18,.34,.086,MAT_WALL)
            if r==floors-1:
                _place_side_box(bbm,is_y,wc,sgn,u_c,.19,z_mid+win_h*.5,win_w+.21,.38,.112,MAT_WALL)
            # 中央白框豎中梃（法向 0.115..0.148）
            _place_side_box(
                bbm, is_y, wc, sgn, u_c, 0.1315, z_mid,
                0.08, 0.033, max(0.30, win_h - 0.12), MAT_WALL,
            )


def _add_entrance_portal(
    bbm: BuildingBM,
    w: float,
    d: float,
    side: str,
    u_center: float,
    floor_h: float,
    portal_w: float = 9.0,
    portal_d: float = 2.9,
    canopy_d: float = 4.3,
    is_main: bool = True,
) -> None:
    """建立教學樓入口橘色門套、不鏽鋼玻璃雙開門、二層藍欄杆與傾斜採光雨棚（對標 s_4052712）。"""
    _, wc, sgn, is_y = _side_params(w, d, side)
    portal_h = floor_h + 0.35
    lintel_h = 0.88
    pier_w = 0.72
    open_w = portal_w - 2.0 * pier_w
    open_h = portal_h - lintel_h

    # 入口踏步石材平台
    _place_side_box(
        bbm, is_y, wc, sgn, u_center, portal_d * 0.5 + 0.32, 0.09,
        portal_w + 0.80, portal_d + 0.64, 0.18, MAT_STONE,
    )

    # 橘色 U 型入口門套兩側柱與橫梁
    for su in (-1.0, 1.0):
        _place_side_box(
            bbm, is_y, wc, sgn, u_center + su * (portal_w * 0.5 - pier_w * 0.5),
            portal_d * 0.5, portal_h * 0.5,
            pier_w, portal_d, portal_h, MAT_ACCENT_OR,
        )
    _place_side_box(
        bbm, is_y, wc, sgn, u_center, portal_d * 0.5, portal_h - lintel_h * 0.5,
        portal_w + 0.06, portal_d + 0.04, lintel_h, MAT_ACCENT_OR,
    )
    # 門頭白色壓頂平台板（二層露台）
    _place_side_box(
        bbm, is_y, wc, sgn, u_center, portal_d * 0.5, portal_h + 0.08,
        portal_w + 0.18, portal_d + 0.18, 0.16, MAT_WALL,
    )

    # 門牌小標誌（白底藍框）
    if is_main:
        _place_side_box(
            bbm, is_y, wc, sgn, u_center, portal_d + 0.05, portal_h - lintel_h * 0.45,
            1.45, 0.06, 0.44, MAT_WALL,
        )
        _place_side_box(
            bbm, is_y, wc, sgn, u_center, portal_d + 0.085, portal_h - lintel_h * 0.45,
            1.28, 0.03, 0.30, MAT_BLUE,
        )

    # 門廳深色內凹陰影與玻璃不鏽鋼門扇
    _place_side_box(
        bbm, is_y, wc, sgn, u_center, 0.22, open_h * 0.5 + 0.12,
        open_w, 0.36, open_h - 0.12, MAT_RECESS,
    )
    _place_side_box(
        bbm, is_y, wc, sgn, u_center, 0.55, open_h * 0.48 + 0.12,
        open_w * 0.88, 0.08, open_h * 0.86, MAT_GLASS,
    )
    # 不鏽鋼豎向門框分隔條（4 扇對開門）
    for mi in (-1.5, -0.5, 0.5, 1.5):
        _place_side_box(
            bbm, is_y, wc, sgn, u_center + mi * (open_w * 0.22), 0.62, open_h * 0.48 + 0.12,
            0.12, 0.09, open_h * 0.88, MAT_STEEL,
        )

    # 二層露台入口暗底與玻璃窗帶
    z2_base = portal_h + 0.16
    _place_side_box(
        bbm, is_y, wc, sgn, u_center, 0.08, z2_base + 1.25,
        open_w * 0.92, 0.16, 2.35, MAT_RECESS,
    )
    _place_side_box(
        bbm, is_y, wc, sgn, u_center, 0.17, z2_base + 1.32,
        open_w * 0.82, 0.05, 1.95, MAT_GLASS,
    )

    # 二層露台藍色金屬欄杆（前側＋兩側）
    rail_h = 1.05
    rail_n = portal_d - 0.08
    # 頂部／底部橫桿
    for rz in (0.18, rail_h):
        _place_side_box(
            bbm, is_y, wc, sgn, u_center, rail_n, z2_base + rz,
            portal_w - 0.12, 0.09, 0.08, MAT_BLUE,
        )
    # 前側豎桿
    n_posts = int(portal_w/.22)
    for pi in range(n_posts):
        t = -0.5 + pi / (n_posts - 1)
        _place_side_box(
            bbm, is_y, wc, sgn, u_center + t * (portal_w - 0.28), rail_n, z2_base + rail_h * 0.5,
            0.08, 0.08, rail_h, MAT_BLUE,
        )
    # 兩側欄杆
    for su in (-1.0, 1.0):
        pu = u_center + su * (portal_w * 0.5 - 0.12)
        _place_side_box(
            bbm, is_y, wc, sgn, pu, portal_d * 0.5, z2_base + rail_h,
            0.09, portal_d - 0.16, 0.08, MAT_BLUE,
        )
        _place_side_box(
            bbm, is_y, wc, sgn, pu, portal_d * 0.5, z2_base + 0.52,
            0.07, portal_d - 0.20, 0.55, MAT_BLUE,
        )

    # 上方懸挑藍色鋼架玻璃採光雨棚（前緣微上翹，對標 s_4052712）
    can_w = portal_w - 0.20 if is_main else portal_w * 0.80
    can_len = canopy_d if is_main else canopy_d * 0.72
    z_can_mid = floor_h * 2.0 - 0.05
    tilt_deg = 10.0 * sgn  # -Y 外端朝上則 rot_x = -10°, +Y 外端朝上則 rot_x = +10°

    # 玻璃採光板
    _place_side_box(
        bbm, is_y, wc, sgn, u_center, can_len * 0.5, z_can_mid,
        can_w - 0.16, can_len, 0.07, MAT_STEEL, rot_tilt_deg=tilt_deg,
    )
    # 外周藍色鋼框主梁（前梁＋兩側梁＋中央肋）
    for su in (-0.5, -0.17, 0.17, 0.5):
        _place_side_box(
            bbm, is_y, wc, sgn, u_center + su * (can_w - 0.14), can_len * 0.5, z_can_mid - 0.06,
            0.14, can_len + 0.08, 0.18, MAT_BLUE, rot_tilt_deg=tilt_deg,
        )
    for q in (.25,.50,.75):
        _place_side_box(bbm,is_y,wc,sgn,u_center,can_len*q,z_can_mid+(q-.5)*can_len*.174-.045,can_w,.08,.12,MAT_BLUE)
    for dx in (-.24,0,.24):
        _place_side_box(bbm,is_y,wc,sgn,u_center+dx*open_w,.214,z2_base+1.32,.08,.073,1.99,MAT_STEEL)
    if is_main:
        _place_side_box(bbm,is_y,wc,sgn,u_center,rail_n+.07,z2_base+.57,portal_w*.54,.065,.61,MAT_STEEL)
    # 前緣封口橫梁
    dz_front = can_len * 0.5 * 0.1736  # sin(10°)
    _place_side_box(
        bbm, is_y, wc, sgn, u_center, can_len, z_can_mid + dz_front - 0.06,
        can_w + 0.08, 0.18, 0.22, MAT_BLUE, rot_tilt_deg=tilt_deg,
    )
    # 牆根固定橫梁
    _place_side_box(
        bbm, is_y, wc, sgn, u_center, 0.10, z_can_mid - dz_front - 0.04,
        can_w + 0.10, 0.20, 0.24, MAT_BLUE,
    )


def _add_end_balcony_stack(
    bbm: BuildingBM,
    w: float,
    d: float,
    side: str,
    floors: int,
    floor_h: float,
    plinth_h: float = 1.12,
    u_min: float | None = None,
    u_max: float | None = None,
    shear_first: bool = True,
) -> None:
    """建立端翼外山牆（±X）開放式陽台層疊與藍灰剪力牆飾板（對標 s_3623710／s_4052727）。"""
    span, wc, sgn, is_y = _side_params(w, d, side)
    total_h = floors * floor_h
    a0 = -span * 0.5 + 0.65 if u_min is None else u_min
    a1 = span * 0.5 - 0.65 if u_max is None else u_max
    avail = a1 - a0
    if avail < 4.5:
        return

    shear_w = min(6.2, avail * 0.36) if avail >= 10.0 else 0.0
    if shear_w > 0.0:
        balc_w = min(9.0, avail - shear_w - 0.55)
        if shear_first:
            shear_u = a0 + shear_w * 0.5
            balc_u = shear_u + shear_w * 0.5 + 0.45 + balc_w * 0.5
        else:
            balc_u = a0 + balc_w * 0.5
            shear_u = balc_u + balc_w * 0.5 + 0.45 + shear_w * 0.5
    else:
        shear_u = 0.0
        balc_w = min(6.8, avail - 0.40)
        balc_u = (a0 + a1) * 0.5

    # 實牆藍灰飾板（可對應實景印樓名之側牆）
    if shear_w > 0.0:
        sh_h = total_h - plinth_h - 0.35
        _place_side_box(
            bbm, is_y, wc, sgn, shear_u, 0.06, plinth_h + sh_h * 0.5,
            shear_w, 0.12, sh_h, MAT_ACCENT_BG,
        )
        # 實牆內兩道細長橘色豎邊飾條
        for su in (-1.0, 1.0):
            _place_side_box(
                bbm, is_y, wc, sgn, shear_u + su * (shear_w * 0.5 + 0.18), 0.09, plinth_h + sh_h * 0.5,
                0.28, 0.18, sh_h + 0.25, MAT_ACCENT_OR,
            )

    # 開放陽台暗色退縮背牆
    _place_side_box(
        bbm, is_y, wc, sgn, balc_u, 0.05, total_h * 0.5,
        balc_w - 0.28, 0.10, total_h - 0.30, MAT_RECESS,
    )
    # 陽台兩側白灰翼牆
    proj_d = 1.45
    for su in (-1.0, 1.0):
        _place_side_box(
            bbm, is_y, wc, sgn, balc_u + su * (balc_w * 0.5 - 0.14), proj_d * 0.5, total_h * 0.5,
            0.28, proj_d, total_h, MAT_WALL,
        )

    # 逐層挑出白灰陽台樓板、內部玻璃門窗與藍色欄杆
    for r in range(floors):
        zf0 = r * floor_h
        # 挑出樓板
        _place_side_box(
            bbm, is_y, wc, sgn, balc_u, proj_d * 0.5 + 0.05, zf0 + 0.10,
            balc_w + 0.12, proj_d + 0.10, 0.20, MAT_WALL,
        )
        # 內凹玻璃門窗
        _place_side_box(
            bbm, is_y, wc, sgn, balc_u, 0.12, zf0 + floor_h * 0.54,
            balc_w * 0.72, 0.04, floor_h * 0.50, MAT_GLASS,
        )
        if r >= 1:
            # 藍色水平欄杆（下擋條＋頂部扶手）
            _place_side_box(
                bbm, is_y, wc, sgn, balc_u, proj_d - 0.06, zf0 + 0.54,
                balc_w - 0.24, 0.08, 0.62, MAT_BLUE,
            )
            _place_side_box(
                bbm, is_y, wc, sgn, balc_u, proj_d - 0.05, zf0 + 1.08,
                balc_w - 0.16, 0.10, 0.09, MAT_BLUE,
            )
    # 頂部挑出壓頂板
    _place_side_box(
        bbm, is_y, wc, sgn, balc_u, proj_d * 0.5 + 0.08, total_h - 0.12,
        balc_w + 0.24, proj_d + 0.16, 0.24, MAT_WALL,
    )

    # 若另一側尚有餘裕寬度，補一條乾淨橘色角柱
    far_u = a1 + 0.20
    if shear_w > 0.0 and far_u > max(balc_u + balc_w * 0.5, shear_u + shear_w * 0.5) + 0.55:
        _place_side_box(
            bbm, is_y, wc, sgn, far_u, 0.10, total_h * 0.5,
            0.38, 0.20, total_h, MAT_ACCENT_OR,
        )


def _add_roof_bulkhead(
    bbm: BuildingBM,
    cx: float,
    cy: float,
    z_base: float,
    w: float = 4.6,
    d: float = 4.2,
    h: float = 2.6,
    ridge_h: float = 1.15,
) -> None:
    """建立屋頂小型樓梯間／電梯機房帽（對標 s_4052727 屋脊隆起小亭）。"""
    with bbm.wing(dx=cx, dy=cy, dz=z_base):
        bbm.box((w, d, h), (0.0, 0.0, h * 0.5), MAT_WALL)
        # 兩側通風百葉暗槽
        bbm.box((w * 0.58, d + 0.06, 0.65), (0.0, 0.0, h * 0.64), MAT_RECESS)
        bbm.cornice(w=w, d=d, z_base=h, h=0.22, overhang=0.22, mat_key=MAT_WALL, stepped=False)
        bbm.hip_roof(
            w=w,
            d=d,
            z_base=h + 0.22,
            ridge_h=ridge_h,
            overhang=0.40,
            roof_mat=MAT_ROOF,
            ridge_mat=MAT_RIDGE,
            fascia_h=0.14,
            fascia_mat=MAT_WALL,
            along_axis="x",
        )


# ---------------------------------------------------------------------------
# 建築組裝器：H 型 3 翼（A02–A08）與多翼 4 翼（A01_Qizhi）
# ---------------------------------------------------------------------------

def _build_h_teaching_building(spec: dict, col: bpy.types.Collection) -> bpy.types.Object:
    """建構 H 型 3 翼 5 層教學樓（A02–A08）。"""
    bid = str(spec["id"])
    floors = int(spec["floors"])
    floor_h = float(spec["floor_height"])
    total_h = floors * floor_h
    skirt_depth = float(spec["skirt_depth"])
    wings = spec["wings"]

    w0_cfg = wings[0]
    w1_cfg = wings[1]
    w2_cfg = wings[2]

    # 計算端翼內／外側邊界，確保 Wing 0 兩端各內縮 >= 0.30 m 且不突出端翼外側
    end_outers = [abs(float(w["dx"])) + float(w["width"]) * 0.5 for w in (w1_cfg, w2_cfg)]
    min_end_outer = min(end_outers)
    w0_raw = float(w0_cfg["width"])
    w0_d = float(w0_cfg["depth"])
    w0_eff = min(w0_raw - 0.60, 2.0 * (min_end_outer - 0.30))

    # 計算主翼 ±Y 露出之淨開間範圍（扣除左右端翼遮擋）
    left_inner = float(w1_cfg["dx"]) + float(w1_cfg["width"]) * 0.5
    right_inner = float(w2_cfg["dx"]) - float(w2_cfg["width"]) * 0.5
    spine_u0 = left_inner + 0.55
    spine_u1 = right_inner - 0.55

    bbm = BuildingBM()

    # --- Wing 0：中央主翼（內縮 0.30m/端、屋頂與簷口降 0.12m、裙腳 expand=0.12） ---
    w0_h = total_h - 0.12
    with bbm.wing(
        dx=float(w0_cfg["dx"]),
        dy=float(w0_cfg["dy"]),
        rot_z_deg=float(w0_cfg.get("rotation_z", 0.0)),
    ):
        _add_wing_shell(
            bbm=bbm,
            w=w0_eff,
            d=w0_d,
            body_h=w0_h,
            skirt_z_bot=-skirt_depth + 0.04,
            skirt_z_top=0.08,
            skirt_expand=0.12,
            plinth_h=1.06,
            plinth_expand=0.05,
            cornice_h=0.34,
            cornice_overhang=0.28,
            roof_ridge_h=2.55,
            roof_overhang=0.50,
            roof_fascia_h=0.22,
            roof_along="x",
        )

        # 南側主入口（-Y）＋北側次入口（+Y）
        main_portal_w = min(9.2, max(6.8, (spine_u1 - spine_u0) * 0.25))
        _add_entrance_portal(
            bbm, w0_eff, w0_d, "-Y", u_center=0.0, floor_h=floor_h,
            portal_w=main_portal_w, portal_d=2.95, canopy_d=4.35, is_main=True,
        )
        _add_entrance_portal(
            bbm, w0_eff, w0_d, "+Y", u_center=0.0, floor_h=floor_h,
            portal_w=main_portal_w * 0.84, portal_d=2.25, canopy_d=3.20, is_main=False,
        )

        # 入口遮擋底層與二層中央區段，三層以上窗帶連續
        half_pm = main_portal_w * 0.5 + 0.35
        half_ps = main_portal_w * 0.42 + 0.35
        _add_teaching_facade_span(
            bbm, w0_eff, w0_d, "-Y", spine_u0, spine_u1,
            floors=floors, floor_h=floor_h, bay_target=3.7, plinth_h=1.06,
            skip_floor_u={0: (-half_pm, half_pm), 1: (-half_pm, half_pm)},
            pilaster_every=2, orange_offset=0, include_end_pilasters=True,
        )
        _add_teaching_facade_span(
            bbm, w0_eff, w0_d, "+Y", spine_u0, spine_u1,
            floors=floors, floor_h=floor_h, bay_target=3.7, plinth_h=1.06,
            skip_floor_u={0: (-half_ps, half_ps), 1: (-half_ps, half_ps)},
            pilaster_every=2, orange_offset=1, include_end_pilasters=True,
        )

        # 屋脊中央樓梯間機房帽（略低於主屋頂凸起，層次豐富）
        _add_roof_bulkhead(
            bbm, cx=0.0, cy=0.0, z_base=w0_h + 0.34 + 0.22 + 0.90,
            w=5.0, d=4.4, h=2.45, ridge_h=1.10,
        )

    # --- Wings 1 & 2：兩側突出端翼（屋頂高出主翼 0.12m、裙腳 expand=0.18、底至 -skirt_depth） ---
    for wi_idx, wcfg in enumerate((w1_cfg, w2_cfg), start=1):
        wdx = float(wcfg["dx"])
        wdy = float(wcfg["dy"])
        ww = float(wcfg["width"])
        wd = float(wcfg["depth"])
        outer_side = "-X" if wdx < 0.0 else "+X"
        inner_side = "+X" if wdx < 0.0 else "-X"

        with bbm.wing(
            dx=wdx,
            dy=wdy,
            rot_z_deg=float(wcfg.get("rotation_z", 0.0)),
        ):
            _add_wing_shell(
                bbm=bbm,
                w=ww,
                d=wd,
                body_h=total_h,
                skirt_z_bot=-skirt_depth,
                skirt_z_top=0.14,
                skirt_expand=0.18,
                plinth_h=1.14,
                plinth_expand=0.09,
                cornice_h=0.38,
                cornice_overhang=0.34,
                roof_ridge_h=2.85,
                roof_overhang=0.56,
                roof_fascia_h=0.24,
                roof_along="y",
            )

            # 端翼 ±Y 立面教學窗
            for side in ("-Y", "+Y"):
                _add_teaching_facade_span(
                    bbm, ww, wd, side, -ww * 0.5 + 0.90, ww * 0.5 - 0.90,
                    floors=floors, floor_h=floor_h, bay_target=3.8, plinth_h=1.14,
                    pilaster_every=2, orange_offset=wi_idx, include_end_pilasters=True,
                )

            # 端翼外山牆：藍灰實牆飾板＋開放式藍色欄杆陽台層疊
            _add_end_balcony_stack(
                bbm, ww, wd, side=outer_side,
                floors=floors, floor_h=floor_h, plinth_h=1.14,
            )

            # 端翼朝內庭側露出之 ±Y 短返面補上橘紅角柱與細窗飾條
            half_spine = w0_d * 0.5
            if wd * 0.5 - half_spine > 2.0:
                _, wc_i, sgn_i, is_y_i = _side_params(ww, wd, inner_side)
                for y_sgn in (-1.0, 1.0):
                    u_ret = y_sgn * (half_spine + (wd * 0.5 - half_spine) * 0.5)
                    _place_side_box(
                        bbm, is_y_i, wc_i, sgn_i, u_ret, 0.08, total_h * 0.52,
                        1.45, 0.16, total_h - 1.80, MAT_ACCENT_BG,
                    )
                    _place_side_box(
                        bbm, is_y_i, wc_i, sgn_i,
                        y_sgn * (wd * 0.5 - 0.35), 0.10, total_h * 0.5,
                        0.34, 0.20, total_h, MAT_ACCENT_OR,
                    )

    cfg=wings[0]
    with bbm.wing(cfg['dx'],cfg['dy']):
        y=cfg['depth']/2
        for sign in (-1,1):
            with bbm.wing(sign*10.8,-y*.57,0,total_h+.65):
                bbm.box((3,3,1.66),(0,0,.83),MAT_WALL)
                bbm.box((2.51,.12,.62),(0,-1.53,1.22),MAT_RECESS)
                bbm.gable_roof(3,3,1.61,.66,.23,MAT_ROOF,MAT_WALL,along_axis='y')
            x=sign*13.1
            bbm.box((3.5,1.72,total_h),(x,y+.78,total_h/2),MAT_ACCENT_BG)
            for j in range(floors):
                bbm.box((2.68,.13,3.32),(x,y+1.69,1.86+j*floor_h),MAT_GLASS)
                for k in (-.84,0,.84):
                    bbm.box((.08,.12,3.36),(x+k,y+1.79,1.86+j*floor_h),MAT_WALL)
            bbm.box((4.1,2.27,.24),(x,y+.97,total_h),MAT_WALL)
            for j in range(1,floors):
                z=j*floor_h
                span=8.2
                cx=sign*8.1
                bbm.box((span,1.91,.205),(cx,y+.94,z),MAT_WALL)
                bbm.box((span,.13,.105),(cx,y+1.85,z+1.13),MAT_BLUE)
                for k in range(34):
                    bbm.box((.05,.05,1.06),(cx-4+k*.241,y+1.85,z+.57),MAT_BLUE)
    return bbm.finalize(
        name=bid,
        collection=col,
        location=(float(spec["x"]), float(spec["y"]), float(spec["base_z"])),
        rotation_z_deg=float(spec.get("rotation_z", 0.0)),
    )


def _build_qizhi_building(spec: dict, col: bpy.types.Collection) -> bpy.types.Object:
    """建構 A01_Qizhi（8 棟啟智樓，4 翼 4 層，對標 s_3623710/pano_l.jpg）。"""
    bid = str(spec["id"])
    floors = int(spec["floors"])
    floor_h = float(spec["floor_height"])
    total_h = floors * floor_h
    skirt_depth = float(spec["skirt_depth"])
    wings = spec["wings"]

    bbm = BuildingBM()

    # 預先計算各翼之防 Z-fighting 參數
    wing_params: list[tuple[float, float, float, float, float, float]] = []
    for i in range(len(wings)):
        if i == 0:
            dz_roof = 0.0
            sk_exp = 0.18
            sk_top = 0.14
            sk_bot = -skirt_depth
            pl_h = 1.14
            pl_exp = 0.09
        else:
            dz_roof = -0.10 - 0.03 * (i - 1)
            sk_exp = max(0.04, 0.12 - 0.02 * (i - 1))
            sk_top = 0.10 - 0.03 * (i - 1)
            sk_bot = -skirt_depth + 0.02 * i
            pl_h = 1.08 - 0.04 * (i - 1)
            pl_exp = max(0.02, 0.07 - 0.02 * (i - 1))
        wing_params.append((dz_roof, sk_exp, sk_top, sk_bot, pl_h, pl_exp))

    w0_cfg = wings[0]
    w0_dx, w0_dy = float(w0_cfg["dx"]), float(w0_cfg["dy"])
    w0_w, w0_d = float(w0_cfg["width"]), float(w0_cfg["depth"])

    # 計算 Wing 0 南側（-Y）被 Wings 1/2/3 遮擋之區域 X 範圍
    south_blocks: list[tuple[float, float]] = []
    for wc_sub in wings[1:]:
        sdx = float(wc_sub["dx"]) - w0_dx
        sw = float(wc_sub["width"])
        south_blocks.append((sdx - sw * 0.5 - 0.45, sdx + sw * 0.5 + 0.45))

    for i, wcfg in enumerate(wings):
        wdx = float(wcfg["dx"])
        wdy = float(wcfg["dy"])
        ww = float(wcfg["width"])
        wd = float(wcfg["depth"])
        wrot = float(wcfg.get("rotation_z", 0.0))
        dz_roof, sk_exp, sk_top, sk_bot, pl_h, pl_exp = wing_params[i]
        body_h = total_h + dz_roof

        with bbm.wing(dx=wdx, dy=wdy, rot_z_deg=wrot):
            _add_wing_shell(
                bbm=bbm,
                w=ww,
                d=wd,
                body_h=body_h,
                skirt_z_bot=sk_bot,
                skirt_z_top=sk_top,
                skirt_expand=sk_exp,
                plinth_h=pl_h,
                plinth_expand=pl_exp,
                cornice_h=0.36 if i == 0 else 0.34,
                cornice_overhang=0.34 if i == 0 else 0.30,
                roof_ridge_h=2.65 if i == 0 else max(2.05, 2.40 - 0.12 * (i - 1)),
                roof_overhang=0.56 if i == 0 else 0.50,
                roof_fascia_h=0.24 if i == 0 else 0.22,
                roof_along="x" if ww >= wd else "y",
            )

            if i == 0:
                # Wing 0 北側（+Y）完整連續開窗＋次入口
                _add_entrance_portal(
                    bbm, ww, wd, "+Y", u_center=0.0, floor_h=floor_h,
                    portal_w=8.0, portal_d=2.2, canopy_d=3.1, is_main=False,
                )
                _add_teaching_facade_span(
                    bbm, ww, wd, "+Y", -ww * 0.5 + 1.1, ww * 0.5 - 1.1,
                    floors=floors, floor_h=floor_h, bay_target=3.9, plinth_h=pl_h,
                    skip_floor_u={0: (-4.3, 4.3), 1: (-4.3, 4.3)},
                    pilaster_every=2, orange_offset=0, include_end_pilasters=True,
                )
                # Wing 0 南側（-Y）僅在未被子翼遮擋之內庭區間開窗
                for sa, sb in _subtract_intervals((-ww * 0.5 + 0.9, ww * 0.5 - 0.9), south_blocks):
                    if sb - sa >= 4.0:
                        _add_teaching_facade_span(
                            bbm, ww, wd, "-Y", sa, sb,
                            floors=floors, floor_h=floor_h, bay_target=3.8, plinth_h=pl_h,
                            pilaster_every=2, orange_offset=1, include_end_pilasters=True,
                        )
                # 屋頂兩處小型樓梯機房帽
                for bx in (-22.0, 22.0):
                    _add_roof_bulkhead(
                        bbm, cx=bx, cy=0.5, z_base=body_h + 0.36 + 0.24 + 0.95,
                        w=4.4, d=4.0, h=2.30, ridge_h=1.05,
                    )

            elif i == 1:
                # 西南大翼：-X 側僅在南側露出區段（y_world < -5.0）設開放陽台層疊，避開主翼
                y_w0_south = (w0_dy - w0_d * 0.5) - wdy - 0.55
                _add_end_balcony_stack(
                    bbm, ww, wd, side="-X",
                    floors=floors, floor_h=floor_h, plinth_h=pl_h,
                    u_min=-wd * 0.5 + 0.65, u_max=min(wd * 0.5 - 0.65, y_w0_south),
                    shear_first=False,
                )
                _add_teaching_facade_span(
                    bbm, ww, wd, "-Y", -ww * 0.5 + 1.0, ww * 0.5 - 1.0,
                    floors=floors, floor_h=floor_h, bay_target=3.9, plinth_h=pl_h,
                    pilaster_every=2, orange_offset=1, include_end_pilasters=True,
                )
                # 東側露出內庭面（y_world < -5.0）
                _add_teaching_facade_span(
                    bbm, ww, wd, "+X", -wd * 0.5 + 0.9, min(wd * 0.5 - 0.9, y_w0_south),
                    floors=floors, floor_h=floor_h, bay_target=4.0, plinth_h=pl_h,
                    pilaster_every=2, orange_offset=0, include_end_pilasters=True,
                )

            elif i == 2:
                # 中央南突出入口翼：橘色主入口門套＋藍色採光雨棚
                p_w = min(8.6, ww * 0.54)
                _add_entrance_portal(
                    bbm, ww, wd, "-Y", u_center=0.0, floor_h=floor_h,
                    portal_w=p_w, portal_d=2.85, canopy_d=4.15, is_main=True,
                )
                hp = p_w * 0.5 + 0.35
                _add_teaching_facade_span(
                    bbm, ww, wd, "-Y", -ww * 0.5 + 0.9, ww * 0.5 - 0.9,
                    floors=floors, floor_h=floor_h, bay_target=3.8, plinth_h=pl_h,
                    skip_floor_u={0: (-hp, hp), 1: (-hp, hp)},
                    pilaster_every=2, orange_offset=2, include_end_pilasters=True,
                )

            else:
                # 東南翼：南側開窗，+X 側僅在南側露出區段（y_world < -5.0）設開放陽台層疊
                y_w0_south = (w0_dy - w0_d * 0.5) - wdy - 0.55
                _add_teaching_facade_span(
                    bbm, ww, wd, "-Y", -ww * 0.5 + 0.9, ww * 0.5 - 0.9,
                    floors=floors, floor_h=floor_h, bay_target=3.8, plinth_h=pl_h,
                    pilaster_every=2, orange_offset=0, include_end_pilasters=True,
                )
                _add_end_balcony_stack(
                    bbm, ww, wd, side="+X",
                    floors=floors, floor_h=floor_h, plinth_h=pl_h,
                    u_min=-wd * 0.5 + 0.65, u_max=min(wd * 0.5 - 0.65, y_w0_south),
                    shear_first=False,
                )

    cfg=wings[0]
    with bbm.wing(cfg['dx'],cfg['dy']):
        y=cfg['depth']/2
        for sign in (-1,1):
            with bbm.wing(sign*10.8,-y*.57,0,total_h+.65):
                bbm.box((3,3,1.66),(0,0,.83),MAT_WALL)
                bbm.box((2.51,.12,.62),(0,-1.53,1.22),MAT_RECESS)
                bbm.gable_roof(3,3,1.61,.66,.23,MAT_ROOF,MAT_WALL,along_axis='y')
            x=sign*13.1
            bbm.box((3.5,1.72,total_h),(x,y+.78,total_h/2),MAT_ACCENT_BG)
            for j in range(floors):
                bbm.box((2.68,.13,3.32),(x,y+1.69,1.86+j*floor_h),MAT_GLASS)
                for k in (-.84,0,.84):
                    bbm.box((.08,.12,3.36),(x+k,y+1.79,1.86+j*floor_h),MAT_WALL)
            bbm.box((4.1,2.27,.24),(x,y+.97,total_h),MAT_WALL)
            for j in range(1,floors):
                z=j*floor_h
                span=8.2
                cx=sign*8.1
                bbm.box((span,1.91,.205),(cx,y+.94,z),MAT_WALL)
                bbm.box((span,.13,.105),(cx,y+1.85,z+1.13),MAT_BLUE)
                for k in range(34):
                    bbm.box((.05,.05,1.06),(cx-4+k*.241,y+1.85,z+.57),MAT_BLUE)
    return bbm.finalize(
        name=bid,
        collection=col,
        location=(float(spec["x"]), float(spec["y"]), float(spec["base_z"])),
        rotation_z_deg=float(spec.get("rotation_z", 0.0)),
    )


def _build_zone_a_building(spec: dict, col: bpy.types.Collection) -> bpy.types.Object:
    wings = spec.get("wings") or []
    if len(wings) == 3:
        return _build_h_teaching_building(spec, col)
    return _build_qizhi_building(spec, col)


# ---------------------------------------------------------------------------
# 公開入口
# ---------------------------------------------------------------------------

def build_zone_a() -> dict:
    """冪等建構 Zone_A_Teaching 全部 8 棟教學樓並回傳 JSON 可序列化摘要。"""
    ensure_metric_units()
    init_all_materials(force_update=False)
    col = reset_collection(COLLECTION_NAME)

    specs = load_zone_buildings("Zone_A")
    objs: list[bpy.types.Object] = []
    summaries: list[dict] = []
    total_faces = 0

    for spec in specs:
        obj = _build_zone_a_building(spec, col)
        cfg=spec['wings'][0 if len(spec['wings'])==3 else 2]
        text=bpy.data.curves.new(obj.name+'_Number','FONT')
        text.body=spec['name'].split('栋')[0]+' #'
        text.align_x='CENTER'
        text.align_y='CENTER'
        text.size=.275
        text.extrude=.012
        text.materials.append(bpy.data.materials['MAT_Wall_IvoryWhite'])
        plate=bpy.data.objects.new(text.name,text)
        col.objects.link(plate)
        plate.parent=obj
        plate.location=(cfg['dx'],cfg['dy']-cfg['depth']/2-(3.063 if len(spec['wings'])==3 else 2.963),3.654)
        plate.rotation_euler.x=math.pi/2
        objs.append(obj)
        n_faces = len(obj.data.polygons)
        n_verts = len(obj.data.vertices)
        total_faces += n_faces
        summaries.append(
            {
                "id": str(spec["id"]),
                "name": str(spec["name"]),
                "faces": n_faces,
                "verts": n_verts,
            }
        )

    hide_preview_objects([str(s["id"]) for s in specs], hide=True)

    return {
        "collection": COLLECTION_NAME,
        "buildings": summaries,
        "object_count": len(objs),
        "total_faces": total_faces,
    }


if __name__ == "__main__":
    result = build_zone_a()
    print(json.dumps(result, ensure_ascii=False, indent=2))
