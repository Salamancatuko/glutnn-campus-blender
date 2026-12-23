"""高精度建築構件 BMesh 原語庫（零布林、真實圓拱穿透、齒飾雙簷紅瓦坡頂、豎向幕牆窗列）。

供核心地標精修腳本（如 `b02a_library.py`、`b02b_admin.py`）共用，避免 `building_kit.py` 簡化方塊假設。
"""

from __future__ import annotations

import math
from typing import Sequence

from common.building_kit import BuildingBM


def _side_basis(w: float, d: float, side: str) -> tuple[float, float, float, bool]:
    """回傳 (span_len, wall_coord, outward_sign, is_y_face)。"""
    if side == "-Y":
        return w, -d * 0.5, -1.0, True
    if side == "+Y":
        return w, d * 0.5, 1.0, True
    if side == "-X":
        return d, -w * 0.5, -1.0, False
    if side == "+X":
        return d, w * 0.5, 1.0, False
    raise ValueError(f"Unsupported side: {side}")


def place_wall_box(
    bbm: BuildingBM,
    is_y: bool,
    wc: float,
    sgn: float,
    u: float,
    n_off: float,
    z: float,
    su: float,
    sn: float,
    sz: float,
    mat_key: str,
) -> None:
    if is_y:
        bbm.box((su, sn, sz), (u, wc + sgn * n_off, z), mat_key)
    else:
        bbm.box((sn, su, sz), (wc + sgn * n_off, u, z), mat_key)


def add_extruded_poly_face(
    bbm: BuildingBM,
    pts_uz: Sequence[tuple[float, float]],
    is_y: bool,
    wc: float,
    sgn: float,
    n0: float,
    n1: float,
    mat_key: str,
) -> None:
    """將牆面局部 (u, z) 簡單多邊形沿法向 [n0, n1] 擠出為封閉流形立體（零布林）。"""
    if len(pts_uz) < 3:
        return
    mi = bbm.mat_idx(mat_key)
    ring0 = []
    ring1 = []
    for u, z in pts_uz:
        if is_y:
            p0 = (u, wc + sgn * n0, z)
            p1 = (u, wc + sgn * n1, z)
        else:
            p0 = (wc + sgn * n0, u, z)
            p1 = (wc + sgn * n1, u, z)
        ring0.append(bbm._new_vert(p0))
        ring1.append(bbm._new_vert(p1))

    # 計算多邊形在 (u, z) 平面有向面積以確保法線向外
    area = 0.0
    n = len(pts_uz)
    for i in range(n):
        u0, z0 = pts_uz[i]
        u1, z1 = pts_uz[(i + 1) % n]
        area += u0 * z1 - u1 * z0
    if area < 0.0:
        ring0.reverse()
        ring1.reverse()

    # 判定 +normal 在 (u, z) 右手系之方向
    # is_y=+Y (sgn=+1): +u=+X, +z=+Z => (u x z) = -Y (inward), 所以外端 n1 應反轉
    # is_y=-Y (sgn=-1): +u=+X, +z=+Z => (u x z) = -Y (outward), 所以外端 n1 正向
    # is_x=+X (sgn=+1): +u=+Y, +z=+Z => (u x z) = +X (outward)
    # is_x=-X (sgn=-1): +u=+Y, +z=+Z => (u x z) = +X (inward)
    outward_matches_uxz = (not is_y and sgn > 0) or (is_y and sgn < 0)
    if n1 < n0:
        outward_matches_uxz = not outward_matches_uxz

    if outward_matches_uxz:
        bbm._make_face(ring1, mi)
        bbm._make_face(list(reversed(ring0)), mi)
        for i in range(n):
            j = (i + 1) % n
            bbm._make_face((ring0[i], ring0[j], ring1[j], ring1[i]), mi)
    else:
        bbm._make_face(ring0, mi)
        bbm._make_face(list(reversed(ring1)), mi)
        for i in range(n):
            j = (i + 1) % n
            bbm._make_face((ring1[i], ring1[j], ring0[j], ring0[i]), mi)


