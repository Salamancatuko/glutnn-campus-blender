"""Small exact-contact patch at finish margins. No rebuilding of primary assets."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stage import *
check('campus_phase07_optimized')
safe=M/'backups/phase07/07_before_surface_fit'
assert Path(B.filepath).parent==safe and sha(B.filepath)==read(safe/'checksums.json')['original'].lower()
info=read(D/'contacts.json')
assert info['peak_after']<0. and info['changed_locked']==0 and info['max_drop']<.75
old=collider([ter]);new=np.load(D/'terrain_delivery.npz')
for k in [ter,*read(D/'surface_lifts.json')]:
    v=coords(get(k))
    if not np.array_equal(v,new[k]):
        assert not k.startswith('Env_Road_')
        update(get(k),new[k])
        log('fit',k,int(np.sum(v[:,2]!=new[k][:,2])))
ground=collider([ter])
def diff(x,y):return hit(ground,x,y,-800.)-hit(old,x,y,-800.)
moved=Counter()
for o in list(B.objects):
    if o.name.startswith(('GN_','P07_Live_','P07_Connections','P07_Bays')):
        v=coords(o);n=0
        for p in v:
            x,y=p[:2]
            if -360<x<220 and -195<y<355:
                z=diff(x,y)
                if abs(z)>.00002:p[2]+=z;n+=1
        if n:update(o,v);moved[o.name]=n
    elif o.name.startswith(('Tree_','HillTree_','Palm_','Lamp_','Bench_','Shrub_','flag_','shed_','board_','bins_')):
        dz=diff(o.location.x,o.location.y)
        if abs(dz)>.00002:
            o.location.z+=dz;moved['props']+=1
            if o.name.startswith('Lamp_'):get('Warm_'+o.name).location.z+=dz
# Continuous buried perimeter at each slab. Faces stop 9 cm below the pavement.
b=BuildingBM()
for x,y,w,d,a,h in [(-252.13,49.83,32.1,60.,-.62,8.65),(-213.4,55.3,32.7,60.,-1.3,9.20),
    (-232.3,117.95,60.,57.4,.9,11.45),(17.872,209.693,68.25,34.65,37.68736,22.27),(63.392,288.423,56.46,67.19,-8.88973,25.79)]:
    with b.wing(x,y,a,h):
        for sg in (-1.,1.):
            b.box((w-.035,.19,1.38),(0,sg*(d/2-.11),-.74),'stone_base_gray')
            b.box((.19,d-.395,1.38),(sg*(w/2-.11),0,-.74),'stone_base_gray')
finish(b,'P07_Court_Footings')
# The concrete apron is a surface. Keep its underlying edge supported where the TIN falls away.
b=BuildingBM()
p=coords(get('Env_Track_And_Pitch'))
p=p[np.abs(p[:,2]-3.125)<.0001]
assert len(p)>=48
for a,c in zip(p,np.roll(p,-1,axis=0)):
    v=c-a;length=math.hypot(v[0],v[1]);assert 0<length<101
    center=.5*(a+c)
    b.box((length+.029,.095,1.25),(center[0],center[1],2.489),'stone_base_gray',math.degrees(math.atan2(v[1],v[0])))
finish(b,'P07_Track_Footing')
scene['P07_grade_TIN_sha256']=sha(D/'terrain_delivery.npz')
log('adjusted contacts',moved)
checkpoint('campus_phase07_optimized',dict(source_digest=sha(B.filepath),surface_fit=info,reseated=moved))
