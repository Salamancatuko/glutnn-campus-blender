"""Resolve conflicts against the same footprint, road, water and sport masks as P07,
extended by the exact P08 stair and paving boundaries. Preserve all instance attributes."""
from geo8 import *
import landscape as old
from collections import Counter
from functools import lru_cache
from itertools import chain
from shapely import union_all
from scipy.spatial import cKDTree
rand=np.random.default_rng(720708)
ref=read(D/'frozen.json')
gdata=np.load(D/'annex.npz')
h=grid(gdata[ter],mesh(ter)[1])
def floor(xy):return np.array(h(*np.asarray(xy).T))
def oldheight(xy):return ground(*np.asarray(xy).T)
def offset(points):
    p=points[:,:2];q=floor(p)-oldheight(p)
    return np.where(np.isfinite(q),q,0)
extra=[box(59.72,41.31,61.72,47.62),box(72.28,41.31,74.28,47.62)]
for d in read(D/'doors.json')['entries'].values():
    t=np.radians(d['r']);x=d['x']+.7*np.sin(t);y=d['y']-.7*np.cos(t)
    extra.append(old.localbox(x,y,d['width']+.36,1.68,d['r']))
# Include the full ground-floor projection of each glazed teaching portico.
for tag,x,y,r,z,w,hh in read(D/'doors.json')['glazing']:
    if tag.startswith('A0'):
        t=np.radians(r);u=x+1.09*np.sin(t);v=y-1.09*np.cos(t)
        extra.append(old.localbox(u,v,10.6,3.87,r))
paved=union_all([sh.from_wkt(read(D/'annex.json')['hardscape']),*extra])
block=union_all([paved,old.hands])
# Include detailed projections of the outboard columns of the rotated C03 gallery.
arch=union_all([old.large,old.localbox(-315.41,-201.33,65.5,1.11,21),box(-326.95,-204.51,-326.37,-203.9),box(395.6,-82.8,414.,-69.),box(404.8,-109.94,414.0,-69.),box(400.,-145.,413.6,-118.),box(179.,-57.,192.6,-34.6),
                box(105.3,-5.,116.65,2.),box(111.5,-89,187.5,-57.),box(59.6,40.8,74.,54.1)])
@lru_cache(None)
def expanded(i,r):
    geom=(paved,block,arch,old.watermask,old.asphalt)[i].buffer(r,quad_segs=4)
    sh.prepare(geom)
    return geom
def inside(i,r,xy):
    return sh.intersects_xy(expanded(i,r),*np.array(xy).T)
def clear(pts,ind,rb,p,water,road):
    ok=~inside(1,p,pts)&~inside(2,rb,pts)&~inside(3,water,pts)
    if road>p:ok&=~inside(4,road,pts)
    return ok
def candidates(p,r,n):
    a=rand.uniform(0,math.tau)+np.arange(n)*2.399963
    t=r*np.sqrt((np.arange(n)+.63)/n)
    return p+np.column_stack([np.cos(a),np.sin(a)])*t[:,None]
def relocate(p,opt,occupied=None,gap=.22,preferred=None):
    for r,n in [(3.0,90),(7.,160),(19,410),(46,740),(90,1350)]:
        pts=candidates(p,r,n)
        if preferred is not None:pts=np.vstack([preferred,pts])
        ok=clear(pts,0,*opt)
        if occupied is not None:ok&=occupied.query(pts)[0]>=gap
        pts=pts[ok]
        if not len(pts):continue
        z=floor(pts)
        steep=(np.abs(floor(pts+[.42,0])-floor(pts-[.42,0]))+np.abs(floor(pts+[0,.42])-floor(pts-[0,.42])))>.54
        if not steep.all():return pts[np.flatnonzero(~steep)[0]]
    raise ValueError((p,opt))
