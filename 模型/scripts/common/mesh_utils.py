"""共用幾何與 Collection 工具函式庫（Blender 5.2 LTS / bmesh）。"""

from __future__ import annotations

import math
from typing import Iterable, Sequence

import bmesh
import bpy
from mathutils import Matrix, Vector

from .materials import get_material


def ensure_metric_units(scene: bpy.types.Scene | None = None) -> None:
    """強制設定場景單位為公制公尺（1 BU = 1m）。"""
    sc = scene or bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0


def get_or_create_collection(
    name: str,
    parent: bpy.types.Collection | None = None,
) -> bpy.types.Collection:
    """取得或建立指定 Collection，並確保連結到 parent（預設為 Scene Collection）。"""
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)

    target_parent = parent or bpy.context.scene.collection
    if col.name not in target_parent.children:
        target_parent.children.link(col)
    return col


def _purge_orphan_geometry_datablocks() -> dict[str, int]:
    """清理無使用者之幾何、曲線、攝影機、燈光、字型資料塊（保留有 fake_user 的共用材質）。"""
    removed = {"meshes": 0, "curves": 0, "cameras": 0, "lights": 0}
    pools = (
        ("meshes", bpy.data.meshes),
        ("curves", bpy.data.curves),
        ("cameras", bpy.data.cameras),
        ("lights", bpy.data.lights),
    )
    for key, pool in pools:
        for db in list(pool):
            if db.users == 0 and not db.use_fake_user:
                pool.remove(db)
                removed[key] += 1
    return removed


def _collect_recursive(
    col: bpy.types.Collection,
    objs: list[bpy.types.Object],
    sub_cols: list[bpy.types.Collection],
) -> None:
    for obj in list(col.objects):
        if obj not in objs:
            objs.append(obj)
    for child in list(col.children):
        _collect_recursive(child, objs, sub_cols)
        if child not in sub_cols:
            sub_cols.append(child)


def reset_collection(
    name: str,
    parent: bpy.types.Collection | None = None,
) -> bpy.types.Collection:
    """冪等清空並重建指定 Collection，順手清理孤立 Mesh 等資料塊。

    僅移除指定 Collection 內之物件與子 Collection，不影響其他模組或共用燈光。
    """
    existing = bpy.data.collections.get(name)
    if existing is not None:
        objs: list[bpy.types.Object] = []
        sub_cols: list[bpy.types.Collection] = []
        _collect_recursive(existing, objs, sub_cols)

        for obj in objs:
            bpy.data.objects.remove(obj, do_unlink=True)
        for sub in sub_cols:
            if sub.name in bpy.data.collections:
                bpy.data.collections.remove(sub)

    col = get_or_create_collection(name, parent=parent)
    _purge_orphan_geometry_datablocks()
    return col


def remove_collection_tree(name: str, purge_orphans: bool = True) -> None:
    """徹底移除指定 Collection 及其所有子物件／子集合（多用於清理 _Temp_*）。"""
    existing = bpy.data.collections.get(name)
    if existing is None:
        return
    objs: list[bpy.types.Object] = []
    sub_cols: list[bpy.types.Collection] = []
    _collect_recursive(existing, objs, sub_cols)

    for obj in objs:
        bpy.data.objects.remove(obj, do_unlink=True)
    for sub in sub_cols:
        if sub.name in bpy.data.collections:
            bpy.data.collections.remove(sub)
    if existing.name in bpy.data.collections:
        bpy.data.collections.remove(existing)
    if purge_orphans:
        _purge_orphan_geometry_datablocks()


def _gather_collection_objects(col: bpy.types.Collection) -> list[bpy.types.Object]:
    found: set[bpy.types.Object] = set()
    stack = [col]
    while stack:
        cur = stack.pop()
        for obj in cur.objects:
            found.add(obj)
        for child in cur.children:
            stack.append(child)
    return list(found)


