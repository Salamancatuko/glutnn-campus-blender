"""Low bevelled kerbs in green verges only. Keep the openings, tree wells,
parking aprons, water edges and all through-walks clear."""
from roadbed9 import *
def lay():
    mask=read_shapes('active');concourse=mask['decks']
    corridor=merge([campus,ext])
    outside=merge([paving,stairs,bays,sw,concourse,walkcuts,apron,no_pave,decks.difference(campus)])
    fences=merge([shapes['P07_Retaining_Stone'],shapes['P08_Beds_C09']])
    clear=merge([Line(t['points']).buffer(t['width']/2+.39) for t in walks.values()])
    extra=merge([marking(r,4.12,r['width']+4.9)for r in aim['cross'].values()])
    trim=uniongs([outside.buffer(.50,quad_segs=4),fences.buffer(.42),clear,extra,box(204,-248,318,-216),
        box(-419,-334,651,-243),box(610,-180,690,-76),box(71,-53,96,-27)],.017)
    # A campus edge course, stopping before hillside service spur ends and
    # each landscaped opening. Trim between contiguous turns, not lane IDs.
    path0=simple(corridor,.012).buffer(.102,quad_segs=4).boundary
    g=path0.difference(trim).intersection(Polygon(field['edge']).buffer(7))
    routes=[]
    for h in parts(g,'LineString',1.80):
        if h.length>1.8:
            routes.append(h.simplify(.021))
    # One continuous vertical contour in segment lengths typical of kerbstone.
    # Taper at cut ends and split at sharp changes, shared cross-section normals.
    segs=[];length=0.
    for j,curve in enumerate(routes):
        coords=sh.get_coordinates(curve)
        ds=np.linalg.norm(np.diff(coords,axis=0),axis=1)
        ss=np.r_[0,np.cumsum(ds)]
        s=np.unique(np.r_[ss,np.linspace(0,ss[-1],int(np.ceil(ss[-1]/1.16))+1)])
        s=s[np.r_[True,np.diff(s)>.061]];s[-1]=ss[-1]
        xy=sh.get_coordinates(sh.line_interpolate_point(curve,s))
        u=np.diff(xy,axis=0)
        u/=np.maximum(1.e-8,np.linalg.norm(u,axis=1)[:,None])
        n=np.stack([-u[:,1],u[:,0]],axis=1)
        n0=np.vstack([n[0],n]);n1=np.vstack([n,n[-1]])
        bisect=(n0+n1)/np.maximum(.75,1+(n0*n1).sum(1))[:,None]
        q1=xy[:-1]+u*.004;q2=xy[1:]-u*.004
        down=blend(np.minimum(s,ss[-1]-s)/1.35)
        rows=np.column_stack([q1,q2,bisect[:-1],bisect[1:],down[:-1],down[1:]])
        segs.append(rows);length+=curve.length
    rows=np.vstack(segs)
    a,b,m,n=rows[:,:2],rows[:,2:4],rows[:,4:6],rows[:,6:8]
    top1=height9(a)+.082+rows[:,8]*.064
    top2=height9(b)+.082+rows[:,9]*.064
    # From lower right to upper right, across the bevel to the left face.
    profile=[(-.091,-.296),(.091,-.296),(.091,-.013),(.078,0.),(-.078,0.),(-.091,-.013)]
    p=[]
    for end,vec,top in [(a,m,top1),(b,n,top2)]:
        for off,dz in profile:p.append(np.column_stack([end+vec*off,top+dz]))
    p=np.stack(p,1)
    # Remove folded sections at acute garden noses.
    width_ok=np.linalg.norm((a-b),axis=1)>.045
    u=b-a
    sa=a+m*.092;sb=b+n*.092;ta=a-m*.092;tb=b-n*.092
    width_ok&=(((sb-sa)*u).sum(1)>0)&(((tb-ta)*u).sum(1)>0)
    plan=sh.polygons(np.stack([sa,ta,tb,sb],1))
    width_ok&=sh.is_valid(plan)
    # The footings are below grade. Make sure the visible course never sits in a lane.
    span=sh.area(plan)
    use=width_ok & (span>.006)
    p=p[use];rows=rows[use]
    F=[];P=len(profile)
    # x follows sweep, y follows left, z is height. Positive yz winding faces +x.
    for i in range(P):
        j=(i+1)%P;F.extend([(i,j,j+P),(i,j+P,i+P)])
    for j in range(1,P-1):F.extend([(0,j+1,j),(P,P+j,P+j+1)])
    t=(np.arange(len(p))[:,None,None]*P*2+np.array(F)[None]).reshape(-1,3).astype('i')
    np.savez(TEMP9/'verge.npz',v=p.reshape(-1,3).astype('f'),t=t)
    length=np.linalg.norm(rows[:,2:4]-rows[:,:2],axis=1).sum()
    log('curbs',len(routes),len(p),length)
    save_shapes('kerb',dict(lines=sh.MultiLineString([list(h.coords)for h in routes])))
    save(OUT/'kerb.json',dict(islands=len(routes),blocks=len(p),metres=length,width=.182,bevel=.013))
if __name__=='__main__':lay()