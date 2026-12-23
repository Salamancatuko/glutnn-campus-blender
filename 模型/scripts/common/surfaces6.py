"""Phase 06 civil surfaces and water."""
import bpy,math,bmesh
from mathutils import Vector as V
from .materials import Surface
from .building_kit import BuildingBM
B=bpy.data
def mat(key):return Surface(B.materials['MAT_'+key])
def build(a,d,log):
    col=B.collections.new('P06_Civil');bpy.context.scene.collection.children.link(col)
    for name,cols in [('Primary',16),('Secondary',12),('Tertiary',9),('Campus',8),('MainAxis',9)]:
        m=B.objects['Env_Road_'+name].data
        assert len(m.vertices)%cols==0
        attr=m.attributes.new('RoadV','FLOAT','POINT')
        attr.data.foreach_set('value',[(i%cols)/(cols-1) for i in range(len(m.vertices))])
    for key in ['Road_Asphalt','Road_Campus']:
        u=mat(key);p=u.node('NewGeometry').outputs['Position']
        t=u.node('Attribute',attribute_name='RoadV').outputs['Fac']
        edge=u.math('ABSOLUTE',u.math('SUBTRACT',t,.5))
        dust=u.remap(edge,.414,.5,0,.51)
        tread=u.math('SINE',u.math('MULTIPLY',t,math.tau*(8 if key=='Road_Asphalt' else 4)))
        wear=u.math('MULTIPLY',u.remap(tread,-1,1,0,.48),u.remap(u.noise(p,.41),.1,.9,.3,.9))
        c=u.read('Base Color')
        c=u.mix(c,u.mul(c,(.69,1.06,1.61,1)),.78)
        c=u.mul(c,(.37,.44,.50,1),wear)
        c=u.mix(c,(.19,.175,.146,1),u.math('MULTIPLY',dust,u.noise(p,3.4)))
        u.bind(Base_Color=c,Roughness=u.math('SUBTRACT',u.read('Roughness'),u.math('MULTIPLY',wear,.5)))
    for key in ['Road_MarkingWhite','Road_YellowLine']:
        u=mat(key);p=u.node('NewGeometry').outputs['Position']
        wear=u.remap(u.noise(p,17),.27,.60,.12,.97)
        u.bind(Base_Color=u.mul(u.read('Base Color'),wear),Roughness=.71)
    u=mat('Sidewalk_Curb')
    u.bind(Base_Color=u.mul(u.read('Base Color'),(.36,.40,.46,1)))
    b=BuildingBM()
    m=B.objects['Env_Road_SidewalkCurbs'].data
    for i in range(7,len(m.vertices),7):
        p=m.vertices[i+3].co;q=m.vertices[i-4].co
        if not (210<p.x<294 and -276<p.y<-238):continue
        direction=p-q
        if direction.length>1 or direction.length<.14:continue
        angle=math.degrees(math.atan2(direction.y,direction.x))
        for j in range(3):
            center=p.lerp(q,(j+.5)/3)
            b.box((direction.length/3-.009,1.14,.067),tuple(center-V((0,0,.016))),'concrete_plaza',angle,rot_y_deg=-math.degrees(math.asin(direction.normalized().z)))
        if i%126==0:
            edge=m.vertices[i+2].co
            dy=(edge-p).normalized()
            mid=edge+dy*.36-V((0,0,.072))
            b.box((.8,.29,.024),mid,'metal_dark_gray',angle)
            for j in range(-6,7):b.box((.025,.265,.018),mid+j*.056*direction.normalized()+V((0,0,.014)),'metal_stainless',angle)
    o=b.finalize('P06_Pavers_Drainage',col,(0,0,0))
    bevel=o.modifiers.new('Joint arris','BEVEL');bevel.width=.006;bevel.segments=2
    m=B.objects['Env_Huizhi_Paths']
    mod=m.modifiers.new('Footing','SOLIDIFY');mod.thickness=.19;mod.offset=-1
    for key in ['Env_Huizhi_Paths','Env_Feimeng_Walkway']:
        m=B.objects[key]
        m.data.materials[0]=B.materials['MAT_Concrete_Plaza']
        edge=m.modifiers.new('Soft paving lip','BEVEL');edge.width=.018;edge.segments=2
    log('P06 M3 路面按實際道路寬度定位輪跡與積塵，南門前鋪面伸縮縫與排水格柵已建。待 M3/03、08。')
    u=mat('Grass_Campus');pos=u.node('NewGeometry').outputs['Position']
    axes=u.node('SeparateXYZ',pos).outputs
    pattern=u.math('SINE',u.math('MULTIPLY',axes[1],math.pi/5.1))
    stripe=u.remap(pattern,-.04,.04,.63,1.03)
    active=u.math('LESS_THAN',axes[0],-63)
    col0=u.mul(u.read('Base Color'),(.81,.94,1.18,1))
    u.bind(Base_Color=u.mul(col0,stripe,active),Normal=u.bump(u.noise(pos,88),.37,.012,u.read('Normal')))
    u=mat('Track_Red');p=u.node('NewGeometry').outputs['Position'];chip=u.noise(p,95)
    u.bind(Base_Color=u.mul(u.read('Base Color'),u.remap(chip,.24,.72,.37,.97)),Normal=u.bump(chip,.48,.008),Roughness=u.remap(chip,.2,.8,.47,.96))
    lake=B.objects['Env_Feimeng_Lake']
    z=lake.data.vertices[0].co.z
    # Reorient the water sheet, extrude boundary and cap it to contain absorption.
    bm=bmesh.new();bm.from_mesh(lake.data)
    water=[f for f in bm.faces if f.material_index==0]
    for f in water:
        if f.normal.z<0:f.normal_flip()
    src=list({v for f in water for v in f.verts})
    below={v:bm.verts.new(v.co-V((0,0,3.6))) for v in src}
    for f in water:
        bm.faces.new(tuple(below[v] for v in reversed(list(f.verts)))).material_index=0
        for loop in f.loops:
            if len(loop.edge.link_faces)==1:
                v,w=loop.vert,loop.link_loop_next.vert
                bm.faces.new((w,v,below[v],below[w])).material_index=0
    bm.normal_update();bm.to_mesh(lake.data);bm.free();lake.data.update()
    u=mat('Lake_BankStone');p=u.node('NewGeometry').outputs['Position']
    h=u.math('ADD',u.node('SeparateXYZ',p).outputs[2],u.math('MULTIPLY',u.noise(p,2.7),.12))
    wet=u.remap(h,z+.19,z+.43,1,0)
    u.bind(Base_Color=u.mul(u.read('Base Color'),(.21,.31,.33,1),wet),Roughness=u.mix(u.read('Roughness'),(.21,.21,.21,1),wet))
    # The library pond shares the absorption shader. An open surface leaks
    # the volume into the surroundings in Material Preview.
    from .pond_fix import close_pond
    close_pond()
    u=mat('Lake_Water');p=u.node('NewGeometry').outputs['Position']
    n=u.bump(u.noise(u.vec('MULTIPLY',p,(.47,2.8,1)),1.9),.25,.032)
    n=u.bump(u.noise(u.vec('MULTIPLY',p,(1.6,3.2,1)),4.1),.15,.014,n)
    u.bind(Base_Color=(.048,.211,.173,1),Normal=n,Metallic=.015,IOR=1.333,Roughness=.089,Transmission_Weight=.52)
    out=next(n for n in u.t.nodes if n.type=='OUTPUT_MATERIAL')
    vol=u.node('VolumeAbsorption')
    vol.inputs['Color'].default_value=(.08,.64,.53,1);vol.inputs['Density'].default_value=.53
    u.put(out.inputs['Volume'],vol.outputs[0])
    log('P06 M3 草紋與跑道微表面、湖水封閉吸收體及水位濕痕完成。待 05、06 複核。')
