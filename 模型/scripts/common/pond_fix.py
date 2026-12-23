"""Contain MAT_Lake_Water on the small pond, preserving its original shoreline."""
import bpy
import bmesh
from mathutils import Vector

def water_stats(bm, index):
    faces = [f for f in bm.faces if f.material_index == index]
    edges = {e for f in faces for e in f.edges}
    verts = {v for f in faces for v in f.verts}
    return dict(vertices=len(verts), edges=len(edges), faces=len(faces),
                open_edges=sum(not e.is_manifold for e in edges),
                winding_errors=sum(e.is_manifold and not e.is_contiguous for e in edges),
                up=sum(f.normal.z > .999 for f in faces),
                down=sum(f.normal.z < -.999 for f in faces),
                min_z=min(v.co.z for v in verts), max_z=max(v.co.z for v in verts))

def close_pond():
    """Seal the pond independently of the bank. Safe to run again on a patched scene."""
    pond = bpy.data.objects['Env_Xiuya_Pond']
    mesh = pond.data
    idx = mesh.materials.find('MAT_Lake_Water')
    assert idx >= 0 and mesh.users == 1 and pond.mode == 'OBJECT'
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        bm.normal_update()
        old = water_stats(bm, idx)
        if not old['open_edges']:
            assert not old['winding_errors'] and old['up'] and old['down']
            return dict(before=old, after=old, changed=False)
        top = [f for f in bm.faces if f.material_index == idx]
        points = {v for f in top for v in f.verts}
        assert old['up'] == len(top) and old['max_z']-old['min_z'] < .0001
        assert all(f.material_index == idx for v in points for f in v.link_faces)
        rim = [(l.vert, l.link_loop_next.vert) for f in top for l in f.loops if l.edge.is_boundary]
        assert len(rim) == old['open_edges'] == len({v for v,w in rim})
        # The existing basin reaches 1.25 m below water. Bury the cap another 25 cm.
        bottom = {v: bm.verts.new(v.co - Vector((0,0,1.50))) for v in sorted(points,key=lambda p:p.index)}
        for f in top:
            bm.faces.new(tuple(bottom[v] for v in reversed(list(f.verts)))).material_index = idx
        for v,w in rim:
            bm.faces.new((w,v,bottom[v],bottom[w])).material_index = idx
        bm.normal_update()
        new = water_stats(bm, idx)
        assert not new['open_edges'] and not new['winding_errors']
        assert new['up'] == new['down'] == old['up']
        assert new['vertices'] - new['edges'] + new['faces'] == 2
        bm.to_mesh(mesh)
        mesh.update()
        return dict(before=old, after=new, changed=True)
    finally:
        bm.free()
