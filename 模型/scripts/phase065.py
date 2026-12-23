"""Blender 5.2 background only. Run from the sealed P06 file or a P065 candidate."""
import sys, bpy, json, hashlib, math, re
from pathlib import Path
from datetime import datetime
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import DOCS_DIR, RENDERS_DIR, MODEL_DIR, REFERENCES_DIR
from common import verify_render as vr, final_lighting as fl
from common.assemble_campus import audit_scene_cleanliness
B=bpy.data
s=bpy.context.scene
D=RENDERS_DIR/'phase065'
D.mkdir(exist_ok=True)
P=RENDERS_DIR/'phase06'
source=MODEL_DIR/'campus_phase06_photoreal.blend'
pristine='28fafdff221ae85dc37c552af47099ab188bb345d7414d7f78e1c6e1290c3f42'
specs={b['id'].split('_')[0]:b for b in json.loads((DOCS_DIR/'footprints.json').read_text(encoding='utf-8'))['buildings']}
stage,*sel=sys.argv[sys.argv.index('--')+1:]
def dump(p,j):
    p.write_text(json.dumps(j,ensure_ascii=False,indent=2),encoding='utf-8')
def log(msg):
    with (DOCS_DIR/'refine_log.md').open('a',encoding='utf-8') as f:
        f.write(f"- {datetime.now().isoformat(timespec='seconds')} P06.5 {msg}\n")
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def config(full=False):
    c=fl.configure_cycles_optix(s,128 if full else 6,(1920,1080) if full else (832,468))
    assert c['backend']=='OPTIX'
    s.cycles.transparent_max_bounces=16 if full else 10
    s.cycles.max_bounces=6 if full else 3
    if not full:s.cycles.diffuse_bounces=1
    s.cycles.sample_clamp_indirect=4.
zones={'A':'Zone_A_Teaching','B':'Zone_B_AdminLib','C':'Zone_C_Dorms','D':'Zone_D_SportsOther'}
# Cameras for verification only, never saved in a delivery scene.
views={
'A01':('teaching/A01_side',(100,2,11.4),(67,-17,16.3),63),
'A02_A03':('teaching/A02_A03_context',(-99,-77,53),(30,-74,15),65),
'A04':('teaching/A04_side',(39,-189,4.95),(30,-173,11),81),
'A05':('teaching/A05_entry',(130,-193,4.1),(114,-176,9),72),
'A06':('teaching/A06_corridor',(131,-143,5.1),(114,-130,9.8),71),
'A07_A08':('teaching/A07_A08_front',(265,-97,43),(202,-168,15),52),
'A_roofs':('teaching/A_roofs',(73,-66,37),(75,-144,21),94),
'B01':('gate/B01_west',(260.8,-240.8,1.65),(270.6,-232,2.72),63),
'B02a':('landmarks/B02a_north',(146,6,7.9),(158,-5,11.6),78),
'B02b':('landmarks/B02a_B02b_roofs',(258,-88,43),(150,-44,15),60),
'B03':('landmarks/B03_B04_context',(229,-142,42),(443,-104,17),45),
'B03_tower':('landmarks/B03_tower',(378,-95,5.85),(408,-91,14.64),60),
'B04':('landmarks/B02b_bridge',(528,-108.5,10.55),(505,-109.3,14.55),76),
'C01':('dorms/C01_roof',(-161,-107,53),(-223,-53,24),50),
'C02':('dorms/C02_court',(-132,-94,63),(-228,-151,8),50),
'C03_C04_C04b':('dorms/C03_C04_C04b_context',(-138,-84,58),(-319,-147,13),46),
'C05_C07':('dorms/C05_C07_context',(-131,-79,58),(-344,35,25),53),
'C09':('dorms/C09_entry',(74.5,32,17.5),(61,49,22.3),69),
'C10_C11':('dorms/C10_C11_side',(-26,88,24),(12,107,31),62),
'C12_C13_C14':('dorms/C12_C13_C14_context',(-132,-79,58),(-193,178,26),55),
'C15':('dorms/C15_context',(-132,-79,58),(-127,127,25),41),
'D01':('sports/D01_gym',(-89,-46,52),(-132,70,22),36),
'D02':('sports/D02_stand',(-181,-55,88),(-168,-85,6),29),
'D03':('sports/D03_curve',(-117,-66,42),(-132,8,7),36),
'D04':('sports/D04_context',(-135,-86,53),(-110,-198,4),50)}
def compare(key,folder):
    ref,eye,look,fov=views[key]
    fn=D/folder/key/'pano_diff.png'
    name='B01_SouthGate' if key=='B01' else zones[key[0]]
    s.view_settings.exposure={ 'C10_C11':1.26,'A01':1.18,'B02a':1.65,'B03':.45,'B03_tower':.8,'B04':.6,'C09':.5}.get(key,0.)
    photo=D/'D04_blue_roof.png' if key=='D04' else RENDERS_DIR/'ref_crops'/(ref+'.jpg')
    meta=vr.render_pano_comparison(name,photo,eye,look,fov,fn,panel_width=494 if folder=='before' else 770,samples=4 if folder=='before' else 12,use_cycles=True,hide_others=False)
    meta.update(json.loads((RENDERS_DIR/'ref_crops/manifest.json').read_text(encoding='utf-8'))['crops'][ref])
    if key=='D04':meta.update(source='s_3623710/pano_f.jpg',box=[782,1500,2022,1905],size=[1240,405])
    dump(fn.with_suffix('.json'),meta)
    print('PANO',folder,key,flush=True)
