"""P07/C. Refit all existing landscape points; keep their meshes, scatter graphs and
attributes. Add shade only in free space outside architecture, paths, sport and water."""
from site_finish import *
from collections import Counter
from functools import lru_cache
import random,time,math
rng=np.random.default_rng(720707)
cars=read(D/'bays.json')
parking=merged([localbox(*q['xy'],6.25,4.03,q['angle']) for q in cars])
large=merged([buildmask,portico,sportmask,box(140.,-2.,169.,1.),box(470.,-93.,502.,-85.),box(471.,-146.,504.,-137.)])
hands=merged([paths,asphalt,curb,parking,patch,stair_mask,extra_stairmask,wallmask,garden,fan,Point(251.,4.).buffer(10.56),Point(304.,-129.).buffer(7.4)])
watermask=merged([g.buffer(1.5) for g in lakes])
for poly in [large,hands,watermask,asphalt]:sh.prepare(poly)
@lru_cache(maxsize=160)
def buffered(which,dt):
    g=(large,hands,watermask,asphalt)[which].buffer(dt,quad_segs=3)
    sh.prepare(g)
    return g
def inside(g,xy):return sh.intersects_xy(g,*xy.T)
def clear(xy,rb,rp,rw=.15,rd=0.):
    chk=~inside(buffered(0,rb),xy)
    chk&=~inside(buffered(1,rp),xy)
    chk&=~inside(buffered(2,rw),xy)
    if rd>rp:chk&=~inside(buffered(3,rd),xy)
    return chk
def localpts(xy,r,n=100):
    rr=np.sqrt(np.arange(1,n+1)/n)*r
    t=np.arange(n)*2.399963+rng.uniform(0.,6.283)
    return np.column_stack([np.cos(t),np.sin(t)])*rr[:,None]+xy
def get_ground(h,xy):
    p=np.asarray(xy)
    return np.asarray(h(*p.T))
def olddata():
    return {k:assets[k].astype(float).copy() for k in assets.files if k.startswith('GN_')}
def newdata():
    return {k:[] for k in ['Canopy','Copse','Shrub','Grass','Reeds','Understory']}
def grow(dest,k,p,s,sl=1.):
    dest[k].append([p[0],p[1],0.,s,rng.uniform(0.,math.tau),sl])
def choose(pos,limits,tree=None,mingap=0.,maxrange=22.):
    a=np.array(pos[:2])
    for rad,n in [(6.,104),(maxrange,288),(maxrange*2.6,500),(160.,1700)]:
        pts=np.concatenate([a[None],localpts(a,rad,n)])
        keep=clear(pts,*limits)
        if tree is not None:keep&=tree.query(pts)[0]>mingap
        if keep.any():return pts[np.flatnonzero(keep)[0]]
    raise ValueError((pos,limits))
