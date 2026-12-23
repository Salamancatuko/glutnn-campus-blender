"""階段三共用建築幾何建構工具庫（單棟單 BMesh、多翼座標堆疊、零布林破面）。

所有分區建築腳本（zone_a/b/c/d）統一透過本模組：
1. 讀取 `開發文檔/footprints.json` v2.0 對應分區資料（自動跳過 completed 建築）。
2. 使用 `BuildingBM` 以區域變換堆疊建構多翼、屋頂、開窗、陽台、拱廊與弧形看台。
3. 僅透過 `common.materials.get_material()` 解析材質，杜絕 `.00x` 重複材質。
"""

from __future__ import annotations

import json
import math
from contextlib import contextmanager
from typing import Iterator, Sequence

import bmesh
import bpy
from mathutils import Matrix, Vector

from . import DOCS_DIR
from .materials import get_material
from .mesh_utils import _finalize_bmesh

FOOTPRINTS_PATH = DOCS_DIR / "footprints.json"


def load_zone_buildings(zone: str) -> list[dict]:
    """讀取 footprints.json v2.0 並篩選指定 zone（跳過 status == 'completed'）。"""
    data = json.loads(FOOTPRINTS_PATH.read_text(encoding="utf-8"))
    return [
        b
        for b in data.get("buildings", [])
        if b.get("zone") == zone and b.get("status") != "completed"
    ]


def hide_preview_objects(building_ids: Sequence[str], hide: bool = True) -> list[str]:
    """隱藏或顯示 Footprints_Preview 中的 PV_<id> 佔位白模。"""
    changed: list[str] = []
    for bid in building_ids:
        obj = bpy.data.objects.get(f"PV_{bid}")
        if obj is not None:
            obj.hide_viewport = hide
            obj.hide_render = hide
            changed.append(obj.name)
    return changed