if stage in ('before','after'):
    config()
    for key in sel or views:compare(key,stage)
if stage=='sat':
    config()
    vr.render_multi_collection_satellite_diff([*zones.values(),'B01_SouthGate'],D/'sat',max_panel_px=1650,samples=5,show_context=False)
    for name in sel:vr.render_satellite_diff(zones[name],D/'sat'/name,max_panel_px=800,samples=4,show_context=False)

if stage in ('test','build'):
    from buildings import errata_720yun as repair
    assert Path(B.filepath)==source and sha(source)==pristine
    groups={'A':['A01','A02_A03','A04','A05','A06','A07_A08','A_roofs'],'B':['B03','B03_tower','B04'],'C':['C01','C02','C03_C04_C04b','C05_C07','C09','C10_C11','C12_C13_C14','C15'],'D':['D01','D02','D03','D04']}
    selection=sel or list(groups)
    before=set(B.materials.keys())
    for group in selection:
        for key,spec in specs.items():
            if key.startswith(group) and key in repair.targets:
                ob=B.objects[spec['id']]
                patch=repair.targets[key](ob,spec,key)
                print('PATCH',patch.name,len(patch.data.polygons),flush=True)
    bpy.context.view_layer.update()
    assert set(B.materials.keys())==before
    if hasattr(repair,'environment'):
        report=repair.environment(selection,specs)
        dump(D/('environment_'+stage+'.json'),report)
    if stage=='test':
        config()
        for group in selection:
            for k in groups[group]:compare(k,'test')
    else:
        assert not sel
        assert audit_scene_cleanliness()['clean']
        s.render.filepath=str(D/'final')+'/'
        bpy.ops.wm.save_as_mainfile(filepath=str(MODEL_DIR/'campus_phase065_candidate.blend'),compress=True)

