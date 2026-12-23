"""Local-coordinate fabrication. Each batch has its own transform, collection and material slots.
Preserve every phase-six material. Only enamelled art and flowers need additional colour attributes.
"""
from paths10 import *
import bpy,bmesh,random
from math import sin,cos,pi,tau,radians,atan2,sqrt,hypot,ceil,floor
from mathutils import Vector as V,Matrix as Mat
from mathutils.bvhtree import BVHTree
from functools import lru_cache
from common.materials import get_material
B=bpy.data;C=bpy.context;scene=C.scene
X=V((1,0,0));Y=V((0,1,0));Z=V((0,0,1));I=Mat.Identity(3)
def Rz(a):return Mat.Rotation(a,3,'Z')
def Rx(a):return Mat.Rotation(a,3,'X')
def Ry(a):return Mat.Rotation(a,3,'Y')
def basis(u,v,w):return Mat([u,v,w]).transposed()
def radial(a):return V((cos(a),sin(a),0))
def tangent(a):return V((-sin(a),cos(a),0))
def frame(q):
    z=V(q).normalized()
    x=(Z if abs(z.z)<.95 else Y).cross(z).normalized()
    return basis(x,z.cross(x),z)
def unit(a):return V(a).normalized()
def point(a):return V(a) if not isinstance(a,V) else a
def tint(c,k=1.):
    return (c[0],tuple(min(1.,max(0.,a*k)) for a in c[1]))
def coat(r,g,b):return ('P10_Enamel',(r,g,b))
def petal(r,g,b):return ('P10_Botanical',(r,g,b))
scarlet=coat(.585,.012,.026); azure=coat(.017,.035,.26);amber=coat(.91,.43,.016)
pink=petal(.85,.019,.24);lime=petal(.22,.35,.019);olive=petal(.069,.152,.011)
purple=petal(.154,.012,.054);chart=petal(.35,.45,.044)
metal='metal_stainless';dark='metal_dark_gray';gold='gold_plaque';cream='wall_cream';white='wall_ivory_white'
stone='stone_ashlar_gray';basegray='stone_base_gray';concrete='concrete_plaza';sand='canopy_sandstone'
wood='bench_wood';brick='terracotta_pillar';roof='roof_red_tile';slate='roof_slate_blue'
def extras():
    for name,matcolor,rough,met in [('P10_Enamel',(.52,.025,.02),.253,.32),('P10_Botanical',(.13,.25,.04),.7,0.)]:
        assert B.materials.get(name) is None
        m=B.materials.new(name)
        m.use_nodes=True;m.diffuse_color=(*matcolor,1)
        t=m.node_tree;shader=next(q for q in t.nodes if q.type=='BSDF_PRINCIPLED')
        shader.inputs['Roughness'].default_value=rough;shader.inputs['Metallic'].default_value=met
        attr=t.nodes.new('ShaderNodeAttribute');attr.attribute_name='P10_Tint';attr.location=(-500,250)
        t.links.new(attr.outputs['Color'],shader.inputs['Base Color'])
        if met:
            shader.inputs['Coat Weight'].default_value=.37
            shader.inputs['Coat Roughness'].default_value=.178
        else:
            shader.inputs['Specular IOR Level'].default_value=.27
            shader.inputs['Subsurface Weight'].default_value=.042
            shader.inputs['Subsurface Scale'].default_value=.002
@lru_cache(None)
def mat(s):
    if B.materials.get(s):return B.materials[s]
    n=len(B.materials);m=get_material(s)
    assert len(B.materials)==n,(s,m.name)
    return m
def group(label):
    k='P10 • '+label
    if not B.collections.get(k):
        q=B.collections.new(k);scene.collection.children.link(q)
    return B.collections[k]
