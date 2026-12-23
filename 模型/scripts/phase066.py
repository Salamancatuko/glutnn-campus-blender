"""Phase 6.6, incremental repair of the verified 6.5 delivery. Background Blender 5.2."""
import bpy,sys,json,math,hashlib
from pathlib import Path
from datetime import datetime
from mathutils import Vector,Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
import phase065 as prev
from common import RENDERS_DIR, MODEL_DIR, DOCS_DIR, REFERENCES_DIR
from common import verify_render as vr, final_lighting as fl
from common.assemble_campus import audit_scene_cleanliness
D=RENDERS_DIR/'phase066'
P=RENDERS_DIR/'phase065'
source=MODEL_DIR/'campus_phase065_errata_fixed.blend'
pristine='542c94af15ceef20b82acaef9d23701b8aab37040ab834ac323e1a310e114eee'
B=bpy.data
s=bpy.context.scene
def read(p):return json.loads(p.read_text(encoding='utf8'))
def log(t):
    with (DOCS_DIR/'refine_log.md').open('a',encoding='utf8') as f:
        f.write('- '+datetime.now().isoformat(timespec='seconds')+' P06.6 '+t+'\n')
dump,sha,config,specs=prev.dump,prev.sha,prev.config,prev.specs
views=read(D/'views.json')
stage=prev.stage.removeprefix('p66')
sel=prev.sel
prev.D=D
prev.pristine=pristine
def compare(key,folder):
    sid,face,x,y,w,h,cam,tgt,fov=views[key]
    fname=D/folder/key/'pano_diff.png'
    src=D/'ref'/(key+'.png')
    col='B01_SouthGate' if key=='B01' else prev.zones[key[0]]
    s.view_settings.exposure={'B01':.73,'B04_N':.7,'B04_S':.72,'C14':.75}.get(key,0.)
    meta=vr.render_pano_comparison(col,src,cam,tgt,fov,fname,panel_width=756,samples=12,use_cycles=True,hide_others=False)
    meta.update(source=f's_{sid}/pano_{face}.jpg',box=[x,y,x+w,y+h],size=[w,h],phase=folder)
    dump(fname.with_suffix('.json'),meta)
    print('PANO',folder,key,flush=True)
if stage in ('before','after'):
    config()
    for k in sel or views:compare(k,stage)
if stage=='sat':
    config()
    for g in ('B','C','D'):
        vr.render_satellite_diff(prev.zones[g],D/'sat'/g,max_panel_px=1050,samples=5,show_context=False)
    vr.render_multi_collection_satellite_diff([*prev.zones.values(),'B01_SouthGate'],D/'sat',max_panel_px=1640,samples=5,show_context=False)

from buildings import refine_angles as geom
roots={i:B.objects[q['id']+('_Root' if i=='B01' else '')] for i,q in specs.items()}
def target(key):
    return B.objects['SG_West_Complex'] if key=='B01' else roots[key]
if stage=='build':
    assert Path(B.filepath)==source and sha(source)==pristine
    materials=set(B.materials.keys())
    for key,fn in geom.targets.items():
        item=fn(target(key))
        print('PATCH',item.name,len(item.data.polygons),flush=True)
    bpy.context.view_layer.update()
    report=geom.environment(read(P/'environment_build.json'))
    dump(D/'environment_build.json',report)
    print('TERRAIN',len(report['vertices']),'MOVED',len(report['moved']),flush=True)
    assert audit_scene_cleanliness()['clean'] and set(B.materials.keys())==materials
    s.render.filepath=str(D/'final')+'/'
    bpy.ops.wm.save_as_mainfile(filepath=str(MODEL_DIR/'campus_phase066_candidate.blend'),compress=True)
if stage in ('assets_base','assets_verify'):
    prev.audit_assets(stage=='assets_base')

# Survey windows in local metres, registered to sat_meta.json. Both scenes use identical cameras.
windows={'dorm':[-124.,155.,161.,119.],'court':[488.,-113.,105.,106.],
         'library':[149.,-43.,109.,97.],'clinic':[-338.,-106.,81.,44.],
         'command':[-111.,-199.,106.,33.],'xiuya':[54.,148.,112.,77.]}
