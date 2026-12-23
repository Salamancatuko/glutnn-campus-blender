"""Blender-only construction of steps, capstones, supports and handrail returns."""
from kit8 import *
group9='P09 • Steps and retaining edges'
def prism(b,x0,x1,y0,y1,za,zb,zc,zd,k):
    # End pairs are bottom and top at each end. The top is planar.
    vv=[b._new_vert(p) for p in ((x0,y0,za),(x1,y0,zb),(x1,y1,zb),(x0,y1,za),
            (x0,y0,zc),(x1,y0,zd),(x1,y1,zd),(x0,y1,zc))]
    i=b.mat_idx(k)
    for t in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
        b._make_face(tuple(vv[j] for j in t),i)
def rail(b,profile,y):
    for h,r,key in [(.93,.037,ss),(.49,.019,metal)]:
        for (x,z),(xx,zz) in zip(profile,profile[1:]):
            tube(b,(x,y,z+h),(xx,y,zz+h),r,key,10)
    posts=[]
    for (x,z),(xx,zz) in zip(profile,profile[1:]):
        n=max(1,int(math.ceil((xx-x)/1.30)))
        for i in range(n):
            if posts and abs(x+(xx-x)*i/n-posts[-1][0])<.70:continue
            posts.append((x+(xx-x)*i/n,z+(zz-z)*i/n))
    if posts and profile[-1][0]-posts[-1][0]<.46:posts.pop()
    posts.append(profile[-1])
    for x,z in posts:
        tube(b,(x,y,z-.075),(x,y,z+.935),.032,metal,9)
        tube(b,(x,y,z-.032),(x,y,z+.077),.06,ss,10)
def flight(f):
    p,q=np.array(f['p']),np.array(f['q']);dx,dy=q-p
    L=np.linalg.norm(q-p);w=f['width'];n=f['steps'];rest=f['mid']
    z0,z1=f['lower'],f['upper'];rise=(z1-z0)/n
    depth=(L-rest)/(n-1-bool(rest));lib=f['key']=='Library'
    b=BuildingBM();s=BuildingBM()
    phi=math.degrees(math.atan2(dy,dx))
    with b.wing(*p,phi),s.wing(*p,phi):
        x=0.;profile=[(-.245,z0+.054),(.0,z0+rise)]
        for j in range(n-1):
            span=rest if rest and j==n//2-1 else depth
            top=z0+(j+1)*rise
            bottom=(z0-.58 if lib else top-.66)
            b.box((span+.001,w,top-bottom-.045),(x+span/2,0.,(top-.045+bottom)/2),base)
            b.box((span-.001,w+.008,.053),(x+span/2,0.,top-.0265),st if span<1. else con)
            # Narrow non-slip groove, no duplicate material slots.
            b.box((.024,w-.13,.003),(x+.052,0.,top+.001),base)
            if span>1.:profile.extend([(x,top),(x+span,top)])
            x+=span
        assert abs(x-L)<.0001
        profile.extend([(L,z1),(L+.245,z1)])
        # The top landing forms the last riser, not an extra step.
        b.box((.103,w,.42),(L+.049,0,z1-.423/2-.009),base)
        for side in (-1.,1.):
            y=side*(w/2+.085)
            for (a,za),(c,zc) in zip(profile,profile[1:]):
                if f['key']=='C11' and (a<-.01 or c>L+.01):continue
                ba,bc=(z0-.57,z0-.57) if lib else (za-.74,zc-.74)
                aa,ac=(z1+.075,z1+.075) if lib and side<0 else (za+.035,zc+.035)
                prism(s,a,c,y-.087,y+.087,ba,bc,aa,ac,base)
                prism(s,a,c,y-.103,y+.103,aa,ac,aa+.056,ac+.056,st)
            if f['key']!='C11':rail(s,profile,side*(w*.5-.026))
        if lib:
            # The short flight runs along the bank. Keep the uphill earth behind
            # the lower landing and guard the downhill side of the top landing.
            for side,lo,hi in [(1.,L+.244,L+2.47),(-1.,-2.48,-.244)]:
                y=side*(w/2+.085)
                prism(s,lo,hi,y-.105,y+.105,z0-.55,z0-.55,z1+.035,z1+.035,base)
                prism(s,lo,hi,y-.120,y+.120,z1+.035,z1+.035,z1+.092,z1+.092,st)
                rail(s,[(lo,z1),(hi,z1)],y)
                end=hi if side>0 else lo
                y0,y1=(-1.14,1.14)
                prism(s,end-.09,end+.09,y0,y1,z0-.43,z0-.43,z1+.042,z1+.042,st)
                if side>0:
                    for z in [z1+.54,z1+.94]:tube(s,(end,y0,z),(end,y1,z),.031,ss,10)
                    for yy in (y0,0.,y1):tube(s,(end,yy,z1),(end,yy,z1+.94),.036,metal,8)
    o=publish_mesh(b,'P09_Stair_'+f['key'],group9)
    o['P09_risers']=n;o['P09_rise']=float(rise)
    publish_mesh(s,'P09_Guards_'+f['key'],group9)
def buildstairs(rows):
    for f in rows:flight(f)

def corner_guard():
    # Sample the finished footway, including the slope at both returns.
    o=get('P09_Walk_Hill');top=triangles(o)[:o['P09_top_triangles']]
    q=BVHTree.FromPolygons(world(o).tolist(),top.tolist(),all_triangles=True)
    path=[(93.89,141.13),(93.89,136.16),(93.68,135.62),(92.19,134.00),(91.56,133.72),(84.89,133.72)]
    pts=[]
    for p,r in zip(path,path[1:]):
        length=math.dist(p,r)
        for x,y in np.linspace(p,r,int(math.ceil(length/1.425))+1):
            if pts and math.dist((x,y),pts[-1][:2])<.025:continue
            hit=q.ray_cast((x,y,40.),(0.,0.,-1.))[0]
            assert hit is not None,(x,y)
            pts.append((x,y,hit.z))
    b=BuildingBM()
    for x,y,z in pts:
        tube(b,(x,y,z-.09),(x,y,z+1.081),.036,metal,10)
        tube(b,(x,y,z-.03),(x,y,z+.058),.086,ss,12)
    for a,c in zip(pts,pts[1:]):
        for h,r,k in [(1.07,.041,ss),(.68,.024,metal),(.34,.024,metal),(.105,.042,base)]:
            tube(b,tuple(V(a)+V((0.,0.,h))),tuple(V(c)+V((0.,0.,h))),r,k,10)
    publish_mesh(b,'P09_Guards_C11Corner',group9)