class BuildingBM:
    """單棟建築 BMesh 建構器：支援多翼區域變換堆疊與自動材質槽管理。"""

    def __init__(self) -> None:
        self.bm: bmesh.types.BMesh = bmesh.new()
        self.mat_keys: list[str] = []
        self.mat_map: dict[str, int] = {}
        self.xform: Matrix = Matrix.Identity(4)

    def mat_idx(self, key: str) -> int:
        """延遲註冊共用材質鍵值並回傳材質槽索引。"""
        idx = self.mat_map.get(key)
        if idx is None:
            idx = len(self.mat_keys)
            self.mat_keys.append(key)
            self.mat_map[key] = idx
        return idx

    @contextmanager
    def wing(
        self,
        dx: float = 0.0,
        dy: float = 0.0,
        rot_z_deg: float = 0.0,
        dz: float = 0.0,
    ) -> Iterator[None]:
        """推入子翼區域座標變換（dx, dy, dz, rot_z_deg）。"""
        prev = self.xform
        local = Matrix.Translation((dx, dy, dz)) @ Matrix.Rotation(
            math.radians(rot_z_deg), 4, "Z"
        )
        self.xform = prev @ local
        try:
            yield
        finally:
            self.xform = prev

    def _new_vert(self, p: tuple[float, float, float]) -> bmesh.types.BMVert:
        return self.bm.verts.new(self.xform @ Vector(p))

    def _make_face(
        self, verts: Sequence[bmesh.types.BMVert], mat_index: int
    ) -> bmesh.types.BMFace:
        f = self.bm.faces.new(verts)
        f.material_index = mat_index
        return f

    def box(
        self,
        size: tuple[float, float, float],
        center: tuple[float, float, float],
        mat_key: str,
        rot_z_deg: float = 0.0,
        rot_x_deg: float = 0.0,
        rot_y_deg: float = 0.0,
    ) -> None:
        """新增經當前區域變換之長方體至 BMesh。"""
        sx, sy, sz = size
        if sx <= 1e-4 or sy <= 1e-4 or sz <= 1e-4:
            return
        m_rot = Matrix.Identity(4)
        if abs(rot_z_deg) > 1e-6:
            m_rot = m_rot @ Matrix.Rotation(math.radians(rot_z_deg), 4, "Z")
        if abs(rot_y_deg) > 1e-6:
            m_rot = m_rot @ Matrix.Rotation(math.radians(rot_y_deg), 4, "Y")
        if abs(rot_x_deg) > 1e-6:
            m_rot = m_rot @ Matrix.Rotation(math.radians(rot_x_deg), 4, "X")
        xf = (
            self.xform
            @ Matrix.Translation(center)
            @ m_rot
            @ Matrix.Diagonal((sx, sy, sz, 1.0))
        )
        mi = self.mat_idx(mat_key)
        # Direct construction avoids rescanning the whole wing on each cube.
        verts=[self.bm.verts.new(xf @ Vector((x,y,z))) for z in (-.5,.5) for y in (-.5,.5) for x in (-.5,.5)]
        for ring in ((0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)):
            self.bm.faces.new(tuple(verts[i] for i in ring)).material_index=mi

    def skirt(
        self,
        w: float,
        d: float,
        skirt_depth: float,
        z_top: float = 0.10,
        expand: float = 0.18,
        mat_key: str = "stone_base_gray",
    ) -> None:
        """建立自 -skirt_depth 延伸至 z_top 之深灰毛石基礎裙腳（防坡地懸空）。"""
        sd = max(0.2, float(skirt_depth))
        h = sd + z_top
        cz = z_top - h * 0.5
        self.box((w + expand * 2.0, d + expand * 2.0, h), (0.0, 0.0, cz), mat_key)

    def cornice(
        self,
        w: float,
        d: float,
        z_base: float,
        h: float = 0.35,
        overhang: float = 0.30,
        mat_key: str = "wall_white_gray",
        stepped: bool = False,
    ) -> None:
        """建立簷口線腳或層間腰線（可選 3 階梯式古典簷口）。"""
        if not stepped:
            self.box(
                (w + overhang * 2.0, d + overhang * 2.0, h),
                (0.0, 0.0, z_base + h * 0.5),
                mat_key,
            )
            return
        h1, h2 = h * 0.32, h * 0.33
        h3 = h - h1 - h2
        self.box(
            (w + overhang * 0.70, d + overhang * 0.70, h1),
            (0.0, 0.0, z_base + h1 * 0.5),
            mat_key,
        )
        self.box(
            (w + overhang * 1.35, d + overhang * 1.35, h2),
            (0.0, 0.0, z_base + h1 + h2 * 0.5),
            mat_key,
        )
        self.box(
            (w + overhang * 2.00, d + overhang * 2.00, h3),
            (0.0, 0.0, z_base + h1 + h2 + h3 * 0.5),
            mat_key,
        )

    def hip_roof(
        self,
        w: float,
        d: float,
        z_base: float,
        ridge_h: float,
        overhang: float = 0.55,
        roof_mat: str = "roof_red_tile",
        ridge_mat: str | None = None,
        fascia_h: float = 0.24,
        fascia_mat: str = "wall_white_gray",
        along_axis: str = "auto",
    ) -> None:
        """建立四坡廡殿頂（含封底板、白色簷口封邊與屋脊壓條）。"""
        ow = w + overhang * 2.0
        od = d + overhang * 2.0
        hw = ow * 0.5
        hd = od * 0.5
        z0 = z_base + fascia_h
        z1 = z0 + max(0.25, ridge_h)

        if fascia_h > 1e-3:
            self.box((ow, od, fascia_h), (0.0, 0.0, z_base + fascia_h * 0.5), fascia_mat)

        mi_roof = self.mat_idx(roof_mat)
        v0 = self._new_vert((-hw, -hd, z0))
        v1 = self._new_vert((hw, -hd, z0))
        v2 = self._new_vert((hw, hd, z0))
        v3 = self._new_vert((-hw, hd, z0))

        use_x = (ow >= od) if along_axis == "auto" else (along_axis.lower() == "x")
        if use_x:
            inset = min(hw * 0.92, hd)
            r0 = self._new_vert((-hw + inset, 0.0, z1))
            r1 = self._new_vert((hw - inset, 0.0, z1))
            self._make_face((v0, v1, r1, r0), mi_roof)
            self._make_face((v2, v3, r0, r1), mi_roof)
            self._make_face((v1, v2, r1), mi_roof)
            self._make_face((v3, v0, r0), mi_roof)
            ridge_len = max(0.25, (ow - 2.0 * inset) + 0.16)
            ridge_size = (ridge_len, 0.22, 0.18)
        else:
            inset = min(hd * 0.92, hw)
            r0 = self._new_vert((0.0, -hd + inset, z1))
            r1 = self._new_vert((0.0, hd - inset, z1))
            self._make_face((v1, v2, r1, r0), mi_roof)
            self._make_face((v3, v0, r0, r1), mi_roof)
            self._make_face((v0, v1, r0), mi_roof)
            self._make_face((v2, v3, r1), mi_roof)
            ridge_len = max(0.25, (od - 2.0 * inset) + 0.16)
            ridge_size = (0.22, ridge_len, 0.18)

        self._make_face((v3, v2, v1, v0), mi_roof)
        if ridge_mat is not None:
            self.box(ridge_size, (0.0, 0.0, z1 + 0.06), ridge_mat)

    def gable_roof(
        self,
        w: float,
        d: float,
        z_base: float,
        ridge_h: float,
        overhang: float = 0.50,
        roof_mat: str = "roof_red_tile",
        gable_mat: str = "wall_dorm_yellow",
        fascia_mat: str = "wall_white_gray",
        along_axis: str = "auto",
    ) -> None:
        """建立雙坡屋頂（含封閉山牆、屋面薄厚度與簷口封板）。"""
        ow = w + overhang * 2.0
        od = d + overhang * 2.0
        hw, hd = ow * 0.5, od * 0.5
        whw, whd = w * 0.5, d * 0.5
        z0 = z_base + 0.20
        z1 = z0 + max(0.25, ridge_h)

        self.box((ow, od, 0.20), (0.0, 0.0, z_base + 0.10), fascia_mat)
        mi_roof = self.mat_idx(roof_mat)
        mi_gable = self.mat_idx(gable_mat)

        use_x = (ow >= od) if along_axis == "auto" else (along_axis.lower() == "x")
        if use_x:
            v0 = self._new_vert((-hw, -hd, z0))
            v1 = self._new_vert((hw, -hd, z0))
            v2 = self._new_vert((hw, hd, z0))
            v3 = self._new_vert((-hw, hd, z0))
            r0 = self._new_vert((-hw, 0.0, z1))
            r1 = self._new_vert((hw, 0.0, z1))
            self._make_face((v0, v1, r1, r0), mi_roof)
            self._make_face((v2, v3, r0, r1), mi_roof)
            self._make_face((v3, v2, v1, v0), mi_roof)
            # 兩端山牆略內縮於屋簷內
            g_l0 = self._new_vert((-whw, -whd, z0))
            g_l1 = self._new_vert((-whw, whd, z0))
            g_lr = self._new_vert((-whw, 0.0, z1 - 0.04))
            g_r0 = self._new_vert((whw, -whd, z0))
            g_r1 = self._new_vert((whw, whd, z0))
            g_rr = self._new_vert((whw, 0.0, z1 - 0.04))
            self._make_face((g_l1, g_l0, g_lr), mi_gable)
            self._make_face((g_r0, g_r1, g_rr), mi_gable)
            # 山牆封邊三角形避免漏縫
            self._make_face((v3, v0, r0), mi_roof)
            self._make_face((v1, v2, r1), mi_roof)
            self.box((ow + 0.06, 0.22, 0.16), (0.0, 0.0, z1 + 0.05), roof_mat)
        else:
            v0 = self._new_vert((-hw, -hd, z0))
            v1 = self._new_vert((hw, -hd, z0))
            v2 = self._new_vert((hw, hd, z0))
            v3 = self._new_vert((-hw, hd, z0))
            r0 = self._new_vert((0.0, -hd, z1))
            r1 = self._new_vert((0.0, hd, z1))
            self._make_face((v1, v2, r1, r0), mi_roof)
            self._make_face((v3, v0, r0, r1), mi_roof)
            self._make_face((v3, v2, v1, v0), mi_roof)
            g_b0 = self._new_vert((-whw, -whd, z0))
            g_b1 = self._new_vert((whw, -whd, z0))
            g_br = self._new_vert((0.0, -whd, z1 - 0.04))
            g_t0 = self._new_vert((-whw, whd, z0))
            g_t1 = self._new_vert((whw, whd, z0))
            g_tr = self._new_vert((0.0, whd, z1 - 0.04))
            self._make_face((g_b0, g_b1, g_br), mi_gable)
            self._make_face((g_t1, g_t0, g_tr), mi_gable)
            self._make_face((v0, v1, r0), mi_roof)
            self._make_face((v2, v3, r1), mi_roof)
            self.box((0.22, od + 0.06, 0.16), (0.0, 0.0, z1 + 0.05), roof_mat)

    def _side_frame(self, w: float, d: float, side: str) -> tuple[float, float, float, bool]:
        """回傳 (span_len, wall_coord, outward_sign, is_y_face)。"""
        if side == "-Y":
            return w, -d * 0.5, -1.0, True
        if side == "+Y":
            return w, d * 0.5, 1.0, True
        if side == "-X":
            return d, -w * 0.5, -1.0, False
        if side == "+X":
            return d, w * 0.5, 1.0, False
        raise ValueError(f"Unsupported side '{side}'; expected -Y/+Y/-X/+X")

    def _place_on_side(
        self,
        is_y: bool,
        wall_coord: float,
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
            self.box((su, sn, sz), (u, wall_coord + sgn * n_off, z), mat_key)
        else:
            self.box((sn, su, sz), (wall_coord + sgn * n_off, u, z), mat_key)

    def facade_windows(
        self,
        w: float,
        d: float,
        z_start: float,
        floors: int,
        floor_h: float,
        side: str,
        bay_target: float = 3.4,
        win_w_ratio: float = 0.58,
        win_h_ratio: float = 0.52,
        sill_ratio: float = 0.28,
        frame_mat: str = "wall_white_gray",
        glass_mat: str = "glass_semi_refl",
        spandrel_mat: str | None = None,
        pilaster_mat: str | None = None,
        pilaster_every: int = 0,
        top_arch: bool = False,
        balcony_recess: bool = False,
        rail_mat: str = "wall_white_gray",
        recess_mat: str = "window_dark_recess",
        edge_margin: float = 0.9,
    ) -> None:
        """於指定立面附加低面數立體窗框、玻璃、窗間牆柱、裙板或凹陷陽台（零布林）。"""
        span, wc, sgn, is_y = self._side_frame(w, d, side)
        usable = span - edge_margin * 2.0
        if usable < 1.8 or floors <= 0:
            return

        n_bays = max(1, int(round(usable / max(1.6, bay_target))))
        bay_w = usable / n_bays
        win_w = min(bay_w * win_w_ratio, bay_w - 0.36)
        win_h = floor_h * win_h_ratio
        sill_h = floor_h * sill_ratio
        total_h = floors * floor_h

        # 縱向壁柱（跨樓層連續）
        if pilaster_mat is not None and pilaster_every > 0:
            for bi in range(n_bays + 1):
                if bi == 0 or bi == n_bays or (bi % pilaster_every == 0):
                    u_p = -usable * 0.5 + bi * bay_w
                    self._place_on_side(
                        is_y, wc, sgn, u_p, 0.14, z_start + total_h * 0.5,
                        0.38, 0.28, total_h, pilaster_mat,
                    )

        for r in range(floors):
            zf0 = z_start + r * floor_h
            z_sill = zf0 + sill_h
            z_mid = z_sill + win_h * 0.5
            is_top = r == floors - 1

            for bi in range(n_bays):
                u_c = -usable * 0.5 + (bi + 0.5) * bay_w

                if spandrel_mat is not None:
                    self._place_on_side(
                        is_y, wc, sgn, u_c, 0.055, zf0 + sill_h * 0.52,
                        win_w + 0.16, 0.09, max(0.25, sill_h * 0.72), spandrel_mat,
                    )

                if balcony_recess:
                    # 深色內凹背景 + 實板樓面挑邊 + 護欄扶手
                    self._place_on_side(
                        is_y, wc, sgn, u_c, 0.04, zf0 + floor_h * 0.48,
                        win_w, 0.08, floor_h * 0.76, recess_mat,
                    )
                    # 窗門玻璃位於內凹上部
                    self._place_on_side(
                        is_y, wc, sgn, u_c, 0.085, zf0 + floor_h * 0.56,
                        win_w * 0.74, 0.04, floor_h * 0.50, glass_mat,
                    )
                    # 陽台挑出底板
                    self._place_on_side(
                        is_y, wc, sgn, u_c, 0.22, zf0 + 0.08,
                        win_w + 0.24, 0.42, 0.16, frame_mat,
                    )
                    # 兩側翼板
                    for side_u in (-1.0, 1.0):
                        self._place_on_side(
                            is_y, wc, sgn, u_c + side_u * (win_w * 0.5 + 0.06), 0.18,
                            zf0 + floor_h * 0.48, 0.12, 0.34, floor_h * 0.80, frame_mat,
                        )
                    # 護欄（下半實牆條＋頂部扶手）
                    self._place_on_side(
                        is_y, wc, sgn, u_c, 0.36, zf0 + 0.42,
                        win_w + 0.16, 0.08, 0.58, rail_mat,
                    )
                    self._place_on_side(
                        is_y, wc, sgn, u_c, 0.37, zf0 + 1.02,
                        win_w + 0.20, 0.10, 0.09, frame_mat,
                    )
                    continue

                # 標準立體窗框＋玻璃＋中梃
                self._place_on_side(
                    is_y, wc, sgn, u_c, 0.05, z_mid,
                    win_w - 0.14, 0.05, win_h - 0.14, glass_mat,
                )
                # 四邊外框
                ft = 0.09
                self._place_on_side(
                    is_y, wc, sgn, u_c, 0.10, z_sill + ft * 0.5,
                    win_w + 0.12, 0.16, ft, frame_mat,
                )
                self._place_on_side(
                    is_y, wc, sgn, u_c, 0.09, z_sill + win_h - ft * 0.5,
                    win_w, 0.14, ft, frame_mat,
                )
                for su_s in (-1.0, 1.0):
                    self._place_on_side(
                        is_y, wc, sgn, u_c + su_s * (win_w * 0.5 - ft * 0.5), 0.09, z_mid,
                        ft, 0.14, win_h, frame_mat,
                    )
                # 豎中梃
                self._place_on_side(
                    is_y, wc, sgn, u_c, 0.08, z_mid,
                    0.06, 0.10, win_h - ft * 1.4, frame_mat,
                )

                # 頂層古典階梯拱楣提示（低面數折線拱冠，無布林）
                if top_arch and is_top:
                    z_head = z_sill + win_h
                    self._place_on_side(
                        is_y, wc, sgn, u_c, 0.11, z_head + 0.13,
                        win_w * 0.78, 0.16, 0.24, glass_mat,
                    )
                    self._place_on_side(
                        is_y, wc, sgn, u_c, 0.13, z_head + 0.29,
                        win_w * 0.90, 0.20, 0.14, frame_mat,
                    )
                    self._place_on_side(
                        is_y, wc, sgn, u_c, 0.14, z_head + 0.42,
                        win_w * 0.58, 0.22, 0.13, frame_mat,
                    )

    def ground_arcade(
        self,
        w: float,
        d: float,
        z0: float,
        h: float,
        side: str,
        bay_target: float = 4.2,
        pier_mat: str = "stone_ashlar_gray",
        trim_mat: str = "wall_cream",
        back_mat: str = "window_dark_recess",
        glass_mat: str = "glass_semi_refl",
        edge_margin: float = 0.6,
    ) -> None:
        """建立底層古典連續石砌拱廊立面（供圖書館／行政樓／實訓樓使用）。"""
        span, wc, sgn, is_y = self._side_frame(w, d, side)
        usable = span - edge_margin * 2.0
        if usable < 3.0 or h < 2.2:
            return
        n_bays = max(1, int(round(usable / max(2.8, bay_target))))
        bay_w = usable / n_bays
        pier_w = min(0.86, bay_w * 0.24)
        open_w = bay_w - pier_w

        # 深色退縮背景與玻璃門窗帶
        self._place_on_side(
            is_y, wc, sgn, 0.0, 0.04, z0 + h * 0.48,
            usable, 0.08, h * 0.88, back_mat,
        )
        # 連續門廊柱墩
        for bi in range(n_bays + 1):
            u_p = -usable * 0.5 + bi * bay_w
            self._place_on_side(
                is_y, wc, sgn, u_p, 0.28, z0 + h * 0.5,
                pier_w, 0.56, h, pier_mat,
            )
            self._place_on_side(
                is_y, wc, sgn, u_p, 0.30, z0 + h * 0.72,
                pier_w + 0.14, 0.62, 0.18, trim_mat,
            )
        # 頂部石砌楣樑與階梯狀假拱肩
        self._place_on_side(
            is_y, wc, sgn, 0.0, 0.28, z0 + h - 0.32,
            usable + pier_w, 0.56, 0.64, pier_mat,
        )
        self._place_on_side(
            is_y, wc, sgn, 0.0, 0.33, z0 + h + 0.06,
            usable + pier_w + 0.24, 0.66, 0.18, trim_mat,
        )
        for bi in range(n_bays):
            u_c = -usable * 0.5 + (bi + 0.5) * bay_w
            # 拱券玻璃內嵌
            self._place_on_side(
                is_y, wc, sgn, u_c, 0.10, z0 + h * 0.40,
                open_w * 0.82, 0.05, h * 0.64, glass_mat,
            )
            # 兩側拱肩角塊形成簡潔半圓拱輪廓
            sp_w = open_w * 0.24
            for side_u in (-1.0, 1.0):
                self._place_on_side(
                    is_y, wc, sgn, u_c + side_u * (open_w * 0.5 - sp_w * 0.5), 0.26,
                    z0 + h - 0.78, sp_w, 0.48, 0.46, pier_mat,
                )

    def arc_tier(
        self,
        r_in: float,
        r_out: float,
        a0_deg: float,
        a1_deg: float,
        segs: int,
        z0: float,
        z1: float,
        mat_key: str,
    ) -> None:
        """建立圓弧環扇形實體層（用於 D03_Stadium_NorthStand 等弧形看台）。"""
        mi = self.mat_idx(mat_key)
        a0 = math.radians(a0_deg)
        a1 = math.radians(a1_deg)
        n = max(1, int(segs))
        bi, bo, ti, to = [], [], [], []
        for i in range(n + 1):
            a = a0 + (a1 - a0) * (i / n)
            ca, sa = math.cos(a), math.sin(a)
            bi.append(self._new_vert((r_in * ca, r_in * sa, z0)))
            bo.append(self._new_vert((r_out * ca, r_out * sa, z0)))
            ti.append(self._new_vert((r_in * ca, r_in * sa, z1)))
            to.append(self._new_vert((r_out * ca, r_out * sa, z1)))

        for i in range(n):
            self._make_face((bo[i], bo[i + 1], to[i + 1], to[i]), mi)
            self._make_face((bi[i + 1], bi[i], ti[i], ti[i + 1]), mi)
            self._make_face((ti[i], to[i], to[i + 1], ti[i + 1]), mi)
            self._make_face((bo[i], bi[i], bi[i + 1], bo[i + 1]), mi)
        self._make_face((bi[0], bo[0], to[0], ti[0]), mi)
        self._make_face((bo[-1], bi[-1], ti[-1], to[-1]), mi)

    def finalize(
        self,
        name: str,
        collection: bpy.types.Collection,
        location: tuple[float, float, float],
        rotation_z_deg: float = 0.0,
    ) -> bpy.types.Object:
        """將 BMesh 轉為 Blender 物件，綁定共用材質庫，並回傳物件。"""
        obj = _finalize_bmesh(
            self.bm,
            name=name,
            collection=collection,
            location=location,
            rotation_z=math.radians(rotation_z_deg),
        )
        for mk in self.mat_keys:
            obj.data.materials.append(get_material(mk))
        return obj