def checks(base=False):
    import numpy as np
    from collections import Counter
    from buildings.errata_720yun import targets,pads
    from buildings.env_props import SpatialMask
    from mathutils import Vector, Matrix
    from mathutils.bvhtree import BVHTree
    from bpy_extras.object_utils import world_to_camera_view
    from itertools import chain
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    roots={i:B.objects[q['id']+('_Root' if i=='B01' else '')] for i,q in specs.items()}
    changed={k for i in targets for k in (roots[i].name,'P06_Trim_'+roots[i].name)}
    from functools import lru_cache
    def digest(o):return mesh_digest(o.data)
    @lru_cache(None)
    def mesh_digest(mesh):
        xyz=np.empty((len(mesh.vertices),3),np.float32)
        mesh.vertices.foreach_get('co',xyz.ravel())
        return hashlib.sha256(xyz.tobytes()).hexdigest()
    def coords(o):
        return [x for row in o.matrix_world for x in row]
    def packed(im):
        return hashlib.sha256(im.packed_file.data).hexdigest()
    record=dict(anchors={i:coords(o) for i,o in roots.items()},
        cameras={o.name:coords(o)+[o.data.lens,o.data.sensor_width] for o in B.objects if o.type=='CAMERA' and o.name.startswith('Cam_0')},
        materials={m.name:[len(m.node_tree.nodes),len(m.node_tree.links)] if m.node_tree else [] for m in B.materials},
        images={i.name:packed(i) for i in B.images if i.source=='FILE'},
        sky=[n.image.name for n in s.world.node_tree.nodes if n.type=='TEX_ENVIRONMENT'],
        world=s.world.name,footprints=sha(DOCS_DIR/'footprints.json'),
        unaffected={o.name:[coords(o),digest(o)] for o in B.objects if o.type=='MESH' and o.name not in changed and not o.name.startswith(('P065_','GN_Canopy','GN_Copse')) and o.name!='Campus_Terrain_Graded'})
    for tree in ['Tree_St_0386','Tree_St_0462','Tree_St_0463','Tree_St_0468']:
        record['unaffected'][tree][0]=[]
    exemplar=D/'baseline.json'
    if base:
        assert sha(Path(B.filepath))==pristine
        dump(exemplar,record)
        return
    ref=json.loads(exemplar.read_text(encoding='utf-8'))
    ref['unaffected'].pop('D04_CommandCenter',None)
    for tree in ['Tree_St_0386','Tree_St_0462','Tree_St_0463','Tree_St_0468']:
        ref['unaffected'][tree][0]=[]
    report=json.loads((D/'environment_build.json').read_text(encoding='utf-8'))
    # Verify original positions independently of the approved local changes.
    for name in ('GN_Shrub','GN_Understory'):
        data=B.objects[name].data
        xyz=np.empty((len(data.vertices),3),np.float32)
        data.vertices.foreach_get('co',xyz.ravel())
        for ob,i,old_pos,new_pos in report['bed_shifts']:
            if ob!=name:continue
            assert np.allclose(new_pos,xyz[i],atol=1e-5,rtol=0)
            xyz[i]=old_pos
        record['unaffected'][name][1]=hashlib.sha256(xyz.tobytes()).hexdigest()
    print('Unlisted geometry changes',[k for k,v in ref['unaffected'].items() if record['unaffected'].get(k)!=v],flush=True)
    keys=[k for k in ref if ref[k]!=record[k]]
    print('Invariant differences',keys,flush=True)
    stats=audit_scene_cleanliness()
    missing=[p for p in bpy.utils.blend_paths(absolute=True,packed=False) if not Path(p).exists()]
    assert stats['clean'] and not missing and len(record['images'])==75 and len(record['materials'])==77
    assert record['cameras']==json.loads((P/'camera.json').read_text(encoding='utf-8'))
    assert len(roots)==31
    old=json.loads((P/'qa.json').read_text(encoding='utf-8'))['instances']
    stats.update(missing=missing,anchors=len(roots),cameras=len(record['cameras']),packed=len(record['images']),sky=record['sky'],protected_meshes=len(record['unaffected']),invariant_differences=keys,changed=sorted(targets))
    report=json.loads((D/'environment_build.json').read_text(encoding='utf-8'))
    mask=SpatialMask()
    for _,a,b,w,d,_ in pads():mask.rect_zones.append((a,b,w*.5,d*.5,1.,0.,math.hypot(w,d)/2))
    counts=Counter()
    trees=[]
    nonplant=('Lamp','Bench','Bin','Pole','Light','Rail','Sign','Seat')
    for o in B.collections['Env_Props'].all_objects:
        counts['props']+=1
        if o.type=='MESH' and not o.hide_render and not o.name.startswith(nonplant):
            trees.append((o,o.matrix_world.copy(),o.name))
    for inst in dg.object_instances:
        if inst.is_instance and inst.parent and inst.parent.name.startswith('GN_'):
            name=inst.parent.name
            counts[name]+=1
            if name!='GN_Rocks':trees.append((inst.object.original,inst.matrix_world.copy(),name))
    print('Instances',counts,flush=True)
    stats.update(instances=dict(counts),moved=len(report['moved']),regraded=len(report['vertices']))
    assert all(old[n]==counts[n] for n in old if n!='inside_B01_planters')
    assert not any(mask.hits_building(*new[:2],0) or mask.hits_road(*new[:2],0) or mask.hits_water(*new[:2],0) for _,_,_,new in report['moved'])
    bounds={}
    def box(o,M):
        if o.data.name not in bounds:
            raw=np.empty((len(o.data.vertices),3),np.float32)
            o.data.vertices.foreach_get('co',raw.ravel())
            from itertools import product
            bounds[o.data.name]=[Vector(c) for c in product(*zip(raw.min(axis=0),raw.max(axis=0)))]
        xyz=[M@c for c in bounds[o.data.name]]
        return [f(x[i] for x in xyz) for f in (min,max) for i in range(3)]
    fields=np.array([box(o,m) for o,m,n in trees])
    def bvh(o,m):
        return BVHTree.FromPolygons([m@v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons],epsilon=.00001)
    hit=[];pairs=0;tested=0;origins=[];contacts=Counter()
    gate=B.objects['SG_Center_Planter'].matrix_world.inverted()
    def planted(m,name):
        if name not in ('GN_Shrub','GN_Understory'):return False
        p=gate@m.translation
        return ((abs(p.x)<4.76 and .8<=abs(p.y)<=1.06) or ((p.x+17.5)/1.9)**2+((p.y+3.7)/.81)**2<1 or ((p.x-19.8)/2.27)**2+((p.y+3.65)/.81)**2<1)
    stats['planters']=sum(planted(m,name) for _,m,name in trees)
    assert stats['planters']==1571
    stats['bed_shifts']=len(report['bed_shifts'])
    for obj,mat,label in trees:
        x,y,z=mat.translation
        if label.startswith('GN_') and any(abs(x-a)<w/2 and abs(y-b)<d/2 for _,a,b,w,d,_ in pads()):origins.append([label,x,y,z])
    identified=set(changed)
    for col in [*zones.values(),'B01_SouthGate']:
        identified.update(o.name for o in B.collections[col].all_objects)
    cache={}
    for o in B.objects:
        if o.type!='MESH' or o.hide_render or not (o.name in identified or o.name.startswith('P065_')):continue
        if not len(o.data.polygons):
            print('Empty mesh (no surfaces)',o.name,flush=True)
            continue
        tested+=1
        ext=box(o,o.matrix_world)
        candidates=np.flatnonzero(np.all(fields[:,3:]>=ext[:3],axis=1) & np.all(fields[:,:3]<=ext[3:],axis=1))
        if not len(candidates):continue
        root=bvh(o,o.matrix_world)
        for i in candidates:
            tree,m,name=trees[i]
            pairs+=1
            if len(tree.data.vertices)>80000:
                # Test full leaf meshes even when a viewport proxy is enabled.
                if tree.data.name not in cache:cache[tree.data.name]=bvh(tree,Matrix.Identity(4))
                hits=cache[tree.data.name].overlap(bvh(o,m.inverted()@o.matrix_world))
            else:hits=root.overlap(bvh(tree,m))
            if hits and o.name in ('SG_Center_Planter','SG_Apron_Plaza') and planted(m,name):
                contacts[o.name]+=1
            elif hits:hit.append([o.name,name,list(m.translation),len(hits)])
    stats.update(bed_contacts=dict(contacts),meshes_checked=tested,broad_phase_pairs=pairs,plant_meshes=len(trees),overlaps=hit,local_origins=origins)
    print('Overlaps',pairs,len(hit),hit[:8],flush=True)
    # Confirm inclusion of altered buildings against the unchanged showcase cameras.
    visible={}
    for cam in record['cameras']:
        camera=B.objects[cam]
        incl=[]
        for key in targets:
            o=roots[key]
            samples=[o.matrix_world@Vector(v) for v in o.bound_box]
            samples.append(sum(samples,Vector())/8.)
            if any(p.z>0 and 0<p.x<1 and 0<p.y<1 for p in (world_to_camera_view(s,camera,v) for v in samples)):
                incl.append(key)
        visible[cam]=sorted(incl)
        print('Camera',cam,incl,flush=True)
    stats['frustum']=visible
    for night in (True,False):
        fl.switch_dusk(night)
        assert B.collections['Lighting_Dusk'].hide_render != night and B.collections['Lighting_Day'].hide_render==night
        assert next(n for n in s.world.node_tree.nodes if n.type=='MIX_SHADER').inputs[0].default_value==float(not night)
    stats['dusk_day']=True
    stats['blend_sha256']=sha(Path(B.filepath))
    dump(D/'qa.json',stats)
    assert not keys and not origins and not hit
