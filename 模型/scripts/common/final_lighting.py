"""階段四步驟 4：最終 Nishita (MULTIPLE_SCATTERING) 大氣打光、6 機位展示攝影機與 Cycles OptiX 算圖。

Collections：
- `Lighting_Master`（世界環境 `World_Campus_Afternoon` + 輔助空錨點）
- `Cam_Showcase`（6 組 1920×1080 展示攝影機）

Blender 5.2 LTS 技術規格：
- 內建物理天空 `ShaderNodeTexSky` 使用 `sky_type = "MULTIPLE_SCATTERING"` 與 `aerosol_density`。
- 色彩管理：`AgX`（`AgX - Medium High Contrast`，若環境無此 look 則自動回退 `None`）。
- 算圖引擎：`CYCLES` + `GPU` (`OPTIX` RTX 5070) + `OPENIMAGEDENOISE`（64～96 samples）。
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Sequence

import bpy
from mathutils import Vector

from . import RENDERS_DIR
from .mesh_utils import reset_collection

LIGHTING_COL = "Lighting_Master"
CAMERA_COL = "Cam_Showcase"
SHOWCASE_DIR = RENDERS_DIR / "final_showcase"
WORLD_NAME = "World_Campus_Afternoon"

# 6 組核心展示機位規格：(camera_name, output_filename, location_xyz, target_xyz, lens_mm, use_ground_rel_z)
SHOWCASE_SPECS: list[tuple[str, str, tuple[float, float, float], tuple[float, float, float], float, bool]] = [
    (
        "Cam_01_Aerial_SE",
        "01_aerial_se_overview.png",
        (650.0, -560.0, 265.0),
        (55.0, -10.0, 14.0),
        28.0,
        False,
    ),
    (
        "Cam_02_Aerial_SW",
        "02_aerial_sw_overview.png",
        (-560.0, -445.0, 235.0),
        (-65.0, 10.0, 14.0),
        28.0,
        False,
    ),
    (
        "Cam_03_Hero_SouthGate",
        "03_hero_south_gate.png",
        (246.0, -282.0, 3.8),
        (254.0, -222.0, 4.6),
        35.0,
        True,
    ),
    (
        "Cam_04_Axis_Library",
        "04_central_axis_library.png",
        (276.0, -92.0, 15.0),
        (182.0, -40.0, 9.5),
        28.0,
        True,
    ),
    (
        "Cam_05_Stadium_NorthSlope",
        "05_stadium_north_slope.png",
        (-112.0, -172.0, 16.5),
        (-125.0, 58.0, 18.0),
        28.0,
        True,
    ),
    (
        "Cam_06_Feimeng_Lake",
        "06_feimeng_lake_training.png",
        (285.0, -183.0, 11.5),
        (438.0, -118.0, 14.0),
        30.0,
        True,
    ),
]


def _aim_camera(cam_obj: bpy.types.Object, target: Vector) -> None:
    direction = target - cam_obj.location
    if direction.length > 1e-6:
        cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def _configure_world_nishita(scene: bpy.types.Scene) -> bpy.types.World:
    """建立 Blender 5.2 MULTIPLE_SCATTERING（新版 Nishita）柔和下午斜陽世界環境。"""
    world = bpy.data.worlds.get(WORLD_NAME)
    if world is None:
        world = bpy.data.worlds.new(WORLD_NAME)
    world.use_nodes = True
    world.use_fake_user = True

    nt = world.node_tree
    nt.nodes.clear()

    sky = nt.nodes.new(type="ShaderNodeTexSky")
    sky.location = (-520, 120)
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = True
    sky.sun_size = math.radians(0.65)
    sky.sun_intensity = 1.0
    # 柔和下午斜陽：高度角 22°，方位角 232°（西南偏西暖色斜照）
    sky.sun_elevation = math.radians(22.0)
    sky.sun_rotation = math.radians(232.0)
    sky.altitude = 120.0
    sky.air_density = 1.20
    sky.aerosol_density = 1.35
    sky.ozone_density = 1.40

    # 光線照明用完整物理天空（Strength = 0.068 匹配 AgX 標準曝光）
    bg_light = nt.nodes.new(type="ShaderNodeBackground")
    bg_light.location = (-160, 160)
    bg_light.inputs["Strength"].default_value = 0.068
    nt.links.new(sky.outputs["Color"], bg_light.inputs["Color"])

    # 攝影機直射地平線下方改為柔和遠山霧色（避免 DEM 邊緣外露深黑虛空）
    tex_coord = nt.nodes.new(type="ShaderNodeTexCoord")
    tex_coord.location = (-740, -160)
    sep_xyz = nt.nodes.new(type="ShaderNodeSeparateXYZ")
    sep_xyz.location = (-560, -160)
    map_r = nt.nodes.new(type="ShaderNodeMapRange")
    map_r.location = (-380, -160)
    map_r.clamp = True
    map_r.inputs["From Min"].default_value = -0.06
    map_r.inputs["From Max"].default_value = 0.02

    bg_horizon = nt.nodes.new(type="ShaderNodeBackground")
    bg_horizon.location = (-160, -40)
    bg_horizon.inputs["Color"].default_value = (0.48, 0.56, 0.62, 1.0)
    bg_horizon.inputs["Strength"].default_value = 0.85

    mix_cam = nt.nodes.new(type="ShaderNodeMixShader")
    mix_cam.location = (60, 40)
    nt.links.new(tex_coord.outputs["Generated"], sep_xyz.inputs["Vector"])
    nt.links.new(sep_xyz.outputs["Z"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], mix_cam.inputs["Fac"])
    nt.links.new(bg_horizon.outputs["Background"], mix_cam.inputs[1])
    nt.links.new(bg_light.outputs["Background"], mix_cam.inputs[2])

    lp = nt.nodes.new(type="ShaderNodeLightPath")
    lp.location = (60, 240)
    mix_final = nt.nodes.new(type="ShaderNodeMixShader")
    mix_final.location = (260, 120)
    nt.links.new(lp.outputs["Is Camera Ray"], mix_final.inputs["Fac"])
    nt.links.new(bg_light.outputs["Background"], mix_final.inputs[1])
    nt.links.new(mix_cam.outputs["Shader"], mix_final.inputs[2])

    out_n = nt.nodes.new(type="ShaderNodeOutputWorld")
    out_n.location = (460, 120)
    nt.links.new(mix_final.outputs["Shader"], out_n.inputs["Surface"])

    scene.world = world
    return world


def configure_cycles_optix(
    scene: bpy.types.Scene,
    samples: int = 64,
    resolution: tuple[int, int] = (1920, 1080),
) -> dict:
    """啟用 Cycles + OptiX GPU + OpenImageDenoise 與 AgX 色調管理。"""
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = resolution[0]
    scene.render.resolution_y = resolution[1]
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = False

    # 啟用 OptiX GPU
    backend_used = "CPU"
    prefs = bpy.context.preferences.addons.get("cycles")
    if prefs is not None:
        cp = prefs.preferences
        for candidate in ("OPTIX", "CUDA"):
            try:
                cp.compute_device_type = candidate
                cp.get_devices()
                gpu_found = False
                for dev in cp.devices:
                    if dev.type == candidate:
                        dev.use = True
                        gpu_found = True
                    else:
                        dev.use = False
                if gpu_found:
                    scene.cycles.device = "GPU"
                    backend_used = candidate
                    break
            except Exception:
                continue

    scene.cycles.samples = int(samples)
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    if hasattr(scene.cycles, "denoising_input_passes"):
        scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 8

    # AgX 色彩管理
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = -0.15
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        scene.view_settings.look = "None"

    return {
        "engine": scene.render.engine,
        "backend": backend_used,
        "device": scene.cycles.device,
        "samples": scene.cycles.samples,
        "denoiser": scene.cycles.denoiser,
        "view_transform": scene.view_settings.view_transform,
        "look": scene.view_settings.look,
    }


def switch_dusk(enabled):
    """Toggle both render and viewport. World and material drivers follow Dusk."""
    for name,off in [('Lighting_Dusk',not enabled),('Lighting_Day',enabled)]:
        col=bpy.data.collections[name]
        col.hide_render=off
        col.hide_viewport=off
    bpy.context.view_layer.update()

def _horizon():
    """Scenery only, outside the Copernicus tile. Keep the measured grid untouched."""
    from buildings.env_ground_roads import get_live_terrain_sampler
    from common.build_terrain import DEM_X_MIN as x0, DEM_X_MAX as x1, DEM_Y_MIN as y0, DEM_Y_MAX as y1
    sample=get_live_terrain_sampler()
    col=reset_collection('Backdrop_Outside_DEM')
    from mathutils.noise import noise as perlin
    pts=[]
    for a,b in [((x0,y0),(x1,y0)),((x1,y0),(x1,y1)),((x1,y1),(x0,y1)),((x0,y1),(x0,y0))]:
        steps=round(math.dist(a,b)/5)
        for i in range(steps):
            pts.append(tuple(u+(v-u)*i/steps for u,v in zip(a,b)))
    verts=[]
    faces=[]
    n=len(pts)
    for j in range(74):
        offset=j*7+j*j*.71
        for i,(x,y) in enumerate(pts):
            vx=x+(x-75)*offset/660
            vy=y+(y-45)*offset/435
            hill=sum(amp*perlin((vx/span,vy/span,3.14),noise_basis='PERLIN_NEW')
                     for span,amp in [(620,82),(260,34),(125,11),(60,3.1)])
            weight=1-math.exp(-(offset/535)**2)
            z=sample(x,y)*(1-weight)+weight*(56+hill)+min(1,offset/1650)*(54+hill*.44)
            verts.append((vx,vy,z))
            if j:
                k=j*n+i
                p=j*n+(i+1)%n
                faces.append((k-n,k,p,p-n))
    m=bpy.data.meshes.new('Scenic hills')
    m.from_pydata(verts,[],faces)
    m.materials.append(bpy.data.materials['MAT_Terrain_Campus'])
    for f in m.polygons: f.use_smooth=True
    m.update()
    col.objects.link(bpy.data.objects.new('Backdrop | inferred beyond DEM',m))

def _phase05_lighting(scene):
    _horizon()
    day=reset_collection('Lighting_Day')
    night=reset_collection('Lighting_Dusk')
    def drive(socket,formula):
        socket.driver_remove('default_value')
        d=socket.driver_add('default_value').driver
        d.type='SCRIPTED'
        v=d.variables.new()
        v.name='day'
        v.type='SINGLE_PROP'
        t=v.targets[0]
        t.id_type='COLLECTION'
        t.id=night
        t.data_path='hide_render'
        d.expression=formula
    def light(group,name,kind,pos,power,color):
        data=bpy.data.lights.new(name,kind)
        data.energy=power
        data.color=color
        if kind=='POINT': data.shadow_soft_size=.72
        o=bpy.data.objects.new(name,data)
        group.objects.link(o)
        o.location=pos
        return o
    fill=light(day,'Warm rim','SUN',(0,0,90),.32,(1,.82,.66))
    fill.rotation_euler=(.81,-.33,1.03)
    fill.data.angle=.3
    blue=light(night,'Blue hour','SUN',(0,0,120),.38,(.53,.67,1))
    blue.rotation_euler=(.9,.45,-.26)
    blue.data.angle=.3
    lamps=[o for o in bpy.data.collections['Env_Props_Furniture'].objects if o.name.startswith('Lamp_')]
    for o in lamps:
        light(night,'Warm_'+o.name,'POINT',o.matrix_world @ Vector((.64,0,5.35)),595,(1,.48,.18))
    for i,x in enumerate((230,241,250,258,268,281)):
        light(night,f'GateLight_{i}','POINT',(x,-235,4.4),670,(1,.60,.28))
    nt=scene.world.node_tree
    sky=next(n for n in nt.nodes if n.type=='TEX_SKY')
    sky.sun_elevation=math.radians(26)
    sky.sun_rotation=math.radians(217)
    sky.sun_size=math.radians(1.85)
    sky.aerosol_density=1.62
    out=next(n for n in nt.nodes if n.type=='OUTPUT_WORLD')
    main=out.inputs['Surface'].links[0].from_socket
    bg=nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Color'].default_value=(.056,.122,.31,1)
    bg.inputs['Strength'].default_value=.63
    bg.location=(380,-260)
    mix=nt.nodes.new('ShaderNodeMixShader')
    mix.location=(625,80)
    out.location=(890,80)
    nt.links.new(bg.outputs[0],mix.inputs[1])
    nt.links.new(main,mix.inputs[2])
    nt.links.new(mix.outputs[0],out.inputs['Surface'])
    drive(mix.inputs[0],'day')
    for key in ['MAT_Glass_SemiRefl','MAT_Glass_ArchDark','MAT_Lamp_Glow']:
        m=bpy.data.materials[key]
        nt=m.node_tree
        shader=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
        shader.inputs['Emission Color'].default_value=(1,.53,.21,1)
        if key=='MAT_Lamp_Glow':
            drive(shader.inputs['Emission Strength'],'0.19 if day else 8')
            continue
        for node in list(nt.nodes):
            if node.name.startswith('M6_'): nt.nodes.remove(node)
        rand=nt.nodes['M2_Room']
        for op,label,x in [('LESS_THAN','M6_RoomMask',-1120),('MULTIPLY','M6_WarmLight',-810)]:
            n=nt.nodes.new('ShaderNodeMath')
            n.operation=op
            n.name=label
            n.location=(x,-980)
            nt.links.new(rand.outputs[0],n.inputs[0])
            if op=='LESS_THAN': n.inputs[1].default_value=.45
            else: drive(n.inputs[1],'0 if day else 1.15')
            rand=n
        nt.links.new(rand.outputs[0],shader.inputs['Emission Strength'])
    switch_dusk(False)
    scene.view_layers[0].use_pass_mist=True
    mist=scene.world.mist_settings
    mist.start=42
    mist.depth=1450
    mist.falloff='QUADRATIC'
    name='Campus Atmosphere'
    g=bpy.data.node_groups.get(name) or bpy.data.node_groups.new(name,'CompositorNodeTree')
    g.nodes.clear()
    g.interface.clear()
    g.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    scene.compositing_node_group=g
    def comp(kind,x):
        n=g.nodes.new(kind)
        n.location=(x,0)
        return n
    layers=comp('CompositorNodeRLayers',-800)
    layers.scene=scene
    layers.layer=scene.view_layers[0].name
    bpy.context.view_layer.update()
    factor=comp('ShaderNodeMath',-560)
    factor.operation='MULTIPLY'
    factor.location.y=-242
    g.links.new(layers.outputs['Mist'],factor.inputs[0])
    drive(factor.inputs[1],'.235 if day else .022')
    air=comp('ShaderNodeMix',-320)
    air.data_type='RGBA'
    air.inputs[7].default_value=(.40,.51,.64,1)
    g.links.new(factor.outputs[0],air.inputs[0])
    g.links.new(layers.outputs['Image'],air.inputs[6])
    grade=comp('CompositorNodeColorBalance',-70)
    grade.inputs[1].default_value=.52
    grade.inputs[6].default_value=(1.025,1.018,1.01,1)
    grade.inputs[8].default_value=(1.014,1.002,.982,1)
    g.links.new(air.outputs[2],grade.inputs[0])
    glow=comp('CompositorNodeGlare',185)
    glow.inputs['Type'].default_value='Fog Glow'
    glow.inputs['Strength'].default_value=.094
    glow.inputs['Threshold'].default_value=1.18
    glow.inputs['Size'].default_value=.36
    g.links.new(grade.outputs[0],glow.inputs[0])
    g.links.new(glow.outputs['Image'],comp('NodeGroupOutput',460).inputs[0])
    txt=bpy.data.texts.get('Toggle_Dusk.py') or bpy.data.texts.new('Toggle_Dusk.py')
    txt.clear()
    txt.write("import bpy\nnight=bpy.data.collections['Lighting_Dusk']\nday=bpy.data.collections['Lighting_Day']\nday.hide_viewport=day.hide_render=night.hide_render\nnight.hide_viewport=night.hide_render=not day.hide_render\nbpy.context.view_layer.update()\n")
    print('Dusk lamps',len(lamps))
    assert len(lamps)>=200

def setup_lighting_and_cameras(samples: int = 64) -> dict:
    """冪等建立 `Lighting_Master`、`Cam_Showcase`（6 機位）並設定 Cycles OptiX。"""
    from buildings.env_ground_roads import get_live_terrain_sampler

    scene = bpy.context.scene
    col_light = reset_collection(LIGHTING_COL)
    col_cam = reset_collection(CAMERA_COL)

    # 隱藏舊預設點光源避免干擾物理天空
    default_light = bpy.data.objects.get("Light")
    if default_light is not None and default_light.type == "LIGHT":
        default_light.hide_viewport = True
        default_light.hide_render = True

    _configure_world_nishita(scene)
    # 在 Lighting_Master 放置一個空物件標記太陽方向參考（不影響算圖）
    sun_ref = bpy.data.objects.new("Lighting_SunDirection_Ref", None)
    sun_ref.empty_display_type = "SINGLE_ARROW"
    sun_ref.empty_display_size = 18.0
    sun_ref.location = Vector((0.0, 0.0, 120.0))
    col_light.objects.link(sun_ref)

    sampler = get_live_terrain_sampler()
    cam_objs: list[bpy.types.Object] = []
    for cname, _, loc, tgt, lens_mm, rel_z in SHOWCASE_SPECS:
        cam_data = bpy.data.cameras.new(cname)
        cam_data.type = "PERSP"
        cam_data.lens = lens_mm
        cam_data.sensor_width = 36.0
        cam_data.clip_start = 0.5
        cam_data.clip_end = 5000.0
        cam_obj = bpy.data.objects.new(cname, cam_data)
        cam_z = (sampler(loc[0], loc[1]) + loc[2]) if rel_z else loc[2]
        cam_obj.location = Vector((loc[0], loc[1], cam_z))
        _aim_camera(cam_obj, Vector(tgt))
        col_cam.objects.link(cam_obj)
        cam_objs.append(cam_obj)

    scene.camera = cam_objs[0]
    _phase05_lighting(scene)
    cycles_info = configure_cycles_optix(scene, samples=samples, resolution=(1920, 1080))
    bpy.context.view_layer.update()

    return {
        "world": WORLD_NAME,
        "cameras": [c.name for c in cam_objs],
        "cycles": cycles_info,
    }


def render_showcase_views(
    samples: int = 64,
    only_names: Sequence[str] | None = None,
    out_dir: str | Path = SHOWCASE_DIR,
) -> dict:
    """依序使用 Cycles OptiX 輸出 6 組 1920×1080 展示圖至 `模型/renders/final_showcase/`。"""
    scene = bpy.context.scene
    configure_cycles_optix(scene, samples=samples, resolution=(1920, 1080))
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    rendered: list[str] = []
    for cname, fname, _, _, _, _ in SHOWCASE_SPECS:
        if only_names is not None and cname not in only_names:
            continue
        cam_obj = bpy.data.objects.get(cname)
        if cam_obj is None:
            raise RuntimeError(f"找不到展示攝影機：{cname}，請先呼叫 setup_lighting_and_cameras()。")
        scene.camera = cam_obj
        png_path = out_path / fname
        scene.render.filepath = str(png_path)
        bpy.ops.render.render(write_still=True)
        rendered.append(str(png_path))

    # 算圖完畢回復主視角為 Cam_01_Aerial_SE
    c0 = bpy.data.objects.get(SHOWCASE_SPECS[0][0])
    if c0 is not None:
        scene.camera = c0

    return {
        "out_dir": str(out_path),
        "samples": samples,
        "rendered_files": rendered,
    }


if __name__ == "__main__":
    print("[final_lighting] setup:", setup_lighting_and_cameras())
