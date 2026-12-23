"""Run with Blender -b <input> --python-exit-code 1 -P phase06.py -- <stage>."""
import sys,bpy,json,hashlib
from pathlib import Path
from datetime import datetime
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import MODEL_DIR,RENDERS_DIR,DOCS_DIR,REFERENCES_DIR
from common import verify_render as vr, final_lighting as fl, materials as mats
from common.assemble_campus import audit_scene_cleanliness
from mathutils import Vector
stage=sys.argv[sys.argv.index('--')+1]
s=bpy.context.scene
D=RENDERS_DIR/'phase06'
def log(msg):
    with (DOCS_DIR/'refine_log.md').open('a',encoding='utf-8') as f:
        f.write(f"- {datetime.now().isoformat(timespec='seconds')} {msg}\n")
def signature():
    import numpy as np
    ob=bpy.data.objects['Campus_Terrain_Graded']
    xyz=np.empty(len(ob.data.vertices)*3,dtype=np.float32)
    ob.data.vertices.foreach_get('co',xyz)
    fp=DOCS_DIR/'footprints.json'
    result={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [fp,REFERENCES_DIR/'terrain_dem.json']}
    result['terrain']=hashlib.sha256(xyz.tobytes()).hexdigest()
    for b in json.loads(fp.read_text(encoding='utf-8'))['buildings']:
        obj=bpy.data.objects[b['id']+('_Root' if b['id'].startswith('B01') else '')]
        result[b['id']]=[round(float(x),5) for row in obj.matrix_world for x in row]
    return result
def check():
    bpy.context.view_layer.update()
    baseline=json.loads((D.parent/'phase05/anchors.json').read_text(encoding='utf-8'))
    actual=signature()
    diff=[k for k in baseline if baseline[k]!=actual.get(k)]
    assert not diff,diff

import re,math
A=REFERENCES_DIR.parent/'assets/polyhaven'
D.mkdir(exist_ok=True)
F=sys.argv[sys.argv.index('--')+2:]
B=bpy.data
def cams():
    return {c:[*map(float,[x for row in B.objects[c].matrix_world for x in row]),B.objects[c].data.lens,B.objects[c].data.sensor_width] for c,*_ in fl.SHOWCASE_SPECS}
def audit():
    check()
    assert json.loads((D/'camera.json').read_text(encoding='utf-8'))==cams()
    stats=audit_scene_cleanliness()
    missing=[p for p in bpy.utils.blend_paths(absolute=True,packed=False) if not Path(p).exists()]
    print('AUDIT',stats,'missing',missing[:6],len(B.objects),flush=True)
    assert stats['clean'] and not missing
def config(full=False):
    cfg=fl.configure_cycles_optix(s,128 if full else 8,(1920,1080) if full else (832,468))
    assert cfg['backend']=='OPTIX'
    s.cycles.transparent_max_bounces=16 if full else 10
    s.cycles.max_bounces=6 if full else 3
    if not full:s.cycles.diffuse_bounces=1
    s.cycles.sample_clamp_indirect=4.0
    print(cfg,flush=True)
def save(name):
    fl.switch_dusk(False)
    config(True)
    s.camera=B.objects[fl.SHOWCASE_SPECS[0][0]]
    s.render.filepath=str(D/'final')+'/'
    audit()
    bpy.ops.wm.save_as_mainfile(filepath=str(MODEL_DIR/('campus_phase06_'+name+'.blend')),compress=True)
    log('P06 '+name+' 已存 campus_phase06_'+name+'.blend，核對座標、相機與外部路徑。待驗圖。')
def render(folder,full=False):
    config(full)
    for j in ([int(q) for q in F if q.isdigit()] or (range(1,9) if full else [1,3,4,6,8])):
        fl.switch_dusk(j>6)
        s.camera=B.objects[fl.SHOWCASE_SPECS[{7:0,8:2}.get(j,j-1)][0]]
        p=D/folder/f'{j:02d}.png'
        s.render.filepath=str(p)
        bpy.ops.render.render(write_still=True)
        log(f'P06 phase06/{folder}/{p.name} 已輸出，待檢視。')
    fl.switch_dusk(False)
if stage=='M1':
    assert Path(B.filepath).name=='campus_phase05_final_master.blend'
    (D/'camera.json').write_text(json.dumps(cams(),indent=1),encoding='utf-8')
    print('PH',mats.phase06_pbr(A))
    log('P06 M1 36 份 2K 圖、兩張 4K HDR、七份植物與岩石模型完整。已套用 Box 投射，待比對。')
if stage in ('M2','M3','M4','M5'):
    module=__import__('common.'+dict(M2='grove',M3='surfaces6',M4='facades6',M5='sky6')[stage],fromlist=['build'])
    module.build(A,D,log)
