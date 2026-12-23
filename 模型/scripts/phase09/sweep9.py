"""Geometry-only corner check. Same control curves are tested against both meshes.
All dimensions describe the illustrative model car, not a design vehicle standard.
"""
from design9 import *
def arms(row):
    origin=Point(row['xy']);rays=[]
    for k in row['roads']:
        l=lanes[k];s=l.project(origin)
        for direction in (1,-1):
            size=min(l.length-s if direction==1 else s,8.)
            if size<4.:continue
            p=np.array(l.interpolate(s+size*direction).coords[0])
            u=p-np.array(origin.coords[0])
            rays.append((float(np.arctan2(u[1],u[0])%(np.pi*2)),u/np.linalg.norm(u),k,direction))
    return sorted(rays,key=lambda r:r[0])
def boxes(p,u):
    # Rear axle station and unit heading, rear/front overhang and half width.
    v=np.stack([-u[:,1],u[:,0]],1)
    return sh.polygons(np.stack([p+a*u+b*v for a,b in [(-.88,-.91),(3.48,-.91),(3.48,.91),(-.88,.91)]],1))
def trajectory(o,u,v,alpha,radius,lat):
    # Start on the right of inbound centreline; leave on the right of outbound.
    theta=np.pi-alpha
    s=radius/np.tan(alpha/2.)
    d=lat/np.tan(alpha/2.)+s
    c=o+d*u+left(u)*(lat+radius)
    a0=np.arctan2(-u[0],u[1])
    ang=np.linspace(a0,a0-theta,int(np.ceil(radius*theta/.16))+1)
    heading=np.stack([np.sin(ang),-np.cos(ang)],1)
    p=c+radius*np.stack([np.cos(ang),np.sin(ang)],1)
    ext=np.arange(.16,1.6,.16)[:,None]
    q=np.vstack([p[0]+ext[::-1]*u,p,p[-1]+ext*v])
    a=np.vstack([np.tile(-u,(len(ext),1)),heading,np.tile(v,(len(ext),1))])
    return q,boxes(q,a)
def shape(d):
    return merge([d,apron]).intersection(box(-480,-252,665,330)).buffer(.008,quad_segs=2)
def run(actual=None):
    record=read(OUT/'alignment.json')
    prior=shape(decks);new=shape(read_shapes('design')['roadway'] if actual is None else actual)
    sh.prepare(prior);sh.prepare(new)
    runs=[];skips=[]
    anglemin=66;anglemax=127
    for i,row in enumerate(record['junctions']):
        rays=arms(row)
        if len(rays)<3 or row['xy'][1]<-214.:continue
        for a,b in zip(rays,rays[1:]+rays[:1]):
            alpha=(b[0]-a[0])%(2*np.pi)
            if not anglemin<=np.degrees(alpha)<=anglemax:continue
            if a[2]==b[2]:continue
            if (a[2],a[3]) in [(40,1),(41,-1)] or (b[2],b[3]) in [(40,-1),(41,1)]:continue
            o=np.array(row['xy'])
            if Point(o).distance(shapes['P08_Floor_TrainingCourt'])<3.5:continue
            # Fixed control, then a bounded set of wider/shallower steering lines.
            variants={}
            for radius,lat in [(4.65,1.20),(4.15,1.15),(4.90,.86),(4.25,.74),(4.1,.50)]:
                axis,body=trajectory(o,a[1],b[1],alpha,radius,lat)
                base_ok=sh.covers(prior,body);after_ok=sh.covers(new,body)
                assert not np.any(base_ok&~after_ok)
                variants[str(radius)]=dict(lat=lat,n=len(body),before=int((~base_ok).sum()),after=int((~after_ok).sum()))
            rates=list(variants.values())
            runs.append(dict(id=i,xy=o,roads=[a[2],b[2]],angle=round(np.degrees(alpha),2),
              before=rates[0]['before']==0,after=rates[0]['after']==0,
              can_before=any(v['before']==0 for v in rates),can_after=any(v['after']==0 for v in rates),variants=variants))
    passes={k:sum(t[k] for t in runs) for k in ['before','after','can_before','can_after']}
    log('count',len(runs),passes,'config',[(k,sum(not t['variants'][k]['after'] for t in runs)) for k in variants])
    log('unresolved',[(t['id'],t['roads'],np.round(t['xy']).tolist()) for t in runs if not t['can_after']])
    save(OUT/'sweep.json',dict(dims=[4.36,1.82],position_step=.16,main_radius=4.65,offset=1.20,angle=[anglemin,anglemax],total=len(runs),passes=passes,tests=runs,source='meshes' if actual is not None else 'plan'))
if __name__=='__main__':run()