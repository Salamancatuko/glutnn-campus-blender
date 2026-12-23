"""全校統一風格 Principled BSDF 基礎材質庫（冪等建立與重用）。"""

from __future__ import annotations

from typing import Any

import bpy

# 材質規格表：key -> (Blender 材質名稱, Principled BSDF 參數字典)
MATERIAL_SPECS: dict[str, tuple[str, dict[str, Any]]] = {
    "wall_white_gray": (
        "MAT_Wall_WhiteGray",
        {
            "Base Color": (0.80, 0.79, 0.76, 1.0),
            "Roughness": 0.78,
            "Metallic": 0.0,
            "Specular IOR Level": 0.35,
        },
    ),
    "wall_warm_yellow": (
        "MAT_Wall_WarmYellow",
        {
            "Base Color": (0.79, 0.61, 0.35, 1.0),
            "Roughness": 0.75,
            "Metallic": 0.0,
            "Specular IOR Level": 0.35,
        },
    ),
    "wall_red_brick": (
        "MAT_Wall_RedBrick",
        {
            "Base Color": (0.46, 0.16, 0.11, 1.0),
            "Roughness": 0.82,
            "Metallic": 0.0,
            "Specular IOR Level": 0.30,
        },
    ),
    "roof_red_tile": (
        "MAT_Roof_RedTile",
        {
            "Base Color": (0.48, 0.12, 0.08, 1.0),
            "Roughness": 0.58,
            "Metallic": 0.0,
            "Specular IOR Level": 0.45,
        },
    ),
    "roof_blue_tile": (
        "MAT_Roof_BlueTile",
        {
            "Base Color": (0.14, 0.39, 0.68, 1.0),
            "Roughness": 0.52,
            "Metallic": 0.10,
            "Specular IOR Level": 0.50,
        },
    ),
    "metal_dark_gray": (
        "MAT_Metal_DarkGray",
        {
            "Base Color": (0.18, 0.20, 0.22, 1.0),
            "Roughness": 0.38,
            "Metallic": 0.82,
        },
    ),
    "glass_semi_refl": (
        "MAT_Glass_SemiRefl",
        {
            "Base Color": (0.52, 0.68, 0.78, 1.0),
            "Roughness": 0.08,
            "Metallic": 0.05,
            "IOR": 1.52,
            "Transmission Weight": 0.35,
            "Alpha": 0.85,
            "Specular IOR Level": 0.75,
        },
    ),
    "road_asphalt": (
        "MAT_Road_Asphalt",
        {
            "Base Color": (0.20, 0.21, 0.23, 1.0),
            "Roughness": 0.86,
            "Metallic": 0.0,
            "Specular IOR Level": 0.30,
        },
    ),
    "road_campus": (
        "MAT_Road_Campus",
        {
            "Base Color": (0.36, 0.37, 0.39, 1.0),
            "Roughness": 0.84,
            "Metallic": 0.0,
            "Specular IOR Level": 0.30,
        },
    ),
    "track_red": (
        "MAT_Track_Red",
        {
            "Base Color": (0.64, 0.22, 0.18, 1.0),
            "Roughness": 0.76,
            "Metallic": 0.0,
            "Specular IOR Level": 0.35,
        },
    ),
    "track_white": (
        "MAT_Track_White",
        {
            "Base Color": (0.93, 0.93, 0.91, 1.0),
            "Roughness": 0.70,
            "Metallic": 0.0,
        },
    ),
    "grass_campus": (
        "MAT_Grass_Campus",
        {
            "Base Color": (0.22, 0.44, 0.19, 1.0),
            "Roughness": 0.92,
            "Metallic": 0.0,
            "Specular IOR Level": 0.20,
        },
    ),
    "court_sport": (
        "MAT_Court_Sport",
        {
            "Base Color": (0.24, 0.47, 0.56, 1.0),
            "Roughness": 0.68,
            "Metallic": 0.0,
            "Specular IOR Level": 0.35,
        },
    ),
    "water_pool": (
        "MAT_Water_Pool",
        {
            "Base Color": (0.14, 0.52, 0.68, 1.0),
            "Roughness": 0.10,
            "Metallic": 0.0,
            "IOR": 1.333,
            "Specular IOR Level": 0.60,
        },
    ),
    "placeholder_white": (
        "MAT_Placeholder_White",
        {
            "Base Color": (0.88, 0.87, 0.85, 1.0),
            "Roughness": 0.80,
            "Metallic": 0.0,
            "Specular IOR Level": 0.30,
        },
    ),
    "boundary_line": (
        "MAT_Boundary_Line",
        {
            "Base Color": (0.86, 0.18, 0.14, 1.0),
            "Roughness": 0.65,
            "Metallic": 0.0,
        },
    ),
    "ground_neutral": (
        "MAT_Ground_Neutral",
        {
            "Base Color": (0.76, 0.80, 0.72, 1.0),
            "Roughness": 0.95,
            "Metallic": 0.0,
            "Specular IOR Level": 0.15,
        },
    ),
    # --- 階段二（南門樣板）擴充之全校共用建築與景觀材質（AgX 校正飽和度） ---
    "stone_base_gray": (
        "MAT_Stone_BaseGray",
        {
            "Base Color": (0.20, 0.22, 0.24, 1.0),
            "Roughness": 0.86,
            "Metallic": 0.0,
            "Specular IOR Level": 0.28,
        },
    ),
    "stone_monument": (
        "MAT_Stone_Monument",
        {
            "Base Color": (0.50, 0.44, 0.36, 1.0),
            "Roughness": 0.90,
            "Metallic": 0.0,
            "Specular IOR Level": 0.22,
        },
    ),
    "gold_plaque": (
        "MAT_Gold_Plaque",
        {
            "Base Color": (0.90, 0.62, 0.12, 1.0),
            "Roughness": 0.24,
            "Metallic": 0.90,
        },
    ),
    "terracotta_pillar": (
        "MAT_Terracotta_Pillar",
        {
            "Base Color": (0.48, 0.15, 0.09, 1.0),
            "Roughness": 0.70,
            "Metallic": 0.0,
            "Specular IOR Level": 0.35,
        },
    ),
    "concrete_plaza": (
        "MAT_Concrete_Plaza",
        {
            "Base Color": (0.52, 0.50, 0.45, 1.0),
            "Roughness": 0.88,
            "Metallic": 0.0,
            "Specular IOR Level": 0.22,
        },
    ),
    "road_yellow_line": (
        "MAT_Road_YellowLine",
        {
            "Base Color": (0.82, 0.56, 0.12, 1.0),
            "Roughness": 0.74,
            "Metallic": 0.0,
            "Specular IOR Level": 0.30,
        },
    ),
    "shrub_green": (
        "MAT_Shrub_Green",
        {
            "Base Color": (0.09, 0.25, 0.08, 1.0),
            "Roughness": 0.88,
            "Metallic": 0.0,
            "Specular IOR Level": 0.20,
        },
    ),
    "shrub_purple": (
        "MAT_Shrub_Purple",
        {
            "Base Color": (0.18, 0.05, 0.08, 1.0),
            "Roughness": 0.86,
            "Metallic": 0.0,
            "Specular IOR Level": 0.22,
        },
    ),
    "metal_stainless": (
        "MAT_Metal_Stainless",
        {
            "Base Color": (0.72, 0.74, 0.77, 1.0),
            "Roughness": 0.24,
            "Metallic": 0.92,
        },
    ),
    "sign_blue": (
        "MAT_Sign_Blue",
        {
            "Base Color": (0.05, 0.24, 0.56, 1.0),
            "Roughness": 0.46,
            "Metallic": 0.05,
        },
    ),
    # --- 階段 2.5（真實地形與足跡預覽）共用材質 ---
    "terrain_campus": (
        "MAT_Terrain_Campus",
        {
            "Base Color": (0.34, 0.44, 0.28, 1.0),
            "Roughness": 0.94,
            "Metallic": 0.0,
            "Specular IOR Level": 0.16,
        },
    ),
    "zone_a_preview": (
        "MAT_Zone_A_Preview",
        {
            "Base Color": (0.18, 0.42, 0.72, 1.0),
            "Roughness": 0.65,
            "Metallic": 0.0,
        },
    ),
    "zone_b_preview": (
        "MAT_Zone_B_Preview",
        {
            "Base Color": (0.72, 0.22, 0.16, 1.0),
            "Roughness": 0.65,
            "Metallic": 0.0,
        },
    ),
    "zone_c_preview": (
        "MAT_Zone_C_Preview",
        {
            "Base Color": (0.82, 0.58, 0.20, 1.0),
            "Roughness": 0.65,
            "Metallic": 0.0,
        },
    ),
    "zone_d_preview": (
        "MAT_Zone_D_Preview",
        {
            "Base Color": (0.16, 0.58, 0.48, 1.0),
            "Roughness": 0.65,
            "Metallic": 0.0,
        },
    ),
    # --- 階段三（四大分區建築群量產）擴充之全校共用建築材質（AgX 校正） ---
    "roof_slate_blue": (
        "MAT_Roof_SlateBlue",
        {
            "Base Color": (0.15, 0.20, 0.26, 1.0),
            "Roughness": 0.56,
            "Metallic": 0.08,
            "Specular IOR Level": 0.45,
        },
    ),
    "roof_metal_lightblue": (
        "MAT_Roof_MetalLightBlue",
        {
            "Base Color": (0.48, 0.62, 0.72, 1.0),
            "Roughness": 0.36,
            "Metallic": 0.45,
            "Specular IOR Level": 0.55,
        },
    ),
    "roof_flat_gray": (
        "MAT_Roof_FlatGray",
        {
            "Base Color": (0.34, 0.35, 0.34, 1.0),
            "Roughness": 0.88,
            "Metallic": 0.0,
            "Specular IOR Level": 0.25,
        },
    ),
    "wall_cream": (
        "MAT_Wall_Cream",
        {
            "Base Color": (0.82, 0.77, 0.66, 1.0),
            "Roughness": 0.76,
            "Metallic": 0.0,
            "Specular IOR Level": 0.32,
        },
    ),
    "wall_dorm_yellow": (
        "MAT_Wall_DormYellow",
        {
            "Base Color": (0.81, 0.68, 0.42, 1.0),
            "Roughness": 0.76,
            "Metallic": 0.0,
            "Specular IOR Level": 0.32,
        },
    ),
    "accent_orange": (
        "MAT_Accent_Orange",
        {
            "Base Color": (0.62, 0.26, 0.13, 1.0),
            "Roughness": 0.72,
            "Metallic": 0.0,
            "Specular IOR Level": 0.34,
        },
    ),
    "accent_blue_gray": (
        "MAT_Accent_BlueGray",
        {
            "Base Color": (0.28, 0.38, 0.48, 1.0),
            "Roughness": 0.70,
            "Metallic": 0.0,
            "Specular IOR Level": 0.35,
        },
    ),
    "stone_ashlar_gray": (
        "MAT_Stone_AshlarGray",
        {
            "Base Color": (0.36, 0.38, 0.40, 1.0),
            "Roughness": 0.84,
            "Metallic": 0.0,
            "Specular IOR Level": 0.28,
        },
    ),
    "stand_blue": (
        "MAT_Stand_Blue",
        {
            "Base Color": (0.07, 0.26, 0.58, 1.0),
            "Roughness": 0.54,
            "Metallic": 0.05,
            "Specular IOR Level": 0.42,
        },
    ),
    "window_dark_recess": (
        "MAT_Window_DarkRecess",
        {
            "Base Color": (0.10, 0.12, 0.15, 1.0),
            "Roughness": 0.75,
            "Metallic": 0.0,
            "Specular IOR Level": 0.20,
        },
    ),
    # --- 階段四（道路地景、水景、運動場與植栽配景）共用材質（AgX 校正） ---
    "road_marking_white": (
        "MAT_Road_MarkingWhite",
        {
            "Base Color": (0.84, 0.84, 0.82, 1.0),
            "Roughness": 0.72,
            "Metallic": 0.0,
            "Specular IOR Level": 0.30,
        },
    ),
    "sidewalk_curb": (
        "MAT_Sidewalk_Curb",
        {
            "Base Color": (0.62, 0.60, 0.56, 1.0),
            "Roughness": 0.85,
            "Metallic": 0.0,
            "Specular IOR Level": 0.25,
        },
    ),
    "court_green": (
        "MAT_Court_Green",
        {
            "Base Color": (0.13, 0.36, 0.21, 1.0),
            "Roughness": 0.72,
            "Metallic": 0.0,
            "Specular IOR Level": 0.32,
        },
    ),
    "court_terracotta": (
        "MAT_Court_Terracotta",
        {
            "Base Color": (0.56, 0.23, 0.15, 1.0),
            "Roughness": 0.74,
            "Metallic": 0.0,
            "Specular IOR Level": 0.32,
        },
    ),
    "lake_water": (
        "MAT_Lake_Water",
        {
            "Base Color": (0.11, 0.24, 0.17, 1.0),
            "Roughness": 0.06,
            "Metallic": 0.0,
            "IOR": 1.333,
            "Specular IOR Level": 0.65,
            "Coat Weight": 0.40,
            "Coat Roughness": 0.04,
        },
    ),
    "lake_bank_stone": (
        "MAT_Lake_BankStone",
        {
            "Base Color": (0.36, 0.34, 0.31, 1.0),
            "Roughness": 0.88,
            "Metallic": 0.0,
            "Specular IOR Level": 0.24,
        },
    ),
    "foliage_broadleaf": (
        "MAT_Foliage_Broadleaf",
        {
            "Base Color": (0.12, 0.28, 0.09, 1.0),
            "Roughness": 0.84,
            "Metallic": 0.0,
            "Specular IOR Level": 0.22,
        },
    ),
    "foliage_palm": (
        "MAT_Foliage_Palm",
        {
            "Base Color": (0.15, 0.34, 0.11, 1.0),
            "Roughness": 0.80,
            "Metallic": 0.0,
            "Specular IOR Level": 0.24,
        },
    ),
    "foliage_hill_pine": (
        "MAT_Foliage_HillPine",
        {
            "Base Color": (0.08, 0.20, 0.07, 1.0),
            "Roughness": 0.88,
            "Metallic": 0.0,
            "Specular IOR Level": 0.18,
        },
    ),
    "tree_trunk": (
        "MAT_Tree_Trunk",
        {
            "Base Color": (0.21, 0.14, 0.09, 1.0),
            "Roughness": 0.90,
            "Metallic": 0.0,
            "Specular IOR Level": 0.20,
        },
    ),
    "bench_wood": (
        "MAT_Bench_Wood",
        {
            "Base Color": (0.36, 0.19, 0.10, 1.0),
            "Roughness": 0.72,
            "Metallic": 0.0,
            "Specular IOR Level": 0.28,
        },
    ),
    "lamp_glow": (
        "MAT_Lamp_Glow",
        {
            "Base Color": (0.98, 0.92, 0.78, 1.0),
            "Roughness": 0.25,
            "Metallic": 0.0,
            "Emission Color": (1.0, 0.92, 0.76, 1.0),
            "Emission Strength": 0.6,
        },
    ),
    # --- 實景級精修擴充材質（圖書館／行政樓等核心地標 AgX 校正） ---
    "roof_crimson_tile": (
        "MAT_Roof_CrimsonTile",
        {
            "Base Color": (0.58, 0.10, 0.11, 1.0),
            "Roughness": 0.48,
            "Metallic": 0.0,
            "Specular IOR Level": 0.48,
            "Coat Weight": 0.15,
            "Coat Roughness": 0.28,
        },
    ),
    "wall_ivory_white": (
        "MAT_Wall_IvoryWhite",
        {
            "Base Color": (0.86, 0.83, 0.76, 1.0),
            "Roughness": 0.74,
            "Metallic": 0.0,
            "Specular IOR Level": 0.30,
        },
    ),
    "wall_admin_brick": (
        "MAT_Wall_AdminBrick",
        {
            "Base Color": (0.30, 0.08, 0.06, 1.0),
            "Roughness": 0.80,
            "Metallic": 0.0,
            "Specular IOR Level": 0.28,
        },
    ),
    "spandrel_terracotta": (
        "MAT_Spandrel_Terracotta",
        {
            "Base Color": (0.44, 0.13, 0.08, 1.0),
            "Roughness": 0.78,
            "Metallic": 0.0,
            "Specular IOR Level": 0.30,
        },
    ),
    "glass_arch_dark": (
        "MAT_Glass_ArchDark",
        {
            "Base Color": (0.05, 0.07, 0.09, 1.0),
            "Roughness": 0.07,
            "Metallic": 0.12,
            "IOR": 1.52,
            "Specular IOR Level": 0.88,
            "Coat Weight": 0.65,
            "Coat Roughness": 0.05,
        },
    ),
    "mullion_charcoal": (
        "MAT_Mullion_Charcoal",
        {
            "Base Color": (0.10, 0.11, 0.13, 1.0),
            "Roughness": 0.40,
            "Metallic": 0.55,
        },
    ),
    "canopy_sandstone": (
        "MAT_Canopy_Sandstone",
        {
            "Base Color": (0.55, 0.43, 0.29, 1.0),
            "Roughness": 0.70,
            "Metallic": 0.0,
            "Specular IOR Level": 0.30,
        },
    ),
    "stone_ashlar_cool": (
        "MAT_Stone_AshlarCool",
        {
            "Base Color": (0.28, 0.31, 0.34, 1.0),
            "Roughness": 0.82,
            "Metallic": 0.0,
            "Specular IOR Level": 0.28,
        },
    ),
    "plaza_red_brick": (
        "MAT_Plaza_RedBrick",
        {
            "Base Color": (0.48, 0.22, 0.15, 1.0),
            "Roughness": 0.86,
            "Metallic": 0.0,
            "Specular IOR Level": 0.24,
        },
    ),
    "sign_led_red": (
        "MAT_Sign_LedRed",
        {
            "Base Color": (0.45, 0.05, 0.04, 1.0),
            "Roughness": 0.30,
            "Metallic": 0.0,
            "Emission Color": (0.85, 0.10, 0.08, 1.0),
            "Emission Strength": 0.8,
        },
    ),
}

