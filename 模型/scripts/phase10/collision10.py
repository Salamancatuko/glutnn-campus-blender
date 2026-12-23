"""Check evaluated fine leaf meshes against architectural mesh triangles, not cutouts.
Run in background on the exact saved scene. Keep planter and island contacts separate."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from paths10 import T as OUT
from stage import *
D8=D.parent/"phase08"
from buildings.refine_angles import get_mask
from itertools import product
from functools import lru_cache
C.view_layer.update()
dg=C.evaluated_depsgraph_get()
mask=get_mask()
mask.road_segs.clear()
for k,p in read(D/'profiles.json').items():
    pts=p['xy']
    for (x,y),(u,v) in zip(pts,pts[1:]):
        mask.road_segs.append((x,y,u,v,p['power']*.5,min(x,u),max(x,u),min(y,v),max(y,v)))
# Reduce the per-point road check to the adjacent cells, using the native SpatialMask predicate.
spatial={}
for e in mask.road_segs:
    for i in range(math.floor((e[5]-6.)/25),1+math.floor((e[6]+6.)/25)):
        for j in range(math.floor((e[7]-6.)/25),1+math.floor((e[8]+6.)/25)):
            spatial.setdefault((i,j),[]).append(e)
gate=get('SG_Center_Planter').matrix_world.inverted()
def planter(k,pos):
    if k not in ('GN_Shrub','GN_Understory'):return False
    p=gate@pos
    return ((abs(p.x)<4.76 and .8<=abs(p.y)<=1.06) or ((p.x+17.5)/1.9)**2+((p.y+3.7)/.81)**2<1 or ((p.x-19.8)/2.27)**2+((p.y+3.65)/.81)**2<1)
@lru_cache(None)
def bounds(m):
    a=np.empty((len(m.vertices),3),'f');m.vertices.foreach_get('co',a.ravel())
    return [V(p) for p in product(*zip(a.min(0),a.max(0)))]
def extent(o,M):
    vv=[M@p for p in bounds(o.data)]
    return [f(p[i] for p in vv) for f in [min,max] for i in range(3)]
def tree(o,M):
    v=coords(o);A=np.array(M);vv=v@A[:3,:3].T+A[:3,3]
    o.data.calc_loop_triangles()
    t=np.empty((len(o.data.loop_triangles),3),'i')
    o.data.loop_triangles.foreach_get('vertices',t.ravel())
    return BVHTree.FromPolygons(vv.tolist(),t.tolist(),all_triangles=True,epsilon=.00001)
leaves=[];counts=Counter();violations=[];hist=Counter()
for o in B.collections['Env_Props'].all_objects:
    if o.name.startswith(('Tree_','HillTree_','Palm_','Shrub_')) and not o.hide_render:
        leaves.append((o,o.matrix_world.copy(),o.name))
extra_trees = [o for o in B.objects if o.name.startswith(('P10_Huizhi_Palm_','P10_Arch_Palm_','P10_Bank_Tree_'))]
for o in extra_trees:
    leaves.append((o,o.matrix_world.copy(),o.name))
for inst in dg.object_instances:
    if inst.is_instance and inst.parent and inst.parent.name.startswith(('GN_','P07_Live_','P08_Border_')):
        name=inst.parent.name;counts[name]+=1
        leaves.append((inst.object.original,inst.matrix_world.copy(),name))
log('instances',counts)
log('explicit P10 trees',len(extra_trees))
geo=np.array([extent(o,M) for o,M,k in leaves])
for o,M,k in leaves:
    x,y,z=M.translation
    if planter(k,M.translation):hist['gate']+=1;continue
    if not (-580<x<730 and -388<y<478):continue
    if k.endswith(('Reeds','Rocks')):hist['water_features']+=1;continue
    if ((x-338)/10.15)**2+((y+150)/15.2)**2<1.:hist['island']+=1;continue
    mask.road_segs=spatial.get((math.floor(x/25),math.floor(y/25)),())
    for reason,failed in [('building',mask.hits_building(x,y,0.)),('road',mask.hits_road(x,y,0.)),('water',mask.hits_water(x,y,0.))]:
        if failed:violations.append([reason,k,[x,y,z]])
log('footpoint checks',len(violations),hist,violations[:2])
from avenue10 import LAMPS
active=set(LAMPS)|{o.name for c in ['Zone_A_Teaching','Zone_B_AdminLib','Zone_C_Dorms','Zone_D_SportsOther','B01_SouthGate'] for o in B.collections[c].all_objects}
pairs=0;checks=0;hits=[];bed=Counter();trees={}
for o in B.objects:
    if o.type!='MESH' or o.hide_render or not len(o.data.polygons):continue
    if '--local' in sys.argv and o.name not in LAMPS and not o.name.startswith(('P10_Book','P10_Feimeng','P10_Duxing_North','P10_Duxing_South','P10_Huizhi','P10_Avenue','P10_Gate','P10_Pavilion_','P10_Court_Tile','P10_Court_Gutter')):continue
    if o in extra_trees:continue
    if o.name.startswith(('P10_Garden_Wisteria','P10_Gate_Blossoms','P10_Court_Topiary','P10_Huizhi_Evergreens','P10_Arch_Hedges','P10_Cube_Flowers','P10_Cube_Edges','P10_Eye_Parterres','P10_Xiuya_Azaleas','P10_Admin_Borders','P10_Garden_Entry_Planting','P10_Library_Edging','P10_Library_Planters','P10_Court_Trunk_Lime','P10_Garden_Trunk_Lime','P10_Bank_Planting','P10_Pavilion_Flowers','P10_Pavilion_Rhododendrons','P10_Duxing_Flowers')):continue
    if not (o.name.startswith('P10_') or o.name in active or o.name.startswith(('P065_','P066_','P06_Trim_','SG_','P08_Entrance_','P08_Doors_','P08_Arcade_','P08_Library_','P08_Stair_','P08_Porch_','P08_Glazed_','P09_Stair_','P09_Guards_'))):continue
    ext=extent(o,o.matrix_world)
    near=np.flatnonzero(np.all(geo[:,3:]>=ext[:3],axis=1)&np.all(geo[:,:3]<=ext[3:],axis=1))
    if o.name=='P08_Glazed_Leaves':
        local=np.zeros(len(geo),bool)
        for _,x,y,r,z,w,h in read(D8/'doors.json')['glazing']:
            left=np.array((x-w*.5-.36,y-w*.5-.36,z-.02));right=np.array((x+w*.5+.36,y+w*.5+.36,z+h+.10))
            local|=np.all(geo[:,3:]>=left,axis=1)&np.all(geo[:,:3]<=right,axis=1)
        near=np.flatnonzero(local)
    checks+=1
    if not len(near):continue
    base=tree(o,o.matrix_world)
    for i in near:
        leaf,mat,k=leaves[i];pairs+=1
        if len(leaf.data.vertices)>80000:
            if leaf.data.name not in trees:trees[leaf.data.name]=tree(leaf,Matrix.Identity(4))
            touch=trees[leaf.data.name].overlap(tree(o,mat.inverted()@o.matrix_world))
        else:touch=base.overlap(tree(leaf,mat))
        if not touch:continue
        if planter(k,mat.translation) and o.name in ('SG_Center_Planter','SG_Apron_Plaza'):
            bed[o.name]+=1
        else:
            hits.append([o.name,k,list(mat.translation),len(touch)])
            log('plant intersection',hits[-1])
    del base
    if checks%23==0:log('triangles checked',checks,pairs,len(hits))
save(OUT/('collisions_'+sys.argv[-1]+('_local' if '--local' in sys.argv else '')+'.json'),dict(sha256=sha(B.filepath),added_trees=len(extra_trees),instances=counts,plants=len(leaves),buildings=checks,broadphase=pairs,origin_violations=violations,overlaps=hits,counts=hist,planter_contact=bed))
log('collision checks',checks,pairs,len(hits),hits[:4])
assert hist['gate']==1571 and not hits and not violations