"""Blender-only helpers. Never write to the seed scene or alter an existing material."""
from pathlib import Path
from collections import Counter
import sys,math,json,re,os,bpy,bmesh,hashlib
import numpy as np
from mathutils import Vector as V,Matrix
from mathutils.bvhtree import BVHTree
S=Path(__file__).resolve().parent
sys.path[:0]=[str(S),str(S.parent)]
from common.building_kit import BuildingBM
from buildings.errata_720yun import getmat,components
R=S.parents[2];M=R/'模型';D=M/'renders/phase07'
B=bpy.data;C=bpy.context;scene=C.scene
ter='Campus_Terrain_Graded'
def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def save(p,data):Path(p).write_text(json.dumps(data,ensure_ascii=False,indent=2,default=lambda a:a.tolist()),encoding='utf-8')
def log(*s):print('P07',*s,flush=True)
def sha(p):return hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
def check(name):
    assert Path(B.filepath).stem==name,(B.filepath,name)
def get(n):return B.objects[n]
def cole(n='Env_Ground'):
    if B.collections.get(n):return B.collections[n]
    c=B.collections.new(n);scene.collection.children.link(c)
    return c
def fetch(name,collection='Env_Ground'):
    o=B.objects.get(name)
    if not o:
        m=B.meshes.new(name);o=B.objects.new(name,m);cole(collection).objects.link(o)
    assert o.type=='MESH' and o.data.users==1
    return o
def coords(o):
    v=np.empty(3*len(o.data.vertices),np.float32)
    o.data.vertices.foreach_get('co',v);return v.reshape(-1,3)
def update(o,v):
    assert np.isfinite(v).all()
    o.data.vertices.foreach_set('co',np.ascontiguousarray(v,dtype=np.float32).ravel());o.data.update()
def surface(name,verts,faces,key=None,collection='Env_Ground',smooth=False,indices=None):
    o=fetch(name,collection);m=o.data
    assert np.allclose(np.array(o.matrix_world),np.eye(4)) or not np.array(o.matrix_world).any()
    m.clear_geometry()
    v=np.ascontiguousarray(verts,np.float32);t=np.ascontiguousarray(faces,np.int32)
    assert np.isfinite(v).all() and len(t) and t.max()<len(v) and t.min()>=0
    if key:
        m.materials.clear()
        if isinstance(key,str):key=[key]
        for k in key:m.materials.append(getmat(k))
    m.vertices.add(len(v));m.vertices.foreach_set('co',v.ravel())
    m.loops.add(t.size);m.loops.foreach_set('vertex_index',t.ravel())
    m.polygons.add(len(t));m.polygons.foreach_set('loop_start',np.arange(len(t),dtype='i')*t.shape[1])
    if smooth:m.polygons.foreach_set('use_smooth',np.ones(len(t),dtype=bool))
    if indices is not None:m.polygons.foreach_set('material_index',np.asarray(indices,np.int32))
    m.update(calc_edges=True)
    assert len(m.materials)>0 and not m.validate(verbose=False,clean_customdata=False),name
    return o
def solid(o,h):
    mod=next((m for m in o.modifiers if m.type=='SOLIDIFY'),None)
    if not mod:mod=o.modifiers.new('P07 supporting lip','SOLIDIFY')
    mod.thickness=h;mod.offset=-1
    return mod
def finish(bb,name,collection='Env_Ground'):
    o=fetch(name,collection);m=o.data;assert len(bb.bm.faces)>0
    m.materials.clear()
    for k in bb.mat_keys:m.materials.append(getmat(k))
    bmesh.ops.recalc_face_normals(bb.bm,faces=list(bb.bm.faces))
    bb.bm.to_mesh(m);bb.bm.free();m.update()
    assert not m.validate(verbose=False,clean_customdata=False),name
    log(name,len(m.vertices),len(m.polygons))
    return o
def collider(names):
    vv=[];tt=[]
    for n in names:
        o=get(n);m=o.data
        j=len(vv)
        assert np.allclose(np.array(o.matrix_world),np.eye(4))
        vv.extend(coords(o).tolist());tt.extend([tuple(j+i for i in f.vertices) for f in m.polygons])
    return BVHTree.FromPolygons(vv,tt,all_triangles=False)
def hit(tree,x,y,default=None):
    q=tree.ray_cast((x,y,220.),(0.,0.,-1.),500.)[0]
    if q is None:
        if default is None: raise ValueError((x,y))
        return default
    return float(q.z)
def sign():
    return dict(materials=sorted(m.name for m in B.materials),
        textures=sorted([im.name,im.size[0],im.size[1],len(im.packed_files)] for im in B.images if im.packed_file),
        lights=sorted(l.name for l in B.lights),world=scene.world.name,
        cameras=sorted(o.name for o in B.objects if o.type=='CAMERA'),
        trees=sorted(t.name for t in B.node_groups))
def checkpoint(stem,meta):
    C.view_layer.update()
    base=read(D/'source_assets.json')
    assert base==sign(),[k for k in base if base[k]!=sign()[k]]
    assert not [m.name for m in B.materials if re.search(r'\.\d{3}$',m.name)]
    scene['campus_revision']=stem
    path=M/(stem+'.blend')
    assert path.stem.startswith('campus_phase07_') and Path(B.filepath)!=path
    log('commit',stem,len(B.objects),len(B.materials),len(base['textures']))
    tmp=path.with_name(path.stem+'_writing.blend')
    assert not tmp.exists()
    C.preferences.filepaths.save_version=0
    r=bpy.ops.wm.save_as_mainfile(filepath=str(tmp),compress=True,relative_remap=False,copy=True)
    assert 'FINISHED' in r and tmp.stat().st_size>200_000_000
    os.replace(tmp,path)
    save(D/(stem+'.json'),dict(source=Path(B.filepath).name,filename=path.name,sha256=sha(path),size=path.stat().st_size,objects=len(B.objects),materials=len(B.materials),**meta))
    log('sha',sha(path))
