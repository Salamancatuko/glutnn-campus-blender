"""Clip the ground triangulation exactly. Shared edges at old and new walks. No floating decals."""
from gradestats8 import *
from scipy.spatial import cKDTree
from collections import Counter
import triangle as trlib
def clean(g):
    return sh.set_precision(sh.make_valid(g),.0001).buffer(0)
def plus(items):return clean(sh.union_all([clean(i) for i in items]))
def footprint(k):
    v,t,c=mesh(k);ar,_,_=tfaces(k)
    return clean(sh.union_all(sh.polygons(v[t[ar>1.e-7],:2])))
def parts(g):
    if g.geom_type=='Polygon':
        if g.area>1e-7:yield g
    elif hasattr(g,'geoms'):
        for piece in g.geoms:yield from parts(piece)
def tris(g):
    out=[]
    for p in parts(g):
        if len(p.interiors)==0 and len(p.exterior.coords)==4:out.append(sh.get_coordinates(p)[:3])
        else:
            for q in sh.get_parts(sh.constrained_delaunay_triangles(p)):out.append(sh.get_coordinates(q)[:3])
    if not out:return np.empty((0,3,2))
    return np.array(out)
def triangles2(a):
    a=np.array(a,dtype='f')
    t=a.astype('d');u=t[:,1]-t[:,0];v=t[:,2]-t[:,0];area=u[:,0]*v[:,1]-v[:,0]*u[:,1]
    i=area<0;a[i]=a[i,::-1]
    return a[np.abs(area)>2.e-7]
def exact(g):
    q=triangles2(tris(clean(g)))
    assert len(q)>0
    return q
def cut(faces,g):
    i=index.query(g,predicate='intersects')
    polys=sh.intersection(faces[i],g)
    return triangles2(np.concatenate([tris(p) for p in polys if p.area>2e-7]))
def trim(k,g):
    verts=allz[k];t=mesh(k)[1];p=sh.polygons(verts[t,:2])
    ids=np.flatnonzero(sh.intersects(p,g));x=np.ones(len(p),bool);x[ids]=False
    return triangles2(np.concatenate([verts[t[x],:2],*[tris(a) for a in sh.difference(p[ids],g) if a.area>2e-7]]))
def flatten(q,zz):
    p,idx=np.unique(q.reshape(-1,2),axis=0,return_inverse=True)
    a=np.column_stack([p,zz(*p.astype('d').T)]).astype('f');assert np.isfinite(a).all()
    t=idx.reshape(-1,3).astype('i')
    assert np.all(np.diff(np.sort(t,axis=1),axis=1))
    return a,t
def put(k,x,zz,material,mode='slab',drop=.21):
    p,t=flatten(x,zz)
    out[k]=p;out[k+'__tri']=t
    ar,g,m=slope(p,t);hit=g>.18
    desc[k]=dict(mat=material,mode=mode,drop=drop,vertices=len(p),triangles=len(t),area_m2=ar.sum(),over_18_m2=ar[hit].sum(),peak_grade=float(max(g[ar>.003],default=0)))
    if (hit & (ar>.001)).any():
        q=sh.union_all(sh.polygons(p[t[hit],:2]))
        print(k,'over 18%',round(sum(ar[hit]),2),[(round(a.area,2),tuple(round(z,1) for z in a.bounds)) for a in sorted(sh.get_parts(q),key=lambda a:-a.area)[:9] if a.area>.2])
