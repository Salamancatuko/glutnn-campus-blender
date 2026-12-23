"""South approach in official photo 30, oblique stone #06 and garden views c14/c16.
Fit 3 flights of 4 short risers above the axial walk, preserving flanking P09 paths.
The marker sits to the side of the pedestrian centreline where the existing fan is wide enough.
"""
from kit10 import *
from plant10 import shrub
from gardens10 import trim
from pavilion10 import trace
from library10 import boulder
from cube10 import P,G

def stairs():
    t=Batch('Huizhi_Steps',G,P)
    a=Batch('Huizhi_Curb',G,P)
    h=Batch('Huizhi_Evergreens',G,P)
    rng=random.Random(6895)
    # Keep a continuous turning space between the axial approach and the commemorative stone.
    # Match the camber of the original fan, with the outer edge inside the existing pavement.
    start=3.809;dz=(4.88-start)/12
    breaks=[-71.35,-68.56,-65.65,-62.38]
    v=V((0,(-72.965-71.35)*.5+49,3.733))
    t.box(v-Z*.103,(5.114,1.624,.206),concrete,Rx(.082))
    for j in [-1,1]:
        t.box(v+V((j*1.78,0,.001)),(.126,1.604,.004),stone,Rx(.082))
    for i in range(3):
        y0=breaks[i]+49
        for j in range(4):
            z=start+(4*i+j+1)*dz
            y=y0+.393*j;n=y+.393 if j<3 else breaks[i+1]+49
            width=n-y
            c=V((0.,(n+y)/2,z))
            t.box(c-Z*.184,(3.45,width+.0004,.368),stone if j<3 else concrete)
            t.box((0,y+.019,z-.062),(3.438,.041,.072),basegray)
            t.box((0,y+.024,z-.006),(3.464,.079,.018),concrete)
            for yy in [.079,.102]:
                t.box((0,y+yy,z-.001),(3.435,.009,.005),basegray)
            if j==3:
                for x in [-.855,0,.855]:
                    t.box(c+X*x+Z*.00038,(.007,width-.261,.003),stone)
            for s in [-1,1]:
                a.box(c+X*1.801*s-Z*.127,(.155,width+.0008,.41),concrete)
        for s in [-1,1]:
            def p(y):return max(height(250.5+s*2.266,y-49,'Env_Huizhi_Garden'),height(250.5+s*2.266,y-49))
            y1=breaks[i+1]+49
            y2=y0+(.241 if i==0 else 0.)
            trim(h,(2.278*s,y2),(2.278*s,y1),p(y2),p(y1),.762,.712,olive,rng)
    t.finish(.002);a.finish(.005);h.finish()
    return dict(breaks=breaks,width=3.45,risers=12,flights=3,tread=.393,rise=dz,finish=4.88)
def inscriptions():
    g=Batch('Cube_Seal_Inlays',G,P)
    f=Batch('Cube_Seal_Stone',G,P)
    source=np.load(S/'seal_relief.npz')
    for i,name in [(-1,'west'),(1,'east')]:
        c=V((i*1.665,-8.72,5.06));r=Rx(.211)
        # A slightly inset strip of granite in front of the clipped bed.
        f.box(c+r@V((0,-.22,.1015)),(1.69,.591,.037),basegray,r)
        for j in [-1,1]:f.box(c+r@V((j*.394,-.22,.121)),(.005,.587,.002),stone,r)
        trace(g,source,name,c+r@V((0,-.229,.122)),.698,.506,r@Rx(pi/2),cream)
    g.finish();f.finish(.0015)
def marker():
    x,y=246.272,-71.589
    z=height(x,y,'Env_Huizhi_Garden')
    assert 3.60<z<3.92,z
    p=V((x,y,z));ang=Rz(.307)
    boulder('Huizhi_Boulder',G,p,ang,.884,1.091,.992,'garden')
    a=Batch('Huizhi_Footing',G,p,ang)
    a.tube((0,0,-.35),(0,0,.126),1.148,basegray,44)
    a.tube((0,0,.113),(0,0,.137),1.086,'MAT_Shrub_Green',44)
    a.finish(.003)
    green=Batch('Huizhi_Footing_Green',G,p,ang)
    rng=random.Random(1778)
    for j in range(50):
        t=j*tau/50
        shrub(green,radial(t)*.972+Z*.173,(.106,.117,.093),tint(olive,rng.uniform(.75,1.3)),rng,20)
    green.finish()
    return list(p)
def lighting():
    # One shared type for four new lamps. The unmodified P06 day/dusk switch controls the collection.
    light=B.lights.new('P10_Huizhi_Flood','SPOT')
    light.color=(1.,.495,.168);light.energy=2115.;light.spot_size=radians(59);light.spot_blend=.78
    light.shadow_soft_size=.169
    b=Batch('Huizhi_Fixtures',G,P)
    positions=[]
    for j in range(4):
        a=radians(-43+90*j);d=radial(a);e=tangent(a)
        p=d*5.407+Z*5.276
        axis=unit(-d*4.479+Z*3.731)
        b.box(p-Z*.133,(.283,.41,.139),dark,Rz(a))
        b.tube(p-axis*.114,p+axis*.102,.201,dark,18,.222)
        b.tube(p+axis*.102,p+axis*.124,.183,'MAT_Lamp_Glow',20)
        for s in [-1,1]:b.beam(p+e*s*.22,p+e*s*.18-Z*.14,.046,.035,metal)
        o=B.objects.new('P10_Cube_Spot_'+str(j+1),light)
        B.collections['Lighting_Dusk'].objects.link(o)
        o.location=P+p+axis*.155;o.rotation_euler=axis.to_track_quat('-Z','Y').to_euler()
        positions.append(list(o.location))
    b.finish(.003)
    return positions
def make():
    approach=stairs()
    inscriptions()
    return dict(source=['06','30','c14','c16'],stairs=approach,marker=marker(),dusk_fixture_positions=lighting(),seal_count=2)