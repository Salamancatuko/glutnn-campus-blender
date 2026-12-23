"""Fit smooth road elevations on the connected street network. No changes to the DEM cache."""
from design import *
from scipy.sparse import coo_matrix, vstack
from scipy.interpolate import PchipInterpolator
import osqp

def eg(k):return float(k)
def rawheight(x,y):
    t=read(R/'素材/references/terrain_dem.json')
    dem=np.asarray(t['elevations_rel'])
    h=gaussian_filter(dem,.62)
    z=bilinear(x,y,h,np.asarray(t['xs']),np.asarray(t['ys']))
    return z

def solve():
    knots={};routes={};allxy=[]
    for k,(line,w,kind) in streets.items():
        s=np.linspace(0,line.length,1+int(np.ceil(line.length/2.8)))
        xy=sh.get_coordinates(sh.line_interpolate_point(line,s))
        routes[k]=np.arange(len(s))+len(allxy)
        knots[k]=s
        allxy.extend(xy)
    xy=np.array(allxy)
    n=len(xy)
    rows=[];col=[];data=[];val=[];con=[];limit=[]
    def aim(indices,weights,z,importance):
        rows.extend([len(val)]*len(indices)); col.extend(indices)
        data.extend([w*importance for w in weights]); val.append(importance*z)
    def rule(indices,weights,lo,hi):
        con.append((indices,weights));limit.append([lo,hi])
    h=rawheight(*xy.T)
    pts=sh.points(xy)
    for i,t in enumerate(h):aim([i],[1.],t,.46)
    # Local datum and support at known entrances. Road and platform elevations are different constraints.
    for k,idx in routes.items():
        line,width,typ=streets[k];ds=knots[k][1]
        nonlocalroad=typ not in ('Campus','MainAxis')
        max_grade=.078 if nonlocalroad else (.089 if typ=='MainAxis' else .111)
        if k in [58,59,60,61,52,45,48,49]:max_grade=.116
        for a,b in zip(idx[:-1],idx[1:]):
            rule([a,b],[-1/ds,1/ds],-max_grade,max_grade)
            aim([a,b],[-1/ds,1/ds],0,4.3)
        for a,b,c in zip(idx[:-2],idx[1:-1],idx[2:]):
            fac=1/ds**2
            aim([a,b,c],[fac,-2*fac,fac],0,320 if nonlocalroad else 145)
            rule([a,b,c],[fac,-2*fac,fac],-.013,.013)
        for name,g,z in platforms:
            if g.distance(line)>width/2+16: continue
            dist=sh.distance(g,pts[idx])-width/2
            for i,gap in zip(idx,dist):
                if gap>14:continue
                mag=3.6
                if name in ('B02a','B02b') and k in (45,52):continue
                if name in ('B03','B04') and k==45 and xy[i,1]<-57:continue
                if name=='C09' and xy[i,1]<45:continue
                if name in ('D03','track') and xy[i,1]>9:continue
                if name=='D04':mag=2
                if name=='north':mag=1.8
                if name=='tennis':mag=2.5
                if name in ('B01','south_entry'):mag=18.
                aim([i],[1.],z,mag*np.exp(-max(0.,gap)/4.7))
        # Keep the boulevard, branches and outer service lanes on one grade at intersections.
        for x,y,z,wt in guides:
            d=np.linalg.norm(xy[idx]-[x,y],axis=1)
            for i in np.where(d<7.5)[0]:
                aim([idx[i]],[1.],z,wt*np.exp(-d[i]**2/14))
        if nonlocalroad:
            for i in idx:
                aim([i],[1.],float(bilinear(*xy[i])),.94)
    # At all crossings and T-junctions match projected grade elevations, flatten locally.
    for k,(line,w,t) in streets.items():
        for j,(line2,w2,t2) in streets.items():
            if str(k)>=str(j) or line.distance(line2)>(w+w2)*.5+1.2:continue
            for A,B,idx,idx2 in ((line,line2,routes[k],routes[j]),(line2,line,routes[j],routes[k])):
                dep=sh.distance(B,pts[idx])
                for i in idx[dep<(w+w2)*.5+1.2]:
                    ds=B.project(pts[i])
                    base=knots[j] if B is line2 else knots[k]
                    ix=min(len(base)-2,max(0,int(ds/base[1])))
                    frac=ds/base[1]-ix
                    dist=pts[i].distance(B)
                    lag=1.+dist**2*.16
                    aim([i,*idx2[ix:ix+2]],[1.,frac-1.,-frac],0,32/lag)
            intersect=sh.intersection(line,line2)
            for p in sh.get_parts(intersect):
                if p.geom_type!='Point': continue
                pars=[]
                for q,L in [(k,line),(j,line2)]:
                    a=L.project(p)/knots[q][1]
                    ix=min(int(a),len(routes[q])-2)
                    r=a-ix
                    pars.append((routes[q][ix:ix+2],[1-r,r]))
                rule([*pars[0][0],*pars[1][0]],[*pars[0][1],*(-u for u in pars[1][1])],-.003,.003)
    # Hold south gate at its original reference and exact levels at each street underpass.
    for k,x,y,z in [(45,484.35,-89.32,6.63),(45,484.91,-141.58,5.96),(54,84,-39,4.46),(59,67.2,37.8,15.535),(60,67.2,37.8,15.535)]:
        p=Point(x,y)
        a=streets[k][0].project(p)/knots[k][1];ix=min(len(routes[k])-2,int(a));r=a-ix
        rule(routes[k][ix:ix+2],[1-r,r],z-.008,z+.008)
    for i in np.flatnonzero(sh.contains_xy(gate.buffer(.22),*xy.T)):rule([i],[1],0,0)
    A=coo_matrix((data,(rows,col)),shape=(len(val),n)).tocsc()
    row=[];cc=[];vv=[]
    for i,(idx,ww) in enumerate(con):
        row.extend([i]*len(idx));cc.extend(idx);vv.extend(ww)
    C=coo_matrix((vv,(row,cc)),shape=(len(con),n)).tocsc()
    problem=osqp.OSQP()
    lo,hi=np.array(limit).T
    problem.setup(P=(A.T@A).tocsc(),q=-(A.T@np.array(val)),A=C,l=lo,u=hi,eps_abs=1.e-6,eps_rel=2.e-6,max_iter=25000,polishing=True,verbose=False)
    res=problem.solve()
    print('QP',n,C.shape,res.info.status,res.info.iter,res.info.prim_res)
    assert res.info.status.startswith('solved')
    z=res.x
    report={str(k):dict(xy=xy[idx],s=knots[k],z=z[idx],power=streets[k][1]) for k,idx in routes.items()}
    dump(D/'profiles.json',report)
    for k,idx in routes.items():
        short=streets[k][0].length
        if short<90:continue
        zz=z[idx]
        g=np.abs(np.diff(zz)/knots[k][1])
        print(k,'peak',round(max(g)*100,1),'levels',np.round(zz[::max(1,len(idx)//6)],2))
    for k,g,zp in platforms:
        if not g.intersects(asphalt.buffer(3.)):continue
        worst=0
        for j,(line,w,t) in streets.items():
            if line.distance(g)>w/2+3.:continue
            ii=routes[j]
            dd=sh.distance(g,pts[ii])-w/2
            cand=np.where(dd<3)[0]
            if not len(cand):continue
            dif=np.abs(z[ii[cand]]-zp)
            score=dif/np.clip(dd[cand]+.6,.5,None)
            i=cand[np.argmax(score)]
            if max(score)>worst:worst=max(score); ex=(j,xy[ii[i]].round(1).tolist(),round(z[ii[i]],2),round(zp,2),round(dd[i],2))
        if worst>.44:print('edge',k,ex)
if __name__=='__main__': solve()
