"""The stone book, the adjoining bamboo and the paths NW of the Duxing laboratory block.
Sources are the school's photo 50, s_3623712/r+b (the book) and /l+f (western gable),
s_3623730/l (aerial context) and the project ground map. The location is an estimate.
"""
from kit10 import *
from plant10 import shrub,foliage_move
from waterside10 import light
G='Bamboo garden'
survey=js(O/'book_fit.json')
P=V((*survey['adopted_xy_m'],0));R=survey['adopted_radius_m']
A=Rz(radians(21.0))
def pos(x,y):
    c=P+A@V((x,y,0));return c.x,c.y
def surface(x,y):return height(P.x+x,P.y+y)
def cubic(a,b,c,d,n):
    return [a*(1-t)**3+b*3*t*(1-t)**2+c*3*t*t*(1-t)+d*t**3 for t in [i/n for i in range(n+1)]]
def walks():
    # The split approach connects both ends to the existing P08 north walk. No road intersections.
    sw=V((*pos(0,-R),0))
    ne=P+radial(.324)*R
    curves=[
        cubic(sw,V((376.696,-34.343,0)),V((383.415,-34.31,0)),V((387.261,-37.983,0)),48)[:-1]+
        cubic(V((387.261,-37.983,0)),V((388.9,-39.7,0)),V((389.74,-41.05,0)),V((389.927,-42.773,0)),15),
        cubic(ne,V((384.121,-15.0,0)),V((390.1,-23.632,0)),V((394.723,-26.558,0)),54)[:-1]+
        cubic(V((394.723,-26.558,0)),V((401.274,-30.708,0)),V((408.881,-32.511,0)),V((409.22,-42.338,0)),60)]
    out=[]
    for idx in range(3):
        closed=idx==0
        if closed:
            line=[P+radial(radians(-69)+tau*i/144)*R for i in range(145)]
        else:line=curves[idx-1]
        b=Batch(['Book_Round','Book_South','Book_East'][idx],G,P)
        coords=[list(p.xy) for p in line]
        def top(p):
            # The concealed connection ends 9 mm below the round paving and the original straight path.
            return V((p.x-P.x,p.y-P.y,height(p.x,p.y)+([.079,.065,.065][idx])))
        cross=[]
        for j,p in enumerate(line):
            vec=tangent(radians(-69)+tau*j/144) if closed else unit(line[min(j+1,len(line)-1)]-line[max(j-1,0)])
            left=Z.cross(vec)
            loc=[-.976,-.804,-.401,0,.401,.804,.976] if closed else [-.949,-.757,-.382,0,.382,.757,.949]
            cross.append([top(p+left*dist) for dist in loc])
        for j,(row,nxt) in enumerate(zip(cross,cross[1:])):
            for i in range(6):
                pts=[row[i],nxt[i],nxt[i+1],row[i+1]]
                m=stone if i in (0,5) else concrete
                b.add(pts,[(0,1,2,3)],m)
                if i in (0,5):
                    v,w=(pts[:2] if i==0 else pts[2:])
                    b.add([v,v-Z*.178,w-Z*.178,w],[(0,1,2,3)],basegray)
                if j%(4 if closed else 2)==0:
                    a1,a2,a3,a4=pts
                    b.add([q+Z*.0012 for q in [a1,a1.lerp(a2,.024),a4.lerp(a3,.024),a4]],[(0,1,2,3)],stone)
        b.finish()
        out.append(coords)
    return out
