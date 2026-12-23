"""Seat scanned trunk flares at the downhill side of the revised verge."""
from tin9 import *
def sink(transforms):
    root=np.load(TEMP9/'root_rings.npz')
    re=read_shapes('active')
    limit=merge([re['decks'],re['ext'],re['stairs'],re['walk'].intersection(box(191,-220,304,52)),campus]).buffer(6.50,quad_segs=3)
    sh.prepare(limit)
    def apply(k):return np.array(transforms.get(k,props[k]))
    selected=[k for k in root if k in props and '_Isl_' not in k and (k in transforms or sh.intersects_xy(limit,*apply(k)[:2]))]
    rings=[root[k]+apply(k)for k in selected]
    p=np.vstack(rings)
    jumps=p[:,2]-height9(p[:,:2])
    diff=np.maximum.reduceat(jumps,np.cumsum([0]+list(map(len,rings[:-1]))))
    items={}
    for k,d,r in zip(selected,diff,rings):
        if d<=-.013:continue
        # Keep the texture-space scanned rim beneath side lit grass.
        items[k]=float(.024+d);transforms[k]=apply(k)-[0,0,.024+d]
    log('root adjustments',len(selected),len(items),'max m',round(max(items.values()),3),Counter(k.split('_')[0]for k in items))
    return dict(inspected=len(selected),changed=len(items),max_depth=max(items.values()),changes=items)
if __name__=='__main__':
    props1=read(OUT/'landscape.json')['props']
    report=sink(props1)
    print([(k,round(v,3),np.round(props1[k],3))for k,v in sorted(report['changes'].items(),key=lambda x:-x[1])[:8]])