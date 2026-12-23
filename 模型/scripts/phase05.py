"""Run with Blender -b <input> --python-exit-code 1 -P phase05.py -- <stage>."""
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
D=RENDERS_DIR/'phase05'
def log(msg):
    with (DOCS_DIR/'refine_log.md').open('a',encoding='utf-8') as f:
        f.write(f"- {datetime.now().isoformat(timespec='seconds')} {msg}\n")
def save(name):
    bpy.context.view_layer.update()
    audit=audit_scene_cleanliness()
    print(audit)
    assert audit['clean']
    bpy.ops.wm.save_as_mainfile(filepath=str(MODEL_DIR/f'campus_phase05_{name}.blend'),compress=True)
def pano(folder,col,ref,cam,target,fov,width=800,samples=10,solo=False):
    out=D/folder/'pano_diff.png'
    meta=vr.render_pano_comparison(col,RENDERS_DIR/'ref_crops'/(ref+'.jpg'),cam,target,fov,out,panel_width=width,samples=samples,hide_others=solo,use_cycles=True)
    out.with_suffix('.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
    log(f'{folder} 已算圖 phase05/{folder}/pano_diff.png，待檢視。')
def setup(n=16,res=(1024,640)):
    cfg=fl.configure_cycles_optix(s,n,res)
    print(cfg)
    assert cfg['backend']=='OPTIX'
def view(path,cam,target,lens=36):
    obj=s.camera
    pos,rot,mm,fp=obj.location.copy(),obj.rotation_euler.copy(),obj.data.lens,s.render.filepath
    try:
        obj.location=cam
        fl._aim_camera(obj,Vector(target))
        obj.data.lens=lens
        s.render.filepath=str(D/(path+'.png'))
        bpy.ops.render.render(write_still=True)
    finally:
        obj.location,obj.rotation_euler,obj.data.lens,s.render.filepath=pos,rot,mm,fp
    log(f'完成 phase05/{path}.png，待看圖比較。')
def gate(folder):
    pano(folder,'B01_SouthGate','gate/B01_west',(260.8,-240.8,1.65),(270.6,-232,2.72),63,960,20)
if stage in ['M1','M2']:
    if stage=='M2':
        before={m.name for m in bpy.data.materials}
        for i in range(2):
            lib=mats.init_all_materials(force_update=True)
            assert set(m.name for m in bpy.data.materials)==before
            counts={k:len(m.node_tree.nodes) for k,m in lib.items()}
            if i: assert counts==old
            old=counts
        print(counts)
        log(f'M2 原位更新 {len(lib)} 材質，重跑兩次數量與節點一致。待同機位驗收。')
    setup(24)
    gate(stage)
    view(stage+'/facade',(100,-145,9),(116,-160,11),42)
    view(stage+'/lake',(285,-183,15),(438,-118,14),30)
    save(stage)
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
    baseline=json.loads((D/'anchors.json').read_text(encoding='utf-8'))
    actual=signature()
    diff=[k for k in baseline if baseline[k]!=actual.get(k)]
    assert not diff,diff
if stage=='anchors':
    (D/'anchors.json').write_text(json.dumps(signature(),indent=1),encoding='utf-8')
if stage=='check':
    check()
    print('anchors OK',audit_scene_cleanliness())
zones=dict(B='Zone_B_AdminLib',A='Zone_A_Teaching',C='Zone_C_Dorms',D='Zone_D_SportsOther')
if stage.startswith('M3_'):
    from buildings import zone_b_adminlib,zone_a_teaching,zone_c_dorms,zone_d_sports,b01_south_gate
    g=stage[3]
    if g=='B': b01_south_gate.build_south_gate()
    res=dict(B=zone_b_adminlib.build_zone_b,A=zone_a_teaching.build_zone_a,C=zone_c_dorms.build_zone_c,D=zone_d_sports.build_zone_d)[g]()
    check()
    log(stage+' 重建 '+','.join(b['id'] for b in res['buildings'])+'，定位與地形核對無差，待雙圖。')
    setup(10,(800,500))
    save('wip_'+stage)
    if g=='B':
        gate(stage+'/gate')
        s.view_settings.exposure=1.6
        pano(stage+'/lib','B02a_Library','landmarks/B02a_north',(146,6,7.9),(158,-5,11.6),78,solo=True)
        s.view_settings.exposure=-.15
        pano(stage+'/admin',zones[g],'landmarks/B02a_B02b_roofs',(258,-88,43),(150,-44,15),60)
        pano(stage,zones[g],'landmarks/B03_B04_context',(273,-128,54),(470,-113,14),56)
        vr.render_satellite_diff('B01_SouthGate',D/stage/'gate',max_panel_px=650,samples=3,show_context=False)
    elif g=='A':
        pano(stage,zones[g],'teaching/A05_entry',(129,-191,4.1),(114,-176,9),73)
        pano(stage+'/roof',zones[g],'teaching/A_roofs',(104,-223,35),(125,-150,17),86)
    elif g=='C':
        pano(stage,zones[g],'dorms/C09_entry',(76,34,19),(64,49,23),74,solo=True)
        pano(stage+'/west',zones[g],'dorms/C02_court',(-131,-93,69),(-228,-151,7),58)
        view(stage+'/roof',(114,4,53),(59,75,29),42)
    elif g=='D':
        pano(stage,zones[g],'sports/D01_gym',(-99,-26,48),(-130,70,22),51)
        pano(stage+'/stand',zones[g],'sports/D02_stand',(-105,-88,78),(-169,-85,4),41)
        view(stage+'/arc',(-121,-65,26),(-111,9,7),26)
        view(stage+'/command',(-69,-245,12),(-108,-199,4),20)
    vr.render_satellite_diff(zones[g],D/stage,max_panel_px=850,samples=3,show_context=False)
    log(stage+' phase05/'+stage+'/sat_diff.png 已生成，待讀圖及修正。')
    if stage=='M3_D2':
        vr.render_multi_collection_satellite_diff([*zones.values(),'B01_SouthGate'],D/'M3',max_panel_px=1450,samples=4,show_context=False)
if stage=='M4':
    from buildings import env_ground_roads as env
    print(env.build_env_ground())
    check()
    log('M4 道路與十二處球場、台地階梯、駁岸與亭已建立。全地形核對通過，待圖檢。')
    setup(12,(880,540))
    save('wip_M4')
    vr.render_satellite_diff('Env_Ground',D/stage,max_panel_px=1300,show_context=False,samples=4)
    view('M4/stadium',(-117,-69,40),(-116,12,8),25)
    view('M4/walk',(-122,21,9.6),(-130,50,15),25)
    view('M4/court',(-209,56,21),(-251,68,12),29)
    view('M4/lake',(283,-161,9),(335,-140,1),25)
    view('M4/plaza',(236,-61,10),(250,-49,8),23)
    view('M4/road',(198,-252,6),(268,-241,1),28)
if stage=='M5':
    from buildings import env_props as props
    res=props.build_env_props()
    print(res)
    (D/'M5.json').write_text(json.dumps(res,indent=2),encoding='utf-8')
    log('M5 模板及實例 phase05/M5.json '+str(res)+' 待視覺檢查。')
    check()
    setup(10,(830,495))
    save('wip_M5')
    view('M5/walk',(-122,21,9.6),(-130,50,15),25)
    view('M5/lake',(282,-174,5),(329,-139,2),24)
    view('M5/plaza',(237,-58,8),(250,-49,8),23)
    view('M5/dorm',(76,34,19),(64,49,23),24)
    for tag in ['car','shed','Lamp']:
        obj=next((o for o in bpy.data.collections['Env_Props_Furniture'].objects if o.name.startswith(tag)),None)
        if obj:
            x,y,z=obj.location
            view('M5/'+tag,(x+5,y-7,z+3),(x,y,z+(3.5 if tag=='Lamp' else 1)),25)
if stage in ('fresh','lights'):
    if stage=='fresh':
        from common.assemble_campus import assemble_all
        res=assemble_all(fresh=True)
        print(res['audit'])
        (D/'fresh.json').write_text(json.dumps(res,ensure_ascii=False,default=str,indent=1),encoding='utf-8')
    else: fl.setup_lighting_and_cameras()
    check()
    setup(128,(1920,1080))
    save('wip_M6')
    log('M6 '+stage+' 核對地形、矩陣、潔淨度通過。待日夜預覽。')
if stage in ('fresh','lights','preview','final'):
    full=stage=='final'
    setup(128 if full else 6,(1920,1080) if full else (704,396))
    for dusk in [False,True]:
        fl.switch_dusk(dusk)
        mood='dusk' if dusk else 'day'
        path=RENDERS_DIR/('final_showcase_v2_'+mood) if full else D/'proof'/mood
        for j,(cam,file,*_) in enumerate(fl.SHOWCASE_SPECS):
            if dusk and j not in (0,2):continue
            s.camera=bpy.data.objects[cam]
            s.render.filepath=str(path/file)
            bpy.ops.render.render(write_still=True)
            log(f'{stage} {mood} 已輸出 {path/file}，待逐張檢視。')
    fl.switch_dusk(False)
    s.camera=bpy.data.objects[fl.SHOWCASE_SPECS[0][0]]
    if full:
        check()
        s.render.filepath=str(RENDERS_DIR/'final_showcase_v2_day')+'/'
if stage in ('final','ready'):
    check()
    assert not bpy.data.collections['Lighting_Day'].hide_render
    for screen in bpy.data.screens:
        if screen.name!='Layout' and screen!=bpy.context.screen: continue
        for area in screen.areas:
            if area.type!='VIEW_3D': continue
            v=area.spaces.active
            v.clip_end=7500
            v.clip_start=.1
            v.overlay.show_overlays=False
            v.shading.type='SOLID'
            v.shading.color_type='MATERIAL'
            v.camera=s.camera
            v.region_3d.view_location=(60,-52,15)
            v.region_3d.view_distance=630
            v.region_3d.view_camera_zoom=12
            v.region_3d.view_perspective='CAMERA'
            print('Layout',screen.name,v.camera.name)
    save('M6')
if stage=='verify':
    check()
    audit=audit_scene_cleanliness()
    print('anchors OK',audit,len(bpy.data.objects),s.camera.name)
    assert audit['clean'] and s.compositing_node_group and s.cycles.samples==128
    for dusk in (True,False):
        exec(bpy.data.texts['Toggle_Dusk.py'].as_string(),{})
        assert bpy.data.collections['Lighting_Dusk'].hide_render!=dusk
        assert bpy.data.collections['Lighting_Day'].hide_render==dusk
        print('dusk',dusk,'OK')
    print('views',[(screen.name,area.spaces.active.region_3d.view_perspective) for screen in bpy.data.screens if screen.name=='Layout' for area in screen.areas if area.type=='VIEW_3D'])
    print('fonts',[(x.name,x.filepath) for x in bpy.data.fonts])

