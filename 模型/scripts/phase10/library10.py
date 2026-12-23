"""Library, administration frontage and two landscape inscriptions. Gallery #04, #21, #23, #24.
All heights in metres, in the P09 world datum. Positive local y is toward the structure.
"""
from plant10 import *
from pavilion10 import trace
from gardens10 import trim
G='Library entrance';A='Administration';H='Gymnasium'
CR='MAT_Roof_CrimsonTile';GL='MAT_Glass_ArchDark';MC='MAT_Mullion_Charcoal'
def arch(b,c,rx,rz,t,y,mat,sm=True,n=36):
    p=V(c)
    rings=[]
    for x,h,offset in [(rx,rz,0),(rx+t,rz+t,0),(rx+t,rz+t,y),(rx,rz,y)]:
        rings.append([p+V((x*cos(i*pi/n),offset,h*sin(i*pi/n)))for i in range(n+1)])
    # Continuous inner and outer barrel with flat springing ends.
    b.loft([[a[i] for a in rings]for i in range(n+1)],mat)
def fanlight(b,p,w,h,spring,dep,main=True):
    # Fanlights have distinct outer hood, inner archivolt and two retained glass layers.
    p=V(p);single=.199 if main else .108
    n=42 if main else 20
    finish=cream if main else white
    b.box(p+Y*(dep/2+.19)-Z*(spring/2),(w*2+single*3.9,dep+.38,spring),finish)
    profile=[V((0,0,-spring*.06))]+[V((cos(pi*i/n)*(w+single),0,sin(pi*i/n)*(h+single))) for i in range(n+1)]
    b.loft([[p+x+Y*y for x in profile]for y in (dep+.298,0)],finish)
    for offset,ma in [(-.025,'MAT_Window_DarkRecess'),(-.047,GL),(-.075,'MAT_Glass_SemiRefl')]:
        profile=[V((-w,0,-spring+.12)),V((w,0,-spring+.12))]+[V((w*cos(i*pi/n),0,h*sin(i*pi/n))) for i in range(n+1)]
        b.loft([[p+x+Y*y for x in profile]for y in (offset+.01,offset)],ma)
    for d,wd,ma in [(0.,single,finish),(single,single*.94,white),(single*1.89,single*.71,CR)]:
        v=-.225 if d==0 else -.387 if d==single else -.327
        arch(b,p+Y*v,w+d,h+d,wd,dep-v,ma,n=n)
        for s in [-1,1]:
            b.box(p+V((s*(w+d+wd/2),(v+dep)/2,-spring/2)),(wd,dep-v,spring+.002),ma)
    b.box(p+V((0,-.179,-spring+.073)),(2*w+single*5.9,.621,.154),finish)
    scale=.083 if main else .044
    m=white if main else MC
    for i in (range(-2,3) if main else range(-1,2)):
        x=w*i/(3 if main else 2)
        z=h*sqrt(1-(x/w)**2)
        b.box(p+V((x,-.124,(z-spring)/2)),(scale,.111,z+spring),m)
    for e in ([-.5*spring,.012,h*.46] if main else [.012]):
        b.box(p+V((0,-.124,e)),(2*w*sqrt(1-max(0,e/h)**2),.112,scale),m)
def facade():
    # The rounded portico remains in place. Its centre is capped with the large arched clerestory.
    b=Batch('Library_Clerestory',G,(154,-4.59,0),Rz(pi))
    fanlight(b,(0,0,29.36),2.741,2.12,1.905,5.987)
    for s in [-1,1]:
        for x in [7.525,12.437]:
            fanlight(b,(s*x,4.04,29.654),.883,.668,1.185,2.786,False)
        for i in range(20):
            x=3.81+i*.692
            b.box((x*s,2.977,27.496),(.272,.646,.318),white)
        for i in range(24):
            x=17.92+i*.809
            b.box((x*s,2.917,27.161),(.233,.656,.365),white)
    b.finish(.006)
    # Stone wing flower boxes, retained at the original limits on the raised landing.
    t=Batch('Library_Eaves',G,(154,-4.59,0),Rz(pi))
    for s in [-1,1]:
        c=V((s*12.6,-1.59,6.82))
        for sy in [-1,1]:
            t.box(c+Y*sy*.98,(3.35,.165,.18),cream)
            t.box(c+X*sy*1.543,(.165,1.859,.18),cream)
        t.box((s*10.67,-1.389,9.679),(.184,1.583,.38),white)
    t.finish(.012)
def boulder(k,name,center,rot,w,h,dep,mode):
    q=Batch(k,name,center,rot)
    rng=random.Random(482)
    a=[(-.981,-.292),(-1.046,.219),(-.954,.567),(-.832,.753),(-.582,.862),(-.267,.956),(.036,1.015),(.376,.975),(.72,.825),(.938,.649),(1,.364),(1.024,-.205)]
    rings=[]
    for v,r in [(-.565,.791),(-.511,.922),(-.202,1.),(.215,1.003),(.469,.875),(.638,.551)]:
        rings.append([V((x*r*w,v*dep+(.0 if v<-.56 else rng.uniform(-.05,.05)*dep),(.422+(z-.422)*r)*h)) for x,z in a])
    q.loft(rings,'MAT_Stone_Monument',True,True);q.finish(.022)
    mid=V((0,-.565*dep,.553*h))
    if mode=='read':
        b=Batch(k+'_Relief',name,center,rot)
        trace(b,np.load(S/'campus_relief.npz'),'read',mid,1.268*w,.403*h,I,scarlet);b.finish()
    elif mode=='garden':label(k+'_Relief',name,'慧智园',V(center)+rot@mid,w*1.19,h*.342,rot@(-Y),scarlet,.014)
    else:label(k+'_Relief',name,'搏',V(center)+rot@mid,w*.823,h*.422,rot@(-Y),scarlet,.014)