def add_true_arched_window(
    bbm: BuildingBM,
    w: float,
    d: float,
    side: str,
    u_center: float,
    z_sill: float,
    win_w: float,
    win_h: float,
    trim_mat: str = "wall_ivory_white",
    glass_mat: str = "glass_arch_dark",
    mullion_mat: str = "mullion_charcoal",
    recess_mat: str = "window_dark_recess",
    segs: int = 10,
    n_base: float = 0.0,
) -> None:
    """建立真實半圓拱窗（多段圓弧窗洞、深暗退縮、深色反光玻璃、十字暗灰窗梃、凸出弧形窗套與窗台）。"""
    _, wc, sgn, is_y = _side_basis(w, d, side)
    r = win_w * 0.5
    z_spring = max(z_sill + 0.15, z_sill + win_h - r)
    r_eff = min(r, max(0.15, z_sill + win_h - z_spring))

    # 1. 半圓拱暗色退縮背板與玻璃
    arc_pts = [(u_center - r_eff, z_sill), (u_center + r_eff, z_sill)]
    for k in range(segs + 1):
        ang = math.pi * (k / segs)  # 0 -> pi (右到左)
        arc_pts.append((u_center + r_eff * math.cos(ang), z_spring + r_eff * math.sin(ang)))
    add_extruded_poly_face(bbm, arc_pts, is_y, wc, sgn, n_base + 0.01, n_base + 0.06, recess_mat)

    r_gl = max(0.08, r_eff - 0.06)
    gl_pts = [(u_center - r_gl, z_sill + 0.05), (u_center + r_gl, z_sill + 0.05)]
    for k in range(segs + 1):
        ang = math.pi * (k / segs)
        gl_pts.append((u_center + r_gl * math.cos(ang), z_spring + r_gl * math.sin(ang)))
    add_extruded_poly_face(bbm, gl_pts, is_y, wc, sgn, n_base + 0.06, n_base + 0.09, glass_mat)

    # 2. 外部凸出半圓拱套線腳（分段拱圈段）
    trim_t = 0.11
    r_in = r_eff
    r_out = r_eff + trim_t
    for k in range(segs):
        a0 = math.pi * (k / segs)
        a1 = math.pi * ((k + 1) / segs)
        quad = [
            (u_center + r_in * math.cos(a0), z_spring + r_in * math.sin(a0)),
            (u_center + r_out * math.cos(a0), z_spring + r_out * math.sin(a0)),
            (u_center + r_out * math.cos(a1), z_spring + r_out * math.sin(a1)),
            (u_center + r_in * math.cos(a1), z_spring + r_in * math.sin(a1)),
        ]
        add_extruded_poly_face(bbm, quad, is_y, wc, sgn, n_base + 0.01, n_base + 0.15, trim_mat)

    # 左右豎向窗邊框
    side_h = max(0.1, z_spring - z_sill)
    for su_s in (-1.0, 1.0):
        place_wall_box(
            bbm, is_y, wc, sgn,
            u_center + su_s * (r_eff + trim_t * 0.5),
            n_base + 0.08, z_sill + side_h * 0.5,
            trim_t, 0.14, side_h, trim_mat,
        )
    # 底部窗台板
    place_wall_box(
        bbm, is_y, wc, sgn,
        u_center, n_base + 0.10, z_sill - 0.05,
        win_w + trim_t * 2.4, 0.20, 0.12, trim_mat,
    )
    # 深炭灰窗梃（垂直中梃 + 拱起線橫梃）
    place_wall_box(
        bbm, is_y, wc, sgn,
        u_center, n_base + 0.11, z_sill + win_h * 0.48,
        0.06, 0.05, win_h - 0.10, mullion_mat,
    )
    place_wall_box(
        bbm, is_y, wc, sgn,
        u_center, n_base + 0.11, z_spring,
        win_w - 0.10, 0.05, 0.06, mullion_mat,
    )