# 名稱反查鍵值
_NAME_TO_KEY: dict[str, str] = {spec[0]: key for key, spec in MATERIAL_SPECS.items()}


def _enhance_procedural_architectural_shader(mat, bsdf, nt):
    """Metric procedural surfaces. Use position in metres even for joined meshes."""
    for node in list(nt.nodes):
        if node.name.startswith(('_ProcArch_', 'M2_')):
            nt.nodes.remove(node)
    key = mat.name.removeprefix('MAT_')
    if key.startswith(('Zone_', 'Placeholder', 'Boundary_', 'Sign_Led', 'Lamp_Glow')):
        return
    rows = {}
    def new(kind, col, label='', **attrs):
        n = nt.nodes.new('ShaderNode' + kind)
        n.name = 'M2_' + (label or kind)
        n.label = label
        n.location = (col * 235 - 2350, -rows.get(col, 0)*470)
        rows[col] = rows.get(col, 0)+1
        for k,v in attrs.items():
            setattr(n,k,v)
        return n
    def put(n, **kw):
        for k,v in kw.items():
            socket = n.inputs[int(k) if k.isdigit() else k]
            if isinstance(v,bpy.types.NodeSocket):
                nt.links.new(v,socket)
            else:
                socket.default_value=v
        return n
    def mix(a,b,t,col,mode='MIX'):
        return put(new('MixRGB',col,blend_type=mode),**{'0':t,'1':a,'2':b}).outputs[0]
    def remap(v,a,b,x,y,col):
        return put(new('MapRange',col,clamp=True),**{'0':v,'1':a,'2':b,'3':x,'4':y}).outputs[0]
    def vector(op,a,b=None,col=1):
        n=new('VectorMath',col,operation=op)
        return put(n,**({'0':a} if b is None else {'0':a,'1':b})).outputs[0]
    geo=new('NewGeometry',0)
    pos=geo.outputs['Position']
    def noise(scale,col=1,coord=pos):
        return put(new('TexNoise',col),Vector=coord,Scale=scale,Detail=3.0,Roughness=.61).outputs['Fac']
    color=tuple(bsdf.inputs['Base Color'].default_value)
    normal=None
    hard=key.startswith(('Wall','Stone','Roof','Accent','Metal','Mullion','Terracotta','Spandrel','Canopy','Window','Stand','Gold','Concrete','Sidewalk','Lake_Bank'))
    if hard:
        normal=put(new('Bevel',6,'Edge highlights',samples=4),Radius=.027).outputs['Normal']
    def bump(height,strength,distance,col=7):
        nonlocal normal
        n=put(new('Bump',col),Height=height,Strength=strength,Distance=distance)
        if normal is not None:
            put(n,Normal=normal)
        normal=n.outputs['Normal']
    if key.startswith('Glass'):
        cell=vector('FLOOR',vector('DIVIDE',pos,(3.55,3.55,3.6)),col=2)
        seed=put(new('TexWhiteNoise',3,'Room',noise_dimensions='3D'),Vector=cell).outputs['Value']
        shade=mix((.009,.025,.041,1),(.115,.145,.147,1),seed,4)
        fresnel=put(new('Fresnel',4),IOR=1.48).outputs[0]
        color=mix(shade,(.17,.27,.36,1),fresnel,5)
        put(bsdf,Alpha=1.0,Metallic=.18,Roughness=.185,**{'Transmission Weight':.025,'Specular IOR Level':.37})
        bump(noise(.85),.08,.009)
    elif key in ('Lake_Water','Water_Pool'):
        wind=vector('MULTIPLY',pos,(1.2,5.2,1))
        depth=noise(.035)
        color=mix((.016,.084,.079,1),(.15,.265,.128,1),remap(depth,.27,.71,0,1,2),4)
        bump(noise(2.3,2,wind),.32,.045)
        put(bsdf,Roughness=.18,Metallic=.07)
    elif key=='Terrain_Campus':
        z=put(new('SeparateXYZ',1),Vector=geo.outputs['Normal']).outputs['Z']
        meadow=mix((.075,.159,.042,1),(.31,.365,.115,1),remap(noise(.056),.24,.74,0,1,2),3)
        color=mix(meadow,(.046,.115,.035,1),remap(z,.998,.959,0,.93,2),4)
        color=mix(color,(.31,.188,.079,1),remap(z,.961,.845,0,1,3),5)
        color=mix(color,noise(1.65),.28,6,'MULTIPLY')
        bump(noise(9),.23,.036)
        # A reversible cutout under the pitch. Source DEM and mesh stay intact.
        sep=put(new('SeparateXYZ',3),Vector=pos)
        def op(kind,a,b,col):
            return put(new('Math',col,operation=kind),**{'0':a,'1':b}).outputs[0]
        x=op('ADD',sep.outputs['X'],111.1,4)
        y=op('ABSOLUTE',op('ADD',sep.outputs['Y'],86.2,4),0,5)
        dy=op('MAXIMUM',op('SUBTRACT',y,50,6),0,7)
        radius2=op('ADD',op('MULTIPLY',x,x,8),op('MULTIPLY',dy,dy,8),9)
        put(bsdf,Alpha=op('GREATER_THAN',radius2,41.55**2,10))
    else:
        road=key in ('Road_Asphalt','Road_Campus')
        plaster=key.startswith(('Wall','Stone','Terracotta','Spandrel','Canopy','Lake_Bank'))
        broad=noise(.18 if hard else .39)
        grain=noise(42 if road else 20)
        factor=remap(broad,.22,.76,.59 if road else .72,1.06,2)
        color=mix(color,factor,1.,3,'MULTIPLY')
        color=mix(color,grain,.38 if road else .14,4,'MULTIPLY')
        if road:
            wear=noise(.78,2,vector('MULTIPLY',pos,(1,.15,1)))
            put(bsdf,Roughness=remap(wear,.18,.83,.43,.92,3))
            color=mix(color,wear,.31,5,'MULTIPLY')
        if plaster:
            ao=put(new('AmbientOcclusion',5,samples=4),Distance=1.15)
            color=mix(color,ao.outputs['AO'],.46,6,'MULTIPLY')
        if key.startswith(('Stone_Base','Stone_Ashlar','Lake_Bank','Wall_AdminBrick','Spandrel')):
            brick='Brick' in key or 'Spandrel' in key
            sep=put(new('SeparateXYZ',1),Vector=pos)
            axis=put(new('Math',2,operation='ADD'),**{'0':sep.outputs[0],'1':sep.outputs[1]}).outputs[0]
            uv=put(new('CombineXYZ',3),X=axis,Y=sep.outputs[2])
            blocks=put(new('TexBrick',4,offset=.5),Vector=uv.outputs[0],Scale=2.2 if brick else 1.,
                       Color1=(.32,.38,.44,1) if not brick else (.62,.54,.47,1),Color2=(.89,.94,1,1),
                       Mortar=(.17,.17,.15,1),**{'Mortar Size':.009,'Mortar Smooth':.2,'Brick Width':.47,'Row Height':.196})
            color=mix(color,blocks.outputs['Color'],.85,7,'MULTIPLY')
            bump(blocks.outputs['Fac'],.46,.022)
        if key.startswith('Roof') and key!='Roof_FlatGray':
            local=new('TexCoord',1).outputs['Object']
            wave=put(new('TexWave',2,bands_direction='X'),Vector=local,Scale=3.25,Distortion=.12)
            ridges=wave.outputs['Fac']
            color=mix(color,ridges,.23,5,'MULTIPLY')
            bump(ridges,.45,.034)
            put(bsdf,Roughness=.64)
        if plaster or road or hard or key.startswith(('Plaza','Tree','Bench','Court','Track')):
            bump(grain,.25 if road else .17,.011 if hard else .024,8)
    put(bsdf,**{'Base Color':color})
    if normal is not None:
        put(bsdf,Normal=normal)


