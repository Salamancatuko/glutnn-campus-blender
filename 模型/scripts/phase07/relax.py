"""Finite element grading on the finished TIN, in metres. Reuse the sparse factorization.
Use separate weights on carriageway, pedestrian pavement and slopes. Supports at the gates,
landing pads, stands, masonry and water are fixed, not fit through a smooth spline.
"""
from civilplan import *
from scipy.sparse import coo_matrix,diags
from scipy.sparse.linalg import factorized
def adjust(xy,z,tr,faces,hard,rh,X,Y):
    q=xy[tr]
    road=np.zeros(len(tr),bool);pave=road.copy();val=np.zeros(len(tr),np.uint8)
    for k,idx in faces.items():
        val[idx]=1
        if k.startswith('Env_Road_') and 'Curbs' not in k:
            road[idx]=True
        else:pave[idx]=True
    curbs=tr[faces['Env_Road_SidewalkCurbs']].ravel()
    z[curbs]=bilinear(*xy[curbs].T,rh,X,Y)
    # Smooth platform aprons and stair joins on the actual mesh, then extend into a collar.
    roadnode=np.zeros(len(z),bool);roadnode[tr[road].ravel()]=True
    pn=np.zeros_like(roadnode);pn[tr[pave].ravel()]=True
    anchor=np.zeros_like(roadnode)
    def nodes(g,eps=.012):
        a,b,c,d=g.bounds
        i=np.where((xy[:,0]>a-.12)&(xy[:,0]<c+.12)&(xy[:,1]>b-.12)&(xy[:,1]<d+.12))[0]
        return i[sh.intersects_xy(g.buffer(eps),*xy[i].T)]
    for f in flights:
        # Preserve every nosing's end datum at the head and foot of the flight.
        x=f['x'];w=f['width']*.5+f['plinth'];a={'N':0,'W':90,'E':-90}[f['axis']]
        for j in (0,1):
            y=f['y'+str(j)];h=f['z'+str(j)]
            g=af.rotate(box(x-w,y-.050,x+w,y+.050),a,origin=(0.,0.))
            i=nodes(g)
            i=i[~roadnode[i]]
            z[i]=h-.075;anchor[i]=True
    for k,g,h in platforms+additional:
        if g.is_empty:continue
        if k in ('A03_back','A04_back','A08_back','A01north','A01entry'):continue
        i=nodes(g,-.02)
        anchor[i]=True
    anchor&=~roadnode
    anchor[nodes(apron)]=True
    z[nodes(apron)]=0.
    # Protect shore profiles, the visible steps and every platform.
    fixed=(hard&~roadnode&~pn)|anchor
    for lake in lakes:fixed[nodes(lake.buffer(2.0))]=True
    for f in flights:fixed[nodes(stair_poly(f),-.06)]=True
    # Keep exact grade where the primary datum constrains the basement and sculpture.
    for c in (portico,box(61.4,41.65,72.6,47.5),garden,Point(251.,4.).buffer(10.58)):
        fixed[nodes(c,-.012)]=True
    n=roadnode|pn
    steep=np.ptp(z[tr],axis=1)>.56*np.max(np.ptp(q,axis=1),axis=1)
    n[tr[steep].ravel()]=True
    for j in range(3):
        n[tr[n[tr].any(axis=1)].ravel()]=True
    n&=~fixed
    sel=n[tr].any(axis=1)
    t=tr[sel];m=len(t)
    q=q[sel]
    a,b,c=q.transpose(1,0,2)
    u=b-a;v=c-a
    det=u[:,0]*v[:,1]-u[:,1]*v[:,0]
    assert min(det)>0.
    dx=np.column_stack([b[:,1]-c[:,1],c[:,1]-a[:,1],a[:,1]-b[:,1]])/det[:,None]
    dy=np.column_stack([c[:,0]-b[:,0],a[:,0]-c[:,0],b[:,0]-a[:,0]])/det[:,None]
    r=road[sel];p=pave[sel]
    def mass(a,b,c):return np.where(r,a,np.where(p,b,c))
    def diff(D):return coo_matrix((D.ravel(),(np.arange(m).repeat(3),t.ravel())),shape=(m,len(z))).tocsr()
    Gx,Gy=diff(dx),diff(dy)
    A=Gx[:,n];B=Gy[:,n]
    area=np.maximum(.003,det*.5)
    stiff=mass(.048,1.15,.25)*area
    # Fixed points and unconstrained lawn, with a weak tether to the sampled reference.
    weight=np.where(roadnode,2.2,np.where(pn,.035,.125))[n]
    limit=mass(.114,.112,.515)
    rho=mass(19.,8.,1.8)*area
    # A soft bound on walking surfaces prevents an infeasible high-gradient corner from
    # dragging surrounding entrances off their hard levels. Asphalt has a strict bound.
    frac=mass(1.,.961,.94)
    diag=diags(rho+stiff)
    H=(A.T@diag@A+B.T@diag@B+diags(weight)).tocsc()
    solve=factorized(H)
    print('variational fit',m,n.sum(),flush=True)
    ex=Gx@z;ey=Gy@z
    gx=ex.copy();gy=ey.copy()
    ux=np.zeros(m);uy=np.zeros(m)
    rhs0=-(A.T@((rho+stiff)*ex)+B.T@((rho+stiff)*ey))
    # Sparse proximal iterations, stopping once all drivable patches meet the limit.
    for i in range(132):
        b=rhs0+A.T@(rho*(gx-ux))+B.T@(rho*(gy-uy))
        dh=solve(b)
        xx=A@dh+ex;yy=B@dh+ey
        f=xx+ux;g=yy+uy
        factor=np.maximum(0,1-limit/np.maximum(1.e-9,np.hypot(f,g)))*frac
        ux=f*factor;uy=g*factor
        gx=f-ux;gy=g-uy
        if i%12==11:
            v=np.hypot(xx[r],yy[r])
            if i>70 and v.max()<.116:break
    z[n]+=dh
    print('iterations',i+1,'worst',np.max(v),'road adjustment',np.round(np.quantile(np.abs(dh[roadnode[n]]),[.95,.999,1]),3),flush=True)
    return z
