"""Local findings from the P10 panorama review. Stone table and four seats in s_3623734/l.
Training portal tile verges, topiary, storm water return pipes and underside trim in #05 and 3623724/l+r.
"""
from plant10 import *
def table():
    G='Feimeng pavilion'
    P=V((311.26,-133.761,0.));rot=Rz(radians(29.))
    def pos(x,y):return P+rot@V((x,y,0))
    def top(x,y):
        p=pos(x,y)
        return max(height(p.x,p.y,'Env_Feimeng_Walkway'),height(p.x,p.y)+.069)
    moved={}
    for layer in ['GN_Grass','GN_Shrub','P07_Live_Grass','P07_Live_Shrub']:
        o=B.objects[layer]
        for v in o.data.vertices:
            real=o.matrix_world@v.co
            if (real-P).length>6:continue
            x,y,z=rot.transposed()@(real-P)
            border=.82 if 'Shrub' in layer else .249
            if abs(x)<1.97+border and -3.697-border<y<1.753+border:
                px,py,pz=real
                q=pos(x*.997,y*.73+6.464)+V((4.23,.829,0.))
                assert hypot(q.x-304.,q.y+129.)>6.98
                assert height(q.x,q.y,'Env_Feimeng_Walkway')<-500
                moved.setdefault(layer,{})[v.index]=[q.x,q.y,height(q.x,q.y)+pz-height(px,py)]
    changes=foliage_move(moved)
    b=Batch('Pavilion_TeaPad',G,P,rot)
    t=Batch('Pavilion_TeaSet',G,P,rot)
    # Follow the original embankment and meet its walking surface. No change to the water or shore profile.
    xx=[-1.914,-1.743,-1.162,-.581,0,.581,1.162,1.743,1.914]
    yy=[-2.931,-2.459,-1.967,-1.475,-.983,-.491,0,.491,.983,1.474,1.636]
    for i in range(len(xx)-1):
        for j in range(len(yy)-1):
            v=[V((x,y,top(x,y)+.006))for x,y in [(xx[i],yy[j]),(xx[i+1],yy[j]),(xx[i+1],yy[j+1]),(xx[i],yy[j+1])]]
            # A small bevel catches the joints and avoids a visible hovering edge.
            b.loft([[p-Z*.177 for p in v],v],stone if i in (0,7) or j==9 else concrete)
    b.finish(.0028)
    def disk(x,y,z1,z2,r1,r2,m):
        t.tube((x,y,z1),(x,y,z2),r1,m,32,r2)
    z=top(0,0)+.006
    granite='MAT_Stone_Monument'
    for u,v,r,s,m in [(-.105,.089,.214,.212,stone),(.077,.579,.182,.141,granite),(.574,.626,.172,.211,granite),(.617,.663,.216,.218,stone),(.662,.733,.527,.532,granite),(.731,.758,.534,.528,stone),(.754,.786,.532,.52,granite)]:
        disk(0,0,z+u,z+v,r,s,m)
    for j in range(4):
        a=radians(34)+j*pi/2
        x=.964*cos(a);y=.964*sin(a);h=top(x,y)+.005
        for u,v,r,s,m in [(-.06,.217,.155,.156,granite),(.212,.242,.145,.145,basegray),(.239,.361,.155,.156,granite),(.359,.416,.165,.163,stone),(.414,.436,.161,.158,granite)]:
            disk(x,y,h+u,h+v,r,s,m)
    t.finish(.003)
    return dict(origin=[P.x,P.y,z],seats=4,table_diameter=1.068,table_height=.786,scatters=changes,access=[list(pos(.004,t).xy)for t in (-3.349,-2.143,-1.359)])
def east():
    G='Practical training court'
    data=[]
    for j,(x,y,az,base,side) in enumerate([(484.35,-89.32,-2.,0.,-1),(484.91,-141.58,15.1,-.67,1)]):
        Q=V((x,y,base));L=Rz(radians(az))
        b=Batch('Court_TileEnds_'+str(j),G,Q,L)
        t=Batch('Court_Gutters_'+str(j),G,Q,L)
        h=Batch('Court_Topiary_'+str(j),G,Q,L)
        rng=random.Random(3913+j)
        # Both faces have a tiled lip, soft drip moulding and white-beam band.
        for s in (-1,1):
            for i in range(76):
                u=-5.831+i*11.662/75
                p=V((u,s*3.439,19.983))
                b.tube(p,p+V((0,-s*.873,.337)),.074,roof,10,.071)
                b.tube(p+Y*(s*.026),p-Y*(s*.029),.079,roof,12)
                b.tube(p+Y*(s*.033),p+Y*(s*.026),.051,brick,10)
            b.box((0,s*3.433,19.891),(11.764,.125,.107),white)
            b.box((0,s*2.868,19.454),(11.233,.205,.144),cream)
            b.box((0,s*2.771,16.224),(11.587,.155,.13),brick)
            b.box((0,s*2.378,16.364),(9.875,.135,.26),cream)
            u=-s*4.688
            v=V((u,s*2.431,16.495))
            pp=[v,v+Z*2.116,v+Z*2.211+X*s*.115,v+Z*2.239+X*s*.663,v+Z*2.317+X*s*.721,v+Z*2.939+X*s*.721]
            t.path(pp,.058,white,12)
            for d in [.298,1.792]:t.tube(v+Z*(d-.026),v+Z*(d+.026),.069,metal,10)
            for u in [-4.87,-1.515,1.515,4.87]:
                b.box((u,s*1.012,19.264),(.193,2.125,.163),cream)
        # The 6.96 m primary passage stays open through the entire arch. Match the crown of its soffit.
        for n in [-1,1]:
            pts=[V((3.48*cos(u),n*2.197,12.55+1.81*sin(u)))for u in np.linspace(0,pi,40)]
            t.path(pts,.076,cream,8)
        for x0 in (-2.06,2.06):
            z0=10.661+.028*x0
            t.tube((x0,0,z0+.469),(x0,0,z0-.036),.016,dark,10)
            t.tube((x0,0,z0-.058),(x0,0,z0+.021),.091,white,12)
            t.ball((x0,0,z0-.055),(.063,.063,.045),'MAT_Lamp_Glow',12,6)
        b.finish(.003);t.finish(.002)
        for d in (-1,1):
            a=V((d*5.68,side*4.546,0))
            p=Q+L@a
            z=height(p.x,p.y)-Q.z
            c=a+Z*z
            h.tube(c-Z*.199,c+Z*2.116,.068,'MAT_Tree_Trunk',9,.025)
            for i,(sz,w0,z0)in enumerate([(.726,-.157,.895),(.659,.181,1.507),(.498,-.089,2.141)]):
                mid=c+V((w0,.083*i,z0))
                h.beam(c+Z*(z0-.263),mid,.035,.04,'MAT_Tree_Trunk')
                shrub(h,mid,(sz,sz,.366),tint(olive,.618+i*.146),rng,172)
            for i in range(5):
                p=a+X*(d*(i-1)*.461)+Y*(side*.613)
                q=Q+L@p;z=height(q.x,q.y)-Q.z
                p.z=z+.297
                shrub(h,p,(.417,.441,.403),tint(olive,.87),rng,89,[pink]if i%2 else None,.151)
        h.finish()
        data.append(dict(center=list(Q),rotation=az,verge_tiles=152))
    return data
def make():return dict(source=['05','s_3623724','s_3623734'],tea=table(),bridges=east())