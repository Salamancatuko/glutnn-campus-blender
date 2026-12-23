"""Six-column Feimeng pavilion on the retained base, at the existing three path heads."""
from kit10 import *
from plant10 import shrub
G='Feimeng pavilion'
P=V((304.,-129.,0.))
F=.385
BEARING=radians(-68)
TREAD=-.417
def trace(b,relief,name,center,w,h,r,m):
    v=relief[name];f=relief[name+'_f'];e=relief[name+'_e']
    points=[V(center)+r@V((float(u)*w,y,float(z)*h)) for y in [-.007,.002]for u,z in v]
    n=len(v);faces=[tuple(j)for j in f]+[tuple(n+i for i in j[::-1])for j in f]
    faces.extend([(j,i,i+n,j+n)for i,j in e])
    b.add(points,faces,m)
def foundation():
    # Previous visual blockers around the approach were part of the single pavilion mesh.
    old=B.objects['Env_Feimeng_Pavilion']
    keep=[j for j in range(2,18)]
    assert len(old.data.vertices)==752 and min(old.data.vertices[i].co.z for i in keep)<-2.
    orig=replace_part(old.name,[k for k in range(752) if k not in keep])
    assert len(orig.data.polygons)>=10
    apron=Batch('Pavilion_Terrace',G,P)
    apron.tube((0,0,-.825),(0,0,TREAD),4.895,concrete,88,sm=False)
    apron.ring((0,0,0),4.71,4.9,TREAD-.115,TREAD+.004,stone,88)
    # Fill the outside of the bend where the southeast spoke meets the apron.
    # Taper the stone lip between existing path height and platform.
    fan=[]
    for j in range(21):
        f=j/20
        arm=radial(radians(-69+31*f))
        d=4.89+.672*sin(pi*f)**1.16
        fan.append([arm*s+Z*h for s,h in [(4.696,-.657),(4.696,-.426),(d,-.43-.032*sin(pi*f)),(d,-.657)]])
    apron.loft(fan,stone)
    apron.tube((0,0,TREAD-.19),(0,0,F-.054),2.633,stone,6,sm=False,ang=BEARING+pi/6)
    apron.tube((0,0,F-.058),(0,0,F),2.662,concrete,6,sm=False,ang=BEARING+pi/6)
    pad=cos(pi/6)*2.662
    land=Batch('Pavilion_Banks',G,P)
    step=Batch('Pavilion_Stairs',G,P)
    plants=Batch('Pavilion_Azaleas',G,P);rng=random.Random(1748)
    riser=(F-TREAD)/5
    for i in range(3):
        a=BEARING+i*tau/3;f=radial(a);u=tangent(a);r=Rz(a)
        # Four intermediate treads and then the finished platform as the fifth.
        for j in range(4):
            z1=F-(4-j)*riser
            d=pad+(3.5-j)*.338
            p=d*f
            step.box(p+Z*((z1+TREAD)/2-.043),(.349,1.804,z1-TREAD+.086),stone,r)
            step.box(p+Z*(z1-.017),(.369,1.824,.043),concrete,r)
            for line in [.087,.114,.141]:
                step.box(p+f*line+Z*(z1+.005),(.007,1.712,.0028),basegray,r)
        # Grass-covered slopes between the approaches. Avoid all three clear widths.
        pts=[];faces=[];n=42;rows=6
        def bank(t,rho,sub=0):
            phi=a+math.asin(min(1.,.91/rho))+(tau/3-2*math.asin(min(1.,.91/rho)))*t
            w=min(1.,max(0.,(rho-2.34)/1.99))
            z0=F-.076-.746*w**1.23
            if t<.118 or t>.882:
                edge=min(t,1-t)/.118
                cap=F-.095-.68*min(1.,max(0.,(rho-2.24)/1.43))
                z0=cap*(1-edge)+z0*edge
            return radial(phi)*rho+Z*(z0+sub)
        for j in range(rows+1):
            for k in range(n+1):
                p=bank(k/n,2.205+(4.31-2.205)*j/rows);pts.append(p)
                if j and k:
                    h=len(pts)-1;faces.append((h-n-2,h-1,h,h-n-1))
        # Close the soil volume down into the terrace.
        boundary=list(range(n,-1,-1))+[(h+1)*(n+1)for h in range(rows)]+list(range(rows*(n+1)+1,(rows+1)*(n+1)))+[h*(n+1)+n for h in range(rows-1,0,-1)]
        lo=len(pts)
        pts.extend([V((pts[i].x,pts[i].y,TREAD-.08)) for i in boundary])
        for j,k in enumerate(boundary):
            prev=(j-1)%len(boundary);faces.append((boundary[prev],lo+prev,lo+j,k))
        faces.append(tuple(reversed(range(lo,len(pts)))))
        land.add(pts,faces,'grass_campus')
        for j,(t,d,s) in enumerate([(.18,2.856,.49),(.44,3.26,.55),(.728,3.111,.54),(.876,3.918,.426),(.278,3.975,.358)]):
            loc=bank(t,d)+Z*(s*.552)
            shrub(plants,loc,(s,s,s*.944),purple if (j+i)%3 else olive,rng,198,[pink,petal(.68,.073,.204),petal(.88,.283,.443)],.253)
    apron.finish(.006);step.finish(.004);land.finish();plants.finish()
    return pad
