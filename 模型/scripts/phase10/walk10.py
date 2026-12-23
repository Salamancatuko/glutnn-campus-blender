"""Reuse P09 sampling on the actual P10 surfaces and include all new obstructions.
A second set of traces reaches the three lake pavilion entries and the Duxing court.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from paths10 import *
import bpy
import routes9 as w
from mathutils.bvhtree import BVHTree
from mathutils import Vector as V
from math import cos,sin,pi,radians
B=bpy.data
from functools import lru_cache
@lru_cache(None)
def localtree(m):
    coords=np.empty((len(m.vertices),3),'f')
    m.vertices.foreach_get('co',coords.ravel())
    m.calc_loop_triangles()
    tri=np.empty((len(m.loop_triangles),3),'i')
    m.loop_triangles.foreach_get('vertices',tri.ravel())
    return BVHTree.FromPolygons(coords.tolist(),tri.tolist(),all_triangles=True)
class TreeInstance:
    def __init__(self,o):
        self.local=localtree(o.data);self.mat=o.matrix_world.copy();self.inv=self.mat.inverted()
    def ray_cast(self,x,d,distance):
        direction=self.inv.to_3x3()@V(d)
        p=self.local.ray_cast(self.inv@V(x),direction.normalized(),distance*direction.length)[0]
        return (self.mat@p if p is not None else None,None,None,None)
def bvh(o):
    if o.name.startswith('P10_Bank_Tree_'):return TreeInstance(o)
    t=w.triangles(o)
    return BVHTree.FromPolygons(w.world(o).tolist(),t.tolist(),all_triangles=True)
def measure(tag,local=False):
    dg=bpy.context.evaluated_depsgraph_get()
    seed=js(P/'paths_after.json')
    assert seed['sha256']==ORI and not seed['issues']
    surfaces=w.enriched();obs=w.blockers()
    root=seed['paths'];add={}
    def path(k,points,cap=85.,width=.86):
        add[k]=dict(points=points,cap=cap,width=width)
    for a,k,pts in [(-68,'SE',[(309.86,-137.22),(307.147,-132.91)]),(52,'NE',[(311.424,-119.54),(307.216,-124.96)]),(172,'W',[(296.01,-126.63),(299.086,-127.44)])]:
        def co(d):return (304+d*cos(radians(a)),-129+d*sin(radians(a)))
        path('Pavilion_'+k,pts+[co(4.14),co(2.29),(304.,-129.)],1.56,1.03)
    if B.objects.get('P10_Duxing_WellSteps'):
        path('Duxing_well',[(414.61,-111.008),(425.78,-111.008)],8.399,.91)
        path('Duxing_exterior',[(394.63,-77.73),(406.091,-77.73)],8.4,1.24)
        path('Duxing_balcony',[(406.091,-77.73),(405.401,-81.66),(405.398,-87.16),(405.48,-91.),(405.5,-97.),(405.52,-104.),(405.5,-107.66),(411.2,-108.23),(423.35,-108.23),(425.78,-108.23),(425.78,-111.008)],8.395,.86)
    if B.objects.get('P10_Lake_Lanterns'):
        for n,s in js(S/'shores10.json').items():path('Shore_'+n,s['centerline'],28,.914 if n=='lake' else .838)
    if B.objects.get('P10_Compass_Paving'):
        path('Compass_NS',[(250.5,-28.0),(250.65,-17.32),(250.94,-6.48),(251.,4.),(251.,14.55),(250.6,21.22)],12.5,1.26)
        path('Compass_EW',[(236.,3.86),(251.,4.),(261.52,4.),(268.22,3.318)],12.5,1.26)
        for side in [-1,1]:
            x=251.+side*4.599
            path('Sail_'+('east' if side==1 else 'west'),[(x,4.),(x,6.045)],10.,.911)
    if B.objects.get('P10_Huizhi_Steps'):
        path('Huizhi_Flights',[(250.5,-74.83),(250.5,-62.07),(250.5,-59.02)],8.,3.083)
        path('Huizhi_Marker',[(250.5,-74.87),(250.5,-72.351),(248.147,-72.351),(247.795,-72.617)],7.,.955)
    if B.objects.get('P10_Book_Round'):
        meta=js((O/'build.json') if tag in ('delivery','master') else (T/(tag+'_receipt.json')))
        assert meta['sha256']==sha(B.filepath)
        routes=meta['details']['book']['routes']
        round0,south,east=routes
        path('Book_ring',round0,9.,1.164)
        path('Book_south',south+[(390.128,-43.378)],9.,1.181)
        path('Book_east',east+[(409.334,-42.633)],9.,1.181)
    if B.objects.get('P10_Pavilion_TeaPad'):
        meta=js((O/'build.json') if tag in ('delivery','master') else (T/(tag+'_receipt.json')))
        path('Tea_access',meta['details']['court']['tea']['access'],5.,.951)
    floors=('P10_Pavilion_TeaPad','P10_Book_Round','P10_Book_South','P10_Book_East','P10_Huizhi_Steps','P10_Compass_Paving','P10_Cube_Stonework','P10_Cube_Mosaic','P10_Pavilion_Terrace','P10_Pavilion_Stairs','P10_Duxing_WellSteps','P10_Duxing_Paving')
    for o in B.objects:
        if o.type!='MESH' or o.hide_render or not o.name.startswith('P10_'):continue
        if o.name.startswith(floors):
            surfaces.append((o.name,bvh(o)));continue
        geo=bvh(o)
        v=np.array([list(o.matrix_world@V(t))for t in o.bound_box]);a=v.min(0);b=v.max(0)
        for x in range(math.floor((a[0]-.5)/15),1+math.floor((b[0]+.5)/15)):
            for y in range(math.floor((a[1]-.5)/15),1+math.floor((b[1]+.5)/15)):obs[x,y].append((o.name,geo))
    ext={k:np.array([list(B.objects[k].matrix_world@V(pt)) for pt in B.objects[k].bound_box])[:,:2] for k,_ in surfaces}
    old=B.objects['P065_B03_Training_West']
    school=[(old.name,bvh(old))]
    if B.objects.get('P10_Duxing_Deck'):school.append(('P10_Duxing_Deck',bvh(B.objects['P10_Duxing_Deck'])))
    bad=[];out={};table={**root,**add}
    for k,spec in table.items():
        if local and k in root and not k.startswith(('B03','B04','Plinth','Square','L_Gate','X_South','X_Median','L_Median','X_Fan','L_Garden','R01')):continue
        xy=np.array(spec['points']);lo=xy.min(0)-1;hi=xy.max(0)+1
        h=[(name,tree)for name,tree in surfaces if np.all(ext[name].min(0)<hi) and np.all(ext[name].max(0)>lo)]
        if k.startswith('Duxing'):h+=school
        q=w.route(k,spec,h,obs)
        if q['gaps'] or q['jumps'] or q['low']:
            say(k,{n:(len(q[n]),q[n][:2]) for n in ['gaps','low','jumps'] if q[n]});bad.append(k)
        out[k]=q
    n=len(out)
    rpt=dict(sha256=sha(B.filepath),sampled=n,original=len(out)-len(add),new=len(add),
        old_samples=sum(v['samples']for k,v in out.items()if k in root),new_samples=sum(v['samples']for k,v in out.items()if k in add),
        new_paths=add,results=out,issues=bad,source_measurements=sha(P/'paths_after.json'))
    save(T/('walk_'+tag+('_local' if local else '')+'.json'),rpt)
    say(n,'traces',len(bad),'issues',bad)
    for k in add:say(k,out[k]['steps_max'])
    assert not bad,bad
if __name__=='__main__':measure(args()[0],'local' in args())