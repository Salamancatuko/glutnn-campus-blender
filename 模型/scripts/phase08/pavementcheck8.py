"""Recompute the upper envelope of the final terrain against the projected area of
each P08 finished walking surface. Corner tests include all face/face intersections."""
from grade8 import *
def verify():
    raw={}
    for tag in ['paving','joins','annex']:raw.update(dict(np.load(D/(tag+'.npz'))))
    z2=raw[ter][:,2];start=mesh(ter)[0][:,2];dz=z2-start
    locked=np.zeros(len(dz),bool)
    for k in list(read(Q/'surface_lifts.json'))[:5]+['Env_Road_SidewalkCurbs']:
        d,i=lookup.query(mesh(k)[0][:,:2]);assert d.max()<.0005;locked[i]=True
    assert np.max(abs(dz[locked]))==0 and np.array_equal(raw[ter][:,:2],mesh(ter)[0][:,:2])
    st=sh.polygons(xy[tri]);tree=sh.STRtree(st)
    records={};count=0
    for k,p in raw.items():
        if not k.startswith('P08_Floor_') or k.endswith('__tri'):continue
        t=raw[k+'__tri'];f=sh.polygons(p[t,:2].astype('d'))
        i,j=tree.query(f,predicate='intersects')
        pts,which=sh.get_coordinates(sh.intersection(f[i],st[j]),return_index=True)
        if not len(pts):continue
        a,b,c=p[t[i[which]]].astype('d').transpose(1,0,2)
        n=np.cross(b-a,c-a)
        zz=a[:,2]-np.sum((pts-a[:,:2])*n[:,:2],axis=1)/n[:,2]
        diff=bary(pts,tri[j[which]])@z2-zz
        where=pts[diff.argmax()]
        count+=len(diff)
        if diff.max()>-.009:log(k,len(diff),float(diff.max()),where)
        records[k]=dict(samples=len(diff),peak_m=float(diff.max()),deepest_m=float(diff.min()),positive=int(sum(diff>.0005)),worst_xy=where)
    record=dict(sha256=sha(dest),cache=sha(D/'annex.npz'),ground_xy_unchanged=True,pinned=int(sum(locked)),delta_pins_m=float(max(abs(dz[locked]))),
        changes=int(sum(dz!=0)),range_m=[float(min(dz)),float(max(dz))],surfaces=len(records),contacts=count,
        above=sum(f['positive']for f in records.values()),peak_m=max(f['peak_m']for f in records.values()),checks=records)
    save(D/'surface_final.json',record)
    log('contact',len(records),count,record['above'],record['peak_m'],record['changes'],record['range_m'])
if __name__=='__main__':verify()