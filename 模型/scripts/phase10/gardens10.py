"""Garden structures. Paired open lattice pergolas and the tree lined court at the south arch.
All new planting uses P09 terrain or walking surface samples, no terrain overwrite.
"""
from plant10 import *
from pavilion10 import trace
H='Wisdom garden'
G='Practical training court'
P=V((250.5,-49,0));Q=V((484.91,-141.58,0));L=Rz(radians(15.1))
def w(x,y,z=0):return Q+L@V((x,y,z))
def ground(x,y):
    p=w(x,y);return height(p.x,p.y)
def pergola():
    b=Batch('Garden_Trellises',H,P);v=Batch('Garden_Wisteria',H,P)
    rng=random.Random(15912)
    for a0 in (45,135):
        def pos(a,r,z):return radial(radians(a0+a))*r+Z*z
        for a in [-23,0,23]:
            m=Rz(radians(a0+a));p=pos(a,12,7.53)
            b.box(p,(2.807,.197,.172),wood,m)
            for r in [10.963,13.023]:
                pt=pos(a,r,4.87)
                assert abs(height(*list(P+pt)[:2],'Env_Huizhi_Garden')-4.87)<.01
                b.box(pt+Z*.16,(.369,.369,.353),stone,m)
                b.box(pt+Z*.354,(.391,.391,.048),sand,m)
                b.box(pt+Z*1.502,(.157,.157,2.274),wood,m)
                b.box(pt+Z*2.496,(.245,.245,.157),wood,m)
                d=m.col[1];n=m.col[0]
                for j in [-1,1]:
                    if abs(a+j*3)<25:b.beam(pt+Z*2.014,pt+Z*2.757+d*j*.833-n*.02,.09,.104,wood)
                if r>12:b.beam(pt+Z*2.018,pt+Z*2.614-n*.641,.089,.089,wood)
                if r>12 or a==0:
                    phase=rng.random()*tau
                    v.path([pt+radial(phase+i*.31)*.128+Z*(.22+i*.059) for i in range(47)],.016,wood,6)
                    for i in range(28):
                        t=rng.uniform(0,46)
                        n=radial(phase+t*.31)
                        leaflet(v,pt+n*.151+Z*(.22+t*.059),n,.095,olive,rng)
        for r in [10.978,13.012]:
            for i in range(26):
                a=-26+i*2
                b.beam(pos(a,r,7.687),pos(a+2,r,7.687),.148,.173,wood,Z)
        for i in range(29):
            a=-25.6+51.2*i/28;m=Rz(radians(a+a0))
            b.box(pos(a,12,7.827),(3.231,.094,.154),wood,m)
        # Climbing stems follow the top beams, a few sprays of flowers hang down.
        for j in range(11):
            a=rng.uniform(-25.,11.);r=rng.uniform(10.72,13.09)
            path=[pos(a+i*.487,r+.18*sin(.32*i+j),7.93+.039*sin(.41*i)) for i in range(29)]
            v.path(path,.017,wood,6)
            for t,p in enumerate(path):
                for h in range(5):
                    n=radial(rng.random()*tau)
                    leaflet(v,p+n*rng.uniform(.031,.19),unit(Z*.6+n),rng.uniform(.079,.143),tint(olive,rng.uniform(.75,1.8)),rng)
                if rng.random()<.082:
                    length=rng.uniform(.243,.51);p+=radial(radians(a0+a+t*.48))*.027
                    v.tube(p,p-Z*length,.006,olive,5,.003)
                    for i in range(17):
                        n=radial(i*2.4)
                        floret(v,p-Z*length*i/17+n*.031,n,.052*(1-i*.031),petal(.416,.19,.591),rng)
    b.finish(.005);v.finish()
