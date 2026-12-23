"""Photographic lighting rig. Reuses the tested day/night collection switch."""
import bpy,math
from mathutils import Vector
from .materials import Surface
B=bpy.data
def drive(sock,formula):
    sock.driver_remove('default_value')
    d=sock.driver_add('default_value').driver
    d.type='SCRIPTED';v=d.variables.new();v.name='day';v.type='SINGLE_PROP'
    t=v.targets[0];t.id_type='COLLECTION';t.id=B.collections['Lighting_Dusk'];t.data_path='hide_render'
    d.expression=formula
def build(a,d,log):
    refine(d,log)
    s=bpy.context.scene
    nt=s.world.node_tree
    nt.animation_data_clear()
    nt.nodes.clear()
    def node(k,x,y):
        n=nt.nodes.new('ShaderNode'+k);n.location=(x,y);return n
    link=nt.links.new
    mix=node('MixShader',600,0);drive(mix.inputs[0],'day')
    coord=node('TexCoord',-1200,0)
    path=node('LightPath',-1200,-380)
    for j,(name,azimuth,strength) in enumerate([('qwantani_dusk_2_puresky',147,.17),('kloofendal_38d_partly_cloudy_puresky',-113,1.38)]):
        y=440*j-240
        img=B.images.load(str(a/name/'4k.hdr'),check_existing=True)
        img.name='PH_'+name
        assert tuple(img.size)==(4096,2048)
        rot=node('VectorRotate',-945,y);rot.rotation_type='Z_AXIS'
        link(coord.outputs['Generated'],rot.inputs['Vector'])
        # Equirectangular u = .5 - atan2(y,x)/tau. Sun centroid measured in measure_sky.py.
        rot.inputs['Angle'].default_value=(.5-(.59961 if j else .60376))*math.tau-math.radians(azimuth)
        env=node('TexEnvironment',-676,y);env.image=img
        link(rot.outputs[0],env.inputs[0])
        bg=node('Background',120,y)
        tint=node('MixRGB',-415,y);tint.blend_type='MULTIPLY';tint.inputs[0].default_value=1
        tint.inputs[2].default_value=(.955,1.026,1.11,1) if j else (.37,.58,1.08,1)
        link(env.outputs[0],tint.inputs[1])
        link(tint.outputs[0],bg.inputs['Color'])
        level=node('Math',-170,y-60);level.operation='MULTIPLY_ADD'
        link(path.outputs['Is Camera Ray'],level.inputs[0])
        level.inputs[1].default_value=.03 if j else -.051
        level.inputs[2].default_value=strength
        link(level.outputs[0],bg.inputs[1]);link(bg.outputs[0],mix.inputs[j+1])
    link(mix.outputs[0],node('OutputWorld',870,0).inputs['Surface'])
    # Keep only the photographic sun for one coherent penumbra.
    B.objects['Warm rim'].data.energy=0
    B.objects['Blue hour'].data.energy=.17
    B.objects['Blue hour'].data.angle=.72
    B.objects['Blue hour'].rotation_euler=Vector((.55,-.8,-.36)).to_track_quat('-Z','Y').to_euler()
    mist=s.world.mist_settings
    mist.start=165;mist.depth=1590;mist.falloff='QUADRATIC'
    g=s.compositing_node_group
    for n in g.nodes:
        if n.bl_idname=='ShaderNodeMath' and n.operation=='MULTIPLY':drive(n.inputs[1],'.31 if day else .052')
        if n.bl_idname=='ShaderNodeMix':n.inputs[7].default_value=(.39,.50,.65,1)
        if n.bl_idname=='CompositorNodeGlare':
            n.inputs['Strength'].default_value=.078;n.inputs['Threshold'].default_value=1.06
    # Lush wooded ground colour fades into the far outside-the-tile continuation.
    u=Surface(B.materials['MAT_Terrain_Campus'])
    p=u.node('NewGeometry').outputs['Position']
    x,y=u.node('SeparateXYZ',p).outputs[:2]
    dist=u.math('MAXIMUM',u.math('ABSOLUTE',u.math('SUBTRACT',x,65)),u.math('MULTIPLY',u.math('ABSOLUTE',y),1.34))
    far=u.remap(dist,452,930,0,1)
    grove=u.mul((.028,.066,.026,1),u.remap(u.noise(p,.072),.28,.72,.58,1.42))
    u.bind(Base_Color=u.mix(u.read('Base Color'),grove,far))
    log('P06 M5 雙 4K HDRI、以日景原始太陽定影，黃昏輔光、Mist 與 Glare。待 M5 八張。')