def produce_roof():
    # A section of the eave is a sagging arc. Each tile course and ceramic ridge follows the section.
    roofbase=Batch('Pavilion_Eaves',G,P);tile=Batch('Pavilion_Tiles',G,P)
    crown=Batch('Pavilion_Finial',G,P)
    r=3.976
    def roofpt(a,u,t,offset=0):
        q=radial(a)*cos(pi/6)+tangent(a)*(u*.5)
        h=4.245+1.531*max(0.,1-t)**2.33+.554*t**2.62*abs(u)**2.42+.056*(1-t)
        return q*(t*r)+Z*(h+offset)
    for i in range(6):
        a=BEARING+i*tau/6
        rings=[]
        for j in range(18):
            t=.024+.976*j/17
            top=[roofpt(a,(k-18)/18,t) for k in range(37)]
            rings.append([p-Z*.168 for p in top]+list(reversed(top)))
        # The local section runs along the positive tangent and then up.
        roofbase.loft(rings,cream)
        # Stepped edges of the individual tile courses between the cap ridges.
        for j in range(17):
            s=.036+.964*j/17;t=.036+.964*(j+1)/17
            p=[];f=[]
            for k in range(57):
                u=(k-28)/28
                for tm,z in ((s,.009),(t,.047),(t,.001)):
                    p.append(roofpt(a,u,tm,z))
                if k:
                    h=3*k;f.extend([(h-3,h-2,h+1,h),(h-2,h-1,h+2,h+1)])
            tile.add(p,f,roof)
        # Long rounded channels, tips and visible ridge caps, with a slight upward curl.
        for j in range(-12,13):
            u=j/13
            top=[roofpt(a,u,.1+.905*k/24,.052) for k in range(25)]
            tile.path(top,[.021+.043*k/24 for k in range(25)],'accent_orange',8)
            tile.tube(top[-1]-radial(a)*.023,top[-1]+radial(a)*.025,.064,roof,12)
            tile.tube(top[-1]+radial(a)*.025,top[-1]+radial(a)*.033,.041,sand,10)
        top=[roofpt(a,1.0,.015+.985*k/30,.093) for k in range(31)]
        vec=radial(a+pi/6)
        top.extend([top[-1]+vec*.088+Z*.092,top[-1]+vec*.132+Z*.23,top[-1]+vec*.121+Z*.313])
        crown.path(top,[.091]*31+[.084,.051,.019],'accent_orange',12)
        for k in range(2,31,2):
            crown.tube(top[k]-unit(top[k]-top[k-1])*.024,top[k]+unit(top[k]-top[k-1])*.024,.102,roof,12)
        arm=radial(a+pi/6)
        for w in [.067,-.067]:
            crown.beam(arm*2.01+Z*3.817+tangent(a+pi/6)*w,arm*3.796+Z*4.49+tangent(a+pi/6)*w,.108,.157,white)
        crown.beam(arm*2.147+Z*3.813,arm*.072+Z*5.53,.109,.184,white)
    crown.tube((0,0,5.528),(0,0,6.265),.203,'accent_orange',24,.046)
    for k in range(3):
        crown.ball((0,0,5.929+k*.121),(.153-.021*k,.153-.021*k,.091),roof,22,10)
    crown.tube((0,0,6.238),(0,0,6.397),.056,'accent_orange',18,.04)
    crown.ball((0,0,6.402),(.059,.059,.044),roof,18,10)
    roofbase.finish();tile.finish();crown.finish()
def structure():
    c=Batch('Pavilion_Columns',G,P);chairs=Batch('Pavilion_StoneBenches',G,P)
    q=Batch('Pavilion_Tablets',G,P);strokes=Batch('Pavilion_Calligraphy',G,P)
    relief=np.load(S/'pavilion_relief.npz')
    # Orient the main inscription and the two flank panels to the existing SE approach.
    for i in range(6):
        a=BEARING+tau*i/6;d=radial(a);u=tangent(a);r=Rz(a)
        p=radial(a+pi/6)*2.154
        c.tube(p+Z*F,p+Z*3.972,.157,white,28,.143)
        c.tube(p+Z*F,p+Z*(F+.069),.178,cream,24)
        c.box(p+Z*3.934,(.37,.383,.176),white,r)
        c.box(d*1.869+Z*3.929,(.285,2.191,.295),white,r)
        c.box(d*2.404+Z*3.981,(.143,2.825,.143),cream,r)
        for side in (-1,1):
            p1=p+Z*3.882+u*(side*.049)
            c.beam(p1,p1+d*.843+Z*.211,.128,.117,white)
        if i%2==1:
            # Granite bench with a pitched back, open underneath. Leave the facing bays clear.
            c0=d*1.648
            chairs.box(c0+Z*(F+.46),(.478,1.694,.064),stone,r)
            chairs.box(c0+d*.211+Z*(F+.749),(.083,1.707,.435),stone,r@Ry(.123))
            for s in (-1,1):
                center=c0+u*s*.707
                chairs.box(center+Z*(F+.219),(.429,.084,.444),stone,r)
                chairs.beam(center+Z*(F+.404)+d*.176,center+Z*(F+.976)+d*.237,.076,.129,stone)
        elif i==0:
            m=Rz(a+pi/2);center=d*2.146+Z*3.741
            q.box(center,(1.237,.148,.487),wood,m)
            trace(strokes,relief,'main',center+d*.075,1.204,.473,m,gold)
            for side,name in [(-1,'left'),(1,'right')]:
                c0=d*(1.865+.177)+u*(side*1.077)+Z*2.233
                q.box(c0,(.356,.068,2.85),wood,m)
                trace(strokes,relief,name,c0+d*.034,.35,2.829,m,coat(.028,.262,.203))
    c.finish(.006);chairs.finish(.008);q.finish(.005);strokes.finish()
def make():
    p=foundation()
    structure();produce_roof()
    return dict(source=['35','s_3623734'],origin=list(P),columns=6,roof_sectors=6,benches=3,step_height=(F-TREAD)/5,
        floor_m=F,pad_apothem=p,apron=TREAD,entries_deg=[-68,52,172],inscriptions=['main','left','right'])