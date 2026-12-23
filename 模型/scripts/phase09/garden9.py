"""Re-register plants and lights locally. No asset instancing, scale or yaw changes."""
from roadbed9 import *
import math
import plant8 as previous
rng=np.random.default_rng(720709)
old=np.load(PRE/'plant_fit.npz')
radii=np.load(PRE/'foliage_radii.npz')
propdim=read(PRE/'prop_radii.json')
verge=read_shapes('kerb')['lines'].buffer(.107,quad_segs=3)
active=read_shapes('active')
project=uniongs([ext,add,sw.difference(sidewalk),walkcuts,verge],.011)
allpave=uniongs([hard,project,previous.paved],.015)
block=uniongs([allpave,previous.old.hands,previous.arch],.02)
@lru_cache(None)
def blocked(k,pad):
    g=[project,block,newroad,previous.arch,previous.old.watermask,facade][k].buffer(pad,quad_segs=4)
    sh.prepare(g)
    return g
def excludes(k,pad,pts):
    return inside(blocked(k,pad),np.array(pts)[:,:2])
def limits(k,i):
    if i>=0:
        tree=k.endswith(('Canopy','Copse','Brush','Shelterbelt'))
        r=float(radii[k][i]) if k in radii else .46
        gap=1.06 if tree else (1.10 if k.endswith('Understory') else .32 if k.endswith('Grass') else .54 if k.endswith('Shrub') else .47)
        if k=='P08_Border_Shrub':gap=.425
        return r,gap,(2.87 if tree else 1. if k.endswith('Understory') else .47 if 'Shrub' in k else .175),tree
    tree=k.startswith(('Tree_','HillTree','Palm_'))
    r=float(propdim.get(k,.62))
    gap=1.10 if tree else .27 if k.startswith('Lamp') else np.ceil((r+.15)*10.)/10.
    return r,float(gap),(2.90 if tree else 1.30),tree
def choose(k,pos,opt,occ):
    r,gap,inter,tree=opt
    rb=round(min(2.85,r*.6+.39)*2)/2. if tree else .45 if k.startswith('Lamp') else math.ceil(r+.58) if not k.startswith(('GN_','P07_Live','P08_Border')) else 1.80 if 'Understory' in k else .80
    if k=='Tree_St_0467':rb=5.31
    candidates=[]
    if k.startswith(('Lamp','Tree_','Palm_')):
        # Favour the same station, just behind the new edge. Preserve the
        # original alignment of street trees and poles wherever it still fits.
        l=min(lanes.values(),key=lambda g:g.distance(Point(pos)))
        p,u=tf(l,l.project(Point(pos)));n=left(u)
        if np.dot(pos-p,n)<0:n*=-1
        candidates=[pos+n*offset+u*a for a in (0.,.43,-.43) for offset in np.arange(.12,5.4,.17)]
    for b,N in [(3.0,114),(6.,294),(12.,585),(23.,480),(53.,900),(92.,1350)]:
        s=b*np.sqrt((np.arange(N)+.61)/N);t=np.arange(N)*2.3999632+rng.uniform(0.,6.28)
        pts=pos+np.stack([s*np.cos(t),s*np.sin(t)],1)
        if candidates:pts=np.vstack([candidates,pts])
        good=~excludes(1,gap,pts)&~excludes(3,rb,pts)&~excludes(4,.4,pts)
        if k=='Tree_St_0467':good&=pts[:,1]>-158.2
        if tree:good&=~excludes(2,2.22,pts)&~excludes(5,math.ceil((r+.39)*2.)/2.,pts)
        if occ is not None:good&=occ.query(pts)[0]>inter
        ids=np.where(good)[0];q=pts[ids]
        if not len(q):continue
        dx=height9(q+[.35,0])-height9(q-[.35,0])
        dy=height9(q+[0,.35])-height9(q-[0,.35])
        grad=np.hypot(dx,dy)/.7
        score=np.linalg.norm(q-pos,axis=1)+grad*1.7
        if candidates:score+=(ids>=len(candidates))*1.42
        score[grad>(.51 if tree else .235 if k.startswith(('Lamp','Bench_','bins_','board_','shed_')) else .545)]=np.inf
        if np.isfinite(score).any():return q[np.argmin(score)]
    raise AssertionError((k,pos))