if stage in ('plan_before','plan_after'):
    config()
    out=D/stage
    out.mkdir(exist_ok=True)
    cd=B.cameras.new('Plan check')
    cam=B.objects.new(cd.name,cd)
    s.collection.objects.link(cam)
    s.camera=cam
    cd.type='ORTHO'
    cd.sensor_fit='HORIZONTAL'
    cd.clip_end=1200
    cam.rotation_euler=(0,0,0)
    s.cycles.samples=8
    dump(D/'plan_extents.json',windows)
    for k in sel or windows:
        x,y,w,h=windows[k]
        cam.location=(x,y,255.)
        cd.ortho_scale=w
        s.render.resolution_x=868
        s.render.resolution_y=round(434*h/w)*2
        s.render.filepath=str(out/(k+'.png'))
        bpy.ops.render.render(write_still=True)

if stage=='joints':
    d=D
    from mathutils.bvhtree import BVHTree
    from collections import Counter
    dg=bpy.context.evaluated_depsgraph_get()
    def tree(o):
     m=o.matrix_world
     return BVHTree.FromPolygons([m@v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
    portal=tree(B.objects['P066_B04_Training_East'])
    road=tree(B.objects['Env_Road_Campus'])
    info={'road_intersections':len(portal.overlap(road)),'props':[],'bridge_joints':{},'clearance':[]}
    for name in ('B03_Training_West','B04_Training_East'):
     ob=B.objects[name]
     hits=portal.overlap(tree(ob))
     info['bridge_joints'][name]=dict(Counter('N' if (ob.matrix_world@ob.data.polygons[j].center).y>-110 else 'S' for i,j in hits))
    for obj in B.collections['Env_Props'].all_objects:
     x,y,z=obj.matrix_world.translation
     if obj.type!='MESH' or obj.hide_render or not obj.name.startswith(('Lamp','Bench','Bin','Pole','Light','Rail','Sign','Seat')):continue
     if 470<x<508 and -155<y<-80:
        h=portal.overlap(tree(obj))
        if h: info['props'].append([obj.name,x,y,len(h)])
    for x0,y0,a in [(484.35,-89.32,-2),(484.91,-141.58,15.1)]:
     vals=[]
     t=math.radians(a)
     for i in range(-12,13):
        for j in range(-12,13):
            x=x0+.21*i*math.cos(t)-.25*j*math.sin(t)
            y=y0+.21*i*math.sin(t)+.25*j*math.cos(t)
            pt=road.ray_cast((x,y,100),(0,0,-1))[0]
            if pt is None:continue
            hit=portal.ray_cast(pt,(0,0,1))[0]
            if hit is not None:vals.append(hit.z-pt.z)
     info['clearance'].append([len(vals),min(vals),max(vals)])
    adm=tree(B.objects['B02b_Admin'])
    lib=B.objects['B02a_Library']
    info['library_contacts']=dict(Counter('W' if lib.data.polygons[i].center.x<0 else 'E' for i,j in tree(lib).overlap(adm)))
    print(info)
    (d/'joints.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
    
    assert not info['road_intersections'] and not info['props']
    assert len(info['library_contacts'])==2 and all(len(v)==2 for v in info['bridge_joints'].values())
def checks(base=False):
    import numpy as np
    from collections import Counter
    from buildings.refine_angles import targets, zones as regions
    from buildings.env_props import SpatialMask
    from mathutils import Vector, Matrix
    from mathutils.bvhtree import BVHTree
    from bpy_extras.object_utils import world_to_camera_view
    from itertools import chain
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    roots={i:B.objects[q['id']+('_Root' if i=='B01' else '')] for i,q in specs.items()}
    zones=prev.zones
    changed={target(i).name for i in targets}
    changed.update({'P06_Trim_B02a_Library','P065_B04_Training_East','P065_D04_CommandCenter','P065_D03_Stadium_NorthStand'})
    report=read(D/'environment_build.json')
    moved=[n for n,i,p,q in report['moved'] if i is None]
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
        unaffected={o.name:[coords(o),digest(o)] for o in B.objects if o.type=='MESH' and o.name not in changed and not o.name.startswith(('P066_','GN_')) and o.name!='Campus_Terrain_Graded'})
    for tree in moved:
        record['unaffected'][tree][0]=[]
    exemplar=D/'baseline.json'
    if base:
        assert sha(Path(B.filepath))==pristine
        dump(exemplar,record)
        return
    ref=json.loads(exemplar.read_text(encoding='utf-8'))
    for tree in moved:
        ref['unaffected'][tree][0]=[]
    report=json.loads((D/'environment_build.json').read_text(encoding='utf-8'))
    print('Unlisted geometry changes',[k for k,v in ref['unaffected'].items() if record['unaffected'].get(k)!=v],flush=True)
    keys=[k for k in ref if ref[k]!=record[k]]
    print('Invariant differences',keys,flush=True)
    stats=audit_scene_cleanliness()
    missing=[p for p in bpy.utils.blend_paths(absolute=True,packed=False) if not Path(p).exists()]
    assert stats['clean'] and not missing and len(record['images'])==75 and len(record['materials'])==77
    assert record['cameras']==json.loads((prev.RENDERS_DIR/'phase06/camera.json').read_text(encoding='utf-8'))
    assert len(roots)==31
    old=json.loads((P/'qa.json').read_text(encoding='utf-8'))['instances']
    stats.update(missing=missing,anchors=len(roots),cameras=len(record['cameras']),packed=len(record['images']),sky=record['sky'],protected_meshes=len(record['unaffected']),invariant_differences=keys,changed=sorted(targets))
    report=json.loads((D/'environment_build.json').read_text(encoding='utf-8'))
    mask=geom.get_mask()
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
        if label.startswith('GN_'):
            for a,b,w,d,ang in regions():
                t=math.radians(ang)
                if abs((x-a)*math.cos(t)+(y-b)*math.sin(t))<w/2 and abs(-(x-a)*math.sin(t)+(y-b)*math.cos(t))<d/2:
                    origins.append([label,x,y,z])
    identified=set(changed)
    for col in [*zones.values(),'B01_SouthGate']:
        identified.update(o.name for o in B.collections[col].all_objects)
    cache={}
    for o in B.objects:
        if o.type!='MESH' or o.hide_render or not (o.name in identified or o.name.startswith(('P065_','P066_'))):continue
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
            o=target(key)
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
    assert not keys and not origins and not hit,(keys,origins[:3],len(hit))
if stage in ('baseline','verify'):checks(stage=='baseline')

if stage=='final':
    import shutil
    qa=json.loads((D/'qa.json').read_text(encoding='utf-8'))
    assert sha(Path(B.filepath))==qa['blend_sha256'] and not any(qa[k] for k in ['overlaps','local_origins','invariant_differences','missing','dot_mats'])
    assert all((D/'after'/k/'pano_diff.png').is_file() for k in views)
    (D/'final').mkdir(exist_ok=True)
    assert not read(D/'assets_verified.json')['differences']
    assert read(D/'assets_verified.json')['blend_sha256']==qa['blend_sha256']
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

if stage in ('axial_before','axial_after'):
    # Same eye point, two sight lines. Aim at the centre of each cropped window.
    config()
    for k,tgt,fov in [('B04_N',[487.0,-89.35,15.40],77),('B04_S',[481.5,-141.58,15.6],68)]:
        views[k][6:]=[[485.,-111.65,8.4],tgt,fov]
        compare(k,stage)

if stage in ('dimensions_before','dimensions_after'):
    d=D
    from buildings.errata_720yun import components
    import hashlib
    result={}
    for o in B.objects:
     if o.type!='MESH' or not o.name.removeprefix('P065_').removeprefix('P066_').startswith(('B02','B04','C04b','C11','C14','C15','D04','SG_West')): continue
     parts=[]
     def gather(k,c,dim,lo,hi,g):
        if ('Roof' in k and dim.x>4 and dim.y>1.0) or ('B02a' in o.name and dim.y>16 and c.y<-14.74 and abs(c.x)>24.5 and dim.x>4) or (o.name.startswith("P066_B04") and dim.x>22 and dim.y>4 and dim.z>.85) or ('C15' in o.name and 'Flat' in k and dim.y>12):
           parts.append([k,*[round(v,3) for arr in (c,dim,lo,hi) for v in arr]])
     components(o,gather)
     if parts: result[o.name]=parts
     if parts and o.name.startswith(('C11','C14','P065_D04','P066_B04','B02a','P066_C04b','P066_C15')):print(o.name,[p[:7] for p in parts[:8]],flush=True)
    print('Local dimensions sampled in memory')
    (d/('dimensions_after.json' if stage=='dimensions_after' else 'dimensions_before.json')).write_text(json.dumps({'sha256':hashlib.sha256(Path(B.filepath).read_bytes()).hexdigest(),'local_components':result,'columns':'material cx cy cz dx dy dz min_x min_y min_z max_x max_y max_z'},indent=2),encoding='utf8')
