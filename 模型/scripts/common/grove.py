"""Phase 06 canopy, site masks and Geometry Nodes instances."""
import bpy,math,random,json,bmesh
from mathutils import Vector as V,Matrix,noise
from mathutils.bvhtree import BVHTree
from .materials import Surface
from buildings.env_props import SpatialMask,GridDeduper
from buildings.env_ground_roads import FEIMENG_LAKE_POLY,_chaikin_smooth_closed
B=bpy.data
def ph(a,key,model,size):
    p=a/key/(key+'.blend')
    with B.libraries.load(str(p),link=False) as (src,dest):
        choices=[n for n in src.objects if model in n]
        if not choices:raise ValueError((key,src.objects[:18]))
        dest.objects=[choices[0]]
    o=dest.objects[0]
    m=o.data
    m.transform(o.matrix_basis.to_3x3().to_4x4())
    m.update()
    bounds=[(min(v[k] for v in o.bound_box),max(v[k] for v in o.bound_box)) for k in range(3)]
    print('PH',key,len(m.polygons),bounds,flush=True)
    import numpy as np
    xyz=np.empty(len(m.vertices)*3,dtype=np.float32)
    m.vertices.foreach_get('co',xyz)
    xyz=xyz.reshape(-1,3)
    h=float(np.ptp(xyz[:,2]))
    low=xyz[xyz[:,2]<xyz[:,2].min()+.05*h]
    x,y=low[:,:2].mean(axis=0)
    m.transform(Matrix.Scale(size/h,4) @ Matrix.Translation((-x,-y,-xyz[:,2].min())))
    B.objects.remove(o,do_unlink=True)
    for mat in m.materials:
        if ('leaves' in mat.name or key.startswith(('shrub','grass'))) and mat.use_nodes:
            u=Surface(mat)
            if not u.s:continue
            rand=u.node('ObjectInfo').outputs['Random']
            tint=u.mix((.36,.58,.54,1),(1.18,1.17,.61,1),rand)
            u.bind(Base_Color=u.mul(u.read('Base Color'),tint),Roughness=.64)
    return m

def palm(a):
    mat=B.materials.new('P06_Foxtail_leaf')
    mat.use_nodes=True
    u=Surface(mat)
    def tex(k):
        img=B.images.load(str(next((a/'island_tree_01/textures').glob('*leaves_'+k+'*'))),check_existing=True)
        if k=='alpha':img.colorspace_settings.name='Non-Color'
        return u.out('TexImage',image=img)
    mask=tex('alpha')
    shade=u.mul(tex('diff'),(.73,1,.67,1))
    u.bind(Base_Color=shade,Alpha=mask,Roughness=.52,Emission_Color=shade,Emission_Strength=.095)
    rng=random.Random(991)
    verts=[];faces=[];idx=[];uv=[]
    def face(f,leaf=False):
        faces.append(f);idx.append(int(leaf))
        uv.extend([(.006,.54),(.175,.54),(.175,.997),(.006,.997)] if leaf else [(0,0)]*4)
    def stem(curve,r,n):
        for j,p in enumerate(curve):
            t=(curve[min(len(curve)-1,j+1)]-curve[max(0,j-1)]).normalized()
            a=t.orthogonal().normalized();b=t.cross(a)
            for k in range(n):
                ang=k*math.tau/n
                i=len(verts)
                verts.append(p+(math.cos(ang)*a+math.sin(ang)*b)*r[j])
                if j:
                    prev=i-1 if k else i+n-1
                    face([prev-n,i-n,i,prev])
    axis=[V((.19*math.sin(i/24),.085*i/42,i*.136-.20)) for i in range(43)]
    stem(axis,[.135+.105*math.exp(-i*.32)+.015*(i%2)+.03*(i>37) for i in range(43)],11)
    for k in range(27):
        theta=2.40*k+rng.uniform(-.2,.2)
        front=V((math.cos(theta),math.sin(theta),0))
        side=V((-front.y,front.x,0))
        up=V((0,0,1))
        L=rng.uniform(2.65,3.3)
        def curve(t):
            return axis[-1]+front*L*t*(1-.69*(k/27)**3)+up*((2+k/12)*t-(3.65-k*.074)*t*t)
        stem([curve(i/20) for i in range(21)],[.039-.035*i/20 for i in range(21)],5)
        for j in range(36):
            for sign in (-1,1):
                t=.105+j*.024+rng.uniform(-.007,.007)
                p=curve(t)
                blade=(side*sign*rng.uniform(.47,.72)+front*.30-up*rng.uniform(.12,.43))*(math.sin(t*math.pi)**.59)
                w=(curve(t+.03)-p).normalized()*.070
                i=len(verts);verts.extend([p-w,p+w,p+blade+w*.75,p+blade-w*.75])
                face([i,i+1,i+2,i+3],True)
    m=B.meshes.new('P06_Palm')
    m.from_pydata(verts,[],faces)
    m.materials.append(B.materials['MAT_Tree_Trunk']);m.materials.append(mat)
    layer=m.uv_layers.new()
    for loop,v in zip(layer.data,uv):loop.uv=v
    for f,t in zip(m.polygons,idx): f.material_index=t;f.use_smooth=not t
    m.update()
    return m
