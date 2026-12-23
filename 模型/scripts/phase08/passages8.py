from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from kit8 import *

from doors8 import bars,black,L,G
def hardware(b,x,y,r,z,w,h,reach=.21):
    with b.wing(x,y,r,z):
        b.box((w-.05,.015,h-.03),(0,.011,h/2+.002),L)
        b.box((w-.045,.029,h-.04),(0,.057,h/2+.017),G)
        for j in (-1,1):
            b.box((.066,reach,h+.08),(j*w/2,reach*.5-.02,h/2+.012),black)
        b.box((w+.068,reach,.069),(0,reach*.5-.02,h+.031),metal)
        b.box((w+.116,reach+.145,.029),(0,.002,.012),st)
        bars(b,.044,w,h)
def command(d,ground):
    # The wall is built in independent 2 m bays. Retain the end posts, adjacent
    # wall panels, and the existing central access cut.
    def remove(k,c,d):
        if not (-192.75<c.y<-192.16):return False
        if (-144.94<c.x<-139.06) or (-88.94<c.x<-81.06):
            return bool(d.x<=2.1 and d.y<.64)
        return False
    n=restrict(get('P07_Retaining_Stone'),remove)
    log('retaining wall trim',n)
    assert n>120
    def stair(k,p,s):
        return bool(k=='MAT_Sidewalk_Curb' and -205.84<p.y<-204.28 and (abs(p.x+141.5)<.025 or abs(p.x+85.5)<.025))
    assert restrict(get('D04_CommandCenter'),stair)==64
    # Paired ground-floor windows are behind the north access leaves of both wings.
    def infill(k,p,s):
        return bool(-193.74<p.y<-193.573 and -.41<p.z<1.36 and s.z<1.8 and
                    (abs(p.x+141.5)<2.74 or abs(p.x+85.5)<3.51) and
                    k in ('MAT_Glass_SemiRefl','MAT_Metal_DarkGray','MAT_Metal_Stainless','P06_Low_E'))
    n=restrict(get('P065_D04_CommandCenter'),infill)
    log('D04 legacy window bay',n);assert n>=48
    g=BuildingBM()
    for k,f in d['flights'].items():
        b=BuildingBM();build_stair(b,k,f,ground)
        if k.endswith('N'):
            left,right=(-145.,-139.) if f['x']<-100 else (-89.,-81.)
            for side,a in [(-1,left),(1,right)]:
                # Cap both formerly exposed wall ends. Leave the junction open along the road.
                end=f['x']+side*(f['width']*.5+.11)
                w=abs(end-a)
                if w>.163:
                    b.box((w,.35,1.23),((end+a)/2,-192.53,-1.76),base)
                    balustrade(b,(a,-192.51,-1.13),(end,-192.51,-1.13),h=.923)
                balustrade(b,(end,f['y0'],f['z0']+.18),(end,f['y1'],f['z1']+.12),h=.924)
            hardware(g,f['x'],-193.323,180,-1.315,2.22,2.25)
        else:
            for side in (-1.,1.):
                x=f['x']+side*(f['width']/2+.08)
                balustrade(b,(x,-206.,f['z1']+.018),(x,-204.72,f['z1']+.018))
            hardware(g,f['x'],-204.693,0,-1.34,2.13,2.28)
        publish_mesh(b,'P08_Stair_'+k)
    publish_mesh(g,'P08_Doors_D04','P08 • Entrances')
def stand():
    # Add a third tread and a paved walk at the west stand. Preserve the stand seating.
    def tread(k,p,d):
        if abs(p.x+162.29)<.038 and abs(p.z-4.23)<.015 and abs(p.y+85.)<9 and d.y>14.:
            def cut(v):
                if p.y<-85.:v.y=min(v.y,-87.66)
                else:v.y=max(v.y,-82.34)
            return cut
        if k=='MAT_Stone_AshlarGray' and abs(p.x+161.80)<.01 and abs(p.y+85.)<.01 and p.z<3.6:
            def lift(v):
                if v.z>3.31:v.z=3.464
            return lift
    restrict(get('D02_Stadium_WestStand'),tread)
    b=BuildingBM()
    b.box((.527,5.43,.61),(-161.088,-85.,3.027),st)
    for i,z in enumerate([3.332,3.464,3.59]):
        x=[-160.838,-161.36,-161.91][i]
        b.box((.042,5.38,.013),(x,-85.,z-.005),con)
    for y in (-87.66,-82.34):
        tube(b,(-162.29,y,4.23),(-162.17,y,4.23),.028,ss,10)
        balustrade(b,(-160.90,y,3.28),(-162.17,y,3.59),h=.934)
        balustrade(b,(-162.16,y,3.59),(-163.39,y,3.59),h=.934)
    hardware(b,-163.346,-85.,90,3.59,2.21,2.16)
    publish_mesh(b,'P08_Stair_D02')
