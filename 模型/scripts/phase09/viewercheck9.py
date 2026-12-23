"""Check full meshes, material indices, packed bark UVs, the actual evaluation
of both viewport branches and a round trip to the stored phase 6 previews.
Runs in a background process on a saved copy, without saving any toggles."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from treemode9 import *
def check():
    protected()
    assert bpy.app.background, "Toggle check is for a detached Blender process only"
    tag=args()[0]
    spec=read(OUT/'viewer_models.json')
    orig=read(TEMP9/'frozen.json')['sigs']
    current=logsrc()
    assert sign()==read(TEMP9/'frozen.json')['assetset']
    result={}
    text=B.texts['Toggle_P09_TreePreview.py']
    assert text.as_string().strip()==(S9/'switch9.py').read_text(encoding='utf8').strip()
    assert not text.use_module and scene['P09_StreetPreview']==sha(S9/'switch9.py')
    graph=C.evaluated_depsgraph_get()
    for k in types:
        prior=get('Viewport_'+k);new=get('P09_Viewer_'+k);high=get('PH_Source_'+k)
        assert info(k).default_value==new and new.hide_render
        assert signature(high)==orig[high.name]==spec[k]['high_detail']
        assert signature(prior)==orig[prior.name]==spec[k]['old_mesh']
        assert signature(new)==spec[k]['mesh']
        assert list(new.users_collection)==[B.collections['Assets_Templates']]
        assert new.users_collection[0].hide_render and new.users_collection[0].hide_viewport
        all_obj=[o for o in B.objects if o.type=='MESH' and o.data==high.data]
        assert len(all_obj)==spec[k]['protected_objects']
        assert all(not o.modifiers['Viewport proxy'].show_render for o in all_obj)
        street=next(o for o in all_obj if o!=high and not o.hide_render)
        q=street.evaluated_get(graph)
        uv=q.data.uv_layers.active
        assert uv and uv.name=='UVMap'
        packed=np.load(S9/'preview'/('street_'+k+'.npz'))
        actual=np.empty(len(q.data.loops)*2,'f')
        uv.data.foreach_get('uv',actual)
        assert np.array_equal(actual,packed['uv'].ravel())
        assert np.array_equal(coords(q),coords(new))
        names=[mat.name for mat in q.data.materials]
        assert 'tree_small_02_leaves' in names
        # Geometry Nodes retains the input mesh slots on the evaluated mesh.
        # Check the actual materials on every triangle, including alpha cards.
        def face_map(mesh):
            return [mesh.materials[p.material_index].name for p in mesh.polygons]
        log('preview faces',k,names,Counter(face_map(q.data)),Counter(face_map(new.data)))
        assert face_map(new.data)==face_map(q.data)
        assert len(q.data.vertices)<len(prior.data.vertices)
        q.data.calc_loop_triangles();prior.data.calc_loop_triangles()
        assert len(q.data.loop_triangles)<=len(prior.data.loop_triangles)
        result[k]=dict(full_count=len(all_obj),high_mesh_backup=orig[high.name],sample=street.name,faces=len(q.data.loop_triangles),
                       prior_faces=len(prior.data.loop_triangles),uv=hashlib.sha256(actual.tobytes()).hexdigest(),materials=names)
    for mode in ['Viewport_','P09_Viewer_']:
        exec(compile(text.as_string(),text.name,'exec'),{'__name__':'__main__'})
        C.view_layer.update()
        graph=C.evaluated_depsgraph_get()
        for k,d in result.items():
            assert info(k).default_value==get(mode+k)
            assert np.array_equal(coords(get(d['sample']).evaluated_get(graph)),coords(get(mode+k)))
    assert sign()==read(TEMP9/'frozen.json')['assetset']
    assert current==logsrc()
    save(OUT/('viewer_'+tag+'.json'),dict(**current,types=result,initial_to_previous_and_back=True))
    log('checked',current,result)
if __name__=='__main__':check()