def get_collection_bbox(
    col_name: str,
    include_hidden: bool = False,
) -> dict | None:
    """計算指定 Collection 的世界座標 Bounding Box（中心與 X/Y/Z 公尺尺寸）。"""
    col = bpy.data.collections.get(col_name)
    if col is None:
        return None

    bpy.context.view_layer.update()
    valid_types = {"MESH", "CURVE", "FONT", "SURFACE"}
    xs: list[float] = []
    ys: list[float] = []
    zs: list[float] = []
    counted = 0

    for obj in _gather_collection_objects(col):
        if obj.type not in valid_types:
            continue
        if not include_hidden and obj.hide_render:
            continue
        mw = obj.matrix_world
        for corner in obj.bound_box:
            wc = mw @ Vector(corner)
            xs.append(wc.x)
            ys.append(wc.y)
            zs.append(wc.z)
        counted += 1

    if not xs:
        return None

    min_v = (min(xs), min(ys), min(zs))
    max_v = (max(xs), max(ys), max(zs))
    size_v = (max_v[0] - min_v[0], max_v[1] - min_v[1], max_v[2] - min_v[2])
    center_v = (
        (min_v[0] + max_v[0]) * 0.5,
        (min_v[1] + max_v[1]) * 0.5,
        (min_v[2] + max_v[2]) * 0.5,
    )
    return {
        "collection": col_name,
        "min": min_v,
        "max": max_v,
        "center": center_v,
        "size": size_v,
        "object_count": counted,
    }


def assign_material(
    obj: bpy.types.Object,
    material: bpy.types.Material | str | None,
) -> None:
    """將材質物件或材質鍵值指定給 Mesh/Curve/Font 物件的槽位 0。"""
    if material is None or obj.data is None or not hasattr(obj.data, "materials"):
        return
    mat = get_material(material) if isinstance(material, str) else material
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat


def _link_object(
    obj: bpy.types.Object,
    collection: bpy.types.Collection | None = None,
) -> None:
    target = collection or bpy.context.scene.collection
    if obj.name not in target.objects:
        target.objects.link(obj)


def _finalize_bmesh(
    bm: bmesh.types.BMesh,
    name: str,
    collection: bpy.types.Collection | None = None,
    material: bpy.types.Material | str | None = None,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation_z: float = 0.0,
) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(location)
    obj.rotation_euler = (0.0, 0.0, rotation_z)
    _link_object(obj, collection)
    assign_material(obj, material)
    return obj


def _add_box_to_bm(
    bm: bmesh.types.BMesh,
    size: tuple[float, float, float],
    center: tuple[float, float, float],
    mat_index: int = 0,
) -> None:
    sx, sy, sz = size
    cx, cy, cz = center
    xf = (
        Matrix.Translation((cx, cy, cz))
        @ Matrix.Diagonal((sx, sy, sz, 1.0))
    )
    # Direct construction avoids rescanning the whole wing on each cube.
    verts=[bm.verts.new(xf @ Vector((x,y,z))) for z in (-.5,.5) for y in (-.5,.5) for x in (-.5,.5)]
    for ring in ((0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)):
        bm.faces.new(tuple(verts[i] for i in ring)).material_index=mat_index

def create_box(
    name: str,
    size: tuple[float, float, float],
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation_z: float = 0.0,
    collection: bpy.types.Collection | None = None,
    material: bpy.types.Material | str | None = None,
    base_z_zero: bool = True,
) -> bpy.types.Object:
    """建立軸對齊方塊（預設底面貼齊 location.z）。"""
    bm = bmesh.new()
    cz = size[2] * 0.5 if base_z_zero else 0.0
    _add_box_to_bm(bm, size, (0.0, 0.0, cz), mat_index=0)
    return _finalize_bmesh(
        bm,
        name=name,
        collection=collection,
        material=material,
        location=location,
        rotation_z=rotation_z,
    )


def _signed_area_2d(pts: Sequence[tuple[float, float]]) -> float:
    area2 = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        area2 += x0 * y1 - x1 * y0
    return 0.5 * area2


def _clean_ring_2d(points_xy: Sequence[tuple[float, float]]) -> list[tuple[float, float]]:
    pts: list[tuple[float, float]] = []
    for x, y in points_xy:
        fx, fy = float(x), float(y)
        if not pts or math.hypot(fx - pts[-1][0], fy - pts[-1][1]) > 1e-4:
            pts.append((fx, fy))
    if len(pts) >= 2 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) <= 1e-4:
        pts.pop()
    return pts


