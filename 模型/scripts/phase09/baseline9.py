"""Capture real phase 8 topology, material indices and structural walk surfaces in world coordinates."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from paths9 import *
from scene8 import *
D=TEMP9
from invariants import pack
def export():
    protected();assert sha(B.filepath)==BASE9
    geom={};meta={}
    for o in inventory():
        v=world(o);tri=triangles(o);k=o.name
        if len(tri)<1:continue
        m=o.data
        mat=np.empty(len(tri),'i');m.loop_triangles.foreach_get('material_index',mat)
        if isbuild(k):
            token=re.sub('^P06[56]_','',k).split('_')[0]
            z0=build.get(token,{}).get('base_z',0.)
            above=7 if token not in ('B02a','B03','B04') else 10
            select=np.min(v[tri,2],axis=1)<z0+above
            if not np.any(select):continue
            ind,t=np.unique(tri[select].ravel(),return_inverse=True)
            v=v[ind];tri=t.reshape(-1,3).astype('i');mat=mat[select]
        meta[k]=dict(n=len(tri),lo=v.min(0),hi=v.max(0),materials=[a.name if a else '' for a in m.materials])
        geom[k]=v;geom[k+'__tri']=tri;geom[k+'__mat']=mat.astype('int16')
    save(D/'layers.json',meta);np.savez_compressed(D/'survey.npz',**geom)
    snapshot()
def snapshot():
    log('computing unique asset signatures')
    oldtag=scene.get('P07_bridge_lift')
    if oldtag:del scene['P07_bridge_lift']
    rec=pack()
    if oldtag:scene['P07_bridge_lift']=oldtag
    rec['materials_by_slot']={o.name:[m.name if m else '' for m in o.data.materials] for o in B.objects if o.type=='MESH'}
    rec['collections']={o.name:[c.name for c in o.users_collection] for o in B.objects}
    rec['bbox']={o.name:[list(a) for a in o.bound_box] for o in B.objects if o.type=='MESH'}
    rec['matrices']={o.name:np.array(o.matrix_world).tolist() for o in B.objects}
    rec['visible']={o.name:[o.hide_render,o.hide_viewport] for o in B.objects}
    seen={}
    for o in B.objects:
        if o.type=='MESH' and o.data not in seen:seen[o.data]=signature(o)
    rec['sigs']={o.name:seen[o.data] for o in B.objects if o.type=='MESH'}
    rec['assetset']=sign()
    rec['source']=logsrc()
    save(D/'frozen.json',rec)
    log(len(seen),len(rec['sigs']),len(rec['images']))
if __name__=='__main__':export()
