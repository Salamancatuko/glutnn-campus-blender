"""Source the preview directly from the original two packed tree meshes.
Use the model's native trunks, not instanced transforms or billboard images."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from paths9 import *
from scene8 import *
def decimate(v,t,target,tex):
    used,ind=np.unique(t,return_inverse=True)
    tmp=B.meshes.new('study')
    tmp.from_pydata(v[used].tolist(),[],ind.reshape(-1,3).tolist());tmp.update()
    tmp.uv_layers.new(name='UVMap').data.foreach_set('uv',tex.ravel())
    tmp.update()
    ob=B.objects.new('study',tmp);C.scene.collection.objects.link(ob)
    mod=ob.modifiers.new('simplified','DECIMATE');mod.use_collapse_triangulate=True;mod.ratio=target/len(t)
    C.view_layer.update();final=ob.evaluated_get(C.evaluated_depsgraph_get())
    p,q=coords(final),triangles(final)
    uv=np.empty((len(final.data.loops),2),'f')
    final.data.uv_layers.active.data.foreach_get('uv',uv.ravel())
    lid=np.empty(q.shape,'i');final.data.loop_triangles.foreach_get('loops',lid.ravel())
    uu=uv[lid]
    B.objects.remove(ob,do_unlink=True);B.meshes.remove(tmp)
    return p,q,uu
def export():
    for key,trunk in [('Canopy',0),('Copse',2)]:
        src=get('PH_Source_'+key)
        v=coords(src);t=triangles(src)
        idx=np.empty(len(t),'i');src.data.loop_triangles.foreach_get('material_index',idx)
        for i,m in enumerate(src.data.materials):
            q=v[t[idx==i]]
            ctr=q.mean(1)
            log(m.name,len(q),q.min((0,1)).round(2),q.max((0,1)).round(2),np.round(np.quantile(ctr[:,2],[.01,.25,.5,.75,.99]),2))
        uvmap=next((m for m in src.data.uv_layers if m.active_render),src.data.uv_layers.active)
        loops=np.empty(t.shape,'i');src.data.loop_triangles.foreach_get('loops',loops.ravel())
        uv0=np.empty((len(src.data.loops),2),'f')
        uvmap.data.foreach_get('uv',uv0.ravel())
        a,b,u=decimate(v,t[idx==trunk],365,uv0[loops[idx==trunk]])
        log('bark',uvmap.name,u.min((0,1)),u.max((0,1)))
        log('core',key,len(a),len(b),a.min(0),a.max(0))
        np.savez(TEMP9/('source_preview_'+key+'.npz'),v=v,t=t,idx=idx,trunk=trunk,core=a,tri=b,uv=u)
if __name__=='__main__':export()
