"""階段四步驟 3：全校一鍵總裝重建腳本（`common/assemble_campus.py`）。

功能：
依序從乾淨場景（或覆蓋現有集合）完整重建「桂林理工大學南寧分校（空港校區）」3D 模型：
  1. 階段一：OSM 地基與運動場地（`common.import_osm`）
  2. 階段 2.5：Copernicus GLO-30 真實坡地整地削平（`common.preview_footprints`）
  3. 階段二：南門樣板地標（`buildings.b01_south_gate`）
  4. 階段三：四大分區 30 棟建築群（`zone_b` → `zone_a` → `zone_d` → `zone_c`）並隱藏 `Footprints_Preview`
  5. 階段四：真實坡地路網、400m 田徑場、水景與廣場（`buildings.env_ground_roads`）
  6. 階段四：實例化植栽、外圍 150 m 山坡林帶與配景（`buildings.env_props`）
  7. 階段四：Nishita (MULTIPLE_SCATTERING) 最終打光與 6 組展示攝影機（`common.final_lighting`）
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import bpy

if __package__ in (None,''):
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import MODEL_DIR, SCRIPTS_DIR

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from common.building_kit import hide_preview_objects
from common.materials import init_all_materials
from common.mesh_utils import ensure_metric_units


def _clear_scene_for_fresh_build() -> None:
    """清空現有場景物件與非共用資料塊（僅於 fresh=True 時呼叫）。"""
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for pool in (bpy.data.meshes, bpy.data.curves, bpy.data.cameras, bpy.data.lights):
        for db in list(pool):
            if db.users == 0 and not db.use_fake_user:
                pool.remove(db)


def audit_scene_cleanliness() -> dict:
    """稽核場景潔淨度：確認零 `.00x` 重複材質與零 `_Temp_*` 殘留。"""
    dot_mats = [m.name for m in bpy.data.materials if re.search(r"\.\d{3}$", m.name)]
    temp_objs = [o.name for o in bpy.data.objects if o.name.startswith("_Temp_")]
    temp_cols = [c.name for c in bpy.data.collections if c.name.startswith("_Temp_")]
    temp_worlds = [
        w.name for w in bpy.data.worlds if w.name.startswith("_Verify") or w.name.startswith("_Temp_")
    ]
    return {
        "total_materials": len(bpy.data.materials),
        "dot_mats": dot_mats,
        "temp_objs": temp_objs,
        "temp_cols": temp_cols,
        "temp_worlds": temp_worlds,
        "clean": not (dot_mats or temp_objs or temp_cols or temp_worlds),
    }


def assemble_all(
    fresh: bool = False,
    render_showcase: bool = False,
    showcase_samples: int = 128,
    save_path: str | Path | None = None,
) -> dict:
    """依序重建全校階段一～階段四完整模型與打光，並可選算圖與存檔。"""
    from common import final_lighting, import_osm, preview_footprints
    from buildings import (
        b01_south_gate,
        env_ground_roads,
        env_props,
        zone_a_teaching,
        zone_b_adminlib,
        zone_c_dorms,
        zone_d_sports,
    )

    if fresh:
        _clear_scene_for_fresh_build()

    ensure_metric_units()
    init_all_materials(force_update=True)

    summary: dict = {}

    # 1. 階段一：OSM 路網、邊界與運動場地
    summary["phase01_osm"] = import_osm.run_import_osm(render_overview=False, write_inventory=False)

    # 2. 階段 2.5：Copernicus GLO-30 真實坡地地形與整地削平
    summary["phase025_terrain"] = preview_footprints.run_phase025(
        render_views=False,
        update_base_z_only=False,
    )

    # 3. 階段二：南門樣板地標
    summary["phase02_south_gate"] = b01_south_gate.build_south_gate()

    # 4. 階段三：四大分區建築群（Zone_B → Zone_A → Zone_D → Zone_C）
    zb = zone_b_adminlib.build_zone_b()
    za = zone_a_teaching.build_zone_a()
    zd = zone_d_sports.build_zone_d()
    zc = zone_c_dorms.build_zone_c()
    all_ids = [b["id"] for z in (zb, za, zd, zc) for b in z.get("buildings", [])]
    hide_preview_objects(all_ids, hide=True)
    pv_col = bpy.data.collections.get("Footprints_Preview")
    if pv_col is not None:
        pv_col.hide_viewport = True
        pv_col.hide_render = True
    summary["phase03_buildings"] = {
        "Zone_B": zb["object_count"],
        "Zone_A": za["object_count"],
        "Zone_D": zd["object_count"],
        "Zone_C": zc["object_count"],
    }

    # 5. 階段四：真實坡地路網、運動場、水景與廣場
    summary["phase04_ground"] = env_ground_roads.build_env_ground()

    # 6. 階段四：實例化植栽、山坡林帶與街具
    summary["phase04_props"] = env_props.build_env_props()

    # 7. 階段四：最終打光與 6 組展示攝影機
    summary["phase05_lighting"] = final_lighting.setup_lighting_and_cameras(samples=showcase_samples)

    if render_showcase:
        for dusk in (False,True):
            final_lighting.switch_dusk(dusk)
            mood='dusk' if dusk else 'day'
            summary[mood]=final_lighting.render_showcase_views(
                samples=showcase_samples,
                only_names=[final_lighting.SHOWCASE_SPECS[j][0] for j in (0,2)] if dusk else None,
                out_dir=MODEL_DIR/'renders'/('final_showcase_v2_'+mood))
        final_lighting.switch_dusk(False)

    summary["audit"] = audit_scene_cleanliness()

    if save_path is not None:
        target = Path(save_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(target))
        summary["saved_path"] = str(target)

    return summary


if __name__ == "__main__":
    out_blend = MODEL_DIR / "campus_phase05_rebuild.blend"
    print("[assemble_campus] done:", assemble_all(fresh=True, render_showcase=False, save_path=out_blend))
