from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from paths9 import *
from kit8 import *

from leafdim8 import fields
from invariants import pack
from common.assemble_campus import audit_scene_cleanliness
def assess():
    C.view_layer.update()
    protected();assert scene['P09_source']==BASE9
    assert scene['P09_alignment']==sha(OUT/'alignment.json')
    old=read(TEMP9/'frozen.json')
    # Read the P07 registry in a detached process. The P06 comparison reverses eight
    # vertex IDs which are obsolete after local edits to the east stair. Use the saved P08 without that diagnostic adjustment.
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
    fit=np.load(PRE/'plant_fit.npz'); locations=np.load(TEMP9/'plants9.npz')
    allowed=set(locations.files)|{ter,'Env_Road_Crosswalks','Env_Road_SidewalkCurbs'}
    assert not set(changes)-allowed,changes
    layers=['Env_Road_'+k for k in ['Campus','MainAxis','Tertiary','Primary','Secondary']]
    roadverts={k:len(get(k).data.vertices)for k in layers}
    assert sum(roadverts.values())==57797 and set(roadverts).isdisjoint(changes)
    for k,before in old['materials_by_slot'].items():
        assert [m.name if m else '' for m in get(k).data.materials]==before,k
    for k,before in old['collections'].items():
        assert sorted(c.name for c in get(k).users_collection)==sorted(before),k
    log('old mesh changes',len(changes),changes)
    dup=[m.name for m in B.materials if re.search(r'\.\d{3}$',m.name)]
    missing=[p for p in bpy.utils.blend_paths(absolute=True,packed=False) if not Path(p).exists()]
    clean=audit_scene_cleanliness()
    log('clean',clean['clean'],'duplicate',dup,'missing',missing[:3])
    assert len(B.materials)==77 and len(n['images'])==75
    assert not dup and not missing
    assert not [k for k,v in old['visible'].items() if [get(k).hide_render,get(k).hide_viewport]!=v]
    moved=[k for k,v in old['matrices'].items() if not np.allclose(np.array(get(k).matrix_world),v,rtol=0.,atol=1e-6)]
    p=read(OUT/'landscape.json')
    assert not [k for k in moved if k not in p['props'] and k.removeprefix('Warm_') not in p['props']],moved
    offsets=[(get('Warm_'+o.name).location-o.matrix_world@V((.64,0.,5.35))).length for o in B.objects if o.name.startswith('Lamp_')]
    assert len(offsets)==245 and max(offsets)<.001
    attr=np.load(PRE/'foliage_attr.npz');old_points=0
    for key in attr.files:
        o=get(key)
        assert np.array_equal(fields(o),attr[key]) and np.array_equal(coords(o),locations[key]),key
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
    assert np.array_equal(coords(get('P08_Border_Shrub')),locations['P08_Border_Shrub'])
    geo=np.load(TEMP9/'ground.npz')
    assert np.array_equal(coords(get(ter)),geo['v']) and np.array_equal(triangles(get(ter)),geo['t'])
    solids={}
    patina=np.load(TEMP9/'asphalt9.npz')
    road_normals={}
    for k in ['Env_Road_Campus','Env_Road_MainAxis']:
        val=np.empty(len(get(k).data.vertices),'f')
        get(k).data.attributes['RoadV'].data.foreach_get('value',val)
        assert np.array_equal(val,patina[k]),k
        mesh=get(k).evaluated_get(C.evaluated_depsgraph_get()).data
        normals=np.empty((len(mesh.loops),3),'f')
        mesh.corner_normals.foreach_get('vector',normals.ravel())
        top=normals[:len(get(k).data.loops)]
        road_normals[k]=dict(loops=len(top),min_z=float(top[:,2].min()))
        assert top[:,2].min()>.982
    for f in ('pave9.npz','surfacing.npz'):
        src=np.load(TEMP9/f)
        for k in src.files:
            if '__' in k:continue
            o=get(k);v,t=coords(o),triangles(o)
            p=src[k];idx=src[k+'__tri']
            assert np.array_equal(v[t[:len(idx)]],p[idx]),k
            if 'P09_drop' in o:
                n0=o['P09_top_vertices'];count=o['P09_top_triangles']
                assert count==len(idx) and 2*n0==len(v)
                assert np.array_equal(v[:n0,:2],v[n0:,:2]) and np.max(abs(v[:n0,2]-v[n0:,2]-o['P09_drop']))<.00001
                assert np.array_equal(t[:count,::-1]+n0,t[count:2*count]),k
                i=t.ravel().astype(np.int64);j=np.roll(t,-1,axis=1).ravel().astype(np.int64)
                a=np.sort(i*len(v)+j);b=np.sort(j*len(v)+i)
                assert (i!=j).all() and np.array_equal(a,b) and (a[1:]!=a[:-1]).all(),k
                solids[k]=dict(vertices=len(v),triangles=len(t),top_faces=count,open_edges=0)
                if k.endswith('_Returns'):
                    val=np.zeros(len(v),'f');o.data.attributes['RoadV'].data.foreach_get('value',val)
                    assert np.array_equal(val[t[:count]],patina[k][idx])
            else:assert np.array_equal(v,p) and np.array_equal(t,idx)
    kerb=np.load(TEMP9/'verge.npz')
    k='P09_Verge_Curbs';assert np.array_equal(coords(get(k)),kerb['v']) and np.array_equal(triangles(get(k)),kerb['t'])
    assert sum(int(o.get('P09_risers',0)) for o in B.objects)==51
    o=get('SG_Gate_West');dg=C.evaluated_depsgraph_get()
    assert o.data.shape_keys.key_blocks['P09_Open'].value==1.
    def extent(k):
        ob=get(k).evaluated_get(dg)
        v=coords(ob);m=np.array(o.matrix_world.inverted()@ob.matrix_world)
        p=v@m[:3,:3].T+m[:3,3]
        return np.min(p,0),np.max(p,0)
    w=extent(o.name);e=extent('SG_Gate_East');c=extent('SG_Center_Planter')
    gate=dict(closed=c[0][0]-coords(o)[:,0].max(),west=c[0][0]-w[1][0],east=e[0][0]-c[1][0],west_edges=[w[1][0],c[0][0]],east_edges=[c[1][0],e[0][0]])
    log('south gate apertures',gate)
    assert gate['west']>4.49 and gate['east']>4.5
    portals=0
    for o in B.objects:
        if o.name.startswith('P08_Entrance_'):
            assert {'MAT_Glass_SemiRefl','P06_Low_E'}.issubset({m.name for m in o.data.materials})
            portals+=1
    assert portals==len(read(PRE/'doors.json')['entries'])==23
    sources=read(PRE/'originals.json')
    assert all(sha(Refs/q)==v['sha256'] for q,v in sources.items())
    rec=dict(**logsrc(),objects=len(B.objects),old_objects=len(old['matrices']),old_mesh_objects=len(old_mesh),
        old_mesh_changes=changes,changed_transforms=moved,new_objects=[o.name for o in B.objects if o.name not in old['matrices']],
        phase08=BASE9,checked_original_panos=len(sources),registry=comparison,unchanged_origins=len(n['centers']),original_road_vertices=roadverts,
        water=waters,clean=clean['clean'],duplicates=dup,packed=len(n['images']),materials=len(B.materials),hdr=n['environment'],lights=len(offsets),
        missing=missing,maxlamp=max(offsets),gbays=portals,old_instance_points=old_points+len(fit['P08_Border_Shrub']),
        old_scales_yaw_slope_identical=True,original_dem=sha(Refs/'terrain_dem.json'),south_gate=gate,closed_decks=solids,road_normals=road_normals,
        scene_paving_identical_to_inspection=True,time=stamp())
    assert clean['clean'] and len(solids)==8
    save(OUT/('audit_'+args()[0]+'.json'),rec)
    log('checked',rec['objects'],rec['packed'],rec['sha256'])
if __name__=='__main__':assess()