class Batch:
    def __init__(self,name,section,p=(0,0,0),rot=I):
        self.k='P10_'+name
        self.g=section
        self.p=V(p);self.r=rot
        self.v=[];self.f=[];self.ma=[];self.slots=[];self.co=[];self.smooth=[];self.cust=False
    def add(self,v,f,m,sm=False):
        if not len(v) or not len(f):return
        if isinstance(m,tuple):
            tag,hue=m;self.cust=True
        else:tag=m;hue=(1.,1.,1.)
        if tag not in self.slots:self.slots.append(tag)
        n=len(self.v)
        self.v.extend(v);self.co.extend([(*hue,1.)]*len(v))
        self.f.extend([tuple(n+j for j in t) for t in f])
        self.ma.extend([self.slots.index(tag)]*len(f))
        self.smooth.extend(sm if isinstance(sm,list) else [sm]*len(f))
    def box(self,c,size,m,r=I):
        p=V(c);x,y,z=[r.col[j]*(size[j]/2) for j in range(3)]
        assert min(size)>0
        v=[p+a*x+b*y+d*z for d in [-1,1]for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        self.add(v,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
    def beam(self,a,b,w,d,m,n=None):
        a,b=V(a),V(b);l=b-a
        if l.length<.00001:return
        r=frame(l)
        if n is not None:
            t=unit(l);u=unit(V(n).cross(t));r=basis(u,t.cross(u),t)
        self.box((a+b)/2,(w,d,l.length),m,r)
    def loft(self,rings,m,cap=True,sm=False):
        k=len(rings);n=len(rings[0])
        v=[p for ring in rings for p in ring]
        f=[(i*n+a,i*n+(a+1)%n,(i+1)*n+(a+1)%n,(i+1)*n+a)for i in range(k-1)for a in range(n)]
        on=[sm]*len(f)
        if cap:f.extend([tuple(reversed(range(n))),tuple(range((k-1)*n,k*n))]);on.extend([False,False])
        self.add(v,f,m,on)
    def tube(self,a,b,d,m,n=12,tip=None,sm=True,ang=0):
        a,b=V(a),V(b)
        if (b-a).length<.00001:return
        r=frame(b-a);u=r.col[0];v=r.col[1]
        ring=[u*cos(i*tau/n+ang)+v*sin(i*tau/n+ang)for i in range(n)]
        self.loft([[p+z*w for w in ring]for p,z in [(a,d),(b,tip if tip!=None else d)]],m,True,sm)
    def ball(self,c,scale,m,n=28,h=16,r=I):
        if isinstance(scale,(int,float)):scale=(scale,)*3
        a,b,d=scale;p=V(c)
        v=[p-r.col[2]*d,p+r.col[2]*d];f=[]
        for j in range(1,h):
            z=-.5*pi+j*pi/h;u=cos(z)
            for i in range(n):
                q=i*tau/n;v.append(p+r@V((a*cos(q)*u,b*sin(q)*u,d*sin(z))))
                lo=2+i+(j-1)*n;hi=2+(i+1)%n+(j-1)*n
                if j==1:f.append((lo,0,hi))
                if j==h-1:f.append((hi,1,lo))
                if j>1:f.append((lo-n,hi-n,hi,lo))
        self.add(v,f,m,True)
    def ring(self,c,ri,ro,z0,z1,m,n=96):
        p=V(c)
        self.loftclosed([[p+radial(tau*i/n)*r+Z*z for i in range(n)]for r,z in [(ri,z0),(ro,z0),(ro,z1),(ri,z1)]],m)
    def loftclosed(self,rings,m):
        k=len(rings);n=len(rings[0])
        f=[(i*n+j,i*n+(j+1)%n,((i+1)%k)*n+(j+1)%n,((i+1)%k)*n+j) for i in range(k) for j in range(n)]
        self.add([p for ring in rings for p in ring],f,m)
    def path(self,pts,r,m,n=8,closed=False,sm=True):
        pts=list(map(V,pts));N=len(pts)
        if N<2:return
        rings=[]
        for j,p in enumerate(pts):
            d=unit(pts[(j+1)%N if closed else min(j+1,N-1)]-pts[j-1 if closed else max(0,j-1)])
            if not j:prev=frame(d).col[0].copy()
            x=unit(prev-d*prev.dot(d));y=d.cross(x);prev=x
            radius=r if isinstance(r,(int,float)) else r[j]
            rings.append([p+radius*(x*cos(i*tau/n)+y*sin(i*tau/n)) for i in range(n)])
        if closed:self.loftclosed(rings,m)
        else:self.loft(rings,m,True,sm)
    def finish(self,bevel=0.):
        assert self.v and self.f and B.objects.get(self.k) is None,self.k
        q=B.meshes.new(self.k);q.from_pydata(self.v,[],self.f);q.update()
        for s in self.slots:q.materials.append(mat(s))
        q.polygons.foreach_set('material_index',np.asarray(self.ma,'i'))
        q.polygons.foreach_set('use_smooth',np.asarray(self.smooth,'?'))
        if self.cust:
            col=q.color_attributes.new(name='P10_Tint',type='FLOAT_COLOR',domain='POINT')
            col.data.foreach_set('color',np.asarray(self.co,'f').ravel())
        if q.validate(verbose=True):raise ValueError('invalid '+self.k)
        o=B.objects.new(self.k,q);group(self.g).objects.link(o)
        o.matrix_world=Mat.Translation(self.p)@self.r.to_4x4()
        if bevel:
            be=o.modifiers.new('Edge highlights','BEVEL');be.width=bevel;be.segments=2;be.limit_method='ANGLE';be.angle_limit=.72
            be.use_clamp_overlap=True;be.harden_normals=True
        return o
def replace_part(name,verts,edit=None):
    o=B.objects[name];orig=o.data
    assert orig.users==1 and not orig.shape_keys and len(o.modifiers)==0
    orig.use_fake_user=True
    o.data=orig.copy();o.data.name='P10_input_'+name
    o['P10_saved_mesh']=orig.name
    bm=bmesh.new();bm.from_mesh(o.data);bm.verts.ensure_lookup_table()
    if edit is not None:edit(bm,o)
    sel=[bm.verts[i]for i in verts]
    bmesh.ops.delete(bm,geom=sel,context='VERTS')
    bm.to_mesh(o.data);bm.free();o.data.update()
    say('Retain',name,len(o.data.vertices),'of',len(orig.vertices))
    return o
@lru_cache(None)
def cast(k):
    o=B.objects[k];m=o.data;mw=o.matrix_world
    return BVHTree.FromPolygons([mw@v.co for v in m.vertices],[list(f.vertices)for f in m.polygons])
def height(x,y,k='Campus_Terrain_Graded',cap=200):
    h=cast(k).ray_cast((x,y,cap),(0,0,-1))[0]
    return h.z if h is not None else -1e4
def label(name,section,txt,pos,w,h,normal,material=gold,depth=.016,up=Z,font='KaiTi Regular'):
    g=group(section)
    n=unit(normal);u=unit(V(up).cross(n));v=n.cross(u)
    fc=B.curves.new('P10_temp_'+name,'FONT')
    fc.body=txt;fc.font=B.fonts[font] if isinstance(font,str) else font;fc.size=1;fc.align_x='CENTER';fc.align_y='CENTER'
    fc.fill_mode='BOTH';fc.resolution_u=5;fc.extrude=.01
    o=B.objects.new('P10_new_'+name,fc);g.objects.link(o)
    C.view_layer.update()
    dep=C.evaluated_depsgraph_get()
    geo=B.meshes.new_from_object(o.evaluated_get(dep),depsgraph=dep)
    B.objects.remove(o,do_unlink=True);B.curves.remove(fc)
    vtx=np.array([list(a.co) for a in geo.vertices]);span=np.ptp(vtx,axis=0)
    assert min(span)>.00001,(txt,span)
    vtx=(vtx-(vtx.min(0)+vtx.max(0))*.5)*np.asarray([w,h,depth])/span
    geo.vertices.foreach_set('co',vtx.astype('f').ravel())
    geo.name='P10_'+name
    if isinstance(material,tuple):
        tag,hue=material
        geo.materials.append(mat(tag))
        col=geo.color_attributes.new(name='P10_Tint',type='FLOAT_COLOR',domain='POINT')
        col.data.foreach_set('color',np.tile(np.array([*hue,1.],'f'),len(vtx)))
    else:geo.materials.append(mat(material))
    geo.update()
    o=B.objects.new(geo.name,geo)
    g.objects.link(o);o.matrix_world=Mat.Translation(V(pos))@basis(u,v,n).to_4x4()
    o['inscription']=txt
    return o