def trim(c,a,b,h0,h1,wid,high,col,rng):
    # Clipped foliage on a sloped retaining edge. Vary the silhouette with individual folded leaves.
    t=V((b[0]-a[0],b[1]-a[1],0));length=t.length;d=t.normalized();n=Z.cross(d)
    v=[]
    for pp,z in [(a,h0),(b,h1)]:
        p=V((*pp,z))
        v.append([p+n*x*wid+Z*y*high for x,y in [(-.47,-.06),(.47,-.06),(.5,.914),(.409,1.),(-.409,1.),(-.5,.914)]])
    c.loft(v,tint(col,.512))
    # Round the cut ends. The interior segments overlap and remain densely leafed.
    for pp,z in [(a,h0),(b,h1)]:
        p=V((*pp,z))+Z*.51*high
        for dz in [-.192,.155]:
            shrub(c,p+Z*dz*high,(wid*.548,wid*.548,high*.364),tint(col,.926),rng,52)
    for i in range(int((wid+2*high)*length*92)+1):
        f=rng.random();p=V((*a,h0+f*(h1-h0)))+t*f
        s=rng.uniform(-high,high+wid)
        if 0<s<wid:q=p+n*(s-wid/2)+Z*high;axis=Z
        elif s<=0:q=p-n*(wid/2)-Z*s;axis=-n
        else:q=p+n*(wid/2)+Z*(s-wid);axis=n
        u=tint(col,rng.uniform(.54,1.32)*(.94 if s<0 or s>wid else 1.141))
        q+=axis*rng.uniform(-.014,.032)
        if i%3==0:c.ball(q,(.068,.065,.048),u,5,2)
        leaflet(c,q,unit(axis+Z*.23),rng.uniform(.048,.085),u,rng)
def portal():
    spec=[(-4.6,'践新道强技能精工塑人'),(4.6,'实演练尚力行匠心培育')]
    for j,(x,line) in enumerate(spec):
        for i,s in enumerate(line):
            label('Arch_Inscription_%d%02d'%(j,i),G,s,w(x,-2.981,12.96-i*.656),.483,.481,L@(-Y),gold,.033)
    rng=random.Random(221)
    b=Batch('Arch_Hedges',G,Q,L);c=Batch('Arch_Seams',G,Q,L)
    for sign in [-1,1]:
        points=[(sign*x,y)for x,y in [(3.958,-3.12),(3.948,-6),(3.876,-9.2),(3.832,-11.79),(3.83,-13.562),(3.976,-14.67),(4.81,-15.48)]]
        if sign>0:points+=[(7.92,-15.936),(11.27,-16.016)]
        for a,d in zip(points,points[1:]):
            z=ground(*a);h=ground(*d)
            trim(b,a,d,z,h,.645,.731,chart if sign>0 else lime,rng)
            p=V((*a,z));r=V((*d,h));cross=unit(Z.cross(r-p))*(-sign)*.44
            c.beam(p+cross,r+cross,.158,.304,stone,Z)
            if a!=points[0]:
                u=V((*points[points.index(a)-1],0))
                prev=(V((*a,0))-u)
                n=unit(Z.cross(prev))*(-sign)*.44
                c.beam(p+n-unit(prev)*.049,p+cross+unit(r-p)*.049,.159,.301,stone,Z)
        if sign>0:
            for x,y,r,t in [(4.314,-6.1,4.309,-10.17),(4.309,-10.17,4.319,-13.53),(4.319,-13.53,4.914,-14.51),(4.914,-14.51,7.71,-14.96),(7.71,-14.96,11.14,-15.)]:
                trim(b,(x,y),(r,t),ground(x,y),ground(r,t),.694,.89,olive,rng)
    b.finish();c.finish(.007)
    return spec
def plants():
    moved=[];roots=[]
    for k,x,y in [('Tree_St_0123',-10.45,-15.18),('Tree_St_0075',13.08,-15.48)]:
        o=B.objects[k];p=o.location.copy();assert not o.parent
        pt=w(x,y,p.z-height(p.x,p.y)+ground(x,y));o.location=pt
        moved.append(dict(name=k,old=list(p),now=list(pt)))
    src=B.objects['Palm_Ax_002']
    for s,x in enumerate([-1,1]):
        for j,(d,y,sz,angle)in enumerate([(5.918,-6.332,1.02,1.126),(5.864,-10.249,1.105,4.331),(4.949,-13.279,1.201,2.775),(8.681,-7.485,1.071,4.59)]):
            if j==3 and s==0:continue
            if s==0 and j==1:y=-9.334
            if s==0 and j==2:y=-12.481;d=6.179
            o=B.objects.new('P10_Arch_Palm_%d%d'%(s,j),src.data)
            group(G).objects.link(o)
            p=w(x*d,y,ground(x*d,y)-.026)
            o.location=p;o.scale=(sz*.864,sz*.864,sz);o.rotation_euler.z=angle+s*2.485
            roots.append(dict(name=o.name,origin=list(p),source=src.name))
    # Keep both original grass tufts. The P09 ray hits two new narrow edging stones.
    shift={}
    o=B.objects['P07_Live_Grass']
    for i,x,y in [(5297,-6.684,-8.906),(5654,6.618,-8.267)]:
        q=o.matrix_world@o.data.vertices[i].co
        assert (q-w(-3.53 if i==5297 else 3.29,-9.64 if i==5297 else -12.37,q.z)).length<.03
        shift[i]=w(x,y,q.z-height(q.x,q.y)+ground(x,y))
    return moved,roots,foliage_move({o.name:shift})