def refine(d,log):
    from mathutils.bvhtree import BVHTree
    from buildings.env_props import SpatialMask,GridDeduper
    import random,json
    rng=random.Random(6810);r=rng.uniform
    mask=SpatialMask(); dg=bpy.context.evaluated_depsgraph_get()
    bvh=[BVHTree.FromObject(o,dg) for o in [B.objects['Campus_Terrain_Graded'],next(o for o in B.objects if o.name.startswith('Backdrop |'))]]
    for key in ['island_tree_01_leaves','tree_small_02_leaves']:
        u=Surface(B.materials[key])
        diff=next(n for n in u.t.nodes if n.type=='TEX_IMAGE' and '_diff' in n.image.name)
        sock=diff.outputs[0].links[0].to_socket
        fac=u.node('ObjectInfo').outputs['Random']
        tone=u.mix((.36,.82,.82,1),(1.08,1.34,.71,1),fac)
        u.put(sock,u.mul(diff.outputs[0],tone))
    # Feather the model boundary and break up the formerly rectangular treeline.
    grid=GridDeduper(6);moved=0
    for key in ['Canopy','Copse','Brush']:
        m=B.objects['GN_'+key].data
        for i,v in enumerate(m.vertices):
            x,y,z=v.co
            if not (x<-506 or y<-275 or x>772 or (y<30 and x>545) or (rng.random()<.035 and y>315)):continue
            for j in range(80):
                x,y=r(-922,988),r(-575,843)
                if y<-244 and -245<x<442 and r(0,1)<.35:pass
                elif x>470 and y<-40 and x<790 and y>-256:pass
                elif x>-426 and y<450: continue
                if y<-261 and 49<x<376 and y>-356:continue
                if mask.hits_building(x,y,8) or mask.hits_road(x,y,5) or mask.hits_water(x,y,8) or mask.hits_sports(x,y,7):continue
                p,n,*_=bvh[0].ray_cast((x,y,370),(0,0,-1))
                if p is None:p,n,*_=bvh[1].ray_cast((x,y,370),(0,0,-1))
                if p is None or n.z<.71 or not grid.try_add(x,y,4.8):continue
                v.co=p-Vector((0,0,.145))
                m.attributes['P06Slope'].data[i].value=n.z
                if y<-245 and x>-450:m.attributes['P06Scale'].data[i].value*=.77
                moved+=1;break
        m.update()
    # A viewport-only proxy sampled from the source tree. Render depsgraph uses original data.
    tpl=B.collections['Assets_Templates']
    for key in ['Canopy','Copse']:
        src=B.objects['PH_Source_'+key].data
        verts=[];faces=[];mi=[]
        for i in range(0,len(src.polygons),max(1,len(src.polygons)//980)):
            f=src.polygons[i]
            c=f.center;start=len(verts)
            leaves='leaves' in src.materials[f.material_index].name
            size=3.4 if leaves else 1.36
            verts.extend([c+(src.vertices[j].co-c)*size for j in f.vertices])
            faces.append(tuple(range(start,len(verts))));mi.append(int(leaves))
        mesh=B.meshes.new('Draft '+key);mesh.from_pydata(verts,[],faces)
        for name in ['MAT_Tree_Trunk','MAT_Foliage_Broadleaf']:mesh.materials.append(B.materials[name])
        mesh.polygons.foreach_set('material_index',mi);mesh.update()
        proxy=B.objects.new('Viewport_'+key,mesh);tpl.objects.link(proxy)
        g=B.node_groups.new('Preview only '+key,'GeometryNodeTree')
        g.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
        g.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
        def node(k,x,y):
            n=g.nodes.new(k);n.location=(x,y);return n
        sw=node('GeometryNodeSwitch',0,0);sw.input_type='GEOMETRY'
        link=g.links.new
        link(node('GeometryNodeIsViewport',-300,220).outputs[0],sw.inputs[0])
        link(node('NodeGroupInput',-300,50).outputs[0],sw.inputs['False'])
        info=node('GeometryNodeObjectInfo',-300,-100);info.inputs['Object'].default_value=proxy
        link(info.outputs['Geometry'],sw.inputs['True'])
        link(sw.outputs[0],node('NodeGroupOutput',260,0).inputs[0])
        for o in B.objects:
            if o.type=='MESH' and o.data==src:
                mod=o.modifiers.new('Viewport proxy','NODES');mod.node_group=g;mod.show_render=False
    bpy.context.view_layer.update()
    from collections import Counter
    counts=Counter(i.parent.name for i in bpy.context.evaluated_depsgraph_get().object_instances if i.is_instance and i.parent and i.parent.name.startswith('GN_'))
    total=sum(counts['GN_'+k] for k in ('Canopy','Copse','Brush'))
    print('Canopy',total,'redistributed',moved,flush=True)
    assert 6000<=total<=12000
    (d/'grove_final.json').write_text(json.dumps(dict(counts=counts,total=total,moved=moved),indent=2),encoding='utf-8')
    log(f'P06 M5 校園外林緣重新散佈 {moved}，評估 {total}。葉色採逐實例變化，預覽代理只在視窗，待重算。')
