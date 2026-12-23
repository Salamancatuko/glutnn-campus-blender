"""Hui Zhi Yuan. Apertured chequered cube, stepped court and flowering ring."""
from kit10 import *
from plant10 import shrub,hedge,leaflet
G='Wisdom garden'
P=V((250.5,-49.,0))
def units():
    data=js(O/'cube_fit.json')
    w=data['adopted_cell_m']
    R=Rz(radians(data['yaw_degrees']))@Mat(data['frame'])
    assert abs(R.determinant()-1)<.00001
    center=V((0,0,5.09+2.45*w))
    frame=Batch('Cube_Panels',G,P)
    balls=Batch('Cube_Reflections',G,P);tube=Batch('Cube_Struts',G,P)
    # Shared outer and inner corners. No coplanar walls between cells.
    for number,cell in enumerate(data['index']):
        o=center+R@V(cell)*w
        verts=[];ids={};faces=[];mats=[];smooth=[]
        def vert(v):
            k=tuple(round(x,5) for x in v)
            if k not in ids:
                ids[k]=len(verts);verts.append(o+R@v)
            return ids[k]
        def circle(r,t,u,v,n,sq=False):
            ring=[]
            for j in range(56):
                a=tau*j/56
                q=r/max(abs(cos(a)),abs(sin(a))) if sq else r
                ring.append(vert((u*cos(a)+v*sin(a))*q+n*t))
            return ring
        def wall(a,b,material,sm=False):
            for i in range(len(a)):
                faces.append((a[i-1],a[i],b[i],b[i-1]));mats.append(material);smooth.append(sm)
        for i,colour in enumerate([scarlet,azure,amber]):
            for side in [-1,1]:
                u=I.col[(i+1)%3].copy();v=I.col[(i+2)%3]*side;n=I.col[i]*side
                def loop(r,z,sq=False):return circle(r*w,z*w,u,v,n,sq)
                ring=loop(.5,.5,True);lip=loop(.414,.5)
                lower=loop(.41,.495);back=loop(.41,.457)
                wall(ring,lip,colour)
                wall(lip,lower,metal,True);wall(lower,back,white,True)
                wall(back,loop(.457,.457,True),white)
        # Per-face lacquer, face colours alternate by local normal. Reuse vertices along actual creases.
        first=len(frame.v)
        frame.v.extend(verts);frame.co.extend([(1.,1.,1.,1.)]*len(verts))
        if not hasattr(frame,'corner'):frame.corner=[]
        for f,m,sm in zip(faces,mats,smooth):
            if isinstance(m,tuple):tag,c=m
            else:tag=m;c=(1.,1.,1.)
            if tag not in frame.slots:frame.slots.append(tag)
            frame.f.append(tuple(first+i for i in f));frame.ma.append(frame.slots.index(tag));frame.smooth.append(sm)
            frame.corner.extend([(*c,1.)]*len(f))
        balls.ball(o,w*.219,metal,40,24)
        for delta in [Z,unit(R@V((1,1,1)))]:
            reach=w*.794 if delta==Z else w*.825
            for s in (-1,1):
                tube.tube(o+delta*(s*.202*w),o+delta*(s*reach),.013 if delta==Z else .008,metal,8)
    obj=frame.finish(.005)
    attr=obj.data.color_attributes.new(name='P10_Tint',type='FLOAT_COLOR',domain='CORNER')
    attr.data.foreach_set('color',np.array(frame.corner,'f').ravel())
    obj.data.update();balls.finish();tube.finish()
    return dict(cells=len(data['index']),axes=data['frame'],yaw=data['yaw_degrees'],cell_width_m=w,spheres=14)
def plaza():
    # Keep the original radial platform, approach aprons and their grading, remove only the old artwork.
    def sink_soffit(bm,o):
        # The old facing was 11 mm thick at its lower lip and floated above the grey base.
        # Extend only the concealed underside. No elevation or XY change to the walking surface.
        drop=o.matrix_world.inverted().to_3x3()@(Z*.219)
        for j in range(2260,2320,4):
            v=bm.verts[j]
            assert abs((o.matrix_world@v.co).z-4.047)<.002
            v.co-=drop
    o=replace_part('Env_Huizhi_Garden',range(592,2192),sink_soffit)
    assert len(o.data.vertices)==820
    o=replace_part('Env_Huizhi_Inlays',list(range(972))+list(range(1944,2296)))
    b=Batch('Cube_Stonework',G,P);d=Batch('Cube_Mosaic',G,P)
    # The aperture at the centre is covered under the planter and pedestal.
    b.tube((0,0,4.84),(0,0,5.41),3.8,basegray,72,sm=False)
    b.ring((0,0,0),8.12,9.255,4.787,4.943,stone,96)
    b.ring((0,0,0),8.048,8.969,4.932,5.024,concrete,96)
    b.ring((0,0,0),8.02,8.626,5.004,5.106,concrete,96)
    b.ring((0,0,0),4.34,8.582,5.063,5.107,concrete,96)
    for r,z in [(9.254,4.944),(8.97,5.026),(8.626,5.107)]:
        d.ring((0,0,0),r-.029,r+.007,z-.023,z+.002,sand,96)
    for i in range(-11,12):
        for j in range(-11,12):
            x=i*.735;y=j*.735
            if not 4.66<hypot(x,y)<7.988:continue
            if (i+j)%2==0:d.box((x,y,5.104),(.222,.222,.010),basegray)
    b.ring((0,0,0),4.21,4.431,5.085,5.22,basegray)
    # A slender white garden fence repeats around the flower bed.
    for i in range(316):
        a=i*tau/316
        p=radial(a)*4.415
        d.box(p+Z*5.285,(.028,.062,.33),white,Rz(a))
        d.tube(p+Z*5.439,p+Z*5.49,.042,white,4,.004,False,a+pi/4)
    d.ring((0,0,0),4.418,4.44,5.235,5.27,white,128)
    g=Batch('Cube_Flowers',G,P);rng=random.Random(9321)
    for j,(r,sz,c,h) in enumerate([(4.083,.328,purple,5.539),(3.58,.42,olive,5.585),(2.93,.517,lime,5.56)]):
        for k in range(int(r*tau/(sz*1.01))):
            a=k*tau/int(r*tau/(sz*1.01))
            p=radial(a)*r+Z*h
            shrub(g,p,(sz,sz,sz*.89),tint(c,rng.uniform(.76,1.2)),rng,49,
                [pink,petal(.796,.013,.052),petal(.911,.054,.394)] if j==0 else [petal(.86,.176,.025),petal(.78,.047,.012)]if j==1 else None,.42 if j==0 else .26)
    for i in range(39):
        a=i*tau/39;shrub(g,radial(a)*2.09+Z*5.484,(.56,.55,.423),olive,rng,31)
    g.finish()
    # Keep the P09 route through the south side open. Inscription strips lie to either side.
    hedgeg=Batch('Cube_Edges',G,P)
    for j in range(4):
        a=pi*.5*j;R=Rz(a);p=R@V((0,-8.72,5.06))
        for side in [-1,1]:
            c=p+R@V((side*1.665,0,0))
            b.box(c,(1.7,1.036,.208),basegray,R@Rx(.211))
            hedge(hedgeg,c+R@V((-.69,.315,.066)),c+R@V((.69,.315,.066)),.44,.48,olive,rng,.236,82)
    b.finish(.0035);d.finish();hedgeg.finish()
def make():
    plaza()
    return dict(units(),origin=list(P),source=['03','06','30','39','40','s_3623731'])