def add_open_arch_wall(
    bbm: BuildingBM,
    u_start: float,
    u_end: float,
    z0: float,
    z1: float,
    wall_y_or_x: float,
    thickness: float,
    is_y_wall: bool,
    arch_spans: Sequence[tuple[float, float, float]],
    wall_mat: str = "stone_ashlar_cool",
    trim_mat: str = "wall_ivory_white",
    segs: int = 12,
) -> None:
    """建構真實穿透式架空石砌拱牆（底部完全留空可看穿內部，絕無遮擋方塊！）。

    arch_spans: list of (arch_u_center, arch_clear_width, arch_spring_z_abs)
    拱頂最高點為 arch_spring_z_abs + arch_clear_width * 0.5（或自動依扁圓比例縮放至 z1 - 0.35）。
    """
    t_half = thickness * 0.5
    # 依 u_center 排序
    arches = sorted(arch_spans, key=lambda a: a[0])
    cur_u = u_start
    sgn = 1.0  # 以 wall_y_or_x 為中心沿 [-t_half, +t_half] 擠出

    def _box_wall(u0: float, u1: float, zb: float, zt: float, mat: str) -> None:
        if u1 - u0 < 1e-3 or zt - zb < 1e-3:
            return
        uc = (u0 + u1) * 0.5
        zc = (zb + zt) * 0.5
        if is_y_wall:
            bbm.box((u1 - u0, thickness, zt - zb), (uc, wall_y_or_x, zc), mat)
        else:
            bbm.box((thickness, u1 - u0, zt - zb), (wall_y_or_x, uc, zc), mat)

    for ac, aw, z_sp in arches:
        a_left = ac - aw * 0.5
        a_right = ac + aw * 0.5
        # 左側實心柱墩
        _box_wall(cur_u, a_left, z0, z1, wall_mat)

        # 拱洞上方拱肩（支援標準半圓或低矢高橢圓拱，確保頂部留足 0.35m 石樑）
        rx = aw * 0.5
        rz = min(rx, max(0.35, z1 - 0.38 - z_sp))
        z_crown = z_sp + rz

        # 拱頂以上實心橫樑帶
        _box_wall(a_left, a_right, z_crown, z1, wall_mat)

        # 左右對稱拱肩塊（由拱起線 z_sp 至 z_crown，分段填實拱背）
        for k in range(segs):
            th0 = math.pi * (k / segs)
            th1 = math.pi * ((k + 1) / segs)
            u_k0 = ac + rx * math.cos(th0)
            z_k0 = z_sp + rz * math.sin(th0)
            u_k1 = ac + rx * math.cos(th1)
            z_k1 = z_sp + rz * math.sin(th1)
            quad = [
                (u_k0, z_k0),
                (u_k1, z_k1),
                (u_k1, z_crown),
                (u_k0, z_crown),
            ]
            add_extruded_poly_face(
                bbm, quad, is_y_wall, wall_y_or_x, sgn, -t_half, t_half, wall_mat
            )
            # 雙面凸出淺米白拱券線腳（沿弧線外擴 0.14m，厚度比牆凸出 0.05m）
            r_x_out = rx + 0.14
            r_z_out = rz + 0.14
            trim_quad = [
                (u_k0, z_k0),
                (ac + r_x_out * math.cos(th0), z_sp + r_z_out * math.sin(th0)),
                (ac + r_x_out * math.cos(th1), z_sp + r_z_out * math.sin(th1)),
                (u_k1, z_k1),
            ]
            add_extruded_poly_face(
                bbm, trim_quad, is_y_wall, wall_y_or_x, sgn, -(t_half + 0.05), t_half + 0.05, trim_mat
            )

        cur_u = a_right

    # 右端最後一根實心柱墩
    _box_wall(cur_u, u_end, z0, z1, wall_mat)


def add_dentil_cornice(
    bbm: BuildingBM,
    w: float,
    d: float,
    z_base: float,
    h: float = 0.52,
    overhang: float = 0.56,
    mat_key: str = "wall_ivory_white",
    dentil_spacing: float = 0.95,
) -> None:
    """建立歐式古典齒飾托架（Dentil Corbels）挑簷。"""
    # 下層細線條
    bbm.box((w + overhang * 0.55, d + overhang * 0.55, h * 0.25), (0.0, 0.0, z_base + h * 0.125), mat_key)
    # 頂部寬挑簷板
    bbm.box((w + overhang * 2.0, d + overhang * 2.0, h * 0.38), (0.0, 0.0, z_base + h * 0.81), mat_key)

    # 四周立體齒飾托架（Corbels）
    zc = z_base + h * 0.44
    ch = h * 0.36
    # 南北兩面
    nx = max(2, int(round((w + overhang * 1.2) / dentil_spacing)))
    for i in range(nx + 1):
        u = -(w * 0.5 + overhang * 0.45) + (w + overhang * 0.90) * (i / nx)
        for sy in (-1.0, 1.0):
            bbm.box((0.20, overhang * 0.72, ch), (u, sy * (d * 0.5 + overhang * 0.48), zc), mat_key)
    # 東西兩面
    ny = max(2, int(round((d + overhang * 1.2) / dentil_spacing)))
    for j in range(1, ny):
        v = -(d * 0.5 + overhang * 0.45) + (d + overhang * 0.90) * (j / ny)
        for sx in (-1.0, 1.0):
            bbm.box((overhang * 0.72, 0.20, ch), (sx * (w * 0.5 + overhang * 0.48), v, zc), mat_key)


