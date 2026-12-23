"""Functional check in a detached Blender process. All toggles are temporary and no .blend is saved."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from paths10 import *
import bpy
from switch9 import switch_street_trees
from common import final_lighting as fl
B=bpy.data;C=bpy.context;scene=C.scene
def xyz(o):
    v=np.empty(3*len(o.data.vertices),'f');o.data.vertices.foreach_get('co',v)
    return v
def run(tag):
    assert bpy.app.background
    origin=sha(B.filepath)
    assert origin==js(T/('audit_'+tag+'.json'))['sha256']
    source=B.texts['Toggle_P09_TreePreview.py']
    assert not source.use_module and source.as_string().strip()==read(S9/'switch9.py').strip()
    assert scene['P09_StreetPreview']==sha(S9/'switch9.py')
    spec=js(P/'viewer_models.json')
    info={}
    for k in ('Canopy','Copse'):
        hi=B.objects['PH_Source_'+k]
        allobjects=[o for o in B.objects if o.type=='MESH'and o.data==hi.data]
        extra=[o for o in allobjects if o.name.startswith('P10_')]
        assert len(allobjects)-len(extra)==spec[k]['protected_objects']
        assert all(not o.modifiers['Viewport proxy'].show_render for o in allobjects)
        sample=extra[0]if extra else next(o for o in allobjects if o!=hi and not o.hide_render)
        info[k]=dict(full_mesh=hi.data.name,originals=len(allobjects)-len(extra),added=[o.name for o in extra],sample=sample.name,render_vertices=len(hi.data.vertices))
    for i,mode in enumerate(['P09_Viewer_','Viewport_','P09_Viewer_']):
        if i:switch_street_trees()
        graph=C.evaluated_depsgraph_get()
        for k,d in info.items():
            q=B.objects[d['sample']].evaluated_get(graph);target=B.objects[mode+k]
            assert np.array_equal(xyz(q),xyz(target))
            assert [q.data.materials[f.material_index].name for f in q.data.polygons]==[target.data.materials[f.material_index].name for f in target.data.polygons]
            if mode=='P09_Viewer_':
                uv=np.empty(2*len(q.data.loops),'f')
                q.data.uv_layers.active.data.foreach_get('uv',uv)
                with np.load(S9/'preview'/('street_'+k+'.npz')) as stored:assert np.array_equal(uv,stored['uv'].ravel())
            d[mode+'vertices']=len(q.data.vertices)
    assert sum(len(v['added'])for v in info.values())==7
    lights={}
    for dusk in (False,True,False):
        fl.switch_dusk(dusk)
        graph=C.evaluated_depsgraph_get()
        seen=[o.name for o in graph.objects if o.type=='LIGHT'and o.name.startswith('P10_')]
        assert len(seen)==(4 if dusk else 0)
        lights['dusk' if dusk else 'day']=seen
    assert sha(B.filepath)==origin
    save(T/('preview_'+tag+'.json'),dict(sha256=origin,types=info,illumination=lights,round_trip=True))
    say('OK tree preview UVs, material slots, evaluated meshes and day/dusk lights',origin)
if __name__=='__main__':run(args()[0])
