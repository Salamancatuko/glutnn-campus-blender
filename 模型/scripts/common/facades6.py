"""Phase 06: attach architectural details in local coordinates."""
import bpy,math,random,json
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from collections import defaultdict,Counter
from .materials import Surface
B=bpy.data
Z=V((0,0,1))
def shader(name):
    m=B.materials.new('P06_'+name)
    m.use_nodes=True
    return Surface(m)
def glazing():
    u=shader('Low_E')
    u.bind(Base_Color=(.75,.86,.94,1),Metallic=1,Roughness=.074)
    geo=u.node('NewGeometry').outputs['Position']
    u.bind(Normal=u.bump(u.noise(geo,1.1),.043,.024))
    out=next(n for n in u.t.nodes if n.type=='OUTPUT_MATERIAL')
    f=u.remap(u.out('Fresnel',1.49),.04,.94,.195,.93)
    u.put(out.inputs['Surface'],u.out('MixShader',f,u.out('BsdfTransparent',(.82,.91,.96,1)),u.s.outputs[0]))
    curtain=shader('Drapery')
    p=curtain.node('NewGeometry').outputs['Position']
    folds=curtain.noise(curtain.vec('MULTIPLY',p,(1,1,.035)),8.5)
    curtain.bind(Base_Color=curtain.mix((.16,.137,.098,1),(.66,.617,.50,1),folds),Normal=curtain.bump(folds,.52,.055),Roughness=.9)
    for k in ('MAT_Glass_ArchDark','MAT_Glass_SemiRefl'):
        w=Surface(B.materials[k])
        w.bind(Base_Color=w.mul(w.read('Base Color'),(.26,.32,.44,1)),Metallic=.05,Roughness=.37)
        n=w.t.nodes.get('M6_WarmLight')
        # Soft ceiling falloff varies with architectural floor height.
        world=w.node('NewGeometry').outputs['Position']
        h=w.node('SeparateXYZ',world).outputs[2]
        ceiling=w.remap(w.math('SINE',w.math('MULTIPLY',h,1.745)),-1,1,.59,1.52)
        w.bind(Emission_Strength=w.math('MULTIPLY',n.outputs[0],ceiling),
               Emission_Color=w.mix((1,.46,.17,1),(.99,.87,.65,1),w.t.nodes['M2_Room'].outputs[0]))
    gym=Surface(B.materials['MAT_Roof_MetalLightBlue'])
    gym.bind(Base_Color=gym.mul(gym.read('Base Color'),(.53,.88,1.26,1)),Roughness=.36)
    stone=Surface(B.materials['MAT_Stone_Monument'])
    p=stone.node('NewGeometry').outputs['Position']
    stone.bind(Base_Color=stone.mul(stone.read('Base Color'),stone.remap(stone.noise(p,23),.21,.74,.50,1.25)),Roughness=.52)
    gold=Surface(B.materials['MAT_Gold_Plaque'])
    gold.bind(Metallic=.77,Roughness=.226,Coat_Weight=.26)
    return u.m,curtain.m
class Detail:
    def __init__(self):
        self.v=[];self.f=[];self.idx=[];self.mats=[]
    def add(self,poly,mat):
        if mat not in self.mats:self.mats.append(mat)
        self.idx.append(self.mats.index(mat));self.f.append(poly)
    def panel(self,c,x,y,mat):
        k=len(self.v);self.v.extend([c-x-y,c+x-y,c+x+y,c-x+y])
        self.add((k,k+1,k+2,k+3),mat)
    def box(self,c,x,y,z,mat):
        k=len(self.v)
        self.v.extend([c+sx*x+sy*y+sz*z for sz in [-1,1] for sx,sy in [(-1,-1),(1,-1),(1,1),(-1,1)]])
        flip=x.cross(y).dot(z)<0
        for seq in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
            self.add(tuple(k+j for j in (seq[::-1] if flip else seq)),mat)
    def rod(self,a,b,r,mat,sides=7):
        if (a-b).length<.01:return
        v=(b-a).normalized();x=v.orthogonal().normalized()*r;y=v.cross(x)
        k=len(self.v)
        for p in (a,b):
            for i in range(sides):
                ang=math.tau*i/sides
                self.v.append(p+x*math.cos(ang)+y*math.sin(ang))
        for i in range(sides):
            j=(i+1)%sides
            self.add((k+i,k+j,k+j+sides,k+i+sides),mat)
    def finish(self,o):
        if not self.f:return
        name='P06_Trim_'+o.name
        m=B.meshes.new(name);m.from_pydata(self.v,[],self.f)
        for mt in self.mats:m.materials.append(mt)
        m.polygons.foreach_set('material_index',self.idx)
        m.update()
        child=B.objects.new(name,m)
        o.users_collection[0].objects.link(child)
        child.parent=o
