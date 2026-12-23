"""Restore contact and relink the P06 leaf meshes in a new, independent checkpoint."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stage import *
from sport import tube
check('campus_phase07_civil')
assert sha(B.filepath)==read(M/'backups/phase07/03_before_landscape/checksums.json')['original'].lower()
assert sha(D/'terrain.npz')==scene['P07_grade_TIN_sha256']
d=np.load(D/'details.npz')
for name,key in [('P07_Bays','road_asphalt'),('P07_Connections','concrete_plaza')]:
    o=surface(name,d[name],d[name+'__tri'],key,smooth=True)
    solid(o,.12).use_rim_only=True
    if name.endswith('Bays'):
        attr=o.data.attributes.new('RoadV','FLOAT','POINT')
        attr.data.foreach_set('value',np.full(len(o.data.vertices),.5,'f'))
        o.data.update()
C.view_layer.update()
ground=collider([ter])
def elevation(x,y):return hit(ground,x,y)
def stone(o):
    def change(key,c,size,lo,hi,vs):
        if 'Stone_AshlarGray' not in key or len(vs)>25 or size.x>2.1:return
        z=elevation(c.x,c.y)+.096
        for v in vs:v.co.z+=z-c.z
    components(o,change)
stone(get('Env_Feimeng_Pavilion'))
# Use fitted wheel planes rather than centre sampling. Keep the original assets linked.
cars=read(D/'bays.json');bb=BuildingBM()
for item in cars:
    o=get(item['key'])
    x,y=item['xy'];a=math.radians(item['angle']);ca,sa=math.cos(a),math.sin(a)
    points=[(i*1.32,j*.866) for i in (-1,1) for j in (-1,1)]
    pts=np.array([[x+ca*u-sa*v,y+sa*u+ca*v] for u,v in points])
    z=np.array([elevation(*p)+.056 for p in pts])
    A=np.column_stack([points,np.ones(4)])
    h=np.linalg.lstsq(A,z,rcond=None)[0]
    normal=V((-h[0],-h[1],1.)).normalized()
    T=Matrix.Rotation(a,4,'Z')@V((0,0,1)).rotation_difference(normal).to_matrix().to_4x4()
    delta=np.min(z-A@h)
    o.rotation_euler=T.to_euler('XYZ')
    o.location=(x,y,h[2]+delta-.023)
    for side in [-1,1]:
        for u0,u1,v0,v1 in [(side*2.88,side*2.88,-1.39,1.39),(side*2.88,side*2.26,1.39*item['side'],1.39*item['side'])]:
            steps=max(1,int(math.ceil(math.hypot(u1-u0,v1-v0)/.45)))
            def world(t):
                u=u0+(u1-u0)*t;v=v0+(v1-v0)*t
                xx=x+ca*u-sa*v;yy=y+sa*u+ca*v
                return V((xx,yy,elevation(xx,yy)+.063))
            for i in range(steps):
                p=world(i/steps);q=world((i+1)/steps);v=q-p
                bb.box((v.length+.004,.073,.009),(p+q)*.5,'road_marking_white',math.degrees(math.atan2(v.y,v.x)),rot_y_deg=-math.degrees(math.asin(v.z/v.length)))
finish(bb,'P07_Parking_Stripes')
# Three short links cross grade breaks, with variable run to suit the existing slopes.
bb=BuildingBM()
for x,y,y1,w,n in read(D/'extra_steps.json'):
    ys=np.linspace(y,y1,401)
    z=np.array([max(elevation(x+side,v) for side in [-.5*w,0,.5*w]) for v in ys])
    z=np.maximum.accumulate(z)
    rise=(z[-1]-z[0])/n
    edges=np.interp(np.linspace(z[0],z[-1],n+1),z,ys)
    edges[0]=y;edges[-1]=y1
    for i in range(n):
        top=z[0]+(i+1)*rise+.075
        run=edges[i+1]-edges[i];cy=.5*(edges[i]+edges[i+1])
        bb.box((w,run+.002,.81),(x,cy,top-.405),'concrete_plaza')
        bb.box((w,.047,.025),(x,edges[i]+.023,top+.002),'stone_ashlar_gray')
        for side in [-1,1]:
            xx=x+side*(w+.2)*.5
            bb.box((.215,run+.005,1.26),(xx,cy,top-.48),'stone_base_gray')
            tube(bb,(xx,edges[i],top+.98-rise),(xx,edges[i+1],top+.98),.035,'metal_stainless')
            if i%2==0 or i==n-1:tube(bb,(xx,edges[i],top+.04),(xx,edges[i],top+.98-rise),.031,'metal_dark_gray')
finish(bb,'P07_Terrace_Links')
props=read(D/'props.json')
for k,spec in props.items():
    o=get(k);o.location=spec['xyz'];o.rotation_euler=spec['rot']
C.view_layer.update()
for k in props:
    if k.startswith('Lamp_'):
        obj=get('Warm_'+k)
        obj.location=get(k).matrix_world@V((.64,0,5.35))
# Preserve both the source site data layout and the identity of the original eight scatter graphs.
data=np.load(D/'planting.npz')
for k in data.files:
    pts=data[k]
    if k.startswith('GN_'):
        o=get(k);assert len(o.data.vertices)==len(pts)
        update(o,pts[:,:3])
    else:
        source=get('GN_'+k.split('_')[-1])
        o=fetch(k,'P06_Native_planting');m=o.data
        m.vertices.add(len(pts));update(o,pts[:,:3])
        for j,label in enumerate(['Scale','Yaw','Slope']):
            a=m.attributes.new('P06'+label,'FLOAT','POINT')
            a.data.foreach_set('value',np.ascontiguousarray(pts[:,j+3]))
        m.update()
        o.modifiers.new('Live plants','NODES').node_group=source.modifiers[0].node_group
    log('planting',k,len(pts))
C.view_layer.update()
stats=read(D/'site_adjustment.json')
stats.update(bays=len(cars),lights=sum(k.startswith('Lamp_') for k in props))
checkpoint('campus_phase07_landscape',stats)