def _apply_principled_params(mat: bpy.types.Material, params: dict[str, Any]) -> None:
    """安全套用 Principled BSDF 節點參數（相容 Blender 5.2）。"""
    mat.use_nodes = True
    nt = mat.node_tree
    if nt is None:
        return

    bsdf = None
    for node in nt.nodes:
        if node.type == "BSDF_PRINCIPLED":
            bsdf = node
            break
    if bsdf is None:
        nt.nodes.clear()
        bsdf = nt.nodes.new(type="ShaderNodeBsdfPrincipled")
        out_node = nt.nodes.new(type="ShaderNodeOutputMaterial")
        nt.links.new(bsdf.outputs["BSDF"], out_node.inputs["Surface"])

    for input_name, value in params.items():
        if input_name in bsdf.inputs:
            bsdf.inputs[input_name].default_value = value

    _enhance_procedural_architectural_shader(mat, bsdf, nt)

    if mat.name == "MAT_Glass_SemiRefl" and hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "DITHERED"

    # 同步視口預覽底色，方便 Solid 模式辨識
    if "Base Color" in params:
        mat.diffuse_color = tuple(params["Base Color"])
    if "Metallic" in params:
        mat.metallic = float(params["Metallic"])
    if "Roughness" in params:
        mat.roughness = float(params["Roughness"])


