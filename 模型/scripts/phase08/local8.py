from geo8 import *
from collections import defaultdict
p08=np.load(D/'paving.npz')
@lru_cache(None)
def layer(k):return (p08[k],p08[k+'__tri'] if k+'__tri' in p08 else mesh(k)[1]) if k in p08 else mesh(k)[:2]
def near(x,y,r=30,keys=None):
    out={}
    if not keys:keys=[ter]+flat+[k for k in p08.files if k.startswith('P08_') and not k.endswith('__tri')]
    for k in keys:
        p,t=layer(k);i=(np.abs(p[:,0]-x)<r)&(np.abs(p[:,1]-y)<r)
        if not np.any(i):continue
        v=t[i[t].any(1)]
        if not len(v):continue
        a,b,d=p[v].astype(float).transpose(1,0,2)
        q=np.cross(b-a,d-a)[:,2]>1.e-7
        if not q.any():continue
        try:out[k]=grid(p,v[q])
        except:pass
    return out
def scan(x,y,x1,y1,query=1,more=False,r=28):
    layers=near((x+x1)/2,(y+y1)/2,r)
    xy=np.linspace([x,y],[x1,y1],num=1+int(np.hypot(x-x1,y-y1)/query))
    Z=np.array([h(*xy.T).filled(-200) for h in layers.values()]).T
    for pt,row in zip(xy,Z):
        a=np.argsort(-row)
        ks=[(list(layers)[i].replace('Campus_Terrain_Graded','g').replace('P07_','').replace('Env_Road_','').replace('P08_Floor_','')+' '+str(round(float(row[i]),3))) for i in a if row[i]>-199]
        print(*pt.round(2),*ks[:(3 if more else 1)])
