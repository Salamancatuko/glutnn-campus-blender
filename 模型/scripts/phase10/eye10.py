"""The southern median, first and sixth gallery pages and 720yun s_3623730."""
from kit10 import *
from plant10 import hedge,shrub,move_scatters
G='South axis'
SIGN='Gate sign'
P=V((252.61,-210.28,0))
def ellipse(g,x,y,z,w,h,t,d,ma):
    # Parallel-offset elliptical profiles. The outer and inner edge stand proud of the web.
    rings=[]
    for s,u in [(-1,.5),(1,.5),(1,-.5),(-1,-.5)]:
        r=[]
        for j in range(144):
            a=tau*j/144
            out=V((cos(a)*h,0,sin(a)*w)).normalized()
            r.append(V((x+w*cos(a),y+u*d,z+h*sin(a)))+out*(t*s/2))
        rings.append(r)
    # In the XZ plane the positive angular direction points towards -Y.
    g.loftclosed(rings,ma)
def flash(g,p,r):
    p=V(p);v=[p-Y*r*.32,p+Y*r*.16]
    for i in range(16):
        a=pi*i/8
        z=r*(1 if i%4==0 else .77 if i%2==0 else .189)
        v.append(p+V((cos(a)*z,0,sin(a)*z)))
    g.add(v,[(0,i+2,2+(i+1)%16) for i in range(16)]+[(1,2+(i+1)%16,2+i) for i in range(16)],metal)
def comet(g,p,L,a,rev):
    # Folded stainless sheet with sharpened wingtips. Its upper and lower edges
    # reflect different parts of the sky even when viewed along the road axis.
    p=V(p);M=Ry(a)@Rz(pi if rev else 0)
    def at(u,v,w):return p+M@V((u*L,v*L,w*L))
    # The leading and trailing points are opposite corners of a bent ribbon.
    # Horizontal sections bow to the front, the side margins are concave.
    rings=[]
    for j in range(33):
        t=j/32;v=(t-.5)*2
        y=-.074*math.sin(t*pi)
        left=-.487+.38*(1-(1-t)**7)+.117*math.sin(t*pi)
        right=.499-.301*(1-(t**6))-.108*math.sin(t*pi)
        z=v*.128
        rings.append([at(left,y-.003,z),at(right,y-.003,z),at(right,y+.003,z),at(left,y+.003,z)])
    g.loft(rings,metal,True,True)
def sign():
    # The sign is separate because it is absent in the earlier panoramic photographs.
    center=P+V((.0,-2.106,.0));b=Batch('Gate_Welcome',SIGN,center);f=Batch('Welcome_edges',SIGN,center)
    b.box((0,0,.357),(3.21,.31,.34),scarlet)
    for x in (-1.25,0,1.23):b.box((x,0,.16),(.115,.22,.3),dark)
    for x,wid in [(-1.37,.27)]:
        for c,yy,margin in [(white,.018,.086),(scarlet,-.028,0)]:
            b.box((x,yy,.94),(.143+margin,.132,.754+margin),c)
            for z in [.62,1.262]:b.box((x,yy-.005,z),(.352+margin,.141,.089+margin),c)
    def heartpoly(a,k):
        return (16*sin(a)**3*k,(13*cos(a)-5*cos(2*a)-2*cos(3*a)-cos(4*a)+2)*k)
    for k,yy,ma in [(.0317,.021,white),(.029,-.024,scarlet)]:
        # Clockwise silhouette; sweep along +Y.
        rings=[[V((-.754+x,yy+y,.994+z))for x,z in [heartpoly(a*tau/96,k)for a in range(96)]]for y in (-.087,.087)]
        b.loft(rings,ma)
    # Restrained crest relief at model scale.
    for rr in (.137,.163):
        f.path([V((-.754+rr*cos(a*tau/44),-.119,1.007+rr*sin(a*tau/44)))for a in range(44)],.0065,white,6,True)
    for s in (-1,1):
        for j in range(3):
            a=V((-.754,-.12,.95+.024*j))
            f.beam(a,a+V((s*.083,0,.036)),.009,.012,white)
    font=B.fonts.load(str(Path(os.environ['WINDIR'])/'Fonts/simhei.ttf'))
    for i,k in enumerate('桂工'):
        x=.226+i*.884
        for number,(dx,dz) in enumerate([(0,.027),(.024,0),(-.024,0),(0,-.027)]):
            label('SignBorder_%d_%d'%(i,number),SIGN,k,center+V((x+dx,-.025+.004*number,.923+dz)),.793,.782,-Y,white,.13,font=font)
        label('Sign_%d'%i,SIGN,k,center+V((x,-.064,.923)),.793,.782,-Y,scarlet,.128,font=font)
    B.fonts.remove(font)
    label('Farewell',SIGN,'走得再远，也别忘了桂工是永远的家！',center+V((0,-.16,.356)),2.87,.128,-Y,white,.019)
    b.finish(.008);f.finish()