if stage in ('baseline','verify'):checks(stage=='baseline')

if stage=='final':
    import shutil
    qa=json.loads((D/'qa.json').read_text(encoding='utf-8'))
    assert sha(Path(B.filepath))==qa['blend_sha256'] and not any(qa[k] for k in ['overlaps','local_origins','invariant_differences','missing','dot_mats'])
    assert all((D/'after'/k/'pano_diff.png').is_file() for k in views)
    (D/'final').mkdir(exist_ok=True)
    config(True)
    shots={}
    chosen=list(map(int,sel)) if sel else list(range(1,9))
    # Retain a previous frame only when explicitly excluded from a partial rerun.
    manifest=D/'shots.json'
    if sel and manifest.exists():
        for name,entry in json.loads(manifest.read_text(encoding='utf-8')).items():
            if int(Path(name).stem) not in chosen:
                assert sha(D/'final'/name)==entry['sha256']
                shots[name]=entry
    for j in chosen:
        camera=fl.SHOWCASE_SPECS[{7:0,8:2}.get(j,j-1)][0]
        dst=D/'final'/f'{j:02d}.png'
        if qa['frustum'][camera]:
            fl.switch_dusk(j>6)
            s.camera=B.objects[camera]
            s.render.filepath=str(dst)
            bpy.ops.render.render(write_still=True)
            method='cycles'
        else:
            shutil.copy2(P/'final'/dst.name,dst)
            method='carry'
        shots[dst.name]=dict(camera=camera,action=method,sha256=sha(dst),blend_sha256=qa['blend_sha256'])
        log(f"展示 {dst.name} {method}，{camera}，待讀圖。")
    dump(D/'shots.json',shots)