def run():
    geo=ground9()
    oldgeo=TIN(data[ter],data[ter+'__tri'])
    work=[];reserve=[];new={};transforms={};stats=[];counts=Counter();dzs=Counter();touched={}
    high=[]
    for k,p in props.items():
        if k.startswith(('car','flag_','shed_')) or '_Isl_' in k:continue
        x,y=p[:2]
        if not (-583<x<730 and -389<y<475):continue
        r,gap,inter,tree=limits(k,-1)
        bad=bool(excludes(0,gap,p[None])[0])
        # Preserve special sculpture furniture whenever the mask is unchanged.
        if bad:
            work.append((k,-1,p.copy(),(r,gap,inter,tree)))
        else:
            reserve.append(p[:2]);change=(geo.sample(p[None,:2])-oldgeo.sample(p[None,:2]))[0]
            if abs(change)>.001 and not k.startswith('Bench_Hz'):
                transforms[k]=p+[0,0,change];dzs[k.split('_')[0]]+=1
    for k in old:
        orig=old[k][:,:3];p=orig.astype('d').copy();new[k]=p
        if k.endswith(('Reeds','Rocks','Shelterbelt')):continue
        x,y=p[:,:2].T
        ok=(x>-583)&(x<731)&(y>-389)&(y<475)&(((x-338)/10.15)**2+((y+150)/15.2)**2>1)
        if k.startswith(('GN_Shrub','GN_Understory')):ok&=~previous.old.planter(p)
        # C09 planters and the high clipped hedges on top of the court walls.
        if k=='P08_Border_Shrub':
            ok&=~((y>41.)&(y<48.)&(x>59.)&(x<74.9))
            ok&=~((y>21.)&(y<85.)&(x<-189.)&(x>-278.))
        opt=limits(k,0)
        bad=ok&excludes(0,opt[1],p)
        if opt[-1]:reserve.extend(p[~bad,:2])
        good=np.flatnonzero(ok&~bad)
        change=geo.sample(p[good,:2])-oldgeo.sample(p[good,:2])
        z=abs(change)>.0001
        p[good[z],2]+=change[z];dzs[k]=int(z.sum())
        work.extend((k,int(i),p[i].copy(),limits(k,i)) for i in np.where(bad)[0])
    log('relocate',len(work),Counter(k if i>=0 else k.split('_')[0]for k,i,_,_ in work))
    occ=cKDTree(reserve)
    for k,i,p,opt in sorted(work,key=lambda e:(not e[0].startswith('Lamp_'),not e[-1][-1],-e[-1][0])):
        q=choose(k,p[:2],opt,occ)
        if i<0 or opt[-1]:
            reserve.append(q);occ=cKDTree(reserve)
        h=float(geo.sample(q[None])[0])
        dz=oldgeo.sample(p[None,:2])[0]-p[2]
        if i<0:dz=.066 if k.startswith('Palm') else .096 if opt[-1] else .038 if k.startswith('Lamp') else .014
        xyz=np.r_[q,h-dz]
        if i<0:transforms[k]=xyz
        else:new[k][i]=xyz
        key=k if i>=0 else k.split('_')[0];counts[key]+=1
        stats.append(dict(key=k,index=i,old=p,to=xyz,dist=np.linalg.norm(q-p[:2])))
    new={k:v.astype('f')for k,v in new.items()}
    for k,v in new.items():
        assert len(v)==len(old[k]) and np.isfinite(v).all()
    from seat9 import sink
    roots=sink(transforms)
    for row in stats:
        if row['index']<0:row['to']=transforms[row['key']]
    save(OUT/'root_fit.json',roots)
    np.savez(TEMP9/'plants9.npz',**new)
    save(OUT/'landscape.json',dict(points=sum(len(v)for v in new.values()),props=transforms,relocations=stats,
        moved=dict(counts),z_only=dict(dzs),max_distance=max(row['dist'] for row in stats)))
    log('points',sum(len(v) for v in new.values()),'transforms',len(transforms),'max move',max(row['dist']for row in stats))
if __name__=='__main__': run()