if stage.startswith('M'):
    save(stage)
    if 'skip' not in F:render(stage)
elif stage=='verify':audit()
elif stage=='final':
    audit()
    render('final',True)
elif stage=='proof':render(F[0])

if stage=='match':
    config()
    zones=['Zone_B_AdminLib','Zone_A_Teaching','Zone_C_Dorms','Zone_D_SportsOther','B01_SouthGate']
    for tag,key,ref,eye,look,fov in [
      ('gate',4,'gate/B01_west',(260.8,-240.8,1.65),(270.6,-232,2.72),63),
      ('library',0,'landmarks/B02a_north',(146,6,7.9),(158,-5,11.6),78),
      ('admin',0,'landmarks/B02a_B02b_roofs',(258,-88,43),(150,-44,15),60),
      ('training',0,'landmarks/B03_B04_context',(273,-128,54),(470,-113,14),56),
      ('teaching',1,'teaching/A05_entry',(129,-191,4.1),(114,-176,9),73),
      ('sports',3,'sports/D01_gym',(-99,-26,48),(-130,70,22),51),
      ('stand',3,'sports/D02_stand',(-105,-88,78),(-169,-85,4),41)]:
        if F and tag not in F:continue
        path=D/'M4'/tag/'pano_diff.png'
        s.view_settings.exposure=1.85 if tag=='library' else -.15
        path.parent.mkdir(exist_ok=True,parents=True)
        vr.render_pano_comparison(zones[key],RENDERS_DIR/'ref_crops'/(ref+'.jpg'),eye,look,fov,path,panel_width=690,samples=8,use_cycles=True,hide_others=tag in ['library','teaching'])
        log('P06 M4 '+str(path)+' 待讀。')
    if not F or 'sat' in F:
        vr.render_satellite_diff('B01_SouthGate',D/'M4/gate',max_panel_px=600,samples=3,show_context=False)
        vr.render_multi_collection_satellite_diff(zones,D/'M4',max_panel_px=1460,samples=4,show_context=False)
        log('P06 M4 gate/sat_diff.png 與 M4/sat_diff.png 已出，待讀。')
if stage=='qa':
    from buildings.env_props import SpatialMask
    from collections import Counter
    mask=SpatialMask()
    audit()
    gate=B.objects['SG_Center_Planter'].matrix_world.inverted()
    seen=Counter();issues=Counter();first={}
    def examine(k,p):
        x,y,z=p
        seen[k]+=1
        def flag(code):
            tag=k+' '+code
            issues[tag]+=1
            first.setdefault(tag,tuple(p))
        if mask.hits_building(x,y,0):
            q=gate@p
            bed=(abs(q.x)<4.76 and .8<=abs(q.y)<=1.06) or ((q.x+17.5)/1.9)**2+((q.y+3.7)/.81)**2<1 or ((q.x-19.8)/2.27)**2+((q.y+3.65)/.81)**2<1
            if k in ('GN_Shrub','GN_Understory') and bed:seen['inside_B01_planters']+=1
            else:flag('building')
        if mask.hits_road(x,y,0):flag('road')
        if k not in ['GN_Rocks','GN_Reeds','GN_Understory'] and mask.hits_water(x,y,0,True):
            if ((x-338)/9.5)**2+((y+150)/14.5)**2>1.001:flag('water')
    for o in B.collections['Env_Props'].all_objects:
        examine('props',o.matrix_world.translation)
    for inst in bpy.context.evaluated_depsgraph_get().object_instances:
        if inst.is_instance and inst.parent and inst.parent.name.startswith('GN_'):examine(inst.parent.name,inst.matrix_world.translation)
    print('Origins',seen,'issues',issues,first,flush=True)
    assert not [m.name for m in B.materials if re.search(r'\.\d{3}$',m.name)]
    for night in [True,False]:
        exec(B.texts['Toggle_Dusk.py'].as_string(),{})
        assert B.collections['Lighting_Dusk'].hide_render != night and B.collections['Lighting_Day'].hide_render==night
        worldmix=next(n for n in s.world.node_tree.nodes if n.type=='MIX_SHADER')
        print('Night',night,'mix',worldmix.inputs[0].default_value)
        assert worldmix.inputs[0].default_value==float(not night)
    res=dict(objects=len(B.objects),materials=len(B.materials),instances=seen,issues=issues,first=first,camera=cams(),image_paths=[im.filepath for im in B.images if im.source=='FILE' and im.users and im.filepath])
    (D/'qa.json').write_text(json.dumps(res,ensure_ascii=False,indent=2),encoding='utf-8')