def extrude_polygon_2d(
    name: str,
    points_xy: Sequence[tuple[float, float]],
    height: float,
    z_base: float = 0.0,
    collection: bpy.types.Collection | None = None,
    material: bpy.types.Material | str | None = None,
) -> bpy.types.Object | None:
    """將 2D 多邊形（支援凹多邊形）擠出為指定高度的 3D 實體網格。"""
    ring = _clean_ring_2d(points_xy)
    if len(ring) < 3:
        return None
    if _signed_area_2d(ring) < 0.0:
        ring.reverse()

    bm = bmesh.new()
    verts = [bm.verts.new((x, y, z_base)) for x, y in ring]
    bm.verts.ensure_lookup_table()
    try:
        base_face = bm.faces.new(verts)
    except ValueError:
        bm.free()
        return None

    # 先對底面做三角化，避免凹多邊形擠出後出現非平面破面，同時保持乾淨的立面
    if len(verts) > 4:
        bmesh.ops.triangulate(bm, faces=[base_face], quad_method="BEAUTY", ngon_method="EAR_CLIP")

    if abs(height) > 1e-5:
        bm.faces.ensure_lookup_table()
        # 收集頂層與外框邊做整塊擠出，確保內部不產生多餘隔牆
        boundary_edges = [e for e in bm.edges if e.is_boundary]
        ret = bmesh.ops.extrude_edge_only(bm, edges=boundary_edges)
        top_verts = [ele for ele in ret["geom"] if isinstance(ele, bmesh.types.BMVert)]
        bmesh.ops.translate(bm, verts=top_verts, vec=(0.0, 0.0, height))

        # 重建頂蓋面（與底面拓樸對應）
        base_v_map = {}
        for f_vert in verts:
            base_v_map[f_vert] = None
        for e in ret["geom"]:
            if isinstance(e, bmesh.types.BMEdge):
                continue
        # 以原本底面頂點在上方生成對應頂蓋面
        bm.verts.ensure_lookup_table()
        top_ring_verts = []
        for x, y in ring:
            v_best = min(
                top_verts,
                key=lambda v: (v.co.x - x) ** 2 + (v.co.y - y) ** 2,
            )
            top_ring_verts.append(v_best)
        try:
            top_face = bm.faces.new(top_ring_verts)
            if len(top_ring_verts) > 4:
                bmesh.ops.triangulate(
                    bm, faces=[top_face], quad_method="BEAUTY", ngon_method="EAR_CLIP"
                )
        except ValueError:
            pass

    return _finalize_bmesh(bm, name=name, collection=collection, material=material)


def create_ribbon_mesh(
    name: str,
    polylines_xy: Iterable[Sequence[tuple[float, float]]],
    width: float,
    z: float = 0.02,
    closed: bool = False,
    miter_limit: float = 2.5,
    collection: bpy.types.Collection | None = None,
    material: bpy.types.Material | str | None = None,
) -> bpy.types.Object | None:
    """沿多組 2D 折線建立平坦帶狀網格（內建斜接限幅 miter clamp，避免銳角尖刺）。"""
    half_w = width * 0.5
    bm = bmesh.new()
    created_faces = 0

    for raw_line in polylines_xy:
        pts: list[Vector] = []
        for x, y in raw_line:
            p = Vector((float(x), float(y)))
            if not pts or (p - pts[-1]).length > 1e-3:
                pts.append(p)
        if closed and len(pts) >= 2 and (pts[0] - pts[-1]).length <= 1e-3:
            pts.pop()
        if len(pts) < 2:
            continue

        n = len(pts)
        seg_normals: list[Vector] = []
        seg_count = n if closed else n - 1
        for i in range(seg_count):
            d = pts[(i + 1) % n] - pts[i]
            length = d.length
            if length < 1e-6:
                seg_normals.append(Vector((0.0, 1.0)))
            else:
                t = d / length
                seg_normals.append(Vector((-t.y, t.x)))

        left_verts: list[bmesh.types.BMVert] = []
        right_verts: list[bmesh.types.BMVert] = []
        for i in range(n):
            if not closed and i == 0:
                offset = seg_normals[0] * half_w
            elif not closed and i == n - 1:
                offset = seg_normals[-1] * half_w
            else:
                n0 = seg_normals[(i - 1) % seg_count]
                n1 = seg_normals[i % seg_count]
                miter = n0 + n1
                mlen = miter.length
                if mlen < 1e-4:
                    offset = n1 * half_w
                else:
                    miter /= mlen
                    denom = miter.dot(n1)
                    if abs(denom) < 1e-3:
                        scale = miter_limit
                    else:
                        scale = max(-miter_limit, min(miter_limit, 1.0 / denom))
                    offset = miter * (half_w * scale)

            p_l = pts[i] + offset
            p_r = pts[i] - offset
            left_verts.append(bm.verts.new((p_l.x, p_l.y, z)))
            right_verts.append(bm.verts.new((p_r.x, p_r.y, z)))

        for i in range(seg_count):
            j = (i + 1) % n
            try:
                bm.faces.new((right_verts[i], right_verts[j], left_verts[j], left_verts[i]))
                created_faces += 1
            except ValueError:
                pass

    if created_faces == 0:
        bm.free()
        return None

    return _finalize_bmesh(bm, name=name, collection=collection, material=material)


