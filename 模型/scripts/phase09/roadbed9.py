"""Pavement, shared courts and openings, registered to final surveyed triangles."""
from tin9 import *
from scipy.spatial import cKDTree
aim=read(OUT/'alignment.json')
shp=read_shapes('design')
ext=shp['ext'];newroad=shp['roadway'];add=shp['add'];sw=shp['walk']
walkcuts=merge([interval(f) for f in flights()])
xr=box(198.,-219.5,310.,44.)
def marking(r,t,w):
    return rect(*r['xy'],t,w,r['angle'])
def road_attr(xy):
    # Transfer the P07 RoadV values from the two host surfaces. This avoids
    # restarting the asphalt UV/edge band at the corner of the new fillet.
    src=np.load(Q/'terrain.npz')
    co=np.concatenate([src[k][:,:2]for k in deck_names[:2]])
    values=np.concatenate([src[k+'__RoadV']for k in deck_names[:2]])
    ds,idx=cKDTree(co).query(xy,k=4)
    w=1./np.maximum(ds,.001)**2
    return np.sum(w*values[idx],1)/w.sum(1)
def blend(t):
    t=np.clip(t,0.,1.)
    return t*t*(3.-2.*t)
def streetwalk():
    body=sw.intersection(xr)
    assert body.boundary.intersection(xr.boundary).length<.02
    # Every paired crossing, paved path and actual end of a new walk lowers
    # the adjacent surface to 17 mm above the shoulder. 1.9 m transitions.
    cuts=[marking(r,4.3,r['width']+4.0) for r in aim['cross'].values() if r['road'] in (40,41)]
    cuts.extend([box(201.,-222.,306.,-215.3),box(238.,-178.1,266.,-172.0),
                 box(238,-160.25,250,-154.4),box(237.,-107.4,265.,-97.8),box(236,-98.1,272,-91.8)])
    openings=merge([*cuts,paving.intersection(xr),add.intersection(xr),ext.intersection(xr)])
    def ramps(xy,z):
        a=sh.distance(openings,sh.points(xy))
        return z+.072+.080*blend((a-.16)/1.94)
    v,t=ground9().clip(body,mode=ramps)
    k='Env_Road_SidewalkCurbs'
    old=data[k];faces=data[k+'__tri'];centre=old[faces,:2].mean(1)
    keep=~inside(xr,centre)
    # External sidewalk pavers remain array-identical.
    j,idx=np.unique(faces[keep],return_inverse=True)
    base=old[j];idx=idx.reshape(-1,3)
    return np.vstack((base,v)),np.vstack((idx,t+len(j))).astype('i'),dict(untouched=int(keep.sum()),area=body.area)
def stair_mask():
    bits=[]
    for f in flights():
        _,_,_,l=frame(f)
        # The stair replaces only the run. Perpendicular access at both ends
        # must stay clear of lateral earth behind the retaining cheeks.
        bits.append(chunk(f,.0,l,7. if f['key']!='Library' else 3.4))
    return merge(bits)
def platforms(xy,z):
    height=z+.074
    for f in flights():
        a,u,v,l=frame(f);s,y=loc(f,xy)
        width=f['width']/2+.19
        for end,target in [(0.,f['lower']),(l,f['upper'])]:
            # Ease to the exact first/last step while following the street at the road edge.
            dx=abs(s-end);alpha=blend((.705-dx)/.61)*blend((width+.13-abs(y))/.15)
            if f['key']=='Library':
                # The axis turns by 90 degrees onto both landings.
                alpha=blend((.90-dx)/.53)*blend((1.28-abs(y))/.116)
            if f['key']=='C11':
                alpha=blend((.23-dx)/.195)*blend((1.15-abs(y))/.16)
            m=alpha>0
            height[m]+=alpha[m]*(target-height[m])
    return np.maximum(height,z+.028)