def scatter(col,tpl,key,mesh,points,forest=False):
    if not points:return
    ref=B.objects.new('PH_Source_'+key,mesh)
    tpl.objects.link(ref)
    pm=B.meshes.new('Sites '+key)
    pm.from_pydata([p[:3] for p in points],[],[])
    for j,name in enumerate(['Scale','Yaw','Slope']):
        attr=pm.attributes.new('P06'+name,'FLOAT','POINT')
        attr.data.foreach_set('value',[float(p[j+3]) for p in points])
    obj=B.objects.new('GN_'+key,pm);col.objects.link(obj)
    g=B.node_groups.new('Scatter '+key,'GeometryNodeTree')
    g.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    g.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    def node(k,x,y):
        n=g.nodes.new(k);n.location=(x,y);return n
    link=g.links.new
    def attr(k,y):
        n=node('GeometryNodeInputNamedAttribute',-680,y)
        n.data_type='FLOAT';n.inputs['Name'].default_value='P06'+k
        return n.outputs['Attribute']
    o=node('GeometryNodeObjectInfo',-320,110);o.inputs['Object'].default_value=ref;o.inputs['As Instance'].default_value=True
    inst=node('GeometryNodeInstanceOnPoints',230,120)
    link(node('NodeGroupInput',-680,360).outputs[0],inst.inputs['Points'])
    link(o.outputs['Geometry'],inst.inputs['Instance'])
    rot=node('ShaderNodeCombineXYZ',-360,-195)
    link(attr('Yaw',-120),rot.inputs[2]);link(rot.outputs[0],inst.inputs['Rotation'])
    link(attr('Scale',-350),inst.inputs['Scale'])
    if forest:
        tex=node('ShaderNodeTexNoise',-540,850);tex.inputs['Scale'].default_value=.037
        link(node('GeometryNodeInputPosition',-860,805).outputs[0],tex.inputs[0])
        combine=node('ShaderNodeMath',-300,630);combine.operation='MULTIPLY'
        link(attr('Slope',520),combine.inputs[0]);link(tex.outputs[0],combine.inputs[1])
        mask=node('ShaderNodeMath',-40,625);mask.operation='GREATER_THAN';mask.inputs[1].default_value=.268
        link(combine.outputs[0],mask.inputs[0]);link(mask.outputs[0],inst.inputs['Selection'])
    link(inst.outputs[0],node('NodeGroupOutput',560,120).inputs[0])
    obj.modifiers.new('Live plants','NODES').node_group=g
    return obj