def audit_assets(base):
    """Compare shader inputs and links, indexed landscape edits and plant attributes."""
    import numpy as np
    def signature(obj):
        return hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False).encode('utf-8')).hexdigest()
    def scalar(val):
        if val is None or isinstance(val, (bool, int, float, str)):
            return val
        if hasattr(val,'name'):
            return val.name
        try:
            return list(val)
        except TypeError:
            return type(val).__name__
    def graph(t):
        if not t:return None
        nodes={}
        for n in t.nodes:
            settings={key:scalar(getattr(n,key,None)) for key in
                      ('image','operation','blend_type','interpolation','projection','attribute_name','node_tree')}
            if hasattr(n,'color_ramp'):
                settings['ramp']=[(s.position,tuple(s.color)) for s in n.color_ramp.elements]
            params=[(p.identifier,scalar(p.default_value)) for p in [*n.inputs,*n.outputs] if hasattr(p,'default_value')]
            nodes[n.name]=(n.bl_idname,settings,params)
        links=sorted((a.from_node.name,a.from_socket.identifier,a.to_node.name,a.to_socket.identifier) for a in t.links)
        return signature((nodes,links))
    flags=json.loads((D/'environment_build.json').read_text(encoding='utf-8'))
    edits=flags['moved']+flags['bed_shifts']
    points={}
    names=sorted(o.name for o in B.objects if o.name.startswith('GN_') and o.type=='MESH')
    for name in names:
        mesh=B.objects[name].data
        xyz=np.empty((len(mesh.vertices),3),np.float32)
        mesh.vertices.foreach_get('co',xyz.ravel())
        for group,i,old,new in edits:
            if group!=name:continue
            assert np.allclose(xyz[i],old if base else new,rtol=0,atol=.00001),(group,i)
            xyz[i]=old
        attrs={}
        for a in mesh.attributes:
            if a.name.startswith('P06') and a.data_type=='FLOAT':
                vals=np.empty(len(a.data),np.float32)
                a.data.foreach_get('value',vals)
                attrs[a.name]=hashlib.sha256(vals.tobytes()).hexdigest()
        points[name]=[len(xyz),hashlib.sha256(xyz.tobytes()).hexdigest(),attrs]
    assert len(points)==8
    trees={}
    for name,i,old,new in edits:
        if i is not None:continue
        o=B.objects[name]
        assert np.allclose(o.location,old if base else new,rtol=0,atol=.00001),name
        trees[name]=[o.data.name, list(o.scale), list(o.rotation_euler)]
    terrain=B.objects['Campus_Terrain_Graded'].data
    xyz=np.empty((len(terrain.vertices),3),np.float32)
    terrain.vertices.foreach_get('co',xyz.ravel())
    for i,old,new in flags['vertices']:
        assert abs(xyz[i,2]-(old if base else new))<.00001,i
        xyz[i,2]=old
    record=dict(materials={m.name:graph(m.node_tree) for m in B.materials},
                world=graph(s.world.node_tree),points=points,trees=trees,
                terrain=hashlib.sha256(xyz.tobytes()).hexdigest())
    path=D/'assets_base.json'
    if base:
        assert sha(Path(B.filepath))==pristine
        dump(path,record)
        return
    ref=json.loads(path.read_text(encoding='utf-8'))
    diffs=[key for key in ref if record[key]!=ref[key]]
    matdiff=[name for name,x in ref['materials'].items() if record['materials'].get(name)!=x]
    print('Asset audit',len(points),len(record['materials']),diffs,matdiff,flush=True)
    dump(D/'assets_verified.json',dict(blend_sha256=sha(Path(B.filepath)),differences=diffs,
         material_differences=matdiff,materials=len(record['materials']),terrain_vertices=len(xyz),
         checked_point_sets={k:[x[0],sorted(x[2])] for k,x in points.items()},
         checked_moves=len(edits),checked_elevations=len(flags['vertices'])))
    assert not diffs

if stage in ('assets_base','assets_verify'):
    audit_assets(stage=='assets_base')