def get_material(
    key_or_name: str,
    fake_user: bool = True,
    force_update: bool = False,
) -> bpy.types.Material:
    """依鍵值（如 'wall_white_gray'）或完整名稱（如 'MAT_Wall_WhiteGray'）取得或建立共用材質。"""
    key = key_or_name if key_or_name in MATERIAL_SPECS else _NAME_TO_KEY.get(key_or_name)
    if key is not None:
        mat_name, params = MATERIAL_SPECS[key]
    else:
        mat_name = key_or_name
        params = {"Base Color": (0.8, 0.8, 0.8, 1.0), "Roughness": 0.75}

    mat = bpy.data.materials.get(mat_name)
    if mat is None:
        mat = bpy.data.materials.new(name=mat_name)
        _apply_principled_params(mat, params)
    elif key is not None and (force_update or not mat.use_nodes):
        _apply_principled_params(mat, params)

    mat.use_fake_user = fake_user
    return mat


def init_all_materials(force_update: bool = False) -> dict[str, bpy.types.Material]:
    """冪等初始化並回傳全校共用基礎材質庫。"""
    return {key: get_material(key, fake_user=True, force_update=force_update) for key in MATERIAL_SPECS}


def get_emission_material(
    name: str,
    color: tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0),
    strength: float = 1.0,
    fake_user: bool = False,
) -> bpy.types.Material:
    """建立或重用純發光材質（主要供臨時標註、網格線與診斷圖層使用）。"""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    if nt is not None:
        nt.nodes.clear()
        emis = nt.nodes.new(type="ShaderNodeEmission")
        emis.inputs["Color"].default_value = color
        emis.inputs["Strength"].default_value = strength
        out_node = nt.nodes.new(type="ShaderNodeOutputMaterial")
        nt.links.new(emis.outputs["Emission"], out_node.inputs["Surface"])
    mat.diffuse_color = color
    mat.use_fake_user = fake_user
    return mat

