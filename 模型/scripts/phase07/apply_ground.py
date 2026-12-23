"""P07/A: registered terrain, road deck, landings, existing lakes and seven base elevations."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stage import *
check('campus_phase0661_pond_fixed')
assert sha(B.filepath)==read(M/'backups/phase07/01_before_terrain/checksums.json')['original'].lower()
save(D/'source_assets.json',sign())
doc=read(D/'footprints_phase07.json')
anchors=read(D/'anchors.json')
for b in doc['buildings']:
    k=b['id'].split('_')[0]
    if k in anchors['changes']:
        o=get(b['id'])
        assert o.parent is None and abs(o.location.z+anchors['changes'][k]-b['base_z'])<.001
        o.location.z=b['base_z']
        o['P07_base_delta_m']=anchors['changes'][k]
        o['P07_base_z']=b['base_z']
C.view_layer.update()
d=np.load(D/'terrain.npz')
layers=read(D/'surface_lifts.json')
for k in [ter,*layers]:
    key={'P07_Entry_Terraces':'plaza_red_brick','P07_Xiuya_Walk':'concrete_plaza','P07_Footways':'concrete_plaza'}.get(k)
    road=k.startswith('Env_Road_') and 'Curbs' not in k
    o=surface(k,d[k],d[k+'__tri'],key,smooth=True)
    m=o.data
    if road:
        if 'RoadV' in m.attributes:
            m.attributes.remove(m.attributes['RoadV'])
        attr=m.attributes.new('RoadV','FLOAT','POINT')
        attr.data.foreach_set('value',d[k+'__RoadV'])
        m.update()
    if k!=ter:
        # Only generate the vertical faces around the thin pavement, never duplicate the whole TIN.
        mod=solid(o,.105 if road else .196)
        mod.use_rim=True;mod.use_rim_only=True
    log(k,len(m.vertices),len(m.polygons),m.materials[0].name)
# Prevent a low course crossing the approach at the top of the northern bend.
o=get('Env_Track_And_Pitch')
v=coords(o);idx=set()
for p in o.data.polygons:
    if o.data.materials[p.material_index].name=='MAT_Stone_BaseGray':
        idx.update(p.vertices[:])
idx=np.array(sorted(idx),dtype=int)
top=idx[v[idx,2]>3.16]
assert len(top)==296,len(top)
v[top,2]=3.26;update(o,v)
# Retain all original closed water shells. Only reshape the masonry, including its hidden toe.
for name,n,level in [('Env_Xiuya_Pond',32,10.24),('Env_Feimeng_Lake',68,-1.19)]:
    o=get(name);v=coords(o);v0=v.copy()
    a=v[n:5*n].reshape(-1,4,3)
    assert np.ptp(v[:n,2])<1.e-4 and max(abs(v[:n,2]-level))<1.e-3
    assert np.max(a[:,:2,2])<level
    a[:,:2,2]=level-.88
    a[:,2,2]=level+.534
    a[:,3,2]=level+.558
    update(o,v)
    used=set(i for f in o.data.polygons if o.data.materials[f.material_index].name=='MAT_Lake_Water' for i in f.vertices)
    assert np.array_equal(v[list(used)],v0[list(used)])
    log(name,'water vertices unchanged',len(used))
# The sculpture and both existing plazas remain the original mesh. Only the approach apron
# below the sculpture changes height, following a radial slope to clear the walkway.
o=get('Env_Huizhi_Garden')
v=coords(o);j=(v[:,1]<-60.)&(v[:,2]<3.6)
pts=v[j].copy()
r=np.hypot(pts[:,0]-250.5,pts[:,1]+83.)
assert r.min()>9.9 and r.max()<22.1
pts[:,2]=3.43+(r-10.)*.109+np.select([pts[:,2]<3.,pts[:,2]<3.3],[-.58,.132],default=.242)
v[j]=pts;update(o,v)
# Geometry and phasing metadata only. No camera, light, material or .hdr edits.
scene['P07_height_reference']='South gate = 0 m. Constrained DEM, estimated platform levels.'
scene['P07_grade_TIN_sha256']=sha(D/'terrain.npz')
checkpoint('campus_phase07_ground',dict(heights=anchors,terrain_vertices=len(d[ter]),terrain_triangles=len(d[ter+'__tri']),surface_lifts=layers))
