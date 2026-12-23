"""Compare real Blender data, not exported proxy meshes. Check a restored file without saving it."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stage import *
from common.assemble_campus import audit_scene_cleanliness
from functools import lru_cache
s=scene
def matrix(o):return [round(float(x),6) for row in o.matrix_world for x in row]
def hashed(a):return hashlib.sha256(a).hexdigest()
@lru_cache(None)
def digest(m,reverse_cap=False,ring=''):
    pts=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',pts)
    if ring:
        delta=np.load(D/'perimeter_edits.npz')[ring]
        ids=delta[:,0].astype('i')
        z=pts.reshape(-1,3)[:,2]
        assert np.array_equal(z[ids],delta[:,2]) and ids.max()<5*876
        z[ids]=delta[:,1]
    if reverse_cap:
        q=read(D/'bridge_delta.json')
        assert q['object']=='B02a_Library' and q['lift']==s['P07_bridge_lift']==.055
        ids=q['indices']
        assert ids==[30402,30403,30404,30405,31570,31571,31572,31573]
        z=pts.reshape(-1,3)[:,2]
        assert np.array_equal(z[ids],np.array(q['new_z'],dtype='f'))
        assert np.allclose(z[ids]-np.array(q['old_z']),.055,atol=.000001)
        z[ids]=q['old_z'] # reverse only the measured eight offsets in a detached float copy
    idx=np.empty(len(m.loops),'i');m.loops.foreach_get('vertex_index',idx)
    ids=np.empty(len(m.polygons),'i');m.polygons.foreach_get('material_index',ids)
    return [hashed(pts.tobytes()+idx.tobytes()+ids.tobytes()),[q.name for q in m.materials if q]]
def graph(tree):
    return {n.name:[n.bl_idname,getattr(getattr(n,'image',None),'name',''),
            [(p.name,repr(p.default_value) if not hasattr(p.default_value,'__len__') else str(list(p.default_value))) for p in n.inputs if hasattr(p,'default_value') and not p.is_linked and p.type in ('VALUE','VECTOR','RGBA','BOOLEAN','INT')]] for n in tree.nodes}
def pack():
    roots=read(D/'footprints_phase07.json')['buildings']
    centers={}
    for b in roots:
        k=b['id'].split('_')[0]
        o=get(b['id']+('_Root' if k=='B01' else ''))
        centers[k]=matrix(o)
    keep={}
    for o in B.objects:
        if o.type=='MESH' and not o.name.startswith(('P07_','GN_','Env_','P06_Pavers_')) and o.name!=ter:
            keep[o.name]=digest(o.data, bool(o.name=='B02a_Library' and s.get('P07_bridge_lift')),o.name if s.get('P07_perimeter') and o.name.startswith('Backdrop |') else '')
    return dict(cameras={o.name:matrix(o)+[o.data.lens,o.data.sensor_width] for o in B.objects if o.type=='CAMERA'},
        materials={m.name:graph(m.node_tree) if m.node_tree else [] for m in B.materials},
        images={i.name:hashed(i.packed_file.data) for i in B.images if i.packed_file},
        world=graph(s.world.node_tree),meshes=keep,centers=centers,
        environment=[n.image.name for n in s.world.node_tree.nodes if n.type=='TEX_ENVIRONMENT' and n.image],
        groups=sorted(t.name for t in B.node_groups),
        lights={l.name:[l.type,l.energy,list(l.color)] for l in B.lights})
def main():
    tag=sys.argv[-1]
    C.view_layer.update()
    d=json.loads(json.dumps(pack()))
    if tag=='seed':
        save(D/'asset_fingerprints.json',d);log('captured',len(d['meshes']),len(d['materials']));return
    src=read(D/'asset_fingerprints.json')
    assert len(src['centers'])==31
    eq={k:src[k]==d[k] for k in d if k!='centers'}
    for k,same in eq.items():
        if not same:log('mismatch',k,[key for key in src[k] if src[k][key]!=d[k].get(key)][:8] if isinstance(src[k],dict) else '')
    elev=read(D/'anchors.json')['changes']
    for k,val in d['centers'].items():
        v=src['centers'][k].copy();v[11]+=elev.get(k,0.)
        assert np.allclose(v,val,atol=.00005),k
    missing=[p for p in bpy.utils.blend_paths(absolute=True,packed=False) if not Path(p).exists()]
    dup=[m.name for m in B.materials if re.search(r'\.\d{3}$',m.name)]
    clean=audit_scene_cleanliness()
    log('assets',eq,'missing',len(missing),'duplicates',len(dup),'clean',clean['clean'])
    old=np.load(D/'baseline.npz')
    water={}
    for n in ['Env_Feimeng_Lake','Env_Xiuya_Pond']:
        o=get(n);m=o.data
        edges=Counter();indices=set()
        for f in m.polygons:
            if m.materials[f.material_index].name=='MAT_Lake_Water':
                edges.update(f.edge_keys);indices.update(f.vertices)
        shell=coords(o)[list(indices)]
        assert len(indices) and np.array_equal(shell,old[n][list(indices)])
        water[n]=dict(open_edges=sum(i!=2 for i in edges.values()),kept_vertices=len(indices))
        assert water[n]['open_edges']==0,water
    name='terrain_delivery.npz' if (D/'terrain_delivery.npz').is_file() and s.get('P07_grade_TIN_sha256')==sha(D/'terrain_delivery.npz') else 'terrain.npz'
    terrain=np.load(D/name)
    assert s.get('P07_grade_TIN_sha256')==sha(D/name)
    road=[]
    for n in [ter,*read(D/'surface_lifts.json')]:
        o=get(n);pts=coords(o)
        assert np.array_equal(pts,terrain[n]),n
        if n.startswith('Env_Road_') and n!='Env_Road_SidewalkCurbs':
            assert len(o.data.attributes['RoadV'].data)==len(pts)
            road.append(n)
    offsets=[]
    for o in B.objects:
        if o.name.startswith('Lamp_'):
            warm=get('Warm_'+o.name)
            offsets.append((warm.location-o.matrix_world@V((.64,0.,5.35))).length)
    assert len(offsets)==245 and max(offsets)<.001
    record=dict(file=Path(B.filepath).name,sha256=sha(B.filepath),protected_meshes=len(d['meshes']),building_roots=len(d['centers']),vertical_changes=elev,objects=len(B.objects),cameras=list(d['cameras']),material_count=len(d['materials']),packed_images=len(d['images']),hdr=d['environment'],missing=missing,duplicate_materials=dup,asset_equivalence=eq,water=water,terrain=read(D/'terrain_metrics.json'),roadV=road,lights=len(offsets),max_lamp_error=max(offsets),clean=clean['clean'])
    if s.get('P07_bridge_lift'):
        record['verified_mesh_edits']=read(D/'bridge_delta.json')
    if s.get('P07_perimeter'):
        from perimeter import geometry
        a,b,e=geometry()
        assert len(e)==876 and np.array_equal(a,b)
        q=read(D/'perimeter_patch.json')
        assert q['final_gap_max_m']==0 and q['paired_edges']==876
        assert s['P07_perimeter']==sha(D/'perimeter_edits.npz')==q['delta_sha256']
        for key,edit in np.load(D/'perimeter_edits.npz').items():
            assert np.array_equal(coords(get(key))[edit[:,0].astype(int),2],edit[:,2])
        record['verified_perimeter']=q
    save(D/('readback_'+tag+'.json'),record)
    log('readback',tag,record['sha256'],len(B.objects),len(d['images']),water)
    assert all(eq.values()) and not missing and not dup and clean['clean']
    assert len(d['materials'])==77 and len(d['images'])==75 and sign()==read(D/'source_assets.json')
if __name__=='__main__':main()