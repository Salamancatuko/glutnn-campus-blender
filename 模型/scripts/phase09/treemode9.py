"""Only the Is Viewport branch uses the two new meshes. The earlier draft
objects are kept, and the render modifiers stay disabled for rendering."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from paths9 import *
from scene8 import *
types=('Canopy','Copse')
materials=('MAT_Tree_Trunk','tree_small_02_leaves')
def info(k):
    return next(p for p in B.node_groups['Preview only '+k].nodes if p.type=='OBJECT_INFO').inputs['Object']
def install(variant):
    templates=B.collections['Assets_Templates']
    assert templates.hide_viewport and templates.hide_render
    prior=sign()
    data={}
    for k in types:
        old=info(k).default_value
        assert old==get('Viewport_'+k)
        name='P09_Viewer_'+k
        assert not B.objects.get(name)
        name_npz=variant+'_'+k+'.npz'
        p=np.load(TEMP9/name_npz if (TEMP9/name_npz).is_file() else S9/'preview'/name_npz)
        me=B.meshes.new(name)
        me.from_pydata(p['v'].tolist(),[],p['f'].tolist())
        for mat in (materials[0],('island_tree_01' if k=='Canopy' else 'tree_small_02_trunk'),materials[1]):me.materials.append(B.materials[mat])
        idx=p['t'].copy();idx[idx==3]=2
        assert set(np.unique(idx))==set(range(3))
        me.polygons.foreach_set('material_index',idx)
        me.polygons.foreach_set('use_smooth',idx<2)
        uv=me.uv_layers.new(name='UVMap')
        uv.data.foreach_set('uv',p['uv'].ravel())
        me.update();assert not me.validate(verbose=True)
        ob=B.objects.new(name,me);templates.objects.link(ob)
        ob.hide_render=True
        ob.matrix_world=old.matrix_world.copy()
        info(k).default_value=ob
        data[k]=dict(previous=old.name,object=ob.name,faces=len(me.polygons),vertices=len(me.vertices),
          materials=[q.name for q in me.materials],mesh=signature(ob),old_mesh=signature(old),
          high_detail=signature(get('PH_Source_'+k)))
    C.view_layer.update()
    assert sign()==prior
    return data
def test(variant):
    # Isolated render to inspect the actual proxy geometry with matching
    # camera and lighting. The file is never saved in this mode.
    if variant!='draft':log(install(variant))
    for k in types:
        solid=get('PH_Source_'+k).data
        low=info(k).default_value.data
        repl=[o for o in B.objects if o.type=='MESH' and o.data==solid]
        for o in repl:o.data=low
        log('test',k,len(repl),len(low.vertices))
    C.view_layer.update()
    from runpy import run_path
    sys.argv=['show9.py','--','test_look_'+variant,'plan','gpu','12','1152','pondField','eye_S02']
    run_path(str(S9/'show9.py'),run_name='__main__')
def attach():
    prior=sign()
    rec=install('street')
    txt=B.texts.new('Toggle_P09_TreePreview.py')
    txt.from_string((S9/'switch9.py').read_text(encoding='utf8'))
    txt.use_module=False
    scene['P09_StreetPreview']=sha(S9/'switch9.py')
    C.view_layer.update()
    for k in types:
        ob=info(k).default_value
        high=get('PH_Source_'+k)
        old=get('Viewport_'+k)
        old.data.calc_loop_triangles()
        rec[k]['prior_triangles']=len(old.data.loop_triangles)
        rec[k]['prior_vertices']=len(old.data.vertices)
        assert rec[k]['faces']<=rec[k]['prior_triangles']
        users=[q for q in B.objects if q.type=='MESH' and q.data==high.data]
        assert all(q.modifiers['Viewport proxy'].show_render==False for q in users)
        rec[k]['protected_objects']=len(users)
        assert ob.hide_render and ob.users_collection[0].hide_render
        log(k,'viewport only',rec[k])
    assert sign()==prior
    save(OUT/'viewer_models.json',rec)
if __name__=='__main__':test(args()[0])
