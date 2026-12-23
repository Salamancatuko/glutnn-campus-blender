"""Connected solid extents in world coordinates and existing GN scatter positions, no saves."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scene8 import *
def solids(o,limit):
    # Components of the original primitives, independent of shared material slots
    d=o.data;v=world(o);m=bmesh.new();m.from_mesh(d);m.verts.index_update()
    items=[]
    for s in m.verts:
        if s.tag:continue
        s.tag=True;ind=[s]
        for u in ind:
            for e in u.link_edges:
                w=e.other_vert(u)
                if not w.tag:w.tag=True;ind.append(w)
        if not s.link_faces:continue
        pos=v[[u.index for u in ind]]
        low=pos.min(0)
        if low[2]>limit:continue
        high=pos.max(0)
        items.append([s.index,d.materials[s.link_faces[0].material_index].name,*[round(float(i),4) for i in np.r_[low,high]],len(ind)])
    m.free()
    return items
items={};scatter={}
for o in B.objects:
    if not mesh(o):continue
    k=o.name
    if k.startswith(('GN_','P07_Live_')):
        scatter[k]=world(o);continue
    tag=re.sub('^(P06_Trim_|P06[56]_)','',k).split('_')[0]
    if tag in build and tag not in ('D03',) and k.startswith((tag,'P06_Trim_','P065_'+tag,'P066_'+tag)):
        limit=build[tag]['base_z']+(8.3 if tag.startswith('B0') else 4.65)
        items[k]=solids(o,limit)
    if k in ('Env_Huizhi_Garden','P07_Retaining_Stone','P07_Terrace_Links','P06_Pavers_Drainage'):items[k]=solids(o,53)
save(D/'components.json',items);np.savez_compressed(D/'scatter.npz',**scatter)
log(len(items),sum(map(len,items.values())))