def gate_joint():
    # The apron is 13 mm above the old road. A continuous small stone
    # transition spans its perimeter, including the irregular 44/50 cut line.
    origin=np.array(frozen['matrices']['SG_Gate_West'])
    def perimeter(d):
        p=np.array([[-30.-d,-11.5-d],[52.+d,-11.5-d],[52.+d,13.5+d],[-30.-d,13.5+d]])
        return np.vstack([np.linspace(a,b,n,endpoint=False) for a,b,n in zip(p,np.roll(p,-1,0),[50,16,50,16])])
    z=[];t=[]
    for d,h in [(-.011,.0696),(.011,.0696),(.245,.0564)]:
        xy=perimeter(d)@origin[:2,:2].T+origin[:2,3];n=len(xy)
        z.append(np.column_stack([xy,np.full(n,h)]))
    for i in range(n*2):
        j=i//n*n+(i+1)%n
        t.extend([(i,i+n,j+n),(i,j+n,j)])
    v=np.vstack(z).astype('f');f=np.array(t,'i')
    assert np.min(orient(v[f]))>0
    return v,f
def assembly():
    geo=ground9();bank=flights()[-1]
    # Tiny differences in the terrain and wearing-course tessellations can
    # open a sub-millimetre ray gap at shared edges. Return the higher piece
    # 4 mm onto asphalt only. Never overlap any neighbouring pedestrian layer.
    seam=add.buffer(.0042,join_style='mitre',mitre_limit=1.6).intersection(newroad.buffer(.0028,quad_segs=2)).difference(merge([paving,sw,bays,stairs]))
    deck=merge([add,seam]).difference(stair_mask())
    # Trim around the cheeks, no narrow walkable strips on steep exposed earth.
    deck=notable(deck,.12,.025)
    layers={}
    v,t=gate_joint();pack(layers,'P09_Road_ApronJoint',v,t)
    v,t=geo.clip(ext,.055);pack(layers,'P09_Road_Returns',v,t)
    layers['P09_Road_Returns__RoadV']=road_attr(v[:,:2]).astype('f')
    v0,t0,curb=streetwalk()
    pack(layers,'Env_Road_SidewalkCurbs',v0,t0)
    # Use separate slabs for the central axis, west district, eastern wings
    # and hill. Split on existing road gaps rather than across a path.
    groups=defaultdict(list)
    for g in parts(deck):
        x,y=g.centroid.coords[0]
        zone='West' if x<-55 else 'East' if x>349 else 'Garden' if x>205 else 'Hill' if y>=1.5 else 'Teaching'
        groups[zone].append(g)
    report={}
    for k,p in groups.items():
        g=merge(p)
        from ease9 import relax
        v1,t1=geo.clip(g,mode=platforms)
        v1=relax(v1,t1)
        name='P09_Walk_'+k;pack(layers,name,v1,t1)
        a,s,centre=slopes(v1,t1)
        assert a.min()>0 and abs(a.sum()-g.area)<.008
        report[k]=dict(area=a.sum(),over15=a[s>.15].sum(),over25=a[s>.25].sum(),over50=a[s>.5].sum(),p99=np.interp(.99,np.cumsum(a[np.argsort(s)])/a.sum(),np.sort(s)),peak=s.max(),xy=centre[s.argmax(),:2])
    save_shapes('active',{'decks':deck,'ext':ext,'walk':sw,'stairs':walkcuts})
    log('residual steep patches',[(k,round(d['over25'],2),round(d['peak'],3),d['xy'].round(1))for k,d in report.items()])
    save(OUT/'pavements.json',dict(added=deck.area,additions=report,axis=curb,returns=ext.area,stair_data=flights()))
    np.savez(TEMP9/'pave9.npz',**layers)
def road_tin():
    base=np.load(TEMP9/'pave9.npz')
    v=[];t=[];i=0
    for k,src in [(k,data)for k in deck_names[:2]]+[('P09_Road_Returns',base)]:
        v.append(src[k]);t.append(src[k+'__tri']+i);i+=len(v[-1])
    return TIN(np.vstack(v),np.vstack(t))
if __name__=='__main__':assembly()