def add_double_eave_hip_roof(
    bbm: BuildingBM,
    w: float,
    d: float,
    z_base: float,
    ridge_h: float,
    overhang: float = 0.95,
    roof_mat: str = "roof_crimson_tile",
    trim_mat: str = "wall_ivory_white",
    along_axis: str = "auto",
    with_dentils: bool = True,
) -> None:
    """建立實景還原之「齒飾白簷 → 外挑鮮紅瓦裙簷 → 白泛水矮女兒條 → 主紅瓦四坡頂」雙重簷口屋頂。"""
    z = z_base
    if with_dentils:
        add_dentil_cornice(bbm, w, d, z_base=z, h=0.48, overhang=overhang * 0.72, mat_key=trim_mat)
        z += 0.48
    else:
        bbm.cornice(w, d, z_base=z, h=0.28, overhang=overhang * 0.72, mat_key=trim_mat)
        z += 0.28

    # 1. 外挑紅瓦裙簷（低坡裙帶，寬出牆面 overhang）
    skirt_h = 0.36
    ow = w + overhang * 2.0
    od = d + overhang * 2.0
    iw = w + 0.16
    id_ = d + 0.16
    mi_roof = bbm.mat_idx(roof_mat)

    ohw, ohd = ow * 0.5, od * 0.5
    ihw, ihd = iw * 0.5, id_ * 0.5
    z_s0 = z
    z_s1 = z + skirt_h

    vo = [
        bbm._new_vert((-ohw, -ohd, z_s0)),
        bbm._new_vert((ohw, -ohd, z_s0)),
        bbm._new_vert((ohw, ohd, z_s0)),
        bbm._new_vert((-ohw, ohd, z_s0)),
    ]
    vi = [
        bbm._new_vert((-ihw, -ihd, z_s1)),
        bbm._new_vert((ihw, -ihd, z_s1)),
        bbm._new_vert((ihw, ihd, z_s1)),
        bbm._new_vert((-ihw, ihd, z_s1)),
    ]
    for k in range(4):
        kn = (k + 1) % 4
        bbm._make_face((vo[k], vo[kn], vi[kn], vi[k]), mi_roof)
    bbm._make_face((vo[3], vo[2], vo[1], vo[0]), mi_roof)

    # 2. 屋頂周圍白色矮泛水女兒條＋內側細暗色排水天溝槽（s_4052727/pano_b.jpg 近距高真實感細節）
    curb_h = 0.30
    bbm.box((iw + 0.14, id_ + 0.14, curb_h), (0.0, 0.0, z_s1 + curb_h * 0.5), trim_mat)
    bbm.box((iw - 0.10, id_ - 0.10, 0.08), (0.0, 0.0, z_s1 + curb_h + 0.02), "window_dark_recess")

    # 3. 主體紅瓦四坡屋頂（由天溝內側起坡，含脊瓦壓條）
    z_m0 = z_s1 + curb_h + 0.02
    z_m1 = z_m0 + max(0.5, ridge_h)
    mhw = max(0.4, (iw - 0.34) * 0.5)
    mhd = max(0.4, (id_ - 0.34) * 0.5)
    mv0 = bbm._new_vert((-mhw, -mhd, z_m0))
    mv1 = bbm._new_vert((mhw, -mhd, z_m0))
    mv2 = bbm._new_vert((mhw, mhd, z_m0))
    mv3 = bbm._new_vert((-mhw, mhd, z_m0))

    use_x = (mhw >= mhd) if along_axis == "auto" else (along_axis.lower() == "x")
    if use_x:
        inset = min(mhw * 0.88, mhd * 0.96)
        r0 = bbm._new_vert((-mhw + inset, 0.0, z_m1))
        r1 = bbm._new_vert((mhw - inset, 0.0, z_m1))
        bbm._make_face((mv0, mv1, r1, r0), mi_roof)
        bbm._make_face((mv2, mv3, r0, r1), mi_roof)
        bbm._make_face((mv1, mv2, r1), mi_roof)
        bbm._make_face((mv3, mv0, r0), mi_roof)
        ridge_len = max(0.28, (mhw - inset) * 2.0 + 0.24)
        bbm.box((ridge_len, 0.26, 0.22), (0.0, 0.0, z_m1 + 0.08), roof_mat)
    else:
        inset = min(mhd * 0.88, mhw * 0.96)
        r0 = bbm._new_vert((0.0, -mhd + inset, z_m1))
        r1 = bbm._new_vert((0.0, mhd - inset, z_m1))
        bbm._make_face((mv1, mv2, r1, r0), mi_roof)
        bbm._make_face((mv3, mv0, r0, r1), mi_roof)
        bbm._make_face((mv0, mv1, r0), mi_roof)
        bbm._make_face((mv2, mv3, r1), mi_roof)
        ridge_len = max(0.28, (mhd - inset) * 2.0 + 0.24)
        bbm.box((0.26, ridge_len, 0.22), (0.0, 0.0, z_m1 + 0.08), roof_mat)
    bbm._make_face((mv3, mv2, mv1, mv0), mi_roof)


