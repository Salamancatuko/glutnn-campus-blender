"""Northern square and royal-palm walk, measured on the P09 site. Two tension structures
stand clear of the intersecting paths. No changes to the surrounding DEM or road faces.
"""
from plant10 import *
from gardens10 import trim
G='North garden square';H='Wisdom garden'
P=V((251,4,7.69491));PL=V((250.5,-49.,0))
def shade(i,x,y,a):
    base=P+V((x,y,0))
    R=Rz(a)
    b=Batch('Canopy_Mast_'+i,G,base,R)
    f=Batch('Canopy_Sails_'+i,G,base,R)
    high=V((0,.124,6.085))
    b.tube((0,0,-.062),(0,0,6.414),.115,white,18,.078)
    b.tube((0,0,.016),(0,0,.228),.19,metal,18,.133)
    b.tube((0,0,.001),(0,0,.045),.272,white,18)
    for zz,rr in [(5.73,.139),(6.1,.153),(6.223,.118),(6.308,.115)]:
        b.tube((0,0,zz),(0,0,zz+.054),rr,metal,14)
    b.tube((0,0,6.39),(0,0,6.721),.089,white,12,.017)
    corners=[]
    for k in range(4):
        d=radial(k*pi/2+pi/4)
        foot=d*3.14;top=d*3.684+Z*(2.459 if k%2 else 2.761)
        corners.append(top)
        for j in range(3):
            b.tube(foot-Z*.023+Z*(j*.048),foot+Z*(.026+j*.048),.18-j*.03,metal,12)
        b.tube(foot,top+unit(top-foot)*.291,.066,white,14,.043)
        b.ball(top,.093,metal,12,7)
        b.path([top,d*3.894+Z*1.478,d*4.069+Z*.14],.013,metal,5)
        b.tube(d*4.069-Z*.052,d*4.069+Z*.184,.039,metal,8)
        b.tube(d*4.069,d*4.069+Z*.05,.129,basegray,12)
        b.tube(top,high,.009,metal,5)
        for r0 in [3.14,4.069]:
            q=base+R@(d*r0)
            assert hypot(q.x-P.x,q.y-P.y)<10.34,(i,k,r0,q)
    # Edge cables have inward sag. The warp curves from a high compression ring to the eaves.
    for k in range(4):
        U,VV=corners[k],corners[(k+1)%4]
        n,m=19,24
        points=[];faces=[];cable=[]
        for j in range(m+1):
            t=j/m
            edge=U.lerp(VV,t)
            edge-=unit(V((edge.x,edge.y,0)))*(.736*sin(pi*t))
            edge-=Z*(.106*sin(pi*t))
            cable.append(edge)
            for l in range(n+1):
                u=l/n
                angle=pi*(k+t)/2+pi/4
                inner=radial(angle)*.117+Z*6.083
                q=inner.lerp(edge,u)
                q-=Z*(sin(pi*u)*(.662+.413*sin(pi*t)))
                points.append(q)
                if l and j:
                    ix=j*(n+1)+l
                    faces.append((ix-n-2,ix-n-1,ix,ix-1))
        f.add(points,faces,white,True)
        b.path(cable,.023,white,6)
        for row in [0,6,12,18]:
            b.path(points[row*(n+1):(row+1)*(n+1)],.009 if row else .018,white,5)
    b.finish();o=f.finish()
    sol=o.modifiers.new('Folded fabric edge','SOLIDIFY');sol.thickness=.008;sol.offset=0.
    seats=Batch('Canopy_Seats_'+i,G,base,R)
    for j in range(8):
        p=radial(j*tau/8)*1.593
        seats.tube(p-Z*.035,p+Z*.129,.146,basegray)
        seats.ball(p+Z*.235,(.241,.241,.235),basegray,22,12)
    seats.finish()
    return list(base)
