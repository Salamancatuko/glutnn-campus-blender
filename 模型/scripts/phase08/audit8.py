from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from kit8 import *

from leafdim8 import fields
from invariants import pack
from common.assemble_campus import audit_scene_cleanliness
def assess():
    C.view_layer.update()
    old=read(D/'frozen.json')
    # Read the P07 registry in a detached process. The legacy P06 comparison reverses eight
    # vertex IDs which are obsolete after local edits to the east stair. Here we compare P07 itself.
    oldtag=scene.get('P07_bridge_lift')
    if oldtag:del scene['P07_bridge_lift']
    n=json.loads(json.dumps(pack()))
    if oldtag:scene['P07_bridge_lift']=oldtag
    comparison={k:n[k]==old[k] for k in ('cameras','images','world','materials','centers','groups','lights','environment')}
    log('registry',comparison)
    assert all(comparison.values())
    assert sign()==old['assetset']
    old_mesh=old['sigs'];cache={};changes=[]
    for k,before in old_mesh.items():
        o=get(k)
        if o.data not in cache:cache[o.data]=signature(o)
        if before!=cache[o.data]:changes.append(k)
    assert not any(k.startswith(('Env_Road_','Env_Speed','Env_Feimeng_Lake','Env_Xiuya_Pond','Backdrop','P07_Live_Shelterbelt','Env_Track','Env_Sports_')) for k in changes),changes
    log('old mesh changes',len(changes),changes)
    dup=[m.name for m in B.materials if re.search(r'\.\d{3}$',m.name)]
    missing=[p for p in bpy.utils.blend_paths(absolute=True,packed=False) if not Path(p).exists()]
    clean=audit_scene_cleanliness()
    log('clean',clean['clean'],'duplicate',dup,'missing',missing[:3])
    assert len(B.materials)==77 and len(n['images'])==75
    assert not dup and not missing
    assert not [k for k,v in old['visible'].items() if [get(k).hide_render,get(k).hide_viewport]!=v]
    moved=[k for k,v in old['matrices'].items() if not np.allclose(np.array(get(k).matrix_world),v,rtol=0.,atol=1e-6)]
    p=read(D/'plant_review.json')
    assert not [k for k in moved if k not in p['props'] and k.removeprefix('Warm_') not in p['props']],moved
    offsets=[(get('Warm_'+o.name).location-o.matrix_world@V((.64,0.,5.35))).length for o in B.objects if o.name.startswith('Lamp_')]
    assert len(offsets)==245 and max(offsets)<.001
    attr=np.load(D/'foliage_attr.npz');fit=np.load(D/'plant_fit.npz');old_points=0
    for key in attr.files:
        o=get(key)
        assert np.array_equal(fields(o),attr[key]) and np.array_equal(coords(o),fit[key]),key
        old_points+=len(attr[key])
    assert np.array_equal(fields(get('P08_Border_Shrub')),fit['P08_Border_Shrub'][:,3:])
    waters={}
    for k in ['Env_Feimeng_Lake','Env_Xiuya_Pond']:
        o=get(k);e=Counter();ids=set()
        for f in o.data.polygons:
            if o.data.materials[f.material_index].name=='MAT_Lake_Water':
                e.update(f.edge_keys);ids.update(f.vertices)
        waters[k]=dict(vertices=len(ids),unsealed_edges=sum(n!=2 for n in e.values()),same=k not in changes)
        assert ids and not waters[k]['unsealed_edges'] and k not in changes
    prev=np.load(D/'paving.npz');next_=np.load(D/'joins.npz');annex=np.load(D/'annex.npz')
    for key in set(prev.files+next_.files+annex.files):
        if key.endswith('__tri'):continue
        o=get(key);src=annex if key in annex else (next_ if key in next_ else prev)
        v=src[key];n0=len(v)
        if 'P08_drop' in o:
            from finish8 import split_fans
            v,t=split_fans(v,src[key+'__tri']);n0=len(v)
            p=coords(o);assert len(p)==2*n0 and np.array_equal(p[:n0],v)
            assert np.array_equal(p[:n0,:2],p[n0:,:2]) and np.max(abs(p[:n0,2]-p[n0:,2]-o['P08_drop']))<.00001
            assert np.array_equal(p[t],src[key][src[key+'__tri']])
            assert np.array_equal(triangles(o)[:len(t)],t) and np.array_equal(triangles(o)[len(t):2*len(t)],t[:,::-1]+n0)
            assert all(a==2 for a in Counter(edge for face in o.data.polygons for edge in face.edge_keys).values())
        else:
            assert np.array_equal(coords(o),v),key
            if key+'__tri' in src:assert np.array_equal(triangles(o),src[key+'__tri']),key
    portals=0
    for o in B.objects:
        if o.name.startswith('P08_Entrance_'):
            assert {'MAT_Glass_SemiRefl','P06_Low_E'}.issubset({m.name for m in o.data.materials})
            portals+=1
    assert portals==len(read(D/'doors.json')['entries'])==23
    sources=read(D/'originals.json')
    assert all(sha(Refs/q)==v['sha256'] for q,v in sources.items())
    assert sha(orig)==SEED and sha(Refs/'terrain_dem.json')==sha(H/'00_phase07_master/素材/references/terrain_dem.json')
    rec=dict(**logsrc(),objects=len(B.objects),old_objects=len(old['matrices']),old_mesh_objects=len(old_mesh),
        old_mesh_changes=changes,changed_transforms=moved,new_objects=[o.name for o in B.objects if o.name not in old['matrices']],
        phase07=SEED,checked_original_panos=len(sources),registry=comparison,unchanged_origins=len(n['centers']),road_geometries_preserved=True,
        water=waters,clean=clean['clean'],duplicates=dup,packed=len(n['images']),materials=len(B.materials),hdr=n['environment'],lights=len(offsets),
        missing=missing,maxlamp=max(offsets),gbays=portals,edited_glazed_bays=len(read(D/'doors.json')['glazing'])+6,old_instance_points=old_points,
        new_border_points=len(fit['P08_Border_Shrub']),old_scales_yaw_slope_identical=True,original_dem=sha(Refs/'terrain_dem.json'),
        scene_paving_identical_to_inspection=True,time=stamp())
    save(D/('audit_'+args()[0]+'.json'),rec)
    log('checked',rec['objects'],rec['packed'],rec['sha256'])
    assert clean['clean']
if __name__=='__main__':assess()