def build(a,d,log):
    rng=random.Random(606)
    r=rng.uniform
    tpl=B.collections['Assets_Templates']
    col=B.collections.new('P06_Native_planting')
    bpy.context.scene.collection.children.link(col)
    model={}
    for key,src,obj,h in [('Canopy','island_tree_01','island_tree_01_LOD1',6.7),('Copse','tree_small_02','tree_small_02_LOD1',7.5),('Shrub','shrub_01','_h_LOD3',.68),('Reeds','shrub_03','_b_LOD1',.8),('Grass','grass_medium_01','_a_LOD1',.22),('Rocks','rock_moss_set_01','_rock03',.58)]:
        model[key]=ph(a,src,obj,h)
    model['Palm']=palm(a)
    swap={'TPL_'+k:model[v] for k,v in zip(('palm','flower','broadleaf','hill_pine','shrub'),('Palm','Canopy','Copse','Canopy','Shrub'))}
    for o in list(B.objects):
        if o.type=='MESH' and o.data.name in swap:
            o.data=swap[o.data.name]
            if o.name.startswith('Tree_') and (rng.random()<.64 or '_Isl' in o.name):
                o.data=model['Canopy']
                o.scale*=.92 if '_Isl' not in o.name else .84
            if o.name.startswith('HillTree_'):o.scale*=1.26
            if o.name.startswith('Tree_Isl'):o.scale*=.73
            if 'Palm_Isl' in o.name:o.scale*=.86
            if o.name.startswith('Shrub_'):o.scale*=1.7
    for key in swap:
        if B.meshes.get(key) and not B.meshes[key].users:B.meshes.remove(B.meshes[key])
    sites={k:[] for k in ['Canopy','Copse','Shrub','Reeds','Rocks','Grass','Brush']}
    model['Brush']=model['Shrub']
    def add(k,x,y,z,sc,slope=1):
        sites[k].append((x,y,z,sc,r(0,math.tau),slope))
    for key in ['SG_Center_Planter','SG_East_Complex','SG_West_Complex']:
        o=B.objects[key];m=o.data;bm=bmesh.new();bm.from_mesh(m)
        leaves=set(v for f in bm.faces if len(f.verts)==3 and 'Shrub' in m.materials[f.material_index].name for v in f.verts)
        while leaves:
            v=leaves.pop();q=[v]
            for part in q:
                for e in part.link_edges:
                    w=e.other_vert(part)
                    if w in leaves:leaves.remove(w);q.append(w)
            loc=[o.matrix_world@v.co for v in q]
            x,y,z=sum(loc,V())/len(q)
            width=max((w.xy-V((x,y))).length for w in loc)
            for _ in range(max(4,int(44*width**2))):
                ang=r(0,math.tau);offset=width*math.sqrt(r(0,.98))
                add('Shrub',x+offset*math.cos(ang),y+offset*math.sin(ang),min(p.z for p in loc)-.04,r(.54,1.08))
            bmesh.ops.delete(bm,geom=q,context='VERTS')
        bm.to_mesh(m);bm.free();m.update()
    log('P06 M2 真實葉片與樹木網格已匯入，舊樹冠及南門花壇球簇移除。待散佈。')
    mask=SpatialMask()
    grid=GridDeduper(6)
    dg=bpy.context.evaluated_depsgraph_get()
    tree=lambda obj:BVHTree.FromObject(obj,dg)
    ground=tree(B.objects['Campus_Terrain_Graded'])
    distant=tree(next(o for o in B.objects if o.name.startswith('Backdrop |')))
    lake=tree(B.objects['Env_Feimeng_Lake'])
    def hit(t,x,y):return t.ray_cast((x,y,350),(0,0,-1))
    num=0
    for _ in range(80000):
        if num>=11400:break
        x,y=r(-642,862),r(-335,652)
        if y<118+48*math.sin(x/107)+r(-32,47) and x<498+r(-58,56) and x>-419+r(-54,62):
            if not (y<-299+r(-30,32) and (x<48 or x>365) and rng.random()<.59):continue
        if y>540 and r(0,1)<.43:continue
        if math.hypot(x-650,y+560)<310:continue
        if mask.hits_building(x,y,6) or mask.hits_water(x,y,6) or mask.hits_sports(x,y,6) or mask.hits_road(x,y,3):continue
        p,n,*_=hit(ground,x,y)
        if p is None:p,n,*_=hit(distant,x,y)
        if p is None or n.z<.69 or not grid.try_add(x,y,4.05):continue
        # Area varies with the grove, as do height, leaf albedo and aspect.
        bush=r(0,1)<.087
        k='Brush' if bush else ('Canopy' if r(0,1)<.55 else 'Copse')
        sc=r(4,7) if bush else r(1.34,2.21)*(1+.29*noise.noise((x*.022,y*.022,1.3)))
        add(k,x,y,p.z-.16,sc,n.z);num+=1
    ring=_chaikin_smooth_closed(FEIMENG_LAKE_POLY,iterations=2)
    water=B.objects['Env_Feimeng_Lake'].data.vertices[0].co.z
    for p1,p2 in zip(ring,ring[1:]+ring[:1]):
        start=V(p1);dv=V(p2)-start;side=V((-dv.y,dv.x)).normalized()
        for i in range(int(dv.length*3.8)):
            if rng.random()<.22:continue
            x,y=start+dv*r(0,1)+side*r(.64,1.36)
            add('Reeds' if rng.random()<.76 else 'Rocks',x,y,water-.14,r(.56,1.34))
    for _ in range(540):
        t=r(0,6.283);rad=r(.61,.994)
        x,y=338+9.45*rad*math.cos(t),-150+14.44*rad*math.sin(t)
        p=hit(lake,x,y)[0]
        if not p:continue
        add('Shrub' if rng.random()<.49 else 'Grass',x,y,p.z-.052,r(.47,1.43))
    for x0,y0,rx,ry,count in [(251,-52,40,35,4600),(251,-208,29,13,1900),(324,-152,68,56,7200)]:
        for i in range(count):
            x,y=x0+r(-rx,rx),y0+r(-ry,ry)
            if mask.hits_plaza(x,y) or mask.hits_building(x,y,.75) or mask.hits_road(x,y,.19) or mask.hits_water(x,y,4.4):continue
            p=hit(ground,x,y)[0]
            if p is None:continue
            if noise.noise((x*.27,y*.27,.82))<-.17:continue
            add('Shrub' if rng.random()<.089 else 'Grass',x,y,p.z-.031,r(.44,1.12))
    # Denser grass and mixed woody planting at the edges of actual path ribbons.
    for name,cols in [('Env_Huizhi_Paths',5),('Env_Feimeng_Walkway',4)]:
        m=B.objects[name].data
        for i in range(0,len(m.vertices)-cols+1,cols):
            for sign in (-1,1):
                base=m.vertices[i+(cols-1 if sign>0 else 0)].co
                side=(base-m.vertices[i+cols//2].co).xy.normalized()
                bush=noise.noise((base.x*.16,base.y*.16,.3))>.22
                for j in range(6):
                    x,y=base.xy+side*r(.17,.94)+V((-side.y,side.x))*r(-.36,.36)
                    if mask.hits_road(x,y,.25) or mask.hits_plaza(x,y) or mask.hits_water(x,y,.3):continue
                    p=hit(ground,x,y)[0]
                    if p is None: continue
                    add('Grass',x,y,p.z-.02,r(.69,1.38))
                    if j==0 and bush: add('Shrub',x,y,p.z-.04,r(.72,1.48))
    # Woody understory, using the multi-branch broadleaf mesh in compact form.
    shrub_sites=[]
    for x,y,z,sc,ang,sl in sites['Shrub']:
        if (x-338)**2+(y+150)**2<14**2 and rng.random()<.29:shrub_sites.append((x,y,z-.21,r(.14,.30),ang,1))
        if y<-220 and 218<x<286 and rng.random()<.5:shrub_sites.append((x,y,z-.12,r(.064,.10),ang,1))
    model['Understory']=model['Canopy']
    sites['Understory']=shrub_sites
    for k,pts in sites.items():
        print('Sites',k,len(pts))
        scatter(col,tpl,k,model[k],pts,k in ['Canopy','Copse','Brush'])
    bpy.context.view_layer.update()
    from collections import Counter
    counts=Counter(i.parent.name for i in bpy.context.evaluated_depsgraph_get().object_instances if i.is_instance and i.parent and i.parent.name.startswith('GN_'))
    total=sum(counts['GN_'+k] for k in ('Canopy','Copse','Brush'))
    print('Evaluated',counts,total,flush=True)
    (d/'grove.json').write_text(json.dumps(counts,indent=1),encoding='utf-8')
    log(f'P06 M2 phase06/grove.json，山林評估 {total} 株，地被 {sum(counts.values())-total}。待 M2 鏡頭。')
    assert 6000<=total<=12000