def training():
    # The teaching block above the well is unchanged. Replace just the one closed
    # podium box with two side walls and the soffit over the pedestrian link.
    u=get('P065_B03_Training_West')
    def remove(k,p,d):
        return bool(k=='MAT_Stone_AshlarGray' and abs(p.x-430.25)<.02 and abs(p.y+110.)<.02 and abs(p.z-5.26)<.02)
    assert restrict(u,remove)==8
    b=BuildingBM()
    for a,c in [(-151.,-114.53),(-110.59,-69.)]:
        b.box((12.5,c-a,5.76),(430.25,(a+c)/2,5.26),st)
    b.box((12.5,3.94,.67),(430.25,-112.56,7.805),st)
    b.box((12.51,3.94,.095),(430.25,-112.56,7.428),cream)
    for s in (-1,1):
        y=-112.56+s*1.95
        b.box((12.54,.085,3.34),(430.25,y,5.699),cream)
        b.box((12.54,.102,.60),(430.25,y,4.31),base)
        for x in [424.04,428.15,432.35,436.46]:
            b.box((.22,.184,3.43),(x,y,5.69),con)
            b.box((.33,.245,.21),(x,y,7.21),st)
    for x in [424.04,428.15,432.35,436.46]:b.box((.285,3.85,.12),(x,-112.56,7.34),con)
    publish_mesh(b,'P08_Arcade_B03')
    b=BuildingBM()
    hardware(b,534.,-92.275,0.,8.293,2.18,2.236)
    for a in [-1.,1.]:
        b.box((.162,.39,2.382),(534.+a*1.309,-92.162,9.48),base)
    b.box((2.779,.414,.114),(534.,-92.197,10.608),st)
    publish_mesh(b,'P08_Doors_B04','P08 • Entrances')
def library():
    b=BuildingBM()
    # Light inner reveals, shallow return and end railing visible in s_3623720.
    # Reuse both original stone piers and the original LED header.
    for s in (-1.,1.):
        x=154.+6.49*s
        b.box((.060,3.94,2.533),(x,-4.89,7.961),'MAT_Wall_IvoryWhite')
        b.box((.082,3.95,.173),(x,-4.89,6.773),base)
        balustrade(b,(154.+s*11.16,-.981,6.255),(154.+s*11.16,-2.61,6.73),h=.86)
    b.box((12.996,3.97,.046),(154.,-4.912,9.224),'MAT_Wall_IvoryWhite')
    # Frame the sign behind the mullions so the lit panel sits within a real transom.
    for z in [8.832,9.1]:b.box((9.71,.079,.043),(154.,-6.641,z),black)
    for x in [149.16,151.68,154.,156.32,158.84]:b.box((.049,.077,.278),(x,-6.641,8.968),black)
    publish_mesh(b,'P08_Library_Reveals')
def last_approaches():
    # Keep end posts and the wall foundation. Only the cap and two railing tubes crossed this landing.
    def branch(k,p,d):
        if 115.75<p.x<115.85 and -1.53<p.y<-1.421 and k=='MAT_Metal_DarkGray':return True
        if 17.44<p.x<79.76 and abs(p.y-96.65)<.055 and 20<p.z<23.39:
            # The retaining edge should be at the uphill path's outer edge. Preserve all bays.
            def shift(v):
                x=v.x
                taper=min(1.,max(0.,(79.57-x)/4.79))
                v.y-=2.14*taper
                v.z-=.142*taper
            return shift
        if 115.75<p.x<115.85 and -2.46<p.y<-2.33 and p.z>6.17:
            return bool(k in ('MAT_Metal_Stainless','MAT_Concrete_Plaza'))
    n=restrict(get('P07_Retaining_Stone'),branch)
    assert n>=24,n
    # Flare the low end of the canteen ramp to meet the plaza without a narrow rail pinch.
    def landing(k,c,d):
        if c.y<-106.78 and c.y>-107.06 and -220.82<c.x<-211 and c.z>=3.22:
            def setx(v):
                x=v.x
                if -220.88<x<-211.15:
                    v.x+=min(1.,(-211.15-x)/9.50)*1.04
                    if v.z>3.31:v.z+=.026*min(1.,(-211.15-x)/9.50)
            return setx
    restrict(get('P08_Stair_C01'),landing)
    def gallery(k,c,d):
        if c.x<-178.01 and 174.965<c.y<175.24 and c.z>17.05:
            def move(v):v.y-=1.85
            return move
    restrict(get('P08_Stair_C13'),gallery)
def run():
    d=read(D/'annex.json');q=np.load(D/'annex.npz')
    assert d['ground']['peak']<-.01
    update(get(ter),q[ter])
    for k,row in d['geometry'].items():
        slab(k,q[k],q[k+'__tri'],row['mat'],row['drop'],row['mode']=='reuse')
    C.view_layer.update()
    from radial8 import north
    command(d,collider([ter]));stand();training();library();last_approaches();north();C.view_layer.update()
if __name__=='__main__':run()