# Phase 06 — metre-space, box-projected Poly Haven surfaces
class Surface:
    def __init__(self,mat):
        self.m=mat
        self.t=mat.node_tree
        self.s=next((n for n in self.t.nodes if n.type=='BSDF_PRINCIPLED'),None)
        self.i=0
    def put(self,s,v):
        if isinstance(v,bpy.types.NodeSocket):self.t.links.new(v,s)
        else:s.default_value=v
    def node(self,k,*values,**attrs):
        n=self.t.nodes.new(k if k.startswith(('ShaderNode','GeometryNode','Node')) else 'ShaderNode'+k)
        n.location=(-3300+(self.i%10)*250,1300+int(self.i//10)*560)
        self.i+=1
        for a,v in attrs.items():setattr(n,a,v)
        for j,v in enumerate(values):
            if v is not None:self.put(n.inputs[j],v)
        return n
    def out(self,*args,**kw):return self.node(*args,**kw).outputs[0]
    def bind(self,**args):
        for k,v in args.items():self.put(self.s.inputs[k.replace('_',' ')],v)
    def read(self,k):
        a=self.s.inputs[k]
        return a.links[0].from_socket if a.is_linked else a.default_value
    def math(self,k,x,y=0):return self.out('Math',x,y,operation=k)
    def vec(self,k,x,y=None):return self.out('VectorMath',x,y,operation=k)
    def mix(self,x,y,f,mode='MIX'):return self.out('MixRGB',f,x,y,blend_type=mode)
    def mul(self,x,y,f=1):return self.mix(x,y,f,'MULTIPLY')
    def remap(self,v,a,b,c,d):return self.out('MapRange',v,a,b,c,d,clamp=True)
    def noise(self,v,k):
        n=self.node('TexNoise',v)
        n.inputs['Scale'].default_value=k
        n.inputs['Detail'].default_value=4
        return n.outputs[0]
    def bump(self,h,strength,dist,normal=None):
        n=self.node('Bump')
        for k,v in [('Strength',strength),('Distance',dist),('Height',h),('Normal',normal)]:
            if v is not None:self.put(n.inputs[k],v)
        return n.outputs[0]

def phase06_pbr(folder):
    specs={}
    def spec(names,img,size,tint,blend,depth):
        for name in names.split():specs[name]=img,size,tint+(1,),blend,depth
    spec('Road_Asphalt Road_Campus','worn_asphalt',3.8,(1.14,1.5,2.04),.20,.54)
    spec('Sidewalk_Curb Roof_FlatGray Canopy_Sandstone Stone_BaseGray Stone_AshlarGray Stone_AshlarCool Stone_Monument','concrete_wall_004',3.0,(1.8,1.88,2.1),.61,.32)
    spec('Lake_BankStone','rock_wall_02',2.55,(1.75,1.89,1.85),.15,.88)
    spec('Roof_RedTile Roof_CrimsonTile','clay_roof_tiles_02',3.45,(1.1,.84,.86),.40,.72)
    spec('Roof_SlateBlue Roof_BlueTile','grey_roof_tiles',3.7,(.64,.86,1.2),.46,.67)
    spec('Wall_Cream Wall_DormYellow Wall_WarmYellow Accent_Orange Terracotta_Pillar','white_plaster_02',3.7,(2.25,2.1,1.84),.67,.32)
    spec('Wall_IvoryWhite Wall_WhiteGray Accent_BlueGray Wall_RedBrick Wall_AdminBrick Spandrel_Terracotta','grey_plaster_02',4.3,(2,2.2,2.45),.73,.28)
    spec('Terrain_Campus','grass_ground',5.6,(.62,1.38,.57),.29,.79)
    spec('Grass_Campus','leafy_grass',4.4,(.34,.91,.33),.18,.53)
    spec('Concrete_Plaza Plaza_RedBrick','rectangular_paving',2.65,(1.78,1.95,2.32),.41,.69)
    spec('Tree_Trunk','bark_willow',2,(1.2,1.2,1.25),.16,.71)
    done=[]
    for key,(name,scale,tint,blend,power) in specs.items():
        mat=bpy.data.materials.get('MAT_'+key)
        if not mat or mat.get('ph6'):continue
        if not (folder/name/'verified.txt').exists():
            print('PBR fallback M2',key,name)
            continue
        u=Surface(mat)
        geo=u.node('NewGeometry')
        pos=geo.outputs['Position']
        coord=u.vec('DIVIDE',pos,(scale,)*3)
        def tex(asset,kind,v):
            img=bpy.data.images.load(str(folder/asset/(kind+'.jpg')),check_existing=True)
            img.name=asset+'_'+kind
            img.colorspace_settings.name='sRGB' if kind=='Diffuse' else 'Non-Color'
            return u.out('TexImage',v,image=img,projection='BOX',projection_blend=.16)
        diff,rough,norm=[tex(name,k,coord) for k in ('Diffuse','Rough','nor_gl')]
        c=u.mul(diff,tint)
        old=u.read('Base Color')
        if key.startswith(('Wall','Accent','Terracotta','Spandrel','Stone','Canopy')):
            modulation=u.remap(diff,.055,.52,.6,1.26)
            c=u.mul(old,modulation,.72)
        else:c=u.mix(c,old,blend)
        if key=='Terrain_Campus':
            z=u.out('SeparateXYZ',geo.outputs['Normal']).node.outputs['Z']
            v=u.vec('DIVIDE',pos,(7.,)*3)
            f=u.remap(u.math('ADD',u.math('SUBTRACT',1,z),u.math('MULTIPLY',u.noise(pos,.09),.11)),.062,.17,0,.93)
            soil,rs,ns=[tex('forest_floor',k,v) for k in ('Diffuse','Rough','nor_gl')]
            c=u.mix(c,u.mul(soil,(.27,.43,.33,1)),f)
            rough=u.mix(rough,rs,f)
            norm=u.mix(norm,ns,f)
            c=u.mul(c,u.remap(u.noise(pos,.032),.25,.72,.57,1.32))
        # Project GL tangent perturbations on a world-space basis (no UV assumption).
        n=u.read('Normal') if u.s.inputs['Normal'].is_linked else geo.outputs['Normal']
        ref=u.mix((0,0,1,1),(0,1,0,1),u.math('GREATER_THAN',u.math('ABSOLUTE',u.node('SeparateXYZ',geo.outputs['Normal']).outputs[2]),.83))
        t=u.vec('NORMALIZE',u.vec('CROSS_PRODUCT',ref,geo.outputs['Normal']))
        bit=u.vec('CROSS_PRODUCT',geo.outputs['Normal'],t)
        parts=u.node('SeparateXYZ',norm)
        for axis,k in [(t,0),(bit,1)]:
            offset=u.math('MULTIPLY',u.math('SUBTRACT',parts.outputs[k],.5),2*power)
            n=u.vec('ADD',n,u.vec('MULTIPLY',axis,offset))
        u.bind(Base_Color=c,Roughness=u.remap(rough,.1,1,.39,.91),Normal=u.vec('NORMALIZE',n))
        mat['ph6']=name
        done.append(key)
    return done