def create_wall_with_windows(
    name: str,
    length: float,
    thickness: float,
    height: float,
    win_cols: int,
    win_rows: int,
    win_w: float,
    win_h: float,
    sill_h: float,
    floor_h: float | None = None,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation_z: float = 0.0,
    collection: bpy.types.Collection | None = None,
    wall_mat: bpy.types.Material | str | None = None,
    frame_mat: bpy.types.Material | str | None = None,
    glass_mat: bpy.types.Material | str | None = None,
) -> bpy.types.Object:
    """建立具真實凹陷窗洞、窗框與半反射玻璃之規整分段牆體（無布林破面）。

    區域座標：牆長沿 X 軸（-length/2 .. +length/2），厚度沿 Y 軸，底部 Z = 0。
    """
    bm = bmesh.new()
    # 材質槽：0=牆體, 1=窗框, 2=玻璃
    if win_cols <= 0 or win_rows <= 0:
        _add_box_to_bm(bm, (length, thickness, height), (0.0, 0.0, height * 0.5), mat_index=0)
    else:
        fh = floor_h if floor_h is not None else height / win_rows
        bay_w = length / win_cols
        w_w = min(win_w, bay_w * 0.85)
        w_h = min(win_h, fh - sill_h - 0.15)
        frame_t = min(0.08, w_w * 0.08, w_h * 0.08)
        recess = min(0.10, thickness * 0.35)

        for r in range(win_rows):
            z0 = r * fh
            z_sill = z0 + sill_h
            z_head = z_sill + w_h
            z1 = height if r == win_rows - 1 else (r + 1) * fh

            # 窗台下實牆帶
            if z_sill > z0 + 1e-3:
                _add_box_to_bm(bm, (length, thickness, z_sill - z0), (0.0, 0.0, (z0 + z_sill) * 0.5), 0)
            # 過梁上實牆帶
            if z1 > z_head + 1e-3:
                _add_box_to_bm(bm, (length, thickness, z1 - z_head), (0.0, 0.0, (z_head + z1) * 0.5), 0)

            # 窗間牆柱與窗框／玻璃
            mid_z = (z_sill + z_head) * 0.5
            for c in range(win_cols):
                x0 = -length * 0.5 + c * bay_w
                x1 = x0 + bay_w
                cx = (x0 + x1) * 0.5
                pier_w = (bay_w - w_w) * 0.5
                if pier_w > 1e-3:
                    _add_box_to_bm(bm, (pier_w, thickness, w_h), (x0 + pier_w * 0.5, 0.0, mid_z), 0)
                    _add_box_to_bm(bm, (pier_w, thickness, w_h), (x1 - pier_w * 0.5, 0.0, mid_z), 0)

                # 外框（四邊）
                fy = -thickness * 0.5 + recess + frame_t * 0.5
                _add_box_to_bm(bm, (w_w, frame_t * 1.4, frame_t), (cx, fy, z_sill + frame_t * 0.5), 1)
                _add_box_to_bm(bm, (w_w, frame_t * 1.4, frame_t), (cx, fy, z_head - frame_t * 0.5), 1)
                _add_box_to_bm(bm, (frame_t, frame_t * 1.4, w_h), (cx - w_w * 0.5 + frame_t * 0.5, fy, mid_z), 1)
                _add_box_to_bm(bm, (frame_t, frame_t * 1.4, w_h), (cx + w_w * 0.5 - frame_t * 0.5, fy, mid_z), 1)
                # 中梃
                _add_box_to_bm(bm, (frame_t * 0.7, frame_t * 1.1, w_h - 2 * frame_t), (cx, fy, mid_z), 1)

                # 玻璃面板
                _add_box_to_bm(
                    bm,
                    (max(0.05, w_w - 2 * frame_t), 0.03, max(0.05, w_h - 2 * frame_t)),
                    (cx, fy + frame_t * 0.15, mid_z),
                    2,
                )

    obj = _finalize_bmesh(
        bm,
        name=name,
        collection=collection,
        location=location,
        rotation_z=rotation_z,
    )
    mats = [
        get_material(wall_mat) if isinstance(wall_mat, str) else (wall_mat or get_material("wall_white_gray")),
        get_material(frame_mat) if isinstance(frame_mat, str) else (frame_mat or get_material("metal_dark_gray")),
        get_material(glass_mat) if isinstance(glass_mat, str) else (glass_mat or get_material("glass_semi_refl")),
    ]
    for m in mats:
        obj.data.materials.append(m)
    return obj