def paving():
    t=Batch('Compass_Paving',G,P)
    t.tube((0,0,-.221),(0,0,.003),.271,concrete,40)
    t.ring((0,0,0),1.963,2.118,-.035,.004,sand,96)
    for j in range(4):
        R=Rz(j*pi/2)
        v=[R@V((x,y,z))for z in [-.014,.007]for x,y in [(0,0),(1.731,0),(.302,.302),(0,1.728)]]
        t.add(v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],'MAT_Plaza_RedBrick')
    for x in range(-10,11):
        for y in range(-10,11):
            if 2.58<hypot(x,y)*.965<10.15 and ((x+y)%2==0):
                t.box((x*.965,y*.965,-.015),(.145,.145,.037),stone)
    t.finish()
def whitewash(objects,g,name):
    # Follow the actual swept trunk section from the original P06 palm mesh.
    b=Batch(name,g,(250,-50,0) if g==H else (484,-152,0))
    for o in objects:
        z=o.data
        v = [z.vertices[i].co for i in range(132)]
        assert max(i.z for i in v)<1.6
        r=o.matrix_world
        strips=[]
        for i in range(11):
            row=v[i*11:(i+1)*11]
            c=sum(row,V((0,0,0)))/11
            assert i or abs(c.z+.2)<.05
            strips.append([r@(c+(p-c)*1.038)-b.p for p in row])
        b.loft(strips,white,False,True)
    b.finish()
def avenue():
    data=[];allpalms=[]
    src=B.objects['Palm_Ax_002']
    for i,side in enumerate([-1,1]):
        for j,(x,y,s)in enumerate([(6.287,-75.66,1.19),(6.287,-80.4,1.113),(6.287,-87.25,1.219),(12.89,-71.4,1.186),(12.89,-77.7,1.256),(16.89,-73.85,1.146)]):
            x=250.5+x*side
            z=height(x,y)
            assert 3.<z<4.15
            for k in ['Env_Huizhi_Paths','Env_Huizhi_Garden','Env_Road_MainAxis','Env_Road_Campus']:
                assert height(x,y,k)<-500,k
            obj=B.objects.new('P10_Huizhi_Palm_%d%d'%(i,j),src.data)
            group(H).objects.link(obj);obj.location=(x,y,z-.036)
            obj.scale=(s*.84,s*.84,s+.036*i);obj.rotation_euler.z=1.821*j+2.174*i
            data.append(dict(name=obj.name,origin=list(obj.location),source=src.name));allpalms.append(obj)
    C.view_layer.update()
    whitewash(allpalms+[o for o in B.objects if o.name.startswith('Palm_Hz_')],H,'Garden_Trunk_Lime')
    whitewash([o for o in B.objects if o.name.startswith('P10_Arch_Palm_')],'Practical training court','Court_Trunk_Lime')
    return data
def borders():
    g=Batch('Garden_Entry_Planting',H,PL);c=Batch('Garden_Path_Edges',H,PL)
    rng=random.Random(118)
    for i,sign in enumerate([-1,1]):
        for d,m in [(2.396,olive),(3.147,purple)]:
            x=d*sign
            for y in [-38,-35,-32,-29]:
                z1=height(250.5+x,y-49);z2=height(250.5+x,y-46)
                trim(g,(x,y),(x,y+3.002),z1,z2,.618,.544 if d<3 else .693,m,rng)
        for offset,ma in [(-8,chart),(8,purple)]:
            a0=radians(-90+(sign*45)+offset*.704)
            n=16
            for j in range(n):
                a=a0+radians(11.383)*(j/(n-1)-.5)
                d=radial(a);p=d*13.337
                z=height(p.x+250.5,p.y-49,'Env_Huizhi_Garden')
                if z<3.5:continue
                # Shallow terracotta pots mark the two outer edges of the square.
                c.tube(p+Z*(z-.012),p+Z*(z+.188),.096,brick,10,.148)
                c.tube(p+Z*(z+.165),p+Z*(z+.207),.159,brick,10)
                shrub(g,p+Z*(z+.284),(.163,.161,.157),ma,rng,27,[pink,petal(.922,.081,.071)] if ma==purple else None,.204)
    g.finish();c.finish()
def make():
    p=[shade('W',-4.599,4.081,.064),shade('E',4.599,4.081,-.064)]
    paving();planted=avenue();borders()
    return dict(source=['06','30','c10','c11','c12','c16','s_3623731'],mast_origin=p,ring_seats=16,new_palms=planted,central_medallion=list(P))