def add_ribbon_window_column(
    bbm: BuildingBM,
    w: float,
    d: float,
    side: str,
    u_center: float,
    win_w: float,
    z_floors: Sequence[tuple[float, float]],
    spandrel_mat: str = "spandrel_terracotta",
    glass_mat: str = "glass_arch_dark",
    mullion_mat: str = "mullion_charcoal",
    trim_mat: str = "wall_ivory_white",
    n_base: float = 0.0,
    v_panes: int = 2,
    h_panes: int = 2,
    top_spandrel: bool = False,
) -> None:
    """建立實景圖書館標誌性之「豎向連貫長窗列＋暖紅磚層間裙板＋深灰鋁框格柵」。"""
    _, wc, sgn, is_y = _side_basis(w, d, side)
    n_fl = len(z_floors)
    for idx, (zf0, zf1) in enumerate(z_floors):
        fh = zf1 - zf0
        sill_h = fh * 0.24
        win_h = fh * 0.72
        z_win_bot = zf0 + sill_h
        z_win_mid = z_win_bot + win_h * 0.5

        # 窗下紅磚裙板（層間連貫）
        if idx > 0 or sill_h > 0.3:
            place_wall_box(
                bbm, is_y, wc, sgn, u_center, n_base + 0.06, zf0 + sill_h * 0.48,
                win_w + 0.16, 0.12, sill_h * 0.96, spandrel_mat,
            )
            # 裙板上緣白線條
            place_wall_box(
                bbm, is_y, wc, sgn, u_center, n_base + 0.10, z_win_bot - 0.04,
                win_w + 0.26, 0.16, 0.08, trim_mat,
            )
        # 深色反光玻璃面
        place_wall_box(
            bbm, is_y, wc, sgn, u_center, n_base + 0.04, z_win_mid,
            win_w - 0.08, 0.06, win_h - 0.06, glass_mat,
        )
        # 外框與暗灰中梃格柵
        ft = 0.07
        for su_s in (-1.0, 1.0):
            place_wall_box(
                bbm, is_y, wc, sgn, u_center + su_s * (win_w * 0.5 - ft * 0.5),
                n_base + 0.08, z_win_mid, ft, 0.09, win_h, mullion_mat,
            )
        for p in range(1, v_panes):
            u_m = u_center - win_w * 0.5 + win_w * (p / v_panes)
            place_wall_box(
                bbm, is_y, wc, sgn, u_m, n_base + 0.08, z_win_mid,
                0.05, 0.07, win_h, mullion_mat,
            )
        for q in range(1, h_panes):
            z_m = z_win_bot + win_h * (q / h_panes)
            place_wall_box(
                bbm, is_y, wc, sgn, u_center, n_base + 0.08, z_m,
                win_w, 0.07, 0.05, mullion_mat,
            )
        # 頂部過樑
        place_wall_box(
            bbm, is_y, wc, sgn, u_center, n_base + 0.09, z_win_bot + win_h + 0.04,
            win_w + 0.22, 0.14, 0.09, spandrel_mat if (top_spandrel and idx == n_fl - 1) else mullion_mat,
        )