def fit():
    h=get_h();z=lambda xy:get_ground(h,xy)
    data=olddata();extra=newdata()
    place={};moved=Counter();beds=0
    big=[];hardware=[];raw=[]
    seat=assets['Env_Feimeng_Lake']
    isl_t=assets['Env_Feimeng_Lake__tri']
    isl_t=isl_t[(isl_t.min(1)>=340)&(isl_t.max(1)<=412)]
    island=sampler(seat[340:413],isl_t-340)
    def isle_z(xy):return np.asarray(island(*xy.T))
    # Fixed furnishings follow the local grade. Lamps keep the original paired light objects.
    props=[k for k,v in obj.items() if v.get('t')=='MESH' and v['render'] and k.startswith(('HillTree_','Tree_','Palm_','Lamp_','bins_','Bench_','Shrub_','flag_','board_','shed_'))]
    alltrees=[];furniture=[]
    for k in props:
        p=obj[k]
        pos=np.array(p['p'])
        if '_Isl_' in k:
            pos[2]=isle_z(pos[None,:2])[0]-.095
            place[k]=dict(xyz=pos,rot=p['rot']);continue
        sc=max(p['scale'])
        radius=tpl[p['m']]['radius']*sc
        if k.startswith(('Tree_','Palm_','HillTree_')):
            alltrees.append((k,pos,radius));continue
        furniture.append((k,pos,radius))
    for k,pos,rad in sorted(furniture,key=lambda item:-item[2]):
        r=obj[k]['rot'].copy();lamp=k.startswith('Lamp_')
        floor=.032;delta=.018
        if k.startswith('Bench_Hz'):
            v=pos[:2]-[250.5,-49.]
            ang=np.arctan2(*v[::-1])
            xy=np.array([250.5,-49.])+np.array([np.cos(ang),np.sin(ang)])*11.37
            r[2]=float(ang+np.pi/2)
            pos[:2]=xy;pos[2]=4.862
            place[k]=dict(xyz=pos,rot=r);hardware.append(xy);continue
        if k.startswith('Bench_Lk'):
            # Move benches to the planted side of the continuous lakeside path.
            g=lakes[0].buffer(5.13).exterior;s=g.project(Point(*pos[:2]))
            prev=np.array(g.interpolate(s-.3).coords[0]);nxt=np.array(g.interpolate(s+.3).coords[0])
            pos[:2]=g.interpolate(s).coords[0]
            r[2]=float(np.arctan2(*(nxt-prev)[::-1]))
        if k.startswith('flag_'):
            pos[:2]=[149.3 if pos[0]>150 else 158.7,-92.]
        gap=.36 if lamp else (.61 if k.startswith(('Bench','bins_','Shrub')) else rad*.88)
        occupied=cKDTree(np.array(hardware)) if hardware else None
        xy=choose(pos,(round(rad+.43,1),round(gap,2),.3,.47),occupied,max(1.25,rad+.69))
        pos[:2]=xy
        if lamp:delta=.038
        elif k.startswith(('board','shed','flag','bins','Bench')):delta=.014
        elif k.startswith('Shrub'):delta=.055
        pos[2]=z(xy[None])[0]-delta
        place[k]=dict(xyz=pos,rot=r);hardware.append(xy)
    # Place crowns away from buildings, while permitting shade over the verge.
    treeocc=cKDTree(hardware)
    for k,pos,rad in sorted(alltrees,key=lambda item:-item[2]):
        rb=math.ceil((rad+.75)*2)/2
        xy=choose(pos,(rb,.6,.35,1.36),treeocc,1.87)
        pos[:2]=xy
        place[k]=dict(xyz=pos,rot=obj[k]['rot']);big.append(xy)
    vv=np.array(big)
    zz=z(vv)
    for i,(k,_,rad) in enumerate(sorted(alltrees,key=lambda item:-item[2])):
        place[k]['xyz'][2]=zz[i]-(.17 if k.startswith('HillTree') else (.066 if k.startswith('Palm') else .096))
    # Recheck any street-tree pair merged by a mask displacement.
    occupied=[np.array(xy) for xy in hardware];spatial={}
    def add_occ(a):
        key=tuple(np.floor(a/5.).astype(int));spatial.setdefault(key,[]).append(a.copy())
    for p in occupied:add_occ(p)
    def spacing(p,d):
        i,j=np.floor(p/5.).astype(int)
        return all((p[0]-a[0])**2+(p[1]-a[1])**2>=d*d for u in range(i-1,i+2) for v in range(j-1,j+2) for a in spatial.get((u,v),()))
    for k,pos,rad in sorted(alltrees,key=lambda t:-t[2]):
        a=place[k]['xyz'][:2];d=2.9 if k.startswith('HillTree_') else 2.2
        if not spacing(a,d):
            for rad2 in (8,18,35,74):
                q=localpts(a,rad2,190)
                valid=clear(q,math.ceil((rad+.75)*2)/2,.6,.35,1.36)
                nxt=next((p for p in q[valid] if spacing(p,d)),None)
                if nxt is not None:
                    a[:]=nxt
                    place[k]['xyz'][2]=z(a[None])[0]-.096
                    break
        add_occ(a)
    for k,v in place.items():
        if np.linalg.norm(v['xyz'][:2]-obj[k]['p'][:2])>.002:moved[k.split('_')[0]]+=1
    print('props',len(place),moved,flush=True)
    # Freeze live planting inside the three south-gate planters. Old islands stay on the island.
    source_radius={'GN_Canopy':3.72,'GN_Copse':4.83,'GN_Brush':.25,'GN_Shrub':.25,'GN_Grass':.125,'GN_Understory':3.72}
    for k,v in data.items():
        if k in ('GN_Reeds','GN_Rocks'):continue
        x,y=v[:,0],v[:,1]
        gatebed=planter(v[:,:3]) if k in ('GN_Shrub','GN_Understory') else np.zeros(len(v),bool)
        beds+=int(gatebed.sum())
        isl=(((x-338)/10.15)**2+((y+150)/15.2)**2<1.)
        trees=k in ('GN_Canopy','GN_Copse','GN_Brush')
        if isl.any():v[isl,2]=isle_z(v[isl,:2])-(.044 if k!='GN_Understory' else .143)
        active=(~(gatebed|isl))&(x>-584.5)&(x<734.5)&(y>-389.5)&(y<479.5)
        radius=source_radius[k]*v[:,3]
        bins=np.ceil(radius+.5) if trees else np.full(len(v),.42 if k=='GN_Grass' else (1.67 if k=='GN_Understory' else .7))
        for rb in np.unique(bins[active]):
            idx=np.where(active&(bins==rb))[0]
            rp=1.0 if trees else (.225 if k=='GN_Grass' else (.75 if k=='GN_Understory' else .42))
            rr=(rb,rp,.23,2.25 if trees else rp)
            bad=idx[~clear(v[idx,:2],*rr)]
            for i in bad:
                p=choose(v[i],rr)
                if trees:
                    for R2 in (8,18,42,95):
                        if spacing(p,3.75):break
                        qa=localpts(p,R2,210)
                        ok=clear(qa,*rr)
                        candidate=next((aa for aa in qa[ok] if spacing(aa,3.75)),None)
                        if candidate is not None:p=candidate;break
                v[i,:2]=p
            moved[k]+=len(bad)
        if trees:
            for p in v[active,:2]:add_occ(p)
        v[active,2]=z(v[active,:2])-(.16 if trees else .019 if k=='GN_Grass' else .053)
        print(k,len(v),'moved',moved[k],'bed',sum(gatebed),'island',sum(isl),flush=True)
    assert beds==1571,beds
    # Guided planting: retained sight lines through the gates, west stands and sculpture axis.
    corridors=merged([flat((253.8,-248.),(251.,-59.),w=8.4),flat((154.,-1.),(154.,25.),w=21),
        flat((63.,16.),(67.,58.),w=13.),flat((84.,-68.),(84.,-2.),w=21),
        flat((-130.,8.),(-130.,55.),w=18.),flat((-175.,6.),(-157.,-34.),w=4.1),
        flat((158.,32.),(194.,74.),w=11),flat((321.,-169.),(307.,-130.),w=7.5),
        flat((251.,-93.),(250.,16.),w=13.)])
    sh.prepare(corridors)
    def trytrees(q,rb,lo,hi,gap,road=1.42):
        ok=clear(q,rb,1.05,.68,road)&~inside(corridors,q)
        for p in q[ok]:
            if not spacing(p,gap):continue
            key='Canopy' if rng.random()<.65 else 'Copse'
            sc=min((rb-.37)/(3.75 if key=='Canopy' else 4.85),rng.uniform(lo,hi))
            grow(extra,key,p,sc,1.75);add_occ(p)
    avenues=[]
    for k,(line,w,t) in streets.items():
        if t not in ('MainAxis','Campus') or line.length<42:continue
        for side in [-1,1]:
            offset=line.offset_curve(side*(w/2+(4.55 if t=='MainAxis' else 3.55)))
            s=np.arange(rng.uniform(3.,9.),offset.length-3.,rng.uniform(7.4,9.5))
            if len(s):avenues.extend(sh.get_coordinates(sh.line_interpolate_point(offset,s))+rng.normal(0,.46,(len(s),2)))
    trytrees(np.array(avenues),5.64,.92,1.45,5.4)
    # Shade groves corresponding to the broad tree belts apparent in the orthophoto.
    for x,y,w,d,count in [(-110.,-88.,145.,202.,630),(-283.,24.,232.,404.,700),
        (102.,-146.,287.,121.,700),(329.,-152.,133.,112.,450),(472.,-97.,213.,191.,490),
        (245.,-54.,105.,112.,195),(151.,52.,228.,87.,360),(-29.,118.,104.,173.,230),
        (-264.,-211.,418.,37.,360),(74.,-222.,325.,35.,300),(410.,-222.,257.,43.,240),
        (-101.,120.,238.,136.,200),(393.,-28.,235.,150.,270),(502.,70.,210.,195.,440)]:
        pts=rng.uniform([-w/2,-d/2],[w/2,d/2],(count,2))+[x,y]
        trytrees(pts,5.95,.95,1.55,6.62,1.75)
    # Small-scale grass tufts and understory. The foliage sources and PBR graphs remain shared.
    pools=[]
    for p in (paths,roadways,patch):
        for q in sh.get_parts(p):
            if q.length<4.:continue
            for g in [q.exterior,*q.interiors]:
                s=np.arange(0.,g.length,1.8)
                pools.extend(sh.get_coordinates(sh.line_interpolate_point(g,s)))
    bases=np.array(pools)
    bases=bases[(bases[:,0]>-420.)&(bases[:,0]<580.)&(bases[:,1]>-220.)&(bases[:,1]<317.)]
    bases=bases[clear(bases+rng.normal(0.,1.65,bases.shape),.46,.13)]
    q=np.repeat(bases,6,axis=0)
    q+=rng.normal(0.,1.88,q.shape)
    test=q[clear(q,.7,.28)]
    for p in test:grow(extra,'Grass',p,rng.uniform(.57,1.46))
    woody=test[::5]
    for p in woody[clear(woody,.88,.64)]:
        if rng.random()<.58:grow(extra,'Shrub',p,rng.uniform(.69,1.53))
    for center,r,count in [((84.,-27.),16,620),((-186.,-11.),19,690),((252.,-48.),42.,1600),((179.,59.),34.,2550),
                ((328.,-152.),61.,1600),((-232.,75.),68.,1350),((112.,-110.),137.,3000)]:
        q=localpts(center,r,count)
        q=q[clear(q,1.46,.88,.24,1.5)&~inside(corridors,q)]
        for p in q[::4]:
            grow(extra,'Understory',p,rng.uniform(.12,.26))
    # Flank the broad stone stair and the blue terraces with actual leaf geometry.
    for x,y0,y1 in [(74.8,-38.9,-14.7),(93.8,-38.9,-14.7),(-271.48,21.,78.6),(-194.5,26.7,84.45),(-190.4,-11.8,1.),(-179.5,-11.8,1.)]:
        q=np.array([[x+dx,y] for y in np.arange(y0,y1,.26) for dx in (-.25,.1,.38)])
        for p in q[clear(q,.83,.3)]:grow(extra,'Shrub',p,rng.uniform(1.05,1.49))
    # Keep the pond's sealed water faces intact. Use a few segmented planting pockets.
    g=lakes[1].buffer(-.98).exterior
    for t in np.arange(0.,g.length,.22):
        p=g.interpolate(t)
        if np.sin(t*.31)+.9*np.cos(t*.56)>.67:
            grow(extra,'Reeds',np.array([p.x,p.y])+rng.normal(0.,.13,2),rng.uniform(.5,.93))
    for g in lakes:
        q=sh.get_coordinates(sh.line_interpolate_point(g.buffer(5.6).exterior,np.arange(0,g.buffer(5.6).length,.21)))
        q+=rng.normal(0.,.51,q.shape)
        for p in q[clear(q,1.05,.45)]:
            if np.cos(p[0]*.27)+np.sin(p[1]*.42)>.28:grow(extra,'Shrub',p,rng.uniform(.68,1.58))
    for k,pts in extra.items():
        if not pts:continue
        v=np.array(pts)
        if k=='Reeds':v[:,2]=10.12
        else:v[:,2]=z(v[:,:2])-dict(Grass=.019,Shrub=.049,Canopy=.09,Copse=.09,Understory=.074)[k]
        data['P07_Live_'+k]=v
    for k,v in data.items():assert np.isfinite(v).all(),k
    print('added',{k:len(p) for k,p in extra.items()},flush=True)
    dump(D/'props.json',place)
    dump(D/'site_adjustment.json',dict(moved=moved,planters=beds,additions={k:len(p) for k,p in extra.items()},props=len(place)))
    np.savez_compressed(D/'planting.npz',**{k:v.astype('f') for k,v in data.items()})
if __name__=='__main__':fit()