def poetry():
    z=height(P.x,P.y);c=P+Z*z
    g=Batch('Book_Pages',G,c,A);r=Batch('Book_Verse',G,c,A)
    # Cross sections measured in the panographic image. Each page curls into the spine.
    w=1.741;d=1.036
    def profile(x):
        u=abs(x)/w
        if u<.352:
            return .54+.221*sqrt(max(0,1-((u-.352)/.352)**2))
        if u<.76:return .582+.179*.5*(1+cos((u-.352)/.408*pi))
        return .582-.012*(u-.76)/.24
    def top(x,y):return V((x,y,profile(x)+y*.064))
    for s in (-1,1):
        sections=[]
        for j in range(97):
            u=j/96;x=s*(.0015+w*u);a=top(x,-d);b=top(x,d)
            inset=.109+.066*max(0,(u-.86)/.14)
            sections.append([a,b,b+Y*.041-Z*.048,b+Y*.096-Z*(inset+.122),b+Y*.053-Z*(inset+.18),
                             a-Y*.053-Z*(inset+.18),a-Y*.096-Z*(inset+.122),a-Y*.041-Z*.048])
        if s>0:sections=[row[::-1] for row in sections]
        g.loft(sections,'MAT_Stone_Monument',True,True)
        foot=V((s*.789,0,.11))
        g.box(foot,(1.573,1.43,.352),basegray)
        g.box(foot+Z*.208,(1.27,1.494,.135),basegray)
    texts=np.load(S/'book_relief.npz')
    # The eight columns remain outlines. Fine strokes absent in the panorama are left unfilled.
    for j,x0 in enumerate([-1.49,-1.056,-.68,-.282,.31,.716,1.077,1.471]):
        name='line'+str(j)
        uv=texts[name];faces=texts[name+'_f'];ed=texts[name+'_e']
        v=[top(x0+float(u)*.269,float(y)*1.783)+Z*z1 for z1 in [-.0038,.0028] for u,y in uv]
        n=len(uv)
        f=[tuple(z[::-1])for z in faces]+[tuple(n+i for i in z)for z in faces]
        f.extend([(i,j,i+n,j+n)for i,j in ed])
        r.add(v,f,coat(.39,.009,.009))
    g.finish();r.finish()
    # Separate freestanding inscribed boulder on the far side of the walk.
    x,y=pos(.12,8.346);p=V((x,y,height(x,y)))
    g=Batch('Book_Monument',G,p,A)
    pts=[(-.597,-.061),(.402,-.061),(.536,.206),(.403,.344),(.508,.697),(.672,1.139),(.632,1.589),(.215,1.686),(-.041,1.998),(-.462,2.023),(-.713,1.724),(-.872,1.293),(-.638,.917),(-.651,.425)]
    rings=[]
    for dy,k in [(-.285,.874),(-.178,1.),(.031,1.082),(.287,.883),(.384,.653)]:
        rings.append([V((x*k,dy,.936+(z-.936)*k))for x,z in reversed(pts)])
    g.loft(rings,'MAT_Lake_BankStone',True,False);g.finish(.038)
    for i,(ch,x,z) in enumerate([('竹',-.34,1.632),('风',-.055,1.365),('诗',.193,1.001),('韵',-.164,.556)]):
        label('Book_Stone_'+str(i),G,ch,p+A@V((x,-.289,z)),.311,.272,A@(-Y),scarlet,.018)
    return dict(center=list(c),width=2*w,depth=d*2,columns=8,monument=list(p),estimated=True)
def bamboo(g,x,y,count,h0,lean,rng):
    # Segmented culms. Each branch carries two ranks of narrow, folded, pendulous blades.
    w=0
    for j in range(count):
        a=j*2.399963;d=radial(a)
        u=d*(.749*sqrt((j+.091)/count));u.x+=x;u.y+=y
        p=V((u.x,u.y,height(u.x,u.y)-.151))-g.p
        h=h0*rng.uniform(.637,1.19)
        r=rng.uniform(.027,.042)*h0/5.55
        primary=petal(rng.uniform(.118,.199),rng.uniform(.183,.263),rng.uniform(.019,.076))
        drift=d*rng.uniform(.418,1.026)+V((lean[0],lean[1],0))*rng.uniform(.496,1.163)
        def stalk(t):return p+Z*(h*t-.56*t**4)+drift*(t**2.52)+d*.181*t
        n=int(h/.333)
        for i in range(n):
            t=i/n;v=stalk(t);e=stalk(t+1/n)
            v1=unit(e-v)
            rad=r*(1-.84*t**2.37)
            g.tube(v,e,rad,primary,7,rad*.94)
            g.tube(v-v1*.011,v+v1*.016,rad*1.137,tint(primary,.653),7)
            if (t<.39 or i%2!=j%2 or (g.k=='P10_Book_Bamboo' and v.z-p.z<2.514)):continue
            for side in (-1,1):
                aa=i*1.973+j*1.385+rng.uniform(-.32,.32)
                f=radial(aa)*side;v2=tangent(aa)*side
                length=rng.uniform(.428,1.136)*(1.248-t*.527)
                mid=v+f*length*.562+Z*rng.uniform(.211,.416)
                tip=v+f*length+v2*.088+Z*.219
                g.path([v,mid,tip],[.014,.008,.002],primary,5)
                for k in range(15):
                    b=.084+k*.063
                    start=v.lerp(mid,b*2) if b<.5 else mid.lerp(tip,b*2.-1)
                    s=1 if k%2 else -1
                    vv=unit(f*.61+s*v2*rng.uniform(.48,1.21)+Z*rng.uniform(-.683,.479))
                    c=start+vv*rng.uniform(.146,.472)
                    w0=unit(Z.cross(vv))*rng.uniform(.019,.038)
                    middle=start.lerp(c,.435)+Z*rng.uniform(.037,.062)
                    c-=Z*rng.uniform(.016,.146)
                    m=tint(petal(.089,.178,.024),rng.uniform(.44,1.624))
                    g.add([start,middle+w0,c,middle-w0,middle+Z*.013],[(0,1,4),(1,2,4),(2,3,4),(3,0,4)],m,True)
                    w+=1
    return w