def create_parapet_roof(
    name: str,
    width: float,
    depth: float,
    z_base: float,
    parapet_h: float = 0.9,
    parapet_t: float = 0.25,
    slab_t: float = 0.22,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation_z: float = 0.0,
    collection: bpy.types.Collection | None = None,
    wall_mat: bpy.types.Material | str | None = None,
    roof_mat: bpy.types.Material | str | None = None,
) -> bpy.types.Object:
    """建立平頂屋面樓板＋四周女兒牆。"""
    bm = bmesh.new()
    # slot 0 = 屋面板, slot 1 = 女兒牆
    _add_box_to_bm(bm, (width, depth, slab_t), (0.0, 0.0, z_base + slab_t * 0.5), 0)
    pz = z_base + slab_t + parapet_h * 0.5
    inner_d = max(0.05, depth - 2.0 * parapet_t)
    _add_box_to_bm(bm, (width, parapet_t, parapet_h), (0.0, depth * 0.5 - parapet_t * 0.5, pz), 1)
    _add_box_to_bm(bm, (width, parapet_t, parapet_h), (0.0, -depth * 0.5 + parapet_t * 0.5, pz), 1)
    _add_box_to_bm(bm, (parapet_t, inner_d, parapet_h), (width * 0.5 - parapet_t * 0.5, 0.0, pz), 1)
    _add_box_to_bm(bm, (parapet_t, inner_d, parapet_h), (-width * 0.5 + parapet_t * 0.5, 0.0, pz), 1)

    obj = _finalize_bmesh(
        bm,
        name=name,
        collection=collection,
        location=location,
        rotation_z=rotation_z,
    )
    m_roof = get_material(roof_mat) if isinstance(roof_mat, str) else (roof_mat or get_material("road_campus"))
    m_wall = get_material(wall_mat) if isinstance(wall_mat, str) else (wall_mat or get_material("wall_white_gray"))
    obj.data.materials.append(m_roof)
    obj.data.materials.append(m_wall)
    return obj


def create_pitched_roof(
    name: str,
    width: float,
    depth: float,
    z_base: float,
    ridge_h: float,
    overhang: float = 0.5,
    style: str = "gable",
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation_z: float = 0.0,
    collection: bpy.types.Collection | None = None,
    roof_mat: bpy.types.Material | str | None = None,
) -> bpy.types.Object:
    """建立雙坡（gable）或四坡廡殿頂（hip）屋頂量體（屋脊沿較長邊）。"""
    bm = bmesh.new()
    hw = width * 0.5 + overhang
    hd = depth * 0.5 + overhang
    z0 = z_base
    z1 = z_base + ridge_h

    v0 = bm.verts.new((-hw, -hd, z0))
    v1 = bm.verts.new((hw, -hd, z0))
    v2 = bm.verts.new((hw, hd, z0))
    v3 = bm.verts.new((-hw, hd, z0))

    if style == "hip":
        if width >= depth:
            inset = min(hw * 0.85, hd)
            r0 = bm.verts.new((-hw + inset, 0.0, z1))
            r1 = bm.verts.new((hw - inset, 0.0, z1))
            bm.faces.new((v0, v1, r1, r0))
            bm.faces.new((v2, v3, r0, r1))
            bm.faces.new((v1, v2, r1))
            bm.faces.new((v3, v0, r0))
        else:
            inset = min(hd * 0.85, hw)
            r0 = bm.verts.new((0.0, -hd + inset, z1))
            r1 = bm.verts.new((0.0, hd - inset, z1))
            bm.faces.new((v1, v2, r1, r0))
            bm.faces.new((v3, v0, r0, r1))
            bm.faces.new((v0, v1, r0))
            bm.faces.new((v2, v3, r1))
    else:
        if width >= depth:
            r0 = bm.verts.new((-hw, 0.0, z1))
            r1 = bm.verts.new((hw, 0.0, z1))
            bm.faces.new((v0, v1, r1, r0))
            bm.faces.new((v2, v3, r0, r1))
            bm.faces.new((v1, v2, r1))
            bm.faces.new((v3, v0, r0))
        else:
            r0 = bm.verts.new((0.0, -hd, z1))
            r1 = bm.verts.new((0.0, hd, z1))
            bm.faces.new((v1, v2, r1, r0))
            bm.faces.new((v3, v0, r0, r1))
            bm.faces.new((v0, v1, r0))
            bm.faces.new((v2, v3, r1))

    bm.faces.new((v3, v2, v1, v0))
    return _finalize_bmesh(
        bm,
        name=name,
        collection=collection,
        material=roof_mat or "roof_red_tile",
        location=location,
        rotation_z=rotation_z,
    )
