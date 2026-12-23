"""Independent vertical separation test. Blender reads raw upper faces from the
saved file. External python intersects projected surface and ground triangles.
No use of staged solver meshes. All coordinates are in model metres."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from paths9 import *
legacy=['P07_Entry_Terraces','P07_Footways','P07_Bays','P07_Connections','P07_Xiuya_Walk',
        'Env_Feimeng_Walkway','Env_Huizhi_Paths','P07_D04_Crossing']
def export():
    import bpy
    from scene8 import world,triangles,ter
    bpy.context.view_layer.update()
    data=bpy.data
    tag=args()[0]
    idx=read(OUT/('audit_'+tag+'.json'))
    assert sha(data.filepath)==idx['sha256'] and data.filepath
    store={'sha':idx['sha256']}
    names=list(idx['closed_decks'])+list(idx['original_road_vertices'])+legacy
    names+=sorted(o.name for o in data.objects if o.name.startswith(('P08_Floor_','P09_Stair_')))
    for k in [ter]+names:
        ob=data.objects[k]
        xyz=world(ob).astype(np.float64)
        tri=triangles(ob)
        cut=ob.get('P09_top_triangles')
        if cut is not None:tri=tri[:cut]
        t=xyz[tri]
        dz=area2(t)
        if k==ter:
            assert np.all(dz>0.)
            store['ground']=t
        elif k.startswith('P09_Stair_'):
            # Take actual stone treads and flat landings only. Other upward
            # faces in these stairs belong to buried supports and anti-slip strips.
            ids=np.empty(len(tri),'i');ob.data.loop_triangles.foreach_get('material_index',ids)
            mats=[m.name for m in ob.data.materials]
            select=(dz>.23)
            mask=select&np.isin(ids,[i for i,m in enumerate(mats) if 'BaseGray' not in m])
            flights=ob.get('P09_risers')
            log(k,mats,flights,int(mask.sum()))
            assert int(mask.sum())==2*(flights-1)
            store[k]=t[mask]
        else:
            assert np.any(dz>0),k
            store[k]=t[dz>1e-10]
    np.savez(TEMP9/'faces_cover9.npz',**store)
    log('export',len(names),len(store['ground']),sum(len(store[k])for k in names))
def cross(a,b):
    return a[...,0]*b[...,1]-a[...,1]*b[...,0]
def area2(t):
    return cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
if __name__=='__main__' and 'bpy' in sys.modules:export()
def overlaps(a,b):
    # Counter-clockwise projected triangles. Discard shared edges with no area.
    keep=np.ones(len(a),bool)
    for j in range(3):
        u=a[:,j,:2]
        v=a[:,(j+1)%3,:2]-u
        keep&=(cross(v,b[:,0,:2]-u)>0)|(cross(v,b[:,1,:2]-u)>0)|(cross(v,b[:,2,:2]-u)>0)
    return keep
def height(t,q):
    a,b,c=t.transpose(1,0,2)
    u,v=b-a,c-a
    return a[:,2]+(cross(q-a[:,:2],v)*u[:,2]+cross(u,q-a[:,:2])*v[:,2])/cross(u,v)
def run(source=None,target=None):
    import shapely as sh
    file=np.load(TEMP9/'faces_cover9.npz') if source is None else source
    digest=str(file['sha'])
    if source is None:assert digest==read(OUT/('audit_'+sys.argv[1]+'.json'))['sha256']
    g=file['ground']
    polys=sh.polygons(g[:,:,:2]);tree=sh.STRtree(polys)
    records={};alltris=0
    for k in file:
        if k in ('ground','sha'):continue
        surface=file[k]
        alltris+=len(surface)
        report=dict(faces=len(surface),area_m2=area2(surface).sum()/2,min_gap_m=None,
                    worst_xy=None,pieces=0,vertices=0,soil_piercings=0,area_checked_m2=0.,
                    faces_without_contact=0)
        done=np.zeros(len(surface),float)
        for start in range(0,len(surface),4600):
            layer=surface[start:start+4600]
            upper=sh.polygons(layer[:,:,:2])
            x,y=tree.query(upper)
            for lo in range(0,len(x),78000):
                i,j=x[lo:lo+78000],y[lo:lo+78000]
                mask=overlaps(layer[i],g[j])
                i,j=i[mask],j[mask]
                mask=overlaps(g[j],layer[i])
                i,j=i[mask],j[mask]
                if not len(i):continue
                patch=sh.intersection(upper[i],polys[j])
                area=sh.area(patch);idx=area>1.e-13
                i,j,patch,area=i[idx],j[idx],patch[idx],area[idx]
                if not len(i):continue
                np.add.at(done,i+start,area)
                pts,p=sh.get_coordinates(patch,return_index=True)
                gap=height(layer[i[p]],pts)-height(g[j[p]],pts)
                assert np.isfinite(gap).all()
                at=int(gap.argmin())
                if report['min_gap_m'] is None or gap[at]<report['min_gap_m']:
                    report.update(min_gap_m=float(gap[at]),worst_xy=pts[at].tolist())
                report['pieces']+=len(patch)
                report['vertices']+=len(p)
                report['soil_piercings']+=int(np.sum(gap<-.0001))
        report['area_checked_m2']=float(done.sum());report['faces_without_contact']=int((done==0).sum())
        records[k]=report
        if not k.startswith('P08') or (report['min_gap_m'] or 0)<0:log(k,report['faces'],report['pieces'],report['min_gap_m'],report['soil_piercings'],report['faces_without_contact'],report['area_m2']-done.sum())
    sums={n:sum(r[n] for r in records.values()) for n in ('faces','vertices','pieces','area_m2','area_checked_m2','soil_piercings','faces_without_contact')}
    low=min(r['min_gap_m'] for r in records.values()if r['min_gap_m']!=None)
    log('total',len(records),sums,low)
    save(OUT/'ground_clearance.json' if target is None else target,dict(sha256=digest,time=stamp(),ground_faces=len(g),min_gap_m=low,threshold_m=-.0001,min_piece_m2=1.e-13,summary=sums,detail=records))
    assert sums['soil_piercings']==0 and alltris==sums['faces'] and sums['faces_without_contact']==0
if __name__=='__main__' and 'bpy' not in sys.modules:run()
