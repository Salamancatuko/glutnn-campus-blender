from measure import *
from matplotlib import pyplot as plt
from matplotlib.collections import PolyCollection
data=np.load(D/'terrain.npz')
fig,ax=plt.subplots(figsize=(15,9.4))
def fill(g,c,z=1,edge=None):
    for p in sh.get_parts(g):
        ax.fill(*p.exterior.xy,c,ec=edge or 'none',lw=.35,zorder=z)
        for r in p.interiors:ax.fill(*r.xy,'#bed294',zorder=z+.005)
ax.set_facecolor('#bed294')
for g in lakes: fill(g,'#4a91ad')
for k,g in outline.items():
    fill(g,'#896c5a',3.1)
    x,y=sites[k].representative_point().coords[0]
    ax.text(x,y,k,ha='center',va='center',fontsize=7,color='white',zorder=7)
for g,z in panels.values():fill(g,'#b27b58')
fill(stadium,'#b2604d')
fill(oval.buffer(-12),'#719250',1.2)
fill(garden,'#54784d')
fill(stair_mask,'#eee4bb',2)
for k in surfaces:
    p=data[k];t=data[k+'__tri']
    a,s,c=areaslope(p,t)
    col=np.where(s>.36,'#e52023',np.where(s>.20,'#ee7b1e',np.where(s>.15,'#f1ba22','#ffffff' if not k.startswith('Env_Road') or 'Curbs' in k else '#65666e')))
    ax.add_collection(PolyCollection(p[t,:2],fc=col,ec='none',zorder=2))
ax.set(xlim=(-415,585),ylim=(-248,330),aspect='equal');fig.tight_layout()
fig.savefig(D/'civilmap.png',dpi=90,bbox_inches='tight',pad_inches=.01)