def build(a,d,log):
    outer,drape=glazing()
    metal,steel,white,blue,black=[B.materials['MAT_'+k] for k in ['Mullion_Charcoal','Metal_Stainless','Wall_IvoryWhite','Accent_BlueGray','Metal_DarkGray']]
    rng=random.Random(62)
    stats={}
    dg=bpy.context.evaluated_depsgraph_get()
    for o in list(B.objects):
        if o.type!='MESH' or not o.name.startswith(('A0','B02','B03','B04','SG_East','SG_West','D01','D02','D03')):continue
        m=o.data
        if len(m.polygons)<100:continue
        bm=Detail();count=Counter();risers=defaultdict(list);stairs=defaultdict(list);seen=set()
        tree=BVHTree.FromObject(o,dg)
        teaching=o.name.startswith('A')
        gate=o.name.startswith('SG')
        for f in m.polygons:
            key=m.materials[f.material_index].name[4:]
            n=f.normal.copy();c=f.center.copy()
            if key.startswith('Roof_') and n.z>.55 and f.area>3 and c.z>3:
                points=[m.vertices[j].co for j in f.vertices]
                for x,y in zip(points,points[1:]+points[:1]):
                    if abs(x.z-y.z)>.025 or (x-y).length<2:continue
                    sig=tuple(sorted((tuple(round(j,2) for j in x),tuple(round(j,2) for j in y))))
                    if sig in seen:continue
                    seen.add(sig)
                    ridge=x.z>c.z+.04
                    bm.rod(x+Z*.028,y+Z*.028,.089 if ridge else .052,m.materials[f.material_index],9)
                    if not ridge:bm.rod(x-Z*.046,y-Z*.046,.031,steel)
                    count['roof']+=1
            if len(f.vertices)!=4:continue
            if n.z>.98 and key in ('Concrete_Plaza','Stone_AshlarGray','Track_Red','Stand_Blue') and f.area>.18:
                a1,a2,a3,a4=[m.vertices[i].co for i in f.vertices]
                y,x=sorted((a2-a1,a4-a1),key=lambda k:k.length)
                if .15<y.length<.73 and x.length>1.2 and c.z<9.5:
                    bx=x.normalized()
                    if bx.x+bx.y<0:bx=-bx
                    bm.box(c+Z*.004,bx*(x.length*.48),Z.cross(bx)*.025,Z*.004,black)
                    stairs[(round(x.length,1),round(c.dot(bx),1))].append((c,bx,x.length))
                    count['grip']+=1
            if not key.startswith('Glass') or abs(n.z)>.02 or f.area<.64:continue
            axis=Z.cross(n).normalized()
            vs=[m.vertices[i].co-c for i in f.vertices]
            w=max(abs(v.dot(axis)) for v in vs)
            h=max(abs(v.z) for v in vs)
            if not (.24<w<4.9 and .37<h<4.5) or f.area<3.75*w*h:continue
            if all(tree.ray_cast(c+n*.002+v*.411,n,.23)[0] is not None for v in vs):continue
            # The existing lit surface is the room back, separated from a reflective external sheet.
            dep=.068 if gate else .108
            centre=c+n*dep
            bm.panel(centre,axis*(w-.008),Z*(h-.008),outer)
            for sign in (-1,1):
                bm.box(c+n*dep*.54+axis*sign*(w-.017),axis*.018,n*dep*.57,Z*h,metal)
                bm.box(c+n*dep*.54+Z*sign*(h-.018),axis*w,n*dep*.58,Z*.019,metal)
            if w>.66:
                for j in range(1,math.ceil(w*1.37)):
                    bm.box(centre+n*.007+axis*w*(2*j/math.ceil(w*1.37)-1),axis*.016,n*.017,Z*h,metal)
            bm.box(centre+n*.01+Z*h*.53,axis*w,n*.016,Z*.017,metal)
            if rng.random()<.58:
                factor=rng.uniform(.085,.34)
                bh=h*factor
                bm.panel(c+n*.031+Z*(h-bh-.024),axis*(w-.024),Z*bh,drape)
                if rng.random()<.48:
                    for j in range(1,int(bh/.06)):
                        bm.box(c+n*.059+Z*(h-.12*j),axis*(w-.023),n*.012,Z*.007,steel)
                count['blinds']+=1
            count['windows']+=1
            if not gate and c.z>4 and h<1.8:
                foot=centre-Z*(h+.046)
                bm.box(foot,axis*(w+.044),n*.116,Z*.041,white)
                if teaching and rng.random()<.105:
                    bm.rod(foot+Z*.73+n*.085-axis*w,foot+Z*.73+n*.085+axis*w,.021,steel)
                    for j in range(9):
                        p=foot+n*.085+axis*w*(j/4-1)
                        bm.rod(p,p+Z*.73,.011,blue,5)
                if c.z>5.2 and w>.59 and rng.random()<(.088 if teaching else .022):
                    p=foot+n*.131-Z*.37
                    bm.box(p,axis*.414,n*.167,Z*.273,white)
                    bm.panel(p+n*.171,axis*.28,Z*.21,black)
                    for j in range(-5,6):bm.rod(p+n*.177-axis*.29+Z*j*.039,p+n*.177+axis*.29+Z*j*.039,.008,steel,5)
                    count['AC']+=1
                dest=centre+axis*(w+.177)+n*.037
                risers[tuple(round(x,1) for x in dest.xy)].append(dest)
        for pts in risers.values():
            if len(pts)<3 or rng.random()>.13:continue
            lo=min(pts,key=lambda v:v.z);hi=max(pts,key=lambda v:v.z)
            if hi.z-lo.z<4:continue
            bm.rod(lo-Z*1.27,hi+Z*1.12,.055,white,10)
            for p in pts:bm.rod(p-Z*.052,p+Z*.052,.068,steel,9)
            count['risers']+=1
        for rows in stairs.values():
            if len(rows)<4:continue
            rows.sort(key=lambda t:t[0].z)
            for side in (-1,1):
                prev=None
                for p,bx,L in rows:
                    q=p+bx*side*(L*.5-.15)
                    if prev and .14<(prev-q).length<.97:
                        bm.rod(prev+Z*.88,q+Z*.88,.029,steel)
                        bm.rod(prev+Z*.42,q+Z*.42,.018,steel)
                        bm.rod(q,q+Z*.88,.018,steel)
                        count['rail']+=1
                    prev=q
        bm.finish(o)
        stats[o.name]=dict(count)
        print(o.name,dict(count))
        log(f'P06 M4 {o.name} {dict(count)}，待 M4 實景與衛星圖。')
    (d/'details.json').write_text(json.dumps(stats,indent=2),encoding='utf-8')