def main():
    global out,desc,allz,faces,index
    allz=np.load(D/'grades.npz')
    T=mesh(ter)[1];V=allz[ter]
    height8=grid(V,T)
    faces=sh.polygons(V[T,:2]);index=sh.STRtree(faces)
    out={ter:V};desc={}
    # Pairs cut exactly at coordinates of the old decks and the original road kerbs.
    area=plus([p for k,p,_ in walks])
    road=plus([footprint(k) for k in ['Env_Road_Campus','Env_Road_MainAxis','Env_Road_Tertiary','Env_Road_Secondary','Env_Road_Primary','Env_Road_SidewalkCurbs']])
    oldpave=plus([footprint(k) for k in ('P07_Footways','P07_Entry_Terraces','P07_Connections','P07_Bays','Env_Feimeng_Walkway','Env_Huizhi_Paths','P07_Xiuya_Walk','SG_Apron_Plaza')])
    latter=plus([p for k,p,h,m,a in pads if a!='deck'])
    stairs=plus([stairbox(k,f,.136) if k!='B02a_E' else box(187.23,-55.63,192.16,-48.68) for k,f in flights.items()])
    oldstair=plus([box(144.88,-90.54,154.1,-72.39),box(-232.45,-104.41,-221.55,-102.18),box(61.45,41.39,72.55,48.0)])
    apr=plus([p for k,p in aprons])
    stop=plus([latter,stairs,oldstair,apr])
    void=plus([box(187.28,-51.88,192.18,-48.69),box(180.,-60.0,192.06,-58.42),box(180.,-43.68,187.27,-37.9),box(-231.15,-120.38,-218.35,-118.)])
    oldflights=[]
    for f in read(Q/'flight_data.json'):
        if f['name'] in ('Dorm9','Boya','Training_E'):continue
        w=f['width']/2+f['plinth']+.02
        oldflights.append(af.rotate(box(f['x']-w,f['y0'],f['x']+w,f['y1']),{'N':0,'E':-90,'W':90}[f['axis']],origin=(0,0)))
    area=clean(area.difference(plus([stop,road,oldpave,void,*oldflights])))
    area=plus([p for p in parts(area) if p.area>.042 and not p.buffer(-.018).is_empty])
    try:area=clean(area.buffer(-.003).buffer(.003,join_style=2))
    except Exception:pass
    # Trim redundant pieces beneath the stairs, including old ones buried in their own approach.
    for k,m,l in [('P07_Footways','concrete_plaza',.074),('P07_Entry_Terraces','plaza_red_brick',.075),('P07_Connections','concrete_plaza',.074)]:
        put(k,trim(k,stop),lambda x,y:height8(x,y)+l,m,'reuse')
    for k in allz.files:
        if k not in out:out[k]=allz[k]
    put('P08_Floor_Walks',cut(faces,area),lambda x,y:height8(x,y)+.074,'concrete_plaza')
    put('P08_Floor_Xiuya',cut(faces,apr),lambda x,y:height8(x,y)+.081,'concrete_plaza')
    for k,p,z,m,mode in pads:
        # Flat decks can overlap the face of a sill slightly, never one another.
        higher=plus([q for key,q,v,_,a in pads if key<k and a==mode and abs(v-z)<.004]) if any(key<k and a==mode and abs(v-z)<.004 for key,q,v,_,a in pads) else None
        if higher is not None:p=clean(p.difference(higher))
        if mode!='deck':p=clean(p.difference(stairs))
        if p.is_empty:continue
        zz=lambda x,y:np.full_like(x,z)
        sample=sh.get_coordinates(sh.segmentize(p,.25));g=height8(*sample.T)
        drop=.23 if mode=='deck' else float(max(.29,z-g.min()+.18))
        put('P08_Floor_'+k,exact(p),zz,m,mode,drop)
    coords=lambda p:np.array(p.exterior.coords).tolist()
    save(D/'plan.json',dict(areas=[dict(key=k,points=coords(p)) for k,p,_ in walks]+[dict(key=k,points=coords(p)) for k,p,z,m,mode in pads],
        geometry=desc,flights=flights,hardscape=sh.to_wkt(plus([area,stop]),rounding_precision=5),draped=sh.to_wkt(area,rounding_precision=5)))
    np.savez_compressed(D/'paving.npz',**out)
    log(len(desc),len(area.geoms) if hasattr(area,'geoms') else 1,round(area.area,2))
if __name__=='__main__':main()