def sculpture():
    # Front-faced hand-dressed boulder. Preserve the photographed four-character handwriting.
    x=7.61;y=-12.296
    o=w(x,y,ground(x,y));r=L@Rz(-.187)
    b=Batch('Arch_PracticeStone',G,o,r);p=Batch('Arch_Handwriting',G,o,r)
    outline=[(-1.866,-.535),(-2.043,.039),(-2.047,.78),(-1.841,1.511),(-1.525,1.768),(-.867,1.817),(-.21,1.913),(.628,1.852),(1.435,1.741),(1.832,1.506),(2.01,.932),(2.083,.446),(1.936,-.471)]
    rng=random.Random(1789);rings=[]
    for v,f in [(-.562,.887),(-.501,.958),(-.193,1.),(.205,.979),(.513,.913),(.681,.742)]:
        rings.append([V((a*f,v if v<-.54 else v+rng.uniform(-.055,.055),.625+(h-.625)*f+(rng.uniform(-.049,.039) if v>-.492 else 0))) for a,h in outline])
    b.loft(rings,'MAT_Stone_Monument',True,True)
    trace(p,np.load(S/'stone_relief.npz'),'stone',(0,-.562,1.033),3.074,.94,I,scarlet)
    b.finish(.043);p.finish()
    # A paired fruit sculpture. The round cut face is modelled, down to the individual arils.
    x=-6.368;y=-14.148
    r=L@Rz(.143);o=w(x,y,ground(x,y));b=Batch('Arch_Unity',G,o,r)
    b.box((0,0,.093),(3.062,1.236,.911),dark)
    b.box((0,0,.566),(3.104,1.251,.071),basegray)
    red=coat(.791,.012,.024)
    for sign in [-1,1]:
        c=V((sign*.629,0,1.104));rr=.618
        if sign==1:b.ball(c,(rr,rr,rr*.926),red,45,26)
        else:
            rings=[]
            for j in range(27):
                a=-.781+(pi/2-.042+.781)*j/26
                rings.append([c+V((rr*cos(a)*cos(tau*i/46),rr*sin(a),-rr*.926*cos(a)*sin(tau*i/46))) for i in range(46)])
            b.loft(rings,red,True,True)
            b.tube(c-Y*.444,c-Y*.43,.433,cream,48)
            b.tube(c-Y*.45,c-Y*.442,.395,coat(.291,.01,.027),48)
            for i in range(59):
                a=2.39996*i;d=.352*sqrt(i/58)
                b.ball(c+V((d*cos(a),-.452,d*sin(a))),(.053,.041,.052),coat(rng.uniform(.353,.626),.004,.022),8,5)
        for i in range(6):
            a=tau*i/6+.1;u=radial(a)
            b.tube(c+Z*.535+u*.059,c+Z*.776+u*.137,.09,red,8,.011)
        b.tube(c+Z*.51,c+Z*.702,.118,red,13,.085)
    b.finish(.01)
    for i,(txt,width)in enumerate([('各族人民要像石榴籽一样',2.821),('紧紧拥抱在一起',1.793)]):
        label('Arch_Unity_%d'%i,G,txt,o+r@V((0,-.624,.407-i*.206)),width,.169,r@(-Y),red,.014)
    return list(o)
def make():
    pergola()
    spec=portal()
    moves,planted,grasses=plants()
    origin=sculpture()
    return dict(source=['05','06','30','54','s_3623731','s_3623724'],arch=list(Q),rotate_deg=15.1,
        inscription_reference='https://nnfx.glut.edu.cn/info/1024/6965.htm',text=spec,pergolas=2,retained_trees=moves,
        palms=planted,grasses=grasses,unity=origin)