def make():
    plants=move_scatters()
    b=Batch('Eye_Socle',G,P);g=Batch('Eye_Orbits',G,P);f=Batch('Eye_Flights',G,P)
    tree=B.objects['Tree_St_0011']
    prev=tree.matrix_world.translation.copy()
    assert (prev-V((253.6658,-203.209,.1034))).length<.01 and tree.parent is None
    x,y=235.6,-197.43
    dz=prev.z-height(prev.x,prev.y)
    tree.location=(x,y,height(x,y)+dz)
    plants.append(dict(source=tree.name,old=list(prev),now=list(tree.location)))
    # Match the existing curb radius and leave the crossing behind the bed.
    apron=Batch('Eye_Paving',G,P)
    for j in range(10):
        u=-1+j*.20;w=u+.2
        def tip(q):return -3.38-sqrt(max(.0001,1.-q*q))*.57
        r=[V((1.94*q,y,0.))for q,y in [(u,tip(u)),(w,tip(w)),(w,-1.52),(u,-1.52)]]
        apron.loft([[p+Z*(dz+.021*(p.y+3.95)) for p in r] for dz in (-.047,.129)],concrete)
    apron.box((0,-4.186,.054),(1.56,1.06,.14),concrete)
    apron.finish(.002)
    b.box((0,0,.295),(3.62,1.69,.65),basegray)
    b.box((0,0,.69),(3.42,1.62,.16),dark)
    b.box((0,0,.789),(3.21,1.51,.155),basegray)
    b.box((0,-.05,.89),(.89,.81,.149),dark)
    b.tube((0,-.24,.89),(0,-.24,1.61),.065,metal,16)
    # Front marker slab and band do not extend onto the paired zebra crossing.
    b.box((0,-1.99,.078),(3.37,.785,.204),basegray)
    b.box((0,-1.99,.178),(3.41,.789,.024),concrete)
    for y,z,rx,rz,w,d in [(.092,3.21,1.578,2.328,.125,.221),(-.056,2.764,1.145,1.723,.244,.236),(-.209,2.488,.734,1.247,.151,.142)]:
        ellipse(g,0,y,z,rx,rz,w,d,scarlet)
    f.ball((0,-.31,1.852),.458,gold,56,32)
    comet(f,(.589,-.641,3.18),3.014,.24,False)
    comet(f,(-1.075,.297,4.318),2.93,.147,True)
    for i,(x,z,r,xb,zb) in enumerate([(.65,5.612,.273,.65,5.28),(-.008,4.998,.238,0,4.57),(-.79,4.569,.214,-.79,4.032),(1.328,3.778,.189,1.52,3.78)]):
        f.tube((x,0,z),(xb,0,zb),.013,metal,8)
        flash(f,(x,-.029,z),r)
    # Hidden fixing tabs where the folded fins meet the lacquered rings.
    for i,z in [(.843,3.095),(-1.365,4.33)]:
        f.tube((i,-.73 if i>0 else .301,z),(i,.108,z),.041,metal)
    b.finish(.014);g.finish(.011);f.finish(.004)
    s=Batch('Eye_Parterres',G,P);rng=random.Random(121)
    for side in [-1,1]:
        x=1.798*side
        hedge(s,(x,-1.196,.0),(x,1.357,.042),.51,.55,purple,rng,.222,102)
        shrub(s,(1.358*side,.819,.719),(.63,.608,.592),chart,rng,358)
        shrub(s,(1.506*side,-.745,.421),(.5,.533,.469),olive,rng,212)
    hedge(s,(-1.39,-1.205,.02),(1.39,-1.205,.02),.53,.426,olive,rng,.237,82)
    hedge(s,(-1.385,1.172,.04),(1.385,1.172,.04),.572,.422,olive,rng,.237,82)
    s.finish()
    sign()
    return dict(origin=list(P),source=['02','13','49','s_3623730'],rings=3,stars=4,flights=2,scatters=plants)
