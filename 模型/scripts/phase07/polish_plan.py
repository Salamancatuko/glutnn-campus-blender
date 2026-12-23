"""Final camera clearances, model-boundary planting belts and a corrected road end-cap mask."""
from landscape import *
from shapely import MultiPoint
from collections import defaultdict
h=get_h()
pl=np.load(D/'planting.npz')
catalog=read(D/'props.json')
xy=defaultdict(list)
for k in pl.files:
    for j,p in enumerate(pl[k]):xy[k].append(p[:3])
for k,v in catalog.items():xy[k].append(v['xyz'])
xy={k:np.array(v,dtype=float) for k,v in xy.items()}
def is_tree(k):return k.startswith(('Tree_','Palm_','HillTree_')) or k.endswith(('Canopy','Copse','Brush'))
def radius(k,i):
    if k in catalog:return tpl[obj[k]['m']]['radius']*max(obj[k]['scale'])
    return {'Canopy':3.72,'Copse':4.83,'Brush':.25,'Understory':3.72,'Grass':.13,'Shrub':.25}.get(k.split('_')[-1],.4)*pl[k][i,3]
def area(points):return MultiPoint(points).convex_hull
vistas=merged([area([(200.,47.),(192.,75.),(224.,99.),(235.,78.)]).buffer(3.4),
    area([(231.,74.),(248.,95.),(269.,99.),(257.,78.)]).buffer(2.3),
    area([(180.,75.),(216.,96.),(227.,84.),(197.,65.)]).buffer(2.15),
    area([(74.,-16.),(93.,-16.),(106.,-74.),(92.,-75.),(75.,-46.)]).buffer(1.4),
    area([(239.,-212.),(268.,-213.),(263.,-270.),(238.,-279.)]),
    area([(257.,-67.),(280.,-89.),(269.,-97.),(242.,-67.)]).buffer(1.35)])
sh.prepare(vistas)
# Recreate the conservative capsule check used in env_props.py, including round ends.
segments=merged([LineString(q['xy']).buffer(q['power']/2+.19,quad_segs=4) for q in P.values()])
sh.prepare(segments)
wanted={};why={}
for k,q in xy.items():
    if k.endswith(('Rocks','Reeds')):continue
    tree=is_tree(k)
    if not tree and k not in pl.files:continue
    bad=inside(segments,q[:,:2])
    if k in ('GN_Shrub','GN_Understory'):bad&=~planter(q)
    if tree:bad|=inside(vistas,q[:,:2])
    for i in np.flatnonzero(bad):
        wanted[(k,int(i))]=q[i];why[k,int(i)]='visibility' if tree else 'verge'
report=read(D/'collisions_land.json') if (D/'collisions_land.json').exists() else {}
for row in report.get('origin_violations',[])+report.get('overlaps',[]):
    label,k,p=row[:3];i=int(np.argmin(np.linalg.norm(xy[k]-p,axis=1)))
    if np.linalg.norm(xy[k][i]-p)>.05:raise ValueError(row)
    wanted[k,i]=xy[k][i];why[k,i]=label
# For moved plants additionally exclude projected eaves and porticos of the actual meshes.
overhang=merged([box(*v['bbox'][0][:2],*v['bbox'][1][:2]).buffer(2.1) for n,v in obj.items()
    if (n.startswith(('P065_','P066_','P06_Trim_','SG_')) or n in [b['id'] for b in buildings.values()]) and v['t']=='MESH' and v['render']])
sh.prepare(overhang)
occupied=np.array([v[:2] for k,q in xy.items() if is_tree(k) or k.startswith(('Lamp_','board_','Bench_')) for i,v in enumerate(q) if (k,i) not in wanted])
occ=cKDTree(occupied)
extra=[];change=[]
for (k,i),a in wanted.items():
    tree=is_tree(k)
    r=radius(k,i)
    for d in ([17.,34.,72.,140.] if tree else [3.,7.,18.,34.]):
        q=localpts(a[:2],d,360)
        safe=clear(q,np.ceil(r+.89),1.1 if tree else max(.3,r+.09),.58,1.82 if tree else .55)&~inside(segments,q)&~inside(vistas,q)&~inside(overhang,q)
        q=q[safe]
        if tree and len(q):q=q[occ.query(q)[0]>3.77]
        if tree and extra and len(q):q=q[cKDTree(extra).query(q)[0]>4.39]
        if len(q):
            p=q[0]
            if tree:extra.append(p)
            dz=.097 if tree else .02 if k.endswith('Grass') else .056
            change.append(dict(key=k,i=i,old=a,xyz=[p[0],p[1],float(h(*p))-dz],reason=why[k,i]))
            break
    else: raise ValueError((k,i,a))
# The outer road vectors end at the edge of the source map. Use staggered shelterbelts
# at the cut lines instead of extrapolating new traffic infrastructure past the area.
belt=[]
for x,y,rx,ry,n in [(-451.,-279.,49.,55.,330),(684.,-158.,33.,54.,250),
    (-344.,-324.,68.,28.,245),(-103.,-301.,68.,22.,300),(469.,-302.,66.,32.,310),
    (648.,-86.,41.,69.,200),(-420.,-181.,32.,95.,290),(-460.,-55.,49.,122.,240),
    (240.,-348.,231.,41.,500),(-188.,-352.,202.,32.,530)]:
    q=localpts([0.,0.],1.,n)*[rx,ry]+[x,y]
    ok=clear(q,8.,1.82,2.,2.4)&~inside(segments,q)&(q[:,1]>-384.)&(q[:,0]<723.)
    pts=q[ok]
    if len(pts):pts=pts[occ.query(pts)[0]>4.75]
    for p in pts:
        if any(np.sum((t-p)**2)<5.3**2 for t in belt[-240:]):continue
        belt.append(p)
a=np.array(belt)
forest=np.column_stack([a,h(*a.T)-.15,rng.uniform(1.1,1.85,len(a)),rng.uniform(0.,6.28,len(a)),np.full(len(a),1.25)])
dump(D/'polish_plan.json',dict(shifts=change,trees=forest,reason_counts=dict(Counter(q['reason'] for q in change)),source=report.get('sha256','')))
print('shifts',len(change),Counter(q['reason'] for q in change),'belt',len(belt))
