"""Extract continuous curves from actual P09 walking meshes. Only needed to regenerate shores10.json.
Run survey10.py on the unmodified milestone before using this optional fitter.
"""
from paths10 import *
import shapely as sh
from scipy.spatial import cKDTree
def main():
    D=T/'site'
    def mesh(k):return np.load(D/(k+'.npz'))
    def poly(k):
        f=mesh(k)
        return sh.union_all(sh.polygons(f['v'][f['t'],:2])).buffer(0)
    points=js(D/'locations.json')
    def cloud(prefixes,sources):
        p=np.array([pt[:2] for k,pt in points.items() if k.startswith(prefixes)]).reshape(-1,2)
        return cKDTree(np.vstack([p]+[mesh(k)['v'][:,:2] for k in sources]))
    tall=cloud(('Tree_','Palm_'),['GN_Canopy','GN_Copse','P07_Live_Canopy','P07_Live_Copse'])
    places=cloud(('Bench_','Lamp_','bins_'),[])
    shrubs=cloud((),['GN_Understory','GN_Shrub','GN_Brush','P07_Live_Understory','P07_Live_Shrub'])
    grass=cloud((),['GN_Grass','P07_Live_Grass'])
    out={}
    for name,k,w,count in [('lake','Env_Feimeng_Walkway',1.175,14),('pond','P07_Xiuya_Walk',.842,6)]:
        allpaths=poly(k);walk=max(sh.get_parts(allpaths),key=lambda v:v.area)
        inner=sh.Polygon(max(walk.interiors,key=lambda u:u.length))
        line=inner.buffer(w).exterior.simplify(.044)
        xy=np.asarray(line.coords);n=line.length
        assert walk.covers(line)
        lamps=[]
        # Use the verge, never a walking surface or a retaining face.
        for i in range(count):
            u=(i+.311)/count*n
            options=[]
            rough=np.array(line.interpolate(u).coords[0])
            refine=name=='lake' and min(np.linalg.norm(rough-j) for j in [[329.4726,-196.072],[359.6438,-111.3409]])<8.3
            for dd in np.arange(-9.,9.1,.25) if refine else [0,1.,-1.,2.,-2.,3.,-3.,4.5,-4.5,6,-6,7.,-7.]:
                for dz in np.arange(1.68,2.82,.12) if refine else [1.786,2.066,2.35,1.65,2.68]:
                    c=line.interpolate((u+dd)%n)
                    a,b=[np.array(line.interpolate((u+dd+k)%n).coords[0])for k in (-.85,.85)]
                    d=b-a;d=d/np.linalg.norm(d)
                    t=np.array([-d[1],d[0]])
                    point=np.array(c.coords[0]);q=point+t*dz
                    if inner.contains(sh.Point(q)):q=point-t*dz
                    clear=sh.Point(q).distance(allpaths)
                    if not .37<clear<1.8:continue
                    if name=='lake' and np.linalg.norm(q-[304,-129])<8.4:continue
                    dist=[z.query(q)[0] for z in [tall,places,shrubs,grass]]
                    if min(np.array(dist)-[2.89,2.35,.88,.204])<0:continue
                    # Ground clearance alone misses the canopy of Tree_Lk_0602 and the square pedestal corners.
                    if name=='lake' and np.linalg.norm(q-np.array(points['Tree_Lk_0602'][:2]))<4.96:continue
                    if refine and dist[3]<.395:continue
                    score=abs(dd)*.572+abs(clear-.779)*2.-.3*min(5.,dist[0])-.291*min(dist[2],3.)
                    if lamps and min(np.linalg.norm(q-p['xy'])for p in lamps)<11:continue
                    options.append((score,dict(xy=q.round(4),direction=np.arctan2(d[1],d[0]),edge_m=clear,nearest_m=dist)))
            if options:lamps.append(min(options,key=lambda c:c[0])[1])
        out[name]=dict(deck=k,centerline=xy.round(5),length=n,lamps=lamps,verge=min(t['edge_m'] for t in lamps))
        say(name,len(lamps),round(n,2),len(xy))
    save(S/'shores10.json',out)
if __name__=='__main__':main()