def stones():
    p=V((171.948,4.344,0));p.z=height(p.x,p.y)-.071
    assert 6.0<p.z+.071<6.4
    boulder('Library_Reading',G,p,Rz(pi-.167),1.562,1.49,1.279,'read')
    q=V((-141.42,39.685,0));q.z=height(q.x,q.y)-.07
    boulder('Gym_Marker',H,q,Rz(.213),.852,1.771,1.001,'sport')
    return [list(p),list(q)]
def green():
    b=Batch('Library_Planters',G,(154,0,0));rng=random.Random(49801)
    for s in [-1,1]:
        for x in range(7):
            for y in range(4):
                pos=V((s*12.6-1.197+x*.399,-3.62+y*.409,7.238+rng.uniform(.014,.081)))
                shrub(b,pos,(.303,.31,rng.uniform(.234,.374)),tint(olive,rng.uniform(.61,1.15)),rng,56,
                    [petal(.718,.03,.024),petal(.94,.36,.037),petal(.97,.64,.28)],.284)
    b.finish()
    s=Batch('Library_Edging',G,(172,4,0));r=random.Random(9812)
    for x0,x1,y0,y1 in [(169.246,169.318,2.702,6.453),(169.318,174.69,2.702,2.712),(174.728,174.745,2.725,6.611),(174.745,179.9,6.611,6.978)]:
        trim(s,(x0-172,y0-4),(x1-172,y1-4),height(x0,y0),height(x1,y1),.443,.491,lime,r)
    s.finish()
def ac(g,pos,rot,scale=1.):
    # Steel shelf fixed to the pier. A visible rotor behind concentric protective wires.
    def u(x,y,z):return V(pos)+rot@V((x*scale,y*scale,z*scale))
    def rect(x,y,z,a,b,c,m):g.box(u(x,y,z),tuple(k*scale for k in (a,b,c)),m,rot)
    rect(0,-.259,0,.881,.357,.598,white)
    rect(.262,-.447,0,.213,.03,.515,cream)
    for i in range(5):rect(.264,-.462,.171-.035*i,.112,.014,.009,basegray)
    for x in [-.284,.284]:
        rect(x,-.247,-.327,.057,.498,.043,metal)
        rect(x,-.008,-.412,.048,.047,.288,metal)
        g.beam(u(x,0,-.536),u(x,-.376,-.346),.03,.03,metal)
    g.tube(u(-.102,-.436,0),u(-.102,-.451,0),.246*scale,MC,24)
    for i in range(5):
        a=i*tau/5
        g.ball(u(-.102+.114*cos(a),-.463,.114*sin(a)),(.114*scale,.012*scale,.051*scale),dark,9,4,rot@Ry(.246-a))
    for r in [.079,.132,.191,.239]:
        g.path([u(-.102+r*cos(i*tau/22),-.479,r*sin(i*tau/22))for i in range(22)],.008*scale,metal,4,True)
    for i in range(4):
        x=.245*cos(pi*i/4);z=.245*sin(pi*i/4)
        g.beam(u(-.102-x,-.485,-z),u(-.102+x,-.485,z),.011,.013,metal)
    g.tube(u(-.102,-.461,0),u(-.102,-.49,0),.057*scale,white,10)
    g.path([u(.423,-.112,-.069),u(.509,-.113,-.07),u(.53,-.098,-.167),u(.53,.015,-.231)],.027,cream,7)
def detail():
    g=Batch('Admin_Cooling',A,(149.5,-76.1,0));count=0
    for s in [-1,1]:
        for x in [26.94,33.76]:
            for h in [8.201,11.71,14.615]:
                ac(g,(s*x,0,h),I,.931);count+=1
        for x in [16.813,10.27]:
            for h in [11.38,14.375]:
                ac(g,(s*x,3.512,h),I,.947);count+=1
    g.finish(.002)
    z=Batch('Duxing_Cooling','Duxing west',(410.6,-99.93,0),Rz(-pi*.5))
    ac(z,(.589,0,22.126),I,1.104)
    ac(z,(-.571,0,17.853),I,1.064)
    z.finish(.004)
    t=Batch('Admin_Borders',A,(149.5,-94,0));rng=random.Random(591)
    for a,b,c in [(157.663,-92.29,olive),(159.345,-92.48,purple),(161.458,-92.474,olive),(163.539,-92.603,olive),
        (166.18,-93.285,purple),(167.858,-93.683,olive),(169.574,-93.875,lime),(171.461,-93.817,olive),
        (174.764,-93.819,olive),(176.147,-93.918,purple)]:
        point=V((a-149.5,b+94,height(a,b)+.518))
        shrub(t,point,(.877,.872,.722),c,rng,169,[pink]if c==purple else None,.18)
    t.finish()
    return count+2
def make():
    facade();rocks=stones();green();n=detail()
    return dict(source=['04','21','23','24','c27'],clerestories=1,arched_dormers=4,stone_locations=rocks,condenser_units=n)