"""Build phase 9 once from the protected phase 8 scene. Save a detached
candidate only. No ongoing, earlier version or open interactive file is saved."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from paths9 import *
from kit8 import *
from stage import surface
from finish8 import split_fans
from stairs9 import buildstairs
from leafdim8 import fields
croad='P09 • Carriageways'
cwalk='P09 • Footways'
cmark='P09 • Paint and drainage'
def sheet(key,v,t,mkey,group,smooth=False):
    if get_obj:=B.objects.get(key):
        assert get_obj.data.users==1
        assert get_obj.data.materials[0]==mat(mkey)
        obj=surface(key,v,t,None,group,smooth)
    else:
        obj=fetch(key,group);obj.data.materials.append(mat(mkey))
        obj=surface(key,v,t,None,group,smooth)
    return obj
def solidpanel(key,v,t,mkey,group,drop,smooth=False,attr=None):
    o=fetch(key,group);m=o.data
    for mod in list(o.modifiers):
        assert mod.type=='SOLIDIFY'
        o.modifiers.remove(mod)
    if len(m.materials):assert len(m.materials)==1 and m.materials[0]==mat(mkey)
    else:m.materials.append(mat(mkey))
    # Distinct closed surfaces at vertex-only contacts. Keep the same top faces.
    original=v
    if attr is not None:
        vv,t=split_fans(np.column_stack([v,attr]),t)
        v=vv[:,:3];attr=vv[:,3].copy()
    else:v,t=split_fans(v,t)
    n=len(v);a=t.ravel();b=np.roll(t,-1,axis=1).ravel()
    e=np.stack([a,b],axis=1)
    edges,idx,num=np.unique(np.sort(e,1),axis=0,return_index=True,return_counts=True)
    assert num.max()==2,(key,num.max())
    u,w=e[idx[num==1]].T
    flanks=np.vstack([np.stack([u,u+n,w+n],1),np.stack([u,w+n,w],1)])
    bottom=v.copy();bottom[:,2]-=drop
    vv=np.vstack([v,bottom]);ii=np.vstack([t,t[:,::-1]+n,flanks])
    o=surface(key,vv,ii)
    o['P09_top_triangles']=len(t);o['P09_top_vertices']=n;o['P09_drop']=drop
    if smooth:
        sg=np.zeros(len(ii),bool);sg[:len(t)]=True
        m.polygons.foreach_set('use_smooth',sg)
    if attr is not None:
        if 'RoadV' in m.attributes:m.attributes.remove(m.attributes['RoadV'])
        h=m.attributes.new('RoadV','FLOAT','POINT')
        h.data.foreach_set('value',np.tile(attr,2).astype('f'))
    m.update()
    log('closed',key,len(v),len(t),len(v)-len(original))
    return o
def plant_update():
    before=np.load(PRE/'plant_fit.npz');after=np.load(TEMP9/'plants9.npz')
    for k in before:
        o=get(k);prior=before[k][:,:3];v=after[k]
        assert np.array_equal(coords(o),prior)
        if not np.array_equal(prior,v):update(o,v)
    for k,p in read(OUT/'landscape.json')['props'].items():
        o=get(k);mx=o.matrix_world.copy();mx.translation=V(p);o.matrix_world=mx
        if k.startswith('Lamp_'):get('Warm_'+k).location=mx@V((.64,0.,5.35))
def assemble(tag):
    protected();assert sha(B.filepath)==BASE9
    assert Path(B.filepath).resolve()==ORIG9.resolve()
    assets=read(TEMP9/'frozen.json');assert sign()==assets['assetset']
    assert not [o for o in B.objects if o.name.startswith('P09_')]
    src=np.load(TEMP9/'ground.npz');v,t=src['v'],src['t']
    assert np.array_equal(coords(get(ter))[:,:2],v[:len(coords(get(ter))),:2])
    g=surface(ter,v,t,None,smooth=True)
    log('TIN',len(g.data.vertices),len(g.data.polygons))
    p=np.load(TEMP9/'pave9.npz')
    patina=np.load(TEMP9/'asphalt9.npz')
    base_asphalt=np.load(Q/'terrain.npz')
    for name in ['Env_Road_Campus','Env_Road_MainAxis']:
        o=get(name);channel=o.data.attributes['RoadV'].data
        old=np.empty(len(channel),'f');channel.foreach_get('value',old)
        assert np.array_equal(old,base_asphalt[name+'__RoadV'])
        channel.foreach_set('value',patina[name]);o.data.update()
    from lip9 import execute
    save(OUT/'normals.json',execute(True))
    for k in p:
        if '__' in k:continue
        road=k.endswith('_Returns');curb=k.startswith('Env_') or k.endswith('_ApronJoint')
        key='road_campus' if road else 'sidewalk_curb' if curb else con
        solidpanel(k,p[k],p[k+'__tri'],key,croad if road or k.endswith('_ApronJoint') else cwalk,.116 if road else .202,not k.endswith('_ApronJoint'),patina[k] if road else None)
    d=np.load(TEMP9/'surfacing.npz')
    mk={'Env_Road_Crosswalks':'road_marking_white','P09_Paving_Inlays':'plaza_red_brick','P09_Stone_Joints':'sidewalk_curb',
        'P09_Entry_Arrows':'road_marking_white','P09_Light_Courts':con,'P09_Concrete_Seams':base,
        'P09_Drain_Frames':metal,'P09_Drain_Slots':'MAT_Mullion_Charcoal'}
    for k,v in mk.items():
        sheet(k,d[k],d[k+'__tri'],v,cmark if k!='P09_Light_Courts' else croad,k=='P09_Light_Courts')
    k=np.load(TEMP9/'verge.npz')
    sheet('P09_Verge_Curbs',k['v'],k['t'],'sidewalk_curb',cwalk)
    buildstairs(read(OUT/'pavements.json')['stair_data'])
    from stairs9 import corner_guard
    corner_guard()
    from gate9 import gate_state
    save(OUT/'west_gate.json',gate_state())
    plant_update()
    from treemode9 import attach
    attach()
    C.view_layer.update()
    assert sign()==assets['assetset'] and len(B.materials)==77
    assert not [m.name for m in B.materials if re.search(r'\.\d{3}$',m.name)]
    scene['campus_revision']=DEST9.stem
    scene['P09_source']=BASE9;scene['P09_alignment']=sha(OUT/'alignment.json')
    scene['P09_corner']=sha(OUT/'c14_level.json')
    scene['P09_note']='Original roads and building roots retained; pedestrian links and junction geometry proposed, not field surveyed.'
    stage=TEMP9/(tag+'.blend')
    assert stage.parent==TEMP9 and not stage.exists(),str(stage)
    C.preferences.filepaths.save_version=0
    result=bpy.ops.wm.save_as_mainfile(filepath=str(stage),compress=True,relative_remap=False,copy=True)
    assert 'FINISHED' in result and stage.stat().st_size>200000000
    receipt=dict(source=BASE9,sha256=sha(stage),time=stamp(),objects=len(B.objects),materials=len(B.materials),size=stage.stat().st_size,
        geometry={k:sha(TEMP9/k) for k in ['ground.npz','pave9.npz','verge.npz','surfacing.npz','plants9.npz','asphalt9.npz']})
    save(TEMP9/(tag+'_receipt.json'),receipt)
    log('candidate',tag,receipt['sha256'],receipt['size'])
if __name__=='__main__':assemble(args()[0])