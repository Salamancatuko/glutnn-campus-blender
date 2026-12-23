"""Small hedge clipping, leaves and five-petal flowers for existing beds."""
from kit10 import *
def floret(g,p,normal,r,c,rnd):
    m=frame(normal);u,v,n=m.col
    a=rnd.random()*tau
    for i in range(5):
        t=a+tau*i/5
        dr=u*cos(t)+v*sin(t);lat=(-u*sin(t)+v*cos(t))
        mid=p+dr*(.68*r)+n*(.26*r)
        tip=p+dr*r+n*(.38*r)
        g.add([p,mid-lat*(.36*r),tip-lat*(.15*r),tip+lat*(.15*r),mid+lat*(.36*r),mid-n*(.11*r)],[(j,(j+1)%5,5) for j in range(5)],tint(c,rnd.uniform(.76,1.18)),True)
    g.ball(p+n*(r*.16),(.18*r,.18*r,.13*r),petal(.93,.59,.068),5,2,m)
def leaflet(g,p,n,r,c,rnd):
    z=frame(n);u,v,w=z.col
    a=rnd.random()*tau
    d=u*cos(a)+v*sin(a);b=v*cos(a)-u*sin(a)
    p0=p-d*r;h=p+w*(.32*r)
    g.add([p0,p-b*(r*.44),p+d*r+w*(.39*r),p+b*(r*.44),h],[(i,(i+1)%4,4) for i in range(4)],c,True)
def shrub(g,p,size,c,rnd,count=100,blossom=None,rate=.2):
    p=V(p);dims=V(size)
    g.ball(p,tuple(q*.94 for q in size),tint(c,.62),12,7)
    for i in range(count):
        phi=i*2.39996+rnd.uniform(-.18,.18)
        z=rnd.uniform(-.72,1.0);rr=sqrt(1-z*z)
        n=V((rr*cos(phi),rr*sin(phi),z));spot=p+V(tuple(x*y for x,y in zip(n,dims)))*rnd.uniform(.91,1.076)
        c1=tint(c,rnd.uniform(.51,1.49)*(.95+z*.18))
        rad=min(.085,min(size)*.31)*rnd.uniform(.67,1.3)
        g.ball(spot,(rad*.93,rad*.79,rad*.81),c1,5,3)
        leaflet(g,spot+n*rad*.58,n,rad,c1,rnd)
        if blossom and z>-.48 and rnd.random()<rate:
            floret(g,spot+n*rad*1.04,unit(n+Z*.2),rnd.uniform(.03,.07),rnd.choice(blossom),rnd)
def hedge(g,a,b,w,h,c,rnd,step=.28,density=68,blossom=None):
    a=V(a);b=V(b);length=(b-a).length
    k=max(2,int(ceil(length/step)))
    for j in range(k+1):
        t=j/k
        shrub(g,a.lerp(b,t)+Z*(h*.47),(w*.53,w*.53,h*rnd.uniform(.5,.55)),tint(c,rnd.uniform(.85,1.12)),rnd,density,blossom)
def foliage_move(areas):
    # areas maps a named point set to a sparse point-id -> position map. Do not change distribution fields.
    changes=[]
    for name,coords in areas.items():
        o=B.objects[name];m=o.data
        assert m.users==1
        for i,dst in coords.items():
            v=m.vertices[int(i)]
            src=o.matrix_world@v.co
            v.co=o.matrix_world.inverted()@V(dst)
            changes.append(dict(source=name,vertex=int(i),old=list(src),now=list(dst)))
        o.data.update()
    return changes
def move_scatters():
    m={}
    for name in ['GN_Grass','GN_Shrub','P07_Live_Grass','P07_Live_Shrub']:
        o=B.objects[name];move={}
        for v in o.data.vertices:
            x,y,z=o.matrix_world@v.co
            if 250.1<x<255.12 and -215.5<y<-208.39:
                # Keep the original blades in the uncovered centre strip on the far side of the crossing.
                u=(x-252.62)*.88+252.55
                w=-200.17+(y+211.6)*.85
                new=height(u,w)
                assert new>-4.
                move[v.index]=(u,w,new+z-height(x,y))
        if move:m[name]=move
    return foliage_move(m)