def polish():
    from buildings.env_props import SpatialMask
    from mathutils.bvhtree import BVHTree
    import bmesh,random
    from mathutils import Vector as V
    rng=random.Random(1666);r=rng.uniform;mask=SpatialMask()
    # The gate has a capsule planter and two elliptical beds within B01's combined envelope.
    local=B.objects['SG_Center_Planter'].matrix_world.copy()
    inv=local.inverted()
    def plant(x):
        for _ in range(180):
            if abs(x)<9:
                q=V((r(-4.74,4.74),rng.choice([-1,1])*r(.82,1.04),.399))
            else:
                t=r(0,math.tau)
                rad=math.sqrt(r(0,1))
                cx,cy,rx=(-17.5,-3.7,1.86) if x<0 else (19.8,-3.65,2.22)
                q=V((cx+math.cos(t)*rad*rx,cy+math.sin(t)*rad*.79,.065))
            site=local@q
            if not mask.hits_road(site.x,site.y,.20):return site
        return local@V((0,-.96,.399))
    for k in ('Shrub','Understory'):
        m=B.objects['GN_'+k].data
        n=0
        for i,v in enumerate(m.vertices):
            q=inv@v.co
            if abs(q.x)<27 and -8<q.y<5.6:
                v.co=plant(q.x);n+=1
                m.attributes['P06Scale'].data[i].value=r(.6,.99) if k=='Shrub' else r(.054,.083)
        m.update()
        print('Rebedded',k,n)
    # Remove the old box hedge while retaining the stone edging.
    m=B.objects['SG_East_Complex'].data
    bm=bmesh.new();bm.from_mesh(m)
    leaves=set(v for f in bm.faces if 'Shrub' in m.materials[f.material_index].name for v in f.verts)
    bmesh.ops.delete(bm,geom=list(leaves),context='VERTS');bm.to_mesh(m);bm.free();m.update()
    # Remove the lane stripe where the existing dual carriageways share a median.
    o=B.objects['Env_Road_SidewalkCurbs'];dg=bpy.context.evaluated_depsgraph_get()
    tree=BVHTree.FromObject(o,dg)
    m=B.objects['Env_Road_LaneMarkings'].data
    bm=bmesh.new();bm.from_mesh(m)
    clear=[]
    for f in bm.faces:
        x,y,z=f.calc_center_median()
        if any(tree.ray_cast((x,y+u,z+1),(0,0,-1),1.2)[0] is not None for u in (-.31,0,.31)):clear.append(f)
    bmesh.ops.delete(bm,geom=clear,context='FACES')
    bm.to_mesh(m);bm.free();m.update()
    # Limit grade changes of the walking surface while leaving the underlying DEM unchanged.
    path=B.objects['Env_Feimeng_Walkway'];m=path.data
    count=len(m.vertices)//4-1
    rows=[max(m.vertices[j*4+i].co.z for i in range(4)) for j in range(count)]
    z=[max(rows[(j+i)%count]-.088*abs(i) for i in range(-20,21)) for j in range(count)]
    grade=[max(rows[j],sum(z[(j+i)%count] for i in range(-4,5))/9) for j in range(count)]
    for j,v in enumerate(m.vertices):v.co.z=grade[(j//4)%count]
    m.update()
    path.modifiers['Edge depth'].thickness=max(grade)-min(grade)+.33
    path.data.materials.append(B.materials['MAT_Stone_AshlarGray'])
    path.modifiers['Edge depth'].material_offset_rim=1
    # The plaza curb, face letters and dusk access.
    for o in B.collections['Lighting_Dusk'].objects:
        if o.name.startswith('GateLight_'):
            o.data.energy=860
            o.data.color=(1,.68,.38)
    log('P06 複查，南門灌木限於三處槽內，剔除東側代理塊與路緣相交漆線。平順臨湖步道並加深支撐。待回讀。')
if stage=='polish':
    polish()
    save('M5')
    render('M5')

if stage=='release':
    files=[im for im in B.images if im.users and im.source=='FILE' and im.filepath and 'polyhaven' in im.filepath.lower()]
    for im in files:
        if not im.packed_file:im.pack()
        assert im.packed_file and im.packed_file.size>0
        im.filepath_raw=bpy.path.relpath(im.filepath)
    info=B.texts.get('Campus_README') or B.texts.new('Campus_README')
    info.clear()
    info.write('桂林理工大學南寧分校 · 空港校區   /   PHASE 06\n\n使用 F12 查看完整樹木、材質、合成與日夜效果。\n文字編輯器選 Toggle_Dusk.py 並執行，每次切換日間與黃昏。\n視窗採用低負載的樹木代理，算圖自動切回完整網格。\n\nCC0 assets by Poly Haven https://polyhaven.com/license\n'+'\n'.join(sorted(im.name for im in files)))
    print('Packed',len(files),sum(im.packed_file.size for im in files))
    save('photoreal')
    log('P06 共 '+str(len(files))+' 份 Poly Haven 影像封裝。待從交付檔輸出八圖。')