def green():
    rng=random.Random(6987)
    clumps=[(*pos(-3.772,8.835),14,5.65,(.78,-.153)),(*pos(3.037,8.01),16,5.453,(-1.716,.107)),
            (374.49,-33.318,16,5.416,(2.134,1.31)),(377.207,-27.785,18,6.86,(-2.534,-1.25)),
            (363.376,-23.945,11,4.943,(-.833,-.164)),(380.421,-28.573,11,4.201,(-.737,.017))]
    out=[]
    for j,grouping in enumerate([clumps,[(300.286,-121.701,12,6.53,(.599,.187)),(302.469,-121.351,11,7.12,(-.454,.29)),(304.744,-121.211,10,5.7,(.267,-.398))]]):
        g=Batch(['Book_Bamboo','Feimeng_Bamboo'][j],G if j==0 else 'Feimeng pavilion',P if not j else (304.,-129.,0.))
        blades=0
        for x,y,n,h,lean in grouping:blades+=bamboo(g,x,y,n,h,lean,rng)
        g.finish()
        out.append(dict(grove=g.k,centres=[q[:2]for q in grouping],culms=sum(q[2]for q in grouping),leaves=blades))
    g=Batch('Book_Grasses',G,P);r=Batch('Book_Pebbles',G,P)
    for j in range(86):
        a=rng.uniform(.683,2.675)
        d=radial(a);p=d*rng.uniform(7.746,8.072)
        p.z=surface(p.x,p.y)+.036
        r.ball(p,(rng.uniform(.09,.196),.139,rng.uniform(.096,.163)),basegray if j%3 else stone,7,4,Rz(a))
    for j in range(46):
        a=j*2.39996;d=radial(a)
        if j<18:
            p=d*rng.uniform(4.332,4.732)
            if p.y<0:continue
        else:
            p=radial(rng.uniform(.758,2.637))*rng.uniform(7.844,8.302)
        p.z=surface(p.x,p.y)-.021
        for t in range(36):
            f=radial(t*.1741);b=Z.cross(f)*.025
            dz=rng.uniform(.203,.453)
            c=p+f*.148+Z*dz
            q=p+f*rng.uniform(.282,.51)+Z*dz*.741
            g.add([p,c+b,q,c-b,c+Z*.029],[(0,1,4),(1,2,4),(2,3,4),(3,0,4)],tint(olive,rng.uniform(.54,1.488)),True)
    g.finish();r.finish()
    lights=Batch('Book_Lanterns',G,P)
    for x,y,a in [(379.21,-21.798,.99),(367.18,-26.966,2.834),(390.791,-20.41,-.681),(403.474,-33.862,-.789)]:
        light(lights,x,y,height(x,y),a)
    lights.finish(.003)
    return out
def make():
    # Replant the overlapping instanced trees in the nearest open grove. Retain their identities and offsets.
    moves={}
    for obj,j,x0,y0,x,y in [('P07_Live_Canopy',331,367.33,-9.54,363.46,-6.27),('P07_Live_Canopy',319,366.35,-22.10,359.55,-19.371),('P07_Live_Canopy',458,369.64,-15.65,370.191,-5.192),('P07_Live_Copse',221,373.89,-21.99,381.34,-12.861)]:
        o=B.objects[obj]
        u,v,h=o.matrix_world@o.data.vertices[j].co
        assert hypot(u-x0,v-y0)<.021
        moves.setdefault(obj,{})[j]=(x,y,height(x,y)+h-height(u,v))
    scatter=foliage_move(moves)
    routes=walks()
    return dict(source=['50','59','35','c07','s_3623712','s_3623730'],routes=routes,replanted=scatter,book=poetry(),bamboo=green(),lanterns=4)