def scatter():
    points={k:v.astype('d') for k,v in np.load(D/'scatter.npz').items()}
    radius=np.load(D/'foliage_radii.npz')
    prop={k:np.array(ref['matrices'][k])[:3,3] for k in read(D/'prop_radii.json')}
    radii=read(D/'prop_radii.json')
    meta={};newprop={};reported=[];large=[];work=[];moves=Counter();dz=Counter()
    for k,a in points.items():
        if k.endswith(('Rocks','Reeds')):continue
        tree=k.endswith(('Canopy','Copse','Shelterbelt','Brush'))
        gap=1.53 if tree else (.262 if k.endswith('Grass') else 1.07 if k.endswith('Understory') else .472)
        x,y=a[:,:2].T
        keep=(x>-584.5)&(x<734.5)&(y>-389.5)&(y<479.5)
        keep&=(((x-338)/10.15)**2+((y+150)/15.2)**2>=1)
        if k.startswith('GN_') and k.endswith(('Shrub','Understory')):keep&=~old.planter(a)
        bad=inside(0,gap,a[:,:2])&keep
        if tree:large.extend(a[~bad,:2])
        change=offset(a[keep])
        a[keep,2]+=change
        dz[k]=int((abs(change)>1e-5).sum())
        for i in np.flatnonzero(bad):
            r=radius[k][i];rb=math.ceil(r+.8) if tree else 1.65 if k.endswith('Understory') else .66 if k.endswith('Shrub') else .46
            opt=(rb,gap,.36,2.65 if tree else gap)
            work.append((r,k,int(i),a[i],opt,tree))
        meta[k]=dict(gap=gap,active=int(sum(keep)))
    for k,pos in prop.items():
        x,y=pos[:2]
        if not (-584.5<x<734.5 and -389.5<y<479.5) or '_Isl_' in k:continue
        tree=k.startswith(('HillTree_','Tree_','Palm_'))
        gap=1.57 if tree else 1.02 if k.startswith(('Bench_','flag_')) else .57
        if k.startswith(('board_','shed_','bins_','Shrub_')):gap=max(gap,math.ceil(radii[k]*4.)/4.)
        bad=bool(inside(0,gap,pos[:2]))
        if not bad:
            if not k.startswith('Shrub_'):large.append(pos[:2])
            delta=offset(pos[None,:])[0]
            if abs(delta)>.0001 and not k.startswith('Bench_Hz'):
                newprop[k]=pos+[0,0,delta];dz[k.split('_')[0]]+=1
            continue
        r=radii[k];opt=(math.ceil(r+.86),gap,.32,2.6 if tree else .64)
        work.append((r,k,-1,pos,opt,tree))
    occ=cKDTree(large)
    for r,k,i,pos,opt,tree in sorted(work,key=lambda a:-a[0]):
        gap=(3.77 if tree else 1.75 if i<0 else 1.02 if k.endswith('Understory') else .53 if k.endswith('Shrub') else .16)
        xy=pos[:2].copy();target=[143.95,-92.3] if k=='flag_01900' else None
        # Keep crown tips outside the concrete cheeks of the C14 west approach.
        if k=='Tree_St_0233':target=[-95.85,158.21]
        n=relocate(xy,opt,occ,gap,target)
        if tree or i<0:large.append(n);occ=cKDTree(large)
        label=k if i>=0 else k.split('_')[0]
        mm=np.linalg.norm(n-xy)
        if i<0:dip=.066 if k.startswith('Palm') else .096 if tree else .038 if k.startswith('Lamp_') else .014
        else:dip=float(floor(xy)-pos[2])
        xyz=np.r_[n,float(floor(n))-dip]
        if i>=0:points[k][i]=xyz
        else:newprop[k]=xyz
        moves[label]+=1
        reported.append(dict(obj=k,i=i,from_xy=xy,to=xyz,m=round(mm,4)))
    for k,d in meta.items():
        a=points[k]
        assert not inside(0,d['gap']-.0003,a[:,:2]).any(),k
    # Plant individual P06 shrub instances in narrow, evidence-based borders.
    add=[];groups=Counter()
    def shrub(group,x,y,z,s):
        add.append([x,y,z,s,rand.uniform(0.,math.tau),1.]);groups[group]+=1
    for x in (60.31,60.82,73.18,73.69):
        for y in np.linspace(41.76,47.07,15):
            u=x+rand.uniform(-.035,.035);v=y+rand.uniform(-.046,.046)
            z=16.17+(v-41.39)*2.87/6.11-.075
            shrub('C09',u,v,z,rand.uniform(1.65,2.03))
    def border(group,a,b,y):
        for v in [y,y+.43]:
            xx=np.linspace(a,b,1+int((b-a)/.376));pts=np.column_stack([xx,xx*0.+v])+rand.uniform(-.028,.028,(len(xx),2))
            ok=clear(pts,0,.74,.49,.26,.55)&(occ.query(pts)[0]>.60)
            for x,u in pts[ok]:shrub(group,x,u,float(h(x,u))-.048,rand.uniform(1.44,1.77))
    for k,x,y in [('A05',118.5,-183.15),('A06',121.,-135.55)]:
        border(k,x-15.25,x-7.45,y);border(k,x+7.47,x+14.85,y)
    border('B03',376.,384.,-103.6)
    # Stand hedges at the two outdoor courts. Preserve the original core and the openings.
    for x,y,s,grade,z in [(-194.81,54.36,1,.0227,11.72),(-270.45,49.52,-1,.0108,11.17)]:
        for ymin,ymax in [(y-28.55,y-.39),(y+1.45,y+29.59)]:
            for j,t in enumerate(np.linspace(ymin,ymax,75)):
                u=x+(t-y)*grade
                shrub('Court',u+s*.058,t,z-.646+rand.uniform(-.06,.012),rand.uniform(1.68,2.02))
                shrub('Court',u+s*.167,t+.103,z-.233+rand.uniform(-.083,.052),rand.uniform(1.40,1.82))
    np.savez_compressed(D/'plant_fit.npz',**{k:v.astype('f') for k,v in points.items()},P08_Border_Shrub=np.asarray(add,'f'))
    report=dict(moved=moves,reanchored=dz,details=reported,props=newprop,borders=dict(groups),meta=meta,
                retained=sum(len(a) for a in points.values()),original_positions=int(sum(len(a) for a in points.values()))-sum(i['i']>=0 for i in reported),
                conflict_mask=sh.to_wkt(paved,rounding_precision=5))
    save(D/'plant_review.json',report)
    log('retained',report['retained'],'moved',moves,'borders',dict(groups),'reanchored',sum(dz.values()))
    log('furthest',[(q['obj'],q['m'])for q in sorted(reported,key=lambda p:-p['m'])[:6]])
if __name__=='__main__':scatter()