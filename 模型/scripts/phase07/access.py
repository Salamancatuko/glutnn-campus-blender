"""D04 walkthrough correction, from the protected pre-inspection file.
Scope is confined to new rail components, pavement, and scale variation of new edge trees."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stage import *
from sport import tube
check('campus_phase07_optimized')
safe=M/'backups/phase07/05_before_access_review'
assert Path(B.filepath).parent==safe
assert sha(B.filepath)==read(safe/'checksums.json')['original'].lower()
# D04 revised opening is 9 m wide with centre x=-112.5. Keep both existing stone piers.
o=get('P07_Retaining_Stone')
def gap(k,c,dim,lo,hi,vs):return -115.02<c.x<-108.98 and abs(c.y+192.46)<.31
removed=components(o,gap)
assert removed>64
b=BuildingBM()
for x in [-115.,-109.]:
    b.box((.45,.51,2.26),(x,-192.46,-.824),'stone_base_gray')
    b.box((.49,.55,.078),(x,-192.46,.333),'concrete_plaza')
w=5.39
y0=-194.19;y1=-190.96;z0=-1.347;z1=.093
n=9;dy=(y1-y0)/n;dz=(z1-z0)/n
for i in range(n):
    y=y0+(i+.5)*dy;z=z0+(i+1)*dz
    b.box((w,dy+.005,1.2),(-112.,y,z-.60),'concrete_plaza')
    b.box((w,.042,.019),(-112.,y-dy*.5+.023,z+.001),'stone_ashlar_gray')
    for side in [-1,1]:
        x=-112.+side*(w*.5+.1)
        b.box((.213,dy+.005,1.49),(x,y,z-.59),'stone_base_gray')
        if i%3==0:tube(b,(x,y,z+.145),(x,y,z+.992),.032,'metal_dark_gray')
for side in [-1,1]:
    x=-112.+side*(w*.5+.1)
    tube(b,(x,y0,z0+1.06),(x,y1,z1+1.06),.037,'metal_stainless')
    tube(b,(x,y1,z1+.06),(x,y1,z1+1.06),.032,'metal_dark_gray')
finish(b,'P07_D04_Threshold')
g=collider([ter])
# Short, flush zebra crossing parallel to traffic on the crown of the access road.
v=[];t=[]
for i in range(6):
    x0=-113.8+i*.78
    for j in range(17):
        y=-190.46+j*.282
        for x in (x0,x0+.397):
            v.append((x,y,hit(g,x,y)+.064))
        if j:
            a=len(v)-4
            t.extend([(a,a+1,a+3),(a,a+3,a+2)])
surface('P07_D04_Crossing',v,t,'road_marking_white')
# Vary the edge mix of the new shelterbelt. The native hill forest is unchanged.
o=get('P07_Live_Shelterbelt');p=coords(o);x,y=p[:,:2].T
n=len(p);r=np.random.default_rng(70707)
swath=.55+.20*np.sin(.104*x+.04*y)+.16*np.cos(.13*y-.08*x)+r.uniform(-.2,.18,n)
a=o.data.attributes['P06Scale']
size=np.empty(n,dtype='f');a.data.foreach_get('value',size)
fac=np.where((x<-420)|(x>658),np.maximum(.81,swath),np.clip(swath,.31,1.02))
a.data.foreach_set('value',(size*fac).astype('f'));o.data.update()
checkpoint('campus_phase07_optimized',dict(entrance='D04',source_precheck=sha(B.filepath),removed_rail_vertices=removed,trees_varied=len(p)))
